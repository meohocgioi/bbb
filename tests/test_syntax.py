"""Đọc cú pháp "không đoán" — các trường hợp lấy từ bộ tự kiểm của BabyBB 1.41.0."""
import pytest

from bbb import signals
from bbb.signals import (coin_cands, fill_apply, fill_cancel, fill_line, fill_names, fill_text, group_reads,
                         near_names, parse_allin, parse_buy, parse_order, parse_partial, read_num)


@pytest.fixture(autouse=True)
def symbols(monkeypatch):
    monkeypatch.setattr(signals, "SYMBOLS", {"BTCUSDT", "ETHUSDT", "ETHFIUSDT", "1000PEPEUSDT", "KOUSDT"})


def test_complete_commands_have_one_reading():
    assert parse_buy("/buy #eth 1000 10 2") == {"coin": "ETH", "size": 1000.0, "tp": 10.0, "sl": 2.0}
    assert parse_buy("/sell@my_bot eth 1000 10 2")["coin"] == "ETH"
    assert parse_buy("/buy btc 100 3% 2%") == {"coin": "BTC", "size": 100.0, "tp": 3.0, "sl": 2.0}
    assert parse_buy("/buy btc 100usdt 3 2")["size"] == 100 and parse_buy("/buy btc 100 usdt 3 2")["size"] == 100
    assert parse_buy("/buy btcusdt 100 3 2")["coin"] == "BTC" and parse_buy("/buy BTCUSDT.P 100 3 2")["coin"] == "BTC"
    assert parse_buy("/buy 1000pepe 100 3 2")["coin"] == "1000PEPE" and parse_buy("/buy 0g 100 3 2")["coin"] == "0G"
    assert parse_buy("/buy btc 100 150 2")["tp"] == 150 and parse_buy("/sell btc 100 3 150")["sl"] == 150
    assert parse_allin("/buyall #evaa 10 2") == {"coin": "EVAA", "tp": 10.0, "sl": 2.0}
    assert parse_order("/status") is None and parse_order("hello") is None


def test_missing_part_is_asked_for_not_guessed():
    p = parse_partial("/buy btc 3 2")
    assert p["missing"] == ["size"] and (p["coin"], p["tp"], p["sl"], p["side"]) == ("BTC", 3, 2, "BUY")
    assert fill_apply(p, "100") == ({"coin": "BTC", "size": 100.0, "tp": 3.0, "sl": 2.0}, None)
    assert fill_apply(p, "100 usdt")[0]["size"] == 100
    assert fill_apply(p, "abc")[1] and fill_apply(p, "100 5")[1] and fill_apply(p, "0")[1]

    p = parse_partial("/sell 100 3 2")
    assert p["missing"] == ["coin"] and (p["size"], p["tp"], p["sl"], p["side"]) == (100, 3, 2, "SELL")
    assert fill_apply(p, "#eth")[0]["coin"] == "ETH" and fill_apply(p, "btcusdt")[0]["coin"] == "BTC" and fill_apply(p, "123")[1]

    p = parse_partial("/buy #eth 1000 5")
    assert p["missing"] == ["tp", "sl"] and p["size"] == 1000 and p["dropped"] == 5 and fill_apply(p, "5 3")[0]["sl"] == 3
    assert parse_partial("/buy btc 1000")["missing"] == ["tp", "sl"]
    assert parse_partial("/buy btc")["missing"] == ["size", "tp", "sl"]
    assert parse_partial("/buy 3 2")["missing"] == ["coin", "size"]
    assert fill_apply(parse_partial("/buy 3 2"), "btc 100")[0]["size"] == 100
    assert parse_partial("/buyall 10 2")["missing"] == ["coin"] and parse_partial("/sellall evaa")["missing"] == ["tp", "sl"]
    assert parse_partial("/buyall btc 5")["missing"] == ["tp", "sl"]


@pytest.mark.parametrize("text", ["/buy btc 100", "/buy btc 50 5", "/buy btc 100 3", "/buy btc 20", "/buy btc 3",
                                  "/buy btc 50 5%", "/buy btc 3 1000", "/buy btc 5.5 3", "/buy btc 3% 100 2"])
def test_ambiguous_numbers_are_all_asked_again(text):
    p = parse_partial(text)
    assert p["missing"] == ["size", "tp", "sl"] and p["redo"] and p["warn"] and p["size"] is None


def test_small_numbers_cannot_be_size_and_big_cannot_be_percent():
    assert parse_partial("/buy btc 5 3")["missing"] == ["size"] and parse_partial("/buy btc 5% 3%")["missing"] == ["size"]
    p = parse_partial("/sell btc 50 100")
    assert p["missing"] == ["size", "tp"] and p["sl"] == 100


def test_digits_are_numbers_never_coins():
    signals.SYMBOLS.add("4USDT")
    assert parse_buy("/buy 4 1000 5 3") is None and "số" in parse_order("/buy 4 1000 5 3")["err"]
    assert parse_allin("/buyall 4 5 3") is None
    assert parse_buy("/buy #4 1000 5 3") == {"coin": "4", "size": 1000.0, "tp": 5.0, "sl": 3.0}
    assert parse_allin("/buyall #4 5 3")["coin"] == "4" and parse_buy("/buy 4usdt.p 100 3 2")["coin"] == "4"
    for text in ("/buy 4 3 2", "/buy 4 1000 5 3", "/buyall 4 5 3"):
        assert "#4" in parse_order(text)["hint"]
    p = parse_partial("/buy 69 3 2")
    assert p["missing"] == ["coin"] and p["size"] == 69 and p["hint"] is None
    assert "#4" in fill_apply(parse_partial("/buy 100 3 2"), "4")[1]
    assert fill_apply(parse_partial("/buy 100 3 2"), "#4")[0]["coin"] == "4"
    signals.SYMBOLS.discard("4USDT")
    assert parse_order("/buy 4 3 2")["hint"] is None


@pytest.mark.parametrize("text", ["/buy btc 1.000 5 3", "/buy btc 1,000 5 3", "/buy btc 20.000 5 3", "/buy btc 1.000.000 5 3"])
def test_thousand_separators_are_asked_again(text):
    p = parse_partial(text)
    assert p["missing"] == ["size"] and p["redo"] and (p["tp"], p["sl"]) == (5, 3)
    assert "không rõ" in p["warn"] or "ngăn hàng nghìn" in p["warn"]


def test_impossible_values_are_asked_again():
    assert parse_partial("/buy btc 0 3 2")["missing"] == ["size"]
    assert parse_partial("/buy btc 100 3 100")["missing"] == ["sl"]          # Long SL 100% = giá về 0
    assert parse_partial("/sell btc 100 150 2")["missing"] == ["tp"]         # Short TP > 100% không thể có
    assert fill_apply(parse_partial("/buy btc 100 3 100"), "150")[1]


@pytest.mark.parametrize("text,why", [
    ("/buy ảb 100 3 2", "tiếng Việt"), ("/buy btc 100 +3 -2", "dấu"), ("/buy 100 btc 3 2", "ngay sau lệnh"),
    ("/buy btc all 5 3", "/buyall"), ("/buyall btc 1000 5 3", "không có size"), ("/buy btc 1e3 5 3", "2 chữ"),
    ("/buy btc 100 3 2 1", "Thừa số"), ("/buy 1 2 3 4", "Chưa có tên coin"), ("/buy b$tc 3 2", "không phải tên coin"),
])
def test_other_mistakes_say_why(text, why):
    p = parse_order(text)
    assert why in p["err"] and parse_partial(text) is None and parse_buy(text) is None


def test_nothing_usable():
    assert parse_order("/buy")["err"] == "" and parse_order("/buyall")["err"] == ""
    assert parse_order("/buy 50 5")["err"].startswith("Thiếu tên coin")


@pytest.mark.parametrize("raw,value", [("1e3", None), ("inf", None), ("nan", None), ("1_000", None), ("-5", None),
                                       ("+5", None), ("１００", None), ("", None), ("1,5", 1.5), ("0.500", 0.5),
                                       ("1000.000", 1000.0), ("007", 7.0)])
def test_read_num(raw, value):
    assert read_num(raw)[0] == value


def test_group_numbers():
    assert read_num("1.000") == (None, "group") and read_num("12,500") == (None, "group")
    assert group_reads("1.000") == [1000.0, 1.0] and group_reads("1.000.000") == [1000000.0]


def test_cancel_words_are_not_coins():
    assert all(fill_cancel(x) for x in ("ko", "KO", "Huỷ", "hủy", "thôi", "cancel.", " no "))
    assert not any(fill_cancel(x) for x in ("btc", "kok", "now", ""))


def test_coin_candidates_and_suggestions():
    assert coin_cands("pepe")[:2] == ["PEPEUSDT", "1000PEPEUSDT"] and coin_cands("4") == ["4USDT"]
    assert "1MBABYDOGEUSDT" in coin_cands("babydoge") and "1000000MOGUSDT" in coin_cands("mog")
    assert near_names("eth") == ["ETHFI"] and near_names("fi") == ["ETHFI"] and near_names("x") == []


def test_prompt_texts():
    assert fill_names(["size"]) == "size" and fill_names(["tp", "sl"]) == "TP và SL"
    assert fill_names(["size", "tp", "sl"]) == "size, TP và SL"
    assert fill_line(parse_partial("/sell btc 3 2")) == "Short BTC · TP -3% · SL +2%"
    text = fill_text(parse_partial("/buy btc 3 2"))
    assert "bạn chưa điền size" in text and "Đang có: Long BTC · TP +3% · SL -2%" in text and "vd 1000" in text
    assert "cần gõ lại size, TP và SL" in fill_text(parse_partial("/buy btc 50 5"))
