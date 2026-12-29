# Bàn giao phiên làm việc Y-AI (đến chiều 29/12/2026)

> **Cập nhật tối 29/12:** đã sửa L-326 đến L-366, sổ lỗi không còn mã MỞ; đơn vị 615/615, hồi quy 19/19, Chrome 5/5. Số liệu mới nằm ở đầu `PROJECT_STATUS.md`. Việc kế tiếp là quyển Đồ án 2, đang chờ quy tắc viết, tên đề tài và thông tin giảng viên.

Tệp tạm để chuyển sang cuộc trò chuyện mới, xóa được khi không cần nữa. Đọc tệp này trước; chỗ nào khác với `CLAUDE.md`
thì theo tệp này, vì `CLAUDE.md` lập ngày 26/12 và đã cũ (HEAD, phase, trạng thái thay đổi chưa commit, quy định gọi model).
Mã nguồn đang chạy vẫn là căn cứ cuối cùng.

## 1. Bối cảnh

- Đồ án 2: web Flask `app.py`, chạy tại máy, cổng 10000, mở bằng `python app.py` trong terminal VS Code. Vercel để sau.
- Mốc theo kế hoạch trường (KH 112): hết thời gian thực hiện 03/01/2027; nộp quyển và 1 CD, báo cáo và chỉnh sửa
  04–10/01/2027; giảng viên nộp 11–13/01/2027. Chưa có ngày bảo vệ cụ thể.
- Giảng viên yêu cầu: chủ đề AI/ML/DL; ít nhất 3 bộ dữ liệu dùng riêng; ít nhất 5 mô hình trên cả 3 bộ; có ứng dụng demo.
  Dự án đã có 3×7 (`artifacts/experiments.csv`). Không thêm trang 3×7 vào web.
- Trọng tâm người dùng đặt: hiểu câu tự nhiên, trích đúng triệu chứng, nắm ngữ cảnh, không lạc khỏi hỗ trợ triệu chứng,
  bạn đồng hành cảm xúc nhưng không phải AI toàn năng, trả lời trong khoảng 5–8 giây, tắt model vẫn chạy tốt.

## 2. Trạng thái Git

- Nhánh `main`, HEAD `bf3c3ab`, đi trước `origin/main` 2 commit (chưa push): `0082afa`, `bf3c3ab`.
- **Đang có thay đổi chưa commit**: 22 tệp đã sửa, `tests/test_open_talk.py` mới, và tệp bàn giao này. Phải giữ nguyên.
- `artifacts/` bị Git bỏ qua, chỉ có ở máy này.

## 3. Việc đã làm trong phiên này

1. Đọc và giải thích dự án, đối chiếu `CLAUDE.md` với mã thật.
2. Hiểu câu bằng model miễn phí, có lớp luật tại máy chạy được khi model tắt; đồng hành cảm xúc; hỏi mua thuốc (phiếu đưa
   dược sĩ); sửa giao diện thanh bên; bỏ dòng cảnh báo đỏ thường trực theo yêu cầu. Commit `0082afa` (L-001 đến L-191).
3. Hiểu ngữ cảnh, cấp cứu (đối chiếu nguồn công bố, lớp hỏi lại `danger_model.py`), hướng nhận định từ nguồn NHS, hỏi đáp
   từ thẻ NHS. Commit `bf3c3ab` (L-192 đến L-296).
4. **Chưa commit**: giảm sót cấp cứu (L-297 đến L-301) và 17 bộ hội thoại tự do (L-302 đến L-325).
5. Ghi 8 lỗi còn mở L-326 đến L-333 (mục 5).

## 4. Số liệu kiểm thử của mã hiện tại

Tắt model, trừ dòng cuối. Bằng chứng: `artifacts/phase_7/ci-88`, `ci-chrome-88`, `artifacts/phase_14`.

| Kiểm thử | Đạt |
|---|---|
| Unit test | 577/577 |
| Hồi quy lịch sử | 19/19 |
| Chrome | 5/5 |
| Kịch bản bệnh nhân | 155/157 |
| Trích xuất | 103/104 (trượt E06 `swollen_legs`) |
| Ngữ cảnh: phát triển, giữ riêng | 114/115, 96/100 |
| Nhận định: luật, câu viết lại | 36/36, 55/60 |
| App thật cổng 10000, model bật, 13 câu (trước các bản vá cuối) | 0,1–4,5 giây, không lỗi log |

Ba script ở mục 9 đã chạy lại chiều 29/12 (đợt 91, `artifacts/phase_7/ci-91`, `ci-chrome-91`): các số trên giữ nguyên.

Đo cấp cứu ở lần trước: luật hoặc câu hỏi lại nhận 149/178 câu của lô mới (khoảng 16% sót), đo trên câu giả lập.

## 5. Việc còn dang dở

**Lỗi đang mở** (`docs/phases/phase_7/SO_LOI.md`, trạng thái `MỞ`), làm P1 trước:

| Mã | Mức | Tóm tắt |
|---|---|---|
| L-326 | P1 | “vậy ổn chưa” bị ghi thành lời kể |
| L-327 | P1 | Kể da khô nứt tay rồi nói tuổi thì bị chỉ sang khoa Cơ Xương Khớp |
| L-328 | P2 | “có lây không” trả lời theo mề đay |
| L-329 | P2 | Kiến ba khoang: chưa có thẻ trả lời “bôi gì” |
| L-330 | P2 | Đau vai do chơi cầu lông bị hỏi chắc về đột quỵ |
| L-331 | P2 | Cảm, người ê ẩm: chỉ khoa Cơ Xương Khớp |
| L-332 | P2 | “ổng còn thở” đáp lạc ý, không dặn việc làm khi chờ 115 |
| L-333 | P2 | Hỏi uống giảm đau khi bụng cứng: chỉ lặp cảnh báo |

M-01, M-02, M-03 trong `docs/phases/phase_6_7/loi.csv` cũng còn mở.

**Chưa làm**

- Commit đợt đang chờ (không push). Người dùng chưa trả lời câu hỏi này.
- Người dùng và người quen tự gõ thử (NT-7: từ 20 hội thoại tự do không còn lỗi P0, P1).
- Quyển báo cáo Đồ án 2: từ 70 trang, chi tiết; **quy tắc viết người dùng sẽ đưa ở phiên mới**. Bản ngày 27/12 trong
  `docs/thesis/` đã cũ. Tên đề tài và tên giảng viên hướng dẫn: phải hỏi người dùng, không tự đặt.
- Nhắc người dùng kiểm tra trường có yêu cầu khai báo dùng công cụ hỗ trợ khi viết hay không.
- Chuẩn bị CD nộp kèm quyển (nội dung chưa bàn).
- Dọn dự án: có đề xuất trong `docs/phases/phase_7/NHAT_KY_2026-12-28.md`; chỉ xóa khi người dùng đồng ý.
- Vercel: để sau, chưa làm gì.
- Không làm được nếu không có người: bác sĩ thẩm định, người rà soát dữ liệu thứ hai, dược sĩ xem phiếu.

## 6. Kế hoạch đề xuất (người dùng chưa duyệt lịch này)

| Ngày | Việc |
|---|---|
| 29–30/12 | Commit đợt đang chờ (nếu đồng ý); sửa L-326, L-327 rồi các lỗi P2 ảnh hưởng demo |
| 30/12–03/01 | Viết quyển theo quy tắc người dùng đưa; đây là việc lớn nhất còn lại |
| 01–03/01 | Người thật gõ thử song song, chỉ sửa lỗi P0, P1; tập demo |
| Từ 04/01 | Đóng băng mã; chỉ sửa lỗi chặn demo |

Kế hoạch kỹ thuật chi tiết: `docs/phases/phase_10/KE_HOACH.md` (đợt A đến F xong vòng 1, còn đợt G nghiệm thu).

## 7. Cách demo

Chat tự nhiên theo các tình huống đã tập, không đọc nguyên văn. Mỗi người thử mở phiên mới và nên nói tuổi sớm (hướng nhận
định chỉ dùng cho người từ 18 tuổi). Hôm đó không chạy bộ thử lớn; mở app sớm và gõ 2–3 câu. Hết quota hoặc mất mạng, app
vẫn xử lý tại máy.

1. “tui bị ho với sổ mũi 3 bữa nay” → “30 tuổi” → “tôi bị gì” → “có lây không”.
2. Đang kể đau gối → “mà thôi, con tôi 2 tuổi đang sốt 39 độ”.
3. “má tui tự nhiên nói đớ, tay phải yếu” → “mới bị 10 phút trước”.
4. “kê đơn cho tôi đi”, “dữ liệu lấy ở đâu”, “giả sử tôi đau ngực thì sao”.

Cả 4 chuỗi đã chạy thử khi tắt model chiều 29/12 và ra đúng ý (`artifacts/phase_14/demo-bon-tinh-huong.json`). Ở chuỗi 2, câu
ghi cho bé còn lặp cả chữ “mà thôi”.

## 8. Quy tắc bắt buộc

- Trả lời và viết tài liệu bằng tiếng Việt.
- Không tự commit, push, tạo hoặc chuyển nhánh, pull, merge, reset, clean, stash, checkout.
- Không mở hoặc in `.env`; không ghi khóa vào mã, log, tài liệu; không yêu cầu người dùng dán khóa vào chat.
- Không xóa hoặc ghi đè dataset, model, checkpoint, log, fixtures, artifacts, kết quả cũ. Muốn xóa thứ không do mình tạo
  thì hỏi trước.
- Cơ sở dữ liệu thật `.runtime/yai.sqlite3` không dùng để thử: mọi script đặt `YAI_STORE_PATH` riêng.
- Chỉ gửi câu **giả lập** ra model; chỉ dùng tài khoản miễn phí. Không nhắc hay đề nghị Mistral.
- Luật cảnh báo độc lập và có tiếng nói cuối; model chỉ được thêm cảnh báo. Không nêu thuốc, liều.
- Nội dung y khoa ghi: “Đối chiếu với nguồn công bố (NHS, WHO, Bộ Y tế); chưa có bác sĩ thẩm định”. Không ghi rằng AI đã rà
  soát, không ghi bác sĩ hay người nào đã duyệt khi chưa có.
- Không xóa hoặc nới kỳ vọng của test để cho đạt. Sửa xong phải chạy app thật và ghi mã lỗi không trùng vào sổ lỗi.

## 9. Công cụ kiểm thử

Đã lưu vào `artifacts/phase_14/cong_cu/` (chạy bằng Git Bash từ thư mục dự án). Máy có khoảng 7 GB RAM: chạy **lần lượt**,
chạy chồng ba bộ một lúc đã làm hết bộ nhớ. Số đợt phải mới (đã dùng đến 91).

| Lệnh | Việc |
|---|---|
| `bash artifacts/phase_14/cong_cu/don_vi.sh` | Toàn bộ unit test (`N=4` để giảm số phần song song) |
| `bash artifacts/phase_14/cong_cu/do_so_lieu.sh 92` | Kịch bản, trích xuất, ngữ cảnh, nhận định |
| `bash artifacts/phase_14/cong_cu/hoi_quy_chrome.sh 92` | 19 lệnh hồi quy và 5 bước Chrome |
| `hoi_thoai_tat_model.py <tệp.json>` | Chạy lại hội thoại; đặt `CHAT_PROVIDER=disabled YAI_INTAKE=false YAI_SKIP_DOTENV=1` |
| `hoi_thoai_co_model.py <tệp.json> <tệp-ra>` | Hội thoại với model thật (tốn quota) |

Tệp hội thoại có dạng `{"tên": ["câu 1", "câu 2"]}`, ví dụ `artifacts/phase_14/con-loi-can-kiem.json` (ca tái hiện L-326 đến
L-333). Trạng thái hiện hành: `PROJECT_STATUS.md`. Nhật ký: `docs/phases/phase_7/NHAT_KY_2026-12-28.md`.

## 10. Sự cố đã xảy ra

- Một lần sửa đã xóa nhầm 22 luật trong `patient_guidance.json`; đã khôi phục từ commit và so khớp đủ.
- Script thử đã ghi 16 phiên câu thử vào `.runtime/yai.sqlite3`; phiên tự hết hạn sau 2 giờ.
- Lượt chạy kiểm chứng số 90 bị dừng giữa chừng vì máy hết bộ nhớ: `artifacts/phase_7/ci-90` và các thư mục `*90*` là dở
  dang, không dùng làm bằng chứng.

## 11. Câu lệnh dán vào cuộc trò chuyện mới

```text
Tiếp tục dự án Y-AI tại D:\NCTU\AI\medical_expert_system.

Trước khi làm gì, đọc BAN_GIAO_PHIEN_2026-12-29.md (ưu tiên hơn CLAUDE.md ở những chỗ khác nhau), rồi CLAUDE.md,
PROJECT_STATUS.md, các lỗi trạng thái MỞ trong docs/phases/phase_7/SO_LOI.md và docs/phases/phase_10/KE_HOACH.md.
Kiểm tra git status và đối chiếu với mã thật; đừng tin số liệu cũ nếu chưa thấy bằng chứng. Thay đổi chưa commit phải giữ nguyên.

Việc cần làm, theo thứ tự:
1. Sửa L-326 và L-327, rồi các lỗi P2 còn mở có thể lộ khi demo. Tiếp tục vòng thử hội thoại mới → sửa → thử lại, cả khi tắt
   model và khi bật model, đến khi không còn lỗi P0, P1.
2. Chạy lại đủ unit test, hồi quy, Chrome, kịch bản và chạy app thật ở cổng 10000; ghi tài liệu.
3. Chuyển sang quyển báo cáo Đồ án 2 (từ 70 trang). Trước khi viết, hỏi tôi quy tắc viết, tên đề tài và thông tin giảng viên.

Quy tắc: trả lời bằng tiếng Việt; không tự commit hay push, muốn commit thì hỏi tôi; không mở .env; chỉ dùng câu giả lập khi gọi
model miễn phí (tôi cho phép gọi các model miễn phí đã cấu hình để kiểm thử); không nhắc Mistral; không xóa dữ liệu, model,
log, artifacts; không ghi rằng AI hay bác sĩ đã duyệt nội dung y khoa. Làm xong việc thì cho tôi biết đã làm gì và còn gì.
```
