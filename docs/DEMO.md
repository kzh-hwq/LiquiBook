# Demo LiquiBook: từ dữ liệu SSI đến phân tích danh mục

## 1. Xác minh luồng tải

```bash
python fetch_history.py --symbols HPG --days 60 --out data_ssi_test
```

Lần chạy 30/11/2026: xác thực thành công, 42 phiên, `daily_ohlc.csv` và `daily_summary.csv` đều có 42 dòng, không có mã lỗi. Mốc bắt đầu/kết thúc yêu cầu là 01/10/2026–30/11/2026. Tệp thử này không dùng để tính các kết quả VN30 ở phần sau.

## 2. Xem giao diện với bản dữ liệu đã lưu

```bash
python fetch_history.py --index VN30 --days 400
python -m streamlit run app.py
```

Video dùng bản CSV VN30 đã lưu đến **27/11/2026**, không phải dữ liệu theo thời gian thực. Chọn **Dữ liệu SSI**, xem số mã và ngày cuối trên tab **Thị trường**, rồi chuyển sang **Danh mục**. Vị thế mặc định là danh mục thử sức chịu đựng quy mô, không phải danh mục thật.

| Mã | Số cổ phiếu mặc định ở ảnh/video |
| --- | ---: |
| ACB | 8.155.400 |
| BID | 12.063.200 |
| BSR | 43.766.000 |

Giữ ADV 20 phiên, VaR 95%, Corwin–Schultz, `k = 0`, `Y = 0,5`. Đổi tỷ lệ tham gia từ **20%** xuống **10% ADV**: BSR vẫn là mã thanh lý lâu nhất, từ **30** lên **60 phiên**; LVaR đa dạng hóa từ **235,987** lên **326,283 tỷ đồng**. Đây là ứng xử của mô hình với vị thế giả định lớn, không phải dự báo kết quả giao dịch.

## 3. Tái lập ca bốn mã trong báo cáo

```bash
python liquidity.py --portfolio portfolio_sample.csv --participation 0.20
python liquidity.py --portfolio portfolio_sample.csv --participation 0.10
python -m pytest -q
```

Ca bốn mã có vị thế nhỏ hơn ca mặc định của giao diện. Với bộ dữ liệu đến 27/11/2026, ACB cần 0,92 phiên tại 20% ADV hoặc 1,84 phiên tại 10%. Xem cột `lvar_div` ở dòng `TONG` để lấy LVaR đa dạng hóa. Tải ở ngày khác sẽ làm bộ số thay đổi.

Để chấm thử không cần khóa: chạy Streamlit, chọn **Dữ liệu mẫu (ngẫu nhiên)** rồi nhập các mã giả có trong app. Không dùng kết quả giả lập như bằng chứng tài chính.
