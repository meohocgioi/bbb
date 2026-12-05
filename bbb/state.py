"""Cài đặt không bí mật của bot (đang chạy/dừng, đòn bẩy, kênh nghe lệnh...)."""
from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULTS = {
    "running": False,   # True = đang nghe lệnh từ kênh
    "lev": "",          # "" = auto | "max" | số (chuỗi)
    "channel": "",      # @tenkenh hoặc -100...
    "size_unit": 1000,  # size 1 trong lệnh kênh = 1000 USDT
}


class State:
    def __init__(self, path: Path):
        self._path = Path(path)
        self._data = dict(DEFAULTS)
        if self._path.exists():
            try:
                self._data.update(json.loads(self._path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass

    def __getitem__(self, key: str):
        return self._data[key]

    def set(self, **changes) -> None:
        self._data.update(changes)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self._path)

    def lev_mode(self):
        """None (auto) | ("max",) | ("lev", số)."""
        v = str(self._data.get("lev") or "").strip().lower()
        if v == "max":
            return ("max",)
        try:
            f = float(v)
        except ValueError:
            return None
        return ("lev", f) if 1 <= f <= 200 else None

    def lev_label(self) -> str:
        m = self.lev_mode()
        if not m:
            return "auto (tự chọn theo size)"
        return "max của coin" if m[0] == "max" else f"x{m[1]:g}"
