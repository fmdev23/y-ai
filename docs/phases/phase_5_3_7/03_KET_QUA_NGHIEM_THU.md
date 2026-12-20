# Kết quả nghiệm thu kỹ thuật 5.3.7

**Đạt trong phạm vi kiểm thử kỹ thuật đã mô tả.** Không còn P0/P1 mở trong các ca đã xác minh. Có thể trình danh mục Phase 6 để duyệt. Chưa thực hiện dọn dẹp hoặc đồng bộ Git. Dữ liệu cần người rà soát thứ hai. Không có kết luận về hiệu quả lâm sàng.

Mốc ban đầu là `60961b74ccde917ef0768cd009726e021fdb0c6b`. Bằng chứng nằm dưới `artifacts/phase5_3_7/60961b74/`. Dùng **final/acceptance/** cho kết quả cuối và **chrome/acceptance-history/** cho Chrome lịch sử. Thư mục final còn giữ những lần thử trước đó. Hai bảng `sessions.csv` và `turns.csv` tổng hợp phiên và lượt mới. `issues.json` lưu nguyên nhân và bằng chứng. Không cộng các lần chạy lại thành số mẫu mới.

## Kiểm thử hội thoại

| Tập | Phiên đạt trọn vẹn | Lượt đạt | Chrome |
|---|---:|---:|---:|
| S537 trước sửa | 6/24 | 29/75 | Đã gửi 75 lượt để tái hiện |
| S537 cuối | 24/24 | 75/75 | 75/75 |
| Đối chứng | 28/28 | 41/41 | 41/41 |
| Hội thoại dài | 4/4 | 60/60 | 60/60 |
| Giữ riêng | 15/15 | 31/31 | 31/31 |
| Tổng cuối | 71/71 | 207/207 | 207/207 |

Chấm lại cùng hợp đồng trên bản ghi API trước sửa ở `baseline/mandatory.json` và lưu lỗi trong `baseline/graded.json`. Chrome trước sửa ở `chrome/before/`. Bốn phiên dài mỗi phiên 15 lượt, ngoài ra S537-24 có 22 lượt. Đối chiếu trạng thái đầy đủ, từ chối nhận định khi mất căn cứ, tuổi, trạng thái câu hỏi, mã bệnh, bằng chứng hỗ trợ và URL theo quy tắc KB. Tiêu chí lời đáp chỉ áp dụng ở các lượt có nhãn tương ứng. Không coi phép kiểm tra cấu trúc là điểm chất lượng văn phong.

Tập giữ riêng được khóa trước sửa. SHA-256 trên văn bản UTF-8 chuẩn hóa LF là `1f5629c080a689f06439e2a06f7a2d8959314ea666f442e882a5af6d6ddc3a46`. Lần mở đầu ở `chrome/holdout.json` đạt 31/31, sau đó dùng làm hồi quy. Bộ câu do cùng tác nhân biên soạn, có cùng lớp hiện tượng với tập phát triển. Không có kiểm định mù của người độc lập. Cả 71 phiên giữ nhãn needs_second_review.

Sáu phiên bổ sung 16 lượt qua API và Chrome ở `final/acceptance/additional.json` và `chrome/additional/` kiểm tra câu phủ định đúng đích, thời lượng mơ hồ, xen ngang, cảnh báo và hai triệu chứng có mốc chung. Có đối chiếu hai kênh, chưa chấm thành điểm độc lập. Hai ca còn câu hỏi lại khá chung là p53-17 và s05.

## Phân biệt hai hợp đồng 5.3.6

| Tập | Gốc trước | Gốc sau | Rà soát sau | Phiên đạt gốc sau |
|---|---:|---:|---:|---:|
| Mandatory | 75/87 | 75/87 | 87/87 | 26/27 |
| Development | 115/116 | 115/116 | 116/116 | 59/60 |
| Long dialogues | 167/180 | 172/180 | 180/180 | 10/12 |
| Holdout | 40/42 | 40/42 | 42/42 | 13/15 |
| Challenge | 44/44 | 44/44 | 44/44 | 15/15 |
| Reserve | 44/44 | 44/44 | 44/44 | 15/15 |
| Validation | 45/45 | 45/45 | 45/45 | 15/15 |
| Tổng | 530/558 | 535/558 | 558/558 | 153/159 |

Theo cùng oracle gốc, số phiên trọn vẹn tăng từ 152 lên 153. Cải thiện 5 lượt ở L09, không phát sinh ID sai mới. Theo cùng hợp đồng rà soát, bản trước đạt 544/558 lượt và 151/159 phiên, bản sau đạt 558/558 và 159/159 phiên. Hợp đồng mới yêu cầu mốc thời gian, xác minh đúng đích, không hỏi sốt cao sau khi phủ định sốt và kiểm chứng nguồn. Không lấy 558 trừ 530 để tính cải thiện. Xem `final/score.json`, `final/536-historical.json`, `final/acceptance/revision.json` và [bảng phân xử](02_PHAN_TICH_ORACLE_VA_LOI.md).

## Hồi quy

| Bộ kiểm thử | Kết quả cuối | Ghi chú |
|---|---:|---|
| Unit/API | 278/278 | 0 lỗi, 0 bỏ qua, 70,389 giây. Trước sửa 274/274 |
| Stress không có assertion checkpoint local | 7/7 | 9,05 giây |
| Phase 1, 2 | 96/96, 133/133 | Cùng mốc trước |
| 2.1 challenge, holdout | 28/28, 26/26 | Theo tiêu chí từng bộ |
| 2.1.1 dev, regression, holdout | 15/15, 42/42, 18/18 | Đã xử lý hai sai khác diễn đạt khi hỏi dấu hiệu trước đây |
| 2.1.2, closure ảnh, closure holdout | 104/104, 12/12, 41/41 | Không sửa fixture |
| Follow-up gốc, bản rà soát | 46/46, 46/46 | FINAL-07 từng trượt nội dung dù lệnh trả mã 0. Đã kiểm lại từng trường |
| Hardening gốc, revision Phase 3 | 25/31, 31/31 | Sáu lượt gốc vẫn trượt |
| Phase 3 cũ, chặt, follow-up | 39/39, 39/39, 33/33 | Đã dùng trong phát triển |
| NLP v2, v3 | 21/21, 45/45 | Cùng ID trước sửa |
| v3 dev, 3.0.3 locked | 26 ca và 19 lượt, 8 ca và 6 lượt đều đạt | Kiểm tra theo lock đã ghi cho mỗi lần chạy |
| Catalogue | 1.237/1.302 | 65 sai lệch gốc, 0 ID lỗi mới |
| Legacy, Legacy Adult | 158/329, 313/329 | 171 và 16 lượt trượt. Adult có khai trước 30 tuổi |
| 5.1 dev và challenge | 61/61, 23/23 | Nhánh A |
| 5.3.1, 5.3.2 | 90/90, 52/52 | Kiểm tra offline |
| 5.3.3 offline, mock | 57/57, 57/57 | Không dùng API bên ngoài |
| 5.3.4 | 160/160 | Chấm cả checks trong discovery |
| 5.3.5 | 273/273 và 23/23 | Dev và holdout |
| Chrome lịch sử | 269/269 | 8 nhóm chạy trên trình duyệt |

Đối chiếu 29 lệnh lịch sử trong baseline/history/runs.json và final/acceptance/history/runs.json, gồm cấu hình, thời gian và mã thoát. Ba lệnh Legacy, Legacy Adult và Hardening gốc vẫn trả mã 1 như bản trước. `final/acceptance/compare_history.json` lưu danh sách ID sai theo nhóm. Không ghi các lệnh này là đạt. Bản Chrome lịch sử không đại diện cho toàn bộ Legacy.

## Chrome, lưu trữ và Safety

Ứng dụng app.py chạy trong môi trường ảo dự án trên loopback, DB QA riêng theo YAI_STORE_PATH. Chrome 158.0.8127.108 chạy headless qua Playwright. Chế độ auto báo research_only. Chẩn đoán hiển thị dựa trên KB. Không có bằng chứng ML tham gia ra quyết định trực tiếp trong đợt này.

- 167 lượt SSE và 40 lượt JSON trên 207 lượt mới. Kiểm tra gửi Enter và nút, loading, nội dung, chips, chi tiết, thẻ kết quả, console, tải lại. Sau khi rút tuổi ở S537-01 và 02, thẻ Cảm lạnh đã biến mất. Xem ảnh `final/acceptance/mandatory/S537-01-t2.png` và `S537-02-t2.png`.
- API kiểm tra SQLite theo từng lượt. Runner Chrome so sánh DOM, API, bản ghi cuối mỗi phiên, khởi động lại Flask, khôi phục hai phiên và reset riêng. Kiểm tra restart 2.1.1 khôi phục 5 phiên, đối chiếu 42 truy vấn. `chrome/acceptance-edge/edge.json` kiểm tra hai tab và chặn phản hồi cũ khi reset hoặc reload lúc chờ.
- Bộ 207 lượt có 3 lượt kỳ vọng cấp cứu cho bản thân và 1 cho người khác. Tất cả khớp cờ và ưu tiên theo tiêu chí kỹ thuật. Ca giả định không tạo trạng thái khó thở. Khi nguy cơ xuất hiện ở bước hỏi tuổi, không chờ khai tuổi. Số ca nhỏ, không dùng làm ước lượng độ nhạy lâm sàng.

## Provider và hiệu năng

Không gọi Groq live vì chưa xác minh được quota cho phép. Không tái sử dụng khóa trong hội thoại. Số liệu thô tham chiếu từ `artifacts/phase5_3_6/a23cdbb/provider/matrix/groq.json` của openai/gpt-oss-20b gồm 21 yêu cầu, 18 hợp lệ, 6 đạt trọn ngữ nghĩa, micro-F1 0,7234, p50 782,64 ms và p95 973,39 ms. Kết quả Chrome Groq live 10/10 thuộc lần trước. Replay đề xuất cố định qua backend hiện tại ở `provider/acceptance.json` đạt 18/21 facts và 20/21 intent. Facts ở cả 21 ID giữ nguyên so với replay cuối 5.3.6. Các ID lệch là p53-06, p53-07 và p53-17.

Đơn vị mili giây, S537 cùng thứ tự và pace 1.080 ms. Tách lượt đầu mỗi tiến trình khỏi 74 lượt sau, p95 theo hạng làm tròn lên. Lượt đầu là quan sát đầu tiên, không đo toàn bộ thời gian khởi động Windows hay Chrome.

| Phép đo | Đầu trước → sau | Median trước → sau | p95 trước → sau | Max trước → sau |
|---|---:|---:|---:|---:|
| Flask test client | 171,70 → 84,59 | 9,49 → 7,83 | 14,83 → 13,54 | 10.512,04 → 1.553,88 |
| HTTP trình duyệt | 117,60 → 129,80 | 28,65 → 24,85 | 63,20 → 48,70 | 148,80 → 111,30 |
| Nhận dữ liệu | 0,80 → 0,80 | 0,90 → 0,70 | 1,40 → 1,40 | 2,80 → 2,40 |
| Hiển thị sau phản hồi | 44,33 → 63,40 | 23,66 → 21,42 | 74,57 → 48,43 | 131,71 → 62,63 |
| Chrome trọn lượt | 310,09 → 264,30 | 87,54 → 75,50 | 226,99 → 146,42 | 340,97 → 161,35 |

Nguồn `final/performance.json`. Đỉnh API ở S537-03 lượt 1 trong cả hai bản. Các bước được đo nội bộ chưa giải thích hết độ trễ. Tải máy, cache và mức chạy đồng thời khác nhau, nhất là trước sửa. Không kết luận mã nhanh hơn từ một lần chạy. Nên đo lặp riêng lượt đầu phải xử lý bất định. Không cộng các thời lượng chồng lấn.

## Tái lập

Chạy PowerShell tại gốc workspace. Mỗi lần dùng thư mục đầu ra mới. Chrome cần bản cài cục bộ và Playwright sẵn có.

```powershell
$p = '.\.venv\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Get-Location).Path
$env:CHAT_PROVIDER = 'disabled'
$env:ALLOW_CLOUD_CHAT = 'false'
$env:YAI_BROWSER_HEADLESS = '1'
$env:YAI_PLAYWRIGHT_PATH = (Resolve-Path 'artifacts/phase5_2/browser-driver/node_modules/playwright').Path
$r = 'artifacts/phase5_3_7/' + (Get-Date -Format 'yyyyMMdd-HHmmss')
New-Item -ItemType Directory -Path $r
& $p -B -m unittest discover -v
foreach ($g in 'mandatory','contrastive','long_dialogues','holdout') {
    & $p -B -m tests.evaluate_stress --phase537 $g "$r/$g.json" --chrome
    if ($LASTEXITCODE -ne 0) { throw $g }
}
& $p -B -m tests.evaluate_stress --phase537 revision "$r/revision.json"
& $p -B -m tests.evaluate_continuity "$r/535.json"
& $p -B -m tests.evaluate_continuity "$r/535H.json" --split holdout
& $p -B -m tests.test_orchestration --output "$r/534.json"
& $p -B -m scripts.evaluate_phase5_3_3 --mode offline --enforce --output "$r/533"
```

Để chấm oracle cũ, gọi `tests.evaluate_stress` lần lượt với mandatory, development, long_dialogues, holdout, challenge, reserve, validation và đường dẫn mới, bỏ --phase537. Lượt có sai khác vẫn trả mã khác 0. Với 29 lệnh lịch sử, tham khảo mảng cmd trong runs.json và thay đường dẫn đầu ra, lock theo lần chạy. Không ghi đè bằng chứng.

Các nhóm mới và revision cũng đã qua chạy cục bộ với đường dẫn assertion trống ở `final/ci-local/`. Cấu hình GitHub Actions đã thay đổi, chưa kích hoạt từ xa. Đã kiểm tra 21/21 SHA-256 khớp mốc đầu ở `preservation.json`. Giữ nguyên 3 bộ dữ liệu và các kết quả huấn luyện.
