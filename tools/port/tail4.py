

# ============================================================================
# /update: lay ban moi tu GitHub (git), chay thu, thay code, khoi dong lai. Ban moi loi luc khoi dong -> tu quay ve ban cu.
# ============================================================================
def _git(*args, timeout=60):
    r = subprocess.run(["git", *args], cwd=REPO_DIR, capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def _read(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _update_check():
    """Tai ban moi nhat cua nhanh dang chay va chay thu. -> ("same", ""), ("err", ly do) hoac ("ready", (commit cu, commit moi, version moi))"""
    import shutil, tarfile, tempfile
    if not os.path.isdir(os.path.join(REPO_DIR, ".git")):
        return "err", "Thư mục bot không phải bản git clone nên không tự cập nhật được (cài lại bằng git clone theo HUONG_DAN.md)."
    try:
        code, branch, err = _git("rev-parse", "--abbrev-ref", "HEAD")
        if code or not branch or branch == "HEAD":
            return "err", f"Không xác định được nhánh đang chạy ({(err or branch)[-120:]})"
        code, _, err = _git("fetch", "--quiet", "origin", branch, timeout=120)
        if code:
            return "err", f"Không tải được bản mới từ GitHub: {hide_secrets(err)[-160:]}"
        head, new = _git("rev-parse", "HEAD")[1], _git("rev-parse", "FETCH_HEAD")[1]
        if not head or not new:
            return "err", "Không đọc được mã phiên bản của git."
        if head == new or _git("merge-base", "--is-ancestor", new, head)[0] == 0:
            return "same", ""
        dirty = _git("status", "--porcelain", "--untracked-files=no")[1]
        if dirty:
            return "err", ("Có file code trong thư mục bot đã bị sửa tay nên bot không tự ghi đè: "
                           + ", ".join(x[3:] for x in dirty.splitlines()[:5]))
        tmp = tempfile.mkdtemp(prefix="bbb-update-")
        try:
            tar = os.path.join(tmp, "new.tar")
            code, _, err = _git("archive", "--format=tar", "-o", tar, new)
            if code:
                return "err", f"Không giải nén được bản mới: {err[-120:]}"
            src = os.path.join(tmp, "src")
            with tarfile.open(tar) as tf:
                if hasattr(tarfile, "data_filter"):
                    tf.extractall(src, filter="data")
                else:
                    tf.extractall(src)
            m = re.search(r'^VERSION\s*=\s*"([^"]+)"', _read(os.path.join(src, "bbb", "app.py")), re.M)
            if not m:
                return "err", "Bản tải về không phải bot này (thiếu VERSION)"
            ver = m.group(1)
            if ver_key(ver) < ver_key(VERSION):        # khong bao gio "cap nhat" lui ve ban cu hon
                return "err", f"Bản trên GitHub ({ver}) cũ hơn bản đang chạy ({VERSION}) — không cập nhật"
            if _read(os.path.join(src, "requirements.txt")) != _read(os.path.join(REPO_DIR, "requirements.txt")):
                r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r",
                                    os.path.join(src, "requirements.txt")], capture_output=True, text=True, timeout=600)
                if r.returncode:
                    return "err", f"Bản {ver} cần thư viện mới nhưng cài không được, giữ bản {VERSION}: {(r.stderr or '')[-150:]}"
            r = subprocess.run([sys.executable, "-m", "bbb", "--selftest"], cwd=src, capture_output=True, text=True,
                               timeout=180, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            if r.returncode:
                why = ((r.stderr or "") + (r.stdout or "")).strip().splitlines()[-1:] or ["?"]
                return "err", f"Bản {ver} không qua được bước tự kiểm tra, giữ bản {VERSION}: {why[0][:150]}"
            return "ready", (head, new, ver)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    except subprocess.TimeoutExpired:
        return "err", "Quá thời gian chờ khi tải / chạy thử bản mới — thử lại sau."
    except Exception as e:
        return "err", f"{type(e).__name__}: {str(e)[:120]}"


_updating = {"on": False}


async def do_update(source="lệnh /update"):
    """Tai ban moi, kiem tra, thay code va khoi dong lai. -> (ok, msg, restart)"""
    if _updating["on"]:
        return False, "Đang cập nhật rồi — chờ vài giây.", False
    _updating["on"] = True
    try:
        state, info = await asyncio.to_thread(_update_check)
        if state == "err":
            return False, info, False
        if state == "same":
            return True, f"Đang là bản mới nhất ({VERSION})", False
        head, new, ver = info
        for _ in range(60):                # doi lenh dang vao/dong xong
            if not busy["n"]:
                break
            await asyncio.sleep(0.5)
        with open(PENDING, "w") as f:
            f.write(head)                  # ban moi loi luc khoi dong -> quay ve commit nay
        code, _, err = await asyncio.to_thread(_git, "reset", "--hard", new)
        if code:
            try:
                os.remove(PENDING)
            except OSError:
                pass
            return False, f"Không thay được code sang bản {ver}, giữ bản {VERSION}: {err[-120:]}", False
        cfg["update_note"] = f"⬆️ Đã cập nhật {VERSION} → {ver} ({source})"
        save_cfg()
        log(f"⬆️ Update {VERSION} -> {ver} ({new[:7]}, {source}), đang khởi động lại...")
        asyncio.get_event_loop().call_later(1.0, restart)
        return True, f"Đã update lên {ver} — bot tự khởi động lại", True
    finally:
        _updating["on"] = False


def restart():
    """Khoi dong lai bot. Duoi systemd / Docker (tu chay lai khi thoat): thoat voi ma 42. Chay tay: tu chay lai tien trinh."""
    if os.environ.get("INVOCATION_ID") or os.environ.get("BBB_SUPERVISED"):
        os._exit(RESTART_CODE)
    try:
        sys.stdout.flush()
        if sys.platform == "win32":
            subprocess.Popen([sys.executable, "-m", "bbb"], cwd=os.getcwd())
            os._exit(0)
        os.execv(sys.executable, [sys.executable, "-m", "bbb"])
    except Exception:
        os._exit(RESTART_CODE)


def rollback(e):
    """Ban vua update bi loi luc khoi dong -> quay ve commit cu roi chay lai."""
    old = _read(PENDING).strip()
    if not re.match(r"^[0-9a-f]{7,40}$", old):
        return False
    code, _, err = _git("reset", "--hard", old)
    try:
        os.remove(PENDING)
    except OSError:
        pass
    if code:
        print(f"Khong quay ve ban cu duoc: {err}", flush=True)
        return False
    try:
        load_cfg()
        cfg["update_note"] = f"⚠️ Bản {VERSION} lỗi khi khởi động ({type(e).__name__}: {str(e)[:80]}) — đã tự quay về bản cũ"
        save_cfg()
    except Exception:
        pass
    print("Da quay ve ban cu, dang chay lai...", flush=True)
    restart()
    return True


def selftest():
    """Tu kiem tra khong can mang / API key: /update chay ham nay tren ban moi truoc khi thay code."""
    # so hoc + chon don bay
    assert fmt(floor_step("0.123456", D("0.001"))) == "0.123" and fmt(round_tick("3000.126", D("0.01"))) == "3000.13"
    br = [(100, 50000.0), (50, 500000.0), (20, 5000000.0)]
    assert plan_size(br, 100, 1000) == (11, 1000.0), plan_size(br, 100, 1000)
    assert plan_size(br, 100, 1000, ("max",))[0] == 100 and plan_size(br, 100, 1000, ("lev", 20))[0] == 20
    L, S = plan_size(br, 100, None)
    assert L == 100 and 8000 < S < 9700, (L, S)
    assert plan_size(br, 0, 1000) == (0, 0.0)
    assert ver_key("1.0.0") < ver_key("1.0.1") < ver_key("1.1.0") < ver_key("1.10.0")
    assert [fmt(x) for x in split_parts(D("5"), D("2"), D("0.001"))] == ["1.666", "1.666", "1.668"]
    assert tpsl_prices(3000, "BUY", 10, 2, D("0.01")) == (D("3300.00"), D("2940.00"))
    assert tpsl_prices(3000, "SELL", 10, 2, D("0.01")) == (D("2700.00"), D("3060.00"))
    # doc lenh: khong bao gio tu doan
    syms0 = set(signals.SYMBOLS)
    signals.SYMBOLS.update({"ETHUSDT", "BTCUSDT", "4USDT", "1000PEPEUSDT"})
    try:
        p = parse_order("/buy #eth 1000 10 2")
        assert p["err"] is None and not p["missing"] and (p["coin"], p["size"], p["tp"], p["sl"]) == ("ETH", 1000.0, 10.0, 2.0), p
        assert parse_order("/sellall evaa 10 2")["allin"] and parse_order("/buy eth 1000")["missing"]
        assert parse_order("/buy eth 1.000 10 2")["missing"] or parse_order("/buy eth 1.000 10 2")["err"]
        assert coin_cands("pepe")[:2] == ["PEPEUSDT", "1000PEPEUSDT"] and coin_cands("4") == ["4USDT"]
        assert trail_parse("3") == (3.0, None, None) and trail_parse("3 20") == (3.0, 20.0, None)
        assert trail_parse("3 all 4.10", 4.0) == (3.0, None, 4.1) and trail_parse("abc") is None
        assert ctp_parse("50 -5") == (50.0, 5.0) and ctp_parse("50 +5") == (50.0, -5.0) and ctp_parse("x") is None
    finally:
        signals.SYMBOLS.clear()
        signals.SYMBOLS.update(syms0)
    # hop dong + position cua Binance
    row = {"symbol": "ETHUSDT", "status": "TRADING", "contractType": "PERPETUAL", "quoteAsset": "USDT", "baseAsset": "ETH",
           "filters": [{"filterType": "PRICE_FILTER", "tickSize": "0.01"},
                       {"filterType": "LOT_SIZE", "stepSize": "0.001", "minQty": "0.001", "maxQty": "10000"},
                       {"filterType": "MARKET_LOT_SIZE", "stepSize": "0.001", "minQty": "0.001", "maxQty": "2000"},
                       {"filterType": "MIN_NOTIONAL", "notional": "20"}]}
    ins = parse_instrument(row)
    assert ins and ins["step"] == D("0.001") and ins["maxmkt"] == D("2000") and ins["minval"] == 20.0, ins
    assert parse_instrument(dict(row, status="SETTLING")) is None and parse_instrument(dict(row, quoteAsset="USDC")) is None
    saved = (dict(instruments), dict(status), list(clients), dict(cfg), dict(live), dict(prices))
    try:
        instruments.clear(); instruments["ETHUSDT"] = ins
        assert min_usdt("ETHUSDT", 3000) == 21.0, min_usdt("ETHUSDT", 3000)
        c = Sub("Acc1", "k" * 20, "s" * 20, None)
        c.extra = {("ETHUSDT", "BOTH"): {"amt": 0.5, "entry": 3000.0, "fee": 0.75, "tp": "3300", "sl": "2940", "ts": "", "act": ""}}
        p = c.shape({"symbol": "ETHUSDT", "positionSide": "BOTH", "positionAmt": "0.500", "unrealizedProfit": "15",
                     "notional": "1515", "initialMargin": "75.75"})
        assert (p["side"], p["size"], p["avg"], p["lev"], p["tp"], p["ps"]) == ("Buy", "0.5", 3000.0, "20", "3300", "BOTH"), p
        assert abs(p["pct"] - 1.0) < 1e-9 and p["fee"] == 0.75
        q = Sub("Acc2", "k" * 20, "s" * 20, None).shape({"symbol": "ETHUSDT", "positionSide": "SHORT", "positionAmt": "-0.2",
                                                         "unrealizedProfit": "-6", "notional": "-606", "initialMargin": "60.6"})
        assert q["side"] == "Sell" and abs(q["avg"] - 3000.0) < 1e-6 and q["lev"] == "10" and q["idx"] == 2, q
        # lich su dong lenh dung lai tu cac lan khop
        tr = [{"orderId": 1, "side": "BUY", "qty": "0.5", "quoteQty": "1500", "realizedPnl": "0", "commission": "0.75",
               "commissionAsset": "USDT", "time": 1000, "positionSide": "BOTH", "id": 1},
              {"orderId": 2, "side": "SELL", "qty": "0.5", "quoteQty": "1650", "realizedPnl": "150", "commission": "0.825",
               "commissionAsset": "USDT", "time": 2000, "positionSide": "BOTH", "id": 2}]
        rec = closes_from_trades("Acc1", "ETHUSDT", tr)
        flat = [dict(t, realizedPnl="0") for t in tr]         # dong dung gia entry: PnL = 0 van phai nhan ra la lenh dong
        assert not closes_from_trades("Acc1", "ETHUSDT", flat) and len(closes_from_trades("Acc1", "ETHUSDT", flat, 0.0)) == 1
        assert len(rec) == 1 and rec[0]["orderId"] == "ETHUSDT:2" and rec[0]["side"] == "Sell", rec
        assert abs(rec[0]["cumEntryValue"] - 1500) < 1e-9 and abs(rec[0]["closedPnl"] - (150 - 0.825 - 0.75)) < 1e-9, rec
        assert reason_of({"clientOrderId": "bbb-c-ab"}) == "🤖 Tool" and reason_of({"clientOrderId": "x"}) == "✋ Đóng tay"
        assert reason_of({"clientOrderId": "x"}, "TAKE_PROFIT_MARKET") == "🏁 TP" and reason_of({"clientOrderId": "bbb-sl-1"}) == "💀 SL"
        assert reason_of({"clientOrderId": "autoclose-123"}) == "☠️ Thanh lý"
        assert reason_of({"clientOrderId": "y", "origType": "TRAILING_STOP_MARKET"}) == "🧵 Trailing Stop"
        assert trail_rate_ok(3) and trail_rate_ok(0.1) and not trail_rate_ok(25) and not trail_rate_ok(1.25)
        # man hinh: /status, nut bam, /per, /setting, /help, change log, anh
        clients[:] = [c]
        status.clear()
        status["Acc1"] = {"balance": 100.0, "positions": [p], "error": "", "t": time.time(), "equity": 115.0}
        prices.update(t=time.time(), map={"ETHUSDT": 3030.0})
        cfg.update(json.loads(json.dumps(DEFAULT_CFG)))
        assert "Long ETHUSDT x20" in status_text() and "ĐANG" not in status_text(), status_text()
        for v, _ in VIEWS:
            cfg["view"] = v
            assert any(b.get("type") == "table" for b in status_blocks()), v
        kb = live_kb()
        assert [r[0]["text"] for r in kb["inline_keyboard"]] == ["Close Order", "Trailing Stop", "Edit TP & SL", "Order Template"], kb
        for menu in ("close", "trail", "tpsl", "tp", "sl", "tpl"):
            live["menu"] = menu
            assert live_kb()["inline_keyboard"], menu
        live["menu"] = None
        assert cc_info("ETHUSDT")["total"] == 0.5 * 3030.0
        txt, blocks = history_view([("Acc1", rec)], reasons={"ETHUSDT:2": "🏁 TP"})
        assert "Long ETH" in txt and "+148.43" in txt, txt
        txt, blocks = per_view("d", [("Acc1", rec)], "24 giờ qua")
        assert "148.43" in txt, txt
        t_now = time.time()                             # /resetper: chi tinh tu moc reset
        bal_hist[:] = [(t_now - 600, 100.0), (t_now - 300, 100.2)]
        cfg["per_from"] = t_now - 650
        st_, ds_ = per_start("m")
        assert st_ == int((t_now - 650) * 1000) + time_offset and "reset" in ds_ and per_start("d")[0] == st_
        assert "+0.20" in per_reset_balance() and "từ reset" in chart_for("w")[1]
        assert "reset /per" in history_view([("Acc1", [])])[0] and "pr:undo" not in json.dumps(per_reset_ask()[1])
        cfg["per_resets"] = [{"from": 0, "t": t_now - 650, "backup": ""}]
        assert "pr:undo" in json.dumps(per_reset_ask()[1])
        cfg["per_from"], cfg["per_resets"] = 0, []
        assert "reset" not in per_start("m")[1] and not per_reset_balance()
        bal_hist.clear()
        assert setting_blocks()[1]["inline_keyboard"] and "WebSocket" in json.dumps(setting_blocks(), ensure_ascii=False)
        p_ = Account("T", "k" * 64, "s" * 64, transport).ws_params({"symbol": "BTCUSDT", "quantity": "0.001"})
        assert p_["apiKey"] == "k" * 64 and len(p_["signature"]) == 64 and "secret" not in json.dumps(p_)
        assert len(help_blocks()) == 2 and changelog_msg("x", changelog_since())[0]
        rows = [{"acc": "Acc1", "symbol": "ETHUSDT", "side": "Buy", "size": "0.5", "usd": 1500.0, "lev": "20", "entry": 3000.0,
                 "exit": 3300.0, "fee": 1.5, "pnl": 148.4, "pct": 9.9, "est": False, "ok": True, "err": ""}]
        assert "Acc1" in close_report(rows)[0]
        candles = [(1700000000 + i * 60, 3000 + i, 3005 + i, 2995 + i, 3002 + i) for i in range(60)]
        png = render_candles(candles, [("ENTRY", 3000.0, C_ENTRY)], "ETHUSDT 1M  LONG")
        assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 1000
        tg = chart_targets()[0]
        assert render_health(tg, 3030.0)[:4] == b"\x89PNG"
        assert "Debug" in debug_text()
    finally:
        instruments.clear(); instruments.update(saved[0])
        status.clear(); status.update(saved[1])
        clients[:] = saved[2]
        cfg.clear(); cfg.update(saved[3])
        live.clear(); live.update(saved[4])
        prices.clear(); prices.update(saved[5])
    assert hide_secrets("bot123456:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA") == "bot123456:***"
    print(f"selftest OK — BBB v{VERSION}")


async def set_commands():
    seen, cmds = set(), []
    for c, d in HELP_ITEMS:
        name = c.split()[0].lstrip("/")
        if name not in seen:
            seen.add(name)
            cmds.append({"command": name, "description": d[:250]})
    for _ in range(5):
        r = await bot_api("setMyCommands", _quiet=True, commands=cmds)
        if r.get("ok"):
            return
        await asyncio.sleep(10)


def note_version_change():
    """Khoi dong voi ban khac lan chay truoc (vd server tu cap nhat tu GitHub, khong qua /update)
    -> bot gui change log nhu sau /update. Ghi lai ban dang chay vao state.json (ran_version). Giong BabyBB 1.44.1."""
    ran = str(cfg.get("ran_version") or "")
    if not ran and os.path.isdir(os.path.join(REPO_DIR, ".git")):   # state cu chua co ran_version: ban truoc lan git reset gan nhat
        try:
            code, src, _ = _git("show", "ORIG_HEAD:bbb/app.py", timeout=15)
        except Exception:
            code, src = 1, ""
        m = re.search(r'^VERSION = "([^"]+)"', src, re.M) if not code else None
        ran = m.group(1) if m else ""
    if ran and ran != VERSION and not cfg.get("update_note"):
        if ver_key(ran) < ver_key(VERSION):
            cfg["update_note"] = f"⬆️ Đã cập nhật {ran} → {VERSION} (server tự cập nhật từ GitHub)"
        else:
            cfg["update_note"] = f"↩️ Bot đang chạy bản {VERSION} (lần trước chạy bản {ran})"
        log(cfg["update_note"])
    cfg["ran_version"] = VERSION
    try:
        save_cfg()
    except Exception as e:
        log(f"⚠️ Không ghi được {CONFIG_PATH}: {e}")


async def main():
    global store, transport, tg_http, DATA_DIR, CONFIG_PATH, BAL_LOG, PENDING
    conf = load_config()
    DATA_DIR = os.path.abspath(str(conf.data_dir))
    CONFIG_PATH = os.path.join(DATA_DIR, "state.json")
    BAL_LOG = os.path.join(DATA_DIR, "balance_log.csv")
    PENDING = os.path.join(DATA_DIR, "update_pending")
    os.makedirs(DATA_DIR, exist_ok=True)
    cfg.update(bot_token=conf.telegram_token, bot_owner_id=str(conf.owner_chat_id or ""), env=conf.env, running=True)
    load_cfg()
    note_version_change()
    transport = Transport(conf.futures_url, conf.sapi_url)
    tg_http = new_tg_http()
    if conf.owner_chat_id is None:
        log("⚙️ CHẾ ĐỘ CÀI ĐẶT: chưa có OWNER_CHAT_ID. Nhắn bất kỳ tin nào cho bot để biết chat ID, "
            "điền vào .env rồi khởi động lại.")
    else:
        store = KeyStore(conf.keystore_path, conf.secret_key)
    load_balance_log()
    rebuild_clients()
    await sync_time()
    try:
        n = await load_instruments()
        log(f"Đã tải {n} hợp đồng USDT perp (Binance {cfg['env']})")
    except Exception as e:
        log(f"Tải danh sách hợp đồng lỗi: {explain(e)}")
    log(f"BBB v{VERSION} đang chạy — Binance {cfg['env']}, {len(clients)} acc")
    for loop in (status_loop, bot_loop, tg_keepalive, send_update_note, clear_pending_later, live_loop, chart_loop,
                 close_watch_loop, plan_loop, price_loop, risk_loop, symcfg_loop, orphan_loop, lane_loop, ws_trade_loop, set_commands, pair_loop):
        spawn(loop())
    if cfg["bot_owner_id"] and not cfg.get("update_note"):
        send(cfg["bot_owner_id"], f"🤖 Bot v{VERSION} đã khởi động (Binance {cfg['env']}), {len(clients)} acc. /help để xem lệnh.")
    await asyncio.Event().wait()


def run():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if "--selftest" in sys.argv:
        selftest()
        return
    if sys.platform == "win32":
        try:
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        except Exception:
            pass
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except (ConfigError, KeyStoreError) as e:
        print(f"Lỗi cấu hình: {e}", file=sys.stderr, flush=True)
        sys.exit(1)
    except Exception as e:
        # Ban vua update bi loi luc khoi dong -> tu quay ve ban cu roi chay lai
        import traceback
        traceback.print_exc()
        if os.path.exists(PENDING):
            rollback(e)
        raise
