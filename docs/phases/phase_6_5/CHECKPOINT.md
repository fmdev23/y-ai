# Nhật ký tiếp quản Phase 6.5

## 25/12/2026 · Kiểm tra cổng vào và baseline

- Workspace xác nhận: `D:\NCTU\AI\medical_expert_system`.
- Nhánh `main`, HEAD và `origin/main` đều là `36e3ea54764ea041fd3c59e0314c30400c895e8a`. Working tree sạch trước khi tạo artifact Phase 6.5. Không fetch, pull, checkout, stage, commit hoặc push.
- Bằng chứng Phase 6.5 được tạo riêng tại `artifacts/phase_6_5/36e3ea5-01/`. Chưa có artifact ở đường dẫn này trước lần chạy.
- Lệnh baseline đầy đủ: `.venv\Scripts\python.exe -B -m unittest -v`. Kết quả: 309 test, 0 lỗi, 0 bỏ qua, 74,915 giây. Lệnh `python -B -m unittest -v` thất bại trước khi discovery vì Windows app alias không tìm được Python; chưa có test nào chạy bằng lệnh đó. Đã chuyển sang interpreter `.venv`.
- Inventory Git: 300 tệp tracked; 115 tệp mã Python/JS/MJS/HTML/CSS, 26.426 dòng, 95 Markdown, 45 JSONL. AST của 103 tệp Python không có lỗi parse; đồ thị tĩnh có 360 cạnh import nội bộ. Inventory chi tiết và đồ thị nằm trong `artifacts/phase_6_5/36e3ea5-01/`.
- Metadata tài sản: 15 tệp trong `data/raw`, 1.132.237.815 byte. Bốn tệp nguồn của ba dataset có mặt đều khớp SHA-256 trong manifest; biến thể `data/raw/ddxplus.zip` là đường dẫn tùy chọn không tồn tại. Checkpoint DDXPlus khớp SHA-256 `325d6c144f92c565768afecc48f2a911d343c76b02c7209001bb036c4093310c`. Manifest giữ `runtime_policy={}` và `training_commit=null`.
- Audit liên kết Markdown phát hiện 12 liên kết nội bộ sai trong 5 báo cáo Phase 2.1/Phase 5; cả 12 đều trỏ `../test_*.py` ở sai thư mục thay vì `../tests/test_*.py`. Chưa sửa tài liệu ở checkpoint này.
- Phát hiện B1 sơ bộ: `tests/test_clause_boundaries.py::run.check` đổi `turn["facts"]` theo `row["facts"]` thực tế khi A31 trả lời câu hỏi pending. Đây là self-validation trong test oracle. Fixture và manifest Phase 6.4 vẫn nguyên trạng. Cần tạo và khóa revision Phase 6.5 có expected target/state độc lập, đồng thời thêm test đối chứng đảm bảo evaluator bắt được actual sai.
- Kiểm toán mã và đường chạy đã hoàn tất cho core Flask, state/NLP, Safety, model, SQLite, workflow và browser runner. `pip check` sạch; 103 tệp Python tracked parse được; 62 tệp JS/MJS không có lỗi `node --check`. Đồ thị tĩnh có một SCC do import trì hoãn bên trong hàm (`chatbot`/`conversation`/`diagnosis`/`medical_entities`/provider chain); import khởi động và full unittest baseline không lỗi, chưa có căn cứ refactor.
- B1 xác nhận: evaluator cũ đổi expected của A31/T02 theo fact thực tế. Bỏ cơ chế đó, giữ fixture 6.4 nguyên byte; tạo revision riêng 50 phiên/81 lượt, hash `c52602da2efacd48afdb89b5d0d8b0dfa3284183ce4a5bc1da533daa271e4b23`. Đặt rõ target `cough` ở câu hỏi và câu trả lời; đánh giá thuần độc lập đạt 81/81. Chạy fixture gốc bằng evaluator thuần cho kết quả 80/81; sai lệch duy nhất A31/T02 do oracle gốc kỳ vọng `cough=unknown` dù “Không” đang trả lời pending target `cough` và runtime ghi `absent`.
- B2 tái hiện qua API: `itch_location()` dừng ở mệnh đề hồi phục đầu, bỏ “vẫn còn ngứa trong họng”, và không nhận `không còn...nhưng vẫn...`. Sửa theo tuần tự mệnh đề, cho phép state sau cập nhật state trước, giữ các triệu chứng mệnh đề sau; cắt chủ thể người thân trước khi gán ngứa.
- B3 tái hiện qua API: `Tui 30 tuổi, nhưng không phải 30, tui 17.` từng lưu tuổi 30. Sửa nhận tuổi thay thế khi giá trị trước đó đã được khai và bác bỏ rõ; thử lại lưu 17. Đối chứng số “17 lần” không trở thành tuổi; tuổi người thân không được gán cho self.
- B4: câu hỏi bệnh “Vậy tui có bị cảm lạnh không?” giữ nguyên facts và đi vào `assessment_certainty`; không tạo `reported_conditions`. Khám phá thêm câu hỏi xác nhận triệu chứng “Có phải tôi đang bị sốt không?” trước đây rơi vào fallback dù không tạo fact sai. Bổ sung route `symptom_certainty` dựa trên cấu trúc hỏi ngôi thứ nhất và một triệu chứng parser nhận diện được; API hiện giữ facts, trả lời có ngữ cảnh và không xác nhận triệu chứng.
- B5: các mẫu “không phải vì/do”, “không dám ... vì”, phủ định đau tai/đỏ mắt, “không đo được nhiệt độ vì đau đầu”, cặp đồng âm `tai/tại` được chạy độc lập; trạng thái và span khớp văn bản gốc, chưa thấy regression.
- B6: self warning nguy hiểm giữ nguyên sau hồi phục/đổi chủ đề theo chủ đích hiện có; dữ kiện người thân không vào facts self. Cờ người thân là theo-lượt và bị bỏ khi lượt mới đổi chủ đề/self-report; đây là cơ chế cách ly hiện tại (được Phase 5.2 test khóa), ghi nhận giới hạn thay vì gộp các người thân không có định danh. Safety chưa được sửa ngưỡng hay quy tắc.
- Test mới cục bộ: `tests.test_clause_boundaries` và `tests.test_phase_6_5_audit`, 11/11 pass. Bằng chứng probe lưu riêng trong `artifacts/phase_6_5/36e3ea5-01/`.

## Việc tiếp theo tại checkpoint giữa chừng (đã hoàn tất ở mục cuối)

1. Hoàn tất đối chiếu model/runtime, manifest, provenance, dataset và tài liệu lịch sử.
2. Hoàn thiện audit liên kết tài liệu và chuẩn hóa README/cấu trúc.
3. Tạo packet second review mù cùng answer key tách riêng; giữ `needs_second_review`.
4. Chạy toàn bộ unittest, regression Phase 6.2–6.4, X26, auto/fallback/timeout, SQLite restart và Chrome thật trong output mới.
5. Đối chiếu diff, cập nhật ba tài liệu Phase 6.5 còn lại và kết luận nghiệm thu trung thực.

**Trạng thái tại thời điểm ghi checkpoint này:** IN PROGRESS — NOT ACCEPTED.

## 26/12/2026 · Kiểm thử toàn bộ và sửa lỗi tổng quát hóa

- Rà soát 12 liên kết Python nội bộ hỏng trong 5 báo cáo lịch sử; sửa về `../tests/...`, kiểm tra lại còn 0 liên kết hỏng trong phạm vi này. README được sửa để nói chính xác rằng `app.py` không tự chuyển interpreter sang `.venv`.
- Kiểm tra runtime model: DDXPlus SHA-256 khớp manifest; trạng thái tải `research_only` vì `runtime_policy` rỗng nên không được phép corroborate trong runtime. Assertion `ml` và `mlp` khớp `RELEASE_HASHES` và tải `ready`. Provider đặt `disabled`; không có API call.
- Lần chạy full unittest sau thay đổi đầu tiên phát hiện regression P1 do `symptom_question_target` chuẩn hóa bỏ dấu, đồng nhất “họng” với “hông”; 70 failures/1 error, chủ yếu do route câu kể thành câu hỏi. Đồng thời lời không chắc “không biết mình còn ho không” bị coi là câu hỏi đã có triệu chứng rõ.
- Sửa route để kiểm tra tiểu từ hỏi trên văn bản gốc và bắt buộc cấu trúc vị ngữ hỏi rõ; giữ câu “hong?” có dấu hỏi như cách nói đời thường. Bổ sung test đối chứng “Tôi bị sổ mũi với đau họng” và luồng `Tui ho` → “Tui không biết mình còn ho không” → “Không” (present → unknown/pending cough → absent).
- Sau sửa, 50 test thuộc `test_phase_6_5_audit`, `test_stress`, `test_orchestration`, `test_release_readiness`, `test_phase2_1_2` đạt 50/50. Bộ targeted Phase 6.5 + Phase 6.4 đạt 12/12.
- Bằng chứng chưa cập nhật đủ: `unittest_final.log` là lần chạy trước sửa, giữ lại như raw evidence; cần chạy lại full suite ở trạng thái cuối. Các test nghi vấn đã chạy lại đạt; cần chạy evaluator/challenge toàn bộ, Chrome, SQLite restart, auto/disabled và cập nhật báo cáo cuối.

**Trạng thái tại thời điểm ghi checkpoint này:** IN PROGRESS — NOT ACCEPTED.

## 26/12/2026 · Hoàn tất Phase 6.5

- Chốt lại bằng chứng sau thay đổi cuối: .venv\Scripts\python.exe -B -m unittest -v chạy 321 test, 0 lỗi, 0 bỏ qua, 54,315 giây. Log/exit: artifacts/phase_6_5/36e3ea5-01/unittest_release_final.log và .exit.
- Chạy lại evaluator Phase 6.4 revision sau khi chuẩn hóa line ending của fixture mới: 81/81, 0 lỗi. SHA-256 raw UTF-8 LF của revision là c52602da2efacd48afdb89b5d0d8b0dfa3284183ce4a5bc1da533daa271e4b23; manifest trùng file. Fixture 6.4 gốc vẫn có SHA 5fa4e166f7192c8396271eb1e32c9964462616648c9b7bc10de85a49547e399e.
- Timeout giả lập cục bộ: 81 lượt, 0 evaluator error; 1 lượt thử semantic và trả timeout, 65 cooldown, 15 safety_first. Không gọi Internet. Kết quả ở timeout-recheck/api.json.
- Final Chrome: Chrome 158.0.8127.108, 81 lượt/50 phiên, 0 lỗi page/console/network, 69 screenshot. API/state/DOM/SQLite test-only được đối chiếu. P50/P95 end-to-end 97,89/225,51 ms; HTTP 36,00/127,50 ms; render 31,55/39,51 ms. Browser runner logs ở chrome-phase64-final-02/.
- Evaluator Phase 6.2/6.3 chạy API và Chrome thật: 236/236 lượt, 0 đối chiếu lỗi, 108 SQLite sessions và 149 screenshot. Lượt đầu thiếu YAI_PLAYWRIGHT_PATH, giữ log; lần chạy lại với driver đúng exit 0.
- X26 standalone: 1/1. Phase 3 auto/disabled: 39/39 từng chế độ; Phase 3 Follow-up: 33/33; Phase 6.4 strict API revision: 81/81. 22 nhóm lệnh regression trong backend-final-02/command_status.jsonl đều exit 0. Catalogue giữ nguyên 1.225/1.302, không sửa 77 sai lệch lịch sử.
- Assertion ml LogisticRegression pipeline là checkpoint chatbot gọi, status ready/hash đúng; mlp chỉ research. DDXPlus auto tải/xác minh checkpoint nhưng research_only do policy rỗng; không có xếp hạng DDXPlus. Hai model UCI không được gọi runtime. Không train lại.
- Đã tạo packet second review mù cho 10 phiên/18 lượt và answer key riêng; reviewer chưa được chỉ định. Toàn bộ trạng thái rà soát vẫn needs_second_review.
- Tài liệu bàn giao:
  - 01_KIEM_KE_VA_CHUAN_HOA.md
  - 02_BAO_CAO_KIEM_THU.md
  - 03_DANH_MUC_MINH_CHUNG.md
- Git: vẫn trên main, HEAD không đổi; không stage/commit/push. Artifacts ở .gitignore. Tên đề tài, second review, training provenance DDXPlus và clinical validation vẫn pending/unknown.

**Trạng thái:** ĐẠT CỔNG KỸ THUẬT PHASE 6.5 TRONG PHẠM VI ĐÃ KIỂM THỬ; THẨM ĐỊNH ĐỘC LẬP VÀ LÂM SÀNG CHƯA HOÀN TẤT.
