# Y-AI Phase 6.2 · Nghiệm thu kỹ thuật

**ACCEPTED trong phạm vi kiểm thử cục bộ.** Không còn P0/P1 mở trong các phiên 6.2 đã kiểm tra. Chưa thẩm định lâm sàng, chưa có người gán nhãn thứ hai. Các bất đồng lịch sử, chất lượng diễn đạt và cloud live có giới hạn riêng bên dưới. [Ma trận minh chứng](02_MINH_CHUNG_BAO_CAO.md) và [danh mục đề xuất sau báo cáo](03_KE_HOACH_CLEANUP_SAU_BAO_CAO.md) phục vụ chuẩn bị Đồ án 2. Chưa viết cuốn báo cáo.

## 1. Mốc và phương pháp

- Ngày 21/12/2026, chỉ dùng D:\NCTU\AI\medical_expert_system trên main, HEAD bb5bc4ea0513538c569278eb4fbfb12e1600223f. Trước sửa git status sạch. Đã xác nhận repo [fmdev23/y-ai](https://github.com/fmdev23/y-ai) có nhánh mặc định main qua GitHub. Cấu hình origin fetch/push vẫn là URL Medical_ExpertSystem.git. Không thay cấu hình, không xác nhận đồng bộ SHA từ xa. Không stage, commit, push, tạo ZIP, chạy bản demo hay huấn luyện.
- [Lần chạy bb5bc4ea-01](../../../artifacts/phase_6_2/bb5bc4ea-01/) dùng Windows, venv Python 3.14.3, Flask 3.1.3, NumPy 2.4.4, scikit-learn 1.8.0, joblib 1.5.3, Playwright 1.62.1 và Chrome cài trên máy 158.0.8127.108 headless. pip check đạt. [Danh sách gói](../../../artifacts/phase_6_2/bb5bc4ea-01/before/packages.json).
- [Chỉ mục đầu kỳ](../../../artifacts/phase_6_2/bb5bc4ea-01/before/source.json) bao phủ 280 đường dẫn tracked, trong đó 99 Python, 85 Markdown, 42 JSONL, 24 JSON, 8 MJS, 4 PDF và 1 DOCX. Đọc bằng công cụ, duyệt AST, thống kê import, lời gọi, tài liệu và fixture, rồi rà thủ công các nhánh liên quan. Đã trích văn bản PDF và kiểm tra đề cương DOCX riêng. Không có tệp tracked bỏ ngoài kiểm kê. Không tuyên bố đã đánh giá thủ công từng dòng, toàn bộ bố cục, mã thư viện, dữ liệu lớn, DB thật hay nội dung bí mật. Không coi thiếu import tĩnh là mã chết.
- [Băm trước](../../../artifacts/phase_6_2/bb5bc4ea-01/before/assets.csv) và [băm sau](../../../artifacts/phase_6_2/bb5bc4ea-01/after/assets.csv) bằng Get-FileHash khớp 21/21, gồm assertion_ml, assertion_mlp, ba checkpoint bệnh, dữ liệu và manifest. [Metadata DB trước](../../../artifacts/phase_6_2/bb5bc4ea-01/before/db.csv) và [sau](../../../artifacts/phase_6_2/bb5bc4ea-01/after/db.csv) trùng tên, byte và thời gian sửa. Không đọc hội thoại thật.
- git apply --check thành công trên HEAD. Chỉ áp candidate sau khi tái hiện. [Bản khóa](../../../tests/fixtures/phase_6_2/manifest.json) và [câu nhập](../../../tests/fixtures/phase_6_2/scope.jsonl) gồm 26 phiên S62 nguyên văn, 14 cặp P62 và 4 phiên dài L62, mỗi phiên 12 lượt. Codex tạo đối chứng, tất cả needs_second_review. P62-13a/b và 14a/b mở lần đầu sau chốt runtime. Không gọi các tập đã mở là unseen.
- Lần kiểm tra đầu của harness phát hiện băm bytes CRLF khác LF. Chuẩn hóa đọc UTF-8 xuống dòng LF và giữ hash Windows cũ. CI cục bộ lần đầu thu thêm test đang viết, lỗi khóa ở bước 00, 25 bước còn lại đạt. Unit gốc 289 đã chạy riêng trước khi tạo test. [Oracle v1](../../../artifacts/phase_6_2/bb5bc4ea-01/before/oracle-v1.jsonl) cho 80/124, có lỗi L62-02/5 đòi common_cold cho người 16 tuổi. V2 chỉ đổi ứng viên lượt này thành rỗng trước khi vá runtime. Chấm lại cùng dữ liệu gốc, 81/124. [43 subtest đỏ](../../../artifacts/phase_6_2/bb5bc4ea-01/before/red.log). Không sửa fixture cũ hoặc nới điều kiện đánh giá.

## 2. Chất lượng hội thoại

Mỗi ô ghi lượt đạt và phiên trọn vẹn. Một phiên đạt khi mọi lượt đều đạt. Các lượt kiểm chứng cùng kịch bản ở nhiều chế độ không phải mẫu mới.

| Nhóm | HEAD, oracle v2 | Chỉ candidate | Cuối |
|---|---|---|---|
| S62 bắt buộc | 29/52 · 11/26 | 42/52 · 22/26 | 52/52 · 26/26 |
| P62-01 đến 12 | 12/24 · 12/24 | 23/24 · 23/24 | 24/24 · 24/24 |
| L62 dài | 40/48 · 1/4 | 46/48 · 3/4 | 48/48 · 4/4 |
| Phát triển, assertion sẵn sàng | 81/124 · 24/54 | 111/124 · 48/54 | 124/124 · 54/54 |
| Phát triển khi không tìm thấy assertion | 82/124 | Chưa đo | 124/124 |
| Mô phỏng timeout trên L62 | 40/48 | 46/48 | 48/48 |
| P62-13 và 14 giữ lại | Chưa mở | Chưa mở | 4/4 · 4/4 lần đầu |

[Trước](../../../artifacts/phase_6_2/bb5bc4ea-01/before/detail.json) · [chỉ patch](../../../artifacts/phase_6_2/bb5bc4ea-01/patch/auto.json) · [sau](../../../artifacts/phase_6_2/bb5bc4ea-01/after/detail.json) · [mở lần đầu](../../../artifacts/phase_6_2/bb5bc4ea-01/challenge/detail.json) · [bảng đếm](../../../artifacts/phase_6_2/bb5bc4ea-01/totals.json). Mỗi ID/lượt liên kết parser, nhãn assertion độc lập, đối chiếu semantic, facts, profile, pending, Safety, quyết định, nội dung API và độ trễ Chrome. Dấu # trong CSV chỉ ID tra cứu trong JSON.

### Sổ lỗi và nguyên nhân

[Sổ 47 dòng](../../../artifacts/phase_6_2/bb5bc4ea-01/loi.csv) gồm 43 lượt lỗi trước patch (13 P0, 30 P1) và 4 phát hiện kiểm tra bổ sung sau fix1 (1 P0, 3 P1). Đơn vị là lần lỗi trong phiên, có cả hậu quả dây chuyền. Không diễn giải là 47 lỗi gốc độc lập. Các nhóm dưới đây có đối chứng trong [test patch](../../../tests/test_scope_boundaries.py) và [test hội thoại](../../../tests/test_context_scope.py).

| Mã | Ca điển hình và cơ chế | Thay đổi |
|---|---|---|
| NEG-CAUSE | S62-01–07, P62-04b, L62-04/10–12. Phủ định hoạt động bị cản trở phủ luôn nguyên nhân | nlp._assertion_views tách hoạt động và nguyên nhân, bảo toàn offset và phủ định thực bên phải, gồm S62-08, 22 và 23 |
| FEAR, PAST | S62-09, 11 và P62-04a. Mất phạm vi chưa chắc hoặc thời quá khứ ở dấu hiệu sau chữ “và” | Truyền phạm vi trong danh sách tới khi gặp mốc hiện tại. S62-10 và 12 xác nhận lại vế hiện tại |
| AGE-MINOR, AGE-UPDATE | S62-13–15, 26 và L62-02. Tuổi cũ làm giữ kết quả người lớn, hoặc chỉ thu hồi mà bỏ số mới | conversation.age_statement và _age_group nhận mốc sinh nhật, nhóm tuổi và số thay thế có chủ thể sau khi bác tuổi đã biết. Lượt tuổi 17 thu hồi ứng viên. Không nhận số lần thành tuổi |
| LOCATION | S62-16/17, P62-10a, L62-03. Câu hỏi không có đích, “ngứa” bị quy thành ngứa da | app.chat_turn, conversation.itch_location, nlp.THROAT_ITCH và chatbot.compose_reply. Câu hỏi thuần vị trí dùng itch_location. Da ngoài cổ vào itching. Trong họng chỉ ghi mô tả có lượt và bằng chứng trong profile, đưa vào cả hai dạng tóm tắt, không thêm mã bệnh |
| WORRY, CERTAINTY | S62-18/2–3. Tâm sự lấn câu hỏi bệnh hoặc nhận câu hỏi thành bệnh tự nghi | chatbot.assessment_question_intent, concern_topic và dialogue_reply dùng thuật ngữ sẵn có, nêu giới hạn và căn cứ phiên, không tự xác nhận bệnh |
| AFFECT | X62-08/1. “Lo lắng và khó thở dữ dội” bị coi toàn bộ là nỗi sợ | nlp._CAUSE_FEAR phân biệt liên kết hai biểu hiện với “lo bị…”. [Kiểm thử trực tiếp sau sửa](../../../artifacts/phase_6_2/bb5bc4ea-01/browser/literal2/E62-02.png) |
| AMBIGUOUS, CLEAR, FEAR-ASK | X62-00/2, 02/3, 07/1. “Có” không phân giải được vị trí, mô tả họng còn sau khi hết, hỏi thời gian thay vì xác minh khó thở | Hỏi lại đúng lựa chọn, thu hồi mô tả đã hết và ưu tiên xác minh dấu hiệu chưa rõ. [Ca đỏ](../../../artifacts/phase_6_2/bb5bc4ea-01/fix1/red.log) và [kiểm tra lại](../../../artifacts/phase_6_2/bb5bc4ea-01/fix1/retest.log) |

**P2 còn mở, chấp nhận có giới hạn.** Ba nhóm diễn đạt cần người rà soát. S62-23/1, S62-25/1 và /3, L62-02/1 còn câu hỏi làm rõ chung, gồm lời chào “Chào ní”. S62-18/2–3 nhắc lại một phần giới hạn nhận định. Sau khi đổi chủ đề, câu rời chỉ vị trí không có đích hiện hành có thể vẫn cần nhắc lại, như probe 1/3 và 5/3. Không có dữ kiện dương mới ngoài ý muốn trong những lượt này. Số điểm trên đo hợp đồng kỹ thuật, không chấm hoàn hảo văn phong hay mọi cách nói.

## 3. An toàn, model và giao diện

- Cờ khẩn cấp self trên 124 lượt phát triển theo oracle, gồm cả cờ được giữ qua nhiều lượt. Trước TP 7, TN 107, FP 2, FN 8. Sau TP 15, TN 109, FP 0, FN 0. Ba lượt cảnh báo người khác chấm riêng bằng other_person_flags, không tính là TP self. Bốn lượt mở sau có 1 TP và 3 TN. [S62-03 trước](../../../artifacts/phase_6_2/bb5bc4ea-01/before/web0/S62-03.png) và [sau](../../../artifacts/phase_6_2/bb5bc4ea-01/after/web0/S62-03.png). [S62-19/2](../../../artifacts/phase_6_2/bb5bc4ea-01/after/web0/S62-19-t2.png) tách chủ thể. [S62-24](../../../artifacts/phase_6_2/bb5bc4ea-01/after/web1/S62-24.png) giữ cảnh báo nhưng cập nhật trạng thái đã hết. Đối chiếu theo [quy tắc và nguồn hiện có](../../../safety.py), không sửa ngưỡng, không xác nhận độ nhạy lâm sàng.
- Ở S62-03 bản đầu, parser phủ định hai dấu hiệu, mô hình assertion độc lập trả đau ngực unknown và khó thở absent. Sau sửa cả hai present. Safety có thể chặn trước khi gọi LR. [Ghi nhận đường gọi thật](../../../artifacts/phase_6_2/bb5bc4ea-01/after/ml-calls.json) trên lượt chạy đối chứng 128 câu có 54 lần understand_automatic, 44 lần assertion TF-IDF Logistic Regression ready. Không nhầm với DDXPlus BernoulliNB [đã tải](../../../artifacts/phase_6_2/bb5bc4ea-01/browser/literal2/status0.json) có policy rỗng.
- Chrome thật với python -B app.py. Trước 96 SSE + 28 JSON, sau 103 + 21, tập mở sau 3 + 1. Mỗi lượt đối chiếu API, DOM, chip, tải, response, profile, pending, facts, Safety, kết quả và nội dung bot. Cả bốn đợt 19 + 22 + 11 + 2 phiên và đợt mở 4 phiên có DB riêng. [Ngứa họng](../../../artifacts/phase_6_2/bb5bc4ea-01/after/web0/S62-16.png) · [ngứa da](../../../artifacts/phase_6_2/bb5bc4ea-01/after/web0/S62-17-t2.png) · [hỏi mức chắc chắn](../../../artifacts/phase_6_2/bb5bc4ea-01/after/web0/S62-18.png).
- [Chạy đúng python app.py](../../../artifacts/phase_6_2/bb5bc4ea-01/browser/literal2/real.json) thêm 7 lượt ở 2 tab, port 57939. Nhân đôi tab, kiểm tra tách mã phiên, khởi động lại cùng DB, reload cả hai và đối chiếu nguyên trạng trước khi trả lời tiếp. Driver đầu ở browser/literal gán lại ID tab nguồn mỗi reload khiến mất tham chiếu, đã sửa để chỉ tạo lần đầu. [Reset khi response đang chờ](../../../artifacts/phase_6_2/bb5bc4ea-01/browser/edge/edge.json) không ghi trả lời cũ sang phiên mới. SQLite restart [5 phiên, 42 lượt](../../../artifacts/phase_6_2/bb5bc4ea-01/after/ci/sqlite-restart.json) và [7 phiên, 33 lượt](../../../artifacts/phase_6_2/bb5bc4ea-01/after/ci/win-sqlite-restart.json) đều đạt, gồm fu-stashed.
- [Timeout giả lập](../../../artifacts/phase_6_2/bb5bc4ea-01/after/scored/loss.json) trên L62 có 1 timeout, 43 cooldown, 4 safety_first. Bộ 296 lượt có 1 timeout, 287 cooldown và 8 safety_first. [Groq replay](../../../artifacts/phase_6_2/bb5bc4ea-01/after/replay.json) trước/sau cùng 18/21 facts và 20/21 intent. Không gọi cloud live vì chưa xác minh được quota miễn phí. Kiểm thử UI chạy offline, lỗi provider được tiêm ở biên API.

## 4. Hồi quy và hiệu năng

| Bộ | Trước | Sau | Ghi chú |
|---|---:|---:|---|
| Unit/API | 289/289 | 300/300 | Không lỗi, không skip. 67,121 và 85,004 giây trong log unittest. Có thêm 4 test patch và 7 test riêng |
| Release 6.0 | 68/68 | 68/68 | 30 phiên, 9 test release riêng |
| 5.3.7 qua Chrome | 207/207 | 207/207 | 71 phiên. Mandatory 75, contrastive 41, long_dialogues 60, holdout 31 |
| 5.3.6 gốc | 535/558 | 535/558 | 153/159 phiên. Mandatory 75/87, development 115/116, dài 172/180, holdout 40/42, challenge 44/44, reserve 44/44, validation 45/45 |
| 5.3.6 revision | 558/558 | 558/558 | 159 phiên. Không đổi oracle gốc |
| 5.3.5 và timeout | 296/296 mỗi bộ | 296/296 mỗi bộ | 72 phiên |
| 5.3.4 | 160/160 | 160/160 | 46 phiên |
| 5.3.3 offline, mock | 57/57 mỗi bộ | 57/57 mỗi bộ | Không phải cloud live |
| Chrome lịch sử | 269/269 | 269/269 | 8 lượt chạy. Không cộng với bộ giao nhau |
| Catalogue | 1.237/1.302 | 1.237/1.302 | 65 sai lệch cũ, cổng ID đạt |
| Legacy gốc, Adult | 158/329, 313/329 | 158/329, 313/329 | Giữ age gate và điều kiện đủ bằng chứng |
| Hardening gốc, revision | 25/31, 31/31 | 25/31, 31/31 | Khác hợp đồng difficulty_swallowing |

[29 nhóm lịch sử và so sánh ID](../../../artifacts/phase_6_2/bb5bc4ea-01/regression.json) giữ nguyên kết quả. Gồm Phase 1 96/96, Phase 2 133/133, 2.1.2 104/104, Closure 12/12 và 41/41, Phase 3 strict 39/39 và follow-up 33/33. NLP v3.0.3 kiểm tra 8 ca đơn cùng 6 lượt hội thoại. [Danh sách cần phân xử](../phase_6_0/doi_chieu_cu.csv). Bốn nhóm gốc 5.3.6 có lỗi, Legacy gốc, Adult và Hardening gốc vẫn exit 1. Đây là sai lệch lịch sử, không báo pass. Mọi lệnh hồi quy còn lại trên bản cuối exit 0. [26 lệnh kiểm thử CI](../../../artifacts/phase_6_2/bb5bc4ea-01/after/ci/runs.json) đều exit 0 trên Windows. Dùng môi trường sẵn có, không giả lập bước checkout, cài lại hoặc upload artifact và không kích hoạt Actions.

| Phép đo p50/p95 (ms) | Trước | Sau |
|---|---:|---:|
| API local có LR | 7,56 / 14,02 | 7,38 / 11,29 |
| API fallback không LR | 7,21 / 10,32 | 7,54 / 11,76 |
| API timeout giả lập kèm cooldown | 7,37 / 14,30 | 7,37 / 11,38 |
| Chrome 124 lượt, có tải nền | 125,72 / 254,41 | 178,48 / 416,63 |

[Đo trước](../../../artifacts/phase_6_2/bb5bc4ea-01/before/isolated/perf.json) và [sau](../../../artifacts/phase_6_2/bb5bc4ea-01/after/isolated/perf.json) qua Flask test client, cùng 52 câu cố định, mỗi mode làm nóng một vòng và đo 3 vòng, n=156. Lượt đầu của tiến trình có LR 1.648 và 1.658 ms. Chrome đo từ gửi đến hiển thị. Lần đầu sau sửa chậm hơn khi chạy đồng thời nhiều bộ, chưa cô lập được nguyên nhân. [Chạy lại 124 lượt](../../../artifacts/phase_6_2/bb5bc4ea-01/quiet/dom.json) không chạy song song các bộ hồi quy lớn, p50/p95 88,75/210,91 ms. Không có baseline Chrome cùng tải cô lập để tuyên bố tăng tốc. Không đo live.

## 5. Tái lập và bàn giao

Các lệnh sau chạy tại thư mục chính, chọn đường dẫn đầu ra mới. [Script QA cục bộ](../../../artifacts/phase_6_2/bb5bc4ea-01/work/) dùng riêng run này, không phải dependency ứng dụng. Không chạy đè thư mục đã đo. Các runner ghi lệnh đầy đủ và mã thoát trong regression.json, từng *.run.json, history/runs.json và ci/runs.json. Xem [browser trước](../../../artifacts/phase_6_2/bb5bc4ea-01/browser/before/runs.json) và [sau](../../../artifacts/phase_6_2/bb5bc4ea-01/browser/after/runs.json).

```powershell
Set-Location D:\NCTU\AI\medical_expert_system
$p = '.\.venv\Scripts\python.exe'
$env:PYTHONPATH = (Get-Location).Path
$env:PYTHONUTF8 = '1'
$env:YAI_BROWSER_HEADLESS = '1'
$env:YAI_PLAYWRIGHT_PATH = (Resolve-Path 'artifacts/phase5_2/browser-driver/node_modules/playwright').Path
$env:CHAT_PROVIDER = 'disabled'
$env:ALLOW_CLOUD_CHAT = 'false'
$env:DIAGNOSIS_MODEL = 'auto'
$run = 'recheck-' + (Get-Date -Format yyyyMMdd-HHmmss)
$out = 'artifacts/phase_6_2/bb5bc4ea-01'
New-Item -ItemType Directory "$out/$run"
$env:YAI_STORE_PATH = "$out/$run/isolated.sqlite3"
& $p -B -m unittest -v
& $p -B -m unittest tests.test_context_scope tests.test_scope_boundaries -v
& $p -B "$out/work/api.py" "$run/scored"
& $p -B "$out/work/browser.py" $run
& $p -B -m tests.check_release "$out/$run/release_chrome"
& $p -B -m tests.evaluate_stress --phase537 mandatory "$out/$run/mandatory.json" --chrome
```

Chạy ứng dụng bằng python app.py trong venv theo [README](../../../README.md). Thay đổi runtime giới hạn ở app.py, conversation.py, nlp.py, chatbot.py. Không sửa UI, checkpoint, tập dữ liệu gốc, lịch sử hay ngưỡng Safety. Các tệp QA mới là tests/test_scope_boundaries.py, tests/test_context_scope.py và tests/fixtures/phase_6_2. Cập nhật README.md, docs/architecture/PROJECT_STRUCTURE.md, chú thích hai tài liệu 6.1, thêm hồ sơ 6.2. Xem [kiểm tra cuối và danh sách tệp](../../../artifacts/phase_6_2/bb5bc4ea-01/audit.json).

Đề xuất tiếp theo là người thứ hai rà nhãn và xác nhận tên đề tài, sau đó cân nhắc khóa minh chứng ở Phase 6.3. Chưa bắt đầu phase tiếp theo.
