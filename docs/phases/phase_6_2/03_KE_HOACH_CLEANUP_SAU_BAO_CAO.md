# Danh mục đề xuất sau khi hoàn thành báo cáo

**Chưa duyệt và chưa thực hiện xóa, di chuyển hoặc đóng gói.** Workspace gốc là D:\NCTU\AI\medical_expert_system. Khi kết thúc các phase và báo cáo, chủ dự án duyệt danh sách thực tế một lần nữa. Không coi việc thiếu tham chiếu tĩnh là bằng chứng đủ để bỏ tệp.

| Nhóm | Minh chứng và cách xử lý dự kiến |
|---|---|
| Hiện trạng | [26.805 tệp kỳ 6.1](../../../artifacts/phase6/20261221-0010/evidence/inventory612.csv), [kiểm kê đầu 6.2](../../../artifacts/phase_6_2/bb5bc4ea-01/before/source.json). Tại thời điểm quét có 26.877 tệp ngoài Git internals, thêm 72 đường dẫn và thiếu 0 đường dẫn cũ. Số tăng có cả tệp của phiên đang chạy. Chỉ so đường dẫn, không suy ra nguyên vẹn byte từ số lượng. |
| Phải giữ | [21 mã băm trước](../../../artifacts/phase_6_2/bb5bc4ea-01/before/assets.csv) và [sau](../../../artifacts/phase_6_2/bb5bc4ea-01/after/assets.csv), data/raw, toàn bộ model, manifest, log train, kết quả gốc và revision, fixture, ghi chú, PDF, DOCX, ảnh, ZIP lịch sử, scripts và cấu hình CI. Cả tệp ignored cũng có giá trị. Giữ riêng dữ liệu người dùng và khóa cấu hình. Không đưa chúng lên Git. |
| Cache tái tạo | [4.273 ứng viên kỳ 6.1](../../../artifacts/phase6/20261221-0010/evidence/cleanup612.csv), 103.063.414 byte vào thời điểm đó. Xác minh đường dẫn, nguồn .py tương ứng, version Python và phụ thuộc trước khi duyệt. Chỉ xem xét bytecode tái tạo bằng import. Không coi số cũ là dung lượng thu hồi hiện nay. |
| Bộ thử và log trung gian | Giữ bằng chứng lỗi trước sửa, sau patch, sau fix1, trước và sau đổi oracle, lần mô phỏng tab sai và lần chạy lại. Sau báo cáo chỉ xem xét bản trùng có cùng hash khi mọi liên kết sổ lỗi còn truy xuất được. Không bỏ DB test có liên kết với case trước khi chốt thời hạn bảo quản. |
| Phụ thuộc ít xuất hiện | [Danh mục phụ thuộc](../../../artifacts/phase6/20261221-0010/evidence/dependencies612.csv). train.py, extension_training.py, scripts/package_demo.py, các engine/luật đối chứng và runner cũ không phải tất cả đều do Flask gọi. Chúng phục vụ CLI, kiểm thử, nguồn hiển thị hoặc tái lập. Giữ nguyên. Tệp MedQuAD trong artifacts có phụ thuộc runtime. |
| Mã nguồn | Chưa dời module. Ở HEAD ban đầu, app.chat_turn dài 861 dòng, nlp.extract_symptoms_with_context 304, chatbot.update_profile 274 và intent_router.route_turn 251 tính cả chú thích. Có chồng trách nhiệm xác định pending, ngữ cảnh và cập nhật hồ sơ. Tách parser, transition và hiển thị chỉ sau khi duyệt và đã so khớp toàn bộ trace. |

Khi có phê duyệt, đối chiếu lại chủ sở hữu, SHA, thể loại Git, nơi dùng trong Python/JS/CI/PowerShell và tài liệu. Cần có phương thức phục hồi cụ thể cho từng path. Mục chưa rõ nguồn hoặc quyền phân phối tiếp tục nằm nguyên tại chỗ.
