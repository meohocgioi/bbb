

# --- /rename (giong BabyBB 1.45.0): doi ten 1 acc o MOI noi bot luu ten acc. API key, lich su tren Binance, balance_log.csv giu nguyen ---
RENAME_TTL = 600           # nut xac nhan het han sau 10 phut
rename_wait = {}           # id nut -> (ten cu, ten moi, luc hoi)


def acc_names():
    return store.names() if store else []


def acc_find(name):
    """Ten go tu Telegram -> ten dung trong kho key (khop dung, hoac khong phan biet hoa / thuong neu chi khop 1 acc) | None"""
    names = acc_names()
    if name in names:
        return name
    m = [n for n in names if n.lower() == str(name).lower()]
    return m[0] if len(m) == 1 else None


def rename_problem(old, new):
    """-> (ten acc dung | None, ly do khong doi duoc | '')"""
    if store is None:
        return None, "Bot đang ở chế độ cài đặt (chưa có OWNER_CHAT_ID)."
    real = acc_find(old)
    if real is None:
        return None, f"Không có acc tên '{old}'. Xem tên các acc bằng /keys."
    if not NAME_RE.match(new or ""):
        return real, "Tên mới chỉ gồm chữ, số, _ hoặc - (tối đa 32 ký tự, không dấu cách)."
    if new == real:
        return real, f"Acc này đã tên là {real} rồi."
    if any(n.lower() == new.lower() and n != real for n in acc_names()):
        return real, f"Tên {new} đã có acc khác dùng — chọn tên khác."
    if busy["n"]:
        return real, "Đang có lệnh vào / đóng — đợi xong rồi đổi tên."
    if live.get("key"):
        return real, "Đang thêm / thay key (/addkey, /setkey) — xong hoặc /cancel rồi đổi tên."
    return real, ""


def _rename_refs(old, new):
    """Doi ten acc trong moi du lieu bot luu theo ten acc (tru kho key + client). -> so muc da doi"""
    n = 0
    plans = cfg.get("plans") or {}                 # Order Template / Trailing: "acc:SYM", "trail:acc:SYM", {"acc": ...}
    for k in list(plans):
        pl = plans[k]
        nk = k
        if k.startswith(old + ":"):
            nk = new + k[len(old):]
        elif k.startswith("trail:" + old + ":"):
            nk = "trail:" + new + k[len("trail:" + old):]
        hit = isinstance(pl, dict) and pl.get("acc") == old
        if hit:
            pl["acc"] = new
        if nk != k:
            plans[nk] = plans.pop(k)
        n += bool(hit or nk != k)
    for key in ("tpsl_live", "tpsl_hist"):         # TP / SL tung acc (cho Position History): "acc:SYM"
        d = cfg.get(key) or {}
        for k in [k for k in d if k.startswith(old + ":")]:
            d[new + k[len(old):]] = d.pop(k)
            n += 1
    lk = cfg.get("lev_known") or {}                # don bay da biet: "acc|SYM"
    for k in [k for k in lk if k.startswith(old + "|")]:
        lk[new + k[len(old):]] = lk.pop(k)
        n += 1
    for b in ((cfg.get("realized") or {}).get("by") or {}).values():   # Realized theo coin: danh sach acc
        if old in (b.get("accs") or []):
            b["accs"] = [new if a == old else a for a in b["accs"]]
            n += 1
    for d in (status, pos_dirty, symcfg_ok, ws_trade, orphan_known):     # bo nho dang chay: ten acc -> ...
        if old in d:
            d[new] = d.pop(old)
    for d in (lev_cache, _per_cache, sym_cfg, _reason_cache):          # (ten acc, ...) -> ...
        for k in [k for k in d if isinstance(k, tuple) and k and k[0] == old]:
            d[(new,) + k[1:]] = d.pop(k)
    for s in (own_orders, _watch_seen):                                 # {(ten acc, ma lenh)}
        for k in [k for k in s if isinstance(k, tuple) and k and k[0] == old]:
            s.discard(k)
            s.add((new,) + k[1:])
    return n


def acc_rename(old, new):
    """Doi ten trong kho key (ma hoa), tren client dang chay (giu ket noi, lenh dang theo doi) va moi du lieu theo ten."""
    store.rename(old, new)
    for c in clients:
        if c.name == old:
            c.name = new
    n = _rename_refs(old, new)
    save_cfg()
    live_refresh_now()
    return n


def rename_ask(old, new):
    """/rename cu moi (da kiem tra) -> (tin hoi xac nhan, ban phim)"""
    text = (f"✏️ Đổi tên acc {old} → {new}?\n"
            f"Sau khi đổi, mọi chỗ trong bot dùng tên {new}: /keys, /checkkey, /status, /per (cả số liệu và Position History đã có), "
            "Order Template / Trailing đang chạy, TP/SL đã ghi cho Position History, báo cáo đóng lệnh.\n"
            "Không đổi gì trên Binance: API key, position, lệnh đang chờ giữ nguyên.")
    rid = f"{int(time.time())}{len(rename_wait) % 100:02d}"
    for k in [k for k, v in rename_wait.items() if time.time() - v[2] > RENAME_TTL * 3]:
        rename_wait.pop(k)
    rename_wait[rid] = (old, new, time.time())
    kb = {"inline_keyboard": [[{"text": f"✅ Đổi thành {new}", "callback_data": f"rn:go:{rid}"},
                               {"text": "✖️ Huỷ", "callback_data": "rn:x"}]]}
    return text, kb


def rename_usage():
    names = ", ".join(acc_names()) or "chưa có acc nào"
    return f"Cách dùng: /rename tên-cũ tên-mới — vd /rename Acc1 sub1\nAcc hiện có: {names}"


async def rename_send(chat, args, umid=None):
    if len(args) != 2:
        return send(chat, rename_usage())
    real, why = rename_problem(args[0], args[1])
    if why:
        return send(chat, f"⚠️ Chưa đổi. {why}")
    text, kb = rename_ask(real, args[1])
    rm, _ = await _send(chat, text, kb)
    track_new("rename", chat, rm, umid)


async def rename_cb(cq, data, answer):
    """Nut duoi tin /rename: rn:go:<id> | rn:x"""
    msg = cq.get("message") or {}
    chat = (msg.get("chat") or {}).get("id") or cfg["bot_owner_id"]
    mid = msg.get("message_id")

    async def show(text):
        await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid, text=text)
    if data == "rn:x":
        await answer("Đã huỷ")
        return await show("✖️ Đã huỷ đổi tên — không có gì thay đổi.")
    w = rename_wait.get(data[6:]) if data.startswith("rn:go:") else None
    if not w:
        await answer("Hết hạn — gõ lại /rename", True)
        return await show("⌛ Tin xác nhận đã hết hạn (bot vừa khởi động lại hoặc quá 10 phút) — gõ lại /rename nếu vẫn muốn đổi.")
    old, new, asked = w
    names = acc_names()
    if new in names and old not in names:
        await answer("Đã đổi rồi")
        return await show(f"✅ Đã đổi tên {old} → {new}.")
    if time.time() - asked > RENAME_TTL:
        await answer("Hết hạn — gõ lại /rename", True)
        return await show(f"⌛ Tin xác nhận đã hết hạn ({RENAME_TTL // 60} phút) — gõ lại /rename {old} {new} nếu vẫn muốn đổi.")
    if old not in names:
        await answer("Không còn acc này", True)
        return await show(f"⚠️ Chưa đổi. Không còn acc tên '{old}'.")
    real, why = rename_problem(old, new)
    if why:
        await answer("Chưa đổi", True)
        return await show(f"⚠️ Chưa đổi. {why}")
    try:
        n = acc_rename(old, new)
    except KeyStoreError as e:
        await answer("Chưa đổi", True)
        return await show(f"⚠️ Chưa đổi. {e}")
    log(f"✏️ Đổi tên acc {old} → {new} ({n} mục dữ liệu) (từ Telegram)")
    await answer(f"Đã đổi thành {new}")
    await show(f"✅ Đã đổi tên {old} → {new}.\n\n" + keys_text())
