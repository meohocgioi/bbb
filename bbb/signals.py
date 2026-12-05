"""Đọc lệnh: cú pháp giữ nguyên như BabyBB (bản Bybit)."""
from __future__ import annotations

import html as htmllib
import re
import time
from datetime import datetime

SIGNAL_MAX_AGE = 60   # bỏ qua tin kênh cũ hơn 60 giây
BOT_MAX_AGE = 120     # bỏ qua lệnh bot cũ hơn 120 giây (vd gửi lúc bot đang tắt)

_NUM = r"(\d+(?:[.,]\d+)?)"
CMD_RE = re.compile(rf"^\s*m\s+#([A-Za-z0-9]+)(?:\s+{_NUM}\s+{_NUM}\s+{_NUM})?\s*$", re.I)
BUY_RE = re.compile(rf"^/(?:buy|sell)(?:@\w+)?\s+#?([A-Za-z0-9]+)\s+{_NUM}\s+{_NUM}\s+{_NUM}\s*$", re.I)
ALLIN_RE = re.compile(rf"^/(?:buyall|sellall)(?:@\w+)?\s+#?([A-Za-z0-9]+)\s+{_NUM}\s+{_NUM}\s*$", re.I)


def _f(s):
    return float(s.replace(",", ".")) if s else None


def parse_command(text):
    """Lệnh kênh `m #coin size tp sl` -> {coin, size, tp, sl} hoặc None."""
    if not text or not text.strip():
        return None
    m = CMD_RE.match(text.strip().splitlines()[0])
    if not m:
        return None
    return {"coin": m.group(1).upper(), "size": _f(m.group(2)), "tp": _f(m.group(3)), "sl": _f(m.group(4))}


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


def chan_norm(value):
    """Channel ID người dùng nhập -> (id số dạng -100..., username)."""
    s = str(value or "").strip()
    s = re.sub(r"^(https?://)?t\.me/(s/)?", "", s).lstrip("@").strip("/")
    if re.fullmatch(r"-?\d+", s):
        return (int(s) if s.startswith("-") else int("-100" + s)), None
    return None, (s.lower() or None)


def parse_preview(page):
    """HTML của t.me/s/<kênh> -> [(msg_id, text, timestamp)] tăng dần theo id."""
    out = []
    for chunk in page.split('data-post="')[1:]:
        m = re.match(r'[^"/]+/(\d+)"', chunk)
        if not m:
            continue
        t = re.search(r'js-message_text"[^>]*>(.*?)</div>', chunk, re.S)
        text = ""
        if t:
            text = re.sub(r"<br\s*/?>", "\n", t.group(1))
            text = htmllib.unescape(re.sub(r"<[^>]+>", "", text))
        ts = time.time()
        d = re.findall(r'<time datetime="([^"]+)"', chunk)
        if d:
            try:
                ts = datetime.fromisoformat(d[-1]).timestamp()
            except ValueError:
                pass
        out.append((int(m.group(1)), text, ts))
    return sorted(out)
