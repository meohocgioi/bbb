# Hướng dẫn triển khai BBB (Binance Multi-Sub Copy)

Làm lần lượt 8 bước. Nên chạy thử bằng **tiền ảo ở Binance Demo Trading** (bước 8) trước khi dùng tiền thật.

## 1. Tạo bot Telegram

1. Mở Telegram, nhắn [@BotFather](https://t.me/BotFather) → `/newbot` → đặt tên và username (kết thúc bằng `bot`).
2. BotFather trả về **token** dạng `1234567890:AA…`. Giữ kín token này: ai có token là điều khiển được bot.
3. Nên tắt việc thêm bot vào group: `/mybots` → chọn bot → Bot Settings → Allow Groups → Turn off.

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
| `BINANCE_ENV` | `mainnet` (tiền thật) hoặc `demo` (Binance Demo Trading, tiền ảo) |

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

## 6. Dùng bot

1. `/lev auto` (mặc định): bot chọn đòn bẩy thấp nhất vừa đủ mở size. Hoặc `/lev 10`, `/lev max`.
2. Mở lệnh trên tất cả acc: `/buy #eth 1000 10 2` = Long ETHUSDT 1000 USDT, TP +10%, SL −2%. `/sell #eth 1000 10 2` mở Short.
3. Vào max size: `/buyall #eth 10 2`, `/sellall #eth 10 2`. Mỗi acc dùng toàn bộ vốn khả dụng ở đòn bẩy max của coin, chừa khoảng 3% vốn và phí.
4. Đóng hết: `/close`. Chỉ đóng một coin: `/close #eth`. Danh sách lệnh: `/help`.
5. `/status`: bảng position tự cập nhật (giống BabyBB). Nút bên dưới:
   - **Close Order**: đóng 10 / 30 / 50 / 70 / 100% ngay, hoặc **Close Custom Size** (gõ số USDT, bot chia đều cho các acc).
   - **Trailing Stop**: 1 / 2 / 3 / 5 / 10%, hoặc **Custom Trailing** (`3`, `3 20`, `3 all 4.10` = Callback% · Size USDT · giá kích hoạt). Toàn bộ size và Callback 0.1–20% thì đặt thẳng trên Binance (chạy cả khi bot tắt); một phần size hoặc Callback ngoài khoảng đó thì bot tự theo dõi mỗi giây.
   - **Edit TP & SL**: TP / SL = entry ± 1 / 3 / 5 / 7 / 10%, Remove TP / SL, hoặc **Enter custom TP-SL** (`50 -5`, `50 +5`, `50 0`).
   - **Order Template**: TP v1, TP v2, Part-TP v1 (như BabyBB). Mức nào giá đã vượt qua thì bot hỏi trước khi khớp ngay.
   - Nhiều coin: bấm tên coin để ẩn / hiện bảng, bấm "N acc" để xem từng acc.
6. `/per`: Performance 1 day / This week / This Month, nút Position History (bấm từng lệnh để xem chi tiết từng acc), biểu đồ balance.
7. `/setting`: kiểu hiển thị /status (1m 📊 / Bar v1 / v2 / v3) và nhịp tự cập nhật. `/debug`: thông tin dò lỗi.
8. Khi position bị đóng trên sàn (TP, SL, Trailing, thanh lý, hoặc bạn đóng tay trên app Binance), bot tự nhắn lý do, phí và PnL.
9. `/update`: bot tự lấy bản mới nhất từ GitHub, chạy thử, khởi động lại và gửi change log. Bản mới lỗi lúc khởi động thì tự quay về bản cũ.

**Bot không đoán ý bạn** (giống BabyBB 1.41.0). Lệnh chỉ có một cách hiểu thì bot mới vào; còn lại bot hỏi lại đúng phần chưa rõ:

- Gõ thiếu, ví dụ `/buy btc 3 2` (thiếu size) hoặc `/buy 100 3 2` (thiếu coin): bot nói thiếu gì và hiện nút **✏️ Điền** / **✖️ Huỷ**. Gõ phần còn thiếu vào ô chat là vào lệnh ngay. Lệnh điền dở hết hạn sau 2 phút; gõ lệnh khác, bấm Huỷ, hoặc gõ `ko` / `huỷ` / `cancel` thì huỷ.
- Số chưa rõ nghĩa, ví dụ `/buy btc 50 5` (50 là size hay TP?): bot hỏi lại cả size, TP, SL thay vì tự chọn. Số từ 5 trở xuống không thể là size, số trên 100 không thể là TP/SL.
- Số luôn là số, không bao giờ là coin. Coin tên toàn số phải có `#`, ví dụ `/buy #4 1000 5 3`.
- Số kiểu `1.000` hoặc `1,000` (1000 hay 1?): bot hỏi lại. Long có SL từ 100% trở lên, Short có TP từ 100% trở lên: hỏi lại.
- Có dấu `+` / `−`, tên coin dính dấu tiếng Việt, coin không đứng ngay sau lệnh, thừa số: bot báo rõ lý do và không vào lệnh.
- Tên coin gõ được cả `btcusdt`, `btcusdt.p`; `pepe` tự thành `1000PEPE`. Không thấy coin thì bot gợi ý tên gần giống, không tự chọn.
- `/close` kèm số hoặc nhiều chữ: bot **không đóng gì** và báo lại.
- Size bị làm tròn xuống hơn 3% vì bước số lượng của coin: bot giải thích và gợi ý size để được thêm một bước.

Lệnh gửi lúc bot đang tắt (cũ hơn 2 phút) bị bỏ qua, không vào lệnh trễ.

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

Cập nhật bản mới: gõ `/update` cho bot (cần cài bằng `git clone` và chạy bằng systemd, vì bot thoát với mã 42 để systemd chạy lại). Cách tay: `git pull`, `pip install -r requirements.txt`, `sudo systemctl restart bbb`. Chạy bằng Docker thì `/update` không dùng được: `git pull` rồi `docker compose up -d --build`. API key và cài đặt nằm trong thư mục `data/` nên giữ nguyên.

## 8. Thử bằng tiền ảo (Binance Demo Trading) trước

1. Đăng nhập [Binance Demo Trading](https://demo.binance.com) bằng tài khoản Binance, vào **API Management → Create API** để tạo key demo (key demo chỉ dùng được ở demo, key thật chỉ dùng được ở mainnet).
2. Chạy một bản bot riêng với `BINANCE_ENV=demo`, `DATA_DIR` riêng và **một bot Telegram riêng** (token khác: một token chỉ chạy được một bot).
3. `/addkey` bằng key demo, rồi thử `/buy #eth 200 5 2`, `/status` và các nút, `/close`, `/per`.

Ở demo bot không kiểm tra được quyền rút tiền của key (Binance không có endpoint đó ở demo).

## Bảo mật và sao lưu

- `.env` và thư mục `data/` **không bao giờ** được đưa lên GitHub (đã có trong `.gitignore`).
- `data/keys.enc` là kho API key đã mã hoá; khoá giải mã là `BOT_SECRET_KEY` trong `.env`. Mất `BOT_SECRET_KEY` thì phải `/addkey` lại từ đầu. Ai có **cả hai** là đọc được API key, nên giữ quyền truy cập máy chủ cho riêng bạn.
- Tin nhắn chứa key bị bot xoá ngay, nhưng bạn vẫn nên bật xác minh 2 bước cho tài khoản Telegram.
- Luôn khoá IP cho API key và không bật quyền rút / chuyển tiền.

## Khác gì so với BabyBB (bản Bybit)

Giữ nguyên: mọi lệnh và nút của BabyBB 1.41.0 (trừ phần nghe kênh), cách đọc lệnh "không đoán", cách chọn đòn bẩy (kể cả giữ đòn bẩy đang có khi đã đủ), `/buyall` chừa khoảng 3% vốn và phí, các lớp tự xử lý lỗi khi vào lệnh của BabyBB 1.39.x (gửi lại khi sàn bận, hỏi lại theo mã lệnh khi mất mạng nên không vào trùng, gửi bù khi khớp thiếu, nâng đòn bẩy / giảm size khi thiếu ký quỹ, hạ đòn bẩy khi vượt bậc, chia lệnh quá lớn), tuỳ chọn gửi lệnh qua WebSocket trong `/setting`, `/status` tự cập nhật với chart và Health Bar, `/per`, Order Template, Trailing Stop, `/setting`, `/debug`, `/update`, báo khi TP / SL / thanh lý / đóng tay.

Khác vì Binance khác Bybit:

- TP / SL là hai lệnh điều kiện riêng đóng toàn bộ position (`TAKE_PROFIT_MARKET` / `STOP_MARKET`), gửi qua Algo Order API `POST /fapi/v1/algoOrder`; từ 09/12/2025 Binance không nhận TP / SL qua `/fapi/v1/order` nữa (lỗi `-4120`). Bot đặt TP / SL sau khi lệnh khớp, theo entry thực tế. Mức đã bị giá vượt qua thì bot từ chối trước khi gỡ lệnh cũ, nên không bao giờ làm mất SL đang có.
- Trailing Stop trên sàn là lệnh `TRAILING_STOP_MARKET` với Callback Rate 0.1–20% (Bybit dùng khoảng cách giá). Ngoài khoảng đó, hoặc chỉ một phần size, bot tự theo dõi.
- Binance không có bảng "closed PnL" như Bybit: phí, PnL và Position History được tính lại từ các lần khớp lệnh (`/fapi/v1/userTrades`), lý do đóng lấy từ lịch sử lệnh và lệnh điều kiện.
- Khi position đóng hết mà TP / SL / Trailing do bot đặt còn treo, bot tự gỡ.
- Coin giá rất nhỏ trên Binance có tiền tố `1000` (ví dụ `#pepe` → `1000PEPEUSDT`), bot tự tìm.
- Binance đặt Cross / Isolated và đòn bẩy riêng cho từng coin (Bybit theo cả tài khoản), nên `/lev max` liệt kê coin nào đang Isolated.
- Binance không có địa chỉ API dự phòng như `api.bytick.com` của Bybit, nên không có lớp "đổi địa chỉ"; WebSocket gửi lệnh không dùng được ở Demo Trading (Binance không hỗ trợ), bot tự đi đường thường.

Không có trong bản này: nghe lệnh từ kênh Telegram (`m #coin size tp sl`, `/start`, `/stop`, `/channel`, `/unit`, đã bỏ theo yêu cầu), giao diện web (mọi thứ làm qua Telegram, kể cả API key).
