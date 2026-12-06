"""Phần tính toán và gửi lệnh không phụ thuộc giao diện: chọn đòn bẩy + size, chia lệnh, gửi lệnh market không vào trùng."""
from __future__ import annotations

import asyncio
import logging
import math
import os
from decimal import ROUND_HALF_UP, Decimal

from .binance import NET_ERR, Account, BinanceError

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


def new_id(tag: str = "o") -> str:
    return f"{ID_PREFIX}-{tag}-{os.urandom(8).hex()}"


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


# ---------------------------------------------------------------- gửi lệnh
class Unsure(Exception):
    """Mất mạng đúng lúc gửi lệnh và không hỏi lại được: KHÔNG biết lệnh đã vào hay chưa."""


async def send_market(acc: Account, symbol: str, side: str, qty: Decimal, pside: str, reduce_only=False,
                      tag: str = "o") -> dict:
    """Gửi 1 lệnh market. Mất mạng thì hỏi lại theo mã lệnh trước khi gửi lại, để không vào trùng.
    tag: "o" = lệnh mở, "c" = lệnh đóng của bot (để Position History biết lệnh nào do bot đóng)."""
    cid = new_id(tag)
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
            cid = new_id(tag)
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
