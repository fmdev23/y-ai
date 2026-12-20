# Danh mục bàn giao để chuẩn bị Phase 6

Mốc đối chiếu là `60961b74ccde917ef0768cd009726e021fdb0c6b` trên main. Đây là danh mục kiểm kê. Phase 5.3.7 giữ nguyên vị trí tài sản và chưa thực hiện dọn dẹp.

| Nhóm | Thành phần chính | Cần bảo toàn khi tổ chức lại |
|---|---|---|
| 1. Runtime | app.py, environment.py, storage.py, templates/, static/, requirements.txt | Flask, SQLite theo YAI_STORE_PATH, phiên, phản hồi SSE/JSON và trạng thái trình duyệt. Không đóng gói DB người dùng. |
| 2. NLP và suy luận | conversation.py, nlp.py, nlp_text.py, intent_router.py, chatbot.py, safety.py, turn_semantics.py, symptom_slots.py, semantic_reconciliation.py, response_plan.py, assertion_model.py, symptom_ranking.py, medical_entities.py, knowledge_base.py, knowledge_base/, diagnosis.py | Từ điển, span tiếng Việt, chủ thể, dữ kiện, nguồn tri thức, hỏi tiếp, cổng tuổi và Safety. Giữ engine.py và rules_vie.py để tái lập đối chứng. |
| 3. Provider | providers.py, semantic_cloud.py, cloud_api.py, shadow_mode.py | Tách cấu hình bí mật khỏi mã. Giữ mô phỏng, kiểm chứng phía backend và đường chạy offline. |
| 4. Nghiên cứu | train.py, diagnosis_training.py, diagnosis_data.py, extension_training.py, scripts/ | Gắn các lệnh huấn luyện và đánh giá với phiên bản tập dữ liệu. Giữ 21 tổ hợp của ba bài toán riêng. |
| 5. Checkpoint | artifacts/ddxplus_best.joblib, early_diabetes_best.joblib và acute_inflammations_best.joblib trong cùng thư mục, assertion_ml.joblib, assertion_mlp.joblib | Đối chiếu SHA-256 trước và sau khi đóng gói. Không lấy sự tồn tại của checkpoint làm bằng chứng ứng dụng sử dụng nó. |
| 6. Dữ liệu | data/raw/, data/datasets.json, data/ddxplus_model_manifest.json, artifacts/experiments.csv và experiments.json | Tôn trọng giấy phép, tách đầu vào gốc khỏi dữ liệu mô phỏng. Giữ cả tệp Git bỏ qua. |
| 7. Kiểm thử | test_app.py, tests/, tests/fixtures/, data/phase*.jsonl, scripts/check*.mjs, .github/workflows/ | Khóa fixture gốc và bản phân xử riêng. Chạy lại cổng offline, Chrome và so ID trước mọi thay đổi cấu trúc. |
| 8. Báo cáo | docs/architecture/PROJECT_STRUCTURE.md, docs/phases/, báo cáo NLP và thực nghiệm | Giữ liên kết từ quyết định đến ID và bằng chứng. |
| 9. Bằng chứng | artifacts/phase5_3_6/a23cdbb/, artifacts/phase5_3_7/60961b74/ | Giữ dữ liệu gốc, kết quả lần mở đầu, JSON, SQLite QA, nhật ký, ảnh và tổng hợp CSV. Kho local có bằng chứng không được Git theo dõi. |
| 10. Đề xuất kiểm tra sau | Cache Python, thư mục điều phối .codex/work/phase_5_3_7/, các lượt chạy thử trung gian | Chỉ xem xét sau khi xác minh khả năng tái lập, quyền sở hữu và bản lưu. Giữ các tập lệnh tổng hợp, các lần trượt, kết quả trước sửa và hồ sơ phân xử. |

Đầu mối kiểm kê chi tiết nằm ở `artifacts/phase5_3_7/60961b74/baseline/audit.json` và `preservation.json`. Khi bàn giao ra ngoài máy, rà lại dữ liệu riêng tư, thông tin phiên và quyền phân phối từng tệp. Không đưa khóa dịch vụ vào gói bàn giao.
