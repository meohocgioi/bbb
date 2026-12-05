# Hướng dẫn triển khai BBB (Binance Multi-Sub Copy)

Làm lần lượt 8 bước. Nên chạy thử ở **testnet** (bước 8) trước khi dùng tiền thật.

## 1. Tạo bot Telegram

1. Mở Telegram, nhắn [@BotFather](https://t.me/BotFather) → `/newbot` → đặt tên và username (kết thúc bằng `bot`).
2. BotFather trả về **token** dạng `1234567890:AA…`. Giữ kín token này: ai có token là điều khiển được bot.
3. Nên tắt việc thêm bot vào group: `/mybots` → chọn bot → Bot Settings → Allow Groups → Turn off. (Bot vẫn làm admin **kênh** được.)

## 2. Chuẩn bị máy chạy bot

Bot cần chạy liên tục và cần **IP tĩnh**, vì API key Binance sẽ bị khoá theo IP.

- Khuyên dùng: một VPS Ubuntu 22.04/24.04 nhỏ (1 CPU, 1 GB RAM là đủ), đặt ở khu vực Binance cho phép truy cập (ví dụ Singapore, Nhật; không dùng IP Mỹ).
- Chạy ở nhà (máy tính, Raspberry Pi) cũng được, nhưng IP nhà thường đổi: mỗi lần đổi bạn phải sửa IP trên từng API key.

Trên máy đó, lấy IP công khai để dùng ở bước 3:

```bash
curl -4 ifconfig.me
```

## 3. Sub account Binance và API key

Bot **không dùng API key của tài khoản chính**. Mỗi sub account có một API key riêng, giống BabyBB.

Với **từng** sub account:

1. Trên tài khoản chính: Profile → Sub Accounts → tạo sub account, rồi **bật Futures** cho sub đó.
2. Chuyển USDT từ tài khoản chính vào ví **USDⓈ-M Futures** của sub.
3. Tạo API key cho sub (Sub Accounts → API Management, chọn sub → Create API, loại *System generated* / HMAC).
4. Sửa quyền của key:
   - **Restrict access to trusted IPs only** → nhập IP của máy chạy bot (bước 2). Binance yêu cầu khoá IP thì mới bật được quyền giao dịch.
   - Bật **Enable Futures**. Giữ Enable Reading.
   - **Không** bật Enable Withdrawals, Universal Transfer, Internal Transfer. Bot **từ chối lưu** key có quyền rút tiền.
5. Chép **API Key** và **Secret Key** (Secret chỉ hiện một lần) để dán cho bot ở bước 5.

Cài đặt Futures của sub nên để: **Cross margin**, **One-way mode**, Single-Asset mode. Bot tự nhận ra Hedge mode và vẫn chạy được, nhưng One-way đơn giản hơn.

> Giao diện Binance thay đổi theo thời gian, tên nút có thể khác đôi chút. Phần tạo sub account chi tiết có trong thread hướng dẫn riêng.

## 4. Cài bot

```bash
sudo apt update && sudo apt install -y python3 python3-venv git
git clone https://github.com/meohocgioi/bbb.git
cd bbb
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
chmod 600 .env
python -m bbb.genkey        # in ra một khoá mã hoá, chép lại
nano .env
```

Điền vào `.env`:

| Biến | Giá trị |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Token ở bước 1 |
| `BOT_SECRET_KEY` | Khoá vừa in ra bằng `python -m bbb.genkey` |
| `OWNER_CHAT_ID` | Để trống ở lần chạy đầu |
| `BINANCE_ENV` | `mainnet` (tiền thật) hoặc `testnet` |

Lấy chat ID của bạn:

```bash
python -m bbb
```

Bot báo đang ở *chế độ cài đặt*. Nhắn bất kỳ cho bot trên Telegram, bot trả về **Chat ID**. Bấm `Ctrl+C`, điền số đó vào `OWNER_CHAT_ID` trong `.env`, rồi chạy lại `python -m bbb`. Từ lúc này bot chỉ nghe đúng chat ID đó, trong chat riêng; tin của người khác bị bỏ qua.

## 5. Thêm, thay, xoá API key qua Telegram

Nhắn cho bot:

1. `/addkey Acc1` (bỏ trống tên thì bot tự đặt Acc1, Acc2…).
2. Bot hỏi **API Key** → dán vào. Bot xoá tin nhắn của bạn ngay.
3. Bot hỏi **Secret Key** → dán vào. Bot xoá tin nhắn ngay.
4. Bot gọi thử Binance bằng key đó rồi mới lưu, và báo: quyền của key, có khoá IP chưa, số dư Futures, position mode.

Lặp lại cho từng sub. Các lệnh khác:

- `/setkey Acc1` — thay key của Acc1 (khi bạn tạo key mới trên Binance). Key cũ chỉ bị thay khi key mới qua được kiểm tra.
- `/delkey Acc1` — xoá acc khỏi bot (có nút xác nhận).
- `/keys` — danh sách acc, key đã che.
- `/checkkey` — kiểm tra lại quyền của tất cả key.

Nếu bot báo lỗi `-2015` khi thêm key: key sai, chưa bật Enable Futures, hoặc IP máy chạy bot chưa nằm trong danh sách IP của key.

## 6. Đặt kênh và chạy

1. `/channel @tenkenh` cho kênh công khai. Bot đọc trang xem trước công khai của kênh mỗi giây, có thể trễ vài giây.
   Kênh riêng tư: `/channel -100…` và nhờ chủ kênh thêm bot làm **admin** của kênh. Cách này cũng nhanh hơn cho kênh công khai.
2. `/lev auto` (mặc định): bot chọn đòn bẩy thấp nhất vừa đủ mở size. Hoặc `/lev 10`, `/lev max`.
3. `/start` để bắt đầu nghe lệnh, `/stop` để dừng (position đang mở giữ nguyên).
4. Lệnh kênh: `m #coin size tp sl`, ví dụ `m #space 1 10 2` = Long SPACEUSDT 1000 USDT, TP +10%, SL −2%. Tin cũ hơn 60 giây bị bỏ qua. Đổi đơn vị size bằng `/unit N`.
5. Mở tay: `/buy #eth 1000 10 2`, `/sell #eth 1000 10 2`, `/buyall #eth 10 2`, `/sellall #eth 10 2`. Đóng hết: `/close`. Xem: `/status`.

## 7. Cho bot chạy nền, tự khởi động lại

**Cách A: systemd (khuyên dùng trên VPS)**

```bash
sudo cp deploy/bbb.service /etc/systemd/system/bbb.service
sudo nano /etc/systemd/system/bbb.service    # sửa User và 2 đường dẫn cho đúng
sudo systemctl daemon-reload
sudo systemctl enable --now bbb
journalctl -u bbb -f                          # xem log
```

**Cách B: Docker**

```bash
docker compose up -d --build
docker compose logs -f
```

Cập nhật bản mới: `git pull`, `pip install -r requirements.txt`, rồi `sudo systemctl restart bbb` (hoặc `docker compose up -d --build`). API key và cài đặt nằm trong thư mục `data/` nên giữ nguyên.

## 8. Thử ở testnet trước

1. Tạo tài khoản và API key tại [Binance Futures Testnet](https://testnet.binancefuture.com).
2. Đặt `BINANCE_ENV=testnet` trong `.env`, khởi động lại bot, `/addkey` bằng key testnet.
3. Thử `/buy #btc 200 5 2`, `/status`, `/close`.
4. Khi ổn: đổi lại `BINANCE_ENV=mainnet`, khởi động lại, `/delkey` key testnet và `/addkey` key thật.

Trên testnet bot không kiểm tra được quyền rút tiền của key (Binance không có endpoint đó ở testnet).

## Bảo mật và sao lưu

- `.env` và thư mục `data/` **không bao giờ** được đưa lên GitHub (đã có trong `.gitignore`).
- `data/keys.enc` là kho API key đã mã hoá; khoá giải mã là `BOT_SECRET_KEY` trong `.env`. Mất `BOT_SECRET_KEY` thì phải `/addkey` lại từ đầu. Ai có **cả hai** là đọc được API key, nên giữ quyền truy cập máy chủ cho riêng bạn.
- Tin nhắn chứa key bị bot xoá ngay, nhưng bạn vẫn nên bật xác minh 2 bước cho tài khoản Telegram.
- Luôn khoá IP cho API key và không bật quyền rút / chuyển tiền.

## Khác gì so với BabyBB (bản Bybit)

Giữ nguyên: cú pháp lệnh kênh và lệnh bot, cách chọn đòn bẩy (`/lev auto | N | max`), `/buyall` chừa khoảng 3% vốn và phí, tự giảm size khi vượt giới hạn, tự chia lệnh quá lớn, không vào trùng khi mất mạng, bỏ tin cũ hơn 60 giây.

Khác vì Binance khác Bybit:

- TP/SL là hai lệnh điều kiện riêng (đóng toàn bộ position), gửi qua Algo Order API `POST /fapi/v1/algoOrder`. Từ 09/12/2025 Binance không nhận TP/SL qua `/fapi/v1/order` nữa (lỗi `-4120`).
- TP/SL được đặt **sau khi lệnh khớp**, theo giá entry thực tế, nên có khoảng dưới một giây position chưa có TP/SL. Nếu giá đã chạy qua mức SL/TP, bot báo rõ là chưa đặt được.
- Coin giá rất nhỏ trên Binance có tiền tố `1000` (ví dụ `#pepe` → `1000PEPEUSDT`), bot tự tìm.

Chưa có trong bản này (so với BabyBB 1.39.9): giao diện web, `/status` tự cập nhật kèm chart và Health Bar, `/per` và Position History, Order Template (TP v1/v2, Part-TP), Trailing Stop, Edit TP/SL và đóng một phần bằng nút bấm, gửi lệnh qua WebSocket, `/update`, `/setting`, `/debug`.
