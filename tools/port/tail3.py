

# ============================================================================
# Telegram Bot API (goi thang HTTP, giong BabyBB)
# ============================================================================
def new_tg_http():
    return httpx.AsyncClient(timeout=httpx.Timeout(8, connect=5),
                             limits=httpx.Limits(max_keepalive_connections=20, keepalive_expiry=90))


def _tg_err(e):
    """Loi mang -> cau mo ta co tu khoa ma cac cho goi dang dua vao de thu lai (Timeout / Connect / Disconnected)."""
    name = type(e).__name__
    if isinstance(e, httpx.TimeoutException):
        return f"Timeout ({name})"
    if isinstance(e, (httpx.ConnectError, httpx.RemoteProtocolError, httpx.ReadError, httpx.WriteError, httpx.CloseError)):
        return f"Disconnected ({name})"
    return hide_secrets(f"{name}: {str(e)[:160]}").rstrip(": ")


def _tg_json(r):
    try:
        j = r.json()
        return j if isinstance(j, dict) else {"ok": False, "description": f"Server error (HTTP {r.status_code})"}
    except ValueError:
        return {"ok": False, "description": f"Bad Gateway (HTTP {r.status_code})"}


async def bot_api(method, _timeout=8, _quiet=False, **params):
    """Goi Bot API. Timeout ngan de 1 ket noi bi treo khong lam ca bot bi lag."""
    if not cfg["bot_token"]:
        return {}
    try:
        j = _tg_json(await tg_http.post(f"{TG_API}/bot{cfg['bot_token']}/{method}", json=params,
                                        timeout=httpx.Timeout(_timeout, connect=5)))
    except Exception as e:
        j = {"ok": False, "description": _tg_err(e)}
    if not j.get("ok") and "Too Many Requests" in str(j.get("description")):
        ra = float((j.get("parameters") or {}).get("retry_after") or 5)
        botst["flood"] = (time.time(), ra, method)
    if not j.get("ok") and not _quiet:
        log(f"⚠️ Bot Telegram {method} lỗi: {j.get('description')}")
    return j


async def bot_form(method, fields, files, _timeout=25):
    """Goi Bot API kem file (multipart)."""
    if not cfg["bot_token"]:
        return {}
    data = {k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for k, v in fields.items()}
    try:
        return _tg_json(await tg_http.post(f"{TG_API}/bot{cfg['bot_token']}/{method}", data=data,
                                           files={n: (n + ".png", b, "image/png") for n, b in files.items()},
                                           timeout=httpx.Timeout(_timeout, connect=5)))
    except Exception as e:
        return {"ok": False, "description": _tg_err(e)}


def tg_reconnect():
    """Mo lai ket noi toi Telegram (bo cac ket noi cu co the da treo sau loi mang / Bad Gateway)."""
    global tg_http
    old = tg_http
    tg_http = new_tg_http()

    async def _close():
        await asyncio.sleep(60)                # cho cac lenh dang chay tren ket noi cu xong
        try:
            await old.aclose()
        except Exception:
            pass
    if old:
        asyncio.create_task(_close())


def debug_text():
    now = time.time()
    L = [f"🔧 Debug — BBB v{VERSION} · Binance {cfg['env']} · {len(clients)} acc",
         f"Tin /status đang tự cập nhật: {'có (#' + str(live['mid']) + ')' if live.get('mid') else 'KHÔNG'}",
         "Lần sửa thành công gần nhất: " + (f"{now - live['t']:.0f}s trước" if live.get('t') else "chưa có"),
         f"Đang chờ do Telegram giới hạn: {max(0, live.get('wait', 0) - now):.0f}s"
         + (f" (tới {datetime.fromtimestamp(live['wait']).strftime('%H:%M')})" if live.get('wait', 0) > now else ""),
         f"Nhịp sửa tin: {(live.get('every', refresh_s()) if now < live.get('every_until', 0) else refresh_s()):.0f}s/lần (cài đặt {refresh_s()}s)",
         f"Ảnh tạm ẩn: {max(0, live.get('photo_off_until', 0) - now):.0f}s (lỗi ảnh liên tiếp: {live.get('photo_fail', 0)})",
         f"Đang vào/đóng lệnh (busy): {busy['n']}",
         "Số liệu Binance: " + (", ".join(
             f"{c.name} {now - (status.get(c.name) or {}).get('t', 0):.0f}s"
             + (" ⚠️ " + str(status[c.name]["error"])[:60] if (status.get(c.name) or {}).get("error") else "")
             for c in clients) or "chưa có acc"),
         f"Giá: {len(prices['map'])} hợp đồng, cập nhật {now - prices['t']:.0f}s trước · {len(instruments)} hợp đồng USDT perp · "
         f"bậc đòn bẩy {len(risk_tiers)} coin · lệch giờ {time_offset}ms"]
    w = getattr(transport, "used_weight", None)
    if w:
        L.append(f"Hạn mức gọi API Binance đã dùng trong phút này: {w} / 2400")
    if lane_stat.get("ms"):
        m = lane_stat["ms"]
        host = str(lane_stat.get("host") or "").split("//")[-1]
        L.append(f"⚡ Mạng tới Binance — {host} ({now - lane_stat['t']:.0f}s trước, {len(m)} kết nối, {lane_stat.get('cold', 0)} phải mở lại, "
                 f"giữ kết nối {LANE_EVERY:g}s/lần): nhanh nhất {m[0]:.0f}ms · giữa {m[len(m) // 2]:.0f}ms · chậm nhất {m[-1]:.0f}ms"
                 + (f" · {lane_stat['fail']} lần lỗi" if lane_stat.get("fail") else ""))
        L.append("⚡ Số kết nối phải mở lại ở 10 vòng gần nhất: " + " ".join(str(x) for x in lane_stat.get("hist") or []))
    if ws_trade:
        allrt = sorted(x for w in ws_trade.values() for x in w.rt)
        line = (f"⚡ WebSocket lệnh ({'BẬT' if ws_on() else 'TẮT'}): {sum(1 for w in ws_trade.values() if w.ready())}/{len(clients)} acc đã kết nối")
        if allrt:
            slow = sum(1 for x in allrt if x > allrt[0] * 1.5 + 15)
            line += (f" · {len(allrt)} lần đo: nhanh nhất {allrt[0]:.0f}ms · giữa {allrt[len(allrt) // 2]:.0f}ms · "
                     f"chậm nhất {allrt[-1]:.0f}ms · {slow} lần chậm bất thường")
        L.append(line)
        w0 = sorted(w.warm0 for w in ws_trade.values() if w.warm0 is not None)
        wn = sorted(x for w in ws_trade.values() for x in w.warm)
        if w0:
            L.append(f"⚡ Làm nóng đường lệnh: lần đầu sau khi kết nối {w0[0]:.0f}–{w0[-1]:.0f}ms"
                     + (f" · {len(wn)} lần sau: nhanh nhất {wn[0]:.0f}ms · giữa {wn[len(wn) // 2]:.0f}ms · chậm nhất {wn[-1]:.0f}ms" if wn else ""))
        c0 = sorted(w.warmc0 for w in ws_trade.values() if w.warmc0 is not None)
        cn = sorted(x for w in ws_trade.values() for x in w.warmc)
        if c0:
            L.append(f"⚡ Làm nóng lệnh vào (lệnh thử bị từ chối): lần đầu {c0[0]:.0f}–{c0[-1]:.0f}ms"
                     + (f" · {len(cn)} lần sau: nhanh nhất {cn[0]:.0f}ms · giữa {cn[len(cn) // 2]:.0f}ms · chậm nhất {cn[-1]:.0f}ms" if cn else ""))
        L.append("⚡ WebSocket phải kết nối lại từ khi chạy: " + ", ".join(f"{n} {max(0, w.reconn)}" for n, w in ws_trade.items()))
    elif ws_on() and not ws_url():
        L.append("⚡ WebSocket lệnh: BẬT nhưng môi trường này (Demo Trading) Binance không hỗ trợ — lệnh đi đường thường")
    if order_stat.get("rt"):
        rt = sorted(order_stat["rt"])
        L.append(f"⚡ Lệnh vào gần nhất ({coin_of(order_stat.get('sym') or '?')}, {datetime.fromtimestamp(order_stat.get('t') or now).strftime('%H:%M:%S')}): "
                 f"{len(rt)} lần gửi, Binance trả lời sau {rt[0]:.0f}–{rt[-1]:.0f}ms ({' '.join(f'{x:.0f}' for x in rt)}) · "
                 f"{order_stat.get('ws', 0)} lệnh qua WebSocket · phải gửi lại {order_stat.get('resend', 0)} lần")
    plans = cfg.get("plans") or {}
    if plans:
        L.append("Order Template / Trailing bot đang theo dõi: " + ", ".join(f"{k} ({v.get('type')})" for k, v in plans.items()))
    log_ = list(live.get("log") or [])[-8:]
    if log_:
        L.append("8 lần sửa tin gần nhất:")
        for t, how, ok, desc in log_:
            L.append(f"  {datetime.fromtimestamp(t).strftime('%H:%M:%S')} {how}: {'OK' if ok else 'LỖI ' + desc}")
    L.append("15 dòng log gần nhất:")
    L += ["  " + x[:150] for x in list(logs)[:15][::-1]]
    return "\n".join(L)


# ============================================================================
# API key cua sub account: them / thay / xoa ngay trong Telegram, luu ma hoa (data/keys.enc)
# ============================================================================
KEY_TTL = 300              # giay cho gui API Key / Secret Key


def permissions_text(name, info, avail, hedge):
    lines = [f"Acc {name}"]
    if info is not None:
        for field, label in (("enableReading", "Đọc"), ("enableFutures", "Futures"),
                             ("enableSpotAndMarginTrading", "Giao dịch Spot & Margin"),
                             ("enableInternalTransfer", "Chuyển nội bộ"),
                             ("permitsUniversalTransfer", "Universal Transfer"), ("enableWithdrawals", "RÚT TIỀN")):
            if field in info:
                lines.append(f"{'✅' if info[field] else '▫️'} {label}")
        lines.append("🔒 Có giới hạn IP" if info.get("ipRestrict")
                     else "⚠️ KHÔNG giới hạn IP — nên khoá key theo IP của máy chạy bot")
        if info.get("enableInternalTransfer") or info.get("permitsUniversalTransfer"):
            lines.append("⚠️ Key đang có quyền chuyển tiền — bot không cần, nên tắt")
    elif cfg["env"] != "mainnet":
        lines.append("ℹ️ Binance Demo Trading: không có trang quyền của key để kiểm tra")
    if avail is not None:
        lines.append(f"Số dư Futures khả dụng: {avail:.2f} USDT")
    if hedge is not None:
        lines.append("Position mode: " + ("Hedge" if hedge else "One-way"))
    return "\n".join(lines)


async def inspect_key(acc):
    """Goi Binance bang key nay: quyen cua key, so du Futures, position mode."""
    info = await acc.api_restrictions()
    data = await acc.account()
    hedge = await acc.hedge_mode(refresh=True)
    return info, _f(data.get("availableBalance")), hedge


def key_hint(e):
    """Giai thich loi Binance tra ve khi thu key."""
    msg = explain(e)
    if getattr(e, "code", None) in (-2015, -2014, -2008):
        other = "mainnet" if cfg["env"] != "mainnet" else "Demo Trading"
        msg += (f"\n💡 Kiểm tra: (1) key đã bật Enable Futures; (2) IP {os.environ.get('BOT_PUBLIC_IP') or 'của máy chạy bot'} "
                f"đã nằm trong IP whitelist của key; (3) key đúng môi trường — bot đang chạy Binance {cfg['env']}, "
                f"key tạo ở {other} sẽ không dùng được.")
    return msg


def key_drop():
    return live.pop("key", None)


async def key_begin(chat, args, replace):
    if store is None:
        return "Bot đang ở chế độ cài đặt (chưa có OWNER_CHAT_ID) nên chưa nhận API key."
    key_drop()
    if replace and not args:
        return "Cách dùng: /setkey tên. Xem tên các acc bằng /keys."
    name = args[0] if args else store.next_name()
    if not NAME_RE.match(name):
        return "Tên chỉ gồm chữ, số, '_' hoặc '-', tối đa 32 ký tự. Ví dụ: /addkey Acc1"
    exists = store.exists(name)
    if replace and not exists:
        return f"⚠️ Không có acc tên '{name}'. Dùng /addkey {name} để thêm mới."
    if not replace and exists:
        return f"⚠️ Acc '{name}' đã có. Dùng /setkey {name} để thay key."
    fill_drop(chat)
    drop_inputs(chat)                          # o nhap khac dang cho: huy, tranh nham
    live["key"] = {"t": time.time(), "name": name, "replace": replace, "step": "key", "api_key": "", "undeleted": False}
    log(f"🔑 {'/setkey' if replace else '/addkey'} {name}: chờ API Key (từ Telegram)")
    return (f"{'Thay' if replace else 'Thêm'} key cho {name} (Binance {cfg['env']}).\n"
            "Gửi API Key của sub account (hoặc cả 2 dạng apikey=secret trong 1 tin). Bot sẽ xoá tin nhắn của bạn ngay sau khi đọc. /cancel để huỷ.")


async def key_answer(chat, k, m):
    """Tin chu trong luc dang them key = API Key roi Secret Key. KHONG bao gio ghi noi dung ra log."""
    text = (m.get("text") or "").strip()
    r = await bot_api("deleteMessage", _quiet=True, chat_id=chat, message_id=m.get("message_id"))
    k["undeleted"] = k["undeleted"] or not r.get("ok")
    if not text or " " in text or len(text) < 16:
        k["t"] = time.time()
        return f"Đó không giống {'API Key' if k['step'] == 'key' else 'Secret Key'}. Gửi lại, hoặc /cancel để huỷ."
    if k["step"] == "key" and text.count("=") == 1 and all(len(x) >= 16 for x in text.split("=")):
        api_key, text = text.split("=")         # kieu "apikey=apisecret" cua BabyBB: nhan ca 2 trong 1 tin
    elif k["step"] == "key":
        _secrets.append(text)
        k.update(api_key=text, step="secret", t=time.time())
        return "Đã nhận API Key. Giờ gửi Secret Key."
    else:
        api_key = k["api_key"]
    name, replace = k["name"], k["replace"]
    # Binance tu choi key -> GIU thao tac them key, cho gui lai tu API Key (tin gui lai van duoc xoa, khong ghi log)
    k.update(step="key", api_key="", t=time.time())
    note = "\n⚠️ Bot không xoá được tin nhắn chứa key, bạn hãy tự xoá." if k["undeleted"] else ""
    _secrets.extend([api_key, text])
    probe = Sub(name, api_key, text, transport)
    try:
        info, avail, hedge = await inspect_key(probe)
    except Exception as e:
        log(f"🔑 {name}: Binance không nhận key ({explain(e)}) — chưa lưu, chờ gửi lại")
        return (f"❌ Binance không nhận key này: {key_hint(e)}\nKey CHƯA được lưu.{note}\n\n"
                "Gửi lại API Key (hoặc cả 2 dạng apikey=secret trong 1 tin), hoặc /cancel để huỷ.")
    key_drop()
    if info is not None and info.get("enableWithdrawals"):
        log(f"🔑 {name}: key có quyền rút tiền — từ chối lưu")
        return ("⛔ Key này đang bật quyền RÚT TIỀN nên bot từ chối lưu. "
                f"Tắt 'Enable Withdrawals' trên Binance rồi thêm lại.{note}")
    try:
        store.put(name, api_key, text)
    except KeyStoreError as e:
        return f"⚠️ {e}{note}"
    rebuild_clients()
    log(f"🔑 Đã {'thay' if replace else 'lưu'} key của {name} (đã mã hoá) — {len(clients)} acc")
    for c in clients:
        if c.name == name:
            spawn(refresh_one(c))
    if not risk_tiers:
        spawn(load_tiers())
    return f"✅ Đã {'thay' if replace else 'lưu'} key (đã mã hoá).{note}\n\n" + permissions_text(name, info, avail, hedge)


def keys_text():
    creds = store.all() if store else []
    if not creds:
        return "Chưa có acc nào. Dùng /addkey để thêm API key của từng sub account."
    lines = [f"Sub account ({len(creds)}) — Binance {cfg['env']}"]
    for cr in creds:
        day = time.strftime("%Y-%m-%d", time.localtime(cr.updated_at))
        lines.append(f"{cr.name} · {cr.masked_key} · cập nhật {day}")
    return "\n".join(lines)


async def checkkey_text(args):
    names = args[:1] or [c.name for c in clients]
    if not names:
        return "Chưa có acc nào. Dùng /addkey để thêm."

    async def one(name):
        c = next((x for x in clients if x.name == name), None)
        if c is None:
            return f"⚠️ Không có acc tên '{name}'. Xem danh sách bằng /keys."
        try:
            return permissions_text(name, *(await inspect_key(c)))
        except Exception as e:
            return f"❌ {name}: {key_hint(e)}"
    return "\n\n".join(await asyncio.gather(*(one(n) for n in names)))


async def key_callback(cq, data, answer):
    """Nut Xoa / Giu lai cua /delkey."""
    msg = cq.get("message") or {}
    chat, mid = (msg.get("chat") or {}).get("id") or cfg["bot_owner_id"], msg.get("message_id")
    await answer()
    if data == "del-cancel":
        text = "Đã giữ lại."
    else:
        name = data.split(":", 1)[1]
        try:
            store.delete(name)
            rebuild_clients()
            for key in [x for x, pl in (cfg.get("plans") or {}).items() if pl.get("acc") == name]:
                cfg["plans"].pop(key)
            save_cfg()
            live_refresh_now()
            log(f"🗑 Đã xoá acc {name} khỏi bot (từ Telegram) — còn {len(clients)} acc")
            text = f"🗑 Đã xoá acc {name} khỏi bot. Nhớ xoá API key này trên Binance nếu không dùng nữa."
        except Exception as e:
            text = f"⚠️ {e}"
    await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid, text=text)


# ============================================================================
# Nhan lenh tu Telegram: CHI chu bot (OWNER_CHAT_ID), chi trong chat rieng
# ============================================================================
_ignored = {}


def is_owner(m):
    owner = str(cfg["bot_owner_id"] or "").strip()
    chat = m.get("chat") or {}
    return bool(owner) and chat.get("type") == "private" and str(chat.get("id")) == owner \
        and str((m.get("from") or {}).get("id")) == owner


async def handle_update(u):
    if u.get("callback_query"):
        await handle_callback(u["callback_query"])
        return
    m = u.get("message") or {}
    chat = str((m.get("chat") or {}).get("id", ""))
    if not chat:
        return
    text = (m.get("text") or "").strip()
    if not str(cfg["bot_owner_id"] or "").strip():         # che do cai dat: chi bao chat ID
        if (m.get("chat") or {}).get("type") == "private":
            log(f"⚙️ Chế độ cài đặt: báo chat ID cho chat {chat}")
            send(chat, f"Chat ID của bạn: {chat}\nĐiền số này vào OWNER_CHAT_ID trong file .env rồi khởi động lại bot.")
        return
    if not is_owner(m):                                    # nguoi la / nhom: im lang, chi ghi log (1 lan / 10 phut moi chat)
        if time.time() - _ignored.get(chat, 0) > 600:
            if len(_ignored) > 500:
                _ignored.clear()
            _ignored[chat] = time.time()
            log(f"🚫 Bỏ qua tin từ chat {chat} — không phải chủ bot")
        return
    cmd = text.split()[0:1]
    cmd = cmd[0].split("@")[0].lower() if cmd else ""
    args = text.split()[1:]
    key = live.get("key")
    if key and time.time() - key["t"] >= KEY_TTL:
        key = key_drop() and None
        if not cmd.startswith("/"):
            asyncio.create_task(tg_delete(chat, [m.get("message_id")]))     # co the la key gui muon -> xoa cho an toan
            log("📩 Bot nhận: (tin gửi sau khi hết thời gian thêm key — không ghi lại)")
            send(chat, "Hết thời gian chờ, thao tác thêm key đã bị huỷ. Gõ lại /addkey hoặc /setkey.")
            return
    if not key and looks_like_key(text):
        # go / dan API key khi KHONG dang /addkey: xoa ngay, khong ghi noi dung ra log
        asyncio.create_task(tg_delete(chat, [m.get("message_id")]))
        log("📩 Bot nhận: (tin trông giống API key, ngoài /addkey — đã xoá, không ghi lại)")
        send(chat, "🔒 Tin vừa rồi trông giống API key nên bot đã xoá và không ghi lại.\n"
                   "Muốn thêm key: gõ /addkey tên (vd /addkey Acc1) rồi gửi API Key, sau đó Secret Key "
                   "(hoặc gửi 1 tin dạng apikey=secret).")
        return
    secret_msg = bool(key) and not cmd.startswith("/")
    log("📩 Bot nhận: (API key / secret — không ghi lại)" if secret_msg
        else f"📩 Bot nhận: {(text or '(không phải tin chữ)')[:60]}")
    age = time.time() - m.get("date", time.time())
    if age > BOT_MAX_AGE:
        log(f"Bỏ qua lệnh bot cũ ({age:.0f}s)" + ("" if secret_msg else f": {text[:40]}"))
        if secret_msg:
            asyncio.create_task(tg_delete(chat, [m.get("message_id")]))
        return
    if key and not cmd.startswith("/"):
        send(chat, await key_answer(chat, key, m))
        return
    if key:                                                # go lenh khac -> huy viec them key
        key_drop()
        log("🔑 Huỷ thao tác thêm key (gõ lệnh khác)")
        if cmd == "/cancel":
            send(chat, "Đã huỷ thao tác thêm key.")
            return
        await _send(chat, "Đã huỷ thao tác thêm key.")
    fill = live.get("fill")
    if fill and cmd.startswith("/"):
        fill_drop(chat)                    # go lenh khac (ke ca go lai lenh day du) -> huy lenh dang dien do
    elif fill and time.time() - fill["t"] >= FILL_TTL:
        fill_drop(chat)
        send(chat, f"⌛ Lệnh {fill['cmd']} đang điền dở đã quá {FILL_TTL // 60} phút nên bị huỷ. Gõ lại lệnh đầy đủ.")
        return
    elif fill and text:
        await fill_answer(chat, fill, m.get("text"))
        return
    ctr = live.get("ctr")
    if ctr and not cmd.startswith("/") and time.time() - ctr["t"] < CTP_TTL and \
            all(not live.get(k) or ctr["t"] >= live[k]["t"] for k in ("ctp", "cc")):
        _ci = cc_info(ctr["sym"])
        v = trail_parse(m.get("text"), _ci["price"] if _ci else None)
        asyncio.create_task(tg_delete(chat, [m.get("message_id")]))
        if isinstance(v, tuple):
            await trail_apply(chat, ctr["sym"], *v)
        else:                              # v = cau ly do (chua ro y) hoac None (sai dinh dang)
            await trail_ask(chat, ctr["sym"], v or "Sai định dạng. Vd: 3  ·  3 20  ·  3 all 4.10")
        return
    ctp = live.get("ctp")
    if ctp and not cmd.startswith("/") and time.time() - ctp["t"] < CTP_TTL and \
            (not live.get("cc") or ctp["t"] >= live["cc"]["t"]) and \
            (not live.get("ctr") or ctp["t"] >= live["ctr"]["t"]):
        v = ctp_parse(m.get("text"))
        asyncio.create_task(tg_delete(chat, [m.get("message_id")]))
        if v:
            await ctp_apply(chat, ctp["sym"], *v)
        else:
            await ctp_ask(chat, ctp["sym"], "Sai định dạng. Gõ 2 số cách nhau bởi dấu cách: TP SL (vd 10 5).")
        return
    cc = live.get("cc")
    if cc and not cmd.startswith("/") and time.time() - cc["t"] < CC_TTL:
        txt = re.sub(r"(?i)\s*usdt$", "", text)
        amount, why = read_num(txt)        # chi nhan so ro rang: khong nhan 1e3, inf, dau +/-
        if why == "group":                 # 1.000 / 1,000: khong ro 1000 hay 1 -> hoi lai, khong tu chon
            await cc_ask(chat, group_note(txt) + ".")
            return
        if amount is not None:
            if amount <= 0:
                await cc_ask(chat, "Size phải lớn hơn 0. Nhập lại.")
            else:
                await cc_close(chat, amount)
            return
    umid = m.get("message_id")
    if cmd in PAIR_CMDS:                   # /buyb /sellb /closeb: chay o ca BBB va BabyBB
        await pair_command(chat, cmd, args, m)
        return
    if cmd == "/close":
        if not args or [a.lower() for a in args] == ["all"]:
            log("🛑 Close all (từ Telegram)")
            send_rich(chat, *(await close_all(t0=time.time())))
            return
        tk = order_tok(args[0]) if len(args) == 1 else ("bad", "")
        if tk[0] == "coin":                # /close btc -> CHI dong BTC
            sym = close_target(tk[1])
            log(f"🛑 Close {sym} (từ Telegram: /close {tk[1].lower()})")
            txt_, blocks_ = await close_all(only=sym, t0=time.time())
            if not txt_.startswith("🛑 Không có position"):
                send_rich(chat, txt_, blocks_)
                return
            others = sorted(coin_of(x) for x in open_symbols())
            reply = (f"⚠️ Không có position {coin_of(sym)} đang mở — chưa đóng gì."
                     + (f"\nĐang mở: {', '.join(others)}. Gõ /close để đóng tất cả." if others else ""))
        else:                              # so / % / nhieu chu: khong ro y -> KHONG dong gi
            d = re.match(r"^[0-9]+$", args[0])
            reply = ("⚠️ Chưa đóng gì cả — /close chỉ nhận 2 kiểu:\n"
                     "• /close → đóng TOÀN BỘ position\n"
                     "• /close btc → chỉ đóng BTC\n"
                     "Đóng một phần (10 / 30 / 50 / 70% hoặc theo số USDT): /status → Close Order."
                     + (f"\n💡 Coin tên toàn số thì thêm #: /close #{args[0]}"
                        if len(args) == 1 and d and args[0] + "USDT" in instruments else ""))
    elif cmd == "/status":
        asyncio.create_task(start_live(chat, umid))
        return
    elif cmd == "/lev":
        arg = args[0].lower().lstrip("x").replace(",", ".") if args else ""
        ok = arg in ("max", "auto")
        if not ok:
            _lv = read_num(arg)[0]
            ok = _lv is not None and 1 <= _lv <= 125 and _lv == int(_lv)
        if ok and arg == "auto":
            cfg["allin_lev"] = ""; save_cfg()
            log("⚙️ Đòn bẩy: auto (từ Telegram)")
            reply = ("⚙️ Đòn bẩy: AUTO cho tất cả sub account.\n"
                     "Với /buy, /sell bot tự chọn đòn bẩy thấp nhất vừa đủ để mở đúng size bạn gõ "
                     "(vd số dư 100 USDT, size 1000 → khoảng x11, vì bot chừa một ít vốn cho phí). Size lớn hơn mức coin cho phép "
                     "thì bot dùng max của coin và báo size thực tế.\n"
                     "/buyall, /sellall vẫn luôn dùng max của coin.")
        elif ok:
            cfg["allin_lev"] = arg; save_cfg()
            log(f"⚙️ Đòn bẩy: {lev_label()} (từ Telegram)")
            reply = (f"⚙️ Đã đặt đòn bẩy: {lev_label()} cho tất cả sub account.\n"
                     "Áp dụng cho /buy, /sell (/buyall, /sellall luôn dùng max của coin). Coin nào max thấp hơn thì bot tự hạ "
                     "xuống max của coin đó; size cần đòn bẩy cao hơn thì bot tự nâng lên.")
            if arg == "max":
                reply += "\n" + await margin_mode_note()
        else:
            reply = f"Đòn bẩy hiện tại: {lev_label()}\nDùng: /lev auto (tự chọn theo size), /lev 10 (từ 1 đến 125) hoặc /lev max"
    elif cmd in ("/buyall", "/sellall"):
        a = parse_order(text)
        if a["err"] is None and a["missing"]:      # thieu / chua ro: bao ly do + nut de dien, KHONG doan
            log(f"✏️ {cmd}: thiếu {fill_names(a['missing'])} — hỏi lại")
            await fill_ask(chat, a)
            return
        why = order_why(a)
        if a["err"] is not None and cmd == "/buyall":
            reply = (why + "Dùng: /buyall #coin tp sl\n"
                     "Ví dụ: /buyall #evaa 10 2 → Long EVAAUSDT toàn bộ vốn ở đòn bẩy max, TP +10%, SL -2%")
        elif a["err"] is not None:
            reply = (why + "Dùng: /sellall #coin tp sl\n"
                     "Ví dụ: /sellall #evaa 10 2 → Short EVAAUSDT toàn bộ vốn ở đòn bẩy max, "
                     "TP khi giá giảm 10%, SL khi giá tăng 2%")
        else:
            log(f"🛒 {cmd} {a['coin']} {a['tp']:g} {a['sl']:g} (từ Telegram)")
            await execute_order(a["coin"], 0, a["tp"], a["sl"], cmd, allin=("max",),
                                side="Buy" if cmd == "/buyall" else "Sell")
            return
    elif cmd == "/setting":
        asyncio.create_task(setting_send(chat, umid))
        return
    elif cmd == "/debug":
        rm, _ = await _send(chat, debug_text())
        track_new("debug", chat, rm, umid)
        return
    elif cmd == "/per":
        asyncio.create_task(per_send(chat, "d", umid))
        return
    elif cmd == "/resetper":
        asyncio.create_task(per_reset_send(chat, umid))
        return
    elif cmd == "/update":
        log("⬆️ /update (từ Telegram)")
        track_new("update", chat, umid)            # xoa tin /update cu ngay tu dau
        ok, msg, rs = await do_update("lệnh /update")
        if ok and not rs:      # dang la ban moi nhat -> gui change log cua ban hien tai
            rm, _ = await _send_rich(chat, *changelog_msg(f"✅ Đang là bản mới nhất — v{VERSION}", changelog_since()))
            track_add("update", chat, rm)
            return
        reply = ("⬆️ " if ok else "⚠️ ") + msg + ("\nBot sẽ gửi change log sau vài giây." if rs else "")
        log(f"↩️ {reply.splitlines()[0][:160]}")
        rm, _ = await _send(chat, reply)
        track_add("update", chat, rm)
        return
    elif cmd in ("/buy", "/sell"):
        b = parse_order(text)
        if b["err"] is None and b["missing"]:      # thieu / chua ro: bao ly do + nut de dien, KHONG doan
            log(f"✏️ {cmd}: thiếu {fill_names(b['missing'])} — hỏi lại")
            await fill_ask(chat, b)
            return
        why = order_why(b)
        if b["err"] is not None and cmd == "/buy":
            reply = (why + "Dùng: /buy #coin size tp sl\n"
                     "Ví dụ: /buy #eth 1000 10 2 → Long ETHUSDT 1000 USDT, TP +10%, SL -2%")
        elif b["err"] is not None:
            reply = (why + "Dùng: /sell #coin size tp sl\n"
                     "Ví dụ: /sell #eth 1000 10 2 → Short ETHUSDT 1000 USDT, TP khi giá giảm 10%, SL khi giá tăng 2%")
        else:
            log(f"🛒 {cmd} {b['coin']} {b['size']:g} {b['tp']:g} {b['sl']:g} (từ Telegram)")
            await execute_order(b["coin"], b["size"], b["tp"], b["sl"], cmd,
                                side="Buy" if cmd == "/buy" else "Sell")
            return   # ket qua da duoc gui qua notify()
    elif cmd == "/rename":
        await rename_send(chat, args, umid)
        return
    elif cmd == "/keys":
        reply = keys_text()
    elif cmd == "/checkkey":
        reply = await checkkey_text(args)
    elif cmd in ("/addkey", "/setkey"):
        reply = await key_begin(chat, args, replace=cmd == "/setkey")
    elif cmd == "/delkey":
        if not args:
            reply = "Cách dùng: /delkey tên"
        elif store is None or not store.exists(args[0]):
            reply = f"⚠️ Không có acc tên '{args[0]}'. Xem danh sách bằng /keys."
        else:
            await _send(chat, f"Xoá acc {args[0]} khỏi bot? Position đang mở của acc này sẽ không còn được bot quản lý.",
                        {"inline_keyboard": [[{"text": "Xoá", "callback_data": f"del:{args[0]}"},
                                              {"text": "Giữ lại", "callback_data": "del-cancel"}]]})
            return
    elif cmd == "/cancel":
        had = bool(live.get("fill") or live.get("cc") or live.get("ctp") or live.get("ctr"))
        fill_drop(chat)
        drop_inputs(chat)
        reply = "Đã huỷ ô nhập đang chờ." if had else "Không có thao tác nào đang chờ."
    else:
        rm, _ = await _send_rich(chat, HELP_TEXT, help_blocks())
        track_new("help", chat, rm, umid)
        return
    log(f"↩️ {reply.splitlines()[0][:160]}")
    send(chat, reply)
