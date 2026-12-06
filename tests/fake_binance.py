"""Sàn Binance Futures giả lập cho kiểm thử (chạy qua httpx.MockTransport)."""
from __future__ import annotations

import json
import time
from urllib.parse import parse_qsl

import httpx

from bbb.binance import sign

EXCHANGE_INFO = {"symbols": [
    {"symbol": "TRUTHUSDT", "status": "PENDING_TRADING", "contractType": "PERPETUAL", "quoteAsset": "USDT", "baseAsset": "TRUTH",
     "filters": []},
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


def _n(x) -> str:
    return f"{x:.8f}".rstrip("0").rstrip(".")


class FakeAccount:
    def __init__(self, secret, balance=100.0, hedge=False):
        self.secret, self.balance, self.hedge = secret, balance, hedge
        self.positions = {}     # (symbol, positionSide) -> {"amt": float, "entry": float, "lev": int, "fee": float}
        self.leverage = {}
        self.orders = {}        # clientOrderId -> order
        self.algo = {}          # algoId -> lệnh điều kiện đang chờ
        self.algo_done = []     # lệnh điều kiện đã kích hoạt / đã huỷ
        self.trades = []        # mọi lần khớp
        self.income = []
        self.restrictions = {"ipRestrict": True, "enableReading": True, "enableFutures": True,
                             "enableWithdrawals": False, "enableInternalTransfer": False,
                             "permitsUniversalTransfer": False, "enableSpotAndMarginTrading": False}


class FakeBinance:
    FEE = 0.0005

    def __init__(self):
        self.accounts: dict[str, FakeAccount] = {}
        self.prices = {"ETHUSDT": 3000.0, "1000PEPEUSDT": 0.01, "4USDT": 0.05, "ETHFIUSDT": 1.0}
        self.calls: list[tuple[str, str, dict]] = []
        self.fail_next: list[tuple[str, str, object]] = []   # (method, path, lỗi) dùng 1 lần
        self.drop_after_order = 0     # nhận lệnh xong thì "mất mạng" n lần
        self.unknown_after_order = 0  # nhận lệnh xong thì trả -1007 (Binance: không rõ trạng thái) n lần
        self.orders_lag = 0           # allOrders chưa có lệnh nào trong n lần hỏi tới (Binance ghi lịch sử lệnh chậm)
        self.thin = []                # tỉ lệ khớp của các lệnh mở tiếp theo (vd [0.5] = lệnh kế chỉ khớp 50%, phần còn lại EXPIRED)
        self.margin = {}              # (key, symbol) -> "CROSSED" / "ISOLATED"
        self.zero_avg = False         # như Binance Demo: lệnh đã khớp nhưng avgPrice / cumQuote = 0
        self.auto_cancel = True       # sàn tự huỷ TP / SL đóng-toàn-bộ khi position đóng hết
        self._seq = 1000
        self.t0 = time.time()

    def now(self) -> int:
        return 1_800_000_000_000 + int((time.time() - self.t0) * 1000)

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
        hdr = {"x-mbx-used-weight-1m": str(len(self.calls))}

        if path == "/fapi/v1/time":
            return httpx.Response(200, json={"serverTime": self.now()}, headers=hdr)
        if path == "/fapi/v1/exchangeInfo":
            return httpx.Response(200, json=EXCHANGE_INFO)
        if path == "/fapi/v2/ticker/price":
            if "symbol" not in q:
                return httpx.Response(200, json=[{"symbol": s, "price": str(p)} for s, p in self.prices.items()])
            return httpx.Response(200, json={"symbol": q["symbol"], "price": str(self.prices[q["symbol"]])})
        if path == "/fapi/v1/klines":
            px, t = self.prices[q["symbol"]], self.now() // 60000 * 60000
            n = int(q.get("limit", 60))
            return httpx.Response(200, json=[[t - (n - i) * 60000, str(px), str(px * 1.001), str(px * 0.999), str(px), "1"]
                                             for i in range(n)])

        acc = self.accounts.get(request.headers.get("X-MBX-APIKEY", ""))
        if acc is None:
            return self.err(-2015, "Invalid API-key, IP, or permissions for action.", 401)
        payload, _, sig = raw.rpartition("&signature=")
        if sign(acc.secret, payload) != sig:
            return self.err(-1022, "Signature for this request is not valid.")
        if abs(int(q["timestamp"]) - self.now()) > 60_000:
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
        return out if isinstance(out, httpx.Response) else httpx.Response(200, content=json.dumps(out), headers=hdr)

    # ---- đọc ----
    def _get_sapi_v1_account_apiRestrictions(self, acc, q):
        return acc.restrictions

    def _margin(self, acc):
        return sum(abs(p["amt"]) * p["entry"] / p["lev"] for p in acc.positions.values())

    def _upnl(self, acc):
        return sum((self.prices[s] - p["entry"]) * p["amt"] for (s, _), p in acc.positions.items())

    def _get_fapi_v3_account(self, acc, q):
        pos = [{"symbol": s, "positionSide": ps, "positionAmt": str(p["amt"]),
                "notional": str(p["amt"] * self.prices[s]),
                "initialMargin": str(abs(p["amt"]) * self.prices[s] / p["lev"]),
                "unrealizedProfit": str((self.prices[s] - p["entry"]) * p["amt"])}
               for (s, ps), p in acc.positions.items()]
        return {"availableBalance": str(acc.balance - self._margin(acc)), "totalWalletBalance": str(acc.balance),
                "totalMarginBalance": str(acc.balance + self._upnl(acc)), "positions": pos}

    def _get_fapi_v3_positionRisk(self, acc, q):
        out = []
        for (s, ps), p in acc.positions.items():
            if q.get("symbol") not in (None, s):
                continue
            be = p["entry"] + p["fee"] / p["amt"]          # giá hoà vốn đã gồm phí mở
            out.append({"symbol": s, "positionSide": ps, "positionAmt": str(p["amt"]), "entryPrice": str(p["entry"]),
                        "breakEvenPrice": str(be), "markPrice": str(self.prices[s]),
                        "notional": str(p["amt"] * self.prices[s]),
                        "initialMargin": str(abs(p["amt"]) * self.prices[s] / p["lev"]),
                        "unRealizedProfit": str((self.prices[s] - p["entry"]) * p["amt"])})
        return out

    def _get_fapi_v1_positionSide_dual(self, acc, q):
        return {"dualSidePosition": acc.hedge}

    def _get_fapi_v1_leverageBracket(self, acc, q):
        syms = [q["symbol"]] if "symbol" in q else [r["symbol"] for r in EXCHANGE_INFO["symbols"]]
        return [{"symbol": s, "notionalCoef": 1.0, "brackets": BRACKETS} for s in syms]

    def _get_fapi_v1_symbolConfig(self, acc, q):
        key = next(k for k, a in self.accounts.items() if a is acc)
        return [{"symbol": r["symbol"], "marginType": self.margin.get((key, r["symbol"]), "CROSSED"),
                 "isAutoAddMargin": "false", "leverage": acc.leverage.get(r["symbol"], 20), "maxNotionalValue": "1000000"}
                for r in EXCHANGE_INFO["symbols"]]

    def _post_fapi_v1_leverage(self, acc, q):
        acc.leverage[q["symbol"]] = int(q["leverage"])
        for (s, _), p in acc.positions.items():
            if s == q["symbol"]:
                p["lev"] = int(q["leverage"])
        return {"leverage": int(q["leverage"]), "symbol": q["symbol"], "maxNotionalValue": "1000000"}

    # ---- lệnh ----
    def _fill(self, acc, sym, side, qty, ps, cid, orig_type="MARKET", reduce_only=False):
        """Khớp 1 lệnh market: cập nhật position, ghi lệnh + lần khớp + PnL đã chốt."""
        px = self.prices[sym]
        signed = qty if side == "BUY" else -qty
        lev = acc.leverage.get(sym, 20)
        pos = acc.positions.get((sym, ps))
        reducing = pos is not None and (pos["amt"] > 0) != (signed > 0)
        fee = qty * px * self.FEE
        realized = 0.0
        self._seq += 1
        oid = self._seq
        if pos is None:
            acc.positions[(sym, ps)] = {"amt": signed, "entry": px, "lev": lev, "fee": fee}
        elif reducing:
            closed = min(qty, abs(pos["amt"]))
            realized = (px - pos["entry"]) * closed * (1 if pos["amt"] > 0 else -1)
            acc.balance += realized
            pos["fee"] *= 1 - closed / abs(pos["amt"])
            pos["amt"] = round(pos["amt"] + signed, 8)
            if pos["amt"] == 0:
                del acc.positions[(sym, ps)]
                if self.auto_cancel:
                    for k in [k for k, o in acc.algo.items() if o["symbol"] == sym and o["positionSide"] == ps]:
                        acc.algo_done.append(dict(acc.algo.pop(k), algoStatus="CANCELED"))
            acc.income.append({"symbol": sym, "incomeType": "REALIZED_PNL", "income": str(realized), "asset": "USDT",
                               "time": self.now(), "tradeId": str(oid)})
        else:
            new = round(pos["amt"] + signed, 8)
            pos["entry"] = (pos["entry"] * abs(pos["amt"]) + px * qty) / abs(new)
            pos["amt"], pos["fee"] = new, pos["fee"] + fee
        acc.balance -= fee
        order = {"orderId": oid, "clientOrderId": cid, "symbol": sym, "status": "FILLED", "type": "MARKET",
                 "origType": orig_type, "executedQty": _n(qty), "avgPrice": "0.00" if self.zero_avg else str(px),
                 "cumQuote": "0" if self.zero_avg else str(qty * px), "side": side, "positionSide": ps,
                 "reduceOnly": reduce_only, "time": self.now(), "updateTime": self.now()}
        acc.orders[cid] = order
        acc.trades.append({"symbol": sym, "id": oid * 10, "orderId": oid, "side": side, "price": str(px),
                           "qty": _n(qty), "quoteQty": str(qty * px), "realizedPnl": str(realized),
                           "commission": str(fee), "commissionAsset": "USDT", "time": self.now(), "positionSide": ps,
                           "buyer": side == "BUY", "maker": False})
        return order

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
        if not reducing and qty * px < 5:
            return self.err(-4164, "Order's notional must be no smaller than 5 (unless you choose reduce only).")
        mx = next(f for f in next(r for r in EXCHANGE_INFO["symbols"] if r["symbol"] == sym)["filters"]
                  if f["filterType"] == "MARKET_LOT_SIZE")["maxQty"]
        if qty > float(mx) + 1e-12:
            return self.err(-4005, "Quantity greater than max quantity.")
        if not reducing:
            total = (abs(pos["amt"]) if pos else 0) * px + qty * px
            cap = max([b["notionalCap"] for b in BRACKETS if b["initialLeverage"] >= lev] or [0])
            if total > cap:
                return self.err(-2027, "Exceeded the maximum allowable position at current leverage.")
        if not reducing and qty * px / lev > acc.balance - self._margin(acc) + 1e-9:
            return self.err(-2019, "Margin is insufficient.")
        if reducing:
            qty = min(qty, abs(pos["amt"]))
        want = qty
        if self.thin and not reducing:
            step = float(next(f for f in next(r for r in EXCHANGE_INFO["symbols"] if r["symbol"] == sym)["filters"]
                              if f["filterType"] == "LOT_SIZE")["stepSize"])
            qty = round(int(qty * self.thin.pop(0) / step + 1e-9) * step, 8)
        if qty <= 0:
            self._seq += 1
            order = {"orderId": self._seq, "clientOrderId": q["newClientOrderId"], "symbol": sym, "status": "EXPIRED",
                     "type": "MARKET", "origType": "MARKET", "executedQty": "0", "origQty": q["quantity"], "avgPrice": "0",
                     "side": q["side"], "positionSide": ps, "reduceOnly": False, "time": self.now(), "updateTime": self.now()}
            acc.orders[q["newClientOrderId"]] = order
        else:
            order = self._fill(acc, sym, q["side"], qty, ps, q["newClientOrderId"], reduce_only=q.get("reduceOnly") == "true")
            order["origQty"] = q["quantity"]
            if qty < want - 1e-12:
                order["status"] = "EXPIRED"
        if self.drop_after_order:
            self.drop_after_order -= 1
            raise httpx.ReadTimeout("fake: mất mạng sau khi sàn đã nhận lệnh")
        if self.unknown_after_order:
            self.unknown_after_order -= 1
            return self.err(-1007, "Timeout waiting for response from backend server. Send status unknown; execution status unknown.", 408)
        return order

    def _get_fapi_v1_order(self, acc, q):
        o = acc.orders.get(q["origClientOrderId"])
        return o or self.err(-2013, "Order does not exist.")

    def _window(self, rows, q, key="time"):
        a, b = int(q.get("startTime", 0)), int(q.get("endTime", 1 << 62))
        if b - a > 7 * 86400 * 1000 and "startTime" in q and "endTime" in q and key != "income":
            return None
        return [r for r in rows if a <= int(r[key if key != "income" else "time"]) <= b][:int(q.get("limit", 500))]

    def _get_fapi_v1_userTrades(self, acc, q):
        rows = [t for t in acc.trades if t["symbol"] == q["symbol"]]
        if "orderId" in q:
            return [t for t in rows if t["orderId"] == int(q["orderId"])]
        out = self._window(rows, q)
        return out if out is not None else self.err(-4165, "Invalid time interval.")

    def _get_fapi_v1_allOrders(self, acc, q):
        if self.orders_lag:
            self.orders_lag -= 1
            return []
        out = self._window([o for o in acc.orders.values() if o["symbol"] == q["symbol"]], q)
        return out if out is not None else self.err(-4165, "Invalid time interval.")

    def _get_fapi_v1_allAlgoOrders(self, acc, q):
        rows = [o for o in acc.algo_done + list(acc.algo.values()) if o["symbol"] == q["symbol"]]
        out = self._window(rows, q, "createTime")
        return out if out is not None else self.err(-4165, "Invalid time interval.")

    def _get_fapi_v1_income(self, acc, q):
        rows = [r for r in acc.income if q.get("incomeType") in (None, r["incomeType"])]
        return self._window(rows, q, "income")

    def _post_fapi_v1_algoOrder(self, acc, q):
        if q["algoType"] != "CONDITIONAL" or q["type"] not in CONDITIONAL:
            return self.err(-1102, "bad algo order")
        if q.get("closePosition") == "true" and ("quantity" in q or "reduceOnly" in q):
            return self.err(-1106, "closePosition cannot be sent with quantity / reduceOnly")
        ps = q.get("positionSide", "BOTH")
        if acc.hedge != (ps != "BOTH"):
            return self.err(-4061, "Order's position side does not match user's setting.")
        if acc.hedge and "reduceOnly" in q:
            return self.err(-1106, "Parameter 'reduceonly' sent when not required.")
        px = self.prices[q["symbol"]]
        o = {"clientAlgoId": q["clientAlgoId"], "algoType": "CONDITIONAL", "orderType": q["type"], "symbol": q["symbol"],
             "side": q["side"], "positionSide": ps, "closePosition": q.get("closePosition") == "true",
             "workingType": q.get("workingType"), "algoStatus": "NEW", "createTime": self.now(), "actualOrderId": ""}
        if q["type"] == "TRAILING_STOP_MARKET":
            rate = float(q["callbackRate"])
            if not 0.1 <= rate <= 20 or abs(rate * 10 - round(rate * 10)) > 1e-9:
                return self.err(-4118, "callbackRate must be between 0.1 and 20 with step 0.1")
            if "quantity" not in q:
                return self.err(-1102, "Mandatory parameter 'quantity' was not sent.")
            act = float(q.get("activatePrice") or px)
            if "activatePrice" in q and ((q["side"] == "SELL" and act <= px) or (q["side"] == "BUY" and act >= px)):
                return self.err(-2021, "Order would immediately trigger.")
            for k in [k for k, x in acc.algo.items() if x["orderType"] == q["type"] and
                      (x["symbol"], x["positionSide"], x["side"]) == (q["symbol"], ps, q["side"])]:
                return self.err(-4130, "An open trailing order in the direction is existing.")
            o.update(quantity=q["quantity"], callbackRate=q["callbackRate"], activatePrice=str(act), triggerPrice="0")
        else:
            trig = float(q["triggerPrice"])
            up = (q["type"] == "STOP_MARKET") == (q["side"] == "BUY")   # kích hoạt khi giá đi lên
            if (up and px >= trig) or (not up and px <= trig):
                return self.err(-2021, "Order would immediately trigger.")
            for x in acc.algo.values():
                if (x["symbol"], x["orderType"], x["positionSide"], x["side"]) == (q["symbol"], q["type"], ps, q["side"]):
                    return self.err(-4130, "An open stop or take profit order with GTE and closePosition in the direction is existing.")
            o.update(triggerPrice=q["triggerPrice"])
        self._seq += 1
        o["algoId"] = self._seq
        acc.algo[self._seq] = o
        return o

    def _get_fapi_v1_openAlgoOrders(self, acc, q):
        return [o for o in acc.algo.values() if q.get("symbol") in (None, o["symbol"])]

    def _delete_fapi_v1_algoOrder(self, acc, q):
        o = acc.algo.pop(int(q["algoId"]), None)
        if o is None:
            return self.err(-2011, "Unknown order sent.")
        acc.algo_done.append(dict(o, algoStatus="CANCELED"))
        return {"algoId": int(q["algoId"]), "code": "200", "msg": "success"}

    def _delete_fapi_v1_algoOpenOrders(self, acc, q):
        for k in [k for k, o in acc.algo.items() if o["symbol"] == q["symbol"]]:
            del acc.algo[k]
        return {"code": 200, "msg": "The operation of cancel all open order is done."}

    # ---- việc xảy ra trên sàn, không qua bot ----
    def trigger(self, key, kind):
        """Giá chạm TP / SL / Trailing của acc: lệnh điều kiện khớp, position đóng. kind = loại lệnh (orderType)."""
        acc = self.accounts[key]
        aid, o = next((k, o) for k, o in acc.algo.items() if o["orderType"] == kind)
        pos = acc.positions[(o["symbol"], o["positionSide"])]
        qty = abs(pos["amt"]) if o["closePosition"] else min(float(o["quantity"]), abs(pos["amt"]))
        del acc.algo[aid]
        order = self._fill(acc, o["symbol"], o["side"], qty, o["positionSide"], f"algo_{aid}", orig_type=kind)
        acc.algo_done.append(dict(o, algoStatus="FINISHED", actualOrderId=str(order["orderId"])))
        return order

    def manual_close(self, key, sym, ps="BOTH", cid="web_abc123", frac=1.0):
        """Người dùng tự đóng position trên app Binance (cid = "autoclose-..." là thanh lý)."""
        acc = self.accounts[key]
        pos = acc.positions[(sym, ps)]
        return self._fill(acc, sym, "SELL" if pos["amt"] > 0 else "BUY", abs(pos["amt"]) * frac, ps, cid)
