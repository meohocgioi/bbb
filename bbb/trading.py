"""Vào lệnh / đóng lệnh trên nhiều sub account Binance USDⓈ-M Futures cùng lúc."""
from __future__ import annotations

import asyncio
import logging
import math
import os
import time
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from . import signals
from .binance import NET_ERR, Account, BinanceError, Transport

log = logging.getLogger("bbb.trading")

SAFETY = 0.95           # lệnh có size: chỉ dùng 95% số dư để tính đòn bẩy
ALLIN_SAFETY = 0.97     # /buyall, /sellall: chừa 3% vốn
FEE_RESERVE = 0.0012    # phí mở + dự phòng phí đóng
RISK_ROOM = 0.98        # chỉ dùng 98% mức trần của bậc đòn bẩy
SHRINK_TRIES = 4        # thiếu ký quỹ: giảm size 10% mỗi lượt, tối đa 4 lượt
WORKING_TYPE = "CONTRACT_PRICE"   # TP / SL kích hoạt theo giá khớp gần nhất (như bản Bybit)
ID_PREFIX = "bbb"

# Mã lỗi Binance
E_MARGIN = (-2019, -2027, -2028)   # thiếu ký quỹ / vượt giới hạn ở đòn bẩy hiện tại
E_POSITION_SIDE = -4061            # positionSide không khớp chế độ hedge / one-way
E_NO_ORDER = -2013                 # lệnh không tồn tại
E_NO_NEED_CHANGE = -4046


def D(x) -> Decimal:
    return Decimal(str(x))


def fmt(d: Decimal) -> str:
    s = format(d, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def floor_step(x, step: Decimal) -> Decimal:
    return (D(x) // step) * step


def round_tick(x, tick: Decimal) -> Decimal:
    return (D(x) / tick).quantize(Decimal(1), rounding=ROUND_HALF_UP) * tick


def num(x) -> str:
    """Tối đa 2 số sau dấu chấm; giá dưới 1 giữ 4 chữ số có nghĩa."""
    x = float(x)
    if x != 0 and abs(x) < 1:
        return f"{x:.4g}"
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def dot(x) -> str:
    return "🟢" if x >= 0 else "🔴"


def side_vn(side: str) -> str:
    return "Long" if side == "BUY" else "Short"


def new_id(tag: str = "o") -> str:
    return f"{ID_PREFIX}-{tag}-{os.urandom(8).hex()}"


# ---------------------------------------------------------------- hợp đồng
@dataclass(frozen=True)
class Symbol:
    symbol: str
    base: str
    tick: Decimal
    step: Decimal       # bước khối lượng cho lệnh market
    min_qty: Decimal
    max_qty: Decimal    # khối lượng tối đa của 1 lệnh market
    min_notional: Decimal


def parse_symbol(row: dict) -> Symbol | None:
    if row.get("status") != "TRADING" or row.get("contractType") != "PERPETUAL" or row.get("quoteAsset") != "USDT":
        return None
    f = {x.get("filterType"): x for x in row.get("filters") or []}
    lot = f.get("MARKET_LOT_SIZE") or f.get("LOT_SIZE") or {}
    base_lot = f.get("LOT_SIZE") or lot
    try:
        step = D(lot.get("stepSize") or base_lot["stepSize"])
        if step <= 0:
            step = D(base_lot["stepSize"])
        return Symbol(
            symbol=row["symbol"],
            base=row.get("baseAsset") or row["symbol"][:-4],
            tick=D(f["PRICE_FILTER"]["tickSize"]),
            step=step,
            min_qty=D(lot.get("minQty") or base_lot["minQty"]),
            max_qty=D(lot.get("maxQty") or base_lot["maxQty"]),
            min_notional=D((f.get("MIN_NOTIONAL") or {}).get("notional") or 5),
        )
    except (KeyError, ArithmeticError):
        return None


class Market:
    """Dữ liệu chung: danh sách hợp đồng, giá, bậc đòn bẩy."""

    def __init__(self, transport: Transport):
        self.t = transport
        self.symbols: dict[str, Symbol] = {}
        self._loaded = 0.0
        self._brackets: dict[str, tuple[float, list]] = {}

    async def load(self) -> int:
        data = await self.t.public("/fapi/v1/exchangeInfo")
        found = {}
        for row in data.get("symbols") or []:
            s = parse_symbol(row)
            if s:
                found[s.symbol] = s
        if found:
            self.symbols, self._loaded = found, time.time()
            signals.SYMBOLS.clear()
            signals.SYMBOLS.update(found)
        return len(found)

    async def resolve(self, coin: str) -> Symbol | None:
        """#eth -> ETHUSDT. ĐÚNG TÊN trước, rồi các kiểu Binance thêm số cho coin giá nhỏ (vd 1000PEPEUSDT)."""
        names = signals.coin_cands(coin)
        if not any(n in self.symbols for n in names) and time.time() - self._loaded > 60:
            await self.load()     # coin mới niêm yết: tải lại danh sách (tối đa 1 lần / phút)
        for n in names:
            if n in self.symbols:
                return self.symbols[n]
        return None

    async def price(self, symbol: str) -> float:
        data = await self.t.public("/fapi/v2/ticker/price", symbol=symbol)
        return float(data["price"])

    async def brackets(self, acc: Account, symbol: str) -> list[tuple[int, float]]:
        """[(đòn bẩy tối đa, giá trị position tối đa)] — bậc 1 (đòn bẩy cao nhất) đứng đầu."""
        hit = self._brackets.get(symbol)
        if hit and time.time() - hit[0] < 3600:
            return hit[1]
        rows = await acc.brackets(symbol)
        out = sorted(
            ((int(b["initialLeverage"]), float(b["notionalCap"])) for b in rows),
            key=lambda x: -x[0],
        )
        if out:
            self._brackets[symbol] = (time.time(), out)
        return out


# ---------------------------------------------------------------- tính size
def cap_at(brackets, lev) -> float:
    """Giá trị position tối đa Binance cho phép ở đòn bẩy lev."""
    caps = [cap for L, cap in brackets if L >= lev]
    return max(caps) * RISK_ROOM if caps else 0.0


def max_lev_for(brackets, total) -> int:
    """Đòn bẩy cao nhất mà Binance cho mở position giá trị total."""
    ok = [L for L, cap in brackets if cap * RISK_ROOM >= total]
    return max(ok) if ok else 0


def plan_size(brackets, avail, want=None, mode=None, existing=0.0, ex_margin=0.0):
    """Chọn (đòn bẩy, size USDT sẽ mở thêm).

    brackets : [(đòn bẩy, giá trị tối đa)] của coin
    avail    : số dư khả dụng
    want     : size USDT muốn mở; None = toàn bộ vốn ở đòn bẩy max (/buyall)
    mode     : None = auto (đòn bẩy thấp nhất đủ mở size) | ("lev", n) | ("max",)
    existing / ex_margin : giá trị + ký quỹ của position cùng chiều đang có
    """
    if not brackets:
        return 0, 0.0
    room = avail + ex_margin          # ký quỹ dùng được cho cả position
    if room <= 0:
        return 0, 0.0

    if want is None:                  # all-in: bậc nào mở được nhiều nhất, ưu tiên đòn bẩy cao
        best = (0, 0.0)
        for L, _ in brackets:
            total = min(room * ALLIN_SAFETY / (1 / L + FEE_RESERVE), cap_at(brackets, L))
            if total - existing > best[1] + 0.01:
                best = (L, total - existing)
        return best

    total = existing + want
    usable = room * SAFETY
    lev = max(1, math.ceil(total / usable))
    top = max_lev_for(brackets, total)
    if lev <= top:
        if mode and mode[0] == "max":
            lev = top
        elif mode:
            lev = max(lev, min(int(mode[1]), top))
        return lev, float(want)

    # Không mở đủ size: chọn bậc mở được nhiều nhất (ưu tiên đòn bẩy thấp)
    best = (0, 0.0)
    for L, _ in sorted(brackets):
        can = min(usable * L, cap_at(brackets, L)) - existing
        if can > best[1] + 0.01:
            best = (L, can)
    return best[0], min(float(want), best[1])


def split_qty(total: Decimal, cap: Decimal, step: Decimal) -> list[Decimal]:
    """Khối lượng lớn hơn mức tối đa của 1 lệnh market -> chia thành nhiều lệnh bằng nhau."""
    if cap <= 0 or total <= cap:
        return [total]
    n = int((total / cap).to_integral_value(rounding="ROUND_CEILING"))
    each = floor_step(total / n, step)
    parts = [each] * n
    rest = floor_step(total - each * n, step)
    if rest > 0:
        parts[-1] += rest
    return [p for p in parts if p > 0]


def tpsl_prices(entry, side, tp, sl, tick: Decimal):
    """Giá TP / SL tính từ entry (tp, sl là %). 0 hoặc None = không đặt."""
    e, sign = D(entry), (1 if side == "BUY" else -1)
    tp_px = round_tick(e * (1 + sign * D(tp) / 100), tick) if tp else None
    sl_px = round_tick(e * (1 - sign * D(sl) / 100), tick) if sl else None
    if sl_px is not None and sl_px <= 0:
        sl_px = None
    return tp_px, sl_px


def round_hint(sym: Symbol, price, notional) -> str | None:
    """Sàn chỉ nhận số lượng theo bội số của 'bước' (BTC: 0.001 BTC). Size USDT đặt vào bị làm tròn XUỐNG theo bước đó;
    mất trên 3% thì giải thích rõ và gợi ý size để được thêm 1 bước."""
    px = D(price)
    q = floor_step(D(notional) / px, sym.step)
    got = float(q * px)
    if q <= 0 or got >= float(notional) * 0.97:
        return None
    more = math.ceil(float((q + sym.step) * px) * 1.005)       # +0.5% dự phòng giá nhích
    return (f"💡 {sym.base} chỉ đặt được theo bội số {fmt(sym.step)} {sym.base} (≈ {float(sym.step * px):,.2f} USDT) nên "
            f"{notional:g} USDT được làm tròn xuống {fmt(q)} {sym.base} ≈ {got:,.2f} USDT. "
            f"Muốn {fmt(q + sym.step)} {sym.base} thì đặt khoảng {more:g} USDT.")


# ---------------------------------------------------------------- gửi lệnh
class Unsure(Exception):
    """Mất mạng đúng lúc gửi lệnh và không hỏi lại được: KHÔNG biết lệnh đã vào hay chưa."""


async def send_market(acc: Account, symbol: str, side: str, qty: Decimal, pside: str, reduce_only=False) -> dict:
    """Gửi 1 lệnh market. Mất mạng thì hỏi lại theo mã lệnh trước khi gửi lại, để không vào trùng."""
    cid = new_id()
    for attempt in (1, 2):
        try:
            return await acc.market_order(symbol, side, fmt(qty), pside, reduce_only, cid)
        except NET_ERR:
            log.warning("%s: mất mạng khi gửi lệnh %s, hỏi lại Binance", acc.name, symbol)
            found = None
            for wait in (0.5, 1.5):
                await asyncio.sleep(wait)
                try:
                    found = await acc.query_order(symbol, cid)
                    break
                except BinanceError as exc:
                    if exc.code != E_NO_ORDER:
                        raise Unsure() from exc
                except NET_ERR as exc:
                    raise Unsure() from exc
            if found is not None:
                return found
            if attempt == 2:
                raise Unsure()
            # Binance xác nhận 2 lần là không có lệnh này -> gửi lại 1 lần với mã mới
            cid = new_id()
    raise Unsure()


async def wait_filled(acc: Account, symbol: str, order: dict) -> dict:
    """Lệnh market thường khớp ngay; nếu Binance mới chỉ báo đã nhận thì hỏi lại vài lần."""
    for wait in (0.2, 0.5, 1.0):
        if order.get("status") in ("FILLED", "CANCELED", "EXPIRED", "REJECTED", "EXPIRED_IN_MATCH"):
            break
        await asyncio.sleep(wait)
        try:
            order = await acc.query_order(symbol, order["clientOrderId"])
        except (BinanceError, *NET_ERR):
            break
    return order


async def set_tpsl(acc: Account, sym: Symbol, pside: str, side: str, entry, tp, sl) -> tuple[str, list[str]]:
    """Đặt lại TP / SL (đóng toàn bộ position) theo giá entry thực tế. Trả về (mô tả, cảnh báo)."""
    tp_px, sl_px = tpsl_prices(entry, side, tp, sl, sym.tick)
    close_side = "SELL" if side == "BUY" else "BUY"
    wanted = [("TAKE_PROFIT_MARKET", "tp", tp_px), ("STOP_MARKET", "sl", sl_px)]
    kinds = {k for k, _, px in wanted if px is not None}
    warns: list[str] = []
    if not kinds:
        return "", warns
    try:   # gỡ TP / SL đóng-toàn-bộ cũ cùng chiều (Binance chỉ cho 1 lệnh mỗi loại)
        for o in await acc.open_algo_orders(sym.symbol):
            if (o.get("orderType") in kinds and o.get("side") == close_side
                    and (o.get("positionSide") or "BOTH") == pside
                    and str(o.get("closePosition")).lower() == "true"):
                await acc.cancel_algo(o["algoId"])
    except (BinanceError, *NET_ERR) as exc:
        log.warning("%s: không gỡ được TP/SL cũ: %s", acc.name, type(exc).__name__)

    async def place(kind, tag, px):
        try:
            await acc.algo_close_order(sym.symbol, close_side, pside, kind, fmt(px), new_id(tag), WORKING_TYPE)
            return None
        except BinanceError as exc:
            if exc.code == -2021:
                return f"{tag.upper()} {fmt(px)} sẽ khớp ngay (giá đã chạy qua) nên chưa đặt"
            return f"{tag.upper()} chưa đặt được ({exc.code}: {exc.msg[:60]})"
        except NET_ERR:
            return f"{tag.upper()} chưa đặt được (mạng lỗi)"

    todo = [(k, t, px) for k, t, px in wanted if px is not None]
    errs = await asyncio.gather(*(place(*x) for x in todo))
    parts = []
    for (_, tag, px), err in zip(todo, errs):
        if err:
            warns.append(err)
        else:
            parts.append(f"{tag.upper()} {num(px)}")
    return " | ".join(parts), warns


def explain(exc: Exception) -> str:
    if isinstance(exc, Unsure):
        return "mất mạng đúng lúc gửi lệnh, CHƯA chắc lệnh đã vào hay chưa — xem /status trước khi gửi lại"
    if isinstance(exc, BinanceError):
        hints = {
            -2015: "API key sai, thiếu quyền Futures, hoặc IP máy chạy bot chưa nằm trong IP whitelist",
            -2014: "API key sai định dạng",
            -1022: "Secret key không khớp",
            -4164: "size nhỏ hơn mức tối thiểu của Binance",
            -2019: "không đủ ký quỹ",
            -4411: "acc chưa ký thoả thuận TradFi-Perps trên Binance",
        }
        hint = hints.get(exc.code)
        return f"{hint} ({exc.code})" if hint else f"Binance {exc.code}: {exc.msg[:100]}"
    if isinstance(exc, NET_ERR):
        return f"mạng tới Binance lỗi ({type(exc).__name__})"
    return f"{type(exc).__name__}: {str(exc)[:100]}"


async def open_one(acc: Account, market: Market, sym: Symbol, notional, tp, sl, price: float,
                   side: str = "BUY", mode=None) -> str:
    """Mở 1 lệnh trên 1 acc. notional = None: toàn bộ vốn ở đòn bẩy max. Trả về 1 dòng kết quả."""
    try:
        info, hedge, brackets = await asyncio.gather(
            acc.account(), acc.hedge_mode(), market.brackets(acc, sym.symbol))
        avail = float(info.get("availableBalance") or 0)
        pside = ("LONG" if side == "BUY" else "SHORT") if hedge else "BOTH"

        same, opposite = None, None
        for p in info.get("positions") or []:
            amt = float(p.get("positionAmt") or 0)
            if p.get("symbol") != sym.symbol or amt == 0:
                continue
            ps = p.get("positionSide") or "BOTH"
            long_ = ps == "LONG" or (ps == "BOTH" and amt > 0)
            if hedge and ps != pside:
                continue
            if long_ == (side == "BUY"):
                same = p
            else:
                opposite = p

        notes: list[str] = []
        lev = None
        if opposite is not None:       # one-way + lệnh ngược chiều = giảm / đảo position: giữ nguyên đòn bẩy
            real = float(notional) if notional is not None else 0.0
            if notional is None:
                return f"❌ {acc.name}: đang có position ngược chiều {sym.symbol}, hãy /close trước"
        else:
            ex_val = abs(float(same.get("notional") or 0)) if same else 0.0
            ex_margin = float(same.get("initialMargin") or 0) if same else 0.0
            if avail <= 0 and not ex_val:
                return f"❌ {acc.name}: số dư = 0"
            lev, real = plan_size(brackets, avail, notional, mode, ex_val, ex_margin)
            if same and ex_margin > 0:     # không hạ đòn bẩy của position đang có
                lev = max(lev, min(round(ex_val / ex_margin), brackets[0][0] if brackets else lev))
            if lev < 1 or real <= 0:
                return f"❌ {acc.name}: số dư {avail:.2f} USDT không đủ để mở thêm {sym.symbol}"
            if notional is None:
                notes.append(f"toàn bộ vốn {avail:.2f} USDT")
            elif real < notional - 0.01:
                notes.append(f"giảm size còn {real:.0f} USDT — tối đa với số dư ở x{lev}")

        planned = real
        min_usdt = float(max(sym.min_notional, sym.min_qty * D(price))) * 1.03
        filled_qty, filled_val, order_err = Decimal(0), Decimal(0), None
        flipped = False
        for shrink in range(SHRINK_TRIES + 1):
            qty = floor_step(D(real) / D(price), sym.step)
            if qty < sym.min_qty or float(qty) * price < float(sym.min_notional):
                if order_err is None:
                    return f"❌ {acc.name}: size quá nhỏ (tối thiểu ~{math.ceil(min_usdt)} USDT cho {sym.symbol})"
                break
            if lev is not None and acc.lev.get(sym.symbol) != lev:
                try:
                    await acc.set_leverage(sym.symbol, lev)
                except BinanceError as exc:
                    if exc.code != E_NO_NEED_CHANGE:
                        return f"❌ {acc.name}: không đổi được đòn bẩy sang x{lev} — {explain(exc)}"
                    acc.lev[sym.symbol] = lev
            order_err = None
            for part in split_qty(qty, sym.max_qty, sym.step):
                try:
                    o = await wait_filled(acc, sym.symbol, await send_market(acc, sym.symbol, side, part, pside))
                except BinanceError as exc:
                    order_err = exc
                    break
                q = D(o.get("executedQty") or 0)
                filled_qty += q
                filled_val += q * D(o.get("avgPrice") or 0)
            if order_err is None or filled_qty > 0:
                break
            if order_err.code == E_POSITION_SIDE and not flipped:
                flipped = True           # acc vừa đổi hedge <-> one-way: hỏi lại rồi gửi lại 1 lần
                hedge = await acc.hedge_mode(refresh=True)
                pside = ("LONG" if side == "BUY" else "SHORT") if hedge else "BOTH"
                continue
            if order_err.code in E_MARGIN and shrink < SHRINK_TRIES:
                real *= 0.9
                continue
            break

        if filled_qty <= 0:
            return f"❌ {acc.name}: {explain(order_err) if order_err else 'lệnh không khớp'}"
        if order_err is not None:
            notes.append(f"chỉ khớp một phần — {explain(order_err)}")
        value = float(filled_val)
        if real < planned - 0.01:
            notes.append(f"thiếu ký quỹ nên giảm size còn {real:.0f} USDT")

        # TP / SL theo giá entry thực tế của cả position
        entry, has_pos = float(filled_val / filled_qty), True
        try:
            has_pos = False
            for p in await acc.positions(sym.symbol):
                amt = float(p["positionAmt"])
                ps = p.get("positionSide") or "BOTH"
                if ps == pside and ((amt > 0) == (side == "BUY")):
                    entry, has_pos = float(p["entryPrice"]), True
        except (BinanceError, *NET_ERR):
            has_pos = True
        tpsl_txt = ""
        if has_pos:
            tpsl_txt, warns = await set_tpsl(acc, sym, pside, side, entry, tp, sl)
            notes.extend(warns)
        else:
            notes.append("lệnh ngược chiều đã đóng position cũ, không đặt TP/SL")

        line = (f"✅ {acc.name}: {side_vn(side)} {fmt(filled_qty)} {sym.base} @ {num(entry)}"
                + (f" x{lev}" if lev else "") + f" | size {value:.0f} USDT")
        if tpsl_txt:
            line += f" | {tpsl_txt}"
        if notes:
            line += "\n   ⚠️ " + "; ".join(notes)
        return line
    except Exception as exc:   # không để 1 acc lỗi làm hỏng các acc khác
        if not isinstance(exc, (BinanceError, Unsure, *NET_ERR)):
            log.exception("%s: lỗi bất ngờ khi vào lệnh", acc.name)
        return f"❌ {acc.name}: {explain(exc)}"


async def open_all(accounts: list[Account], market: Market, coin: str, notional, tp, sl,
                   side: str = "BUY", mode=None, source: str = "") -> tuple[str, bool]:
    """Vào lệnh trên tất cả acc cùng lúc. Trả về (tin báo, có acc nào vào được không)."""
    t0 = time.time()
    coin = coin.upper()
    if not accounts:
        return "❌ Chưa có sub account nào\n💡 Dùng /addkey để thêm API key của từng sub.", False
    try:
        sym = await market.resolve(coin)
    except (BinanceError, *NET_ERR) as exc:
        return f"❌ Chưa vào được lệnh {coin}: {explain(exc)}\n💡 Gửi lại lệnh sau vài giây.", False
    if sym is None:
        near = signals.near_names(coin)
        return (f"❌ Không tìm thấy hợp đồng {coin}USDT trên Binance Futures\n"
                + (f"💡 Tên gần giống đang có trên Binance: {', '.join(near)}. Gõ lại đúng tên — bot không tự chọn thay bạn."
                   if near else "💡 Kiểm tra lại tên coin: phải là hợp đồng USDT Perpetual đang giao dịch.")), False
    try:
        price = await market.price(sym.symbol)
    except (BinanceError, *NET_ERR) as exc:
        return f"❌ Không lấy được giá {sym.symbol}: {explain(exc)}\n💡 Gửi lại lệnh sau vài giây.", False

    res = await asyncio.gather(*(open_one(a, market, sym, notional, tp, sl, price, side, mode) for a in accounts))
    ms = int((time.time() - t0) * 1000)
    sg = ("+", "-") if side == "BUY" else ("-", "+")
    icon = "📥" if side == "BUY" else "📤"
    what = "MAX " + side_vn(side) if notional is None else side_vn(side)
    size = "đòn bẩy max của coin" if notional is None else f"size {round(notional, 2):g} USDT"
    head = f"{icon} [{source}] {what} {sym.symbol} | {size} | TP {sg[0]}{tp:g}% | SL {sg[1]}{sl:g}% | {ms}ms"
    if sym.symbol != f"{coin}USDT":
        head += f"\nℹ️ #{coin.lower()} trên Binance là hợp đồng {sym.symbol}"
    opened = any(r.startswith("✅") for r in res)
    hint = round_hint(sym, price, notional) if opened and notional is not None else None
    if hint and not any("giảm size còn" in r for r in res):
        res = list(res) + [hint]
    return head + "\n" + "\n".join(res), opened


# ---------------------------------------------------------------- đóng lệnh
async def close_one(acc: Account, market: Market, plist: list, only: str | None = None) -> list[dict]:
    """Market close position của 1 acc (only = chỉ hợp đồng này), gỡ TP / SL còn treo. Trả về list kết quả."""
    rows: list[dict] = []
    if only:
        plist = [p for p in plist if p["symbol"] == only]

    async def one(p):
        symbol, amt = p["symbol"], D(p["positionAmt"])
        row = {"acc": acc.name, "symbol": symbol, "side": "BUY" if amt > 0 else "SELL",
               "est": float(p.get("unRealizedProfit") or 0)}
        sym = market.symbols.get(symbol)
        cap, step = (sym.max_qty, sym.step) if sym else (Decimal(0), Decimal(1))
        pside = p.get("positionSide") or "BOTH"
        ids, closed = [], Decimal(0)
        try:
            for part in split_qty(abs(amt), cap, step):
                o = await wait_filled(acc, symbol, await send_market(
                    acc, symbol, "SELL" if amt > 0 else "BUY", part, pside, reduce_only=True))
                ids.append(o.get("orderId"))
                closed += D(o.get("executedQty") or 0)
            row["ok"] = closed > 0
        except Exception as exc:
            row.update(ok=closed > 0, err=explain(exc))
        pnl, fee, got = 0.0, 0.0, False
        for oid in ids:
            try:
                for t in await acc.order_trades(symbol, oid):
                    pnl += float(t.get("realizedPnl") or 0)
                    fee += float(t.get("commission") or 0)
                    got = True
            except (BinanceError, *NET_ERR):
                pass
        if got:
            row.update(pnl=pnl - fee, fee=fee)
        return row

    rows = list(await asyncio.gather(*(one(p) for p in plist)))
    for symbol in {r["symbol"] for r in rows if r.get("ok")}:
        try:
            left = await acc.positions(symbol)
            if not left:
                await acc.cancel_all_algo(symbol)
        except (BinanceError, *NET_ERR) as exc:
            log.warning("%s: không gỡ được TP/SL %s: %s", acc.name, symbol, type(exc).__name__)
    return rows


def coin_of(symbol: str) -> str:
    return symbol[:-4] if symbol.endswith("USDT") else symbol


def close_target(coin: str, open_symbols: set[str], market: Market) -> str:
    """/close <coin> -> hợp đồng cần đóng: ưu tiên coin đang có position, rồi tên có trên sàn, cuối cùng là đúng tên đã gõ."""
    cands = signals.coin_cands(coin)
    for pool in (open_symbols, market.symbols):
        for s in cands:
            if s in pool:
                return s
    return cands[0]


async def close_all(accounts: list[Account], market: Market, coin: str | None = None) -> str:
    """Market close toàn bộ position; coin != None: CHỈ đóng coin đó."""
    t0 = time.time()
    if not accounts:
        return "❌ Chưa có sub account nào"

    async def fetch(a):
        try:
            return await a.positions()
        except Exception as exc:
            return exc
    fetched = await asyncio.gather(*(fetch(a) for a in accounts))
    failed = [{"acc": a.name, "ok": False, "err": explain(f)} for a, f in zip(accounts, fetched) if isinstance(f, Exception)]
    live = [(a, f) for a, f in zip(accounts, fetched) if not isinstance(f, Exception)]
    only = None
    if coin is not None:
        open_syms = {p["symbol"] for _, plist in live for p in plist}
        only = close_target(coin, open_syms, market)
        if only not in open_syms:
            others = sorted(coin_of(x) for x in open_syms)
            text = f"⚠️ Không có position {coin_of(only)} đang mở — chưa đóng gì."
            if others:
                text += f"\nĐang mở: {', '.join(others)}. Gõ /close để đóng tất cả."
            for r in failed:
                text += f"\n❌ {r['acc']}: {r['err']}"
            return text
    res = await asyncio.gather(*(close_one(a, market, plist, only) for a, plist in live))
    rows = failed + [r for acc_rows in res for r in acc_rows]
    ms = int((time.time() - t0) * 1000)
    if not rows:
        return "Không có position nào đang mở."
    title = f"position {coin_of(only)}" if only else "toàn bộ position"
    lines, total, fee = [f"🛑 Market close {title} | {ms}ms"], 0.0, 0.0
    for r in rows:
        if "symbol" not in r:
            lines.append(f"❌ {r['acc']}: {r['err']}")
            continue
        name = f"{r['acc']}: {side_vn(r['side'])} {r['symbol']}"
        if not r.get("ok"):
            lines.append(f"❌ {name} — {r.get('err', 'lệnh không khớp')}")
            continue
        if "pnl" in r:
            total += r["pnl"]
            fee += r["fee"]
            line = f"✅ {name} | {dot(r['pnl'])} {r['pnl']:+.2f} USDT"
        else:
            total += r["est"]
            line = f"✅ {name} | {dot(r['est'])} ~{r['est']:+.2f} USDT (ước tính)"
        if r.get("err"):
            line += f"\n   ⚠️ đóng chưa hết — {r['err']}"
        lines.append(line)
    lines.append(f"Tổng PnL (đã gồm phí): {dot(total)} {total:+.2f} USDT | Fee {fee:.2f}")
    return "\n".join(lines)


# ---------------------------------------------------------------- trạng thái
async def status_one(acc: Account) -> dict:
    try:
        info, plist = await asyncio.gather(acc.account(), acc.positions())
        return {"acc": acc.name, "avail": float(info.get("availableBalance") or 0),
                "wallet": float(info.get("totalWalletBalance") or 0), "positions": plist}
    except Exception as exc:
        return {"acc": acc.name, "error": explain(exc)}


async def status_text(accounts: list[Account], lev_label: str) -> str:
    lines = [f"Đòn bẩy: {lev_label}"]
    if not accounts:
        lines.append("Chưa có sub account nào. Dùng /addkey để thêm.")
        return "\n".join(lines)
    total, any_pos = 0.0, False
    for st in await asyncio.gather(*(status_one(a) for a in accounts)):
        if st.get("error"):
            lines.append(f"{st['acc']}: ⚠️ {st['error']}")
            continue
        bal = f"Avai {st['avail']:.2f} USDT"
        if not st["positions"]:
            lines.append(f"{st['acc']}: No Position | {bal}")
            continue
        lines.append(f"{st['acc']}: {bal}")
        for p in st["positions"]:
            any_pos = True
            amt, entry, mark = float(p["positionAmt"]), float(p["entryPrice"]), float(p.get("markPrice") or 0)
            pnl = float(p.get("unRealizedProfit") or 0)
            total += pnl
            sign = 1 if amt > 0 else -1
            pct = (mark - entry) / entry * 100 * sign if entry else 0.0
            lines.append(f"   {'Long' if amt > 0 else 'Short'} {p['symbol']} | Size {abs(amt) * mark:.2f} USDT | entry {num(entry)}\n"
                         f"   {dot(pnl)} giá {pct:+.2f}% | {pnl:+.2f} USDT")
    if any_pos:
        lines.append(f"Tổng uPnL: {dot(total)} {total:+.2f} USDT")
    return "\n".join(lines)
