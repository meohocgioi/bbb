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


