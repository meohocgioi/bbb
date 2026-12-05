"""Đọc lệnh bot: cú pháp giữ nguyên như BabyBB (bản Bybit)."""
from __future__ import annotations

import re

BOT_MAX_AGE = 120     # bỏ qua lệnh bot cũ hơn 120 giây (vd gửi lúc bot đang tắt)

_NUM = r"(\d+(?:[.,]\d+)?)"
BUY_RE = re.compile(rf"^/(?:buy|sell)(?:@\w+)?\s+#?([A-Za-z0-9]+)\s+{_NUM}\s+{_NUM}\s+{_NUM}\s*$", re.I)
ALLIN_RE = re.compile(rf"^/(?:buyall|sellall)(?:@\w+)?\s+#?([A-Za-z0-9]+)\s+{_NUM}\s+{_NUM}\s*$", re.I)


def _f(s):
    return float(s.replace(",", ".")) if s else None


def parse_buy(text):
    """`/buy #coin size tp sl` hoặc `/sell ...` -> dict hoặc None."""
    m = BUY_RE.match((text or "").strip())
    if not m:
        return None
    b = {"coin": m.group(1).upper(), "size": _f(m.group(2)), "tp": _f(m.group(3)), "sl": _f(m.group(4))}
    return b if b["size"] > 0 else None


def parse_allin(text):
    """`/buyall #coin tp sl` hoặc `/sellall ...` -> dict hoặc None."""
    m = ALLIN_RE.match((text or "").strip())
    if not m:
        return None
    return {"coin": m.group(1).upper(), "tp": _f(m.group(2)), "sl": _f(m.group(3))}
