# Y-AI · Biên bản kỹ thuật Phase 6.3

Ngày 22–23/12/2026, Windows, workspace `D:\NCTU\AI\medical_expert_system`. Nhánh main, HEAD gốc `9478129f0ee0e96778809dc1a141b22e3fc8ee95`. Mã đang sửa tại máy, chưa stage hay tạo commit. Xem quyết định ở cuối biên bản.

## Phạm vi và khả năng kiểm chứng

- [Kiểm kê trước sửa](../../../artifacts/phase_6_3/9478129f-01/before/source.json) gồm 28.325 đường dẫn và 288 tệp Git. Phân tích văn bản, AST và đọc tập trung các đường gọi, evaluator, workflow, fixture, README, tài liệu kiến trúc và Phase 6.0–6.2. Trong đó có 101 Python, 9 JS/MJS, 89 Markdown, 43 JSONL, 25 JSON, 2 CSS, 1 HTML. Trích văn bản 4 PDF và XML của đề cương DOCX. Không khẳng định đọc tay mọi dòng trong thư viện, cache, dữ liệu lớn và tệp sinh tự động. Không đọc nội dung DB thật hoặc xuất cấu hình bí mật.
- Thư mục bằng chứng cục bộ [9478129f-01](../../../artifacts/phase_6_3/9478129f-01/) gọi là `$a`. Mốc `before` là trước sửa. `fix1…4`, `after`, `final`, `remeasure` là các mốc trung gian. **`sealed` là bản sau X26 dùng cho quyết định**. [Sổ lỗi](../../../artifacts/phase_6_3/9478129f-01/loi_final.csv) ghi ID/lượt, câu gốc, kỳ vọng, vi phạm, hàm, phản hồi và ảnh. Ảnh theo phiên hoặc riêng lượt 2. Muốn đối chiếu đúng một lượt dùng khóa scenario + turn của JSON. [Danh mục nghiên cứu](02_MINH_CHUNG_BAO_CAO.md) tách dữ liệu lịch sử khỏi những gì được chạy lại.
- [Fixture](../../../tests/fixtures/phase_6_3/scope.jsonl) đã [khóa SHA-256](../../../tests/fixtures/phase_6_3/manifest.json) trước khi sửa runtime. S63 giữ nguyên 32 phiên. P63 gồm 16 đối chứng ngắn, L63 gồm 2 phiên × 12 lượt do Codex tạo. Các tập đều đã mở, chỉ dùng cho phát triển và hồi quy, cần người thứ hai rà nhãn. [Bộ chấm](../../../tests/test_causal_scope.py) so trạng thái, chủ thể, mốc thời gian, tuổi, yêu cầu hỏi lại, cờ nguy cơ, kết quả và khái niệm phản hồi theo từng ca. Không lấy việc câu trả lời khác lượt trước làm bằng chứng đúng.

## Đường xử lý và nguyên nhân

`app.chat_turn` đọc phiên qua storage, áp dụng điều kiện đầu lượt và ngữ cảnh câu hỏi. nlp_text và nlp chuẩn hóa có ánh xạ chứng cứ, tách phạm vi, phối hợp conversation và assertion_model. intent_router, turn_semantics và semantic_reconciliation xử lý mục đích và các đề xuất được phép. Cổng an toàn đầu lượt có thể chặn đường gọi semantic. Sau khi hợp nhất facts, Safety, tuổi và điều kiện áp dụng giới hạn đánh giá của chatbot và KB. diagnosis chỉ có thể hỗ trợ trong policy cho phép. engine là đường luật lịch sử. response_plan và app tạo phản hồi, lưu SQLite, trả SSE/JSON cho static/app.js. Không giao quyền xác nhận bệnh cho provider.

| ID và mức | Bằng chứng trước sửa và nguyên nhân | Xử lý và đối chứng |
|---|---|---|
| N10, N29, P63-01, L63-02/T11–12 · P0 | Phủ định khả năng hoạt động lan sang nguyên nhân, bỏ sót cờ tự thân. | nlp._assertion_views nhận cấu trúc khả năng có biên, tách nguyên nhân, giữ phủ định thật. N30–32, X01, P63-04 kiểm tra hoạt động khác, bác nguyên nhân và câu phủ định. |
| N14–15, P63-07, L63-01/T05–12 · P0 | Tuổi cũ 30 và kết quả người lớn tồn tại sau đính chính hoặc sinh nhật tương lai. | conversation.stated_age và age_statement thu hồi điều kiện cũ ngay lượt sửa. Nhận 17 nếu khai rõ, chỉ ghi nhóm chưa thành niên khi mốc 18 còn ở tương lai. Không suy tuổi từ thuốc, người thân hay giả định. Kiểm tra hỏi lại và reload. |
| N01/03/04, N11, P63-05/15/16 · P1 | Tách danh sách làm rơi mức bất định hoặc mốc quá khứ, gây dương tính sai. | nlp truyền dấu hiệu chung tới biên thay chủ thể, thời gian hay lời khai mới. app hỏi rõ dấu hiệu đang có. Giữ N02/05/06/08/09 và câu cảm xúc kèm triệu chứng thật. |
| N16–21, N27–28, P63-09/10, L63-02 · P1/P2 | So cả câu với một vị trí, bỏ sót ý bổ sung, sửa vị trí hay đổi người. | conversation.itch_location và app giải quyết từng vế. Mô tả họng nằm ở profile, ngứa da có mã itching và vị trí kèm chứng cứ. Có thể giữ cả hai, xóa mô tả hết, hỏi chủ thể khi tạm dừng. Không thêm mã cho ngứa họng. |
| N22–24, P63-11, L63-01 · P1 | Nhánh khai báo “tui có” đi trước câu hỏi mức chắc chắn. N24 vẫn lỗi sau fix2. | chatbot.concern_topic, assessment_question_intent nhận câu hỏi trọn ý trước, đáp đúng bệnh được hỏi, giới hạn căn cứ. Không nhập bệnh đang nghi ngờ vào reported_conditions. |
| P63-04, S62-23, L62-02 · P2 | Phản hồi chung khi bác nguyên nhân hoặc chào miền Nam. | intent_router và app ghi nhận đúng ý. S62-25 còn lặp câu mời chia sẻ, S62-18 còn nhắc thận trọng. Không bỏ cảnh báo chỉ để rút ngắn. |

### Kiểm thử khám phá và lỗi phát sinh khi sửa

- [Lượt thử bổ sung](../../../artifacts/phase_6_3/9478129f-01/sealed/probes.json) gồm 32 phiên, 53 lượt, đọc định tính. Không cộng vào số đạt. X10–11 kiểm tra đổi thời gian, X15–17 kiểm tra mốc trưởng thành, X23–24 và X28 đổi vị trí, xác nhận chủ thể và nói hai vị trí. N19 không còn ghi mô tả đang hoạt động sau khi hết, phần lịch sử mô tả chưa hiển thị riêng.
- N02 từng mất cờ sau fix1 do đọc “lo lắng,” như lo mắc một dấu hiệu cụ thể. R600-20 và kiểm thử triệu chứng tư thế trong [fix3](../../../artifacts/phase_6_3/9478129f-01/fix3/unit.log) cho thấy không được cắt cụm tiếp diễn từ hôm qua tới giờ. Thu hẹp điều kiện và thử lại. L05 Phase 5.3.1 trước đó chỉ 89/90 dù exit 0 vì thời gian đêm qua lan sang sáng thức dậy. S537-04/T02 có câu hỏi thừa do “sổ mũi” mất dấu thành “so mui”. Thêm biên lời khai mới, loại trừ cách hiểu “sợ” và so ID thay vì chỉ đọc exit.
- X26 · P1. [Trace trước](../../../artifacts/phase_6_3/9478129f-01/final/probes.json) ghi sốt present trong “Tui lo bị ho và sốt, nhưng khó thở dữ dội”. Hai biến thể đều [đỏ](../../../artifacts/phase_6_3/9478129f-01/sealed/red.log). Phạm vi lo/sợ được giữ qua dấu phẩy nhưng rơi ở “và”. Dùng chung tín hiệu _FEAR_LIST, kết thúc khi có lời khai mới. [Đối chứng API](../../../artifacts/phase_6_3/9478129f-01/sealed/x26/api.json) và [Chrome](../../../artifacts/phase_6_3/9478129f-01/sealed/x26/dom.json) 4/4. Ho và sốt chưa rõ ở hai ca đầu, khó thở thật vẫn được ưu tiên. “đang sốt” và “không sốt” lần lượt present và absent. Đã thêm vào test_fear_list_and_new_assertion.


## Từ test đỏ đến bản kiểm tra lại

Số bên trái là lượt đạt, bên phải là phiên đạt toàn bộ. Đọc [phân tích các vòng](../../../artifacts/phase_6_3/9478129f-01/stats.json), [test đỏ ban đầu](../../../artifacts/phase_6_3/9478129f-01/before/red.log), [trước](../../../artifacts/phase_6_3/9478129f-01/before/auto.json) và [bản sau X26](../../../artifacts/phase_6_3/9478129f-01/sealed/auto.json). 52 lượt sai gồm 18 P0, 32 P1 và 2 P2. Một lỗi ở đầu phiên có thể làm hỏng nhiều lượt sau, chẳng hạn tuổi trong L63-01. Đây là phân mức ở cấp lượt.

| Nhóm | Trước | fix1 | fix2 | fix3, fix4 | sealed |
|---|---|---|---|---|---|
| S63 | 37/61 · 14/32 | 45/61 · 20/32 | 60/61 · 31/32 | 61/61 · 32/32 | 61/61 · 32/32 |
| P63 | 14/23 · 7/16 | 18/23 · 11/16 | 23/23 · 16/16 | 23/23 · 16/16 | 23/23 · 16/16 |
| L63 | 5/24 · 0/2 | 7/24 · 0/2 | 24/24 · 2/2 | 24/24 · 2/2 | 24/24 · 2/2 |
| Tổng | 56/108 · 21/50 | 70/108 · 31/50 | 107/108 · 49/50 | 108/108 · 50/50 | 108/108 · 50/50 |

| Chế độ | Trước | Sau | Quan sát thực thi |
|---|---|---|---|
| Assertion tự động | 56/108 | 108/108 | understand_automatic 37 → 42, analyse LR ready 24 → 24 |
| Assertion thiếu checkpoint | 56/108 | 108/108 | Chỉ đổi đường dẫn trong tiến trình thử, 24 lời gọi not_trained sau sửa |
| Timeout ở ranh giới provider | 56/108 | 108/108 | 1 → 1 lần gọi giả lập, 1 → 1 timeout, 96 → 94 cooldown, 11 → 13 safety_first |
| Ép timeout, tiến trình mới | 1/1 | 1/1 | Mỗi lần 1 timeout thực sự được tiêm, tách khỏi cooldown |

Ba chế độ đầu dùng cùng 50 phiên, mỗi chế độ từ 21 lên 50 phiên trọn vẹn. Không cộng các lần lặp. Tệp before/loss63.json không tiêm lỗi, loại khỏi đối chứng. Dùng loss.json và forced.json cùng trace -info. Cloud live và replay mới **NOT RUN**, chưa xác minh quota. Không đổi ngưỡng Safety, model, dữ liệu huấn luyện, KB hay độ tuổi áp dụng.

| Nhãn kỹ thuật theo lượt | TP | TN | FP | FN |
|---|---:|---:|---:|---:|
| Bản thân trước | 7 | 93 | 3 | 5 |
| Bản thân fix1 | 11 | 96 | 0 | 1 |
| Bản thân sau | 12 | 96 | 0 | 0 |
| Người khác trước và sau | 1 | 107 | 0 | 0 |

Đối chiếu checks urgent/danger với self_flags, other với other_person_flags. Cờ có thể được duy trì qua nhiều lượt, số dương tính người khác rất nhỏ. Đây là ma trận cờ trong phiên, không đo hiệu quả phân loại bệnh nhân. N10 và N29 trước đó đưa cả hai dấu hiệu về absent. Sau sửa đường ưu tiên giữ present và cảnh báo. Trace analyse chạy riêng từng câu khác với đường quyết định trong app. Chẳng hạn N07 mô hình riêng có thể trả resolved cho đau ngực nhưng luật runtime giữ đúng trạng thái. Không diễn giải score thành xác suất bệnh.

### Hạ tầng và bảo toàn kết quả

- Sự cố thử nghiệm HTTP 429 tại after/scope/web33 và after/contrastive xảy ra khi hai tiến trình sử dụng cổng 52681. Runner scripts/check_phase3_followup_live.py dùng cổng do hệ điều hành cấp, đọc URL log trước khi kiểm tra. Giữ giới hạn POST. Mỗi lô kiểm tra scope tối đa 36 lượt, database riêng.
- scripts/check_phase5_3_chrome.mjs và tests/evaluate_continuity.py xuất thêm reported_conditions để bắt lỗi gán tên bệnh. tests/test_causal_scope.py dùng lại evaluator và runner hiện hữu, đối chiếu kết quả API với trình duyệt. .github/workflows/yai-offline-tests.yml nối lệnh --include-62 vào job Chrome thủ công. Unit discovery tự nhận test mới. Không kích hoạt workflow từ xa, CI **NOT RUN**.
- Lệnh API 6.2 đầu trong sealed dùng nhầm đích cũ final/scored và dừng với FileExistsError, exit 1. Mở tệp kiểu tạo mới đã chặn ghi đè. [Lần chạy đúng thư mục](../../../artifacts/phase_6_3/9478129f-01/sealed/62api_retry.txt) cho 124/124 và 48/48, exit 0. Lỗi công cụ khác ở lần tổng hợp đầu là đòi mỗi lượt có một dòng SQLite riêng. Đã sửa phép kiểm độc lập thành so đúng tập ID và lượt cuối mỗi phiên, vẫn so snapshot API và UI từng lượt. Không sửa oracle cũ.


## Hồi quy

Các hàng có giao nhau, tuyệt đối không cộng thành một cỡ mẫu. [Kết quả đối chiếu](../../../artifacts/phase_6_3/9478129f-01/sealed/regression.json) chứa lệnh 22 tác vụ mỗi mốc, thời gian, exit, ID sai, trạng thái DOM và phương thức truyền. [Lệnh lịch sử](../../../artifacts/phase_6_3/9478129f-01/sealed/history/runs.json) kèm 29 exit riêng. Số trong bảng là đạt / tổng. Các hàng đủ mẫu kể cả lượt sai. Không quy đổi tác vụ chưa chạy thành đạt.

| Bộ | Trước | Sau | Phạm vi |
|---|---:|---:|---|
| [Unit/API](../../../artifacts/phase_6_3/9478129f-01/sealed/unit.log) | 300/300 | 307/307 | 0 lỗi, 0 skip, 74,462 và 130,056 giây khi có job khác cùng chạy |
| 6.2 | 128/128 | 128/128 | 58 phiên, 124 phát triển + 4 challenge đã mở |
| 6.2 timeout | 48/48 | 48/48 | 4 phiên dài |
| 6.0 | 68/68 | 68/68 | 30 phiên |
| 5.3.7 | 207/207 | 207/207 | 71 phiên, 75 + 41 + 60 + 31 |
| 5.3.6 revision | 558/558 | 558/558 | 159 phiên |
| 5.3.6 gốc | 535/558 | 535/558 | 153/159 phiên, 23 lượt sai cùng ID |
| 5.3.5, timeout tách riêng | 296/296 mỗi bộ | 296/296 mỗi bộ | 72 phiên |
| 5.3.4 | 160/160 | 160/160 | 46 phiên |
| 5.3.3 offline, mock | 57/57 mỗi bộ | 57/57 mỗi bộ | không gọi cloud |
| Chrome lịch sử | 269/269 | 269/269 | 8 bộ |
| Catalogue | 1.237/1.302 | 1.237/1.302 | 65 sai, exit 0 vì hợp đồng cổng cho phép ID cũ |
| Legacy gốc, Adult | 158/329, 313/329 | 158/329, 313/329 | 171 và 16 sai, exit 1 |
| Hardening gốc, revision | 25/31, 31/31 | 25/31, 31/31 | 6 sai ở gốc, exit 1 ở gốc |

5.3.6 gốc trả exit 1 ở mandatory 75/87, development 115/116, long_dialogues 172/180 và holdout 40/42. Challenge và reserve mỗi bộ 44/44, validation 45/45. Đối chiếu từng ID lỗi và khóa phiên/lượt giữa hai mốc. Không dùng revision thay số gốc. Các hợp đồng cũ có khác biệt về tuổi, mã khó nuốt, phạm vi và cách chấm. Xem [phân loại cũ](../phase_6_0/doi_chieu_cu.csv). Không mặc định mọi sai lệch cũ đều là lỗi nhãn hoặc đã được giải quyết.

29 nhóm có cùng kết quả và ID lỗi trước/sau. Các nhóm còn lại đạt đủ mẫu, gồm Phase 1 (96), 2 (133), 2.1 challenge/holdout (28/26), 2.1.1 dev/reg/holdout (15/42/18), 2.1.2 (104), Closure (12 và 41), follow-up và bản gốc (46 mỗi bộ), NLP v2/v3/dev/303 (21/45/26/8 theo đơn vị runner), Phase 3 legacy/strict (39 mỗi bộ), follow-up (33), 5.1 dev/challenge (61/23), 5.3.1 (90), 5.3.2 (52), 5.3.3 (57). Nhãn “holdout” chỉ là tên lịch sử.


## Ứng dụng, Chrome và SQLite

[Flask thật](../../../artifacts/phase_6_3/9478129f-01/browser/literal3/flask0.log) chạy bằng Python của .venv với app.py, URL từ log 127.0.0.1:63146. [Hai tab, bảy lượt, khởi động lại](../../../artifacts/phase_6_3/9478129f-01/browser/literal3/real.json) và [reset khi phản hồi bị trì hoãn](../../../artifacts/phase_6_3/9478129f-01/browser/edge3/edge.json) đều ok. Ca reset chạy riêng với diagnosis disabled. Các lượt chính dùng auto. Chrome 158.0.8127.108 cài trên Windows, chạy headless qua Playwright có sẵn.

- Trước sửa, [DOM](../../../artifacts/phase_6_3/9478129f-01/before/scope/dom.json) khớp API 108 lượt dù 52 lượt sai kỳ vọng. Do đó khớp hiển thị không đủ kết luận đúng ngữ nghĩa.
- [Sau sửa](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/dom.json) khớp 236/236 lượt qua 7 lô, trong đó 108 lượt mới gồm 99 SSE, 9 JSON (trước 89 và 19). So sánh câu nhập, phản hồi, facts, profile, hành động, pending, cảnh báo, ứng viên, ý định và thông tin bệnh đã khai. Kiểm tra loading, sidebar, reload lượt 2, [khởi động lại](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/web0/restart/result.json), reset cách ly và 108 snapshot cuối phiên. 236 gồm 108 của 6.3 và 128 của 6.2, không phải 236 lượt mới độc lập.
- L63-02 kiểm tra đổi thời điểm ho từ sáng thành tối qua, xen tâm sự, hết ngứa trong họng, phủ định sốt và lời kể về má. Cảnh báo khi không đi bộ nổi vì đau ngực và khó thở ở lượt 11 vẫn còn khi tóm tắt lượt 12.
- Ảnh trước → sau theo ID, gồm [N10 trước](../../../artifacts/phase_6_3/9478129f-01/before/scope/web0/S63-N10.png) → [sau](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/web0/S63-N10.png), [N29 trước](../../../artifacts/phase_6_3/9478129f-01/before/scope/web33/S63-N29.png) → [sau](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/web33/S63-N29.png), [N14 trước](../../../artifacts/phase_6_3/9478129f-01/before/scope/web0/S63-N14-T02.png) → [sau](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/web0/S63-N14-T02.png), [N15 trước](../../../artifacts/phase_6_3/9478129f-01/before/scope/web0/S63-N15-T02.png) → [sau](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/web0/S63-N15-T02.png). Kiểm chứng [đổi vị trí](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/web0/S63-N18.png), [hỏi viêm phổi](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/web33/S63-N22-T02.png), [phiên dài](../../../artifacts/phase_6_3/9478129f-01/sealed/verified/web96/L63-02.png).

## Chạy lại trong Windows PowerShell

Chạy ở thư mục gốc. Dùng cơ sở dữ liệu và thư mục kết quả mới, không thay .env. Với máy đã có đúng bộ Playwright cục bộ của dự án, chạy lệnh app.py ở cuối, mở địa chỉ in trong log. Cổng 0 để Flask tự chọn cổng trống.

```powershell
Set-Location 'D:\NCTU\AI\medical_expert_system'
$p = '.\.venv\Scripts\python.exe'
$a = 'artifacts/phase_6_3/9478129f-01'
$id = [guid]::NewGuid().ToString('N')
$dir = "artifacts/phase_6_3/$id"
New-Item -ItemType Directory -Path $dir | Out-Null
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Get-Location).Path
$env:CHAT_PROVIDER = 'disabled'
$env:ALLOW_CLOUD_CHAT = 'false'
$env:DIAGNOSIS_MODEL = 'auto'
$env:YAI_STORE_PATH = Join-Path (Resolve-Path $dir).Path 'qa.sqlite3'
$env:YAI_BROWSER_HEADLESS = '1'
$env:YAI_PLAYWRIGHT_PATH = (Resolve-Path 'artifacts/phase5_2/browser-driver/node_modules/playwright').Path
& $p -B -m unittest -v
& $p -B -m tests.test_causal_scope "$dir/verified" --include-62
foreach ($mode in 'auto','fallback','loss','forced') {
    & $p -B "$a/work/measure.py" "../$id" $mode
}
& $p -B "$a/work/perf.py" "../$id"
$env:HOST = '127.0.0.1'
$env:PORT = '0'
& $p app.py
```

Hai lệnh unittest và tests.test_causal_scope sử dụng mã trong dự án. Các lệnh measure và perf dùng script minh chứng tại máy. Khi tái chạy những nhóm cũ theo manifest, đổi thư mục đầu ra sang ID mới. Không chạy đè thư mục của lần nghiệm thu.


## Hiệu năng và giới hạn đo

[Script](../../../artifacts/phase_6_3/9478129f-01/work/perf.py) chạy riêng khi không còn job hồi quy, cùng máy, cùng chế độ auto offline và cùng tập. API dùng Flask test client, khởi động 61 lượt rồi đo 3 × 61 lượt. Chrome gửi 33 lượt, tách lượt đầu, đo 32 lượt còn lại. Đơn vị ms, p50 là trung vị, p95 dùng thứ hạng làm tròn lên. Cold là một lần đầu trên tiến trình mới, không bảo đảm cùng trạng thái cache hệ điều hành. Không cộng các phân vị thành tổng.

| Đại lượng | Trước p50 / p95 | Sau X26 p50 / p95 |
|---|---:|---:|
| API, n=183 | 7,50 / 13,12 | 9,86 / 18,54 |
| Chrome gửi đến hoàn tất, n=32 | 86,45 / 146,02 | 100,24 / 139,77 |
| HTTP trong Chrome, n=32 | 25,15 / 68,60 | 34,75 / 58,50 |
| Hiển thị sau khi nhận xong, n=32 | 28,95 / 38,12 | 31,29 / 45,66 |
| API cold, n=1 | 87,35 | 1.715,22 |
| Chrome cold, n=1 | 214,30 | 338,75 |

**Cảnh báo hiệu năng.** API p95 tăng 5,42 ms, Chrome p50 tăng 13,79 ms. Chrome p95 giảm 6,25 ms trong mẫu này. Hai lần trung gian cùng mã trước X26 cũng dao động lớn, API cold 14.119,30 và 2.458,97 ms, Chrome p95 175,96 và 131,05 ms. Không tách được ảnh hưởng tải máy, cache, khởi tạo model và xử lý ngôn ngữ. Không kết luận tăng tốc hoặc gán toàn bộ chênh lệch cho sửa mã. Nên đo xen kẽ nhiều chu kỳ khi có điều kiện. Không có lần chạy perf bị ngắt do timeout, [đối chiếu DOM](../../../artifacts/phase_6_3/9478129f-01/sealed/perf/dom.json) 0 lỗi trên 33 lượt sau sửa. API perf ghi thời gian, không có bộ đếm timeout riêng. Xem [trước](../../../artifacts/phase_6_3/9478129f-01/before/perf/), [lần trung gian](../../../artifacts/phase_6_3/9478129f-01/final/perf/), [đo lặp](../../../artifacts/phase_6_3/9478129f-01/remeasure/perf/) và [sau](../../../artifacts/phase_6_3/9478129f-01/sealed/perf/).

## Danh mục khóa và quyết định

- [Manifest](../../../artifacts/phase_6_3/9478129f-01/manifest.json) SHA-256 `588eb356cd18f111ba84eced7d364a682fbbf1c8149f3e41cdf6007a8b35b84c`. Dấu vân tay SHA-256 của bảng đường dẫn và hash 12 tệp mã, cấu hình và fixture (JSON sắp khóa, không gồm chính biên bản) là `79ff10c41c00f990a4d922e5c69a622f1d5b003cdf2c81a060939205587e8f9f`. Hash diff tracked được lưu riêng, không phải commit. [Chỉ mục](../../../artifacts/phase_6_3/9478129f-01/sealed/index.json) ghi SHA của 323 tệp bằng chứng. Không đưa DB hay khóa vào Git.
- Giữ nguyên 21/21 SHA-256 trong [danh mục đầu kỳ](../../../artifacts/phase_6_3/9478129f-01/before/assets.csv) và [cuối kỳ](../../../artifacts/phase_6_3/9478129f-01/sealed/assets.csv). Bảng metadata DB thật giống nhau, chỉ so tên, kích thước, mốc sửa đổi. Không suy ra kiểm tra nội dung DB thật. [Kiểm tra tĩnh](../../../artifacts/phase_6_3/9478129f-01/audit.json) biên dịch 102 Python, node --check 9 JS/MJS, quét các mẫu bí mật biết trước, liên kết và khoảng trắng. pip check và git diff --check đạt. Git báo chuẩn hóa LF/CRLF khi ghi một số tệp trên Windows. Không thay cấu hình Git.
- Chín tệp đã có được sửa gồm app.py, chatbot.py, conversation.py, intent_router.py, nlp.py, scripts/check_phase3_followup_live.py, scripts/check_phase5_3_chrome.mjs, tests/evaluate_continuity.py, .github/workflows/yai-offline-tests.yml. Thêm tests/test_causal_scope.py, tests/fixtures/phase_6_3/{manifest.json,scope.jsonl}, cùng ba tài liệu CHECKPOINT.md, 01_NGHIEM_THU.md, 02_MINH_CHUNG_BAO_CAO.md trong thư mục này. Bằng chứng riêng dưới artifacts theo quy ước ignore.
- **Quyết định tổng thể — CONDITIONAL.** Khóa phạm vi các kiểm tra kỹ thuật đã chạy trên Windows. Không còn P0/P1 được phát hiện chưa xử lý trong các ca nghiệm thu, không phát sinh ID lỗi lịch sử, không mất tài sản đã kiểm. Không tuyên bố hết lỗi ngoài mẫu. Còn P2 diễn đạt, hiệu năng khởi động biến động, thiếu người rà nhãn độc lập, tên đề tài chưa chốt và chưa xác định commit huấn luyện gốc. Ưu tiên người thứ hai kiểm N01/03/04, N07, N10–11, N14–15, N20–21, N29 và X26, so lượt và ảnh với lời khai. Đây là nghiệm thu có giới hạn của phần mềm nghiên cứu, chưa thẩm định lâm sàng. Dừng tại Phase 6.3.

