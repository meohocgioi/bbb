"""Kho API key được mã hoá bằng Fernet (AES-128-CBC + HMAC-SHA256).

Toàn bộ kho là một file duy nhất đã mã hoá; khoá giải mã nằm ở biến môi trường
BOT_SECRET_KEY, không nằm cùng chỗ với dữ liệu.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


class KeyStoreError(Exception):
    pass


@dataclass(frozen=True)
class Credential:
    name: str
    api_key: str
    api_secret: str
    updated_at: int

    @property
    def masked_key(self) -> str:
        return mask(self.api_key)


def mask(value: str) -> str:
    if len(value) <= 8:
        return "****"
    return f"{value[:4]}…{value[-4:]}"


class KeyStore:
    def __init__(self, path: Path, secret_key: str):
        try:
            self._fernet = Fernet(secret_key.encode())
        except (ValueError, TypeError) as exc:
            raise KeyStoreError(
                "BOT_SECRET_KEY không hợp lệ. Tạo khoá mới bằng: python -m bbb.genkey"
            ) from exc
        self._path = Path(path)
        self._data = self._load()

    # ---- đọc / ghi file -------------------------------------------------
    def _load(self) -> dict:
        if not self._path.exists():
            return {"keys": {}}
        try:
            plain = self._fernet.decrypt(self._path.read_bytes())
        except InvalidToken as exc:
            raise KeyStoreError(
                f"Không giải mã được {self._path}: BOT_SECRET_KEY sai hoặc file hỏng."
            ) from exc
        return json.loads(plain)

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self._path.parent, 0o700)
        except OSError:
            pass
        token = self._fernet.encrypt(json.dumps(self._data).encode())
        fd, tmp = tempfile.mkstemp(dir=self._path.parent, prefix=".keys-")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(token)
                fh.flush()
                os.fsync(fh.fileno())
            os.chmod(tmp, 0o600)
            os.replace(tmp, self._path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    # ---- thao tác -------------------------------------------------------
    def names(self) -> list[str]:
        """Tên các acc theo thứ tự đã thêm."""
        return list(self._data["keys"])

    def exists(self, name: str) -> bool:
        return name in self._data["keys"]

    def next_name(self) -> str:
        n = 1
        while f"Acc{n}" in self._data["keys"]:
            n += 1
        return f"Acc{n}"

    def get(self, name: str) -> Credential:
        rec = self._data["keys"].get(name)
        if rec is None:
            raise KeyStoreError(f"Không có acc tên '{name}'. Xem danh sách bằng /keys.")
        return Credential(name, rec["api_key"], rec["api_secret"], rec["updated_at"])

    def all(self) -> list[Credential]:
        return [self.get(n) for n in self.names()]

    def put(self, name: str, api_key: str, api_secret: str) -> None:
        """Thêm mới hoặc ghi đè key theo tên (ghi đè giữ nguyên vị trí của acc)."""
        if not NAME_RE.match(name):
            raise KeyStoreError("Tên chỉ gồm chữ, số, '_' hoặc '-', tối đa 32 ký tự.")
        self._data["keys"][name] = {
            "api_key": api_key,
            "api_secret": api_secret,
            "updated_at": int(time.time()),
        }
        self._save()

    def rename(self, old: str, new: str) -> None:
        """Đổi tên acc, giữ nguyên key và vị trí trong danh sách."""
        if old not in self._data["keys"]:
            raise KeyStoreError(f"Không có acc tên '{old}'.")
        if not NAME_RE.match(new):
            raise KeyStoreError("Tên chỉ gồm chữ, số, '_' hoặc '-', tối đa 32 ký tự.")
        if new != old and new in self._data["keys"]:
            raise KeyStoreError(f"Tên '{new}' đã có acc khác dùng.")
        self._data["keys"] = {(new if k == old else k): v for k, v in self._data["keys"].items()}
        self._save()

    def delete(self, name: str) -> None:
        if name not in self._data["keys"]:
            raise KeyStoreError(f"Không có acc tên '{name}'.")
        del self._data["keys"][name]
        self._save()
