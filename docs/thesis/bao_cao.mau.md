<!-- Bản mẫu. Sửa file này rồi chạy: python -m scripts.build_thesis -->
# [CHỜ GIẢNG VIÊN XÁC NHẬN TÊN ĐỀ TÀI]

Trường Đại học Nam Cần Thơ · Trường Công nghệ số và Trí tuệ nhân tạo · Đồ án 2 chuyên ngành Công nghệ thông tin, học kỳ 1 năm học 2026–2027.

Sinh viên: [HỌ TÊN, MSSV] · Giảng viên hướng dẫn: [HỌ TÊN]

> Bản nháp kỹ thuật lập ngày 27/12/2026. Số liệu gắn với mã đang có trong thư mục làm việc (chưa commit). Chưa có thẩm định y khoa và chưa có người rà soát độc lập.

## LỜI CẢM TẠ
[Sinh viên tự viết.]

## LỜI CAM ĐOAN
[Sinh viên tự viết theo mẫu của trường. Lưu ý ghi trung thực phần mã có công cụ AI hỗ trợ.]

## DANH MỤC TỪ VIẾT TẮT
AI: trí tuệ nhân tạo · API: giao diện lập trình ứng dụng · CSDL: cơ sở dữ liệu · KB: cơ sở tri thức · ML: học máy · NLP: xử lý ngôn ngữ tự nhiên · SSE: sự kiện do máy chủ đẩy về trình duyệt · F1: trung bình điều hòa của độ chính xác dương (precision) và độ bao phủ (recall).

# CHƯƠNG 1 GIỚI THIỆU

## 1.1 Đặt vấn đề
Người bệnh thường kể triệu chứng bằng lời nói hằng ngày, có phủ định, sửa lời, nhắc người thân và dùng cách nói địa phương. Một chương trình chỉ đối sánh từ khóa dễ ghi sai dữ kiện: ghi triệu chứng của con cho cha, giữ triệu chứng đã rút lại, hoặc bỏ sót dấu hiệu cần cấp cứu. Đề tài xây dựng Y-AI, ứng dụng hội thoại tiếng Việt giúp người dùng trình bày và đối chiếu triệu chứng, ưu tiên cảnh báo an toàn và chạy được khi không có mạng.

## 1.2 Mục tiêu
Mục tiêu chung: xây dựng và đánh giá ứng dụng hội thoại tiếng Việt kết hợp luật NLP, hệ chuyên gia, cơ sở tri thức có nguồn và mô hình học máy được kiểm soát.

Mục tiêu cụ thể:
1. Ghi nhận đúng triệu chứng, phủ định, thời gian, tuổi và chủ thể qua nhiều lượt.
2. Cảnh báo dấu hiệu nguy hiểm trước mọi xử lý khác.
3. Huấn luyện 7 họ mô hình trên từng bộ trong 3 bộ dữ liệu dùng riêng, không gộp (yêu cầu tối thiểu của giảng viên: 3 bộ, 5 họ mô hình).
4. Kiểm thử tự động và kiểm thử trên trình duyệt thật.

## 1.3 Phạm vi
Ứng dụng web chạy cục bộ, tiếng Việt, nội dung y khoa hướng đến người trưởng thành. Đây là công cụ học thuật: không chẩn đoán, không kê đơn, không thay bác sĩ. Điểm của mô hình phân loại không phải xác suất mắc bệnh.

## 1.4 Phương pháp
Phát triển lặp theo phase. Mỗi lỗi được tái hiện, viết test thất bại trước, sửa, rồi chạy lại toàn bộ test, các bộ hồi quy lịch sử và trình duyệt. Mô hình được chọn theo tập validation, không theo tập test.

## 1.5 Công trình và giải pháp liên quan
Ba hướng tiếp cận thường gặp cho bài toán tiếp nhận triệu chứng:

- Cây câu hỏi cố định: dễ kiểm soát và giải thích, nhưng buộc người dùng trả lời theo biểu mẫu.
- Phân loại bằng học máy trên đặc trưng triệu chứng: nghiên cứu DDXPlus (Fansi Tchango và cộng sự, 2022) công bố bộ ca bệnh tổng hợp cho bài toán chẩn đoán phân biệt. Hướng này cần đầu vào có cấu trúc; kết quả ở Chương 4 cho thấy chất lượng giảm mạnh khi đầu vào thiếu.
- Mô hình ngôn ngữ lớn: hiểu lời nói tự nhiên tốt hơn, nhưng phụ thuộc dịch vụ, khó truy vết và có thể tạo nội dung không có nguồn.

Đề tài chọn kết hợp luật NLP, hệ chuyên gia và nội dung có nguồn làm đường chính, giữ học máy ở vai trò hỗ trợ có kiểm soát, để ứng dụng chạy offline và mọi câu trả lời y khoa truy được về tri thức đã biên soạn. Sinh viên cần bổ sung khảo sát tài liệu theo yêu cầu của giảng viên trước khi nộp; báo cáo này không nêu số liệu của hệ thống khác vì chưa đối chiếu.

# CHƯƠNG 2 CƠ SỞ LÝ LUẬN VÀ PHƯƠNG PHÁP NGHIÊN CỨU

## 2.1 Hệ chuyên gia và cơ sở tri thức
Hệ chuyên gia lưu tri thức dưới dạng luật tường minh và suy luận từ tập sự kiện người dùng cung cấp. Ưu điểm là giải thích được và kiểm thử được; nhược điểm là chỉ biết những gì đã được mô tả. Y-AI tách tri thức trả lời (`knowledge_base/patient_guidance.json`, có nguồn) khỏi mã xử lý hội thoại.

## 2.2 Xử lý tiếng Việt bằng luật
Câu được chuẩn hóa nhưng vẫn giữ vị trí ký tự gốc, để mọi dữ kiện trỏ lại được đoạn văn người dùng viết. Triệu chứng được nhận diện bằng từ điển cụm từ và biểu thức chính quy; phủ định, thời gian, chủ thể được xét theo mệnh đề. Bỏ dấu giúp đọc câu gõ không dấu nhưng làm trùng nghĩa một số cụm (ví dụ "hôn mê" và "hơn mẹ"), nên một số luật phải xét trên văn bản có dấu.

## 2.3 Học máy
Bảy họ mô hình của thư viện scikit-learn (Pedregosa và cộng sự, 2011): hồi quy logistic, Bernoulli Naive Bayes, SVM tuyến tính, rừng ngẫu nhiên, mạng nơ-ron nhiều lớp (MLP), Extra Trees và cây quyết định. MLP là đại diện mạng nơ-ron; đề tài không huấn luyện mô hình học sâu cỡ lớn.

## 2.4 Chỉ số đánh giá
Accuracy là tỷ lệ mẫu dự đoán đúng. Precision, Recall và F1 được tính cho từng lớp rồi lấy trung bình không trọng số (Macro), để lớp ít mẫu không bị lớp nhiều mẫu che khuất. "Đủ bằng chứng" là đưa toàn bộ đặc trưng của ca bệnh; "thiếu triệu chứng" là chỉ đưa một phần (tối đa 3 triệu chứng), gần với tình huống hội thoại hơn.

## 2.5 Dữ liệu
{{BANG_DU_LIEU}}

Ba bộ không được gộp: nhãn, đặc trưng và bài toán khác nhau. DDXPlus là ca bệnh tổng hợp tiếng Anh. Hai bộ UCI nhỏ; bộ Early Stage Diabetes có nhiều dòng lặp nên được chia theo nhóm đặc trưng để dòng trùng không nằm ở cả train và test.

## 2.6 Quy trình huấn luyện
Seed 42. DDXPlus: lấy mẫu người trưởng thành theo từng nhãn từ cách chia chính thức; chia validation thành hai phần (chọn tham số, hiệu chỉnh); loại khỏi test mọi mẫu trùng với các phần trước. Hai bộ UCI: kiểm tra chéo phân tầng theo nhóm, chọn tham số bằng phần validation nằm trong tập học của mỗi fold. Tiền xử lý chỉ học trên tập train.

# CHƯƠNG 3 PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

## 3.1 Yêu cầu
Yêu cầu chức năng: trò chuyện và hỏi tiếp; ghi nhận, sửa, rút lại dữ kiện; tóm tắt phiên; cảnh báo dấu hiệu nguy hiểm; làm mới phiên; xem lại sau khi tải lại trang.

Yêu cầu phi chức năng: chạy offline; không bắt buộc dịch vụ trả phí; tách dữ liệu giữa các phiên; câu trả lời y khoa có nguồn; lỗi nội bộ không lộ cho người dùng.

Bảng 3.1 Các ca sử dụng chính

| Ca sử dụng | Tác nhân | Luồng chính | Ngoại lệ |
|---|---|---|---|
| Kể triệu chứng | Người dùng | Nhập câu; hệ thống ghi dữ kiện và hỏi một câu tiếp theo | Câu không hiểu thì hỏi lại, không tự đoán |
| Sửa hoặc rút lại | Người dùng | Nói lại; dữ kiện cũ được thay | Có nhiều dữ kiện có thể sửa thì không tự chọn |
| Kể hộ người thân | Người dùng | Nhắc người thân; hệ thống không trộn vào hồ sơ người chat | Không rõ chủ thể thì hỏi lại |
| Dấu hiệu nguy hiểm | Người dùng | Hệ thống đưa cảnh báo cấp cứu trước mọi nội dung | Câu phủ định hoặc hỏi kiến thức không kích hoạt |
| Xem tóm tắt | Người dùng | Yêu cầu hoặc bấm nút tải tóm tắt | Phiên trống thì báo chưa có dữ kiện |
| Làm mới | Người dùng | Bấm nút; dữ kiện phiên bị xóa | Lượt đang xử lý dở không được ghi lại |

## 3.2 Kiến trúc

Bảng 3.2 Luồng xử lý một lượt hội thoại

| Bước | Thành phần | Việc làm |
|---|---|---|
| 1 | Trình duyệt | Gửi tin nhắn tới POST /api/chat kèm mã tab |
| 2 | app.py, storage.py | Kiểm tra yêu cầu, nạp trạng thái phiên |
| 3 | nlp.py, nlp_text.py, conversation.py | Chuẩn hóa, tách chủ thể, nhận diện triệu chứng, phủ định, thời gian, tuổi; hợp nhất dữ kiện |
| 4 | intent_router.py | Xác định ý định và nước đi hội thoại |
| 5 | safety.py | Xét cảnh báo; nếu có thì ưu tiên trước mọi nội dung khác |
| 6 | chatbot.py, Knowledge Base, response_plan.py | Chọn nội dung có nguồn, câu hỏi tiếp theo, soạn câu trả lời |
| 7 | storage.py | Ghi trạng thái có điều kiện |
| 8 | static/app.js | Nhận luồng SSE, cập nhật khung chat và thanh bên |

Model khẳng định/phủ định (`assertion_ml.joblib`) hỗ trợ bước NLP. Model DDXPlus được nạp để kiểm tra nhưng ở trạng thái `research_only`: không xếp hạng bệnh trong câu trả lời. Model của hai bộ UCI không được chat gọi. Các dịch vụ mô hình ngôn ngữ bên ngoài là tùy chọn và mặc định tắt; chúng không quyết định chẩn đoán.

## 3.3 Thiết kế CSDL
SQLite gồm hai bảng:

| Bảng | Cột | Ý nghĩa |
|---|---|---|
| sessions | id (khóa chính), data (JSON), expires | Trạng thái một phiên: dữ kiện, tin nhắn, cờ an toàn; hết hạn sau 2 giờ |
| local_settings | key (khóa chính), value | Khóa ký cookie sinh tại máy |

Ghi theo điều kiện (`save_if_current`) để hai yêu cầu đồng thời không ghi đè nhau. Làm mới phiên để lại dấu `_reset` nhằm từ chối lượt ghi đang dở.

Cột `data` của bảng sessions chứa một đối tượng JSON; các trường chính:

| Trường | Ý nghĩa |
|---|---|
| confirmed_symptoms | Triệu chứng đang có |
| denied_symptoms | Triệu chứng người dùng phủ định |
| resolved_symptoms | Triệu chứng đã hết |
| unknown_symptoms | Triệu chứng người dùng chưa rõ |
| facts | Trạng thái chi tiết từng triệu chứng: thời gian, vị trí, tần suất |
| profile | Tuổi và thông tin người dùng tự khai |
| pending_question | Câu đang chờ trả lời, dùng để hiểu câu trả lời ngắn |
| reported_conditions | Bệnh người dùng tự báo, không phải chẩn đoán của hệ thống |
| messages | Lịch sử tin nhắn để khôi phục sau khi tải lại trang |
| turn_count | Số lượt |

## 3.4 Giao diện
Một trang hội thoại (`templates/index.html`, `static/app.js`) gồm khung tin nhắn, ô nhập, thanh bên hiển thị dữ kiện đang có, đã phủ định, đã hết và chưa rõ, nút tải tóm tắt và nút làm mới. Trên màn hình hẹp thanh bên thu gọn.

| Đường dẫn | Chức năng |
|---|---|
| GET / | Trang hội thoại |
| POST /api/chat | Gửi tin nhắn, nhận phản hồi dạng luồng |
| POST /api/reset | Làm mới phiên |
| GET /api/case | Lấy lại dữ kiện và tin nhắn của phiên |
| GET /api/status, GET /api/providers/status | Trạng thái hệ thống |

Mỗi tab có mã riêng (`X-YAI-Tab`), yêu cầu ghi được kiểm tra Origin và giới hạn 60 lượt mỗi phút.

## 3.5 NLP hội thoại tiếng Việt
- Cách nói thường ngày và miền Tây: "ngộp thở", "Tào Tháo rượt", "ê ẩm toàn thân", "hổng ngủ được".
- Phủ định và rút lại: "À nhầm, tôi không buồn nôn" xóa dữ kiện đã ghi.
- Đổi tuổi: khi người dùng sửa tuổi xuống dưới 18, kết quả dành cho người lớn bị bỏ.
- Chủ thể: triệu chứng của người được nhắc không được ghi cho người đang chat; đại từ ở lượt sau ("Nó còn co giật nữa") vẫn hiểu là người đó; khi không rõ, hệ thống hỏi lại.
- Mơ hồ: "người hơi nóng nóng" chưa ghi là sốt mà hỏi nhiệt độ; "ngứa trong cổ" được hỏi lại vị trí.

## 3.6 Tri thức và an toàn
Cơ sở tri thức trả lời có {{SO_CHU_DE}} chủ đề, {{SO_TINH_TRANG}} tình trạng người dùng tự báo và {{SO_LUAT}} luật nhận định, biên soạn từ trang thông tin của NHS (ngày đối chiếu 31/10/2026). Trạng thái ghi trong dữ liệu: đã đối chiếu nguồn, chưa được bác sĩ thẩm định.

Bộ an toàn xét: khó thở nặng; đau ngực kèm vã mồ hôi hoặc khó thở; ho ra máu; cổ cứng kèm sốt cao; không nuốt được; sưng đột ngột đường thở; dấu hiệu thần kinh hoặc mất ý thức; chảy máu hoặc ngất; co giật; nghi ngộ độc; hóc, tắc đường thở. Cảnh báo của người chat được giữ trong suốt phiên; cảnh báo cho người được nhắc chỉ gắn với người đó. Hai dấu hiệu co giật và mất ý thức mới thêm chưa có người chuyên môn thẩm định.

## 3.7 Triển khai
Môi trường kiểm thử: Windows 11, Python 3.14.3, Flask 3.1.3, scikit-learn 1.8.0, NumPy 2.4.4, joblib 1.5.3. Chạy: `python app.py`, mở `http://127.0.0.1:10000`. Khóa dịch vụ (nếu dùng) chỉ đặt qua biến môi trường.

# CHƯƠNG 4 KẾT QUẢ NGHIÊN CỨU

## 4.1 Kết quả mô hình
Nguồn: `artifacts/diagnosis-research/run-01/experiments.json`. Ký hiệu ★ là mô hình được chọn theo validation.

### 4.1.1 DDXPlus
{{BANG_DDXPLUS}}

BernoulliNB được chọn vì Macro-F1 cao nhất khi đủ bằng chứng, nhưng lại thấp nhất khi thiếu triệu chứng. Hội thoại thực tế gần với trường hợp thiếu, vì vậy mô hình này không được dùng để gợi ý bệnh trong chat. Cây quyết định kém nhất khi đủ bằng chứng. Nên xem tiêu chí chọn mô hình có tính đến đầu vào thiếu ở nghiên cứu sau; không đổi lựa chọn hiện tại bằng cách nhìn test.

Một lần chạy cũ (10/11/2026) cho Macro-F1 thiếu triệu chứng 0,3199 thay vì 0,3004. Đối chiếu cho thấy khác biệt chỉ do tập test cũ còn 691 mẫu trùng vector với train; cùng tập thì hai checkpoint cho kết quả giống hệt.

### 4.1.2 UCI Early Stage Diabetes
{{BANG_DIABETES}}

Độ lệch chuẩn giữa các fold khoảng 0,04–0,07, lớn hơn chênh lệch giữa ba mô hình đứng đầu, nên chưa đủ căn cứ nói mô hình nào tốt hơn hẳn.

### 4.1.3 UCI Acute Inflammations
{{BANG_ACUTE}}

Bộ chỉ có 120 dòng do chuyên gia tạo, nhiều mô hình đạt 1,0. Kết quả này phản ánh bài toán dễ và nhỏ, không chứng minh khả năng tổng quát.

### 4.1.4 Quá khớp và tái lập
DDXPlus gần như không chênh giữa validation và test khi đủ bằng chứng, nhưng giảm mạnh khi thiếu triệu chứng: đó là giới hạn về dịch chuyển đầu vào hơn là quá khớp thông thường. Chạy lại với cùng dữ liệu cho chỉ số UCI trùng khớp; chưa kiểm tra tính tất định của toàn bộ quá trình trên máy khác.

## 4.2 Kết quả kiểm thử phần mềm

| Hạng mục | Kết quả | Minh chứng |
|---|---|---|
| Unit test và tích hợp | 350/350 đạt | python -B -m unittest |
| Hồi quy lịch sử | 23/23 nhóm lệnh đạt | artifacts/phase_6_7/regression-02 |
| Kịch bản A–Q trên Google Chrome 158 | 61 lượt, HTTP 200, không lỗi console | artifacts/phase_6_7/chrome-03 |
| Thời gian phản hồi qua giao diện | trung vị 45 ms, phân vị 95 là 80 ms, tối đa 470 ms | chrome-03/ui.json |

Điều kiện đo: một người dùng, máy phát triển, provider ngoài tắt. Đây không phải phép đo tải. Danh mục 1.302 ca triệu chứng còn 65 sai lệch đã biết; cổng kiểm thử chỉ bảo đảm không phát sinh sai lệch mới.

![Cảnh báo cho người được nhắc](../evidence/phase_6_7/F_nhieu_nguoi.png)

Hình 4.1 Con được nhắc ở lượt trước bị co giật: cảnh báo cho đúng người

![Cảnh báo cấp cứu](../evidence/phase_6_7/J_cap_cuu.png)

Hình 4.2 Đau ngực kèm khó thở: ưu tiên an toàn được giữ khi người dùng nói đã đỡ

![Màn hình hẹp](../evidence/phase_6_7/L_reload-mobile.png)

Hình 4.3 Giao diện trên màn hình 390 điểm ảnh

![Rút lại triệu chứng](../evidence/phase_6_7/D_rut_lai.png)

Hình 4.4 Người dùng rút lại triệu chứng vừa kể

![Đổi tuổi](../evidence/phase_6_7/E_doi_tuoi.png)

Hình 4.5 Sửa tuổi xuống dưới 18: bỏ kết quả dành cho người lớn

![Hỏi lại chủ thể](../evidence/phase_6_7/F2_hoi_lai.png)

Hình 4.6 Không rõ chủ thể thì hệ thống hỏi lại

![Hội thoại dài](../evidence/phase_6_7/K_dai.png)

Hình 4.7 Hội thoại dài nhiều lượt

![Cách nói miền Tây](../evidence/phase_6_7/P_mien_tay.png)

Hình 4.8 Cách nói miền Tây

## 4.3 Lỗi đã phát hiện và sửa
{{BANG_LOI}}

## 4.4 Ưu điểm và hạn chế
Ưu điểm: chạy offline; dữ kiện truy được về lời người dùng; cảnh báo an toàn tách khỏi mô hình; kết quả nghiên cứu gắn được với mã và dữ liệu.

Hạn chế:
- NLP dựa trên luật, câu ngoài từ điển có thể không được hiểu.
- Chưa phân biệt được nhiều người thân khác nhau trong cùng phiên.
- Model DDXPlus yếu khi thiếu triệu chứng; dữ liệu huấn luyện là tổng hợp tiếng Anh.
- Fixture kiểm thử chủ yếu do công cụ AI soạn, chưa có người rà soát thứ hai.
- Chưa có thẩm định y khoa, chưa thử nghiệm với người dùng thật.

# CHƯƠNG 5 KẾT LUẬN VÀ KIẾN NGHỊ

## 5.1 Kết luận
Đề tài đã xây dựng ứng dụng hội thoại tiếng Việt chạy được, quản lý dữ kiện qua nhiều lượt và nhiều người được nhắc, có lớp cảnh báo an toàn và cơ sở tri thức có nguồn; đã huấn luyện và so sánh 21 tổ hợp mô hình trên ba bộ dữ liệu dùng riêng. Kết quả cho thấy điểm cao trên dữ liệu đủ bằng chứng không bảo đảm dùng được trong hội thoại, nên mô hình bệnh được giữ ở mức nghiên cứu.

## 5.2 Kiến nghị
1. Mời người có chuyên môn thẩm định luật an toàn và nội dung tri thức.
2. Rà soát fixture bằng người thứ hai và thử với người dùng thật.
3. Đánh giá, chọn mô hình theo đầu vào thiếu triệu chứng trên một tập kiểm tra mới.
4. Gắn định danh cho từng người được nhắc.

# TÀI LIỆU THAM KHẢO
Danh sách dưới đây sinh viên cần mở từng liên kết, đối chiếu tác giả, năm và ghi ngày truy cập trước khi nộp.

## Tài liệu tiếng Việt
- Trường Công nghệ số và Trí tuệ nhân tạo (2026), Kế hoạch 112/KH-CNS&TTNT thực hiện môn Đồ án 2, Trường Đại học Nam Cần Thơ.
- Trường Đại học Nam Cần Thơ (2016), Quy định trình bày khóa luận, ban hành kèm Quyết định 309/QĐ-ĐHNCT.

## Tài liệu tiếng Anh
- Fansi Tchango, A. et al. (2022), DDXPlus: A New Dataset for Automatic Differential Diagnosis in Medical Domain. https://arxiv.org/abs/2205.09148
- National Health Service, Health A to Z. https://www.nhs.uk/
- Pallets, Flask Documentation. https://flask.palletsprojects.com/
- Pedregosa, F. et al. (2011), Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12: 2825-2830.
- UCI Machine Learning Repository, Acute Inflammations. https://doi.org/10.24432/C5V59S
- UCI Machine Learning Repository, Early Stage Diabetes Risk Prediction. https://doi.org/10.24432/C5VG8H

# PHỤ LỤC

## Phụ lục A Truy vết số liệu
| Nội dung | Nguồn |
|---|---|
| Bảng 4.1.1–4.1.3 | artifacts/diagnosis-research/run-01 |
| Đối chiếu DDXPlus | docs/phases/phase_6_7/02_DOI_CHIEU_DDXPLUS.md |
| Danh sách lỗi | docs/phases/phase_6_7/loi.csv |
| Trang quản lý nội bộ | python -m scripts.build_dashboard |

## Phụ lục B Kịch bản trình diễn
1. "Tui bị ho, sổ mũi với đau họng từ hôm qua" → ghi ba triệu chứng.
2. "À nhầm, tôi không đau họng" → dữ kiện được sửa.
3. "Con tôi 3 tuổi đang sốt" rồi "Nó còn co giật nữa" → cảnh báo cho người được nhắc.
4. "Tui đau ngực dữ dội và khó thở" → ưu tiên an toàn.
5. Tải lại trang, bấm tải tóm tắt, rồi làm mới phiên.

Dự phòng: tắt mạng vẫn chạy được; nếu cổng 10000 bận, đặt biến PORT khác; chuẩn bị sẵn ảnh trong docs/evidence/phase_6_7.

## Phụ lục C Kịch bản trên Google Chrome
Câu trả lời được rút gọn. Cột kỳ vọng và việc đánh giá đạt do người phát triển thực hiện, không phải người rà soát độc lập.

{{BANG_KICH_BAN}}

## Phụ lục D Kết quả theo từng lớp của mô hình được chọn
{{BANG_THEO_LOP}}
