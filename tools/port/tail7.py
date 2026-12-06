

# --- /resetper: tinh lai /per tu 1 moc moi (vd sang thang moi). KHONG xoa du lieu cu: chi doi moc, co the khoi phuc ---
PER_RESET_TTL = 600        # nut xac nhan het han sau 10 phut


def per_from():
    """Moc reset /per (unix giay) | 0 = chua reset."""
    try:
        return float(cfg.get("per_from") or 0)
    except (TypeError, ValueError):
        return 0.0


def per_from_txt(t=None):
    return datetime.fromtimestamp(t if t is not None else per_from()).strftime("%H:%M %d/%m/%Y")


def per_reset_backup():
    """Chep balance_log.csv -> balance_log-YYYYmmdd-HHMMSS.csv (giu nguyen lich su balance truoc reset). -> ten file | ''"""
    if not os.path.exists(BAL_LOG):
        return ""
    dst = BAL_LOG[:-4] + datetime.now().strftime("-%Y%m%d-%H%M%S") + ".csv"
    with open(BAL_LOG, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(data)
    return os.path.basename(dst)


def per_reset_snapshot():
    """Ghi ngay 1 diem balance tai moc reset (neu moi acc vua co so lieu) -> bieu do bat dau dung tu moc. -> balance | None"""
    vals = []
    for c in clients:
        st = status.get(c.name) or {}
        if st.get("error") or st.get("equity") is None or time.time() - st.get("t", 0) > 15:
            return None
        vals.append(st["equity"])
    if not vals:
        return None
    pt = (time.time(), sum(vals) / len(vals))
    bal_hist.append(pt)
    try:
        with open(BAL_LOG, "a", encoding="utf-8") as f:
            f.write(f"{pt[0]:.0f},{pt[1]:.4f}\n")
    except Exception as e:
        log(f"Không ghi được balance_log.csv: {e}")
    return pt[1]


def per_reset_do():
    """-> (moc moi, ten file sao luu, balance TB luc reset | None)"""
    try:
        bk = per_reset_backup()
    except Exception as e:
        bk = ""
        log(f"⚠️ Reset /per: không sao lưu được balance_log.csv ({type(e).__name__}: {str(e)[:80]})")
    now = time.time()
    hist = list(cfg.get("per_resets") or [])
    hist.append({"from": per_from(), "t": now, "backup": bk})
    cfg["per_resets"] = hist[-20:]
    cfg["per_from"] = now
    save_cfg()
    _per_cache.clear()
    return now, bk, per_reset_snapshot()


def per_reset_undo():
    """Bo lan reset gan nhat, quay ve moc truoc do. -> ban ghi lan reset vua bo | None"""
    hist = list(cfg.get("per_resets") or [])
    if not hist:
        return None
    last = hist.pop()
    cfg["per_from"] = float(last.get("from") or 0)
    cfg["per_resets"] = hist
    save_cfg()
    _per_cache.clear()
    return last


def per_reset_balance():
    """Balance TB mỗi acc lúc reset -> bây giờ (lấy từ nhật ký balance). -> chuỗi | ''"""
    pf = per_from()
    pts = [(t, v) for t, v in bal_hist if t >= pf]
    if not pf or not pts:
        return ""
    a, b = pts[0][1], pts[-1][1]
    pct = f" ({(b - a) / a * 100:+.2f}%)" if a else ""
    return f"Balance TB mỗi acc từ reset: {a:.2f} → {b:.2f} = {dot(b - a)} {b - a:+.2f} USDT{pct}"


def per_reset_ask():
    """/resetper -> (tin hoi xac nhan, ban phim)"""
    L = ["♻️ Reset /per — bắt đầu tính lại từ đầu"]
    if per_from():
        L.append(f"Hiện /per đang tính từ lần reset trước: {per_from_txt()}.")
    L += [f"Mốc mới sẽ là lúc bạn bấm nút (bây giờ là {datetime.now().strftime('%H:%M %d/%m/%Y')}).",
          "Sau khi reset, /per (1 day, This week, This Month, Position History) chỉ tính các lệnh đóng SAU mốc này, "
          "và biểu đồ balance vẽ lại từ mốc này.",
          "Không xoá gì: lịch sử lệnh vẫn nằm trên sàn, balance_log.csv được sao lưu trước khi reset, "
          "và bấm /resetper → ↩️ để quay về mốc cũ bất cứ lúc nào."]
    rows = [[{"text": "✅ Reset từ bây giờ", "callback_data": f"pr:go:{int(time.time())}"},
             {"text": "✖️ Huỷ", "callback_data": "pr:x"}]]
    if cfg.get("per_resets"):
        prev = float(cfg["per_resets"][-1].get("from") or 0)
        rows.append([{"text": "↩️ Quay về mốc cũ (" + (per_from_txt(prev)[:11] if prev else "chưa reset") + ")",
                      "callback_data": "pr:undo"}])
    return "\n".join(L), {"inline_keyboard": rows}


async def per_reset_send(chat, umid=None):
    text, kb = per_reset_ask()
    rm, _ = await _send(chat, text, kb)
    track_new("resetper", chat, rm, umid)


async def per_reset_cb(cq, data, answer):
    """Nut duoi tin /resetper: pr:go:<luc hoi> | pr:x | pr:undo"""
    msg = cq.get("message") or {}
    chat = (msg.get("chat") or {}).get("id") or cfg["bot_owner_id"]
    mid = msg.get("message_id")

    async def show(text):
        await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid, text=text)
    if data == "pr:x":
        await answer("Đã huỷ")
        return await show("✖️ Đã huỷ reset /per — không có gì thay đổi.")
    if data.startswith("pr:go:"):
        try:
            asked = int(data[6:])
        except ValueError:
            asked = 0
        if per_from() >= asked:                # da reset tu tin nay roi (bam 2 lan)
            return await answer("Đã reset rồi")
        if time.time() - asked > PER_RESET_TTL:
            await answer("Hết hạn — gõ lại /resetper", True)
            return await show(f"⌛ Tin xác nhận đã hết hạn ({PER_RESET_TTL // 60} phút) — gõ lại /resetper nếu vẫn muốn reset.")
        t, bk, v = per_reset_do()
        log(f"♻️ Reset /per: tính lại từ {per_from_txt(t)}" + (f" (sao lưu {bk})" if bk else ""))
        await answer("Đã reset /per")
        L = [f"✅ Đã reset /per — tính lại từ {per_from_txt(t)}."]
        if v is not None:
            L.append(f"Balance TB mỗi acc lúc reset: {v:.2f} USDT.")
        L.append("Biểu đồ sẽ có thêm điểm mới 5 phút/lần.")
        if bk:
            L.append(f"Lịch sử balance cũ đã sao lưu: {bk}")
        L.append("Muốn quay lại như trước: /resetper → ↩️")
        await show("\n".join(L))
        asyncio.create_task(per_send(chat, "m"))
        return
    if data == "pr:undo":
        last = per_reset_undo()
        if not last:
            await answer("Không còn lần reset nào để quay lại", True)
            return await show("ℹ️ Không còn lần reset nào để quay lại.")
        log(f"↩️ Reset /per: bỏ lần reset {per_from_txt(float(last.get('t') or 0))}")
        await answer("Đã quay về mốc cũ")
        now_txt = f"tính từ {per_from_txt()}" if per_from() else "tính như chưa từng reset"
        await show(f"↩️ Đã bỏ lần reset lúc {per_from_txt(float(last.get('t') or 0))} — /per giờ {now_txt}.")
        asyncio.create_task(per_send(chat, "m"))
        return
    return await answer()
