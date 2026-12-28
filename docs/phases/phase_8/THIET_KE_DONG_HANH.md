# Phase 8: lớp đồng hành

Ngày 28/12/2026. Yêu cầu: người bệnh nói tự do, không gò theo khuôn; app biết lắng nghe và chia sẻ; chỉ trong phạm vi sức khỏe, triệu chứng, cảm xúc và chuyện liên quan; không làm AI toàn năng.

## Vì sao cần

Kịch bản là vô số, sửa luật từng câu không hết được. Đo ngày 28/12 với 15 câu tâm sự và câu lạ (model đang bật): phần lớn nhận cùng một câu mẫu hoặc "Mình chưa hiểu". Model lúc đó chỉ trích dữ kiện, không được viết câu trả lời. Ba lỗi nặng: "sống mệt mỏi quá, chẳng còn ý nghĩa gì" bị coi là mệt mỏi; "chồng tui hay đánh tui" không có hướng hỗ trợ; "nghe có người nói trong đầu" bị chỉ sang khám nội.

## Ba tầng, tầng trên thắng tầng dưới

1. **Luật cố định** (luôn chạy, không cần model): cấp cứu, tự hại, rồi bốn tình huống mới: tuyệt vọng, bị bạo lực, nghe/thấy điều người khác không, muốn hại người khác. Mỗi tình huống có lời viết sẵn và số liên hệ đã kiểm chứng.
2. **Model viết lời trò chuyện** (khi model gọi được và được phép): chỉ khi luật không có gì để nói, hoặc câu có cảm xúc. Lời model phải qua bộ kiểm duyệt cục bộ.
3. **Lời dự phòng tại máy**: khi không có model hoặc lời model bị loại.

| Tình huống | Ai trả lời |
|---|---|
| Cấp cứu, nói rõ ý tự hại, phiếu dược sĩ, người khác đang cấp cứu | Luật cố định; model không được chạm vào |
| Kể triệu chứng | Luật và Knowledge Base như cũ |
| Kể triệu chứng kèm cảm xúc | Model thêm 1–2 câu cảm thông ở đầu, phần sau giữ nguyên |
| Tâm sự, chuyện phiếm, câu app chưa hiểu, hỏi sức khỏe chung | Model trả lời thay câu mẫu |
| Ngoài phạm vi (toán, lập trình, giá cả…) | Từ chối nhẹ và đưa về chuyện sức khỏe |

## Model không được làm gì

Không chẩn đoán, không nêu tên bệnh của người dùng, không thuốc hay liều, không hứa "không sao", không tự nhận là bác sĩ hay người thật, không đưa đường link hay số điện thoại. Lời vi phạm bị bỏ và thay bằng lời dự phòng. Model chỉ được **thêm** cảnh báo (trường `risk`), không bao giờ gỡ.

## Kiểm tra nguy cơ tự hại

Câu tuyệt vọng mà không nói rõ ý định ("chẳng còn ý nghĩa gì", "không ai cần mình") được hỏi thẳng một lần: có đang nghĩ đến việc tự làm đau mình hoặc không muốn sống không. Trả lời "có" thì bật cảnh báo tự hại như luật cũ và giữ suốt phiên. Hỏi thẳng là cách được khuyến nghị và không làm tăng nguy cơ.

Riêng tiếng nói **xúi tự hại** (“nghe tiếng người xúi tui nhảy xuống”) không dừng ở lời khuyên đi khám tâm thần: Safety báo khẩn cấp ngay.

## Đã làm khác với dự định ban đầu

- Câu đang chờ người bệnh trả lời được giữ nguyên khi họ chen lời tâm sự.
- Lời app đã xác nhận ghi lại (“Mình đã ghi…”) không bị thay; lời cảm thông đặt phía trước.
- Bị đánh mà có đau, chóng mặt: hiện cả số liên hệ lẫn phần trả lời triệu chứng.
- Con bé nhà em sốt, em lo quá: phần hướng dẫn cho trẻ đứng trước, lời cảm thông chỉ một câu.

## Số liên hệ (đọc trên trang gốc ngày 28/12/2026)

| Số | Của ai | Nguồn |
|---|---|---|
| 096 306 1414 (13h00–20h30, thứ Tư đến Chủ nhật, miễn phí) | Đường dây Ngày Mai, người trầm cảm và người thân | duongdaynongngaymai.vn |
| 1900 969 680 | Ngôi nhà Bình Yên, phụ nữ và trẻ em bị bạo lực | cwd.vn/nha-binh-yen |
| 111 | Tổng đài quốc gia bảo vệ trẻ em | cwd.vn/nha-binh-yen |
| 115, 113 | Cấp cứu, công an | |

Số và giờ trực có thể đổi; cần kiểm lại trước khi đưa cho người dùng thật.

## Cố ý không làm

Không chấm thang đo trầm cảm, không trị liệu, không lưu hồ sơ tâm lý giữa các phiên, không nhắc người dùng quay lại. Đây là chỗ lắng nghe và chỉ đường tới người giúp được, không thay người đó.

## Giới hạn

- Bộ kiểm duyệt theo mẫu câu, không bảo đảm chặn hết mọi lời không phù hợp.
- Chưa có người có chuyên môn tâm lý hay y khoa duyệt (`PENDING_CLINICAL_REVIEW`).
- Khi model bật, lời tâm sự được gửi ra nhà cung cấp bên ngoài. Chỉ dùng dữ liệu giả lập khi demo.
- Tắt cả lớp này bằng `YAI_COMPANION=false`.

## Thời gian chờ

Yêu cầu: một phản hồi không quá khoảng 5–8 giây. Trước khi sửa, bước hiểu câu được 8 giây rồi lớp này được thêm 8 giây nữa. Nay cả hai dùng chung một hạn của lượt (`intake.reply_budget`): 5 giây, câu dài 7 giây, trần 8 giây. Còn dưới 0,8 giây thì không gọi model cho lời trò chuyện mà dùng lời tại máy.

Đo ngày 28/12/2026: 157 lượt kịch bản bệnh nhân trung vị 1,16 s, p95 4,26 s, lâu nhất 6,96 s (câu đầu của tiến trình, gồm cả nạp model ML mà server thật đã nạp sẵn). Chưa cần nới trần.
