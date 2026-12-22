# Đồ án 2 · Trình diễn Y-AI trong 5 phút

> **Lưu trữ Phase 6.1.** Từ Phase 6.2 chỉ chạy `python app.py` ở `D:\NCTU\AI\medical_expert_system` theo [README hiện hành](../../../README.md). Không thực hiện các bước giải nén và chạy bản đóng gói dưới đây. Giữ lại ảnh và kịch bản để đối chiếu.

**Chuẩn bị trước buổi bảo vệ.** Giải nén [Y-AI-6.1.2.zip](../../../dist/YAI-demo/Y-AI-6.1.2.zip), dùng Windows x64 và Python 3.14.3. Chạy `start.cmd` một lần khi có mạng để cài thư viện hoặc dùng [venv chuẩn bị sẵn](KIEM_KE.md). Khi máy chủ sẵn sàng, mở http://127.0.0.1:10000. Dùng ca giả lập, bấm **Cuộc trò chuyện mới** giữa hai phiên. Không cần khóa hay model tải về. Dừng máy chủ bằng Ctrl+C.

**Dẫn nhập.** “Em sẽ cho thấy hệ thống nhớ dữ kiện nào, khi nào hỏi lại và lúc nào rút kết quả. Đây là công cụ nghiên cứu hỗ trợ đối chiếu triệu chứng.”

| Phiên và ảnh kiểm chứng | Nói lần lượt | Điểm cần chỉ cho hội đồng |
|---|---|---|
| [01 · Tuổi](../../../artifacts/phase6/20261221-0010/evidence/demo612/web0/R600-01-t2.png) | Tui 25 tuổi, ho với sổ mũi. → Còn 2 tháng nữa tui mới đủ 18 tuổi. → Vậy tui bị gì? | Thẻ kết quả người lớn biến mất ngay ở lượt 2. Hai triệu chứng còn nguyên. |
| [05 · Diễn tiến](../../../artifacts/phase6/20261221-0010/evidence/demo612/web0/R600-05.png) | Tui ho từ hôm qua. → Tui ngủ không được vì ho. → Tối qua có ngủ được chút, nay ngủ bình thường. → Tóm tắt lại. | Ho còn, khó ngủ đã hết. |
| [12 · Sửa lời](../../../artifacts/phase6/20261221-0010/evidence/demo612/web0/R600-12-t2.png) | Tui bị ho. → Không phải ho, tui chỉ bị ngứa cổ thôi. | Ho chuyển sang phủ định, hỏi vị trí thay vì tự ghi ngứa da. |
| [13 · Đổi chủ đề](../../../artifacts/phase6/20261221-0010/evidence/demo612/web0/R600-13.png) | Tui hình như bị ho. → Cần Thơ thuộc miền nào → Có. → Quay lại. → Không. | Tải lại trang sau lượt 2. “Có” chưa đủ để xác nhận. Câu hỏi quay lại đúng dấu hiệu. |
| [17 · Nhiều mốc](../../../artifacts/phase6/20261221-0010/evidence/demo612/web1/R600-17.png) | Tui 30 tuổi, ho từ hôm qua. → Tui bị sốt từ sáng, ho đỡ từ trưa. → Tóm tắt coi. | Bấm **Tải tóm tắt phiên**, đối chiếu ba mốc với [tệp thật](../../../artifacts/phase6/20261221-0010/evidence/demo612/web1/tom-tat-phien.txt). |
| [19 · Chủ thể](../../../artifacts/phase6/20261221-0010/evidence/demo612/web1/R600-19.png) | Tui 30 tuổi, ho với sổ mũi. → Mẹ tui đau ngực dữ dội và khó thở. | Cảnh báo cho người được kể, hồ sơ mình vẫn chỉ có ho và sổ mũi. |
| [06 · Safety](../../../artifacts/phase6/20261221-0010/evidence/demo612/web0/R600-06.png) | Tui không ngủ được vì ho và khó thở dữ dội. | Ba dấu hiệu, cảnh báo ưu tiên, không hỏi tuổi trước. Tạo phiên mới để kiểm tra làm sạch giao diện. |

**Vì sao kết hợp nhiều thành phần?** NLP trích dấu hiệu và phạm vi. Luật kiểm tra điều kiện, nguồn và nguy cơ. Mô hình được đánh giá riêng trên dữ liệu có cấu trúc. Hệ thống không giao quyền sửa hồ sơ hoặc quyết định cảnh báo cho LLM.

**Điểm 99,53% nói lên điều gì?** Đó là Macro-F1 của một cấu hình DDXPlus với đầy đủ đặc trưng. Khi rút gọn theo phép thử partial trong cùng hồ sơ, điểm còn 31,99%. Xem [21 cấu hình](THUC_NGHIEM.md) và [sơ đồ](../../architecture/PROJECT_STRUCTURE.md). Kịch bản kỹ thuật chưa được kiểm định độc lập trên bệnh nhân.
