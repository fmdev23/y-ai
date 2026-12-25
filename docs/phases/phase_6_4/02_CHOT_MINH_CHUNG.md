# Danh mục minh chứng Đồ án 2 · Phase 6.4

## Thực nghiệm đã lưu

Đối chiếu [CSV](../../../artifacts/experiments.csv) và [JSON](../../../artifacts/experiments.json) theo cặp dataset và thuật toán bằng [script](../../../artifacts/phase_6_4/bc506811-01/work/research.py). [Kết quả](../../../artifacts/phase_6_4/bc506811-01/research.json) lưu tham số, run ID, phiên bản, SHA và điểm của cả 21 tổ hợp. Đã so sai số số học dưới 1e-10 với cột test Accuracy và Macro-F1, cờ selected, 7 tổ hợp mỗi bộ và hash đầu vào. Xem [bảng từng mô hình](../phase_6_1/THUC_NGHIEM.md).

Ba bài toán tách riêng với seed 42. Mỗi bộ có Logistic Regression, BernoulliNB, Linear SVM, Random Forest, ExtraTrees, MLP và Decision Tree. Dùng validation để chọn, không lấy điểm test tốt nhất để đổi mô hình đã chọn.

| Bộ và cách chia train/validation/test | Checkpoint đã chọn | Accuracy | Macro-F1 |
|---|---|---:|---:|
| UCI Early Stage Diabetes, 520 mẫu, 251 nhóm, 5 vòng ngoài 312/104/104 | [ExtraTrees](../../../artifacts/early_diabetes_best.joblib) | 90,19% | 89,51% |
| UCI Acute Inflammations, 120 mẫu, 99 nhóm, 2 nhãn, 4 vòng 72/24/24 và 1 vòng 71/25/24 | [Logistic Regression](../../../artifacts/acute_inflammations_best.joblib) | 100% | 100% |
| DDXPlus English v2 mô phỏng, 47 lớp, 18.770/4.661/4.656 sau lọc nhóm | [BernoulliNB](../../../artifacts/ddxplus_best.joblib), alpha 0,5 | 99,5275% | 99,5288% |

Điểm UCI là kết quả ngoài fold trong phạm vi tập nhỏ. Với DDXPlus, kết quả trên dùng **đầy đủ đặc trưng**. Ở thí nghiệm giới hạn tối đa 3 triệu chứng, 4.192 ca khả dụng, Macro-F1 chỉ còn **31,9914%**. Không suy ra độ chính xác trong hội thoại hay hiệu quả lâm sàng. Các số này là số liệu lịch sử đã đối chiếu, không phát sinh lần huấn luyện hoặc đo lại mô hình mới.

## Truy vết nguồn

- [Manifest DDXPlus](../../../data/ddxplus_model_manifest.json) có training_commit=null. [Đối chiếu Git chỉ đọc](../../../artifacts/phase_6_4/bc506811-01/git_comparison.json) trên 62 commit reachable từ HEAD theo 6 đường dẫn của run.code_sha256, so byte gốc, LF và CRLF. Tối đa 4/6 khớp ở một commit. Không tìm thấy blob đúng hash cho diagnosis_data.py và data/datasets.json tại các đường dẫn này. Tại HEAD chỉ requirements.txt khớp. Nguồn huấn luyện **UNKNOWN / NOT REPRODUCED**. Không lấy commit càng gần càng tốt thay cho commit thật.
- [Manifest 6.3](../../../artifacts/phase_6_3/9478129f-01/manifest.json) đúng SHA đã công bố. Cả 12 tệp tại máy khớp byte. Trong HEAD, 8 khớp trực tiếp, 3 khớp sau chuyển CRLF. tests/test_causal_scope.py có xuống dòng hỗn hợp tại máy. So LF giữa blob và tệp local để phân biệt nội dung với kiểu xuống dòng. Không sửa bản gốc.
- [Tài sản trước](../../../artifacts/phase_6_4/bc506811-01/before/assets.csv) và [sau](../../../artifacts/phase_6_4/bc506811-01/after/assets.csv) đối chiếu [danh mục gốc](../phase_6_1/bao_toan.csv). Chỉ dùng metadata DB thật. DB kiểm thử dùng phiên giả lập riêng.
- DDXPlus có checkpoint, policy trống, research_only. Hai mô hình UCI chỉ phục vụ nghiên cứu. [Trace assertion](../../../artifacts/phase_6_4/bc506811-01/acceptance/auto-info.json) phân biệt lời gọi TF-IDF + Logistic Regression trong runtime với phân tích trực tiếp dùng chẩn đoán lỗi parser. Không tuyên bố MLP được sử dụng chỉ vì có tệp. [Biên bản](01_NGHIEM_THU.md) ghi phép thử có model, fallback, timeout, Safety và giao diện.

## Nội dung chưa khóa

Chủ dự án cần xác nhận với giảng viên tên chính thức trước khi viết bìa. Giữ nguyên cả ba nguồn hiện có.

1. [Đề cương](../../De_cuong_dinh_huong_AI_ML_DL.docx) — “Xây dựng hệ thống hỗ trợ chẩn đoán phân biệt từ mô tả triệu chứng tiếng Việt kết hợp tri thức chuyên gia và học máy”.
2. [Kế hoạch C](../../KE_HOACH_C.md) — “Xây dựng hệ thống AI hỗ trợ chẩn đoán y khoa”.
3. [Bản thảo](../../Bao_cao_Do_an_2_Y_AI.md) — “Xây dựng hệ chuyên gia hỗ trợ đối chiếu triệu chứng tiếng Việt bằng luật suy diễn”.

Cần người thứ hai rà nhãn theo phiên, nhất là A05, A07, A15, A18, A20–22, A29, A31–32. Giữ needs_second_review. Không gọi các mẫu đã mở là tập mù. Chưa viết cuốn báo cáo, chưa dọn tài sản.

