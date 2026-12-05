import time

import httpx
import pytest

from bbb import binance, trading
from tests.fake_binance import FakeBinance


@pytest.fixture
def fake(monkeypatch):
    fb = FakeBinance()

    async def no_sleep(_):
        return None
    monkeypatch.setattr(trading.asyncio, "sleep", no_sleep)
    return fb


@pytest.fixture
async def env(fake):
    """(sàn giả, transport, market, hàm tạo acc)"""
    t = binance.Transport("https://fapi.test", "https://api.test", http=httpx.AsyncClient(transport=fake.transport()))
    market = trading.Market(t)
    await market.load()

    def make(name, key, balance=100.0, hedge=False):
        fake.add(key, balance=balance, hedge=hedge)
        return binance.Account(name, key, "s3cret", t)

    yield fake, t, market, make
    await t.aclose()
