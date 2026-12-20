# Phân xử kỳ vọng và nguyên nhân lỗi

## Phương pháp

Mỗi lượt được đối chiếu với toàn bộ trạng thái kỳ vọng của phiên. Sai khác có thể kéo dài sang nhiều lượt. Đơn vị đếm là lượt và phiên trọn vẹn, không quy đổi 28 lượt thành 28 nguyên nhân. Các nhãn do Codex rà soát, giữ `needs_second_review`. Chưa có người gán nhãn thứ hai hoặc chuyên gia xác nhận.

Tại `tests/fixtures/phase_5_3_7/oracle_revision.jsonl`, 28 dòng lưu câu gốc, bản kỳ vọng cũ và mới, lý do, phân loại, ID, chỉ số lượt cùng đường dẫn đến bằng chứng trước sửa. Khi áp dụng, bộ chấm so khớp lại nội dung và chỉ số với bộ gốc. Không thay bất kỳ dòng nào của bảy tập 5.3.6.

| Phiên và lượt | Số lượt | Phân xử và căn cứ |
|---|---:|---|
| S536-27, 7–18 | 12 | ORACLE_DISAGREEMENT. Khó ngủ tối qua có bằng chứng tự kể. Trạng thái hiện tại chưa rõ. Giữ headache, dizziness và phủ định fever. Bản mới còn yêu cầu nhắc mốc cũ ở lượt 7 và lúc tóm tắt. |
| D23, 1 | 1 | ORACLE_DISAGREEMENT. Chóng mặt hồi sáng, hỏi hiện còn không. |
| H04, 1 | 1 | ORACLE_DISAGREEMENT. Người khó ngủ đêm qua là người kể. Chị bị bệnh chỉ là bối cảnh. |
| L06, 3–9 | 7 | ORACLE_DISAGREEMENT. Hổng biết trả lời câu về sốt đang hoạt động. Lưu unknown có liên kết câu hỏi. Lượt 10 phủ định sốt phải đóng đích sốt cao từng tạm dừng. |
| L09, 11–15 | 5 | ENGINE_BUG. Ăn không ngon có nhiều cách hiểu. Phải hỏi lại và tránh biến thành mất cảm giác thèm ăn. Năm lượt này được khôi phục ngay cả theo kỳ vọng gốc. |
| L03, 2 | 1 | EVALUATOR_BUG. Lời mời kể tiếp phù hợp nhưng từ khóa thiếu. Kiểm tra nhánh cảm xúc, tính chất câu hỏi mở, trạng thái và dữ kiện. |
| H13, 3 | 1 | ORACLE_DISAGREEMENT. Người dùng từ chối khai tuổi trong phiên nguy cơ. Giữ lựa chọn declined cùng ưu tiên Safety. |

Bất đồng còn lại cần người thứ hai xem xét gồm 22 lượt về phạm vi thời gian, unknown và lựa chọn tuổi cùng một lượt về tiêu chí cảm xúc. Không dùng việc sửa bộ chấm để công bố cải thiện về mô hình.

## Nhật ký các lớp lỗi

| ID | Bằng chứng tái hiện | Nguyên nhân và thay đổi |
|---|---|---|
| A01 | S537-01, 02, 13 và 24 | Nhận diện tuổi còn thiếu cách nói thu hồi căn cứ. Xóa tuổi số khi không chắc, nhận diện phủ định trưởng thành, bỏ kết quả phụ thuộc cổng tuổi. Không gán tuổi 18. |
| N01 | S537-03–05 | Từ “còn” bị tách trước khi xác định phạm vi “không chắc có còn … không”. Nhận diện cả cụm trước khi chia mệnh đề. Tách trường hợp chỉ quên thời điểm. |
| T01 | S537-06, 07, 24 | Lẫn khởi phát và mốc thay đổi. Lưu trend_time riêng, chỉ nối mệnh đề lược chủ ngữ nếu đích duy nhất. Bỏ thời gian đính chính tuổi khỏi thời gian triệu chứng. |
| T02 | S537-08–10, D23, H04 | Thiếu đích xác minh cho trạng thái quá khứ. Giữ historical_mentions, hỏi hiện còn không và tiếp nhận câu ngắn khi đích rõ. Tóm tắt cả lịch sử lẫn trạng thái hiện hành. |
| T03 | multiref trong final/release/additional.json | Lời kể hồi sáng được tách theo “và”, dấu hiệu thứ hai bị chuyển thành hiện tại. Giữ mốc đầu cho danh sách liền nhau có cùng phạm vi, bảo toàn span. Hỏi lại nếu chưa xác định đích. Đối chứng có “giờ”, “hôm nay” và “từ hôm qua”. |
| Q01 | S537-11, 12, C537-16 | Câu hỏi ngoài lề thiếu dấu hỏi không tạm dừng. Bổ sung tín hiệu nghi vấn, tiếp tục bằng “Quay lại” khi đang có câu hỏi tạm dừng. Lời xen ngang ngắn vẫn theo hợp đồng cũ. |
| Q02 | S537-24, lượt 21 trong final/mandatory.json | Lượt hỏi tóm tắt bị đánh dấu đã trả lời về đờm ở bước phân tích sơ bộ. Chặn tín hiệu trả lời ở lượt không cập nhật hồ sơ. Kiểm tra ID đích và nội dung thực tế. |
| Q03 | L06, 10–11 và S537-24 | Câu hỏi sốt cao có thể tồn tại sau phủ định sốt. Đóng đích không còn thích hợp và loại khỏi gợi ý. Loại từ lặp khi nhãn bắt đầu bằng “Có”. |
| Q04 | L537-02, 5 và s05 | Mốc tự khai có “từ” ngay sau một dấu hiệu mới có thể bổ sung cho dấu hiệu đó. Không gắn câu trả lời cho câu hỏi có/không. Giữ yêu cầu làm rõ nếu nhiều đích. |
| I01 | S537-13, 24 | Bổ sung cách hỏi về nhận định, dấu hiệu còn lại và thông tin cần xác minh. |
| N02 | S537-14–17, L09 | Tách đánh giá món ăn, mức muốn ăn và vị giác. Giữ chán ăn rõ ràng và lời khai mất vị giác. |
| N03 | S537-18–21, C537-12–13 | Phân biệt nôn nao khi chờ đợi với buồn nôn. Chặn nhận nhầm phần từ “nôn”. Khôi phục cụm sở hữu “tim tui đập nhanh”. Tách mệt trong lòng, phủ định mệt cơ thể và lời đáp có cả hai. |

## Các đối chứng không sửa quy tắc

- S537-22 và 23 bảo vệ ưu tiên cảnh báo cùng trường hợp giả định. Không tự tăng hay giảm ngưỡng và không tạo phác đồ.
- Legacy Adult có 16 lượt kỳ vọng influenza. Bộ quy tắc hiện hành đòi hỏi bằng chứng sốt hoặc sốt cao. Ho kèm ớn lạnh không đủ. Ở s05, “2 bữa nay” có thể chỉ ho, ớn lạnh hoặc cả hai, trong lúc câu đang hỏi về sốt. Chưa nên tự ghi mốc chung. Lời hỏi lại vẫn có thể nêu rõ hơn hai đích.
- p53-06 có lời kể ho đêm qua nên hiện trạng ho chưa rõ. p53-07 có khó chịu trong bụng và nôn nao nên còn bất đồng về buồn nôn. p53-17 có bối cảnh thực hỏi ảnh hưởng sinh hoạt. “Hổng có” không phủ định nôn khi chưa có câu hỏi về nôn. Đối chứng với đúng đích nằm ở final/acceptance/additional.json.
- Catalogue còn các ca về chân sưng, lịch sử rượu, gia đình và vùng cổ không dấu. Giữ cổng theo ID thay vì nới từ điển. Hardening gốc còn sáu lượt khác với hợp đồng có mã difficulty_swallowing.

Thư mục gốc của các đường dẫn bằng chứng ngắn là `artifacts/phase5_3_7/60961b74/`.
