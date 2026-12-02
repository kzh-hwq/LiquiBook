# LiquiBook

LiquiBook phân tích **rủi ro thanh khoản của danh mục cổ phiếu Việt Nam**: cần bao nhiêu phiên để thoát vị thế, chi phí thanh lý ước tính là bao nhiêu và chi phí đó ảnh hưởng thế nào đến VaR. Ứng dụng dùng dữ liệu theo ngày từ SSI hoặc dữ liệu giả lập để chạy thử.

> Đây là đồ án cá nhân cuối kỳ môn Gói phần mềm ứng dụng cho tài chính 1, không phải khuyến nghị đầu tư. Chương trình không gửi lệnh giao dịch.

> **Giao diện hiện tại là Terminal pastel:** chạy `python serve.py`, mở **http://localhost:8765**.

## 1. Cài đặt

Chuẩn bị **Python 3.10 trở lên** và kết nối Internet để cài thư viện. Nếu đã có mã nguồn, mở terminal tại thư mục chứa `serve.py`, `terminal/` và `requirements.txt`. Nếu chưa có, chọn **Code → Download ZIP** trên nhánh **main** của [GitHub](https://github.com/kzh-hwq/LiquiBook), giải nén rồi mở terminal trong thư mục `LiquiBook-main`; hoặc dùng Git:

```bash
git clone https://github.com/kzh-hwq/LiquiBook.git
cd LiquiBook
```

Tạo môi trường ảo và cài thư viện:

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Kích hoạt môi trường ảo

Mỗi khi mở terminal mới, quay lại thư mục dự án và kích hoạt `.venv` trước khi chạy bất kỳ lệnh nào:

**macOS / Linux**

```bash
cd /duong/dan/toi/LiquiBook
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
cd C:\duong\dan\toi\LiquiBook
.\.venv\Scripts\Activate.ps1
```

Sau khi kích hoạt, dấu nhắc terminal có tiền tố `(.venv)`, và lệnh `python` trỏ đúng vào môi trường của dự án:

```bash
python -c "import sys; print(sys.executable)"
```

Kết quả phải là đường dẫn nằm trong thư mục `.venv` của dự án, không phải Anaconda hay Python hệ thống. Nếu terminal đang ở `(base)` của Conda, cứ chạy lệnh kích hoạt như trên; tiền tố sẽ chuyển thành `(.venv)`.

Nếu không muốn kích hoạt, có thể gọi trực tiếp Python của môi trường: `.venv/bin/python` trên macOS/Linux hoặc `.\.venv\Scripts\python.exe` trên Windows, thay cho `python` trong mọi lệnh bên dưới. Nếu PowerShell chặn `Activate.ps1`, dùng cách gọi trực tiếp này.

Các lệnh bên dưới đều giả định `.venv` đã được kích hoạt.

### Nếu gặp `ModuleNotFoundError: No module named 'ssi_sdk'`

Python đang chạy `fetch_history.py` chưa có SDK SSI. Mỗi thư mục ZIP mới giải nén cần cài thư viện vào môi trường riêng. Mở terminal tại **thư mục vừa giải nén** (chứa `requirements.txt`), rồi dùng trực tiếp Python của `.venv` để cài và kiểm tra. Không cần kích hoạt `.venv`; cách này tránh chạy nhầm Python của Anaconda hoặc hệ thống.

**macOS / Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c "from ssi_sdk import Auth, Data; print('SSI SDK: OK')"
```

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "from ssi_sdk import Auth, Data; print('SSI SDK: OK')"
```

Nếu `.venv` đã có trong thư mục này, bỏ qua lệnh tạo môi trường. Sau khi thấy `SSI SDK: OK` và đã cấu hình `.env` ở [mục 3](#3-chạy-với-dữ-liệu-thật-từ-ssi), tiếp tục dùng **cùng đường dẫn Python** để tải dữ liệu và mở giao diện:

```bash
# macOS / Linux
.venv/bin/python fetch_history.py --index VN30 --days 400
.venv/bin/python serve.py
```

```powershell
# Windows (PowerShell)
.\.venv\Scripts\python.exe fetch_history.py --index VN30 --days 400
.\.venv\Scripts\python.exe serve.py
```

## 2. Chạy thử với dữ liệu mẫu (không cần tài khoản SSI)

Sau khi cài thư viện và kích hoạt `.venv`, chạy **giao diện Terminal pastel** (HTML/CSS/JavaScript, không cần Node.js):

```bash
python serve.py
```

Trình duyệt mặc định sẽ tự mở <http://localhost:8765>; nếu không tự mở, nhập địa chỉ này vào trình duyệt. Dùng `python serve.py --no-browser` nếu không muốn tự mở. Terminal ưu tiên bản SSI đã lưu, hoặc dùng dữ liệu mẫu nếu chưa có bản SSI. Bản ZIP GitHub có dữ liệu mẫu, không kèm dữ liệu SSI hay khóa API. Có thể đổi nguồn ở thanh trên, tìm/sắp xếp mã, xem lịch sử giá, chỉnh danh mục và chạy kịch bản độ nhạy. Nút đọc lại chỉ nạp CSV, không gọi SSI. Server chỉ lắng nghe trên máy cục bộ.

**Nếu vừa tải một bản ZIP mới:** dừng tiến trình LiquiBook cũ bằng `Ctrl+C` trong terminal đã chạy nó, rồi chạy `python serve.py` từ thư mục vừa giải nén. Nếu LiquiBook đã chạy ở cổng `8765`, lệnh mới chỉ mở lại trang của tiến trình đó, không thay máy chủ bằng code trong thư mục mới. Có thể chạy riêng bản mới bằng `python serve.py --port 8766`, rồi mở <http://localhost:8766>.

- **SSI · Ngân hàng** và **SSI · Đa ngành** lọc các mã có trong cùng bản lưu SSI cục bộ, không tạo giá giả và không điền dữ liệu cho mã thiếu. Nếu chưa có CSV SSI, chỉ dùng được **Dữ liệu giả lập**.
- **Thị trường:** ghim mã lưu trong trình duyệt, lọc mã tăng/giảm, đổi chỉ số biểu đồ và xuất lịch sử đang xem.
- **Bảng chi tiết:** nhấp một mã hoặc một điểm trên biểu đồ để xem hồ sơ và dữ liệu phiên. Khi đặt tiêu điểm vào biểu đồ, dùng phím mũi tên để duyệt và `Enter` để chọn. Dùng nút bảng chi tiết ở thanh trên hoặc `Esc` để đóng bảng.
- **Danh mục / Độ nhạy:** dùng vị thế mẫu (số lượng chỉ để minh họa), so sánh ngày thanh lý ở 10–40% ADV, rồi mở chi phí theo từng quy mô.
- **Kiểm chứng / Phương pháp:** đổi cửa sổ và độ tin cậy, xem từng phiên vượt ngưỡng hoặc tìm công thức và nguồn dữ liệu.

Dữ liệu mẫu dùng các mã giả `AAA`–`FFF`; kết quả chỉ dùng để minh họa giao diện và cách tính. Nếu thiếu `data_sample/daily_ohlc.csv`, chạy `python demo_data.py` rồi mở lại trang. Để dừng ứng dụng, nhấn `Ctrl+C` trong terminal đang chạy `serve.py`.

## 3. Chạy với dữ liệu thật từ SSI

### Bước 1: Cấu hình thông tin xác thực

Vào [SSI Developers](https://developers.ssi.com.vn), mở **Quản lý API Key** và tạo **API Key** cùng **API Secret**. Luồng tải dữ liệu thị trường không cần OTP hay Private Key.

Nếu chưa có `.env`, sao chép `.env.example` thành `.env` trong thư mục dự án:

```bash
cp .env.example .env
```

Trên PowerShell, dùng `Copy-Item .env.example .env`. Nếu `.env` đã tồn tại, mở tệp đó để chỉnh sửa thay vì ghi đè.

Điền cấu hình theo mẫu dưới đây. Mã nguồn yêu cầu cả key lẫn secret; `SSI_CLIENT_ID` không thay thế cho `SSI_API_SECRET`.

```dotenv
SSI_API_KEY=thay_bang_api_key_cua_ban
SSI_API_SECRET=thay_bang_api_secret_cua_ban
SSI_CLIENT_ID=
SSI_RATE_LIMIT=5
```

`SSI_CLIENT_ID` có thể để trống trong cấu hình của dự án. `SSI_RATE_LIMIT` là giới hạn số yêu cầu mỗi giây, mặc định là `5`. Không đặt khoảng trắng quanh dấu `=` và không đưa `.env` lên GitHub.

### Bước 2: Tải lịch sử giao dịch

Kích hoạt môi trường trước khi tải dữ liệu (xem [mục kích hoạt `.venv`](#kích-hoạt-môi-trường-ảo)):

```bash
# macOS / Linux
source .venv/bin/activate
```

```powershell
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
```

Dấu nhắc phải có `(.venv)`. Nếu chưa kích hoạt, thay `python` bằng `.venv/bin/python` (macOS/Linux) hoặc `.\.venv\Scripts\python.exe` (Windows).

Thử tải một mã vào thư mục riêng để kiểm tra xác thực mà không ghi đè dữ liệu ứng dụng đang dùng:

```bash
python fetch_history.py --symbols HPG --days 60 --out data_ssi_test
```

Nếu lệnh báo xác thực thành công và tải được các phiên của `HPG`, tải cả rổ VN30 vào thư mục mặc định:

```bash
python fetch_history.py --index VN30 --days 400
```

`--days` tính theo **ngày lịch**, không phải số phiên giao dịch. Để tải danh sách mã tự chọn, dùng `--symbols HPG,VCB,FPT,ACB`; `--symbols` được ưu tiên hơn `--index`. Xem thêm tùy chọn bằng `python fetch_history.py --help`.

Sau khi tải, kiểm tra dòng **`Ma loi`** cuối lệnh và các tệp trong `data_ssi/`:

| Tệp | Nội dung |
| --- | --- |
| `daily_ohlc.csv` | Nến ngày theo mã, gồm giá mở cửa, cao nhất, thấp nhất, đóng cửa và khối lượng. Đây là tệp bắt buộc. |
| `daily_summary.csv` | Bản tổng hợp giao dịch ngày, hỗ trợ đối chiếu giá và biến động. Có thể bỏ qua khi tải bằng `--skip-summary`. |

Chạy lại lệnh để cập nhật dữ liệu. Tệp CSV được ghi lại, không nối thêm; tránh chạy thử một mã vào `data_ssi/` nếu muốn giữ dữ liệu cả rổ. `--skip-summary` không xóa tệp tổng hợp đã có từ lần tải trước.

### Bước 3: Mở giao diện và lập danh mục

```bash
python serve.py
```

Mở **http://localhost:8765** và chọn **SSI · CSV** ở bộ chọn **Nguồn** trên thanh trên. Nếu ứng dụng đang chạy, có thể tải dữ liệu ở terminal khác rồi tải lại trang để cập nhật nguồn SSI. Kiểm tra nhãn nguồn, số mã và ngày mới nhất ở đầu trang; đây là dữ liệu đã tải, không phải dữ liệu thời gian thực.

Mở **Danh mục** từ thanh điều hướng, chọn mã có trong dữ liệu, nhập số cổ phiếu nguyên dương và thêm hoặc xóa vị thế khi cần. Chọn tỷ lệ tham gia, độ tin cậy VaR và giả định chi phí trong biểu mẫu, rồi bấm **Tính danh mục** để cập nhật kết quả. Nếu nhập trùng mã, số cổ phiếu được cộng lại trước khi tính; nếu thiếu dữ liệu của bất kỳ mã nào, ứng dụng không hiển thị tổng danh mục. Ví dụ, **20% ADV** nghĩa là mô hình giả định mỗi phiên có thể thanh lý tối đa 20% khối lượng giao dịch bình quân ngày của mã.

Trong **Độ nhạy quy mô**, chọn mã và thay giả định rồi bấm **Áp dụng** để tính lại.

| Chế độ xem | Dùng để |
| --- | --- |
| **Thị trường** | So sánh chỉ báo theo mã và xuất bảng CSV. |
| **Danh mục** | Xem số ngày thanh lý, chi phí ước tính, VaR và LVaR của danh mục. |
| **Độ nhạy quy mô** | Xem kết quả thay đổi ra sao khi tăng hoặc giảm quy mô vị thế. |
| **Kiểm chứng** | Xem đối chiếu chỉ báo và kiểm định VaR trên dữ liệu lịch sử. |
| **Phương pháp** | Đọc công thức, giả định và giới hạn của mô hình. |

## 4. Chạy bằng dòng lệnh

In các chỉ báo và kết quả kiểm định từ dữ liệu mẫu hoặc dữ liệu SSI đã tải:

```bash
python liquidity.py data_sample/daily_ohlc.csv
python liquidity.py
```

Nếu không truyền đường dẫn, `liquidity.py` đọc `data_ssi/daily_ohlc.csv`. Dòng lệnh không tự sinh dữ liệu mẫu; nếu thiếu tệp mẫu, chạy `python demo_data.py` trước.

Để in thêm báo cáo danh mục, dùng `--portfolio`:

```bash
python liquidity.py --portfolio portfolio_sample.csv --confidence 0.95 --participation 0.20 --impact-y 0.5
```

CSV phải có hai cột `symbol,shares`, lần lượt là mã và số cổ phiếu. Ví dụ:

```csv
symbol,shares
HPG,2000000
VCB,300000
```

Kiểm tra tất cả mã trong CSV đều có dữ liệu trước khi đọc kết quả. Tệp `portfolio_sample.csv` dùng mã cổ phiếu thật, không khớp với các mã giả trong `data_sample/`. Tham số CLI nhận tỷ lệ dạng thập phân: `0.95` là độ tin cậy 95%, `0.20` là mức tham gia 20% ADV. `--impact-y` là hệ số giả định cho mô hình tác động giá.

Chạy kiểm thử, không cần thông tin xác thực SSI:

```bash
python -m pytest -q
```

## 5. Xử lý lỗi thường gặp

| Triệu chứng | Cách xử lý |
| --- | --- |
| `No module named ssi_sdk` | Làm theo [hướng dẫn kiểm tra SDK ở mục 1](#nếu-gặp-modulenotfounderror-no-module-named-ssi_sdk). Cài thư viện và chạy `fetch_history.py` bằng cùng Python trong `.venv`. |
| `zsh: command not found: fetch_history.py` | `fetch_history.py` là tệp Python, không phải lệnh hệ thống. Kích hoạt `.venv` rồi chạy `python fetch_history.py ...`, hoặc dùng `.venv/bin/python fetch_history.py ...`. |
| `Thieu SSI_API_KEY / SSI_API_SECRET trong .env` | Kiểm tra tệp thực sự có tên `.env`, nằm cạnh `ssi_data.py`, và cả hai giá trị đều đã được điền. |
| SSI không xác thực được hoặc tải lỗi | Kiểm tra kết nối mạng và cặp API Key / API Secret. Thử lại với một mã trước khi tải cả rổ; nếu gặp lỗi giới hạn yêu cầu, thử giảm `SSI_RATE_LIMIT`. |
| Mở `localhost:8501` vẫn thấy giao diện cũ | Đây là Streamlit. Chạy `python serve.py` trong thư mục vừa giải nén, rồi mở **http://localhost:8765** để dùng Terminal pastel. |
| Chạy bản ZIP mới nhưng `localhost:8765` vẫn hiện bản trước | Dừng tiến trình `serve.py` cũ bằng `Ctrl+C` tại terminal đã chạy nó, rồi chạy lại từ thư mục mới; hoặc dùng `python serve.py --port 8766` và mở **http://localhost:8766**. |
| Giao diện báo **Chưa có dữ liệu** | Chạy từ thư mục chứa `serve.py`. Với nguồn SSI, kiểm tra `data_ssi/daily_ohlc.csv` đã được tạo; dữ liệu tải bằng `--out data_ssi_test` không tự hiện trong giao diện. Với nguồn mẫu, chạy `python demo_data.py` nếu thiếu tệp CSV. |
| Thiếu chỉ báo hoặc không đủ dữ liệu kiểm định | Thử tải lịch sử dài hơn, kiểm tra mã có nằm trong dữ liệu và xem dòng `Ma loi` sau khi tải. |
| Cổng `8765` đang được ứng dụng khác dùng | Chạy `python serve.py --port 8766` rồi mở **http://localhost:8766**. |

## Tệp chính

| Tệp | Vai trò |
| --- | --- |
| `serve.py`, `terminal/` | **Giao diện Terminal pastel hiện tại** và API phân tích cục bộ, chạy bằng `python serve.py` tại cổng `8765`. |
| `app.py` | Giao diện Streamlit cũ, chạy độc lập tại cổng `8501`. |
| `fetch_history.py`, `ssi_data.py` | Tải và chuẩn hóa dữ liệu ngày qua SDK `ssi-sdk`. |
| `liquidity.py` | Tính ADV, Amihud, spread, thời gian thanh lý, VaR, LVaR và kiểm định Kupiec. |
| `demo_data.py`, `portfolio_sample.csv` | Bộ sinh dữ liệu giả lập và danh mục cổ phiếu mẫu cho dòng lệnh. |
| `test_liquidity.py`, `test_ssi_data.py`, `test_terminal.py` | Kiểm thử chỉ báo, lớp dữ liệu và API phân tích Terminal. |
