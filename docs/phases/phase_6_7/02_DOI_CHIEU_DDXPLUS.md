# Phase 6.7 · Vì sao số DDXPlus khác nhau giữa các lần chạy

Ngày kiểm: 27/12/2026. Chỉ đọc dữ liệu và checkpoint, không huấn luyện lại, không ghi đè.

## Kết luận

Chênh lệch đến hoàn toàn từ **tập đánh giá**, không đến từ mô hình. Checkpoint ngày 10/11 và checkpoint `diagnosis-research/run-01` cho kết quả giống hệt nhau khi chấm trên cùng một tập.

| Checkpoint · tập test | Số mẫu | Đủ bằng chứng: Macro-F1 / Accuracy | Thiếu triệu chứng: Macro-F1 / Accuracy / Top-3 |
|---|---:|---|---|
| Cũ 10/11 · đầy đủ | 4.656 | 0,9953 / 0,9953 | 0,3199 / 0,4225 / 0,7431 |
| Cũ 10/11 · đã loại trùng | 3.912 | 0,9953 / 0,9944 | 0,3004 / 0,4094 / 0,7269 |
| run-01 · đầy đủ | 4.656 | 0,9953 / 0,9953 | 0,3199 / 0,4225 / 0,7431 |
| run-01 · đã loại trùng | 3.912 | 0,9953 / 0,9944 | 0,3004 / 0,4094 / 0,7269 |

## Nguyên nhân

- Mã ngày 10/11 (commit `068f9de`, hash trùng `9d19157c60` ghi trong `experiments.json` cũ) chọn mô hình trên toàn bộ validation và chấm trên toàn bộ 4.656 mẫu test.
- Từ commit `da5c750` (Phase 5), `ddx_study_roles` chia validation thành `tuning` (2.008) và `calibration` (1.979), đồng thời loại khỏi test mọi mẫu trùng ID, nhóm hoặc vector đặc trưng với train, tuning, calibration. Test còn 3.912 mẫu.
- 691 mẫu trong test cũ có vector đặc trưng đã xuất hiện trong train. Đây là rò rỉ dữ liệu ở lần chạy cũ.
- Phần huấn luyện (18.770 mẫu train, tham số, tăng cường dữ liệu, seed 42) không đổi. Phiên bản Python, scikit-learn, NumPy, joblib giống nhau.

## Dùng số nào trong báo cáo

Dùng `run-01` (test 3.912 mẫu, đã loại trùng). Không đặt số của hai giao thức vào cùng một bảng so sánh mô hình. Nếu cần nhắc số cũ thì ghi rõ là chấm trên test còn trùng với train.

## Giới hạn

- Macro-F1 0,9953 khi đủ bằng chứng là trên dữ liệu tổng hợp tiếng Anh, không phải hiệu quả lâm sàng.
- Khi thiếu triệu chứng, Macro-F1 chỉ khoảng 0,30. Vì vậy DDXPlus giữ trạng thái `research_only`.
- Lý do chọn BernoulliNB dựa trên tuning, không dựa trên test.

## Tái lập

`.\.venv\Scripts\python.exe -B -X utf8 artifacts/phase_6_7/ddx-compare/ddx_compare.py` (kết quả đã lưu ở `result.json` cùng thư mục).
