import time
from types import SimpleNamespace

import httpx
import pytest
from cryptography.fernet import Fernet
from telegram import Update, User
from telegram.ext import ConversationHandler

from bbb import bot
from bbb.binance import Transport
from bbb.config import Config

OWNER = 111


class FakeBot:
    def __init__(self):
        self.sent, self.markups, self.stripped = [], {}, []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append((chat_id, text))
        mid = 100 + len(self.sent)
        self.markups[mid] = kw.get("reply_markup")
        return SimpleNamespace(message_id=mid)

    async def edit_message_reply_markup(self, chat_id, message_id, reply_markup=None):
        self.stripped.append(message_id)

    @property
    def last_id(self):
        return 100 + len(self.sent)

    @property
    def text(self):
        return "\n".join(t for _, t in self.sent)


def make_cfg(tmp_path, owner=OWNER):
    return Config("123:ABC", owner, Fernet.generate_key().decode(), tmp_path, "mainnet", "https://fapi.test")


@pytest.fixture
async def rig(tmp_path, fake):
    cfg = make_cfg(tmp_path)
    t = Transport("https://fapi.test", "https://api.test", http=httpx.AsyncClient(transport=fake.transport()))
    core = bot.Core(cfg, t)
    await core.market.load()
    app = SimpleNamespace(bot_data={"core": core}, bot=FakeBot())
    yield SimpleNamespace(fake=fake, core=core, app=app, cfg=cfg)
    await t.aclose()


def ctx_of(rig, args=(), user_data=None):
    return SimpleNamespace(application=rig.app, args=list(args), user_data={} if user_data is None else user_data)


class Msg:
    def __init__(self, text, age=0):
        self.text, self.deleted = text, False
        self.date = SimpleNamespace(timestamp=lambda: time.time() - age)

    async def delete(self):
        self.deleted = True


def upd(text, age=0):
    return SimpleNamespace(effective_message=Msg(text, age))


async def add_key(rig, name, key, secret="s3cret"):
    ud = {}
    assert await bot.addkey_start(upd(f"/addkey {name}"), ctx_of(rig, [name], ud)) == bot.ASK_KEY
    k, s = upd(key), upd(secret)
    assert await bot.got_key(k, ctx_of(rig, user_data=ud)) == bot.ASK_SECRET
    assert await bot.got_secret(s, ctx_of(rig, user_data=ud)) == ConversationHandler.END
    assert k.effective_message.deleted and s.effective_message.deleted     # tin chứa key bị xoá ngay
    assert not ud
    return k, s


# ---- quản lý API key qua Telegram ----
async def test_addkey_validates_then_stores_encrypted(rig):
    rig.fake.add("KEY-AAAA-1111-2222", balance=250)
    await add_key(rig, "Acc1", "KEY-AAAA-1111-2222")
    assert rig.core.store.names() == ["Acc1"] and [a.name for a in rig.core.accounts] == ["Acc1"]
    sent = rig.app.bot.text
    assert "Đã lưu key" in sent and "250.00 USDT" in sent and "Có giới hạn IP" in sent
    assert "s3cret" not in sent and "KEY-AAAA-1111-2222" not in sent
    assert b"KEY-AAAA" not in rig.cfg.keystore_path.read_bytes()


async def test_addkey_refuses_withdrawal_keys_and_bad_keys(rig):
    rig.fake.add("WITHDRAW-KEY-000001").restrictions["enableWithdrawals"] = True
    await add_key(rig, "Acc1", "WITHDRAW-KEY-000001")
    assert "RÚT TIỀN" in rig.app.bot.text and rig.core.store.names() == []

    await add_key(rig, "Acc1", "NOT-A-REAL-KEY-0000")
    assert "CHƯA được lưu" in rig.app.bot.text and rig.core.store.names() == []

    rig.fake.add("GOOD-KEY-0000000001")
    await add_key(rig, "Acc1", "GOOD-KEY-0000000001", secret="wrong-secret")
    assert rig.core.store.names() == [] and "wrong-secret" not in rig.app.bot.text


async def test_setkey_replaces_and_addkey_does_not_overwrite(rig):
    rig.fake.add("OLD-KEY-00000000001")
    rig.fake.add("NEW-KEY-00000000002")
    await add_key(rig, "Acc1", "OLD-KEY-00000000001")

    assert await bot.addkey_start(upd("/addkey Acc1"), ctx_of(rig, ["Acc1"])) == ConversationHandler.END
    assert "/setkey Acc1" in rig.app.bot.text
    assert await bot.setkey_start(upd("/setkey Nope"), ctx_of(rig, ["Nope"])) == ConversationHandler.END
    assert await bot.setkey_start(upd("/setkey"), ctx_of(rig)) == ConversationHandler.END

    ud = {}
    assert await bot.setkey_start(upd("/setkey Acc1"), ctx_of(rig, ["Acc1"], ud)) == bot.ASK_KEY
    await bot.got_key(upd("NEW-KEY-00000000002"), ctx_of(rig, user_data=ud))
    await bot.got_secret(upd("s3cret"), ctx_of(rig, user_data=ud))
    assert rig.core.store.get("Acc1").api_key == "NEW-KEY-00000000002"
    assert "Đã thay key" in rig.app.bot.text
    assert rig.core.accounts[0]._key == "NEW-KEY-00000000002"       # lệnh sau dùng key mới ngay

    # tên mặc định khi không ghi tên
    ud = {}
    await bot.addkey_start(upd("/addkey"), ctx_of(rig, user_data=ud))
    assert ud["name"] == "Acc2"


async def test_keys_listing_masks_keys(rig):
    rig.fake.add("KEY-AAAA-1111-2222")
    await add_key(rig, "Acc1", "KEY-AAAA-1111-2222")
    rig.app.bot.sent.clear()
    await bot.cmd_keys(upd("/keys"), ctx_of(rig))
    assert "KEY-…2222" in rig.app.bot.text and "KEY-AAAA-1111-2222" not in rig.app.bot.text


# ---- lệnh điều khiển ----
async def test_buy_command_end_to_end_and_close(rig):
    for i in (1, 2):
        rig.fake.add(f"KEY-{i}-000000000000")
        await add_key(rig, f"Acc{i}", f"KEY-{i}-000000000000")
    rig.app.bot.sent.clear()
    await bot.cmd_order(upd("/buy #eth 300 10 2"), ctx_of(rig))
    assert rig.app.bot.text.count("✅") == 2
    await bot.cmd_order(upd("/buy #eth 300 10 2 1"), ctx_of(rig))
    assert "Sai cú pháp — Thừa số" in rig.app.bot.text and "Dùng: /buy #coin size tp sl" in rig.app.bot.text
    rig.app.bot.sent.clear()
    await bot.cmd_close(upd("/close"), ctx_of(rig))
    assert rig.app.bot.text.count("✅") == 2
    assert all(not a.positions for a in rig.fake.accounts.values())


async def test_stale_trade_commands_are_ignored(rig):
    rig.fake.add("KEY-1-000000000000")
    await add_key(rig, "Acc1", "KEY-1-000000000000")
    await bot.cmd_order(upd("/buy #eth 300 10 2", age=500), ctx_of(rig))
    await bot.cmd_order(upd("/buyall #eth 10 2", age=500), ctx_of(rig))
    await bot.cmd_order(upd("/buy eth 10 2", age=500), ctx_of(rig))
    assert rig.core.fill is None
    assert not rig.fake.accounts["KEY-1-000000000000"].positions


async def test_lev_setting(rig):
    await bot.cmd_lev(upd("/lev x10"), ctx_of(rig, ["x10"]))
    assert rig.core.state.lev_mode() == ("lev", 10.0)
    await bot.cmd_lev(upd("/lev 500"), ctx_of(rig, ["500"]))
    assert rig.core.state.lev_mode() == ("lev", 10.0)
    await bot.cmd_lev(upd("/lev auto"), ctx_of(rig, ["auto"]))
    assert rig.core.state.lev_mode() is None


def test_channel_and_unit_features_are_gone(tmp_path):
    app = bot.build_application(make_cfg(tmp_path))
    names = {c for h in app.handlers[0] for c in getattr(h, "commands", ())}
    assert not names & {"channel", "unit", "stop"}
    listed = {c.command for c in bot.COMMANDS}
    assert not listed & {"channel", "unit", "start", "stop"}
    for name in ("cmd_channel", "cmd_unit", "web_listen_loop", "on_channel_post", "handle_channel_text"):
        assert not hasattr(bot, name)
    # bot không còn nhận tin đăng trong kênh
    post = Update.de_json({"update_id": 1, "channel_post": {
        "message_id": 5, "date": int(time.time()), "text": "m #eth 1 10 2",
        "chat": {"id": -1001234, "type": "channel", "title": "x"}}}, app.bot)
    app.bot._bot_user = User(1, "bot", True, username="test_bot")
    assert not handled(app, post)


# ---- chỉ chủ bot được điều khiển ----
def message_update(app, user_id, text, chat_type="private", chat_id=None):
    data = {"update_id": 1, "message": {
        "message_id": 1, "date": int(time.time()), "text": text,
        "chat": {"id": chat_id or user_id, "type": chat_type},
        "from": {"id": user_id, "is_bot": False, "first_name": "x"},
        "entities": [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}] if text.startswith("/") else [],
    }}
    return Update.de_json(data, app.bot)


def handled(app, update):
    return any(h.check_update(update) for h in app.handlers[0])


def test_only_owner_in_private_chat_is_handled(tmp_path):
    app = bot.build_application(make_cfg(tmp_path))
    app.bot._bot_user = User(1, "bot", True, username="test_bot")
    assert len(app.handlers[-1]) == 1 and not app.handlers[-1][0].check_update(message_update(app, 999, "/buy"))
    for text in ("/buy #eth 1000 10 2", "/close", "/addkey", "/keys", "/start", "/delkey Acc1", "hello", "1000"):
        assert not handled(app, message_update(app, 999, text)), text
        assert not handled(app, message_update(app, OWNER, text, "group", -500)), text
        assert not handled(app, message_update(app, 999, text, "group", OWNER)), text
    for text in ("/buy #eth 1000 10 2", "/close", "/addkey", "/keys", "/start", "/unknown", "1000"):
        assert handled(app, message_update(app, OWNER, text)), text


def test_setup_mode_only_reports_chat_id(tmp_path):
    cfg = make_cfg(tmp_path, owner=None)
    app = bot.build_application(cfg)
    assert "core" not in app.bot_data and len(app.handlers[0]) == 1
    assert app.handlers[0][0].callback is bot.setup_reply


def test_chunks():
    parts = bot.chunks("\n".join(["x" * 100] * 100), 1000)
    assert all(len(p) <= 1000 for p in parts) and "".join(parts).count("x") == 10000


# ---- không đoán: hỏi lại phần còn thiếu (BabyBB 1.40.0 / 1.41.0) ----
@pytest.fixture
async def one_acc(rig):
    rig.fake.add("KEY-1-000000000000", balance=1000)
    await add_key(rig, "Acc1", "KEY-1-000000000000")
    rig.app.bot.sent.clear()
    rig.pos = rig.fake.accounts["KEY-1-000000000000"].positions
    return rig


def button(rig, data, mid, user=OWNER):
    answers = []

    async def answer(text=None, show_alert=False):
        answers.append(text)

    async def strip(reply_markup=None):
        rig.app.bot.stripped.append(mid)
    q = SimpleNamespace(data=data, from_user=SimpleNamespace(id=user), message=SimpleNamespace(message_id=mid),
                        answer=answer, edit_message_reply_markup=strip)
    return SimpleNamespace(callback_query=q), answers


async def test_incomplete_order_asks_then_executes_on_answer(one_acc):
    rig = one_acc
    await bot.cmd_order(upd("/buy eth 3 2"), ctx_of(rig))
    assert not rig.pos and rig.core.fill["missing"] == ["size"]
    assert "bạn chưa điền size" in rig.app.bot.text
    labels = [b.text for b in rig.app.bot.markups[rig.app.bot.last_id].inline_keyboard[0]]
    assert labels == ["✏️ Điền size", "✖️ Huỷ"]

    await bot.on_text(upd("abc"), ctx_of(rig))                       # trả lời sai -> hỏi lại, chưa vào lệnh
    assert not rig.pos and rig.core.fill and "size phải là số" in rig.app.bot.text
    await bot.on_text(upd("300"), ctx_of(rig))
    assert rig.core.fill is None and rig.pos[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.1)
    assert "✅ Acc1: Long" in rig.app.bot.text


async def test_ambiguous_order_is_not_executed(one_acc):
    rig = one_acc
    await bot.cmd_order(upd("/buy eth 50 5"), ctx_of(rig))           # 50 là size hay TP?
    assert not rig.pos and rig.core.fill["missing"] == ["size", "tp", "sl"] and "không đoán" in rig.app.bot.text
    await bot.on_text(upd("300 10 2"), ctx_of(rig))
    assert rig.pos[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.1)


async def test_buyall_missing_coin_and_digit_coin(one_acc):
    rig = one_acc
    await bot.cmd_order(upd("/buyall 10 2"), ctx_of(rig))
    assert rig.core.fill["missing"] == ["coin"]
    await bot.on_text(upd("4"), ctx_of(rig))                         # số không bao giờ là coin
    assert not rig.pos and "#4" in rig.app.bot.text
    await bot.on_text(upd("#4"), ctx_of(rig))
    assert ("4USDT", "BOTH") in rig.pos

    rig.app.bot.sent.clear()
    await bot.cmd_order(upd("/buy 4 1000 5 3"), ctx_of(rig))
    assert "Sai cú pháp" in rig.app.bot.text and "#4" in rig.app.bot.text and rig.core.fill is None


async def test_fill_cancel_word_button_command_and_expiry(one_acc):
    rig = one_acc
    await bot.cmd_order(upd("/buy eth 3 2"), ctx_of(rig))
    ask = rig.app.bot.last_id
    await bot.on_text(upd("ko"), ctx_of(rig))                        # "ko" = huỷ, không phải coin
    assert rig.core.fill is None and "Đã huỷ lệnh /buy" in rig.app.bot.text and ask in rig.app.bot.stripped
    await bot.on_text(upd("300"), ctx_of(rig))                       # không còn lệnh dở: số lẻ bị bỏ qua
    assert not rig.pos

    await bot.cmd_order(upd("/sell eth 3 2"), ctx_of(rig))
    u, answers = button(rig, "fillx", rig.app.bot.last_id)
    await bot.on_fill_button(u, ctx_of(rig))
    assert rig.core.fill is None and "Đã huỷ" in answers[0]

    await bot.cmd_order(upd("/buy eth 3 2"), ctx_of(rig))
    await bot.on_command_first(upd("/status"), ctx_of(rig))          # gõ lệnh khác -> huỷ lệnh dở
    assert rig.core.fill is None

    await bot.cmd_order(upd("/buy eth 3 2"), ctx_of(rig))
    rig.core.fill["t"] -= 200                                        # quá 2 phút
    await bot.on_text(upd("300"), ctx_of(rig))
    assert rig.core.fill is None and not rig.pos and "quá 2 phút" in rig.app.bot.text


async def test_fill_button_opens_prompt_and_ignores_strangers(one_acc):
    rig = one_acc
    await bot.cmd_order(upd("/buy eth 3 2"), ctx_of(rig))
    ask = rig.app.bot.last_id
    u, _ = button(rig, "fillx", ask, user=999)                       # người lạ bấm nút
    await bot.on_fill_button(u, ctx_of(rig))
    assert rig.core.fill is not None
    u, _ = button(rig, "fill", ask)
    await bot.on_fill_button(u, ctx_of(rig))
    assert "Gõ size cho lệnh Long ETH" in rig.app.bot.text and len(rig.core.fill["mids"]) == 2
    u, answers = button(rig, "fill", 5)                              # nút của tin cũ
    await bot.on_fill_button(u, ctx_of(rig))
    assert "Hết hạn" in answers[0]
    await bot.on_text(upd("300"), ctx_of(rig))
    assert rig.pos[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.1)


async def test_close_only_one_coin_and_never_guess(one_acc):
    rig = one_acc
    await bot.cmd_order(upd("/buy eth 300 10 2"), ctx_of(rig))
    await bot.cmd_order(upd("/buy pepe 100 10 2"), ctx_of(rig))
    assert len(rig.pos) == 2
    algo = rig.fake.accounts["KEY-1-000000000000"].algo
    rig.app.bot.sent.clear()

    for bad in ("/close 50", "/close 50%", "/close eth pepe", "/close ảb"):
        await bot.cmd_close(upd(bad), ctx_of(rig))
    assert len(rig.pos) == 2 and rig.app.bot.text.count("Chưa đóng gì cả") == 4

    await bot.cmd_close(upd("/close btc"), ctx_of(rig))              # không có position BTC
    assert len(rig.pos) == 2 and "Không có position BTC" in rig.app.bot.text and "Đang mở: 1000PEPE, ETH" in rig.app.bot.text

    await bot.cmd_close(upd("/close pepe"), ctx_of(rig))             # chỉ đóng PEPE, ETH giữ nguyên cùng TP/SL
    assert list(rig.pos) == [("ETHUSDT", "BOTH")] and "Market close position 1000PEPE" in rig.app.bot.text
    assert {o["symbol"] for o in algo.values()} == {"ETHUSDT"} and len(algo) == 2

    await bot.cmd_close(upd("/close"), ctx_of(rig))
    assert not rig.pos and not algo


async def test_unknown_coin_suggests_similar_names(one_acc):
    rig = one_acc
    await bot.cmd_order(upd("/buy ethf 300 10 2"), ctx_of(rig))
    assert not rig.pos and "Tên gần giống đang có trên Binance: ETHFI" in rig.app.bot.text


async def test_rounding_is_explained_not_blamed_on_margin(one_acc):
    rig = one_acc
    await bot.cmd_order(upd("/buy ethfi 25.95 10 2"), ctx_of(rig))   # bước 0.1 ETHFI: 25.95 -> 25.9, mất < 3%
    assert "💡" not in rig.app.bot.text and "giảm size" not in rig.app.bot.text
    rig.app.bot.sent.clear()
    rig.fake.prices["ETHUSDT"] = 30000.0                             # bước 0.001 ETH ≈ 30 USDT
    await bot.cmd_order(upd("/buy eth 55 10 2"), ctx_of(rig))
    text = rig.app.bot.text
    assert "✅" in text and "giảm size" not in text
    assert "chỉ đặt được theo bội số 0.001 ETH" in text and "làm tròn xuống 0.001 ETH" in text and "Muốn 0.002 ETH" in text
