# Phase 6.0 · Nghiệm thu hội thoại trên Windows

**Đạt trong phạm vi kiểm thử kỹ thuật.** [Baseline](BASELINE.md) ghi môi trường, HEAD và cách tái hiện. Sau sửa, không còn lỗi P0/P1 tái hiện trong các ca đã khóa. Không có xác nhận độc lập về tính tự nhiên, độ bao phủ người dùng hay giá trị lâm sàng.

## Đối chiếu theo lượt

| Bộ | Phiên | Trước | Sau sửa | Sau tổ chức |
|---|---:|---:|---:|---:|
| Unit/API, không skip tại workspace | — | 278/278 | 287/287 | 289/289 |
| R600 | 20 | 30/54 | 54/54 | 54/54 |
| X600 | 10 | 10/14 | 14/14 | 14/14 |
| 5.3.7 bắt buộc | 24 | 75/75 | 75/75 | 75/75 |
| 5.3.7 đối chứng | 28 | 41/41 | 41/41 | 41/41 |
| 5.3.7 dài | 4 | 60/60 | 60/60 | 60/60 |
| 5.3.7 giữ riêng lịch sử | 15 | 31/31 | 31/31 | 31/31 |
| 5.3.6 theo bản phân xử | 159 | 558/558 | 558/558 | 558/558 |
| 5.3.6 gốc | 159 | 535/558 | 535/558 | 535/558 |
| 5.3.5 | 72 | 296/296 | 296/296 | 296/296 |
| 5.3.4 | 46 | 160/160 | 160/160 | 160/160 |
| 5.3.3 offline và mock | riêng từng chế độ | 57/57 mỗi bộ | 57/57 mỗi bộ | 57/57 mỗi bộ |
| Chrome lịch sử, 8 lượt chạy | — | 269/269 | 269/269 | 269/269 |

Dữ liệu theo ID có ở [trước sửa](../../../artifacts/phase6/20261221-0010/baseline/summary.json), [sau sửa](../../../artifacts/phase6/20261221-0010/after_fixes/final/summary.json) và [sau tổ chức](../../../artifacts/phase6/20261221-0010/after_reorganization/summary.json). Chín bài phát hành và hai bài đóng gói giải thích thay đổi discovery. Các bộ có giao nhau. Không cộng thành một tỷ lệ chung. 13/30 phiên mới đạt trọn vẹn trước sửa, sau sửa 30/30.

## Lỗi và quyết định kỹ thuật

[Sổ 29 dòng](loi.csv) đếm lần lỗi theo ID và lượt. 28 lượt sai ban đầu và một lỗi giao diện phát sinh trong phát triển. Có 2 P0, 22 P1 và 5 P2, tất cả đã tái kiểm tra đạt. Nhiều lượt là hậu quả cùng một nguyên nhân. Không xem 29 dòng là 29 nguyên nhân độc lập.

- **R600-01–04.** Trong conversation.py, tuổi tháng và sinh nhật 18 tuổi sắp tới không còn giữ tuổi người lớn. Khi không chắc, xóa tuổi chính xác và đánh giá lại ngay. Lời kể của con không cập nhật tuổi mình. Không dùng tuổi mặc định.
- **05–09, 20.** nlp.py tách phạm vi phủ định hai phía của “vì” trong cấu trúc mất ngủ, giới hạn cả context đưa cho assertion ML. Nhận ra lo sợ khác với tình trạng đã xảy ra. conversation.py nhận lời kể ngủ lại bình thường khi có căn cứ trước đó. Đối chiếu [parser sau sửa](../../../artifacts/phase6/20261221-0010/after_fixes/final/parser.json), [cảnh báo 06](../../../artifacts/phase6/20261221-0010/after_reorganization/release-final/web0/R600-06.png) và 07. 08 không tạo đau ngực dương, 09 vẫn phủ định ho. 20 giữ cảnh báo sau cập nhật tuổi. Không đổi ngưỡng Safety.
- **10–12.** Phục hồi phối hợp phụ thuộc ranh giới mệnh đề, giữ đối chứng “hết thuốc”, “hết cách”. Không áp nhãn ngứa da từ “ngứa cổ”. app.py hỏi lại vị trí và đóng câu phân biệt cũ khi không còn triệu chứng chính. Sửa biến trùng tên làm mã cough lọt vào nhãn phủ định. [Ảnh kiểm chứng](../../../artifacts/phase6/20261221-0010/after_reorganization/release-final/web0/R600-12-t2.png).
- **13–15.** app.py tạo đích presence từ lời kể chưa chắc. intent_router.py tạm dừng khi hỏi địa lý, quay về đúng người khi có ngữ cảnh. Ở 13, q1 tạm dừng, “Có” không tạo fact, “Quay lại” mở đúng đích ho, “Không” trả lời q1. chatbot.py tách lời thuật lại của bác sĩ, câu hỏi mức chắc chắn và yêu cầu xem lại kết quả.
- **16–19.** Bảo toàn lịch sử, thời điểm khởi phát và mốc đỡ riêng, rút căn cứ ho đã hết, cảnh báo đúng chủ thể mẹ. [Bản tóm tắt 17](../../../artifacts/phase6/20261221-0010/after_reorganization/release-final/web1/tom-tat-phien.txt). Kiểm tra tuổi qua profile API, SQLite và hành vi rút thẻ. Sidebar hiện hành không có trường tuổi riêng.

## Cổng và giới hạn

Cả 29 nhóm lịch sử giữ nguyên kết quả và tập ID lỗi. [Danh sách phân xử](doi_chieu_cu.csv) lưu các nhóm chồng lấn ở trạng thái REVIEW_REQUIRED. 23 lượt của 6 phiên gốc 5.3.6 gồm S536-27, D23, L03, L06, H04, H13. Giữ mã thoát 1 của bốn bộ chứa lỗi. Catalogue 1.237/1.302, gồm 18 lệch cho mỗi mã family_history, history_alcohol, swollen_legs và 6 neck_pain, 5 stiff_neck. Legacy gốc 158/329, có tiền tố người lớn 313/329. Không ép tuổi, tự xác nhận sốt hay gộp mốc thời gian để đổi kết quả. Hardening gốc 25/31, revision 31/31 do thay đổi hợp đồng difficulty_swallowing. Các sai lệch lịch sử còn cần người rà soát.

[Chrome](../../../artifacts/phase6/20261221-0010/after_reorganization/release-final/) chạy Flask thật, 61 SSE và 7 JSON trên 68 lượt. Kiểm tra nội dung, trạng thái loading, nút gửi và Enter, thẻ DOM, reload, dữ liệu phiên, khôi phục SQLite sau restart và [reset lúc chờ ở hai tab](../../../artifacts/phase6/20261221-0010/browser/final-edge/edge.json). Chế độ auto báo research_only. Không mở quyền quyết định cho ML.

[Replay](../../../artifacts/phase6/20261221-0010/evidence/replay.json) từ bản ghi Groq cũ đạt facts 18/21, intent 20/21. Giữ p53-06, 07, 17 để rà soát. [Mô phỏng timeout](../../../artifacts/phase6/20261221-0010/evidence/timeout.json) 296 lượt không lỗi, gồm 1 timeout thực sự được mô phỏng, 287 lượt cooldown, 8 lượt Safety ưu tiên. Unit bao gồm 429, lỗi parse và mất kết nối. Không chạy live vì không xác minh được hạn mức miễn phí. Không thay đổi provider, không gửi dữ liệu ra dịch vụ.

Giữ log thất bại trung gian. Lượt khóa nlp303 phát hiện app.py đang thay đổi, đã chạy lại đủ 29 nhóm trên bản cuối. Tiến trình bị ngắt sau lần tổ chức được tiếp nối trong retry, release-final và browser/reorg-retry. Mỗi ID chỉ được tính một lần. [Quy trình tái lập và giới hạn demo](../phase_6_1/KIEM_KE.md).
