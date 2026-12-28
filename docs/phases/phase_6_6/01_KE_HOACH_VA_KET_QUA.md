# Phase 6.6: sửa lỗi tìm được khi thử app thật, và lộ trình đến khi nộp

Ngày lập: 27/12/2026. Nền: commit `9890ca3` (Phase 6.5). Môi trường: `python app.py`, provider cloud tắt, SQLite thử riêng, Google Chrome 158.

## Lộ trình

| Phase | Thời gian dự kiến | Nội dung | Điều kiện đóng |
|---|---|---|---|
| 6.6 Sửa lỗi hội thoại | 27/12 | Các lỗi dưới đây, thêm test | Full test đạt, chạy lại trên Chrome |
| 6.7 Rà soát và đóng băng | 28–29/12 | Người rà soát thứ hai xem fixture, thử tay thêm, chỉ sửa lỗi chặn demo | Có tên người rà, commit đóng băng |
| 7 Viết báo cáo Đồ án 2 | 28/12–02/01 | 30–50 trang, mỗi số liệu trỏ tới log hoặc artifact | Giảng viên xác nhận tên đề tài |
| 8 Dọn repo và bàn giao | 02–03/01 | Dọn sau khi báo cáo đã trích đủ minh chứng | Chạy lại được từ bản sạch |
| 9 Slide và bảo vệ | 04–10/01 | Slide, diễn tập theo kịch bản demo, nộp | Đã nộp |

Phase 7 trở đi chưa bắt đầu.

## Lỗi đã tái hiện và đã sửa trong 6.6

| Mức | Câu thử | Trước khi sửa | Sau khi sửa |
|---|---|---|---|
| P0 | `Con tui 3 tuổi sốt cao co giật` | Không cảnh báo | Cảnh báo cấp cứu cho người được nhắc |
| P0 | `Tui mới 17 thôi` sau khi khai 25 tuổi | Giữ 25 tuổi và kết quả người lớn | Đổi tuổi, bỏ kết quả người lớn. Chiều 17 → 27 cũng đúng |
| P1 | `ngộp thở` | Không ghi nhận | Ghi nhận khó thở |
| P1 | `Tào Tháo rượt`, `ỉa chảy` | Không ghi nhận | Ghi nhận tiêu chảy |
| P1 | `đi cầu hoài` | Câu trả lời chung chung | Hỏi phân lỏng, có máu hay khó đi; không tự ghi tiêu chảy |
| P1 | `Cổ họng tui ngứa ngáy` | Ghi "Ngứa da" | Hỏi ngứa trong họng hay ngoài da |
| P1 | `mỏi người`, `ê ẩm khắp mình`, `mất ngủ` | Không ghi nhận | Ghi đau nhức người, khó ngủ |
| P1 | `Đầu tui nó đau`, `Bụng tui nó đau` | Không ghi nhận | Ghi đau đầu, đau bụng |
| P1 | Đau đầu kèm sốt, không chóng mặt | Nói về choáng khi đứng dậy | Nội dung đau đầu không nhắc choáng |
| P1 | `Uống paracetamol được hông?` | Lặp lại tóm tắt hoặc câu chung | Nói rõ app không hướng dẫn thuốc, khi nào cần cấp cứu |
| P2 | `Không nhớ từ khi nào nữa` | Câu trả lời chung | Chấp nhận để trống thời điểm |

Test: `tests/test_phase_6_6_fixes.py` (12 test, có phản ví dụ). Toàn bộ 333 test đạt. Fixture cũ không bị sửa.

## Thay đổi liên quan đến Safety

Thêm một dấu hiệu `seizure_sign` (`co giật`, `giật kinh phong`), loại trừ giật mí mắt và giật cơ tay chân cục bộ. Ngưỡng và luật cũ giữ nguyên. Luật này chưa được người có chuyên môn y khoa thẩm định.

## Còn tồn tại, chưa sửa

- `Tui bị COVID-19.` trả lời ghép thêm một câu mời kể chung chung ở đầu.
- Một số câu ghép cụm thời gian chưa mượt: "khoảng Mấy nay", "là sau bữa".
- Nhiều người thân trong cùng phiên chưa có khóa định danh riêng.
- Fixture tổng hợp chưa có người rà soát thứ hai.
- Chưa có thẩm định lâm sàng. Kết quả thử ở trên là kiểm thử phần mềm.

## Chạy lại nghiên cứu mô hình bằng mã hiện tại

Run `artifacts/diagnosis-research/run-01` (27/12/2026), đủ 21 tổ hợp. Mã nguồn, dữ liệu và hash ghi trong `RUN_NOTE.txt`. Checkpoint và kết quả cũ giữ nguyên.

So với `artifacts/experiments.csv` và run `bao-ve-20261204`:

- Hai bộ UCI: các chỉ số trùng nhau (sai khác không quá 0,00005).
- DDXPlus: có 28 ô chỉ số khác. Nguyên nhân chưa được cô lập; mã huấn luyện hiện tại không khớp hash của run cũ.
- Mô hình được chọn theo validation: BernoulliNB (DDXPlus), ExtraTrees (Early Diabetes), Logistic Regression (Acute).

| DDXPlus BernoulliNB | Run cũ | run-01 |
|---|---|---|
| Validation Macro-F1 | 0,9964 | 0,9975 |
| Test Accuracy | 0,9953 | 0,9944 |
| Test Macro-F1 | 0,9953 | 0,9953 |
| Test Macro-F1, tối đa 3 triệu chứng | 0,3199 | 0,3004 |

Đề xuất cho báo cáo: dùng run-01 làm nguồn số liệu chính vì gắn được với mã hiện tại, và ghi rõ run cũ là lịch sử. Không trộn số của hai run trong cùng một bảng.
