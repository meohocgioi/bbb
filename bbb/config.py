"""Đọc cấu hình từ biến môi trường (và file .env nếu có)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ENVS = {
    "mainnet": "https://fapi.binance.com",
    "demo": "https://demo-fapi.binance.com",       # Binance Demo Trading (tiền ảo) — tài liệu Binance 12/2026
    "testnet": "https://demo-fapi.binance.com",    # tên cũ, cùng một nơi
}
# Endpoint kiểm tra quyền của API key (chỉ có trên mainnet)
SAPI_URL = "https://api.binance.com"


class ConfigError(Exception):
    pass


def load_dotenv(path: str | os.PathLike = ".env") -> None:
    """Nạp file .env đơn giản (KEY=VALUE). Biến môi trường có sẵn được ưu tiên."""
    p = Path(path)
    if not p.is_file():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        os.environ.setdefault(key.strip(), value)


@dataclass(frozen=True)
class Config:
    telegram_token: str
    owner_chat_id: int | None  # None = chế độ cài đặt
    secret_key: str
    data_dir: Path
    env: str
    futures_url: str

    @property
    def keystore_path(self) -> Path:
        return self.data_dir / "keys.enc"

    @property
    def state_path(self) -> Path:
        return self.data_dir / "state.json"

    @property
    def sapi_url(self) -> str | None:
        return SAPI_URL if self.env == "mainnet" else None


def load_config() -> Config:
    load_dotenv()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ConfigError("Thiếu TELEGRAM_BOT_TOKEN (lấy từ @BotFather).")

    owner_raw = os.environ.get("OWNER_CHAT_ID", "").strip()
    owner: int | None = None
    if owner_raw:
        try:
            owner = int(owner_raw)
        except ValueError as exc:
            raise ConfigError("OWNER_CHAT_ID phải là một số nguyên.") from exc

    secret = os.environ.get("BOT_SECRET_KEY", "").strip()
    if owner is not None and not secret:
        raise ConfigError("Thiếu BOT_SECRET_KEY. Tạo bằng: python -m bbb.genkey")

    env = os.environ.get("BINANCE_ENV", "mainnet").strip().lower() or "mainnet"
    if env not in ENVS:
        raise ConfigError("BINANCE_ENV phải là mainnet hoặc demo.")

    return Config(
        telegram_token=token,
        owner_chat_id=owner,
        secret_key=secret,
        data_dir=Path(os.environ.get("DATA_DIR", "./data")),
        env=env,
        futures_url=os.environ.get("BINANCE_FUTURES_URL", ENVS[env]).rstrip("/"),
    )
