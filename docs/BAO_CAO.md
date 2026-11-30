# LiquiBook: Đo rủi ro thanh khoản danh mục cổ phiếu Việt Nam

**Báo cáo đồ án cuối kỳ · Gói phần mềm ứng dụng cho tài chính 1**<br>
Trường Đại học Kinh tế – Luật · Khoa Tài chính Ngân hàng<br>
Học kỳ 1, năm học 2026–2027<br>
**Sinh viên:** [Điền họ và tên] · **MSSV:** [Điền MSSV] · **Mã lớp:** [Điền mã lớp]

## 1. Tóm tắt điều hành

Giá trị danh mục tính theo giá đóng cửa chưa cho biết người nắm giữ có thể bán hết trong bao lâu. Nếu vị thế lớn so với khối lượng khớp bình quân, việc bán có thể kéo dài qua nhiều phiên. Nhà đầu tư phải chịu cả rủi ro giá trong thời gian đó và chi phí thực hiện giao dịch.

LiquiBook là nguyên mẫu Streamlit dành cho nhà đầu tư cá nhân quản lý danh mục cổ phiếu Việt Nam. Sản phẩm dùng SSI API làm nguồn dữ liệu thị trường chính. Người dùng nhập số cổ phiếu, chọn tỷ lệ tham gia và mức tin cậy, sau đó xem số ngày thanh lý, chi phí spread, tác động giá và VaR điều chỉnh thanh khoản (LVaR). Ứng dụng không kết nối tài khoản giao dịch và không đặt lệnh.

Một lần tải kiểm chứng trực tiếp từ SSI lấy được 42 phiên của HPG. Phân tích danh mục sử dụng bản dữ liệu 30 mã đã lưu đến 27/11/2026. Với danh mục bốn mã minh họa, giới hạn 10% ADV cần tối đa 1,84 phiên và LVaR đa dạng hóa khoảng 3,139 tỷ đồng. Tăng lên 20% ADV đưa thời gian xuống 0,92 phiên và LVaR xuống 3,081 tỷ đồng trong kịch bản này. Chi phí tác động giá lại tăng; kết quả là phân tích độ nhạy theo giả định, không phải lịch thanh lý tối ưu.

## 2. Vấn đề và nhu cầu người dùng

Người dùng mục tiêu đã biết mình nắm bao nhiêu cổ phiếu, nhưng cần chuyển câu hỏi “có thanh khoản không?” thành một quyết định cụ thể: ở giới hạn bán nhất định, mã nào sẽ giữ danh mục lại lâu nhất? Một mã giao dịch nhiều vẫn có thể khó thanh lý nếu vị thế tương đối lớn. Vì vậy, chỉ nhìn khối lượng thị trường hoặc chỉ xếp hạng Amihud không đủ.

LiquiBook cho phép tách ba yếu tố: quy mô vị thế so với khối lượng thị trường, mức dao động giá trong thời gian thoát vị thế, và chi phí thanh lý giả định. Người dùng có thể thay đổi quy mô hoặc tỷ lệ tham gia mà không phải đặt lệnh. Chương trình không dự báo giá, không tối ưu lịch bán và không đề xuất mua/bán từng mã.

## 3. Kiến trúc và dữ liệu SSI

**Sơ đồ kiến trúc:**

SSI API → `ssi_data.py` (SDK và chuẩn hóa ngày) → `fetch_history.py` (lưu CSV) → `liquidity.py` (làm sạch, chỉ báo, phân tích) → `app.py` (giao diện Streamlit) → người dùng.

Tác vụ tải dữ liệu và giao diện chạy riêng. Giao diện đọc bản CSV đã lưu, không gọi SSI mỗi lần người dùng thay đổi tham số. CLI dùng cùng lớp tính toán với giao diện. Nhánh dữ liệu giả lập được tách thư mục, có nhãn riêng và không dùng để lập kết quả tài chính trong báo cáo.

| Thao tác SDK | Dữ liệu và mục đích |
| --- | --- |
| `get_securities_info_by_index` | Lấy tập mã theo chỉ số để xác định phạm vi thu thập. Không coi tập mã tải hiện tại là lịch sử thành phần VN30. |
| `get_ohlc_all` với `DAY_1` | Lấy nến ngày để tính giá trị vị thế, lợi suất, ADV, Amihud và spread. |
| `get_securities_summary_historical` | Lấy tổng hợp ngày để đối chiếu giá đóng cửa và biến động với nến ngày. |

| Trường tiêu biểu | Ý nghĩa và cách dùng |
| --- | --- |
| `symbol`, `trading_date` | Khóa theo mã và ngày giao dịch. Kiểm tra trùng khóa và ngày trống khi đối soát. |
| `close_price` | Giá đóng cửa, dùng để định giá vị thế và tính lợi suất. |
| `high_price`, `low_price` | Giá cao nhất và thấp nhất, đầu vào của ước lượng spread. |
| `volume`, `value` | Khối lượng và giá trị giao dịch; dùng cho ADV và Amihud. Kiểm tra đơn vị giá trị so với khối lượng nhân giá. |
| `price_change_percent` | Biến động chính thức trong bản tổng hợp; dùng để đối chiếu chuỗi nến khi có dữ liệu. |

`datefmt.py` chuẩn hóa ngày đọc từ SDK. Dữ liệu nến theo **ngày giao dịch Việt Nam**, không có giờ giao dịch để chuyển múi giờ. Mô-đun phân tích bỏ nến thiếu ngày hoặc giá đóng cửa; bản tổng hợp được loại trùng theo mã và ngày trước khi ghép. Kiểm tra bản dữ liệu dùng trong báo cáo không thấy khóa trùng ở nến ngày, nhưng pipeline hiện chưa tự xử lý đầy đủ mọi trường hợp trùng ở nến. Lệnh tải báo lỗi theo mã; giao diện có trạng thái thiếu hoặc không đọc được tệp. Không có giám sát kết nối realtime.

## 4. Phương pháp tài chính

**Khả năng thanh lý.** ADV là khối lượng bình quân trong cửa sổ, mặc định 20 phiên. Với số cổ phiếu `Q` và tỷ lệ tham gia `p`, số ngày thanh lý ước tính là `Q / (p × ADV)`. Kết quả giữ phần lẻ để dễ so sánh. Nếu các mã được thanh lý song song, thời gian danh mục được xấp xỉ bằng giá trị lớn nhất trong số các vị thế. Mô hình không giả định có thể bán chắc chắn ở khối lượng, giá hoặc tốc độ đó.

**Thước đo thị trường.** Amihud lấy trung bình tỷ số giữa độ lớn lợi suất và giá trị giao dịch; ứng dụng hiển thị theo điểm cơ bản trên tỷ đồng. Corwin–Schultz ước lượng spread từ biên độ cao–thấp của hai phiên. Abdi–Ranaldo dùng thêm giá đóng cửa để đối chiếu. Phương án một bước giá theo biểu giá HOSE là một kịch bản chi phí thấp, không phải quan sát spread thực hay dải tin cậy thống kê.

**VaR và chi phí.** Với giá trị vị thế `V`, độ biến động ngày `σ` và chân trời `h = max(1, DTL)`, VaR chuẩn theo mã là `z × σ × √h × V`. VaR danh mục được trình bày dưới dạng cộng gộp, đa dạng hóa theo tương quan và mô phỏng lịch sử chuẩn hóa. Thành phần spread gần đúng bằng nửa spread nhân giá trị vị thế khi hệ số thận trọng `k = 0`; chi phí tác động giá dùng `Y × σ × √p × V`. LVaR trong sản phẩm là VaR cộng hai chi phí này, không phải mức lỗ tối đa hay một phân vị đã được kiểm chứng của toàn bộ chi phí thanh lý.

**Ngưỡng và giả định.** Tỷ lệ 10% và 20% là kịch bản vận hành để so sánh, không phải khuyến nghị thực hiện. Các ngưỡng phân nhóm theo số ngày thanh lý là quy ước mô tả; chúng không được hiệu chuẩn để dự báo thiệt hại. Hệ số `Y = 0,5` là giả định minh họa, chưa ước lượng từ dữ liệu lệnh Việt Nam.

## 5. Sản phẩm và quy trình sử dụng

Tab **Thị trường** hiển thị bảng theo mã và biểu đồ so sánh các thước đo thanh khoản. Người dùng có thể chọn nguồn, xem ngày giao dịch mới nhất và xuất bảng chỉ báo. Tab **Danh mục** cho phép sửa số cổ phiếu, sau đó hiển thị giá trị, ngày thanh lý tối đa, VaR, hai loại chi phí và LVaR. Hai biểu đồ trong tab giúp xác định vị thế chậm nhất và phân tách các thành phần rủi ro theo mã.

Tab **Độ nhạy quy mô** thay đổi kích thước của một vị thế tính theo ADV. Tab **Kiểm chứng** trình bày đối chiếu thước đo và kiểm định VaR. Tab **Giải thích** ghi công thức, giả định và giới hạn.

Khi nhập cùng mã ở nhiều dòng, chương trình gộp số cổ phiếu trước khi tính. Nếu có mã không nằm trong dữ liệu hiện có, giao diện cảnh báo và không trình bày tổng; CLI vẫn có thể in từng mã hợp lệ nhưng không in dòng tổng. Mục đích là tránh nhầm kết quả của một phần danh mục với kết quả toàn bộ danh mục.

## 6. Kiểm thử và kết quả

| Kiểm tra | Kết quả quan sát |
| --- | --- |
| Tải thử HPG qua SSI ngày 30/11/2026 với khoảng lùi 60 ngày lịch | Xác thực thành công; tạo hai CSV, mỗi tệp 42 dòng; không có mã lỗi. Tệp thử đặt riêng, không ghi đè bộ dữ liệu phân tích. |
| Kiểm tra bản VN30 đã lưu | 30 mã; từ 27/10/2025 đến 27/11/2026; 8.125 dòng trong mỗi tệp; không có ngày trống hoặc khóa mã–ngày trùng. |
| Đối chiếu biến động giá | Giá nến khớp biến động chính thức ở 99,70% các dòng có thể đối chiếu theo quy tắc của mô hình; 24 dòng lệch được đánh dấu. Mức khớp không xác nhận spread ước lượng. |
| Kiểm thử tự động | 58 kiểm thử đạt với `ssi-sdk` 3.3.2; gồm công thức, xử lý dữ liệu tham chiếu, và hai ca hồi quy danh mục. |
| Backtest Kupiec, VaR chuẩn một phiên, độ tin cậy 95% | 30 mã, 6.271 quan sát mã–phiên; tỷ lệ vượt trung bình giữa các mã là 4,69%, so với mức kỳ vọng 5%. Có 29/30 mã không bị bác bỏ ở ngưỡng 5%. |

Backtest lấy độ biến động từ 60 quan sát hợp lệ trước quan sát đang kiểm tra. Kết quả trên đo tần suất vượt VaR một phiên theo mã, không kiểm tra trực tiếp VaR nhiều ngày, chi phí bán hoặc LVaR của danh mục. “Không bác bỏ” không có nghĩa là mô hình đúng.

**Ca phân tích bốn mã.** Dùng `portfolio_sample.csv`: HPG 2.000.000, VCB 300.000, FPT 500.000 và ACB 1.500.000 cổ phiếu. Cùng dữ liệu, ADV 20 phiên, VaR 95%, Corwin–Schultz, `k = 0`, `Y = 0,5`. Tổng giá trị là **106,185 tỷ đồng**.

| Tỷ lệ tham gia | Số ngày dài nhất | VaR đa dạng hóa | Chi phí spread | Chi phí tác động | LVaR đa dạng hóa |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10% ADV | 1,84 (ACB) | 2,584 tỷ | 0,259 tỷ | 0,296 tỷ | 3,139 tỷ |
| 20% ADV | 0,92 (ACB) | 2,403 tỷ | 0,259 tỷ | 0,419 tỷ | 3,081 tỷ |

Đối chiếu tính tay: ADV của ACB là 8.155.485 cổ phiếu. Tại 20%, khả năng bán giả định là 1.631.097 cổ phiếu mỗi phiên. Tỷ số `1.500.000 / 1.631.097 ≈ 0,92`. Tại 10%, mẫu số giảm một nửa nên thời gian tăng gấp đôi. Kịch bản cho thấy vì sao không nên chỉ nhìn thời gian: bán nhanh hơn đồng thời làm tăng chi phí tác động trong mô hình.

## 7. Hạn chế, bảo mật và hướng phát triển

Dữ liệu ngày không ghi nhận giá chào, độ sâu hoặc khớp lệnh nội ngày. Spread và tác động giá là ước lượng; hệ số `Y`, giả định tỷ lệ tham gia cố định và quy tắc căn bậc hai có thể không phù hợp khi thị trường căng thẳng. Tương quan quá khứ có thể thay đổi. Sự kiện doanh nghiệp có thể làm gián đoạn chuỗi giá hoặc biến dạng ADV, dù chương trình đã đối chiếu biến động với bản tổng hợp.

Điểm cải thiện kỹ thuật là bổ sung nhật ký tải có thời điểm Việt Nam và trạng thái thành công một phần, kiểm tra dữ liệu trùng tự động ở đầu vào nến và lưu lại ngày chốt thành phần rổ. Về tài chính, nên thử đối chiếu spread ngày với báo giá thực tế trên một mẫu mã, và thiết kế kiểm định LVaR riêng nếu có dữ liệu thực hiện lệnh phù hợp.

Khóa SSI chỉ đặt trong `.env`; gói mã nguồn chỉ có `.env.example`. Không thu thập dữ liệu tài khoản, không gửi lệnh và không đặt khóa vào video, báo cáo hay CSV. Chương trình phục vụ học tập, không phải khuyến nghị đầu tư.

## 8. Kết luận, tái lập và tài liệu tham khảo

LiquiBook giúp chuyển dữ liệu thị trường ngày thành ba kết quả có thể giải thích: thời gian ước tính để thanh lý, chi phí thực hiện giả định và rủi ro giá. Ca kiểm chứng cho thấy việc tăng tỷ lệ tham gia rút ngắn thời gian nhưng không làm tất cả thành phần chi phí giảm; người dùng cần xem chúng cùng nhau.

**Tái lập.** Xem `README.md` và `docs/DEMO.md`. Hai CSV dùng để phân tích là các bản tải SSI cục bộ; không đóng gói dữ liệu SSI thô trong ZIP. Người chấm có thể tải lại bằng SSI với quyền truy cập phù hợp hoặc dùng `data_sample/` để chạy không cần khóa. Do khoảng ngày tải tính lùi từ ngày thực thi, lần tải mới có thể tạo kết quả khác.

1. SSI Securities. [SSI Developers](https://developers.ssi.com.vn/) và [SSI Python SDK](https://pypi.org/project/ssi-sdk/).
2. Amihud, Y. (2002). “Illiquidity and stock returns: cross-section and time-series effects.” *Journal of Financial Markets*, 5(1), 31–56.
3. Corwin, S. A., & Schultz, P. (2012). “A simple way to estimate bid-ask spreads from daily high and low prices.” *Journal of Finance*, 67(2), 719–760.
4. Abdi, F., & Ranaldo, A. (2017). “A simple estimation of bid-ask spreads from daily close, high, and low prices.” *Review of Financial Studies*, 30(12), 4437–4480.
5. Kupiec, P. H. (1995). “Techniques for verifying the accuracy of risk measurement models.” *Journal of Derivatives*, 3(2), 73–84.
