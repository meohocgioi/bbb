

# ============================================================================
# /buyb /sellb /closeb — giong BabyBB 1.43.0 (cung giao thuc; 2 bot noi voi nhau qua 127.0.0.1)
# ============================================================================
import contextvars, hashlib, hmac

# ----------------------------------------------------------------------------
# Lenh chay o CA 2 bot (/buyb /sellb /closeb): BabyBB (Bybit) va BBB (Binance) chay tren cung 1 may,
# noi voi nhau qua 127.0.0.1 (khong ra Internet), moi lenh ky HMAC bang PAIR_SECRET chung.
# Bat bang bien moi truong: PAIR_LISTEN=127.0.0.1:cong_cua_bot_nay  PAIR_PEER=127.0.0.1:cong_bot_kia
# PAIR_SECRET=chuoi_bi_mat (>= 16 ky tu, giong nhau o 2 bot) hoac PAIR_SECRET_FILE=duong_dan. Khong dat -> tat.
# ----------------------------------------------------------------------------
PAIR_CMDS = {"/buyb": "/buy", "/sellb": "/sell", "/closeb": "/close"}
PAIR_SELF = "BBB"
PAIR_OTHER = "BabyBB"
PAIR_TIMEOUT = 45          # cho bot kia bao ket qua toi da 45s (lenh van chay tiep ben do neu lau hon)
PAIR_MAX_AGE = 30          # lenh noi 2 bot cu hon 30s -> bo (chong gui lai)
pair_cap = contextvars.ContextVar("pair_cap", default=None)    # bot kia gui lenh -> ghi lai tin ket qua dau tien
pair_seen = {}


def pair_addr(v):
    """'127.0.0.1:47101' -> ('127.0.0.1', 47101). Chi nhan dia chi trong cung may."""
    host, _, port = str(v or "").strip().rpartition(":")
    host = host.strip("[]") or "127.0.0.1"
    if host not in ("127.0.0.1", "localhost", "::1"):
        return None
    try:
        port = int(port)
    except ValueError:
        return None
    return (host, port) if 0 < port < 65536 else None


def pair_secret():
    s = os.environ.get("PAIR_SECRET", "").strip()
    f = os.environ.get("PAIR_SECRET_FILE", "").strip()
    if not s and f:
        try:
            with open(f, encoding="utf-8") as fh:
                s = fh.read().strip()
        except OSError:
            s = ""
    return s.encode() if len(s) >= 16 else b""


def pair_conf():
    return pair_addr(os.environ.get("PAIR_LISTEN")), pair_addr(os.environ.get("PAIR_PEER")), pair_secret()


def pair_sign(secret, *parts):
    return hmac.new(secret, "\n".join(str(p) for p in parts).encode(), hashlib.sha256).hexdigest()


def pair_num(x):
    s = f"{float(x):.8f}".rstrip("0").rstrip(".")
    return s or "0"


def pair_live(env):
    return str(env or "mainnet") == "mainnet"


def pair_local(cmd, args):
    """/buyb ... -> (lenh cho bot nay, lenh gui bot kia, None) | (None, None, ly do). Chi nhan lenh DAY DU, 1 cach hieu:
    thieu / sai -> KHONG chay o bot nao (khong hoi dien tiep nhu /buy, vi phan dien chi o 1 bot)."""
    base = PAIR_CMDS[cmd]
    text = " ".join([base] + list(args))
    if base == "/close":
        if not args or [a.lower() for a in args] == ["all"]:
            return text, "/close", None
        tk = order_tok(args[0]) if len(args) == 1 else ("bad", "")
        if tk[0] == "coin":
            return text, "/close #" + str(tk[1]).upper(), None
        return None, None, ("⚠️ Chưa đóng gì ở cả 2 bot — /closeb chỉ nhận 2 kiểu:\n"
                            "• /closeb → đóng TOÀN BỘ position ở cả 2 bot\n"
                            "• /closeb btc → chỉ đóng BTC ở cả 2 bot")
    b = parse_order(text)
    if b is None or b["err"] is not None or b["missing"]:
        why = order_why(b) if b is not None and b["err"] is not None else \
            (f"Thiếu {fill_names(b['missing'])}.\n" if b is not None else "")
        return None, None, (f"⚠️ Chưa vào lệnh ở bot nào. {why}"
                            f"{cmd} phải gõ đủ cả 4 phần: {cmd} #coin size tp sl. Vd: {cmd} #btc 500 5 1")
    return text, f"{base} #{b['coin']} {pair_num(b['size'])} {pair_num(b['tp'])} {pair_num(b['sl'])}", None


def pair_map(text):
    """Ten coin bot kia gui co the la cach viet cua san kia (Bybit SHIB1000 / Binance 1000SHIB, 1MBABYDOGE / 1000000BABYDOGE...)
    -> san nay khong co ten do thi doi ve ten goc de coin_cands() cua bot nay tu tim dung hop dong."""
    w = text.split()
    if len(w) < 2 or not w[1].startswith("#"):
        return text
    c = w[1][1:].upper()
    pool = set(instruments) | set(open_symbols())
    if any(s in pool for s in coin_cands(c)):
        return text
    m = re.match(r"^(?:1000000|10000|1000|1M)([A-Z][A-Z0-9]*)$", c) or re.match(r"^([A-Z][A-Z0-9]*?)1000$", c)
    if m and any(s in pool for s in coin_cands(m.group(1))):
        w[1] = "#" + m.group(1)
        return " ".join(w)
    return text


def pair_capture(text):
    """Goi tu _send / _send_rich: dang chay lenh bot kia gui -> giu lai tin ket qua dau tien de bao ve bot kia."""
    c = pair_cap.get()
    if c is not None and not c:
        c.append(str(text or ""))


async def pair_call(text):
    """Gui lenh sang bot kia, cho ket qua. Khong bao gio raise.
    -> {ok, name, env, text} | {ok: False, err, sent: True = da gui nhung khong ro ket qua}"""
    _, peer, secret = pair_conf()
    if not peer or not secret:
        return {"ok": False, "err": "bot này chưa được nối với " + PAIR_OTHER}
    ts, nonce = int(time.time()), os.urandom(12).hex()
    env = str(cfg.get("env") or "mainnet")
    req = {"ts": ts, "nonce": nonce, "text": text, "from": PAIR_SELF, "env": env,
           "sig": pair_sign(secret, ts, nonce, text, PAIR_SELF, env)}
    w, sent = None, False
    try:
        r, w = await asyncio.wait_for(asyncio.open_connection(*peer), 3)
        w.write(json.dumps(req).encode() + b"\n")
        await w.drain()
        sent = True
        line = await asyncio.wait_for(r.readline(), PAIR_TIMEOUT + 10)
        if not line:
            return {"ok": False, "err": f"{PAIR_OTHER} ngắt kết nối, không trả lời", "sent": True}
        j = json.loads(line)
        if isinstance(j, dict) and j.get("ok") is False and not j.get("sig"):
            return {"ok": False, "err": str(j.get("err") or "từ chối")}       # bi tu choi truoc khi chay (vd sai PAIR_SECRET)
        if not isinstance(j, dict) or not hmac.compare_digest(
                str(j.get("sig") or ""), pair_sign(secret, nonce, j.get("ok"), j.get("text") or "", j.get("err") or "")):
            return {"ok": False, "err": "câu trả lời không đúng chữ ký", "sent": True}
        return j
    except asyncio.TimeoutError:
        return {"ok": False, "err": "quá thời gian chờ", "sent": sent}
    except (OSError, ValueError) as e:
        return {"ok": False, "err": f"không kết nối được ({type(e).__name__})", "sent": sent}
    finally:
        if w is not None:
            try:
                w.close()
            except Exception:
                pass


async def pair_handle(line):
    """Bot kia gui 1 lenh -> chay nhu chu bot tu go o day (tra loi trong chat cua bot nay), tra ve tin ket qua dau tien."""
    _, _, secret = pair_conf()
    try:
        q = json.loads(line)
        ts, nonce, text = q["ts"], str(q["nonce"]), str(q["text"])
        src, env = str(q.get("from") or PAIR_OTHER)[:20], str(q.get("env") or "mainnet")
    except (ValueError, KeyError, TypeError):
        return {"ok": False, "err": "sai định dạng"}, b"", ""
    if not secret or not hmac.compare_digest(str(q.get("sig") or ""), pair_sign(secret, ts, nonce, text, src, env)):
        log(f"🚫 Nối 2 bot: bỏ lệnh sai chữ ký (PAIR_SECRET 2 bot khác nhau?)")
        return {"ok": False, "err": "sai chữ ký — PAIR_SECRET 2 bot khác nhau"}, b"", ""
    now = time.time()
    for k in [k for k, t in pair_seen.items() if now - t > 2 * PAIR_MAX_AGE]:
        pair_seen.pop(k, None)
    if not isinstance(ts, int) or abs(now - ts) > PAIR_MAX_AGE or nonce in pair_seen:
        return {"ok": False, "err": "lệnh cũ hoặc gửi lại — bỏ qua"}, secret, nonce
    pair_seen[nonce] = now
    w = text.split()
    if not w or w[0] not in ("/buy", "/sell", "/close"):
        return {"ok": False, "err": "chỉ nhận /buy, /sell, /close"}, secret, nonce
    me = str(cfg.get("env") or "mainnet")
    if pair_live(me) != pair_live(env):
        log(f"🚫 Nối 2 bot: bỏ lệnh từ {src} ({env}) vì bot này đang chạy {me}")
        return {"ok": False, "err": f"{PAIR_SELF} đang chạy {me}, bên gửi chạy {env} — không trộn tiền thật với demo"}, secret, nonce
    owner = str(cfg.get("bot_owner_id") or "").strip()
    if not owner or not cfg.get("bot_token"):
        return {"ok": False, "err": f"{PAIR_SELF} chưa có chủ bot / token Telegram"}, secret, nonce
    if order_gate is None:
        return {"ok": False, "err": f"{PAIR_SELF} đang khởi động, chưa nhận lệnh"}, secret, nonce
    text = pair_map(text)
    log(f"🔗 Lệnh từ {src}: {text}")
    await _send(owner, f"🔗 Lệnh từ {src}: {text}")
    oid = int(owner) if re.match(r"^-?[0-9]+$", owner) else owner
    u = {"message": {"message_id": None, "date": int(now), "text": text,
                     "chat": {"id": oid, "type": "private"}, "from": {"id": oid}}}
    cap = []
    tok = pair_cap.set(cap)
    try:
        t = spawn(run_fast_update(u))
    finally:
        pair_cap.reset(tok)
    end, t_done = time.time() + PAIR_TIMEOUT, None
    while not cap and time.time() < end:
        if t.done():
            t_done = t_done or time.time()
            if time.time() - t_done > 3:       # tin ket qua gui o nen: cho them chut
                break
        await asyncio.sleep(0.05)
    return {"ok": True, "name": PAIR_SELF, "env": me, "text": (cap[0] if cap else "")[:3000]}, secret, nonce


async def pair_serve(reader, writer):
    res, secret, nonce = {"ok": False, "err": "lỗi"}, b"", ""
    try:
        line = await asyncio.wait_for(reader.readline(), 5)
        res, secret, nonce = await pair_handle(line)
    except Exception as e:
        res = {"ok": False, "err": f"lỗi {type(e).__name__}"}
        log(f"⚠️ Nối 2 bot: {type(e).__name__}: {str(e)[:120]}")
    try:
        if secret:
            res["sig"] = pair_sign(secret, nonce, res.get("ok"), res.get("text") or "", res.get("err") or "")
        writer.write(json.dumps(res, ensure_ascii=False).encode() + b"\n")
        await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


async def pair_loop():
    listen, peer, secret = pair_conf()
    if not listen:
        return
    if not secret:
        log("⚠️ Có PAIR_LISTEN nhưng thiếu PAIR_SECRET (ít nhất 16 ký tự) — chưa bật lệnh chạy ở cả 2 bot")
        return
    while True:
        try:
            srv = await asyncio.start_server(pair_serve, *listen, limit=65536)
            log(f"🔗 Nối với {PAIR_OTHER}: /buyb /sellb /closeb chạy ở cả 2 bot (nghe {listen[0]}:{listen[1]})")
            async with srv:
                await srv.serve_forever()
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log(f"⚠️ Không mở được cổng nối 2 bot {listen[0]}:{listen[1]}: {type(e).__name__}: {str(e)[:100]} — thử lại sau 30s")
            await asyncio.sleep(30)


def pair_report(res):
    name = res.get("name") or PAIR_OTHER
    if res.get("ok"):
        t = (res.get("text") or "").strip()
        env = "" if pair_live(res.get("env")) else f" ({res.get('env')})"
        if t:
            return f"🔗 Kết quả bên {name}{env}:\n{t}"
        return f"🔗 {name}{env} đã nhận lệnh nhưng chưa báo kết quả sau {PAIR_TIMEOUT}s — xem trong bot {name}."
    if res.get("sent"):
        return f"⚠️ Không rõ {name} đã chạy lệnh chưa ({res.get('err')}) — kiểm tra ngay bằng /status trong bot {name}."
    return f"⚠️ {name} KHÔNG chạy lệnh: {res.get('err')}. Bên {PAIR_SELF} vẫn chạy bình thường."


async def pair_finish(chat, task):
    try:
        res = await task
    except Exception as e:
        res = {"ok": False, "err": f"lỗi {type(e).__name__}", "sent": True}
    log(f"🔗 {PAIR_OTHER}: " + (("OK — " + (res.get("text") or "").split("\n")[0][:100]) if res.get("ok") else str(res.get("err"))))
    await _send(chat, pair_report(res))


async def pair_command(chat, cmd, args, m):
    """/buyb /sellb /closeb: gui lenh sang bot kia TRUOC (vai ms), roi chay o bot nay; ket qua bot kia bao sau."""
    local, remote, err = pair_local(cmd, args)
    if err:
        log(f"↩️ {cmd}: {err.splitlines()[0][:120]}")
        send(chat, err)
        return
    _, peer, secret = pair_conf()
    if not peer or not secret:
        send(chat, f"⚠️ {cmd} chưa dùng được: {PAIR_SELF} chưa được nối với {PAIR_OTHER} (thiếu PAIR_PEER / PAIR_SECRET). "
                   f"Chưa vào lệnh ở bot nào — gõ {PAIR_CMDS[cmd]} để chạy riêng bot này.")
        return
    log(f"🔗 {cmd}: {local} ở {PAIR_SELF} + {remote} ở {PAIR_OTHER}")
    peer_task = asyncio.create_task(pair_call(remote))
    spawn(pair_finish(chat, peer_task))
    await handle_update({"message": dict(m, text=local)})


FAST_CMDS = FAST_CMDS + tuple(k for k in PAIR_CMDS if k not in FAST_CMDS)
_send_plain, _send_rich_plain = _send, _send_rich


async def _send(chat, text, kb=None):
    pair_capture(text)
    return await _send_plain(chat, text, kb)


async def _send_rich(chat, text, blocks, kb=None, rebuild=None):
    pair_capture(text)
    return await _send_rich_plain(chat, text, blocks, kb, rebuild)
