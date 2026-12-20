# Y-AI 5.3.7 · Phân biệt ngữ nghĩa và ổn định ngữ cảnh

## Phạm vi

Tiếp quản tại `D:\NCTU\AI\medical_expert_system`, nhánh main, HEAD `60961b74ccde917ef0768cd009726e021fdb0c6b`. Ban đầu `git status --short --branch` chỉ có `## main...origin/main`. Mã sửa nằm trong working tree. Không tạo nhánh, commit hay push.

Đã đối chiếu báo cáo 5.3.5 và 5.3.6, bảy tập stress cũ, sổ lỗi 5.3.6, cấu trúc dự án, runner, mã xử lý hội thoại và workflow. Danh mục 177 tệp đã kiểm kê ở `baseline/audit.json`. Đường dẫn bằng chứng trong bộ báo cáo này tính từ `artifacts/phase5_3_7/60961b74/`.

## Quyết định kỹ thuật

1. Giữ facts trong hồ sơ hội thoại làm nguồn cho trạng thái hiện hành. Lưu bằng chứng quá khứ trong historical_mentions. Phân biệt điều từng xảy ra, điều đang xảy ra và chưa biết. Câu trả lời ngắn cần một đích đang hợp lệ.
2. Tách khởi phát khỏi diễn tiến. Khi ho bắt đầu từ sáng rồi đỡ từ trưa, lưu cả hai mốc riêng cho ho. Không truyền mốc sang đau đầu. Khi có nhiều dấu hiệu trong cùng một cụm quá khứ, giữ phạm vi thời gian đến khi gặp dấu hiệu chuyển thời điểm.
3. Kiểm tra lại điều kiện tuổi khi người dùng rút căn cứ. Khi tuổi chưa chắc chắn, giữ ho và sổ mũi nhưng bỏ thẻ kết quả áp dụng cho người lớn. Đính chính tuổi không trở thành lời khai thời gian bị bệnh.
4. Phân biệt lời xen ngang và câu hỏi đổi chủ đề. Khi người dùng chủ động quay lại, nhắc câu hỏi còn hiệu lực với cùng ID. Chỉ gắn metadata trả lời sau khi xác định lượt có thể cập nhật hồ sơ.
5. Giữ Safety và điều kiện hiển thị phía backend. Không thay ngưỡng, quy tắc bệnh, tập huấn luyện hay checkpoint. Không thêm provider hoặc dependency. Không phát sinh chi phí gọi mô hình trong đợt kiểm tra.

## Minh họa qua các phiên đã chạy

- S537-12 có câu hỏi xác minh ho. Chuyển qua Python rồi đáp “Không” chưa phủ định ho. “Quay lại” khôi phục q1. “Có” ở lượt 5 mới xác nhận ho.
- S537-24 dài 22 lượt. Sau khi tạm đổi chủ đề và khai lại tuổi, bản tóm tắt ở lượt 20 phân biệt ho hiện còn, sốt đã phủ định, chóng mặt đã hết, đau họng và tình trạng khó ngủ hiện chưa rõ. Lịch sử có chóng mặt hồi sáng, khó ngủ tối qua. Ho khởi phát từ hôm qua và đỡ từ trưa nay. Hỏi các dấu hiệu đang còn ở lượt 21 không xác nhận đờm.
- Đối chứng sau khi kể đau ngực trong quá khứ giữ trạng thái hiện tại chưa rõ. Khi xác nhận còn đau rồi khai khó thở dữ dội, ứng dụng ưu tiên cảnh báo. Không suy luận tính an toàn lâm sàng từ kết quả này.

## Thay đổi trong dự án

| Tệp | Trách nhiệm |
|---|---|
| app.py | Điều phối câu trả lời, chuyển chủ đề, đóng câu hỏi thừa, hỏi lại dấu hiệu quá khứ và mốc tự khai. |
| conversation.py | Thu hồi tuổi, xử lý đích quá khứ và câu đáp về mệt thể chất. |
| nlp.py | Phạm vi “có còn”, thời gian trong danh sách, khẩu vị, nôn nao, nhịp tim, mệt lòng và xu hướng. |
| chatbot.py | Ý định đánh giá, tóm tắt, diễn tiến, thời gian và lựa chọn câu hỏi. |
| intent_router.py | Quay lại ngữ cảnh, chờ đợi, phân biệt thức ăn và thèm ăn. |
| tests/evaluate_stress.py | Tận dụng runner hiện hành, xác minh khóa dữ liệu, chấm phiên bản mới và đối chiếu Chrome. |
| tests/test_stress.py | Bỏ yêu cầu tái tạo sai lệch cũ như điều kiện pass. Thay bằng kiểm tra dữ kiện đúng, liên kết câu hỏi, thay đổi bằng chứng, thời gian và cảnh báo. |
| tests/fixtures/phase_5_3_7/ | mandatory.jsonl, contrastive.jsonl, long_dialogues.jsonl, holdout.jsonl, oracle_revision.jsonl và manifest.json. |
| .github/workflows/yai-offline-tests.yml | Thêm kiểm tra API, mô phỏng offline và Chrome thủ công. Giữ pipefail và cổng ID Catalogue. |
| docs/phases/phase_5_3_7/ | Bốn tài liệu gồm báo cáo, phân xử, nghiệm thu và danh mục chuyển giao. |

Các chương trình điều phối cục bộ trong `.codex/work/phase_5_3_7/` phục vụ kiểm kê, chụp baseline, chạy nhiều suite và tổng hợp bằng chứng. Không sử dụng chúng làm phụ thuộc của runtime hoặc CI.

## Cách đọc kết quả

Xem [phân xử](02_PHAN_TICH_ORACLE_VA_LOI.md), [kết quả cuối](03_KET_QUA_NGHIEM_THU.md) và [danh mục chuyển giao](04_DANH_MUC_CHUYEN_GIAO_PHASE_6.md). Dữ liệu kiểm thử là tình huống kỹ thuật. Độ tự nhiên, khả năng tổng quát hóa trên người dùng thật và hiệu quả lâm sàng cần được đánh giá riêng.
