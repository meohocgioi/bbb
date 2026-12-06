"""Chạy thử từng lệnh và từng nút của bot trên Binance Demo Trading (tiền ảo), không cần bấm tay.

Dùng kho key và .env của một bản bot chạy BINANCE_ENV=demo (key demo được thêm bằng /addkey như bình thường).
Tin nhắn Telegram KHÔNG gửi đi: script đóng vai chủ bot, đưa lệnh vào bot và in lại câu trả lời.
Dừng service của bản demo trước khi chạy (2 bản cùng chạy sẽ cùng đặt lệnh):

    sudo systemctl stop bbb-demo && .venv/bin/python tools/demo_check.py; sudo systemctl start bbb-demo
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time

import httpx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bbb import app  # noqa: E402
from bbb.config import load_config  # noqa: E402
from bbb.keystore import KeyStore  # noqa: E402

COIN = os.environ.get("DEMO_COIN", "ETH")
SYM = COIN + "USDT"
SIZE = float(os.environ.get("DEMO_SIZE", "200"))
results = []          # (bước, ok, ghi chú)


class Tg:
    """Telegram giả: ghi lại tin bot gửi, không gửi đi đâu cả."""

    def __init__(self):
        self.calls, self.mid = [], 1000

    def handle(self, request):
        method = request.url.path.rsplit("/", 1)[1]
        ct = request.headers.get("content-type", "")
        p = json.loads(request.content or b"{}") if ct.startswith("application/json") else {"_multipart": len(request.content)}
        self.calls.append((method, p))
        if method.startswith("send"):
            self.mid += 1
        return httpx.Response(200, json={"ok": True, "result": {"message_id": self.mid} if method.startswith(("send", "edit"))
                                         else True})

    def texts(self, since=0):
        out = []
        for m, p in self.calls[since:]:
            if "text" in p and m != "answerCallbackQuery":
                out.append(p["text"])
            if "rich_message" in p:
                out.append(" ".join(_strings(p["rich_message"])))
        return out

    def keyboard(self):
        for m, p in reversed(self.calls):
            kb = (p.get("reply_markup") or {}).get("inline_keyboard")
            if kb:
                return [b for row in kb for b in row]
        return []


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("type", "callback_data", "align", "size", "media"):
                yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


tg = Tg()
_mid = [5000]


async def settle(secs=1.5):
    """Chờ việc chạy nền của bot (đặt TP/SL sau khi khớp, gửi tin...) xong."""
    end = time.time() + 20
    while time.time() < end:
        tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()
                 and getattr(t, "_bg_loop", False) is False]
        if not tasks:
            break
        await asyncio.wait(tasks, timeout=1)
    await asyncio.sleep(secs)
    await refresh()


async def refresh():
    await asyncio.gather(*(app.refresh_one(c) for c in app.clients))
    rows = await app.transport.public("/fapi/v2/ticker/price")
    app.prices.update(t=time.time(), map={r["symbol"]: float(r["price"]) for r in rows})


async def say(text):
    _mid[0] += 1
    owner = int(app.cfg["bot_owner_id"])
    n = len(tg.calls)
    await app.handle_update({"update_id": _mid[0], "message": {"message_id": _mid[0], "date": time.time(), "text": text,
                                                               "chat": {"id": owner, "type": "private"}, "from": {"id": owner}}})
    await settle()
    return "\n".join(tg.texts(n))


async def press(data, mid=None):
    _mid[0] += 1
    owner = int(app.cfg["bot_owner_id"])
    n = len(tg.calls)
    await app.handle_update({"update_id": _mid[0], "callback_query": {
        "id": str(_mid[0]), "data": data, "from": {"id": owner},
        "message": {"message_id": mid or app.live.get("mid"), "chat": {"id": owner, "type": "private"}}}})
    await settle()
    return "\n".join(tg.texts(n))


async def run_loop(fn, cond, secs):
    task = asyncio.create_task(fn())
    task._bg_loop = True
    try:
        end = time.time() + secs
        while time.time() < end:
            if cond():
                await asyncio.sleep(1)
                return True
            await asyncio.sleep(0.5)
        return cond()
    finally:
        task.cancel()


def check(step, ok, note=""):
    results.append((step, bool(ok), note))
    print(f"{'✅' if ok else '❌'} {step}" + (f" — {note}" if note else ""), flush=True)


def show(text, n=600):
    t = text.replace("\n", " | ")
    print("   ↳ " + (t[:n] + ("…" if len(t) > n else "")), flush=True)


async def exch(c):
    """Trạng thái thật trên sàn demo của 1 acc: (position, [TP/SL/Trailing đang chờ])."""
    pos = [p for p in await c.position_risk(SYM)]
    algo = await c.open_algo_orders(SYM)
    return pos, algo


def kinds(algo):
    return sorted(app.algo_kind(o) or "?" for o in algo)


async def manual_close_check(c0):
    # Vào lệnh bằng bot rồi đóng HẾT bằng tay trên app Binance (lệnh không mang mã bbb-):
    # bot phải báo "Đóng tay" (không "?"), /status hết position, không còn TP / SL / Trailing của bot treo trên sàn
    t = await say(f"/buy #{COIN.lower()} {SIZE:g} 10 2")
    await say("/status")
    await press("m:trail")
    t = await press("tr:3")
    if "Gỡ TP" in t:
        await press("trtp:0", mid=tg.mid)          # giữ TP, thêm Trailing
    pos, algo = await exch(c0)
    check("Mở bằng bot + TP + SL + Trailing", pos and float(pos[0]["positionAmt"]) > 0 and kinds(algo) == ["sl", "tp", "trail"],
          str(kinds(algo)))
    orphan = asyncio.create_task(app.orphan_loop()); orphan._bg_loop = True
    try:
        for _ in range(3):                      # orphan_loop thấy position đang mở (như lúc bot chạy thật)
            await refresh(); await asyncio.sleep(2.5)
        n = len(tg.calls)
        amt = float(pos[0]["positionAmt"])
        await c0.market_order(SYM, "SELL", app.fmt(app.D(str(abs(amt)))), pos[0].get("positionSide", "BOTH"), True,
                              f"android_{int(time.time())}")
        await asyncio.sleep(1.5)
        _, algo_now = await exch(c0)
        print(f"   ↳ ngay sau khi đóng tay, Binance tự huỷ: {'tất cả' if not algo_now else 'chưa, còn ' + str(kinds(algo_now))}",
              flush=True)
        await refresh()
        for e in app.close_events:
            e["t"] -= 5
        ok = await run_loop(app.close_watch_loop, lambda: any("đã đóng" in x for x in tg.texts(n)), 40)
        t = "\n".join(tg.texts(n))
        check("Đóng hết bằng tay trên app → bot báo ✋ Đóng tay", ok and "✋ Đóng tay" in t and "Chưa rõ" not in t); show(t, 400)
        end = time.time() + 30
        while time.time() < end:
            await refresh(); await asyncio.sleep(2.5)
            pos, algo = await exch(c0)
            if not algo:
                break
        check("   không còn TP / SL / Trailing của bot treo trên sàn", not pos or float(pos[0]["positionAmt"]) == 0
              and not algo, str(kinds(algo)))
        st = [p for p in app.status[c0.name]["positions"] if p["symbol"] == SYM]
        t = await say("/status")
        check("   /status không còn position", not st, str(st)[:80])
    finally:
        orphan.cancel()


async def per_reset_check(c0):
    """/resetper: hỏi xác nhận → reset → /per chỉ tính lệnh đóng sau mốc → ↩️ quay về mốc cũ."""
    def total(kind):
        return int(re.search(r"Tổng: (\d+) lệnh", per[kind]).group(1)) if per.get(kind) else -1
    per = {}

    async def build(*kinds):
        app._per_cache.clear()
        for k in kinds:
            per[k] = (await app.per_build(k))[0]
    pf0 = app.per_from()
    await build("m")
    before = total("m")
    t = await say("/resetper")
    go = next((b["callback_data"] for b in tg.keyboard() if b["callback_data"].startswith("pr:go:")), "")
    check("/resetper hỏi xác nhận (chưa reset)", "Reset /per" in t and go and app.per_from() == pf0); show(t, 400)
    t = await press("pr:x", mid=tg.mid)
    check("   ✖️ Huỷ → không đổi gì", "Đã huỷ" in t and app.per_from() == pf0)
    await say("/resetper")
    go = next(b["callback_data"] for b in tg.keyboard() if b["callback_data"].startswith("pr:go:"))
    mid = tg.mid
    t = await press(go, mid=mid); pf1 = app.per_from()
    bk = app.cfg["per_resets"][-1].get("backup")
    check("   ✅ Reset → mốc mới = bây giờ, balance_log được sao lưu", "Đã reset /per" in t and time.time() - pf1 < 60
          and (not os.path.exists(app.BAL_LOG) or (bk and os.path.exists(os.path.join(app.DATA_DIR, bk)))), bk); show(t, 400)
    await press(go, mid=mid)
    check("   Bấm ✅ lần 2 → không reset thêm", app.per_from() == pf1)
    await build("d", "w", "m", "h")
    check("/per sau reset: 0 lệnh ở 1 day / week / month", total("d") == total("w") == total("m") == 0,
          f"trước reset {before} lệnh trong tháng")
    check("   Position History sau reset: trống", "reset /per" in per["h"]); show(per["m"], 400)
    check("   Biểu đồ chỉ vẽ từ mốc reset", "từ reset" in per["m"] or "chưa đủ dữ liệu" in per["m"], per["m"].splitlines()[-1][:160])
    await say(f"/buy #{COIN.lower()} {SIZE:g} 10 2")
    await asyncio.sleep(2)
    await say("/close")
    await asyncio.sleep(4)
    await build("d", "m", "h")
    check("1 lệnh mở + đóng sau reset → /per tính đúng 1 lệnh", total("d") == total("m") == 1, f"{total('d')} / {total('m')}")
    check("   Position History có lệnh mới", COIN in per["h"]); show(per["h"], 300)
    await say("/resetper")
    t = await press("pr:undo", mid=tg.mid)
    check("↩️ Quay về mốc cũ", "Đã bỏ lần reset" in t and app.per_from() == pf0); show(t, 300)
    await build("m")
    check("   /per quay lại như trước (+ lệnh vừa đóng)", total("m") >= before + 1 if pf0 == 0 else total("m") >= 1,
          f"{before} → {total('m')}")


class _AllOpen:
    """Position History: mo chi tiet moi lenh (de thay ten tung acc)"""
    def __contains__(self, k):
        return True

    def __bool__(self):
        return True


async def rename_check(c0):
    """/rename: đổi tên acc ở mọi nơi (kho key, config, bộ nhớ, /keys, /status, /per, Position History, báo cáo đóng lệnh)."""
    old, new = c0.name, "rnchk"

    def rn_go():
        for m, p in reversed(tg.calls):
            kb = (p.get("reply_markup") or {}).get("inline_keyboard") or []
            for b in (b for row in kb for b in row):
                if str(b.get("callback_data", "")).startswith("rn:go:"):
                    return b["callback_data"]
        return ""

    def leftovers(name):
        out = []
        for k in ("plans", "tpsl_live", "tpsl_hist", "lev_known", "realized"):
            s = json.dumps(app.cfg.get(k), ensure_ascii=False)
            if f'"{name}"' in s or f'"{name}:' in s or f'"{name}|' in s or f"trail:{name}:" in s:
                out.append("cfg." + k)
        disk = open(app.CONFIG_PATH, encoding="utf-8").read()
        if f'"{name}"' in disk or f'"{name}:' in disk or f'"{name}|' in disk or f"trail:{name}:" in disk:
            out.append("state.json")
        if name in app.store.names():
            out.append("keys.enc")
        mem = [app.status, app.pos_dirty, app.symcfg_ok, app.ws_trade, app.orphan_known]
        tup = [app.lev_cache, app._per_cache, app.sym_cfg, app._reason_cache, app.own_orders, app._watch_seen]
        if any(name in d for d in mem) or any(isinstance(k, tuple) and k[0] == name for d in tup for k in d) \
                or any(c.name == name for c in app.clients):
            out.append("memory")
        return out

    async def hist(kind="h"):
        app._per_cache.clear()
        r = await app.per_build(kind, opened=_AllOpen())
        return r[0] + json.dumps(r[1], ensure_ascii=False)
    await say(f"/buy #{COIN.lower()} {SIZE:g} 10 2")
    await app.apply_template("p1", SYM)
    await refresh(); app.tpsl_snap()
    had = {k: [x for x in (app.cfg.get(k) or {}) if x.startswith((old + ":", "trail:" + old + ":", old + "|"))]
           for k in ("plans", "tpsl_live", "lev_known")}
    check("Chuẩn bị: có position + Order Template + TP/SL ghi theo tên acc", all(had.values()), str(had))
    h0 = await hist()
    t = await say("/rename"); check("/rename thiếu tên → hướng dẫn + danh sách acc", "Cách dùng" in t and old in t)
    t = await say(f"/rename khongco {new}"); check("/rename acc không có → báo lỗi", "Không có acc" in t)
    t = await say(f"/rename {old} a.b"); check("/rename tên mới có ký tự lạ → báo lỗi", "Tên mới chỉ gồm" in t)
    if len(app.clients) > 1:
        t = await say(f"/rename {old} {app.clients[1].name.lower()}"); check("/rename trùng tên acc khác → báo lỗi", "đã có acc khác" in t)
    t = await say(f"/rename {old.lower()} {new}")
    check("/rename hỏi xác nhận (chưa đổi, không phân biệt hoa thường)", rn_go() and "Đổi tên acc" in t and c0.name == old, t[:160])
    t = await press("rn:x", mid=tg.mid); check("   ✖️ Huỷ → không đổi gì", "Đã huỷ" in t and c0.name == old)
    await say(f"/rename {old} {new}")
    go, mid = rn_go(), tg.mid
    t = await press(go, mid=mid); show(t, 300)
    check("   ✅ Đổi tên", "Đã đổi tên" in t and c0.name == new and new in app.store.names())
    await press(go, mid=mid)
    check("   Bấm ✅ lần 2 → không đổi thêm", app.store.names().count(new) == 1 and c0.name == new)
    lo = leftovers(old); check("Không còn tên cũ trong kho key, state.json, bộ nhớ", not lo, str(lo))
    check("   Order Template / TP-SL / đòn bẩy đã chuyển sang tên mới",
          all(any(x.startswith((new + ":", "trail:" + new + ":", new + "|")) for x in (app.cfg.get(k) or {})) for k in had))
    check("   Key giữ nguyên, Binance vẫn nhận", (await c0.account()) is not None)
    t = await say("/keys"); check("/keys hiện tên mới", new in t and not re.search(rf"\b{re.escape(old)}\b", t))
    t = await say("/checkkey"); check("/checkkey hiện tên mới", new in t and "Số dư Futures" in t)
    await refresh()
    t = app.status_text(); check("/status hiện tên mới", new in t and not re.search(rf"\b{re.escape(old)}\b", t))
    h1 = await hist()
    check("Position History cũ hiện tên mới", new in h1 and not re.search(rf"\b{re.escape(old)}\b", h1),
          f"trước khi đổi có tên cũ: {bool(re.search(re.escape(old), h0))}")
    t = await say("/close"); await asyncio.sleep(4)
    check("Báo cáo đóng lệnh dùng tên mới", new in t and not re.search(rf"\b{re.escape(old)}\b", t)); show(t, 300)
    h2 = await hist()
    check("Position History (có lệnh vừa đóng) dùng tên mới", new in h2 and not re.search(rf"\b{re.escape(old)}\b", h2))
    for k in "dm":
        p = await hist(k)
        check(f"/per {k} dùng tên mới", new in p and not re.search(rf"\b{re.escape(old)}\b", p))
    await say(f"/rename {new} {old}")
    await press(rn_go(), mid=tg.mid)
    check(f"Đổi lại {new} → {old}: sạch tên tạm", c0.name == old and not leftovers(new), str(leftovers(new)))


async def main():
    conf = load_config()
    if conf.env != "demo":
        sys.exit("Chỉ chạy với BINANCE_ENV=demo (tiền ảo). Dừng lại.")
    app.DATA_DIR = os.path.abspath(str(conf.data_dir))
    app.CONFIG_PATH = os.path.join(app.DATA_DIR, "state.json")
    app.BAL_LOG = os.path.join(app.DATA_DIR, "balance_log.csv")
    app.PENDING = os.path.join(app.DATA_DIR, "update_pending")
    app.cfg.update(bot_token="0:demo-check", bot_owner_id=str(conf.owner_chat_id), env=conf.env)
    app.load_cfg()
    app.load_balance_log()
    app.store = KeyStore(conf.keystore_path, conf.secret_key)
    app.transport = app.Transport(conf.futures_url, conf.sapi_url)
    app.tg_http = httpx.AsyncClient(transport=httpx.MockTransport(tg.handle))
    app.botst.update(ok=True)
    app.rebuild_clients()
    if not app.clients:
        sys.exit("Chưa có key demo: /addkey trong bot demo trước.")
    await app.sync_time()
    print(f"Binance demo: {await app.load_instruments()} hợp đồng · {await app.load_tiers()} coin có bậc đòn bẩy · "
          f"{len(app.clients)} acc · lệch giờ {app.time_offset}ms", flush=True)
    await refresh()
    c0 = app.clients[0]

    # dọn position cũ của coin thử (nếu lần trước dừng giữa chừng)
    if any(p["symbol"] == SYM for c in app.clients for p in (app.status.get(c.name) or {}).get("positions") or []):
        await say(f"/close #{COIN.lower()}")

    if os.environ.get("DEMO_ONLY") == "per":
        await per_reset_check(c0)
        bad = [r for r in results if not r[1]]
        print(f"\nKẾT QUẢ: {len(results) - len(bad)}/{len(results)} bước đạt")
        return
    if os.environ.get("DEMO_ONLY") == "rename":
        await rename_check(c0)
        bad = [r for r in results if not r[1]]
        print(f"\nKẾT QUẢ: {len(results) - len(bad)}/{len(results)} bước đạt")
        return
    if os.environ.get("DEMO_ONLY") == "manual":
        await manual_close_check(c0)
        bad = [r for r in results if not r[1]]
        print(f"\nKẾT QUẢ: {len(results) - len(bad)}/{len(results)} bước đạt")
        return
    t = await say("/help"); check("/help", "/buy" in t and "/per" in t and "/update" in t)
    t = await say("/keys"); check("/keys", c0.name in t); show(t)
    t = await say("/checkkey"); check("/checkkey", "Số dư Futures" in t); show(t)
    for c in app.clients:                       # như symcfg_loop lúc bot chạy: chế độ ký quỹ + đòn bẩy từng coin
        await app.load_symcfg(c)
    check("Đọc chế độ ký quỹ + đòn bẩy từng coin (symbolConfig)", (c0.name, SYM) in app.sym_cfg,
          str(app.sym_cfg.get((c0.name, SYM))))
    t = await say("/lev max"); check("/lev max (báo Cross / Isolated)", "Cross Margin" in t or "Isolated" in t); show(t, 300)
    t = await say("/lev auto"); check("/lev auto", "AUTO" in t)
    t = await say("/buy eth 100"); check("/buy thiếu TP SL → hỏi lại, không vào", app.live.get("fill") and "TP" in t); show(t, 200)
    await say("huỷ")

    t = await say(f"/buy #{COIN.lower()} {SIZE:g} 10 2"); show(t, 900)
    pos, algo = await exch(c0)
    check(f"/buy #{COIN.lower()} {SIZE:g} 10 2: vào lệnh", pos and float(pos[0]["positionAmt"]) > 0, t.splitlines()[0][:90] if t else "")
    check("   TP + SL đặt trên sàn (algoOrder, closePosition)", kinds(algo) == ["sl", "tp"], str(kinds(algo)))
    check("   gửi /status ngay sau lệnh", app.live.get("mid"))
    st = app.status[c0.name]["positions"]
    p0 = next(p for p in st if p["symbol"] == SYM)
    check("   /status đọc được entry, phí, TP, SL", p0["avg"] > 0 and p0["fee"] > 0 and float(p0["tp"]) > 0 and float(p0["sl"]) > 0,
          f"entry {p0['avg']} · phí {p0['fee']:.4f} · TP {p0['tp']} · SL {p0['sl']} · x{p0['lev']}")

    t = await say("/status"); check("/status", "Long" in t and COIN in t); show(t, 500)
    for v in ("c1", "hb", "hb3", "hb2"):
        app.cfg["view"] = v
        tgs = [x for x in app.chart_targets() if x.get("entry")]
        await app.render_view(tgs)
        await app.edit_now()
        check(f"/status kiểu {v}", v in ("hb2", "hb3") or (app.live.get("pngs") or {}).get(SYM, b"")[:4] == b"\x89PNG")

    await press("m:tpsl"); await press("m:tp")
    t = await press("tp:5"); pos, algo = await exch(c0)
    tp = [o for o in algo if app.algo_kind(o) == "tp"]
    check("Edit TP 5%", tp and abs(float(tp[0]["triggerPrice"]) / p0["avg"] - 1.05) < 0.002, t.splitlines()[0][:80] if t else ""); show(t, 300)
    await press("m:sl")
    t = await press("sl:3"); pos, algo = await exch(c0)
    sl = [o for o in algo if app.algo_kind(o) == "sl"]
    check("Edit SL 3%", sl and abs(float(sl[0]["triggerPrice"]) / p0["avg"] - 0.97) < 0.002); show(t, 300)
    await press("m:tp")
    t = await press("tp:0"); pos, algo = await exch(c0)
    check("Remove TP", kinds(algo) == ["sl"], str(kinds(algo)))
    await press("m:tpsl")
    await press("ctp")
    t = await say("20 -4"); pos, algo = await exch(c0)
    check("Enter custom TP-SL (20 -4)", kinds(algo) == ["sl", "tp"]); show(t, 300)

    await press("m:trail")
    t = await press("tr:3")
    if "Gỡ TP" in t:
        t = await press("trtp:1", mid=tg.mid)
    pos, algo = await exch(c0)
    tr = [o for o in algo if app.algo_kind(o) == "trail"]
    check("Trailing Stop 3% (trên sàn)", tr and float(tr[0].get("callbackRate") or 0) == 3, json.dumps(
        {k: tr[0].get(k) for k in ("orderType", "callbackRate", "activatePrice", "quantity", "side")} if tr else {}))
    show(t, 300)
    await refresh()
    check("   /status thấy Trailing", "Trailing 3%" in (app.trail_note(SYM) or ""), app.trail_note(SYM) or "")
    await press("m:trail")
    t = await press("tr:0"); pos, algo = await exch(c0)
    check("Remove Trailing", not [o for o in algo if app.algo_kind(o) == "trail"]); show(t, 200)
    await press("m:trail"); await press("ctr")
    px = app.prices["map"][SYM]
    t = await say(f"2 all {px * 1.03:.2f}"); pos, algo = await exch(c0)
    tr = [o for o in algo if app.algo_kind(o) == "trail"]
    check("Custom Trailing có giá kích hoạt", tr and abs(float(tr[0].get("activatePrice") or 0) / (px * 1.03) - 1) < 0.002); show(t, 300)
    await press("m:trail"); await press("tr:0")

    await press("m:tpl")
    t = await press("tpl:v1")
    if "KHỚP LỆNH NGAY" in t:
        t = await press("tplok", mid=tg.mid)
    pos, algo = await exch(c0)
    check("Order Template TP v1", kinds(algo) == ["sl", "tp"], t.splitlines()[0][:80] if t else ""); show(t, 300)
    await press("m:tpl")
    t = await press("tpl:p1"); pos, algo = await exch(c0)
    check("Order Template Part-TP v1 (gỡ TP, SL −2%, bot tự chốt)", kinds(algo) == ["sl"] and app.cfg["plans"]); show(t, 300)
    await press("m:tpl")
    t = await press("tpl:x"); check("Huỷ template", not [k for k, v in app.cfg.get("plans", {}).items() if v.get("type") != "trail"])

    amt0 = float(pos[0]["positionAmt"])
    await press("m:close")
    t = await press("cp:30"); pos, algo = await exch(c0)
    check("Close Order 30%", pos and abs(float(pos[0]["positionAmt"]) / amt0 - 0.7) < 0.05, t[:90]); show(t, 300)
    await press("m:close"); await press("cc")
    info = app.cc_info(SYM)
    want = max(info["min"], round(info["total"] * 0.3, 2)) if info else 0
    t = await say(f"{want:.2f}"); pos2, _ = await exch(c0)
    check(f"Close Custom Size {want:.2f} USDT", pos2 and float(pos2[0]["positionAmt"]) < float(pos[0]["positionAmt"]) - 1e-12)
    show(t, 400)

    # đóng tay "trên app Binance" (lệnh không mang mã của bot) -> bot phải tự báo
    await refresh()
    n = len(tg.calls)
    p = next(p for p in app.status[c0.name]["positions"] if p["symbol"] == SYM)
    q = app.floor_step(app.D(p["size"]) / 2, app.instruments[SYM]["step"])
    await c0.market_order(SYM, "SELL", app.fmt(q), p.get("ps", "BOTH"), True, f"web_{int(time.time())}")
    await asyncio.sleep(1.5)
    await refresh()
    for e in app.close_events:
        e["t"] -= 5
    ok = await run_loop(app.close_watch_loop, lambda: any("đã đóng" in x for x in tg.texts(n)), 40)
    t = "\n".join(tg.texts(n))
    check("Báo đóng tay trên sàn (close watch)", ok and "Đóng tay" in t); show(t, 400)

    # TP thật sự khớp trên sàn: đặt TP sát giá rồi chờ
    await refresh()
    p = next(p for p in app.status[c0.name]["positions"] if p["symbol"] == SYM)
    n = len(tg.calls)
    px = app.prices["map"][SYM]
    ok_tp, err = (False, "bỏ qua") if os.environ.get("DEMO_SKIP_TP") else await app.set_tpsl_one(c0, p, tp=px * 1.0008, sl=px * 0.9992)
    check("Đặt TP / SL sát giá để chờ khớp", ok_tp, err)
    hit = False
    if ok_tp:
        end = time.time() + 240
        while time.time() < end and not hit:
            await asyncio.sleep(3)
            await refresh()
            hit = not any(x["symbol"] == SYM for x in app.status[c0.name]["positions"])
        for e in app.close_events:
            e["t"] -= 5
        ok = hit and await run_loop(app.close_watch_loop, lambda: any("đã đóng" in x for x in tg.texts(n)), 40)
        t = "\n".join(tg.texts(n))
        check("TP / SL khớp trên sàn → bot báo lý do + PnL", ok and ("🏁 TP" in t or "💀 SL" in t)); show(t, 400)
        pos, algo = await exch(c0)
        check("   không còn lệnh chờ treo", not algo, str(kinds(algo)))

    await say("/close")
    t = await say(f"/sell #{COIN.lower()} {SIZE:g} 5 3"); pos, algo = await exch(c0)
    check("/sell (Short) + TP/SL", pos and float(pos[0]["positionAmt"]) < 0 and kinds(algo) == ["sl", "tp"]); show(t, 400)
    t = await say(f"/close #{COIN.lower()}"); pos, algo = await exch(c0)
    check(f"/close #{COIN.lower()}: phí + PnL thật", not pos and "ước tính" not in t and "Đã đóng" in t); show(t, 500)
    check("   gỡ hết lệnh chờ", not algo)

    t = await say(f"/buy #{COIN.lower()} 1 10 2"); check("Size quá nhỏ → nút Open Minimum Order", "Open Minimum" in t); show(t, 300)
    btn = next((b for b in tg.keyboard() if b.get("callback_data", "").startswith("om:")), None)
    if btn:
        t = await press(btn["callback_data"], mid=tg.mid); pos, _ = await exch(c0)
        check("Bấm Open Minimum Order", pos and float(pos[0]["positionAmt"]) > 0); show(t, 200)
    t = await say("/close"); pos, _ = await exch(c0)
    check("/close (tất cả)", not pos)

    t = await say("/lev 5"); t = await say(f"/buy #{COIN.lower()} {SIZE:g} 10 2"); pos, _ = await exch(c0)
    lev = round(abs(float(pos[0]["notional"])) / float(pos[0]["initialMargin"])) if pos else 0
    check("/lev 5 rồi /buy → đòn bẩy x5", lev == 5, f"x{lev}")
    await say("/lev auto"); await say("/close")

    if os.environ.get("DEMO_ALLIN") == "1":
        t = await say(f"/sellall #{COIN.lower()} 5 3"); pos, algo = await exch(c0)
        check("/sellall (toàn bộ vốn, đòn bẩy max)", pos and float(pos[0]["positionAmt"]) < 0); show(t, 400)
        await say("/close")

    await manual_close_check(c0)

    await asyncio.sleep(2)
    app._per_cache.clear()
    t = await say("/per"); check("/per 1 day", "1 day" in t and "Tổng" in t); show(t, 500)
    for k, lab in (("w", "This week"), ("m", "This Month")):
        t = await press(f"pf:{k}", mid=tg.mid); check(f"/per {lab}", lab in t)
    t = await press("ph", mid=tg.mid)
    check("Position History (lý do đóng)", "Position History" in t and COIN in t and ("TP" in t or "SL" in t or "Đóng tay" in t))
    show(t, 700)
    await per_reset_check(c0)
    t = await say("/setting"); check("/setting", "Setting" in t and "WebSocket" in t)
    t = await press("st:ws", mid=tg.mid); t = await press("wsx:1", mid=tg.mid)
    check("/setting → WebSocket Bật", app.cfg.get("ws_orders") is True)
    t = await say(f"/buy #{COIN.lower()} {SIZE:g} 10 2"); pos, _ = await exch(c0)
    check("   Demo không có WebSocket API → lệnh vẫn vào bằng đường thường", pos and float(pos[0]["positionAmt"]) > 0)
    await say("/close")
    app.cfg["ws_orders"] = False; app.save_cfg()
    t = await say("/debug"); check("/debug", "Debug" in t and "demo" in t); show(t, 300)
    t = await say("/update"); check("/update (đang là bản mới nhất)", "mới nhất" in t or "Đã update" in t, t[:100])
    bad = [r for r in results if not r[1]]
    print(f"\nKẾT QUẢ: {len(results) - len(bad)}/{len(results)} bước đạt" + ("" if not bad else " — chưa đạt: " + "; ".join(r[0] for r in bad)))
    await app.transport.aclose()
    await app.tg_http.aclose()


if __name__ == "__main__":
    asyncio.run(main())
