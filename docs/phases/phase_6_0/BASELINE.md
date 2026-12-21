# Phase 6.0 · Mốc đối chiếu Windows

Ngày 21/12/2026, nhánh main, HEAD d4c91a4331aeb4d3cd1726e99d69354fb352d1dc. Ban đầu git status sạch và diff rỗng. [GitHub Actions 50652488115](https://github.com/fmdev23/Medical_ExpertSystem/actions/runs/50652488115) trả success qua truy vấn theo SHA và sự kiện push. Trạng thái đó chỉ áp dụng cho HEAD cũ. Không kích hoạt CI mới.

Dùng Python 3.14.3 trong .venv và Chrome/158.0.8127.108 cài trên máy, headless, qua Playwright hiện có. Máy chủ python -B app.py chỉ lắng nghe loopback, mỗi đợt có SQLite riêng. Tắt cloud. Hồ sơ [baseline](../../../artifacts/phase6/20261221-0010/baseline/summary.json) ghi mã thoát và ID. Kịch bản gốc lấy đúng 20 phiên từ yêu cầu, thêm 10 phiên đối chứng. Các ca này là regression do tác giả và Codex xây dựng. Chưa có người gán nhãn thứ hai, chưa thẩm định lâm sàng.

## Trước sửa

- Unit/API 278/278. Chạy thêm riêng năm test trích từ candidate bằng bộ nạp unittest trước khi áp patch. [Nhật ký](../../../artifacts/phase6/20261221-0010/baseline/candidate.log) có 8 subtest lỗi. R600-10 đã phục hồi đúng trên máy có checkpoint. Con số 9 lỗi trong phép đo Linux không đại diện cho môi trường này.
- 30/54 lượt bắt buộc đạt, trọn vẹn 7/20 phiên. Đối chứng 10/14 lượt, 6/10 phiên. Hồ sơ [API](../../../artifacts/phase6/20261221-0010/baseline/api.json) và hai đợt Chrome web0, web1 thống nhất về trạng thái dù trạng thái có thể sai. Có 51 phản hồi SSE và 17 JSON. Đối chiếu bằng cùng oracle đã khóa trước sửa, gồm facts đầy đủ, tuổi, trạng thái câu hỏi, hành động, cờ theo chủ thể, nguồn của ứng viên và một số nội dung phản hồi. Chưa chấm được mọi sắc thái văn phong.
- [Parser](../../../artifacts/phase6/20261221-0010/baseline/parser.json) xếp khó thở vào denied ở R600-06/07. Sau khi git apply --check thành công và áp patch, các ca này đã cảnh báo. Tuy nhiên [bản vá đơn lẻ](../../../artifacts/phase6/20261221-0010/patch/score.json) chỉ đạt 51/68. Nhãn của bộ phân loại cục bộ có thể lật lại ho hoặc khó ngủ dù parser đúng vì context chứa từ phủ định bên kia liên từ. Vì vậy phải tách cả phạm vi luật lẫn context cho bộ phân loại.
- [Sổ lỗi](loi.csv) ghi riêng từng lượt lan truyền và lỗi UI xuất hiện trong lần sửa trung gian. [Các sai lệch cũ](doi_chieu_cu.csv) giữ nguyên oracle gốc và trạng thái cần phân xử. Không cộng các nhóm chồng nhau thành số ca độc lập.
