# Nhật ký Phase 6.4

## 23/12/2026 · Khởi đầu

- Workspace D:\NCTU\AI\medical_expert_system, main tại bc506811dc21893d15ab41cd0051ea307ec786e0, ban đầu sạch. Manifest 6.3 đúng SHA-256 588eb356cd18f111ba84eced7d364a682fbbf1c8149f3e41cdf6007a8b35b84c. Không có AGENTS.md trong cây tracked hoặc gốc.
- Thư mục chạy $a = artifacts/phase_6_4/bc506811-01. Đã đọc prompt, kiểm kê 31.430 đường dẫn, 294 tệp tracked, phân tích AST/import/call, đọc hợp đồng 6.2/6.3, runner và nguồn cần xử lý. before/source.json và before/assets.csv có 21/21 tài sản khớp. before/db.csv chỉ chứa metadata. Đã đối chiếu 21 tổ hợp trong research.json. Unit/API trước sửa 307/307, 84,350 s, không skip.
- tests/fixtures/phase_6_4/scope.jsonl khóa trước sửa runtime. 32 phiên/53 lượt từ prompt và 18 phiên/28 lượt đối chứng, SHA-256 5fa4e166f7192c8396271eb1e32c9964462616648c9b7bc10de85a49547e399e. Chỉ dùng cho development, chưa có người rà độc lập. Bổ sung tests/test_clause_boundaries.py. Chạy work/perf.py before trên 5 process mới, sau đó work/jobs.py before own web live. Không ghi đè kết quả.
- Chưa sửa runtime ở mốc này. Tiếp theo xem before/auto.json, kiểm tra lỗi từng chế độ và trình duyệt, sửa ở tầng ngữ nghĩa, chạy lại hồi quy. Dừng đúng 6.4.

- Baseline đủ 5 process API và Chrome thật, before/perf/metrics.json. Trước sửa cả auto, fallback, loss đều 55/81 lượt đúng, 28/50 phiên trọn vẹn. before/red.txt 26 lỗi. A03/04/08, B01 mất Safety, A20/21 giữ tuổi 30. Chrome trước sửa khớp API trong cả ba chế độ. UI loss ban đầu kỳ vọng nhầm thanh provider ẩn, dừng ở trang đầu. Đã sửa runner mô phỏng, giữ nguyên scorer, web_loss_retry/dom.json 81 lượt, exit 0. Thư mục browser ban đầu thiếu làm hai lệnh launch trả 1 trước khi mở app, đã tạo đúng thư mục rồi chạy lại. git_comparison.json có 62 commit. Tệp tests/test_causal_scope.py khớp sau chuẩn hóa 1 CRLF trong 199 dòng. Hồ sơ 02 chờ đối chiếu số và hash cuối.


- Hai bước literal và edge đã chạy lại đúng thư mục (exit 0, browser/before_literal và before_edge). Sau fix1, 81/81 auto, 15/15 test trọng tâm. Tự thử thêm phát hiện 3 sai lệch mới khi tai/tại, đỏ/do trùng sau gấp dấu và 1 sai lệch có sẵn với đo/độ. fix1/homographs.log có 4 lỗi. Đã đối chiếu trực tiếp parser nlp.py tại HEAD qua git show. Bổ sung test_connector_spans và sửa bộ tách xét mặt chữ, ranh giới và từ vựng. Test đích đạt 2/2.
- Bản sau sửa đang chạy song song work/jobs.py after với ba hàng đợi “own prior”, “core ui_fallback”, “history ui_auto ui_loss”. Không chạy lại vào cùng đường dẫn. Đã ghi nhận after auto/fallback/loss đều đạt 81/81, 6.3 mỗi mode 108/108. Mã ở app.py, conversation.py, chatbot.py, nlp.py. Sau khi các queue kết thúc, chạy work/perf.py after riêng, work/metrics.py after, hash.ps1 từ 6.2 với tham số $a/after, work/verify.py và work/ledger.py. Kiểm tra diff, audit, manifest, 01 trước nghiệm thu.

## Vòng cuối sau khi Catalogue phát hiện hồi quy

- Vòng after đạt 309/309 nhưng Catalogue còn 1.236/1.302. ID mới loss_of_taste/unaccented:absent. Tái hiện thêm phủ định đau thượng vị và ho. after/vi-red.log 2 lỗi. Người dùng không cần đổi cách viết. Đã mở rộng kiểm tra ranh giới cụm triệu chứng có sẵn cho tất cả liên từ đồng âm không dấu, không sửa nhãn. Test đích đạt. Mốc sửa nlp.py 21:56 ngày 23/12/2026 giờ máy.
- Phân tách kết quả. Dùng release/ cho API 6.4, 6.3 và 6.2, X26, Chrome 236, unit, 5.3.4–6.0 và 29 nhóm cũ. Dùng after/web_auto, web_fallback, web_loss, browser/after_literal, after_edge, after vì các tiến trình này khởi chạy sau sửa. Phải kiểm thời điểm thư mục và đối chiếu API release từng trường, không nhận điểm của ứng dụng trước thay đổi cuối. Sau khi hai hàng đợi hoàn thành, work/perf.py after chờ release/finished, rồi chạy 5 tiến trình, metrics.py after và hash.ps1 after. Sau đó work/verify.py, ledger.py, manifest.py, reuse.py audit. Lưu log mọi blocker. Không khởi động đè lệnh. Đã có bản đầu biên bản và danh mục, cần hoàn tất bằng số liệu thực.

## 24/12/2026 · Tiếp quản và nghiệm thu

- Hai tiến trình điều phối của lượt trước đã dừng trước khi hoàn thành, một chờ tệp Chrome không tồn tại. Giữ nguyên thư mục `release/` dở dang và các log. Tạo thư mục `acceptance/` mới, chạy lại API, unit, hồi quy, 6.3/6.2, Chrome 236, X26 và ba chế độ Chrome 6.4 từ đầu.
- Bản cuối 309/309 unit, 29 nhóm lịch sử đúng theo fingerprint 6.3, Phase 6.4 auto/fallback/timeout 81/81 API và 81/81 Chrome mỗi mode. SQLite 50/50 phiên mỗi mode, 76 SSE/5 JSON mỗi mode. Browser 158.0.8127.108. Có ảnh, log, DB thử riêng và giao diện reset/tải lại hai tab trong `browser/acceptance_edge/`.
- Lần đầu `browser/after_edge/` timeout trong Playwright dù app log HTTP 200. Giữ log, chạy lại khi Chrome rảnh qua `work/reuse.py edge acceptance_edge`, qua. `acceptance_literal` cũng qua. Lượt baseline edge có lỗi setup chưa tạo thư mục, chạy lại thành công trong `browser/before_edge/`.
- Đo hiệu năng 5 process sau sửa, lưu tại `acceptance/perf/metrics.json`. Ledger cuối ở `turns_final.csv`, `stats_final.json`. `work/verify_final.py` xác nhận 29 nhóm và 22 suite core, `hash.ps1` xác nhận 21/21 hash trước/sau. `git diff --check` và `pip check` qua.
- Việc tiếp theo trước khi bàn giao là cập nhật biên bản này và danh mục, chạy audit link/secret/source, hoàn thiện `manifest_final.json` và `index_final.json`, xem lại Git status/diff. Không commit/push. Chỉ kết luận nghiệm thu sau khi đối chiếu xong các file đó.

## Chốt Phase 6.4 · 24/12/2026

Các mục “việc tiếp theo” ở trên đã hoàn thành và được thay bằng kết quả sau.

- `verify_final.py` qua. 29 nhóm lịch sử đúng theo baseline Phase 6.3. Core suites khớp; unit 309/309, 0 skip. API 6.4 đạt 81/81 ở auto, fallback và timeout. Chrome đạt 81/81 mỗi chế độ, 50 phiên SQLite mỗi chế độ. 236/236 Chrome lịch sử, 4/4 X26, hai kiểm tra live/reset hai tab qua.
- Hiệu năng sau đo trên năm process riêng, trong `acceptance/perf/metrics.json`. Trước/sau có cùng workload. Hash dataset/model 21/21 khớp. Bản ghi cuối `turns_final.csv`, `stats_final.json`, `regression_final.json`.
- `manifest_final.json` ghi HEAD, nhánh, fingerprint source và 48 command, kể cả 5 lệnh setup/test ban đầu thất bại có retry hoặc fixture phát hiện lỗi được kỳ vọng. `index_final.json` có 2.472 hash evidence. Audit 1.064 file, 103 Python, 9 JS/MJS, 0 secret match, 0 liên kết hỏng, 0 whitespace error. `pip check` và `git diff --check` qua.
- Git vẫn `main` tại `bc506811dc21893d15ab41cd0051ea307ec786e0`, không stage, commit hoặc push. Thay đổi chỉ gồm 4 source, 3 test/fixture và tài liệu Phase 6.4. Không retrain hay cleanup. Kết luận `ACCEPTED TECHNICAL` trong phạm vi test đã chạy. Chưa có rà nhãn độc lập hoặc xác nhận lâm sàng. Đã dừng tại Phase 6.4.

