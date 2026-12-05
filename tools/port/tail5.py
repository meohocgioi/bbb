

# ============================================================================
# Giu san ket noi toi Binance cho lenh (giong order_lane_loop cua BabyBB 1.38.6–1.38.7):
# goi nhe du so ket noi 8 giay / lan de luc /buy, /sell lenh + doi don bay di ngay tren ket noi co san,
# khong phai mo ket noi moi (them 2 luot di-ve). Do luon toc do mang tu may toi Binance cho /debug.
# ============================================================================
LANE_EVERY = 8
lane_stat = {}


def _pool_size():
    try:
        return len(transport.http._transport._pool.connections)
    except Exception:
        return None


async def lane_loop():
    while True:
        try:
            if clients and transport is not None:
                n = 2 * len(clients) + 2
                before = _pool_size()

                async def ping():
                    t = time.time()
                    await asyncio.wait_for(transport.public("/fapi/v1/ping"), 4)
                    return (time.time() - t) * 1000
                res = await asyncio.gather(*(ping() for _ in range(n)), return_exceptions=True)
                ms = sorted(x for x in res if isinstance(x, float))
                after = _pool_size()
                cold = max(0, after - before) if (before is not None and after is not None) else 0
                hist = lane_stat.setdefault("hist", [])
                hist.append(cold)
                del hist[:-10]
                if ms:
                    lane_stat.update(t=time.time(), ms=ms, cold=cold, host=transport.futures_url, fail=n - len(ms))
        except Exception:
            pass
        await asyncio.sleep(LANE_EVERY)


# ============================================================================
# Gui lenh qua WebSocket API cua Binance (ws-fapi) — tuy chon trong /setting, mac dinh Tat (giong BabyBB 1.39.0–1.39.3).
# 1 ket noi co dinh / acc, luon mo; moi yeu cau duoc ky HMAC rieng (apiKey + timestamp + signature).
# Khong gui duoc / khong thay tra loi -> hoi lai theo ma lenh roi moi gui lai bang REST (khong bao gio vao trung).
# ============================================================================
WS_TRADE = {"https://fapi.binance.com": "wss://ws-fapi.binance.com/ws-fapi/v1",
            "https://testnet.binancefuture.com": "wss://testnet.binancefuture.com/ws-fapi/v1"}   # Demo Trading: Binance khong ho tro
WS_PONG_WAIT = 3
WS_PING_EVERY = 10
WS_ORDER_TIMEOUT = 2.5
WS_WARM_EVERY = 45
ws_trade = {}              # ten acc -> WsTrade
WS_AUTH_ERR = (-1002, -1021, -1022, -2014, -2015)


def ws_on():
    return bool(cfg.get("ws_orders"))


def ws_url():
    return WS_TRADE.get(getattr(transport, "futures_url", None))


class WsFail(Exception):
    """Lenh khong di duoc qua WebSocket. sent = True: co the lenh DA toi Binance."""
    def __init__(self, sent):
        super().__init__("ws")
        self.sent = sent


class WsTrade:
    def __init__(self, c):
        self.c, self.ws, self.ok, self.pending = c, None, False, {}
        self.rt, self.err, self.since, self.ping_t = deque(maxlen=60), "", 0.0, 0.0
        self.warm0, self.warm = None, deque(maxlen=40)
        self.warmc0, self.warmc = None, deque(maxlen=40)
        self.warm_create, self.reconn = True, -1
        self.task = asyncio.create_task(self.run())

    def ready(self):
        if self.ping_t and time.time() - self.ping_t > WS_PONG_WAIT:
            return False                   # ping gui di qua 3 giay chua thay tra loi: ket noi co the da chet lang
        return self.ok and self.ws is not None

    async def _warm(self):
        """Hoi trang thai 1 lenh KHONG TON TAI (Binance tra loi 'khong co lenh nay', vo hai) de duong xu ly cua ket noi nay
        duoc mo san; lap lai 45s / lan. Xong lan dau moi cho gui lenh that qua ket noi."""
        first = True
        try:
            while True:
                t = time.time()
                try:
                    await self._call("order.status", {"symbol": "BTCUSDT", "origClientOrderId": "bbbwarm" + os.urandom(6).hex()}, 4)
                    ms = (time.time() - t) * 1000
                    if first:
                        self.warm0 = ms
                    else:
                        self.warm.append(ms)
                except WsFail:
                    pass
                await self._warm_create(first)
                if first:
                    first, self.ok, self.since = False, True, time.time()
                await asyncio.sleep(WS_WARM_EVERY)
        except Exception:
            pass

    async def _warm_create(self, first):
        """Lam nong duong LENH VAO bang 1 lenh thu CHAC CHAN bi tu choi: so luong nho hon buoc cua san, chi-giam, Limit
        post-only o gia 1 USDT -> khong the khop. Binance bat ngo nhan -> huy ngay va thoi lam nong kieu nay."""
        if not self.warm_create:
            return
        cid = "bbbwarm" + os.urandom(6).hex()
        t = time.time()
        try:
            r = await self._call("order.place", {"symbol": "BTCUSDT", "side": "BUY", "type": "LIMIT", "timeInForce": "GTX",
                                                 "price": "1", "quantity": "0.0001", "reduceOnly": True,
                                                 "newClientOrderId": cid}, 4)
        except WsFail:
            return
        ms = (time.time() - t) * 1000
        if r.get("status") == 200:
            self.warm_create = False
            log(f"⚠️ WebSocket {self.c.name}: Binance nhận lệnh thử làm nóng (không mong đợi) — đã huỷ lệnh thử và tắt kiểu làm nóng này")
            try:
                await self._call("order.cancel", {"symbol": "BTCUSDT", "origClientOrderId": cid}, 4)
            except WsFail:
                pass
            return
        if first:
            self.warmc0 = ms
        else:
            self.warmc.append(ms)

    async def _ping(self, ws):
        try:
            while True:
                await asyncio.sleep(WS_PING_EVERY)
                self.ping_t = time.time()
                waiter = await ws.ping()
                try:
                    await asyncio.wait_for(waiter, 10)
                except asyncio.TimeoutError:
                    await ws.close()           # khong thay tra loi -> ket noi da chet: dong, run() se mo lai
                    return
                self.rt.append((time.time() - self.ping_t) * 1000)
                self.ping_t = 0.0
        except Exception:
            pass

    async def run(self):
        import websockets
        backoff = 3
        while True:
            url = ws_url()
            if not url:
                await asyncio.sleep(5)
                continue
            ws = pinger = warmer = None
            t_open = time.time()
            try:
                ws = await asyncio.wait_for(websockets.connect(url, ping_interval=None, max_size=2 ** 22), 10)
                self.ws, self.ping_t = ws, 0.0     # self.ok bat len sau khi lam nong xong (trong _warm)
                self.reconn += 1
                if self.err:
                    log(f"WebSocket lệnh {self.c.name}: đã kết nối lại")
                self.err = ""
                pinger = asyncio.create_task(self._ping(ws))
                warmer = asyncio.create_task(self._warm())
                async for m in ws:
                    try:
                        j = json.loads(m)
                    except Exception:
                        continue
                    fut = self.pending.pop(j.get("id"), None)
                    if fut is not None and not fut.done():
                        fut.set_result(j)
                raise RuntimeError("Binance đóng kết nối")
            except asyncio.CancelledError:
                raise
            except Exception as e:
                msg = hide_secrets(f"{type(e).__name__}: {str(e)[:80]}")
                if msg != self.err:
                    log(f"WebSocket lệnh {self.c.name}: {msg} — trong lúc chờ kết nối lại, lệnh đi đường thường")
                self.err = msg
            finally:
                self.ok, self.ws, self.ping_t = False, None, 0.0
                for t_ in (pinger, warmer):
                    if t_:
                        t_.cancel()
                for f in self.pending.values():
                    if not f.done():
                        f.set_exception(WsFail(True))
                        f.exception()          # da ghi nhan: lenh dang cho se tu thay loi qua wait_for
                self.pending.clear()
                if ws is not None:
                    try:
                        await ws.close()
                    except Exception:
                        pass
            # ket noi chet ngay sau khi mo (vd Binance tu choi key / IP) -> cho lau dan, toi da 2 phut (moi lan mo ton 5 weight)
            backoff = 3 if time.time() - t_open > 60 else min(backoff * 2, 120)
            await asyncio.sleep(backoff)

    async def order(self, params):
        if not self.ready():
            raise WsFail(False)
        return await self._call("order.place", params, WS_ORDER_TIMEOUT)

    async def _call(self, method, params, timeout):
        ws = self.ws
        if ws is None:
            raise WsFail(False)
        rid = os.urandom(12).hex()
        fut = asyncio.get_running_loop().create_future()
        self.pending[rid] = fut
        msg = {"id": rid, "method": method, "params": self.c.ws_params(params, time_offset)}
        try:
            await ws.send(json.dumps(msg, separators=(",", ":")))
        except Exception:
            self.pending.pop(rid, None)
            raise WsFail(True)
        try:
            return await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            self.pending.pop(rid, None)
            raise WsFail(True)


async def ws_order(c, symbol, side, qty, pside, reduce, cid):
    """Thu gui lenh qua WebSocket. -> (lenh | None, r loi | None, co_the_da_gui).
    (None, None, sent): phai di REST (sent = True thi phai hoi lai theo ma lenh truoc)."""
    wt = ws_trade.get(c.name)
    if not ws_on() or wt is None or wt.c is not c or not wt.ready():
        return None, None, False
    params = {"symbol": symbol, "side": side, "type": "MARKET", "quantity": fmt(qty), "positionSide": pside,
              "reduceOnly": True if (reduce and pside == "BOTH") else None, "newClientOrderId": cid,
              "newOrderRespType": "RESULT"}
    try:
        j = await wt.order(params)
    except WsFail as e:
        log(f"WebSocket lệnh {c.name}: không thấy trả lời — hỏi lại theo mã lệnh rồi gửi bằng đường thường (không vào trùng)")
        return None, None, e.sent
    if j.get("status") == 200:
        return j.get("result") or {}, None, False
    err = j.get("error") or {}
    r = {"retCode": err.get("code"), "retMsg": str(err.get("msg") or ""), "http": j.get("status") or 400}
    if r["retCode"] in WS_AUTH_ERR:
        # bi tu choi o buoc kiem tra key / chu ky / gio (lenh CHUA chay): gui bang REST, khong de lenh hong vi WebSocket
        if not wt.err.startswith("auth"):
            log(f"WebSocket lệnh {c.name}: Binance từ chối xác thực ({r['retCode']}: {r['retMsg'][:60]}) — lệnh đi đường thường")
        wt.err = f"auth {r['retCode']}"
        return None, None, False
    return None, r, False


async def ws_trade_loop():
    """Moi acc 1 ket noi WebSocket; doi danh sach acc / API key -> mo lai."""
    while True:
        try:
            cur = {c.name: c for c in clients}
            for n in [n for n, w in ws_trade.items() if cur.get(n) is not w.c]:
                ws_trade.pop(n).task.cancel()
            if ws_url():
                for c in clients:
                    if c.name not in ws_trade:
                        ws_trade[c.name] = WsTrade(c)
        except Exception:
            pass
        await asyncio.sleep(2)
