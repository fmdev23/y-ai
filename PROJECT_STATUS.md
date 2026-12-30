# Trạng thái dự án Y-AI (tệp trạng thái hiện hành)

Cập nhật: 30/12/2026. Workspace `D:\NCTU\AI\medical_expert_system`, nhánh `main`, HEAD `8135504` (chưa push).
**Đợt rà toàn bộ 30/12 (commit `2ba4b59`, đã push, mới nhất):** phần mềm đóng tính năng, chuyển sang viết quyển (đọc `BAN_GIAO_PHIEN_2026-12-30.md`); sửa L-509 đến L-537; unit 743/743; hồi quy và Chrome đợt 120; lô 5 tắt model luật 73/178, luật hoặc hỏi lại 137/178 (149/178 ngày 29/12 không còn đúng). Chi tiết ở `NHAT_KY_2026-12-28.md`, đợt 26.
**Đợt hiểu cả cuộc hội thoại 30/12 (chưa commit):** thêm `dialogue.py` (model đọc câu cùng hồ sơ và câu vừa hỏi, mã kiểm lại rồi mới ghi); sửa L-479 đến L-508; unit 714/714. Bộ câu mới `hoi_thoai_4` lần đầu 23/25 (bộ chấm dễ dãi). Còn phụ thuộc model miễn phí hay hết lượt. Chi tiết ở `NHAT_KY_2026-12-28.md` mục Đợt 25.

**Đợt đo câu chưa từng thấy 30/12 (chưa commit):** sửa L-463 đến L-477 bằng quy tắc chung và hai bộ phân loại học từ dữ liệu. Năm bộ câu mới, chạy lần đầu: tắt model đạt 59–79%, bật model đạt 76–81% số lượt. Đơn vị 694/694; kịch bản tắt model 155/157; trích xuất 103/104; ngữ cảnh 114/115 và 96/100; nhận định 36/36 và 55/60; hồi quy và Chrome ở `artifacts/phase_17/hoi-quy-112.txt`. Còn mở: L-462, L-478. Chi tiết ở `NHAT_KY_2026-12-28.md`, đợt 24.

**Đợt rà mở rộng 30/12 (đã commit `8135504`, kiểm tra đợt 109):** sửa L-426 đến L-461 (chi tiết ở `SO_LOI.md`): trả lời câu hỏi thêm được ghi đúng ô (`followup.py`), chuyện trẻ và người thân không lẫn sang người kể, model chỉ được ghi triệu chứng khi câu có từ liên quan. Đơn vị 679/679; kịch bản tắt model 155/157; trích xuất 103/104; ngữ cảnh 114/115 và 96/100; nhận định 36/36 và 55/60; hồi quy và Chrome đạt hết; rà 396 hội thoại còn 1 cờ (cờ nhầm); ma trận 480 cặp còn 10 cặp (3 câu chép lại lời, 7 câu nói tiếp không ăn nhập với chuyện buồn). Bật model: chạy 20 kịch bản mới, rồi chạy lại phần lỗi. Còn mở: L-462 (model xếp té xe là cấp cứu). Câu thử do người viết mã đặt, không phải số đo trên người dùng thật.

**Đợt hỏi tiếp, bịt chỗ sót cấp cứu và giao diện mới 29/12 (chưa commit):** sửa L-367 đến L-425 (chi tiết ở `SO_LOI.md`); nặng nhất là sót cảnh báo khi đau giữa ngực kèm vã mồ hôi, ăn nấm hái rồi ói, trẻ giật và trợn mắt, hết sốt rồi đau bụng dữ. Giao diện web được làm lại (màn mở đầu, màn chào, sổ ghi, ô cấp cứu tô đỏ, bố cục cho điện thoại, máy tính bảng, máy bàn). Đơn vị 649/649; hồi quy 19/19; Chrome 5/5; kịch bản tắt model 155/157; trích xuất tắt model 103/104; ngữ cảnh tắt model 114/115 và 96/100, bật model 113/115 và 99/100 (đo trước các luật an toàn cuối đợt); nhận định 36/36 và 55/60. Bằng chứng: `artifacts/phase_15/` (đợt 104, 105).
**Đợt thử trước demo 29/12 (chưa commit):** sửa L-326 đến L-366 (L-345 không dùng), trong đó cảnh báo sót khi phản ứng thuốc gây khó thở, khi nói muốn chết, khi người già lú lẫn, và thiếu sơ cứu cho bỏng, chó cắn, say nắng. Không còn lỗi trạng thái MỞ trong sổ lỗi; còn M-01 (P2), M-02, M-03 (P3) ở `docs/phases/phase_6_7/loi.csv`. Đơn vị 615/615; kịch bản tắt model 155/157; hồi quy 19/19; Chrome 5/5; trích xuất 103/104; ngữ cảnh 114/115 và 96/100; nhận định 36/36 và 55/60; app thật chạy cổng 10000, bốn chuỗi demo đúng khi bật model. Bằng chứng: `artifacts/phase_14/` (đợt chạy 93; unit test chạy lại đợt 94 sau L-366: 615/615).

**Đợt nói chuyện tự do 29/12 (chưa commit):** 17 bộ hội thoại mới, sửa L-302 đến L-325; đơn vị 577/577; hồi quy 19/19; Chrome 5/5; kịch bản tắt model 155/157; trích xuất 103/104; ngữ cảnh 114/115 và 96/100; nhận định 36/36 và 55/60.

**Đợt giảm sót cấp cứu 29/12 (chưa commit):** sửa L-297 đến L-301; nặng nhất là cảnh báo cấp cứu của model bị app xóa khi model cũng trích được triệu chứng. Đơn vị 537/537; lô 5 mới (tắt model) luật hoặc câu hỏi lại 149/178.

**Đợt mở rộng nhận định 29/12 (commit `bf3c3ab`):** thêm 15 luật hướng nhận định có nguồn NHS (sốt xuất huyết, xoang, tai, đường huyết, sỏi thận, mắt, chóng mặt, thiếu máu, lo âu, táo bón, mất mùi vị); sửa L-289 đến L-296; khi đang sốt, phiếu dược sĩ và câu hỏi dùng thuốc kháng viêm đều kèm cảnh báo.

**Đợt hiểu ngữ cảnh 29/12 (chưa commit):** kế hoạch nghiệm thu ở `docs/phases/phase_10/KE_HOACH.md`; sửa L-276 đến L-288 (bệnh của người khác bị ghi cho người nói, trẻ nguy kịch không được cảnh báo); thêm `danger_model.py` hỏi lại khi luật không nhận ra cấp cứu.

**Đợt model miễn phí và hỏi đáp 29/12 (chưa commit):** sửa L-265 đến L-275 (câu hỏi bị ghi thành triệu chứng, “có dấu hiệu” bị ghi đau cổ, model gán mã gần giống); tiết kiệm lượt gọi; thêm hỏi đáp từ 18 thẻ NHS (`answers.py`, chưa có bác sĩ thẩm định); thêm bộ đo đọc hiểu ngữ cảnh có phần giữ riêng.

**Đợt trích xuất 28–29/12 (chưa commit):** sửa L-251 đến L-264 (nặng nhất: câu phủ định bị ghi thành "có"); thêm bộ đo trích xuất 50 ca (`scripts/measure_extraction.py`).

**Đợt rà nhiều tình huống 28/12 (chưa commit):** sửa L-233 đến L-250, trong đó một lỗi P0 (đau đầu dữ dội nhất không được cảnh báo); NVIDIA đã cắm và dùng được, Mistral chờ tài khoản chọn gói.

**Đợt khuya 28/12 (chưa commit):** sửa L-219 đến L-231 theo hội thoại người dùng tự thử: model đọc câu theo hồ sơ đang mở, dấu hiệu nặng được tính theo từng vế, gọn phiếu dược sĩ và thanh bên trái; thêm chỗ cắm khóa Mistral, NVIDIA (chưa gọi thử).

**Đợt tối 28/12 (sau commit `0082afa`, chưa commit):** đối chiếu 54 tình huống cấp cứu theo nguồn công bố (chưa có bác sĩ thẩm định, `docs/phases/phase_9/BIEN_BAN_RA_SOAT.md`); model được thêm cảnh báo; trang chat nhắc gọi 115 thường trực (đã bỏ ở đợt khuya theo yêu cầu người dùng); sửa L-192 đến L-218. Trọng tâm tiếp theo: để model đọc hiểu và trích triệu chứng từ câu nói tự do, luật tại máy làm lưới an toàn. Chỉ dùng luật thì nhận ra 56% câu cấp cứu mới. Web Flask hiện có là ứng dụng demo; minh chứng 3×7 đưa vào quyển báo cáo sau khi dự án xong.

**Đợt rà toàn bộ dự án (28/12):** sửa thêm L-176 đến L-191, trong đó 4 lỗi cảnh báo mức P0. Đề xuất giai đoạn tiếp theo: `docs/phases/phase_9/DE_XUAT_GIAI_DOAN_TIEP.md`. Quyển báo cáo tạm gác.

**Mốc 28/12: phần mềm vào giai đoạn đóng.** Chiều 28/12 thêm phiếu đưa dược sĩ và chạy thử trực tiếp, lộ thêm L-095 đến L-146 (đã sửa). Quyển viết ở phiên mới. Thao tác đã làm và đề xuất dọn dẹp: `docs/phases/phase_7/NHAT_KY_2026-12-28.md`.

Phần đến đợt rà toàn bộ đã commit (`0082afa`), chưa push. Lịch sử các phase nằm ở `docs/phases/`; tệp này thay cho các checkpoint cũ khi cần biết "hiện giờ ra sao".

Ghi chú: `origin` đang trỏ tới `fmdev23/Medical_ExpertSystem`, còn `CLAUDE.md` ghi `fmdev23/y-ai` (chưa rõ bên nào đúng).

## Đã xong

- Sửa lỗi 6.6/6.7 (xem `docs/phases/phase_6_6`, `phase_6_7`).
- Trả lời được khi không có model: `local_nlu.py` (bộ phận × cảm giác, viết tắt, không dấu, phủ định, người thân) và `knowledge_base/complaint_guide.json` (khoa nên khám, lúc đi sớm, lúc gọi 115). Không còn câu "đang bận". Tắt bằng `YAI_LOCAL_NLU=false`.
- Thêm luật cảnh báo cho các tình huống cấp cứu nói bằng lời thường (rắn cắn, bỏng rộng, điện giật, va đầu, chảy máu không cầm, thai phụ, sưng môi khó thở…), so khớp có dấu để tránh báo nhầm.
- Sổ lỗi đánh mã: `docs/phases/phase_7/SO_LOI.md` (L-001 đến L-146, không có L-134), gồm cả giới hạn đã biết.
- `intake.py`: model đọc hiểu câu, kết quả chỉ được nhận khi trích đúng lời người dùng. Luật cảnh báo chạy độc lập với model.
- Chuỗi dự phòng: Gemini (`GEMINI_MODEL` → `gemini-3.1-flash-lite` → `gemini-3.5-flash-lite`) → Groq (`gpt-oss-20b` → `gpt-oss-120b` → `qwen3.8-27b`) → TokenRouter → OpenRouter. TokenRouter và OpenRouter chỉ gọi model miễn phí. Đổi thứ tự bằng `YAI_INTAKE_ORDER`. Kiểm tra: `python -B -m scripts.check_providers`; so model: `python -B -m scripts.benchmark_intake`.
- Hạn mức đã gặp: Groq 100 lượt/ngày cho mỗi model; OpenRouter `glm-5.3:free` lần nào gọi cũng 429; TokenRouter `deepseek-v4.1-flash-1214-free` hay 429; Gemini thỉnh thoảng 429/503/timeout.
- Dữ liệu: câu người dùng đi tới Google trước. Gói miễn phí được dùng nội dung để cải thiện sản phẩm; TokenRouter không nêu chính sách. Chỉ dùng dữ liệu giả lập.
- Cảnh báo mới: uống cả vỉ/lọ thuốc, quá liều; muốn ngủ mãi không thức.
- Kể về trẻ sốt hoặc người thân: có lời khuyên đi khám (nguồn NHS).
- Cảnh báo thêm (28/12): tê/yếu nửa người, nói không rõ; ói/hộc ra máu.
- Cảnh báo thêm (đợt cuối 28/12, L-071 đến L-092): côn trùng đốt kèm khó thở, ngộ độc, đứt lìa/vật đâm, té cao/tai nạn, hóa chất vào mắt, vỡ ối, thai không máy, đuối nước, tụt đường huyết, huyết áp rất cao, sốt kèm lơ mơ, sốt ở trẻ nhỏ, nuốt dị vật, say nắng, liệt, môi tím. "Đau muốn chết" không còn bị hiểu là muốn tự hại.
- Hiểu thêm: "X thì không", "nhức cái lưng", tuổi viết bằng chữ, "tối qua lại nữa", lời đoán nguyên nhân; tóm tắt trong chat gồm cả khó chịu ngoài danh mục và bệnh nền.
- Trả lời được: câu hỏi liều thuốc (không chỉ định liều), bệnh nền, tuổi nói cụt, câu hỏi kiến thức không bị ghi thành triệu chứng.

- **Phiếu đưa dược sĩ** (`pharmacy.py`, nút "Đi mua thuốc", `GET /api/pharmacy`): chép lại lời người bệnh thành đoạn đọc cho dược sĩ, hỏi gộp phần còn thiếu, không chọn thuốc; có nhánh cấp cứu, tự hại, mua hộ người nhà, trễ kinh.
- Cảnh báo thêm (chiều 28/12): nhiều cách nói muốn tự tử, "tím môi", sưng môi/lưỡi kèm khó nuốt hoặc dị ứng, sốt kèm chảy máu nướu/mũi (WHO).

- **Lớp đồng hành** (`companion.py`, thiết kế `docs/phases/phase_8/THIET_KE_DONG_HANH.md`, đợt tối 28/12): lắng nghe khi người bệnh tâm sự hoặc nói ngoài khuôn; lời cố định kèm số hỗ trợ cho tuyệt vọng, bạo lực, nghe/thấy điều lạ, muốn hại người khác; hỏi thẳng về tự hại; cảnh báo tự dùng thuốc phá thai. Model chỉ viết lời trò chuyện và bị kiểm duyệt tại máy. Sổ lỗi thêm L-147 đến L-175. Tắt bằng `YAI_COMPANION=false`.
- **Giới hạn thời gian chờ** (L-172): mọi lần gọi model của một lượt dùng chung 5 giây (câu dài 7 giây, trần 8 giây, chỉnh bằng `YAI_REPLY_SECONDS`); model đầu im lặng quá 2 giây thì gọi thêm model kế; hết giờ thì trả lời tại máy.

## Chờ thẩm định chuyên môn (PENDING_CLINICAL_REVIEW)

- Toàn bộ lời của lớp đồng hành, câu hỏi nguy cơ tự hại, cảnh báo phá thai và tiếng nói xúi tự hại: chưa có người có chuyên môn tâm lý hay y khoa duyệt.
- Số hỗ trợ (Ngày Mai 096 306 1414, Ngôi nhà Bình Yên 1900 969 680, 111) đọc trên trang gốc ngày 28/12/2026, cần kiểm lại trước khi đưa cho người dùng thật.

Toàn bộ quy tắc cảnh báo, lời khuyên mới ở trên và `complaint_guide.json` được đối chiếu với nguồn công bố (NHS, WHO, Bộ Y tế); chưa có người có chuyên môn y khoa duyệt.

## Kết quả kiểm thử (29/12/2026)

Mới nhất (đợt 105): xem đoạn đầu tệp. Các dòng dưới là những đợt trước.

Sau đợt thử trước demo (mới nhất): đơn vị 615/615; kịch bản tắt model 155/157; hồi quy 19/19; Chrome 5/5; trích xuất tắt model 103/104; ngữ cảnh 114/115 và 96/100; nhận định 36/36 và 55/60. Đọc hiểu khi bật model và đo cấp cứu lô 5 chưa đo lại ở đợt này.

Trước đó trong ngày:

Đơn vị 577/577; kịch bản tắt model 155/157; hồi quy 19/19; Chrome 5/5; trích xuất tắt model 103/104; đọc hiểu trên bộ giữ riêng (NVIDIA, đo trước đợt này) 52/56; ngữ cảnh nhiều lượt giữ riêng 96/100; cấp cứu lô 5 mới nhận hoặc hỏi lại 149/178 (chỉ luật 70/178), bật model 154/178; đo trên câu giả lập.

## Kết quả kiểm thử (28/12/2026)

| Kiểm thử | Kết quả | Bằng chứng trong `artifacts` |
|---|---|---|
| unittest (không đặt biến nào) | 454/454 PASS; không kết nối ra ngoài, database thật không đổi | chạy lại bằng lệnh bên dưới |
| 19 lệnh hồi quy trong CI | PASS | `phase_7/ci-64` |
| 5 bước Chrome trong CI | PASS | `phase_7/ci-chrome-64` |
| Chrome thật + khởi động lại server (model thật) | 0 lỗi console; 10 lượt, lâu nhất 4,0 giây | `phase_8/chrome-03` |
| 5 bộ kịch bản, 157 lượt, model thật | 157/157; trung vị 1,16 s, p95 4,26 s, lâu nhất 6,96 s | `phase_8/model-03*` |
| 5 bộ kịch bản, 157 lượt, **tắt mọi model** | 155/157 | `phase_8/off-08*` |

Sau đợt rà toàn bộ, 5 bộ kịch bản **chưa chạy lại với model thật**; chỉ thử nhanh 6 câu giả lập.

Số đo model thật lấy trước lần chỉnh cuối (model chậm bị xếp cuối thay vì cho nghỉ); lần chỉnh này chỉ đổi thứ tự gọi model. Hạn mức miễn phí của Groq, TokenRouter, OpenRouter đã cạn trong ngày test, nên lượt Chrome cuối chỉ còn Gemini trả lời.

2 lượt trượt khi tắt model: "đi cầu hoài" (app chủ động hỏi phân có lỏng không) và "đầu ong ong" (ghi đúng lời kể, không đổi thành "đau đầu"). Kết quả model thật đổi theo model trả lời, lần chạy khác có thể lệch 1–2 lượt.

Cả năm bộ kịch bản do AI soạn và đã dùng để sửa lỗi, nên chỉ là bộ hồi quy, không phải số đo trên người dùng thật.

## Còn lại

- Câu nói mới vẫn có thể bị hiểu sai; không có cách chứng minh "hết lỗi". Mỗi lô câu mới trong phiên này đều lộ thêm lỗi trước khi sửa.
- Giới hạn đã biết: xem cuối `docs/phases/phase_7/SO_LOI.md`.
- Model dự phòng yếu hơn model chính; TokenRouter và OpenRouter miễn phí hay hết lượt.
- Không tăng ma trận 3×7: ba bộ dữ liệu không có lời kể tiếng Việt và các model chỉ dùng cho nghiên cứu, thêm model không làm chat hiểu người bệnh tốt hơn.
- Chưa đối chiếu bệnh cho trẻ và người thân; chỉ có lời khuyên đi khám.
- M-01 (nhiều người thân), M-02, M-03 trong `docs/phases/phase_6_7/loi.csv` vẫn mở.
- Người rà soát thứ hai, người duyệt y khoa, tên đề tài: chưa có.
- Phiếu dược sĩ chưa được dược sĩ duyệt và chưa thử tại nhà thuốc thật.
- Quyển báo cáo Đồ án 2: bản ngày 27/12 trong `docs/thesis/` đã cũ, cần viết lại phần cài đặt và kết quả. Nên từ 70 trang; quy tắc viết đưa ở phiên mới. Nộp 04–10/01/2027.

## Lệnh

```powershell
.\.venv\Scripts\python.exe app.py
```

```powershell
$env:CHAT_PROVIDER="disabled"; $env:ALLOW_CLOUD_CHAT="false"; $env:YAI_INTAKE="false"; $env:YAI_STORE_PATH="$env:TEMP\yai-test.sqlite3"; .\.venv\Scripts\python.exe -B -m unittest
```

```powershell
.\.venv\Scripts\python.exe -B -m scripts.run_intake_scenarios artifacts\phase_7\<thư-mục-mới> --file tests\scenarios\intake_patients.json
```

(Chạy kịch bản cần `.env` bật `CHAT_PROVIDER=semantic`, `ALLOW_CLOUD_CHAT=true`, `YAI_INTAKE=true`, và không đặt các biến `$env` ở lệnh kiểm thử phía trên trong cùng cửa sổ.)
