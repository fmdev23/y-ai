# Bàn giao phiên 30/12/2026: đóng phát triển, chuyển sang viết quyển Đồ án 2

Tệp này thay cho `BAN_GIAO_PHIEN_2026-12-29.md` và ưu tiên hơn `CLAUDE.md` ở những chỗ khác nhau. Xoá được khi không còn cần.

**Cách dùng:** mở cuộc trò chuyện mới, dán **lời nhắc tiếp quản** ở mục 10 trước, sau đó mới dán lời nhắc viết báo cáo của bạn.

## 1. Kết luận: có nên bắt đầu viết quyển chưa?

**Nên, bắt đầu ngay.** Chức năng và kiến trúc đã đủ để mô tả; các cổng kiểm tự động đều đạt. Điều kiện đi kèm:

1. **Đóng tính năng.** Từ giờ chỉ sửa lỗi lộ ra khi tập demo, sửa lỗi nào chạy lại đủ cổng kiểm đó.
2. **Phần mềm chưa hết lỗi.** Riêng ngày 30/12 lượt rà lại còn tìm thêm gần 30 lỗi (L-509 đến L-537), có nhiều lỗi P1. Mỗi lượt chat thử mới ngoài kịch bản vẫn lộ thêm lỗi, kể cả sau khi các cổng kiểm tự động đã đạt. Chat tự do sẽ còn chỗ hiểu sai, nhất là khi model miễn phí hết lượt. Quyển phải viết đúng như vậy.
3. **Chưa đạt, không được viết là đạt:** bác sĩ thẩm định nội dung y khoa; thử với người dùng thật; người rà soát dữ liệu thứ hai.
4. **Hỏi giảng viên hướng dẫn các mục ở mục 7.** Số trang đã chốt: không quy định, trên 50 hoặc trên 70 trang đều được (người dùng xác nhận 30/12).

## 2. Trạng thái kho

- Nhánh `main`, HEAD `2ba4b59` (“followup”): người dùng đã commit đợt 24–26 và push ngày 30/12, khớp với `origin/main`.
- Sau đó chỉ có tài liệu này (và ghi chú trạng thái) được cập nhật, chưa commit. Muốn commit phải hỏi người dùng.
- `origin` trỏ tới `fmdev23/Medical_ExpertSystem`, còn `CLAUDE.md` ghi `fmdev23/y-ai`.

## 3. Việc đã làm ở phiên này

- **Đợt 24** (L-463 đến L-477): đo trên câu chưa từng thấy, thêm quy tắc chung và hai bộ phân loại học từ dữ liệu.
- **Đợt 25** (L-479 đến L-508): thêm `dialogue.py`, model đọc câu mới cùng hồ sơ và câu vừa hỏi, mã kiểm lại rồi mới ghi.
- **Đợt 26** (L-509 đến L-537), rà toàn dự án:
  - Gói demo không khởi động được (thiếu mô-đun và dữ liệu).
  - Lớp hội thoại làm mất bệnh nền và bệnh được chẩn đoán, giành mất câu hỏi liều thuốc.
  - Câu gõ không dấu bị mất triệu chứng hoặc gắn sai bệnh.
  - “Muốn xỉu” bị hỏi có muốn tự tử; “uống thuốc xong người lả đi” không cảnh báo.
  - Độ bắt cấp cứu trên lô 5 tụt mà chưa ai đo (mục 4).
  - Chỗ đau thứ hai bị gộp mất vào chỗ đau cũ; chi tiết bị xoá khi triệu chứng quay lại.
  - “Tức ngực” bị hỏi về tinh hoàn; “giờ bình thường rồi” bị lấy làm thời điểm khởi phát.
  - Đính chính con số kiểm chéo 94,3% (L-510).
- Đọc lại toàn bộ mã, tài liệu, test, script, dữ liệu và văn bản của trường. Bộ dữ liệu khoá (fixture) trong test chỉ kiểm cấu trúc, không đọc từng dòng.
- Tái lập được `artifacts/diagnosis-research/run-01` (bản chạy lại ở `artifacts/phase_19/tai_lap_2026-12-30/`).

## 4. Số liệu được phép dùng trong quyển

### 4.1. Ba bộ dữ liệu, mỗi bộ 7 mô hình (đúng yêu cầu giảng viên)

Nguồn: `artifacts/diagnosis-research/run-01/experiments.csv` (chạy 27/12). **Dùng run-01, không dùng `artifacts/experiments.csv`.**

| Bộ | Mô hình được chọn | Validation macro-F1 | Test accuracy | Test macro-F1 |
|---|---|---|---|---|
| DDXPlus (tiếng Anh, tổng hợp) | BernoulliNB | 0,9975 | 0,9944 | 0,9953 |
| UCI Early Stage Diabetes | ExtraTrees | 0,9330 | 0,9019 | 0,8951 |
| UCI Acute Inflammations (120 dòng) | Logistic Regression | 1,0 | 1,0 | 1,0 |

Phải nêu kèm:
- DDXPlus khi chỉ có một phần triệu chứng: macro-F1 của mô hình được chọn còn **0,3004** (các mô hình khác 0,52–0,54). Đây là lý do DDXPlus chỉ để nghiên cứu (`research_only`), không dùng trong chat.
- Hai bộ UCI không được chatbot gọi. Acute Inflammations đạt 1,0 vì bộ quá nhỏ và quá dễ tách.
- Không có deep learning tinh chỉnh sâu: chỉ có MLP nhỏ, và một thí nghiệm dùng bộ mã hoá E5 đóng băng.

### 4.2. Hiểu câu và cảnh báo

| Số đo | Giá trị | Bằng chứng |
|---|---|---|
| Câu chưa từng thấy, lần chạy đầu, tắt model (5 bộ) | 59–79% số lượt | `NHAT_KY_2026-12-28.md`, đợt 24 |
| Như trên, bật model | 76–81% | như trên |
| Lô 5 cấp cứu, tắt model, chỉ luật | 73/178 | `artifacts/phase_19/lo5-2026-12-30-chot.json` |
| Lô 5, luật hoặc câu hỏi lại | 137/178 | như trên |
| 960 câu than phiền nhẹ bị hỏi lại một tình huống cấp cứu (tắt model) | 93 trước khi sửa L-536, 70 sau | `artifacts/phase_19/hoi_lai_cau_nhe_2026-12-30.txt` |
| Bộ phân loại cấp cứu, kiểm chéo theo nhóm câu (chưa tính bộ lọc) | được hỏi 91,3–92,4%; đúng tình huống 86,3–86,8% | `artifacts/phase_19/kiem_cheo_nhom_cau_2026-12-30.txt` |

Lô 5 đã được xem khi sửa L-528, nên **không còn là bộ chưa thấy**. Lịch sử của nó: 149/178 (29/12), 129/178 (30/12 trước khi sửa), 137/178 (sau khi sửa).

**Không dùng:** 154/178 khi bật model (đo 29/12, chưa đo lại); 94,3% (L-510); số trong `docs/dashboard/checklist.csv` và quyển 27/12.

### 4.3. Kiểm tra phần mềm (không phải độ chính xác y khoa)

- Unit test: 743/743 (`artifacts/phase_18/don-vi-45.txt`).
- Hồi quy và Chrome: 24/24 đạt (19 nhóm lệnh hồi quy, 5 bước Chrome) (`artifacts/phase_18/hoi-quy-120.txt`).
- Số đo tắt model (`artifacts/phase_18/so-lieu-122.txt`): kịch bản 31/32, 38/38, 25/25, 40/40, 21/22; trích xuất 103/104; ngữ cảnh 114/115 và 96/100; nhận định 36/36 và 55/60; 0 triệu chứng tự thêm, 0 cấp cứu bị sót trong các bộ này.
- 4 bộ hội thoại nhiều lượt, bật model: 38/39, 31/34, 28/29, 24/25 (`artifacts/phase_19/h*-chot-30-12.txt`). Cùng mã, các lượt chạy lệch nhau 1–2 lượt vì model trả lời khác nhau hoặc hết giờ. Câu do AI đặt và đã dùng để sửa lỗi, **chỉ là kiểm hồi quy**.

## 5. Còn dang dở và giới hạn

- **L-462** (P2): “tui té xe, sưng cổ chân” bị xử như cấp cứu. Đang giữ cho an toàn, chờ người dùng quyết.
- **L-478** (P2): tắt model thì nhiều cách nói lạ không vào sổ. Ví dụ “lâu lâu cũng bị vậy” sau khi cơn đau đã hết chỉ được chép nguyên văn.
- Bật model: cơn đau tái diễn có thể vẫn mang trạng thái “đã hết”, kèm tần suất và thời điểm.
- **L-045, L-285**: câu không chủ ngữ dễ ghi nhầm người; cấp cứu nói theo cách mới còn sót nhiều.
- **L-528** (một phần): độ bắt cấp cứu chưa về mức 149/178.
- Lớp hội thoại phụ thuộc model miễn phí; hết lượt (429) thì chất lượng giảm rõ. Lời của model có thể thêm lời khuyên chung (mã cho phép nhắc oresol).
- Chưa thử cài trên máy sạch (cần tải thư viện, phải hỏi trước khi tải).
- Ba mục trong `complaint_guide` chưa có nguồn riêng (general, tremor, breast).
- Ảnh trong `docs/evidence` là giao diện cũ: **phải chụp lại**.
- Số hotline trong app đọc ngày 28/12: người dùng tự kiểm lại trước demo.

## 6. Kế hoạch đến hạn nộp

| Ngày | Việc |
|---|---|
| 31/12 (T5) | Hỏi giảng viên (mục 7). Chốt đề cương chương mục |
| 31/12 – 01/01 | Chương 2 và 3; vẽ sơ đồ kiến trúc, CSDL, ca sử dụng; chụp ảnh giao diện mới |
| 02/01 (T7) | Chương 1, 4, kết luận; phụ lục; xuất Word theo QĐ 309 |
| 03/01 (CN) | Rà số liệu với bằng chứng, tập demo trên đúng máy sẽ dùng, đóng gói CD |

Mỗi ngày dành khoảng 30 phút chat thử như người bệnh thật, bằng câu mới; lỗi nặng thì sửa ngay, chạy lại đủ cổng kiểm.
| 04–10/01 | Nộp |

**Model miễn phí:** ngày 30/12 có Gemini, Groq, NVIDIA trả lời được; hai cổng TokenRouter và OpenRouter báo hết hạn mức. Kiểm lại trước demo bằng `.\.venv\Scripts\python.exe -B -X utf8 artifacts\phase_19\kiem_khoa.py`. Không tạo nhiều tài khoản Groq: chính sách của Groq cấm.

**Tập demo:** chạy `python app.py`, mở cổng 10000. Thử trước đúng ngày (model miễn phí có hạn lượt). Cảnh báo cấp cứu được giữ suốt phiên: mỗi kịch bản demo nên mở phiên mới. Chuẩn bị sẵn phương án tắt mạng: app vẫn chạy nhưng hiểu kém hơn.

## 7. Cần người dùng cung cấp hoặc hỏi giảng viên

1. ~~Số trang~~: đã chốt, không quy định; viết cụ thể, trên 50 hoặc 70 trang là bình thường.
2. **Tên đề tài** đã được duyệt. Các phương án trong tài liệu: `docs/De_cuong_dinh_huong_AI_ML_DL.docx`, `docs/KE_HOACH_C.md`. Lưu ý chữ “chẩn đoán phân biệt” mạnh hơn khả năng thật.
3. Giảng viên có đòi **deep learning** không (lời dặn: “tập trung làm về AI, ML, DL”).
4. Họ tên, MSSV, mã ngành, tên giảng viên hướng dẫn.
5. QĐ 309 (khoá luận) có áp dụng cho Đồ án 2 không.
6. Trường có yêu cầu khai việc dùng công cụ AI không.
7. Báo cáo tuần và số lần gặp giảng viên (yêu cầu tối thiểu 4).

## 8. Tài liệu để viết

- Yêu cầu: `docs/112_Ke Hoach_Do An 2_CNTT_Khoa 2023_HK1_2627.pdf`; trình bày: `.run-tmp/Quyết định trình bày khóa luận, đồ án tốt nghiệp.txt`.
- Khung cũ: `docs/thesis/bao_cao.mau.md` + `scripts/build_thesis.py` + `scripts/export_thesis_docx.py` (định dạng QĐ 309).
  - **Cả hai script ghi đè bản 27/12: đổi tên tệp đầu ra trước khi chạy.**
  - Chương 3 đã lỗi thời: thiếu `dialogue.py`, `intake.py`, `local_nlu.py`, `followup.py`, `companion.py`, `pharmacy.py`, `danger_model.py`, `/api/pharmacy`; nói model ngoài tắt mặc định; danh sách an toàn và trường phiên cũ. QĐ 309 đòi chương 3 là “Tổng quan vấn đề”.
- Sổ lỗi: `docs/phases/phase_7/SO_LOI.md`. Nhật ký: `docs/phases/phase_7/NHAT_KY_2026-12-28.md`. Trạng thái: `PROJECT_STATUS.md`.
- Kiến thức trong app: 10 chủ đề hướng dẫn, 11 bệnh tự khai, 31 luật nhận định (24 bệnh), 49 nhóm than phiền, 31 thẻ tự chăm sóc, 54 tình huống cấp cứu; 1741 dòng câu cấp cứu (1414 câu khác nhau), 140 câu đời thường, 333 câu tâm trạng.
- Đoạn ghi nguồn y khoa: “Đối chiếu với nguồn công bố (NHS, WHO, Bộ Y tế); chưa có bác sĩ thẩm định”.

## 9. Lệnh và quy tắc

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8
N=3 timeout 1500 bash artifacts/phase_14/cong_cu/don_vi.sh > artifacts/phase_18/don-vi-46.txt 2>&1
YAI_SKIP_DOTENV=1 bash artifacts/phase_14/cong_cu/hoi_quy_chrome.sh 121 > artifacts/phase_18/hoi-quy-121.txt
bash artifacts/phase_14/cong_cu/do_so_lieu.sh 123
```

- Trả lời tiếng Việt. Không tự commit hay push. Không mở `.env`. Gọi model miễn phí chỉ với câu giả lập. Không nhắc Mistral. Không xoá dữ liệu, model, log, artifacts. Không ghi rằng AI hay bác sĩ đã duyệt nội dung y khoa. Không fit cứng. Không clone, worktree, reset, stash, checkout.
- Không chạy các script đọc `.env`: `live_qa`, `validate_live_providers`, `check_providers`, `measure_emergency generate`.
- Không đụng app của người dùng ở cổng 10000 khi kiểm thử; dùng cổng khác và SQLite tạm.

## 10. Lời nhắc tiếp quản (dán đầu tiên ở phiên mới)

```text
Tiếp quản dự án Y-AI tại D:\NCTU\AI\medical_expert_system để viết quyển Đồ án 2.
Đọc theo thứ tự: BAN_GIAO_PHIEN_2026-12-30.md (ưu tiên hơn CLAUDE.md khi khác nhau), CLAUDE.md, PROJECT_STATUS.md.
Kiểm git status và đối chiếu với mã thật; thay đổi chưa commit phải giữ nguyên.
Phần mềm đã đóng tính năng: không thêm chức năng, chỉ sửa lỗi khi tôi báo, và sửa xong phải chạy lại đủ cổng kiểm.
Mọi con số trong quyển phải có tệp bằng chứng theo mục 4 của bản bàn giao; không viết điều chưa đạt thành đã đạt.
Trước khi viết, hỏi tôi các mục còn thiếu ở mục 7 (tên đề tài, giảng viên, thông tin sinh viên).
Quy tắc: trả lời tiếng Việt; không tự commit hay push; không mở .env; không nhắc Mistral; không xoá dữ liệu, model, log, artifacts; không ghi rằng AI hay bác sĩ đã duyệt nội dung y khoa.
Sau khi đọc xong, báo ngắn trạng thái và chờ tôi dán lời nhắc viết báo cáo.
```
