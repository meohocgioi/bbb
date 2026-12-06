import asyncio
import json
import time

import httpx
import pytest
from cryptography.fernet import Fernet

from bbb import app, binance, trading
from bbb.keystore import KeyStore
from tests.fake_binance import FakeBinance

OWNER = 42
_real_sleep = asyncio.sleep


async def fast_sleep(_=0, *a, **k):
    await _real_sleep(0)


@pytest.fixture
def fake(monkeypatch):
    monkeypatch.setattr(trading.asyncio, "sleep", fast_sleep)     # cùng module asyncio với app
    return FakeBinance()


class FakeTelegram:
    """Bot API giả: ghi lại mọi lời gọi, trả message_id tăng dần."""

    def __init__(self):
        self.calls = []          # (method, params)
        self.mid = 100
        self.rich = True         # False: Telegram không có sendRichMessage -> bot phải gửi bản chữ
        self.deleted = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        method = request.url.path.rsplit("/", 1)[1]
        ctype = request.headers.get("content-type", "")
        if ctype.startswith("application/json"):
            params = json.loads(request.content or b"{}")
        else:
            params = {"_multipart": True, "_size": len(request.content)}
        self.calls.append((method, params))
        if method == "sendRichMessage" and not self.rich:
            return httpx.Response(404, json={"ok": False, "error_code": 404, "description": "Not Found"})
        if method in ("deleteMessage", "deleteMessages"):
            self.deleted += params.get("message_ids") or [params.get("message_id")]
            return httpx.Response(200, json={"ok": True, "result": True})
        if method.startswith("send") or method.startswith("edit"):
            if method.startswith("send"):
                self.mid += 1
            return httpx.Response(200, json={"ok": True, "result": {"message_id": self.mid}})
        return httpx.Response(200, json={"ok": True, "result": True})

    def sent(self, method=None):
        return [p for m, p in self.calls if method in (None, m)]

    def texts(self):
        """Mọi nội dung bot đã gửi / sửa, dạng chữ (rich message được dồn thành chữ)."""
        out = []
        for m, p in self.calls:
            if "text" in p and m != "answerCallbackQuery":
                out.append(p["text"])
            if "rich_message" in p:
                out.append(json.dumps(p["rich_message"], ensure_ascii=False))
        return out

    def last(self):
        return self.texts()[-1]

    def answers(self):
        return [p.get("text", "") for m, p in self.calls if m == "answerCallbackQuery"]

    def clear(self):
        self.calls.clear()


class Bot:
    """Bot thật (bbb.app) nối với sàn giả + Telegram giả; lệnh được đưa vào như Telegram gửi tới."""

    def __init__(self, fake, tg):
        self.fake, self.tg, self._mid = fake, tg, 5000

    async def drain(self):
        """Chờ mọi việc chạy nền (gửi tin, đặt TP/SL sau khi khớp...) xong."""
        for _ in range(200):
            tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()]
            if not tasks:
                return
            await asyncio.wait(tasks, timeout=5)
        raise AssertionError("việc chạy nền không kết thúc")

    async def say(self, text, chat=OWNER, user=OWNER, kind="private", age=0):
        self._mid += 1
        await app.handle_update({"update_id": self._mid, "message": {
            "message_id": self._mid, "date": time.time() - age, "text": text,
            "chat": {"id": chat, "type": kind}, "from": {"id": user}}})
        await self.drain()
        return self._mid

    async def press(self, data, mid=None, user=OWNER, chat=OWNER):
        self._mid += 1
        await app.handle_update({"update_id": self._mid, "callback_query": {
            "id": str(self._mid), "data": data, "from": {"id": user},
            "message": {"message_id": mid or app.live.get("mid"), "chat": {"id": chat, "type": "private"}}}})
        await self.drain()

    async def refresh(self):
        await asyncio.gather(*(app.refresh_one(c) for c in app.clients))
        app.prices.update(t=time.time(), map=dict(self.fake.prices))

    def pos(self, key, sym="ETHUSDT", ps="BOTH"):
        return self.fake.accounts[key].positions.get((sym, ps))

    def algo(self, key, kind=None):
        return [o for o in self.fake.accounts[key].algo.values() if kind in (None, o["orderType"])]


@pytest.fixture
async def bot(fake, tmp_path, monkeypatch):
    tg = FakeTelegram()
    saved = {k: getattr(app, k) for k in ("DATA_DIR", "CONFIG_PATH", "BAL_LOG", "PENDING", "store", "transport", "tg_http",
                                          "clients", "time_offset")}
    app.DATA_DIR = str(tmp_path)
    app.CONFIG_PATH, app.BAL_LOG, app.PENDING = (str(tmp_path / n) for n in ("state.json", "balance_log.csv", "update_pending"))
    app.cfg.clear()
    app.cfg.update(json.loads(json.dumps(app.DEFAULT_CFG)))
    app.cfg.update(bot_token="123456:TEST", bot_owner_id=str(OWNER), env="mainnet")
    for d in (app.status, app.instruments, app.risk_tiers, app.lev_cache, app.sym_cfg, app.symcfg_ok, app.ws_trade, app.order_stat, app.lane_stat, app.pos_dirty, app._per_cache, app._reason_cache, 
              app.per_msgs, app._ignored):
        d.clear()
    for s in (app.own_orders, app.om_used, app._rz_tried, app._watch_seen):
        s.clear()
    app.close_events.clear()
    app._watch_boot = 0.0
    app.logs.clear()
    app.live.clear()
    app.live.update({"chat": None, "mid": None, "rich": True, "sig": "", "t": 0.0, "wait": 0.0, "confirm": None})
    app.botst.clear()
    app.botst.update({"ok": True, "err": "", "last": 0, "name": "@test", "token": ""})
    app.clients = []
    app.transport = binance.Transport("https://fapi.test", "https://api.test",
                                      http=httpx.AsyncClient(transport=fake.transport()))
    app.tg_http = httpx.AsyncClient(transport=httpx.MockTransport(tg.handle))
    app.store = KeyStore(tmp_path / "keys.enc", Fernet.generate_key().decode())
    for i in (1, 2):
        fake.add(f"key-acc{i}-0123456789", balance=1000.0)
        app.store.put(f"Acc{i}", f"key-acc{i}-0123456789", "s3cret")
    app.rebuild_clients()
    await app.sync_time()
    await app.load_instruments()
    await app.load_tiers()
    b = Bot(fake, tg)
    await b.refresh()
    yield b
    await b.drain()
    await app.transport.aclose()
    await app.tg_http.aclose()
    for k, v in saved.items():
        setattr(app, k, v)
