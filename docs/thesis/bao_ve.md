# Chuẩn bị bảo vệ

## Dàn ý slide (12 trang)

1. Tên đề tài [chờ giảng viên xác nhận], họ tên, MSSV
2. Bài toán và giới hạn: hỗ trợ đối chiếu triệu chứng, không chẩn đoán
3. Kiến trúc và luồng một lượt chat
4. NLP tiếng Việt: phủ định, quá khứ, sửa lời, cách nói miền Nam
5. Nhiều người kể và Safety (ảnh `docs/evidence/phase_6_7/F_nhieu_nguoi.png`, `J_cap_cuu.png`)
6. Knowledge Base có nguồn
7. Ba bộ dữ liệu, dùng riêng
8. 21 kết quả và cách chọn model
9. DDXPlus: điểm gần tuyệt đối khi đủ dữ kiện, giảm mạnh khi thiếu
10. Kiểm thử phần mềm và lỗi đã sửa
11. Demo
12. Hạn chế và hướng phát triển

Kịch bản demo: Phụ lục B của báo cáo.

## Câu hỏi thường gặp

- **Model có chẩn đoán bệnh trong chat không?** Không. Chat dùng luật và Knowledge Base; model ML duy nhất được gọi là phân loại khẳng định/phủ định.
- **Vì sao chọn BernoulliNB cho DDXPlus khi nó yếu lúc thiếu triệu chứng?** Được chọn theo tiêu chí đã định trên tập tuning. Macro-F1 trên đầu vào một phần là 0.3004, thấp hơn các họ khác (khoảng 0.52–0.54). Đó là lý do nó chỉ ở `research_only`.
- **Vì sao không chọn model có điểm test cao hơn?** Chọn theo test sẽ làm test mất tính độc lập.
- **Đúng 100% ở Acute Inflammations?** Bộ chỉ 120 dòng; không kết luận được khả năng tổng quát hóa.
- **Đã kiểm chứng lâm sàng chưa?** Chưa.

## Dự phòng khi demo lỗi

- Mất mạng: app chạy offline, giữ `CHAT_PROVIDER=disabled`.
- Cổng 10000 bận: đặt `PORT` khác.
- Checkpoint lỗi: đặt `DIAGNOSIS_MODEL=disabled`, luật và Knowledge Base vẫn trả lời.
- App không chạy: trình chiếu ảnh trong `docs/evidence/phase_6_7/`.
