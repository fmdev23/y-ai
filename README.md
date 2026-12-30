# Y-AI

**Quy ước vận hành từ Phase 6.2.** Chỉ dùng workspace gốc `D:\NCTU\AI\medical_expert_system` trên nhánh `main`. Repository hiện hành là [fmdev23/y-ai](https://github.com/fmdev23/y-ai). Khởi chạy `python app.py` trong môi trường ảo tại đây. Các bản đóng gói ở Phase 6.1 chỉ được lưu làm minh chứng lịch sử.

[Tiếp quản và nghiệm thu 6.7](docs/phases/phase_6_7/01_BAO_CAO_TIEP_QUAN.md) · [Chuẩn bị bảo vệ](docs/thesis/bao_ve.md) · [Phase 6.6: lỗi đã sửa và lộ trình nộp](docs/phases/phase_6_6/01_KE_HOACH_VA_KET_QUA.md) · [Nghiệm thu 6.2](docs/phases/phase_6_2/01_NGHIEM_THU.md) · [Ma trận minh chứng Đồ án 2](docs/phases/phase_6_2/02_MINH_CHUNG_BAO_CAO.md)

Chatbot tìm hiểu triệu chứng trước khi đi khám, dùng Flask, SQLite, NLP, mô hình đã huấn luyện và cơ sở tri thức.

[Cấu trúc dự án, cách chạy và kiểm thử](docs/architecture/PROJECT_STRUCTURE.md)

## Hướng triển khai Đồ án 2 — phương án C

Xem [báo cáo tiến độ và minh chứng ngày 04/12/2026](docs/BAO_CAO_TIEN_DO_2026-12-04.md). Báo cáo có nguồn tải, bảng 21 tổ hợp, cách đọc điểm, biên bản Chrome trên 56 bản ghi nguồn và kịch bản bảo vệ.

[Kết quả thử hội thoại miền Tây trên Chrome có cửa sổ](docs/KIEM_THU_HOI_THOAI_2026-12-04.md) ghi hai phiên trước và sau sửa, các lỗi đã xác minh và vai trò của từng mô hình trong web.

[Biên bản kiểm thử mở rộng](docs/KIEM_THU_TOAN_DIEN_2026-12-04.md) ghi kết quả của 4.832 bản ghi nguồn, 138 kịch bản hội thoại, bản Flask đang chạy tại cổng 10002 và điểm đánh giá độc lập trên toàn bộ tập test DDXPlus.

[Hội thoại nhập vai trên bản mặc định cục bộ](docs/HOI_THOAI_NHAP_VAI_2026-12-05.md) giải thích AI lai, ML và MLP, ghi các lượt Chrome theo ca nguồn và đối chiếu checkpoint của demo với minh chứng train.

[Ma trận mô hình và kiểm thử ngày 05/12/2026](docs/DOI_CHIEU_MO_HINH_VA_HOI_THOAI_2026-12-05.md) chỉ ra từng dòng của 21 tổ hợp, mô hình nào tham gia vào chat và kết quả khi thay đổi số ca train.

Đã hoàn thành **21 tổ hợp huấn luyện và đánh giá (3 bộ × 7 họ mô hình)** trên ba bộ riêng gồm DDXPlus English v2, UCI Early Stage Diabetes và UCI Acute Inflammations. Từ Phase 5, Bernoulli Naive Bayes của DDXPlus được giữ cho nghiên cứu. Nhận định trong chat dựa trên Knowledge Base và Safety. Xem [kế hoạch C](docs/KE_HOACH_C.md), [báo cáo Đồ án 2](docs/Bao_cao_Do_an_2_Y_AI.md#410-kết-quả-mở-rộng-phương-án-c) và [bảo vệ Phase 5](docs/PHASE5_IMPLEMENTATION_REPORT.md).

Kiểm tra dữ liệu đầu vào, thư viện và trạng thái từng cặp thí nghiệm bằng lệnh sau.

```powershell
.\.venv\Scripts\python.exe -B train.py --check-setup
```

Chạy lượt thí nghiệm mới bằng `python train.py --train-diagnosis --output-dir artifacts/diagnosis-research/run-01`. Danh mục nguồn, phiên bản và mã SHA-256 nằm ở [data/datasets.json](data/datasets.json). Kết quả lịch sử nằm trong `artifacts/experiments.csv` và `artifacts/experiments.json`. Cấu hình `auto` kiểm tra checkpoint `artifacts/ddxplus_best.joblib` bằng [manifest DDXPlus](data/ddxplus_model_manifest.json).

Chạy `python -m scripts.compare_diagnosis --matrix` để đối chứng bảy mô hình DDXPlus từ ma trận trên ca mô phỏng có tối đa ba triệu chứng ánh xạ. Lượt này lưu `artifacts/diagnosis_sparse_matrix.json` để so sánh xếp hạng và số ca đủ ngưỡng hiển thị.

Lệnh `python train.py --train-all --output-dir artifacts/diagnosis-research/run-02` chạy cả ma trận và phần mở rộng VietMed-NER, MedQuAD, ViBioMIR. Báo cáo phần mở rộng nằm trong `extensions/extensions.json` dưới thư mục kết quả.

Xem danh sách tải dữ liệu và checkpoint, vị trí lưu, lệnh tự chạy và các tệp làm minh chứng trong [TAI_DU_LIEU_VA_TU_TRAIN.md](docs/TAI_DU_LIEU_VA_TU_TRAIN.md). Tham số `--output-dir` lưu kết quả của lượt tái lập vào một thư mục riêng.

## Chạy trên Windows

Mở PowerShell tại thư mục dự án và chạy lệnh sau. Để dùng hoàn toàn cục bộ, đặt hai biến môi trường trong phiên terminal này.

```powershell
Set-Location -LiteralPath 'D:\NCTU\AI\medical_expert_system'
.\.venv\Scripts\Activate.ps1
$env:CHAT_PROVIDER = 'disabled'
$env:ALLOW_CLOUD_CHAT = 'false'
python app.py
```

`app.py` đọc cấu hình môi trường nhưng không tự đổi Python interpreter. Hãy kích hoạt `.venv` trước khi chạy `python app.py`, hoặc gọi trực tiếp interpreter trong `.venv` như sau nếu lệnh `python` đang trỏ tới alias WindowsApps:

```powershell
.\.venv\Scripts\python.exe app.py
```

Mở http://127.0.0.1:10000 và giữ cửa sổ chạy server mở. Dừng bằng Ctrl+C. Cần chạy từ terminal của bạn hoặc start.cmd trên máy. Server được khởi động trong môi trường Codex có thể bị giới hạn mạng local và không truy cập được từ trình duyệt của bạn.

Máy mới chưa có môi trường:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Model đọc hiểu câu (khi được bật)
Khi `.env` có `CHAT_PROVIDER=semantic`, `ALLOW_CLOUD_CHAT=true` và `YAI_INTAKE=true`, mỗi câu được gửi tới model ngoài để đọc hiểu ([intake.py](intake.py)). Thứ tự thử: Gemini → Groq → Mistral → NVIDIA → TokenRouter → OpenRouter (đổi bằng `YAI_INTAKE_ORDER`); model nào thiếu key thì bỏ qua. Để giữ hạn mức miễn phí, câu chào, cảm ơn, “có/không” cụt và câu hỏi đã trả lời được từ tài liệu thì không gọi model. Model chỉ được trích đúng lời người dùng; luật cảnh báo chạy độc lập với model. Kiểm tra key bằng `python -B -m scripts.check_providers`.

Khi đã bật như trên, câu bình thường được đọc **cùng cả cuộc hội thoại** ([dialogue.py](dialogue.py)): model nhận câu mới, hồ sơ đang ghi, câu vừa hỏi và vài lượt gần nhất; mã chỉ nhận đúng chữ người bệnh, rồi ghép lời đáp từ nội dung có nguồn. Câu có dấu hiệu nguy hiểm, mua thuốc, tóm tắt vẫn đi đường luật. Một lượt kiểu này được chờ tối đa 7 giây. Tắt bằng `YAI_DIALOGUE=false`.

**Dữ liệu rời khỏi máy:** câu người dùng gõ tới nhà cung cấp đã cấu hình; gói miễn phí có thể dùng nội dung đó để cải thiện sản phẩm. Chỉ dùng dữ liệu giả lập. Muốn chạy hoàn toàn tại máy thì đặt `ALLOW_CLOUD_CHAT=false`.

Chạy `python -m unittest` không đọc `.env`, không gọi dịch vụ ngoài và không ghi vào `.runtime`.
Khóa cần thì điền vào `.env` (không ghi vào mã hay tài liệu): `MISTRAL_API_KEY` và `NVIDIA_API_KEY` là hai nguồn miễn
phí thêm. Cả hai có thể dùng câu gửi đi để cải thiện sản phẩm của họ, nên chỉ thử bằng dữ liệu giả lập. Sau khi điền,
kiểm tra bằng `python -B -m scripts.check_providers`.

## Hiểu câu khi không có model

Ứng dụng không phụ thuộc API: khi mọi model tắt, lỗi hoặc hết hạn mức, [local_nlu.py](local_nlu.py) tự đọc câu (bộ phận × cảm giác, viết tắt, không dấu, phủ định, người thân) và trả lời theo [knowledge_base/complaint_guide.json](knowledge_base/complaint_guide.json): khoa nên khám, lúc nào đi sớm, lúc nào gọi 115. Nội dung hướng dẫn diễn giải từ NHS/WHO, chưa được nhân viên y tế duyệt (`PENDING_CLINICAL_REVIEW`). Tắt lớp này bằng `YAI_LOCAL_NLU=false`. Lỗi đã tìm và sửa được đánh mã trong [sổ lỗi](docs/phases/phase_7/SO_LOI.md).

## Hỏi đáp trong phạm vi

Câu hỏi về bệnh thường gặp (dấu hiệu, có lây không, bao lâu, chăm sóc, khi nào đi khám) được [answers.py](answers.py) trả lời từ
[knowledge_base/self_care.json](knowledge_base/self_care.json): 18 thẻ diễn giải từ trang NHS, không nêu tên thuốc hay liều,
**chưa có bác sĩ thẩm định** (`PENDING_CLINICAL_REVIEW`). Câu cụt như “chườm nóng được không” lấy chủ đề từ điều đang kể.
Nguồn không nói tới thì trả lời là không nói tới. Câu kèm dấu hiệu nặng vẫn đi qua luật cảnh báo, câu hỏi thuốc vẫn theo luật thuốc.

## Phiếu đưa dược sĩ

Cho người không đi khám được và ra nhà thuốc nhưng không biết nói sao. Người bệnh kể trong khung chat rồi nhắn ví dụ “ra tiệm mua thuốc nói sao”, hoặc bấm **Đi mua thuốc** ở đầu khung chat.

- Phiếu chỉ chép lại điều người bệnh đã kể: đang bị gì, từ khi nào, lời tả thêm, tuổi, có thai/cho con bú, dị ứng thuốc, bệnh nền, thuốc đã dùng, thói quen. Chỗ chưa biết được ghi “(chưa nói)” và hỏi gộp một lần.
- Không chọn thuốc, không chỉ liều. Thuốc kê đơn được nhắc là cần đơn bác sĩ (Thông tư 02/2018/TT-BYT, NHS).
- Có dấu hiệu cấp cứu thì không đưa ra nhà thuốc: bảo gọi 115 và đưa phiếu cho nhân viên y tế. Nói đến tự hại thì không lập phiếu.
- Mua cho con, cha mẹ, người nhà: lập phiếu riêng, triệu chứng không ghi sang người nói.
- Đang trễ kinh: nhắc thử thai trước khi dùng thuốc.

Mã nguồn: `pharmacy.py`, API `GET /api/pharmacy`. Lời khuyên “nên đi khám” lấy từ `knowledge_base/complaint_guide.json` và **chưa có dược sĩ hay bác sĩ duyệt** (`PENDING_CLINICAL_REVIEW`).

## Người bạn đồng hành

Người bệnh không chỉ tra triệu chứng: họ kể chuyện buồn, sợ, mệt, hoặc nói lan man. Lớp `companion.py` trả lời những lúc luật triệu chứng không có gì phù hợp để nói.

- Tuyệt vọng, bị bạo lực, nghe/thấy điều người khác không, muốn hại người khác: lời viết sẵn kèm số liên hệ, không để model tự viết. Câu tuyệt vọng được hỏi thẳng một lần; trả lời “có” thì bật cảnh báo tự hại.
- Tâm sự, chuyện phiếm, câu app chưa hiểu: model viết lời (khi được phép) và phải qua bộ kiểm duyệt cục bộ; không có model thì dùng lời theo chủ đề tại máy.
- Triệu chứng và cảnh báo cấp cứu vẫn do Safety và Knowledge Base quyết định; model không chẩn đoán, không nêu thuốc hay liều.
- Ngoài sức khỏe và cảm xúc (toán, lập trình, giá cả…) thì từ chối nhẹ.

Tắt bằng `YAI_COMPANION=false`. Đây không phải trị liệu tâm lý; nội dung **chưa được người có chuyên môn duyệt** (`PENDING_CLINICAL_REVIEW`). Thiết kế: `docs/phases/phase_8/THIET_KE_DONG_HANH.md`.

## Thời gian chờ

Người dùng không phải đợi model chậm. Mọi lần gọi model của một lượt dùng chung một hạn: 5 giây, câu dài hơn 160 ký tự được 7 giây, không bao giờ quá 8 (`YAI_REPLY_SECONDS`). Model đầu quá 3 giây chưa trả lời thì gọi thêm model kế tiếp và lấy câu nào về trước. Model lỗi hoặc hết hạn mức bị bỏ qua một lúc; hết giờ thì câu trả lời do phần xử lý tại máy lập. Phần xử lý tại máy chỉ vài chục mili giây (model ML được nạp sẵn khi mở server).

## Hướng nhận định

Luật trong `knowledge_base/patient_guidance.json` nêu **một hướng để hỏi bác sĩ**, không chẩn đoán. Mỗi luật có địa chỉ trang
NHS đã đối chiếu, chỉ áp dụng cho người lớn, và chưa được bác sĩ thẩm định. Kiểm tra bằng:

```powershell
.\.venv\Scripts\python.exe -B -m scripts.run_intake_scenarios artifacts/<thư mục mới> --offline --file tests/scenarios/assessment_checks.json
```

## Cảnh báo cấp cứu và cách đo

Hai lớp tại máy. Luật trong `safety.py` là lớp báo cấp cứu. Khi luật im lặng, [danger_model.py](danger_model.py) (TF-IDF theo
ký tự và từ, hồi quy logistic, học lúc mở máy chủ từ `data/emergency_sentences.jsonl`) có thể **hỏi lại**: “lời bạn kể nghe gần
với tình huống …, nếu đúng hãy gọi 115”. Nó không tự báo cấp cứu; người dùng trả lời “đúng” thì mới thành lời dặn gọi. Tắt bằng
`YAI_DANGER_MODEL=false`. Dữ liệu học là câu giả lập (lô 1 đến 4 và hội thoại để chỉnh), nên chưa biết kết quả với người dùng thật.
Đo: chạy `scripts/measure_emergency.py run` rồi `python -B -m scripts.measure_danger_model <lô.jsonl> <kết quả luật.json>
--output <mới.json>`. Trên lô 5 (228 câu, không dùng để học hay chỉnh, chạy tắt model): luật 70/178, luật hoặc câu hỏi lại
149/178, câu lành bị hỏi thừa 2/50. Bật model: app tự báo 110/178, báo hoặc hỏi lại 154/178 (phụ thuộc hạn mức miễn phí). Lô 5 cũng do model sinh như các lô học nên con số có thể cao hơn thực tế.


Luật trong `safety.py` là lớp cảnh báo chính. Khi có model, model được **thêm** cảnh báo từ đúng lời người dùng, không được gỡ.
Cảnh báo gọi 115 chỉ hiện trong câu trả lời khi lời kể cần đến. Ứng dụng không nhận ra hết mọi cách nói (đo trên câu mới, chỉ dùng luật: 56%).

- Danh sách 54 tình huống theo nguồn công bố: `data/emergency_checklist.json`; biên bản đối chiếu:
  `docs/phases/phase_9/BIEN_BAN_RA_SOAT.md`. Chưa có bác sĩ thẩm định.
- Đo lại: `python -B -m scripts.measure_emergency run <câu.jsonl> --output <kết quả mới.json>` (thêm `--models` để bật model).
- Đo việc trích triệu chứng (50 ca có nhãn): `python -B -m scripts.measure_extraction <thư mục mới> --offline` (bỏ `--offline` để đo với model thật). Ca tự viết và được dùng để sửa lỗi, nên không phải bộ kiểm tra độc lập.
- Đo một model đọc hiểu ngữ cảnh: `python -B -m scripts.measure_understanding <thư mục mới> --model <nhà cung cấp>:<tên model> --file tests/scenarios/understanding_holdout.json` (gọi dịch vụ thật, tốn hạn mức). `understanding_dev.json` dùng để chỉnh; `understanding_holdout.json` chỉ xem tổng số, không chỉnh theo từng câu.

## Chế độ cục bộ mặc định

Y-AI dùng NLP ngoại tuyến trong Python và Logistic Regression cho một phần bài toán assertion. Câu mơ hồ có dấu hiệu phù hợp sẽ tạo một câu hỏi xác nhận. Safety và Knowledge Base xử lý cảnh báo, phạm vi tuổi và nhận định tham khảo trên CPU.

```dotenv
CHAT_PROVIDER=disabled
DIAGNOSIS_MODEL=auto
ALLOW_CLOUD_CHAT=false
```

`CHAT_PROVIDER` điều khiển kết nối mô hình ngôn ngữ. `DIAGNOSIS_MODEL=auto` xác minh và tải checkpoint DDXPlus với trạng thái `research_only`. `DIAGNOSIS_MODEL=disabled` bỏ bước tải. Xem trạng thái thực tế tại `/api/status`. Khi chạy cục bộ và để trống `SECRET_KEY`, SQLite giữ khóa ký cookie để phiên tiếp tục hoạt động sau restart. Chế độ production yêu cầu khóa cấu hình riêng.

## Kiểm thử hội thoại Phase 5.1

Sidebar và bản tóm tắt dùng chi tiết đã xác nhận theo triệu chứng, gồm thời điểm bắt đầu, vị trí, thời lượng mỗi cơn và bối cảnh. Khi mốc thời gian có thể thuộc nhiều dấu hiệu, Y-AI hỏi lại triệu chứng cần cập nhật.

```powershell
.\.venv\Scripts\python.exe -B -m scripts.evaluate_phase5_1 --output artifacts/phase5_1/replay-local
.\.venv\Scripts\python.exe -B -m unittest tests.test_phase5_1 -v
```

DeepSeek Shadow Mode chạy trong runner nghiên cứu riêng. Runner dùng fixture kỹ thuật đã khóa và chỉ gửi lượt tổng hợp đủ điều kiện. Để thử TokenRouter cần cờ `--tokenrouter`, `YAI_SHADOW_ENABLED=1` và `TOKENROUTER_API_KEY` trong môi trường của runner. Địa chỉ mặc định là `https://api.tokenrouter.com/v1` và model `deepseek/deepseek-v4.1-flash-1017-free`. Flask tiếp tục dùng cấu hình đang có. [Cách đo và giới hạn Phase 5.1](docs/PHASE5_1_IMPLEMENTATION_REPORT.md)

## Thử nghiệm Groq trên demo

Y-AI mặc định xử lý hội thoại cục bộ. Trong môi trường demo với dữ liệu giả lập, backend tự gọi Groq để hiểu câu nhập khi đủ cấu hình. Safety được kiểm tra trước. Backend đối chiếu đề xuất ngôn ngữ với văn bản và ngữ cảnh, sau đó quyết định cách lưu dữ kiện và phản hồi.

```dotenv
APP_ENV=development
CHAT_PROVIDER=semantic
ALLOW_CLOUD_CHAT=true
GROQ_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=
```

Đặt key ở biến môi trường của Flask hoặc tệp `.env` cục bộ theo [.env.example](.env.example). GitHub và Cloudflare dùng credential riêng trong runner kiểm tra quyền. OpenRouter và TokenRouter có runner đánh giá riêng trên mẫu tổng hợp.

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_phase5_2 -v
.\.venv\Scripts\python.exe -B -m scripts.benchmark_phase5_2 --output artifacts/phase5_2/replay-local
```

Xem [báo cáo Phase 5.2](docs/PHASE5_2_IMPLEMENTATION_REPORT.md), [kết quả API thật](docs/PHASE5_2_LIVE_API_RESULTS.md) và [cách đo](docs/PHASE5_2_BENCHMARK.md).

## LM Studio tùy chọn

Trên ThinkPad E14 Gen 4 Ryzen 7 5825U, RAM 8 GB, cấu hình đã kiểm thử là **Qwen2.5-1.5B-Instruct Q4_K_M**, context 2.048, một lượt song song và chạy CPU. Tải bản GGUF của nhà phát hành hoặc dùng bản đã nhập trong LM Studio. [Tệp Q4_K_M chính thức](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/main/qwen2.5-1.5b-instruct-q4_k_m.gguf)

```powershell
lms server start --bind 127.0.0.1 --port 1234
lms load qwen2.5-1.5b-instruct --context-length 2048 --parallel 1 --gpu off --identifier yai-qwen-1.5b
lms ps
.\start.ps1
```

Trong `.env`, đặt tên model đúng với cột identifier của `lms ps`.

```dotenv
CHAT_PROVIDER=lmstudio
LMSTUDIO_BASE_URL=http://127.0.0.1:1234/v1
LMSTUDIO_MODEL=yai-qwen-1.5b
ALLOW_CLOUD_CHAT=false
```

Python xử lý các dữ kiện đã rõ. Với cách kể mơ hồ có từ khóa gợi ý, LM Studio nhận câu hiện tại cùng các mã dấu hiệu liên quan để chọn một dấu hiệu cần hỏi lại. Dấu hiệu do LM Studio gợi ý chỉ được lưu sau khi người dùng xác nhận. Chế độ LM Studio cục bộ dành tối đa 3 giây cho bước này rồi tiếp tục bằng dữ kiện sẵn có. `CHAT_PROVIDER=disabled` dùng NLP, ML và tri thức cục bộ. Chế độ `auto` thử LM Studio rồi quay về xử lý nội bộ. Hai cấu hình cloud cũ dùng tên `gemini` hoặc `openai` và yêu cầu bật `ALLOW_CLOUD_CHAT`. Khởi động lại Flask sau khi sửa `.env`.

`/api/providers/status` cho biết cấu hình. Sau mỗi lượt chat, `processing.understanding` trong `/api/case` cho biết nhà cung cấp đã dùng, thời gian xử lý ngôn ngữ và lý do quay về xử lý nội bộ. Dòng trạng thái ở web hiện “LM Studio đã phân tích câu nhập” khi nhận được kết quả hợp lệ. [Biên bản đo thực tế trên Chrome](docs/KIEM_THU_LM_STUDIO_2026-12-04.md)

## Dùng thử

Nhập “Tôi sổ mũi và đau họng hai ngày nay”, sau đó hỏi “Vậy tôi có thể bị gì?” và “Tôi nên làm gì tiếp?”. Có thể kể thêm hoặc sửa triệu chứng. Nút Có/Không là gợi ý khi cần phân biệt các khả năng gần nhau.

Thử phiên mới với “Tui 29 tuổi, sốt, ho, đau cơ và ớn lạnh từ bữa hôm qua”. Knowledge Base đối chiếu nhóm dấu hiệu với nguồn tham khảo. Nhập tiếp “Tui hết ho rồi” để xem nhận định cập nhật. Nếu có dấu hiệu cần đánh giá y tế, Safety xử lý trước bước nhận định.

Chat nhận thêm cách kể như “nhói nhẹ ở vùng đầu”, lưu mức ảnh hưởng sinh hoạt, vị trí và đặc điểm cơn đau. Mỗi lượt hỏi một thông tin còn thiếu; không hỏi lại nguyên câu khi đã nhận câu trả lời. Đau đầu/chóng mặt đơn thuần không tự dẫn tới tên migraine: cần thêm đặc điểm cơn phù hợp. Khi chưa đủ dữ kiện, có hướng đánh giá theo nhóm triệu chứng và hướng dẫn có nguồn thay vì lặp câu chung.

Trạng thái “Phản hồi theo dữ liệu tham khảo” gắn với Knowledge Base. Trạng thái “LM Studio đã phân tích câu nhập” cho biết lượt đó dùng LM Studio để hiểu lời kể. Khi thiếu hoặc không xác minh được checkpoint, ứng dụng vẫn trả lời bằng luồng ngoại tuyến.

Các mẫu có nguồn nằm trong `knowledge_base/patient_guidance.json` và dùng chung cho các chủ đề ở người trưởng thành. Các nhóm triệu chứng có dấu hiệu riêng được hiển thị song song trong sidebar, ưu tiên hướng dẫn khám khi cần. Bệnh do người dùng báo có mục riêng. Khi người dùng đổi chủ đề, chat xử lý lượt mới cùng dữ kiện còn hiệu lực. Tải lại trang khôi phục tối đa 30 lượt trao đổi gần nhất của phiên.

Tên bệnh người dùng báo được lưu riêng với kết quả suy luận. Chat phân biệt tự báo, nghi ngờ, kết quả xét nghiệm, chẩn đoán do người dùng thuật lại, đính chính và tiền sử. Phạm vi tên bệnh hỗ trợ nằm trong `reported_conditions` của cơ sở tri thức. Khi có dấu hiệu cần đánh giá sớm, chat ưu tiên hướng dẫn khám trước phần đối chiếu.

Trong cùng một phiên, thử “Tui đi tiểu thấy rát, đi tiểu hoài”, “Hỏi chi vậy?”, “Dạ”, rồi “Dạ, hổng có nghen”. Chat giải thích câu hỏi đang chờ, giữ câu hỏi qua lời xác nhận xã giao và ghi câu trả lời khi bạn nói rõ. Với “đỡ chút rồi”, chat hỏi dấu hiệu nào thay đổi để tránh tự coi là đã hết.

Bộ kiểm thử tự động đọc `data/dialogue_cases.json`. Bộ này kết hợp ca viết riêng và các biến thể đảo thứ tự, tách lượt, phủ định, đính chính và yêu cầu tổng hợp. Lượt kiểm tra ngày 10/11/2026 đạt 329/329 lượt trên 138 kịch bản ở cả hai chế độ mô hình phân loại. Bộ ca dùng lời kể tiếng Việt chuẩn và cách nói miền Tây do nhóm biên soạn. Chạy cả hai chế độ để tái lập.

```powershell
.\.venv\Scripts\python.exe -B -m scripts.evaluate_dialogue --split all
.\.venv\Scripts\python.exe -B -m scripts.evaluate_dialogue --split all --model disabled
```

## Cấu trúc còn giữ

- app.py: cấu hình, khởi động và API chat.
- chatbot.py, conversation.py, nlp.py: hiểu câu, giữ bối cảnh và dữ kiện.
- engine.py, rules_vie.py, knowledge_base.py, knowledge_base/: đối chiếu và nguồn.
- providers.py: kết nối AI và kiểm tra đầu ra.
- storage.py: phiên SQLite.
- templates/, static/: giao diện chat.
- assertion_model.py, train.py, data/, artifacts/: ML và MLP nhỏ, dữ liệu và model đã học.
- `diagnosis_data.py`, `diagnosis_training.py` và `diagnosis.py` kiểm tra nguồn, chạy ma trận thực nghiệm và xác minh checkpoint DDXPlus.
- `extension_training.py` chạy các thí nghiệm nhận diện, xếp hạng nguồn và khảo sát truy vấn.
- docs/: quy định học phần và các tài liệu báo cáo cần giữ.
- test_app.py: bộ kiểm tra gọn cho chức năng chính.

Không còn thư mục tools, reports, dist, ảnh render tạm, pipeline PhoBERT hay màn hình quản trị/thực nghiệm.

## Kiểm tra và thực nghiệm

```powershell
.\.venv\Scripts\python.exe -B -m unittest test_app
.\.venv\Scripts\python.exe -B train.py --check-setup
.\.venv\Scripts\python.exe -B train.py --evaluate-vi
.\.venv\Scripts\python.exe -B train.py --results
.\.venv\Scripts\python.exe -B train.py --evaluate
```

`python train.py` huấn luyện hai model assertion vào `artifacts/assertion-research/`. Dùng `--output-dir` cho lượt mới. Để chạy ứng viên assertion vừa train trong môi trường QA, đặt `YAI_ASSERTION_RESEARCH_DIR` cùng `YAI_ASSERTION_ML_SHA256` hoặc `YAI_ASSERTION_MLP_SHA256` từ báo cáo của đúng file.
