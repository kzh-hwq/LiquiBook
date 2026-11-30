# LiquiBook

LiquiBook phân tích **rủi ro thanh khoản của danh mục cổ phiếu Việt Nam**: cần bao nhiêu phiên để thoát vị thế, chi phí thanh lý ước tính là bao nhiêu và chi phí đó ảnh hưởng thế nào đến VaR. Ứng dụng dùng dữ liệu theo ngày từ SSI hoặc dữ liệu giả lập để chạy thử.

> Đây là đồ án cá nhân cuối kỳ môn Gói phần mềm ứng dụng cho tài chính 1, không phải khuyến nghị đầu tư. Chương trình không gửi lệnh giao dịch.

## 1. Cài đặt

Chuẩn bị **Python 3.10 trở lên** và kết nối Internet để cài thư viện. Nếu đã có mã nguồn, mở terminal tại thư mục chứa `app.py` và `requirements.txt`. Nếu chưa có, tải ZIP từ [GitHub](https://github.com/kzh-hwq/LiquiBook) rồi giải nén, hoặc dùng Git:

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

Các lệnh bên dưới dùng `python` sau khi đã kích hoạt `.venv`. Khi mở terminal mới, hãy quay lại thư mục dự án và kích hoạt lại môi trường. Nếu PowerShell chặn `Activate.ps1`, có thể dùng `.\.venv\Scripts\python.exe` thay cho `python` trong các lệnh mà không cần kích hoạt.

## 2. Chạy thử với dữ liệu mẫu (không cần tài khoản SSI)

**Giao diện Terminal** (HTML/CSS/JavaScript, không cần Node.js):

```bash
python serve.py
```

Trình duyệt mặc định sẽ tự mở <http://localhost:8765>, kể cả khi LiquiBook đã chạy sẵn. Dùng `python serve.py --no-browser` nếu không muốn tự mở. Terminal ưu tiên bản SSI đã lưu, hoặc dùng dữ liệu mẫu nếu chưa có bản SSI. Có thể đổi nguồn ở thanh trên, tìm/sắp xếp mã, xem lịch sử giá, chỉnh danh mục và chạy kịch bản độ nhạy. Nút đọc lại chỉ nạp CSV, không gọi SSI. Nếu cổng đang được ứng dụng khác dùng, chạy `python serve.py --port 8766`. Server chỉ lắng nghe trên máy cục bộ.

- **SSI · Ngân hàng** và **SSI · Đa ngành** lọc các mã có trong cùng bản lưu SSI cục bộ, không tạo giá giả và không điền dữ liệu cho mã thiếu. Nếu chưa có CSV SSI, chỉ dùng được **Dữ liệu giả lập**.
- **Thị trường:** ghim mã lưu trong trình duyệt, lọc mã tăng/giảm, đổi chỉ số biểu đồ và xuất lịch sử đang xem.
- **Bảng chi tiết:** nhấp một mã hoặc một điểm trên biểu đồ để xem hồ sơ và dữ liệu phiên. Khi đặt tiêu điểm vào biểu đồ, dùng phím mũi tên để duyệt và `Enter` để chọn. Dùng nút bảng chi tiết ở thanh trên hoặc `Esc` để đóng bảng.
- **Danh mục / Độ nhạy:** dùng vị thế mẫu (số lượng chỉ để minh họa), so sánh ngày thanh lý ở 10–40% ADV, rồi mở chi phí theo từng quy mô.
- **Kiểm chứng / Phương pháp:** đổi cửa sổ và độ tin cậy, xem từng phiên vượt ngưỡng hoặc tìm công thức và nguồn dữ liệu.

**Giao diện Streamlit** (vẫn dùng độc lập):

```bash
python -m streamlit run app.py
```

1. Mở địa chỉ **Local URL** hiện trong terminal (thường là <http://localhost:8501>) nếu trình duyệt không tự mở.
2. Ở mục **Nguồn dữ liệu** trên thanh bên, chọn **Dữ liệu mẫu (ngẫu nhiên)**. Nếu chưa có `data_ssi/daily_ohlc.csv`, ứng dụng sẽ chọn nguồn này mặc định. Nếu thiếu `data_sample/daily_ohlc.csv`, ứng dụng sẽ tự sinh tệp.
3. Vào tab **Thị trường** để xem các chỉ báo, hoặc tab **Danh mục** để sửa số cổ phiếu và xem kết quả thay đổi.

Dữ liệu mẫu dùng các mã giả `AAA`–`FFF`; kết quả chỉ dùng để minh họa giao diện và cách tính. Để dừng ứng dụng, nhấn `Ctrl+C` trong terminal.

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

Thử tải một mã vào thư mục riêng để kiểm tra xác thực mà không ghi đè dữ liệu Streamlit đang dùng:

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
python -m streamlit run app.py
```

Chọn **Dữ liệu SSI (data_ssi/)** ở thanh bên. Nếu ứng dụng đang chạy, có thể tải dữ liệu ở terminal khác rồi quay lại trang để chọn nguồn SSI. Kiểm tra nhãn nguồn, số mã và ngày mới nhất ở đầu trang; đây là dữ liệu đã tải, không phải dữ liệu thời gian thực.

Trong tab **Danh mục**, sửa trực tiếp bảng: chọn mã có trong dữ liệu, nhập số cổ phiếu lớn hơn 0 và thêm hoặc xóa dòng khi cần. Nếu nhập trùng mã, số cổ phiếu được cộng lại trước khi tính; nếu thiếu dữ liệu của bất kỳ mã nào, ứng dụng không hiển thị tổng danh mục. Ở thanh bên, có thể đổi cửa sổ chỉ báo, tỷ lệ tham gia thanh lý và độ tin cậy VaR. Ví dụ, **20% ADV** nghĩa là mô hình giả định mỗi phiên có thể thanh lý tối đa 20% khối lượng giao dịch bình quân ngày của mã.

Mở **Giả định chi phí** trên thanh bên để đổi cách ước lượng spread và hệ số tác động giá.

| Tab | Dùng để |
| --- | --- |
| **Thị trường** | So sánh chỉ báo theo mã và xuất bảng CSV. |
| **Danh mục** | Xem số ngày thanh lý, chi phí ước tính, VaR và LVaR của danh mục. |
| **Độ nhạy quy mô** | Xem kết quả thay đổi ra sao khi tăng hoặc giảm quy mô vị thế. |
| **Kiểm chứng** | Xem đối chiếu chỉ báo và kiểm định VaR trên dữ liệu lịch sử. |
| **Giải thích** | Đọc công thức, giả định và giới hạn của mô hình. |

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
| `No module named streamlit` hoặc `No module named ssi_sdk` | Terminal đang dùng Python chưa cài thư viện. Kích hoạt `.venv` rồi chạy lại `python -m pip install -r requirements.txt`. Trên macOS/Linux, cũng có thể dùng trực tiếp `.venv/bin/python fetch_history.py --help` để kiểm tra lệnh và `.venv/bin/python -c "import ssi_sdk"` để kiểm tra SDK. |
| `Thieu SSI_API_KEY / SSI_API_SECRET trong .env` | Kiểm tra tệp thực sự có tên `.env`, nằm cạnh `ssi_data.py`, và cả hai giá trị đều đã được điền. |
| SSI không xác thực được hoặc tải lỗi | Kiểm tra kết nối mạng và cặp API Key / API Secret. Thử lại với một mã trước khi tải cả rổ; nếu gặp lỗi giới hạn yêu cầu, thử giảm `SSI_RATE_LIMIT`. |
| Giao diện báo **Chưa có dữ liệu** | Chạy từ thư mục chứa `app.py`. Với nguồn SSI, kiểm tra `data_ssi/daily_ohlc.csv` đã được tạo; dữ liệu tải bằng `--out data_ssi_test` không tự hiện trong giao diện. |
| Thiếu chỉ báo hoặc không đủ dữ liệu kiểm định | Thử tải lịch sử dài hơn, kiểm tra mã có nằm trong dữ liệu và xem dòng `Ma loi` sau khi tải. |
| Cổng `8501` đang được dùng | Chạy `python -m streamlit run app.py --server.port 8502` rồi mở địa chỉ in trong terminal. |

## Tệp chính

| Tệp | Vai trò |
| --- | --- |
| `app.py` | Giao diện Streamlit. |
| `serve.py`, `terminal/` | Giao diện Terminal và API phân tích cục bộ; dùng chung mô hình và CSV với Streamlit. |
| `fetch_history.py`, `ssi_data.py` | Tải và chuẩn hóa dữ liệu ngày qua SDK `ssi-sdk`. |
| `liquidity.py` | Tính ADV, Amihud, spread, thời gian thanh lý, VaR, LVaR và kiểm định Kupiec. |
| `demo_data.py`, `portfolio_sample.csv` | Bộ sinh dữ liệu giả lập và danh mục cổ phiếu mẫu cho dòng lệnh. |
| `test_liquidity.py`, `test_ssi_data.py` | Kiểm thử chỉ báo và lớp dữ liệu. |
