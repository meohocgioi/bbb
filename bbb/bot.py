"""Bot Telegram điều khiển: nghe lệnh từ kênh, vào lệnh trên nhiều sub account Binance.

Chạy: python -m bbb
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from html import escape

import httpx
from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from . import signals, trading
from .binance import NET_ERR, Account, BinanceError, Transport
from .config import Config, ConfigError, load_config
from .keystore import NAME_RE, KeyStore, KeyStoreError
from .state import State

VERSION = "0.1.0"
log = logging.getLogger("bbb")

ASK_KEY, ASK_SECRET = range(2)
POLL_INTERVAL = 1.0
TELEGRAM_LIMIT = 4000

HELP_ITEMS = [
    ("/start", "Chạy bot — bắt đầu nghe lệnh từ kênh"),
    ("/stop", "Dừng bot — position đang mở giữ nguyên"),
    ("/status", "Xem số dư, position và PnL từng acc"),
    ("/buy #coin size tp sl", "Mở Long ngay trên tất cả acc. size = USDT, tp/sl = % so với entry. Vd: /buy #eth 1000 10 2"),
    ("/sell #coin size tp sl", "Mở Short ngay trên tất cả acc. Vd: /sell #eth 1000 10 2"),
    ("/buyall #coin tp sl", "Mở Long toàn bộ vốn mỗi acc với đòn bẩy max của coin. Vd: /buyall #eth 10 2"),
    ("/sellall #coin tp sl", "Mở Short toàn bộ vốn mỗi acc với đòn bẩy max của coin"),
    ("/lev auto | N | max", "Đòn bẩy cho /buy, /sell và lệnh kênh. auto = thấp nhất vừa đủ mở size"),
    ("/close", "Market close toàn bộ position, báo phí và PnL"),
    ("/channel @tenkenh | -100… | off", "Đặt kênh Telegram phát lệnh (m #coin size tp sl)"),
    ("/unit N", "Size 1 trong lệnh kênh = N USDT (mặc định 1000)"),
    ("/addkey [tên]", "Thêm API key của một sub account"),
    ("/setkey tên", "Thay API key của acc đã có"),
    ("/delkey tên", "Xoá acc khỏi bot"),
    ("/keys", "Danh sách acc (key đã che)"),
    ("/checkkey [tên]", "Kiểm tra quyền của key trên Binance"),
    ("/cancel", "Huỷ thao tác thêm / thay key đang làm"),
    ("/help", "Hiện danh sách lệnh này"),
]
COMMANDS = [BotCommand(c.split()[0].lstrip("/"), d[:250]) for c, d in HELP_ITEMS]


class Core:
    """Trạng thái dùng chung của bot."""

    def __init__(self, cfg: Config, transport: Transport | None = None):
        self.cfg = cfg
        self.store = KeyStore(cfg.keystore_path, cfg.secret_key)
        self.state = State(cfg.state_path)
        self.transport = transport or Transport(cfg.futures_url, cfg.sapi_url)
        self.market = trading.Market(self.transport)
        self.accounts: list[Account] = []
        self.lock = asyncio.Lock()            # mỗi lúc chỉ 1 thao tác vào / đóng lệnh
        self.seen: deque[int] = deque(maxlen=500)
        self.listen = {"mode": "none", "ok": False, "err": ""}
        self.rebuild()

    def rebuild(self) -> None:
        old = {a.name: a for a in self.accounts}
        self.accounts = []
        for cred in self.store.all():
            acc = Account(cred.name, cred.api_key, cred.api_secret, self.transport)
            prev = old.get(cred.name)
            if prev is not None and prev._key == cred.api_key:
                acc.hedge, acc.lev = prev.hedge, prev.lev
            self.accounts.append(acc)

    def account(self, name: str) -> Account:
        for a in self.accounts:
            if a.name == name:
                return a
        raise KeyStoreError(f"Không có acc tên '{name}'. Xem danh sách bằng /keys.")


def core(ctx: ContextTypes.DEFAULT_TYPE) -> Core:
    return ctx.application.bot_data["core"]


# ---------------------------------------------------------------- gửi tin
def chunks(text: str, limit: int = TELEGRAM_LIMIT) -> list[str]:
    out, cur = [], ""
    for line in text.split("\n"):
        while len(line) > limit:
            if cur:
                out.append(cur)
                cur = ""
            out.append(line[:limit])
            line = line[limit:]
        if cur and len(cur) + len(line) + 1 > limit:
            out.append(cur)
            cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur:
        out.append(cur)
    return out or [""]


async def say(app: Application, text: str, html: bool = False, **kwargs) -> None:
    """Gửi tin cho chủ bot."""
    owner = app.bot_data["core"].cfg.owner_chat_id
    for part in chunks(text):
        try:
            await app.bot.send_message(
                owner, part, parse_mode=ParseMode.HTML if html else None,
                disable_web_page_preview=True, **kwargs)
        except TelegramError as exc:
            log.warning("Không gửi được tin Telegram: %s", type(exc).__name__)


async def reply(ctx: ContextTypes.DEFAULT_TYPE, text: str, html: bool = False, **kwargs) -> None:
    await say(ctx.application, text, html, **kwargs)


def too_old(update: Update) -> bool:
    msg = update.effective_message
    return bool(msg and msg.date and time.time() - msg.date.timestamp() > signals.BOT_MAX_AGE)


# ---------------------------------------------------------------- điều khiển
async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    lines = [f"<b>📖 Các lệnh — v{VERSION} ({core(ctx).cfg.env})</b>"]
    lines += [f"<code>{escape(c)}</code> — {escape(d)}" for c, d in HELP_ITEMS]
    await reply(ctx, "\n".join(lines), html=True)


async def _status(ctx: ContextTypes.DEFAULT_TYPE, title: str = "") -> None:
    c = core(ctx)
    text = await trading.status_text(c.accounts, c.state["running"], c.state.lev_label(), c.state["channel"])
    if c.state["channel"] and c.listen["mode"] != "none" and not c.listen["ok"] and c.listen["err"]:
        text += f"\n⚠️ Nghe kênh: {c.listen['err']}"
    await reply(ctx, (title + "\n" if title else "") + text)


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    core(ctx).state.set(running=True)
    log.info("Start (từ Telegram)")
    await _status(ctx, "▶️ Bot ĐÃ CHẠY")


async def cmd_stop(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    core(ctx).state.set(running=False)
    log.info("Stop (từ Telegram)")
    await _status(ctx, "⏸ Bot ĐÃ DỪNG (các position đang mở vẫn giữ nguyên)")


async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await _status(ctx)


async def cmd_close(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if too_old(update):
        return
    c = core(ctx)
    log.info("Close all (từ Telegram)")
    async with c.lock:
        text = await trading.close_all(c.accounts, c.market)
    await reply(ctx, text)


async def cmd_lev(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    c = core(ctx)
    arg = (ctx.args[0].lower().lstrip("x").replace(",", ".") if ctx.args else "")
    ok = arg in ("max", "auto")
    if not ok:
        try:
            ok = 1 <= float(arg) <= 200
        except ValueError:
            ok = False
    if not ok:
        await reply(ctx, f"Đòn bẩy hiện tại: {c.state.lev_label()}\n"
                         "Dùng: /lev auto (tự chọn theo size), /lev 10 (từ 1 đến 200) hoặc /lev max")
        return
    c.state.set(lev="" if arg == "auto" else arg)
    if arg == "auto":
        text = ("⚙️ Đòn bẩy: AUTO cho tất cả sub account.\n"
                "Với /buy, /sell và lệnh từ kênh, bot tự chọn đòn bẩy thấp nhất vừa đủ để mở đúng size "
                "(vd số dư 100 USDT, size 1000 → khoảng x11). /buyall, /sellall vẫn luôn dùng max của coin.")
    else:
        text = (f"⚙️ Đã đặt đòn bẩy: {c.state.lev_label()} cho tất cả sub account.\n"
                "Áp dụng cho /buy, /sell và lệnh từ kênh. Coin nào max thấp hơn thì bot tự hạ xuống max của coin đó; "
                "size cần đòn bẩy cao hơn thì bot tự nâng lên.")
    await reply(ctx, text)


async def execute(app: Application, coin, notional, tp, sl, side, source, mode="state") -> None:
    c: Core = app.bot_data["core"]
    if mode == "state":
        mode = c.state.lev_mode()
    async with c.lock:
        try:
            text, _ = await trading.open_all(c.accounts, c.market, coin, notional, tp, sl, side, mode, source)
        except Exception as exc:   # không được im lặng khi có lỗi bất ngờ
            log.exception("Lỗi bất ngờ khi vào lệnh")
            text = (f"❌ Lỗi bất ngờ khi vào lệnh {coin}: {type(exc).__name__}\n"
                    "💡 Xem /status: acc nào chưa có position thì gửi lại lệnh.")
    log.info("%s", text.splitlines()[0])
    await say(app, text)


async def cmd_buy(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if too_old(update):
        return
    text = update.effective_message.text or ""
    cmd = text.split()[0].split("@")[0].lower()
    b = signals.parse_buy(text)
    if not b:
        ex = ("Long ETHUSDT 1000 USDT, TP +10%, SL -2%" if cmd == "/buy"
              else "Short ETHUSDT 1000 USDT, TP khi giá giảm 10%, SL khi giá tăng 2%")
        await reply(ctx, f"Sai cú pháp. Dùng: {cmd} #coin size tp sl\nVí dụ: {cmd} #eth 1000 10 2 → {ex}")
        return
    await execute(ctx.application, b["coin"], b["size"], b["tp"], b["sl"],
                  "BUY" if cmd == "/buy" else "SELL", cmd)


async def cmd_buyall(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if too_old(update):
        return
    text = update.effective_message.text or ""
    cmd = text.split()[0].split("@")[0].lower()
    a = signals.parse_allin(text)
    if not a:
        await reply(ctx, f"Sai cú pháp. Dùng: {cmd} #coin tp sl\n"
                         f"Ví dụ: {cmd} #eth 10 2 → toàn bộ vốn mỗi acc ở đòn bẩy max của coin")
        return
    await execute(ctx.application, a["coin"], None, a["tp"], a["sl"],
                  "BUY" if cmd == "/buyall" else "SELL", cmd, mode=("max",))


async def cmd_channel(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    c = core(ctx)
    if not ctx.args:
        await reply(ctx, f"Kênh đang nghe: {c.state['channel'] or 'chưa đặt'}\n"
                         "Dùng: /channel @tenkenh (kênh công khai), /channel -100… (kênh riêng tư, "
                         "bot phải là admin của kênh) hoặc /channel off")
        return
    arg = ctx.args[0]
    if arg.lower() == "off":
        c.state.set(channel="")
        await reply(ctx, "Đã tắt nghe kênh.")
        return
    num_id, uname = signals.chan_norm(arg)
    if num_id:
        c.state.set(channel=str(num_id))
        await reply(ctx, f"Đã đặt kênh {num_id}. Kênh riêng tư: thêm bot này làm admin của kênh thì bot mới nhận được tin.")
    elif uname:
        c.state.set(channel="@" + uname)
        await reply(ctx, f"Đã đặt kênh @{uname}. Bot đọc trang xem trước công khai mỗi giây "
                         "(nhanh hơn nếu thêm bot làm admin của kênh). Gõ /start để bắt đầu nghe.")
    else:
        await reply(ctx, "Không hiểu kênh này. Ví dụ: /channel @tenkenh")


async def cmd_unit(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    c = core(ctx)
    try:
        value = float(ctx.args[0].replace(",", "."))
        if value <= 0:
            raise ValueError
    except (IndexError, ValueError):
        await reply(ctx, f"Size 1 trong lệnh kênh = {c.state['size_unit']:g} USDT. Đổi bằng: /unit 1000")
        return
    c.state.set(size_unit=value)
    await reply(ctx, f"Đã đặt: size 1 trong lệnh kênh = {value:g} USDT.")


# ---------------------------------------------------------------- nghe kênh
async def handle_channel_text(app: Application, msg_id: int, text: str, age: float, source: str) -> None:
    c: Core = app.bot_data["core"]
    cmd = signals.parse_command(text)
    if not cmd or msg_id in c.seen:
        return
    c.seen.append(msg_id)
    first = text.strip().splitlines()[0]
    if age > signals.SIGNAL_MAX_AGE:
        log.info("Bỏ qua lệnh cũ (%.0fs): %s", age, first)
        return
    if not c.state["running"]:
        log.info("Bot đang DỪNG — bỏ qua lệnh: %s", first)
        return
    if cmd["size"] is None:
        log.info("Bỏ qua '%s': lệnh thiếu size/tp/sl", first)
        return
    await execute(app, cmd["coin"], cmd["size"] * float(c.state["size_unit"]), cmd["tp"], cmd["sl"], "BUY", source)


async def on_channel_post(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """Bot là admin của kênh phát lệnh -> nhận tin trực tiếp."""
    post = update.channel_post
    if not post:
        return
    num_id, uname = signals.chan_norm(core(ctx).state["channel"])
    chat = post.chat
    if (num_id and chat.id == num_id) or (uname and (chat.username or "").lower() == uname):
        await handle_channel_text(ctx.application, post.message_id, post.text or "",
                                  time.time() - post.date.timestamp(), "kênh-bot")


async def web_listen_loop(app: Application) -> None:
    """Kênh công khai: đọc trang xem trước t.me/s/<kênh> mỗi giây (không cần đăng nhập Telegram)."""
    c: Core = app.bot_data["core"]
    cur, last_id = None, None
    async with httpx.AsyncClient(timeout=6, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"}) as http:
        while True:
            await asyncio.sleep(POLL_INTERVAL)
            num_id, uname = signals.chan_norm(c.state["channel"])
            if not uname:
                c.listen.update(mode="bot" if num_id else "none", ok=bool(num_id), err="")
                cur = None
                continue
            if uname != cur:
                cur, last_id = uname, None
            c.listen["mode"] = "web"
            try:
                posts = signals.parse_preview((await http.get(f"https://t.me/s/{uname}")).text)
                if not posts:
                    c.listen.update(ok=False, err="không đọc được kênh (kênh riêng tư, sai tên, hoặc tắt xem trước)")
                    continue
                c.listen.update(ok=True, err="")
                if last_id is None:        # lần đầu: chỉ ghi mốc, không vào lệnh cũ
                    last_id = posts[-1][0]
                    log.info("Đang nghe kênh công khai @%s (tin mới nhất #%s)", uname, last_id)
                    continue
                for mid, text, ts in posts:
                    if mid > last_id:
                        last_id = mid
                        await handle_channel_text(app, mid, text, time.time() - ts, "kênh")
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                c.listen.update(ok=False, err=type(exc).__name__)


# ---------------------------------------------------------------- quản lý API key
def permissions_text(name: str, info: dict | None, avail: float | None, hedge: bool | None) -> str:
    lines = [f"<b>Acc {escape(name)}</b>"]
    if info is not None:
        for field, label in (
            ("enableReading", "Đọc"),
            ("enableFutures", "Futures"),
            ("enableSpotAndMarginTrading", "Giao dịch Spot & Margin"),
            ("enableInternalTransfer", "Chuyển nội bộ"),
            ("permitsUniversalTransfer", "Universal Transfer"),
            ("enableWithdrawals", "RÚT TIỀN"),
        ):
            if field in info:
                lines.append(f"{'✅' if info[field] else '▫️'} {label}")
        lines.append("🔒 Có giới hạn IP" if info.get("ipRestrict")
                     else "⚠️ KHÔNG giới hạn IP — nên khoá key theo IP của máy chạy bot")
        if info.get("enableInternalTransfer") or info.get("permitsUniversalTransfer"):
            lines.append("⚠️ Key đang có quyền chuyển tiền — bot không cần, nên tắt")
    if avail is not None:
        lines.append(f"Số dư Futures khả dụng: {avail:.2f} USDT")
    if hedge is not None:
        lines.append("Position mode: " + ("Hedge" if hedge else "One-way"))
    return "\n".join(lines)


async def inspect(acc: Account) -> tuple[dict | None, float, bool]:
    """Gọi Binance bằng key này: quyền của key, số dư Futures, position mode."""
    info = await acc.api_restrictions()
    data = await acc.account()
    hedge = await acc.hedge_mode(refresh=True)
    return info, float(data.get("availableBalance") or 0), hedge


async def cmd_keys(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    creds = core(ctx).store.all()
    if not creds:
        await reply(ctx, "Chưa có acc nào. Dùng /addkey để thêm API key của từng sub account.")
        return
    lines = [f"<b>Sub account ({len(creds)})</b>"]
    for cr in creds:
        day = time.strftime("%Y-%m-%d", time.localtime(cr.updated_at))
        lines.append(f"<code>{escape(cr.name)}</code> · {escape(cr.masked_key)} · cập nhật {day}")
    await reply(ctx, "\n".join(lines), html=True)


async def cmd_checkkey(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    c = core(ctx)
    names = ctx.args[:1] or c.store.names()
    if not names:
        await reply(ctx, "Chưa có acc nào. Dùng /addkey để thêm.")
        return
    out = []
    for name in names:
        try:
            out.append(permissions_text(name, *(await inspect(c.account(name)))))
        except KeyStoreError as exc:
            out.append(f"⚠️ {escape(str(exc))}")
        except (BinanceError, *NET_ERR) as exc:
            out.append(f"❌ {escape(name)}: {escape(trading.explain(exc))}")
    await reply(ctx, "\n\n".join(out), html=True)


async def cmd_delkey(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not ctx.args:
        await reply(ctx, "Cách dùng: /delkey tên")
        return
    name = ctx.args[0]
    if not core(ctx).store.exists(name):
        await reply(ctx, f"⚠️ Không có acc tên '{name}'.")
        return
    markup = InlineKeyboardMarkup([[
        InlineKeyboardButton("Xoá", callback_data=f"del:{name}"),
        InlineKeyboardButton("Giữ lại", callback_data="del-cancel"),
    ]])
    await reply(ctx, f"Xoá acc {name} khỏi bot? Position đang mở của acc này sẽ không còn được bot quản lý.",
                reply_markup=markup)


async def on_delete_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    c = core(ctx)
    if not query.from_user or query.from_user.id != c.cfg.owner_chat_id:
        await query.answer()
        return
    await query.answer()
    if query.data == "del-cancel":
        await query.edit_message_text("Đã giữ lại.")
        return
    name = query.data.split(":", 1)[1]
    try:
        c.store.delete(name)
    except KeyStoreError as exc:
        await query.edit_message_text(str(exc))
        return
    c.rebuild()
    await query.edit_message_text(
        f"🗑 Đã xoá acc {name} khỏi bot. Nhớ xoá API key này trên Binance nếu không dùng nữa.")


async def try_delete(update: Update) -> bool:
    try:
        await update.effective_message.delete()
        return True
    except TelegramError:
        return False


async def _begin(update: Update, ctx: ContextTypes.DEFAULT_TYPE, replace: bool) -> int:
    c = core(ctx)
    ctx.user_data.clear()
    if replace and not ctx.args:
        await reply(ctx, "Cách dùng: /setkey tên. Xem tên các acc bằng /keys.")
        return ConversationHandler.END
    name = ctx.args[0] if ctx.args else c.store.next_name()
    if not NAME_RE.match(name):
        await reply(ctx, "Tên chỉ gồm chữ, số, '_' hoặc '-', tối đa 32 ký tự. Ví dụ: /addkey Acc1")
        return ConversationHandler.END
    exists = c.store.exists(name)
    if replace and not exists:
        await reply(ctx, f"⚠️ Không có acc tên '{name}'. Dùng /addkey {name} để thêm mới.")
        return ConversationHandler.END
    if not replace and exists:
        await reply(ctx, f"⚠️ Acc '{name}' đã có. Dùng /setkey {name} để thay key.")
        return ConversationHandler.END
    ctx.user_data.update(name=name, replace=replace)
    await reply(ctx, f"{'Thay' if replace else 'Thêm'} key cho <code>{escape(name)}</code>.\n"
                     "Gửi <b>API Key</b> của sub account. Bot sẽ xoá tin nhắn của bạn ngay sau khi đọc. "
                     "/cancel để huỷ.", html=True)
    return ASK_KEY


async def addkey_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    return await _begin(update, ctx, replace=False)


async def setkey_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    return await _begin(update, ctx, replace=True)


async def got_key(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    ctx.user_data["api_key"] = update.effective_message.text.strip()
    ctx.user_data["undeleted"] = not await try_delete(update)
    await reply(ctx, "Đã nhận API Key. Giờ gửi <b>Secret Key</b>.", html=True)
    return ASK_SECRET


async def got_secret(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    c = core(ctx)
    secret = update.effective_message.text.strip()
    undeleted = (not await try_delete(update)) or ctx.user_data.get("undeleted")
    name, api_key, replace = (ctx.user_data.get(k) for k in ("name", "api_key", "replace"))
    ctx.user_data.clear()
    if not name or not api_key:
        await reply(ctx, "Phiên đã hết hạn, hãy bắt đầu lại.")
        return ConversationHandler.END
    note = "\n⚠️ Bot không xoá được tin nhắn chứa key, bạn hãy tự xoá." if undeleted else ""

    probe = Account(name, api_key, secret, c.transport)
    try:
        info, avail, hedge = await inspect(probe)
    except (BinanceError, *NET_ERR) as exc:
        await reply(ctx, f"❌ Binance không nhận key này: {trading.explain(exc)}\nKey CHƯA được lưu.{note}")
        return ConversationHandler.END
    if info is not None and info.get("enableWithdrawals"):
        await reply(ctx, "⛔ Key này đang bật quyền RÚT TIỀN nên bot từ chối lưu. "
                         f"Tắt 'Enable Withdrawals' trên Binance rồi thêm lại.{note}")
        return ConversationHandler.END
    try:
        c.store.put(name, api_key, secret)
    except KeyStoreError as exc:
        await reply(ctx, f"⚠️ {exc}{note}")
        return ConversationHandler.END
    c.rebuild()
    await reply(ctx, f"✅ Đã {'thay' if replace else 'lưu'} key (đã mã hoá).{escape(note)}\n\n"
                + permissions_text(name, info, avail, hedge), html=True)
    return ConversationHandler.END


async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    ctx.user_data.clear()
    cmd = (update.effective_message.text or "").split()[0].split("@")[0].lower()
    await reply(ctx, "Đã huỷ thao tác thêm key." + ("" if cmd == "/cancel" else " Hãy gõ lại lệnh vừa rồi."))
    return ConversationHandler.END


async def on_timeout(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    ctx.user_data.clear()
    await reply(ctx, "Hết thời gian chờ, thao tác thêm key đã bị huỷ.")


# ---------------------------------------------------------------- khởi tạo
async def setup_reply(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """Chế độ cài đặt: chưa có OWNER_CHAT_ID nên bot chỉ báo chat ID."""
    await update.effective_chat.send_message(
        f"Chat ID của bạn: {update.effective_chat.id}\n"
        "Điền số này vào OWNER_CHAT_ID trong file .env rồi khởi động lại bot.")


async def on_error(update: object, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    log.error("Lỗi khi xử lý cập nhật: %s", type(ctx.error).__name__, exc_info=ctx.error)


async def post_init(app: Application) -> None:
    c: Core | None = app.bot_data.get("core")
    if c is None:
        return
    try:
        await app.bot.set_my_commands(COMMANDS)
    except TelegramError as exc:
        log.warning("Không đặt được danh sách lệnh: %s", type(exc).__name__)
    try:
        await c.transport.sync_time()
        log.info("Đã tải %s hợp đồng USDT perp (%s)", await c.market.load(), c.cfg.env)
    except Exception as exc:
        log.warning("Chưa tải được danh sách hợp đồng (%s), sẽ thử lại khi có lệnh", type(exc).__name__)
    app.bot_data["listen_task"] = asyncio.create_task(web_listen_loop(app))
    await say(app, f"🤖 Bot v{VERSION} đã khởi động ({c.cfg.env}) — "
                   f"{'🟢 ĐANG CHẠY' if c.state['running'] else '🔴 ĐANG DỪNG'}, {len(c.accounts)} acc. /help để xem lệnh.")


async def post_shutdown(app: Application) -> None:
    task = app.bot_data.get("listen_task")
    if task:
        task.cancel()
    c = app.bot_data.get("core")
    if c:
        await c.transport.aclose()


def build_application(cfg: Config, core_: Core | None = None) -> Application:
    app = (ApplicationBuilder().token(cfg.telegram_token)
           .post_init(post_init).post_shutdown(post_shutdown).build())
    app.add_error_handler(on_error)

    if cfg.owner_chat_id is None:
        app.add_handler(MessageHandler(filters.ChatType.PRIVATE, setup_reply))
        return app

    app.bot_data["core"] = core_ or Core(cfg)

    # Chỉ nhận lệnh từ đúng chủ bot, trong chat riêng. Mọi người khác bị bỏ qua.
    owner = (filters.ChatType.PRIVATE & filters.User(user_id=cfg.owner_chat_id)
             & filters.Chat(chat_id=cfg.owner_chat_id))
    text = owner & filters.TEXT & ~filters.COMMAND

    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("addkey", addkey_start, filters=owner),
                      CommandHandler("setkey", setkey_start, filters=owner)],
        states={
            ASK_KEY: [MessageHandler(text, got_key)],
            ASK_SECRET: [MessageHandler(text, got_secret)],
            ConversationHandler.TIMEOUT: [MessageHandler(filters.ALL, on_timeout)],
        },
        fallbacks=[MessageHandler(owner & filters.COMMAND, cancel)],
        conversation_timeout=300,
    ))
    for names, fn in (
        (("help",), cmd_help), (("start",), cmd_start), (("stop",), cmd_stop),
        (("status",), cmd_status), (("close",), cmd_close), (("lev",), cmd_lev),
        (("buy", "sell"), cmd_buy), (("buyall", "sellall"), cmd_buyall),
        (("channel",), cmd_channel), (("unit",), cmd_unit),
        (("keys",), cmd_keys), (("checkkey",), cmd_checkkey), (("delkey",), cmd_delkey),
    ):
        app.add_handler(CommandHandler(list(names), fn, filters=owner))
    app.add_handler(CallbackQueryHandler(on_delete_button, pattern=r"^del(:|-cancel$)"))
    app.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POST, on_channel_post))
    app.add_handler(MessageHandler(owner & filters.COMMAND, cmd_help))
    return app


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # httpx ghi cả URL (có token bot, chữ ký) ở mức INFO, nên hạ xuống WARNING.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    try:
        cfg = load_config()
        app = build_application(cfg)
    except (ConfigError, KeyStoreError) as exc:
        raise SystemExit(f"Lỗi cấu hình: {exc}") from None
    if cfg.owner_chat_id is None:
        log.warning("CHẾ ĐỘ CÀI ĐẶT: chưa có OWNER_CHAT_ID. Nhắn bất kỳ cho bot để lấy chat ID.")
    else:
        log.info("Bot v%s chạy cho chủ bot %s (%s)", VERSION, cfg.owner_chat_id, cfg.env)
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)
