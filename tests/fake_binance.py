"""Sàn Binance Futures giả lập cho kiểm thử (chạy qua httpx.MockTransport)."""
from __future__ import annotations

import json
from urllib.parse import parse_qsl

import httpx

from bbb.binance import sign

EXCHANGE_INFO = {"symbols": [
    {"symbol": "ETHUSDT", "status": "TRADING", "contractType": "PERPETUAL", "quoteAsset": "USDT", "baseAsset": "ETH",
     "filters": [
         {"filterType": "PRICE_FILTER", "tickSize": "0.01", "minPrice": "1", "maxPrice": "100000"},
         {"filterType": "LOT_SIZE", "stepSize": "0.001", "minQty": "0.001", "maxQty": "10000"},
         {"filterType": "MARKET_LOT_SIZE", "stepSize": "0.001", "minQty": "0.001", "maxQty": "2"},
         {"filterType": "MIN_NOTIONAL", "notional": "20"}]},
    {"symbol": "1000PEPEUSDT", "status": "TRADING", "contractType": "PERPETUAL", "quoteAsset": "USDT",
     "baseAsset": "1000PEPE",
     "filters": [
         {"filterType": "PRICE_FILTER", "tickSize": "0.0000001"},
         {"filterType": "LOT_SIZE", "stepSize": "1", "minQty": "1", "maxQty": "100000000"},
         {"filterType": "MARKET_LOT_SIZE", "stepSize": "1", "minQty": "1", "maxQty": "50000000"},
         {"filterType": "MIN_NOTIONAL", "notional": "5"}]},
    {"symbol": "4USDT", "status": "TRADING", "contractType": "PERPETUAL", "quoteAsset": "USDT", "baseAsset": "4",
     "filters": [
         {"filterType": "PRICE_FILTER", "tickSize": "0.00001"},
         {"filterType": "LOT_SIZE", "stepSize": "1", "minQty": "1", "maxQty": "100000000"},
         {"filterType": "MARKET_LOT_SIZE", "stepSize": "1", "minQty": "1", "maxQty": "50000000"},
         {"filterType": "MIN_NOTIONAL", "notional": "5"}]},
    {"symbol": "ETHFIUSDT", "status": "TRADING", "contractType": "PERPETUAL", "quoteAsset": "USDT", "baseAsset": "ETHFI",
     "filters": [
         {"filterType": "PRICE_FILTER", "tickSize": "0.0001"},
         {"filterType": "LOT_SIZE", "stepSize": "0.1", "minQty": "0.1", "maxQty": "1000000"},
         {"filterType": "MARKET_LOT_SIZE", "stepSize": "0.1", "minQty": "0.1", "maxQty": "500000"},
         {"filterType": "MIN_NOTIONAL", "notional": "5"}]},
    {"symbol": "OLDUSDT", "status": "SETTLING", "contractType": "PERPETUAL", "quoteAsset": "USDT", "filters": []},
]}
BRACKETS = [
    {"bracket": 1, "initialLeverage": 100, "notionalCap": 50000, "notionalFloor": 0},
    {"bracket": 2, "initialLeverage": 50, "notionalCap": 500000, "notionalFloor": 50000},
    {"bracket": 3, "initialLeverage": 20, "notionalCap": 5000000, "notionalFloor": 500000},
]
CONDITIONAL = ("STOP", "STOP_MARKET", "TAKE_PROFIT", "TAKE_PROFIT_MARKET", "TRAILING_STOP_MARKET")


class FakeAccount:
    def __init__(self, secret, balance=100.0, hedge=False):
        self.secret, self.balance, self.hedge = secret, balance, hedge
        self.positions = {}     # (symbol, positionSide) -> {"amt": float, "entry": float, "lev": int}
        self.leverage = {}
        self.orders = {}        # clientOrderId -> order
        self.algo = {}          # algoId -> order
        self.restrictions = {"ipRestrict": True, "enableReading": True, "enableFutures": True,
                             "enableWithdrawals": False, "enableInternalTransfer": False,
                             "permitsUniversalTransfer": False, "enableSpotAndMarginTrading": False}


class FakeBinance:
    def __init__(self):
        self.accounts: dict[str, FakeAccount] = {}
        self.prices = {"ETHUSDT": 3000.0, "1000PEPEUSDT": 0.01, "4USDT": 0.05, "ETHFIUSDT": 1.0}
        self.calls: list[tuple[str, str, dict]] = []
        self.fail_next: list[tuple[str, str, object]] = []   # (method, path, lỗi) dùng 1 lần
        self.drop_after_order = 0     # nhận lệnh xong thì "mất mạng" n lần
        self._seq = 1000

    def add(self, key, secret="s3cret", **kw) -> FakeAccount:
        self.accounts[key] = FakeAccount(secret, **kw)
        return self.accounts[key]

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handle)

    def paths(self, method=None):
        return [p for m, p, _ in self.calls if method in (None, m)]

    @staticmethod
    def err(code, msg, status=400):
        return httpx.Response(status, json={"code": code, "msg": msg})

    def handle(self, request: httpx.Request) -> httpx.Response:
        path, method = request.url.path, request.method
        raw = request.url.query.decode()
        q = dict(parse_qsl(raw, keep_blank_values=True))
        self.calls.append((method, path, q))

        if path == "/fapi/v1/time":
            return httpx.Response(200, json={"serverTime": 1_800_000_000_000})
        if path == "/fapi/v1/exchangeInfo":
            return httpx.Response(200, json=EXCHANGE_INFO)
        if path == "/fapi/v2/ticker/price":
            return httpx.Response(200, json={"symbol": q["symbol"], "price": str(self.prices[q["symbol"]])})

        acc = self.accounts.get(request.headers.get("X-MBX-APIKEY", ""))
        if acc is None:
            return self.err(-2015, "Invalid API-key, IP, or permissions for action.", 401)
        payload, _, sig = raw.rpartition("&signature=")
        if sign(acc.secret, payload) != sig:
            return self.err(-1022, "Signature for this request is not valid.")
        if abs(int(q["timestamp"]) - 1_800_000_000_000) > 60_000:
            return self.err(-1021, "Timestamp for this request is outside of the recvWindow.")

        for i, (m, p, e) in enumerate(self.fail_next):
            if m == method and p == path:
                self.fail_next.pop(i)
                if isinstance(e, Exception):
                    raise e
                return self.err(*e)

        fn = getattr(self, f"_{method.lower()}_{path.strip('/').replace('/', '_')}", None)
        if fn is None:
            return self.err(-1, f"fake: no route {method} {path}", 404)
        out = fn(acc, q)
        return out if isinstance(out, httpx.Response) else httpx.Response(200, content=json.dumps(out))

    # ---- đọc ----
    def _get_sapi_v1_account_apiRestrictions(self, acc, q):
        return acc.restrictions

    def _margin(self, acc):
        return sum(abs(p["amt"]) * p["entry"] / p["lev"] for p in acc.positions.values())

    def _get_fapi_v3_account(self, acc, q):
        pos = [{"symbol": s, "positionSide": ps, "positionAmt": str(p["amt"]),
                "notional": str(p["amt"] * self.prices[s]),
                "initialMargin": str(abs(p["amt"]) * self.prices[s] / p["lev"]),
                "unrealizedProfit": str((self.prices[s] - p["entry"]) * p["amt"])}
               for (s, ps), p in acc.positions.items()]
        return {"availableBalance": str(acc.balance - self._margin(acc)),
                "totalWalletBalance": str(acc.balance), "positions": pos}

    def _get_fapi_v3_positionRisk(self, acc, q):
        return [{"symbol": s, "positionSide": ps, "positionAmt": str(p["amt"]), "entryPrice": str(p["entry"]),
                 "markPrice": str(self.prices[s]), "unRealizedProfit": str((self.prices[s] - p["entry"]) * p["amt"])}
                for (s, ps), p in acc.positions.items() if q.get("symbol") in (None, s)]

    def _get_fapi_v1_positionSide_dual(self, acc, q):
        return {"dualSidePosition": acc.hedge}

    def _get_fapi_v1_leverageBracket(self, acc, q):
        return [{"symbol": q["symbol"], "notionalCoef": 1.0, "brackets": BRACKETS}]

    def _post_fapi_v1_leverage(self, acc, q):
        acc.leverage[q["symbol"]] = int(q["leverage"])
        for (s, _), p in acc.positions.items():
            if s == q["symbol"]:
                p["lev"] = int(q["leverage"])
        return {"leverage": int(q["leverage"]), "symbol": q["symbol"], "maxNotionalValue": "1000000"}

    # ---- lệnh ----
    def _post_fapi_v1_order(self, acc, q):
        if q["type"] in CONDITIONAL:
            return self.err(-4120, "Order type not supported for this endpoint. Please use the Algo Order API endpoints instead.")
        ps = q.get("positionSide", "BOTH")
        if acc.hedge != (ps != "BOTH"):
            return self.err(-4061, "Order's position side does not match user's setting.")
        if acc.hedge and "reduceOnly" in q:
            return self.err(-1106, "Parameter 'reduceonly' sent when not required.")
        sym, qty, px = q["symbol"], float(q["quantity"]), self.prices[q["symbol"]]
        signed = qty if q["side"] == "BUY" else -qty
        lev = acc.leverage.get(sym, 20)
        pos = acc.positions.get((sym, ps))
        reducing = pos is not None and (pos["amt"] > 0) != (signed > 0)
        if q.get("reduceOnly") == "true" and not reducing:
            return self.err(-2022, "ReduceOnly Order is rejected.")
        if not reducing and qty * px / lev > acc.balance - self._margin(acc) + 1e-9:
            return self.err(-2019, "Margin is insufficient.")
        self._seq += 1
        if pos is None:
            acc.positions[(sym, ps)] = {"amt": signed, "entry": px, "lev": lev}
        else:
            new = round(pos["amt"] + signed, 8)
            if reducing:
                acc.balance += (px - pos["entry"]) * min(qty, abs(pos["amt"])) * (1 if pos["amt"] > 0 else -1)
            else:
                pos["entry"] = (pos["entry"] * abs(pos["amt"]) + px * qty) / abs(new)
            pos["amt"] = new
            if new == 0:
                del acc.positions[(sym, ps)]
                for k in [k for k, o in acc.algo.items() if o["symbol"] == sym and o["closePosition"]]:
                    pass   # sàn thật tự huỷ khi position đóng; ở đây giữ lại để kiểm tra bot tự gỡ
        order = {"orderId": self._seq, "clientOrderId": q["newClientOrderId"], "symbol": sym, "status": "FILLED",
                 "executedQty": q["quantity"], "avgPrice": str(px), "side": q["side"], "positionSide": ps,
                 "reduceOnly": q.get("reduceOnly") == "true"}
        acc.orders[q["newClientOrderId"]] = order
        if self.drop_after_order:
            self.drop_after_order -= 1
            raise httpx.ReadTimeout("fake: mất mạng sau khi sàn đã nhận lệnh")
        return order

    def _get_fapi_v1_order(self, acc, q):
        o = acc.orders.get(q["origClientOrderId"])
        return o or self.err(-2013, "Order does not exist.")

    def _get_fapi_v1_userTrades(self, acc, q):
        return [{"orderId": int(q["orderId"]), "realizedPnl": "5.0", "commission": "0.5", "commissionAsset": "USDT"}]

    def _post_fapi_v1_algoOrder(self, acc, q):
        if q["algoType"] != "CONDITIONAL" or q["type"] not in CONDITIONAL:
            return self.err(-1102, "bad algo order")
        if q.get("closePosition") == "true" and ("quantity" in q or "reduceOnly" in q):
            return self.err(-1106, "closePosition cannot be sent with quantity / reduceOnly")
        ps = q.get("positionSide", "BOTH")
        px, trig = self.prices[q["symbol"]], float(q["triggerPrice"])
        up = (q["type"] == "STOP_MARKET") == (q["side"] == "BUY")   # kích hoạt khi giá đi lên
        if (up and px >= trig) or (not up and px <= trig):
            return self.err(-2021, "Order would immediately trigger.")
        for o in acc.algo.values():
            if (o["symbol"], o["orderType"], o["positionSide"], o["side"]) == (q["symbol"], q["type"], ps, q["side"]):
                return self.err(-4130, "An open stop or take profit order with GTE and closePosition in the direction is existing.")
        self._seq += 1
        acc.algo[self._seq] = {"algoId": self._seq, "clientAlgoId": q["clientAlgoId"], "algoType": "CONDITIONAL",
                               "orderType": q["type"], "symbol": q["symbol"], "side": q["side"], "positionSide": ps,
                               "triggerPrice": q["triggerPrice"], "closePosition": q.get("closePosition") == "true",
                               "workingType": q.get("workingType"), "algoStatus": "NEW"}
        return acc.algo[self._seq]

    def _get_fapi_v1_openAlgoOrders(self, acc, q):
        return [o for o in acc.algo.values() if q.get("symbol") in (None, o["symbol"])]

    def _delete_fapi_v1_algoOrder(self, acc, q):
        acc.algo.pop(int(q["algoId"]), None)
        return {"algoId": int(q["algoId"]), "code": "200", "msg": "success"}

    def _delete_fapi_v1_algoOpenOrders(self, acc, q):
        for k in [k for k, o in acc.algo.items() if o["symbol"] == q["symbol"]]:
            del acc.algo[k]
        return {"code": 200, "msg": "The operation of cancel all open order is done."}
