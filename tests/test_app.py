"""Chạy bot thật (bbb.app) với sàn Binance giả + Telegram giả: từng lệnh, từng nút như người dùng bấm."""
import asyncio
import json

import httpx
import pytest

from bbb import app
from tests.conftest import OWNER, _real_sleep

K1, K2 = "key-acc1-0123456789", "key-acc2-0123456789"


def kb_texts(tg):
    """Chữ trên các nút của tin gần nhất có bàn phím."""
    for m, p in reversed(tg.calls):
        kb = (p.get("reply_markup") or {}).get("inline_keyboard")
        if kb:
            return [b["text"] for row in kb for b in row]
    return []


async def run_until(coro_fn, cond, rounds=3000, secs=None):
    """Chạy 1 vòng lặp nền của bot cho tới khi cond() đúng (tối đa `rounds` lượt, ít nhất 0.5 giây thật)."""
    import time
    task = asyncio.create_task(coro_fn())
    end = time.monotonic() + (secs if secs is not None else (5 if rounds >= 3000 else 0.3))
    try:
        while True:
            if cond():
                for _ in range(200):          # để vòng lặp làm nốt phần ghi sổ + gửi tin của lượt này
                    await _real_sleep(0)
                return True
            if time.monotonic() > end:
                return cond()
            await _real_sleep(0.001)
    finally:
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass


# ---------------------------------------------------------------- ai được ra lệnh
async def test_help_and_unknown_command(bot):
    await bot.say("/help")
    assert "/buy" in bot.tg.last() and "/update" in bot.tg.last() and "/per" in bot.tg.last() and "/addkey" in bot.tg.last()
    assert "/channel" not in bot.tg.last() and "/unit" not in bot.tg.last() and "/stop" not in bot.tg.last()
    bot.tg.clear()
    await bot.say("/start")
    assert "/status" in bot.tg.last()


async def test_strangers_groups_and_old_messages_are_ignored(bot):
    await bot.say("/buy #eth 300 10 2", chat=777, user=777)
    await bot.say("/buy #eth 300 10 2", chat=-100123, user=OWNER, kind="supergroup")
    await bot.say("/buy #eth 300 10 2", chat=OWNER, user=777)
    await bot.say("/close", age=600)
    assert not bot.tg.sent("sendMessage") and not bot.tg.sent("sendRichMessage")
    assert "/fapi/v1/order" not in bot.fake.paths("POST")
    assert any("không phải chủ bot" in x for x in app.logs)
    await bot.press("cp:100", user=777)
    assert "không có quyền" in bot.tg.answers()[-1]


async def test_setup_mode_only_reports_chat_id(bot):
    app.cfg["bot_owner_id"] = ""
    await bot.say("/buy #eth 300 10 2", chat=555, user=555)
    assert "555" in bot.tg.last() and "OWNER_CHAT_ID" in bot.tg.last()
    assert "/fapi/v1/order" not in bot.fake.paths("POST")


# ---------------------------------------------------------------- API key qua Telegram
async def test_addkey_flow_validates_encrypts_and_never_logs(bot):
    bot.fake.add("key-acc3-abcdefghijkl", secret="secret-acc3-zyxwvutsrq", balance=250.0)
    await bot.say("/addkey")
    assert "Acc3" in bot.tg.last() and "API Key" in bot.tg.last()
    m1 = await bot.say("key-acc3-abcdefghijkl")
    assert "Secret Key" in bot.tg.last()
    m2 = await bot.say("secret-acc3-zyxwvutsrq")
    assert "✅ Đã lưu key" in bot.tg.last() and "250.00 USDT" in bot.tg.last() and "One-way" in bot.tg.last()
    assert m1 in bot.tg.deleted and m2 in bot.tg.deleted
    assert [c.name for c in app.clients] == ["Acc1", "Acc2", "Acc3"]
    raw = open(app.store._path, "rb").read()
    assert b"key-acc3" not in raw and b"secret-acc3" not in raw
    everything = "\n".join(app.logs) + "\n".join(bot.tg.texts())
    assert "key-acc3-abcdefghijkl" not in everything and "secret-acc3-zyxwvutsrq" not in everything
    await bot.say("/keys")
    assert "Acc3" in bot.tg.last() and "key-…ijkl" in bot.tg.last()
    await bot.say("/checkkey Acc3")
    assert "Futures" in bot.tg.last() and "250.00" in bot.tg.last()


async def test_addkey_refuses_bad_and_withdrawal_keys(bot):
    await bot.say("/addkey Bad")
    await bot.say("key-not-known-0123456789")
    await bot.say("whatever-secret-0123456789")
    assert "Binance không nhận key" in bot.tg.last() and "CHƯA được lưu" in bot.tg.last() and "IP" in bot.tg.last()
    bot.fake.add("key-wd-0123456789abcd", secret="s3cret-s3cret-s3cret").restrictions["enableWithdrawals"] = True
    await bot.say("/addkey Wd")
    await bot.say("key-wd-0123456789abcd")
    await bot.say("s3cret-s3cret-s3cret")
    assert "RÚT TIỀN" in bot.tg.last()
    assert app.store.names() == ["Acc1", "Acc2"]
    await bot.say("/addkey Acc1")
    assert "đã có" in bot.tg.last()
    await bot.say("/addkey x y z !")
    await bot.say("/addkey bad*name")
    assert "Tên chỉ gồm" in bot.tg.last()


async def test_a_key_is_never_logged_even_when_resent_after_a_refusal(bot):
    # Chuyện đã xảy ra trên demo: gửi nhầm cả "key=secret" làm API Key -> Binance từ chối -> gửi lại API Key
    # khi bot đã thoát /addkey -> key bị ghi vào log. Giờ: bot giữ /addkey để gửi lại, và key không bao giờ vào log.
    k64, s64 = "Ab3" * 21 + "x", "Zq9" * 21 + "y"
    bot.fake.add(k64, secret=s64)
    await bot.say("/addkey Demo1")
    await bot.say("bad" * 20 + "=" + "worse" * 12)               # 1 tin kiểu apikey=secret nhưng sai
    assert "Binance không nhận key" in bot.tg.last() and "Gửi lại API Key" in bot.tg.last()
    await bot.say(k64)                                         # vẫn đang /addkey: nhận là API Key
    assert "Giờ gửi Secret Key" in bot.tg.last()
    await bot.say(s64)
    assert "Đã lưu key" in bot.tg.last() and "Demo1" in app.store.names()
    await bot.say(k64)                                         # gửi nhầm key khi không /addkey: xoá, không ghi
    assert "trông giống API key" in bot.tg.last()
    await bot.say("/addkey Demo2")
    await bot.say(f"{k64}={s64}")                              # 1 tin kiểu BabyBB
    assert "Đã lưu key" in bot.tg.last() and "Demo2" in app.store.names()
    joined = "\n".join(app.logs)
    assert k64 not in joined and s64 not in joined and k64[:20] not in joined
    assert len(bot.tg.deleted) >= 5


async def test_setkey_delkey_and_cancel(bot):
    await bot.say("/setkey")
    assert "Cách dùng" in bot.tg.last()
    await bot.say("/setkey Nope")
    assert "Không có acc" in bot.tg.last()
    bot.fake.add("key-new1-0123456789ab", balance=50.0)
    await bot.say("/setkey Acc1")
    await bot.say("/cancel")
    assert "Đã huỷ" in bot.tg.last() and "key" not in app.live
    await bot.say("/setkey Acc1")
    await bot.say("key-new1-0123456789ab")
    await bot.say("s3cret-s3cret-s3cret")       # sai secret -> Binance từ chối, key cũ giữ nguyên
    assert "Binance không nhận key" in bot.tg.last()
    assert app.store.get("Acc1").api_key == K1
    await bot.say("/delkey Acc2")
    assert kb_texts(bot.tg) == ["Xoá", "Giữ lại"]
    await bot.press("del-cancel", mid=1)
    assert app.store.names() == ["Acc1", "Acc2"]
    await bot.say("/delkey Acc2")
    await bot.press("del:Acc2", mid=1)
    assert app.store.names() == ["Acc1"] and [c.name for c in app.clients] == ["Acc1"]
    assert "Đã xoá acc Acc2" in bot.tg.last()


async def test_typing_a_command_while_adding_a_key_cancels_it(bot):
    await bot.say("/addkey")
    await bot.say("/status")
    assert "key" not in app.live
    assert any("Đã huỷ thao tác thêm key" in t for t in bot.tg.texts())


# ---------------------------------------------------------------- vào lệnh
async def test_buy_opens_on_every_account_with_tp_sl_and_sends_status(bot):
    await bot.say("/buy #eth 300 10 2")
    for k in (K1, K2):
        p = bot.pos(k)
        # /lev auto + Cross: đòn bẩy đang có trên sàn (mặc định x20) đã đủ mở size -> giữ nguyên, không đổi (như BabyBB 1.39.1)
        assert p and abs(p["amt"] - 0.1) < 1e-9 and p["lev"] == 20
        tp, sl = bot.algo(k, "TAKE_PROFIT_MARKET"), bot.algo(k, "STOP_MARKET")
        assert len(tp) == 1 and len(sl) == 1 and tp[0]["closePosition"] and tp[0]["side"] == "SELL"
        assert float(tp[0]["triggerPrice"]) == 3300.0 and float(sl[0]["triggerPrice"]) == 2940.0
    texts = bot.tg.texts()
    head = next(t for t in texts if "[/buy] Long ETHUSDT" in t)
    assert "size 300 USDT" in head and "TP +10%" in head and "SL -2%" in head
    assert "✅ Acc1: Long ETHUSDT ~300.00 USDT" in head and "✅ Acc2: Long ETHUSDT" in head
    assert not [x for x in bot.fake.paths("POST") if x == "/fapi/v1/leverage"], "không đổi đòn bẩy khi không cần"
    assert bot.tg.sent("sendRichMessage"), "bảng /status phải được gửi ngay sau lệnh"
    assert "Long ETH" in bot.tg.last() and app.live["mid"]
    assert kb_texts(bot.tg) == ["Close Order", "Trailing Stop", "Edit TP & SL", "Order Template"]
    assert any("🛒 /buy ETH 300 10 2" in x for x in app.logs)


async def test_open_report_shows_size_when_exchange_returns_zero_avg_price(bot):
    bot.fake.zero_avg = True            # Binance Demo: "✅ demo1: Long BTCUSDT ~0.00 USDT"
    await bot.say("/buy #eth 300 10 2")
    head = next(t for t in bot.tg.texts() if "[/buy] Long ETHUSDT" in t)
    assert "✅ Acc1: Long ETHUSDT ~300.00 USDT" in head and "~0.00" not in head


async def test_listed_but_not_trading_coin_says_so(bot):
    await bot.say("/buy #truth 300 5 5")          # Binance Demo: TRUTHUSDT o PENDING_TRADING
    t = bot.tg.last()
    assert "TRUTHUSDT có trên Binance" in t and "PENDING_TRADING" in t and "Không tìm thấy" not in t
    assert bot.pos(K1, "TRUTHUSDT") is None


async def test_sell_and_leverage_modes(bot):
    await bot.say("/lev")
    assert "auto" in bot.tg.last()
    await bot.say("/lev 10")
    assert "x10" in bot.tg.last()
    await bot.say("/sell #eth 600 5 3")
    p = bot.pos(K1)
    assert abs(p["amt"] + 0.2) < 1e-9 and p["lev"] == 10
    assert float(bot.algo(K1, "TAKE_PROFIT_MARKET")[0]["triggerPrice"]) == 2850.0
    assert float(bot.algo(K1, "STOP_MARKET")[0]["triggerPrice"]) == 3090.0
    assert bot.algo(K1, "STOP_MARKET")[0]["side"] == "BUY"
    await bot.say("/lev max")
    assert "max" in bot.tg.last()
    await bot.say("/lev auto")
    assert "AUTO" in bot.tg.last()
    await bot.say("/lev 500")
    assert "Dùng: /lev auto" in bot.tg.last()


async def test_buy_auto_leverage_and_size_reduced_to_what_fits(bot):
    await bot.say("/buy #eth 30000 10 2")       # 1000 USDT: cần x32
    assert bot.pos(K1)["lev"] == 32 and abs(bot.pos(K1)["amt"] - 10) < 1e-9
    head = next(t for t in bot.tg.texts() if "[/buy]" in t)
    assert "x32" in head and "(chia 5 lệnh)" in head and "tool đã tự chia" in head


async def test_buyall_uses_max_leverage_and_splits_orders(bot):
    await bot.say("/buyall #eth 10 2")
    p = bot.pos(K1)
    assert p["lev"] == 100 and 16 < p["amt"] < 16.4
    head = next(t for t in bot.tg.texts() if "[/buyall]" in t)
    assert "MAX Long ETHUSDT" in head and "x100" in head and "toàn bộ vốn" in head and "(chia 9 lệnh)" in head
    assert len(bot.algo(K1)) == 2


async def test_sellall(bot):
    await bot.say("/sellall #eth 10 2")
    assert bot.pos(K1)["amt"] < -16 and bot.algo(K1, "STOP_MARKET")[0]["side"] == "BUY"


async def test_too_small_order_offers_open_minimum_button(bot):
    await bot.say("/buy #eth 10 10 2")
    t = next(t for t in bot.tg.texts() if "[/buy]" in t)
    assert "size quá nhỏ" in t and "Open Minimum Order" in t and "Gõ lại: /buy #eth" in t
    btn = next(p["reply_markup"]["inline_keyboard"][0][0] for m, p in bot.tg.calls
               if "Open Minimum" in json.dumps(p.get("reply_markup") or {}, ensure_ascii=False))
    assert bot.pos(K1) is None
    await bot.press(btn["callback_data"], mid=bot.tg.mid)
    assert bot.pos(K1) and bot.pos(K2) and abs(bot.pos(K1)["amt"] * 3000 - 21) < 0.01
    await bot.press(btn["callback_data"], mid=bot.tg.mid)       # bấm lần 2: nút đã hết tác dụng? (tin khác) — không vào trùng
    assert abs(bot.pos(K1)["amt"] * 3000 - 21) < 3.1 * 21


async def test_unknown_coin_and_no_balance(bot):
    await bot.say("/buy #nopecoin 300 10 2")
    assert "Không tìm thấy hợp đồng NOPECOINUSDT trên Binance" in bot.tg.last()
    await bot.say("/buy #eth 300 10 2")
    await bot.say("/buy #ethf 300 10 2")
    assert "ETHFI" in bot.tg.last() and "không tự chọn" in bot.tg.last()
    bot.fake.accounts[K2].balance = 0
    await bot.say("/close")
    await bot.refresh()
    bot.fake.accounts[K2].balance = 0
    await bot.refresh()
    bot.tg.clear()
    await bot.say("/buy #eth 300 10 2")
    t = next(t for t in bot.tg.texts() if "[/buy]" in t)
    assert "❌ Acc2: số dư = 0" in t and "✅ Acc1" in t and "ví USDⓈ-M Futures" in t


async def test_incomplete_order_asks_and_never_guesses(bot):
    await bot.say("/buy eth 1000")
    assert bot.pos(K1) is None and app.live.get("fill")
    assert "Điền" in " ".join(kb_texts(bot.tg))
    await bot.say("10 2")
    assert bot.pos(K1) and abs(bot.pos(K1)["amt"] * 3000 - 1000) < 3
    await bot.say("/close")
    await bot.say("/sell eth 1.000 5 3")
    assert app.live.get("fill") or "Sai cú pháp" in bot.tg.last()
    assert bot.pos(K1) is None
    await bot.say("huỷ")
    assert "fill" not in app.live
    await bot.say("/buy")
    assert "Dùng: /buy #coin size tp sl" in bot.tg.last() or app.live.get("fill")


async def test_network_drop_after_order_does_not_double_enter(bot):
    bot.fake.drop_after_order = 1
    await bot.say("/buy #eth 300 10 2")
    assert abs(bot.pos(K1)["amt"] - 0.1) < 1e-9 and abs(bot.pos(K2)["amt"] - 0.1) < 1e-9
    assert len(bot.fake.accounts[K1].orders) + len(bot.fake.accounts[K2].orders) == 2


async def test_exchange_busy_errors_are_resent_without_double_entry(bot):
    # BabyBB 1.39.9: lỗi tạm thời (quá tải, quá tốc độ, 5xx) -> tự gửi lại đúng lệnh đó
    bot.fake.fail_next += [("POST", "/fapi/v1/order", (-1008, "Server is currently overloaded with other requests.", 503)),
                           ("POST", "/fapi/v1/order", (-1003, "Too many requests.", 429))]
    await bot.say("/buy #eth 300 10 2")
    assert abs(bot.pos(K1)["amt"] - 0.1) < 1e-9 and abs(bot.pos(K2)["amt"] - 0.1) < 1e-9
    assert "❌" not in next(t for t in bot.tg.texts() if "[/buy]" in t)


async def test_unknown_execution_status_is_checked_before_resending(bot):
    # -1007: Binance không rõ lệnh đã chạy chưa -> hỏi lại theo mã lệnh, thấy đã vào thì KHÔNG gửi lệnh mới
    bot.fake.unknown_after_order = 2
    await bot.say("/buy #eth 300 10 2")
    assert abs(bot.pos(K1)["amt"] - 0.1) < 1e-9 and abs(bot.pos(K2)["amt"] - 0.1) < 1e-9
    assert len(bot.fake.accounts[K1].orders) + len(bot.fake.accounts[K2].orders) == 2


async def test_order_whose_fate_cannot_be_checked_is_reported_later(bot):
    bot.fake.drop_after_order = 1
    boom = httpx.ConnectError("fake: mất mạng")
    bot.fake.fail_next += [("GET", "/fapi/v1/order", boom)] * 2
    await bot.say("/buy #eth 300 10 2")
    head = next(t for t in bot.tg.texts() if "[/buy]" in t)
    assert "KHÔNG CHẮC" in head and "Xem /status trước khi gửi lại" in head
    await bot.drain()
    assert any("thực ra ĐÃ vào" in t for t in bot.tg.texts()), "hỏi lại được thì phải báo kết quả thật"
    assert len(bot.fake.accounts[K1].orders) + len(bot.fake.accounts[K2].orders) == 2, "không được vào gấp đôi"


async def test_partial_fill_is_topped_up_at_most_twice(bot):
    # BabyBB 1.39.9: khớp thiếu (sổ lệnh mỏng / bảo vệ giá) -> tự gửi bù tối đa 2 lần, báo số thật
    bot.fake.thin = [0.5, 1.0]
    await bot.say("/buy #eth 300 10 2")
    p = [bot.pos(K1), bot.pos(K2)]
    assert sum(abs(x["amt"]) for x in p) == pytest.approx(0.2)
    head = next(t for t in bot.tg.texts() if "[/buy]" in t)
    assert "gửi bù 1 lần, đủ size" in head
    await bot.say("/close")
    bot.fake.thin = [0.5, 0.5, 0.5, 0.5, 0.5, 0.5]
    await bot.say("/sell #eth 300 10 2")
    head = next(t for t in reversed(bot.tg.texts()) if "[/sell]" in t)
    assert "chỉ khớp" in head and "sau 2 lần gửi bù" in head


async def test_leverage_bracket_rejection_lowers_leverage_and_resends(bot):
    # BabyBB 1.39.7: vượt trần bậc đòn bẩy -> tự hạ đòn bẩy rồi gửi lại
    for k in (K1, K2):
        bot.fake.accounts[k].balance = 5000.0
    await bot.refresh()
    await bot.say("/lev 100")
    app.risk_tiers["ETHUSDT"] = [(100, 5000000.0)]          # bảng bậc trong máy đã cũ: tưởng x100 mở được 60000
    await bot.say("/buy #eth 60000 10 2")
    p = bot.pos(K1)
    assert p and p["lev"] == 50 and abs(p["amt"] - 20) < 1e-9
    head = next(t for t in bot.tg.texts() if "[/buy]" in t)
    assert "❌" not in head and "x50" in head and "giảm size" not in head


async def test_quantity_above_exchange_max_is_split_smaller(bot):
    await bot.say("/buy #eth 300 10 2")                       # nạp thông số coin
    app.instruments["ETHUSDT"]["maxmkt"] = app.D("100")        # thông số trong máy cũ: tưởng 1 lệnh được 100 ETH
    bot.tg.clear()
    await bot.say("/buy #eth 9000 10 2")
    assert abs(bot.pos(K1)["amt"] - 3.1) < 1e-9
    assert "chia" in next(t for t in bot.tg.texts() if "[/buy]" in t)


async def test_lev_max_lists_isolated_coins(bot):
    bot.fake.margin[(K1, "ETHUSDT")] = "ISOLATED"
    await bot.say("/lev max")
    assert "Isolated" in bot.tg.last() and "Acc1: ETH" in bot.tg.last()
    bot.fake.margin.clear()
    await bot.say("/lev max")
    assert "Cross Margin ở mọi coin" in bot.tg.last()


async def test_close_is_resent_on_a_busy_exchange(bot):
    await opened(bot)
    bot.fake.fail_next.append(("POST", "/fapi/v1/order", (None, "Service Unavailable.", 503)))
    await bot.say("/close")
    assert bot.pos(K1) is None and bot.pos(K2) is None


class FakeWs:
    """Kết nối WebSocket giả: chuyển lệnh sang sàn giả như REST (cùng ký, cùng tham số)."""
    def __init__(self, bot, c, lose=0):
        self.bot, self.c, self.lose, self.sent = bot, c, lose, 0
        self.rt, self.warm, self.warmc, self.warm0, self.warmc0, self.reconn = [], [], [], None, None, 0

    def ready(self):
        return True

    async def order(self, params):
        from bbb.binance import build_query, sign
        self.sent += 1
        params = self.c.ws_params(params, app.time_offset)       # như WsTrade._call: ký từng yêu cầu
        acc = self.bot.fake.accounts[params["apiKey"]]
        payload = "&".join(f"{k}={params[k]}" for k in sorted(params) if k != "signature")
        assert sign(acc.secret, payload) == params["signature"], "chữ ký WebSocket sai"
        raw = {k: v for k, v in params.items() if k not in ("apiKey", "timestamp", "recvWindow", "signature")}
        url = httpx.URL("https://fapi.binance.com/fapi/v1/order").copy_with(
            query=build_query(raw, acc.secret, params["timestamp"]).encode())
        resp = self.bot.fake.handle(httpx.Request("POST", url, headers={"X-MBX-APIKEY": params["apiKey"]}))
        if self.lose:
            self.lose -= 1
            raise app.WsFail(True)              # sàn đã nhận nhưng không thấy trả lời
        j = json.loads(resp.content)
        return {"status": 200, "result": j} if resp.status_code == 200 else {"status": resp.status_code, "error": j}


async def test_orders_go_over_websocket_and_never_double_on_a_lost_reply(bot):
    app.cfg["ws_orders"] = True
    ws = {c.name: FakeWs(bot, c, lose=1 if c.name == "Acc1" else 0) for c in app.clients}
    app.ws_trade.update(ws)
    await bot.say("/buy #eth 300 10 2")
    assert abs(bot.pos(K1)["amt"] - 0.1) < 1e-9 and abs(bot.pos(K2)["amt"] - 0.1) < 1e-9
    assert len(bot.fake.accounts[K1].orders) == 1, "WebSocket mất trả lời: phải hỏi lại, không vào gấp đôi"
    assert ws["Acc2"].sent == 1 and app.order_stat.get("ws", 0) >= 1
    await bot.say("/close")
    assert bot.pos(K1) is None and bot.pos(K2) is None and ws["Acc2"].sent == 2
    app.ws_trade.clear()


async def test_hedge_mode_account(bot):
    bot.fake.accounts[K1].hedge = True
    await bot.say("/buy #eth 300 10 2")
    assert bot.pos(K1, ps="LONG") and bot.pos(K2)
    tp = bot.algo(K1, "TAKE_PROFIT_MARKET")[0]
    assert tp["positionSide"] == "LONG" and tp["side"] == "SELL"
    await bot.refresh()
    await bot.say("/close")
    assert bot.pos(K1, ps="LONG") is None and bot.pos(K2) is None


# ---------------------------------------------------------------- đóng lệnh
async def test_close_all_reports_real_fee_and_pnl(bot):
    await bot.say("/buy #eth 3000 10 2")
    bot.fake.prices["ETHUSDT"] = 3030.0
    await bot.refresh()
    bot.tg.clear()
    await bot.say("/close")
    assert bot.pos(K1) is None and bot.pos(K2) is None
    assert not bot.algo(K1) and not bot.algo(K2)
    t = bot.tg.last()
    assert "Đã đóng 2/2 position" in t and "3000.00 → 3030.00" in t
    # 1 ETH: lãi 30, phí mở 1.5 + phí đóng 1.515
    assert "+26.9" in t and "ước tính" not in t
    await bot.say("/close")
    assert "Không có position nào đang mở" in bot.tg.last()


async def test_close_one_coin_and_refuse_ambiguous(bot):
    await bot.say("/buy #eth 300 10 2")
    await bot.say("/buy #ethfi 100 10 2")
    await bot.refresh()
    await bot.say("/close 50")
    assert "Chưa đóng gì cả" in bot.tg.last() and bot.pos(K1)
    await bot.say("/close #btc")
    assert "Không có position BTC" in bot.tg.last() and "ETH" in bot.tg.last()
    await bot.say("/close #ethfi")
    assert bot.pos(K1, "ETHFIUSDT") is None and bot.pos(K1) is not None
    await bot.say("/close all")
    assert bot.pos(K1) is None


async def test_leftover_tp_sl_are_removed_when_exchange_keeps_them(bot):
    bot.fake.auto_cancel = False
    await bot.say("/buy #eth 300 10 2")
    assert len(bot.algo(K1)) == 2
    await bot.refresh()
    await bot.say("/close")
    assert bot.pos(K1) is None and not bot.algo(K1) and not bot.algo(K2)


# ---------------------------------------------------------------- /status và các nút bên dưới
async def opened(bot, cmd="/buy #eth 3000 10 2"):
    await bot.say(cmd)
    await bot.refresh()
    bot.tg.clear()


async def test_status_message_and_single_call_polling(bot):
    await opened(bot)
    await bot.say("/status")
    t = bot.tg.last()
    assert "Long ETH" in t and "x20" in t and "Fee" in t and "ĐANG CHẠY" not in t and "TP" in t
    n = len(bot.fake.calls)
    await bot.refresh()
    assert [p for _, p, _ in bot.fake.calls[n:]] == ["/fapi/v3/account"] * 2, "mỗi vòng chỉ 1 lần gọi cho mỗi acc"
    p = app.status["Acc1"]["positions"][0]
    assert p["avg"] == 3000.0 and float(p["tp"]) == 3300.0 and float(p["sl"]) == 2940.0 and abs(p["fee"] - 1.5) < 1e-6
    assert app.status["Acc1"]["equity"] is not None


async def test_status_without_positions_or_accounts(bot):
    await bot.say("/status")
    assert "No Position" in bot.tg.last() and "Avai 1000.00" in bot.tg.last()
    assert kb_texts(bot.tg) == []


async def test_plain_text_fallback_when_rich_messages_are_unavailable(bot):
    bot.tg.rich = False
    await opened(bot)
    await bot.say("/status")
    assert "Acc1: Long ETHUSDT x20" in bot.tg.last() and "Tổng uPnL" in bot.tg.last()
    await bot.say("/help")
    assert "📖 Các lệnh" in bot.tg.last()


async def test_close_order_buttons_partial_and_full(bot):
    await opened(bot)
    await bot.say("/status")
    await bot.press("m:close")
    assert kb_texts(bot.tg)[:7] == ["▾ Close Order", "10%", "30%", "50%", "70%", "100%", "Close Custom Size"]
    await bot.press("cp:50")
    assert abs(bot.pos(K1)["amt"] - 0.5) < 1e-9 and abs(bot.pos(K2)["amt"] - 0.5) < 1e-9
    assert any("Đã đóng 50% ETH trên 2/2 acc" in t for t in bot.tg.texts())
    assert len(bot.algo(K1)) == 2, "đóng một phần: TP / SL vẫn giữ"
    await bot.refresh()
    await bot.press("m:close")
    await bot.press("cp:100")
    assert bot.pos(K1) is None and any("Đã đóng 2/2 position" in t for t in bot.tg.texts())
    await bot.press("cp:100", mid=1)
    assert "đã cũ" in bot.tg.answers()[-1]


async def test_close_custom_size_in_usdt(bot):
    await opened(bot)
    await bot.say("/status")
    await bot.press("m:close")
    await bot.press("cc")
    assert "Close Custom Size" in bot.tg.last() and "6000.00" in bot.tg.last()
    await bot.say("1.500")
    assert "1.500" in bot.tg.last() and abs(bot.pos(K1)["amt"] - 1) < 1e-9, "1.500 không rõ nghĩa: hỏi lại, không đoán"
    await bot.say("1500")
    assert abs(bot.pos(K1)["amt"] - 0.75) < 1e-9 and abs(bot.pos(K2)["amt"] - 0.75) < 1e-9
    assert any("Đã đóng ~1500.00 USDT ETH" in t for t in bot.tg.texts())
    await bot.refresh()
    await bot.press("m:close")
    await bot.press("cc")
    await bot.say("999999")
    assert "lớn hơn tổng position" in bot.tg.last()


async def test_edit_tp_and_sl_buttons(bot):
    await opened(bot)
    await bot.say("/status")
    await bot.press("m:tpsl")
    assert kb_texts(bot.tg) == ["▾ Edit TP & SL", "✏️ Enter custom TP-SL", "Edit TP", "Edit SL"]
    await bot.press("m:tp")
    assert "5%" in kb_texts(bot.tg) and "Remove TP" in kb_texts(bot.tg)
    await bot.press("tp:5")
    assert float(bot.algo(K1, "TAKE_PROFIT_MARKET")[0]["triggerPrice"]) == 3150.0
    assert float(bot.algo(K1, "STOP_MARKET")[0]["triggerPrice"]) == 2940.0
    assert any("🎯 TP = 5% từ entry" in t and "✅ Acc1: Long ETH — TP 3150.00" in t for t in bot.tg.texts())
    await bot.press("m:sl")
    await bot.press("sl:1")
    assert float(bot.algo(K2, "STOP_MARKET")[0]["triggerPrice"]) == 2970.0
    await bot.press("m:tp")
    await bot.press("tp:0")
    assert not bot.algo(K1, "TAKE_PROFIT_MARKET") and len(bot.algo(K1, "STOP_MARKET")) == 1
    await bot.refresh()
    assert not app.status["Acc1"]["positions"][0]["tp"]


async def test_a_level_already_crossed_is_refused_and_old_sl_is_kept(bot):
    await opened(bot)
    bot.fake.prices["ETHUSDT"] = 2960.0          # giá đã dưới entry 1.33%
    await bot.refresh()
    await bot.say("/status")
    await bot.press("m:tpsl")
    await bot.press("m:sl")
    await bot.press("sl:1")                       # SL 2970 > giá 2960: sẽ khớp ngay
    assert float(bot.algo(K1, "STOP_MARKET")[0]["triggerPrice"]) == 2940.0, "SL cũ phải còn nguyên"
    assert any("❌ Acc1" in t and "thấp hơn giá hiện tại" in t for t in bot.tg.texts())


async def test_custom_tp_sl(bot):
    await opened(bot)
    await bot.say("/status")
    await bot.press("m:tpsl")
    await bot.press("ctp")
    assert "Custom TP-SL" in bot.tg.last()
    await bot.say("abc")
    assert "Sai định dạng" in bot.tg.last()
    await bot.say("50 -5")
    assert float(bot.algo(K1, "TAKE_PROFIT_MARKET")[0]["triggerPrice"]) == 4500.0
    assert float(bot.algo(K1, "STOP_MARKET")[0]["triggerPrice"]) == 2850.0
    bot.fake.prices["ETHUSDT"] = 3200.0
    await bot.refresh()
    await bot.press("m:tpsl")
    await bot.press("ctp")
    await bot.say("50 +5")                        # SL lời: entry + 5% = 3150 < giá 3200 -> hợp lệ
    assert float(bot.algo(K2, "STOP_MARKET")[0]["triggerPrice"]) == 3150.0
    await bot.press("m:tpsl")
    await bot.press("ctp")
    await bot.say("5 1")                          # TP +5% = 3150 đã bị vượt -> hỏi trước khi khớp ngay
    assert "KHỚP LỆNH NGAY" in "".join(bot.tg.texts()[-2:]) or "khớp lệnh ngay" in bot.tg.last()
    await bot.press("ctpno", mid=bot.tg.mid)
    assert bot.pos(K1) is not None
    await bot.press("m:tpsl")
    await bot.press("ctp")
    await bot.say("5 1")
    await bot.press("ctpok", mid=bot.tg.mid)
    assert bot.pos(K1) is None and bot.pos(K2) is None


async def test_trailing_stop_on_exchange_and_removal(bot):
    await opened(bot, "/buy #eth 3000 0 2")
    await bot.say("/status")
    await bot.press("m:trail")
    assert kb_texts(bot.tg)[:7] == ["▾ Trailing Stop", "✏️ Custom Trailing (Callback · Size · Activation)", "1%", "2%", "3%", "5%", "10%"]
    await bot.press("tr:3")
    tr = bot.algo(K1, "TRAILING_STOP_MARKET")
    assert len(tr) == 1 and tr[0]["callbackRate"] == "3" and float(tr[0]["quantity"]) == 1.0 and tr[0]["side"] == "SELL"
    assert any("Trailing Stop 3%" in t and "đặt trên sàn" in t and "✅ Acc1" in t for t in bot.tg.texts())
    await bot.refresh()
    assert app.status["Acc1"]["positions"][0]["ts"] == "3"
    await bot.say("/status")
    assert "🧵 Trailing 3%" in bot.tg.last()
    await bot.press("m:trail")
    assert "Remove Trailing" in kb_texts(bot.tg)
    await bot.press("tr:5")                       # trailing mới thay trailing cũ
    assert [o["callbackRate"] for o in bot.algo(K1, "TRAILING_STOP_MARKET")] == ["5"]
    await bot.refresh()
    await bot.press("m:trail")
    await bot.press("tr:0")
    assert not bot.algo(K1, "TRAILING_STOP_MARKET") and len(bot.algo(K1, "STOP_MARKET")) == 1
    assert any("Đã gỡ Trailing Stop ETH" in t for t in bot.tg.texts())


async def test_trailing_asks_about_existing_tp(bot):
    await opened(bot)
    await bot.say("/status")
    await bot.press("m:trail")
    await bot.press("tr:2")
    assert "Gỡ TP" in " ".join(kb_texts(bot.tg)) and not bot.algo(K1, "TRAILING_STOP_MARKET")
    await bot.press("trtp:1", mid=bot.tg.mid)
    assert not bot.algo(K1, "TAKE_PROFIT_MARKET") and len(bot.algo(K1, "TRAILING_STOP_MARKET")) == 1
    assert len(bot.algo(K1, "STOP_MARKET")) == 1


async def test_custom_trailing_partial_size_is_tracked_by_the_bot(bot):
    await opened(bot, "/buy #eth 3000 0 2")
    await bot.say("/status")
    await bot.press("m:trail")
    await bot.press("ctr")
    assert "Callback%" in bot.tg.last()
    await bot.say("3 3000 3100")                  # hồi 3%, đóng 3000 USDT (mỗi acc 0.5 ETH), kích hoạt ở 3100
    plans = app.cfg["plans"]
    assert set(plans) == {"trail:Acc1:ETHUSDT", "trail:Acc2:ETHUSDT"} and plans["trail:Acc1:ETHUSDT"]["qty"] == "0.5"
    assert not bot.algo(K1, "TRAILING_STOP_MARKET")
    bot.fake.prices["ETHUSDT"] = 3200.0
    await bot.refresh()
    assert not await run_until(app.plan_loop, lambda: abs(bot.pos(K1)["amt"] - 1) > 1e-9, rounds=300)
    assert plans["trail:Acc1:ETHUSDT"]["on"] and plans["trail:Acc1:ETHUSDT"]["peak"] == 3200.0
    bot.fake.prices["ETHUSDT"] = 3100.0           # hồi 3.1% từ đỉnh
    await bot.refresh()
    assert await run_until(app.plan_loop, lambda: abs(bot.pos(K1)["amt"] - 0.5) < 1e-9 and abs(bot.pos(K2)["amt"] - 0.5) < 1e-9)
    await bot.drain()
    assert not app.cfg["plans"] and any("Trailing Stop 3%" in t and "đã chốt" in t for t in bot.tg.texts())


async def test_trailing_rate_binance_cannot_take_is_tracked_by_the_bot(bot):
    await opened(bot, "/buy #eth 3000 0 2")
    await bot.say("/status")
    await bot.press("m:trail")
    await bot.press("ctr")
    await bot.say("25")
    assert not bot.algo(K1, "TRAILING_STOP_MARKET") and app.cfg["plans"]["trail:Acc1:ETHUSDT"]["qty"] == "1"
    assert "tool tự theo dõi" in bot.tg.last()


# ---------------------------------------------------------------- Order Template
async def test_order_template_tp_v1_and_v2(bot):
    await opened(bot)
    await bot.say("/status")
    await bot.press("m:tpl")
    assert "Order Template" in bot.tg.last()
    assert kb_texts(bot.tg)[:3] == ["🧑🏻‍🤝‍🧑🏻TP v1", "🧑🏻‍🤝‍🧑🏻TP v2", "Part-TP v1"]
    await bot.press("tpl:v1")
    assert float(bot.algo(K1, "TAKE_PROFIT_MARKET")[0]["triggerPrice"]) == 3090.0    # Acc1: +3%
    assert float(bot.algo(K2, "TAKE_PROFIT_MARKET")[0]["triggerPrice"]) == 3150.0    # Acc2: +5%
    assert float(bot.algo(K2, "STOP_MARKET")[0]["triggerPrice"]) == 2940.0
    await bot.refresh()
    await bot.press("m:tpl")
    await bot.press("tpl:v2")                     # Acc2: SL = entry, chưa đặt được vì giá chưa vượt -> chờ
    assert float(bot.algo(K2, "STOP_MARKET")[0]["triggerPrice"]) == 2940.0
    assert app.cfg["plans"]["Acc2:ETHUSDT"]["type"] == "slwait"
    bot.fake.prices["ETHUSDT"] = 3020.0
    await bot.refresh()
    assert await run_until(app.plan_loop, lambda: float(bot.algo(K2, "STOP_MARKET")[0]["triggerPrice"]) == 3000.0)
    await bot.drain()
    assert "Acc2:ETHUSDT" not in app.cfg["plans"]
    assert any("dời SL lời" in t for t in bot.tg.texts())


async def test_order_template_part_tp_takes_profit_in_steps(bot):
    await opened(bot)
    await bot.say("/status")
    await bot.press("m:tpl")
    await bot.press("tpl:p1")
    assert not bot.algo(K1, "TAKE_PROFIT_MARKET") and float(bot.algo(K1, "STOP_MARKET")[0]["triggerPrice"]) == 2940.0
    assert app.cfg["plans"]["Acc1:ETHUSDT"]["type"] == "ptp"
    bot.fake.prices["ETHUSDT"] = 3095.0           # +3.17%: mốc 1 = chốt 30%, SL giữ −2%
    await bot.refresh()
    assert await run_until(app.plan_loop, lambda: abs(bot.pos(K1)["amt"] - 0.7) < 1e-9 and abs(bot.pos(K2)["amt"] - 0.7) < 1e-9)
    await bot.drain()
    assert app.cfg["plans"]["Acc1:ETHUSDT"]["step"] == 1
    assert any("Part-TP v1" in t and "+3%" in t for t in bot.tg.texts())
    bot.fake.prices["ETHUSDT"] = 3155.0           # +5.17%: mốc 2 = chốt 30% phần còn lại, SL về entry
    await bot.refresh()
    assert await run_until(app.plan_loop, lambda: abs(bot.pos(K1)["amt"] - 0.49) < 1e-9
                           and float(bot.algo(K1, "STOP_MARKET")[0]["triggerPrice"]) == 3000.0)
    await bot.drain()
    await bot.refresh()
    await bot.say("/status")
    await bot.press("m:tpl")
    await bot.press("tpl:x")
    assert not app.cfg["plans"] and any("Đã huỷ template" in t for t in bot.tg.texts())


async def test_template_that_would_fill_now_asks_first(bot):
    await opened(bot)
    bot.fake.prices["ETHUSDT"] = 3100.0           # đã vượt TP +3% của Acc1
    await bot.refresh()
    await bot.say("/status")
    await bot.press("m:tpl")
    await bot.press("tpl:v1")
    assert "KHỚP LỆNH NGAY" in bot.tg.last() and bot.pos(K1) is not None
    await bot.press("tplok", mid=bot.tg.mid)
    assert bot.pos(K1) is None and bot.pos(K2) is not None
    assert float(bot.algo(K2, "TAKE_PROFIT_MARKET")[0]["triggerPrice"]) == 3150.0


# ---------------------------------------------------------------- bot tự báo khi position bị đóng trên sàn
async def watch(bot, text):
    await bot.refresh()                           # bot thấy position giảm / mất
    assert app.close_events
    for e in app.close_events:
        e["t"] -= 5                               # bot chờ 3 giây để gom các acc cùng đóng
    ok = await run_until(app.close_watch_loop, lambda: any(text in t for t in bot.tg.texts()))
    await bot.drain()
    return ok


async def test_reports_take_profit_hit_on_the_exchange(bot):
    await opened(bot)
    bot.fake.prices["ETHUSDT"] = 3300.0
    bot.fake.trigger(K1, "TAKE_PROFIT_MARKET")
    bot.fake.trigger(K2, "TAKE_PROFIT_MARKET")
    assert await watch(bot, "🏁 TP — Long ETH đã đóng (2 acc)"), bot.tg.texts()
    t = next(t for t in bot.tg.texts() if "🏁 TP" in t)
    assert "3000.00 → 3300.00" in t and "+296.8" in t        # 300 − phí mở 1.5 − phí đóng 1.65
    assert app.cfg["realized"]["n"] == 1


async def test_reports_stop_loss_manual_close_and_liquidation(bot):
    await opened(bot)
    bot.fake.prices["ETHUSDT"] = 2940.0
    bot.fake.trigger(K1, "STOP_MARKET")
    bot.fake.manual_close(K2, "ETHUSDT")
    assert await watch(bot, "đã đóng (2 acc)"), bot.tg.texts()
    t = next(t for t in bot.tg.texts() if "đã đóng (2 acc)" in t)
    assert "💀 SL" in t and "✋ Đóng tay" in t
    bot.fake.prices["ETHUSDT"] = 3000.0
    await opened(bot, "/sell #eth 3000 10 2")
    bot.fake.manual_close(K1, "ETHUSDT", cid="autoclose-1700000000")
    assert await watch(bot, "☠️ Thanh lý — Short ETH đã đóng (1 acc)"), bot.tg.texts()


async def test_reports_trailing_stop_hit_and_ignores_bots_own_closes(bot):
    await opened(bot, "/buy #eth 3000 0 2")
    await bot.say("/status")
    await bot.press("m:trail")
    await bot.press("tr:3")
    await bot.refresh()
    bot.tg.clear()
    bot.fake.trigger(K1, "TRAILING_STOP_MARKET")
    assert await watch(bot, "🧵 Trailing Stop — Long ETH đã đóng (1 acc)"), bot.tg.texts()
    bot.tg.clear()
    await bot.say("/close")                       # bot tự đóng: chỉ có tin của /close, close watch không báo lại
    await bot.refresh()
    assert not await run_until(app.close_watch_loop, lambda: any("Đóng tay" in t or "Tool" in t for t in bot.tg.texts()), rounds=400)


async def test_bots_own_close_is_not_reported_twice_when_order_history_is_late(bot):
    # BabyBB 1.42.0: lịch sử lệnh chưa kịp có lệnh đóng của tool -> chờ (tới ~20 giây) chứ không báo trùng "?"
    await opened(bot)
    bot.tg.clear()
    await bot.say("/close")
    n = app.cfg["realized"]["n"]
    app.own_orders.clear()                        # chỉ còn cách nhận ra qua clientOrderId bbb-... trong lịch sử lệnh
    bot.fake.orders_lag = 8                       # ~16 giây đầu Binance chưa trả lịch sử lệnh
    await bot.refresh()
    assert app.close_events
    for e in app.close_events:
        e["t"] -= 5
    assert not await run_until(app.close_watch_loop, lambda: any("đã đóng (" in t and "/close" not in t
                                                                 for t in bot.tg.texts()[1:]), rounds=400)
    assert not any("?" in t.split("\n")[0] for t in bot.tg.texts()), bot.tg.texts()
    assert app.cfg["realized"]["n"] == n and not app.close_events


async def test_close_before_the_bot_restarted_is_not_reported_again(bot):
    # SL khớp, bot cũ đã báo rồi khởi động lại (vd. tự cập nhật); vài giây sau đóng tay -> chỉ báo lệnh đóng tay
    await opened(bot)
    bot.fake.prices["ETHUSDT"] = 2940.0
    bot.fake.trigger(K1, "STOP_MARKET")
    bot.fake.trigger(K2, "STOP_MARKET")
    await bot.refresh()
    app.close_events.clear()
    bot.fake.prices["ETHUSDT"] = 3000.0
    await opened(bot, "/buy #eth 3000 10 2")      # vào lại cùng coin trên Acc1
    await _real_sleep(0.01)
    app._watch_boot = __import__("time").time()
    await _real_sleep(0.01)
    bot.fake.manual_close(K1, "ETHUSDT")
    assert await watch(bot, "✋ Đóng tay — Long ETH đã đóng (1 acc)"), bot.tg.texts()
    assert not any("💀 SL" in t for t in bot.tg.texts())


async def test_close_reason_still_unknown_after_20s_says_so(bot):
    await opened(bot)
    bot.fake.manual_close(K1, "ETHUSDT")
    bot.fake.orders_lag = 10 ** 6
    assert await watch(bot, "❔ Chưa rõ lý do — Long ETH đã đóng (1 acc)"), bot.tg.texts()
    assert not any(t.startswith("? ") or "\n? " in t for t in bot.tg.texts())


# ---------------------------------------------------------------- /per, /setting, /debug
async def test_per_and_position_history(bot):
    await opened(bot)
    bot.fake.prices["ETHUSDT"] = 3300.0
    bot.fake.trigger(K1, "TAKE_PROFIT_MARKET")
    bot.fake.manual_close(K2, "ETHUSDT")
    await bot.refresh()
    app.close_events.clear()
    bot.tg.clear()
    await bot.say("/per")
    t = "\n".join(bot.tg.texts())
    assert "1 day" in t and "Acc1" in t and "296.8" in t, t
    mid = bot.tg.mid
    for kind, label in (("w", "This week"), ("m", "This Month")):
        await bot.press(f"pf:{kind}", mid=mid)
        assert label in bot.tg.last()
    await bot.press("ph", mid=mid)
    t = bot.tg.last()
    assert "Position History" in t and "Long ETH" in t and "🏁 TP" in t and "✋ Đóng tay" in t and "593.7" in t, t
    key = next(b["button"]["callback_data"] for b in _walk(json.loads(t)) if isinstance(b, dict) and b.get("type") == "button")
    await bot.press(key, mid=mid)
    t = bot.tg.last()
    assert "Entry 3000.00" in t and "Close 3300.00" in t and "ROI" in t


async def test_resetper_counts_only_closes_after_reset_and_can_be_undone(bot):
    import os
    import re
    import time
    await opened(bot)
    bot.fake.prices["ETHUSDT"] = 3300.0
    bot.fake.trigger(K1, "TAKE_PROFIT_MARKET")
    bot.fake.manual_close(K2, "ETHUSDT")
    await bot.refresh()
    app.close_events.clear()
    with open(app.BAL_LOG, "w", encoding="utf-8") as f:
        f.write(f"{time.time() - 3600:.0f},1000.0000\n")
    app.load_balance_log()

    async def total(kind="m"):
        app._per_cache.clear()
        return int(re.search(r"Tổng: (\d+) lệnh", (await app.per_build(kind))[0]).group(1))

    def go_button():
        kb = bot.tg.sent("sendMessage")[-1]["reply_markup"]["inline_keyboard"]
        return next(b["callback_data"] for row in kb for b in row if b["callback_data"].startswith("pr:go:"))
    assert await total() == 2
    time.sleep(0.01)
    await bot.say("/resetper")
    assert "Reset /per" in bot.tg.last() and not app.per_from(), "chỉ hỏi, chưa reset"
    await bot.press("pr:x", mid=bot.tg.mid)
    assert "Đã huỷ" in bot.tg.last() and not app.per_from()
    await bot.say("/resetper")
    go, mid = go_button(), bot.tg.mid
    await bot.press(go, mid=mid)
    pf = app.per_from()
    assert pf and "Đã reset /per" in "\n".join(bot.tg.texts())
    bk = app.cfg["per_resets"][-1]["backup"]
    with open(os.path.join(app.DATA_DIR, bk), encoding="utf-8") as f:
        assert f.read().endswith(",1000.0000\n"), "lich su balance truoc reset duoc sao luu"
    await bot.press(go, mid=mid)                     # bam lan 2: khong reset them
    assert app.per_from() == pf and len(app.cfg["per_resets"]) == 1
    assert [await total(k) for k in "dwm"] == [0, 0, 0]
    assert "reset /per" in (await app.per_build("h"))[0]
    assert "từ reset" in (await app.per_build("m"))[0]
    time.sleep(0.01)
    await opened(bot)                                # lenh moi sau reset duoc tinh
    bot.fake.manual_close(K1, "ETHUSDT")
    await bot.refresh()
    assert await total("d") == 1 and await total("m") == 1
    await bot.say("/resetper")
    await bot.press("pr:undo", mid=bot.tg.mid)
    assert "Đã bỏ lần reset" in bot.tg.last() and not app.per_from() and not app.cfg["per_resets"]
    assert await total() == 3
    saved = json.load(open(app.CONFIG_PATH, encoding="utf-8"))
    assert not saved.get("per_from") and saved.get("per_resets") == []


async def test_rename_changes_the_name_everywhere(bot):
    import re
    await opened(bot)
    await app.apply_template("p1", "ETHUSDT")              # Order Template theo ten acc
    await bot.refresh()
    app.tpsl_snap()
    app.own_orders.add(("Acc1", "ETHUSDT:1")); app._watch_seen.add(("Acc1", "x"))
    assert any(k.startswith("Acc1:") for k in app.cfg["plans"]) and any(k.startswith("Acc1:") for k in app.cfg.get("tpsl_live") or {})

    def go_button():
        kb = bot.tg.sent("sendMessage")[-1]["reply_markup"]["inline_keyboard"]
        return next(b["callback_data"] for row in kb for b in row if b["callback_data"].startswith("rn:go:"))
    await bot.say("/rename")
    assert "Cách dùng" in bot.tg.last() and "Acc1, Acc2" in bot.tg.last()
    for bad, why in (("/rename nope sub1", "Không có acc"), ("/rename Acc1 acc2", "đã có acc khác"),
                     ("/rename Acc1 a.b", "Tên mới chỉ gồm"), ("/rename Acc1 Acc1", "đã tên là")):
        await bot.say(bad)
        assert why in bot.tg.last(), (bad, bot.tg.last())
    await bot.say("/rename acc1 sub1")                     # khong phan biet hoa / thuong
    assert "Đổi tên acc Acc1 → sub1" in bot.tg.last() and app.store.names() == ["Acc1", "Acc2"], "chỉ hỏi, chưa đổi"
    await bot.press("rn:x", mid=bot.tg.mid)
    assert "Đã huỷ" in bot.tg.last() and app.store.names() == ["Acc1", "Acc2"]
    await bot.say("/rename Acc1 sub1")
    go, mid = go_button(), bot.tg.mid
    await bot.press(go, mid=mid)
    assert "Đã đổi tên Acc1 → sub1" in bot.tg.last() and app.store.names() == ["sub1", "Acc2"]
    await bot.press(go, mid=mid)                           # bam lan 2: khong doi them
    assert app.store.names() == ["sub1", "Acc2"] and [c.name for c in app.clients] == ["sub1", "Acc2"]
    assert app.store.get("sub1").api_key == K1, "key giữ nguyên"
    mem = json.dumps([app.cfg, list(app.status), list(app.lev_cache), list(app.sym_cfg), list(app.symcfg_ok),
                      list(app.pos_dirty), list(app._per_cache), list(app._reason_cache), sorted(app.own_orders),
                      sorted(app._watch_seen), list(app.ws_trade), list(app.orphan_known)], default=str)
    disk = open(app.CONFIG_PATH, encoding="utf-8").read()
    for s in (mem, disk):
        assert '"Acc1"' not in s and "Acc1:" not in s and "Acc1|" not in s, s[:2000]
    assert app.cfg["plans"]["sub1:ETHUSDT"]["acc"] == "sub1" and "Acc2:ETHUSDT" in app.cfg["plans"]
    assert ("sub1", "ETHUSDT:1") in app.own_orders
    await bot.say("/keys")
    assert "sub1" in bot.tg.last() and "Acc1" not in bot.tg.last()
    await bot.refresh()
    assert "sub1" in app.status_text() and not re.search(r"\bAcc1\b", app.status_text())
    bot.tg.clear()
    await bot.say("/close")
    t = "\n".join(bot.tg.texts())
    assert "sub1" in t and not re.search(r"\bAcc1\b", t), t
    await bot.refresh()
    app._per_cache.clear()
    for kind in "dmh":
        r = await app.per_build(kind, opened=type("All", (), {"__contains__": lambda s, k: True, "__bool__": lambda s: True})())
        t = r[0] + json.dumps(r[1], ensure_ascii=False)
        assert "sub1" in t and not re.search(r"\bAcc1\b", t), (kind, t[:1500])
    app.rename_wait.clear()                                # bot khoi dong lai: nut cu het han
    await bot.press(go, mid=mid)
    assert "hết hạn" in bot.tg.last()


def _walk(x):
    if isinstance(x, dict):
        yield x
        for v in x.values():
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)


async def test_setting_and_debug(bot):
    await bot.say("/setting")
    assert "Setting" in bot.tg.last() and "WebSocket" in bot.tg.last()
    mid = bot.tg.mid
    await bot.press("st:ws", mid=mid)
    await bot.press("wsx:1", mid=mid)
    assert app.cfg["ws_orders"] is True and "Bật" in bot.tg.last()
    await bot.press("wsx:0", mid=mid)
    assert app.cfg["ws_orders"] is False
    await bot.press("st:view", mid=mid)
    assert any("1m 📊" in x for x in kb_texts(bot.tg))
    await bot.press("v:c1", mid=mid)
    assert app.cfg["view"] == "c1"
    await bot.press("st:rf", mid=mid)
    await bot.press("rf:1", mid=mid)
    await bot.press("st:slow", mid=mid)
    await bot.press("rs:30", mid=mid)
    assert app.cfg["refresh"] == 1 and app.cfg["refresh_slow"] == 30
    saved = json.load(open(app.CONFIG_PATH))
    assert saved["view"] == "c1" and "bot_token" not in saved and "bot_owner_id" not in saved
    await bot.say("/debug")
    t = bot.tg.last()
    assert "Debug" in t and "Binance mainnet" in t and "Hạn mức gọi API" in t and "123456:TEST" not in t


async def test_candle_chart_and_health_bar_images_are_attached(bot):
    await opened(bot)
    await bot.say("/status")
    for view in ("c1", "hb"):
        app.cfg["view"] = view
        tgs = [t for t in app.chart_targets() if t.get("entry")]
        await app.render_view(tgs)
        assert app.live["pngs"]["ETHUSDT"][:4] == b"\x89PNG"
        await app.edit_now()
        assert bot.tg.calls[-1][0] == "editMessageText" and bot.tg.calls[-1][1].get("_multipart")


# ---------------------------------------------------------------- /update (git)
def _sh(cwd, *args):
    import subprocess
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture
def repos(tmp_path, monkeypatch):
    """origin (GitHub giả) + deploy (thư mục bot đang chạy, clone từ origin)."""
    import os
    import shutil
    src = os.path.dirname(os.path.dirname(os.path.abspath(app.__file__)))
    origin, deploy = tmp_path / "origin", tmp_path / "deploy"
    origin.mkdir()
    shutil.copytree(os.path.join(src, "bbb"), origin / "bbb", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(os.path.join(src, "requirements.txt"), origin / "requirements.txt")
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.com"), ("config", "user.name", "t"),
              ("add", "-A"), ("commit", "-q", "-m", "v1")):
        _sh(origin, "git", *a)
    _sh(tmp_path, "git", "clone", "-q", str(origin), str(deploy))
    monkeypatch.setattr(app, "REPO_DIR", str(deploy))
    restarts = []
    monkeypatch.setattr(app, "restart", lambda: restarts.append(1))
    return origin, deploy, restarts


def _bump(origin, old, new, msg="v2"):
    p = origin / "bbb" / "app.py"
    s = p.read_text(encoding="utf-8")
    assert old in s
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    _sh(origin, "git", "commit", "-q", "-am", msg)


async def test_update_when_already_latest_sends_changelog(bot, repos):
    await bot.say("/update")
    assert "Đang là bản mới nhất" in "\n".join(bot.tg.texts()) and not repos[2]


async def test_update_pulls_tests_and_restarts(bot, repos):
    origin, deploy, restarts = repos
    _bump(origin, f'VERSION = "{app.VERSION}"', 'VERSION = "9.9.9"')
    head = _sh(deploy, "git", "rev-parse", "HEAD")
    await bot.say("/update")
    await _real_sleep(1.2)                        # bot hẹn khởi động lại sau 1 giây
    assert "Đã update lên 9.9.9" in "\n".join(bot.tg.texts())
    assert 'VERSION = "9.9.9"' in (deploy / "bbb" / "app.py").read_text(encoding="utf-8")
    assert open(app.PENDING).read() == head and restarts
    assert app.cfg["update_note"].startswith(f"⬆️ Đã cập nhật {app.VERSION} → 9.9.9")
    # bản mới lỗi lúc khởi động -> quay về commit cũ
    assert app.rollback(RuntimeError("boom"))
    assert _sh(deploy, "git", "rev-parse", "HEAD") == head and "đã tự quay về bản cũ" in app.cfg["update_note"]


async def test_update_refuses_a_version_that_fails_its_self_test(bot, repos):
    origin, deploy, restarts = repos
    _bump(origin, "def selftest():", "def selftest():\n    raise SystemExit('hỏng')\n\n\ndef _old_selftest():")
    head = _sh(deploy, "git", "rev-parse", "HEAD")
    await bot.say("/update")
    assert "không qua được bước tự kiểm tra" in "\n".join(bot.tg.texts())
    assert _sh(deploy, "git", "rev-parse", "HEAD") == head and not restarts



async def test_update_never_goes_back_to_an_older_version(bot, repos):
    origin, deploy, restarts = repos
    _bump(origin, f'VERSION = "{app.VERSION}"', 'VERSION = "0.9.0"')
    head = _sh(deploy, "git", "rev-parse", "HEAD")
    await bot.say("/update")
    t = "\n".join(bot.tg.texts())
    assert "cũ hơn bản đang chạy" in t and "0.9.0" in t, t
    assert _sh(deploy, "git", "rev-parse", "HEAD") == head and not restarts



async def test_autodeploy_to_a_new_version_announces_the_changelog(bot, repos):
    """Server tự cập nhật (git reset --hard như bot-autodeploy, không qua /update) -> lần khởi động sau báo change log."""
    origin, deploy, _ = repos
    _bump(deploy, f'VERSION = "{app.VERSION}"', 'VERSION = "1.0.0"', msg="old")      # bản cũ hơn đang chạy trước đó
    old = _sh(deploy, "git", "rev-parse", "HEAD")
    _sh(deploy, "git", "reset", "-q", "--hard", "HEAD~1")
    _sh(deploy, "git", "reset", "-q", "--hard", old)
    _sh(deploy, "git", "reset", "-q", "--hard", "HEAD~1")                             # ORIG_HEAD = bản 1.0.0
    app.cfg.pop("ran_version", None)
    app.note_version_change()                       # state cũ chưa có ran_version -> đọc bản trước từ ORIG_HEAD
    assert app.cfg["update_note"].startswith(f"⬆️ Đã cập nhật 1.0.0 → {app.VERSION}") and app.cfg["ran_version"] == app.VERSION
    await app.send_update_note()
    t = "\n".join(bot.tg.texts())
    assert f"Đã cập nhật v1.0.0 → v{app.VERSION}" in t and app.CHANGELOG[0][1][0][:30] in t and not app.cfg["update_note"], t
    app.note_version_change()                       # khởi động lại cùng bản: không báo gì
    assert not app.cfg["update_note"]
    app.cfg["ran_version"] = "1.1.0"
    app.note_version_change()
    assert app.cfg["update_note"].startswith(f"⬆️ Đã cập nhật 1.1.0 → {app.VERSION}")
    app.cfg["update_note"] = "⚠️ Bản 9.9.9 lỗi khi khởi động — đã tự quay về bản cũ"
    app.cfg["ran_version"] = "9.9.9"
    app.note_version_change()                       # tin quay về bản cũ được giữ nguyên
    assert app.cfg["update_note"].startswith("⚠️ Bản 9.9.9") and app.cfg["ran_version"] == app.VERSION
