# Y-AI · Nghiệm thu kỹ thuật Phase 6.4

Khởi tạo ngày 23/12, nghiệm thu cuối ngày 24/12/2026. Workspace duy nhất `D:\NCTU\AI\medical_expert_system`. Main, HEAD nền `bc506811dc21893d15ab41cd0051ea307ec786e0`, ban đầu sạch. Thay đổi chưa commit. Xem kết luận cuối báo cáo. [Nhật ký](CHECKPOINT.md) và [danh mục nghiên cứu](02_CHOT_MINH_CHUNG.md).

## Phạm vi và nguồn

- [Kiểm kê](../../../artifacts/phase_6_4/bc506811-01/before/source.json) gồm 31.430 đường dẫn ngoài .git tại đầu đợt, 294 tệp Git, 102 Python, 9 JS/MJS, 92 Markdown, 44 JSONL, 26 JSON, HTML, CSS, workflow và tài liệu khác. Kiểm tra tự động nội dung văn bản, cấu trúc AST, tham chiếu, JSONL, trích văn bản 4 PDF, đối chiếu tài liệu kiến trúc, báo cáo và checkpoint 6.2–6.3, đọc tập trung các đường xử lý. DOCX là tài sản nhị phân, tên đề tài đối chiếu danh mục trước. Không khẳng định rà thủ công từng dòng thư viện, dữ liệu lớn hoặc nhị phân. Không đọc hội thoại thật, không in bí mật.
- [Câu và kỳ vọng](../../../tests/fixtures/phase_6_4/scope.jsonl) được [khóa trước sửa](../../../tests/fixtures/phase_6_4/manifest.json), SHA-256 `5fa4e166f7192c8396271eb1e32c9964462616648c9b7bc10de85a49547e399e`. A01–32 nguyên văn trong đề bài. B01–18 do Codex thiết kế, ba phiên mỗi nhóm, cùng dữ liệu giả lập. Đều là development/regression đã mở và needs_second_review. Không dùng làm thước đo lâm sàng.
- [Test mới](../../../tests/test_clause_boundaries.py) gọi tests.evaluate_continuity.evaluate, score và chrome của 6.3, kế thừa các kiểm tra cũ, không thay fixture hoặc scorer cũ. Hành vi trả lời, khai bệnh, phủ định ngắn, đích câu hỏi, trạng thái, chủ thể, temporal, cờ, căn cứ ứng viên và persistence được kiểm tra phối hợp. A31 chấp nhận phủ định cho đúng đích đang hỏi hoặc giữ chưa rõ, không áp phủ định cho cả danh sách. A22 yêu cầu nhận 17 trong tình huống sửa tuổi rõ, ghi nhận baseline đã chặn được suy luận người lớn.
- Ở runtime, app.chat_turn đọc phiên rồi tách lời kể, xác định ý định và ngữ cảnh. nlp_text.TextView giữ ánh xạ ký tự khi nlp xử lý chủ thể, mệnh đề, trạng thái và thời gian. conversation xử lý câu hỏi đang chờ, thay đổi tuổi và hợp nhất facts. Kiểm tra nguy cơ ban đầu có thể ngăn bước semantic. Khi được phép, assertion_model, turn_semantics và semantic_reconciliation hỗ trợ kiểm chứng thông tin. intent_router, app và chatbot quyết định hành động. Safety được kiểm tra trên dữ kiện hợp nhất trước đánh giá KB và các giới hạn diagnosis. response_plan tạo phản hồi, storage lưu SQLite, SSE/JSON cập nhật static/app.js. Không sửa policy DDXPlus, KB, ngưỡng, quyền cloud hay điều kiện trưởng thành.

## Kết quả theo ID

[Sổ đối chiếu cuối 81 lượt](../../../artifacts/phase_6_4/bc506811-01/turns_final.csv) chứa câu gốc, kỳ vọng, vi phạm, trạng thái, phản hồi và ảnh. [Trước](../../../artifacts/phase_6_4/bc506811-01/before/auto.json) và [sau](../../../artifacts/phase_6_4/bc506811-01/acceptance/auto.json) được khóa theo scenario và turn. Trace assertion trước/sau ở [baseline](../../../artifacts/phase_6_4/bc506811-01/before/auto-info.json) và [nghiệm thu](../../../artifacts/phase_6_4/bc506811-01/acceptance/auto-info.json). Ảnh là ảnh cuối mỗi phiên, riêng lượt thứ hai có ảnh bổ sung.

| Bộ | Lượt trước | Lượt sau | Phiên đạt trọn trước | Phiên đạt trọn sau |
|---|---:|---:|---:|---:|
| A bắt buộc | 34/53 | 53/53 | 17/32 | 32/32 |
| B đối chứng | 21/28 | 28/28 | 11/18 | 18/18 |
| Cộng trên một chế độ | 55/81 | 81/81 | 28/50 | 50/50 |

[Trước sửa](../../../artifacts/phase_6_4/bc506811-01/before/red.txt) có 26 lượt vi phạm tại 22 phiên, gồm 8 lượt P0 và 18 lượt P1. Không phải 26 nguyên nhân khác nhau. Cột lượt lỗi dưới đây chỉ ghi những lượt trước sửa. Sau sửa tất cả ID trong bảng đạt.

| ID | Lượt lỗi | Nguyên nhân và cách sửa |
|---|---|---|
| A03/04/08, B01 · P0 | T01 | Phủ định hành động lan sang nguyên nhân, cả đau ngực và khó thở bị ghi absent. nlp._reason_links nhận biên lý do sau vị ngữ phủ định thay cho khuôn bắt buộc có “được/nổi”. A01/02/09 đối chứng. |
| A07/10, B03 · P1 | T01 | Bác lý do bị đọc thành phủ định dấu hiệu sau liên từ. Ngược lại, phủ định ho lan sang đau đầu. Tách “không phải vì/do” khỏi khai báo và giữ vế thực mới. Kiểm A06/11, B02. |
| A12/13/14, B04/05 · P1 | T01 | Mất nghi vấn ở mục thứ hai khi dùng với/hoặc/hay. Chỉ mở rộng danh sách có dấu hiệu chung, dừng ở lời xác nhận, phủ định, thời điểm hoặc chủ thể mới. A15 hỏi lại khó thở, A16 và B06 ưu tiên biểu hiện thật. |
| A18/19, B07 · P1 | T01 | Thiếu mốc tuần/tháng và phạm vi hồi phục nhiều dấu hiệu. Dùng chung chỉ dấu thời gian. Chỉ cho phép hồi phục chung khi một danh sách quá khứ rõ ràng nối trực tiếp và không có bằng chứng nghi vấn xen giữa. A17/B08/B09 đối chứng đã hết một mục, tiếp diễn và quá khứ. |
| A20/21 · P0, A22 · P1 | T02–03 | Giữ tuổi 30 khi lược đơn vị trong ngữ cảnh sửa tuổi hoặc có trợ từ cuối câu. conversation.age_statement và _age_group thu hồi tuổi cũ và ứng viên ngay, lưu nhóm minor khi chưa đủ 18. Cho phép đảo vị trí lời khai và tuổi cũ bị bác. B10–12 giữ riêng số ngày và tuổi người thân. A23 xác nhận lại bằng tuổi có đơn vị. |
| A25, B14 · P1 | A25/T03–04, B14/T03 | So toàn câu làm mô tả họng vẫn hoạt động. conversation.itch_location xét vế hồi phục riêng, giữ ho/sốt thuộc vế sau. A24/26, B13/15 kiểm phủ định, chưa hết và người thân. Không tạo mã triệu chứng mới. |
| A27, B16 · P1 | T02 | Câu hỏi thuần về bệnh bị biến thành suspected hoặc lạc tuyến. chatbot.concern_topic kiểm tra toàn ý hỏi và khớp tên trong từ vựng hiện có trước khi ghi lời khai. A28/29, B17/18 phân biệt nghi ngờ, lời bác sĩ và cảnh báo thật. |

A05 dùng restlessness theo tên hiển thị “Khó ngủ / trằn trọc”, không chẩn đoán bất an cảm xúc. A30 đính chính đúng khó thở, không đảo đau ngực. A31 chỉ đổi ho từ chưa rõ thành absent khi câu hỏi cũ nhắm vào ho. A32 lưu cảnh báo người thân tách khỏi self.

### Lỗi phát hiện thêm sau vòng đầu

Vòng fix1 đạt 81/81 nhưng thử thêm phát hiện mất phủ định đau tai, đỏ mắt và sai cả trạng thái ho phía sau. Đối chiếu parser tại HEAD bằng git show trong bộ nhớ xác nhận ba hồi quy do “tai/tại”, “đỏ/do” bị trùng sau bỏ dấu. Câu “Tui không đo được nhiệt độ vì đau đầu” đã sai trước đó. [Bốn lỗi kiểm thử](../../../artifacts/phase_6_4/bc506811-01/fix1/homographs.log) được chặn bởi test_connector_spans cùng đối chứng giả định. Vòng sau đối chiếu ký tự gốc theo offset và bảo vệ cụm triệu chứng trong từ điển khi từ nối đa nghĩa. Kiểm tra cả text[start:end] == evidence. Giữ giới hạn vị ngữ ngắn để tránh vượt quá nhiều mệnh đề. Câu không dấu và nhiều chủ thể lồng nhau vẫn có thể mơ hồ.

## Hồi quy và kiểm tra trên bản cuối

Từ lượt đầu sang bản cuối, bộ 6.4 tăng từ 55/81 lên 81/81 lượt, từ 28/50 lên 50/50 phiên hoàn chỉnh. Mỗi hàng là lượt chạy lại qua HTTP và Chrome 158.0.8127.108.

| Chế độ | Trước API | Sau API | Trước Chrome | Sau Chrome | Phiên sau qua SQLite |
|---|---:|---:|---:|---:|---:|
| Auto, assertion model có sẵn | 55/81 | 81/81 | 55/81 | 81/81 | 50/50 |
| Fallback, thiếu checkpoint assertion | 55/81 | 81/81 | 55/81 | 81/81 | 50/50 |
| Timeout được tiêm trong tiến trình thử nghiệm | 55/81 | 81/81 | 55/81 | 81/81 | 50/50 |

[Sổ CSV cuối 81 lượt](../../../artifacts/phase_6_4/bc506811-01/turns_final.csv), [thống kê theo chế độ](../../../artifacts/phase_6_4/bc506811-01/stats_final.json) và [kiểm tra chéo](../../../artifacts/phase_6_4/bc506811-01/regression_final.json) chứa kết quả từng lượt và trạng thái. Tập có 32 kịch bản theo prompt và 18 đối chứng, tổng cộng 50 phiên, 81 lượt. Ba chế độ dùng cùng input. Nhãn được tạo trong dự án và chưa có người gắn nhãn độc lập.

Mỗi chế độ Chrome ghi 76 lượt SSE, 5 lượt JSON, 50 phiên SQLite và ảnh giao diện. Không phát hiện lỗi console hoặc lỗi trang. Auto ghi 32 lời gọi điều phối rule, assertion model `ready` trong 20 lượt đủ điều kiện và 0 lượt gọi `rank_scores` DDXPlus. Fallback có 20 lượt `not_trained`, vẫn giữ 32 lần điều phối rule. Lỗi provider được tiêm cục bộ. UI loss ghi 3 timeout, 15 lượt `safety_first` và 63 lượt cooldown qua ba process độc lập. Đây là số lượt trong bài kiểm thử, không phải lưu lượng người dùng.

[Ảnh Chrome A03](../../../artifacts/phase_6_4/bc506811-01/acceptance/web_auto/web0/A03.png), [A20](../../../artifacts/phase_6_4/bc506811-01/acceptance/web_auto/web0/A20-T02.png), [A25](../../../artifacts/phase_6_4/bc506811-01/acceptance/web_auto/web34/A25.png), [reset giữa phản hồi](../../../artifacts/phase_6_4/bc506811-01/browser/acceptance_edge/reset.png) và [tải lại trang](../../../artifacts/phase_6_4/bc506811-01/browser/acceptance_edge/reload.png) là minh chứng tiêu biểu. Hai tab được kiểm tra riêng. Reset hoặc reload ở một tab không nhập facts của tab còn lại.

### Safety và mô hình

| Nhóm trên 81 lượt kỹ thuật | Trước TP/TN/FP/FN | Sau TP/TN/FP/FN |
|---|---:|---:|
| Cờ nguy cơ trên hồ sơ self | 10/67/0/4 | 14/67/0/0 |
| Cờ người khác | 1/80/0/0 | 1/80/0/0 |

Đây là đối chiếu với nhãn fixture, không đo an toàn lâm sàng. Đã kiểm lại cảnh báo qua đổi chủ đề, đính chính, lời kể về người khác và triệu chứng vừa hồi phục. Thêm lời nhắc có nguồn khi đau ngực và khó thở cùng được ghi là đã hết, không đổi ngưỡng khẩn cấp. Model auto có SHA-256 `325d6c144f92c565768afecc48f2a911d343c76b02c7209001bb036c4093310c`, trạng thái DDXPlus `research_only`, policy được duyệt rỗng. Không thay checkpoint, không huấn luyện. Điểm model không hiển thị như xác suất mắc bệnh.

### Hồi quy lịch sử

Unit/API tại HEAD trước sửa đạt 307/307. Bản cuối đạt 309/309, không skip, trong 75,12 giây. Bộ xác minh theo ID cho thấy 29 nhóm lịch sử Phase 1 đến Phase 6.3 giữ nguyên kết quả đã niêm phong tại mốc 6.3. Phase 6.3 đạt 108/108 lượt cho từng mode, X26 4/4, Phase 6.2 đạt 124/124 với model auto, 48/48 bài timeout và 236/236 Chrome gộp Phase 6.2/6.3.

Các nhóm chính khác đạt Phase 1 96/96, Phase 2 133/133, Phase 2.1.1 development 15/15, regression 42/42, holdout kỹ thuật 18/18, Phase 2.1.2 104/104, Closure Screenshot 12/12, Closure Holdout 41/41, Hardening revision 31/31, Phase 3 39/39, Phase 3 Follow-up 33/33, 5.3.6 revision 558/558, Phase 6.0 68/68 và X26 4/4.

Các sai lệch gốc được giữ đúng trong hồi quy. Phase 5.3.6 original 535/558, Hardening gốc 25/31, NLP Catalogue 1237/1302, Legacy 158/329 và Legacy Adult 313/329. Bản 5.3.6 revision đạt 558/558. Catalogue còn 65/1302 sai khác theo fixture cũ. Các số này không gộp vào điểm Phase 6.4. Bộ mới đã mở trong quá trình phát triển, không được gọi là holdout mù.

### Hiệu năng

Năm tiến trình mới trên cùng máy và cùng workload trước/sau. Cold là lượt đầu đo được trong process, Chrome là lượt đầu qua UI. Warm gộp 305 lượt API và UI gộp 160 lượt.

| Phép đo | Trước p50/p95 ms | Sau p50/p95 ms | Số mẫu sau |
|---|---:|---:|---:|
| API cold | 378,26 / 648,91 | 189,28 / 244,27 | 5 |
| API warm | 33,69 / 64,33 | 18,39 / 37,46 | 305 |
| Chrome lượt đầu | 1425,60 / 1765,19 | 355,85 / 392,29 | 5 |
| UI warm | 200,00 / 348,46 | 89,46 / 129,07 | 160 |
| Khởi tạo model | 3049,42 / 3801,90 | 1523,08 / 2279,83 | 5 |
| Import ứng dụng | 1164,25 / 1367,89 | 496,76 / 673,35 | 5 |

Số đo theo function nằm trong [metrics trước](../../../artifacts/phase_6_4/bc506811-01/before/perf/metrics.json) và [metrics sau](../../../artifacts/phase_6_4/bc506811-01/acceptance/perf/metrics.json). Mỗi median dựa trên năm process. Chưa đo RSS peak hay CPU theo process, nên không kết luận mức RAM hoặc CPU đã giảm.

## Files và tái lập

Thay đổi source ở `app.py`, `chatbot.py`, `conversation.py`, `nlp.py`. Thêm `tests/test_clause_boundaries.py` và fixture khóa trước sửa ở `tests/fixtures/phase_6_4/`. Ba tài liệu trong thư mục này ghi nghiệm thu, danh mục nghiên cứu và checkpoint. Không sửa Knowledge Base, dataset huấn luyện, model, `.env`, UI source hoặc workflow CI. Không commit, push hay huấn luyện.

21/21 tài sản nghiên cứu có hash trùng trước/sau. DB chỉ được đối chiếu metadata. DDXPlus giữ đúng hash. [Manifest kiểm thử](../../../artifacts/phase_6_4/bc506811-01/manifest_final.json) lưu fingerprint và hash files. [Chỉ mục hash evidence](../../../artifacts/phase_6_4/bc506811-01/index_final.json) không chứa nội dung DB. Lượt đầu kiểm tra đa tab timeout trong test runner dù Flask ghi HTTP 200. Log được giữ tại `browser/after_edge/`. Lần chạy lại ở `browser/acceptance_edge/` qua. Kết luận dựa trên lần chạy lại.

Lệnh tái lập trên Windows, tại workspace gốc:

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Get-Location).Path
$env:CHAT_PROVIDER = 'disabled'
$env:ALLOW_CLOUD_CHAT = 'false'
$env:DIAGNOSIS_MODEL = 'auto'
$env:YAI_BROWSER_HEADLESS = '1'
$env:YAI_PLAYWRIGHT_PATH = (Resolve-Path 'artifacts/phase5_2/browser-driver/node_modules/playwright').Path
& .venv/Scripts/python.exe -B -m unittest -v
& .venv/Scripts/python.exe -B -m tests.test_clause_boundaries artifacts/phase_6_4/<run>/web --chrome
& .venv/Scripts/python.exe -B -m tests.test_clause_boundaries artifacts/phase_6_4/<run>/timeout --timeout
```

Lần nghiệm thu dùng DB SQLite riêng qua `YAI_STORE_PATH`. Evidence nằm trong `artifacts/phase_6_4/bc506811-01`.

## Kết luận

**ACCEPTED TECHNICAL trong phạm vi kiểm thử đã chạy.** Không còn P0/P1 của fixture 6.4. Các mode API và Chrome đạt, 29 nhóm lịch sử khớp mốc 6.3, asset hashes giữ nguyên, app và SQLite được kiểm tra. Đây không phải kiểm định y khoa hoặc bằng chứng bao quát người dùng thật. Nhãn cần người thứ hai rà soát, tên đề tài chính thức cần chủ dự án xác nhận với giảng viên. Chưa viết báo cáo Đồ án 2, chưa cleanup tài sản và dừng tại Phase 6.4.

