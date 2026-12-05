"""Client tối giản cho Binance USDⓈ-M Futures REST API.

Endpoint đã đối chiếu với tài liệu Binance (developers.binance.com), tháng 12/2026:

  GET    /fapi/v1/time                    giờ máy chủ
  GET    /fapi/v1/exchangeInfo            danh sách hợp đồng + bước giá / khối lượng
  GET    /fapi/v2/ticker/price            giá mới nhất (bản v1 đã bị đánh dấu deprecated)
  GET    /fapi/v3/account                 số dư khả dụng + position
  GET    /fapi/v3/positionRisk            position (entry, mark, uPnL)
  GET    /fapi/v1/positionSide/dual       hedge mode hay one-way
  GET    /fapi/v1/leverageBracket         bậc đòn bẩy / giá trị position tối đa
  POST   /fapi/v1/leverage                đổi đòn bẩy
  POST   /fapi/v1/order                   lệnh market
  GET    /fapi/v1/order                   hỏi lại lệnh theo mã lệnh
  GET    /fapi/v1/userTrades              phí + PnL đã chốt của một lệnh
  POST   /fapi/v1/algoOrder               TP / SL (lệnh điều kiện; từ 09/12/2025 Binance
                                          KHÔNG nhận STOP_MARKET / TAKE_PROFIT_MARKET qua
                                          /fapi/v1/order nữa, lỗi -4120)
  GET    /fapi/v1/openAlgoOrders          TP / SL / Trailing đang chờ
  GET    /fapi/v1/allAlgoOrders           lịch sử lệnh điều kiện (lý do đóng: TP / SL / Trailing)
  GET    /fapi/v1/allOrders               lịch sử lệnh (lý do đóng: tay / thanh lý / bot)
  GET    /fapi/v1/income                  PnL đã chốt theo thời gian (cho /per)
  GET    /fapi/v1/klines                  nến 1 phút (chart trong /status)
  DELETE /fapi/v1/algoOrder               huỷ một TP / SL
  DELETE /fapi/v1/algoOpenOrders          huỷ mọi TP / SL của một coin
  GET    /sapi/v1/account/apiRestrictions quyền của API key (host api.binance.com)
"""
from __future__ import annotations

import hashlib
import hmac
import time
from urllib.parse import urlencode

import httpx

NET_ERR = (httpx.HTTPError, OSError)


class BinanceError(Exception):
    def __init__(self, status: int, code: int | None, msg: str):
        self.status = status
        self.code = code
        self.msg = msg
        super().__init__(f"Binance {status} (code {code}): {msg}")


def sign(secret: str, payload: str) -> str:
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


def build_query(params: dict, secret: str, timestamp_ms: int, recv_window: int = 10_000) -> str:
    """Query string đã percent-encode kèm chữ ký.

    Binance yêu cầu ký trên payload ĐÃ percent-encode, nên chuỗi được ký chính là chuỗi gửi đi.
    """
    items = {}
    for k, v in params.items():
        if v is None:
            continue
        items[k] = ("true" if v else "false") if isinstance(v, bool) else v
    items["recvWindow"] = recv_window
    items["timestamp"] = timestamp_ms
    payload = urlencode(items)
    return f"{payload}&signature={sign(secret, payload)}"


class Transport:
    """Kết nối HTTP dùng chung + độ lệch đồng hồ so với Binance."""

    def __init__(self, futures_url: str, sapi_url: str | None = None, http: httpx.AsyncClient | None = None):
        self.futures_url = futures_url
        self.sapi_url = sapi_url
        self.http = http or httpx.AsyncClient(
            timeout=httpx.Timeout(10, connect=5),
            limits=httpx.Limits(max_keepalive_connections=20, keepalive_expiry=60),
        )
        self.offset_ms: int | None = None
        self.used_weight: str | None = None

    async def aclose(self) -> None:
        await self.http.aclose()

    async def sync_time(self) -> None:
        resp = await self.http.get(f"{self.futures_url}/fapi/v1/time")
        resp.raise_for_status()
        self.offset_ms = int(resp.json()["serverTime"]) - int(time.time() * 1000)

    @staticmethod
    def parse(resp: httpx.Response):
        if resp.status_code == 200:
            return resp.json()
        code, msg = None, resp.text[:300]
        try:
            body = resp.json()
            if isinstance(body, dict):
                code, msg = body.get("code"), body.get("msg", msg)
        except ValueError:
            pass
        raise BinanceError(resp.status_code, code, msg)

    def _seen(self, resp: httpx.Response) -> httpx.Response:
        w = resp.headers.get("x-mbx-used-weight-1m")
        if w:
            self.used_weight = w     # hạn mức gọi API đã dùng trong phút này (2400 / phút mỗi IP)
        return resp

    async def public(self, path: str, **params):
        resp = await self.http.get(f"{self.futures_url}{path}", params={k: v for k, v in params.items() if v is not None})
        return self.parse(self._seen(resp))

    async def signed(self, method: str, base: str, path: str, key: str, secret: str, **params):
        if self.offset_ms is None:
            await self.sync_time()
        for attempt in (1, 2):
            ts = int(time.time() * 1000) + (self.offset_ms or 0)
            query = build_query(params, secret, ts)
            url = httpx.URL(f"{base}{path}").copy_with(query=query.encode())
            resp = self._seen(await self.http.request(method, url, headers={"X-MBX-APIKEY": key}))
            try:
                return self.parse(resp)
            except BinanceError as exc:
                # -1021: lệch đồng hồ. Yêu cầu CHƯA được xử lý nên gửi lại là an toàn.
                if exc.code == -1021 and attempt == 1:
                    await self.sync_time()
                    continue
                raise


class Account:
    """Một sub account (một cặp API key / secret)."""

    def __init__(self, name: str, key: str, secret: str, transport: Transport):
        self.name = name
        self._key = key
        self._secret = secret
        self.t = transport
        self.hedge: bool | None = None   # None = chưa biết
        self.lev: dict[str, int] = {}    # đòn bẩy đã đặt cho từng coin

    def __repr__(self) -> str:  # không bao giờ in key
        return f"Account({self.name})"

    async def _f(self, method: str, path: str, **params):
        return await self.t.signed(method, self.t.futures_url, path, self._key, self._secret, **params)

    def ws_params(self, params: dict, offset_ms: int = 0) -> dict:
        """Tham số đã ký cho 1 yêu cầu qua WebSocket API của Binance (ws-fapi): thêm apiKey + timestamp, ký HMAC
        trên mọi tham số xếp theo tên. Key / secret không bao giờ rời khỏi lớp này dưới dạng khác."""
        p = {k: (("true" if v else "false") if isinstance(v, bool) else v) for k, v in params.items() if v is not None}
        p.update(apiKey=self._key, timestamp=int(time.time() * 1000) + int(offset_ms or 0), recvWindow=10_000)
        payload = "&".join(f"{k}={p[k]}" for k in sorted(p))
        p["signature"] = sign(self._secret, payload)
        return p

    async def api_restrictions(self) -> dict | None:
        """Quyền của key. Trả về None ở Demo Trading (không có endpoint này)."""
        if not self.t.sapi_url:
            return None
        return await self.t.signed(
            "GET", self.t.sapi_url, "/sapi/v1/account/apiRestrictions", self._key, self._secret
        )

    async def account(self) -> dict:
        return await self._f("GET", "/fapi/v3/account")

    async def position_risk(self, symbol: str | None = None) -> list:
        """Position đang mở (dữ liệu thô của Binance): entryPrice, breakEvenPrice, markPrice, unRealizedProfit..."""
        rows = await self._f("GET", "/fapi/v3/positionRisk", symbol=symbol)
        return [p for p in rows if float(p.get("positionAmt") or 0) != 0]

    async def hedge_mode(self, refresh: bool = False) -> bool:
        if self.hedge is None or refresh:
            data = await self._f("GET", "/fapi/v1/positionSide/dual")
            self.hedge = bool(data.get("dualSidePosition"))
        return self.hedge

    async def brackets(self, symbol: str) -> list:
        data = await self._f("GET", "/fapi/v1/leverageBracket", symbol=symbol)
        if isinstance(data, dict):
            data = [data]
        for row in data:
            if row.get("symbol") == symbol:
                return row.get("brackets") or []
        return []

    async def all_brackets(self) -> list:
        """Bậc đòn bẩy của MỌI hợp đồng trong 1 lần gọi."""
        data = await self._f("GET", "/fapi/v1/leverageBracket")
        return [data] if isinstance(data, dict) else list(data or [])

    async def symbol_config(self, symbol: str | None = None) -> list:
        """Chế độ ký quỹ + đòn bẩy đang đặt của từng coin (1 lần gọi cho mọi coin)."""
        data = await self._f("GET", "/fapi/v1/symbolConfig", symbol=symbol)
        return [data] if isinstance(data, dict) else list(data or [])

    async def set_leverage(self, symbol: str, leverage: int) -> None:
        await self._f("POST", "/fapi/v1/leverage", symbol=symbol, leverage=int(leverage))
        self.lev[symbol] = int(leverage)

    async def market_order(self, symbol, side, qty, position_side, reduce_only, client_id) -> dict:
        return await self._f(
            "POST", "/fapi/v1/order",
            symbol=symbol, side=side, type="MARKET", quantity=qty,
            positionSide=position_side,
            reduceOnly=True if (reduce_only and position_side == "BOTH") else None,
            newClientOrderId=client_id, newOrderRespType="RESULT",
        )

    async def query_order(self, symbol: str, client_id: str) -> dict:
        return await self._f("GET", "/fapi/v1/order", symbol=symbol, origClientOrderId=client_id)

    async def order_trades(self, symbol: str, order_id) -> list:
        return await self._f("GET", "/fapi/v1/userTrades", symbol=symbol, orderId=order_id)

    async def algo_close_order(self, symbol, side, position_side, order_type, trigger, client_id, working_type) -> dict:
        """TP / SL đóng toàn bộ position khi giá chạm trigger."""
        return await self._f(
            "POST", "/fapi/v1/algoOrder",
            algoType="CONDITIONAL", symbol=symbol, side=side, positionSide=position_side,
            type=order_type, triggerPrice=trigger, closePosition=True,
            workingType=working_type, clientAlgoId=client_id,
        )

    async def algo_trailing(self, symbol, side, position_side, qty, rate, activate, client_id, working_type) -> dict:
        """Trailing Stop trên sàn: giá hồi `rate`% từ đỉnh thì đóng `qty`. activate = None: bám ngay từ giá hiện tại.
        Binance nhận callbackRate từ 0.1 đến 20; không dùng được closePosition với loại lệnh này."""
        return await self._f(
            "POST", "/fapi/v1/algoOrder",
            algoType="CONDITIONAL", symbol=symbol, side=side, positionSide=position_side,
            type="TRAILING_STOP_MARKET", quantity=qty, callbackRate=rate, activatePrice=activate,
            reduceOnly=True if position_side == "BOTH" else None,
            workingType=working_type, clientAlgoId=client_id,
        )

    async def open_algo_orders(self, symbol: str | None = None) -> list:
        return await self._f("GET", "/fapi/v1/openAlgoOrders", symbol=symbol)

    async def all_algo_orders(self, symbol: str, **params) -> list:
        """Lịch sử lệnh điều kiện của 1 coin (tối đa 7 ngày mỗi lần hỏi): actualOrderId = mã lệnh thật khi đã kích hoạt."""
        return await self._f("GET", "/fapi/v1/allAlgoOrders", symbol=symbol, **params)

    async def all_orders(self, symbol: str, **params) -> list:
        return await self._f("GET", "/fapi/v1/allOrders", symbol=symbol, **params)

    async def user_trades(self, symbol: str, **params) -> list:
        return await self._f("GET", "/fapi/v1/userTrades", symbol=symbol, **params)

    async def income(self, **params) -> list:
        return await self._f("GET", "/fapi/v1/income", **params)

    async def cancel_algo(self, algo_id) -> dict:
        return await self._f("DELETE", "/fapi/v1/algoOrder", algoId=algo_id)

    async def cancel_all_algo(self, symbol: str) -> dict:
        return await self._f("DELETE", "/fapi/v1/algoOpenOrders", symbol=symbol)
