# Cac cho sua tren phan code lay nguyen van tu BabyBB: (cu, moi[, so lan]) — moi "cu" phai xuat hien dung so lan.
EDITS = [
    # --- phi taker cua Binance
    ("TAKER_FEE = 0.00055        # phi dong lenh market (taker) cua Bybit, de uoc tinh lai/lo du kien",
     "TAKER_FEE = 0.0005         # phi dong lenh market (taker) cua Binance USDⓈ-M (muc thuong), de uoc tinh lai/lo du kien"),
    # --- nut bam: chi chu bot trong chat rieng; nut cua /delkey
    ('''    if str((cq.get("from") or {}).get("id")) != str(cfg["bot_owner_id"]).strip():
        return await answer("Bạn không có quyền dùng bot này", True)
    data = cq.get("data") or ""
    mid = (cq.get("message") or {}).get("message_id")''',
     '''    owner = str(cfg["bot_owner_id"] or "").strip()
    cq_chat = (cq.get("message") or {}).get("chat") or {}
    if not owner or str((cq.get("from") or {}).get("id")) != owner or (cq_chat and str(cq_chat.get("id")) != owner):
        log(f"🚫 Bỏ qua nút bấm từ user {(cq.get('from') or {}).get('id')} — không phải chủ bot")
        return await answer("Bạn không có quyền dùng bot này", True)
    data = cq.get("data") or ""
    mid = (cq.get("message") or {}).get("message_id")
    if data.startswith("del:") or data == "del-cancel":        # /delkey: Xoa / Giu lai
        return await key_callback(cq, data, answer)'''),
    # --- Trailing tren san Binance: callbackRate tinh bang %
    ('''        dist = float(nat[0][1]["ts"])
        act = float(nat[0][1].get("act") or 0)
        out.append(f"🧵 Trailing {len(nat)} acc · hồi ~{dist / px * 100:.2f}% (cách {num(dist)})"
                   + (f" · kích hoạt {num(act)}" if act else ""))''',
     '''        rate = float(nat[0][1]["ts"])                       # Binance: Callback Rate tinh bang %
        act = float(nat[0][1].get("act") or 0)
        up = nat[0][1]["side"] == "Buy"
        wait = bool(act) and (px < act if up else px > act)     # chua cham gia kich hoat
        out.append(f"🧵 Trailing {rate:g}% · {len(nat)} acc (trên sàn) · hồi {rate:g}% từ đỉnh là đóng (~{num(px * rate / 100)})"
                   + (f" · chờ giá chạm {num(act)}" if wait else ""))'''),
    ('''    if size is None or size >= info["total"] * 0.995:
        busy["n"] += 1''',
     '''    full = size is None or size >= info["total"] * 0.995
    if full and trail_rate_ok(rate):
        busy["n"] += 1'''),
    ('''        plan = cc_plan(info, size)
        for c, p in acc_positions(sym):
            if c.name in plan:
                plans[f"trail:{c.name}:{sym}"]''',
     '''        plan = {x["c"].name: x["qty"] for x in info["subs"]} if full else cc_plan(info, size)
        if full:
            note += (f"\\n(Binance chỉ nhận Callback {TRAIL_NATIVE_MIN:g}–{TRAIL_NATIVE_MAX:g}%, bước 0.1% cho Trailing trên sàn "
                     f"— {rate:g}% nên tool tự theo dõi)")
        for c, p in acc_positions(sym):
            if c.name in plan:
                plans[f"trail:{c.name}:{sym}"]'''),
    # --- vao lenh: loi + goi y theo Binance
    ('''        msg = "❌ Chưa cài sub account nào\\n💡 Mở tool trên máy, dán apikey=apisecret của từng sub vào ô Sub account rồi bấm Lưu."''',
     '''        msg = "❌ Chưa có sub account nào\\n💡 Dùng /addkey để thêm API key của từng sub account."'''),
    ('''                  "💡 Kiểm tra lại tên coin: phải là hợp đồng USDT Perpetual đang giao dịch trên Bybit. "
                  "Coin giá rất nhỏ thường có tiền tố, vd #1000pepe."))''',
     '''                  "💡 Kiểm tra lại tên coin: phải là hợp đồng USDT Perpetual đang giao dịch trên Binance Futures. "
                  "Coin giá rất nhỏ thường có tiền tố, vd #1000pepe."))'''),
    ('''    if not opened and not allin and ("size quá nhỏ" in bad or "minimum order value" in bad or "below the lower limit" in bad):''',
     '''    if not opened and not allin and "size quá nhỏ" in bad:'''),
    ('''    if "size quá nhỏ" in bad or "minimum order value" in bad or "below the lower limit" in bad:
        mu = min_usdt(symbol, price)''',
     '''    if "size quá nhỏ" in bad:
        mu = min_usdt(symbol, price)'''),
    ('''        elif source in ("/buy", "/sell"):
            H.append(f"   Gõ lại: {source} #{coin.lower()} {mu:g} {tp:g} {sl:g}")
        else:
            unit = float(cfg["size_unit"]) or 1
            H.append(f"   Lệnh kênh cần size ≥ {math.ceil(mu / unit * 100) / 100:g} (1 = {unit:g} USDT), hoặc đổi sang chế độ Custom với size ≥ {mu:g} USDT.")
    if "insufficient" in bad or "not enough" in bad:''',
     '''        else:
            H.append(f"   Gõ lại: {source} #{coin.lower()} {mu:g} {tp:g} {sl:g}")
    if "insufficient" in bad or "not enough" in bad or "không đủ ký quỹ" in bad:'''),
    ('''            H.append("💡 Không đủ ký quỹ: giảm size hoặc nạp thêm USDT vào Unified Trading Account của sub.")
    if "số dư = 0" in bad:
        H.append("💡 Acc chưa có USDT khả dụng: chuyển USDT vào Unified Trading Account của sub đó.")''',
     '''            H.append("💡 Không đủ ký quỹ: giảm size hoặc chuyển thêm USDT vào ví USDⓈ-M Futures của sub.")
    if "số dư = 0" in bad:
        H.append("💡 Acc chưa có USDT khả dụng: chuyển USDT vào ví USDⓈ-M Futures của sub đó.")'''),
    ('''    if any(w in bad for w in ("too many visits", "server error", "server timeout", "try again", "http 5")):
        H.append("💡 Bybit đang quá tải / giới hạn tốc độ: tool đã tự gửi lại nhiều lần mà chưa qua. Gửi lại lệnh sau vài giây.")''',
     '''    if any(w in bad for w in ("-1003", "-1008", "-1015", "too many requests", "server busy", "mạng tới binance")):
        H.append("💡 Binance đang quá tải / giới hạn tốc độ hoặc mạng tới Binance chập chờn: gửi lại lệnh sau vài giây.")'''),
    ('''    if "api key" in bad or "apikey" in bad or "sign" in bad:
        H.append("💡 API key/secret sai hoặc đã hết hạn: tạo lại API key của sub và dán lại vào tool (dạng apikey=apisecret).")
    if "permission" in bad:
        H.append("💡 API key thiếu quyền: bật Contract → Orders + Positions (Read-Write) cho API key của sub.")
    if "unmatched ip" in bad or " ip " in bad:
        H.append("💡 IP máy bạn không nằm trong danh sách IP của API key: thêm IP hiện tại hoặc bỏ giới hạn IP.")
    if "risk limit" in bad:
        H.append("💡 Vượt giới hạn rủi ro của Bybit ở mức đòn bẩy này: giảm size hoặc hạ /lev.")
    if "lệch giờ" in bad:
        H.append("💡 Tool đã tự đồng bộ lại giờ với Bybit: gửi lại lệnh sau vài giây.")
    if "max" in bad and "qty" in bad:
        H.append(f"💡 Vượt khối lượng tối đa cho 1 lệnh market của {symbol} ({fmt(ins['maxmkt'])} {base} ≈ {float(ins['maxmkt']) * price:,.0f} USDT): giảm size.")
    if not [h for h in H if "tool đã tự" not in h]:
        H.append("💡 Lỗi do Bybit trả về (dòng ❌ ở trên). Kiểm tra position mode là One-Way và acc là Unified Trading Account; nếu vẫn lỗi, chụp lại tin này để nhờ sửa.")''',
     '''    if "-2015" in bad or "-2014" in bad or "-1022" in bad or "api key" in bad or "secret key" in bad:
        H.append("💡 API key / secret của acc đó sai, hết hạn, thiếu quyền Futures, hoặc IP máy chạy bot chưa nằm trong IP whitelist "
                 "của key. Kiểm tra bằng /checkkey, thay key bằng /setkey tên.")
    if "-4411" in bad or "tradfi" in bad:
        H.append("💡 Coin này là TradFi-Perps: đăng nhập sub account trên Binance và ký thoả thuận TradFi-Perps một lần là dùng được.")
    if "-2027" in bad or "-2028" in bad or "-4005" in bad:
        H.append(f"💡 Vượt giới hạn size của Binance ở mức đòn bẩy này (1 lệnh market tối đa {fmt(ins['maxmkt'])} {base} "
                 f"≈ {float(ins['maxmkt']) * price:,.0f} USDT): giảm size hoặc hạ /lev.")
    if not H:
        H.append("💡 Lỗi do Binance trả về (dòng ❌ ở trên). Kiểm tra acc đã bật Futures và có USDT trong ví USDⓈ-M Futures; "
                 "nếu vẫn lỗi, chụp lại tin này để nhờ sửa.")'''),
    # --- /status: khong co trang thai chay / dung
    ('''    lines = [f"Bot: {'🟢 ĐANG CHẠY' if cfg['running'] else '🔴 ĐANG DỪNG'}"]
    for sym, b in''', '''    lines = []
    for sym, b in'''),
    ('''    run = cfg["running"]
    blocks = [r_head(f"{title} — {'🟢 ĐANG CHẠY' if run else '🔴 ĐANG DỪNG'}")] if title else []''',
     '''    blocks = [r_head(title)] if title else []'''),
    ('''    if not title and not run:
        blocks.append(r_par("🔴 Bot đang dừng (/start để chạy lại)"))
''', ""),
    ("Chưa cài sub account nào.", "Chưa có sub account nào — dùng /addkey để thêm API key.", None),
    # --- so lieu acc: 1 lan goi Binance moi vong
    ('''        bal, pos = await asyncio.gather(c.balance(), c.positions())
        prev = status.get(c.name) or {}''',
     '''        bal, pos = await c.snapshot()
        prev = status.get(c.name) or {}'''),
    ('''        status[c.name] = {"balance": prev.get("balance"), "positions": prev.get("positions", []),
                          "error": str(e)[:120]}''',
     '''        if not prev.get("error"):
            log(f"⚠️ {c.name}: không lấy được số dư / position từ Binance — {explain(e)}")
        status[c.name] = {"balance": prev.get("balance"), "positions": prev.get("positions", []),
                          "error": explain(e)[:120]}'''),
    ('''        await asyncio.sleep(3 if status_every() == 3 else max(0.2, 1 - (time.time() - t_loop)))''',
     '''        # han muc Binance: 2400 diem / phut moi IP, moi lan hoi 1 acc ton 5 diem -> nhieu acc thi hoi thua lai
        await asyncio.sleep(max(3, len(clients) * 0.25) if status_every() == 3 else max(0.2, 1 - (time.time() - t_loop)))'''),
    ('''    return 1 if (live.get("mid") and live_every() == 1) else 3''',
     '''    return 1 if (live.get("mid") and live_every() == 1 and len(clients) <= 5) else 3'''),
    # --- chi nhan tin rieng cua chu bot (khong nghe kenh)
    ('''        return True                        # phan con thieu cua lenh vao dang dien do
    cp = u.get("channel_post") or {}
    return bool(cp and parse_command(cp.get("text") or ""))''',
     '''        return True                        # phan con thieu cua lenh vao dang dien do
    return False'''),
    ('''"allowed_updates": ["message", "channel_post", "callback_query"]''', '''"allowed_updates": ["message", "callback_query"]'''),
    ('''                        log("⚠️ Có 2 cửa sổ tool cùng chạy với 1 bot — tắt bớt 1 cửa sổ (chỉ để lại 1).")''',
     '''                        log("⚠️ Có 2 bản bot cùng chạy với 1 token Telegram — tắt bớt 1 bản (chỉ để lại 1).")'''),
    # Hop dong co tren san nhung chua / khong cho giao dich (vd Binance Demo de TRUTHUSDT o PENDING_TRADING): noi ro, khong bao "khong tim thay"
    ('''    if not symbol:
        near = near_names(cmd["coin"])''', '''    if not symbol and not_trading_of(cmd["coin"]):
        nt_sym, nt_st = not_trading_of(cmd["coin"])
        where = "Binance" + ("" if cfg.get("env") == "mainnet" else " Demo")
        msg = (f"❌ {nt_sym} có trên {where} nhưng đang KHÔNG cho giao dịch (trạng thái {nt_st}) — chưa vào lệnh\\n"
               + ("💡 Binance Demo chưa mở giao dịch coin này dù mainnet đã có. Thử coin khác trên demo."
                  if cfg.get("env") != "mainnet" else "💡 Coin chưa mở giao dịch hoặc đang tạm dừng / sắp huỷ niêm yết trên Binance."))
        log(msg); asyncio.create_task(notify(msg))
        return msg
    if not symbol:
        near = near_names(cmd["coin"])'''),
    # --- /resetper (giong BabyBB 1.44.0): moc tinh lai /per
    ("    return int(t * 1000) + time_offset, desc\n",
     "    if per_from() > t:                       # /resetper: chi tinh tu moc reset\n"
     "        t, desc = per_from(), f\"từ reset {per_from_txt()}\"\n"
     "    return int(t * 1000) + time_offset, desc\n"),
    ("    if kind == \"h\":\n        now = int(time.time() * 1000) + time_offset\n"
     "        data = await asyncio.gather(*(one(c, now - WEEK_MS) for c in clients))\n",
     "    if kind == \"h\":\n        now = int(time.time() * 1000) + time_offset\n"
     "        pf_ms = int(per_from() * 1000) + time_offset if per_from() else 0     # /resetper: bo lenh dong truoc moc\n"
     "        data = await asyncio.gather(*(one(c, max(now - WEEK_MS, pf_ms)) for c in clients))\n"),
    ("            data = await asyncio.gather(*(one(c, now - 30 * 86400 * 1000) for c in clients))",
     "            data = await asyncio.gather(*(one(c, max(now - 30 * 86400 * 1000, pf_ms)) for c in clients))"),
    ("    if R:\n        pass\n    else:\n"
     "        T.append(\"Chưa có position nào được đóng trong 30 ngày qua.\")\n"
     "        blocks.append(r_par(\"Chưa có position nào được đóng trong 30 ngày qua.\"))\n",
     "    empty = (f\"Chưa có position nào được đóng từ lúc reset /per ({per_from_txt()}).\" if per_from()\n"
     "             else \"Chưa có position nào được đóng trong 30 ngày qua.\")\n"
     "    if not R:\n"
     "        T.append(empty)\n"
     "        blocks.append(r_par(empty))\n"),
    ("    cf = float(cfg.get(\"chart_from\") or 0)             # moc tinh lai bieu do (bo du lieu truoc do)\n",
     "    cf = max(float(cfg.get(\"chart_from\") or 0), per_from())   # moc tinh lai bieu do (bo du lieu truoc do; /resetper)\n"),
    ("    return render_chart(pts, ticks), f\"Biểu đồ: balance TB mỗi acc, từ {since}\"\n",
     "    rb = per_reset_balance()\n"
     "    return render_chart(pts, ticks), f\"Biểu đồ: balance TB mỗi acc, từ {since}\" + (f\" · {rb}\" if rb else \"\")\n"),
    ("    if data == \"noop\":\n        return await answer()\n",
     "    if data == \"noop\":\n        return await answer()\n"
     "    if data.startswith(\"pr:\"):                 # /resetper: xac nhan / huy / quay ve moc cu\n"
     "        return await per_reset_cb(cq, data, answer)\n"
     "    if data.startswith(\"rn:\"):                 # /rename: xac nhan / huy\n"
     "        return await rename_cb(cq, data, answer)\n"),
    ('        days = max((end - start).days, 1)\n',
     '        if per_from() > start.timestamp():   # /resetper: truc ngang bat dau tu ngay reset\n            start = datetime.fromtimestamp(per_from()).replace(hour=0, minute=0, second=0, microsecond=0)\n        days = max((end - start).days, 1)\n'),
    ("Bybit", "Binance", None),
]
