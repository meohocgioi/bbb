"""
BBB — Binance Multi-Sub Copy (USDⓈ-M Futures)
Bản Binance của BabyBB (meohocgioi/babybb, Bybit Multi-Sub Copy 1.41.0): cùng lệnh, cùng giao diện Telegram
(/status tự cập nhật, nút Close Order / Trailing Stop / Edit TP & SL / Order Template, /per, /setting, /update).
Khác BabyBB: API key của từng sub được thêm / thay / xoá ngay trong Telegram và lưu mã hoá; không có giao diện web;
không nghe lệnh từ kênh (/start, /stop).
"""
from __future__ import annotations

VERSION = "1.3.0"

# Lich su thay doi (moi nhat o tren)
CHANGELOG = [
    ("1.3.0", [
        "Lệnh mới /rename tên-cũ tên-mới (giống BabyBB 1.45.0, vd /rename Acc1 sub1): đổi tên 1 acc ở mọi nơi trong bot — kho key mã hoá, /keys, /checkkey, /status, /per (cả số liệu và Position History đã có), Order Template / Trailing đang chạy, TP/SL đã ghi cho Position History, Realized, báo cáo đóng lệnh",
        "Bot hỏi xác nhận bằng nút (hết hạn sau 10 phút). API key, position và lệnh trên Binance giữ nguyên",
    ]),
    ("1.2.1", [
        "Khi bot tự cập nhật từ GitHub trên server (không qua lệnh /update), bot báo \"⬆️ Đã cập nhật vX → vY\" kèm change log như sau /update, thay cho tin \"🤖 Bot đã khởi động\" (giống BabyBB 1.44.1)",
    ]),
    ("1.2.0", [
        "Lệnh mới /resetper (giống BabyBB 1.44.0): bắt đầu tính lại /per từ đầu (vd khi sang tháng mới). Sau khi reset, 1 day / This week / This Month / Position History chỉ tính các lệnh đóng sau mốc reset, và biểu đồ balance vẽ lại từ mốc đó",
        "Bot hỏi xác nhận trước khi reset (nút hết hạn sau 10 phút). Không xoá gì: lịch sử lệnh vẫn trên Binance, balance_log.csv được sao lưu thành balance_log-ngày-giờ.csv, và /resetper → ↩️ quay về mốc cũ bất cứ lúc nào",
        "Sau khi reset, chân bảng /per ghi thêm balance TB mỗi acc lúc reset → bây giờ (lời / lỗ tính bằng USDT và %)",
    ]),
    ("1.1.1", [
        "Sửa lỗi: bot vừa khởi động lại (vd. sau /update) mà trong 3 phút có lệnh đóng ngoài bot, bot báo lại cả lệnh TP / SL đã báo trước lúc khởi động lại và cộng Realized 2 lần. Giờ chỉ báo lệnh đóng sau lúc bot chạy",
        "Đã thử trên Binance demo: đóng hết position bằng tay trên app Binance thì Binance tự huỷ TP / SL của bot, còn Trailing Stop thì bot tự gỡ trong vài giây; bot báo ✋ Đóng tay kèm PnL, /status hết position",
    ]),
    ("1.1.0", [
        "Lệnh mới /buyb, /sellb, /closeb (b = both): gõ ở BBB hoặc BabyBB đều chạy cùng lúc ở CẢ 2 bot (Binance và Bybit). Cú pháp y như /buy, /sell, /close: /buyb btc 500 5 1, /sellb eth 1000 10 2, /closeb, /closeb btc. /buy, /sell, /close vẫn chỉ chạy ở bot nơi gõ",
        "Mỗi bot báo kết quả trong chat của chính nó; bot nơi gõ lệnh báo thêm kết quả bên bot kia (hoặc lý do bot kia không chạy). Lệnh /buyb, /sellb thiếu hoặc sai thì không chạy ở bot nào",
        "Coin có tên khác nhau giữa 2 sàn (vd Binance 1000SHIB / Bybit SHIB1000) được tự đổi đúng tên. Bot demo chỉ nối với bot demo, bot thật chỉ nối với bot thật",
        "Chỉ bật khi 2 bot chạy trên cùng 1 server và được cài PAIR_LISTEN / PAIR_PEER / PAIR_SECRET trong .env",
        "Coin có trên Binance nhưng sàn chưa cho giao dịch (vd TRUTH trên Binance Demo đang ở trạng thái PENDING_TRADING dù mainnet đã có): bot báo rõ như vậy thay vì báo 'không tìm thấy hợp đồng'",
        "Sửa lỗi: trên Binance Demo, tin vào lệnh ghi size ~0.00 USDT (Binance Demo không trả giá khớp). Giờ ghi đúng size đã vào",
    ]),
    ("1.0.1", [
        "Sửa lỗi (giống BabyBB 1.42.0): sau khi tool tự đóng lệnh, đôi khi bot gửi thêm 1 tin báo đóng trùng với tiêu đề chỉ có dấu ? (Binance chưa kịp ghi lịch sử lệnh). Giờ tool chờ Binance tới 20 giây để nhận ra đó là lệnh do chính tool đóng và không báo trùng, Realized không bị cộng 2 lần. Nếu hết 20 giây vẫn chưa có lý do, tiêu đề ghi rõ ❔ Chưa rõ lý do",
        "/update không bao giờ lùi về bản cũ hơn bản đang chạy (vẫn lấy đúng nhánh đang chạy như trước)",
    ]),
    ("1.0.0", [
        "Làm đủ như BabyBB 1.41.0, cho Binance USDⓈ-M Futures.",
        "/status: tin tự cập nhật liên tục, kèm chart nến 1m / Health Bar, gom position theo coin, bấm \"N acc\" để xem từng acc.",
        "Nút dưới /status: Close Order (10 / 30 / 50 / 70 / 100% và Close Custom Size theo USDT), Trailing Stop, "
        "Edit TP & SL (1 / 3 / 5 / 7 / 10% hoặc gõ TP SL tuỳ ý), Order Template (TP v1, TP v2, Part-TP v1).",
        "/per: Performance 1 day / This week / This Month + Position History (lý do đóng: TP, SL, Trailing, đóng tay, thanh lý), "
        "kèm biểu đồ balance.",
        "/setting: kiểu hiển thị /status và nhịp tự cập nhật. /debug: thông tin để dò lỗi.",
        "/update: tự tải bản mới từ GitHub, chạy thử, khởi động lại và gửi change log; bản mới lỗi lúc khởi động thì tự quay về bản cũ.",
        "Bot tự báo khi position bị đóng bởi TP / SL / Trailing / thanh lý / đóng tay trên Binance, kèm phí và PnL.",
        "Lệnh size quá nhỏ: có nút Open Minimum Order. Vào lệnh xong bot gửi luôn bảng /status.",
        "Vào lệnh chắc như BabyBB 1.39.x: Binance quá tải / quá tốc độ / lỗi 5xx → tự gửi lại; mất mạng hoặc Binance báo "
        "\"không rõ trạng thái\" → hỏi lại theo mã lệnh trước khi làm gì tiếp (không bao giờ vào gấp đôi) và báo lại kết quả thật; "
        "khớp thiếu → tự gửi bù tối đa 2 lần; thiếu ký quỹ → nâng đòn bẩy rồi giảm dần size (8 lượt); vượt bậc đòn bẩy → "
        "tự hạ đòn bẩy rồi gửi lại; vượt khối lượng tối đa 1 lệnh → chia nhỏ hơn.",
        "/lev auto: đòn bẩy đang đặt trên Binance đã đủ thì giữ nguyên, không đổi (lệnh nhanh hơn). Bot đọc chế độ ký quỹ + "
        "đòn bẩy từng coin trên Binance 10 phút / lần; /lev max báo coin nào đang để Isolated.",
        "/setting → ⚡ Gửi lệnh qua WebSocket (mặc định Tắt): lệnh đi trên kết nối WebSocket API của Binance luôn mở sẵn; "
        "trục trặc thì tự đi đường thường. Bot giữ sẵn kết nối tới Binance 8 giây / lần; /debug ghi tốc độ mạng tới Binance.",
        "Bot ghi log mọi lệnh nhận được và lý do Binance từ chối (không bao giờ ghi API key).",
        "Hỗ trợ Binance Demo Trading (BINANCE_ENV=demo) để thử bằng tiền ảo.",
    ]),
    ("0.3.0", ["Lệnh /buy, /sell, /buyall, /sellall gõ thiếu: bot nói rõ thiếu gì, có nút để điền; không bao giờ tự đoán.",
               "/close <coin> chỉ đóng coin đó."]),
    ("0.2.0", ["Bỏ /channel, /unit và việc nghe lệnh từ kênh."]),
    ("0.1.0", ["Bản đầu: /buy, /sell, /buyall, /sellall, /close, /status, /lev; thêm / thay / xoá API key qua Telegram, lưu mã hoá."]),
]

import asyncio, json, struct, zlib, math, os, re, subprocess, sys, time
from collections import deque
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

import httpx

from . import signals
from .binance import NET_ERR, Account, BinanceError, Transport
from .config import ConfigError, load_config
from .keystore import NAME_RE, KeyStore, KeyStoreError
from .signals import (BOT_MAX_AGE, COIN_TOK, FILL_TTL, PLAIN_NUM, coin_cands, fill_apply, fill_cancel, fill_example, fill_format,
                      fill_line, fill_names, fill_title, group_note, group_reads, near_names, order_tok, order_why,
                      parse_order, read_num)
from .trading import (FEE_RESERVE, ID_PREFIX, RISK_ROOM, SAFETY, WORKING_TYPE, Unsure, explain, max_lev_for, new_id,
                      plan_size, tpsl_prices, wait_filled)
from .trading import split_qty as split_parts

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(PKG_DIR)             # thu muc git cua bot (de /update)
DATA_DIR = os.path.join(REPO_DIR, "data")       # dat lai theo DATA_DIR trong .env luc khoi dong
CONFIG_PATH = os.path.join(DATA_DIR, "state.json")
BAL_LOG = os.path.join(DATA_DIR, "balance_log.csv")
PENDING = os.path.join(DATA_DIR, "update_pending")   # danh dau "vua update, chua chay on dinh"
RESTART_CODE = 42
TG_API = "https://api.telegram.org"
SAFETY = 0.95          # chi dung 95% so du de tinh don bay (chua phi)
DEFAULT_MAXLEV = 20    # chua co bang bac don bay cua coin -> tam coi max la x20
TRAIL_NATIVE_MAX = 20  # Binance nhan callbackRate cua Trailing Stop tu 0.1 den 20 (%)
TRAIL_NATIVE_MIN = 0.1

DEFAULT_CFG = {
    "env": "mainnet",
    "update_note": "",              # tin bao se gui qua bot sau khi khoi dong lai
    "realized": {"pnl": 0.0, "fee": 0.0, "n": 0},   # PnL da chot cua dot position hien tai
    "live_msg": None,               # [chat, message_id, rich] cua tin /status dang tu cap nhat
    "widgets": True,                # True = bot gui Rich Message (bang bieu), False = chu thuong
    "allin_lev": "",                # don bay /lev cho moi lenh: "" chua dat | so | "max"
    "bot_token": "", "bot_owner_id": "",   # lay tu .env luc chay, KHONG ghi ra state.json
    "refresh": 3,                   # giay / lan sua /status trong 1 gio dau sau khi mo lenh
    "refresh_slow": 10,             # giay / lan sua /status sau do
    "plans": {},                    # Order Template dang chay: {"Acc1:EVAAUSDT": {...}} (nho lai khi khoi dong lai)
    "view": "hb2",                  # kieu hien thi /status: c1 (chart 1m) / hb (Bar v1 anh) / hb2 (Bar v2) / hb3 (Bar v3)
    "running": True,
}
NO_SAVE = ("bot_token", "bot_owner_id", "env", "running")

cfg = dict(DEFAULT_CFG)
logs = deque(maxlen=300)
status = {}            # name -> {balance, positions:[...], error}
instruments = {}       # symbol -> {step, min, maxmkt, tick, maxlev, minval, base}
clients = []           # list[Sub]
store = None           # KeyStore: API key cua cac sub, da ma hoa
transport = None       # ket noi toi Binance (dung chung)
tg_http = None         # ket noi toi Telegram
order_ack = {"t": 0.0}  # luc Binance tra loi lenh cuoi cung cua lan vao lenh gan nhat
order_stat = {}        # lan vao lenh gan nhat: {"t", "sym", "rt": [ms tung lan gui]}
time_offset = 0        # ms lech gio so voi Binance
prices = {"t": 0.0, "map": {}}   # gia moi nhat cua tat ca hop dong (cap nhat moi giay)
lev_cache = {}                   # (ten acc, symbol) -> don bay da dat tren Binance
risk_tiers = {}                  # symbol -> [(don bay toi da, gia tri position toi da)] — bac don bay cua Binance, bac cao nhat dung dau
RISK_ROOM = 0.98
PRICE_MAX_AGE = 4
busy = {"n": 0}
resolve_err = {"msg": ""}      # lan tim hop dong gan nhat khong hoi duoc Binance (loi mang) -> bao dung nguyen nhan
_secrets = []                  # cac chuoi khong bao gio duoc ghi ra log


def hide_secrets(text):
    """Khong bao gio ghi token bot / API key ra log (loi mang co the chua ca URL kem token)."""
    text = str(text)
    try:
        tok = str(cfg.get("bot_token") or "")
        if len(tok) > 10:
            text = text.replace(tok, tok.split(":")[0] + ":***")
        for v in _secrets:
            if len(v) > 6:
                text = text.replace(v, "***")
    except Exception:
        pass
    text = re.sub(r"(bot\d+:)[A-Za-z0-9_-]{20,}", r"\1***", text)
    # chuoi dai giong API key / secret (Binance: 64 ky tu) -> khong bao gio ghi ra, ke ca khi go nham ngoai /addkey
    return LOOKS_SECRET.sub(lambda m_: m_.group(0)[:4] + "***", text)


LOOKS_SECRET = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9]{48,}(?![A-Za-z0-9])")


def looks_like_key(text):
    """Tin chi gom 1 (hoac 2, kieu key=secret cua BabyBB) chuoi dai giong API key / secret."""
    t = (text or "").strip()
    return bool(t) and " " not in t and all(LOOKS_SECRET.fullmatch(x) for x in t.split("=") if x) and len(t) >= 48


def log(msg):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {hide_secrets(msg)}"
    logs.appendleft(line)
    try:
        print(line, flush=True)
    except Exception:
        pass


def load_cfg():
    """Cai dat + trang thai (state.json). Token bot, chat ID chu bot va API key KHONG nam trong file nay."""
    keep = {k: cfg.get(k) for k in NO_SAVE}
    cfg.clear()
    cfg.update(json.loads(json.dumps(DEFAULT_CFG)))
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if "lev" in saved and "allin_lev" not in saved:     # state.json cua ban 0.x
                saved["allin_lev"] = saved.get("lev") or ""
            for k in ("lev", "channel", "unit", "running_since") + NO_SAVE:
                saved.pop(k, None)
            cfg.update(saved)
        except Exception as e:
            log(f"Lỗi đọc state.json: {e}")
    cfg.update({k: v for k, v in keep.items() if v is not None})
    for k, v in (cfg.get("lev_known") or {}).items():      # don bay da biet tu cac lan chay truoc
        try:
            n_, sym_ = k.split("|", 1)
            lev_cache[(n_, sym_)] = float(v)
        except Exception:
            pass


def save_cfg():
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in cfg.items() if k not in NO_SAVE}, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG_PATH)


HELP_ITEMS = [
    ("/status", "Xem position, phí và PnL từng acc — tin tự cập nhật liên tục, kèm chart nến 1m khi có position"),
    ("/per", "Performance của các acc: 1 day / This week / This Month, và Position History"),
    ("/resetper", "Reset /per: tính lại PnL và vẽ lại biểu đồ balance từ bây giờ (vd sang tháng mới). Có hỏi xác nhận, không xoá dữ liệu cũ, quay lại được"),
    ("/buy #coin size tp sl", "Mở Long ngay trên tất cả acc. size = USDT, tp/sl = % so với entry. Vd: /buy #eth 1000 10 2. Coin tên toàn số phải có #: /buy #4 1000 10 2"),
    ("/sell #coin size tp sl", "Mở Short ngay trên tất cả acc (ngược với /buy). TP khi giá giảm tp%, SL khi giá tăng sl%. Vd: /sell #eth 1000 10 2"),
    ("/buyall #coin tp sl", "Mở Long toàn bộ vốn mỗi acc với đòn bẩy max của coin — size lớn nhất có thể. Vd: /buyall #evaa 10 2"),
    ("/sellall #coin tp sl", "Mở Short toàn bộ vốn mỗi acc với đòn bẩy max của coin (ngược với /buyall). Vd: /sellall #evaa 10 2"),
    ("/lev auto", "Bot tự chọn đòn bẩy thấp nhất vừa đủ để vào đúng size (khuyên dùng)"),
    ("/lev N", "Đặt đòn bẩy cố định cho /buy, /sell. Vd: /lev 10 — hoặc /lev max = max của coin"),
    ("/close", "Market close toàn bộ position, báo phí và PnL. /close #btc = chỉ đóng BTC"),
    ("/buyb #coin size tp sl", "Như /buy nhưng chạy ở CẢ 2 bot BBB (Binance) và BabyBB (Bybit) cùng lúc. Vd: /buyb #btc 500 5 1"),
    ("/sellb #coin size tp sl", "Như /sell nhưng chạy ở cả 2 bot. Vd: /sellb #eth 1000 10 2"),
    ("/closeb", "Như /close nhưng đóng ở cả 2 bot. /closeb #btc = chỉ đóng BTC ở cả 2 bot"),
    ("/keys", "Danh sách sub account đã lưu (API key được che)"),
    ("/addkey tên", "Thêm API key của 1 sub account (bỏ trống tên: bot tự đặt Acc1, Acc2…)"),
    ("/setkey tên", "Thay API key của 1 acc đã có"),
    ("/delkey tên", "Xoá 1 acc khỏi bot"),
    ("/rename cũ mới", "Đổi tên 1 acc ở mọi nơi trong bot (/keys, /status, /per, Position History, Order Template…). Vd: /rename Acc1 sub1. Có hỏi xác nhận, API key giữ nguyên"),
    ("/checkkey tên", "Kiểm tra quyền của key, số dư Futures, position mode (bỏ trống tên = tất cả)"),
    ("/update", "Cập nhật bot lên bản mới nhất và gửi change log"),
    ("/setting", "Cài đặt: kiểu hiển thị /status (1m 📊 / Bar v1 / v2 / v3) và nhịp tự cập nhật /status"),
    ("/help", "Hiện danh sách lệnh này"),
]


def ver_key(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except Exception:
        return (0,)


def changelog_since(old=None, limit=6):
    """Cac ban moi hon `old` (old=None -> chi ban hien tai)."""
    if old is None:
        return CHANGELOG[:1]
    return [e for e in CHANGELOG if ver_key(old) < ver_key(e[0]) <= ver_key(VERSION)][:limit] or CHANGELOG[:1]


def changelog_msg(title, entries):
    """-> (ban chu, blocks rich message)"""
    T = [title] + [f"v{v}\n" + "\n".join(f"  • {c}" for c in ch) for v, ch in entries]
    blocks = [r_head(title),
              r_table(["Bản", "Thay đổi"], [[B(f"v{v}"), "\n".join(f"• {c}" for c in ch)] for v, ch in entries])]
    return "\n".join(T), blocks


# ----------------------------------------------------------------------------
# So hoc
# ----------------------------------------------------------------------------
def D(x):
    return Decimal(str(x))


def fmt(d):
    s = format(d, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def floor_step(x, step):
    return (D(x) // step) * step


def round_tick(x, tick):
    return (D(x) / tick).quantize(Decimal(1), rounding=ROUND_HALF_UP) * tick


# ----------------------------------------------------------------------------
# Vao lenh
# ----------------------------------------------------------------------------
def lev_know(name, symbol, lev):
    """Ghi nho don bay dang dat tren Binance (luu ca vao config de khoi dong lai van biet)."""
    lev = float(lev)
    if lev_cache.get((name, symbol)) != lev:
        lev_cache[(name, symbol)] = lev
        cfg.setdefault("lev_known", {})[f"{name}|{symbol}"] = lev
        try:
            save_cfg()
        except Exception:
            pass


fill_notes = {"lines": [], "task": None}


def fill_note(line):
    """Bao ve Telegram chuyen khop thieu / gui bu / TP-SL: gom cac dong cua nhieu acc thanh 1 tin (gui sau 1.5 giay)."""
    log(line)
    fill_notes["lines"].append(line)

    async def flush():
        await asyncio.sleep(1.5)
        lines, fill_notes["lines"], fill_notes["task"] = fill_notes["lines"], [], None
        if lines:
            await notify("\n".join(lines))
    if fill_notes["task"] is None:
        fill_notes["task"] = asyncio.create_task(flush())


CC_TTL = 300                  # cho nhap size trong 5 phut


def cc_info(symbol=None):
    """Position dang mo cua 1 coin (mac dinh coin lon nhat) tren cac acc -> dict de dong theo size USDT, hoac None."""
    tgs = chart_targets()
    tg = next((t for t in tgs if t["symbol"] == symbol), None) if symbol else (tgs[0] if tgs else None)
    if not tg:
        return None
    sym, ins = tg["symbol"], instruments.get(tg["symbol"])
    if not ins:
        return None
    price = cur_price(tg)
    subs = []
    for c in clients:
        for p in (status.get(c.name) or {}).get("positions") or []:
            if p["symbol"] == sym:
                subs.append({"c": c, "qty": D(str(p["size"])), "usd": float(p["size"]) * price})
    if not subs:
        return None
    # so luong nho nhat 1 acc dong duoc: theo min so luong VA gia tri lenh toi thieu cua san (+3% gia chay)
    need = max(ins["min"], D(str(ins.get("minval", 0) or 0)) * D("1.03") / D(str(price)))
    unit = (need / ins["step"]).to_integral_value(rounding="ROUND_CEILING") * ins["step"]
    min_total = math.ceil(float(unit) * price * len(subs) * 1.02 * 100) / 100
    return {"symbol": sym, "side": tg["side"], "price": price, "subs": subs, "ins": ins, "unit": unit,
            "total": sum(x["usd"] for x in subs), "min": min_total}


def cc_plan(info, amount):
    """Chia deu amount USDT cho cac acc; acc nao position nho hon phan cua minh thi dong het,
    phan con thieu chia tiep cho cac acc con lai. -> {ten acc: so luong coin}"""
    left, todo, plan = amount, sorted(info["subs"], key=lambda x: x["usd"]), {}
    step = info["ins"]["step"]
    for i, x in enumerate(todo):
        share = left / (len(todo) - i)
        take = min(share, x["usd"])
        left -= take
        if take >= x["usd"] * 0.995:
            q = x["qty"]                                         # dong het position cua acc nay
        else:
            q = floor_step(D(str(take)) / D(str(info["price"])), step)
        if q >= info["unit"] or q == x["qty"]:       # dong het position luon duoc phep
            plan[x["c"].name] = q
    return plan


def prompt_blocks(title, info, how, note=None, warn=None, how_head=("Gõ", "Kết quả")):
    """Mau chung cho moi tin hoi (Close Custom Size / Custom TP-SL / Trailing Stop):
    tieu de · canh bao · bang thong tin · bang Cach go (o mau code) · ghi chu nho."""
    blocks = [r_head(title)]
    if warn:
        blocks.append(r_par([B("⚠️ " + warn.lstrip("⚠️ "))]))
    blocks.append(r_table(["", ""], info, [None, "right"], show_header=False))
    blocks.append(r_table(list(how_head), [[K(r[0])] + list(r[1:]) for r in how]))
    if note:
        blocks.append(r_foot(note))
    return blocks


def cc_prompt_blocks(info, warn=None):
    coin = coin_of(info["symbol"])
    R = [["Position", B(f"{side_vn(info['side'])} {coin}")],
         ["Total Size", B(f"{info['total']:.2f} USDT")],
         ["Tối thiểu", f"{info['min']:.2f} USDT"]]
    half = max(math.ceil(info["min"]), int(info["total"] / 2))
    how = [[f"{half}", f"Đóng {half} USDT"], [f"{info['total']:.0f}", "Đóng hết"]]
    return prompt_blocks("✂️ Close Custom Size", R, how, "Số USDT muốn đóng, tool chia đều cho các acc.", warn)


async def cc_ask(chat, warn=None, min_btn=False, symbol=None):
    """Gui bang mini + o nhap size (force reply)."""
    fill_drop(chat)                        # dang dien do 1 lenh vao -> huy: tu gio so go vao la size DONG
    info = cc_info(symbol or (live.get("cc") or {}).get("symbol"))
    if not info:
        live.pop("cc", None)
        return send(chat, "Không có position nào đang mở.")
    text = (("⚠️ " + warn + "\n") if warn else "") + \
           f"✂️ Close Custom Size — {side_vn(info['side'])} {coin_of(info['symbol'])}\n" \
           f"Total Size: {info['total']:.2f} USDT (tối thiểu {info['min']:.2f})\nEnter size to close (USDT):"
    kb = {"force_reply": True, "input_field_placeholder": f"Size USDT muốn đóng (≤ {info['total']:.0f})"}
    if min_btn:
        kb = {"inline_keyboard": [[{"text": f"Close Minimum (~{info['min']:.2f} USDT)", "callback_data": "ccm"}]]}
    mid, _ = await _send_rich(chat, text, cc_prompt_blocks(info, warn and "⚠️ " + warn), kb)
    live["cc"] = {"t": time.time(), "mid": mid, "symbol": info["symbol"]}
    track_new("cc", chat, mid)                 # xoa tin hoi cu
    if min_btn:                          # van cho go lai so khac: them 1 tin hoi co o nhap
        m2, _ = await _send(chat, "Hoặc gõ size khác (USDT):", {"force_reply": True,
                                                                 "input_field_placeholder": f"≥ {info['min']:.2f}"})
        live["cc"]["mid2"] = m2
        track_add("cc", chat, m2)


async def cc_close(chat, amount):
    """Dong amount USDT (chia deu cac acc) cua position dang mo."""
    info = cc_info((live.get("cc") or {}).get("symbol"))
    if not info:
        live.pop("cc", None)
        return send(chat, "Không có position nào đang mở.")
    if amount > info["total"] * 1.001 + 0.01:
        return await cc_ask(chat, f"{amount:g} USDT lớn hơn tổng position ({info['total']:.2f} USDT). Nhập lại size nhỏ hơn.")
    if amount < info["min"]:
        return await cc_ask(chat, f"{amount:g} USDT quá nhỏ: mỗi acc phải đóng ít nhất ~{float(info['unit']) * info['price']:.2f} USDT (mức tối thiểu của sàn), "
                                  f"tổng cộng tối thiểu {info['min']:.2f} USDT.", min_btn=True)
    live.pop("cc", None)
    if amount >= info["total"] * 0.995:
        plan = {x["c"].name: x["qty"] for x in info["subs"]}       # gan bang tong -> dong het
    else:
        plan = cc_plan(info, amount)
    log(f"✂️ Close Custom Size {amount:g} USDT {info['symbol']}: " + ", ".join(f"{k} {fmt(v)}" for k, v in plan.items()))
    busy["n"] += 1
    ack, t0 = [], time.time()
    try:
        res = await asyncio.gather(*(close_one(c, plan={info["symbol"]: plan[c.name]}, ack=ack)
                                     for c in clients if c.name in plan))
    finally:
        busy["n"] -= 1
    rows = [x for sub in res for x in sub]
    add_realized(rows)
    done = sum(float(x.get("size") or 0) * info["price"] for x in rows if x.get("ok"))   # theo gia hien tai
    closed = {}
    for x in rows:
        if x.get("ok"):
            closed[x["acc"]] = closed.get(x["acc"], 0) + float(x.get("size") or 0) * info["price"]
    remain = {y["c"].name: max(0.0, y["usd"] - closed.get(y["c"].name, 0)) for y in info["subs"]}
    left = sum(remain.values())
    title = (f"✂️ Đã đóng ~{done:.2f} USDT {coin_of(info['symbol'])} — còn lại ~{left:.2f} USDT"
             if left > 0.01 else f"✂️ Đã đóng hết ~{done:.2f} USDT {coin_of(info['symbol'])}") + ack_ms(ack, t0)
    await _send_rich(chat, *close_report(rows, title=title, remain=remain if left > 0.01 else None))
    try:                                   # gui bang /status moi ngay ben duoi de thay position con lai
        await asyncio.sleep(0.6)
        await asyncio.gather(*(refresh_one(c) for c in clients))
        await start_live(chat)
    except Exception as e:
        log(f"⚠️ Không gửi được bảng /status sau khi đóng: {type(e).__name__}: {str(e)[:100]}")


VIEW_DESC = {"c1": "chart nến 1 phút (ảnh)", "hb": "thanh có đầu lâu / cờ (ảnh)",
             "hb2": "ô màu 10 ô (chữ)", "hb3": "thanh 20 ô █░ (chữ)"}


def setting_blocks(note=None, page=None):
    """/setting: bang tom tat + nut thuong (inline keyboard) duoi tin. Moi muc 1 nut rieng, bam vao moi hien lua chon."""
    cur, view = refresh_s(), live_view()
    blocks = [r_head("⚙️ Setting"),
              r_table(["Mục", "Đang chọn"],
                      [["Hiển thị /status", B(f"{dict(VIEWS)[view]}")],
                       ["Tự cập nhật 1 giờ đầu sau khi mở lệnh", B(f"{cur}s / lần")],
                       ["Tự cập nhật sau 1 giờ", B(f"{slow_s()}s / lần")],
                       ["Gửi lệnh qua WebSocket", B("Bật" if ws_on() else "Tắt")]], [None, "right"])]
    if page == "view":
        blocks.append(r_par("Chọn kiểu hiển thị bảng /status:\n" +
                            "\n".join(f"• {t}: {VIEW_DESC[k]}" for k, t in VIEWS)))
        rows = [[{"text": ("✅ " if view == k else "") + f"{t} — {VIEW_DESC[k]}", "callback_data": f"v:{k}"}] for k, t in VIEWS]
    elif page == "rf":
        blocks.append(r_par("Nhịp tự sửa /status (Bar, chart 1m) trong 1 giờ đầu sau khi mở lệnh thành công (/buy, /sell…). "
                            "Sau 1 giờ tự chuyển sang nhịp chậm; không còn position thì không tự sửa.\n"
                            "⚠️ 1s sát mức Telegram cho phép: khi Telegram giới hạn, tin đứng yên một lúc rồi tool tự sửa chậm lại "
                            "(15s trở lên) trong 1 tiếng — dòng Last Update sẽ ghi rõ. Ảnh (1m, Bar v1) vẽ lại nhanh nhất 3s/lần."))
        rows = [[{"text": ("✅ " if cur == v else "") + f"{v}s", "callback_data": f"rf:{v}"} for v in REFRESH_CHOICES]]
    elif page == "slow":
        blocks.append(r_par("Nhịp tự sửa /status sau 1 giờ kể từ lần mở lệnh gần nhất. Chậm hơn = ít bị Telegram khoá bot hơn khi giữ lệnh lâu."))
        rows = [[{"text": ("✅ " if slow_s() == v else "") + f"{v}s", "callback_data": f"rs:{v}"} for v in SLOW_CHOICES]]
    elif page == "ws":
        blocks.append(r_par("Bật: lệnh vào / đóng đi trên 1 kết nối cố định tới Binance (WebSocket), luôn mở sẵn cho từng acc — "
                            "để tốc độ đều hơn. Kết nối trục trặc thì tool tự gửi bằng đường thường với cùng mã lệnh (không vào trùng). "
                            "Tắt: mọi lệnh đi đường thường như trước. Demo Trading không dùng được WebSocket."))
        rows = [[{"text": ("✅ " if ws_on() else "") + "Bật", "callback_data": "wsx:1"},
                 {"text": ("✅ " if not ws_on() else "") + "Tắt", "callback_data": "wsx:0"}]]
    else:
        rows = [[{"text": f"⚡ Gửi lệnh qua WebSocket: {'Bật' if ws_on() else 'Tắt'}", "callback_data": "st:ws"}],
                [{"text": f"🖥 Hiển thị /status: {dict(VIEWS)[view]}", "callback_data": "st:view"}],
                [{"text": f"⏱ 1 giờ đầu sau khi mở lệnh: {cur}s", "callback_data": "st:rf"}],
                [{"text": f"🐢 Sau 1 giờ: {slow_s()}s", "callback_data": "st:slow"}]]
    if page:
        rows.append([{"text": "⬅️ Quay lại", "callback_data": "st:"}])
    if note:
        blocks.append(r_par(note))
    blocks.append(r_foot(f"Last Update: {datetime.now().strftime('%H:%M:%S')}"))
    return blocks, {"inline_keyboard": rows}


async def setting_show(chat, mid, note=None, page=None):
    blocks, kb = setting_blocks(note, page)
    return await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid,
                         rich_message={"blocks": blocks}, reply_markup=kb)


async def setting_send(chat, umid=None):
    blocks, kb = setting_blocks()
    mid, _ = await _send_rich(chat, f"⚙️ Setting\n/status: {refresh_s()}s/lần trong 1 giờ đầu, sau đó {slow_s()}s/lần", blocks, kb)
    track_new("setting", chat, mid, umid)


# ===== Order Template: dat TP / SL rieng tung acc, chot loi tung phan =====
SL_BASE = 2.0                                   # SL mac dinh: cach entry 2% (phia lo)


TP_V1 = [(3, -2), (5, -2), (7, -2), (10, -2), (12, -2)]      # (TP %, SL %) theo thu tu Acc1..Acc5


TP_V2 = [(3, -2), (5, 0), (7, 2), (10, 5), (12, 7)]          # SL duong = SL loi (dat khi gia da vuot qua)


PTP_STEPS = [(3, 0.30, -2), (5, 0.30, 0), (7, 0.50, 2), (10, 0.70, 5), (15, 1.00, None)]   # (moc %, chot % size con lai, SL moi %)


TEMPLATES = {"v1": ("🧑🏻‍🤝‍🧑🏻TP v1", "TP 3/5/7/10/12% · SL −2%"),
             "v2": ("🧑🏻‍🤝‍🧑🏻TP v2", "TP 3/5/7/10/12% · SL −2/0/+2/+5/+7%"),
             "p1": ("Part-TP v1", "chốt dần 3·5·7·10·15%")}


PLAN_LIVE_PAD = 0.002                           # SL loi chi dat khi gia da vuot muc SL them 0.2% (Binance moi nhan)


def lvl(entry, side, pct):
    """Gia cach entry pct% theo huong co loi (+) / lo (-) cua position."""
    d = 1 if side == "Buy" else -1
    return entry * (1 + d * pct / 100)


def acc_positions(sym):
    """[(client, position)] cua 1 coin tren cac acc, theo thu tu Acc1..AccN."""
    out = []
    for c in clients:
        for p in (status.get(c.name) or {}).get("positions") or []:
            if p["symbol"] == sym:
                out.append((c, p))
    return out


def sl_valid(side, sl, price):
    """Binance chi nhan SL Long thap hon gia hien tai, SL Short cao hon gia hien tai."""
    return sl < price * (1 - PLAN_LIVE_PAD) if side == "Buy" else sl > price * (1 + PLAN_LIVE_PAD)


def template_info_blocks():
    """Bang mo ta 3 template de de nho (gui kem khi mo nut Order Template)."""
    acc = lambda i: f"Acc{i + 1}"
    v1 = [[B(acc(i)), f"{tp:+g}%", pct_lbl(sl)] for i, (tp, sl) in enumerate(TP_V1)]
    v2 = [[B(acc(i)), f"{tp:+g}%", pct_lbl(sl)] for i, (tp, sl) in enumerate(TP_V2)]
    p1 = [[B(f"+{t:g}%"), "toàn bộ phần còn lại" if f >= 1 else f"{int(f * 100)}% phần còn lại",
           "—" if sl is None else ("giữ −2%" if sl == -2 else pct_lbl(sl))] for t, f, sl in PTP_STEPS]
    return [r_head("📋 Order Template"),
            r_par("TP / SL tính từ entry của TỪNG acc. Lệnh Short tự đảo chiều."),
            r_head("🧑🏻‍🤝‍🧑🏻 TP v1", 4), r_table(["Acc", "TP", "SL"], v1, [None, "right", "right"]),
            r_head("🧑🏻‍🤝‍🧑🏻 TP v2", 4), r_table(["Acc", "TP", "SL"], v2, [None, "right", "right"]),
            r_par("SL lời (= entry / +2 / +5 / +7%) chưa đặt được vì giá chưa tới: tạm để −2%, tool tự dời lên khi giá vượt qua."),
            r_head("Part-TP v1", 4), r_table(["Giá đạt", "Chốt", "SL dời về"], p1, [None, None, "right"]),
            r_par("Gỡ TP trên sàn, đặt SL −2%; tool tự chốt từng mốc (máy phải bật). Mốc đã bị giá vượt qua khi bấm sẽ được hỏi xác nhận trước.")]


def tpl_kb(sym):
    rows = [[{"text": label, "callback_data": f"tpl:{k}"}] for k, (label, _) in TEMPLATES.items()]
    if any(pl.get("sym") == sym and pl.get("type") != "trail" for pl in (cfg.get("plans") or {}).values()):
        rows.append([{"text": "✖ Huỷ template đang chạy", "callback_data": "tpl:x"}])
    rows.append([{"text": "⬅️ Đóng", "callback_data": "tplclose"}])
    return {"inline_keyboard": rows}


async def tpl_info_show(chat, on):
    """Mo Order Template: gui bang mo ta (o tren) kem cac nut template (o duoi). on=False: xoa tin do."""
    sym = sel_sym() if on else None
    if on and sym:
        blocks = template_info_blocks()
        blocks[0] = r_head(f"📋 Order Template — {coin_of(sym)}")
        mid, _ = await _send_rich(chat, f"📋 Order Template — {coin_of(sym)}: TP v1 / TP v2 / Part-TP v1", blocks, tpl_kb(sym))
        track_new("tpl_info", chat, mid)
    else:
        track_new("tpl_info", chat)            # dong menu / chua chon coin -> xoa bang mo ta


def template_hits(k, sym):
    """Nhung gi se KHOP NGAY neu kich hoat template luc nay. -> [dong canh bao]"""
    pos = acc_positions(sym)
    if not pos:
        return []
    px = cur_price({"symbol": sym, "entry": pos[0][1]["avg"]})
    out = []
    for i, (c, p) in enumerate(pos):
        e, sd = p["avg"], p["side"]
        d = 1 if sd == "Buy" else -1
        gain = (px / e - 1) * 100 * d
        if k in ("v1", "v2"):
            tp_pct, sl_pct = (TP_V1 if k == "v1" else TP_V2)[min(i, 4)]
            if gain >= tp_pct:
                out.append(f"🏁 {c.name}: giá đang {gain:+.2f}%, đã vượt TP {tp_pct:+g}% → chốt lời NGAY toàn bộ acc này")
            elif sl_pct < 0 and gain <= sl_pct:
                out.append(f"💀 {c.name}: giá đang {gain:+.2f}%, đã qua SL {sl_pct:+g}% → cắt lỗ NGAY toàn bộ acc này")
        else:
            if gain <= -SL_BASE:
                out.append(f"💀 {c.name}: giá đang {gain:+.2f}%, đã qua SL −{SL_BASE:g}% → cắt lỗ NGAY toàn bộ acc này")
            else:
                hit = [t for t, _, _ in PTP_STEPS if gain >= t]
                if hit:
                    left = 1.0
                    for t, f, _ in PTP_STEPS[:len(hit)]:
                        left *= (1 - f)
                    out.append(f"🎯 {c.name}: giá đang {gain:+.2f}%, đã qua mốc " + ", ".join(f"+{t:g}%" for t in hit)
                               + (" → chốt NGAY toàn bộ" if left <= 0 else f" → chốt NGAY ~{(1 - left) * 100:.0f}% size"))
    return out


async def apply_template(k, sym):
    plans = cfg.setdefault("plans", {})
    for key in [x for x, pl in plans.items() if pl.get("sym") == sym and pl.get("type") != "trail"]:
        plans.pop(key)                         # template moi thay template cu cua coin nay
    pos = acc_positions(sym)
    if not pos:
        return "Không có position nào đang mở."
    price = cur_price({"symbol": sym, "entry": pos[0][1]["avg"]})
    title, lines = TEMPLATES[k][0], []
    busy["n"] += 1
    try:
        for i, (c, p) in enumerate(pos):
            e, sd = p["avg"], p["side"]
            gain = (price / e - 1) * 100 * (1 if sd == "Buy" else -1)
            stop_now = (k == "p1" and gain <= -SL_BASE)
            if k in ("v1", "v2"):
                tp_pct, sl_pct = (TP_V1 if k == "v1" else TP_V2)[min(i, 4)]
                tp, sl = lvl(e, sd, tp_pct), lvl(e, sd, sl_pct)
                if gain >= tp_pct or (sl_pct < 0 and gain <= sl_pct):     # muc da bi vuot -> khop ngay (ban da xac nhan)
                    rows = await close_one(c, only=sym)
                    add_realized(rows)
                    pnl = sum(x.get("pnl", 0) for x in rows)
                    okc = rows and all(x.get("ok") for x in rows)
                    what = "chốt lời" if gain >= tp_pct else "cắt lỗ"
                    lines.append(f"{'✅' if okc else '❌'} {c.name}: {what} ngay toàn bộ (giá {gain:+.2f}%) {dot(pnl)} {pnl:+.2f}"
                                 + ("" if okc else f" — {rows[0].get('err') if rows else '?'}"))
                    continue
                wait = not sl_valid(sd, sl, price)
                ok, err = await set_tpsl_one(c, p, tp=tp, sl=lvl(e, sd, -SL_BASE) if wait else sl)
                if ok and wait:
                    plans[f"{c.name}:{sym}"] = {"type": "slwait", "acc": c.name, "sym": sym, "side": sd,
                                                "entry": e, "sl": sl, "sl_pct": sl_pct}
                lines.append(f"{'✅' if ok else '❌'} {c.name}: TP {num(tp)} ({tp_pct:+g}%) · SL " +
                             (f"{num(lvl(e, sd, -SL_BASE))} (−{SL_BASE:g}%), tự dời lên {num(sl)} ({pct_lbl(sl_pct)}) khi giá vượt qua"
                              if wait else f"{num(sl)} ({pct_lbl(sl_pct)})") + ("" if ok else f" — {err[:60]}"))
            elif stop_now:                     # Part-TP: gia da qua SL −2% -> cat lo ngay (ban da xac nhan)
                rows = await close_one(c, only=sym)
                add_realized(rows)
                pnl = sum(x.get("pnl", 0) for x in rows)
                lines.append(f"{'✅' if rows and all(x.get('ok') for x in rows) else '❌'} {c.name}: cắt lỗ ngay toàn bộ (giá {gain:+.2f}%) {dot(pnl)} {pnl:+.2f}")
            else:                              # Part-TP v1: go TP tren san, SL −2%, tool tu chot theo moc
                ok, err = await set_tpsl_one(c, p, tp=0, sl=lvl(e, sd, -SL_BASE))
                if ok:
                    plans[f"{c.name}:{sym}"] = {"type": "ptp", "acc": c.name, "sym": sym, "side": sd,
                                                "entry": e, "step": 0}
                lines.append(f"{'✅' if ok else '❌'} {c.name}: entry {num(e)} · SL {num(lvl(e, sd, -SL_BASE))} (−{SL_BASE:g}%) · đã gỡ TP"
                             + ("" if ok else f" — {err[:60]}"))
    finally:
        busy["n"] -= 1
    cfg.setdefault("tpl_applied", {})[sym] = k
    save_cfg()
    live.update(png_sym=None)
    head = f"📋 {title} — {coin_of(sym)}"
    if k == "p1":
        head += "\nTool tự chốt: " + " → ".join(f"+{t:g}%: {int(f * 100)}%" for t, f, _ in PTP_STEPS) + " (của phần còn lại)"
    log(head.replace("\n", " | "))
    return head + "\n" + "\n".join(lines)


async def cancel_plans(sym):
    plans = cfg.setdefault("plans", {})
    gone = [x for x, pl in plans.items() if pl.get("sym") == sym and pl.get("type") != "trail"]
    for x in gone:
        plans.pop(x)
    (cfg.get("tpl_applied") or {}).pop(sym, None)
    save_cfg()
    return f"✖ Đã huỷ template của {coin_of(sym)} ({len(gone)} acc). TP / SL đang đặt trên sàn giữ nguyên."


def plan_note(sym):
    """1 dong tren /status: template dang ap dung cho coin nay."""
    pl = [x for x in (cfg.get("plans") or {}).values() if x.get("sym") == sym and x.get("type") != "trail"]
    applied = (cfg.get("tpl_applied") or {}).get(sym)
    if not pl:
        return f"📋 Template: {TEMPLATES[applied][0]} (đã đặt TP / SL)" if applied in TEMPLATES else "📋 Template: None"
    ptp = [x for x in pl if x["type"] == "ptp"]
    if ptp:
        st = min(x["step"] for x in ptp)
        nxt = f" · mốc tiếp +{PTP_STEPS[st][0]:g}%" if st < len(PTP_STEPS) else ""
        return f"📋 Template: Part-TP v1 · đã qua {st}/{len(PTP_STEPS)} mốc{nxt}"
    w = [x["acc"] for x in pl if x["type"] == "slwait"]
    return f"📋 Template: TP v2 · chờ dời SL lời: {', '.join(w)}" if w else "📋 Template: TP v2"


async def plan_step(key, pl, c, p, px):
    """Thuc hien 1 buoc cua template cho 1 acc. -> (khoa nhom tin bao, dong bao, xoa template?)"""
    e, sd = pl["entry"], pl["side"]
    if pl["type"] == "trail":
        q = min(D(str(pl["qty"])), D(str(p["size"])))
        rows = await close_one(c, plan={pl["sym"]: q})
        add_realized(rows)
        okc = rows and all(x.get("ok") for x in rows)
        pnl = sum(x.get("pnl", 0) for x in rows)
        await refresh_one(c)
        return (("trail", pl["sym"], pl["rate"], pl["peak"]),
                f"{c.name}: " + (f"chốt {fmt(q)} (~{float(q) * px:.2f} USDT) giá {num(px)} {dot(pnl)} {pnl:+.2f}" if okc
                                 else f"❌ chốt lỗi: {rows[0].get('err') if rows else '?'}"), True)
    if pl["type"] == "slwait":
        ok, err = await set_tpsl_one(c, p, sl=pl["sl"])
        return (("sl", pl["sym"]), f"{'✅' if ok else '❌'} {c.name}: SL → {num(pl['sl'])} ({pct_lbl(pl['sl_pct'])})"
                + ("" if ok else f" — {err[:60]}"), ok)
    st = pl["step"]
    trig, frac, new_sl = PTP_STEPS[st]
    ins = instruments.get(pl["sym"])
    size = D(str(p["size"]))
    q = size if frac >= 1 else floor_step(size * D(str(frac)), ins["step"])
    line = f"{c.name}: "
    if q >= ins["min"] or q == size:
        rows = await close_one(c, plan={pl["sym"]: q})
        add_realized(rows)
        okc = rows and all(x.get("ok") for x in rows)
        pnl = sum(x.get("pnl", 0) for x in rows)
        line += (f"chốt {fmt(q)} (~{float(q) * px:.2f} USDT) {dot(pnl)} {pnl:+.2f}" if okc
                 else f"❌ chốt lỗi: {rows[0].get('err') if rows else '?'}")
    else:
        line += "phần chốt nhỏ hơn mức tối thiểu của sàn — bỏ qua"
    if new_sl is not None and q < size:
        ok, err = await set_tpsl_one(c, p, sl=lvl(e, sd, new_sl))
        line += f" · SL → {num(lvl(e, sd, new_sl))} ({pct_lbl(new_sl)})" + ("" if ok else f" ❌ {err[:50]}")
    await refresh_one(c)                       # cap nhat size con lai ngay, tranh chot tiep theo so lieu cu
    pl["step"] = st + 1
    return (("ptp", pl["sym"], trig, int(frac * 100)), line, pl["step"] >= len(PTP_STEPS) or q == size)


def pct_lbl(x):
    return "= entry" if x == 0 else f"{x:+g}%"


async def plan_loop():
    """Theo doi gia moi giay: dat SL loi khi gia vuot qua (TP v2), chot loi tung phan (Part-TP v1).
    Cac acc duoc xu ly CUNG LUC de khong cham."""
    while True:
        await asyncio.sleep(1)
        ap = cfg.get("tpl_applied") or {}
        if ap and all((status.get(c.name) or {}).get("t") for c in clients):
            open_syms = {p["symbol"] for c in clients for p in (status.get(c.name) or {}).get("positions") or []}
            for sym in [x for x in ap if x not in open_syms]:
                ap.pop(sym); save_cfg()        # position da dong het -> template ket thuc
        plans = cfg.get("plans") or {}
        if not plans or busy["n"]:
            continue
        try:
            todo, changed = [], False
            px_ok = time.time() - prices["t"] <= PRICE_MAX_AGE
            for key, pl in list(plans.items()):
                c = next((x for x in clients if x.name == pl["acc"]), None)
                p = next((x for x in (status.get(pl["acc"]) or {}).get("positions") or []
                          if x["symbol"] == pl["sym"] and x["side"] == pl["side"]), None)
                if not c or not p:             # position da dong / acc khong con -> bo template
                    if not (status.get(pl["acc"]) or {}).get("error"):
                        plans.pop(key); changed = True
                    continue
                px = prices["map"].get(pl["sym"]) if px_ok else None
                if not px:
                    continue
                gain = (px / pl["entry"] - 1) * 100 * (1 if pl["side"] == "Buy" else -1)
                if pl["type"] == "slwait":
                    hit = sl_valid(pl["side"], pl["sl"], px)
                elif pl["type"] == "trail":
                    hit = trail_tick(pl, px)
                else:
                    hit = pl["step"] < len(PTP_STEPS) and gain >= PTP_STEPS[pl["step"]][0]
                if hit:
                    todo.append((key, pl, c, p, px))
            if todo:
                busy["n"] += 1
                try:
                    res = await asyncio.gather(*(plan_step(*t) for t in todo), return_exceptions=True)
                finally:
                    busy["n"] -= 1
                events = {}
                for (key, pl, c, p, px), r in zip(todo, res):
                    if isinstance(r, Exception):
                        log(f"Order Template {c.name}: {type(r).__name__}: {str(r)[:100]}")
                        continue
                    ek, line, done = r
                    events.setdefault(ek, []).append(line)
                    if done:
                        plans.pop(key, None)
                changed = True
                for k, lines in events.items():
                    head = (f"📋 TP v2 — {coin_of(k[1])}: giá đã vượt mức, dời SL lời" if k[0] == "sl"
                            else f"🧵 Trailing Stop {k[2]:g}% — {coin_of(k[1])}: giá hồi {k[2]:g}% từ đỉnh {num(k[3])}, đã chốt"
                            if k[0] == "trail"
                            else f"🎯 Part-TP v1 — {coin_of(k[1])} +{k[2]:g}%: chốt {k[3]}% phần còn lại")
                    log(head)
                    send(cfg["bot_owner_id"], head + "\n" + "\n".join(sorted(lines)))
            if changed:
                save_cfg()
                live_refresh_now()
        except Exception as e:
            log(f"Order Template: {type(e).__name__}: {str(e)[:120]}")


# ===== Trailing Stop (giong Binance: Callback Rate · Size · Activation Price) =====
TRAIL_PCTS = (1, 2, 3, 5, 10)


def trail_tick(pl, px):
    """Cap nhat dinh / kich hoat cho 1 Trailing Stop cua bot. -> True neu gia da hoi du callback (phai chot)."""
    up = pl["side"] == "Buy"
    if not pl.get("on"):
        if pl.get("act") and not (px >= pl["act"] if up else px <= pl["act"]):
            return False
        pl["on"], pl["peak"] = True, px
        log(f"🧵 Trailing Stop {coin_of(pl['sym'])} {pl['acc']}: đã kích hoạt ở giá {num(px)}")
    if (px > pl["peak"]) if up else (px < pl["peak"]):
        pl["peak"] = px
    stop = pl["peak"] * (1 - pl["rate"] / 100) if up else pl["peak"] * (1 + pl["rate"] / 100)
    return px <= stop if up else px >= stop


def trail_parse(txt, px=None):
    """'3' / '3 200' / '3 200 4.10' / '3 all 4.10' -> (callback %, size USDT hoac None = toan bo, gia kich hoat hoac None).
    Sai dinh dang -> None. Chua ro y (so kieu 1.000, size trong giong gia, gia kich hoat qua xa gia hien tai) -> cau ly do
    de hoi lai, KHONG tu doan. px = gia hien tai."""
    src = (txt or "").upper()
    t = src.replace("/", " ").replace("USDT", " ").split()
    if not 1 <= len(t) <= 3:
        return None
    rate, why = read_num(t[0].rstrip("%"))
    if rate is None:
        return group_note(t[0]) if why == "group" else None
    size = act = None
    if len(t) >= 2 and t[1] not in ("ALL", "MAX", "-", "100%", "0"):
        size, why = read_num(t[1])
        if size is None:
            return group_note(t[1]) if why == "group" else None
    if len(t) == 3 and t[2] not in ("-", "0"):
        act, why = read_num(t[2])
        if act is None:
            if why != "group":
                return None
            near = [a for a in group_reads(t[2]) if px and px / 20 <= a <= px * 20]
            if len(near) != 1:             # gia kieu 96.000: chi khi dung 1 cach doc nam gan gia hien tai moi dung cach do
                return group_note(t[2])
            act = near[0]
    if not 0.1 <= rate <= 30 or (size is not None and size <= 0) or (act is not None and act <= 0):
        return None
    if px:
        if act is not None and not px / 20 <= act <= px * 20:
            return (f"Giá kích hoạt {t[2]} quá xa giá hiện tại ({num(px)}) — kiểm tra lại. "
                    "Thứ tự: Callback% · Size USDT · Activation Price")
        if size is not None and len(t) == 2 and "USDT" not in src and px * 0.8 <= size <= px * 1.25:
            return (f"{t[1]} gần bằng giá hiện tại ({num(px)}) nên tool không chắc đó là size hay giá kích hoạt. "
                    f"Là size thì gõ: {t[0]} {t[1]}usdt · Là giá kích hoạt thì gõ: {t[0]} all {t[1]}")
    return rate, size, act


def trail_note(sym):
    """Dong Trailing Stop tren /status (tren san + bot tu theo doi) hoac None."""
    out = []
    nat = [(c, p) for c, p in acc_positions(sym) if float(p.get("ts") or 0) > 0]
    if nat:
        px = cur_price({"symbol": sym, "entry": nat[0][1]["avg"]})
        rate = float(nat[0][1]["ts"])                       # Binance: Callback Rate tinh bang %
        act = float(nat[0][1].get("act") or 0)
        up = nat[0][1]["side"] == "Buy"
        wait = bool(act) and (px < act if up else px > act)     # chua cham gia kich hoat
        out.append(f"🧵 Trailing {rate:g}% · {len(nat)} acc (trên sàn) · hồi {rate:g}% từ đỉnh là đóng (~{num(px * rate / 100)})"
                   + (f" · chờ giá chạm {num(act)}" if wait else ""))
    bot = [x for x in (cfg.get("plans") or {}).values() if x.get("sym") == sym and x.get("type") == "trail"]
    if bot:
        b = bot[0]
        usd = sum(float(x["qty"]) for x in bot) * cur_price({"symbol": sym, "entry": b["entry"]})
        up = b["side"] == "Buy"
        if b.get("on"):
            stop = b["peak"] * (1 - b["rate"] / 100) if up else b["peak"] * (1 + b["rate"] / 100)
            st = f"đỉnh {num(b['peak'])} → chốt khi {'≤' if up else '≥'} {num(stop)}"
        else:
            st = f"chờ giá chạm {num(b['act'])}"
        out.append(f"🧵 Trailing {b['rate']:g}% · ~{usd:.2f} USDT ({len(bot)} acc, tool theo dõi) · {st}")
    return "\n".join(out) or None


def trail_has(sym):
    return bool(trail_note(sym))


async def trail_ask(chat, sym, warn=None):
    fill_drop(chat)                        # dang dien do 1 lenh vao -> huy: tu gio so go vao la cua Trailing
    info = cc_info(sym)
    if not info:
        return send(chat, "Không có position nào đang mở.")
    text = ((("⚠️ " + warn + "\n") if warn else "") +
            f"🧵 Trailing Stop — {side_vn(info['side'])} {coin_of(sym)} · giá {num(info['price'])} · Total {info['total']:.2f} USDT\n"
            "Gõ: Callback%  [Size USDT]  [Activation Price]\n"
            "• 3 → giá hồi 3% từ đỉnh thì đóng toàn bộ\n"
            "• 3 20 → chỉ đóng 20 USDT (chia đều các acc)\n"
            f"• 3 all {num(lvl(info['price'], info['side'], 5))} → toàn bộ, chỉ bắt đầu bám khi giá chạm mức này\n"
            "Toàn bộ size: đặt thẳng trên sàn (chạy cả khi tắt máy). Một phần size: tool tự theo dõi (máy phải bật).")
    a = num(lvl(info["price"], info["side"], 5))
    blocks = prompt_blocks("🧵 Trailing Stop",
                           [["Position", B(f"{side_vn(info['side'])} {coin_of(sym)}")], ["Giá", num(info["price"])],
                            ["Total Size", f"{info['total']:.2f} USDT"]],
                           [["3", "Hồi 3% từ đỉnh → đóng toàn bộ"], ["3 20", "Chỉ đóng 20 USDT"],
                            [f"3 all {a}", f"Toàn bộ, bắt đầu bám khi giá chạm {a}"]],
                           "Thứ tự: Callback% · Size USDT · Activation Price. Toàn bộ size: đặt trên sàn, chạy cả khi tắt máy. "
                           "Một phần size: tool tự theo dõi, máy phải bật.", warn)
    rm, _ = await _send_rich(chat, text, blocks, {"force_reply": True, "input_field_placeholder": "Callback% [Size] [Activation]  (vd: 3)"})
    live["ctr"] = {"t": time.time(), "sym": sym}
    track_new("ctr", chat, rm)


TR_TTL = 60


async def trail_tp_ask(chat, sym, rate, size, act):
    """Position dang co TP -> hoi: go TP de trailing chay, hay giu TP."""
    pos = [(c, p) for c, p in acc_positions(sym) if float(p.get("tp") or 0) > 0]
    p0 = pos[0][1]
    tps = sorted({float(p["tp"]) for _, p in pos})
    tp_txt = num(tps[0]) if len(tps) == 1 else f"{num(tps[0])}–{num(tps[-1])}"
    pct = _pct_txt(tps[0], p0["avg"], p0["side"]) or ""
    live["tr_pending"] = (sym, rate, size, act, time.time() + TR_TTL)
    what = f"Trailing {rate:g}%" + (f" · {size:g} USDT" if size else "") + (f" · kích hoạt {num(act)}" if act else "")
    text = (f"🧵 {what} — {side_vn(p0['side'])} {coin_of(sym)}\n"
            f"Position đang có TP {tp_txt} ({pct}) trên sàn ở {len(pos)} acc: giá chạm TP trước thì đóng luôn ở TP, trailing không kịp chạy.\n"
            "Gỡ TP để trailing chạy, hay giữ TP?")
    blocks = [r_head(f"🧵 {what} — {side_vn(p0['side'])} {coin_of(sym)}"),
              r_par(["Position đang có ", B(f"TP {tp_txt} ({pct})"), f" trên sàn ở {len(pos)} acc. "
                     "Giá chạm TP trước thì đóng luôn ở TP, trailing không kịp chạy."]),
              r_foot(f"Gỡ TP: SL vẫn giữ để phòng giá dump trước khi trailing kích hoạt. Nút hết hạn sau {TR_TTL} giây.")]
    kb = {"inline_keyboard": [[{"text": "🧵 Gỡ TP, để trailing chạy", "callback_data": "trtp:1"}],
                              [{"text": "Giữ TP", "callback_data": "trtp:0"}]]}
    rm, _ = await _send_rich(chat, text, blocks, kb)
    track_new("tr_confirm", chat, rm)


async def trail_apply(chat, sym, rate, size=None, act=None, tp_choice=None):
    """Dat Trailing Stop cho coin sym tren moi acc. size None / >= tong -> tren san; nho hon -> tool tu theo doi.
    tp_choice: None = hoi neu position dang co TP; True = go TP truoc; False = giu TP."""
    info = cc_info(sym)
    if not info:
        live.pop("ctr", None)
        return send(chat, "Không có position nào đang mở.")
    if size is not None and size > info["total"] * 1.001 + 0.01:
        return await trail_ask(chat, sym, f"{size:g} USDT lớn hơn tổng position ({info['total']:.2f} USDT). Nhập lại.")
    if size is not None and size < info["total"] * 0.995 and size < info["min"]:
        return await trail_ask(chat, sym, f"{size:g} USDT quá nhỏ: tối thiểu {info['min']:.2f} USDT (mức tối thiểu của sàn cho mỗi acc).")
    live.pop("ctr", None)
    if tp_choice is None and any(float(p.get("tp") or 0) > 0 for _, p in acc_positions(sym)):
        track_new("ctr", chat)                 # xoa tin hoi Custom Trailing
        return await trail_tp_ask(chat, sym, rate, size, act)
    tp_note = ""
    if tp_choice:                              # go TP tren san truoc khi dat trailing
        has = [(c, p) for c, p in acc_positions(sym) if float(p.get("tp") or 0) > 0]
        res = await asyncio.gather(*(set_tpsl_one(c, p, tp=0) for c, p in has))
        bad = [c.name for (c, _), (ok, _) in zip(has, res) if not ok]
        tp_note = ("\n🧹 Đã gỡ TP " + (f"({len(has) - len(bad)}/{len(has)} acc, lỗi: {', '.join(bad)})" if bad else f"({len(has)} acc)")
                   + " — SL giữ nguyên")
        for c, _ in has:
            await refresh_one(c)
    px, up = info["price"], info["side"] == "Buy"
    note = ""
    if act and (act <= px if up else act >= px):
        note = f"\n(Giá kích hoạt {num(act)} đã bị vượt qua — bám ngay từ giá hiện tại)"
        act = None
    plans = cfg.setdefault("plans", {})
    for k in [k for k, pl in plans.items() if pl.get("sym") == sym and pl.get("type") == "trail"]:
        plans.pop(k)                           # Trailing moi thay Trailing cu (cua bot) cho coin nay
    head = f"🧵 Trailing Stop {rate:g}% — {side_vn(info['side'])} {coin_of(sym)}" + (f" · kích hoạt {num(act)}" if act else "")
    full = size is None or size >= info["total"] * 0.995
    if full and trail_rate_ok(rate):
        busy["n"] += 1
        try:
            res = await asyncio.gather(*(trail_native(c, p, rate, act, px) for c, p in acc_positions(sym)))
        finally:
            busy["n"] -= 1
        lines = [f"{'✅' if ok else '❌'} {c.name}: " + (f"hồi {num(dist)} (~{rate:g}%) là đóng toàn bộ" if ok else err[:80])
                 for (c, _), (ok, err, dist) in zip(acc_positions(sym), res)]
        msg = head + " · toàn bộ size (đặt trên sàn)\n" + "\n".join(lines)
    else:
        plan = {x["c"].name: x["qty"] for x in info["subs"]} if full else cc_plan(info, size)
        if full:
            note += (f"\n(Binance chỉ nhận Callback {TRAIL_NATIVE_MIN:g}–{TRAIL_NATIVE_MAX:g}%, bước 0.1% cho Trailing trên sàn "
                     f"— {rate:g}% nên tool tự theo dõi)")
        for c, p in acc_positions(sym):
            if c.name in plan:
                plans[f"trail:{c.name}:{sym}"] = {"type": "trail", "acc": c.name, "sym": sym, "side": p["side"],
                                                  "entry": p["avg"], "rate": rate, "qty": fmt(plan[c.name]),
                                                  "act": act, "on": False, "peak": None}
        for x in plans.values():               # khong co gia kich hoat -> bam ngay tu gia hien tai
            if x.get("type") == "trail" and x["sym"] == sym and not x["act"]:
                x["on"], x["peak"] = True, px
        msg = (head + f" · ~{sum(float(v) for v in plan.values()) * px:.2f} USDT ({len(plan)} acc)\n"
               + "\n".join(f"✅ {k}: {fmt(v)} (~{float(v) * px:.2f} USDT)" for k, v in plan.items())
               + "\nTool tự theo dõi giá mỗi giây — để tool chạy liên tục.")
    save_cfg()
    log(msg.split("\n")[0])
    track_new("ctr", chat)                     # xoa tin hoi
    live.update(menu=None)
    live_refresh_now()
    send(chat, msg + tp_note + note)


async def trail_remove(sym):
    plans = cfg.setdefault("plans", {})
    gone = [k for k, pl in plans.items() if pl.get("sym") == sym and pl.get("type") == "trail"]
    for k in gone:
        plans.pop(k)
    save_cfg()
    nat = [(c, p) for c, p in acc_positions(sym) if float(p.get("ts") or 0) > 0]
    res = await asyncio.gather(*(trail_native(c, p, 0, None, 0) for c, p in nat))
    lines = [f"{'✅' if ok else '❌'} {c.name}: " + ("đã gỡ" if ok else err[:80]) for (c, _), (ok, err, _) in zip(nat, res)]
    return (f"🧹 Đã gỡ Trailing Stop {coin_of(sym)}" + (f" (tool: {len(gone)} acc)" if gone else "")
            + ("\n" + "\n".join(lines) if lines else ""))


# ===== Enter custom TP-SL: go "TP SL" (% tu entry tung acc) =====
CTP_TTL = 300


def ctp_parse(txt):
    """'TP SL' -> (tp, sl) voi sl = % LO tinh tu entry (am = SL loi). Dau cua SL theo huong gia so voi entry:
    '50 +5' -> SL tren entry 5% (SL loi) · '50 -5' / '50 5' -> SL duoi entry 5% (SL lo) · '50 0' -> SL = entry.
    Chi nhan so ro rang (khong nhan 1e3, inf, 1.000...) -> khong ro thi None de hoi lai."""
    t = (txt or "").replace("%", " ").replace("/", " ").replace(";", " ").strip()
    parts = t.replace("−", "-").replace("–", "-").split()
    if len(parts) != 2:
        return None
    vals = [read_num(x.lstrip("+-"))[0] if re.match(r"^[+-]?[0-9]", x) else None for x in parts]
    if None in vals:
        return None
    tp = -vals[0] if parts[0].startswith("-") else vals[0]
    sl = -abs(vals[1]) if parts[1].startswith("+") else abs(vals[1])
    return (tp, sl) if tp > 0 else None


async def ctp_ask(chat, sym, warn=None):
    fill_drop(chat)                        # dang dien do 1 lenh vao -> huy: tu gio so go vao la TP SL cua position
    pos = acc_positions(sym)
    if not pos:
        return send(chat, "Không có position nào đang mở.")
    e = sum(float(p["size"]) * p["avg"] for _, p in pos) / sum(float(p["size"]) for _, p in pos)
    sd = pos[0][1]["side"]
    px = cur_price({"symbol": sym, "entry": e})
    gain = (px / e - 1) * 100 * (1 if sd == "Buy" else -1)
    text = ((("⚠️ " + warn + "\n") if warn else "") +
            f"✏️ Custom TP-SL — {side_vn(sd)} {coin_of(sym)} · entry {num(e)} · giá {num(px)} ({gain:+.2f}%)\n"
            "Gõ: TP SL (tính % từ entry của từng acc)\n"
            "• 50 -5 → TP +50%, SL −5% (lỗ)\n• 50 +5 → TP +50%, SL +5% (lời)\n• 50 0 → TP +50%, SL hoà vốn")
    p0 = pos[0][1]
    cur = " · ".join(x for x in (f"TP {num(float(p0['tp']))}" if float(p0.get("tp") or 0) else "",
                                f"SL {num(float(p0['sl']))}" if float(p0.get("sl") or 0) else "") if x) or "chưa có"
    info = [["Position", B(f"{side_vn(sd)} {coin_of(sym)}")], ["Entry", num(e)],
            ["Giá", f"{num(px)} ({gain:+.2f}%)"], ["Đang đặt", cur]]
    t50 = f"{num(lvl(e, sd, 50))} · +50%"
    how = [["50 -5", t50, f"{num(lvl(e, sd, -5))} · −5% lỗ"],
           ["50 +5", t50, f"{num(lvl(e, sd, 5))} · +5% lời"],
           ["50 0", t50, f"{num(e)} · hoà vốn"]]
    blocks = prompt_blocks("✏️ Custom TP-SL", info, how,
                           "Gõ TP rồi SL, tính % từ entry của từng acc. SL không dấu (50 5) = SL lỗ. Short tự đảo chiều.", warn,
                           how_head=("Gõ", "TP", "SL"))
    rm, _ = await _send_rich(chat, text, blocks, {"force_reply": True, "input_field_placeholder": "TP SL  (vd: 50 +5)"})
    live["ctp"] = {"t": time.time(), "sym": sym}
    track_new("ctp", chat, rm)


def ctp_hits(sym, tp, sl):
    """Acc nao se KHOP NGAY voi TP/SL nay + goi y muc an toan. -> (dong canh bao, goi y)"""
    out, gains, rows = [], [], []
    for c, p in acc_positions(sym):
        e, sd = p["avg"], p["side"]
        px = cur_price({"symbol": sym, "entry": e})
        g = (px / e - 1) * 100 * (1 if sd == "Buy" else -1)
        gains.append(g)
        if g >= tp:
            out.append(f"🏁 {c.name}: giá đang {g:+.2f}% ≥ TP +{tp:g}% → chốt lời NGAY toàn bộ acc này")
            rows.append([c.name, f"{g:+.2f}%", "🏁 chạm TP"])
        elif g <= -sl:
            out.append(f"💀 {c.name}: giá đang {g:+.2f}% ≤ SL {pct_lbl(-sl)} → đóng NGAY toàn bộ acc này")
            rows.append([c.name, f"{g:+.2f}%", "💀 chạm SL"])
    tips = []
    if gains and max(gains) >= tp:
        tips.append(("TP", f"{math.floor(max(gains)) + 1}", f"trở lên · giá đang {max(gains):+.2f}%"))
    if gains and min(gains) <= -sl:
        good = math.floor(-min(gains)) + 1
        sug = f"-{good}" if good > 0 else "0" if good == 0 else f"+{-good}"
        tips.append(("SL", sug, f"hoặc thấp hơn · giá đang {min(gains):+.2f}%"))
    return out, tips, rows


async def ctp_apply(chat, sym, tp, sl, force=False):
    hits, tips, hrows = ctp_hits(sym, tp, sl)
    if hits and not force:
        live["ctp_pending"] = (sym, tp, sl, time.time() + 60)
        txt = (f"⚠️ TP +{tp:g}% / SL {pct_lbl(-sl)} cho {coin_of(sym)} sẽ KHỚP LỆNH NGAY:\n" + "\n".join(hits)
               + ("\n\n💡 " + "\n💡 ".join(f"{k} {v} ({w})" for k, v, w in tips) if tips else "")
               + "\n\nTiếp tục, hoặc Cancel rồi gõ lại số khác. (nút hết hạn sau 60 giây)")
        blocks = [r_head("⚠️ Sẽ khớp lệnh ngay"),
                  r_par([f"TP +{tp:g}% · SL {pct_lbl(-sl)} cho ", B(coin_of(sym)), " — các acc này sẽ bị đóng ngay:"]),
                  r_table(["Acc", "Giá", "Lý do"], hrows, [None, "right", None])]
        if tips:
            blocks += [r_par([B("💡 Gợi ý để không bị khớp")]),
                       r_table(["", "Nên gõ", ""], [[k, K(v), w] for k, v, w in tips], show_header=False)]
        blocks.append(r_foot("Tiếp tục: acc chạm mức bị đóng ngay, acc còn lại được đặt TP/SL. Cancel: gõ lại số khác. Nút hết hạn sau 60 giây."))
        rm, _ = await _send_rich(chat, txt, blocks, {"inline_keyboard": [[{"text": "✅ Tiếp tục", "callback_data": "ctpok"},
                                                                         {"text": "✖ Cancel", "callback_data": "ctpno"}]]})
        track_new("ctp_confirm", chat, rm)
        return
    live.pop("ctp", None)
    (cfg.get("tpl_applied") or {}).pop(sym, None)              # sua tay -> template cu khong con dung
    cfg.setdefault("tpsl_src", {})[sym] = "Custom TP-SL"
    for x in [k for k, pl in (cfg.get("plans") or {}).items() if pl.get("sym") == sym and pl.get("type") != "trail"]:
        cfg["plans"].pop(x)
    save_cfg()
    lines = []

    async def one(c, p):
        e, sd = p["avg"], p["side"]
        px = cur_price({"symbol": sym, "entry": e})
        g = (px / e - 1) * 100 * (1 if sd == "Buy" else -1)
        if g >= tp or g <= -sl:                # da xac nhan -> khop ngay
            rows = await close_one(c, only=sym)
            add_realized(rows)
            pnl = sum(x.get("pnl", 0) for x in rows)
            okc = rows and all(x.get("ok") for x in rows)
            return (f"{'✅' if okc else '❌'} {c.name}: {'chốt lời' if g >= tp else 'cắt lỗ'} ngay toàn bộ (giá {g:+.2f}%) "
                    f"{dot(pnl)} {pnl:+.2f}")
        tpp, slp = lvl(e, sd, tp), lvl(e, sd, -sl)
        ok, err = await set_tpsl_one(c, p, tp=tpp, sl=slp)
        return f"{'✅' if ok else '❌'} {c.name}: TP {num(tpp)} (+{tp:g}%) · SL {num(slp)} ({pct_lbl(-sl)})" + ("" if ok else f" — {err[:60]}")
    busy["n"] += 1
    try:
        lines = await asyncio.gather(*(one(c, p) for c, p in acc_positions(sym)))
    finally:
        busy["n"] -= 1
    track_new("ctp", chat)                     # xoa tin hoi
    live.update(png_sym=None)
    live_refresh_now()
    head = f"✏️ Custom TP-SL — {coin_of(sym)}: TP +{tp:g}% · SL {pct_lbl(-sl)} (từ entry từng acc)"
    log(head)
    send(chat, head + "\n" + "\n".join(lines))


async def execute_order(coin, notional, tp, sl, source, t0=None, allin=None, side="Buy"):
    busy["n"] += 1
    try:
        return await _execute_order(coin, notional, tp, sl, source, t0, allin, side)
    except Exception as e:                 # loi bat ngo: khong duoc im lang — bao ngay de biet ma kiem tra / gui lai
        msg = (f"❌ Lỗi bất ngờ khi vào lệnh {str(coin).upper()}: {type(e).__name__}: {str(e)[:120]}\n"
               f"💡 Xem /status: acc nào chưa có position thì gửi lại lệnh.")
        log(msg); asyncio.create_task(notify(msg))
        return msg
    finally:
        busy["n"] -= 1


async def _execute_order(coin, notional, tp, sl, source, t0=None, allin=None, side="Buy"):
    """Mo Long coin voi gia tri position = notional USDT tren tat ca sub account."""
    t0 = t0 or time.time()
    if (cfg.get("realized") or {}).get("n") and not any((status.get(c.name) or {}).get("positions") for c in clients):
        cfg["realized"] = {"pnl": 0.0, "fee": 0.0, "n": 0}     # dot position moi -> tinh lai tu dau
    cmd = {"coin": coin.upper()}
    if not clients:
        msg = "❌ Chưa có sub account nào\n💡 Dùng /addkey để thêm API key của từng sub account."
        log(msg); asyncio.create_task(notify(msg))
        return msg
    symbol = await resolve_symbol(cmd["coin"])
    if not symbol and resolve_err["msg"]:
        msg = (f"❌ Chưa vào được lệnh {cmd['coin']}: không hỏi được Binance về hợp đồng này ({resolve_err['msg'][:80]})\n"
               f"💡 Mạng tới Binance đang lỗi: gửi lại lệnh sau vài giây.")
        log(msg); asyncio.create_task(notify(msg))
        return msg
    if not symbol and not_trading_of(cmd["coin"]):
        nt_sym, nt_st = not_trading_of(cmd["coin"])
        where = "Binance" + ("" if cfg.get("env") == "mainnet" else " Demo")
        msg = (f"❌ {nt_sym} có trên {where} nhưng đang KHÔNG cho giao dịch (trạng thái {nt_st}) — chưa vào lệnh\n"
               + ("💡 Binance Demo chưa mở giao dịch coin này dù mainnet đã có. Thử coin khác trên demo."
                  if cfg.get("env") != "mainnet" else "💡 Coin chưa mở giao dịch hoặc đang tạm dừng / sắp huỷ niêm yết trên Binance."))
        log(msg); asyncio.create_task(notify(msg))
        return msg
    if not symbol:
        near = near_names(cmd["coin"])
        msg = (f"❌ Không tìm thấy hợp đồng {cmd['coin']}USDT trên Binance\n"
               + (f"💡 Tên gần giống đang có trên Binance: {', '.join(near)}. Gõ lại đúng tên — tool không tự chọn thay bạn."
                  if near else
                  "💡 Kiểm tra lại tên coin: phải là hợp đồng USDT Perpetual đang giao dịch trên Binance Futures. "
                  "Coin giá rất nhỏ thường có tiền tố, vd #1000pepe."))
        log(msg); asyncio.create_task(notify(msg))
        return msg
    price, perr = await get_price(symbol)
    if price is None:
        msg = f"❌ Không lấy được giá {symbol}: {perr}\n💡 Thường do mạng tới Binance chập chờn: gửi lại lệnh sau vài giây."
        log(msg); asyncio.create_task(notify(msg))
        return msg
    cfg.setdefault("tpsl_src", {})[symbol] = source.split()[0] if source else "Lệnh"      # nguon TP / SL (cho Position History)
    if not acc_positions(symbol):              # mo position MOI cua coin nay -> Realized cua lan truoc khong con lien quan
        by = (cfg.get("realized") or {}).get("by") or {}
        if by.pop(symbol, None) is not None:
            log(f"Realized {coin_of(symbol)}: xoá số của position cũ (đã đóng) — position mới tính từ 0")
        cfg.setdefault("rz_new", {})[symbol] = time.time()   # khong tinh lai tu lich su (lich su la cua position cu)
    order_ack["t"] = 0.0
    order_stat.clear()
    order_stat.update(t=time.time(), sym=symbol, rt=[], resend=0, new=0, ws=0)
    res = await asyncio.gather(*(open_one(c, symbol, notional, tp, sl, price, allin, side) for c in clients))
    ms = int(((order_ack["t"] or time.time()) - t0) * 1000)
    if allin:
        mx = instruments[symbol]["maxlev"]
        lv = mx if allin[0] == "max" else min(allin[1], mx)
        sg = ("+", "-") if side == "Buy" else ("-", "+")
        head = (f"{'📥' if side == 'Buy' else '📤'} [{source}] MAX {side_vn(side)} {symbol} | đòn bẩy x{lv:g} (max của coin) | "
                f"TP {sg[0]}{tp:g}% | SL {sg[1]}{sl:g}% | {ms}ms")
        if sl and sl >= 90 / lv:
            head += (f"\n⚠️ SL {sg[1]}{sl:g}% xa hơn mức thanh lý ước tính (~{sg[1]}{100 / lv:.1f}%) — "
                     "có thể bị thanh lý trước khi chạm SL")
    else:
        sg = ("+", "-") if side == "Buy" else ("-", "+")
        head = (f"{'📥' if side == 'Buy' else '📤'} [{source}] {side_vn(side)} {symbol} | size {round(notional, 2):g} USDT | "
                f"TP {sg[0]}{tp:g}% | SL {sg[1]}{sl:g}% | {ms}ms")
    res = list(res) + order_hints(res, cmd["coin"], symbol, price, tp, sl, source, allin, notional)
    log(head)
    for line in res:
        log(line)
    opened = any(str(x).startswith("✅") for x in res)
    kb = None
    bad = " ".join(str(x) for x in res if str(x).startswith("❌")).lower()
    if not opened and not allin and "size quá nhỏ" in bad:
        mu = min_usdt(symbol, price)
        data = f"om:{'B' if side == 'Buy' else 'S'}:{cmd['coin']}:{tp:g}:{sl:g}:{int(time.time())}"
        if len(data.encode()) <= 64:
            kb = {"inline_keyboard": [[{"text": f"Open Minimum Order (~{mu:g} USDT)", "callback_data": data}]]}
            res.append(f"👇 Hoặc bấm Open Minimum Order: mở lại lệnh này với size tối thiểu ~{mu:g} USDT, "
                       f"TP {tp:g}% / SL {sl:g}% như lệnh trên (nút dùng được trong {OM_TTL // 60} phút).")
    asyncio.create_task(notify_order(head + "\n" + "\n".join(res), opened, kb))
    return head + "\n" + "\n".join(res)


def min_usdt(symbol, price):
    """Size USDT nho nhat de dat duoc lenh (da cong 2% du phong gia chay)."""
    ins = instruments[symbol]
    px = D(str(price))
    need = max(D(str(ins.get("minval", 0) or 0)) * D("1.03") / px, ins["min"])    # 3% du phong gia chay
    step = ins["step"] or D(1)
    q = (need / step).to_integral_value(rounding="ROUND_CEILING") * step      # so luong coin toi thieu, dung buoc san
    return math.ceil(float(q * px) * 100) / 100


def round_hint(symbol, price, notional):
    """San chi nhan so luong theo boi so cua 'buoc' (BTC: 0.001 BTC). Size USDT dat vao bi lam tron XUONG theo buoc do;
    mat tren 3% thi giai thich ro va goi y size de duoc them 1 buoc. -> dong goi y hoac None"""
    ins = instruments[symbol]
    step, px, base = ins["step"], D(str(price)), symbol[:-4]
    q = floor_step(D(str(notional)) / px, step)
    got = float(q * px)
    if q <= 0 or got >= float(notional) * 0.97:
        return None
    more = math.ceil(float((q + step) * px) * 1.005)       # +0.5% du phong gia nhich
    return (f"💡 {base} chỉ đặt được theo bội số {fmt(step)} {base} (≈ {float(step * px):,.2f} USDT) nên {notional:g} USDT được làm tròn "
            f"xuống {fmt(q)} {base} ≈ {got:,.2f} USDT. Muốn {fmt(q + step)} {base} thì đặt khoảng {more:g} USDT.")


def order_hints(res, coin, symbol, price, tp, sl, source, allin, notional=None):
    """Them dong 💡 huong dan cach sua cho cac loi thuong gap."""
    bad = " ".join(x for x in res if x.startswith("❌")).lower()
    ins, H = instruments[symbol], []
    okl = " ".join(x for x in res if x.startswith("✅"))
    if "giảm size còn" in okl:
        H.append("💡 Size đặt quá lớn so với số dư / mức đòn bẩy Binance cho phép → tool đã tự hạ xuống size lớn nhất vào được (số thực tế ở từng acc phía trên).")
    elif okl and notional and not allin:
        rh = round_hint(symbol, price, notional)
        if rh:
            H.append(rh)
    if re.search(r"\(chia \d+ lệnh\)", okl):
        H.append(f"💡 Size vượt khối lượng tối đa cho 1 lệnh market của {symbol} (≈ {float(ins['maxmkt']) * price:,.0f} USDT) → tool đã tự chia thành nhiều lệnh nhỏ.")
    if not bad:
        return H
    base = symbol[:-4]
    if "size quá nhỏ" in bad:
        mu = min_usdt(symbol, price)
        H.append(f"💡 Size tối thiểu của {symbol} là {fmt(ins['min'])} {base} ≈ {mu:g} USDT (giá {num(price)}).")
        if allin:
            lv = ins["maxlev"] if allin[0] == "max" else min(allin[1], ins["maxlev"])
            H.append(f"   {source} ở x{lv:g} cần ít nhất ~{mu / lv * 1.1:.2f} USDT khả dụng mỗi acc. Nạp thêm vốn vào acc.")
        else:
            H.append(f"   Gõ lại: {source} #{coin.lower()} {mu:g} {tp:g} {sl:g}")
    if "insufficient" in bad or "not enough" in bad or "không đủ ký quỹ" in bad:
        caps = []
        for c in clients:
            b = (status.get(c.name) or {}).get("balance")
            if b is not None:
                caps.append((b * SAFETY * ins["maxlev"], c.name, b))
        if caps:
            cap, name, b = min(caps)
            H.append(f"💡 Không đủ ký quỹ. Size tối đa mở được ở mọi acc: ~{cap:.0f} USDT "
                     f"({name} còn {b:.2f} USDT khả dụng, {symbol} max x{ins['maxlev']:g}).")
        else:
            H.append("💡 Không đủ ký quỹ: giảm size hoặc chuyển thêm USDT vào ví USDⓈ-M Futures của sub.")
    if "số dư = 0" in bad:
        H.append("💡 Acc chưa có USDT khả dụng: chuyển USDT vào ví USDⓈ-M Futures của sub đó.")
    if "số dư không đủ để mở size tối thiểu" in bad:
        H.append("💡 Acc đó cần thêm USDT khả dụng (nạp thêm hoặc đóng bớt position khác) mới mở được lệnh nhỏ nhất của coin này.")
    if any(w in bad for w in ("-1003", "-1008", "-1015", "too many requests", "server busy", "mạng tới binance")):
        H.append("💡 Binance đang quá tải / giới hạn tốc độ hoặc mạng tới Binance chập chờn: gửi lại lệnh sau vài giây.")
    if "không chắc lệnh đã vào" in bad:
        H.append("💡 Mạng tới Binance lỗi đúng lúc gửi lệnh nên tool không dám gửi lệnh mới (sợ vào gấp đôi). Tool sẽ nhắn lại khi hỏi được Binance; trong lúc chờ xem /status.")
    if "không lấy được số dư" in bad:
        H.append("💡 Không hỏi được Binance số dư của acc đó (mạng tới Binance lỗi hoặc API key của acc có vấn đề): gửi lại lệnh sau vài giây.")
    if "-2015" in bad or "-2014" in bad or "-1022" in bad or "api key" in bad or "secret key" in bad:
        H.append("💡 API key / secret của acc đó sai, hết hạn, thiếu quyền Futures, hoặc IP máy chạy bot chưa nằm trong IP whitelist "
                 "của key. Kiểm tra bằng /checkkey, thay key bằng /setkey tên.")
    if "-4411" in bad or "tradfi" in bad:
        H.append("💡 Coin này là TradFi-Perps: đăng nhập sub account trên Binance và ký thoả thuận TradFi-Perps một lần là dùng được.")
    if "-2027" in bad or "-2028" in bad or "-4005" in bad:
        H.append(f"💡 Vượt giới hạn size của Binance ở mức đòn bẩy này (1 lệnh market tối đa {fmt(ins['maxmkt'])} {base} "
                 f"≈ {float(ins['maxmkt']) * price:,.0f} USDT): giảm size hoặc hạ /lev.")
    if not H:
        H.append("💡 Lỗi do Binance trả về (dòng ❌ ở trên). Kiểm tra acc đã bật Futures và có USDT trong ví USDⓈ-M Futures; "
                 "nếu vẫn lỗi, chụp lại tin này để nhờ sửa.")
    return H


# ---------------------------------------------------------------------------
# Trinh bay tin nhan bot: ban chu (fallback) + ban Rich Message (Bot API 10.1+)
# Rich message = danh sach "blocks": heading / paragraph / table / footer.
# ---------------------------------------------------------------------------
def B(t):
    return {"type": "bold", "text": t}


def K(t):
    return {"type": "code", "text": t}


def cell(text, header=False, align=None):
    c = {"text": text} if text != "" else {}
    if header:
        c["is_header"] = True
    if align:
        c["align"] = align
    return c


def r_head(text, size=3):
    return {"type": "heading", "text": text, "size": size}


def r_par(text):
    return {"type": "paragraph", "text": text}


def r_table(header, rows, aligns=None, show_header=True):
    aligns = aligns or [None] * len(header)
    cells = [[cell(B(h), True, a) for h, a in zip(header, aligns)]] if show_header else []
    cells += [[cell(v, False, a) for v, a in zip(r, aligns)] for r in rows]
    return {"type": "table", "cells": cells, "is_bordered": True, "is_striped": True, "is_compact": True}


def r_foot(text):
    return {"type": "footer", "text": text}


STATUS_HEAD = ["Acc", "Position", "uPnL"]       # /status: PnL % nam duoi ten acc, tong phi o dong cuoi


STATUS_ALIGN = [None, None, "right"]


def coin_of(symbol):
    return symbol[:-4] if symbol.endswith("USDT") and len(symbol) > 4 else symbol


def num(x):
    """Gia: tu 1 tro len -> 2 so sau dau cham (2003.12); duoi 1 -> 4 chu so co nghia (0.01234)."""
    try:
        v = float(x)
        return f"{v:.2f}" if abs(v) >= 1 else f"{v:.4g}"
    except Exception:
        return str(x)


def dot(x):
    return "🟢" if x >= 0 else "🔴"


def side_vn(side):
    return "Long" if side == "Buy" else "Short"


pos_dirty = {}             # ten acc -> luc tool vua gui lenh (so lieu position dang nho co the da cu)


def cached_positions(c):
    """Position cua acc trong bang status neu con moi (< 4.5s) va da duoc cap nhat SAU lenh gan nhat cua tool.
    -> list, hoac None neu phai hoi lai Binance."""
    st = status.get(c.name) or {}
    t = st.get("t") or 0
    if st.get("error") or time.time() - t > 4.5 or t - pos_dirty.get(c.name, 0) < 1.5:
        return None
    return st.get("positions")


def add_realized(rows):
    rz = cfg.setdefault("realized", {"pnl": 0.0, "fee": 0.0, "n": 0})
    done = [x for x in rows if x.get("ok")]
    if not done:
        return
    rz["pnl"] += sum(x["pnl"] for x in done)
    rz["fee"] += sum(x["fee"] for x in done if x.get("fee") is not None)
    rz["n"] += 1
    if any(x.get("est") for x in done):
        rz["est"] = True
    by = rz.setdefault("by", {})                # theo tung coin -> hien ngay trong bang cua coin do
    for x in done:
        b = by.setdefault(x.get("symbol") or "?", {"pnl": 0.0, "fee": 0.0, "accs": [], "est": False})
        b["pnl"] += x["pnl"]
        b["fee"] += x["fee"] if x.get("fee") is not None else 0.0
        if x.get("acc") and x["acc"] not in b["accs"]:
            b["accs"].append(x["acc"])
        b["est"] = b["est"] or bool(x.get("est"))
    save_cfg()


def _pct_txt(lv, e, sd):
    if not lv or not e:
        return None
    v = round((lv / e - 1) * 100 * (1 if sd == "Buy" else -1), 2)
    return "= entry" if v == 0 else f"{v:+g}%"


def tpsl_snap():
    """Moi vong cap nhat: ghi lai TP / SL + nguon (template / Custom / lenh) dang dat cho tung acc.
    Position dong het -> chuyen ban ghi cuoi vao lich su (de Position History biet acc do chay TP / SL nao)."""
    live_s = cfg.setdefault("tpsl_live", {})
    hist = cfg.setdefault("tpsl_hist", {})
    ap, src = cfg.get("tpl_applied") or {}, cfg.get("tpsl_src") or {}
    plans = cfg.get("plans") or {}
    now = int(time.time() * 1000) + time_offset
    seen, changed = set(), False
    for c in clients:
        st = status.get(c.name) or {}
        if st.get("error") or not st.get("t"):
            seen |= {k for k in live_s if k.startswith(c.name + ":")}      # acc loi -> chua ket luan
            continue
        for p in st.get("positions") or []:
            k = f"{c.name}:{p['symbol']}"
            seen.add(k)
            tpl = ap.get(p["symbol"])
            lab = TEMPLATES[tpl][0].replace("🧑🏻‍🤝‍🧑🏻", "") if tpl in TEMPLATES else src.get(p["symbol"], "")
            if float(p.get("ts") or 0) > 0:
                lab = (lab + " + " if lab else "") + "Trailing"
            if plans.get(f"trail:{k}"):
                lab = (lab + " + " if lab else "") + f"Trailing {plans[f'trail:{k}']['rate']:g}%"
            pl = plans.get(k) or {}
            sl_txt = _pct_txt(float(p.get("sl") or 0), p["avg"], p["side"])
            if pl.get("type") == "slwait" and pl.get("sl_pct") is not None:     # TP v2: SL loi dang cho
                sl_txt = f"{sl_txt or '—'} → {pct_lbl(pl['sl_pct'])}"
            v = {"src": lab, "tp": _pct_txt(float(p.get("tp") or 0), p["avg"], p["side"]), "sl": sl_txt}
            if pl.get("type") == "ptp":
                v["tp"] = "chốt dần " + "·".join(f"{x[0]:g}" for x in PTP_STEPS) + "%"
            if {kk: live_s.get(k, {}).get(kk) for kk in v} != v:
                live_s[k] = v; changed = True
            live_s[k]["t"] = now
    for k in [k for k in live_s if k not in seen]:
        h = hist.setdefault(k, [])
        h.append(dict(live_s.pop(k), end=now))
        del h[:-10]
        changed = True
    if changed:
        save_cfg()


def tpsl_of(acc, sym, t_close):
    """TP / SL acc dang chay luc dong (t_close, ms) -> dict hoac None."""
    k = f"{acc}:{sym}"
    for h in (cfg.get("tpsl_hist") or {}).get(k) or []:
        if h["end"] >= t_close - 60000 and h.get("t", h["end"]) >= t_close - 7 * 86400000:
            return h
    lv = (cfg.get("tpsl_live") or {}).get(k)
    return lv if lv and lv.get("t", 0) >= t_close - 60000 else None


_rz_tried = set()


def rz_tidy():
    """Coin da dong het -> xoa Realized cua coin do (lan mo moi tinh lai tu 0).
    Coin dang mo ma chua co so lieu Realized -> tinh lai 1 lan tu lich su Binance (vd ban cu chua tach theo coin)."""
    by = cfg.setdefault("realized", {"pnl": 0.0, "fee": 0.0, "n": 0}).setdefault("by", {})
    open_syms = {p["symbol"] for c in clients for p in (status.get(c.name) or {}).get("positions") or []}
    if set(cfg.get("status_hide") or []) - open_syms:       # coin da dong -> lan mo lai luon hien
        cfg["status_hide"] = sorted(set(cfg["status_hide"]) & open_syms)
        save_cfg()
    gone = [k for k in by if k not in open_syms]
    for k in gone:
        by.pop(k)
    _rz_tried.intersection_update(open_syms)
    if gone:
        save_cfg()
    fresh = cfg.get("rz_new") or {}
    for sym in open_syms - set(by) - _rz_tried:
        if time.time() - fresh.get(sym, 0) < 2 * 86400:
            continue                           # position mo boi tool sau ban 1.37.3: Realized tu dong ghi, khong can tinh lai
        _rz_tried.add(sym)
        asyncio.create_task(rz_backfill(sym))


async def rz_backfill(sym):
    """Dung lai dong thoi gian lenh mo (order history) + lenh dong (closed-pnl) cua coin tren moi acc (7 ngay),
    tim luc position cua coin bat dau (tong size tu 0 len) -> cong PnL cac lan dong tu luc do."""
    try:
        ev, start = await sym_events(sym)
        if not ev:
            return
        closes = [e for e in ev if e[2] is not None and e[0] >= start]
        by = cfg.setdefault("realized", {"pnl": 0.0, "fee": 0.0, "n": 0}).setdefault("by", {})
        if closes and sym not in by:
            accs = []
            for e in closes:
                if e[3] not in accs:
                    accs.append(e[3])
            by[sym] = {"pnl": sum(e[2][0] for e in closes), "fee": sum(e[2][1] for e in closes),
                       "accs": sorted(accs), "est": False}
            save_cfg()
            log(f"Realized {coin_of(sym)}: tính lại từ lịch sử Binance {by[sym]['pnl']:+.2f} USDT ({len(accs)} acc)")
            live_refresh_now()
    except Exception as e:
        _rz_tried.discard(sym)                 # thu lai lan sau
        log(f"Realized {coin_of(sym)}: không tính lại được ({type(e).__name__}: {str(e)[:80]})")


def has_pos():
    return any((status.get(c.name) or {}).get("positions") for c in clients)


def realized_lines(always=False):
    """3 dong Realized PnL cua dot position dang mo (hoac [] neu khong co gi de hien)."""
    rz = cfg.get("realized") or {}
    if not rz.get("n") or not (always or has_pos()):
        return []
    lab = "PnL (ước tính, chưa gồm phí)" if rz.get("est") else "PnL (đã gồm phí)"
    return ["Realized PnL", f"{lab} = {dot(rz['pnl'])} {rz['pnl']:+.2f} USDT",
            f"Total fee = {rz['fee']:.2f} USDT"]


def ack_ms(ack, t0):
    return f" · {int((max(ack) - t0) * 1000)}ms" if ack and t0 else ""


async def close_partial(pct, only=None, t0=None):
    """Dong pct% tat ca position (nut bam duoi tin /status). -> cau tom tat ngan"""
    busy["n"] += 1
    ack = []
    try:
        res = await asyncio.gather(*(close_one(c, pct, only=only, ack=ack) for c in clients))
    finally:
        busy["n"] -= 1
    rows = [x for sub in res for x in sub]
    if not rows:
        return "Không có position nào đang mở"
    add_realized(rows)
    done = [x for x in rows if x["ok"]]
    for x in rows:
        if x["ok"]:
            fee = f"{x['fee']:.2f}" if x.get("fee") is not None else "—"
            log(f"✂️ {x['acc']}: đóng {pct}% {x['symbol']} (~{x['usd']:.2f} USDT) | phí {fee} | {x['pnl']:+.2f} USDT")
        else:
            log(f"❌ {x['acc']}: đóng {pct}% {x['symbol']} lỗi: {x['err']}")
    errs = [x for x in rows if not x["ok"]]
    msg = f"Đã đóng {pct}%{' ' + coin_of(only) if only else ''} trên {len(done)}/{len(rows)} acc{ack_ms(ack, t0)}"
    log("✂️ " + msg)
    if errs:
        msg += f". Lỗi: {errs[0]['acc']} — {errs[0]['err']}"
    return msg


async def close_all(only=None, t0=None):
    """-> (ban chu, blocks cua rich message). only = 1 coin (nut Close Order 100%); None = tat ca."""
    busy["n"] += 1
    ack = []
    try:
        res = await asyncio.gather(*(close_one(c, only=only, ack=ack) for c in clients))
    finally:
        busy["n"] -= 1
    rows = [x for sub in res for x in sub]
    prev_n = (cfg.get("realized") or {}).get("n", 0)
    add_realized(rows)
    done = [x for x in rows if x.get("ok")]
    title = f"🛑 Đã đóng {len(done)}/{len(rows)} position{ack_ms(ack, t0)}" if rows else None
    return close_report(rows, prev_n, title=title)


def close_report(rows, prev_n=0, title=None, remain=None):
    """remain = {acc: USDT con lai} khi chi dong mot phan -> moi dong ghi 'Đóng X · còn Y'."""
    """rows tu close_one -> (ban chu, blocks) bang ket qua dong lenh."""
    if not rows:
        log("Không có position nào đang mở")
        return ("🛑 Không có position nào đang mở",
                [r_head("🛑 Market close"), r_par("Không có position nào đang mở.")])
    done = [x for x in rows if x["ok"]]
    tot = sum(x["pnl"] for x in done)
    fees = [x["fee"] for x in done if x["fee"] is not None]
    est = any(x["est"] for x in done)
    title = title or f"🛑 Đã đóng {len(done)}/{len(rows)} position"
    T = [title]
    R, errs = [], []
    for x in rows:
        if not x["ok"]:
            T.append(f"❌ {x['acc']}: {x['symbol']} lỗi: {x['err']}")
            errs.append(f"❌ {x['acc']} {x['symbol']}: {x['err']}")
            log(T[-1])
            continue
        px = f"{num(x['entry'])} → {num(x['exit'])}" if x["exit"] else f"entry {num(x['entry'])}"
        fee = f"{x['fee']:.2f}" if x["fee"] is not None else "—"
        tag = " (ước tính)" if x["est"] else ""
        T.append(f"{x['acc']} · {side_vn(x['side'])} {x['symbol']} x{x['lev']}\n"
                 f"   Size {x['usd']:.2f} USDT | {px}\n"
                 f"   Phí {fee} USDT | {dot(x['pnl'])} {x['pct']:+.2f}% | {x['pnl']:+.2f} USDT{tag}")
        R.append([[B(x["acc"]), f"\n{dot(x['pnl'])}\u00a0{x['pct']:+.2f}%"],
                  [B(f"{side_vn(x['side'])} {coin_of(x['symbol'])}"),
                   (f" x{x['lev']}\nĐóng {x['usd']:.0f} · còn {remain.get(x['acc'], 0):.0f}\n{px}" if remain is not None
                    else f" x{x['lev']}\nSize {x['usd']:.0f}\n{px}")],
                  B(f"{x['pnl']:+.2f}{'*' if x['est'] else ''}")])
        log(f"✅ {x['acc']}: đóng {x['symbol']} | phí {fee} | {x['pct']:+.2f}% | {x['pnl']:+.2f} USDT{tag}")
    blocks = [r_head(title)]
    if done:
        ft = f"{sum(fees):.2f}" if fees else "—"
        note = ("* PnL ước tính theo giá lúc đóng, chưa trừ phí (Binance chưa trả số liệu)" if est
                else "PnL đã gồm phí · USDT")
        T.append(f"Tổng phí {ft} USDT | Tổng PnL {dot(tot)} {tot:+.2f} USDT\n({note})")
        R.append([B("Tổng"), "", B(f"{dot(tot)}\u00a0{tot:+.2f}")])
        R.append([B("Fee"), "", B(ft)])
        blocks.append(r_table(["Acc", "Position", "PnL"], R, [None, None, "right"]))
        blocks.append(r_foot(note))
    for e in errs:
        blocks.append(r_par(e))
    by = (cfg.get("realized") or {}).get("by") or {}
    RZ = []
    for sym in sorted({x["symbol"] for x in done}):
        b = by.get(sym)
        now = sum(x["pnl"] for x in done if x["symbol"] == sym)
        if b and abs(b["pnl"] - now) > 0.005:          # truoc do coin nay da dong 1 phan -> bao tong ca position
            RZ.append([B(coin_of(sym)), f"{len(b['accs'])} acc · phí {b['fee']:.2f}", B(f"{dot(b['pnl'])}\u00a0{b['pnl']:+.2f}")])
            T.append(f"Cả position {coin_of(sym)} (gồm các lần đóng trước): {b['pnl']:+.2f} USDT | phí {b['fee']:.2f}")
    if RZ:
        blocks.append(r_table(["Cả position", "", "Realized"], RZ, [None, None, "right"]))
    return "\n".join(T), blocks


def status_text():
    lines = []
    for sym, b in ((cfg.get("realized") or {}).get("by") or {}).items():
        lines.append(f"Realized {coin_of(sym)} ({len(b['accs'])} acc đã đóng): {dot(b['pnl'])} {b['pnl']:+.2f} USDT")
    tot = 0.0
    for c in clients:
        st = status.get(c.name) or {}
        bal = f" | Avai {st['balance']:.2f} USDT" if st.get("balance") is not None else ""
        if st.get("error"):
            lines.append(f"{c.name}: ⚠️ {st['error']}")
        elif not st.get("positions"):
            lines.append(f"{c.name}: No Position{bal}")
        else:
            for p in st["positions"]:
                tot += p["pnl"]
                lines.append(f"{c.name}: {side_vn(p['side'])} {p['symbol']} x{p['lev']}\n"
                             f"   Size {float(p['size']) * p['avg']:.2f} USDT | entry {num(p['avg'])} | phí {p.get('fee', 0):.2f}\n"
                             f"   {dot(p['pnl'])} {p['pct']:+.2f}% | {p['pnl']:+.2f} USDT")
    if any((status.get(c.name) or {}).get("positions") for c in clients):
        lines.append(f"Tổng uPnL: {dot(tot)} {tot:+.2f} USDT")
        fee = sum((p.get("fee", 0) or 0) for c in clients for p in (status.get(c.name) or {}).get("positions") or [])
        lines.append(f"Fee: {fee:.2f} USDT")
    return "\n".join(lines)


def status_blocks(title=None, stamp=None, photos=None):
    """photos = {coin: "attach://..."} -> anh Health Bar / nen 1m cua coin nam ngay tren bang cua coin do."""
    blocks = [r_head(title)] if title else []
    G = status_groups()
    order = sorted(G, key=lambda k: -G[k]["val"])
    hide = set(cfg.get("status_hide") or []) & {k[0] for k in G}
    if len({k[0] for k in G}) >= 2 and not title:          # nhieu coin: o check chon coin nao hien bang
        if botst.get("rich_buttons") is not False:
            row = []
            for sym in dict.fromkeys(k[0] for k in order):
                row += [{"type": "button", "button": coin_check(sym, sym not in hide)}, " "]
            blocks.append(r_par(row[:-1]))
        if all(k[0] in hide for k in order):
            blocks.append(r_par(f"👆 Đã ẩn cả {len(order)} position — bấm tên coin để hiện."))
    else:
        hide = set()
    det = live.get("detail") or set()
    tgs = {t["symbol"]: t for t in chart_targets()} if G else {}
    for key in order:
        sym, sd = key
        g = G[key]
        if sym in hide:
            continue
        if live_view() in ("hb2", "hb3"):                  # Health Bar bang chu, khong can anh
            blocks.append(r_par(hb_parts(g, tgs.get(sym), sd, live_view())))
        elif photos and photos.get(sym):
            blocks.append({"type": "photo", "photo": {"type": "photo", "media": photos[sym]}})
        blocks.append(r_par(plan_note(sym)))               # template dang chay cua coin nay
        tn = trail_note(sym)
        if tn:
            blocks.append(r_par(tn))
        levs = sorted({float(x) for x in g["lev"]})
        lv = f"x{levs[0]:g}" if len(levs) == 1 else f"x{levs[0]:g}–{levs[-1]:g}"
        pct = g["pnl"] / g["val"] * 100 if g["val"] else 0.0
        first = acc_cell(len(g["accs"]), sym) if botst.get("rich_buttons") is not False else B(f"{len(g['accs'])} acc")
        S = [[[first, f"\n{dot(g['pnl'])}\u00a0{pct:+.2f}%"],
              [B(f"{side_vn(sd)} {coin_of(sym)}"), f" {lv}\nSize {g['val']:.0f}\nEntry {num(g['val'] / g['qty'])}"],
              B(f"{dot(g['pnl'])}\u00a0{g['pnl']:+.2f}")],
             [B("Fee"), "", B(f"{g['fee']:.2f}")]]
        rb = ((cfg.get("realized") or {}).get("by") or {}).get(sym)
        if rb:                                             # phan da dong (TP / SL / dong tay) cua coin nay
            S.insert(1, [B("Realized"), f"{len(rb['accs'])} acc đã đóng" + (" (ước tính)" if rb.get("est") else "\n(đã gồm phí)"),
                         B(f"{dot(rb['pnl'])}\u00a0{rb['pnl']:+.2f}")])
        blocks.append(r_table(STATUS_HEAD, S, STATUS_ALIGN))
        if sym in det:
            R = []
            for c in clients:
                for p in (status.get(c.name) or {}).get("positions") or []:
                    if p["symbol"] == sym:
                        R.append([[B(c.name), f"\n{dot(p['pnl'])}\u00a0{p['pct']:+.2f}%"],
                                  [B(f"{side_vn(p['side'])} {coin_of(p['symbol'])}"),
                                   f" x{p['lev']}\nSize {float(p['size']) * p['avg']:.0f}\nEntry {num(p['avg'])}"],
                                  B(f"{p['pnl']:+.2f}")])
            if R:
                blocks.append(r_table(STATUS_HEAD, R, STATUS_ALIGN))
    # acc khong co position / dang loi
    idle = []
    for c in clients:
        st = status.get(c.name) or {}
        if st.get("error"):
            idle.append([B(c.name), f"⚠️ {st['error']}", ""])
        elif not st.get("positions") and not G:
            bal = f"No Position\nAvai {st['balance']:.2f} USDT" if st.get("balance") is not None else "No Position"
            idle.append([B(c.name), bal, ""])
    if idle:
        blocks.append(r_table(STATUS_HEAD, idle, STATUS_ALIGN))
    elif not G and not clients:
        blocks.append(r_par("Chưa có sub account nào — dùng /addkey để thêm API key."))
    if stamp:
        blocks.append(r_foot(stamp))
    return blocks


def coin_check(sym, on):
    return {"text": f"{'✅' if on else '⬜'} {coin_of(sym)}", "callback_data": f"vs:{sym}"}


def acc_button(n, sym):
    on = sym in (live.get("detail") or set())
    return {"text": ("▾ " if on else "▸ ") + (f"{n} acc" if botst.get("rich_buttons") is not False else f"{n} acc {coin_of(sym)}"),
            "callback_data": f"dt:{sym}"}


TAKER_FEE = 0.0005         # phi dong lenh market (taker) cua Binance USDⓈ-M (muc thuong), de uoc tinh lai/lo du kien


def chip(text, good):
    """So co mau: vien nut xanh (lai) / do (lo) nam trong dong chu. Telegram khong nhan -> chu kem cham mau."""
    if botst.get("rich_buttons") is False:
        return f"{'🟢' if good else '🔴'} {text}"
    b = {"text": text, "callback_data": "noop"}
    if botst.get("chip_style") is not False:
        b["style"] = "success" if good else "danger"
    return {"type": "button", "button": b}


def hb_bar(frac, good, style):
    """v2: 10 o emoji mau. v3: 20 o unicode manh (khong xuong dong tren dien thoai)."""
    if style == "hb3":
        # Chu monospace (code) + khoi █ ░: moi o rong bang nhau tren moi dien thoai.
        # (▰ ▱ khong co trong font he thong -> iPhone muon font khac, o TP va SL lech kich thuoc)
        n = int(round(frac * 20))
        return [K(f"[{'█' * n}{'░' * (20 - n)}]"), f" {frac * 100:.0f}%"]
    n = int(round(frac * 10))
    return f"{('🟩' if good else '🟥') * n}{'⬜' * (10 - n)} {frac * 100:.0f}%"


def hb_parts(g, tg, sd, style="hb2"):
    """Health Bar bang chu: 2 thanh mau 'Toi TP' / 'Toi SL' + lai/lo du kien (tong cac acc, da tru phi)."""
    qty, entry = g["qty"], g["val"] / g["qty"]
    price = cur_price(tg) if tg else entry
    d = 1 if sd == "Buy" else -1
    pct = (price / entry - 1) * 100 * d if entry else 0.0
    up = g["pnl"]
    clamp = lambda x: min(1.0, max(0.0, x))
    parts = [f"{dot(up)} {coin_of(tg['symbol'] if tg else '')} {side_vn(sd)} · {num(price)} · {pct:+.2f}% · Entry {num(entry)}"]
    for icon, lab, key, full in (("🏁", "TP", "tp", "🟩"), ("💀", "SL", "sl", "🟥")):
        lv = (tg or {}).get(key)
        parts.append("\n")
        if not lv:
            parts += [f"{icon} {lab} chưa đặt"]
            continue
        exp = qty * (lv - entry) * d - g["fee"] - qty * lv * TAKER_FEE
        each = [(float(p["size"]), p["avg"], float(p.get(key) or 0), p.get("fee", 0) or 0)
                for _, p in acc_positions(tg["symbol"]) if p["side"] == sd]
        rng = ""
        if each and all(x[2] > 0 for x in each):           # moi acc 1 muc rieng (vd TP v2) -> cong tung acc
            exp = sum(q * (l - e) * d - f - q * l * TAKER_FEE for q, e, l, f in each)
            lo, hi = min(x[2] for x in each), max(x[2] for x in each)
            if num(lo) != num(hi):
                pc = lambda v: f"{(v / entry - 1) * 100:+.2f}".rstrip("0").rstrip(".")
                a, b = (lo, hi) if d > 0 else (hi, lo)
                rng = f"{icon} {lab} {num(a)}–{num(b)} ({pc(a)}…{pc(b)}%) "
        span = (lv - entry) * d if key == "tp" else (entry - lv) * d
        moved = (price - entry) * d if key == "tp" else (entry - price) * d
        frac = clamp(moved / span) if span > 0 else 0.0
        n = int(round(frac * 10))
        mv = (lv / entry - 1) * 100 if entry else 0.0       # TP / SL cach entry bao nhieu % (theo gia)
        parts += [rng or (f"{icon} {lab} {num(lv)} ({mv + 0:+.2f}%) " if round(mv, 2) else f"{icon} {lab} {num(lv)} (= entry) "), chip(f"{exp:+.2f}", exp >= 0),
                  "\n"] + (lambda b: b if isinstance(b, list) else [b])(hb_bar(frac, key == "tp", style))
    return parts


def acc_cell(n, sym):
    """Chu "5 acc" trong o bang la 1 nut bam (rich text kieu button) -> mo / dong bang tung acc cua coin do."""
    return {"type": "button", "button": acc_button(n, sym)}


def status_groups():
    """Gom position cua moi acc theo (coin, chieu) -> tong size, entry trung binh, tong PnL."""
    G = {}
    for c in clients:
        for p in (status.get(c.name) or {}).get("positions") or []:
            q = float(p["size"])
            g = G.setdefault((p["symbol"], p["side"]), {"qty": 0.0, "val": 0.0, "pnl": 0.0, "fee": 0.0, "lev": [], "accs": set()})
            g["qty"] += q; g["val"] += q * p["avg"]; g["pnl"] += p["pnl"]; g["fee"] += p.get("fee") or 0
            g["lev"].append(p.get("lev") or 1); g["accs"].add(c.name)
    return G


close_events = []         # (acc, coin, chieu, luc) khi position giam / mat ma khong phai tool dong


async def refresh_one(c):
    """Lay lai so du + position cua 1 acc vao bang status."""
    try:
        bal, pos = await c.snapshot()
        prev = status.get(c.name) or {}
        if prev.get("t") and not prev.get("error") and time.time() - prev["t"] < 60:
            now_q = {(p["symbol"], p["side"]): float(p["size"]) for p in pos}
            for p in prev.get("positions") or []:
                if now_q.get((p["symbol"], p["side"]), 0.0) < float(p["size"]) * 0.999:
                    close_events.append({"c": c, "sym": p["symbol"], "side": p["side"], "t": time.time()})
        status[c.name] = {"balance": bal, "positions": pos, "error": "", "t": time.time(),
                          "equity": getattr(c, "equity", None)}
        for p in pos:
            try:
                lev_know(c.name, p["symbol"], p["lev"])
            except Exception:
                pass
    except Exception as e:
        prev = status.get(c.name) or {}
        if not prev.get("error"):
            log(f"⚠️ {c.name}: không lấy được số dư / position từ Binance — {explain(e)}")
        status[c.name] = {"balance": prev.get("balance"), "positions": prev.get("positions", []),
                          "error": explain(e)[:120]}


async def status_loop():
    one = refresh_one
    t_sync = t_ins = time.time()
    while True:
        t_loop = time.time()
        try:
            if clients:
                await asyncio.gather(*(one(c) for c in clients))
            if clients and not busy["n"] and (cfg.get("realized") or {}).get("n") and not has_pos() \
                    and all((status.get(c.name) or {}).get("t", 0) > time.time() - 10 and
                            not (status.get(c.name) or {}).get("error") for c in clients):
                cfg["realized"] = {"pnl": 0.0, "fee": 0.0, "n": 0}   # dot position da dong het
                save_cfg()
            if clients and not busy["n"] and all((status.get(c.name) or {}).get("t", 0) > time.time() - 10 and
                                                 not (status.get(c.name) or {}).get("error") for c in clients):
                rz_tidy()
            if clients:
                tpsl_snap()
            record_balance()
            if time.time() - t_sync > 60:     # ~1 phut: dong ho may co the bi Windows chinh lai bat cu luc nao
                t_sync = time.time()
                await sync_time()
            if time.time() - t_ins > 600:     # ~10 phut
                t_ins = time.time()
                await load_instruments()
        except Exception as e:
            log(f"status loop: {e}")
        # han muc Binance: 2400 diem / phut moi IP, moi lan hoi 1 acc ton 5 diem -> nhieu acc thi hoi thua lai
        await asyncio.sleep(max(3, len(clients) * 0.25) if status_every() == 3 else max(0.2, 1 - (time.time() - t_loop)))


# ----------------------------------------------------------------------------
# Telegram: bot dieu khien (Bot API)
# ----------------------------------------------------------------------------
def allin_setting():
    """cfg['allin_lev'] -> None (chua dat) | ("max",) | ("lev", so)."""
    v = str(cfg.get("allin_lev") or "").strip().lower()
    if v == "max":
        return ("max",)
    try:
        f = float(v)
        return ("lev", f) if 1 <= f <= 200 else None
    except ValueError:
        return None


def lev_label():
    a = allin_setting()
    return "auto (tự chọn theo size)" if not a else ("max của coin" if a[0] == "max" else f"x{a[1]:g}")


HELP_TEXT = "📖 Các lệnh:\n" + "\n".join(f"{c} — {d}" for c, d in HELP_ITEMS)


def help_blocks():
    return [r_head(f"📖 Các lệnh — v{VERSION}"),
            r_table(["Lệnh", "Tác dụng"], [[K(c), d] for c, d in HELP_ITEMS])]


NUM_RE, COIN_RE = PLAIN_NUM, re.compile(r"^(?=.*[A-Za-z])[A-Za-z0-9]+$")


def fill_blocks(p, warn=None):
    sg = ("+", "-") if p["side"] == "Buy" else ("-", "+")
    none = "— chưa điền"
    rows = [["Lệnh", B(f"{side_vn(p['side'])} ({p['cmd']})")],
            ["Coin", B(p["coin"]) if p["coin"] else none],
            ["Size", "toàn bộ vốn, đòn bẩy max" if p["allin"] else (B(f"{p['size']:g} USDT") if p["size"] is not None else none)],
            ["TP", f"{sg[0]}{p['tp']:g}%" if p["tp"] is not None else none],
            ["SL", f"{sg[1]}{p['sl']:g}%" if p["sl"] is not None else none]]
    ex = fill_example(p)
    how = [[ex, fill_line(p, fill_apply(p, ex)[0])]]
    note = ((f"💡 {p['hint']}. " if p.get("hint") else "")
            + f"Gõ {fill_format(p['missing'])} vào ô chat, hoặc bấm nút ✏️ bên dưới. "
              f"Hết hạn sau {FILL_TTL // 60} phút; bấm ✖️ Huỷ hoặc gõ lệnh khác để huỷ.")
    return prompt_blocks(fill_title(p), rows, how, note, warn or p.get("warn"))


def fill_drop(chat):
    """Huy lenh dang dien do + xoa cac tin hoi cua no."""
    live.pop("fill", None)
    if (cfg.get("msg_track") or {}).get("fill", {}).get("mids"):
        track_new("fill", chat)


async def fill_ask(chat, p, warn=None):
    """Lenh go thieu / chua ro: bao ly do + nut de dien. Tu luc nay (trong FILL_TTL giay) tin chu ke tiep = phan can dien."""
    drop_inputs(chat)                      # o nhap khac dang cho (Close Custom Size, Custom TP-SL, Trailing): huy, tranh nham so
    warn = warn or p.get("warn")
    kb = {"inline_keyboard": [[{"text": f"✏️ Điền {fill_names(p['missing'])}", "callback_data": "fill"},
                               {"text": "✖️ Huỷ", "callback_data": "fillx"}]]}
    text = ((f"⚠️ {warn}\n" if warn else "") + fill_title(p) + "\n"
            f"Đang có: {fill_line(p)}\n"
            + (f"💡 {p['hint']}\n" if p.get("hint") else "")
            + f"Gõ {fill_format(p['missing'])} vào ô chat (vd {fill_example(p)}) hoặc bấm nút bên dưới. Hết hạn sau {FILL_TTL // 60} phút.")
    mid, _ = await _send_rich(chat, text, fill_blocks(p, warn), kb)
    live["fill"] = {**p, "t": p.get("t") or time.time(), "chat": str(chat), "mids": [mid]}
    track_new("fill", chat, mid)


async def fill_answer(chat, f, text):
    """Nguoi dung go phan con thieu -> du thi vao lenh ngay, chua dung thi hoi lai. Go ko / huy / cancel... -> huy."""
    if fill_cancel(text):
        fill_drop(chat)
        w = (text or "").strip().rstrip(".!").upper()
        more = (f" Muốn vào coin {w} thì gõ lệnh đầy đủ, vd {f['cmd']} {w.lower()} {'5 3' if f['allin'] else '1000 5 3'}."
                if COIN_TOK.match(w) and w + "USDT" in instruments else "")
        send(chat, f"✖️ Đã huỷ lệnh {f['cmd']} đang điền dở.{more}")
        return
    out, err = fill_apply(f, text)
    if err:
        return await fill_ask(chat, f, err)
    fill_drop(chat)
    cmd, side = f["cmd"], f["side"]
    if f["allin"]:
        log(f"🛒 {cmd} {out['coin']} {out['tp']:g} {out['sl']:g} (từ Telegram, điền phần thiếu)")
        await execute_order(out["coin"], 0, out["tp"], out["sl"], cmd, allin=("max",), side=side)
    else:
        log(f"🛒 {cmd} {out['coin']} {out['size']:g} {out['tp']:g} {out['sl']:g} (từ Telegram, điền phần thiếu)")
        await execute_order(out["coin"], out["size"], out["tp"], out["sl"], cmd, side=side)


def open_symbols():
    """Cac hop dong dang co position (theo so lieu tool dang nho)."""
    return {p["symbol"] for c in clients for p in (status.get(c.name) or {}).get("positions") or []}


def close_target(coin):
    """/close <coin> -> hop dong can dong: uu tien coin dang co position, roi ten co tren Binance, cuoi cung la dung ten da go."""
    cands = coin_cands(coin)
    for pool in (open_symbols(), instruments):
        for s in cands:
            if s in pool:
                return s
    return cands[0]


botst = {"ok": False, "err": "", "last": 0, "name": "", "token": ""}


def flood_wait():
    """So giay con phai cho theo lan 429 gan nhat cua Telegram (0 neu khong bi gioi han)."""
    f = botst.get("flood")
    return max(0.0, f[0] + f[1] - time.time()) if f else 0.0


async def _send(chat, text, kb=None):
    extra = {"reply_markup": kb} if kb else {}
    for attempt in range(1, 5):
        r = await bot_api("sendMessage", _quiet=True, chat_id=chat, text=text[:4000], **extra)
        if r.get("ok"):
            if attempt > 1:
                log(f"Bot đã gửi được tin sau {attempt} lần thử (mạng tới Telegram chập chờn)")
            return (r.get("result") or {}).get("message_id"), False
        desc = str(r.get("description"))
        if "Timeout" not in desc and "Connect" not in desc and "Disconnected" not in desc:
            break                      # loi tu Telegram (khong phai mang) -> thu lai vo ich
    log(f"⚠️ Bot không gửi được tin trả lời: {desc}")
    return None, False


async def _send_rich(chat, text, blocks, kb=None, rebuild=None):
    """Thu gui Rich Message; khong duoc thi gui ban chu. rebuild(): dung lai blocks khi Telegram chua nhan block details."""
    extra = {"reply_markup": kb} if kb else {}
    if cfg.get("widgets", True) and botst.get("rich") is not False:
        for _ in range(3):
            r = await bot_api("sendRichMessage", _quiet=True, chat_id=chat, rich_message={"blocks": blocks}, **extra)
            if r.get("ok"):
                botst["rich"] = True
                return (r.get("result") or {}).get("message_id"), True
            desc = str(r.get("description"))
            if "Too Many Requests" in desc:
                log(f"Telegram đang giới hạn tốc độ gửi tin (chờ {flood_wait():.0f}s) — bỏ qua tin này")
                return None, False
            if rebuild and "style" in desc.lower() and botst.get("chip_style") is not False:
                botst["chip_style"] = False
                log(f"Telegram không nhận màu nút ({desc[:100]}) — hiện số không màu")
                blocks, kb2 = rebuild()
                extra = {"reply_markup": kb2} if kb2 else {}
                continue
            if rebuild and "button" in desc.lower() and botst.get("rich_buttons") is not False:
                botst["rich_buttons"] = False
                log(f"Telegram không nhận nút trong tin ({desc[:100]}) — chuyển nút xuống dưới tin")
                blocks, kb2 = rebuild()
                extra = {"reply_markup": kb2} if kb2 else {}
                continue
            if rebuild and "detail" in desc.lower() and botst.get("rich_details") is not False:
                botst["rich_details"] = False
                log(f"Telegram không nhận khối thu gọn ({desc[:100]}) — gửi bảng đầy đủ")
                blocks, kb2 = rebuild()
                extra = {"reply_markup": kb2} if kb2 else {}
                continue
            if "Timeout" in desc or "Connect" in desc or "Disconnected" in desc:
                continue               # loi mang -> thu lai
            if "not found" in desc.lower() or "404" in desc:
                botst["rich"] = False     # Bot API chua co sendRichMessage -> thoi khong thu nua
            log(f"Rich message bị Telegram từ chối ({desc[:120]}) — gửi bản chữ thay thế")
            break
    return await _send(chat, text, kb)


# --- /status tu cap nhat: tool sua thang vao tin /status moi nhat ---
live = {"chat": None, "mid": None, "rich": True, "sig": "", "t": 0.0, "wait": 0.0, "confirm": None}


CLOSE_PCTS = [10, 30, 50, 70, 100]


CONFIRM_SECS = 15


def live_kb():
    """Ban phim duoi tin /status: chon % -> hien nut Xac nhan trong 15 giay."""
    if not has_pos():
        return None
    cf = live.get("confirm")
    if cf and cf[1] > time.time():
        return {"inline_keyboard": [
            [{"text": f"⚠️ Đóng {cf[0]}% TẤT CẢ position?", "callback_data": "noop"}],
            [{"text": f"✅ Xác nhận đóng {cf[0]}%", "callback_data": f"ok:{cf[0]}"},
             {"text": "✖ Huỷ", "callback_data": "no"}]]}
    menu = live.get("menu")
    mark = lambda on, t: ("▾ " if on else "") + t
    rows = []
    if botst.get("rich_buttons") is False:            # Telegram chua nhan nut trong tin -> nut "5 acc" o duoi
        G = status_groups()
        hide = set(cfg.get("status_hide") or [])
        if len(G) >= 2:
            rows.append([coin_check(sym, sym not in hide) for sym in dict.fromkeys(k[0] for k in G)][:4])
        rows.append([acc_button(len(g["accs"]), sym) for (sym, _), g in G.items() if sym not in hide][:4])
    MAIN = [("close", "Close Order"), ("trail", "Trailing Stop"), ("tpsl", "Edit TP & SL"), ("tpl", "Order Template")]
    top = "tpsl" if menu in ("tp", "sl") else menu
    if not top:                                       # dang dong: moi nut chinh 1 dong
        rows += [[{"text": t, "callback_data": f"m:{k}"}] for k, t in MAIN]
        return {"inline_keyboard": rows}
    # dang mo 1 nut chinh: chi hien nut do (▾) + cac nut phu cua no, an cac nut chinh khac
    rows.append([{"text": "▾ " + dict(MAIN)[top], "callback_data": f"m:{top}"}])
    pos = pos_list()
    if len(pos) > 1:                                  # nhieu coin: chon position truoc (moi coin 1 dong)
        sel = sel_sym()
        if not sel:
            for sym, sd, pnl in pos:
                rows.append([{"text": f"{side_vn(sd)} {coin_of(sym)}   {dot(pnl)} {pnl:+.2f}", "callback_data": f"ps:{sym}"}])
            return {"inline_keyboard": rows}
        sd = next((x[1] for x in pos if x[0] == sel), "Buy")
        rows.append([{"text": f"▾ {side_vn(sd)} {coin_of(sel)}  (bấm để chọn coin khác)", "callback_data": "ps:"}])
    if top == "close":
        rows.append([{"text": f"{p}%", "callback_data": f"cp:{p}"} for p in CLOSE_PCTS])
        rows.append([{"text": "Close Custom Size", "callback_data": "cc"}])
    elif top == "tpl":
        rows.append([{"text": "👇 chọn template ở bảng bên dưới", "callback_data": "noop"}])
    elif top == "trail":
        rows.append([{"text": "✏️ Custom Trailing (Callback · Size · Activation)", "callback_data": "ctr"}])
        rows.append([{"text": f"{p}%", "callback_data": f"tr:{p}"} for p in TRAIL_PCTS])
        if trail_has(sel_sym() or pos[0][0]):
            rows.append([{"text": "Remove Trailing", "callback_data": "tr:0"}])
    elif menu == "tpsl":                              # chua chon TP hay SL
        rows.append([{"text": "✏️ Enter custom TP-SL", "callback_data": "ctp"}])
        rows.append([{"text": "Edit TP", "callback_data": "m:tp"}])
        rows.append([{"text": "Edit SL", "callback_data": "m:sl"}])
    else:                                             # dang mo Edit TP hoac Edit SL: an nut con lai
        rows.append([{"text": "▾ Edit " + menu.upper(), "callback_data": f"m:{menu}"}])
        rows.append([{"text": f"{p}%", "callback_data": f"{menu}:{p}"} for p in TPSL_PCTS])
        rows.append([{"text": f"Remove {menu.upper()}", "callback_data": f"{menu}:0"}])     # 0 = go TP/SL
    return {"inline_keyboard": rows}


TPSL_PCTS = (1, 3, 5, 7, 10)       # % tinh tu gia entry cua tung position


def pos_list():
    """[(coin, chieu, tong uPnL)] cac position dang mo, size lon truoc."""
    G = status_groups()
    return [(k[0], k[1], G[k]["pnl"]) for k in sorted(G, key=lambda k: -G[k]["val"])]


def sel_sym():
    """Coin dang chon de Close / Edit TP & SL. Chi 1 coin -> tu chon coin do."""
    pos = pos_list()
    if len(pos) == 1:
        return pos[0][0]
    sel = live.get("sel")
    return sel if any(x[0] == sel for x in pos) else None


async def set_tpsl_all(kind, pct, only=None):
    if only:                                   # sua TP / SL tay -> template cu khong con dung
        (cfg.get("tpl_applied") or {}).pop(only, None)
        cfg.setdefault("tpsl_src", {})[only] = "Edit TP/SL"
        for x in [k for k, pl in (cfg.get("plans") or {}).items() if pl.get("sym") == only and pl.get("type") != "trail"]:
            cfg["plans"].pop(x)
        save_cfg()
    return await _set_tpsl_all(kind, pct, only)


_live_lock = []                 # 1 lan sua tin /status tai 1 thoi diem (vong cap nhat va nut bam khong de len nhau)


def live_lock():
    if not _live_lock:
        _live_lock.append(asyncio.Lock())    # tao trong vong lap dang chay (an toan voi Python cu)
    return _live_lock[0]


async def kb_now():
    """Chi doi hang nut duoi tin /status — goi nho, khong tai lai anh -> nut phan hoi ngay."""
    if not live["mid"]:
        return
    async with live_lock():
        r = await bot_api("editMessageReplyMarkup", _quiet=True, chat_id=live["chat"], message_id=live["mid"],
                          reply_markup=live_kb() or {"inline_keyboard": []})
        desc = str(r.get("description"))
        if r.get("ok") or "not modified" in desc:
            live["sig"] = live_sig()          # vong cap nhat khong can sua lai
        elif "Too Many Requests" in desc:
            ra = float((r.get("parameters") or {}).get("retry_after") or 10)
            live["wait"] = max(live.get("wait", 0), time.time() + ra + 1)
        else:
            live_refresh_now()
        return r


async def kb_answer(answer, text=""):
    """Doi hang nut roi moi tat vong xoay tren nut: Telegram dang gioi han thi bao ro thay vi im lang."""
    r = await kb_now() or {}
    if "Too Many Requests" in str(r.get("description")):
        ra = float((r.get("parameters") or {}).get("retry_after") or 10)
        until = datetime.fromtimestamp(time.time() + ra).strftime("%H:%M")
        return await answer(f"⏳ Telegram đang giới hạn bot tới khoảng {until} — nút chưa đổi được. "
                            "Lệnh vẫn chạy trên Binance; thử lại sau giờ đó.", True)
    return await answer(text)


def live_note(r, how):
    """Nhat ky 30 lan sua tin /status gan nhat (cho lenh /debug)."""
    d = live.setdefault("log", deque(maxlen=30))
    d.append((time.time(), how, bool(r.get("ok")), str(r.get("description") or "")[:90]))


async def edit_now():
    """Sua ca tin /status ngay (dung khi doi Health Bar / 1m Candle), khong cho vong cap nhat."""
    if not live["mid"]:
        return
    async with live_lock():
        sig = live_sig()
        r = await live_edit(live["chat"], live["mid"], live["rich"])
        live_note(r, "nút")
        if r.get("ok") or "not modified" in str(r.get("description")):
            live.update(sig=sig, t=time.time())
        else:
            live_refresh_now()


def live_refresh_now():
    """Sua lai tin /status ngay — nhung KHONG bo qua thoi gian Telegram bat cho (neu dang bi gioi han)."""
    live.update(sig="", t=0.0)
    if live.get("wait", 0) < time.time():
        live["wait"] = 0.0


async def handle_callback(cq):
    """Bam nut duoi tin /status."""
    async def answer(text="", alert=False):
        await bot_api("answerCallbackQuery", _quiet=True, callback_query_id=cq["id"], text=text[:190], show_alert=alert)
    owner = str(cfg["bot_owner_id"] or "").strip()
    cq_chat = (cq.get("message") or {}).get("chat") or {}
    if not owner or str((cq.get("from") or {}).get("id")) != owner or (cq_chat and str(cq_chat.get("id")) != owner):
        log(f"🚫 Bỏ qua nút bấm từ user {(cq.get('from') or {}).get('id')} — không phải chủ bot")
        return await answer("Bạn không có quyền dùng bot này", True)
    data = cq.get("data") or ""
    mid = (cq.get("message") or {}).get("message_id")
    if data.startswith("del:") or data == "del-cancel":        # /delkey: Xoa / Giu lai
        return await key_callback(cq, data, answer)
    if mid and mid == live.get("mid"):
        live["seen"] = time.time()             # vua thao tac -> /status tu cap nhat nhanh lai
    if data == "noop":
        return await answer()
    if data.startswith("pr:"):                 # /resetper: xac nhan / huy / quay ve moc cu
        return await per_reset_cb(cq, data, answer)
    if data.startswith("rn:"):                 # /rename: xac nhan / huy
        return await rename_cb(cq, data, answer)
    if data.startswith("hx:"):                 # Position History: mo / dong chi tiet 1 lenh
        info = per_msgs.setdefault(mid, {"mode": "sep", "photo": None})
        op = set(info.get("open") or set())
        op.symmetric_difference_update({data[3:]})
        info["open"] = op
        asyncio.create_task(answer())
        return await per_edit((cq.get("message") or {}).get("chat", {}).get("id") or cfg["bot_owner_id"], mid, "h")
    if data == "ph" or data.startswith("pf:"):
        kind = "h" if data == "ph" else data[3:]
        if kind not in ("d", "w", "m", "h"):
            return await answer()
        await answer("Đang tải…")
        return await per_edit((cq.get("message") or {}).get("chat", {}).get("id") or cfg["bot_owner_id"], mid, kind)
    if data == "fill":                         # lenh go thieu: bam nut -> mo o nhap cho phan con thieu
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        f = live.get("fill")
        if not f or time.time() - f["t"] >= FILL_TTL or mid not in f.get("mids", ()):
            asyncio.create_task(bot_api("editMessageReplyMarkup", _quiet=True, chat_id=chat, message_id=mid))
            return await answer(f"Hết hạn ({FILL_TTL // 60} phút) — gõ lại lệnh đầy đủ", True)
        await answer()
        m2, _ = await _send(chat, f"✏️ Gõ {fill_format(f['missing'])} cho lệnh {fill_line(f)}:",
                            {"force_reply": True, "input_field_placeholder": f"{fill_format(f['missing'])} — vd {fill_example(f)}"})
        f["mids"].append(m2)
        track_add("fill", chat, m2)
        return
    if data == "fillx":                        # lenh go thieu: bam Huy
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        f = live.get("fill")
        if f and mid in f.get("mids", ()):
            fill_drop(chat)
            return await answer(f"Đã huỷ lệnh {f['cmd']} đang điền dở")
        asyncio.create_task(bot_api("editMessageReplyMarkup", _quiet=True, chat_id=chat, message_id=mid))
        return await answer("Lệnh này đã hết hạn hoặc đã huỷ")
    if data.startswith("om:"):
        try:
            _, sd, coin, tp, sl, ts = data.split(":")
            tp, sl, ts = float(tp), float(sl), int(ts)
        except ValueError:
            return await answer()
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        if mid in om_used:
            return await answer("Đã bấm nút này rồi", True)
        if time.time() - ts > OM_TTL:
            return await answer(f"Nút đã hết hạn ({OM_TTL // 60} phút) — gửi lại lệnh nếu vẫn muốn vào", True)
        om_used.add(mid)
        await bot_api("editMessageReplyMarkup", _quiet=True, chat_id=chat, message_id=mid)   # go nut khoi tin
        symbol = await resolve_symbol(coin)
        price = (await get_price(symbol))[0] if symbol else None
        if not price:
            om_used.discard(mid)
            return await answer(f"Không lấy được giá {coin} — thử lại sau vài giây", True)
        side = "Buy" if sd == "B" else "Sell"
        size = min_usdt(symbol, price)       # tinh lai theo gia hien tai
        await answer(f"Đang mở {side_vn(side)} {coin} size tối thiểu {size:g} USDT…")
        log(f"🛒 Open Minimum Order: {side_vn(side)} {coin} {size:g} USDT, TP {tp:g}% SL {sl:g}% (nút dưới tin lỗi)")
        await execute_order(coin, size, tp, sl, "/buy" if side == "Buy" else "/sell", side=side)
        return
    if data in ("trtp:1", "trtp:0"):           # Trailing: go TP hay giu TP
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        pend = live.pop("tr_pending", None)
        track_new("tr_confirm", chat)
        if not pend or pend[4] < time.time():
            return await answer("Hết hạn — bấm lại Trailing Stop", True)
        keep = data == "trtp:0"
        asyncio.create_task(answer("Đang đặt trailing…" if keep else "Đang gỡ TP và đặt trailing…"))
        log(f"🧵 Trailing {pend[0]}: {'giữ TP' if keep else 'gỡ TP'} (nút)")
        return await trail_apply(chat, pend[0], pend[1], pend[2], pend[3], tp_choice=not keep)
    if data in ("ctpok", "ctpno"):             # tra loi canh bao Custom TP-SL
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        pend = live.pop("ctp_pending", None)
        track_new("ctp_confirm", chat)
        if data == "ctpno" or not pend or pend[3] < time.time():
            return await answer("Đã huỷ — gõ lại TP SL khác" if data == "ctpno" else "Hết hạn — bấm lại Enter custom TP-SL",
                                data != "ctpno")
        asyncio.create_task(answer("Đang đặt…"))
        return await ctp_apply(chat, pend[0], pend[1], pend[2], force=True)
    if data in ("tplok", "tplno"):             # tra loi canh bao Order Template
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        pend = live.pop("tpl_pending", None)
        track_new("tpl_confirm", chat)         # xoa tin canh bao
        if data == "tplno" or not pend:
            return await answer("Đã huỷ" if data == "tplno" else "Hết hạn — bấm lại template", data != "tplno")
        k, sym, exp = pend
        if exp < time.time():
            return await answer("Hết hạn — bấm lại template", True)
        asyncio.create_task(answer("Đang áp dụng…"))
        live["menu"] = None
        asyncio.create_task(kb_now())
        asyncio.create_task(tpl_info_show(chat, False))
        msg = await apply_template(k, sym)
        live_refresh_now()
        send(chat, msg)
        return
    if data.startswith("st:"):                 # /setting: mo 1 muc / quay lai
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        asyncio.create_task(answer())
        return await setting_show(chat, mid, page=data[3:] or None)
    if data.startswith("v:"):                  # /setting -> kieu hien thi /status
        want = data[2:]
        if want not in dict(VIEWS):
            return await answer()
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        cfg["view"] = want; save_cfg()
        log(f"⚙️ Hiển thị /status: {dict(VIEWS)[want]} (từ Telegram)")
        asyncio.create_task(answer(dict(VIEWS)[want]))
        await setting_show(chat, mid, f"✅ /status hiển thị {dict(VIEWS)[want]}.")
        tgs = [t for t in chart_targets() if t.get("entry")]
        if live.get("mid"):
            try:
                if tgs:
                    await render_view(tgs)
            except Exception as e:
                log(f"chart /status: {type(e).__name__}: {str(e)[:100]}")
            await edit_now()                   # doi ngay tin /status dang chay
        return
    if data in ("wsx:1", "wsx:0"):             # /setting -> gui lenh qua WebSocket
        cfg["ws_orders"] = data == "wsx:1"; save_cfg()
        log(f"⚙️ Gửi lệnh qua WebSocket: {'Bật' if ws_on() else 'Tắt'} (từ Telegram)")
        asyncio.create_task(answer("Đã lưu"))
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        n_ok = sum(1 for w in ws_trade.values() if w.ready())
        note = (f"✅ Gửi lệnh qua WebSocket: Bật — {n_ok}/{len(clients)} acc đã kết nối." if ws_on()
                else "✅ Gửi lệnh qua WebSocket: Tắt — lệnh đi đường thường.")
        return await setting_show(chat, mid, note)
    if data.startswith("rs:"):                 # /setting -> nhip cham sau 1 gio
        try:
            v = int(data[3:])
        except ValueError:
            return await answer()
        if v not in SLOW_CHOICES:
            return await answer()
        cfg["refresh_slow"] = v; save_cfg()
        log(f"⚙️ /status sau 1 giờ: {v}s/lần (từ Telegram)")
        asyncio.create_task(answer(f"Sau 1 giờ: {v}s"))
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        return await setting_show(chat, mid, f"✅ Sau 1 giờ: {v}s / lần.")
    if data.startswith("rf:"):                 # /setting -> Auto Refresh content
        try:
            v = int(data[3:])
        except ValueError:
            return await answer()
        if v not in REFRESH_CHOICES:
            return await answer()
        cfg["refresh"] = v; save_cfg()
        live.pop("every_until", None)          # ap dung ngay nhip moi
        log(f"⚙️ Auto Refresh content: {v}s (từ Telegram)")
        asyncio.create_task(answer(f"Auto Refresh: {v}s"))
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        return await setting_show(chat, mid, f"✅ 1 giờ đầu sau khi mở lệnh: {v}s / lần.")
    if data in ("cc", "ccm"):
        chat = ((cq.get("message") or {}).get("chat") or {}).get("id") or cfg["bot_owner_id"]
        if data == "cc":
            sym = sel_sym()
            if not sym:
                return await answer("Chọn position trước", True)
            asyncio.create_task(answer())
            live["menu"] = None
            drop_inputs(chat, keep="cc")
            asyncio.create_task(kb_now())
            return await cc_ask(chat, symbol=sym)
        info = cc_info((live.get("cc") or {}).get("symbol"))
        if not info or not live.get("cc"):
            return await answer("Hết hạn — bấm lại Close Custom Size", True)
        asyncio.create_task(answer(f"Đang đóng {info['min']:.2f} USDT…"))
        await bot_api("editMessageReplyMarkup", _quiet=True, chat_id=chat, message_id=mid)
        return await cc_close(chat, info["min"])
    if data.startswith("tpl:"):                # Order Template
        k = data[4:]
        sym = sel_sym()
        if not sym:
            return await answer("Chọn position trước", True)
        if k != "x" and k not in TEMPLATES:
            return await answer()
        chat = live["chat"] or cfg["bot_owner_id"]
        hits = template_hits(k, sym) if k != "x" else []
        if hits:                               # se khop lenh ngay -> hoi truoc
            asyncio.create_task(answer())
            live["tpl_pending"] = (k, sym, time.time() + 60)
            txt = (f"⚠️ Kích hoạt {TEMPLATES[k][0]} cho {coin_of(sym)} sẽ KHỚP LỆNH NGAY:\n" + "\n".join(hits)
                   + "\n\nBạn muốn tiếp tục? (nút hết hạn sau 60 giây)")
            rm, _ = await _send(chat, txt, {"inline_keyboard": [[{"text": "✅ Tiếp tục", "callback_data": "tplok"},
                                                                 {"text": "✖ Cancel", "callback_data": "tplno"}]]})
            track_new("tpl_confirm", chat, rm)
            return
        asyncio.create_task(answer("Đang áp dụng…" if k != "x" else "Đang huỷ…"))
        live["menu"] = None
        asyncio.create_task(kb_now())
        asyncio.create_task(tpl_info_show(chat, False))
        msg = await (cancel_plans(sym) if k == "x" else apply_template(k, sym))
        live_refresh_now()
        send(chat, msg)
        return
    if data == "tplclose":                     # nut Dong o bang Order Template
        live["menu"] = None
        asyncio.create_task(tpl_info_show(live["chat"] or cfg["bot_owner_id"], False))
        return await kb_answer(answer)
    if mid != live["mid"]:
        return await answer("Tin này đã cũ — gõ /status để có tin mới", True)
    if data == "no":
        live["confirm"] = None
        return await kb_answer(answer, "Đã huỷ")
    if data.startswith("vs:"):                 # o check: hien / an bang cua 1 coin tren /status
        sym = data[3:]
        open_syms = {k[0] for k in status_groups()}
        hide = set(cfg.get("status_hide") or []) & open_syms
        hide.symmetric_difference_update({sym})
        cfg["status_hide"] = sorted(hide)
        save_cfg()
        asyncio.create_task(answer())
        return await edit_now()
    if data.startswith("dt"):                  # mo / dong bang chi tiet tung acc cua 1 coin
        sym = data[3:]
        det = set(live.get("detail") or set())
        det.symmetric_difference_update({sym})
        live["detail"] = det
        asyncio.create_task(answer())
        return await edit_now()
    if data.startswith("ps:"):                 # chon position cho Close Order / Edit TP & SL / Order Template
        live["sel"] = data[3:] or None
        if live.get("menu") == "tpl":
            asyncio.create_task(tpl_info_show(live["chat"] or cfg["bot_owner_id"], bool(live["sel"])))
        return await kb_answer(answer)
    if data.startswith("m:"):                  # mo / dong cac hang nut phu
        want, cur = data[2:], live.get("menu")
        if want not in ("close", "tpsl", "tp", "sl", "tpl", "trail"):
            return await answer()
        if want == "tpsl":
            live["menu"] = None if cur in ("tpsl", "tp", "sl") else "tpsl"
        elif want in ("close", "tpl", "trail"):
            live["menu"] = None if cur == want else want
        else:                                  # Edit TP / Edit SL trong menu Edit TP & SL
            live["menu"] = "tpsl" if cur == want else want
        if want in ("close", "tpsl", "tpl", "trail") and live["menu"] == want:
            live["sel"] = None                 # mo menu moi -> chon lai position
        if (live["menu"] == "tpl") != (cur == "tpl"):      # mo / dong Order Template -> hien / xoa bang mo ta
            asyncio.create_task(tpl_info_show(live["chat"] or cfg["bot_owner_id"], live["menu"] == "tpl"))
        live["confirm"] = None
        drop_inputs(live["chat"] or cfg["bot_owner_id"])     # roi menu -> xoa tin hoi dang treo
        return await kb_answer(answer)
    if data == "ctr" or data.startswith("tr:"):   # Trailing Stop
        sym = sel_sym()
        if not sym:
            return await answer("Chọn position trước", True)
        chat = live["chat"] or cfg["bot_owner_id"]
        drop_inputs(chat, keep="ctr" if data == "ctr" else None)
        if data == "ctr":
            live["menu"] = None
            asyncio.create_task(kb_answer(answer))
            return await trail_ask(chat, sym)
        try:
            rate = int(data[3:])
        except ValueError:
            return await answer()
        if rate and rate not in TRAIL_PCTS:
            return await answer()
        if not rate:
            asyncio.create_task(answer("Đang gỡ Trailing Stop…"))
            log(f"🧹 Gỡ Trailing Stop {sym} (nút dưới /status)")
            msg = await trail_remove(sym)
            live["menu"] = None
            live_refresh_now()
            send(chat, msg)
            return
        asyncio.create_task(answer(f"Đang đặt Trailing Stop {rate}%…"))
        return await trail_apply(chat, sym, rate)
    if data == "ctp":                          # Edit TP & SL -> Enter custom TP-SL
        sym = sel_sym()
        if not sym:
            return await answer("Chọn position trước", True)
        live["menu"] = None
        drop_inputs(live["chat"] or cfg["bot_owner_id"], keep="ctp")
        asyncio.create_task(kb_answer(answer))
        return await ctp_ask(live["chat"] or cfg["bot_owner_id"], sym)
    if data.startswith(("tp:", "sl:")):
        kind, _, val = data.partition(":")
        if not val.isdigit() or int(val) not in (0,) + tuple(TPSL_PCTS):
            return await answer()
        if not sel_sym():
            return await answer("Chọn position trước", True)
        if int(val):
            await answer(f"Đang đặt {kind.upper()} {val}% từ entry…")
            log(f"🎯 Đặt {kind.upper()} {val}% từ entry (nút dưới /status)")
        else:
            await answer(f"Đang gỡ {kind.upper()}…")
            log(f"🧹 Gỡ {kind.upper()} (nút dưới /status)")
        sym = sel_sym()
        if not sym:
            return await answer("Chọn position trước", True)
        msg = await set_tpsl_all(kind, int(val), sym)
        live["menu"] = "tpsl"
        live.update(png_sym=None)              # ve lai chart voi vach TP/SL moi
        live_refresh_now()
        send(live["chat"] or cfg["bot_owner_id"], msg)
        return
    kind, _, val = data.partition(":")
    try:
        pct = int(val)
    except ValueError:
        return await answer()
    if pct not in CLOSE_PCTS:
        return await answer()
    if kind in ("cp", "ok"):                   # bam % la dong ngay, khong hoi xac nhan (gia chay nhanh)
        sym = sel_sym()
        if not sym:
            return await answer("Chọn position trước", True)
        live["confirm"] = None
        live["menu"] = None
        t0 = time.time()
        log(f"✂️ Đóng {pct}% {sym} (nút dưới /status)")
        asyncio.create_task(answer(f"Đang đóng {pct}% {coin_of(sym)}…"))
        if pct == 100:
            send_rich(live["chat"] or cfg["bot_owner_id"], *(await close_all(sym, t0)))
            live_refresh_now()
            return
        msg = await close_partial(pct, sym, t0)
        live_refresh_now()
        send(live["chat"] or cfg["bot_owner_id"], "✂️ " + msg)


REFRESH_CHOICES = (1, 3, 5, 10)


SLOW_CHOICES = (10, 30, 60)


FAST_FOR = 3600            # sua nhanh trong 1 gio sau lan mo lenh gan nhat


def slow_s():
    try:
        v = int(float(cfg.get("refresh_slow") or 10))
    except (TypeError, ValueError):
        v = 10
    return v if v in SLOW_CHOICES else 10


def refresh_s():
    """Nhip tu cap nhat chung cho moi noi dung tu sua (/status, Bar v1, chart 1m) — chon trong /setting."""
    try:
        v = int(float(cfg.get("refresh") or 3))
    except (TypeError, ValueError):
        v = 3
    return v if v in REFRESH_CHOICES else 3


LIVE_BEAT = 60         # so lieu khong doi van sua moi 60s de thay gio cap nhat


def live_sig():
    return (json.dumps([status_blocks(), live_kb()], ensure_ascii=False)
            + f"|{live.get('png_v', 0) if live.get('pngs') else 0}|{live_view()}|{photo_paused()}|{sorted(live.get('detail') or [])}|{live.get('sel')}")


def view_buttons():
    """3 nut chon kieu hien thi tren 1 dong, kieu dang chon co dau ✅."""
    v = live_view()
    return [{"text": ("✅ " if v == k else "⬜ ") + t, "callback_data": f"v:{k}"}
            for k, t in (("c1", "1m 📊"), ("hb", "Bar v1"), ("hb2", "Bar v2"))]


def live_every():
    """Nhip sua tin /status: theo /setting khi dang dung; tu cham lai khi lau khong thao tac
    (sua tin lien tuc ca ngay de bi Telegram khoa bot hang gio)."""
    if not has_pos():
        return None                            # khong co position -> khong tu sua (chi sua khi so lieu doi)
    base = live_base()
    if time.time() < live.get("every_until", 0):
        base = max(base, live.get("every", base))
    return base


def live_base():
    """Nhip theo /setting: nhip nhanh trong 1 gio sau lan mo lenh gan nhat, sau do nhip cham."""
    fast = time.time() - float(cfg.get("live_opened") or 0) < FAST_FOR
    return refresh_s() if fast else slow_s()


def live_limited():
    """Dang phai sua cham hon cai dat vi Telegram vua gioi han toc do sua tin (429)?"""
    return time.time() < live.get("every_until", 0) and live.get("every", 0) > live_base()


def status_every():
    """Nhip hoi Binance so du + position: 3s; 1s khi tin /status dang tu sua 1s/lan (de so lieu doi kip moi giay)."""
    return 1 if (live.get("mid") and live_every() == 1 and len(clients) <= 5) else 3


def live_stamp():
    e = live_every() if live.get("mid") else refresh_s()
    tail = f" · {e}s/lần" if e and live.get("mid") else ""
    if tail and live_limited():
        tail += f" (Telegram giới hạn tới {datetime.fromtimestamp(live['every_until']).strftime('%H:%M')})"
    return f"Last Update: {datetime.now().strftime('%H:%M:%S')}{tail}"


def live_stop(why=""):
    if live["mid"] and why:
        log(f"Dừng tự cập nhật tin /status: {why}")
    live.update(chat=None, mid=None)
    if cfg.get("live_msg"):
        cfg["live_msg"] = None
        save_cfg()


async def tg_delete(chat, mids):
    """Xoa cac tin trong chat (tin cua bot va tin lenh ban go). -> True neu xoa duoc het."""
    mids = sorted({int(x) for x in mids if x})
    if not mids or not chat:
        return True
    r = await bot_api("deleteMessages", _quiet=True, chat_id=chat, message_ids=mids[:100])
    if r.get("ok"):
        return True
    ok = True
    for x in mids:                     # Bot API cu chua co deleteMessages -> xoa tung tin
        r = await bot_api("deleteMessage", _quiet=True, chat_id=chat, message_id=x)
        ok = ok and bool(r.get("ok"))
    return ok


def track_new(key, chat, *mids, also_old=()):
    """Bat dau nhom tin moi cho lenh key (/status, /per, /update, /start...) va xoa nhom tin cu cua lenh do."""
    tr = cfg.setdefault("msg_track", {})
    old = tr.get(key) or {}
    tr[key] = {"chat": str(chat), "mids": [int(m) for m in mids if m]}
    save_cfg()
    gone = [m for m in (old.get("mids") or []) + list(also_old) if m and int(m) not in tr[key]["mids"]]
    if gone:
        asyncio.create_task(tg_delete(old.get("chat") or str(chat), gone))


def track_add(key, chat, *mids):
    tr = cfg.setdefault("msg_track", {})
    g = tr.setdefault(key, {"chat": str(chat), "mids": []})
    g["mids"] += [int(m) for m in mids if m]
    save_cfg()


def drop_inputs(chat, keep=None):
    """Bam sang nut khac -> xoa tin hoi dang treo (Custom Trailing / Custom TP-SL / Close Custom Size) va huy o nhap."""
    for k, groups in (("ctr", ("ctr",)), ("ctp", ("ctp", "ctp_confirm")), ("cc", ("cc",)),
                      ("tr_pending", ("tr_confirm",))):
        if k == keep:
            continue
        live.pop(k, None)
        if k == "ctp":
            live.pop("ctp_pending", None)
        for g in groups:
            if (cfg.get("msg_track") or {}).get(g, {}).get("mids"):
                track_new(g, chat)


def clear_prompts(chat):
    """Gui /status moi -> xoa cac tin hoi / canh bao / bang template dang treo va huy o nhap dang cho."""
    for k in ("ctp", "cc", "ctr", "ctp_pending", "tpl_pending", "tr_pending"):
        live.pop(k, None)
    for g in ("ctp", "ctp_confirm", "cc", "ctr", "wsc", "tpl_confirm", "tpl_info", "tr_confirm"):
        if (cfg.get("msg_track") or {}).get(g, {}).get("mids"):
            track_new(g, chat)


async def start_live(chat, user_mid=None):
    old = (live["chat"], live["mid"], live["rich"])
    clear_prompts(chat)
    live_stop()
    live["confirm"] = None
    live["menu"] = None
    live["detail"] = set()                     # mac dinh: gon, an bang tung acc
    live["sel"] = None
    live.update(pngs=None, png_sym=None)
    mid, rich = await _send_rich(chat, status_text() + "\n" + live_stamp(), status_blocks(stamp=live_stamp()), live_kb(),
                                 rebuild=lambda: (status_blocks(stamp=live_stamp()), live_kb()))
    if mid:
        live.update(chat=chat, mid=mid, rich=rich, t=time.time(), wait=0.0, photo_fail=0, photo_off_until=0, start=time.time(),
                    sig=json.dumps([status_blocks(), live_kb()], ensure_ascii=False) + "|0")   # "|0": chua kem bieu do
        cfg["live_msg"] = [chat, mid, rich]
        save_cfg()
        track_new("status", chat, mid, user_mid, also_old=[old[1]] if str(old[0]) == str(chat) else [])
    elif old[1]:                       # khong gui duoc tin moi -> giu tin cu, danh dau da ngung
        asyncio.create_task(live_edit(*old, final=True))


async def live_edit(chat, mid, rich, final=False):
    stamp = "⏹ Đã ngừng cập nhật — xem tin /status mới hơn" if final else live_stamp()
    p = {"chat_id": chat, "message_id": mid}
    kb = None if final else live_kb()
    if kb:
        p["reply_markup"] = kb             # sua tin ma khong gui kem thi Telegram xoa mat nut
    pngs = None if final else live.get("pngs")
    if rich and pngs and not photo_paused():        # kem Health Bar / nen 1m tren bang cua tung coin
        names = {sym: f"c{i}" for i, sym in enumerate(pngs)}
        files = {names[sym]: im for sym, im in pngs.items()}
        photos = {sym: f"attach://{n}" for sym, n in names.items()}
        blocks = status_blocks(stamp=stamp, photos=photos)
        btn = botst.get("rich_buttons") is not False
        f = {"chat_id": str(chat), "message_id": str(mid), "rich_message": {"blocks": blocks}}
        if kb:
            f["reply_markup"] = kb
        r = await bot_form("editMessageText", f, files)
        desc = str(r.get("description") or "")
        if not r.get("ok") and "detail" in desc.lower() and botst.get("rich_details") is not False:
            botst["rich_details"] = False      # Telegram chua co block details -> quay ve bang day du
            log(f"/status: Telegram không nhận khối thu gọn ({desc[:100]}) — hiện bảng đầy đủ")
            blocks, kb = status_blocks(stamp=stamp, photos=photos), live_kb()
            f["rich_message"] = {"blocks": blocks}
            if kb:
                f["reply_markup"] = kb
            r = await bot_form("editMessageText", f, files)
            desc = str(r.get("description") or "")
        if btn and not r.get("ok") and "button" in desc.lower():
            botst["rich_buttons"] = False      # Telegram chua nhan nut trong rich message -> dua 2 nut xuong ban phim
            log(f"/status: Telegram không nhận nút trong tin ({desc[:100]}) — chuyển 2 nút xuống dưới tin")
            kb, blocks = live_kb(), status_blocks(stamp=stamp, photos=photos)   # dung lai bang khong co nut trong tin
            f["rich_message"] = {"blocks": blocks}
            if kb:
                f["reply_markup"] = kb
            r = await bot_form("editMessageText", f, files)
            desc = str(r.get("description") or "")
        if r.get("ok") or "not modified" in desc:
            live["photo_fail"] = 0
            return r
        if _net_err(desc) or "Too Many Requests" in desc or "retry after" in desc.lower():
            return r
        # Telegram tu choi anh lan nay: KHONG tat han — tam sua tin khong kem anh, roi thu lai (30s, 60s, ... toi da 5 phut)
        n = live.get("photo_fail", 0) + 1
        live["photo_fail"] = n
        live["photo_off_until"] = time.time() + min(300, 30 * 2 ** (n - 1))
        log(f"/status: Telegram không nhận ảnh trong tin ({desc[:100]}) — tạm ẩn ảnh, thử lại sau {min(300, 30 * 2 ** (n - 1))}s")
    if rich:
        p["rich_message"] = {"blocks": status_blocks(stamp=stamp)}
        r = await bot_api("editMessageText", _quiet=True, **p)
        desc = str(r.get("description") or "")
        if not r.get("ok") and "style" in desc.lower() and botst.get("chip_style") is not False:
            botst["chip_style"] = False
            log(f"/status: Telegram không nhận màu nút ({desc[:100]}) — hiện số không màu")
            p["rich_message"] = {"blocks": status_blocks(stamp=stamp)}
            r = await bot_api("editMessageText", _quiet=True, **p)
            desc = str(r.get("description") or "")
        if not r.get("ok") and "button" in desc.lower() and botst.get("rich_buttons") is not False:
            botst["rich_buttons"] = False
            log(f"/status: Telegram không nhận nút trong tin ({desc[:100]}) — chuyển nút xuống dưới tin")
            p["rich_message"] = {"blocks": status_blocks(stamp=stamp)}
            if not final:
                p["reply_markup"] = live_kb() or {"inline_keyboard": []}
            r = await bot_api("editMessageText", _quiet=True, **p)
            desc = str(r.get("description") or "")
        if not r.get("ok") and "detail" in desc.lower() and botst.get("rich_details") is not False:
            botst["rich_details"] = False
            log(f"/status: Telegram không nhận khối thu gọn ({desc[:100]}) — hiện bảng đầy đủ")
            p["rich_message"] = {"blocks": status_blocks(stamp=stamp)}
            if not final:
                p["reply_markup"] = live_kb() or {"inline_keyboard": []}
            r = await bot_api("editMessageText", _quiet=True, **p)
        return r
    else:
        p["text"] = (status_text() + "\n" + stamp)[:4000]
    return await bot_api("editMessageText", _quiet=True, **p)


async def live_loop():
    lm = cfg.get("live_msg")
    if lm:                             # tiep tuc sau khi tool khoi dong lai / update
        live.update(chat=lm[0], mid=lm[1], rich=bool(lm[2]), start=time.time())
    while True:
        await asyncio.sleep(0.2 if refresh_s() == 1 else 1)
        try:
            if not live["mid"] or not cfg["bot_token"]:
                continue
            now = time.time()
            every = live_every()
            if now < live["wait"] or now - live["t"] < (every or 30):
                continue
            if live.get("confirm") and live["confirm"][1] < now:
                live["confirm"] = None     # het han xac nhan -> tra lai hang nut %
            if busy["n"] and live.get("pngs"):
                continue                   # dang vao/dong lenh: khong tai anh len luc nay
            sig = live_sig()
            if sig == live["sig"] and (every is None or now - live["t"] < LIVE_BEAT):
                continue                       # khong co position: chi sua khi co gi thay doi
            async with live_lock():
                if live_sig() != sig:      # nut vua bam doi tin trong luc cho -> tinh lai
                    sig = live_sig()
                t_edit = time.time()
                r = await live_edit(live["chat"], live["mid"], live["rich"])
            desc = str(r.get("description") or "")
            live_note(r, "auto")
            if r.get("ok") or "not modified" in desc:
                live.update(sig=sig, t=t_edit if every == 1 else time.time())
            elif "Too Many Requests" in desc or "retry after" in desc.lower():
                wait = float((r.get("parameters") or {}).get("retry_after") or 10)
                live["wait"] = time.time() + wait + 1
                live["every"] = min(60, max(live.get("every", refresh_s()) * 2, 15))   # sau do sua cham lai 1 tieng
                live["every_until"] = time.time() + wait + 3600
                log(f"/status: Telegram giới hạn tốc độ sửa tin — chờ {wait:.0f}s, sau đó sửa {live['every']:.0f}s/lần trong 1 tiếng")
            elif _net_err(desc):
                live["wait"] = time.time() + 5
            else:                      # tin da bi xoa / khong sua duoc nua
                live_stop(desc[:100])
        except Exception as e:
            log(f"live status: {type(e).__name__}: {e}")


def send_rich(chat, text, blocks):
    asyncio.create_task(_send_rich(chat, text, blocks))


BAL_EVERY = 300            # ghi 5 phut 1 lan


bal_hist = []              # [(unix_ts, total balance trung binh cua cac acc)]


def load_balance_log():
    bal_hist.clear()
    try:
        cutoff = time.time() - 45 * 86400
        with open(BAL_LOG, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    t, v = line.strip().split(",")[:2]
                    if float(t) >= cutoff:
                        bal_hist.append((float(t), float(v)))
                except Exception:
                    continue
    except FileNotFoundError:
        pass
    except Exception as e:
        log(f"Không đọc được balance_log.csv: {e}")


def record_balance():
    """Goi moi vong status: ghi trung binh total balance neu MOI acc deu vua co so lieu tot."""
    if not clients or (bal_hist and time.time() - bal_hist[-1][0] < BAL_EVERY):
        return
    vals = []
    for c in clients:
        st = status.get(c.name) or {}
        if st.get("error") or st.get("equity") is None or time.time() - st.get("t", 0) > 15:
            return                     # thieu 1 acc -> bo qua de duong bieu do khong bi tut gia
        vals.append(st["equity"])
    pt = (time.time(), sum(vals) / len(vals))
    bal_hist.append(pt)
    try:
        with open(BAL_LOG, "a", encoding="utf-8") as f:
            f.write(f"{pt[0]:.0f},{pt[1]:.4f}\n")
    except Exception as e:
        log(f"Không ghi được balance_log.csv: {e}")


# Font 5x7 cho chu so va vai ky tu, de ve nhan truc ma khong can thu vien ngoai
_FONT = {
    "0": "01110 10001 10011 10101 11001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00010 01100",
    ".": "00000 00000 00000 00000 00000 01100 01100", ":": "00000 01100 01100 00000 01100 01100 00000",
    "/": "00001 00001 00010 00100 01000 10000 10000", "-": "00000 00000 00000 11111 00000 00000 00000",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def nice_axis(lo, hi, n=4):
    """Truc doc so tron: -> (duoi, tren, buoc) voi buoc thuoc 1 / 2 / 2.5 / 5 x 10^k, ~n khoang (vd 205..384 -> 200, 400, 50)."""
    span = max(abs(hi) * 0.01, 0.4)          # bien do toi thieu: balance gan nhu dung yen -> duong nam ngang
    if hi - lo < span:
        mid = (hi + lo) / 2
        lo, hi = mid - span / 2, mid + span / 2
    hi += (hi - lo) * 0.06                   # chua cho phia tren cho nhan gia tri hien tai
    best = None
    for k in (n, n + 1, n + 2):              # chon buoc de duong bieu do chiem nhieu chieu cao nhat
        raw = (hi - lo) / k
        mag = 10 ** math.floor(math.log10(raw))
        step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw * 0.999)
        a, b = math.floor(lo / step + 1e-9) * step, math.ceil(hi / step - 1e-9) * step
        if best is None or b - a < (best[1] - best[0]) * 0.999:
            best = (a, b, step)
    return best


def render_chart(points, ticks, W=900, H=420):
    """points = [(ts, value)] tang dan theo ts; ticks = [(ts, nhan)] cho truc ngang. -> bytes PNG"""
    L, R, T, Bm = 104, 24, 22, 46            # le trai/phai/tren/duoi
    buf = bytearray(b"\xff" * (W * H * 3))

    def px(x, y, col):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            buf[i:i + 3] = col

    def hline(x0, x1, y, col):
        for x in range(x0, x1 + 1):
            px(x, y, col)

    def vline(x, y0, y1, col):
        for y in range(y0, y1 + 1):
            px(x, y, col)

    def text(x, y, s, col, sc=2):
        for ch in s:
            g = _FONT.get(ch, _FONT[" "]).split()
            for r, row in enumerate(g):
                for c, bit in enumerate(row):
                    if bit == "1":
                        for dy in range(sc):
                            for dx in range(sc):
                                px(x + c * sc + dx, y + r * sc + dy, col)
            x += 6 * sc

    def tw(s, sc=2):
        return len(s) * 6 * sc

    GRID, AXIS, TXT, LINE, FILL = b"\xe6\xe9\xee", b"\x9a\xa3\xaf", b"\x4a\x52\x5e", b"\x2f\x7f\xe0", b"\xe6\xf0\xfc"
    t0, t1 = ticks[0][0], ticks[-1][0]
    vals = [v for _, v in points]
    lo, hi, step = nice_axis(min(vals), max(vals))       # moc truc doc la so tron (200, 250, 300...)
    X = lambda t: L + int((t - t0) / (t1 - t0) * (W - L - R))
    Y = lambda v: T + int((hi - v) / (hi - lo) * (H - T - Bm))
    dec = 0 if abs(step - round(step)) < 1e-9 else (1 if abs(step * 10 - round(step * 10)) < 1e-9 else 2)
    for k in range(int(round((hi - lo) / step)) + 1):    # luoi ngang + nhan truc doc
        v = lo + step * k
        y = Y(v)
        hline(L, W - R, y, GRID)
        lab = f"{v:.{dec}f}"
        text(L - 10 - tw(lab), y - 7, lab, TXT)
    for ts, lab in ticks:                    # luoi doc + nhan truc ngang
        x = X(ts)
        vline(x, T, H - Bm, GRID)
        text(min(max(x - tw(lab) // 2, 2), W - tw(lab) - 2), H - Bm + 12, lab, TXT)
    hline(L, W - R, H - Bm, AXIS)
    vline(L, T, H - Bm, AXIS)
    pts = [(X(t), Y(v)) for t, v in points if t0 <= t <= t1]
    base = H - Bm - 1
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):         # to nhe phan duoi duong
        for x in range(xa, max(xb, xa + 1)):
            y = ya + (yb - ya) * (x - xa) // max(xb - xa, 1)
            for yy in range(y + 2, base + 1):
                i = (yy * W + x) * 3
                if buf[i:i + 3] == b"\xff\xff\xff":
                    buf[i:i + 3] = FILL
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):         # duong line day 3px
        n = max(abs(xb - xa), abs(yb - ya), 1)
        for k in range(n + 1):
            x, y = xa + (xb - xa) * k // n, ya + (yb - ya) * k // n
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    px(x + dx, y + dy, LINE)
    if pts:                                  # cham tron o diem cuoi + gia tri hien tai
        xe, ye = pts[-1]
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                if dx * dx + dy * dy <= 16:
                    px(xe + dx, ye + dy, LINE)
        lab = f"{points[-1][1]:.2f}"
        text(min(max(xe - tw(lab) - 8, L + 4), W - R - tw(lab)), max(ye - 22, T + 2), lab, LINE)

    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def chart_for(kind):
    """-> (png | None, ghi chu). 1 day / history: 24h, moc 4 gio. Week / month: moc theo ngay."""
    now = datetime.now()
    if kind in ("d", "h"):
        end = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        end += timedelta(hours=(-end.hour) % 4)                      # tron len moc 4 gio
        start = end - timedelta(hours=24)
        ticks = [(start + timedelta(hours=4 * i)) for i in range(7)]
        ticks = [(t.timestamp(), t.strftime("%H:%M")) for t in ticks]
    else:
        end = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
        if kind == "w":
            start = end - timedelta(days=now.weekday() + 1)
            step = 1
        else:
            start = end.replace(day=1) if end.day != 1 else (end - timedelta(days=1)).replace(day=1)
            step = 5
        if per_from() > start.timestamp():   # /resetper: truc ngang bat dau tu ngay reset
            start = datetime.fromtimestamp(per_from()).replace(hour=0, minute=0, second=0, microsecond=0)
        days = max((end - start).days, 1)
        ts = [start + timedelta(days=i) for i in range(0, days + 1, step)]
        if ts[-1] != end:
            ts.append(end)
        ticks = [(t.timestamp(), t.strftime("%d/%m")) for t in ts]
    cf = max(float(cfg.get("chart_from") or 0), per_from())   # moc tinh lai bieu do (bo du lieu truoc do; /resetper)
    hist = [(t, v) for t, v in bal_hist if t >= cf]
    pts = [(t, v) for t, v in hist if ticks[0][0] <= t <= ticks[-1][0]]
    if len(pts) > 450:                       # gop bot diem cho nhe
        k = len(pts) // 400 + 1
        pts = [(sum(t for t, _ in pts[i:i + k]) / len(pts[i:i + k]), sum(v for _, v in pts[i:i + k]) / len(pts[i:i + k]))
               for i in range(0, len(pts), k)]
    if len(pts) < 2:
        since = datetime.fromtimestamp(hist[0][0]).strftime("%d/%m %H:%M") if hist else "bây giờ"
        return None, f"Biểu đồ: chưa đủ dữ liệu (ghi 5 phút/lần từ {since})"
    since = datetime.fromtimestamp(hist[0][0]).strftime("%d/%m %H:%M")
    rb = per_reset_balance()
    return render_chart(pts, ticks), f"Biểu đồ: balance TB mỗi acc, từ {since}" + (f" · {rb}" if rb else "")


CHART_EVERY = 15           # giay giua 2 lan lay nen 1m + ve lai


CHART_BARS = 60            # so nen 1 phut tren bieu do


C_UP, C_DOWN, C_ENTRY = b"\x26\xa6\x9a", b"\xef\x53\x50", b"\x2f\x7f\xe0"


C_TP, C_SL = b"\x1b\x8a\x5a", b"\xd6\x3b\x3b"


def price_dec(symbol):
    """So chu so sau dau cham khi in gia: gia >= 1 -> 2; gia nho -> theo buoc gia cua san."""
    try:
        return min(8, max(2, -instruments[symbol]["tick"].as_tuple().exponent))
    except Exception:
        return 4


def render_candles(candles, marks, title, dec=2, W=900, H=480):
    """candles = [(ts, o, h, l, c)] tang dan; marks = [(nhan, gia, mau)] -> bytes PNG"""
    L, R, T, Bm = 14, 124, 44, 40
    buf = bytearray(b"\xff" * (W * H * 3))

    def px(x, y, col):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            buf[i:i + 3] = col

    def rect(x0, y0, x1, y1, col):
        x0, x1 = max(0, x0), min(W - 1, x1)
        for y in range(max(0, y0), min(H - 1, y1) + 1):
            i = (y * W + x0) * 3
            buf[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)

    def text(x, y, s, col, sc=2):
        for ch in s:
            g = _FONT.get(ch, _FONT[" "]).split()
            for r, row in enumerate(g):
                for c, bit in enumerate(row):
                    if bit == "1":
                        rect(x + c * sc, y + r * sc, x + c * sc + sc - 1, y + r * sc + sc - 1, col)
            x += 6 * sc

    tw = lambda s, sc=2: len(s) * 6 * sc
    pl = lambda v: f"{v:.2f}" if abs(v) >= 1 else f"{v:.{dec}f}"
    GRID, AXIS, TXT, WHITE = b"\xee\xf0\xf3", b"\x9a\xa3\xaf", b"\x4a\x52\x5e", b"\xff\xff\xff"
    lo, hi = min(c[3] for c in candles), max(c[2] for c in candles)
    span0 = max(hi - lo, abs(hi) * 0.001)
    for _, v, _ in marks:                    # vach Entry/TP/SL chi keo rong truc khi nam gan vung gia
        if lo - span0 * 1.5 <= v <= hi + span0 * 1.5:
            lo, hi = min(lo, v), max(hi, v)
    pad = max(hi - lo, abs(hi) * 0.001) * 0.08
    lo, hi = lo - pad, hi + pad
    pw, ph = W - L - R, H - T - Bm
    Y = lambda v: T + int((hi - v) / (hi - lo) * ph)
    slot = pw / max(len(candles), 1)
    bw = max(2, int(slot * 0.62))
    X = lambda i: L + int(slot * i + slot / 2)
    for k in range(5):                       # luoi ngang + gia ben phai
        v = lo + (hi - lo) * k / 4
        rect(L, Y(v), W - R, Y(v), GRID)
        text(W - R + 10, Y(v) - 7, pl(v), TXT)
    for i, c in enumerate(candles):          # luoi doc + gio moi 15 phut
        d = datetime.fromtimestamp(c[0])
        if d.minute % 15 == 0:
            rect(X(i), T, X(i), H - Bm, GRID)
            lab = d.strftime("%H:%M")
            text(min(max(X(i) - tw(lab) // 2, 2), W - R - tw(lab)), H - Bm + 12, lab, TXT)
    rect(L, H - Bm, W - R, H - Bm, AXIS)
    rect(W - R, T, W - R, H - Bm, AXIS)
    for i, (_, o, h, l, c) in enumerate(candles):
        col = C_UP if c >= o else C_DOWN
        x = X(i)
        rect(x, Y(h), x + 1, Y(l), col)                                 # rau nen
        ya, yb = sorted((Y(o), Y(c)))
        rect(x - bw // 2 + 1, ya, x - bw // 2 + bw, max(yb, ya + 1), col)   # than nen
    tags = [(lab, v, col) for lab, v, col in marks if lo <= v <= hi]
    last = candles[-1][4]
    tags.append(("", last, C_UP if last >= candles[-1][1] else C_DOWN))
    for lab, v, col in tags:
        y = Y(v)
        if lab:
            for x in range(L, W - R, 10):    # duong gach ngang
                rect(x, y, x + 5, y + 1, col)
            text(L + 6, y - 18 if y - 18 > T else y + 6, lab, col)
        rect(W - R + 1, y - 10, W - 2, y + 10, col)                     # nhan gia tren truc
        text(W - R + 10, y - 7, pl(v), WHITE)
    text(L + 2, 14, title, TXT)
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


_SKULL = ["..XXXXXXX..", ".XXXXXXXXX.", "XXXXXXXXXXX", "XX...X...XX", "XX...X...XX", "XXXXXXXXXXX",
          ".XXXX.XXXX.", "..XXXXXXX..", "..X.X.X.X..", "..XXXXXXX.."]


HB_RED, HB_GREEN, HB_BLUE = b"\xe5\x39\x35", b"\x2e\xb8\x5c", b"\x2f\x7f\xe0"


def render_health(tg, price, W=900, H=210):
    """Thanh mau: trai = SL (dau lau), phai = TP (co dich). Lo -> phan to do tu entry chay ve SL;
    lai -> phan to xanh tu entry chay ve TP. -> bytes PNG"""
    buf = bytearray(b"\xff" * (W * H * 3))

    def rect(x0, y0, x1, y1, col):
        x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
        for y in range(max(0, int(y0)), min(H - 1, int(y1)) + 1):
            if x1 >= x0:
                i = (y * W + x0) * 3
                buf[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)

    def text(x, y, s_, col, sc=3):
        for ch in s_:
            g = _FONT.get(ch, _FONT[" "]).split()
            for r, row in enumerate(g):
                for c, bit in enumerate(row):
                    if bit == "1":
                        rect(x + c * sc, y + r * sc, x + c * sc + sc - 1, y + r * sc + sc - 1, col)
            x += 6 * sc

    tw = lambda s_, sc=3: len(s_) * 6 * sc - sc
    dec = price_dec(tg["symbol"])
    pl = lambda v: f"{v:.2f}" if abs(v) >= 1 else f"{v:.{dec}f}"
    INK, MUTED, OUT = b"\x2b\x31\x3a", b"\x7a\x83\x8f", b"\x3a\x40\x4a"
    side, entry = tg["side"], tg["entry"]
    d = 1 if side == "Buy" else -1
    tp, sl = tg.get("tp"), tg.get("sl")
    far = max(entry * 0.02, abs(price - entry) * 1.25)
    if not tp and not sl:
        tp_v, sl_v = entry + d * far, entry - d * far
    else:
        tp_v = tp or entry + d * abs(entry - sl)
        sl_v = sl or entry - d * abs(tp - entry)
    span = (tp_v - sl_v) or 1e-12
    frac = lambda v: min(1.0, max(0.0, (v - sl_v) / span))      # 0 = SL, 1 = TP (dung cho ca Long va Short)
    BX0, BX1, BY0, BY1 = 92, W - 92, 96, 150
    X = lambda f: BX0 + int(f * (BX1 - BX0))
    xe, xp = X(frac(entry)), X(frac(price))
    up = (price - entry) * d >= 0
    col = HB_GREEN if up else HB_RED
    pct = (price / entry - 1) * 100 * d if entry else 0.0
    # dong tieu de: coin, chieu, gia hien tai, % so voi entry
    title = f"{coin_of(tg['symbol'])} {side_vn(side).upper()}   NOW {pl(price)}   {pct:+.2f}%"
    text((W - tw(title)) // 2, 14, title, col)
    # than thanh: vien + nen trang + phan to mau tu entry toi gia hien tai
    rect(BX0 - 3, BY0 - 3, BX1 + 3, BY1 + 3, OUT)
    rect(BX0, BY0, BX1, BY1, b"\xff\xff\xff")
    rect(min(xe, xp), BY0, max(xe, xp), BY1, col)
    rect(xp - 2, BY0 - 8, xp + 2, BY1 + 8, INK)                  # vach gia hien tai
    for y in range(BY0 - 10, BY1 + 11, 8):                        # vach entry (gach doan)
        rect(xe - 1, y, xe + 1, y + 4, HB_BLUE)
    # bieu tuong 2 dau: dau lau (SL) va co dich (TP)
    sc, sy = 6, (BY0 + BY1) // 2 - 30
    for r, row in enumerate(_SKULL):
        for c, ch in enumerate(row):
            if ch == "X":
                rect(14 + c * sc, sy + r * sc, 14 + c * sc + sc - 1, sy + r * sc + sc - 1, INK)
    fx = BX1 + 18
    rect(fx, sy - 4, fx + 4, sy + 66, INK)                        # can co
    for r in range(4):
        for c in range(4):
            rect(fx + 5 + c * 13, sy - 4 + r * 11, fx + 5 + c * 13 + 12, sy - 4 + r * 11 + 10,
                 INK if (r + c) % 2 == 0 else b"\xff\xff\xff")
    rect(fx + 5, sy - 4, fx + 57, sy - 4, INK); rect(fx + 5, sy + 39, fx + 57, sy + 39, INK); rect(fx + 57, sy - 4, fx + 57, sy + 39, INK)

    # nhan gia (tren) va ten (duoi); nhan entry tranh de len 2 nhan dau
    def labels(y, left, mid, right, cl, cm, cr):
        lw, mw, rw = tw(left), tw(mid), tw(right)
        lx, rx = max(4, BX0 - lw // 2), min(W - 4 - rw, BX1 - rw // 2)
        mx = min(max(xe - mw // 2, lx + lw + 28), rx - mw - 28)
        text(lx, y, left, cl); text(rx, y, right, cr)
        if lx + lw + 28 <= mx and mx + mw + 28 <= rx:
            text(mx, y, mid, cm)
    labels(BY0 - 40, pl(sl) if sl else "NONE", pl(entry), pl(tp) if tp else "NONE", HB_RED, HB_BLUE, HB_GREEN)
    labels(BY1 + 22, "SL", "ENTRY", "TP", MUTED, MUTED, MUTED)
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def chart_target():
    """Coin co tong size lon nhat (giu cho cac cho chi can 1 coin). -> dict | None"""
    t = chart_targets()
    return t[0] if t else None


def chart_targets():
    """Moi coin dang mo 1 dict (tong cac acc), coin size lon nhat dung truoc."""
    agg = {}
    for c in clients:
        for p in (status.get(c.name) or {}).get("positions") or []:
            try:
                size = float(p["size"])
                a = agg.setdefault(p["symbol"], {"usd": 0.0, "qty": 0.0, "val": 0.0, "side": {}, "tp": [], "sl": [], "pnl": 0.0})
                a["usd"] += size * p["avg"]; a["qty"] += size; a["val"] += size * p["avg"]; a["pnl"] += p.get("pnl") or 0
                a["side"][p["side"]] = a["side"].get(p["side"], 0) + size * p["avg"]
                for k in ("tp", "sl"):
                    v = float(p.get(k) or 0)
                    if v > 0:
                        a[k].append(v)
            except Exception:
                continue
    avg = lambda xs: sum(xs) / len(xs) if xs else None
    out = []
    for sym, a in sorted(agg.items(), key=lambda kv: -kv[1]["usd"]):
        side = max(a["side"], key=a["side"].get)
        entry = a["val"] / a["qty"] if a["qty"] else None
        est = entry + a["pnl"] / a["qty"] * (1 if side == "Buy" else -1) if entry else None
        out.append({"symbol": sym, "side": side, "entry": entry, "tp": avg(a["tp"]), "sl": avg(a["sl"]), "est": est,
                    "usd": a["usd"]})
    return out


def chart_png(tg, candles):
    dec = price_dec(tg["symbol"])
    pl = lambda v: f"{v:.2f}" if abs(v) >= 1 else f"{v:.{dec}f}"
    marks, title = [], f"{tg['symbol']} 1M  {side_vn(tg['side']).upper()}"
    for lab, key, col in (("ENTRY", "entry", C_ENTRY), ("TP", "tp", C_TP), ("SL", "sl", C_SL)):
        if tg.get(key):
            marks.append((lab, tg[key], col))
            title += f"  {lab} {pl(tg[key])}"
    return render_candles(candles, marks, title, dec)


VIEWS = (("c1", "1m 📊"), ("hb", "Bar v1"), ("hb2", "Bar v2"), ("hb3", "Bar v3"))


def live_view():
    v = cfg.get("view") or "hb2"             # chon trong /setting, nho lai sau khi khoi dong lai
    return v if v in dict(VIEWS) else "hb2"


def cur_price(tg):
    if time.time() - prices["t"] <= PRICE_MAX_AGE and tg["symbol"] in prices["map"]:
        return float(prices["map"][tg["symbol"]])
    return tg.get("est") or tg["entry"]


def set_pngs(pngs, key):
    if pngs != live.get("pngs"):
        live.update(pngs=pngs, png_v=live.get("png_v", 0) + 1)
    live["png_sym"] = key


async def render_one(tg):
    """1 anh cho 1 coin: Health Bar (anh) hoac chart nen 1m. Health Bar v2 la chu -> khong can anh."""
    if live_view() in ("hb2", "hb3"):
        return None
    if live_view() == "hb":
        return await asyncio.to_thread(render_health, tg, cur_price(tg))
    candles = await fetch_candles(tg["symbol"])
    if len(candles) < 2:
        return (live.get("pngs") or {}).get(tg["symbol"])
    px = cur_price(tg)
    t, o, h, l, _ = candles[-1]              # nen cuoi theo gia moi nhat
    candles[-1] = (t, o, max(h, px), min(l, px), px)
    return await asyncio.to_thread(chart_png, tg, candles)


async def render_view(tgs):
    """Ve anh cho moi coin dang mo (moi coin 1 Health Bar / 1 chart nen)."""
    if isinstance(tgs, dict):
        tgs = [tgs]
    imgs = await asyncio.gather(*(render_one(tg) for tg in tgs), return_exceptions=True)
    old = live.get("pngs") or {}
    pngs = {}
    for tg, im in zip(tgs, imgs):
        if isinstance(im, Exception):
            log(f"chart /status {tg['symbol']}: {type(im).__name__}: {str(im)[:80]}")
            im = old.get(tg["symbol"])
        if im:
            pngs[tg["symbol"]] = im
    set_pngs(pngs, (live_view(), tuple(t["symbol"] for t in tgs)))


async def chart_loop():
    """Giu san anh (Health Bar hoac nen 1m) cho tin /status dang tu cap nhat. Het position -> bo anh."""
    nxt = 0.0
    while True:
        await asyncio.sleep(1)
        try:
            on = live["mid"] and live["rich"] and cfg["bot_token"]
            tgs = [t for t in (chart_targets() if on else []) if t.get("entry")] if live_view() in ("c1", "hb") else []
            if not tgs:
                if live.get("pngs"):
                    live.update(pngs=None, png_sym=None, png_v=live.get("png_v", 0) + 1)
                nxt = 0.0
                continue
            now = time.time()
            key = (live_view(), tuple(t["symbol"] for t in tgs))
            if busy["n"] or (now < nxt and live.get("png_sym") == key):
                continue                     # dang vao/dong lenh -> nhuong duong
            nxt = now + 5                    # loi thi 5 giay sau thu lai
            await render_view(tgs)
            nxt = time.time() + max(3, refresh_s())
        except Exception as e:
            log(f"chart /status: {type(e).__name__}: {str(e)[:100]}")
            nxt = time.time() + 10


# --- /per: performance + lich su position (lay tu lich su dong lenh cua Binance) ---
PER_LABEL = {"d": "1 day", "w": "This week", "m": "This Month"}


_per_cache = {}            # (ten acc, start_ms) -> (luc lay, records)


WEEK_MS = 7 * 86400 * 1000


def per_start(kind):
    """Moc bat dau (ms, gio Binance) + mo ta."""
    now = datetime.now()
    if kind == "d":
        t, desc = time.time() - 86400, "24 giờ qua"
    elif kind == "w":
        d0 = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        t, desc = d0.timestamp(), f"từ thứ Hai {d0.strftime('%d/%m')}"
    else:
        d0 = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        t, desc = d0.timestamp(), f"từ {d0.strftime('%d/%m')}"
    if per_from() > t:                       # /resetper: chi tinh tu moc reset
        t, desc = per_from(), f"từ reset {per_from_txt()}"
    return int(t * 1000) + time_offset, desc


def _rec(it):
    return {"symbol": it["symbol"], "oid": it.get("orderId"),
            "q": float(it.get("closedSize") or it.get("qty") or 0), "ev": float(it.get("cumEntryValue") or 0),
            "xv": float(it.get("cumExitValue") or 0), "lev": float(it.get("leverage") or 0) or 1.0, "side": "Buy" if it.get("side") == "Sell" else "Sell",   # lenh dong Sell = position Long
            "size": float(it.get("cumEntryValue") or 0),     # gia tri USDT cua phan da dong, tinh theo gia entry
            "pnl": float(it.get("closedPnl") or 0),
            "fee": float(it.get("openFee") or 0) + float(it.get("closeFee") or 0),
            "t": int(it.get("updatedTime") or it.get("createdTime") or 0)}


def per_kb(sel):
    row = [{"text": ("• " if sel == k else "") + v, "callback_data": f"pf:{k}"} for k, v in PER_LABEL.items()]
    rows = [row, [{"text": ("• " if sel == "h" else "") + "Position History", "callback_data": "ph"}]]
    return {"inline_keyboard": rows}


def per_view(kind, data, desc):
    """data = [(ten acc, records | Exception)] -> (ban chu, blocks)"""
    title = f"📈 Performance — {PER_LABEL[kind]}"
    T, R = [title + f" ({desc})"], []
    tn = tw = 0
    tp = tf = 0.0
    for name, recs in data:
        if isinstance(recs, Exception):
            T.append(f"{name}: ⚠️ {recs}")
            R.append([B(name), f"⚠️ {str(recs)[:60]}", "", ""])
            continue
        rs = [_rec(x) for x in recs]
        n, w = len(rs), sum(1 for x in rs if x["pnl"] > 0)
        pnl, fee = sum(x["pnl"] for x in rs), sum(x["fee"] for x in rs)
        tn, tw, tp, tf = tn + n, tw + w, tp + pnl, tf + fee
        wr = f"{w / n * 100:.0f}%" if n else "—"
        T.append(f"{name}: {n} lệnh | win {wr} | {dot(pnl)} {pnl:+.2f} USDT | fee {fee:.2f}")
        R.append([B(name), str(n), wr, B(f"{dot(pnl)}\u00a0{pnl:+.2f}")])
    wr = f"{tw / tn * 100:.0f}%" if tn else "—"
    T.append(f"Tổng: {tn} lệnh | win {wr} | {dot(tp)} {tp:+.2f} USDT | fee {tf:.2f}")
    R.append([B("Tổng"), B(str(tn)), B(wr), B(f"{dot(tp)}\u00a0{tp:+.2f}")])
    stamp = f"PnL đã gồm phí · USDT · Last Update: {datetime.now().strftime('%H:%M:%S')}"
    T.append(stamp)
    blocks = [r_head(title),
              r_table(["Acc", "Lệnh", "Win", "PnL"], R, [None, "right", "right", "right"]),
              r_foot(stamp)]
    return "\n".join(T), blocks


def history_view(data, limit=5, reasons=None, opened=None):
    """opened = cac lan dong dang mo chi tiet (bam ten lenh)."""
    """Gop cac lan dong cung coin, cung chieu, cung luc (trong 60s) cua moi acc thanh 1 dong."""
    recs, errs = [], []
    for name, rs in data:
        if isinstance(rs, Exception):
            errs.append(f"{name}: ⚠️ {str(rs)[:60]}")
        else:
            recs += [dict(_rec(x), acc=name) for x in rs]
    recs.sort(key=lambda x: x["t"])
    groups, cur = [], {}
    for x in recs:
        # 1 position = moi lan dong cua cung coin, cung chieu, tu luc mo toi luc dong het (TP / SL / dong tay o cac
        # acc vao cac thoi diem khac nhau). Acc dong tiep voi cung gia entry = dong tiep phan con lai cua position do;
        # acc da dong ma lai dong voi entry khac (hoac cach qua 2 ngay) = position moi.
        e = x["ev"] / x["q"] if x["q"] else 0
        g = cur.get((x["symbol"], x["side"]))
        if g is not None:
            last = g["last"].get(x["acc"])
            if x["t"] - g["t"] > 2 * 86400000 or (last is not None and abs(last - e) > max(last, e) * 1e-6):
                g = None
        if g is None:
            g = {"symbol": x["symbol"], "side": x["side"], "t0": x["t"], "t": x["t"], "size": 0.0, "pnl": 0.0, "fee": 0.0,
                 "accs": set(), "why": set(), "per": {}, "last": {}}
            groups.append(g)
            cur[(x["symbol"], x["side"])] = g
        g["t"] = x["t"]
        g["last"][x["acc"]] = e
        g["size"] += x["size"]; g["pnl"] += x["pnl"]; g["fee"] += x["fee"]; g["accs"].add(x["acc"])
        a = g["per"].setdefault(x["acc"], {"q": 0.0, "ev": 0.0, "xv": 0.0, "pnl": 0.0, "lev": x["lev"], "why": set(), "t": 0})
        a["q"] += x["q"]; a["ev"] += x["ev"]; a["xv"] += x["xv"]; a["pnl"] += x["pnl"]; a["t"] = x["t"]
        if reasons and reasons.get(x.get("oid")):
            g["why"].add(reasons[x["oid"]])
            a["why"].add(reasons[x["oid"]])
    groups = sorted(groups, key=lambda g: -g["t"])[:limit]
    title = "🧾 Position History"
    T, R = [title], []
    opened = opened or set()
    HEAD, AL = ["Position", "Size", "PnL"], [None, "right", "right"]
    blocks, seg = [r_head(title)], []

    def flush(first):
        if seg:
            blocks.append(r_table(HEAD, list(seg), AL, show_header=first))
            seg.clear()
    first = True
    for g in groups:
        when = datetime.fromtimestamp((g["t"] - time_offset) / 1000).strftime("%d/%m %H:%M")
        name = f"{side_vn(g['side'])} {g['symbol'][:-4] if g['symbol'].endswith('USDT') else g['symbol']}"
        who = f"{len(g['accs'])} acc" + (" · " + " / ".join(sorted(g["why"])) if g["why"] else "")
        key = f"{g['symbol']}:{int(g['t0'] // 1000)}"
        is_open = key in opened
        T.append(f"{name} ({when}, {who}) | size {g['size']:.2f} USDT | {dot(g['pnl'])} {g['pnl']:+.2f} USDT | fee {g['fee']:.2f}")
        btn = {"type": "button", "button": {"text": ("▾ " if is_open else "▸ ") + name, "callback_data": f"hx:{key}"}}
        R.append(1)
        seg.append([[btn, f"\n{when} · {who}"], f"{g['size']:.2f}", B(f"{dot(g['pnl'])}\u00a0{g['pnl']:+.2f}")])
        if is_open:                              # bang chi tiet tung acc ngay duoi dong nay
            flush(first); first = False
            D_ = []
            for acc in sorted(g["per"]):
                a = g["per"][acc]
                entry = a["ev"] / a["q"] if a["q"] else 0
                close = a["xv"] / a["q"] if a["q"] else 0
                margin = a["ev"] / a["lev"] if a["lev"] else a["ev"]
                roi = a["pnl"] / margin * 100 if margin else 0
                ts = tpsl_of(acc, g["symbol"], a["t"])
                setup = ""
                if ts:
                    src = str(ts.get("src") or "")
                    src = ("Lệnh " + src[1:]) if src.startswith("/") else src      # "/buy" -> Telegram bien thanh link lenh
                    setup = (f"\n{src}" if src else "") + \
                            f"\nTP {ts.get('tp') or '—'}\nSL {ts.get('sl') or '—'}"
                why = " / ".join(sorted(a["why"]))
                D_.append([[B(acc), f" x{a['lev']:g}{setup}"],
                           f"Entry {num(entry)}\nClose {num(close)}" + (f"\n{why}" if why else ""),
                           [B(f"{dot(a['pnl'])}\u00a0{a['pnl']:+.2f}"), f"\n{roi:+.2f}%"]])
            blocks.append(r_table(["Acc", f"{name} · giá", "PnL · ROI"], D_, [None, None, "right"]))
    flush(first)
    stamp = f"PnL đã gồm phí · ROI = PnL / ký quỹ · USDT · Last Update: {datetime.now().strftime('%H:%M:%S')}"
    empty = (f"Chưa có position nào được đóng từ lúc reset /per ({per_from_txt()})." if per_from()
             else "Chưa có position nào được đóng trong 30 ngày qua.")
    if not R:
        T.append(empty)
        blocks.append(r_par(empty))
    for e in errs:
        T.append(e)
        blocks.append(r_par(e))
    T.append(stamp)
    blocks.append(r_foot(stamp))
    return "\n".join(T), blocks


async def per_build(kind, opened=None):
    """kind: d / w / m / h -> (ban chu, blocks, ban phim, png bieu do | None)"""
    if not clients:
        return "Chưa có sub account nào — dùng /addkey để thêm API key.", [r_par("Chưa có sub account nào — dùng /addkey để thêm API key.")], per_kb(kind), None

    async def one(c, start):
        try:
            return c.name, await fetch_closed(c, start)
        except Exception as e:
            return c.name, e
    if kind == "h":
        now = int(time.time() * 1000) + time_offset
        pf_ms = int(per_from() * 1000) + time_offset if per_from() else 0     # /resetper: bo lenh dong truoc moc
        data = await asyncio.gather(*(one(c, max(now - WEEK_MS, pf_ms)) for c in clients))
        if sum(len(x[1]) for x in data if not isinstance(x[1], Exception)) < 5:
            data = await asyncio.gather(*(one(c, max(now - 30 * 86400 * 1000, pf_ms)) for c in clients))   # chua du 5 -> nhin xa hon

        async def why(c, recs):
            if isinstance(recs, Exception) or not recs:
                return {}
            recs = sorted(recs, key=lambda it: -int(it.get("updatedTime") or 0))[:12]
            try:
                return await order_reasons(c, [it.get("orderId") for it in recs], int(recs[-1].get("updatedTime") or 0) - 600000)
            except Exception:
                return {}
        rs = await asyncio.gather(*(why(c, recs) for c, (_, recs) in zip(clients, data)))
        text, blocks = history_view(data, reasons={k: v for d in rs for k, v in d.items()}, opened=opened)
    else:
        start, desc = per_start(kind)
        data = await asyncio.gather(*(one(c, start) for c in clients))
        text, blocks = per_view(kind, data, desc)
    png, note = await asyncio.to_thread(chart_for, kind)
    if blocks and blocks[-1].get("type") == "footer":      # gop chu thich bieu do vao cung 1 dong
        blocks[-1] = r_foot(blocks[-1]["text"] + " · " + note)
    else:
        blocks.append(r_foot(note))
    return text + "\n" + note, blocks, per_kb(kind), png


per_msgs = {}              # message_id cua bang -> {"mode": "inline"} | {"mode": "sep", "photo": message_id anh}


PHOTO_BLOCK = {"type": "photo", "photo": {"type": "photo", "media": "attach://chart"}}


def _net_err(desc):
    """Loi tam thoi (mang / may chu Telegram qua tai) -> lan sau thu lai, khong tat tinh nang."""
    d = desc.lower()
    return any(k in d for k in ("timeout", "connect", "disconnected", "bad gateway", "internal server error",
                                "service unavailable", "gateway", "server error", "payload", "reset by peer"))


def photo_paused():
    return time.time() < live.get("photo_off_until", 0)


async def per_send(chat, kind, user_mid=None):
    try:
        await _per_send(chat, kind, user_mid)
    except Exception as e:
        log(f"⚠️ /per lỗi: {type(e).__name__}: {str(e)[:150]}")
        send(chat, f"⚠️ /per lỗi: {type(e).__name__}: {str(e)[:150]}\nGửi lại /per sau vài giây; nếu vẫn lỗi, chụp tin này để nhờ sửa.")


async def _per_send(chat, kind, user_mid=None):
    text, blocks, kb, png = await per_build(kind)
    photo_mid = None
    if png and flood_wait() > 0:               # Telegram dang khoa gui anh / sua tin -> gui bang chu, khong kem bieu do
        log(f"/per: Telegram đang giới hạn ({flood_wait():.0f}s) — gửi bảng không kèm biểu đồ")
        png = None
        if blocks and blocks[-1].get("type") == "footer":
            blocks[-1] = r_foot(blocks[-1]["text"] + " · (tạm ẩn biểu đồ vì Telegram đang giới hạn bot)")
    if png:
        rich_on = cfg.get("widgets", True) and botst.get("rich") is not False
        if rich_on and botst.get("rich_photo") is not False:     # cach 1: anh nam ngay trong rich message
            fields = {"chat_id": str(chat), "reply_markup": kb, "rich_message": {"blocks": [blocks[0], PHOTO_BLOCK] + blocks[1:]}}
            r = await bot_form("sendRichMessage", fields, {"chart": png})
            for _ in range(2):                 # mang / Telegram qua tai -> thu lai, khong bo kieu anh trong tin
                d0 = str(r.get("description") or "")
                if r.get("ok") or not (_net_err(d0) or "Too Many Requests" in d0):
                    break
                await asyncio.sleep(min(10, float((r.get("parameters") or {}).get("retry_after") or 1.5)))
                r = await bot_form("sendRichMessage", fields, {"chart": png})
            if r.get("ok"):
                botst["rich_photo"] = True
                pm = (r.get("result") or {}).get("message_id")
                per_msgs[pm] = {"mode": "inline"}
                track_new("per", chat, pm, user_mid)
                return
            desc = str(r.get("description"))
            if "Too Many Requests" in desc:    # bi gioi han -> bo bieu do, gui bang chu ngay (khong gui them anh)
                log("/per: Telegram giới hạn gửi ảnh — gửi bảng không kèm biểu đồ")
                png = None
                await asyncio.sleep(1)
            else:
                log(f"/per: Telegram không nhận ảnh trong tin ({desc[:120]}) — gửi biểu đồ thành ảnh riêng phía trên bảng")
            if "photo" in desc.lower() and "block" in desc.lower():
                botst["rich_photo"] = False    # chi tat han khi Telegram noi ro khong ho tro anh trong rich message
        if png:
            r = await bot_form("sendPhoto", {"chat_id": str(chat)}, {"photo": png})   # cach 2: anh rieng, ngay tren bang
            if r.get("ok"):
                photo_mid = (r.get("result") or {}).get("message_id")
            else:
                log(f"⚠️ Không gửi được biểu đồ: {str(r.get('description'))[:100]}")
    mid, _ = await _send_rich(chat, text, blocks, kb)
    if not mid:
        log("⚠️ /per: không gửi được bảng — thử gửi bản chữ")
        mid, _ = await _send(chat, text[:4000], kb)
    if mid:
        per_msgs[mid] = {"mode": "sep", "photo": photo_mid}
    track_new("per", chat, mid, photo_mid, user_mid)
    while len(per_msgs) > 30:
        per_msgs.pop(next(iter(per_msgs)))


async def per_edit(chat, mid, kind):
    info0 = per_msgs.get(mid) or {}
    if kind != "h":
        info0.pop("open", None)
    text, blocks, kb, png = await per_build(kind, opened=info0.get("open"))
    info = per_msgs.get(mid) or {}
    if png and info.get("mode") == "inline":
        r = await bot_form("editMessageText", {"chat_id": str(chat), "message_id": str(mid), "reply_markup": kb,
                                               "rich_message": {"blocks": [blocks[0], PHOTO_BLOCK] + blocks[1:]}},
                           {"chart": png})
        if r.get("ok") or "not modified" in str(r.get("description")):
            return
        log(f"/per: không sửa được tin có ảnh ({str(r.get('description'))[:100]}) — sửa bảng không kèm biểu đồ")
    if png and info.get("photo"):
        r = await bot_form("editMessageMedia", {"chat_id": str(chat), "message_id": str(info["photo"]),
                                                "media": {"type": "photo", "media": "attach://chart"}}, {"chart": png})
        if not r.get("ok") and "not modified" not in str(r.get("description")):
            log(f"/per: không cập nhật được ảnh biểu đồ ({str(r.get('description'))[:100]})")
    r = {}
    if cfg.get("widgets", True) and botst.get("rich") is not False:
        r = await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid,
                          rich_message={"blocks": blocks}, reply_markup=kb)
    if not r.get("ok") and "not modified" not in str(r.get("description")):
        r = await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid, text=text[:4000], reply_markup=kb)
        if not r.get("ok") and "not modified" not in str(r.get("description")):
            log(f"⚠️ /per: không sửa được tin ({str(r.get('description'))[:100]})")


def send(chat, text):
    """Gui tin o nen: lenh tiep theo khong phai cho tin truoc gui xong."""
    asyncio.create_task(_send(chat, text))


async def notify(text):
    if cfg["bot_token"] and cfg["bot_owner_id"]:
        send(cfg["bot_owner_id"], text)


OM_TTL = 600              # nut Open Minimum Order het han sau 10 phut


om_used = set()            # tin da bam Open Minimum Order (chong bam 2 lan)


async def notify_order(text, opened, kb=None):
    """Tin bao vao lenh; neu co it nhat 1 acc vao duoc lenh -> gui tiep bang /status (tu cap nhat) ngay ben duoi."""
    if not (cfg["bot_token"] and cfg["bot_owner_id"]):
        return
    chat = cfg["bot_owner_id"]
    await _send(chat, text, kb)                # cho tin ket qua gui xong de bang /status nam ngay sau no
    if not opened:
        return
    try:
        await asyncio.sleep(0.8)               # cho Binance ghi nhan position + TP/SL vua dat
        await asyncio.gather(*(refresh_one(c) for c in clients))
        cfg["live_opened"] = time.time()       # vua mo lenh -> /status sua nhanh trong 1 gio
        save_cfg()
        await start_live(chat)
    except Exception as e:
        log(f"⚠️ Không gửi được bảng /status sau lệnh: {type(e).__name__}: {str(e)[:100]}")


async def send_update_note():
    """Sau khi cap nhat / quay ve ban cu: gui change log, thu lai toi khi gui duoc (toi da ~2 phut)."""
    for _ in range(40):
        await asyncio.sleep(max(3, min(flood_wait(), 900)))
        note = cfg.get("update_note")
        if not note:
            return
        if not (cfg["bot_token"] and cfg["bot_owner_id"]):
            continue
        try:
            m_old = re.search(r"(\d+(?:\.\d+)+) →", note)
            if note.startswith("⬆️") and m_old:
                rm, _ = await _send_rich(cfg["bot_owner_id"],
                                         *changelog_msg(f"⬆️ Đã cập nhật v{m_old.group(1)} → v{VERSION}",
                                                        changelog_since(m_old.group(1))))
            else:
                rm, _ = await _send(cfg["bot_owner_id"], note)
            if rm:
                cfg["update_note"] = ""
                save_cfg()
                track_add("update", cfg["bot_owner_id"], rm)
                log(f"Đã gửi change log v{VERSION} qua bot")
                return
        except Exception as e:
            log(f"Gửi change log lỗi: {type(e).__name__}: {str(e)[:100]}")


async def tg_keepalive():
    """Giu san 1 ket noi toi Telegram de tin tra loi khong phai mo ket noi moi."""
    while True:
        await asyncio.sleep(20)
        if cfg["bot_token"] and botst["ok"]:
            await bot_api("getMe", _timeout=6, _quiet=True)


FAST_CMDS = ("/buy", "/sell", "/buyall", "/sellall", "/close")


bot_q = None               # cac tin khac: xu ly lan luot theo thu tu nhan


order_gate = None          # cac lenh vao / dong chay lan luot voi nhau, nhung KHONG phai cho cac tin khac xu ly xong


bg_tasks = set()           # giu tham chieu toi cac viec chay nen quan trong (asyncio chi giu tham chieu yeu)


def spawn(coro):
    t = asyncio.create_task(coro)
    bg_tasks.add(t)
    t.add_done_callback(bg_tasks.discard)
    return t


def is_fast_update(u):
    """Tin nay la lenh vao / dong (bot: /buy /sell /buyall /sellall /close; kenh: 'm #coin ...')?"""
    txt = ((u.get("message") or {}).get("text") or "").strip()
    w = txt.split()[0:1]
    if w and w[0].split("@")[0].lower() in FAST_CMDS:
        return True
    if txt and not txt.startswith("/") and live.get("fill") and time.time() - live["fill"]["t"] < FILL_TTL:
        return True                        # phan con thieu cua lenh vao dang dien do
    return False


async def run_update(u):
    try:
        await handle_update(u)
    except Exception as e:
        log(f"⚠️ Lỗi xử lý lệnh bot: {type(e).__name__}: {e}")


async def run_fast_update(u):
    async with order_gate:
        await run_update(u)


async def bot_worker():
    while True:
        u = await bot_q.get()
        await run_update(u)


async def bot_loop():
    global bot_q, order_gate
    bot_q, order_gate = asyncio.Queue(), asyncio.Lock()
    spawn(bot_worker())
    offset = None
    fails = 0
    while True:
        try:
            if not cfg["bot_token"]:
                botst.update(ok=False, err="")
                await asyncio.sleep(3)
                continue
            p = {"timeout": 25, "allowed_updates": ["message", "callback_query"]}
            if offset:
                p["offset"] = offset
            r = await bot_api("getUpdates", _timeout=40, _quiet=True, **p)
            if not r.get("ok"):
                err = str(r.get("description") or "không kết nối được Telegram")
                if err != botst["err"]:
                    log(f"⚠️ Bot Telegram không nhận được lệnh: {err}")
                    if "conflict" in err.lower():
                        log("⚠️ Có 2 bản bot cùng chạy với 1 token Telegram — tắt bớt 1 bản (chỉ để lại 1).")
                botst.update(ok=False, err=err)
                if any(x in err for x in ("Timeout", "Gateway", "Connect", "Disconnected", "Server", "502", "504")):
                    fails += 1
                    if fails % 3 == 0:         # loi mang lien tiep -> mo ket noi moi toi Telegram
                        log("🔄 Telegram chập chờn — mở lại kết nối tới Telegram")
                        tg_reconnect()
                await asyncio.sleep(3 if fails < 3 else 5)
                continue
            fails = 0
            if not botst["ok"] or botst["token"] != cfg["bot_token"]:
                me = await bot_api("getMe", _quiet=True)
                botst["name"] = "@" + str((me.get("result") or {}).get("username") or "?")
                botst["token"] = cfg["bot_token"]
                log(f"🤖 Bot Telegram đã kết nối: {botst['name']} — hãy nhắn lệnh cho đúng bot này")
                note = None                    # change log gui o send_update_note()
                if note and cfg["bot_owner_id"]:
                    m_old = re.search(r"(\d+(?:\.\d+)+) →", note)
                    if note.startswith("⬆️") and m_old:
                        rm, _ = await _send_rich(cfg["bot_owner_id"],
                                                 *changelog_msg(f"⬆️ Đã cập nhật v{m_old.group(1)} → v{VERSION}",
                                                                changelog_since(m_old.group(1))))
                    else:
                        rm, _ = await _send(cfg["bot_owner_id"], note)
                    track_add("update", cfg["bot_owner_id"], rm)
                    cfg["update_note"] = ""
                    save_cfg()
            botst.update(ok=True, err="", last=time.time())
            for u in r["result"]:
                offset = u["update_id"] + 1
                if is_fast_update(u):          # lenh vao / dong: chay NGAY, khong cho tin truoc do (/status, nut bam...) xu ly xong
                    spawn(run_fast_update(u))
                else:
                    bot_q.put_nowait(u)
        except Exception as e:
            log(f"⚠️ bot loop: {type(e).__name__}: {e}")
            await asyncio.sleep(3)


async def clear_pending_later():
    await asyncio.sleep(45)
    if os.path.exists(PENDING):        # ban moi da chay on dinh 45s -> xoa dau "cho kiem chung"
        try:
            os.remove(PENDING)
        except Exception:
            pass


# ============================================================================
# Binance USDⓈ-M Futures: sub account, hop dong, bac don bay, gia
# ============================================================================
EXTRA_EVERY = 15           # giay: hoi lai entry / phi / TP / SL / Trailing cua position (ngoai nhung luc position doi)
ORDER_PRICE_AGE = 8        # vao lenh: gia cu toi 8 giay van dung de tinh so luong (TP/SL dat theo entry that sau khi khop)
STALE_PRICE_OK = 120       # khong hoi duoc gia moi: gia cu toi 2 phut van dung duoc
INS_RELOAD = 60            # tim khong thay hop dong: tai lai danh sach toi da 1 lan / phut (coin moi niem yet)
_ins = {"t": 0.0}


def _f(x, d=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return d


def _true(x):
    return x is True or str(x).lower() == "true"


def close_side(p):
    """Chieu cua lenh DONG position p."""
    return "SELL" if p["side"] == "Buy" else "BUY"


def algo_type(o):
    return str(o.get("orderType") or o.get("type") or "")


class Sub(Account):
    """1 sub account Binance. Moi vong /status chi goi 1 API (/fapi/v3/account: so du + position);
    entry chinh xac, phi, TP / SL / Trailing duoc hoi them khi position doi hoac moi EXTRA_EVERY giay."""

    def __init__(self, name, key, secret, tr):
        super().__init__(name, key, secret, tr)
        self.equity = None
        self.extra = {}            # (symbol, positionSide) -> {entry, fee, tp, sl, ts, act}
        self.extra_t = 0.0
        self.extra_sig = None
        self.dirty = True          # bot vua dat / go TP, SL, Trailing -> vong sau hoi lai

    def same_key(self, cr):
        return self._key == cr.api_key and self._secret == cr.api_secret

    async def load_extra(self, syms):
        risk, *algos = await asyncio.gather(self.position_risk(), *(self.open_algo_orders(s) for s in syms))
        ex = {}
        for r in risk:
            amt, entry, be = _f(r.get("positionAmt")), _f(r.get("entryPrice")), _f(r.get("breakEvenPrice"))
            ex[(r["symbol"], r.get("positionSide") or "BOTH")] = {
                "amt": amt, "entry": entry, "tp": "", "sl": "", "ts": "", "act": "",
                # gia hoa von cua Binance da gom phi -> phi da tra cho position = (hoa von - entry) x so luong
                "fee": max(0.0, (be - entry) * amt) if be > 0 and entry > 0 else 0.0}
        for rows in algos:
            for o in rows or []:
                e = ex.get((o.get("symbol"), o.get("positionSide") or "BOTH"))
                if not e or o.get("side") != ("SELL" if e["amt"] > 0 else "BUY"):
                    continue
                typ = algo_type(o)
                if typ == "TRAILING_STOP_MARKET":
                    e["ts"] = str(o.get("callbackRate") or o.get("priceRate") or "")
                    e["act"] = str(o.get("activatePrice") or o.get("activationPrice") or "")
                elif _true(o.get("closePosition")) and typ in ("TAKE_PROFIT_MARKET", "STOP_MARKET"):
                    e["tp" if typ == "TAKE_PROFIT_MARKET" else "sl"] = str(o.get("triggerPrice") or "")
        self.extra, self.extra_t = ex, time.time()

    def shape(self, p):
        """1 dong position cua /fapi/v3/account -> dict position dung chung trong bot (giong BabyBB)."""
        sym, ps = p["symbol"], p.get("positionSide") or "BOTH"
        amt, pnl, notional = _f(p.get("positionAmt")), _f(p.get("unrealizedProfit")), _f(p.get("notional"))
        e = self.extra.get((sym, ps)) or {}
        entry = e.get("entry") or ((notional - pnl) / amt if amt else 0.0)
        im = _f(p.get("initialMargin"))
        lev = int(round(abs(notional) / im)) if im > 0 else int(self.lev.get(sym) or lev_cache.get((self.name, sym)) or 1)
        value = entry * abs(amt)
        return {"symbol": sym, "side": "Buy" if amt > 0 else "Sell", "size": fmt(abs(D(p.get("positionAmt") or 0))),
                "avg": entry, "pnl": pnl, "pct": (pnl / value * 100) if value else 0.0, "lev": str(max(lev, 1)),
                "idx": {"BOTH": 0, "LONG": 1, "SHORT": 2}.get(ps, 0), "ps": ps, "fee": e.get("fee", 0.0),
                "tp": e.get("tp", ""), "sl": e.get("sl", ""), "ts": e.get("ts", ""), "act": e.get("act", "")}

    async def snapshot(self, full=False):
        """-> (so du kha dung, [position])"""
        a = await self.account()
        self.equity = _f(a.get("totalMarginBalance"), None)
        raw = [p for p in a.get("positions") or [] if _f(p.get("positionAmt"))]
        sig = tuple(sorted((p["symbol"], p.get("positionSide") or "BOTH", str(p.get("positionAmt"))) for p in raw))
        if not raw:
            self.extra, self.extra_sig, self.dirty = {}, sig, False
        elif full or self.dirty or sig != self.extra_sig or time.time() - self.extra_t > EXTRA_EVERY:
            self.dirty = False
            try:
                await self.load_extra(sorted({p["symbol"] for p in raw}))
                self.extra_sig = sig
            except Exception:
                self.dirty = True              # vong sau hoi lai; tam dung so lieu dang co
                if full:
                    raise
        return _f(a.get("availableBalance")), [self.shape(p) for p in raw]

    async def balance(self):
        return (await self.snapshot())[0]

    async def positions(self):
        return (await self.snapshot(full=True))[1]


def rebuild_clients():
    """Dung lai danh sach acc tu kho key da ma hoa. Acc khong doi key thi giu nguyen (khong mat so lieu dang nho)."""
    global clients
    old = {c.name: c for c in clients}
    new, sec = [], []
    for cr in (store.all() if store else []):
        c = old.get(cr.name)
        if c is None or not c.same_key(cr):
            c = Sub(cr.name, cr.api_key, cr.api_secret, transport)
        new.append(c)
        sec += [cr.api_key, cr.api_secret]
    _secrets[:] = sec
    clients = new
    names = {c.name for c in clients}
    for k in [k for k in status if k not in names]:
        status.pop(k, None)
    for k in [k for k in lev_cache if k[0] not in names]:
        lev_cache.pop(k, None)


async def sync_time(force=False):
    """Do lech giua dong ho may va Binance (Binance tu choi lenh neu gio gui di lech qua nhieu)."""
    global time_offset
    try:
        await transport.sync_time()
        new = int(transport.offset_ms or 0)
        if abs(new - time_offset) > 1500:
            log(f"🕒 Đồng hồ máy lệch {new / 1000:+.1f}s so với Binance — đã tự bù")
        time_offset = new
    except Exception as e:
        log(f"Không đồng bộ được giờ Binance: {type(e).__name__}")


def parse_instrument(row):
    """1 dong cua /fapi/v1/exchangeInfo -> thong tin hop dong, hoac None neu khong phai USDT perpetual dang giao dich."""
    sym = str(row.get("symbol") or "")
    if row.get("status") != "TRADING" or row.get("quoteAsset") != "USDT" or not sym.endswith("USDT") \
            or "PERPETUAL" not in str(row.get("contractType") or ""):
        return None
    f = {x.get("filterType"): x for x in row.get("filters") or []}
    lot = f.get("MARKET_LOT_SIZE") or f.get("LOT_SIZE") or {}
    base_lot = f.get("LOT_SIZE") or lot
    try:
        step = D(lot.get("stepSize") or base_lot["stepSize"])
        if step <= 0:
            step = D(base_lot["stepSize"])
        old = instruments.get(sym) or {}
        return {"step": step, "min": D(lot.get("minQty") or base_lot["minQty"]),
                "maxmkt": D(lot.get("maxQty") or base_lot["maxQty"]), "tick": D(f["PRICE_FILTER"]["tickSize"]),
                "maxlev": float(risk_tiers[sym][0][0]) if risk_tiers.get(sym) else old.get("maxlev", float(DEFAULT_MAXLEV)),
                "minval": float((f.get("MIN_NOTIONAL") or {}).get("notional") or 5),
                "base": row.get("baseAsset") or sym[:-4]}
    except (KeyError, ArithmeticError, ValueError):
        return None


not_trading = {}       # USDT perp co tren san nhung khong cho giao dich: symbol -> status (vd PENDING_TRADING, SETTLING)


def not_trading_of(coin):
    """Coin go vao khop 1 hop dong dang KHONG giao dich duoc -> (symbol, status), khong thi None."""
    return next(((s, not_trading[s]) for s in coin_cands(coin) if s in not_trading and s not in instruments), None)


async def load_instruments(symbol=None):
    """Tai danh sach hop dong USDT perpetual (Binance tra ca danh sach trong 1 lan goi). -> so hop dong"""
    data = await transport.public("/fapi/v1/exchangeInfo")
    found, idle = {}, {}
    for row in data.get("symbols") or []:
        ins = parse_instrument(row)
        if ins:
            found[row["symbol"]] = ins
        elif row.get("quoteAsset") == "USDT" and "PERPETUAL" in str(row.get("contractType") or ""):
            idle[str(row.get("symbol"))] = str(row.get("status") or "?")
    if found:
        instruments.clear()
        instruments.update(found)
        signals.SYMBOLS.clear()
        signals.SYMBOLS.update(found)
        not_trading.clear()
        not_trading.update(idle)
        _ins["t"] = time.time()
    return len(found)


def _store_tiers(rows):
    """leverageBracket -> risk_tiers[symbol] = [(don bay toi da, gia tri position toi da)], bac don bay cao nhat dung dau."""
    n = 0
    for row in rows or []:
        try:
            t = sorted(((int(b["initialLeverage"]), float(b["notionalCap"])) for b in row.get("brackets") or []),
                       key=lambda x: -x[0])
        except (KeyError, TypeError, ValueError):
            continue
        if t:
            risk_tiers[row["symbol"]] = t
            if row["symbol"] in instruments:
                instruments[row["symbol"]]["maxlev"] = float(t[0][0])
            n += 1
    return n


async def load_tiers(symbol=None, c=None):
    """Bang bac don bay cua Binance (can API key): 1 coin, hoac moi coin trong 1 lan goi."""
    c = c or (clients[0] if clients else None)
    if c is None:
        return 0
    if symbol:
        return _store_tiers([{"symbol": symbol, "brackets": await c.brackets(symbol)}])
    return _store_tiers(await c.all_brackets())


async def tiers_for(c, symbol):
    if not risk_tiers.get(symbol):
        await load_tiers(symbol, c)
    return risk_tiers.get(symbol) or []


sym_cfg = {}            # (ten acc, symbol) -> {"margin": "CROSSED" | "ISOLATED", "lev": don bay dang dat tren Binance}
symcfg_ok = {}          # ten acc -> luc doc xong cau hinh coin gan nhat


async def load_symcfg(c):
    """Che do ky quy (Cross / Isolated) + don bay dang dat cua MOI coin tren 1 acc (GET /fapi/v1/symbolConfig, 1 lan goi).
    Binance dat 2 thu nay rieng cho tung coin (Bybit dat ky quy theo ca tai khoan)."""
    rows = await c.symbol_config()
    changed = False
    for it in rows or []:
        sym = it.get("symbol")
        if not sym:
            continue
        lev = int(_f(it.get("leverage"))) or None
        sym_cfg[(c.name, sym)] = {"margin": str(it.get("marginType") or "").upper(), "lev": lev}
        if lev and (c.name, sym) in lev_cache and lev_cache[(c.name, sym)] != float(lev):
            lev_cache[(c.name, sym)] = float(lev)          # doi don bay tren web / app Binance -> nho theo san
            cfg.setdefault("lev_known", {})[f"{c.name}|{sym}"] = float(lev)
            changed = True
        if lev and c.lev.get(sym) not in (None, lev):
            c.lev[sym] = lev
    symcfg_ok[c.name] = time.time()
    if changed:
        save_cfg()


async def symcfg_loop():
    """Doc lai che do ky quy + don bay cua tung coin 10 phut / lan (acc moi / loi thi thu lai sau 30 giay)."""
    while True:
        for c in list(clients):
            try:
                await load_symcfg(c)
            except Exception as e:
                log(f"{c.name}: chưa đọc được chế độ ký quỹ / đòn bẩy từng coin: {explain(e)[:80]}")
        done = clients and all(c.name in symcfg_ok for c in clients)
        await asyncio.sleep(600 if done else 30)


async def margin_mode_note():
    """/lev max: Cross Margin thi don bay max khong lam gia thanh ly gan hon; Isolated thi co -> canh bao.
    Binance dat ky quy theo TUNG COIN: liet ke coin nao dang Isolated o acc nao."""
    async def one(c):
        try:
            await asyncio.wait_for(load_symcfg(c), 6)
            return True
        except Exception:
            return c.name in symcfg_ok
    res = await asyncio.gather(*(one(c) for c in clients))
    unk = [c.name for c, ok in zip(clients, res) if not ok]
    iso = {}
    for (n, sym), v in sym_cfg.items():
        if n in {c.name for c in clients} and v.get("margin", "").startswith("ISO"):
            iso.setdefault(n, []).append(coin_of(sym))
    if iso:
        lst = "; ".join(f"{n}: {', '.join(sorted(v)[:6])}{' …' if len(v) > 6 else ''}" for n, v in iso.items())
        return (f"⚠️ Đang để Isolated Margin ({lst}): đòn bẩy max làm giá thanh lý GẦN hơn nhiều. "
                "Nên chuyển các coin này sang Cross Margin trên Binance, hoặc dùng /lev auto.")
    if unk:
        return f"Chưa kiểm tra được chế độ ký quỹ của {', '.join(unk)} — xem trên Binance: phải là Cross Margin thì đòn bẩy max mới không làm giá thanh lý gần hơn."
    return ("✅ Cả " + str(len(clients)) + " acc đang để Cross Margin ở mọi coin: đòn bẩy max không làm giá thanh lý gần hơn "
            "(thanh lý tính theo size và số dư cả tài khoản), chỉ giúp lệnh đi thẳng 1 lượt, không phải đổi đòn bẩy.")


async def risk_loop():
    """Lay san bang bac don bay cua moi coin (lam moi 6 gio / lan) de luc vao lenh tinh duoc ngay don bay + size hop le."""
    while True:
        ok, err = False, "Binance không trả dữ liệu"
        for c in list(clients):                # acc dau loi key thi thu acc ke
            try:
                if await load_tiers(c=c):
                    ok = True
                    break
            except Exception as e:
                err = explain(e)
        if ok:
            await asyncio.sleep(6 * 3600)
            continue
        if clients:
            log(f"Chưa lấy được bảng bậc đòn bẩy của Binance ({err[:80]}) — thử lại sau 5 phút")
        await asyncio.sleep(300 if clients else 5)


async def resolve_symbol(coin):
    """#eth -> ETHUSDT. DUNG TEN truoc, roi cac kieu Binance them so cho coin gia nho (1000PEPEUSDT). Khong thay -> None."""
    cands = coin_cands(coin)
    resolve_err["msg"] = ""
    for s in cands:
        if s in instruments:
            return s
    if time.time() - _ins["t"] > INS_RELOAD:   # coin moi niem yet / danh sach chua tai duoc -> tai lai
        try:
            await asyncio.wait_for(load_instruments(), 6)
        except Exception as e:
            resolve_err["msg"] = explain(e)
    for s in cands:
        if s in instruments:
            return s
    return None


async def price_loop():
    """Lay gia tat ca hop dong moi giay de luc vao lenh khong phai hoi gia nua."""
    while True:
        try:
            if clients:
                rows = await transport.public("/fapi/v2/ticker/price")
                m = {}
                for t in rows:
                    try:
                        m[t["symbol"]] = float(t["price"])
                    except (KeyError, TypeError, ValueError):
                        pass
                if m:
                    prices["map"], prices["t"] = m, time.time()
        except Exception:
            pass
        await asyncio.sleep(1)


async def get_price(symbol):
    """Gia de tinh so luong coin tu size USDT. -> (gia, None) hoac (None, loi)"""
    m = prices["map"]
    if time.time() - prices["t"] <= ORDER_PRICE_AGE and symbol in m:
        return m[symbol], None
    err = ""
    for _ in range(2):
        try:
            r = await asyncio.wait_for(transport.public("/fapi/v2/ticker/price", symbol=symbol), 2.5)
            px = float(r["price"])
            if px > 0:
                return px, None
            err = "giá = 0"
        except Exception as e:
            err = explain(e)
    if m.get(symbol, 0) > 0 and time.time() - prices["t"] <= STALE_PRICE_OK:
        log(f"Không hỏi được giá {symbol} ({err[:60]}) — dùng giá {time.time() - prices['t']:.0f} giây trước để vào lệnh")
        return m[symbol], None
    return None, err


async def set_lev(c, symbol, lev):
    """Dat don bay; tra ve None neu ok, nguoc lai tra ve thong bao loi. Loi mang -> thu lai 1 lan."""
    err = ""
    for _ in range(2):
        try:
            await c.set_leverage(symbol, int(lev))
            lev_know(c.name, symbol, lev)
            return None
        except BinanceError as e:
            if e.code == -4046:                # khong can doi
                lev_know(c.name, symbol, lev)
                return None
            return explain(e)
        except NET_ERR as e:
            err = explain(e)
            await asyncio.sleep(0.2)
    return err or "không đặt được đòn bẩy"


# ============================================================================
# TP / SL / Trailing Stop: lenh dieu kien cua Binance (POST /fapi/v1/algoOrder)
# TP = TAKE_PROFIT_MARKET, SL = STOP_MARKET, ca hai voi closePosition=true (dong toan bo position khi gia cham).
# ============================================================================
def algo_kind(o):
    """Lenh dieu kien nay la gi doi voi position: 'tp' / 'sl' / 'trail' / None (lenh khac, bot khong dung toi)."""
    typ = algo_type(o)
    if typ == "TRAILING_STOP_MARKET":
        return "trail"
    if _true(o.get("closePosition")):
        return {"TAKE_PROFIT_MARKET": "tp", "STOP_MARKET": "sl"}.get(typ)
    return None


async def algo_of(c, p):
    """Cac lenh dieu kien dang cho cua position p -> {'tp': [...], 'sl': [...], 'trail': [...]}"""
    out = {"tp": [], "sl": [], "trail": []}
    for o in await c.open_algo_orders(p["symbol"]):
        k = algo_kind(o)
        if k and (o.get("positionSide") or "BOTH") == p.get("ps", "BOTH") and o.get("side") == close_side(p):
            out[k].append(o)
    return out


async def algo_cancel(c, orders):
    for o in orders:
        try:
            await c.cancel_algo(o["algoId"])
        except BinanceError as e:
            if e.code not in (-2011, -2013):   # lenh da khop / da huy tu truoc
                raise


async def price_now(symbol):
    if time.time() - prices["t"] <= PRICE_MAX_AGE and symbol in prices["map"]:
        return float(prices["map"][symbol])
    return (await get_price(symbol))[0]


async def set_tpsl_one(c, p, tp=None, sl=None):
    """Dat TP / SL (gia) cho 1 position cua 1 acc. tp/sl = None: giu nguyen; 0: go bo. -> (ok, loi)
    Muc da bi gia vuot qua thi tu choi TRUOC khi go lenh cu, de khong bao gio lam mat SL dang co."""
    sym = p["symbol"]
    try:
        ins = instruments.get(sym)
        if not ins:
            await load_instruments()
            ins = instruments.get(sym)
        if not ins:
            return False, "không lấy được thông tin hợp đồng"
        up = p["side"] == "Buy"
        want = {}
        for k, v in (("tp", tp), ("sl", sl)):
            if v is not None:
                want[k] = round_tick(D(str(v)), ins["tick"]) if v else None
        px = await price_now(sym) if any(want.values()) else None
        for k, v in want.items():
            if v is None or not px:
                continue
            above = (k == "tp") == up          # TP Long / SL Short nam TREN gia hien tai
            if (float(v) <= px) if above else (float(v) >= px):
                return False, (f"{k.upper()} {num(v)} phải {'cao' if above else 'thấp'} hơn giá hiện tại {num(px)} "
                               "(đặt vậy Binance sẽ khớp ngay)")
        old = await algo_of(c, p)
        errs = []
        for k, v in want.items():
            await algo_cancel(c, old[k])
            if v is None:
                p[k] = ""
                continue
            try:
                await c.algo_close_order(sym, close_side(p), p.get("ps", "BOTH"), ALGO_TYPE[k], fmt(v),
                                         new_id(k), WORKING_TYPE)
                p[k] = fmt(v)
            except Exception as e:
                msg = "giá đã chạy qua mức này, Binance sẽ khớp ngay" if getattr(e, "code", None) == -2021 else explain(e)
                errs.append(f"{k.upper()} {num(v)}: {msg}")
                for o in old[k][:1]:           # dat moi khong duoc -> dat lai muc cu, khong de position mat TP / SL
                    try:
                        await c.algo_close_order(sym, close_side(p), p.get("ps", "BOTH"), ALGO_TYPE[k],
                                                 str(o.get("triggerPrice")), new_id(k), WORKING_TYPE)
                        errs[-1] += f" — giữ {k.upper()} cũ {num(o.get('triggerPrice'))}"
                    except Exception:
                        errs[-1] += f" — ⚠️ {k.upper()} cũ đã bị gỡ, hãy đặt lại"
        c.dirty = True
        return (not errs), "; ".join(errs)
    except Exception as e:
        c.dirty = True
        return False, explain(e)


ALGO_TYPE = {"tp": "TAKE_PROFIT_MARKET", "sl": "STOP_MARKET"}


def trail_rate_ok(rate):
    return TRAIL_NATIVE_MIN <= rate <= TRAIL_NATIVE_MAX and abs(rate * 10 - round(rate * 10)) < 1e-9


async def trail_native(c, p, rate, act, px):
    """Dat Trailing Stop tren san Binance cho TOAN BO position 1 acc. rate = 0 -> go. -> (ok, loi, khoang cach gia)"""
    sym = p["symbol"]
    try:
        ins = instruments.get(sym)
        if not ins:
            await load_instruments()
            ins = instruments.get(sym)
        if not ins:
            return False, "không lấy được thông tin hợp đồng", D(0)
        old = (await algo_of(c, p))["trail"]
        if not rate:
            await algo_cancel(c, old)
            c.dirty = True
            p["ts"] = p["act"] = ""
            return True, "", D(0)
        if not trail_rate_ok(rate):
            return False, (f"Binance chỉ nhận Callback từ {TRAIL_NATIVE_MIN:g}% đến {TRAIL_NATIVE_MAX:g}%, "
                           "bước 0.1%"), D(0)
        dist = max(round_tick(D(str((act or px) * rate / 100)), ins["tick"]), ins["tick"])
        await algo_cancel(c, old)              # Trailing moi thay Trailing cu
        await c.algo_trailing(sym, close_side(p), p.get("ps", "BOTH"), p["size"], f"{rate:g}",
                              fmt(round_tick(D(str(act)), ins["tick"])) if act else None, new_id("tr"), WORKING_TYPE)
        c.dirty = True
        p["ts"] = f"{rate:g}"
        return True, "", dist
    except Exception as e:
        c.dirty = True
        return False, explain(e), D(0)


async def _set_tpsl_all(kind, pct, only=None):
    """Dat lai TP (kind='tp') hoac SL (kind='sl') = entry ± pct% cho moi position tren moi acc; pct = 0 -> go bo.
    -> ban tom tat"""
    busy["n"] += 1
    try:
        async def one(c):
            out = []
            try:
                for p in (cached_positions(c) or await c.positions()):     # so lieu dang nho con moi -> khong hoi lai
                    sym = p["symbol"]
                    if only and sym != only:
                        continue
                    if not p["avg"]:
                        out.append(f"❌ {c.name}: {coin_of(sym)} — không lấy được giá entry")
                        continue
                    d = 1 if p["side"] == "Buy" else -1          # Long: TP tren, SL duoi. Short: nguoc lai
                    if kind == "sl":
                        d = -d
                    lv = p["avg"] * (1 + d * pct / 100) if pct else 0
                    ok, err = await set_tpsl_one(c, p, **{kind: lv})
                    if ok:
                        what = f"{kind.upper()} {num(lv)}" if pct else f"đã gỡ {kind.upper()}"
                        out.append(f"✅ {c.name}: {side_vn(p['side'])} {coin_of(sym)} — {what}")
                    else:
                        out.append(f"❌ {c.name}: {coin_of(sym)} — {err}")
            except Exception as e:
                out.append(f"❌ {c.name}: {explain(e)}")
            return out
        res = [x for xs in await asyncio.gather(*(one(c) for c in clients)) for x in xs]
    finally:
        busy["n"] -= 1
    head = f"🎯 {kind.upper()} = {pct}% từ entry" if pct else f"🧹 Remove {kind.upper()}"
    if not res:
        res = ["Không có position nào đang mở."]
    elif pct and any(x.startswith("❌") for x in res):
        res.append("💡 Binance không nhận mức mà giá hiện tại đã vượt qua (vd TP Long phải cao hơn giá hiện tại, "
                   "SL Long phải thấp hơn giá hiện tại).")
    for line in [head] + res:
        log(line)
    return head + "\n" + "\n".join(res)


# ============================================================================
# Vao lenh
# ============================================================================
own_orders = set()                 # (ten acc, ma lenh) cac lenh DONG do chinh bot gui -> close watch khong bao lai


async def fix_tpsl(c, symbol, tp, sl, pside, side):
    """Sau khi khop: dat TP/SL chinh xac theo gia entry thuc te cua ca position."""
    if not tp and not sl:
        return
    ins = instruments[symbol]
    err = ""
    for k in range(6):
        await asyncio.sleep(0.4 if k else 0.05)
        try:
            r = next((r for r in await c.position_risk(symbol)
                      if (r.get("positionSide") or "BOTH") == pside and (_f(r.get("positionAmt")) > 0) == (side == "Buy")), None)
            if not r or not _f(r.get("entryPrice")):
                continue
            entry = _f(r["entryPrice"])
            p = {"symbol": symbol, "side": side, "ps": pside, "size": fmt(abs(D(r["positionAmt"]))), "avg": entry}
            tp_px, sl_px = tpsl_prices(entry, "BUY" if side == "Buy" else "SELL", tp, sl, ins["tick"])
            ok, err = await set_tpsl_one(c, p, tp=float(tp_px) if tp_px else None, sl=float(sl_px) if sl_px else None)
            if ok:
                return
            if "mạng" in err:
                continue                       # loi mang -> vong sau thu lai
            fill_note(f"⚠️ {c.name}: chưa đặt được TP/SL cho {coin_of(symbol)} ({err[:120]}) "
                      f"— xem TP/SL của acc này ở /status, cần thì chỉnh bằng Edit TP & SL")
            return
        except Exception as e:
            err = explain(e)
            log(f"⚠️ {c.name}: đặt TP/SL {symbol}: {err}")
    fill_note(f"⚠️ {c.name}: không đặt được TP/SL cho {coin_of(symbol)} ({err[:80] or 'không thấy position'}) — KIỂM TRA TAY!")


# ----------------------------------------------------------------------------
# Phan loai loi Binance (giong cac ham short_margin / transient / permanent ... cua BabyBB 1.39.x)
# r = {"retCode": 0 | ma loi Binance | NET | UNSURE | "httpNNN", "retMsg": ..., "http": ma HTTP}
# ----------------------------------------------------------------------------
UNSURE = "unsure"           # khong chac lenh da toi Binance hay chua -> KHONG dat lenh moi thay the
NET = "net"                 # mat mang khi gui
TOPUP_MAX = 2               # so lan gui bu toi da cho phan lenh khong khop
MARGIN_CODES = (-2019, -2028)
TRANSIENT_CODES = (-1001, -1003, -1008, -1015, -4131)
PERMANENT_CODES = (-1002, -1022, -1121, -2014, -2015, -4087, -4088, -4105, -4140, -4141, -4400, -4401, -4411)


def r_of(e):
    """Loi khi goi Binance -> dict kieu BabyBB."""
    if isinstance(e, BinanceError):
        return {"retCode": e.code if e.code is not None else f"http{e.status}", "retMsg": str(e.msg or ""), "http": e.status}
    if isinstance(e, Unsure):
        return {"retCode": UNSURE, "retMsg": "KHÔNG CHẮC lệnh đã vào hay chưa (mạng tới Binance lỗi đúng lúc gửi)", "http": 0}
    return {"retCode": NET, "retMsg": f"mạng tới Binance lỗi ({type(e).__name__})", "http": 0}


def r_txt(r):
    c = r.get("retCode")
    return str(r.get("retMsg") or "") if c in (NET, UNSURE) or str(c).startswith("http") else f"{r.get('retMsg')} ({c})"


def unsure_err(r):
    """Binance noi 'trang thai thuc hien KHONG RO' (-1006, -1007, HTTP 408 / 503 Unknown error / 5xx khong ma) hoac mat mang:
    lenh co the DA vao -> phai hoi lai theo ma lenh truoc khi gui lenh khac."""
    code, m, h = r.get("retCode"), str(r.get("retMsg", "")).lower(), r.get("http") or 0
    if code in (NET, -1006, -1007) or h == 408:
        return True
    if h >= 500 and code not in TRANSIENT_CODES:
        return not (h == 503 and "service unavailable" in m)
    return False


def transient(r):
    """Loi TAM THOI phia Binance (qua tai, gioi han toc do, bao ve gia): cho mot nhip roi gui lai dung lenh do."""
    code, m, h = r.get("retCode"), str(r.get("retMsg", "")).lower(), r.get("http") or 0
    return code in TRANSIENT_CODES or h == 429 or (h == 503 and "service unavailable" in m) or "try again" in m


def permanent(r):
    """Doi size / don bay / gui lai deu vo ich (API key, quyen, IP, coin dang khoa / chi cho dong): bao loi ngay."""
    code, m, h = r.get("retCode"), str(r.get("retMsg", "")).lower(), r.get("http") or 0
    return (code in PERMANENT_CODES or code == UNSURE or h in (401, 403, 418)
            or any(w in m for w in ("api-key", "api key", "permission", "only reduceonly", "only reduce-only")))


def short_margin(r):
    m = str(r.get("retMsg", "")).lower()
    return r.get("retCode") in MARGIN_CODES or "insufficient" in m


def risk_reject(r):
    """Gia tri position vuot tran cua bac don bay dang dat (-2027)."""
    return r.get("retCode") == -2027 or "maximum allowable position" in str(r.get("retMsg", "")).lower()


def qty_reject(r):
    """So luong 1 lenh vuot muc toi da cua 1 lenh market (-4005)."""
    return r.get("retCode") == -4005 or "greater than max quantity" in str(r.get("retMsg", "")).lower()


def min_reject(r):
    return r.get("retCode") in (-4164, -4004) or "notional must be no smaller" in str(r.get("retMsg", "")).lower()


def limit_reject(r):
    """Loi dang 'vuot gioi han' khac -> thu lai voi size nho hon."""
    m = str(r.get("retMsg", "")).lower()
    if transient(r) or permanent(r) or "price" in m:
        return False
    return any(w in m for w in ("limit", "exceed", "maximum", "too large"))


FILL_FINAL = ("FILLED", "CANCELED", "EXPIRED", "REJECTED", "EXPIRED_IN_MATCH")


async def order_state(c, symbol, cid):
    """-> lenh (dict) neu Binance co lenh nay; False neu Binance tra loi la KHONG co; None neu khong hoi duoc."""
    try:
        return await asyncio.wait_for(c.query_order(symbol, cid), 4)
    except BinanceError as e:
        return False if e.code == -2013 else None
    except Exception:
        return None


async def send_order(c, symbol, side, qty, pside, reduce=False, tag="o", stat=None):
    """Gui 1 lenh market. -> (r, lenh | None).
    Loi tam thoi -> gui lai. Khong ro lenh da toi Binance chua -> hoi lai theo ma lenh TRUOC khi lam gi tiep
    (lenh cu co the da vao, dat them la vao gap doi); Binance noi chac la khong co thi moi gui lai."""
    r, no_ws = {"retCode": NET, "retMsg": "", "http": 0}, False
    for k in range(4):
        cid = new_id(tag)
        t1 = time.time()
        o, r, maybe = (None, None, False) if no_ws else await ws_order(c, symbol, side, qty, pside, reduce, cid)
        if o is not None:                      # di qua WebSocket
            r = {"retCode": 0}
            if stat is not None:
                stat["ws"] = stat.get("ws", 0) + 1
        elif maybe:                            # WebSocket khong thay tra loi: co the da toi san -> hoi lai ben duoi
            r, no_ws = {"retCode": NET, "retMsg": "WebSocket không thấy trả lời", "http": 0}, True
        elif r is None:
            try:
                o = await c.market_order(symbol, side, fmt(qty), pside, reduce, cid)
                r = {"retCode": 0}
            except Exception as e:
                o, r = None, r_of(e)
        if stat is not None:
            stat.setdefault("rt", []).append((time.time() - t1) * 1000)
        if r["retCode"] != 0 and unsure_err(r):
            await asyncio.sleep(0.3)
            found = await order_state(c, symbol, cid)
            if found is False:                 # tra loi 'khong co': hoi them 1 lan cho chac (so lieu co the tre)
                await asyncio.sleep(0.7)
                found = await order_state(c, symbol, cid)
            if found:
                o, r = found, {"retCode": 0}
            elif found is None:
                return {"retCode": UNSURE, "http": 0, "cid": cid,
                        "retMsg": f"KHÔNG CHẮC lệnh đã vào hay chưa — mạng tới Binance lỗi đúng lúc gửi ({str(r.get('retMsg'))[:50]}); "
                                  "tool sẽ báo lại khi hỏi được Binance"}, None
            elif k < 3:
                continue                       # Binance xac nhan 2 lan la lenh chua toi -> gui lai
        if r["retCode"] == 0:
            if reduce:
                own_orders.add((c.name, f"{symbol}:{o.get('orderId')}"))
            o = await wait_filled(c, symbol, o)
            return r, o
        if transient(r) and k < 2:
            if stat is not None:
                stat["resend"] = stat.get("resend", 0) + 1
            await asyncio.sleep(1.5 if (r.get("http") == 429 or r.get("retCode") == -1003) else 0.5)
            continue
        return r, None
    return r, None


async def late_check(c, symbol, side, cid, pside, tp, sl, price):
    """Lenh gui dung luc mat mang, khong ro da vao chua: hoi lai dan (toi ~40 giay) roi bao ket qua that."""
    coin = coin_of(symbol)
    try:
        for w in (2, 4, 8, 12, 15):
            await asyncio.sleep(w)
            o = await order_state(c, symbol, cid)
            if o:
                done = _f(o.get("executedQty"))
                if done > 0:
                    px = _f(o.get("avgPrice")) or float(prices["map"].get(symbol) or price)
                    fill_note(f"ℹ️ {c.name}: lệnh {side_vn(side)} {coin} gửi lúc mạng lỗi thực ra ĐÃ vào (~{done * px:.0f} USDT) "
                              f"— tool đang đặt lại TP/SL theo entry.")
                    spawn(fix_tpsl(c, symbol, tp, sl, pside, side))
                else:
                    fill_note(f"ℹ️ {c.name}: lệnh {side_vn(side)} {coin} gửi lúc mạng lỗi đã tới Binance nhưng KHÔNG khớp — có thể gửi lại lệnh.")
                return
            if o is False:
                fill_note(f"ℹ️ {c.name}: lệnh {side_vn(side)} {coin} gửi lúc mạng lỗi KHÔNG vào (Binance không nhận được) — có thể gửi lại lệnh.")
                return
        fill_note(f"⚠️ {c.name}: vẫn chưa hỏi được Binance lệnh {side_vn(side)} {coin} đã vào hay chưa — xem /status trước khi gửi lại.")
    except Exception as e:
        log(f"⚠️ {c.name}: kiểm tra lại lệnh {symbol}: {type(e).__name__}: {str(e)[:80]}")


async def late_fill(c, symbol, side, cid, want, pside, tp, sl):
    """Binance moi bao 'da nhan lenh' (NEW / dang khop): hoi lai toi khi xong roi bao neu khop thieu."""
    coin = coin_of(symbol)
    try:
        for w in (1, 2, 4, 8):
            await asyncio.sleep(w)
            o = await order_state(c, symbol, cid)
            if o and o.get("status") in FILL_FINAL:
                done = D(str(o.get("executedQty") or 0))
                if done > 0:
                    spawn(fix_tpsl(c, symbol, tp, sl, pside, side))
                if done < want:
                    px = _f(o.get("avgPrice")) or float(prices["map"].get(symbol) or 0)
                    fill_note(f"⚠️ {c.name}: lệnh {side_vn(side)} {coin} chỉ khớp ~{float(done) * px:.0f}/{float(want) * px:.0f} USDT "
                              f"(sổ lệnh mỏng / giá chạy quá biên độ bảo vệ giá). Size thật xem ở /status.")
                return
        fill_note(f"⚠️ {c.name}: Binance đã nhận lệnh {side_vn(side)} {coin} nhưng chưa báo khớp xong — xem /status.")
    except Exception as e:
        log(f"⚠️ {c.name}: kiểm tra khớp lệnh {symbol}: {type(e).__name__}: {str(e)[:80]}")


def lev_on_ex(c, symbol):
    """Don bay dang dat tren Binance cho coin nay (None = chua biet)."""
    # uu tien: muc bot vua dat -> muc Binance bao (doc lai 10 phut / lan) -> muc da nho tu lan chay truoc
    v = c.lev.get(symbol) or (sym_cfg.get((c.name, symbol)) or {}).get("lev") or lev_cache.get((c.name, symbol))
    return float(v) if v else None


def risk_plan(brackets, want, avail, lev0, maxlev, ex_val=0.0, cur=None, shrink=1.0, only=None):
    """Don bay + size kha thi NHAT khi bi bac don bay gioi han (don bay cao -> tran gia tri position thap; don bay thap
    -> can nhieu ky quy). Thu moi muc don bay, lay muc cho size lon nhat (<= want); bang nhau thi lay muc gan lev0 nhat."""
    total = avail + (ex_val / cur if ex_val and cur else 0.0)

    def margin(L):
        return max(0.0, (total * SAFETY - ex_val / L) / (1 / L + FEE_RESERVE))

    def tier(L):
        caps = [cap for bl, cap in brackets if bl >= L]
        return max(0.0, max(caps) * RISK_ROOM - ex_val) if caps else 0.0
    if only is not None:
        cands = {float(only)}
    else:
        cands = {float(x) for x in range(1, int(maxlev) + 1)} | {float(lev0)} | {float(bl) for bl, _ in brackets}
        cands = {L for L in cands if 1 <= L <= maxlev + 1e-9}
    best = [(min(want, margin(L), tier(L)) * shrink, L) for L in sorted(cands)]
    top = max(v for v, _ in best) if best else 0
    if top <= 0:
        return lev0, 0.0
    v, L = min(((v, L) for v, L in best if v >= top - max(0.01, top * 0.001)), key=lambda x: (abs(x[1] - float(lev0)), x[1]))
    return int(L), v


def fits(brackets, lev, value):
    caps = [cap for bl, cap in brackets if bl >= lev]
    return bool(caps) and value <= max(caps) * RISK_ROOM


async def open_one(c, symbol, notional, tp, sl, price, allin=None, side="Buy"):
    """allin = None: lenh co size (don bay theo /lev). allin = ("max",): toan bo so du o don bay max cua coin.
    -> 1 dong ket qua (✅ / ❌) dung mau cua BabyBB. Thu tu xu ly loi giong BabyBB 1.39.9."""
    ins = instruments[symbol]
    bside = "BUY" if side == "Buy" else "SELL"
    filled, filled_v = [D(0)], [D(0)]           # so luong da khop + gia tri da khop
    pside = "BOTH"
    try:
        # so du + position: dung so lieu vong /status dang nho neu con moi (khong ton them 1 lan hoi Binance)
        st = status.get(c.name) or {}
        plist = cached_positions(c)
        avail = st.get("balance") if plist is not None else None
        if avail is None:
            err = ""
            for _ in range(2):                  # hoi so du loi -> hoi lai 1 lan
                try:
                    avail, plist = await asyncio.wait_for(c.snapshot(), 6)
                    break
                except Exception as e:
                    err = explain(e)
            if avail is None:
                return f"❌ {c.name}: không lấy được số dư từ Binance ({err[:80]})"
        try:
            hedge, brackets = await asyncio.gather(c.hedge_mode(), tiers_for(c, symbol))
        except Exception as e:
            return f"❌ {c.name}: {explain(e)}"
        if not brackets:
            return f"❌ {c.name}: không lấy được bậc đòn bẩy của {symbol} từ Binance"
        maxlev = int(brackets[0][0])
        pside = ("LONG" if side == "Buy" else "SHORT") if hedge else "BOTH"
        same = next((p for p in plist if p["symbol"] == symbol and p["side"] == side), None)
        opposite = None if hedge else next((p for p in plist if p["symbol"] == symbol and p["side"] != side), None)
        mu = min_usdt(symbol, price)
        size_note, note, lev, lev_first, fixed_lev = "", "", None, False, bool(allin_setting())
        ex_val = float(same["size"]) * same["avg"] if same else 0.0
        cur = (_f(same.get("lev"), 1.0) or 1.0) if same else None
        ex_margin = ex_val / cur if same else 0.0
        if opposite is not None:               # one-way + lenh nguoc chieu = giam / dao position: giu nguyen don bay
            if allin:
                return f"❌ {c.name}: đang có position ngược chiều {symbol} — /close #{coin_of(symbol).lower()} trước"
            real = float(notional)
        else:
            if avail <= 0 and not ex_val:
                return f"❌ {c.name}: số dư = 0"
            lev, real = plan_size(brackets, avail, None if allin else notional, None if allin else allin_setting(),
                                  ex_val, ex_margin)
            if same:                           # Binance ap don bay cho CA position: khong ha don bay cua position dang co
                lev = max(lev, min(int(cur), maxlev))
                if lev != int(cur):
                    note = f" | cả position x{cur:g} → x{lev}"
                    lev_first = True           # lenh tinh theo don bay moi: phai doi TRUOC, gui truoc chac chan bi tu choi
            if lev < 1 or real <= 0:
                return (f"❌ {c.name}: số dư không đủ để mở size tối thiểu ~{mu:g} USDT của {coin_of(symbol)} "
                        f"(khả dụng {avail:.2f} USDT)")
            if allin:
                note = f" | toàn bộ vốn {avail:.2f} USDT"
            elif real < notional - 0.01:
                size_note = f" (giảm size còn {real:.0f} USDT — tối đa với số dư ở x{lev})"
        # Don bay: /lev auto + Cross + chua co position + don bay tren san da du -> giu nguyen (doi don bay cung luc voi lenh
        # lam lenh cham hon). Chua biet don bay tren san -> gui lenh luon, Binance bao thieu ky quy moi doi (lazy).
        lev_task, pre_err, lazy = None, None, False
        known = lev_on_ex(c, symbol)
        cross = (sym_cfg.get((c.name, symbol)) or {}).get("margin", "CROSSED") != "ISOLATED"
        if lev is not None:
            keep_ok = fits(brackets, known if known else maxlev, real)
            if not allin and not fixed_lev and same is None and cross and keep_ok and (known is None or known >= lev):
                lazy = known is None
                if known is not None:
                    lev = int(known)
            elif known != float(lev):
                if lev_first:
                    pre_err = await set_lev(c, symbol, lev)
                else:
                    lev_task = asyncio.create_task(set_lev(c, symbol, lev))
        qty = floor_step(D(str(real)) / D(str(price)), ins["step"])
        minval = float(ins.get("minval") or 0)
        if qty < ins["min"] or float(qty) * price < minval * 0.999:
            if lev_task:
                lev_task.cancel()
            if allin or notional >= mu:        # size dat du lon nhung so du khong mo noi muc toi thieu cua san
                return (f"❌ {c.name}: số dư không đủ để mở size tối thiểu ~{mu:g} USDT của {coin_of(symbol)} "
                        f"(với số dư hiện tại mở được tối đa ~{max(real, 0):.2f} USDT)")
            return f"❌ {c.name}: size quá nhỏ (min ≈ {mu:g} USDT)"
        target = [qty]                          # TONG so luong muon vao
        cap_q, n_parts, n_sent, topups = [ins["maxmkt"]], [0], [0], [0]
        late = []                               # lenh Binance moi nhan, chua khop xong
        flipped = [False]

        async def place_one(q):
            nonlocal pside
            n_sent[0] += 1
            r, o = await send_order(c, symbol, bside, q, pside, stat=order_stat)
            if r["retCode"] == -4061 and not flipped[0]:
                # che do position tren san (one-way / hedge) khac voi dieu tool dang nho -> hoi lai, gui lai
                flipped[0] = True
                h2 = await c.hedge_mode(refresh=True)
                pside = ("LONG" if side == "Buy" else "SHORT") if h2 else "BOTH"
                n_sent[0] += 1
                r, o = await send_order(c, symbol, bside, q, pside, stat=order_stat)
            if r["retCode"] == UNSURE:
                spawn(late_check(c, symbol, side, r["cid"], pside, tp, sl, price))
            return r, o, q

        async def place():
            """Gui phan CON THIEU cua target. Lon hon khoi luong toi da 1 lenh market -> chia nhieu lenh bang nhau, gui cung
            luc (moi dot 5 lenh); Binance van bao qua lon -> chia nho hon. Khop thieu (het han vi bao ve gia / so lenh mong)
            -> gui bu phan thieu toi da TOPUP_MAX lan."""
            bad = None
            for _ in range(5 + TOPUP_MAX):
                rem = target[0] - filled[0] - sum((q for _, q in late), D(0))
                if rem < ins["min"] or float(rem) * price < minval * 0.999:
                    return {"retCode": 0}
                parts, bad, short = split_parts(floor_step(rem, ins["step"]), cap_q[0], ins["step"]), None, False
                for i in range(0, len(parts), 5):
                    grp = parts[i:i + 5]
                    rs = [await place_one(grp[0])] if len(grp) == 1 else await asyncio.gather(*(place_one(p) for p in grp))
                    for r, o, q in rs:
                        if r["retCode"] != 0:
                            bad = bad or r
                            continue
                        n_parts[0] += 1
                        got = D(str(o.get("executedQty") or 0))
                        filled[0] += got
                        # Binance Demo tra avgPrice 0 du lenh da khop -> lay cumQuote, khong co thi gia luc gui lenh
                        avg, cq = D(str(o.get("avgPrice") or 0)), D(str(o.get("cumQuote") or 0))
                        filled_v[0] += cq if cq > 0 else got * (avg if avg > 0 else D(str(price)))
                        if o.get("status") not in FILL_FINAL:
                            late.append((o.get("clientOrderId"), q - got))
                            spawn(late_fill(c, symbol, side, o.get("clientOrderId"), q, pside, tp, sl))
                        elif got < q:
                            short = True
                    if bad:
                        break
                if bad is not None and qty_reject(bad):
                    try:                        # muc toi da 1 lenh cua san vua doi? -> lay lai, roi chia nho hon
                        await asyncio.wait_for(load_instruments(symbol), 3)
                    except Exception:
                        pass
                    new_cap = floor_step(min(instruments[symbol]["maxmkt"], max(parts) / 2), ins["step"])
                    if new_cap < ins["min"]:
                        return bad
                    cap_q[0] = new_cap
                    continue
                if bad is not None:
                    return bad
                if short:
                    if topups[0] >= TOPUP_MAX:
                        return {"retCode": "thin", "retMsg": f"còn thiếu sau {TOPUP_MAX} lần gửi bù — sổ lệnh mỏng hoặc giá chạy "
                                                            "quá biên độ bảo vệ giá của Binance"}
                    topups[0] += 1
                    log(f"{c.name}: lệnh {coin_of(symbol)} khớp thiếu → gửi bù lần {topups[0]}")
                    continue
                return {"retCode": 0}
            return bad or {"retCode": 0}

        pos_dirty[c.name] = time.time()
        r = await place()
        t_ack = time.time()
        lev_err = pre_err
        if lev_task:
            lev_err = await lev_task
            lev_task = None
            if r["retCode"] != 0 and not permanent(r) and (not lev_err or not (short_margin(r) or risk_reject(r))):
                r = await place()               # lenh den truoc khi don bay kip doi -> gui lai
        # Binance tu choi -> tuy loai loi ma doi don bay / giam size / chia lenh / gui lai, cho toi khi vao duoc:
        #   thieu ky quy        : dat dung don bay -> nang don bay (khong vuot bac) -> giam dan size (toi da 8 luot)
        #   vuot bac don bay    : ha don bay theo bang bac, khong du so du thi lay size lon nhat (3 luot)
        #   sat muc toi thieu   : nang len dung muc toi thieu cua san (1 luot)
        #   loi tam thoi keo dai: cho 0.5 giay roi gui lai dung size do
        #   gioi han khac / loi chua ro: gui lai 1 lan, roi giam size con 70% moi luot (5 luot)
        #   loi vinh vien (API key, quyen, coin bi khoa): dung ngay, bao loi
        tries, want0, refreshed, rk, why, gk = 0, real, False, 0, "thiếu ký quỹ", 0
        bumped, lev_stuck, qty0 = False, False, qty
        while r["retCode"] not in (0, "thin") and not permanent(r):
            if short_margin(r):
                if tries >= 8:
                    break
                tries += 1
                mx = max(1, min(maxlev, max_lev_for(brackets, real + ex_val) or 1))
                if lazy:                        # don bay dang dat tren san thap hon muc can -> dat dung muc can, gui lai
                    lazy = False
                    lev_err = await set_lev(c, symbol, lev)
                    if not lev_err:
                        r = await place()
                        continue
                if not allin and lev is not None and lev < mx and not lev_err:
                    err = await set_lev(c, symbol, mx)
                    if not err:
                        note += f" (thiếu ký quỹ → tự nâng đòn bẩy x{lev} → x{mx})"
                        lev = mx
                        r = await place()
                        continue
                lev_eff = float(lev or lev_on_ex(c, symbol) or 1)
                if lev_err:                     # khong doi duoc don bay: tinh size theo don bay dang co THAT tren san
                    lev_eff = float(lev_on_ex(c, symbol) or cur or lev or 1)
                if not refreshed:               # hoi lai so du that, tinh size vua du o don bay hien tai
                    refreshed = True
                    try:
                        fresh = (await asyncio.wait_for(c.snapshot(), 4))[0]
                        real = min(real * 0.98, float(filled[0]) * price
                                   + fresh * SAFETY * lev_eff / (1 + FEE_RESERVE * lev_eff))
                    except Exception:
                        real *= 0.9
                else:
                    real *= 0.85
                q2 = floor_step(D(str(real)) / D(str(price)), ins["step"])
                if q2 < ins["min"] or q2 - filled[0] < ins["min"]:
                    break
                target[0] = q2
                r = await place()
            elif opposite is None and risk_reject(r) and rk < 3 and not lev_stuck:
                # Vuot tran bac don bay o don bay dang dat tren san -> doi sang don bay + size kha thi nhat, gui lai
                rk += 1
                try:
                    await asyncio.wait_for(load_tiers(symbol, c), 3)
                    brackets = risk_tiers.get(symbol) or brackets
                except Exception:
                    pass
                L2, S2 = risk_plan(brackets, want0, avail, lev or 1, maxlev, ex_val, cur, 0.85 ** (rk - 1))
                on_ex = lev_on_ex(c, symbol)
                if S2 > 0 and (on_ex is None or on_ex != float(L2)):
                    err = await set_lev(c, symbol, L2)
                    if err and on_ex is not None:   # khong doi duoc don bay -> giu don bay cu, chi giam size cho vua bac
                        L2, S2 = risk_plan(brackets, want0, avail, on_ex, maxlev, ex_val, cur, 0.85 ** (rk - 1), only=on_ex)
                    elif err:
                        lev_err, lev_stuck = err, True
                        continue
                q2 = floor_step(D(str(S2)) / D(str(price)), ins["step"])
                if S2 <= 0 or q2 < ins["min"]:
                    lev_stuck = True
                    continue
                if S2 < want0 - 0.01:
                    why = "giới hạn bậc đòn bẩy của Binance"
                elif rk == 1 and lev is not None and L2 != lev:
                    note += f" (Binance giới hạn size ở đòn bẩy cao → dùng x{L2})"
                lev, real, lazy, target[0] = L2, S2, False, q2
                r = await place()
            elif min_reject(r):
                # Gia tri lenh sat muc toi thieu cua san (gia nhich, lam tron) -> nang len dung muc toi thieu, gui lai 1 lan
                need = max(D(str(minval)) * D("1.03") / D(str(price)), ins["min"])
                q2 = (need / ins["step"]).to_integral_value(rounding="ROUND_CEILING") * ins["step"]
                if bumped or filled[0] > 0 or q2 <= target[0] or (not allin and notional < minval * 0.95):
                    break
                bumped, target[0], real = True, q2, float(q2) * price
                want0 = min(want0, real)
                r = await place()
            else:
                if gk >= 5 or r["retCode"] == -4061:
                    break
                gk += 1
                if transient(r):
                    await asyncio.sleep(0.5)    # Binance dang ban / bao ve gia: cho them roi gui lai DUNG size do
                elif gk == 1 and not limit_reject(r) and not risk_reject(r):
                    # Loi chua ro: lay lai thong so hop dong (buoc so luong / muc toi thieu co the vua doi) roi gui lai 1 lan
                    try:
                        await asyncio.wait_for(load_instruments(), 5)
                        ins = instruments[symbol]
                    except Exception:
                        await asyncio.sleep(0.25)
                    q2 = floor_step(D(str(real)) / D(str(price)), ins["step"])
                    if q2 >= ins["min"] and q2 - filled[0] >= ins["min"]:
                        target[0] = q2
                else:                           # 'vuot gioi han' / van loi: giam dan size (70% moi luot)
                    real, why = real * 0.7, "Binance giới hạn size của lệnh này"
                    q2 = floor_step(D(str(real)) / D(str(price)), ins["step"])
                    if q2 < ins["min"] or q2 - filled[0] < ins["min"] or float(q2) * price < minval:
                        break
                    target[0] = q2
                r = await place()
        got_late = sum((q for _, q in late), D(0))
        if filled[0] <= 0 and not late:
            if r["retCode"] == UNSURE:
                return f"❌ {c.name}: {r.get('retMsg')}. Xem /status trước khi gửi lại lệnh."
            extra = f" | đặt đòn bẩy x{lev} lỗi: {lev_err}" if lev_err else ""
            if min_reject(r):
                return f"❌ {c.name}: size quá nhỏ (min ≈ {mu:g} USDT)"
            return f"❌ {c.name}: vào lệnh lỗi: {explain_r(r)}{extra}"
        val = float(filled_v[0]) + float(got_late) * price
        if r["retCode"] not in (0, "thin"):     # vao duoc 1 phan, phan con lai Binance khong nhan nua
            size_note = f" (giảm size còn {val:.0f} USDT — phần còn lại Binance từ chối: {explain_r(r)[:90]})"
        elif r["retCode"] == "thin":
            size_note = f" (chỉ khớp ~{val:.0f} USDT: {r['retMsg']})"
        elif filled[0] + got_late < qty0 - ins["step"] / 2:
            size_note = f" (giảm size còn {val:.0f} USDT vì {why})"
        elif size_note:                         # da giam tu truoc khi gui: ghi con so THAT sau khi lam tron
            size_note = re.sub(r"giảm size còn [\d.,]+ USDT", f"giảm size còn {val:.0f} USDT", size_note, count=1)
        if topups[0] and r["retCode"] == 0:
            note += f" (lần đầu khớp thiếu → đã gửi bù {topups[0]} lần, đủ size)"
        if n_parts[0] > 1 + topups[0]:
            note += f" (chia {n_parts[0] - topups[0]} lệnh)"
        if tries or rk or gk or bumped or n_sent[0] > n_parts[0]:
            t_ack = time.time()
            order_stat["resend"] = order_stat.get("resend", 0) + max(0, n_sent[0] - n_parts[0])
        order_ack["t"] = max(order_ack["t"], t_ack)
        lev_txt = "" if (lazy or lev is None) else f"x{lev}"
        if lev_err:                             # lenh da vao o don bay dang co san tren Binance
            old = lev_on_ex(c, symbol)
            log(f"{c.name}: không đổi được đòn bẩy {symbol} sang x{lev} ({lev_err}) — lệnh vào ở đòn bẩy cũ")
            lev_txt = (f"x{old:g}" if old else "đòn bẩy cũ") + f" (không đổi được sang x{lev})"
            note = note.split(" | cả position")[0]
        c.dirty = True
        if opposite is None:
            spawn(fix_tpsl(c, symbol, tp, sl, pside, side))
        return f"✅ {c.name}: {side_vn(side)} {symbol} ~{val:.2f} USDT{', ' + lev_txt if lev_txt else ''}{size_note}{note}"
    except Exception as e:
        if filled[0] > 0:                       # da co lenh khop roi moi loi: KHONG duoc bao la chua vao
            spawn(fix_tpsl(c, symbol, tp, sl, pside, side))
            log(f"⚠️ {c.name}: lỗi sau khi đã vào lệnh {symbol}: {type(e).__name__}: {e}")
            return (f"✅ {c.name}: {side_vn(side)} {symbol} ~{float(filled_v[0]):.2f} USDT "
                    f"(đã vào lệnh; có lỗi phụ sau đó: {type(e).__name__} — xem /status)")
        return f"❌ {c.name}: {explain(e)}"


def r_exc(r):
    """Loi dang dict -> exception de explain() viet ra cau tieng Viet."""
    code = r.get("retCode")
    if code == UNSURE:
        return Unsure()
    if code == NET:
        return httpx.ConnectError(str(r.get("retMsg") or "mạng lỗi"))
    return BinanceError(r.get("http") or 400, code if isinstance(code, int) else None, str(r.get("retMsg") or ""))


def explain_r(r):
    """Loi dang dict -> cau tieng Viet (dung goi y cua explain() khi co)."""
    code = r.get("retCode")
    if isinstance(code, int):
        return explain(BinanceError(r.get("http") or 400, code, str(r.get("retMsg") or "")))
    return r_txt(r)


# ============================================================================
# Dong lenh
# ============================================================================
USDT_LIKE = ("USDT", "USDC", "FDUSD", "BFUSD", "USD1")


def trade_fee(t):
    """Phi cua 1 lan khop, quy ra USDT (phi tra bang BNB thi doi theo gia BNB hien tai)."""
    fee, asset = _f(t.get("commission")), str(t.get("commissionAsset") or "USDT")
    if asset in USDT_LIKE:
        return fee
    return fee * float(prices["map"].get(asset + "USDT") or 0)


async def algo_sweep(c, p):
    """Position da dong het -> go TP / SL / Trailing con treo cua no (neu Binance chua tu go)."""
    try:
        await asyncio.sleep(1.0)
        old = await algo_of(c, p)
        await algo_cancel(c, old["tp"] + old["sl"] + old["trail"])
    except Exception as e:
        log(f"{c.name}: chưa gỡ được lệnh chờ của {p['symbol']}: {explain(e)}")


async def close_one(c, pct=100, plan=None, only=None, ack=None):
    """Dong pct% moi position cua 1 acc (hoac dung so luong trong plan = {symbol: qty}),
    tra ve list dict ket qua (co phi + PnL thuc te neu lay duoc).
    Dung so lieu position bot dang nho de gui lenh NGAY; Binance tu choi (position vua doi) -> hoi lai roi gui lai 1 lan."""
    rows = []
    try:
        plist = cached_positions(c)
        from_cache = plist is not None
        if plist is None:
            plist = await c.positions()

        def close_qty(p):
            """-> (so luong, None) hoac (None, dong bao loi)"""
            if plan is not None:
                return fmt(min(D(str(plan[p["symbol"]])), D(str(p["size"])))), None
            if pct >= 100:
                return p["size"], None
            ins = instruments.get(p["symbol"])
            q = floor_step(D(p["size"]) * D(pct) / 100, ins["step"]) if ins else D(0)
            if not ins or q < ins["min"]:
                need = f"~{float(ins['min']) * p['avg']:.0f} USDT" if ins else "?"
                return None, {"acc": c.name, "symbol": p["symbol"], "ok": False,
                              "err": f"{pct}% của position (~{float(p['size']) * p['avg'] * pct / 100:.0f} USDT) nhỏ hơn mức tối thiểu {need} — chọn % lớn hơn"}
            return fmt(q), None

        async def order(p, qty):
            """Dong qty bang lenh market chi-giam; vuot khoi luong toi da 1 lenh thi chia nho. -> ([lenh da khop], loi | None)"""
            pos_dirty[c.name] = time.time()
            ins = instruments.get(p["symbol"])
            total, done = D(str(qty)), []
            parts = split_parts(total, ins["maxmkt"], ins["step"]) if ins else [total]
            for part in parts:
                # loi tam thoi / mat mang: send_order tu hoi lai theo ma lenh va gui lai (khong bao gio dong trung)
                r, o = await send_order(c, p["symbol"], close_side(p), part, p.get("ps", "BOTH"), reduce=True, tag="c")
                if r["retCode"] != 0:
                    return done, r_exc(r)
                done.append(o)
            return done, None
        todo = []
        for p in list(plist):
            if only and p["symbol"] != only:
                continue
            if plan is not None and p["symbol"] not in plan:
                continue
            qty, bad = close_qty(p)
            if bad:
                rows.append(bad)
                continue
            done, err = await order(p, qty)
            if err is not None and not done and from_cache and not isinstance(err, Unsure):
                fresh = await c.positions()            # so lieu nho da cu -> hoi lai Binance, gui lai 1 lan
                p2 = next((x for x in fresh if x["symbol"] == p["symbol"] and x["side"] == p["side"]), None)
                if p2 is None:
                    continue                           # position da dong tu truoc: khong con gi de dong
                p = p2
                qty, bad = close_qty(p)
                if bad:
                    rows.append(bad)
                    continue
                done, err = await order(p, qty)
            if ack is not None:
                ack.append(time.time())
            got = sum((D(str(o.get("executedQty") or 0)) for o in done), D(0))
            ok = got > 0
            if ok:
                qty = fmt(got)
            frac = float(qty) / float(p["size"]) if float(p["size"]) else 1
            row = {"acc": c.name, "symbol": p["symbol"], "side": p["side"], "size": qty,
                   "usd": float(qty) * p["avg"], "lev": p["lev"], "entry": p["avg"], "exit": None, "fee": None,
                   "pnl": p["pnl"] * frac, "pct": p["pct"], "est": True,
                   "ok": ok, "err": "" if ok else (explain(err) if err else "lệnh không khớp")}
            if ok and err is not None:
                log(f"⚠️ {c.name}: chỉ đóng được {qty}/{close_qty(p)[0]} {p['symbol']}: {explain(err)}")
            rows.append(row)
            if ok:
                todo.append((row, p, done, frac))
                if frac >= 0.999999:
                    spawn(algo_sweep(c, dict(p)))
        c.dirty = True

        async def settle(row, p, done, frac):
            """Phi + PnL that cua lenh dong, lay tu cac lan khop (userTrades)."""
            want = float(row["size"])
            for k in range(5):
                await asyncio.sleep(0.25 if k else 0.05)
                tr = [t for xs in await asyncio.gather(*(c.order_trades(p["symbol"], o["orderId"]) for o in done)) for t in xs]
                q = sum(_f(t.get("qty")) for t in tr)
                if q >= want * 0.999:
                    xv = sum(_f(t.get("quoteQty")) for t in tr)
                    close_fee = sum(trade_fee(t) for t in tr)
                    open_fee = (p.get("fee") or 0) * frac
                    if not open_fee and xv:    # chua biet phi mo -> coi nhu cung muc phi voi lenh dong
                        open_fee = close_fee / xv * p["avg"] * q
                    pnl = sum(_f(t.get("realizedPnl")) for t in tr) - close_fee - open_fee
                    ev = p["avg"] * q
                    row.update(pnl=pnl, fee=close_fee + open_fee, exit=xv / q if q else None, est=False,
                               pct=(pnl / ev * 100) if ev else 0)
                    return
        if todo:
            res = await asyncio.gather(*(settle(*t) for t in todo), return_exceptions=True)
            for r in res:
                if isinstance(r, Exception):
                    log(f"{c.name}: chưa lấy được phí / PnL thật của lệnh đóng ({explain(r)}) — dùng số ước tính")
    except Exception as e:
        rows.append({"acc": c.name, "symbol": "", "ok": False, "err": explain(e)[:120]})
    return rows


# ============================================================================
# Lich su dong lenh: dung lai tu cac lan khop (GET /fapi/v1/userTrades)
# Binance khong co bang "closed PnL" nhu Bybit: moi lan khop DONG position co realizedPnl khac 0 (chua tru phi).
# ============================================================================
WEEK_MS = 7 * 86400 * 1000


def now_ms():
    return int(time.time() * 1000) + time_offset


def cur_amt(name, sym):
    """So luong position one-way hien tai cua 1 coin (co dau: Long duong, Short am); None = chua co so lieu moi."""
    st = status.get(name) or {}
    if st.get("error") or not st.get("t") or time.time() - st["t"] > 15:
        return None
    return sum(float(p["size"]) * (1 if p["side"] == "Buy" else -1)
               for p in st.get("positions") or [] if p["symbol"] == sym and p.get("ps", "BOTH") == "BOTH")


def closed_parts(trades, cur=None):
    """{ma lan khop: so luong DONG position cua lan khop do}.
    Hedge mode: theo positionSide. One-way: lan khop co realizedPnl khac 0; them vao do, neu biet position hien tai (cur)
    thi di nguoc tu hien tai ve qua khu de nhan ra ca lan dong dung gia entry (PnL = 0) va lenh dao chieu."""
    out, pos = {}, cur
    for t in sorted(trades, key=lambda t: (int(t.get("time") or 0), int(t.get("id") or 0)), reverse=True):
        q = _f(t.get("qty"))
        ps = t.get("positionSide") or "BOTH"
        if ps != "BOTH":
            if (ps == "LONG") == (t.get("side") == "SELL"):
                out[t.get("id")] = q
            continue
        signed = q if t.get("side") == "BUY" else -q
        closed = q if _f(t.get("realizedPnl")) != 0 else 0.0
        if pos is not None:
            before = pos - signed
            if before * signed < 0 and abs(before) > q * 1e-9:     # lenh nguoc chieu voi position luc do
                closed = min(q, abs(before))
            pos = before
        if closed > 0:
            out[t.get("id")] = closed
    return out


def closes_from_trades(name, sym, trades, cur=None, opens=None):
    """Cac lan khop cua 1 coin (tu 1 thoi diem toi GIO) -> moi LENH dong 1 ban ghi (ten truong giong closed-pnl cua Bybit
    de phan hien thi dung chung). closedPnl da tru phi dong + phan phi mo tuong ung. cur: xem closed_parts.
    opens: list nhan them (thoi gian, so luong) cua cac lan khop MO position."""
    parts = closed_parts(trades, cur)
    ov = of = 0.0
    by = {}
    for t in trades:
        q, c = _f(t.get("qty")), parts.get(t.get("id"), 0.0)
        if q <= 0:
            continue
        if c < q:                                              # phan MO position cua lan khop nay
            ov += _f(t.get("quoteQty")) * (q - c) / q
            of += trade_fee(t) * (q - c) / q
            if opens is not None:
                opens.append((int(t.get("time") or 0), q - c))
        if c > 0:
            by.setdefault(t.get("orderId"), []).append((t, c / q))
    open_rate = (of / ov) if ov else None
    out = []
    for oid, ts in by.items():
        q = sum(_f(t.get("qty")) * f for t, f in ts)
        xv = sum(_f(t.get("quoteQty")) * f for t, f in ts)
        gross = sum(_f(t.get("realizedPnl")) for t, _ in ts)
        close_fee = sum(trade_fee(t) * f for t, f in ts)
        sell = ts[0][0].get("side") == "SELL"                  # lenh dong SELL = position Long
        ev = xv - gross if sell else xv + gross
        rate = open_rate if open_rate is not None else (close_fee / xv if xv else 0.0)
        open_fee = ev * rate
        out.append({"symbol": sym, "orderId": f"{sym}:{oid}", "rawId": oid, "side": "Sell" if sell else "Buy",
                    "closedSize": q, "cumEntryValue": ev, "cumExitValue": xv, "closedPnl": gross - close_fee - open_fee,
                    "openFee": open_fee, "closeFee": close_fee,
                    "updatedTime": max(int(t.get("time") or 0) for t, _ in ts),
                    "leverage": lev_cache.get((name, sym)) or 1})
    return sorted(out, key=lambda x: x["updatedTime"])


async def trades_between(c, sym, start_ms, end_ms=None):
    """Moi lan khop cua 1 coin trong khoang thoi gian (Binance cho hoi toi da 7 ngay / lan, 1000 dong / lan)."""
    open_end = end_ms is None                  # toi "gio": khong gui endTime (dong ho may lech vai ms cung khong mat lan khop moi nhat)
    end_ms = end_ms or now_ms()
    out, seen, t = [], set(), start_ms
    while t < end_ms:
        e = min(t + WEEK_MS - 1000, end_ms)
        last = open_end and e >= end_ms
        for _ in range(10):
            rows = await c.user_trades(sym, startTime=t, limit=1000, **({} if last else {"endTime": e}))
            for r in rows:
                if r.get("id") not in seen:
                    seen.add(r.get("id"))
                    out.append(r)
            if len(rows) < 1000:
                break
            t = max(int(r.get("time") or 0) for r in rows)
        t = e + 1
    return out


async def income_symbols(c, start_ms, end_ms):
    """Cac coin co PnL da chot trong khoang thoi gian (GET /fapi/v1/income, REALIZED_PNL)."""
    syms, t = set(), start_ms
    for _ in range(8):
        rows = await c.income(incomeType="REALIZED_PNL", startTime=t, limit=1000)
        syms |= {r.get("symbol") for r in rows if r.get("symbol")}
        if len(rows) < 1000:
            break
        t = max(int(r.get("time") or 0) for r in rows) + 1
    return syms


_per_cache = {}            # (ten acc, start_ms) -> (luc lay, records)


async def fetch_closed(c, start_ms):
    """Moi lan dong lenh cua 1 acc tu start_ms toi gio."""
    key = (c.name, start_ms // 60000)
    hit = _per_cache.get(key)
    if hit and time.time() - hit[0] < 20:
        return hit[1]
    syms = await income_symbols(c, start_ms, None)
    out = []
    for sym in sorted(syms):
        trades = await trades_between(c, sym, start_ms)
        out += [x for x in closes_from_trades(c.name, sym, trades, cur_amt(c.name, sym)) if x["updatedTime"] >= start_ms]
    out.sort(key=lambda x: x["updatedTime"])
    if len(_per_cache) > 200:
        _per_cache.clear()
    _per_cache[key] = (time.time(), out)
    return out


def reason_of(order, algo=None):
    """Ly do 1 lenh dong: TP / SL / Trailing / thanh ly / bot dong / dong tay tren Binance."""
    o = order or {}
    cid = str(o.get("clientOrderId") or "")
    typ = str(algo or "")
    if not typ:
        for tag, t in ((f"{ID_PREFIX}-tp-", "TAKE_PROFIT_MARKET"), (f"{ID_PREFIX}-sl-", "STOP_MARKET"),
                       (f"{ID_PREFIX}-tr-", "TRAILING_STOP_MARKET")):
            if cid.startswith(tag):
                typ = t
    if not typ and str(o.get("origType") or "") not in ("", "MARKET", "LIMIT"):
        typ = str(o.get("origType"))
    if typ.startswith("TAKE_PROFIT"):
        return "🏁 TP"
    if typ.startswith("STOP"):
        return "💀 SL"
    if typ.startswith("TRAILING"):
        return "🧵 Trailing Stop"
    if cid.startswith("autoclose-"):
        return "☠️ Thanh lý"
    if cid.startswith("adl_autoclose"):
        return "⚠️ ADL"
    if cid.startswith(("settlement_autoclose", "delivery_autoclose")):
        return "🏛 Sàn đóng"
    if cid.startswith(f"{ID_PREFIX}-"):
        return "🤖 Tool"
    return "✋ Đóng tay"


_reason_cache = {}


async def order_reasons(c, ids, start_ms):
    """{ma lenh dong: ly do}. ids co dang 'SYMBOL:orderId' (xem closes_from_trades). Lich su lenh: toi da 7 ngay."""
    out = {i: _reason_cache[(c.name, i)] for i in ids if (c.name, i) in _reason_cache}
    for i in ids:
        if i and i not in out and (c.name, i) in own_orders:
            out[i] = "🤖 Tool"
    want = {i for i in ids if i and i not in out}
    if not want:
        return out
    now = now_ms()
    t0 = max(start_ms, now - WEEK_MS + 60000)
    for sym in sorted({i.split(":", 1)[0] for i in want}):
        try:
            orders, algos = await asyncio.gather(c.all_orders(sym, startTime=t0, endTime=now, limit=1000),
                                                 c.all_algo_orders(sym, startTime=t0, endTime=now, limit=1000),
                                                 return_exceptions=True)
            if isinstance(orders, Exception):
                raise orders
            by_algo = {} if isinstance(algos, Exception) else {
                str(a.get("actualOrderId")): algo_type(a) for a in algos if a.get("actualOrderId")}
            for o in orders:
                i = f"{sym}:{o.get('orderId')}"
                if i in want:
                    out[i] = reason_of(o, by_algo.get(str(o.get("orderId"))))
        except Exception as e:
            log(f"{c.name}: chưa lấy được lịch sử lệnh {sym} ({explain(e)})")
    for i, v in out.items():
        _reason_cache[(c.name, i)] = v
    if len(_reason_cache) > 3000:
        _reason_cache.clear()
    if len(own_orders) > 3000:
        own_orders.clear()
    return out


async def sym_events(sym):
    """Lenh mo + lenh dong cua 1 coin tren moi acc, 7 ngay gan nhat.
    -> (su kien xep theo thoi gian, luc position gan nhat bat dau = tong size cac acc tu 0 len; ms gio Binance)"""
    async def one(c):
        trades = await trades_between(c, sym, now_ms() - WEEK_MS + 60000)
        opens = []
        recs = closes_from_trades(c.name, sym, trades, cur_amt(c.name, sym), opens)
        ev = [(t, q, None, c.name) for t, q in opens]
        for x in recs:
            ev.append((x["updatedTime"], -x["closedSize"], (x["closedPnl"], x["openFee"] + x["closeFee"]), c.name))
        return ev
    res = await asyncio.gather(*(one(c) for c in clients))      # ca acc da dong het coin nay
    ev = sorted((e for sub in res for e in sub), key=lambda e: e[0])
    if not ev:
        return [], None
    big = max(abs(e[1]) for e in ev)
    tot, start = 0.0, ev[0][0]
    for t, dq, _, _ in ev:
        before, tot = tot, max(0.0, tot + dq)
        if before <= big * 1e-6 and tot > big * 1e-6:
            start = t                          # tong size cac acc tu 0 len -> bat dau position
    return ev, start


_watch_seen = set()        # (ten acc, ma lenh dong) da bao roi
_watch_boot = time.time()  # lenh dong truoc luc bot khoi dong: ban bot truoc da bao (hoac luc bot tat) -> khong bao lai


async def close_watch_loop():
    """Position giam / bien mat -> hoi Binance ly do (TP / SL / Trailing / thanh ly / dong tay) va PnL da gom phi, bao qua bot.
    Lenh do chinh bot dong da duoc bao roi -> bo qua."""
    pending, seen = [], _watch_seen
    while True:
        await asyncio.sleep(1)
        try:
            if close_events:
                pending += close_events
                close_events.clear()
            if not pending or time.time() - min(e["t"] for e in pending) < 3:
                continue                       # cho 3s de gom cac acc cung dong (TP/SL kich cung luc)
            batch, pending = pending, []
            if not (cfg["bot_token"] and cfg["bot_owner_id"]):
                continue
            accs = {}
            for e in batch:
                accs.setdefault(e["c"].name, (e["c"], set()))[1].add(e["sym"])
            start = int((max(min(e["t"] for e in batch) - 180, _watch_boot)) * 1000) + time_offset

            async def one(c, syms):
                recs = []
                for sym in sorted(syms):
                    recs += [x for x in closes_from_trades(c.name, sym, await trades_between(c, sym, start), cur_amt(c.name, sym))
                             if (c.name, x["orderId"]) not in seen]
                todo = [x["orderId"] for x in recs if (c.name, x["orderId"]) not in own_orders]
                why = await order_reasons(c, todo, start - 60000) if todo else {}
                return c, recs, why
            got = []
            for k in range(10):                # Binance can 1-2 giay (Demo co khi >10s) moi ghi nhan xong lenh + ly do
                got = await asyncio.gather(*(one(c, syms) for c, syms in accs.values()))
                have = all(recs for _, recs, _ in got)
                known = all((c.name, x["orderId"]) in own_orders or x["orderId"] in why
                            for c, recs, why in got for x in recs)
                if (have and known) or (k >= 3 and known) or k == 9:
                    break                      # cho toi 20s de nhan ra lenh do chinh tool dong -> khong bao trung
                await asyncio.sleep(2)
            rows, reasons = [], set()
            for c, recs, why in got:
                agg = {}
                for x in recs:
                    seen.add((c.name, x["orderId"]))
                    w = "🤖 Tool" if (c.name, x["orderId"]) in own_orders else why.get(x["orderId"], "?")
                    if w == "🤖 Tool":
                        continue               # bot tu dong -> da co tin bao rieng
                    a = agg.setdefault(x["symbol"], {"q": 0.0, "ev": 0.0, "xv": 0.0, "pnl": 0.0, "fee": 0.0,
                                                     "side": "Buy" if x["side"] == "Sell" else "Sell",
                                                     "lev": x.get("leverage") or "?", "why": set()})
                    a["q"] += x["closedSize"]; a["ev"] += x["cumEntryValue"]; a["xv"] += x["cumExitValue"]
                    a["pnl"] += x["closedPnl"]; a["fee"] += x["openFee"] + x["closeFee"]
                    a["why"].add(w)
                for sym, a in agg.items():
                    reasons |= a["why"]
                    rows.append({"acc": c.name, "symbol": sym, "side": a["side"], "size": f"{a['q']:g}", "usd": a["ev"],
                                 "lev": f"{float(a['lev']):g}" if a["lev"] != "?" else "?",
                                 "entry": a["ev"] / a["q"] if a["q"] else 0,
                                 "exit": a["xv"] / a["q"] if a["q"] else None, "fee": a["fee"], "pnl": a["pnl"],
                                 "pct": a["pnl"] / a["ev"] * 100 if a["ev"] else 0, "est": False, "ok": True, "err": ""})
            if len(seen) > 5000:
                seen.clear()
            if not rows:
                continue
            add_realized(rows)
            r0 = rows[0]
            why = " / ".join(sorted(reasons)) or "?"
            if "?" in reasons or why == "?":
                why = why.replace("?", "❔ Chưa rõ lý do")
            title = f"{why} — {side_vn(r0['side'])} {coin_of(r0['symbol'])} đã đóng ({len(rows)} acc)"
            log(f"{title}: PnL {sum(x['pnl'] for x in rows):+.2f} USDT")
            await _send_rich(cfg["bot_owner_id"], *close_report(rows, title=title))
        except Exception as e:
            log(f"close watch: {type(e).__name__}: {str(e)[:100]}")


orphan_known = {}          # ten acc -> {(symbol, chieu)} cua vong truoc (orphan_loop; /rename doi ten trong nay luon)


async def orphan_loop():
    """Position da dong het ma TP / SL / Trailing do BOT dat van con treo -> go (de khong dinh vao position mo sau nay).
    Chi go lenh mang ma cua bot (bbb-...), khong dong vao lenh ban tu dat tren Binance."""
    known = orphan_known
    first = True
    while True:
        await asyncio.sleep(5)
        if busy["n"]:
            continue
        for c in list(clients):
            st = status.get(c.name) or {}
            if st.get("error") or not st.get("t") or time.time() - st["t"] > 10:
                continue
            now = {(p["symbol"], p["side"]) for p in st.get("positions") or []}
            gone = {s for s, _ in known.get(c.name, set()) - now}
            try:
                if first:                      # luc khoi dong: quet 1 lan moi coin
                    rows = await c.open_algo_orders()
                elif gone:
                    rows = [o for xs in await asyncio.gather(*(c.open_algo_orders(s) for s in gone)) for o in xs]
                else:
                    rows = []
                have = {(s, "SELL" if sd == "Buy" else "BUY") for s, sd in now}
                dead = [o for o in rows if str(o.get("clientAlgoId") or "").startswith(f"{ID_PREFIX}-")
                        and algo_kind(o) and (o.get("symbol"), o.get("side")) not in have]
                if dead:
                    await algo_cancel(c, dead)
                    log(f"🧹 {c.name}: đã gỡ {len(dead)} lệnh TP / SL / Trailing còn treo của position đã đóng "
                        f"({', '.join(sorted({coin_of(o['symbol']) for o in dead}))})")
                known[c.name] = now
            except Exception as e:
                log(f"{c.name}: chưa dọn được lệnh chờ ({explain(e)})")
        if clients and all((status.get(c.name) or {}).get("t") for c in clients):
            first = False


async def fetch_candles(symbol):
    rows = await asyncio.wait_for(transport.public("/fapi/v1/klines", symbol=symbol, interval="1m", limit=CHART_BARS), 8)
    return [(int(x[0]) / 1000, float(x[1]), float(x[2]), float(x[3]), float(x[4])) for x in rows]


# ============================================================================
# Telegram Bot API (goi thang HTTP, giong BabyBB)
# ============================================================================
def new_tg_http():
    return httpx.AsyncClient(timeout=httpx.Timeout(8, connect=5),
                             limits=httpx.Limits(max_keepalive_connections=20, keepalive_expiry=90))


def _tg_err(e):
    """Loi mang -> cau mo ta co tu khoa ma cac cho goi dang dua vao de thu lai (Timeout / Connect / Disconnected)."""
    name = type(e).__name__
    if isinstance(e, httpx.TimeoutException):
        return f"Timeout ({name})"
    if isinstance(e, (httpx.ConnectError, httpx.RemoteProtocolError, httpx.ReadError, httpx.WriteError, httpx.CloseError)):
        return f"Disconnected ({name})"
    return hide_secrets(f"{name}: {str(e)[:160]}").rstrip(": ")


def _tg_json(r):
    try:
        j = r.json()
        return j if isinstance(j, dict) else {"ok": False, "description": f"Server error (HTTP {r.status_code})"}
    except ValueError:
        return {"ok": False, "description": f"Bad Gateway (HTTP {r.status_code})"}


async def bot_api(method, _timeout=8, _quiet=False, **params):
    """Goi Bot API. Timeout ngan de 1 ket noi bi treo khong lam ca bot bi lag."""
    if not cfg["bot_token"]:
        return {}
    try:
        j = _tg_json(await tg_http.post(f"{TG_API}/bot{cfg['bot_token']}/{method}", json=params,
                                        timeout=httpx.Timeout(_timeout, connect=5)))
    except Exception as e:
        j = {"ok": False, "description": _tg_err(e)}
    if not j.get("ok") and "Too Many Requests" in str(j.get("description")):
        ra = float((j.get("parameters") or {}).get("retry_after") or 5)
        botst["flood"] = (time.time(), ra, method)
    if not j.get("ok") and not _quiet:
        log(f"⚠️ Bot Telegram {method} lỗi: {j.get('description')}")
    return j


async def bot_form(method, fields, files, _timeout=25):
    """Goi Bot API kem file (multipart)."""
    if not cfg["bot_token"]:
        return {}
    data = {k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for k, v in fields.items()}
    try:
        return _tg_json(await tg_http.post(f"{TG_API}/bot{cfg['bot_token']}/{method}", data=data,
                                           files={n: (n + ".png", b, "image/png") for n, b in files.items()},
                                           timeout=httpx.Timeout(_timeout, connect=5)))
    except Exception as e:
        return {"ok": False, "description": _tg_err(e)}


def tg_reconnect():
    """Mo lai ket noi toi Telegram (bo cac ket noi cu co the da treo sau loi mang / Bad Gateway)."""
    global tg_http
    old = tg_http
    tg_http = new_tg_http()

    async def _close():
        await asyncio.sleep(60)                # cho cac lenh dang chay tren ket noi cu xong
        try:
            await old.aclose()
        except Exception:
            pass
    if old:
        asyncio.create_task(_close())


def debug_text():
    now = time.time()
    L = [f"🔧 Debug — BBB v{VERSION} · Binance {cfg['env']} · {len(clients)} acc",
         f"Tin /status đang tự cập nhật: {'có (#' + str(live['mid']) + ')' if live.get('mid') else 'KHÔNG'}",
         "Lần sửa thành công gần nhất: " + (f"{now - live['t']:.0f}s trước" if live.get('t') else "chưa có"),
         f"Đang chờ do Telegram giới hạn: {max(0, live.get('wait', 0) - now):.0f}s"
         + (f" (tới {datetime.fromtimestamp(live['wait']).strftime('%H:%M')})" if live.get('wait', 0) > now else ""),
         f"Nhịp sửa tin: {(live.get('every', refresh_s()) if now < live.get('every_until', 0) else refresh_s()):.0f}s/lần (cài đặt {refresh_s()}s)",
         f"Ảnh tạm ẩn: {max(0, live.get('photo_off_until', 0) - now):.0f}s (lỗi ảnh liên tiếp: {live.get('photo_fail', 0)})",
         f"Đang vào/đóng lệnh (busy): {busy['n']}",
         "Số liệu Binance: " + (", ".join(
             f"{c.name} {now - (status.get(c.name) or {}).get('t', 0):.0f}s"
             + (" ⚠️ " + str(status[c.name]["error"])[:60] if (status.get(c.name) or {}).get("error") else "")
             for c in clients) or "chưa có acc"),
         f"Giá: {len(prices['map'])} hợp đồng, cập nhật {now - prices['t']:.0f}s trước · {len(instruments)} hợp đồng USDT perp · "
         f"bậc đòn bẩy {len(risk_tiers)} coin · lệch giờ {time_offset}ms"]
    w = getattr(transport, "used_weight", None)
    if w:
        L.append(f"Hạn mức gọi API Binance đã dùng trong phút này: {w} / 2400")
    if lane_stat.get("ms"):
        m = lane_stat["ms"]
        host = str(lane_stat.get("host") or "").split("//")[-1]
        L.append(f"⚡ Mạng tới Binance — {host} ({now - lane_stat['t']:.0f}s trước, {len(m)} kết nối, {lane_stat.get('cold', 0)} phải mở lại, "
                 f"giữ kết nối {LANE_EVERY:g}s/lần): nhanh nhất {m[0]:.0f}ms · giữa {m[len(m) // 2]:.0f}ms · chậm nhất {m[-1]:.0f}ms"
                 + (f" · {lane_stat['fail']} lần lỗi" if lane_stat.get("fail") else ""))
        L.append("⚡ Số kết nối phải mở lại ở 10 vòng gần nhất: " + " ".join(str(x) for x in lane_stat.get("hist") or []))
    if ws_trade:
        allrt = sorted(x for w in ws_trade.values() for x in w.rt)
        line = (f"⚡ WebSocket lệnh ({'BẬT' if ws_on() else 'TẮT'}): {sum(1 for w in ws_trade.values() if w.ready())}/{len(clients)} acc đã kết nối")
        if allrt:
            slow = sum(1 for x in allrt if x > allrt[0] * 1.5 + 15)
            line += (f" · {len(allrt)} lần đo: nhanh nhất {allrt[0]:.0f}ms · giữa {allrt[len(allrt) // 2]:.0f}ms · "
                     f"chậm nhất {allrt[-1]:.0f}ms · {slow} lần chậm bất thường")
        L.append(line)
        w0 = sorted(w.warm0 for w in ws_trade.values() if w.warm0 is not None)
        wn = sorted(x for w in ws_trade.values() for x in w.warm)
        if w0:
            L.append(f"⚡ Làm nóng đường lệnh: lần đầu sau khi kết nối {w0[0]:.0f}–{w0[-1]:.0f}ms"
                     + (f" · {len(wn)} lần sau: nhanh nhất {wn[0]:.0f}ms · giữa {wn[len(wn) // 2]:.0f}ms · chậm nhất {wn[-1]:.0f}ms" if wn else ""))
        c0 = sorted(w.warmc0 for w in ws_trade.values() if w.warmc0 is not None)
        cn = sorted(x for w in ws_trade.values() for x in w.warmc)
        if c0:
            L.append(f"⚡ Làm nóng lệnh vào (lệnh thử bị từ chối): lần đầu {c0[0]:.0f}–{c0[-1]:.0f}ms"
                     + (f" · {len(cn)} lần sau: nhanh nhất {cn[0]:.0f}ms · giữa {cn[len(cn) // 2]:.0f}ms · chậm nhất {cn[-1]:.0f}ms" if cn else ""))
        L.append("⚡ WebSocket phải kết nối lại từ khi chạy: " + ", ".join(f"{n} {max(0, w.reconn)}" for n, w in ws_trade.items()))
    elif ws_on() and not ws_url():
        L.append("⚡ WebSocket lệnh: BẬT nhưng môi trường này (Demo Trading) Binance không hỗ trợ — lệnh đi đường thường")
    if order_stat.get("rt"):
        rt = sorted(order_stat["rt"])
        L.append(f"⚡ Lệnh vào gần nhất ({coin_of(order_stat.get('sym') or '?')}, {datetime.fromtimestamp(order_stat.get('t') or now).strftime('%H:%M:%S')}): "
                 f"{len(rt)} lần gửi, Binance trả lời sau {rt[0]:.0f}–{rt[-1]:.0f}ms ({' '.join(f'{x:.0f}' for x in rt)}) · "
                 f"{order_stat.get('ws', 0)} lệnh qua WebSocket · phải gửi lại {order_stat.get('resend', 0)} lần")
    plans = cfg.get("plans") or {}
    if plans:
        L.append("Order Template / Trailing bot đang theo dõi: " + ", ".join(f"{k} ({v.get('type')})" for k, v in plans.items()))
    log_ = list(live.get("log") or [])[-8:]
    if log_:
        L.append("8 lần sửa tin gần nhất:")
        for t, how, ok, desc in log_:
            L.append(f"  {datetime.fromtimestamp(t).strftime('%H:%M:%S')} {how}: {'OK' if ok else 'LỖI ' + desc}")
    L.append("15 dòng log gần nhất:")
    L += ["  " + x[:150] for x in list(logs)[:15][::-1]]
    return "\n".join(L)


# ============================================================================
# API key cua sub account: them / thay / xoa ngay trong Telegram, luu ma hoa (data/keys.enc)
# ============================================================================
KEY_TTL = 300              # giay cho gui API Key / Secret Key


def permissions_text(name, info, avail, hedge):
    lines = [f"Acc {name}"]
    if info is not None:
        for field, label in (("enableReading", "Đọc"), ("enableFutures", "Futures"),
                             ("enableSpotAndMarginTrading", "Giao dịch Spot & Margin"),
                             ("enableInternalTransfer", "Chuyển nội bộ"),
                             ("permitsUniversalTransfer", "Universal Transfer"), ("enableWithdrawals", "RÚT TIỀN")):
            if field in info:
                lines.append(f"{'✅' if info[field] else '▫️'} {label}")
        lines.append("🔒 Có giới hạn IP" if info.get("ipRestrict")
                     else "⚠️ KHÔNG giới hạn IP — nên khoá key theo IP của máy chạy bot")
        if info.get("enableInternalTransfer") or info.get("permitsUniversalTransfer"):
            lines.append("⚠️ Key đang có quyền chuyển tiền — bot không cần, nên tắt")
    elif cfg["env"] != "mainnet":
        lines.append("ℹ️ Binance Demo Trading: không có trang quyền của key để kiểm tra")
    if avail is not None:
        lines.append(f"Số dư Futures khả dụng: {avail:.2f} USDT")
    if hedge is not None:
        lines.append("Position mode: " + ("Hedge" if hedge else "One-way"))
    return "\n".join(lines)


async def inspect_key(acc):
    """Goi Binance bang key nay: quyen cua key, so du Futures, position mode."""
    info = await acc.api_restrictions()
    data = await acc.account()
    hedge = await acc.hedge_mode(refresh=True)
    return info, _f(data.get("availableBalance")), hedge


def key_hint(e):
    """Giai thich loi Binance tra ve khi thu key."""
    msg = explain(e)
    if getattr(e, "code", None) in (-2015, -2014, -2008):
        other = "mainnet" if cfg["env"] != "mainnet" else "Demo Trading"
        msg += (f"\n💡 Kiểm tra: (1) key đã bật Enable Futures; (2) IP {os.environ.get('BOT_PUBLIC_IP') or 'của máy chạy bot'} "
                f"đã nằm trong IP whitelist của key; (3) key đúng môi trường — bot đang chạy Binance {cfg['env']}, "
                f"key tạo ở {other} sẽ không dùng được.")
    return msg


def key_drop():
    return live.pop("key", None)


async def key_begin(chat, args, replace):
    if store is None:
        return "Bot đang ở chế độ cài đặt (chưa có OWNER_CHAT_ID) nên chưa nhận API key."
    key_drop()
    if replace and not args:
        return "Cách dùng: /setkey tên. Xem tên các acc bằng /keys."
    name = args[0] if args else store.next_name()
    if not NAME_RE.match(name):
        return "Tên chỉ gồm chữ, số, '_' hoặc '-', tối đa 32 ký tự. Ví dụ: /addkey Acc1"
    exists = store.exists(name)
    if replace and not exists:
        return f"⚠️ Không có acc tên '{name}'. Dùng /addkey {name} để thêm mới."
    if not replace and exists:
        return f"⚠️ Acc '{name}' đã có. Dùng /setkey {name} để thay key."
    fill_drop(chat)
    drop_inputs(chat)                          # o nhap khac dang cho: huy, tranh nham
    live["key"] = {"t": time.time(), "name": name, "replace": replace, "step": "key", "api_key": "", "undeleted": False}
    log(f"🔑 {'/setkey' if replace else '/addkey'} {name}: chờ API Key (từ Telegram)")
    return (f"{'Thay' if replace else 'Thêm'} key cho {name} (Binance {cfg['env']}).\n"
            "Gửi API Key của sub account (hoặc cả 2 dạng apikey=secret trong 1 tin). Bot sẽ xoá tin nhắn của bạn ngay sau khi đọc. /cancel để huỷ.")


async def key_answer(chat, k, m):
    """Tin chu trong luc dang them key = API Key roi Secret Key. KHONG bao gio ghi noi dung ra log."""
    text = (m.get("text") or "").strip()
    r = await bot_api("deleteMessage", _quiet=True, chat_id=chat, message_id=m.get("message_id"))
    k["undeleted"] = k["undeleted"] or not r.get("ok")
    if not text or " " in text or len(text) < 16:
        k["t"] = time.time()
        return f"Đó không giống {'API Key' if k['step'] == 'key' else 'Secret Key'}. Gửi lại, hoặc /cancel để huỷ."
    if k["step"] == "key" and text.count("=") == 1 and all(len(x) >= 16 for x in text.split("=")):
        api_key, text = text.split("=")         # kieu "apikey=apisecret" cua BabyBB: nhan ca 2 trong 1 tin
    elif k["step"] == "key":
        _secrets.append(text)
        k.update(api_key=text, step="secret", t=time.time())
        return "Đã nhận API Key. Giờ gửi Secret Key."
    else:
        api_key = k["api_key"]
    name, replace = k["name"], k["replace"]
    # Binance tu choi key -> GIU thao tac them key, cho gui lai tu API Key (tin gui lai van duoc xoa, khong ghi log)
    k.update(step="key", api_key="", t=time.time())
    note = "\n⚠️ Bot không xoá được tin nhắn chứa key, bạn hãy tự xoá." if k["undeleted"] else ""
    _secrets.extend([api_key, text])
    probe = Sub(name, api_key, text, transport)
    try:
        info, avail, hedge = await inspect_key(probe)
    except Exception as e:
        log(f"🔑 {name}: Binance không nhận key ({explain(e)}) — chưa lưu, chờ gửi lại")
        return (f"❌ Binance không nhận key này: {key_hint(e)}\nKey CHƯA được lưu.{note}\n\n"
                "Gửi lại API Key (hoặc cả 2 dạng apikey=secret trong 1 tin), hoặc /cancel để huỷ.")
    key_drop()
    if info is not None and info.get("enableWithdrawals"):
        log(f"🔑 {name}: key có quyền rút tiền — từ chối lưu")
        return ("⛔ Key này đang bật quyền RÚT TIỀN nên bot từ chối lưu. "
                f"Tắt 'Enable Withdrawals' trên Binance rồi thêm lại.{note}")
    try:
        store.put(name, api_key, text)
    except KeyStoreError as e:
        return f"⚠️ {e}{note}"
    rebuild_clients()
    log(f"🔑 Đã {'thay' if replace else 'lưu'} key của {name} (đã mã hoá) — {len(clients)} acc")
    for c in clients:
        if c.name == name:
            spawn(refresh_one(c))
    if not risk_tiers:
        spawn(load_tiers())
    return f"✅ Đã {'thay' if replace else 'lưu'} key (đã mã hoá).{note}\n\n" + permissions_text(name, info, avail, hedge)


def keys_text():
    creds = store.all() if store else []
    if not creds:
        return "Chưa có acc nào. Dùng /addkey để thêm API key của từng sub account."
    lines = [f"Sub account ({len(creds)}) — Binance {cfg['env']}"]
    for cr in creds:
        day = time.strftime("%Y-%m-%d", time.localtime(cr.updated_at))
        lines.append(f"{cr.name} · {cr.masked_key} · cập nhật {day}")
    return "\n".join(lines)


async def checkkey_text(args):
    names = args[:1] or [c.name for c in clients]
    if not names:
        return "Chưa có acc nào. Dùng /addkey để thêm."

    async def one(name):
        c = next((x for x in clients if x.name == name), None)
        if c is None:
            return f"⚠️ Không có acc tên '{name}'. Xem danh sách bằng /keys."
        try:
            return permissions_text(name, *(await inspect_key(c)))
        except Exception as e:
            return f"❌ {name}: {key_hint(e)}"
    return "\n\n".join(await asyncio.gather(*(one(n) for n in names)))


async def key_callback(cq, data, answer):
    """Nut Xoa / Giu lai cua /delkey."""
    msg = cq.get("message") or {}
    chat, mid = (msg.get("chat") or {}).get("id") or cfg["bot_owner_id"], msg.get("message_id")
    await answer()
    if data == "del-cancel":
        text = "Đã giữ lại."
    else:
        name = data.split(":", 1)[1]
        try:
            store.delete(name)
            rebuild_clients()
            for key in [x for x, pl in (cfg.get("plans") or {}).items() if pl.get("acc") == name]:
                cfg["plans"].pop(key)
            save_cfg()
            live_refresh_now()
            log(f"🗑 Đã xoá acc {name} khỏi bot (từ Telegram) — còn {len(clients)} acc")
            text = f"🗑 Đã xoá acc {name} khỏi bot. Nhớ xoá API key này trên Binance nếu không dùng nữa."
        except Exception as e:
            text = f"⚠️ {e}"
    await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid, text=text)


# ============================================================================
# Nhan lenh tu Telegram: CHI chu bot (OWNER_CHAT_ID), chi trong chat rieng
# ============================================================================
_ignored = {}


def is_owner(m):
    owner = str(cfg["bot_owner_id"] or "").strip()
    chat = m.get("chat") or {}
    return bool(owner) and chat.get("type") == "private" and str(chat.get("id")) == owner \
        and str((m.get("from") or {}).get("id")) == owner


async def handle_update(u):
    if u.get("callback_query"):
        await handle_callback(u["callback_query"])
        return
    m = u.get("message") or {}
    chat = str((m.get("chat") or {}).get("id", ""))
    if not chat:
        return
    text = (m.get("text") or "").strip()
    if not str(cfg["bot_owner_id"] or "").strip():         # che do cai dat: chi bao chat ID
        if (m.get("chat") or {}).get("type") == "private":
            log(f"⚙️ Chế độ cài đặt: báo chat ID cho chat {chat}")
            send(chat, f"Chat ID của bạn: {chat}\nĐiền số này vào OWNER_CHAT_ID trong file .env rồi khởi động lại bot.")
        return
    if not is_owner(m):                                    # nguoi la / nhom: im lang, chi ghi log (1 lan / 10 phut moi chat)
        if time.time() - _ignored.get(chat, 0) > 600:
            if len(_ignored) > 500:
                _ignored.clear()
            _ignored[chat] = time.time()
            log(f"🚫 Bỏ qua tin từ chat {chat} — không phải chủ bot")
        return
    cmd = text.split()[0:1]
    cmd = cmd[0].split("@")[0].lower() if cmd else ""
    args = text.split()[1:]
    key = live.get("key")
    if key and time.time() - key["t"] >= KEY_TTL:
        key = key_drop() and None
        if not cmd.startswith("/"):
            asyncio.create_task(tg_delete(chat, [m.get("message_id")]))     # co the la key gui muon -> xoa cho an toan
            log("📩 Bot nhận: (tin gửi sau khi hết thời gian thêm key — không ghi lại)")
            send(chat, "Hết thời gian chờ, thao tác thêm key đã bị huỷ. Gõ lại /addkey hoặc /setkey.")
            return
    if not key and looks_like_key(text):
        # go / dan API key khi KHONG dang /addkey: xoa ngay, khong ghi noi dung ra log
        asyncio.create_task(tg_delete(chat, [m.get("message_id")]))
        log("📩 Bot nhận: (tin trông giống API key, ngoài /addkey — đã xoá, không ghi lại)")
        send(chat, "🔒 Tin vừa rồi trông giống API key nên bot đã xoá và không ghi lại.\n"
                   "Muốn thêm key: gõ /addkey tên (vd /addkey Acc1) rồi gửi API Key, sau đó Secret Key "
                   "(hoặc gửi 1 tin dạng apikey=secret).")
        return
    secret_msg = bool(key) and not cmd.startswith("/")
    log("📩 Bot nhận: (API key / secret — không ghi lại)" if secret_msg
        else f"📩 Bot nhận: {(text or '(không phải tin chữ)')[:60]}")
    age = time.time() - m.get("date", time.time())
    if age > BOT_MAX_AGE:
        log(f"Bỏ qua lệnh bot cũ ({age:.0f}s)" + ("" if secret_msg else f": {text[:40]}"))
        if secret_msg:
            asyncio.create_task(tg_delete(chat, [m.get("message_id")]))
        return
    if key and not cmd.startswith("/"):
        send(chat, await key_answer(chat, key, m))
        return
    if key:                                                # go lenh khac -> huy viec them key
        key_drop()
        log("🔑 Huỷ thao tác thêm key (gõ lệnh khác)")
        if cmd == "/cancel":
            send(chat, "Đã huỷ thao tác thêm key.")
            return
        await _send(chat, "Đã huỷ thao tác thêm key.")
    fill = live.get("fill")
    if fill and cmd.startswith("/"):
        fill_drop(chat)                    # go lenh khac (ke ca go lai lenh day du) -> huy lenh dang dien do
    elif fill and time.time() - fill["t"] >= FILL_TTL:
        fill_drop(chat)
        send(chat, f"⌛ Lệnh {fill['cmd']} đang điền dở đã quá {FILL_TTL // 60} phút nên bị huỷ. Gõ lại lệnh đầy đủ.")
        return
    elif fill and text:
        await fill_answer(chat, fill, m.get("text"))
        return
    ctr = live.get("ctr")
    if ctr and not cmd.startswith("/") and time.time() - ctr["t"] < CTP_TTL and \
            all(not live.get(k) or ctr["t"] >= live[k]["t"] for k in ("ctp", "cc")):
        _ci = cc_info(ctr["sym"])
        v = trail_parse(m.get("text"), _ci["price"] if _ci else None)
        asyncio.create_task(tg_delete(chat, [m.get("message_id")]))
        if isinstance(v, tuple):
            await trail_apply(chat, ctr["sym"], *v)
        else:                              # v = cau ly do (chua ro y) hoac None (sai dinh dang)
            await trail_ask(chat, ctr["sym"], v or "Sai định dạng. Vd: 3  ·  3 20  ·  3 all 4.10")
        return
    ctp = live.get("ctp")
    if ctp and not cmd.startswith("/") and time.time() - ctp["t"] < CTP_TTL and \
            (not live.get("cc") or ctp["t"] >= live["cc"]["t"]) and \
            (not live.get("ctr") or ctp["t"] >= live["ctr"]["t"]):
        v = ctp_parse(m.get("text"))
        asyncio.create_task(tg_delete(chat, [m.get("message_id")]))
        if v:
            await ctp_apply(chat, ctp["sym"], *v)
        else:
            await ctp_ask(chat, ctp["sym"], "Sai định dạng. Gõ 2 số cách nhau bởi dấu cách: TP SL (vd 10 5).")
        return
    cc = live.get("cc")
    if cc and not cmd.startswith("/") and time.time() - cc["t"] < CC_TTL:
        txt = re.sub(r"(?i)\s*usdt$", "", text)
        amount, why = read_num(txt)        # chi nhan so ro rang: khong nhan 1e3, inf, dau +/-
        if why == "group":                 # 1.000 / 1,000: khong ro 1000 hay 1 -> hoi lai, khong tu chon
            await cc_ask(chat, group_note(txt) + ".")
            return
        if amount is not None:
            if amount <= 0:
                await cc_ask(chat, "Size phải lớn hơn 0. Nhập lại.")
            else:
                await cc_close(chat, amount)
            return
    umid = m.get("message_id")
    if cmd in PAIR_CMDS:                   # /buyb /sellb /closeb: chay o ca BBB va BabyBB
        await pair_command(chat, cmd, args, m)
        return
    if cmd == "/close":
        if not args or [a.lower() for a in args] == ["all"]:
            log("🛑 Close all (từ Telegram)")
            send_rich(chat, *(await close_all(t0=time.time())))
            return
        tk = order_tok(args[0]) if len(args) == 1 else ("bad", "")
        if tk[0] == "coin":                # /close btc -> CHI dong BTC
            sym = close_target(tk[1])
            log(f"🛑 Close {sym} (từ Telegram: /close {tk[1].lower()})")
            txt_, blocks_ = await close_all(only=sym, t0=time.time())
            if not txt_.startswith("🛑 Không có position"):
                send_rich(chat, txt_, blocks_)
                return
            others = sorted(coin_of(x) for x in open_symbols())
            reply = (f"⚠️ Không có position {coin_of(sym)} đang mở — chưa đóng gì."
                     + (f"\nĐang mở: {', '.join(others)}. Gõ /close để đóng tất cả." if others else ""))
        else:                              # so / % / nhieu chu: khong ro y -> KHONG dong gi
            d = re.match(r"^[0-9]+$", args[0])
            reply = ("⚠️ Chưa đóng gì cả — /close chỉ nhận 2 kiểu:\n"
                     "• /close → đóng TOÀN BỘ position\n"
                     "• /close btc → chỉ đóng BTC\n"
                     "Đóng một phần (10 / 30 / 50 / 70% hoặc theo số USDT): /status → Close Order."
                     + (f"\n💡 Coin tên toàn số thì thêm #: /close #{args[0]}"
                        if len(args) == 1 and d and args[0] + "USDT" in instruments else ""))
    elif cmd == "/status":
        asyncio.create_task(start_live(chat, umid))
        return
    elif cmd == "/lev":
        arg = args[0].lower().lstrip("x").replace(",", ".") if args else ""
        ok = arg in ("max", "auto")
        if not ok:
            _lv = read_num(arg)[0]
            ok = _lv is not None and 1 <= _lv <= 125 and _lv == int(_lv)
        if ok and arg == "auto":
            cfg["allin_lev"] = ""; save_cfg()
            log("⚙️ Đòn bẩy: auto (từ Telegram)")
            reply = ("⚙️ Đòn bẩy: AUTO cho tất cả sub account.\n"
                     "Với /buy, /sell bot tự chọn đòn bẩy thấp nhất vừa đủ để mở đúng size bạn gõ "
                     "(vd số dư 100 USDT, size 1000 → khoảng x11, vì bot chừa một ít vốn cho phí). Size lớn hơn mức coin cho phép "
                     "thì bot dùng max của coin và báo size thực tế.\n"
                     "/buyall, /sellall vẫn luôn dùng max của coin.")
        elif ok:
            cfg["allin_lev"] = arg; save_cfg()
            log(f"⚙️ Đòn bẩy: {lev_label()} (từ Telegram)")
            reply = (f"⚙️ Đã đặt đòn bẩy: {lev_label()} cho tất cả sub account.\n"
                     "Áp dụng cho /buy, /sell (/buyall, /sellall luôn dùng max của coin). Coin nào max thấp hơn thì bot tự hạ "
                     "xuống max của coin đó; size cần đòn bẩy cao hơn thì bot tự nâng lên.")
            if arg == "max":
                reply += "\n" + await margin_mode_note()
        else:
            reply = f"Đòn bẩy hiện tại: {lev_label()}\nDùng: /lev auto (tự chọn theo size), /lev 10 (từ 1 đến 125) hoặc /lev max"
    elif cmd in ("/buyall", "/sellall"):
        a = parse_order(text)
        if a["err"] is None and a["missing"]:      # thieu / chua ro: bao ly do + nut de dien, KHONG doan
            log(f"✏️ {cmd}: thiếu {fill_names(a['missing'])} — hỏi lại")
            await fill_ask(chat, a)
            return
        why = order_why(a)
        if a["err"] is not None and cmd == "/buyall":
            reply = (why + "Dùng: /buyall #coin tp sl\n"
                     "Ví dụ: /buyall #evaa 10 2 → Long EVAAUSDT toàn bộ vốn ở đòn bẩy max, TP +10%, SL -2%")
        elif a["err"] is not None:
            reply = (why + "Dùng: /sellall #coin tp sl\n"
                     "Ví dụ: /sellall #evaa 10 2 → Short EVAAUSDT toàn bộ vốn ở đòn bẩy max, "
                     "TP khi giá giảm 10%, SL khi giá tăng 2%")
        else:
            log(f"🛒 {cmd} {a['coin']} {a['tp']:g} {a['sl']:g} (từ Telegram)")
            await execute_order(a["coin"], 0, a["tp"], a["sl"], cmd, allin=("max",),
                                side="Buy" if cmd == "/buyall" else "Sell")
            return
    elif cmd == "/setting":
        asyncio.create_task(setting_send(chat, umid))
        return
    elif cmd == "/debug":
        rm, _ = await _send(chat, debug_text())
        track_new("debug", chat, rm, umid)
        return
    elif cmd == "/per":
        asyncio.create_task(per_send(chat, "d", umid))
        return
    elif cmd == "/resetper":
        asyncio.create_task(per_reset_send(chat, umid))
        return
    elif cmd == "/update":
        log("⬆️ /update (từ Telegram)")
        track_new("update", chat, umid)            # xoa tin /update cu ngay tu dau
        ok, msg, rs = await do_update("lệnh /update")
        if ok and not rs:      # dang la ban moi nhat -> gui change log cua ban hien tai
            rm, _ = await _send_rich(chat, *changelog_msg(f"✅ Đang là bản mới nhất — v{VERSION}", changelog_since()))
            track_add("update", chat, rm)
            return
        reply = ("⬆️ " if ok else "⚠️ ") + msg + ("\nBot sẽ gửi change log sau vài giây." if rs else "")
        log(f"↩️ {reply.splitlines()[0][:160]}")
        rm, _ = await _send(chat, reply)
        track_add("update", chat, rm)
        return
    elif cmd in ("/buy", "/sell"):
        b = parse_order(text)
        if b["err"] is None and b["missing"]:      # thieu / chua ro: bao ly do + nut de dien, KHONG doan
            log(f"✏️ {cmd}: thiếu {fill_names(b['missing'])} — hỏi lại")
            await fill_ask(chat, b)
            return
        why = order_why(b)
        if b["err"] is not None and cmd == "/buy":
            reply = (why + "Dùng: /buy #coin size tp sl\n"
                     "Ví dụ: /buy #eth 1000 10 2 → Long ETHUSDT 1000 USDT, TP +10%, SL -2%")
        elif b["err"] is not None:
            reply = (why + "Dùng: /sell #coin size tp sl\n"
                     "Ví dụ: /sell #eth 1000 10 2 → Short ETHUSDT 1000 USDT, TP khi giá giảm 10%, SL khi giá tăng 2%")
        else:
            log(f"🛒 {cmd} {b['coin']} {b['size']:g} {b['tp']:g} {b['sl']:g} (từ Telegram)")
            await execute_order(b["coin"], b["size"], b["tp"], b["sl"], cmd,
                                side="Buy" if cmd == "/buy" else "Sell")
            return   # ket qua da duoc gui qua notify()
    elif cmd == "/rename":
        await rename_send(chat, args, umid)
        return
    elif cmd == "/keys":
        reply = keys_text()
    elif cmd == "/checkkey":
        reply = await checkkey_text(args)
    elif cmd in ("/addkey", "/setkey"):
        reply = await key_begin(chat, args, replace=cmd == "/setkey")
    elif cmd == "/delkey":
        if not args:
            reply = "Cách dùng: /delkey tên"
        elif store is None or not store.exists(args[0]):
            reply = f"⚠️ Không có acc tên '{args[0]}'. Xem danh sách bằng /keys."
        else:
            await _send(chat, f"Xoá acc {args[0]} khỏi bot? Position đang mở của acc này sẽ không còn được bot quản lý.",
                        {"inline_keyboard": [[{"text": "Xoá", "callback_data": f"del:{args[0]}"},
                                              {"text": "Giữ lại", "callback_data": "del-cancel"}]]})
            return
    elif cmd == "/cancel":
        had = bool(live.get("fill") or live.get("cc") or live.get("ctp") or live.get("ctr"))
        fill_drop(chat)
        drop_inputs(chat)
        reply = "Đã huỷ ô nhập đang chờ." if had else "Không có thao tác nào đang chờ."
    else:
        rm, _ = await _send_rich(chat, HELP_TEXT, help_blocks())
        track_new("help", chat, rm, umid)
        return
    log(f"↩️ {reply.splitlines()[0][:160]}")
    send(chat, reply)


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


# ============================================================================
# /buyb /sellb /closeb — giong BabyBB 1.43.0 (cung giao thuc; 2 bot noi voi nhau qua 127.0.0.1)
# ============================================================================
import contextvars, hashlib, hmac

# ----------------------------------------------------------------------------
# Lenh chay o CA 2 bot (/buyb /sellb /closeb): BabyBB (Bybit) va BBB (Binance) chay tren cung 1 may,
# noi voi nhau qua 127.0.0.1 (khong ra Internet), moi lenh ky HMAC bang PAIR_SECRET chung.
# Bat bang bien moi truong: PAIR_LISTEN=127.0.0.1:cong_cua_bot_nay  PAIR_PEER=127.0.0.1:cong_bot_kia
# PAIR_SECRET=chuoi_bi_mat (>= 16 ky tu, giong nhau o 2 bot) hoac PAIR_SECRET_FILE=duong_dan. Khong dat -> tat.
# ----------------------------------------------------------------------------
PAIR_CMDS = {"/buyb": "/buy", "/sellb": "/sell", "/closeb": "/close"}
PAIR_SELF = "BBB"
PAIR_OTHER = "BabyBB"
PAIR_TIMEOUT = 45          # cho bot kia bao ket qua toi da 45s (lenh van chay tiep ben do neu lau hon)
PAIR_MAX_AGE = 30          # lenh noi 2 bot cu hon 30s -> bo (chong gui lai)
pair_cap = contextvars.ContextVar("pair_cap", default=None)    # bot kia gui lenh -> ghi lai tin ket qua dau tien
pair_seen = {}


def pair_addr(v):
    """'127.0.0.1:47101' -> ('127.0.0.1', 47101). Chi nhan dia chi trong cung may."""
    host, _, port = str(v or "").strip().rpartition(":")
    host = host.strip("[]") or "127.0.0.1"
    if host not in ("127.0.0.1", "localhost", "::1"):
        return None
    try:
        port = int(port)
    except ValueError:
        return None
    return (host, port) if 0 < port < 65536 else None


def pair_secret():
    s = os.environ.get("PAIR_SECRET", "").strip()
    f = os.environ.get("PAIR_SECRET_FILE", "").strip()
    if not s and f:
        try:
            with open(f, encoding="utf-8") as fh:
                s = fh.read().strip()
        except OSError:
            s = ""
    return s.encode() if len(s) >= 16 else b""


def pair_conf():
    return pair_addr(os.environ.get("PAIR_LISTEN")), pair_addr(os.environ.get("PAIR_PEER")), pair_secret()


def pair_sign(secret, *parts):
    return hmac.new(secret, "\n".join(str(p) for p in parts).encode(), hashlib.sha256).hexdigest()


def pair_num(x):
    s = f"{float(x):.8f}".rstrip("0").rstrip(".")
    return s or "0"


def pair_live(env):
    return str(env or "mainnet") == "mainnet"


def pair_local(cmd, args):
    """/buyb ... -> (lenh cho bot nay, lenh gui bot kia, None) | (None, None, ly do). Chi nhan lenh DAY DU, 1 cach hieu:
    thieu / sai -> KHONG chay o bot nao (khong hoi dien tiep nhu /buy, vi phan dien chi o 1 bot)."""
    base = PAIR_CMDS[cmd]
    text = " ".join([base] + list(args))
    if base == "/close":
        if not args or [a.lower() for a in args] == ["all"]:
            return text, "/close", None
        tk = order_tok(args[0]) if len(args) == 1 else ("bad", "")
        if tk[0] == "coin":
            return text, "/close #" + str(tk[1]).upper(), None
        return None, None, ("⚠️ Chưa đóng gì ở cả 2 bot — /closeb chỉ nhận 2 kiểu:\n"
                            "• /closeb → đóng TOÀN BỘ position ở cả 2 bot\n"
                            "• /closeb btc → chỉ đóng BTC ở cả 2 bot")
    b = parse_order(text)
    if b is None or b["err"] is not None or b["missing"]:
        why = order_why(b) if b is not None and b["err"] is not None else \
            (f"Thiếu {fill_names(b['missing'])}.\n" if b is not None else "")
        return None, None, (f"⚠️ Chưa vào lệnh ở bot nào. {why}"
                            f"{cmd} phải gõ đủ cả 4 phần: {cmd} #coin size tp sl. Vd: {cmd} #btc 500 5 1")
    return text, f"{base} #{b['coin']} {pair_num(b['size'])} {pair_num(b['tp'])} {pair_num(b['sl'])}", None


def pair_map(text):
    """Ten coin bot kia gui co the la cach viet cua san kia (Bybit SHIB1000 / Binance 1000SHIB, 1MBABYDOGE / 1000000BABYDOGE...)
    -> san nay khong co ten do thi doi ve ten goc de coin_cands() cua bot nay tu tim dung hop dong."""
    w = text.split()
    if len(w) < 2 or not w[1].startswith("#"):
        return text
    c = w[1][1:].upper()
    pool = set(instruments) | set(open_symbols())
    if any(s in pool for s in coin_cands(c)):
        return text
    m = re.match(r"^(?:1000000|10000|1000|1M)([A-Z][A-Z0-9]*)$", c) or re.match(r"^([A-Z][A-Z0-9]*?)1000$", c)
    if m and any(s in pool for s in coin_cands(m.group(1))):
        w[1] = "#" + m.group(1)
        return " ".join(w)
    return text


def pair_capture(text):
    """Goi tu _send / _send_rich: dang chay lenh bot kia gui -> giu lai tin ket qua dau tien de bao ve bot kia."""
    c = pair_cap.get()
    if c is not None and not c:
        c.append(str(text or ""))


async def pair_call(text):
    """Gui lenh sang bot kia, cho ket qua. Khong bao gio raise.
    -> {ok, name, env, text} | {ok: False, err, sent: True = da gui nhung khong ro ket qua}"""
    _, peer, secret = pair_conf()
    if not peer or not secret:
        return {"ok": False, "err": "bot này chưa được nối với " + PAIR_OTHER}
    ts, nonce = int(time.time()), os.urandom(12).hex()
    env = str(cfg.get("env") or "mainnet")
    req = {"ts": ts, "nonce": nonce, "text": text, "from": PAIR_SELF, "env": env,
           "sig": pair_sign(secret, ts, nonce, text, PAIR_SELF, env)}
    w, sent = None, False
    try:
        r, w = await asyncio.wait_for(asyncio.open_connection(*peer), 3)
        w.write(json.dumps(req).encode() + b"\n")
        await w.drain()
        sent = True
        line = await asyncio.wait_for(r.readline(), PAIR_TIMEOUT + 10)
        if not line:
            return {"ok": False, "err": f"{PAIR_OTHER} ngắt kết nối, không trả lời", "sent": True}
        j = json.loads(line)
        if isinstance(j, dict) and j.get("ok") is False and not j.get("sig"):
            return {"ok": False, "err": str(j.get("err") or "từ chối")}       # bi tu choi truoc khi chay (vd sai PAIR_SECRET)
        if not isinstance(j, dict) or not hmac.compare_digest(
                str(j.get("sig") or ""), pair_sign(secret, nonce, j.get("ok"), j.get("text") or "", j.get("err") or "")):
            return {"ok": False, "err": "câu trả lời không đúng chữ ký", "sent": True}
        return j
    except asyncio.TimeoutError:
        return {"ok": False, "err": "quá thời gian chờ", "sent": sent}
    except (OSError, ValueError) as e:
        return {"ok": False, "err": f"không kết nối được ({type(e).__name__})", "sent": sent}
    finally:
        if w is not None:
            try:
                w.close()
            except Exception:
                pass


async def pair_handle(line):
    """Bot kia gui 1 lenh -> chay nhu chu bot tu go o day (tra loi trong chat cua bot nay), tra ve tin ket qua dau tien."""
    _, _, secret = pair_conf()
    try:
        q = json.loads(line)
        ts, nonce, text = q["ts"], str(q["nonce"]), str(q["text"])
        src, env = str(q.get("from") or PAIR_OTHER)[:20], str(q.get("env") or "mainnet")
    except (ValueError, KeyError, TypeError):
        return {"ok": False, "err": "sai định dạng"}, b"", ""
    if not secret or not hmac.compare_digest(str(q.get("sig") or ""), pair_sign(secret, ts, nonce, text, src, env)):
        log(f"🚫 Nối 2 bot: bỏ lệnh sai chữ ký (PAIR_SECRET 2 bot khác nhau?)")
        return {"ok": False, "err": "sai chữ ký — PAIR_SECRET 2 bot khác nhau"}, b"", ""
    now = time.time()
    for k in [k for k, t in pair_seen.items() if now - t > 2 * PAIR_MAX_AGE]:
        pair_seen.pop(k, None)
    if not isinstance(ts, int) or abs(now - ts) > PAIR_MAX_AGE or nonce in pair_seen:
        return {"ok": False, "err": "lệnh cũ hoặc gửi lại — bỏ qua"}, secret, nonce
    pair_seen[nonce] = now
    w = text.split()
    if not w or w[0] not in ("/buy", "/sell", "/close"):
        return {"ok": False, "err": "chỉ nhận /buy, /sell, /close"}, secret, nonce
    me = str(cfg.get("env") or "mainnet")
    if pair_live(me) != pair_live(env):
        log(f"🚫 Nối 2 bot: bỏ lệnh từ {src} ({env}) vì bot này đang chạy {me}")
        return {"ok": False, "err": f"{PAIR_SELF} đang chạy {me}, bên gửi chạy {env} — không trộn tiền thật với demo"}, secret, nonce
    owner = str(cfg.get("bot_owner_id") or "").strip()
    if not owner or not cfg.get("bot_token"):
        return {"ok": False, "err": f"{PAIR_SELF} chưa có chủ bot / token Telegram"}, secret, nonce
    if order_gate is None:
        return {"ok": False, "err": f"{PAIR_SELF} đang khởi động, chưa nhận lệnh"}, secret, nonce
    text = pair_map(text)
    log(f"🔗 Lệnh từ {src}: {text}")
    await _send(owner, f"🔗 Lệnh từ {src}: {text}")
    oid = int(owner) if re.match(r"^-?[0-9]+$", owner) else owner
    u = {"message": {"message_id": None, "date": int(now), "text": text,
                     "chat": {"id": oid, "type": "private"}, "from": {"id": oid}}}
    cap = []
    tok = pair_cap.set(cap)
    try:
        t = spawn(run_fast_update(u))
    finally:
        pair_cap.reset(tok)
    end, t_done = time.time() + PAIR_TIMEOUT, None
    while not cap and time.time() < end:
        if t.done():
            t_done = t_done or time.time()
            if time.time() - t_done > 3:       # tin ket qua gui o nen: cho them chut
                break
        await asyncio.sleep(0.05)
    return {"ok": True, "name": PAIR_SELF, "env": me, "text": (cap[0] if cap else "")[:3000]}, secret, nonce


async def pair_serve(reader, writer):
    res, secret, nonce = {"ok": False, "err": "lỗi"}, b"", ""
    try:
        line = await asyncio.wait_for(reader.readline(), 5)
        res, secret, nonce = await pair_handle(line)
    except Exception as e:
        res = {"ok": False, "err": f"lỗi {type(e).__name__}"}
        log(f"⚠️ Nối 2 bot: {type(e).__name__}: {str(e)[:120]}")
    try:
        if secret:
            res["sig"] = pair_sign(secret, nonce, res.get("ok"), res.get("text") or "", res.get("err") or "")
        writer.write(json.dumps(res, ensure_ascii=False).encode() + b"\n")
        await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


async def pair_loop():
    listen, peer, secret = pair_conf()
    if not listen:
        return
    if not secret:
        log("⚠️ Có PAIR_LISTEN nhưng thiếu PAIR_SECRET (ít nhất 16 ký tự) — chưa bật lệnh chạy ở cả 2 bot")
        return
    while True:
        try:
            srv = await asyncio.start_server(pair_serve, *listen, limit=65536)
            log(f"🔗 Nối với {PAIR_OTHER}: /buyb /sellb /closeb chạy ở cả 2 bot (nghe {listen[0]}:{listen[1]})")
            async with srv:
                await srv.serve_forever()
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log(f"⚠️ Không mở được cổng nối 2 bot {listen[0]}:{listen[1]}: {type(e).__name__}: {str(e)[:100]} — thử lại sau 30s")
            await asyncio.sleep(30)


def pair_report(res):
    name = res.get("name") or PAIR_OTHER
    if res.get("ok"):
        t = (res.get("text") or "").strip()
        env = "" if pair_live(res.get("env")) else f" ({res.get('env')})"
        if t:
            return f"🔗 Kết quả bên {name}{env}:\n{t}"
        return f"🔗 {name}{env} đã nhận lệnh nhưng chưa báo kết quả sau {PAIR_TIMEOUT}s — xem trong bot {name}."
    if res.get("sent"):
        return f"⚠️ Không rõ {name} đã chạy lệnh chưa ({res.get('err')}) — kiểm tra ngay bằng /status trong bot {name}."
    return f"⚠️ {name} KHÔNG chạy lệnh: {res.get('err')}. Bên {PAIR_SELF} vẫn chạy bình thường."


async def pair_finish(chat, task):
    try:
        res = await task
    except Exception as e:
        res = {"ok": False, "err": f"lỗi {type(e).__name__}", "sent": True}
    log(f"🔗 {PAIR_OTHER}: " + (("OK — " + (res.get("text") or "").split("\n")[0][:100]) if res.get("ok") else str(res.get("err"))))
    await _send(chat, pair_report(res))


async def pair_command(chat, cmd, args, m):
    """/buyb /sellb /closeb: gui lenh sang bot kia TRUOC (vai ms), roi chay o bot nay; ket qua bot kia bao sau."""
    local, remote, err = pair_local(cmd, args)
    if err:
        log(f"↩️ {cmd}: {err.splitlines()[0][:120]}")
        send(chat, err)
        return
    _, peer, secret = pair_conf()
    if not peer or not secret:
        send(chat, f"⚠️ {cmd} chưa dùng được: {PAIR_SELF} chưa được nối với {PAIR_OTHER} (thiếu PAIR_PEER / PAIR_SECRET). "
                   f"Chưa vào lệnh ở bot nào — gõ {PAIR_CMDS[cmd]} để chạy riêng bot này.")
        return
    log(f"🔗 {cmd}: {local} ở {PAIR_SELF} + {remote} ở {PAIR_OTHER}")
    peer_task = asyncio.create_task(pair_call(remote))
    spawn(pair_finish(chat, peer_task))
    await handle_update({"message": dict(m, text=local)})


FAST_CMDS = FAST_CMDS + tuple(k for k in PAIR_CMDS if k not in FAST_CMDS)
_send_plain, _send_rich_plain = _send, _send_rich


async def _send(chat, text, kb=None):
    pair_capture(text)
    return await _send_plain(chat, text, kb)


async def _send_rich(chat, text, blocks, kb=None, rebuild=None):
    pair_capture(text)
    return await _send_rich_plain(chat, text, blocks, kb, rebuild)


# --- /resetper: tinh lai /per tu 1 moc moi (vd sang thang moi). KHONG xoa du lieu cu: chi doi moc, co the khoi phuc ---
PER_RESET_TTL = 600        # nut xac nhan het han sau 10 phut


def per_from():
    """Moc reset /per (unix giay) | 0 = chua reset."""
    try:
        return float(cfg.get("per_from") or 0)
    except (TypeError, ValueError):
        return 0.0


def per_from_txt(t=None):
    return datetime.fromtimestamp(t if t is not None else per_from()).strftime("%H:%M %d/%m/%Y")


def per_reset_backup():
    """Chep balance_log.csv -> balance_log-YYYYmmdd-HHMMSS.csv (giu nguyen lich su balance truoc reset). -> ten file | ''"""
    if not os.path.exists(BAL_LOG):
        return ""
    dst = BAL_LOG[:-4] + datetime.now().strftime("-%Y%m%d-%H%M%S") + ".csv"
    with open(BAL_LOG, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(data)
    return os.path.basename(dst)


def per_reset_snapshot():
    """Ghi ngay 1 diem balance tai moc reset (neu moi acc vua co so lieu) -> bieu do bat dau dung tu moc. -> balance | None"""
    vals = []
    for c in clients:
        st = status.get(c.name) or {}
        if st.get("error") or st.get("equity") is None or time.time() - st.get("t", 0) > 15:
            return None
        vals.append(st["equity"])
    if not vals:
        return None
    pt = (time.time(), sum(vals) / len(vals))
    bal_hist.append(pt)
    try:
        with open(BAL_LOG, "a", encoding="utf-8") as f:
            f.write(f"{pt[0]:.0f},{pt[1]:.4f}\n")
    except Exception as e:
        log(f"Không ghi được balance_log.csv: {e}")
    return pt[1]


def per_reset_do():
    """-> (moc moi, ten file sao luu, balance TB luc reset | None)"""
    try:
        bk = per_reset_backup()
    except Exception as e:
        bk = ""
        log(f"⚠️ Reset /per: không sao lưu được balance_log.csv ({type(e).__name__}: {str(e)[:80]})")
    now = time.time()
    hist = list(cfg.get("per_resets") or [])
    hist.append({"from": per_from(), "t": now, "backup": bk})
    cfg["per_resets"] = hist[-20:]
    cfg["per_from"] = now
    save_cfg()
    _per_cache.clear()
    return now, bk, per_reset_snapshot()


def per_reset_undo():
    """Bo lan reset gan nhat, quay ve moc truoc do. -> ban ghi lan reset vua bo | None"""
    hist = list(cfg.get("per_resets") or [])
    if not hist:
        return None
    last = hist.pop()
    cfg["per_from"] = float(last.get("from") or 0)
    cfg["per_resets"] = hist
    save_cfg()
    _per_cache.clear()
    return last


def per_reset_balance():
    """Balance TB mỗi acc lúc reset -> bây giờ (lấy từ nhật ký balance). -> chuỗi | ''"""
    pf = per_from()
    pts = [(t, v) for t, v in bal_hist if t >= pf]
    if not pf or not pts:
        return ""
    a, b = pts[0][1], pts[-1][1]
    pct = f" ({(b - a) / a * 100:+.2f}%)" if a else ""
    return f"Balance TB mỗi acc từ reset: {a:.2f} → {b:.2f} = {dot(b - a)} {b - a:+.2f} USDT{pct}"


def per_reset_ask():
    """/resetper -> (tin hoi xac nhan, ban phim)"""
    L = ["♻️ Reset /per — bắt đầu tính lại từ đầu"]
    if per_from():
        L.append(f"Hiện /per đang tính từ lần reset trước: {per_from_txt()}.")
    L += [f"Mốc mới sẽ là lúc bạn bấm nút (bây giờ là {datetime.now().strftime('%H:%M %d/%m/%Y')}).",
          "Sau khi reset, /per (1 day, This week, This Month, Position History) chỉ tính các lệnh đóng SAU mốc này, "
          "và biểu đồ balance vẽ lại từ mốc này.",
          "Không xoá gì: lịch sử lệnh vẫn nằm trên sàn, balance_log.csv được sao lưu trước khi reset, "
          "và bấm /resetper → ↩️ để quay về mốc cũ bất cứ lúc nào."]
    rows = [[{"text": "✅ Reset từ bây giờ", "callback_data": f"pr:go:{int(time.time())}"},
             {"text": "✖️ Huỷ", "callback_data": "pr:x"}]]
    if cfg.get("per_resets"):
        prev = float(cfg["per_resets"][-1].get("from") or 0)
        rows.append([{"text": "↩️ Quay về mốc cũ (" + (per_from_txt(prev)[:11] if prev else "chưa reset") + ")",
                      "callback_data": "pr:undo"}])
    return "\n".join(L), {"inline_keyboard": rows}


async def per_reset_send(chat, umid=None):
    text, kb = per_reset_ask()
    rm, _ = await _send(chat, text, kb)
    track_new("resetper", chat, rm, umid)


async def per_reset_cb(cq, data, answer):
    """Nut duoi tin /resetper: pr:go:<luc hoi> | pr:x | pr:undo"""
    msg = cq.get("message") or {}
    chat = (msg.get("chat") or {}).get("id") or cfg["bot_owner_id"]
    mid = msg.get("message_id")

    async def show(text):
        await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid, text=text)
    if data == "pr:x":
        await answer("Đã huỷ")
        return await show("✖️ Đã huỷ reset /per — không có gì thay đổi.")
    if data.startswith("pr:go:"):
        try:
            asked = int(data[6:])
        except ValueError:
            asked = 0
        if per_from() >= asked:                # da reset tu tin nay roi (bam 2 lan)
            return await answer("Đã reset rồi")
        if time.time() - asked > PER_RESET_TTL:
            await answer("Hết hạn — gõ lại /resetper", True)
            return await show(f"⌛ Tin xác nhận đã hết hạn ({PER_RESET_TTL // 60} phút) — gõ lại /resetper nếu vẫn muốn reset.")
        t, bk, v = per_reset_do()
        log(f"♻️ Reset /per: tính lại từ {per_from_txt(t)}" + (f" (sao lưu {bk})" if bk else ""))
        await answer("Đã reset /per")
        L = [f"✅ Đã reset /per — tính lại từ {per_from_txt(t)}."]
        if v is not None:
            L.append(f"Balance TB mỗi acc lúc reset: {v:.2f} USDT.")
        L.append("Biểu đồ sẽ có thêm điểm mới 5 phút/lần.")
        if bk:
            L.append(f"Lịch sử balance cũ đã sao lưu: {bk}")
        L.append("Muốn quay lại như trước: /resetper → ↩️")
        await show("\n".join(L))
        asyncio.create_task(per_send(chat, "m"))
        return
    if data == "pr:undo":
        last = per_reset_undo()
        if not last:
            await answer("Không còn lần reset nào để quay lại", True)
            return await show("ℹ️ Không còn lần reset nào để quay lại.")
        log(f"↩️ Reset /per: bỏ lần reset {per_from_txt(float(last.get('t') or 0))}")
        await answer("Đã quay về mốc cũ")
        now_txt = f"tính từ {per_from_txt()}" if per_from() else "tính như chưa từng reset"
        await show(f"↩️ Đã bỏ lần reset lúc {per_from_txt(float(last.get('t') or 0))} — /per giờ {now_txt}.")
        asyncio.create_task(per_send(chat, "m"))
        return
    return await answer()


# --- /rename (giong BabyBB 1.45.0): doi ten 1 acc o MOI noi bot luu ten acc. API key, lich su tren Binance, balance_log.csv giu nguyen ---
RENAME_TTL = 600           # nut xac nhan het han sau 10 phut
rename_wait = {}           # id nut -> (ten cu, ten moi, luc hoi)


def acc_names():
    return store.names() if store else []


def acc_find(name):
    """Ten go tu Telegram -> ten dung trong kho key (khop dung, hoac khong phan biet hoa / thuong neu chi khop 1 acc) | None"""
    names = acc_names()
    if name in names:
        return name
    m = [n for n in names if n.lower() == str(name).lower()]
    return m[0] if len(m) == 1 else None


def rename_problem(old, new):
    """-> (ten acc dung | None, ly do khong doi duoc | '')"""
    if store is None:
        return None, "Bot đang ở chế độ cài đặt (chưa có OWNER_CHAT_ID)."
    real = acc_find(old)
    if real is None:
        return None, f"Không có acc tên '{old}'. Xem tên các acc bằng /keys."
    if not NAME_RE.match(new or ""):
        return real, "Tên mới chỉ gồm chữ, số, _ hoặc - (tối đa 32 ký tự, không dấu cách)."
    if new == real:
        return real, f"Acc này đã tên là {real} rồi."
    if any(n.lower() == new.lower() and n != real for n in acc_names()):
        return real, f"Tên {new} đã có acc khác dùng — chọn tên khác."
    if busy["n"]:
        return real, "Đang có lệnh vào / đóng — đợi xong rồi đổi tên."
    if live.get("key"):
        return real, "Đang thêm / thay key (/addkey, /setkey) — xong hoặc /cancel rồi đổi tên."
    return real, ""


def _rename_refs(old, new):
    """Doi ten acc trong moi du lieu bot luu theo ten acc (tru kho key + client). -> so muc da doi"""
    n = 0
    plans = cfg.get("plans") or {}                 # Order Template / Trailing: "acc:SYM", "trail:acc:SYM", {"acc": ...}
    for k in list(plans):
        pl = plans[k]
        nk = k
        if k.startswith(old + ":"):
            nk = new + k[len(old):]
        elif k.startswith("trail:" + old + ":"):
            nk = "trail:" + new + k[len("trail:" + old):]
        hit = isinstance(pl, dict) and pl.get("acc") == old
        if hit:
            pl["acc"] = new
        if nk != k:
            plans[nk] = plans.pop(k)
        n += bool(hit or nk != k)
    for key in ("tpsl_live", "tpsl_hist"):         # TP / SL tung acc (cho Position History): "acc:SYM"
        d = cfg.get(key) or {}
        for k in [k for k in d if k.startswith(old + ":")]:
            d[new + k[len(old):]] = d.pop(k)
            n += 1
    lk = cfg.get("lev_known") or {}                # don bay da biet: "acc|SYM"
    for k in [k for k in lk if k.startswith(old + "|")]:
        lk[new + k[len(old):]] = lk.pop(k)
        n += 1
    for b in ((cfg.get("realized") or {}).get("by") or {}).values():   # Realized theo coin: danh sach acc
        if old in (b.get("accs") or []):
            b["accs"] = [new if a == old else a for a in b["accs"]]
            n += 1
    for d in (status, pos_dirty, symcfg_ok, ws_trade, orphan_known):     # bo nho dang chay: ten acc -> ...
        if old in d:
            d[new] = d.pop(old)
    for d in (lev_cache, _per_cache, sym_cfg, _reason_cache):          # (ten acc, ...) -> ...
        for k in [k for k in d if isinstance(k, tuple) and k and k[0] == old]:
            d[(new,) + k[1:]] = d.pop(k)
    for s in (own_orders, _watch_seen):                                 # {(ten acc, ma lenh)}
        for k in [k for k in s if isinstance(k, tuple) and k and k[0] == old]:
            s.discard(k)
            s.add((new,) + k[1:])
    return n


def acc_rename(old, new):
    """Doi ten trong kho key (ma hoa), tren client dang chay (giu ket noi, lenh dang theo doi) va moi du lieu theo ten."""
    store.rename(old, new)
    for c in clients:
        if c.name == old:
            c.name = new
    n = _rename_refs(old, new)
    save_cfg()
    live_refresh_now()
    return n


def rename_ask(old, new):
    """/rename cu moi (da kiem tra) -> (tin hoi xac nhan, ban phim)"""
    text = (f"✏️ Đổi tên acc {old} → {new}?\n"
            f"Sau khi đổi, mọi chỗ trong bot dùng tên {new}: /keys, /checkkey, /status, /per (cả số liệu và Position History đã có), "
            "Order Template / Trailing đang chạy, TP/SL đã ghi cho Position History, báo cáo đóng lệnh.\n"
            "Không đổi gì trên Binance: API key, position, lệnh đang chờ giữ nguyên.")
    rid = f"{int(time.time())}{len(rename_wait) % 100:02d}"
    for k in [k for k, v in rename_wait.items() if time.time() - v[2] > RENAME_TTL * 3]:
        rename_wait.pop(k)
    rename_wait[rid] = (old, new, time.time())
    kb = {"inline_keyboard": [[{"text": f"✅ Đổi thành {new}", "callback_data": f"rn:go:{rid}"},
                               {"text": "✖️ Huỷ", "callback_data": "rn:x"}]]}
    return text, kb


def rename_usage():
    names = ", ".join(acc_names()) or "chưa có acc nào"
    return f"Cách dùng: /rename tên-cũ tên-mới — vd /rename Acc1 sub1\nAcc hiện có: {names}"


async def rename_send(chat, args, umid=None):
    if len(args) != 2:
        return send(chat, rename_usage())
    real, why = rename_problem(args[0], args[1])
    if why:
        return send(chat, f"⚠️ Chưa đổi. {why}")
    text, kb = rename_ask(real, args[1])
    rm, _ = await _send(chat, text, kb)
    track_new("rename", chat, rm, umid)


async def rename_cb(cq, data, answer):
    """Nut duoi tin /rename: rn:go:<id> | rn:x"""
    msg = cq.get("message") or {}
    chat = (msg.get("chat") or {}).get("id") or cfg["bot_owner_id"]
    mid = msg.get("message_id")

    async def show(text):
        await bot_api("editMessageText", _quiet=True, chat_id=chat, message_id=mid, text=text)
    if data == "rn:x":
        await answer("Đã huỷ")
        return await show("✖️ Đã huỷ đổi tên — không có gì thay đổi.")
    w = rename_wait.get(data[6:]) if data.startswith("rn:go:") else None
    if not w:
        await answer("Hết hạn — gõ lại /rename", True)
        return await show("⌛ Tin xác nhận đã hết hạn (bot vừa khởi động lại hoặc quá 10 phút) — gõ lại /rename nếu vẫn muốn đổi.")
    old, new, asked = w
    names = acc_names()
    if new in names and old not in names:
        await answer("Đã đổi rồi")
        return await show(f"✅ Đã đổi tên {old} → {new}.")
    if time.time() - asked > RENAME_TTL:
        await answer("Hết hạn — gõ lại /rename", True)
        return await show(f"⌛ Tin xác nhận đã hết hạn ({RENAME_TTL // 60} phút) — gõ lại /rename {old} {new} nếu vẫn muốn đổi.")
    if old not in names:
        await answer("Không còn acc này", True)
        return await show(f"⚠️ Chưa đổi. Không còn acc tên '{old}'.")
    real, why = rename_problem(old, new)
    if why:
        await answer("Chưa đổi", True)
        return await show(f"⚠️ Chưa đổi. {why}")
    try:
        n = acc_rename(old, new)
    except KeyStoreError as e:
        await answer("Chưa đổi", True)
        return await show(f"⚠️ Chưa đổi. {e}")
    log(f"✏️ Đổi tên acc {old} → {new} ({n} mục dữ liệu) (từ Telegram)")
    await answer(f"Đã đổi thành {new}")
    await show(f"✅ Đã đổi tên {old} → {new}.\n\n" + keys_text())
