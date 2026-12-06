"""Kiểm tra /buyb /sellb /closeb trên DEMO: bản này (BBB, Binance Demo) + BabyBB demo đang chạy (Bybit Demo) qua cổng nối 2 bot.

Dừng bbb-demo trước (BabyBB demo vẫn chạy), chạy với cùng .env và biến PAIR_* như service:
    PAIR_LISTEN=127.0.0.1:47202 PAIR_PEER=127.0.0.1:47201 PAIR_SECRET_FILE=/home/bot/.pair-demo.secret .venv/bin/python tools/pair_check.py
Tin trả lời được gửi THẬT qua bot Telegram demo.
"""
import asyncio
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bbb import app  # noqa: E402

calls = []
real_api = app.bot_api


async def spy(method, _timeout=8, _quiet=False, **p):
    r = await real_api(method, _timeout=_timeout, _quiet=_quiet, **p)
    if method not in ("getUpdates", "getMe"):
        calls.append((method, r.get("ok"), str(p.get("text") or "").replace("\n", " | ")[:400]))
    return r

app.bot_api = spy


def pos():
    return {c.name: [(p["symbol"], p["side"], p["size"]) for p in (app.status.get(c.name) or {}).get("positions", [])]
            for c in app.clients}


async def say(text, wait):
    calls.clear()
    owner = int(app.cfg["bot_owner_id"])
    await app.handle_update({"update_id": 1, "message": {"message_id": 1, "date": int(time.time()), "text": text,
                                                         "chat": {"id": owner, "type": "private"}, "from": {"id": owner}}})
    await asyncio.sleep(wait)
    await asyncio.gather(*(app.refresh_one(c) for c in app.clients))
    print(f"\n>>> {text}   pos={pos()}")
    for c in calls:
        if c[0] in ("sendMessage", "sendRichMessage") and c[2]:
            print("   ", "ok" if c[1] else "FAIL", "::", c[2])


async def main():
    keep = asyncio.create_task(app.main())  # noqa: F841
    for _ in range(40):
        await asyncio.sleep(1)
        if app.botst.get("ok") and app.instruments and app.clients and all((app.status.get(c.name) or {}).get("t") for c in app.clients):
            break
    assert app.cfg["env"] == "demo", "chỉ chạy với bản demo"
    print("ready:", app.VERSION, app.cfg["env"], app.botst.get("name"), pos())
    for t, w in [("/buyb btc 500", 3), ("/SellB #eth 300 5 2", 12), ("/buyb 1000shib 100 5 2", 12), ("/closeb eth", 12),
                 ("/closeb #1000shib", 14)]:
        await say(t, w)
    print("\nFINAL", pos())
    os._exit(0)

asyncio.run(main())
