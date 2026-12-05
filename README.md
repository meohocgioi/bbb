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

Giống BabyBB 1.41.0 (trừ phần nghe lệnh từ kênh), cộng thêm nhóm lệnh quản lý API key:

| Lệnh | Tác dụng |
|---|---|
| `/status` | Tin tự cập nhật: position, phí, PnL, Realized, Health Bar hoặc chart nến 1m; nút **Close Order** (10/30/50/70/100%, Close Custom Size), **Trailing Stop**, **Edit TP & SL**, **Order Template** (TP v1, TP v2, Part-TP v1) |
| `/per` | Performance 1 day / This week / This Month, Position History (lý do đóng: TP, SL, Trailing, đóng tay, thanh lý), biểu đồ balance |
| `/buy #coin size tp sl` · `/sell …` | Mở Long / Short ngay trên mọi acc. Vd `/buy #eth 1000 10 2` |
| `/buyall #coin tp sl` · `/sellall …` | Toàn bộ vốn mỗi acc ở đòn bẩy max của coin |
| `/lev auto \| N \| max` | Đòn bẩy cho `/buy` và `/sell` |
| `/close` · `/close #btc` | Market close toàn bộ position · chỉ đóng BTC |
| `/setting` · `/debug` | Kiểu hiển thị và nhịp tự cập nhật /status · thông tin dò lỗi |
| `/update` | Tự lấy bản mới từ GitHub (nhánh đang chạy), chạy thử, khởi động lại, gửi change log; bản mới lỗi thì tự quay về bản cũ |
| `/addkey [tên]` · `/setkey tên` | Thêm / thay API key của một sub account (bot hỏi API Key rồi Secret Key, xoá tin chứa key, thử key trên Binance rồi mới lưu) |
| `/delkey tên` · `/keys` · `/checkkey [tên]` | Xoá acc · danh sách (key đã che) · kiểm tra quyền của key |

Bot tự nhắn khi position bị đóng trên sàn (TP, SL, Trailing, thanh lý, đóng tay trên app Binance), kèm phí và PnL.

Bản này không nghe lệnh từ kênh Telegram: mọi lệnh do chủ bot gõ trực tiếp cho bot.

**Bot không đoán** (theo BabyBB 1.41.0): lệnh chỉ có một cách hiểu thì mới vào. Gõ thiếu hoặc chưa rõ, ví dụ `/buy btc 3 2` (thiếu size) hay `/buy btc 50 5` (50 là size hay TP?), bot hỏi lại đúng phần đó kèm nút ✏️ Điền / ✖️ Huỷ; gõ phần còn thiếu là vào lệnh ngay. Số luôn là số: coin tên toàn số phải gõ `#4`.

## Cấu trúc

- `bbb/app.py`: toàn bộ bot (giao diện Telegram giống BabyBB, lớp Binance, /update). Phần giao diện lấy từ `bybit_copy.py` của BabyBB 1.41.0.
- `bbb/binance.py`: gọi REST API Binance USDⓈ-M Futures (ký HMAC). `bbb/trading.py`: chọn đòn bẩy + size, gửi lệnh không vào trùng.
- `bbb/signals.py`: đọc lệnh `/buy`… (không đoán). `bbb/keystore.py`: kho API key mã hoá.
- `tools/port/`: nguồn dựng `bbb/app.py` (`python tools/port/build.py <bybit_copy.py của BabyBB>`): sửa ở đây rồi dựng lại, không sửa tay `app.py`.
- `python -m bbb --selftest`: tự kiểm tra không cần mạng (`/update` chạy bước này trên bản mới trước khi thay).

## Kiểm thử

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Kiểm thử chạy bot thật với sàn Binance giả lập (`tests/fake_binance.py`) và Telegram giả: từng lệnh, từng nút, báo đóng lệnh, `/per`, `/update`. Không gọi sàn thật.
