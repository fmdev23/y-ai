# Phase 6.5 — Danh mục minh chứng

## Vị trí chung

Thư mục bằng chứng mới: artifacts/phase_6_5/36e3ea5-01/. Thư mục artifacts/ bị Git ignore. Bằng chứng là dữ liệu tổng hợp và log kiểm thử, không chứa bản sao database người dùng. Không có lệnh cleanup hay huấn luyện chạy trong Phase 6.5.

## Baseline, cấu trúc và tài sản

| Đường dẫn | Nội dung |
|---|---|
| source_inventory.json | Inventory tracked và đếm mã nguồn/tài liệu/fixture |
| dependency_map.json | Đồ thị import tĩnh, cạnh và SCC |
| environment.txt, static_checks.json | Python/Node/Pip check và kết quả parse tĩnh |
| assets_metadata.json | Danh sách file data/raw và SHA-256 manifest/checkpoint |
| model_runtime_status.json | Hash/trạng thái assertion ml và mlp; runtime call path |
| live_app_status_auto.json | /api/status khi app auto chạy: DDXPlus research_only, backend KB |
| baseline_unittest.log, baseline_unittest.exit | Full suite trước sửa: 309 |
| unittest_release_final.log, unittest_release_final.exit | Full suite cuối: 321, 0 fail/error/skip |
| backend-final-02/command_status.jsonl | 22 nhóm hồi quy; command, thời gian và exit code |
| final_summary.json | Tổng hợp số liệu API, Chrome, SQLite, model và hash |
| links_audit.json, links_after.json | Mốc link lỗi ban đầu và kiểm tra lại sau sửa |

## Lỗi, oracle và test revision

| Đường dẫn | Nội dung |
|---|---|
| checkpoint_b_probes.json | Probe ban đầu cho các phát hiện B |
| checkpoint_b2_b6_api.json, checkpoint_b3_b6_followup.json | Transcript/state/API trước hoặc sau sửa cho B2–B6 |
| oracle_comparison.json | Strict score 80/81 cho original và 81/81 cho revision |
| evaluate_phase64_oracle.py | Script chấm đối chiếu oracle, không cập nhật expected từ actual |
| tests/fixtures/phase_6_4/scope.jsonl | Fixture gốc, SHA-256 5fa4e166f7192c8396271eb1e32c9964462616648c9b7bc10de85a49547e399e; giữ nguyên |
| tests/fixtures/phase_6_5/scope.jsonl | Revision phát triển 50 phiên/81 lượt |
| tests/fixtures/phase_6_5/manifest.json | SHA-256 revision c52602da2efacd48afdb89b5d0d8b0dfa3284183ce4a5bc1da533daa271e4b23, parent hash, needs_second_review |

## Chạy API, timeout và Chrome

| Đường dẫn | Nội dung |
|---|---|
| phase64-api-final/api.json | 81 lượt Phase 6.5 revision API; 0 errors |
| timeout-recheck/api.json | 81 lượt với semantic timeout giả lập; 1 timeout, các lượt safety_first/cooldown không được call |
| chrome-phase64-final-02/web0, web34, web68 | Browser logs, DOM record, screenshots và SQLite theo ba batch |
| phase63-scope-final-02/ | Phase 6.2/6.3 combined API + Chrome: 236 lượt, 0 sai lệch, 108 phiên, 149 screenshot |
| phase63-scope-final/ | Lần khởi chạy đầu thiếu YAI_PLAYWRIGHT_PATH; API đã chạy nhưng browser lỗi module; giữ lại làm bằng chứng cấu hình rồi rerun đúng driver |
| chrome-phase64-final-02/web*/browser.json | 81 Chrome records, DOM/display/http timings, captured errors |
| chrome-phase64-final-02/web*/*.png | 69 screenshot có tên scenario/turn |
| chrome-phase64-final-02/web*/sessions.sqlite3 | SQLite test-only; tổng 50 phiên |
| chrome-final.sqlite3 | Database của exploratory Chrome phiên riêng, không phải DB người dùng |
| live_api_short_answer.json | Probe API ngắn, dữ kiện trước/sau |
| probe_b2_b6.py, api_probe_more.py | Script tái lập nhóm probe API |
| phase3-after-context-route.json | Evaluator Phase 3 sau sửa contextual route |

Phase 6.4 Chrome evidence ghi Chrome/158.0.8127.108, 81 lượt, 50 phiên, 0 browser error. Phase 6.2/6.3 combined runner ghi 236 lượt, 108 phiên, 149 screenshot, 0 browser error. Batch DB có 24, 20 và 6 phiên. Phase 6.4 browser metrics: end-to-end p50/p95 97,89/225,51 ms; HTTP 36,00/127,50 ms; display 31,55/39,51 ms. Phase 6.2/6.3 browser metrics: end-to-end 95,18/217,79 ms; HTTP 33,70/117,10 ms; display 31,46/43,20 ms. Giá trị outlier được giữ trong raw logs.

## Bộ tài liệu second review mù

| Đường dẫn | SHA-256 | Trạng thái |
|---|---|---|
| phase64_second_review_blind_packet.json | 18b12b1a7265f832377395ea92345af468349b95d8997fae03bda50b35f585a2 | 10 phiên, 18 lượt; không chứa answer key; reviewer chưa chỉ định |
| phase64_second_review_answer_key.json | 0bbeff7123ba922f08a6ebb66ebec63edd96675b1a99cc7c9c0b370c554d5b00 | Tách riêng, chỉ đối chiếu sau khi người đánh giá nộp câu trả lời |
| phase64_second_review_manifest.json | — | IDs A05, A07, A15, A18, A20–A22, A29, A31, A32; needs_second_review |

## Lệnh tái lập quan trọng

Từ root workspace, dùng Python của venv:

    .\.venv\Scripts\python.exe -B -m unittest -v
    .\.venv\Scripts\python.exe -B -m tests.test_clause_boundaries artifacts/phase_6_5/36e3ea5-01/phase64-api-final
    .\.venv\Scripts\python.exe -B -m tests.test_clause_boundaries artifacts/phase_6_5/36e3ea5-01/timeout-recheck --timeout

Chrome runner đã chạy local với Playwright path cục bộ của evidence driver và Chrome thực. Output mới phải đặt vào thư mục mới; không ghi đè log/test outputs cũ. Không chạy Git Actions từ xa trong nhiệm vụ này.