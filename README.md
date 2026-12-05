# BBB — Binance Multi-Sub Copy

Bản Binance của [BabyBB](https://github.com/meohocgioi/babybb): mở Long/Short kèm TP/SL trên nhiều **sub account Binance USDⓈ-M Futures** cùng lúc bằng một lệnh Telegram. Toàn bộ điều khiển, kể cả **thêm và thay API key**, làm qua bot Telegram.

- Hướng dẫn triển khai từng bước: [HUONG_DAN.md](HUONG_DAN.md)
- Chỉ chủ bot (đúng một chat ID) điều khiển được. API key lưu mã hoá, không nằm trong repo.
- Bot từ chối lưu key có quyền rút tiền.

## Chạy nhanh

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # điền TELEGRAM_BOT_TOKEN, BOT_SECRET_KEY (python -m bbb.genkey)
python -m bbb                 # lần đầu: nhắn cho bot để lấy chat ID, điền OWNER_CHAT_ID, chạy lại
```

## Lệnh Telegram

| Lệnh | Tác dụng |
|---|---|
| `/addkey [tên]` | Thêm API key của một sub account (bot hỏi lần lượt API Key, Secret Key và xoá tin nhắn chứa key) |
| `/setkey tên` | Thay API key của acc đã có |
| `/delkey tên` · `/keys` · `/checkkey [tên]` | Xoá acc · xem danh sách (key đã che) · kiểm tra quyền của key |
| `/status` | Số dư, position, PnL từng acc |
| `/buy #coin size tp sl` · `/sell …` | Mở Long / Short ngay. Vd `/buy #eth 1000 10 2` |
| `/buyall #coin tp sl` · `/sellall …` | Toàn bộ vốn mỗi acc ở đòn bẩy max của coin |
| `/lev auto \| N \| max` | Đòn bẩy cho `/buy` và `/sell` |
| `/close` · `/close #btc` | Market close toàn bộ position · chỉ đóng BTC |

Bản này không nghe lệnh từ kênh Telegram: mọi lệnh do chủ bot gõ trực tiếp cho bot.

**Bot không đoán** (theo BabyBB 1.41.0): lệnh chỉ có một cách hiểu thì mới vào. Gõ thiếu hoặc chưa rõ, ví dụ `/buy btc 3 2` (thiếu size) hay `/buy btc 50 5` (50 là size hay TP?), bot hỏi lại đúng phần đó kèm nút ✏️ Điền / ✖️ Huỷ; gõ phần còn thiếu là vào lệnh ngay. Số luôn là số: coin tên toàn số phải gõ `#4`.

## Kiểm thử

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Kiểm thử chạy với một sàn Binance giả lập (`tests/fake_binance.py`), không gọi sàn thật.
