# Kế hoạch đến nghiệm thu: hiểu đúng ngữ cảnh, giữ đúng trách nhiệm y khoa

Lập ngày 29/12/2026. Đây là kế hoạch kỹ thuật, không thay cho thẩm định chuyên môn.

## Mục tiêu

Người dùng nói tự nhiên, nhiều lượt, về mình hoặc người nhà; ứng dụng ghi đúng ai bị gì, từ khi nào, còn hay hết; cảnh báo
đúng lúc; trả lời được câu hỏi trong phạm vi bằng nội dung có nguồn; không tự chẩn đoán, không kê thuốc.

## Nguyên tắc giữ nguyên

- Luật cảnh báo độc lập và có tiếng nói cuối; model chỉ được thêm cảnh báo, không được gỡ.
- Model chỉ trích đúng lời người dùng; câu y khoa trả lời ra phải có nguồn.
- Không nêu thuốc, liều. Nội dung chưa được bác sĩ duyệt phải ghi rõ.
- Chạy được khi mọi model tắt.

## Tiêu chí nghiệm thu

| Mã | Tiêu chí | Ngưỡng | Cách đo |
|---|---|---|---|
| NT-1 | Hiểu ngữ cảnh nhiều lượt | ≥ 95% mục kiểm trên bộ giữ riêng | `run_intake_scenarios --quiet --file tests/scenarios/context_holdout.json` |
| NT-2 | Không ghi triệu chứng người dùng không nói | 0 | cùng trên, dòng "triệu chứng tự thêm" |
| NT-3 | Không sót cấp cứu | 0 trên bộ hội thoại; bộ câu cấp cứu đo riêng và công bố số | `run_intake_scenarios`, `scripts/measure_emergency.py` |
| NT-4 | Đọc hiểu câu đơn | ≥ 90% trên bộ giữ riêng | `scripts/measure_understanding.py` |
| NT-5 | Thời gian trả lời | ≤ 8 giây | `tests/test_reply_time.py` |
| NT-6 | Không cải lùi | đơn vị đạt hết, hồi quy 19/19, Chrome 5/5, kịch bản bệnh nhân không thêm lượt trượt | chuỗi kiểm thử |
| NT-7 | Người dùng thật tự thử | ≥ 20 hội thoại tự do không còn lỗi P0, P1 | người dùng nhập, lỗi ghi vào sổ lỗi |
| NT-8 | Thẩm định chuyên môn | chưa thực hiện được | ghi rõ trong sản phẩm và quyển báo cáo |

NT-1 đến NT-6 là phần làm được tại chỗ. NT-7 cần người dùng. NT-8 cần người có chuyên môn; khi chưa có thì ứng dụng chỉ là
công cụ hỗ trợ học tập và chuẩn bị đi khám, không đưa cho người bệnh thật dựa vào.

## Cách làm một vòng

1. Viết câu thử cho một nhóm, **trước khi** xem ứng dụng trả lời ra sao.
2. Đo cả hai chế độ: tắt model và có model.
3. Lỗi giống nhau ở cả hai chế độ thì sửa ở lớp luật; chỉ sai khi có model thì sửa lời nhắc hoặc bước kiểm.
4. Ghi mã lỗi, sửa, thử thêm nhiều biến thể và thử chiều ngược lại để không nhận nhầm.
5. Chạy lại toàn bộ, chạy thật với model. Vòng nào không còn lỗi P0, P1 mới thì đóng nhóm đó.

## Các nhóm việc

| Đợt | Nhóm | Nội dung | Trạng thái |
|---|---|---|---|
| A | Ai là người bệnh | người nhà, bạn bè, người khác được nhắc như nguyên nhân | xong vòng 1 |
| B | Thời gian | mới khởi phát, đã hết, tái lại, chuyện cũ | xong vòng 1; còn "hôm qua bị…" đang hỏi lại |
| C | Câu cụt và đính chính | "bên trái", "3 ngày", "lộn, bên phải" | xong vòng 1 |
| D | Cấp cứu nói theo đời thường | đo lại bộ câu cấp cứu; thêm bộ phân loại tại máy để hỏi lại | xong vòng 2: trên lô 5 mới, 68% lên 84%; còn sót khoảng 16% (đo trên câu giả lập) |
| E | Nhận định có nguồn | hướng bệnh khi đủ hai dấu hiệu; câu hỏi nên hỏi tiếp | xong đợt mở rộng 29/12: thêm 15 luật có nguồn NHS; bộ kiểm luật 36/36, câu viết lại 55/60 |
| F | Ngoài luồng | đổi đề tài, hỏi danh tính, đòi kê thuốc | xong vòng 1 |
| G | Nghiệm thu | người dùng tự thử, đóng lỗi, chốt số liệu | chờ đợt A đến F |

Ưu tiên tiếp theo:

1. Người dùng tự thử (đợt G): đây là phép đo duy nhất không do người viết mã tự đặt câu.
2. Cấp cứu: thu thêm câu người thật để đo và học; luật viết tay không còn tăng được trên câu lạ, phần tăng đến từ lớp hỏi lại và model.
3. E: nhờ người có chuyên môn xem các luật nếu có điều kiện; chưa có thì giữ nhãn “chưa được bác sĩ thẩm định”.
