import httpx
import pytest

from bbb import trading
from bbb.binance import BinanceError


def algo_of(fa, kind):
    return [o for o in fa.algo.values() if o["orderType"] == kind]


async def test_buy_opens_on_every_account_with_tp_sl(env):
    fake, t, market, make = env
    accs = [make("Acc1", "k1", balance=100), make("Acc2", "k2", balance=500)]
    text, opened = await trading.open_all(accs, market, "eth", 1000, 10, 2, "BUY", None, "/buy")
    assert opened and text.count("✅") == 2, text
    assert "Long ETHUSDT | size 1000 USDT | TP +10% | SL -2%" in text.splitlines()[0]

    a1, a2 = fake.accounts["k1"], fake.accounts["k2"]
    assert a1.leverage["ETHUSDT"] == 11 and a2.leverage["ETHUSDT"] == 3     # đòn bẩy thấp nhất vừa đủ
    for a in (a1, a2):
        assert a.positions[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.333)
        tp, sl = algo_of(a, "TAKE_PROFIT_MARKET"), algo_of(a, "STOP_MARKET")
        assert len(tp) == len(sl) == 1
        assert tp[0]["triggerPrice"] == "3300" and sl[0]["triggerPrice"] == "2940"
        assert tp[0]["side"] == sl[0]["side"] == "SELL" and tp[0]["closePosition"] and sl[0]["closePosition"]
    # TP / SL phải đi qua Algo Order API; /fapi/v1/order chỉ nhận lệnh MARKET
    assert all(q["type"] == "MARKET" for m, p, q in fake.calls if (m, p) == ("POST", "/fapi/v1/order"))
    assert fake.paths("POST").count("/fapi/v1/algoOrder") == 4


async def test_sell_opens_short_with_inverted_tp_sl(env):
    fake, t, market, make = env
    text, opened = await trading.open_all([make("Acc1", "k1")], market, "ETH", 300, 10, 2, "SELL", None, "/sell")
    a = fake.accounts["k1"]
    assert opened and a.positions[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(-0.1)
    assert algo_of(a, "TAKE_PROFIT_MARKET")[0]["triggerPrice"] == "2700"
    assert algo_of(a, "STOP_MARKET")[0]["triggerPrice"] == "3060"
    assert algo_of(a, "STOP_MARKET")[0]["side"] == "BUY"


async def test_buyall_uses_whole_balance_at_max_leverage(env):
    fake, t, market, make = env
    text, opened = await trading.open_all([make("Acc1", "k1", balance=100)], market, "eth", None, 10, 2,
                                          "BUY", ("max",), "/buyall")
    a = fake.accounts["k1"]
    assert opened, text
    assert a.leverage["ETHUSDT"] == 100
    amt = a.positions[("ETHUSDT", "BOTH")]["amt"]
    assert 8000 < amt * 3000 < 9000            # ~97% vốn × x100, trừ dự phòng phí
    # lệnh lớn hơn mức tối đa 1 lệnh market (2 ETH) được chia nhỏ
    orders = [q for m, p, q in fake.calls if (m, p) == ("POST", "/fapi/v1/order")]
    assert len(orders) == 2 and all(float(q["quantity"]) <= 2 for q in orders)


async def test_hedge_mode_sends_position_side(env):
    fake, t, market, make = env
    acc = make("Acc1", "k1", hedge=True)
    text, opened = await trading.open_all([acc], market, "eth", 300, 10, 2, "BUY", None, "/buy")
    a = fake.accounts["k1"]
    assert opened, text
    assert ("ETHUSDT", "LONG") in a.positions
    assert algo_of(a, "STOP_MARKET")[0]["positionSide"] == "LONG"
    out = await trading.close_all([acc], market)
    assert "✅" in out and not a.positions and not a.algo, out


async def test_position_mode_change_is_detected_and_retried(env):
    fake, t, market, make = env
    acc = make("Acc1", "k1")
    assert await acc.hedge_mode() is False
    fake.accounts["k1"].hedge = True                 # người dùng đổi sang hedge mode trên Binance
    text, opened = await trading.open_all([acc], market, "eth", 300, 10, 2, "BUY", None, "/buy")
    assert opened and ("ETHUSDT", "LONG") in fake.accounts["k1"].positions, text


async def test_insufficient_margin_shrinks_size(env):
    fake, t, market, make = env
    fake.fail_next.append(("POST", "/fapi/v1/order", (-2019, "Margin is insufficient.")))
    text, opened = await trading.open_all([make("Acc1", "k1")], market, "eth", 1000, 10, 2, "BUY", None, "/buy")
    assert opened and "giảm size còn 900 USDT" in text, text
    assert fake.accounts["k1"].positions[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.3)


async def test_network_drop_after_send_never_duplicates_the_order(env):
    fake, t, market, make = env
    fake.drop_after_order = 1                         # sàn đã nhận lệnh nhưng bot không nhận được trả lời
    text, opened = await trading.open_all([make("Acc1", "k1")], market, "eth", 300, 10, 2, "BUY", None, "/buy")
    a = fake.accounts["k1"]
    assert opened, text
    assert fake.paths("POST").count("/fapi/v1/order") == 1
    assert a.positions[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.1)


async def test_network_drop_before_send_resends_once(env):
    fake, t, market, make = env
    fake.fail_next.append(("POST", "/fapi/v1/order", httpx.ConnectError("fake")))
    text, opened = await trading.open_all([make("Acc1", "k1")], market, "eth", 300, 10, 2, "BUY", None, "/buy")
    assert opened, text
    assert fake.accounts["k1"].positions[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.1)


async def test_unknown_outcome_is_reported_not_retried(env):
    fake, t, market, make = env
    fake.fail_next += [("POST", "/fapi/v1/order", httpx.ConnectError("fake")),
                       ("GET", "/fapi/v1/order", httpx.ConnectError("fake"))]
    text, opened = await trading.open_all([make("Acc1", "k1")], market, "eth", 300, 10, 2, "BUY", None, "/buy")
    assert not opened and "CHƯA chắc" in text
    assert not fake.accounts["k1"].positions


async def test_one_bad_account_does_not_block_the_others(env):
    fake, t, market, make = env
    good, bad = make("Acc1", "k1"), make("Acc2", "k2")
    del fake.accounts["k2"]                           # key bị xoá trên Binance
    text, opened = await trading.open_all([good, bad], market, "eth", 300, 10, 2, "BUY", None, "/buy")
    assert opened and "✅ Acc1" in text and "❌ Acc2" in text and "-2015" in text


async def test_rejects_unknown_coin_small_size_and_no_accounts(env):
    fake, t, market, make = env
    acc = make("Acc1", "k1")
    assert "Không tìm thấy hợp đồng" in (await trading.open_all([acc], market, "nope", 300, 10, 2))[0]
    assert "Không tìm thấy hợp đồng" in (await trading.open_all([acc], market, "old", 300, 10, 2))[0]
    text, opened = await trading.open_all([acc], market, "eth", 5, 10, 2)
    assert not opened and "size quá nhỏ" in text
    assert "Chưa có sub account" in (await trading.open_all([], market, "eth", 300, 10, 2))[0]
    assert not fake.paths("POST")


async def test_1000_prefix_coin_is_resolved(env):
    fake, t, market, make = env
    text, opened = await trading.open_all([make("Acc1", "k1")], market, "pepe", 100, 10, 2, "BUY", None, "/buy")
    assert opened and "1000PEPEUSDT" in text, text


async def test_adding_to_position_resets_tp_sl_from_average_entry(env):
    fake, t, market, make = env
    acc = make("Acc1", "k1", balance=1000)
    await trading.open_all([acc], market, "eth", 300, 10, 2)
    fake.prices["ETHUSDT"] = 3300.0
    text, opened = await trading.open_all([acc], market, "eth", 330, 10, 2)
    a = fake.accounts["k1"]
    assert opened, text
    assert a.positions[("ETHUSDT", "BOTH")]["entry"] == pytest.approx(3150)
    tp, sl = algo_of(a, "TAKE_PROFIT_MARKET"), algo_of(a, "STOP_MARKET")
    assert len(tp) == len(sl) == 1                    # TP / SL cũ đã được thay
    assert tp[0]["triggerPrice"] == "3465" and sl[0]["triggerPrice"] == "3087"


async def test_sl_that_would_trigger_immediately_is_reported(env):
    fake, t, market, make = env
    acc = make("Acc1", "k1")
    fake.fail_next.append(("POST", "/fapi/v1/algoOrder", (-2021, "Order would immediately trigger.")))
    text, opened = await trading.open_all([acc], market, "eth", 300, 10, 2)
    assert opened and "chưa đặt" in text, text


async def test_close_all_closes_positions_and_removes_tp_sl(env):
    fake, t, market, make = env
    accs = [make("Acc1", "k1"), make("Acc2", "k2")]
    await trading.open_all(accs, market, "eth", 300, 10, 2)
    await trading.open_all(accs, market, "pepe", 100, 10, 2, "SELL")
    out = await trading.close_all(accs, market)
    assert out.count("✅") == 4, out
    assert "Tổng PnL (đã gồm phí): 🟢 +18.00 USDT | Fee 2.00" in out      # 4 × (5.0 − 0.5)
    for k in ("k1", "k2"):
        assert not fake.accounts[k].positions and not fake.accounts[k].algo
    closes = [q for m, p, q in fake.calls if (m, p) == ("POST", "/fapi/v1/order") and q.get("reduceOnly") == "true"]
    assert len(closes) == 4
    assert await trading.close_all(accs, market) == "Không có position nào đang mở."


async def test_status_text(env):
    fake, t, market, make = env
    accs = [make("Acc1", "k1"), make("Acc2", "k2")]
    await trading.open_all([accs[0]], market, "eth", 300, 10, 2)
    fake.prices["ETHUSDT"] = 3030.0
    del fake.accounts["k2"]
    out = await trading.status_text(accs, True, "auto", "@chan")
    assert "🟢 ĐANG CHẠY" in out and "Long ETHUSDT" in out and "giá +1.00%" in out and "+3.00 USDT" in out
    assert "Acc2: ⚠️" in out


async def test_clock_drift_is_resynced(env):
    fake, t, market, make = env
    acc = make("Acc1", "k1")
    t.offset_ms = -10_000_000                          # đồng hồ máy lệch
    assert "availableBalance" in await acc.account()


async def test_bad_secret_is_rejected(env):
    fake, t, market, make = env
    acc = make("Acc1", "k1")
    acc._secret = "wrong"
    with pytest.raises(BinanceError) as e:
        await acc.account()
    assert e.value.code == -1022
    assert "wrong" not in repr(acc) and "k1" not in repr(acc)
