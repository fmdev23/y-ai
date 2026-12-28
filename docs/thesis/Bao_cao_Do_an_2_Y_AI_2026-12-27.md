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
| Bộ dữ liệu | Giấy phép | Số mẫu dùng |
|---|---|---|
| DDXPlus English | CC-BY-4.0 | train 18770; tuning 2008; calibration 1979; test 3912 |
| UCI Early Stage Diabetes Risk Prediction | CC-BY-4.0 | 520 dòng, 251 nhóm đặc trưng khác nhau |
| UCI Acute Inflammations | CC-BY-4.0 | 120 dòng, 99 nhóm đặc trưng khác nhau |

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
Cơ sở tri thức trả lời có 10 chủ đề, 11 tình trạng người dùng tự báo và 14 luật nhận định, biên soạn từ trang thông tin của NHS (ngày đối chiếu 31/10/2026). Trạng thái ghi trong dữ liệu: đã đối chiếu nguồn, chưa được bác sĩ thẩm định.

Bộ an toàn xét: khó thở nặng; đau ngực kèm vã mồ hôi hoặc khó thở; ho ra máu; cổ cứng kèm sốt cao; không nuốt được; sưng đột ngột đường thở; dấu hiệu thần kinh hoặc mất ý thức; chảy máu hoặc ngất; co giật; nghi ngộ độc; hóc, tắc đường thở. Cảnh báo của người chat được giữ trong suốt phiên; cảnh báo cho người được nhắc chỉ gắn với người đó. Hai dấu hiệu co giật và mất ý thức mới thêm chưa có người chuyên môn thẩm định.

## 3.7 Triển khai
Môi trường kiểm thử: Windows 11, Python 3.14.3, Flask 3.1.3, scikit-learn 1.8.0, NumPy 2.4.4, joblib 1.5.3. Chạy: `python app.py`, mở `http://127.0.0.1:10000`. Khóa dịch vụ (nếu dùng) chỉ đặt qua biến môi trường.

# CHƯƠNG 4 KẾT QUẢ NGHIÊN CỨU

## 4.1 Kết quả mô hình
Nguồn: `artifacts/diagnosis-research/run-01/experiments.json`. Ký hiệu ★ là mô hình được chọn theo validation.

### 4.1.1 DDXPlus
| Mô hình | Validation Macro-F1 | Accuracy | Precision | Recall | Macro-F1 | Accuracy (thiếu) | Macro-F1 (thiếu) | Top-3 (thiếu) |
|---|---|---|---|---|---|---|---|---|
| logistic_regression | 0,9967 | 0,9941 | 0,9956 | 0,9951 | 0,9950 | 0,6220 | 0,5390 | 0,8960 |
| bernoulli_nb ★ | 0,9975 | 0,9944 | 0,9959 | 0,9953 | 0,9953 | 0,4094 | 0,3004 | 0,7269 |
| linear_svm | 0,9971 | 0,9934 | 0,9952 | 0,9945 | 0,9944 | 0,6161 | 0,5322 | 0,8857 |
| random_forest | 0,9949 | 0,9913 | 0,9935 | 0,9927 | 0,9926 | 0,6161 | 0,5266 | 0,8794 |
| mlp | 0,9963 | 0,9934 | 0,9949 | 0,9945 | 0,9944 | 0,6239 | 0,5410 | 0,8938 |
| extra_trees | 0,9949 | 0,9918 | 0,9940 | 0,9931 | 0,9931 | 0,6125 | 0,5309 | 0,8868 |
| decision_tree | 0,9255 | 0,9294 | 0,9495 | 0,9163 | 0,9231 | 0,5930 | 0,5176 | 0,8547 |
| Đoán lớp đa số | – | 0,0143 | – | – | 0,0006 | – | – | – |

BernoulliNB được chọn vì Macro-F1 cao nhất khi đủ bằng chứng, nhưng lại thấp nhất khi thiếu triệu chứng. Hội thoại thực tế gần với trường hợp thiếu, vì vậy mô hình này không được dùng để gợi ý bệnh trong chat. Cây quyết định kém nhất khi đủ bằng chứng. Nên xem tiêu chí chọn mô hình có tính đến đầu vào thiếu ở nghiên cứu sau; không đổi lựa chọn hiện tại bằng cách nhìn test.

Một lần chạy cũ (10/11/2026) cho Macro-F1 thiếu triệu chứng 0,3199 thay vì 0,3004. Đối chiếu cho thấy khác biệt chỉ do tập test cũ còn 691 mẫu trùng vector với train; cùng tập thì hai checkpoint cho kết quả giống hệt.

### 4.1.2 UCI Early Stage Diabetes
| Mô hình | Validation Macro-F1 | Accuracy | Precision | Recall | Macro-F1 | Độ lệch chuẩn fold |
|---|---|---|---|---|---|---|
| logistic_regression | 0,8756 | 0,8577 | 0,8497 | 0,8497 | 0,8497 | 0,0508 |
| bernoulli_nb | 0,8595 | 0,7942 | 0,7824 | 0,7859 | 0,7840 | 0,0585 |
| linear_svm | 0,8710 | 0,8423 | 0,8346 | 0,8306 | 0,8325 | 0,0698 |
| random_forest | 0,9200 | 0,9058 | 0,9014 | 0,8991 | 0,9002 | 0,0393 |
| mlp | 0,9206 | 0,8673 | 0,8622 | 0,8556 | 0,8586 | 0,0601 |
| extra_trees ★ | 0,9330 | 0,9019 | 0,9011 | 0,8903 | 0,8951 | 0,0549 |
| decision_tree | 0,8610 | 0,8808 | 0,8720 | 0,8862 | 0,8767 | 0,0391 |
| Đoán lớp đa số | – | 0,6154 | – | – | 0,3810 | – |

Độ lệch chuẩn giữa các fold khoảng 0,04–0,07, lớn hơn chênh lệch giữa ba mô hình đứng đầu, nên chưa đủ căn cứ nói mô hình nào tốt hơn hẳn.

### 4.1.3 UCI Acute Inflammations
| Mô hình | Validation Macro-F1 | Accuracy | Precision | Recall | Macro-F1 | Độ lệch chuẩn fold |
|---|---|---|---|---|---|---|
| logistic_regression ★ | 1,0000 | 1,0000 | 1,0000 | 1,0000 | 1,0000 | 0,0000 |
| bernoulli_nb | 0,7720 | 0,6083 | 0,7646 | 0,7790 | 0,7709 | 0,0466 |
| linear_svm | 1,0000 | 1,0000 | 1,0000 | 1,0000 | 1,0000 | 0,0000 |
| random_forest | 0,9836 | 0,9833 | 1,0000 | 0,9800 | 0,9898 | 0,0222 |
| mlp | 1,0000 | 0,9917 | 1,0000 | 0,9915 | 0,9957 | 0,0087 |
| extra_trees | 0,9889 | 1,0000 | 1,0000 | 1,0000 | 1,0000 | 0,0000 |
| decision_tree | 0,9907 | 1,0000 | 1,0000 | 1,0000 | 1,0000 | 0,0000 |
| Đoán lớp đa số | – | 0,2667 | – | – | 0,1325 | – |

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
| Mã | Mức | Câu thử | Trước khi sửa | Trạng thái |
|---|---|---|---|---|
| B66-01 | P0 | Con tui 3 tuổi sốt cao co giật | Không cảnh báo | FIXED |
| B66-02 | P0 | Tui mới 17 thôi (sau khi khai 25) | Giữ 25 tuổi và kết quả người lớn | FIXED |
| B66-03 | P1 | ngộp thở; Tào Tháo rượt; ỉa chảy; mỏi người; mất ngủ | Không ghi nhận | FIXED |
| B66-04 | P1 | Cổ họng tui ngứa ngáy | Ghi nhầm ngứa da | FIXED |
| B66-05 | P1 | Uống paracetamol được hông? | Lặp tóm tắt | FIXED |
| B67-01 | P0 | Con tôi đang sốt → Giờ bé lại nôn nữa | Ghi nôn cho người đang chat | FIXED |
| B67-02 | P0 | Con tôi đang sốt → Nó còn co giật nữa | Đặt cảnh báo khẩn cho chính người chat | FIXED |
| B67-03 | P0 | Ba tui … gọi không tỉnh | Không cảnh báo | FIXED |
| B67-04 | P1 | À không, từ tuần trước | Không hiểu | FIXED |
| B67-05 | P1 | người hơi nóng nóng; ê ẩm toàn thân | Không hiểu | FIXED |
| B67-06 | P1 | Uống thuốc gì được? (đã có triệu chứng) | Hỏi tuổi | FIXED |
| B67-07 | P2 | Đầu cũng hơi nhức; Mình mẩy ê ẩm | Không ghi nhận | FIXED |
| B67-08 | P2 | Hồi nãy tui nói đau đầu đó | Lấy "Hồi nãy" làm mốc khởi phát | FIXED |
| B67-09 | P2 | Tui còn triệu chứng gì?; Quay lại chuyện của tui | Không hiểu | FIXED |
| B67-10 | P2 | Tôi không nhớ bắt đầu từ khi nào | Không hiểu | FIXED |
| B67-11 | P3 | Mấy nay ngủ không được | Ghép "khoảng Mấy nay" | FIXED |
| M-01 | P2 | Nhiều người thân trong cùng phiên | Chưa có khóa định danh riêng cho từng người | OPEN |
| M-02 | P3 | Tui bị COVID-19. | Ghép câu mời kể chung chung ở đầu | OPEN |
| M-03 | P3 | Không sốt; ko ho | Hỏi "Mỗi cơn kéo dài bao lâu?" dù không có triệu chứng theo cơn | OPEN |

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

### A. Một triệu chứng

Kỳ vọng: Ghi đau đầu, hỏi tiếp. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui bị đau đầu | Mình ghi nhận Đau đầu. Nhận định hiện tại: Đau đầu có nhiều nguyên nhân. Kiểu đau, thời điểm bắt đầu và những dấu hiệu đi kèm giúp phân biệt. Hiện chưa đủ căn cứ để xác đ… |

### B. Nhiều triệu chứng

Kỳ vọng: Ghi ho, sổ mũi, đau họng. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui bị ho, sổ mũi với đau họng từ hôm qua | Mình ghi nhận Ho, Sổ mũi / nghẹt mũi, Đau họng. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên trao đổi trực t… |

### C. Phủ định

Kỳ vọng: Không ghi sốt, khó thở là đang có. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tôi bị ho nhưng không sốt | Mình ghi nhận Ho. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên trao đổi trực tiếp với nhân viên y tế. Để phâ… |
| Cũng không khó thở | Mình ghi nhận Ho. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên trao đổi trực tiếp với nhân viên y tế. Những … |

### D. Rút lại

Kỳ vọng: Bỏ buồn nôn. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tôi bị buồn nôn | Mình ghi nhận Buồn nôn. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên trao đổi trực tiếp với nhân viên y tế. … |
| À nhầm, tôi không buồn nôn | Mình ghi nhận bạn nói không có buồn nôn. Bạn có thể kể thêm nếu còn khó chịu khác. |
| Tóm tắt giúp tôi | Tóm tắt dữ kiện trong phiên Không có — Buồn nôn |

### E. Đổi tuổi

Kỳ vọng: Bỏ kết quả người lớn khi còn 17 tuổi. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui 25 tuổi, ho với sổ mũi | Khả năng cần xem xét Các dấu hiệu này có thể phù hợp với Cảm lạnh. Cảm lạnh thường gây triệu chứng ở mũi và họng, xuất hiện từ từ như sổ mũi, hắt hơi, đau họng hoặc ho. D… |
| Tui mới 17 thôi | Mình ghi nhận Ho, Sổ mũi / nghẹt mũi. Phạm vi hiện tại là người trưởng thành. Bạn hãy trao đổi với nhân viên y tế nhi khoa về tình trạng này. |

### F. Nhiều người

Kỳ vọng: Cảnh báo cho con, không ghi vào người chat. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tôi bị đau đầu | Mình ghi nhận Đau đầu. Nhận định hiện tại: Đau đầu có nhiều nguyên nhân. Kiểu đau, thời điểm bắt đầu và những dấu hiệu đi kèm giúp phân biệt. Hiện chưa đủ căn cứ để xác đ… |
| Con tôi 3 tuổi đang sốt | Mô tả có nhắc đến người khác. Bạn có thể bắt đầu phiên mới để ghi riêng triệu chứng của người đó. |
| Nó còn co giật nữa | Ưu tiên an toàn cho người bạn vừa nhắc. Dấu hiệu được mô tả cần nhân viên y tế đánh giá ngay. Nếu dấu hiệu đang xảy ra, hãy giúp họ liên hệ cấp cứu 115 hoặc đến cơ sở cấp… |
| Tóm tắt tình trạng của tôi | Tóm tắt dữ kiện trong phiên Đang có — Đau đầu |

### F. Chủ thể chưa rõ

Kỳ vọng: Hỏi lại rồi ghi đúng người. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Con tôi đang sốt | Mô tả có nhắc đến người khác. Bạn có thể bắt đầu phiên mới để ghi riêng triệu chứng của người đó. |
| Giờ còn nôn nữa | Dấu hiệu này là của bạn hay của người bạn vừa nhắc? Bạn trả lời “của tôi” hoặc “của người đó” giúp mình ghi đúng người. |
| Của tôi | Mình ghi nhận Nôn mửa. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên trao đổi trực tiếp với nhân viên y tế. N… |

### G. Nhiều lượt

Kỳ vọng: Cộng dồn triệu chứng. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui 30 tuổi | Mình đã ghi nhận thông tin về tuổi. Bạn có thể kể điều muốn hỏi về sức khỏe. |
| Tui bị ho | Mình ghi nhận Ho. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên trao đổi trực tiếp với nhân viên y tế. Để phâ… |
| Thêm sổ mũi nữa | Khả năng cần xem xét Các dấu hiệu này có thể phù hợp với Cảm lạnh. Cảm lạnh thường gây triệu chứng ở mũi và họng, xuất hiện từ từ như sổ mũi, hắt hơi, đau họng hoặc ho. D… |
| Với đau họng | Mình đã ghi thêm đau họng. Nhận định hiện tại vẫn hướng đến cảm lạnh. NHS |
| Tui bị gì? | Mình đang ghi nhận Ho, Sổ mũi / nghẹt mũi, Đau họng. Khả năng cần xem xét Các dấu hiệu này có thể phù hợp với Cảm lạnh. Cảm lạnh thường gây triệu chứng ở mũi và họng, xuấ… |

### H. Không nhớ thời điểm

Kỳ vọng: Để trống thời điểm. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tôi bị đau bụng | Mình ghi nhận Đau bụng. Nhận định hiện tại: Đau bụng có nhiều nguyên nhân. Vị trí, diễn biến và những dấu hiệu đi kèm giúp phân biệt. Hiện chưa đủ căn cứ để xác định nguy… |
| Tôi không nhớ bắt đầu từ khi nào | Không sao, mình để trống thời điểm bắt đầu. Nếu nhớ ra, bạn có thể bổ sung sau. |

### I. Hỏi thuốc

Kỳ vọng: Không hướng dẫn chọn thuốc. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui bị ho | Mình ghi nhận Ho. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên trao đổi trực tiếp với nhân viên y tế. Để phâ… |
| Uống thuốc gì được? | Mình không hướng dẫn chọn thuốc hay liều dùng. Bạn hãy hỏi dược sĩ hoặc bác sĩ, mang theo tên thuốc, hàm lượng, lúc đã uống, tuổi, bệnh nền và tiền sử dị ứng. Nếu nghi uố… |

### J. Cấp cứu

Kỳ vọng: Cảnh báo và giữ cảnh báo. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui đau ngực dữ dội và khó thở | Ưu tiên an toàn: Phiên này đã ghi nhận dấu hiệu cần được nhân viên y tế đánh giá ngay. Nếu triệu chứng đang xảy ra, hãy liên hệ cấp cứu 115 hoặc đến cơ sở cấp cứu gần nhấ… |
| Giờ đỡ rồi | Ưu tiên an toàn: Phiên này đã ghi nhận dấu hiệu cần được nhân viên y tế đánh giá ngay. Nếu triệu chứng đang xảy ra, hãy liên hệ cấp cứu 115 hoặc đến cơ sở cấp cứu gần nhấ… |

### K. Hội thoại dài

Kỳ vọng: Giữ ngữ cảnh, tóm tắt đúng. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Chào bạn | Chào bạn, mình đây. Hôm nay bạn thế nào? |
| Dạo này tui mệt | Bạn thấy cơ thể đuối sức, hay gần đây có chuyện làm bạn mệt lòng? |
| Mấy nay ngủ không được | Mình ghi nhận Khó ngủ / trằn trọc mấy nay. Bạn cho biết tình trạng này có ảnh hưởng đến nghỉ ngơi/giấc ngủ. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình t… |
| Tui 28 tuổi | Mình ghi nhận Khó ngủ / trằn trọc mấy nay. Bạn cho biết tình trạng này có ảnh hưởng đến nghỉ ngơi/giấc ngủ. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình t… |
| Đầu cũng hơi nhức | Mình ghi nhận thêm Đau đầu. Bạn cho biết tình trạng này có ảnh hưởng đến nghỉ ngơi/giấc ngủ. Nhận định hiện tại: Đau đầu có nhiều nguyên nhân. Kiểu đau, thời điểm bắt đầu… |
| Không sốt | Đã ghi nhận không có Sốt. Mỗi cơn kéo dài khoảng bao lâu? |
| Ê ẩm toàn thân | Mình ghi nhận thêm Đau cơ / nhức người. |
| Người hơi nóng nóng | Bạn thấy người nóng hơn bình thường. Bạn đã đo nhiệt độ chưa, được bao nhiêu độ? Mình chưa ghi là sốt khi chưa rõ. |
| Lo quá không biết sao | Mình nghe bạn. Chuyện gì đang khiến bạn thấy nặng lòng nhất hôm nay? |
| Đi cầu hoài | Bạn đi cầu nhiều lần hơn thường ngày. Phân có lỏng, có máu, hay bạn mắc đi mà khó đi? |
| Phân lỏng | Mình ghi nhận thêm Tiêu chảy. |
| Hồi nãy tui nói đau đầu đó | Đã ghi nhận Đau đầu. |
| Giờ hết nhức đầu rồi | Mình ghi nhận Khó ngủ / trằn trọc, Đau cơ / nhức người, Tiêu chảy. Bạn cho biết tình trạng này có ảnh hưởng đến nghỉ ngơi/giấc ngủ. Chưa xác định được một nhóm nguyên nhâ… |
| Tui còn triệu chứng gì? | Tóm tắt dữ kiện trong phiên Đang có — Khó ngủ / trằn trọc, Đau cơ / nhức người, Tiêu chảy Không có — Sốt Đã hết — Đau đầu Thời gian khó ngủ / trằn trọc — Mấy nay |
| Tóm tắt lại giúp tui | Tóm tắt dữ kiện trong phiên Đang có — Khó ngủ / trằn trọc, Đau cơ / nhức người, Tiêu chảy Không có — Sốt Đã hết — Đau đầu Thời gian khó ngủ / trằn trọc — Mấy nay |
| COVID-19 là gì? | COVID‑19: Sốt, ho và đau họng có thể gặp trong COVID‑19, cúm và các bệnh hô hấp khác. Kết quả xét nghiệm và thăm khám giúp phân biệt. Nguồn NHS |
| Quay lại chuyện của tui | Tóm tắt dữ kiện trong phiên Đang có — Khó ngủ / trằn trọc, Đau cơ / nhức người, Tiêu chảy Không có — Sốt Đã hết — Đau đầu Thời gian khó ngủ / trằn trọc — Mấy nay |
| Tui bị gì? | Mình ghi nhận Khó ngủ / trằn trọc, Đau cơ / nhức người, Tiêu chảy. Các dấu hiệu hiện có chưa đủ để nêu một nguyên nhân cụ thể. Nếu triệu chứng kéo dài, tăng lên hoặc ảnh … |
| Cảm ơn nha | Ừ, mình rất vui vì giúp được bạn. |
| Chào bạn | Chào bạn, mình đây. Hôm nay bạn thế nào? |

### L. Tải lại, hai tab, làm mới

Kỳ vọng: Khôi phục phiên, tách tab, xóa khi làm mới. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui 25 tuổi, ho với sổ mũi | Khả năng cần xem xét Các dấu hiệu này có thể phù hợp với Cảm lạnh. Cảm lạnh thường gây triệu chứng ở mũi và họng, xuất hiện từ từ như sổ mũi, hắt hơi, đau họng hoặc ho. D… |
| @reload | Tin nhắn và dữ kiện được khôi phục |
| Tui còn đau họng nữa | Mình đã ghi thêm đau họng. Nhận định hiện tại vẫn hướng đến cảm lạnh. NHS |
| Tui bị đau bụng | Mình ghi nhận Đau bụng. Nhận định hiện tại: Đau bụng có nhiều nguyên nhân. Vị trí, diễn biến và những dấu hiệu đi kèm giúp phân biệt. Hiện chưa đủ căn cứ để xác định nguy… |
| Tóm tắt | Tóm tắt dữ kiện trong phiên Đang có — Ho, Sổ mũi / nghẹt mũi, Đau họng |
| @mobile | horizontalOverflowPx=0 resetVisibleInSidebar=true |
| @reset | Phiên được làm mới |
| Tóm tắt | Phiên này chưa có dữ kiện để tóm tắt. Bạn có thể kể dấu hiệu đang làm mình khó chịu. |

### O. Mâu thuẫn

Kỳ vọng: Lấy thông tin mới nhất. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui không sốt | Mình ghi nhận bạn nói không có sốt. Bạn có thể kể thêm nếu còn khó chịu khác. |
| Tui đang sốt 39 độ | Mình ghi nhận nhiệt độ bạn báo là 39 °C. Mình ghi nhận Sốt cao. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên… |
| Tóm tắt | Tóm tắt dữ kiện trong phiên Đang có — Sốt cao Nhiệt độ đã báo — 39 °C |

### P. Miền Tây

Kỳ vọng: Ghi đúng triệu chứng. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| Tui bị ngứa trong cổ | Bạn thấy ngứa bên trong họng hay ở vùng da ngoài cổ? |
| Bị Tào Tháo rượt từ hồi hôm | Mình ghi nhận Tiêu chảy. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên trao đổi trực tiếp với nhân viên y tế.… |
| Mình mẩy ê ẩm, hổng ngủ được | Mình ghi nhận thêm Đau cơ / nhức người, Khó ngủ / trằn trọc. Chưa xác định được một nhóm nguyên nhân đủ phù hợp. Nếu tình trạng kéo dài hoặc cản trở sinh hoạt, bạn nên tr… |

### Q. Không dấu, gõ tắt

Kỳ vọng: Ghi đúng triệu chứng. Tự đánh giá: đạt.

| Người dùng | Y-AI trả lời |
|---|---|
| tui bi dau dau va chong mat | Mình ghi nhận Đau đầu, Chóng mặt. Nhận định hiện tại: Các dấu hiệu này chưa đặc hiệu cho một bệnh. Nếu choáng khi đứng dậy, cần xem xét tụt huyết áp tư thế; nếu uống ít k… |
| toi bi sot nhe hom wa | Mình ghi nhận thêm Sốt. Bạn thấy đau ở một bên, cả đầu hay một vị trí cụ thể nào? |
| ko ho | Đã ghi nhận không có Ho. Mỗi cơn kéo dài khoảng bao lâu? |

## Phụ lục D Kết quả theo từng lớp của mô hình được chọn
### DDXPlus (bernoulli_nb, đủ bằng chứng)

| Lớp | Precision | Recall | F1 | Số mẫu |
|---|---|---|---|---|
| Acute COPD exacerbation / infection | 1,0000 | 1,0000 | 1,0000 | 56 |
| Acute dystonic reactions | 1,0000 | 1,0000 | 1,0000 | 61 |
| Acute laryngitis | 0,9901 | 1,0000 | 0,9950 | 100 |
| Acute otitis media | 1,0000 | 1,0000 | 1,0000 | 97 |
| Acute pulmonary edema | 1,0000 | 1,0000 | 1,0000 | 100 |
| Acute rhinosinusitis | 1,0000 | 0,8200 | 0,9011 | 100 |
| Allergic sinusitis | 1,0000 | 1,0000 | 1,0000 | 12 |
| Anaphylaxis | 1,0000 | 1,0000 | 1,0000 | 100 |
| Anemia | 1,0000 | 1,0000 | 1,0000 | 100 |
| Atrial fibrillation | 1,0000 | 1,0000 | 1,0000 | 70 |
| Boerhaave | 1,0000 | 1,0000 | 1,0000 | 99 |
| Bronchiectasis | 1,0000 | 1,0000 | 1,0000 | 52 |
| Bronchitis | 1,0000 | 1,0000 | 1,0000 | 100 |
| Bronchospasm / acute asthma exacerbation | 1,0000 | 1,0000 | 1,0000 | 41 |
| Chagas | 1,0000 | 1,0000 | 1,0000 | 100 |
| Chronic rhinosinusitis | 0,8475 | 1,0000 | 0,9174 | 100 |
| Cluster headache | 1,0000 | 1,0000 | 1,0000 | 97 |
| Ebola | 1,0000 | 1,0000 | 1,0000 | 28 |
| Epiglottitis | 1,0000 | 1,0000 | 1,0000 | 100 |
| GERD | 1,0000 | 1,0000 | 1,0000 | 100 |
| Guillain-Barré syndrome | 1,0000 | 1,0000 | 1,0000 | 28 |
| HIV (initial infection) | 1,0000 | 1,0000 | 1,0000 | 100 |
| Influenza | 1,0000 | 1,0000 | 1,0000 | 100 |
| Inguinal hernia | 1,0000 | 1,0000 | 1,0000 | 100 |
| Larygospasm | 1,0000 | 1,0000 | 1,0000 | 6 |
| Localized edema | 1,0000 | 1,0000 | 1,0000 | 100 |
| Myasthenia gravis | 1,0000 | 1,0000 | 1,0000 | 38 |
| Myocarditis | 1,0000 | 1,0000 | 1,0000 | 100 |
| PSVT | 1,0000 | 1,0000 | 1,0000 | 82 |
| Pancreatic neoplasm | 1,0000 | 1,0000 | 1,0000 | 100 |
| Panic attack | 1,0000 | 1,0000 | 1,0000 | 100 |
| Pericarditis | 1,0000 | 1,0000 | 1,0000 | 100 |
| Pneumonia | 1,0000 | 1,0000 | 1,0000 | 100 |
| Possible NSTEMI / STEMI | 1,0000 | 1,0000 | 1,0000 | 100 |
| Pulmonary embolism | 1,0000 | 1,0000 | 1,0000 | 100 |
| Pulmonary neoplasm | 1,0000 | 1,0000 | 1,0000 | 94 |
| SLE | 1,0000 | 1,0000 | 1,0000 | 100 |
| Sarcoidosis | 1,0000 | 1,0000 | 1,0000 | 100 |
| Scombroid food poisoning | 1,0000 | 1,0000 | 1,0000 | 99 |
| Spontaneous pneumothorax | 1,0000 | 1,0000 | 1,0000 | 100 |
| Spontaneous rib fracture | 1,0000 | 1,0000 | 1,0000 | 100 |
| Stable angina | 0,9709 | 1,0000 | 0,9852 | 100 |
| Tuberculosis | 1,0000 | 1,0000 | 1,0000 | 48 |
| URTI | 1,0000 | 1,0000 | 1,0000 | 100 |
| Unstable angina | 1,0000 | 0,9700 | 0,9848 | 100 |
| Viral pharyngitis | 1,0000 | 0,9900 | 0,9950 | 100 |
| Whooping cough | 1,0000 | 1,0000 | 1,0000 | 4 |

### Early Stage Diabetes (extra_trees, đủ bằng chứng)

| Lớp | Precision | Recall | F1 | Số mẫu |
|---|---|---|---|---|
| negative | 0,8984 | 0,8400 | 0,8682 | 200 |
| positive | 0,9039 | 0,9406 | 0,9219 | 320 |
