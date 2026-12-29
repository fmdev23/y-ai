# Đề xuất giai đoạn tiếp theo (28/12/2026)

## Kết luận

Chưa thêm tính năng, chưa huấn luyện thêm. Giai đoạn kế nên là **chốt phiên bản, rồi đo và mở rộng độ phủ cảnh báo nguy hiểm**. Quyển báo cáo tạm gác theo yêu cầu; chỉ lưu ý hạn nộp theo Kế hoạch 112 là 04–10/01/2027.

## Căn cứ

| Quan sát | Số đo hoặc nguồn |
|---|---|
| Phần lớn công việc từ Phase 6.6 đến nay chưa vào Git | HEAD `9890ca3` (27/12); hàng chục tệp sửa và hơn 50 tệp mới chỉ nằm trên một máy |
| Câu nói mới vẫn làm lọt cảnh báo | Lô 18 câu viết mới ngày 28/12: 8 câu sai, 4 câu mức P0 (L-184 đến L-191). Các đợt trước (L-070 đến L-094, L-095 đến L-146, L-147) cũng lần nào thử câu mới cũng lộ cảnh báo sót |
| Cảnh báo cơ thể chỉ dựa vào mẫu câu | `safety.py`: model đọc hiểu hiện chỉ báo được nguy cơ tâm lý (trường `risk` trong `intake.py`), không báo được cấp cứu cơ thể nói theo cách lạ |
| Bộ kiểm thử không phải thước đo độc lập | Kịch bản và test do AI soạn và đã dùng để sửa lỗi |
| Chưa ai có chuyên môn duyệt | Luật cảnh báo, `complaint_guide.json`, lớp đồng hành: `PENDING_CLINICAL_REVIEW` |
| Model ML phân loại bệnh không tham gia chat | DDXPlus `research_only` (Macro-F1 thiếu triệu chứng 0,30); hai bộ UCI không được gọi. Chat chỉ dùng model phủ định |

## Thứ tự đề xuất

### 1. Chốt phiên bản (cần bạn đồng ý)

Commit toàn bộ phần đang chạy, không kèm `.env`, `artifacts/`, `data/raw`. Đây là rủi ro lớn nhất mà tốn ít công nhất: hỏng ổ đĩa hoặc một lệnh Git nhầm là mất công việc.

### 2. Đo độ phủ cảnh báo có hệ thống

Cách nói là vô hạn, nhưng **danh sách tình huống cấp cứu là hữu hạn**. Nên đo theo danh sách đó thay vì dò từng câu:

- Lập bảng: mỗi loại cảnh báo (hiện có hơn 30) × các kiểu nói (có dấu, không dấu, miền Tây, kể cho người nhà, câu phủ định đối chứng).
- Câu thử do **người không viết luật** đặt. Khóa bộ câu, đo lần đầu rồi mới sửa; báo cáo hai số: tỷ lệ bắt đúng và tỷ lệ báo nhầm.
- Đạt khi một lô câu mới chưa từng thấy không còn sót P0.

### 3. Cho model được **thêm** cảnh báo

Thêm vào bước đọc hiểu một trường "dấu hiệu nguy hiểm" với danh sách mã cố định và trích đúng lời người bệnh, giống trường `risk` đang có. Model chỉ được thêm cảnh báo, không được gỡ; luật tại máy vẫn chạy như cũ và là phương án khi không có model. Đo bằng bộ câu ở mục 2, cả bật và tắt model, để biết nó bắt thêm bao nhiêu và báo nhầm thêm bao nhiêu. Không cần thư viện hay dịch vụ mới.

### 4. Những việc cần người thật

- Một người có chuyên môn y khoa xem danh sách cảnh báo và lời khuyên.
- 5–10 người dùng thử bằng tình huống giả lập, tự đặt câu.
- Người rà soát dữ liệu thứ hai; giảng viên xác nhận tên đề tài.

### 5. Chuẩn bị trình diễn

- Chạy trên một máy sạch từ `requirements.txt` (chưa từng làm).
- Tập trình diễn cả chế độ tắt model: hạn mức miễn phí đã từng cạn trong ngày thử.
- Nói rõ khi bảo vệ: model ML bệnh là phần nghiên cứu, chat dùng luật và cơ sở tri thức.
- Thu hồi, đổi các key từng dán vào hội thoại trước đây.

## Không nên làm lúc này

- Mở rộng ma trận 3×7 hoặc huấn luyện lại: ba bộ dữ liệu không có lời kể tiếng Việt, thêm model không làm chat hiểu người bệnh tốt hơn.
- Tách lại `app.py`: đang chạy ổn, nhiều test và đường dẫn phụ thuộc.
- Sửa M-01 đến M-03 trước khi xong mục 2: mức P2–P3.

## Ghi chú cho người làm tiếp

`rules_vie.py` còn lời khuyên có tên thuốc và liều. Web hiện chỉ lấy mã triệu chứng từ tệp này (`conversation.py`, chọn câu hỏi), không hiện lời khuyên. Nếu sau này nối phần đó ra giao diện thì phải bỏ thuốc và liều trước.

## Phạm vi đã đọc

**Đọc đầy đủ:** mã chạy web, mã mô hình và provider, giao diện JS và HTML, toàn bộ test, script, cấu hình, README, `PROJECT_STATUS.md`, tài liệu phase 6.6–8, quyển bản nháp, Kế hoạch 112.

**Chỉ đọc rút gọn hoặc kiểm bằng script:** 52 luật trong `rules_vie.py` (đọc chữ 10 luật đầu, kiểm trùng mã cho cả 52), ba tệp tri thức (đọc đầu mỗi mục), tệp dữ liệu (cấu trúc và mã băm), khoảng 100 báo cáo lịch sử kể cả phase 6.5 (lọc các dòng về việc còn dở và giới hạn), phần quy định của Quyết định 309 (không đọc các trang mẫu).

**Chưa đọc trong lượt này:** hai tệp CSS, nội dung các tệp kịch bản và fixture (được chạy qua test), ảnh minh chứng.

## Cập nhật tối 28/12: đã làm và còn lại

- Đã làm mục 1 (commit, chưa push), mục 2 (đo độ phủ) và mục 3 (model được thêm cảnh báo).
- Kết quả đo đổi hướng ưu tiên: thêm mẫu chữ không theo kịp cách nói tự do (56% trên câu mới). Nên đầu tư cho model đọc hiểu; luật tại máy giữ vai trò lưới an toàn khi model hỏng.
- Nút thắt hiện tại là hạn mức miễn phí: khi mọi nhà cung cấp trả 429 hoặc quá thời gian, chất lượng đọc hiểu giảm rõ. Cần đo lại khi còn hạn mức.
- Mục 4 (bác sĩ xem và thử với người dùng thật) chưa làm được.
