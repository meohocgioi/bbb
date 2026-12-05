import os
import stat
from decimal import Decimal

import pytest

from bbb import signals
from bbb.binance import build_query, sign
from bbb.keystore import KeyStore, KeyStoreError
from bbb.state import State
from bbb.trading import cap_at, max_lev_for, plan_size, split_qty, tpsl_prices
from cryptography.fernet import Fernet

BR = [(100, 50_000.0), (50, 500_000.0), (20, 5_000_000.0)]


def test_sign_matches_binance_documented_example():
    secret = "NhqPtmdSJYdKjVHjA7PZj4Mge3R5YNiP1e3UZjInClVN65XAbvqqM6A7H5fATj0j"
    payload = ("symbol=LTCBTC&side=BUY&type=LIMIT&timeInForce=GTC&quantity=1&price=0.1"
               "&recvWindow=5000&timestamp=1499827319559")
    assert sign(secret, payload) == "c8db56825ae71d6d79447849e617115f4a920fa2acdcab2b053c4b2838bd6b71"


def test_build_query_signs_the_encoded_payload_and_lowercases_bools():
    q = build_query({"symbol": "ETHUSDT", "closePosition": True, "skip": None, "note": "a b@c"}, "k", 1, 5000)
    payload, _, sig = q.rpartition("&signature=")
    assert payload == "symbol=ETHUSDT&closePosition=true&note=a+b%40c&recvWindow=5000&timestamp=1"
    assert sig == sign("k", payload)


# ---- cú pháp lệnh giữ nguyên như BabyBB ----
def test_parse_channel_command():
    assert signals.parse_command("m #space 1 10 2") == {"coin": "SPACE", "size": 1.0, "tp": 10.0, "sl": 2.0}
    assert signals.parse_command("M #eth 0,5 10 2\nghi chú")["size"] == 0.5
    assert signals.parse_command("m #eth") == {"coin": "ETH", "size": None, "tp": None, "sl": None}
    assert signals.parse_command("mua #eth 1 10 2") is None
    assert signals.parse_command("") is None


def test_parse_bot_commands():
    assert signals.parse_buy("/buy #eth 1000 10 2") == {"coin": "ETH", "size": 1000.0, "tp": 10.0, "sl": 2.0}
    assert signals.parse_buy("/sell@my_bot eth 1000 10 2")["coin"] == "ETH"
    assert signals.parse_buy("/buy #eth 0 10 2") is None
    assert signals.parse_buy("/buy #eth 1000") is None
    assert signals.parse_allin("/buyall #evaa 10 2") == {"coin": "EVAA", "tp": 10.0, "sl": 2.0}
    assert signals.parse_allin("/sellall #evaa 10") is None


def test_chan_norm():
    assert signals.chan_norm("@MyChan") == (None, "mychan")
    assert signals.chan_norm("https://t.me/s/MyChan/") == (None, "mychan")
    assert signals.chan_norm("-1001234") == (-1001234, None)
    assert signals.chan_norm("1234") == (-1001234, None)
    assert signals.chan_norm("") == (None, None)


def test_parse_preview():
    page = ('<div data-post="chan/41"><div class="tgme_widget_message_text js-message_text" dir="auto">m #eth 1 10 2'
            '<br/>x &amp; y</div><time datetime="2026-12-05T10:00:00+00:00"></time></div>'
            '<div data-post="chan/40"><div class="js-message_text">cũ</div></div>')
    posts = signals.parse_preview(page)
    assert [p[0] for p in posts] == [40, 41]
    assert posts[1][1] == "m #eth 1 10 2\nx & y"
    assert posts[1][2] == 1796464800.0


# ---- tính đòn bẩy / size ----
def test_auto_leverage_is_lowest_that_fits():
    assert plan_size(BR, 100, 1000) == (11, 1000.0)      # 1000 / (100 × 0.95) → x11
    assert plan_size(BR, 5000, 1000) == (1, 1000.0)


def test_fixed_and_max_leverage():
    assert plan_size(BR, 100, 1000, ("lev", 20)) == (20, 1000.0)
    assert plan_size(BR, 100, 1000, ("lev", 5)) == (11, 1000.0)       # size cần cao hơn thì tự nâng
    assert plan_size(BR, 100, 1000, ("max",)) == (100, 1000.0)
    assert plan_size(BR, 10_000, 100_000, ("max",)) == (50, 100_000.0)  # bậc 2: tối đa x50
    assert plan_size(BR, 10_000, 100_000, ("lev", 80)) == (50, 100_000.0)


def test_size_reduced_when_it_cannot_fit():
    lev, real = plan_size(BR, 100, 100_000)
    # x100 chỉ mở được 9 500; x50 mở được 4 750 → chọn x100, giảm size
    assert lev == 100 and real == pytest.approx(9500)
    lev, real = plan_size(BR, 1000, 80_000)
    # x100: min(95 000, trần 49 000) = 49 000 ; x50: 47 500 → x100
    assert lev == 100 and real == pytest.approx(49_000)


def test_bracket_limits():
    assert cap_at(BR, 100) == pytest.approx(49_000)
    assert cap_at(BR, 60) == pytest.approx(49_000)
    assert cap_at(BR, 50) == pytest.approx(490_000)
    assert max_lev_for(BR, 40_000) == 100
    assert max_lev_for(BR, 60_000) == 50
    assert max_lev_for(BR, 9_000_000) == 0


def test_all_in_uses_max_leverage_and_keeps_reserve():
    lev, real = plan_size(BR, 100)
    assert lev == 100
    assert real == pytest.approx(100 * 0.97 / (1 / 100 + 0.0012))
    assert real < 100 * 100
    # vốn lớn: bậc x100 bị trần 49 000 → bậc x50 mở được nhiều hơn
    lev, real = plan_size(BR, 5000)
    assert lev == 50 and real == pytest.approx(5000 * 0.97 / (1 / 50 + 0.0012))


def test_adding_to_existing_position_counts_whole_position():
    # đang có 1000 USDT ở x10 (ký quỹ 100), khả dụng 0 → mở thêm 1000 cần nâng đòn bẩy cả position
    lev, real = plan_size(BR, 0, 1000, existing=1000, ex_margin=100)
    assert lev == 22 and real == 1000.0
    assert plan_size(BR, 0, 1000) == (0, 0.0)


def test_split_qty_and_tpsl():
    assert split_qty(Decimal("5"), Decimal("2"), Decimal("0.001")) == [Decimal("1.666"), Decimal("1.666"), Decimal("1.668")]
    assert split_qty(Decimal("1.5"), Decimal("2"), Decimal("0.001")) == [Decimal("1.5")]
    assert tpsl_prices(3000, "BUY", 10, 2, Decimal("0.01")) == (Decimal("3300.00"), Decimal("2940.00"))
    assert tpsl_prices(3000, "SELL", 10, 2, Decimal("0.01")) == (Decimal("2700.00"), Decimal("3060.00"))
    assert tpsl_prices(3000, "BUY", 0, 2, Decimal("0.01"))[0] is None
    assert tpsl_prices(0.012345, "BUY", 10, 2, Decimal("0.00001")) == (Decimal("0.01358"), Decimal("0.01210"))


# ---- kho key ----
def test_keystore_roundtrip_is_encrypted_on_disk(tmp_path):
    key = Fernet.generate_key().decode()
    path = tmp_path / "data" / "keys.enc"
    ks = KeyStore(path, key)
    assert ks.next_name() == "Acc1"
    ks.put("Acc1", "APIKEY-AAAA-1111-2222", "SECRET-VALUE-XYZ")
    ks.put("Acc2", "APIKEY-BBBB", "SECRET-2")
    raw = path.read_bytes()
    assert b"APIKEY" not in raw and b"SECRET" not in raw
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600

    again = KeyStore(path, key)
    assert again.names() == ["Acc1", "Acc2"] and again.next_name() == "Acc3"
    assert again.get("Acc1").api_secret == "SECRET-VALUE-XYZ"
    assert again.get("Acc1").masked_key == "APIK…2222"

    again.put("Acc1", "NEWKEY-0000-1111", "NEW-SECRET")       # thay key giữ nguyên vị trí
    assert again.names() == ["Acc1", "Acc2"] and again.get("Acc1").api_key == "NEWKEY-0000-1111"
    again.delete("Acc1")
    assert KeyStore(path, key).names() == ["Acc2"]


def test_keystore_rejects_wrong_key_and_bad_names(tmp_path):
    path = tmp_path / "keys.enc"
    KeyStore(path, Fernet.generate_key().decode()).put("a", "k" * 20, "s")
    with pytest.raises(KeyStoreError):
        KeyStore(path, Fernet.generate_key().decode())
    with pytest.raises(KeyStoreError):
        KeyStore(tmp_path / "x.enc", "not-a-key")
    ks = KeyStore(tmp_path / "y.enc", Fernet.generate_key().decode())
    for bad in ("", "có dấu", "a b", "x" * 33, "../etc"):
        with pytest.raises(KeyStoreError):
            ks.put(bad, "k", "s")
    with pytest.raises(KeyStoreError):
        ks.get("nope")


def test_state_persists(tmp_path):
    s = State(tmp_path / "state.json")
    assert s["running"] is False and s.lev_mode() is None
    s.set(running=True, lev="max")
    s2 = State(tmp_path / "state.json")
    assert s2["running"] is True and s2.lev_mode() == ("max",)
    s2.set(lev="10")
    assert s2.lev_mode() == ("lev", 10.0) and s2.lev_label() == "x10"
    s2.set(lev="999")
    assert s2.lev_mode() is None
