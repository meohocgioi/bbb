

# ============================================================================
# Vao lenh
# ============================================================================
own_orders = set()                 # (ten acc, ma lenh) cac lenh DONG do chinh bot gui -> close watch khong bao lai


async def fix_tpsl(c, symbol, tp, sl, pside, side):
    """Sau khi khop: dat TP/SL chinh xac theo gia entry thuc te cua ca position."""
    if not tp and not sl:
        return
    ins = instruments[symbol]
    err = ""
    for k in range(6):
        await asyncio.sleep(0.4 if k else 0.05)
        try:
            r = next((r for r in await c.position_risk(symbol)
                      if (r.get("positionSide") or "BOTH") == pside and (_f(r.get("positionAmt")) > 0) == (side == "Buy")), None)
            if not r or not _f(r.get("entryPrice")):
                continue
            entry = _f(r["entryPrice"])
            p = {"symbol": symbol, "side": side, "ps": pside, "size": fmt(abs(D(r["positionAmt"]))), "avg": entry}
            tp_px, sl_px = tpsl_prices(entry, "BUY" if side == "Buy" else "SELL", tp, sl, ins["tick"])
            ok, err = await set_tpsl_one(c, p, tp=float(tp_px) if tp_px else None, sl=float(sl_px) if sl_px else None)
            if ok:
                return
            if "mạng" in err:
                continue                       # loi mang -> vong sau thu lai
            fill_note(f"⚠️ {c.name}: chưa đặt được TP/SL cho {coin_of(symbol)} ({err[:120]}) "
                      f"— xem TP/SL của acc này ở /status, cần thì chỉnh bằng Edit TP & SL")
            return
        except Exception as e:
            err = explain(e)
            log(f"⚠️ {c.name}: đặt TP/SL {symbol}: {err}")
    fill_note(f"⚠️ {c.name}: không đặt được TP/SL cho {coin_of(symbol)} ({err[:80] or 'không thấy position'}) — KIỂM TRA TAY!")


# ----------------------------------------------------------------------------
# Phan loai loi Binance (giong cac ham short_margin / transient / permanent ... cua BabyBB 1.39.x)
# r = {"retCode": 0 | ma loi Binance | NET | UNSURE | "httpNNN", "retMsg": ..., "http": ma HTTP}
# ----------------------------------------------------------------------------
UNSURE = "unsure"           # khong chac lenh da toi Binance hay chua -> KHONG dat lenh moi thay the
NET = "net"                 # mat mang khi gui
TOPUP_MAX = 2               # so lan gui bu toi da cho phan lenh khong khop
MARGIN_CODES = (-2019, -2028)
TRANSIENT_CODES = (-1001, -1003, -1008, -1015, -4131)
PERMANENT_CODES = (-1002, -1022, -1121, -2014, -2015, -4087, -4088, -4105, -4140, -4141, -4400, -4401, -4411)


def r_of(e):
    """Loi khi goi Binance -> dict kieu BabyBB."""
    if isinstance(e, BinanceError):
        return {"retCode": e.code if e.code is not None else f"http{e.status}", "retMsg": str(e.msg or ""), "http": e.status}
    if isinstance(e, Unsure):
        return {"retCode": UNSURE, "retMsg": "KHÔNG CHẮC lệnh đã vào hay chưa (mạng tới Binance lỗi đúng lúc gửi)", "http": 0}
    return {"retCode": NET, "retMsg": f"mạng tới Binance lỗi ({type(e).__name__})", "http": 0}


def r_txt(r):
    c = r.get("retCode")
    return str(r.get("retMsg") or "") if c in (NET, UNSURE) or str(c).startswith("http") else f"{r.get('retMsg')} ({c})"


def unsure_err(r):
    """Binance noi 'trang thai thuc hien KHONG RO' (-1006, -1007, HTTP 408 / 503 Unknown error / 5xx khong ma) hoac mat mang:
    lenh co the DA vao -> phai hoi lai theo ma lenh truoc khi gui lenh khac."""
    code, m, h = r.get("retCode"), str(r.get("retMsg", "")).lower(), r.get("http") or 0
    if code in (NET, -1006, -1007) or h == 408:
        return True
    if h >= 500 and code not in TRANSIENT_CODES:
        return not (h == 503 and "service unavailable" in m)
    return False


def transient(r):
    """Loi TAM THOI phia Binance (qua tai, gioi han toc do, bao ve gia): cho mot nhip roi gui lai dung lenh do."""
    code, m, h = r.get("retCode"), str(r.get("retMsg", "")).lower(), r.get("http") or 0
    return code in TRANSIENT_CODES or h == 429 or (h == 503 and "service unavailable" in m) or "try again" in m


def permanent(r):
    """Doi size / don bay / gui lai deu vo ich (API key, quyen, IP, coin dang khoa / chi cho dong): bao loi ngay."""
    code, m, h = r.get("retCode"), str(r.get("retMsg", "")).lower(), r.get("http") or 0
    return (code in PERMANENT_CODES or code == UNSURE or h in (401, 403, 418)
            or any(w in m for w in ("api-key", "api key", "permission", "only reduceonly", "only reduce-only")))


def short_margin(r):
    m = str(r.get("retMsg", "")).lower()
    return r.get("retCode") in MARGIN_CODES or "insufficient" in m


def risk_reject(r):
    """Gia tri position vuot tran cua bac don bay dang dat (-2027)."""
    return r.get("retCode") == -2027 or "maximum allowable position" in str(r.get("retMsg", "")).lower()


def qty_reject(r):
    """So luong 1 lenh vuot muc toi da cua 1 lenh market (-4005)."""
    return r.get("retCode") == -4005 or "greater than max quantity" in str(r.get("retMsg", "")).lower()


def min_reject(r):
    return r.get("retCode") in (-4164, -4004) or "notional must be no smaller" in str(r.get("retMsg", "")).lower()


def limit_reject(r):
    """Loi dang 'vuot gioi han' khac -> thu lai voi size nho hon."""
    m = str(r.get("retMsg", "")).lower()
    if transient(r) or permanent(r) or "price" in m:
        return False
    return any(w in m for w in ("limit", "exceed", "maximum", "too large"))


FILL_FINAL = ("FILLED", "CANCELED", "EXPIRED", "REJECTED", "EXPIRED_IN_MATCH")


async def order_state(c, symbol, cid):
    """-> lenh (dict) neu Binance co lenh nay; False neu Binance tra loi la KHONG co; None neu khong hoi duoc."""
    try:
        return await asyncio.wait_for(c.query_order(symbol, cid), 4)
    except BinanceError as e:
        return False if e.code == -2013 else None
    except Exception:
        return None


async def send_order(c, symbol, side, qty, pside, reduce=False, tag="o", stat=None):
    """Gui 1 lenh market. -> (r, lenh | None).
    Loi tam thoi -> gui lai. Khong ro lenh da toi Binance chua -> hoi lai theo ma lenh TRUOC khi lam gi tiep
    (lenh cu co the da vao, dat them la vao gap doi); Binance noi chac la khong co thi moi gui lai."""
    r, no_ws = {"retCode": NET, "retMsg": "", "http": 0}, False
    for k in range(4):
        cid = new_id(tag)
        t1 = time.time()
        o, r, maybe = (None, None, False) if no_ws else await ws_order(c, symbol, side, qty, pside, reduce, cid)
        if o is not None:                      # di qua WebSocket
            r = {"retCode": 0}
            if stat is not None:
                stat["ws"] = stat.get("ws", 0) + 1
        elif maybe:                            # WebSocket khong thay tra loi: co the da toi san -> hoi lai ben duoi
            r, no_ws = {"retCode": NET, "retMsg": "WebSocket không thấy trả lời", "http": 0}, True
        elif r is None:
            try:
                o = await c.market_order(symbol, side, fmt(qty), pside, reduce, cid)
                r = {"retCode": 0}
            except Exception as e:
                o, r = None, r_of(e)
        if stat is not None:
            stat.setdefault("rt", []).append((time.time() - t1) * 1000)
        if r["retCode"] != 0 and unsure_err(r):
            await asyncio.sleep(0.3)
            found = await order_state(c, symbol, cid)
            if found is False:                 # tra loi 'khong co': hoi them 1 lan cho chac (so lieu co the tre)
                await asyncio.sleep(0.7)
                found = await order_state(c, symbol, cid)
            if found:
                o, r = found, {"retCode": 0}
            elif found is None:
                return {"retCode": UNSURE, "http": 0, "cid": cid,
                        "retMsg": f"KHÔNG CHẮC lệnh đã vào hay chưa — mạng tới Binance lỗi đúng lúc gửi ({str(r.get('retMsg'))[:50]}); "
                                  "tool sẽ báo lại khi hỏi được Binance"}, None
            elif k < 3:
                continue                       # Binance xac nhan 2 lan la lenh chua toi -> gui lai
        if r["retCode"] == 0:
            if reduce:
                own_orders.add((c.name, f"{symbol}:{o.get('orderId')}"))
            o = await wait_filled(c, symbol, o)
            return r, o
        if transient(r) and k < 2:
            if stat is not None:
                stat["resend"] = stat.get("resend", 0) + 1
            await asyncio.sleep(1.5 if (r.get("http") == 429 or r.get("retCode") == -1003) else 0.5)
            continue
        return r, None
    return r, None


async def late_check(c, symbol, side, cid, pside, tp, sl, price):
    """Lenh gui dung luc mat mang, khong ro da vao chua: hoi lai dan (toi ~40 giay) roi bao ket qua that."""
    coin = coin_of(symbol)
    try:
        for w in (2, 4, 8, 12, 15):
            await asyncio.sleep(w)
            o = await order_state(c, symbol, cid)
            if o:
                done = _f(o.get("executedQty"))
                if done > 0:
                    px = _f(o.get("avgPrice")) or float(prices["map"].get(symbol) or price)
                    fill_note(f"ℹ️ {c.name}: lệnh {side_vn(side)} {coin} gửi lúc mạng lỗi thực ra ĐÃ vào (~{done * px:.0f} USDT) "
                              f"— tool đang đặt lại TP/SL theo entry.")
                    spawn(fix_tpsl(c, symbol, tp, sl, pside, side))
                else:
                    fill_note(f"ℹ️ {c.name}: lệnh {side_vn(side)} {coin} gửi lúc mạng lỗi đã tới Binance nhưng KHÔNG khớp — có thể gửi lại lệnh.")
                return
            if o is False:
                fill_note(f"ℹ️ {c.name}: lệnh {side_vn(side)} {coin} gửi lúc mạng lỗi KHÔNG vào (Binance không nhận được) — có thể gửi lại lệnh.")
                return
        fill_note(f"⚠️ {c.name}: vẫn chưa hỏi được Binance lệnh {side_vn(side)} {coin} đã vào hay chưa — xem /status trước khi gửi lại.")
    except Exception as e:
        log(f"⚠️ {c.name}: kiểm tra lại lệnh {symbol}: {type(e).__name__}: {str(e)[:80]}")


async def late_fill(c, symbol, side, cid, want, pside, tp, sl):
    """Binance moi bao 'da nhan lenh' (NEW / dang khop): hoi lai toi khi xong roi bao neu khop thieu."""
    coin = coin_of(symbol)
    try:
        for w in (1, 2, 4, 8):
            await asyncio.sleep(w)
            o = await order_state(c, symbol, cid)
            if o and o.get("status") in FILL_FINAL:
                done = D(str(o.get("executedQty") or 0))
                if done > 0:
                    spawn(fix_tpsl(c, symbol, tp, sl, pside, side))
                if done < want:
                    px = _f(o.get("avgPrice")) or float(prices["map"].get(symbol) or 0)
                    fill_note(f"⚠️ {c.name}: lệnh {side_vn(side)} {coin} chỉ khớp ~{float(done) * px:.0f}/{float(want) * px:.0f} USDT "
                              f"(sổ lệnh mỏng / giá chạy quá biên độ bảo vệ giá). Size thật xem ở /status.")
                return
        fill_note(f"⚠️ {c.name}: Binance đã nhận lệnh {side_vn(side)} {coin} nhưng chưa báo khớp xong — xem /status.")
    except Exception as e:
        log(f"⚠️ {c.name}: kiểm tra khớp lệnh {symbol}: {type(e).__name__}: {str(e)[:80]}")


def lev_on_ex(c, symbol):
    """Don bay dang dat tren Binance cho coin nay (None = chua biet)."""
    # uu tien: muc bot vua dat -> muc Binance bao (doc lai 10 phut / lan) -> muc da nho tu lan chay truoc
    v = c.lev.get(symbol) or (sym_cfg.get((c.name, symbol)) or {}).get("lev") or lev_cache.get((c.name, symbol))
    return float(v) if v else None


def risk_plan(brackets, want, avail, lev0, maxlev, ex_val=0.0, cur=None, shrink=1.0, only=None):
    """Don bay + size kha thi NHAT khi bi bac don bay gioi han (don bay cao -> tran gia tri position thap; don bay thap
    -> can nhieu ky quy). Thu moi muc don bay, lay muc cho size lon nhat (<= want); bang nhau thi lay muc gan lev0 nhat."""
    total = avail + (ex_val / cur if ex_val and cur else 0.0)

    def margin(L):
        return max(0.0, (total * SAFETY - ex_val / L) / (1 / L + FEE_RESERVE))

    def tier(L):
        caps = [cap for bl, cap in brackets if bl >= L]
        return max(0.0, max(caps) * RISK_ROOM - ex_val) if caps else 0.0
    if only is not None:
        cands = {float(only)}
    else:
        cands = {float(x) for x in range(1, int(maxlev) + 1)} | {float(lev0)} | {float(bl) for bl, _ in brackets}
        cands = {L for L in cands if 1 <= L <= maxlev + 1e-9}
    best = [(min(want, margin(L), tier(L)) * shrink, L) for L in sorted(cands)]
    top = max(v for v, _ in best) if best else 0
    if top <= 0:
        return lev0, 0.0
    v, L = min(((v, L) for v, L in best if v >= top - max(0.01, top * 0.001)), key=lambda x: (abs(x[1] - float(lev0)), x[1]))
    return int(L), v


def fits(brackets, lev, value):
    caps = [cap for bl, cap in brackets if bl >= lev]
    return bool(caps) and value <= max(caps) * RISK_ROOM


async def open_one(c, symbol, notional, tp, sl, price, allin=None, side="Buy"):
    """allin = None: lenh co size (don bay theo /lev). allin = ("max",): toan bo so du o don bay max cua coin.
    -> 1 dong ket qua (✅ / ❌) dung mau cua BabyBB. Thu tu xu ly loi giong BabyBB 1.39.9."""
    ins = instruments[symbol]
    bside = "BUY" if side == "Buy" else "SELL"
    filled, filled_v = [D(0)], [D(0)]           # so luong da khop + gia tri da khop
    pside = "BOTH"
    try:
        # so du + position: dung so lieu vong /status dang nho neu con moi (khong ton them 1 lan hoi Binance)
        st = status.get(c.name) or {}
        plist = cached_positions(c)
        avail = st.get("balance") if plist is not None else None
        if avail is None:
            err = ""
            for _ in range(2):                  # hoi so du loi -> hoi lai 1 lan
                try:
                    avail, plist = await asyncio.wait_for(c.snapshot(), 6)
                    break
                except Exception as e:
                    err = explain(e)
            if avail is None:
                return f"❌ {c.name}: không lấy được số dư từ Binance ({err[:80]})"
        try:
            hedge, brackets = await asyncio.gather(c.hedge_mode(), tiers_for(c, symbol))
        except Exception as e:
            return f"❌ {c.name}: {explain(e)}"
        if not brackets:
            return f"❌ {c.name}: không lấy được bậc đòn bẩy của {symbol} từ Binance"
        maxlev = int(brackets[0][0])
        pside = ("LONG" if side == "Buy" else "SHORT") if hedge else "BOTH"
        same = next((p for p in plist if p["symbol"] == symbol and p["side"] == side), None)
        opposite = None if hedge else next((p for p in plist if p["symbol"] == symbol and p["side"] != side), None)
        mu = min_usdt(symbol, price)
        size_note, note, lev, lev_first, fixed_lev = "", "", None, False, bool(allin_setting())
        ex_val = float(same["size"]) * same["avg"] if same else 0.0
        cur = (_f(same.get("lev"), 1.0) or 1.0) if same else None
        ex_margin = ex_val / cur if same else 0.0
        if opposite is not None:               # one-way + lenh nguoc chieu = giam / dao position: giu nguyen don bay
            if allin:
                return f"❌ {c.name}: đang có position ngược chiều {symbol} — /close #{coin_of(symbol).lower()} trước"
            real = float(notional)
        else:
            if avail <= 0 and not ex_val:
                return f"❌ {c.name}: số dư = 0"
            lev, real = plan_size(brackets, avail, None if allin else notional, None if allin else allin_setting(),
                                  ex_val, ex_margin)
            if same:                           # Binance ap don bay cho CA position: khong ha don bay cua position dang co
                lev = max(lev, min(int(cur), maxlev))
                if lev != int(cur):
                    note = f" | cả position x{cur:g} → x{lev}"
                    lev_first = True           # lenh tinh theo don bay moi: phai doi TRUOC, gui truoc chac chan bi tu choi
            if lev < 1 or real <= 0:
                return (f"❌ {c.name}: số dư không đủ để mở size tối thiểu ~{mu:g} USDT của {coin_of(symbol)} "
                        f"(khả dụng {avail:.2f} USDT)")
            if allin:
                note = f" | toàn bộ vốn {avail:.2f} USDT"
            elif real < notional - 0.01:
                size_note = f" (giảm size còn {real:.0f} USDT — tối đa với số dư ở x{lev})"
        # Don bay: /lev auto + Cross + chua co position + don bay tren san da du -> giu nguyen (doi don bay cung luc voi lenh
        # lam lenh cham hon). Chua biet don bay tren san -> gui lenh luon, Binance bao thieu ky quy moi doi (lazy).
        lev_task, pre_err, lazy = None, None, False
        known = lev_on_ex(c, symbol)
        cross = (sym_cfg.get((c.name, symbol)) or {}).get("margin", "CROSSED") != "ISOLATED"
        if lev is not None:
            keep_ok = fits(brackets, known if known else maxlev, real)
            if not allin and not fixed_lev and same is None and cross and keep_ok and (known is None or known >= lev):
                lazy = known is None
                if known is not None:
                    lev = int(known)
            elif known != float(lev):
                if lev_first:
                    pre_err = await set_lev(c, symbol, lev)
                else:
                    lev_task = asyncio.create_task(set_lev(c, symbol, lev))
        qty = floor_step(D(str(real)) / D(str(price)), ins["step"])
        minval = float(ins.get("minval") or 0)
        if qty < ins["min"] or float(qty) * price < minval * 0.999:
            if lev_task:
                lev_task.cancel()
            if allin or notional >= mu:        # size dat du lon nhung so du khong mo noi muc toi thieu cua san
                return (f"❌ {c.name}: số dư không đủ để mở size tối thiểu ~{mu:g} USDT của {coin_of(symbol)} "
                        f"(với số dư hiện tại mở được tối đa ~{max(real, 0):.2f} USDT)")
            return f"❌ {c.name}: size quá nhỏ (min ≈ {mu:g} USDT)"
        target = [qty]                          # TONG so luong muon vao
        cap_q, n_parts, n_sent, topups = [ins["maxmkt"]], [0], [0], [0]
        late = []                               # lenh Binance moi nhan, chua khop xong
        flipped = [False]

        async def place_one(q):
            nonlocal pside
            n_sent[0] += 1
            r, o = await send_order(c, symbol, bside, q, pside, stat=order_stat)
            if r["retCode"] == -4061 and not flipped[0]:
                # che do position tren san (one-way / hedge) khac voi dieu tool dang nho -> hoi lai, gui lai
                flipped[0] = True
                h2 = await c.hedge_mode(refresh=True)
                pside = ("LONG" if side == "Buy" else "SHORT") if h2 else "BOTH"
                n_sent[0] += 1
                r, o = await send_order(c, symbol, bside, q, pside, stat=order_stat)
            if r["retCode"] == UNSURE:
                spawn(late_check(c, symbol, side, r["cid"], pside, tp, sl, price))
            return r, o, q

        async def place():
            """Gui phan CON THIEU cua target. Lon hon khoi luong toi da 1 lenh market -> chia nhieu lenh bang nhau, gui cung
            luc (moi dot 5 lenh); Binance van bao qua lon -> chia nho hon. Khop thieu (het han vi bao ve gia / so lenh mong)
            -> gui bu phan thieu toi da TOPUP_MAX lan."""
            bad = None
            for _ in range(5 + TOPUP_MAX):
                rem = target[0] - filled[0] - sum((q for _, q in late), D(0))
                if rem < ins["min"] or float(rem) * price < minval * 0.999:
                    return {"retCode": 0}
                parts, bad, short = split_parts(floor_step(rem, ins["step"]), cap_q[0], ins["step"]), None, False
                for i in range(0, len(parts), 5):
                    grp = parts[i:i + 5]
                    rs = [await place_one(grp[0])] if len(grp) == 1 else await asyncio.gather(*(place_one(p) for p in grp))
                    for r, o, q in rs:
                        if r["retCode"] != 0:
                            bad = bad or r
                            continue
                        n_parts[0] += 1
                        got = D(str(o.get("executedQty") or 0))
                        filled[0] += got
                        # Binance Demo tra avgPrice 0 du lenh da khop -> lay cumQuote, khong co thi gia luc gui lenh
                        avg, cq = D(str(o.get("avgPrice") or 0)), D(str(o.get("cumQuote") or 0))
                        filled_v[0] += cq if cq > 0 else got * (avg if avg > 0 else D(str(price)))
                        if o.get("status") not in FILL_FINAL:
                            late.append((o.get("clientOrderId"), q - got))
                            spawn(late_fill(c, symbol, side, o.get("clientOrderId"), q, pside, tp, sl))
                        elif got < q:
                            short = True
                    if bad:
                        break
                if bad is not None and qty_reject(bad):
                    try:                        # muc toi da 1 lenh cua san vua doi? -> lay lai, roi chia nho hon
                        await asyncio.wait_for(load_instruments(symbol), 3)
                    except Exception:
                        pass
                    new_cap = floor_step(min(instruments[symbol]["maxmkt"], max(parts) / 2), ins["step"])
                    if new_cap < ins["min"]:
                        return bad
                    cap_q[0] = new_cap
                    continue
                if bad is not None:
                    return bad
                if short:
                    if topups[0] >= TOPUP_MAX:
                        return {"retCode": "thin", "retMsg": f"còn thiếu sau {TOPUP_MAX} lần gửi bù — sổ lệnh mỏng hoặc giá chạy "
                                                            "quá biên độ bảo vệ giá của Binance"}
                    topups[0] += 1
                    log(f"{c.name}: lệnh {coin_of(symbol)} khớp thiếu → gửi bù lần {topups[0]}")
                    continue
                return {"retCode": 0}
            return bad or {"retCode": 0}

        pos_dirty[c.name] = time.time()
        r = await place()
        t_ack = time.time()
        lev_err = pre_err
        if lev_task:
            lev_err = await lev_task
            lev_task = None
            if r["retCode"] != 0 and not permanent(r) and (not lev_err or not (short_margin(r) or risk_reject(r))):
                r = await place()               # lenh den truoc khi don bay kip doi -> gui lai
        # Binance tu choi -> tuy loai loi ma doi don bay / giam size / chia lenh / gui lai, cho toi khi vao duoc:
        #   thieu ky quy        : dat dung don bay -> nang don bay (khong vuot bac) -> giam dan size (toi da 8 luot)
        #   vuot bac don bay    : ha don bay theo bang bac, khong du so du thi lay size lon nhat (3 luot)
        #   sat muc toi thieu   : nang len dung muc toi thieu cua san (1 luot)
        #   loi tam thoi keo dai: cho 0.5 giay roi gui lai dung size do
        #   gioi han khac / loi chua ro: gui lai 1 lan, roi giam size con 70% moi luot (5 luot)
        #   loi vinh vien (API key, quyen, coin bi khoa): dung ngay, bao loi
        tries, want0, refreshed, rk, why, gk = 0, real, False, 0, "thiếu ký quỹ", 0
        bumped, lev_stuck, qty0 = False, False, qty
        while r["retCode"] not in (0, "thin") and not permanent(r):
            if short_margin(r):
                if tries >= 8:
                    break
                tries += 1
                mx = max(1, min(maxlev, max_lev_for(brackets, real + ex_val) or 1))
                if lazy:                        # don bay dang dat tren san thap hon muc can -> dat dung muc can, gui lai
                    lazy = False
                    lev_err = await set_lev(c, symbol, lev)
                    if not lev_err:
                        r = await place()
                        continue
                if not allin and lev is not None and lev < mx and not lev_err:
                    err = await set_lev(c, symbol, mx)
                    if not err:
                        note += f" (thiếu ký quỹ → tự nâng đòn bẩy x{lev} → x{mx})"
                        lev = mx
                        r = await place()
                        continue
                lev_eff = float(lev or lev_on_ex(c, symbol) or 1)
                if lev_err:                     # khong doi duoc don bay: tinh size theo don bay dang co THAT tren san
                    lev_eff = float(lev_on_ex(c, symbol) or cur or lev or 1)
                if not refreshed:               # hoi lai so du that, tinh size vua du o don bay hien tai
                    refreshed = True
                    try:
                        fresh = (await asyncio.wait_for(c.snapshot(), 4))[0]
                        real = min(real * 0.98, float(filled[0]) * price
                                   + fresh * SAFETY * lev_eff / (1 + FEE_RESERVE * lev_eff))
                    except Exception:
                        real *= 0.9
                else:
                    real *= 0.85
                q2 = floor_step(D(str(real)) / D(str(price)), ins["step"])
                if q2 < ins["min"] or q2 - filled[0] < ins["min"]:
                    break
                target[0] = q2
                r = await place()
            elif opposite is None and risk_reject(r) and rk < 3 and not lev_stuck:
                # Vuot tran bac don bay o don bay dang dat tren san -> doi sang don bay + size kha thi nhat, gui lai
                rk += 1
                try:
                    await asyncio.wait_for(load_tiers(symbol, c), 3)
                    brackets = risk_tiers.get(symbol) or brackets
                except Exception:
                    pass
                L2, S2 = risk_plan(brackets, want0, avail, lev or 1, maxlev, ex_val, cur, 0.85 ** (rk - 1))
                on_ex = lev_on_ex(c, symbol)
                if S2 > 0 and (on_ex is None or on_ex != float(L2)):
                    err = await set_lev(c, symbol, L2)
                    if err and on_ex is not None:   # khong doi duoc don bay -> giu don bay cu, chi giam size cho vua bac
                        L2, S2 = risk_plan(brackets, want0, avail, on_ex, maxlev, ex_val, cur, 0.85 ** (rk - 1), only=on_ex)
                    elif err:
                        lev_err, lev_stuck = err, True
                        continue
                q2 = floor_step(D(str(S2)) / D(str(price)), ins["step"])
                if S2 <= 0 or q2 < ins["min"]:
                    lev_stuck = True
                    continue
                if S2 < want0 - 0.01:
                    why = "giới hạn bậc đòn bẩy của Binance"
                elif rk == 1 and lev is not None and L2 != lev:
                    note += f" (Binance giới hạn size ở đòn bẩy cao → dùng x{L2})"
                lev, real, lazy, target[0] = L2, S2, False, q2
                r = await place()
            elif min_reject(r):
                # Gia tri lenh sat muc toi thieu cua san (gia nhich, lam tron) -> nang len dung muc toi thieu, gui lai 1 lan
                need = max(D(str(minval)) * D("1.03") / D(str(price)), ins["min"])
                q2 = (need / ins["step"]).to_integral_value(rounding="ROUND_CEILING") * ins["step"]
                if bumped or filled[0] > 0 or q2 <= target[0] or (not allin and notional < minval * 0.95):
                    break
                bumped, target[0], real = True, q2, float(q2) * price
                want0 = min(want0, real)
                r = await place()
            else:
                if gk >= 5 or r["retCode"] == -4061:
                    break
                gk += 1
                if transient(r):
                    await asyncio.sleep(0.5)    # Binance dang ban / bao ve gia: cho them roi gui lai DUNG size do
                elif gk == 1 and not limit_reject(r) and not risk_reject(r):
                    # Loi chua ro: lay lai thong so hop dong (buoc so luong / muc toi thieu co the vua doi) roi gui lai 1 lan
                    try:
                        await asyncio.wait_for(load_instruments(), 5)
                        ins = instruments[symbol]
                    except Exception:
                        await asyncio.sleep(0.25)
                    q2 = floor_step(D(str(real)) / D(str(price)), ins["step"])
                    if q2 >= ins["min"] and q2 - filled[0] >= ins["min"]:
                        target[0] = q2
                else:                           # 'vuot gioi han' / van loi: giam dan size (70% moi luot)
                    real, why = real * 0.7, "Binance giới hạn size của lệnh này"
                    q2 = floor_step(D(str(real)) / D(str(price)), ins["step"])
                    if q2 < ins["min"] or q2 - filled[0] < ins["min"] or float(q2) * price < minval:
                        break
                    target[0] = q2
                r = await place()
        got_late = sum((q for _, q in late), D(0))
        if filled[0] <= 0 and not late:
            if r["retCode"] == UNSURE:
                return f"❌ {c.name}: {r.get('retMsg')}. Xem /status trước khi gửi lại lệnh."
            extra = f" | đặt đòn bẩy x{lev} lỗi: {lev_err}" if lev_err else ""
            if min_reject(r):
                return f"❌ {c.name}: size quá nhỏ (min ≈ {mu:g} USDT)"
            return f"❌ {c.name}: vào lệnh lỗi: {explain_r(r)}{extra}"
        val = float(filled_v[0]) + float(got_late) * price
        if r["retCode"] not in (0, "thin"):     # vao duoc 1 phan, phan con lai Binance khong nhan nua
            size_note = f" (giảm size còn {val:.0f} USDT — phần còn lại Binance từ chối: {explain_r(r)[:90]})"
        elif r["retCode"] == "thin":
            size_note = f" (chỉ khớp ~{val:.0f} USDT: {r['retMsg']})"
        elif filled[0] + got_late < qty0 - ins["step"] / 2:
            size_note = f" (giảm size còn {val:.0f} USDT vì {why})"
        elif size_note:                         # da giam tu truoc khi gui: ghi con so THAT sau khi lam tron
            size_note = re.sub(r"giảm size còn [\d.,]+ USDT", f"giảm size còn {val:.0f} USDT", size_note, count=1)
        if topups[0] and r["retCode"] == 0:
            note += f" (lần đầu khớp thiếu → đã gửi bù {topups[0]} lần, đủ size)"
        if n_parts[0] > 1 + topups[0]:
            note += f" (chia {n_parts[0] - topups[0]} lệnh)"
        if tries or rk or gk or bumped or n_sent[0] > n_parts[0]:
            t_ack = time.time()
            order_stat["resend"] = order_stat.get("resend", 0) + max(0, n_sent[0] - n_parts[0])
        order_ack["t"] = max(order_ack["t"], t_ack)
        lev_txt = "" if (lazy or lev is None) else f"x{lev}"
        if lev_err:                             # lenh da vao o don bay dang co san tren Binance
            old = lev_on_ex(c, symbol)
            log(f"{c.name}: không đổi được đòn bẩy {symbol} sang x{lev} ({lev_err}) — lệnh vào ở đòn bẩy cũ")
            lev_txt = (f"x{old:g}" if old else "đòn bẩy cũ") + f" (không đổi được sang x{lev})"
            note = note.split(" | cả position")[0]
        c.dirty = True
        if opposite is None:
            spawn(fix_tpsl(c, symbol, tp, sl, pside, side))
        return f"✅ {c.name}: {side_vn(side)} {symbol} ~{val:.2f} USDT{', ' + lev_txt if lev_txt else ''}{size_note}{note}"
    except Exception as e:
        if filled[0] > 0:                       # da co lenh khop roi moi loi: KHONG duoc bao la chua vao
            spawn(fix_tpsl(c, symbol, tp, sl, pside, side))
            log(f"⚠️ {c.name}: lỗi sau khi đã vào lệnh {symbol}: {type(e).__name__}: {e}")
            return (f"✅ {c.name}: {side_vn(side)} {symbol} ~{float(filled_v[0]):.2f} USDT "
                    f"(đã vào lệnh; có lỗi phụ sau đó: {type(e).__name__} — xem /status)")
        return f"❌ {c.name}: {explain(e)}"


def r_exc(r):
    """Loi dang dict -> exception de explain() viet ra cau tieng Viet."""
    code = r.get("retCode")
    if code == UNSURE:
        return Unsure()
    if code == NET:
        return httpx.ConnectError(str(r.get("retMsg") or "mạng lỗi"))
    return BinanceError(r.get("http") or 400, code if isinstance(code, int) else None, str(r.get("retMsg") or ""))


def explain_r(r):
    """Loi dang dict -> cau tieng Viet (dung goi y cua explain() khi co)."""
    code = r.get("retCode")
    if isinstance(code, int):
        return explain(BinanceError(r.get("http") or 400, code, str(r.get("retMsg") or "")))
    return r_txt(r)


# ============================================================================
# Dong lenh
# ============================================================================
USDT_LIKE = ("USDT", "USDC", "FDUSD", "BFUSD", "USD1")


def trade_fee(t):
    """Phi cua 1 lan khop, quy ra USDT (phi tra bang BNB thi doi theo gia BNB hien tai)."""
    fee, asset = _f(t.get("commission")), str(t.get("commissionAsset") or "USDT")
    if asset in USDT_LIKE:
        return fee
    return fee * float(prices["map"].get(asset + "USDT") or 0)


async def algo_sweep(c, p):
    """Position da dong het -> go TP / SL / Trailing con treo cua no (neu Binance chua tu go)."""
    try:
        await asyncio.sleep(1.0)
        old = await algo_of(c, p)
        await algo_cancel(c, old["tp"] + old["sl"] + old["trail"])
    except Exception as e:
        log(f"{c.name}: chưa gỡ được lệnh chờ của {p['symbol']}: {explain(e)}")


async def close_one(c, pct=100, plan=None, only=None, ack=None):
    """Dong pct% moi position cua 1 acc (hoac dung so luong trong plan = {symbol: qty}),
    tra ve list dict ket qua (co phi + PnL thuc te neu lay duoc).
    Dung so lieu position bot dang nho de gui lenh NGAY; Binance tu choi (position vua doi) -> hoi lai roi gui lai 1 lan."""
    rows = []
    try:
        plist = cached_positions(c)
        from_cache = plist is not None
        if plist is None:
            plist = await c.positions()

        def close_qty(p):
            """-> (so luong, None) hoac (None, dong bao loi)"""
            if plan is not None:
                return fmt(min(D(str(plan[p["symbol"]])), D(str(p["size"])))), None
            if pct >= 100:
                return p["size"], None
            ins = instruments.get(p["symbol"])
            q = floor_step(D(p["size"]) * D(pct) / 100, ins["step"]) if ins else D(0)
            if not ins or q < ins["min"]:
                need = f"~{float(ins['min']) * p['avg']:.0f} USDT" if ins else "?"
                return None, {"acc": c.name, "symbol": p["symbol"], "ok": False,
                              "err": f"{pct}% của position (~{float(p['size']) * p['avg'] * pct / 100:.0f} USDT) nhỏ hơn mức tối thiểu {need} — chọn % lớn hơn"}
            return fmt(q), None

        async def order(p, qty):
            """Dong qty bang lenh market chi-giam; vuot khoi luong toi da 1 lenh thi chia nho. -> ([lenh da khop], loi | None)"""
            pos_dirty[c.name] = time.time()
            ins = instruments.get(p["symbol"])
            total, done = D(str(qty)), []
            parts = split_parts(total, ins["maxmkt"], ins["step"]) if ins else [total]
            for part in parts:
                # loi tam thoi / mat mang: send_order tu hoi lai theo ma lenh va gui lai (khong bao gio dong trung)
                r, o = await send_order(c, p["symbol"], close_side(p), part, p.get("ps", "BOTH"), reduce=True, tag="c")
                if r["retCode"] != 0:
                    return done, r_exc(r)
                done.append(o)
            return done, None
        todo = []
        for p in list(plist):
            if only and p["symbol"] != only:
                continue
            if plan is not None and p["symbol"] not in plan:
                continue
            qty, bad = close_qty(p)
            if bad:
                rows.append(bad)
                continue
            done, err = await order(p, qty)
            if err is not None and not done and from_cache and not isinstance(err, Unsure):
                fresh = await c.positions()            # so lieu nho da cu -> hoi lai Binance, gui lai 1 lan
                p2 = next((x for x in fresh if x["symbol"] == p["symbol"] and x["side"] == p["side"]), None)
                if p2 is None:
                    continue                           # position da dong tu truoc: khong con gi de dong
                p = p2
                qty, bad = close_qty(p)
                if bad:
                    rows.append(bad)
                    continue
                done, err = await order(p, qty)
            if ack is not None:
                ack.append(time.time())
            got = sum((D(str(o.get("executedQty") or 0)) for o in done), D(0))
            ok = got > 0
            if ok:
                qty = fmt(got)
            frac = float(qty) / float(p["size"]) if float(p["size"]) else 1
            row = {"acc": c.name, "symbol": p["symbol"], "side": p["side"], "size": qty,
                   "usd": float(qty) * p["avg"], "lev": p["lev"], "entry": p["avg"], "exit": None, "fee": None,
                   "pnl": p["pnl"] * frac, "pct": p["pct"], "est": True,
                   "ok": ok, "err": "" if ok else (explain(err) if err else "lệnh không khớp")}
            if ok and err is not None:
                log(f"⚠️ {c.name}: chỉ đóng được {qty}/{close_qty(p)[0]} {p['symbol']}: {explain(err)}")
            rows.append(row)
            if ok:
                todo.append((row, p, done, frac))
                if frac >= 0.999999:
                    spawn(algo_sweep(c, dict(p)))
        c.dirty = True

        async def settle(row, p, done, frac):
            """Phi + PnL that cua lenh dong, lay tu cac lan khop (userTrades)."""
            want = float(row["size"])
            for k in range(5):
                await asyncio.sleep(0.25 if k else 0.05)
                tr = [t for xs in await asyncio.gather(*(c.order_trades(p["symbol"], o["orderId"]) for o in done)) for t in xs]
                q = sum(_f(t.get("qty")) for t in tr)
                if q >= want * 0.999:
                    xv = sum(_f(t.get("quoteQty")) for t in tr)
                    close_fee = sum(trade_fee(t) for t in tr)
                    open_fee = (p.get("fee") or 0) * frac
                    if not open_fee and xv:    # chua biet phi mo -> coi nhu cung muc phi voi lenh dong
                        open_fee = close_fee / xv * p["avg"] * q
                    pnl = sum(_f(t.get("realizedPnl")) for t in tr) - close_fee - open_fee
                    ev = p["avg"] * q
                    row.update(pnl=pnl, fee=close_fee + open_fee, exit=xv / q if q else None, est=False,
                               pct=(pnl / ev * 100) if ev else 0)
                    return
        if todo:
            res = await asyncio.gather(*(settle(*t) for t in todo), return_exceptions=True)
            for r in res:
                if isinstance(r, Exception):
                    log(f"{c.name}: chưa lấy được phí / PnL thật của lệnh đóng ({explain(r)}) — dùng số ước tính")
    except Exception as e:
        rows.append({"acc": c.name, "symbol": "", "ok": False, "err": explain(e)[:120]})
    return rows


# ============================================================================
# Lich su dong lenh: dung lai tu cac lan khop (GET /fapi/v1/userTrades)
# Binance khong co bang "closed PnL" nhu Bybit: moi lan khop DONG position co realizedPnl khac 0 (chua tru phi).
# ============================================================================
WEEK_MS = 7 * 86400 * 1000


def now_ms():
    return int(time.time() * 1000) + time_offset


def cur_amt(name, sym):
    """So luong position one-way hien tai cua 1 coin (co dau: Long duong, Short am); None = chua co so lieu moi."""
    st = status.get(name) or {}
    if st.get("error") or not st.get("t") or time.time() - st["t"] > 15:
        return None
    return sum(float(p["size"]) * (1 if p["side"] == "Buy" else -1)
               for p in st.get("positions") or [] if p["symbol"] == sym and p.get("ps", "BOTH") == "BOTH")


def closed_parts(trades, cur=None):
    """{ma lan khop: so luong DONG position cua lan khop do}.
    Hedge mode: theo positionSide. One-way: lan khop co realizedPnl khac 0; them vao do, neu biet position hien tai (cur)
    thi di nguoc tu hien tai ve qua khu de nhan ra ca lan dong dung gia entry (PnL = 0) va lenh dao chieu."""
    out, pos = {}, cur
    for t in sorted(trades, key=lambda t: (int(t.get("time") or 0), int(t.get("id") or 0)), reverse=True):
        q = _f(t.get("qty"))
        ps = t.get("positionSide") or "BOTH"
        if ps != "BOTH":
            if (ps == "LONG") == (t.get("side") == "SELL"):
                out[t.get("id")] = q
            continue
        signed = q if t.get("side") == "BUY" else -q
        closed = q if _f(t.get("realizedPnl")) != 0 else 0.0
        if pos is not None:
            before = pos - signed
            if before * signed < 0 and abs(before) > q * 1e-9:     # lenh nguoc chieu voi position luc do
                closed = min(q, abs(before))
            pos = before
        if closed > 0:
            out[t.get("id")] = closed
    return out


def closes_from_trades(name, sym, trades, cur=None, opens=None):
    """Cac lan khop cua 1 coin (tu 1 thoi diem toi GIO) -> moi LENH dong 1 ban ghi (ten truong giong closed-pnl cua Bybit
    de phan hien thi dung chung). closedPnl da tru phi dong + phan phi mo tuong ung. cur: xem closed_parts.
    opens: list nhan them (thoi gian, so luong) cua cac lan khop MO position."""
    parts = closed_parts(trades, cur)
    ov = of = 0.0
    by = {}
    for t in trades:
        q, c = _f(t.get("qty")), parts.get(t.get("id"), 0.0)
        if q <= 0:
            continue
        if c < q:                                              # phan MO position cua lan khop nay
            ov += _f(t.get("quoteQty")) * (q - c) / q
            of += trade_fee(t) * (q - c) / q
            if opens is not None:
                opens.append((int(t.get("time") or 0), q - c))
        if c > 0:
            by.setdefault(t.get("orderId"), []).append((t, c / q))
    open_rate = (of / ov) if ov else None
    out = []
    for oid, ts in by.items():
        q = sum(_f(t.get("qty")) * f for t, f in ts)
        xv = sum(_f(t.get("quoteQty")) * f for t, f in ts)
        gross = sum(_f(t.get("realizedPnl")) for t, _ in ts)
        close_fee = sum(trade_fee(t) * f for t, f in ts)
        sell = ts[0][0].get("side") == "SELL"                  # lenh dong SELL = position Long
        ev = xv - gross if sell else xv + gross
        rate = open_rate if open_rate is not None else (close_fee / xv if xv else 0.0)
        open_fee = ev * rate
        out.append({"symbol": sym, "orderId": f"{sym}:{oid}", "rawId": oid, "side": "Sell" if sell else "Buy",
                    "closedSize": q, "cumEntryValue": ev, "cumExitValue": xv, "closedPnl": gross - close_fee - open_fee,
                    "openFee": open_fee, "closeFee": close_fee,
                    "updatedTime": max(int(t.get("time") or 0) for t, _ in ts),
                    "leverage": lev_cache.get((name, sym)) or 1})
    return sorted(out, key=lambda x: x["updatedTime"])


async def trades_between(c, sym, start_ms, end_ms=None):
    """Moi lan khop cua 1 coin trong khoang thoi gian (Binance cho hoi toi da 7 ngay / lan, 1000 dong / lan)."""
    open_end = end_ms is None                  # toi "gio": khong gui endTime (dong ho may lech vai ms cung khong mat lan khop moi nhat)
    end_ms = end_ms or now_ms()
    out, seen, t = [], set(), start_ms
    while t < end_ms:
        e = min(t + WEEK_MS - 1000, end_ms)
        last = open_end and e >= end_ms
        for _ in range(10):
            rows = await c.user_trades(sym, startTime=t, limit=1000, **({} if last else {"endTime": e}))
            for r in rows:
                if r.get("id") not in seen:
                    seen.add(r.get("id"))
                    out.append(r)
            if len(rows) < 1000:
                break
            t = max(int(r.get("time") or 0) for r in rows)
        t = e + 1
    return out


async def income_symbols(c, start_ms, end_ms):
    """Cac coin co PnL da chot trong khoang thoi gian (GET /fapi/v1/income, REALIZED_PNL)."""
    syms, t = set(), start_ms
    for _ in range(8):
        rows = await c.income(incomeType="REALIZED_PNL", startTime=t, limit=1000)
        syms |= {r.get("symbol") for r in rows if r.get("symbol")}
        if len(rows) < 1000:
            break
        t = max(int(r.get("time") or 0) for r in rows) + 1
    return syms


_per_cache = {}            # (ten acc, start_ms) -> (luc lay, records)


async def fetch_closed(c, start_ms):
    """Moi lan dong lenh cua 1 acc tu start_ms toi gio."""
    key = (c.name, start_ms // 60000)
    hit = _per_cache.get(key)
    if hit and time.time() - hit[0] < 20:
        return hit[1]
    syms = await income_symbols(c, start_ms, None)
    out = []
    for sym in sorted(syms):
        trades = await trades_between(c, sym, start_ms)
        out += [x for x in closes_from_trades(c.name, sym, trades, cur_amt(c.name, sym)) if x["updatedTime"] >= start_ms]
    out.sort(key=lambda x: x["updatedTime"])
    if len(_per_cache) > 200:
        _per_cache.clear()
    _per_cache[key] = (time.time(), out)
    return out


def reason_of(order, algo=None):
    """Ly do 1 lenh dong: TP / SL / Trailing / thanh ly / bot dong / dong tay tren Binance."""
    o = order or {}
    cid = str(o.get("clientOrderId") or "")
    typ = str(algo or "")
    if not typ:
        for tag, t in ((f"{ID_PREFIX}-tp-", "TAKE_PROFIT_MARKET"), (f"{ID_PREFIX}-sl-", "STOP_MARKET"),
                       (f"{ID_PREFIX}-tr-", "TRAILING_STOP_MARKET")):
            if cid.startswith(tag):
                typ = t
    if not typ and str(o.get("origType") or "") not in ("", "MARKET", "LIMIT"):
        typ = str(o.get("origType"))
    if typ.startswith("TAKE_PROFIT"):
        return "🏁 TP"
    if typ.startswith("STOP"):
        return "💀 SL"
    if typ.startswith("TRAILING"):
        return "🧵 Trailing Stop"
    if cid.startswith("autoclose-"):
        return "☠️ Thanh lý"
    if cid.startswith("adl_autoclose"):
        return "⚠️ ADL"
    if cid.startswith(("settlement_autoclose", "delivery_autoclose")):
        return "🏛 Sàn đóng"
    if cid.startswith(f"{ID_PREFIX}-"):
        return "🤖 Tool"
    return "✋ Đóng tay"


_reason_cache = {}


async def order_reasons(c, ids, start_ms):
    """{ma lenh dong: ly do}. ids co dang 'SYMBOL:orderId' (xem closes_from_trades). Lich su lenh: toi da 7 ngay."""
    out = {i: _reason_cache[(c.name, i)] for i in ids if (c.name, i) in _reason_cache}
    for i in ids:
        if i and i not in out and (c.name, i) in own_orders:
            out[i] = "🤖 Tool"
    want = {i for i in ids if i and i not in out}
    if not want:
        return out
    now = now_ms()
    t0 = max(start_ms, now - WEEK_MS + 60000)
    for sym in sorted({i.split(":", 1)[0] for i in want}):
        try:
            orders, algos = await asyncio.gather(c.all_orders(sym, startTime=t0, endTime=now, limit=1000),
                                                 c.all_algo_orders(sym, startTime=t0, endTime=now, limit=1000),
                                                 return_exceptions=True)
            if isinstance(orders, Exception):
                raise orders
            by_algo = {} if isinstance(algos, Exception) else {
                str(a.get("actualOrderId")): algo_type(a) for a in algos if a.get("actualOrderId")}
            for o in orders:
                i = f"{sym}:{o.get('orderId')}"
                if i in want:
                    out[i] = reason_of(o, by_algo.get(str(o.get("orderId"))))
        except Exception as e:
            log(f"{c.name}: chưa lấy được lịch sử lệnh {sym} ({explain(e)})")
    for i, v in out.items():
        _reason_cache[(c.name, i)] = v
    if len(_reason_cache) > 3000:
        _reason_cache.clear()
    if len(own_orders) > 3000:
        own_orders.clear()
    return out


async def sym_events(sym):
    """Lenh mo + lenh dong cua 1 coin tren moi acc, 7 ngay gan nhat.
    -> (su kien xep theo thoi gian, luc position gan nhat bat dau = tong size cac acc tu 0 len; ms gio Binance)"""
    async def one(c):
        trades = await trades_between(c, sym, now_ms() - WEEK_MS + 60000)
        opens = []
        recs = closes_from_trades(c.name, sym, trades, cur_amt(c.name, sym), opens)
        ev = [(t, q, None, c.name) for t, q in opens]
        for x in recs:
            ev.append((x["updatedTime"], -x["closedSize"], (x["closedPnl"], x["openFee"] + x["closeFee"]), c.name))
        return ev
    res = await asyncio.gather(*(one(c) for c in clients))      # ca acc da dong het coin nay
    ev = sorted((e for sub in res for e in sub), key=lambda e: e[0])
    if not ev:
        return [], None
    big = max(abs(e[1]) for e in ev)
    tot, start = 0.0, ev[0][0]
    for t, dq, _, _ in ev:
        before, tot = tot, max(0.0, tot + dq)
        if before <= big * 1e-6 and tot > big * 1e-6:
            start = t                          # tong size cac acc tu 0 len -> bat dau position
    return ev, start


_watch_seen = set()        # (ten acc, ma lenh dong) da bao roi
_watch_boot = time.time()  # lenh dong truoc luc bot khoi dong: ban bot truoc da bao (hoac luc bot tat) -> khong bao lai


async def close_watch_loop():
    """Position giam / bien mat -> hoi Binance ly do (TP / SL / Trailing / thanh ly / dong tay) va PnL da gom phi, bao qua bot.
    Lenh do chinh bot dong da duoc bao roi -> bo qua."""
    pending, seen = [], _watch_seen
    while True:
        await asyncio.sleep(1)
        try:
            if close_events:
                pending += close_events
                close_events.clear()
            if not pending or time.time() - min(e["t"] for e in pending) < 3:
                continue                       # cho 3s de gom cac acc cung dong (TP/SL kich cung luc)
            batch, pending = pending, []
            if not (cfg["bot_token"] and cfg["bot_owner_id"]):
                continue
            accs = {}
            for e in batch:
                accs.setdefault(e["c"].name, (e["c"], set()))[1].add(e["sym"])
            start = int((max(min(e["t"] for e in batch) - 180, _watch_boot)) * 1000) + time_offset

            async def one(c, syms):
                recs = []
                for sym in sorted(syms):
                    recs += [x for x in closes_from_trades(c.name, sym, await trades_between(c, sym, start), cur_amt(c.name, sym))
                             if (c.name, x["orderId"]) not in seen]
                todo = [x["orderId"] for x in recs if (c.name, x["orderId"]) not in own_orders]
                why = await order_reasons(c, todo, start - 60000) if todo else {}
                return c, recs, why
            got = []
            for k in range(10):                # Binance can 1-2 giay (Demo co khi >10s) moi ghi nhan xong lenh + ly do
                got = await asyncio.gather(*(one(c, syms) for c, syms in accs.values()))
                have = all(recs for _, recs, _ in got)
                known = all((c.name, x["orderId"]) in own_orders or x["orderId"] in why
                            for c, recs, why in got for x in recs)
                if (have and known) or (k >= 3 and known) or k == 9:
                    break                      # cho toi 20s de nhan ra lenh do chinh tool dong -> khong bao trung
                await asyncio.sleep(2)
            rows, reasons = [], set()
            for c, recs, why in got:
                agg = {}
                for x in recs:
                    seen.add((c.name, x["orderId"]))
                    w = "🤖 Tool" if (c.name, x["orderId"]) in own_orders else why.get(x["orderId"], "?")
                    if w == "🤖 Tool":
                        continue               # bot tu dong -> da co tin bao rieng
                    a = agg.setdefault(x["symbol"], {"q": 0.0, "ev": 0.0, "xv": 0.0, "pnl": 0.0, "fee": 0.0,
                                                     "side": "Buy" if x["side"] == "Sell" else "Sell",
                                                     "lev": x.get("leverage") or "?", "why": set()})
                    a["q"] += x["closedSize"]; a["ev"] += x["cumEntryValue"]; a["xv"] += x["cumExitValue"]
                    a["pnl"] += x["closedPnl"]; a["fee"] += x["openFee"] + x["closeFee"]
                    a["why"].add(w)
                for sym, a in agg.items():
                    reasons |= a["why"]
                    rows.append({"acc": c.name, "symbol": sym, "side": a["side"], "size": f"{a['q']:g}", "usd": a["ev"],
                                 "lev": f"{float(a['lev']):g}" if a["lev"] != "?" else "?",
                                 "entry": a["ev"] / a["q"] if a["q"] else 0,
                                 "exit": a["xv"] / a["q"] if a["q"] else None, "fee": a["fee"], "pnl": a["pnl"],
                                 "pct": a["pnl"] / a["ev"] * 100 if a["ev"] else 0, "est": False, "ok": True, "err": ""})
            if len(seen) > 5000:
                seen.clear()
            if not rows:
                continue
            add_realized(rows)
            r0 = rows[0]
            why = " / ".join(sorted(reasons)) or "?"
            if "?" in reasons or why == "?":
                why = why.replace("?", "❔ Chưa rõ lý do")
            title = f"{why} — {side_vn(r0['side'])} {coin_of(r0['symbol'])} đã đóng ({len(rows)} acc)"
            log(f"{title}: PnL {sum(x['pnl'] for x in rows):+.2f} USDT")
            await _send_rich(cfg["bot_owner_id"], *close_report(rows, title=title))
        except Exception as e:
            log(f"close watch: {type(e).__name__}: {str(e)[:100]}")


orphan_known = {}          # ten acc -> {(symbol, chieu)} cua vong truoc (orphan_loop; /rename doi ten trong nay luon)


async def orphan_loop():
    """Position da dong het ma TP / SL / Trailing do BOT dat van con treo -> go (de khong dinh vao position mo sau nay).
    Chi go lenh mang ma cua bot (bbb-...), khong dong vao lenh ban tu dat tren Binance."""
    known = orphan_known
    first = True
    while True:
        await asyncio.sleep(5)
        if busy["n"]:
            continue
        for c in list(clients):
            st = status.get(c.name) or {}
            if st.get("error") or not st.get("t") or time.time() - st["t"] > 10:
                continue
            now = {(p["symbol"], p["side"]) for p in st.get("positions") or []}
            gone = {s for s, _ in known.get(c.name, set()) - now}
            try:
                if first:                      # luc khoi dong: quet 1 lan moi coin
                    rows = await c.open_algo_orders()
                elif gone:
                    rows = [o for xs in await asyncio.gather(*(c.open_algo_orders(s) for s in gone)) for o in xs]
                else:
                    rows = []
                have = {(s, "SELL" if sd == "Buy" else "BUY") for s, sd in now}
                dead = [o for o in rows if str(o.get("clientAlgoId") or "").startswith(f"{ID_PREFIX}-")
                        and algo_kind(o) and (o.get("symbol"), o.get("side")) not in have]
                if dead:
                    await algo_cancel(c, dead)
                    log(f"🧹 {c.name}: đã gỡ {len(dead)} lệnh TP / SL / Trailing còn treo của position đã đóng "
                        f"({', '.join(sorted({coin_of(o['symbol']) for o in dead}))})")
                known[c.name] = now
            except Exception as e:
                log(f"{c.name}: chưa dọn được lệnh chờ ({explain(e)})")
        if clients and all((status.get(c.name) or {}).get("t") for c in clients):
            first = False


async def fetch_candles(symbol):
    rows = await asyncio.wait_for(transport.public("/fapi/v1/klines", symbol=symbol, interval="1m", limit=CHART_BARS), 8)
    return [(int(x[0]) / 1000, float(x[1]), float(x[2]), float(x[3]), float(x[4])) for x in rows]
