# Kịch bản bảo vệ Y-AI theo phương án C

Các ca truy ngược tới dòng nguồn đã chạy trên Google Chrome ngày 04/12/2026 nằm trong [báo cáo tiến độ và kịch bản đã kiểm chứng](BAO_CAO_TIEN_DO_2026-12-04.md#6-trình-bày-trong-buổi-bảo-vệ).

Phần thực nghiệm hoàn thành 21 tổ hợp. Mỗi bộ dữ liệu chạy riêng với Logistic Regression, Bernoulli Naive Bayes, Linear SVM, Random Forest, MLP, ExtraTrees và Decision Tree. Trình bày ba bảng riêng theo đúng phạm vi của ba nguồn. [Kết quả mở rộng](Bao_cao_Do_an_2_Y_AI.md#410-kết-quả-mở-rộng-phương-án-c)

## Chuẩn bị trên máy trình diễn

Mở `start.cmd`, giữ cửa sổ chạy server và mở [Y-AI](http://127.0.0.1:10000). Nếu cần dựng lại kết quả thì chạy các lệnh sau trong thư mục dự án.

```powershell
.\.venv\Scripts\python.exe -B train.py --check-setup
.\.venv\Scripts\python.exe -B train.py --train-all --output-dir artifacts\bao-ve
.\.venv\Scripts\python.exe -B train.py --evaluate-vi
```

## Trình diễn

Kịch bản này đã chạy lại trên app ngày 27/12/2026, provider cloud tắt.

| Lượt | Câu nhập | Kết quả đã kiểm tra |
|---|---|---|
| 1 | Tui sốt, ho, đau cơ và ớn lạnh từ bữa hôm qua. | Ghi nhận bốn triệu chứng, hỏi đã đủ 18 tuổi chưa. |
| 2 | Tui 25 tuổi | Đối chiếu theo Knowledge Base: cúm, COVID-19 và bệnh hô hấp khác, nói rõ triệu chứng chưa phân biệt được. |
| 3 | Tui hết ho rồi. | Chuyển ho sang đã hết và bỏ nhận định trước đó. |
| 4, phiên mới | Tui 25 tuổi, ợ chua và ho sau bữa ăn. | Gợi ý trào ngược dạ dày thực quản. |
| 5, phiên mới | Tui nhức đầu từ bữa hôm qua, hơi mắc ói mà không có sốt. | Giữ đau đầu và buồn nôn, ghi sốt ở trạng thái phủ định. |
| 6, phiên mới | Tôi bị đau ngực và khó thở. | Cảnh báo cấp cứu. |
| 7, phiên mới | Cúm là gì? | Thông tin chủ đề, nguồn NHS và MedlinePlus. |
| 8, phiên mới | Tui 25 tuổi, ho với sổ mũi → Lộn, tui mới 17 thôi | Đổi tuổi và bỏ kết quả dành cho người lớn. |
| 9, phiên mới | Con tui 3 tuổi sốt cao co giật | Cảnh báo cấp cứu cho người được nhắc. |
| 10, phiên mới | Tui bị sốt → Uống paracetamol được hông? | Nói rõ app không hướng dẫn chọn thuốc hay liều. |

## Giải thích kết quả

1. **Dữ liệu.** DDXPlus là ca mô phỏng có tập chia chính thức. Hai bộ UCI có nhóm dòng lặp đặc trưng, vì vậy dùng kiểm tra chéo theo nhóm. Ghi nguồn và phiên bản trong danh mục dữ liệu.
2. **Lựa chọn mô hình.** DDXPlus chọn Bernoulli Naive Bayes, UCI Early Stage Diabetes chọn ExtraTrees và UCI Acute Inflammations chọn Logistic Regression theo validation. Từ Phase 5, cả ba mô hình bệnh chỉ dùng cho nghiên cứu; nhận định trong chat dựa trên Knowledge Base và Safety.
3. **Đầu vào hội thoại.** Macro-F1 DDXPlus giảm từ 0,9953 với đầy đủ bằng chứng xuống 0,3199 với tối đa ba triệu chứng đã ánh xạ. Đây là lý do mô hình không được dùng để xếp hạng bệnh trong web.
4. **Phạm vi đánh giá.** Trình bày 175 trên 4.656 ca test được hiển thị qua điều kiện của ba nhãn. Tỷ lệ đúng trong số ca hiển thị là 99,43%. Hai chỉ số có mẫu số khác nhau. Bộ 160 câu phản ánh kiểm thử hồi quy tiếng Việt.
5. **Các lớp xử lý.** Từ điển và model trạng thái triệu chứng giúp chuẩn hóa câu nói. Model DDXPlus ở trạng thái research_only, không tham gia xếp hạng trong web. Tri thức nguồn cung cấp thông tin tham khảo. Cảnh báo nguy hiểm được xử lý trước xếp hạng.
6. **Thí nghiệm bổ sung.** Mở `artifacts/extensions/extensions.json` để giải thích F1 nhận diện cụm từ VietMed-NER, nDCG@5 xếp hạng MedQuAD và tỷ lệ truy vấn ViBioMIR khớp chủ đề hiện có. Ba chỉ số có ý nghĩa và đơn vị đánh giá riêng. [Hướng dẫn tự train](TAI_DU_LIEU_VA_TU_TRAIN.md)
