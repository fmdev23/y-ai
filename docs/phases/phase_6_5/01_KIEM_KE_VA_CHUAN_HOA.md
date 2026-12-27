# Phase 6.5 — Kiểm kê dự án và chuẩn hóa tài liệu

## Phạm vi và trạng thái đầu vào

Workspace duy nhất được dùng là D:\NCTU\AI\medical_expert_system. Trước khi sửa, nhánh là main, HEAD và origin/main cùng ở 36e3ea54764ea041fd3c59e0314c30400c895e8a; working tree sạch. Không pull, đổi nhánh, stage, commit hoặc push. Sau khi kiểm toán, working tree chỉ có các chỉnh sửa Phase 6.5 được liệt kê trong báo cáo kiểm thử; Git history và origin/main không đổi.

Đã đọc Master Prompt Phase 6.5, kiểm tra cấu trúc và inventory toàn bộ source do Git quản lý, các manifest, test, fixture, workflow và báo cáo lịch sử từ Phase 1 đến Phase 6.4. Phạm vi đọc/đối chiếu và dữ liệu đếm máy được lưu tại artifacts/phase_6_5/36e3ea5-01/source_inventory.json và dependency_map.json. Không đọc dữ liệu nhị phân lớn hoặc database người dùng; chỉ kiểm tra metadata, SHA-256 và trạng thái tải. Không sửa .env, dataset nguồn hoặc checkpoint.

## Kiểm kê và bản đồ trách nhiệm

| Khu vực | Trách nhiệm runtime | Phụ thuộc chính | Kiểm tra liên quan | Ghi nhận |
|---|---|---|---|---|
| app.py, environment.py, storage.py | Flask routes, session, cấu hình và SQLite | conversation, chatbot, safety, provider | test_app, Phase 6.2 restart, Phase 6.4 | Luồng chính hoạt động; không đổi schema hoặc database thật |
| nlp_text.py, nlp.py, medical_entities.py | Chuẩn hóa, nhận diện symptom, span, assertion và temporal context | medical metadata, assertion_model | Phase 3, Phase 5.3.7, clause boundaries, Phase 6.5 | Các span được so với văn bản gốc; không mở rộng từ điển hàng loạt |
| conversation.py, intent_router.py | Gán chủ thể, tuổi, chuyển facts và định tuyến intent/pending | NLP, symptom slots, safety | orchestration, release readiness, Phase 6.4, Phase 6.5 | Sửa đính chính tuổi và định tuyến câu hỏi xác nhận triệu chứng có điều kiện |
| chatbot.py, knowledge_base.py, knowledge_base/ | Assessment, câu hỏi tiếp theo, hướng dẫn có nguồn và phản hồi | facts, intent, KB, model corroboration | phase2, phase3, stress, clause boundaries | Không thêm bệnh/tri thức y khoa; DDXPlus vẫn research_only |
| safety.py | Nhận diện nguy cơ, ưu tiên cảnh báo và tách self/other | facts, subject, conversation state | Phase 1–6.4, safety probes | Không sửa ngưỡng hay quy tắc trong Phase 6.5 |
| diagnosis.py, diagnosis_data.py, diagnosis_training.py, engine.py, rules_vie.py | Nạp và đánh giá model, baseline suy luận và huấn luyện nghiên cứu | data manifests, checkpoint, KB | Phase 4, Phase 6.2–6.5 | Không huấn luyện; không gộp ba dataset |
| assertion_model.py | Phân tích assertion-state bằng từ điển hoặc checkpoint | joblib, nlp | Phase 5/6 tests, model runtime probe | LogisticRegression pipeline ml được chatbot gọi; MLP không được gọi trong runtime |
| providers.py, semantic_cloud.py, shadow_mode.py | Adapter và giới hạn provider tùy chọn | cấu hình môi trường, policy | Phase 5.3 mock/offline, timeout probe | Provider thật để disabled; không có request cloud |
| static/app.js, templates/ | Chat UI, SSE/JSON, chip trạng thái, session | Flask API, DOM | Playwright Chrome, browser regression | Kiểm tra 81 lượt, sidebar, reload và SQLite |
| scripts/, tests/, data/ | Huấn luyện, evaluator, fixture và manifests | source runtime, checkpoints | 22 nhóm regression và full unittest | Phase 6.5 fixture là development revision, không phải holdout |

Đồ thị import tĩnh có 360 cạnh và một SCC giữa một số module nghiệp vụ. Các import vòng này được trì hoãn bên trong hàm; import ứng dụng và unit baseline chạy được. Không có bằng chứng lỗi khởi động hoặc cần refactor cấu trúc, nên giữ nguyên entry points và đường dẫn runtime.

## Tài sản dữ liệu và mô hình

| Dataset/model | Vai trò nghiên cứu | Tệp/hash đã xác minh | Vai trò runtime thực tế |
|---|---|---|---|
| DDXPlus English v2 | Một trong 3 dataset; BernoulliNB là model được chọn trong manifest DDXPlus | data/raw/ddxplus-v2.zip, SHA-256 a46f2a7671223149b85b34c15674a4b985f793b1602a38712243a31d57127e67; artifacts/ddxplus_best.joblib, SHA-256 325d6c144f92c565768afecc48f2a911d343c76b02c7209001bb036c4093310c | DIAGNOSIS_MODEL=auto xác minh checkpoint nhưng trả trạng thái research_only vì runtime_policy rỗng; không xếp hạng/corroborate ca. training_commit là null; provenance UNKNOWN / NOT REPRODUCED |
| UCI Early Stage Diabetes | Dataset riêng; ExtraTrees được chọn trong kết quả nghiên cứu | data/raw/early_diabetes/diabetes_data_upload.csv SHA-256 fba09cdce359ada29bf87d8def1a7a32d956f793e2176c9fdcf7d004aba2f76e; artifacts/early_diabetes_best.joblib SHA-256 a161d8dad082c618cf4e0180fca89ee4d3fcd7f2c5d6c83f94320574b338a7a9 | Không được gọi trong chatbot |
| UCI Acute Inflammations | Dataset riêng; Logistic Regression được chọn trong kết quả nghiên cứu | diagnosis.data SHA-256 6862d26b3bf425012dba13d41a5647b3b4cafed73440639ab7635e3667bee6ec; diagnosis.names SHA-256 a22d671f93ebc63235896ee55cd442ffed05c0c4b65933df813ed88823a8d2e0; checkpoint SHA-256 e5e6453bc0fd76b238d5f2df597571aa48d9045bd1b88b18390fafb3c861efad | Không được gọi trong chatbot |
| Assertion LogisticRegression | Pipeline trạng thái triệu chứng | artifacts/assertion_ml.joblib SHA-256 0e26cecffa7ca3578cd2505777ce514c77954a6ac0ebf2722894a1d8a7b9fe2b | chatbot gọi assertion_model.analyse(..., ml) khi có mentions; trạng thái ready |
| Assertion MLP | Ứng viên nghiên cứu riêng | artifacts/assertion_mlp.joblib SHA-256 d24aade90d970384ed5ac2e976cbc32a426feb369601c332a5863c237066c0ef | Có thể load trong probe, nhưng chatbot không gọi mlp |

data/datasets.json và data/ddxplus_model_manifest.json không bị sửa. Metadata nguồn trong datasets manifest ghi các dataset DDXPlus và UCI là CC-BY-4.0. 15 tệp data/raw hiện diện có tổng kích thước 1.132.237.815 byte; các nguồn đầu vào bắt buộc nêu trên khớp hash manifest. data/raw/ddxplus.zip là đường dẫn tùy chọn không có trên máy; ddxplus-v2.zip hiện diện và khớp hash. Ma trận lịch sử 3 dataset × 7 họ thuật toán được giữ nguyên; không tuyên bố 21 model chạy đồng thời.

## Chuẩn hóa đã thực hiện

- Sửa 12 liên kết Python nội bộ trong 5 báo cáo lịch sử từ ../test_*.py sang ../tests/test_*.py. Kiểm tra lại 209 liên kết cục bộ trong 5 tài liệu này: 0 liên kết hỏng. Các chỉnh sửa chỉ đổi đường dẫn, giữ nguyên nội dung kết quả lịch sử.
- README.md được sửa để nói đúng rằng app.py không tự chuyển Python interpreter sang .venv; dùng Activate.ps1 hoặc gọi interpreter .venv trực tiếp.
- docs/architecture/PROJECT_STRUCTURE.md đã mô tả các module hiện hành, đường đi runtime, quy ước dữ liệu và lý do giữ entry points ở gốc. Không di chuyển source hoặc artifacts vì Flask, import, manifest và test lịch sử phụ thuộc đường dẫn hiện tại.
- Bốn tài liệu Phase 6.5 nằm trong docs/phases/phase_6_5. Evidence tái lập được lưu ngoài Git trong artifacts/phase_6_5/36e3ea5-01 theo .gitignore hiện hành.

## Giới hạn phải giữ nguyên

Tên đề tài Đồ án 2 chưa được xác nhận; không chọn một trong ba tên đang có. Fixture hội thoại tổng hợp Phase 3/6.4 vẫn needs_second_review; bộ rà soát mù đã chuẩn bị nhưng chưa có reviewer. DDXPlus training commit và quá trình training không tái lập được từ metadata hiện có. Không có đánh giá lâm sàng độc lập. Những giới hạn này không được suy diễn thành bằng chứng tổng quát hóa hoặc hiệu quả y khoa.

Bản đồ runtime chi tiết: docs/architecture/PROJECT_STRUCTURE.md. Kết quả test và artifact cụ thể: 02_BAO_CAO_KIEM_THU.md và 03_DANH_MUC_MINH_CHUNG.md.