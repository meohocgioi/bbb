"""/buyb /sellb /closeb: 2 bot nối với nhau qua 127.0.0.1. Ở đây bot "kia" là chính bot này (cùng sàn giả),
nên 1 lệnh /buyb mở 2 lần trên mỗi acc: 1 lần ở bot gõ lệnh, 1 lần qua cổng nối."""
import asyncio
import json
import os
import time

import pytest

from bbb import app
from tests.test_app import K1

SECRET = "test-secret-0123456789"


@pytest.fixture
async def peer(bot, monkeypatch):
    srv = await asyncio.start_server(app.pair_serve, "127.0.0.1", 0)
    port = srv.sockets[0].getsockname()[1]
    monkeypatch.setenv("PAIR_PEER", f"127.0.0.1:{port}")
    monkeypatch.setenv("PAIR_SECRET", SECRET)
    monkeypatch.setattr(app, "order_gate", asyncio.Lock())
    app.pair_seen.clear()
    yield port
    srv.close()
    await srv.wait_closed()


def signed(text, env="mainnet", secret=SECRET, ts=None, nonce="n1"):
    ts = int(time.time()) if ts is None else ts
    return json.dumps({"ts": ts, "nonce": nonce, "text": text, "from": "BabyBB", "env": env,
                       "sig": app.pair_sign(secret.encode(), ts, nonce, text, "BabyBB", env)}).encode()


async def test_buyb_runs_here_and_on_the_other_bot(bot, peer):
    await bot.say("/BuyB eth 300 10 2")
    await bot.drain()
    assert abs(bot.pos(K1)["amt"] - 0.2) < 1e-9, "1 lần ở bot này + 1 lần qua cổng nối"
    texts = bot.tg.texts()
    assert any(t == "🔗 Lệnh từ BBB: /buy #ETH 300 10 2" for t in texts)
    rep = next(t for t in texts if t.startswith("🔗 Kết quả bên BBB"))
    assert "[/buy] Long ETHUSDT" in rep and "✅ Acc1" in rep


async def test_sellb_and_closeb(bot, peer):
    await bot.say("/sellb #eth 300 10 2")
    await bot.drain()
    assert abs(bot.pos(K1)["amt"] + 0.2) < 1e-9
    await bot.refresh()
    await bot.say("/closeb eth")
    await bot.drain()
    assert bot.pos(K1) is None
    rep = next(t for t in bot.tg.texts() if t.startswith("🔗 Kết quả bên BBB") and "Short" not in t.split("\n")[1])
    assert "ETH" in rep


async def test_incomplete_buyb_runs_nowhere(bot, peer):
    for t in ("/buyb btc 500", "/buyb", "/buyb 4 1000 5 3", "/closeb 50"):
        bot.tg.clear()
        await bot.say(t)
        assert ("Chưa vào lệnh ở bot nào" in bot.tg.last()) or ("Chưa đóng gì ở cả 2 bot" in bot.tg.last()), t
    assert bot.pos(K1) is None and not any("Lệnh từ" in t for t in bot.tg.texts())


async def test_not_paired_runs_nowhere(bot, monkeypatch):
    monkeypatch.delenv("PAIR_PEER", raising=False)
    monkeypatch.setenv("PAIR_SECRET", SECRET)
    await bot.say("/buyb #eth 300 10 2")
    assert "chưa được nối" in bot.tg.last() and bot.pos(K1) is None


async def test_peer_down_is_reported_and_this_bot_still_trades(bot, peer, monkeypatch):
    monkeypatch.setenv("PAIR_PEER", "127.0.0.1:1")
    await bot.say("/buyb #eth 300 10 2")
    await bot.drain()
    assert abs(bot.pos(K1)["amt"] - 0.1) < 1e-9
    assert any("BabyBB KHÔNG chạy lệnh: không kết nối được" in t for t in bot.tg.texts())


async def test_wrong_secret_is_refused_unsigned(bot, peer):
    r, secret, _ = await app.pair_handle(signed("/buy #eth 300 10 2", secret="another-secret-9876543210"))
    assert not r["ok"] and "sai chữ ký" in r["err"] and secret == b""
    await bot.drain()
    assert bot.pos(K1) is None


async def test_replay_old_mixed_env_and_other_commands_are_refused(bot, peer):
    r, *_ = await app.pair_handle(signed("/status", nonce="a"))
    assert not r["ok"] and "chỉ nhận" in r["err"]
    r, *_ = await app.pair_handle(signed("/buy #eth 300 10 2", env="demo", nonce="b"))
    assert not r["ok"] and "demo" in r["err"]
    r, *_ = await app.pair_handle(signed("/buy #eth 300 10 2", ts=int(time.time()) - 120, nonce="c"))
    assert not r["ok"] and "cũ" in r["err"]
    r, *_ = await app.pair_handle(signed("/close", nonce="d"))
    assert r["ok"]
    r, *_ = await app.pair_handle(signed("/close", nonce="d"))
    assert not r["ok"] and "gửi lại" in r["err"]
    await bot.drain()
    assert bot.pos(K1) is None


def test_listen_only_on_this_machine(monkeypatch):
    assert app.pair_addr("0.0.0.0:47101") is None and app.pair_addr("10.0.0.1:47101") is None
    assert app.pair_addr("127.0.0.1:47101") == ("127.0.0.1", 47101)
    monkeypatch.setenv("PAIR_SECRET", "short")
    assert app.pair_secret() == b""
