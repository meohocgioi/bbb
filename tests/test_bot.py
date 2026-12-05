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
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append((chat_id, text))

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
    await bot.cmd_buy(upd("/buy #eth 300 10 2"), ctx_of(rig))
    assert rig.app.bot.text.count("✅") == 2
    await bot.cmd_buy(upd("/buy #eth 300"), ctx_of(rig))
    assert "Sai cú pháp" in rig.app.bot.text
    rig.app.bot.sent.clear()
    await bot.cmd_close(upd("/close"), ctx_of(rig))
    assert rig.app.bot.text.count("✅") == 2
    assert all(not a.positions for a in rig.fake.accounts.values())


async def test_stale_trade_commands_are_ignored(rig):
    rig.fake.add("KEY-1-000000000000")
    await add_key(rig, "Acc1", "KEY-1-000000000000")
    await bot.cmd_buy(upd("/buy #eth 300 10 2", age=500), ctx_of(rig))
    await bot.cmd_buyall(upd("/buyall #eth 10 2", age=500), ctx_of(rig))
    assert not rig.fake.accounts["KEY-1-000000000000"].positions


async def test_lev_channel_unit_settings(rig):
    await bot.cmd_lev(upd("/lev x10"), ctx_of(rig, ["x10"]))
    assert rig.core.state.lev_mode() == ("lev", 10.0)
    await bot.cmd_lev(upd("/lev 500"), ctx_of(rig, ["500"]))
    assert rig.core.state.lev_mode() == ("lev", 10.0)
    await bot.cmd_lev(upd("/lev auto"), ctx_of(rig, ["auto"]))
    assert rig.core.state.lev_mode() is None
    await bot.cmd_channel(upd(""), ctx_of(rig, ["https://t.me/MyChan"]))
    assert rig.core.state["channel"] == "@mychan"
    await bot.cmd_channel(upd(""), ctx_of(rig, ["-1001234"]))
    assert rig.core.state["channel"] == "-1001234"
    await bot.cmd_unit(upd(""), ctx_of(rig, ["500"]))
    assert rig.core.state["size_unit"] == 500


# ---- lệnh từ kênh ----
async def test_channel_signal_rules(rig):
    key = "KEY-1-000000000000"
    rig.fake.add(key, balance=1000)
    await add_key(rig, "Acc1", key)
    pos = rig.fake.accounts[key].positions

    await bot.handle_channel_text(rig.app, 1, "m #eth 1 10 2", 0, "kênh")       # bot đang dừng
    assert not pos
    rig.core.state.set(running=True)
    await bot.handle_channel_text(rig.app, 1, "m #eth 1 10 2", 0, "kênh")       # tin đã thấy
    await bot.handle_channel_text(rig.app, 2, "m #eth 1 10 2", 90, "kênh")      # tin cũ hơn 60 giây
    await bot.handle_channel_text(rig.app, 3, "chào cả nhà", 0, "kênh")
    await bot.handle_channel_text(rig.app, 4, "m #eth", 0, "kênh")              # thiếu size
    assert not pos
    await bot.handle_channel_text(rig.app, 5, "m #eth 1 10 2", 0, "kênh")       # size 1 = 1000 USDT
    assert pos[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.333)
    await bot.handle_channel_text(rig.app, 5, "m #eth 1 10 2", 0, "kênh-bot")   # cùng tin qua đường khác
    assert pos[("ETHUSDT", "BOTH")]["amt"] == pytest.approx(0.333)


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
    for text in ("/buy #eth 1000 10 2", "/close", "/addkey", "/keys", "/start", "/delkey Acc1", "hello"):
        assert not handled(app, message_update(app, 999, text)), text
        assert not handled(app, message_update(app, OWNER, text, "group", -500)), text
        assert not handled(app, message_update(app, 999, text, "group", OWNER)), text
    for text in ("/buy #eth 1000 10 2", "/close", "/addkey", "/keys", "/start", "/unknown"):
        assert handled(app, message_update(app, OWNER, text)), text


def test_setup_mode_only_reports_chat_id(tmp_path):
    cfg = make_cfg(tmp_path, owner=None)
    app = bot.build_application(cfg)
    assert "core" not in app.bot_data and len(app.handlers[0]) == 1
    assert app.handlers[0][0].callback is bot.setup_reply


def test_chunks():
    parts = bot.chunks("\n".join(["x" * 100] * 100), 1000)
    assert all(len(p) <= 1000 for p in parts) and "".join(parts).count("x") == 10000
