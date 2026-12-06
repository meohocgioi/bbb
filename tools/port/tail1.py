# ============================================================================
# Binance USDⓈ-M Futures: sub account, hop dong, bac don bay, gia
# ============================================================================
EXTRA_EVERY = 15           # giay: hoi lai entry / phi / TP / SL / Trailing cua position (ngoai nhung luc position doi)
ORDER_PRICE_AGE = 8        # vao lenh: gia cu toi 8 giay van dung de tinh so luong (TP/SL dat theo entry that sau khi khop)
STALE_PRICE_OK = 120       # khong hoi duoc gia moi: gia cu toi 2 phut van dung duoc
INS_RELOAD = 60            # tim khong thay hop dong: tai lai danh sach toi da 1 lan / phut (coin moi niem yet)
_ins = {"t": 0.0}


def _f(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def _true(x):
    return x is True or str(x).lower() == "true"


def close_side(p):
    """Chieu cua lenh DONG position p."""
    return "SELL" if p["side"] == "Buy" else "BUY"


def algo_type(o):
    return str(o.get("orderType") or o.get("type") or "")


class Sub(Account):
    """1 sub account Binance. Moi vong /status chi goi 1 API (/fapi/v3/account: so du + position);
    entry chinh xac, phi, TP / SL / Trailing duoc hoi them khi position doi hoac moi EXTRA_EVERY giay."""

    def __init__(self, name, key, secret, tr):
        super().__init__(name, key, secret, tr)
        self.equity = None
        self.extra = {}            # (symbol, positionSide) -> {entry, fee, tp, sl, ts, act}
        self.extra_t = 0.0
        self.extra_sig = None
        self.dirty = True          # bot vua dat / go TP, SL, Trailing -> vong sau hoi lai

    def same_key(self, cr):
        return self._key == cr.api_key and self._secret == cr.api_secret

    async def load_extra(self, syms):
        risk, *algos = await asyncio.gather(self.position_risk(), *(self.open_algo_orders(s) for s in syms))
        ex = {}
        for r in risk:
            amt, entry, be = _f(r.get("positionAmt")), _f(r.get("entryPrice")), _f(r.get("breakEvenPrice"))
            ex[(r["symbol"], r.get("positionSide") or "BOTH")] = {
                "amt": amt, "entry": entry, "tp": "", "sl": "", "ts": "", "act": "",
                # gia hoa von cua Binance da gom phi -> phi da tra cho position = (hoa von - entry) x so luong
                "fee": max(0.0, (be - entry) * amt) if be > 0 and entry > 0 else 0.0}
        for rows in algos:
            for o in rows or []:
                e = ex.get((o.get("symbol"), o.get("positionSide") or "BOTH"))
                if not e or o.get("side") != ("SELL" if e["amt"] > 0 else "BUY"):
                    continue
                typ = algo_type(o)
                if typ == "TRAILING_STOP_MARKET":
                    e["ts"] = str(o.get("callbackRate") or o.get("priceRate") or "")
                    e["act"] = str(o.get("activatePrice") or o.get("activationPrice") or "")
                elif _true(o.get("closePosition")) and typ in ("TAKE_PROFIT_MARKET", "STOP_MARKET"):
                    e["tp" if typ == "TAKE_PROFIT_MARKET" else "sl"] = str(o.get("triggerPrice") or "")
        self.extra, self.extra_t = ex, time.time()

    def shape(self, p):
        """1 dong position cua /fapi/v3/account -> dict position dung chung trong bot (giong BabyBB)."""
        sym, ps = p["symbol"], p.get("positionSide") or "BOTH"
        amt, pnl, notional = _f(p.get("positionAmt")), _f(p.get("unrealizedProfit")), _f(p.get("notional"))
        e = self.extra.get((sym, ps)) or {}
        entry = e.get("entry") or ((notional - pnl) / amt if amt else 0.0)
        im = _f(p.get("initialMargin"))
        lev = int(round(abs(notional) / im)) if im > 0 else int(self.lev.get(sym) or lev_cache.get((self.name, sym)) or 1)
        value = entry * abs(amt)
        return {"symbol": sym, "side": "Buy" if amt > 0 else "Sell", "size": fmt(abs(D(p.get("positionAmt") or 0))),
                "avg": entry, "pnl": pnl, "pct": (pnl / value * 100) if value else 0.0, "lev": str(max(lev, 1)),
                "idx": {"BOTH": 0, "LONG": 1, "SHORT": 2}.get(ps, 0), "ps": ps, "fee": e.get("fee", 0.0),
                "tp": e.get("tp", ""), "sl": e.get("sl", ""), "ts": e.get("ts", ""), "act": e.get("act", "")}

    async def snapshot(self, full=False):
        """-> (so du kha dung, [position])"""
        a = await self.account()
        self.equity = _f(a.get("totalMarginBalance"), None)
        raw = [p for p in a.get("positions") or [] if _f(p.get("positionAmt"))]
        sig = tuple(sorted((p["symbol"], p.get("positionSide") or "BOTH", str(p.get("positionAmt"))) for p in raw))
        if not raw:
            self.extra, self.extra_sig, self.dirty = {}, sig, False
        elif full or self.dirty or sig != self.extra_sig or time.time() - self.extra_t > EXTRA_EVERY:
            self.dirty = False
            try:
                await self.load_extra(sorted({p["symbol"] for p in raw}))
                self.extra_sig = sig
            except Exception:
                self.dirty = True              # vong sau hoi lai; tam dung so lieu dang co
                if full:
                    raise
        return _f(a.get("availableBalance")), [self.shape(p) for p in raw]

    async def balance(self):
        return (await self.snapshot())[0]

    async def positions(self):
        return (await self.snapshot(full=True))[1]


def rebuild_clients():
    """Dung lai danh sach acc tu kho key da ma hoa. Acc khong doi key thi giu nguyen (khong mat so lieu dang nho)."""
    global clients
    old = {c.name: c for c in clients}
    new, sec = [], []
    for cr in (store.all() if store else []):
        c = old.get(cr.name)
        if c is None or not c.same_key(cr):
            c = Sub(cr.name, cr.api_key, cr.api_secret, transport)
        new.append(c)
        sec += [cr.api_key, cr.api_secret]
    _secrets[:] = sec
    clients = new
    names = {c.name for c in clients}
    for k in [k for k in status if k not in names]:
        status.pop(k, None)
    for k in [k for k in lev_cache if k[0] not in names]:
        lev_cache.pop(k, None)


async def sync_time(force=False):
    """Do lech giua dong ho may va Binance (Binance tu choi lenh neu gio gui di lech qua nhieu)."""
    global time_offset
    try:
        await transport.sync_time()
        new = int(transport.offset_ms or 0)
        if abs(new - time_offset) > 1500:
            log(f"🕒 Đồng hồ máy lệch {new / 1000:+.1f}s so với Binance — đã tự bù")
        time_offset = new
    except Exception as e:
        log(f"Không đồng bộ được giờ Binance: {type(e).__name__}")


def parse_instrument(row):
    """1 dong cua /fapi/v1/exchangeInfo -> thong tin hop dong, hoac None neu khong phai USDT perpetual dang giao dich."""
    sym = str(row.get("symbol") or "")
    if row.get("status") != "TRADING" or row.get("quoteAsset") != "USDT" or not sym.endswith("USDT") \
            or "PERPETUAL" not in str(row.get("contractType") or ""):
        return None
    f = {x.get("filterType"): x for x in row.get("filters") or []}
    lot = f.get("MARKET_LOT_SIZE") or f.get("LOT_SIZE") or {}
    base_lot = f.get("LOT_SIZE") or lot
    try:
        step = D(lot.get("stepSize") or base_lot["stepSize"])
        if step <= 0:
            step = D(base_lot["stepSize"])
        old = instruments.get(sym) or {}
        return {"step": step, "min": D(lot.get("minQty") or base_lot["minQty"]),
                "maxmkt": D(lot.get("maxQty") or base_lot["maxQty"]), "tick": D(f["PRICE_FILTER"]["tickSize"]),
                "maxlev": float(risk_tiers[sym][0][0]) if risk_tiers.get(sym) else old.get("maxlev", float(DEFAULT_MAXLEV)),
                "minval": float((f.get("MIN_NOTIONAL") or {}).get("notional") or 5),
                "base": row.get("baseAsset") or sym[:-4]}
    except (KeyError, ArithmeticError, ValueError):
        return None


not_trading = {}       # USDT perp co tren san nhung khong cho giao dich: symbol -> status (vd PENDING_TRADING, SETTLING)


def not_trading_of(coin):
    """Coin go vao khop 1 hop dong dang KHONG giao dich duoc -> (symbol, status), khong thi None."""
    return next(((s, not_trading[s]) for s in coin_cands(coin) if s in not_trading and s not in instruments), None)


async def load_instruments(symbol=None):
    """Tai danh sach hop dong USDT perpetual (Binance tra ca danh sach trong 1 lan goi). -> so hop dong"""
    data = await transport.public("/fapi/v1/exchangeInfo")
    found, idle = {}, {}
    for row in data.get("symbols") or []:
        ins = parse_instrument(row)
        if ins:
            found[row["symbol"]] = ins
        elif row.get("quoteAsset") == "USDT" and "PERPETUAL" in str(row.get("contractType") or ""):
            idle[str(row.get("symbol"))] = str(row.get("status") or "?")
    if found:
        instruments.clear()
        instruments.update(found)
        signals.SYMBOLS.clear()
        signals.SYMBOLS.update(found)
        not_trading.clear()
        not_trading.update(idle)
        _ins["t"] = time.time()
    return len(found)


def _store_tiers(rows):
    """leverageBracket -> risk_tiers[symbol] = [(don bay toi da, gia tri position toi da)], bac don bay cao nhat dung dau."""
    n = 0
    for row in rows or []:
        try:
            t = sorted(((int(b["initialLeverage"]), float(b["notionalCap"])) for b in row.get("brackets") or []),
                       key=lambda x: -x[0])
        except (KeyError, TypeError, ValueError):
            continue
        if t:
            risk_tiers[row["symbol"]] = t
            if row["symbol"] in instruments:
                instruments[row["symbol"]]["maxlev"] = float(t[0][0])
            n += 1
    return n


async def load_tiers(symbol=None, c=None):
    """Bang bac don bay cua Binance (can API key): 1 coin, hoac moi coin trong 1 lan goi."""
    c = c or (clients[0] if clients else None)
    if c is None:
        return 0
    if symbol:
        return _store_tiers([{"symbol": symbol, "brackets": await c.brackets(symbol)}])
    return _store_tiers(await c.all_brackets())


async def tiers_for(c, symbol):
    if not risk_tiers.get(symbol):
        await load_tiers(symbol, c)
    return risk_tiers.get(symbol) or []


sym_cfg = {}            # (ten acc, symbol) -> {"margin": "CROSSED" | "ISOLATED", "lev": don bay dang dat tren Binance}
symcfg_ok = {}          # ten acc -> luc doc xong cau hinh coin gan nhat


async def load_symcfg(c):
    """Che do ky quy (Cross / Isolated) + don bay dang dat cua MOI coin tren 1 acc (GET /fapi/v1/symbolConfig, 1 lan goi).
    Binance dat 2 thu nay rieng cho tung coin (Bybit dat ky quy theo ca tai khoan)."""
    rows = await c.symbol_config()
    changed = False
    for it in rows or []:
        sym = it.get("symbol")
        if not sym:
            continue
        lev = int(_f(it.get("leverage"))) or None
        sym_cfg[(c.name, sym)] = {"margin": str(it.get("marginType") or "").upper(), "lev": lev}
        if lev and (c.name, sym) in lev_cache and lev_cache[(c.name, sym)] != float(lev):
            lev_cache[(c.name, sym)] = float(lev)          # doi don bay tren web / app Binance -> nho theo san
            cfg.setdefault("lev_known", {})[f"{c.name}|{sym}"] = float(lev)
            changed = True
        if lev and c.lev.get(sym) not in (None, lev):
            c.lev[sym] = lev
    symcfg_ok[c.name] = time.time()
    if changed:
        save_cfg()


async def symcfg_loop():
    """Doc lai che do ky quy + don bay cua tung coin 10 phut / lan (acc moi / loi thi thu lai sau 30 giay)."""
    while True:
        for c in list(clients):
            try:
                await load_symcfg(c)
            except Exception as e:
                log(f"{c.name}: chưa đọc được chế độ ký quỹ / đòn bẩy từng coin: {explain(e)[:80]}")
        done = clients and all(c.name in symcfg_ok for c in clients)
        await asyncio.sleep(600 if done else 30)


async def margin_mode_note():
    """/lev max: Cross Margin thi don bay max khong lam gia thanh ly gan hon; Isolated thi co -> canh bao.
    Binance dat ky quy theo TUNG COIN: liet ke coin nao dang Isolated o acc nao."""
    async def one(c):
        try:
            await asyncio.wait_for(load_symcfg(c), 6)
            return True
        except Exception:
            return c.name in symcfg_ok
    res = await asyncio.gather(*(one(c) for c in clients))
    unk = [c.name for c, ok in zip(clients, res) if not ok]
    iso = {}
    for (n, sym), v in sym_cfg.items():
        if n in {c.name for c in clients} and v.get("margin", "").startswith("ISO"):
            iso.setdefault(n, []).append(coin_of(sym))
    if iso:
        lst = "; ".join(f"{n}: {', '.join(sorted(v)[:6])}{' …' if len(v) > 6 else ''}" for n, v in iso.items())
        return (f"⚠️ Đang để Isolated Margin ({lst}): đòn bẩy max làm giá thanh lý GẦN hơn nhiều. "
                "Nên chuyển các coin này sang Cross Margin trên Binance, hoặc dùng /lev auto.")
    if unk:
        return f"Chưa kiểm tra được chế độ ký quỹ của {', '.join(unk)} — xem trên Binance: phải là Cross Margin thì đòn bẩy max mới không làm giá thanh lý gần hơn."
    return ("✅ Cả " + str(len(clients)) + " acc đang để Cross Margin ở mọi coin: đòn bẩy max không làm giá thanh lý gần hơn "
            "(thanh lý tính theo size và số dư cả tài khoản), chỉ giúp lệnh đi thẳng 1 lượt, không phải đổi đòn bẩy.")


async def risk_loop():
    """Lay san bang bac don bay cua moi coin (lam moi 6 gio / lan) de luc vao lenh tinh duoc ngay don bay + size hop le."""
    while True:
        ok, err = False, "Binance không trả dữ liệu"
        for c in list(clients):                # acc dau loi key thi thu acc ke
            try:
                if await load_tiers(c=c):
                    ok = True
                    break
            except Exception as e:
                err = explain(e)
        if ok:
            await asyncio.sleep(6 * 3600)
            continue
        if clients:
            log(f"Chưa lấy được bảng bậc đòn bẩy của Binance ({err[:80]}) — thử lại sau 5 phút")
        await asyncio.sleep(300 if clients else 5)


async def resolve_symbol(coin):
    """#eth -> ETHUSDT. DUNG TEN truoc, roi cac kieu Binance them so cho coin gia nho (1000PEPEUSDT). Khong thay -> None."""
    cands = coin_cands(coin)
    resolve_err["msg"] = ""
    for s in cands:
        if s in instruments:
            return s
    if time.time() - _ins["t"] > INS_RELOAD:   # coin moi niem yet / danh sach chua tai duoc -> tai lai
        try:
            await asyncio.wait_for(load_instruments(), 6)
        except Exception as e:
            resolve_err["msg"] = explain(e)
    for s in cands:
        if s in instruments:
            return s
    return None


async def price_loop():
    """Lay gia tat ca hop dong moi giay de luc vao lenh khong phai hoi gia nua."""
    while True:
        try:
            if clients:
                rows = await transport.public("/fapi/v2/ticker/price")
                m = {}
                for t in rows:
                    try:
                        m[t["symbol"]] = float(t["price"])
                    except (KeyError, TypeError, ValueError):
                        pass
                if m:
                    prices["map"], prices["t"] = m, time.time()
        except Exception:
            pass
        await asyncio.sleep(1)


async def get_price(symbol):
    """Gia de tinh so luong coin tu size USDT. -> (gia, None) hoac (None, loi)"""
    m = prices["map"]
    if time.time() - prices["t"] <= ORDER_PRICE_AGE and symbol in m:
        return m[symbol], None
    err = ""
    for _ in range(2):
        try:
            r = await asyncio.wait_for(transport.public("/fapi/v2/ticker/price", symbol=symbol), 2.5)
            px = float(r["price"])
            if px > 0:
                return px, None
            err = "giá = 0"
        except Exception as e:
            err = explain(e)
    if m.get(symbol, 0) > 0 and time.time() - prices["t"] <= STALE_PRICE_OK:
        log(f"Không hỏi được giá {symbol} ({err[:60]}) — dùng giá {time.time() - prices['t']:.0f} giây trước để vào lệnh")
        return m[symbol], None
    return None, err


async def set_lev(c, symbol, lev):
    """Dat don bay; tra ve None neu ok, nguoc lai tra ve thong bao loi. Loi mang -> thu lai 1 lan."""
    err = ""
    for _ in range(2):
        try:
            await c.set_leverage(symbol, int(lev))
            lev_know(c.name, symbol, lev)
            return None
        except BinanceError as e:
            if e.code == -4046:                # khong can doi
                lev_know(c.name, symbol, lev)
                return None
            return explain(e)
        except NET_ERR as e:
            err = explain(e)
            await asyncio.sleep(0.2)
    return err or "không đặt được đòn bẩy"


# ============================================================================
# TP / SL / Trailing Stop: lenh dieu kien cua Binance (POST /fapi/v1/algoOrder)
# TP = TAKE_PROFIT_MARKET, SL = STOP_MARKET, ca hai voi closePosition=true (dong toan bo position khi gia cham).
# ============================================================================
def algo_kind(o):
    """Lenh dieu kien nay la gi doi voi position: 'tp' / 'sl' / 'trail' / None (lenh khac, bot khong dung toi)."""
    typ = algo_type(o)
    if typ == "TRAILING_STOP_MARKET":
        return "trail"
    if _true(o.get("closePosition")):
        return {"TAKE_PROFIT_MARKET": "tp", "STOP_MARKET": "sl"}.get(typ)
    return None


async def algo_of(c, p):
    """Cac lenh dieu kien dang cho cua position p -> {'tp': [...], 'sl': [...], 'trail': [...]}"""
    out = {"tp": [], "sl": [], "trail": []}
    for o in await c.open_algo_orders(p["symbol"]):
        k = algo_kind(o)
        if k and (o.get("positionSide") or "BOTH") == p.get("ps", "BOTH") and o.get("side") == close_side(p):
            out[k].append(o)
    return out


async def algo_cancel(c, orders):
    for o in orders:
        try:
            await c.cancel_algo(o["algoId"])
        except BinanceError as e:
            if e.code not in (-2011, -2013):   # lenh da khop / da huy tu truoc
                raise


async def price_now(symbol):
    if time.time() - prices["t"] <= PRICE_MAX_AGE and symbol in prices["map"]:
        return float(prices["map"][symbol])
    return (await get_price(symbol))[0]


async def set_tpsl_one(c, p, tp=None, sl=None):
    """Dat TP / SL (gia) cho 1 position cua 1 acc. tp/sl = None: giu nguyen; 0: go bo. -> (ok, loi)
    Muc da bi gia vuot qua thi tu choi TRUOC khi go lenh cu, de khong bao gio lam mat SL dang co."""
    sym = p["symbol"]
    try:
        ins = instruments.get(sym)
        if not ins:
            await load_instruments()
            ins = instruments.get(sym)
        if not ins:
            return False, "không lấy được thông tin hợp đồng"
        up = p["side"] == "Buy"
        want = {}
        for k, v in (("tp", tp), ("sl", sl)):
            if v is not None:
                want[k] = round_tick(D(str(v)), ins["tick"]) if v else None
        px = await price_now(sym) if any(want.values()) else None
        for k, v in want.items():
            if v is None or not px:
                continue
            above = (k == "tp") == up          # TP Long / SL Short nam TREN gia hien tai
            if (float(v) <= px) if above else (float(v) >= px):
                return False, (f"{k.upper()} {num(v)} phải {'cao' if above else 'thấp'} hơn giá hiện tại {num(px)} "
                               "(đặt vậy Binance sẽ khớp ngay)")
        old = await algo_of(c, p)
        errs = []
        for k, v in want.items():
            await algo_cancel(c, old[k])
            if v is None:
                p[k] = ""
                continue
            try:
                await c.algo_close_order(sym, close_side(p), p.get("ps", "BOTH"), ALGO_TYPE[k], fmt(v),
                                         new_id(k), WORKING_TYPE)
                p[k] = fmt(v)
            except Exception as e:
                msg = "giá đã chạy qua mức này, Binance sẽ khớp ngay" if getattr(e, "code", None) == -2021 else explain(e)
                errs.append(f"{k.upper()} {num(v)}: {msg}")
                for o in old[k][:1]:           # dat moi khong duoc -> dat lai muc cu, khong de position mat TP / SL
                    try:
                        await c.algo_close_order(sym, close_side(p), p.get("ps", "BOTH"), ALGO_TYPE[k],
                                                 str(o.get("triggerPrice")), new_id(k), WORKING_TYPE)
                        errs[-1] += f" — giữ {k.upper()} cũ {num(o.get('triggerPrice'))}"
                    except Exception:
                        errs[-1] += f" — ⚠️ {k.upper()} cũ đã bị gỡ, hãy đặt lại"
        c.dirty = True
        return (not errs), "; ".join(errs)
    except Exception as e:
        c.dirty = True
        return False, explain(e)


ALGO_TYPE = {"tp": "TAKE_PROFIT_MARKET", "sl": "STOP_MARKET"}


def trail_rate_ok(rate):
    return TRAIL_NATIVE_MIN <= rate <= TRAIL_NATIVE_MAX and abs(rate * 10 - round(rate * 10)) < 1e-9


async def trail_native(c, p, rate, act, px):
    """Dat Trailing Stop tren san Binance cho TOAN BO position 1 acc. rate = 0 -> go. -> (ok, loi, khoang cach gia)"""
    sym = p["symbol"]
    try:
        ins = instruments.get(sym)
        if not ins:
            await load_instruments()
            ins = instruments.get(sym)
        if not ins:
            return False, "không lấy được thông tin hợp đồng", D(0)
        old = (await algo_of(c, p))["trail"]
        if not rate:
            await algo_cancel(c, old)
            c.dirty = True
            p["ts"] = p["act"] = ""
            return True, "", D(0)
        if not trail_rate_ok(rate):
            return False, (f"Binance chỉ nhận Callback từ {TRAIL_NATIVE_MIN:g}% đến {TRAIL_NATIVE_MAX:g}%, "
                           "bước 0.1%"), D(0)
        dist = max(round_tick(D(str((act or px) * rate / 100)), ins["tick"]), ins["tick"])
        await algo_cancel(c, old)              # Trailing moi thay Trailing cu
        await c.algo_trailing(sym, close_side(p), p.get("ps", "BOTH"), p["size"], f"{rate:g}",
                              fmt(round_tick(D(str(act)), ins["tick"])) if act else None, new_id("tr"), WORKING_TYPE)
        c.dirty = True
        p["ts"] = f"{rate:g}"
        return True, "", dist
    except Exception as e:
        c.dirty = True
        return False, explain(e), D(0)


async def _set_tpsl_all(kind, pct, only=None):
    """Dat lai TP (kind='tp') hoac SL (kind='sl') = entry ± pct% cho moi position tren moi acc; pct = 0 -> go bo.
    -> ban tom tat"""
    busy["n"] += 1
    try:
        async def one(c):
            out = []
            try:
                for p in (cached_positions(c) or await c.positions()):     # so lieu dang nho con moi -> khong hoi lai
                    sym = p["symbol"]
                    if only and sym != only:
                        continue
                    if not p["avg"]:
                        out.append(f"❌ {c.name}: {coin_of(sym)} — không lấy được giá entry")
                        continue
                    d = 1 if p["side"] == "Buy" else -1          # Long: TP tren, SL duoi. Short: nguoc lai
                    if kind == "sl":
                        d = -d
                    lv = p["avg"] * (1 + d * pct / 100) if pct else 0
                    ok, err = await set_tpsl_one(c, p, **{kind: lv})
                    if ok:
                        what = f"{kind.upper()} {num(lv)}" if pct else f"đã gỡ {kind.upper()}"
                        out.append(f"✅ {c.name}: {side_vn(p['side'])} {coin_of(sym)} — {what}")
                    else:
                        out.append(f"❌ {c.name}: {coin_of(sym)} — {err}")
            except Exception as e:
                out.append(f"❌ {c.name}: {explain(e)}")
            return out
        res = [x for xs in await asyncio.gather(*(one(c) for c in clients)) for x in xs]
    finally:
        busy["n"] -= 1
    head = f"🎯 {kind.upper()} = {pct}% từ entry" if pct else f"🧹 Remove {kind.upper()}"
    if not res:
        res = ["Không có position nào đang mở."]
    elif pct and any(x.startswith("❌") for x in res):
        res.append("💡 Binance không nhận mức mà giá hiện tại đã vượt qua (vd TP Long phải cao hơn giá hiện tại, "
                   "SL Long phải thấp hơn giá hiện tại).")
    for line in [head] + res:
        log(line)
    return head + "\n" + "\n".join(res)
