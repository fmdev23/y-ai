# Nhật ký tiếp quản 6.3

- Workspace D:\NCTU\AI\medical_expert_system, main 9478129f0ee0e96778809dc1a141b22e3fc8ee95, sạch đầu kỳ. Thư mục bằng chứng duy nhất cho lần này là artifacts/phase_6_3/9478129f-01 (gọi là $a). Đã kiểm kê 288 tệp, 21/21 hash khớp, pip check đạt, baseline 300/300. Không có AGENTS.md. Kiểm tra mã và tài liệu bằng chỉ mục AST, nội dung và đọc tập trung.
- Đã khóa tests/fixtures/phase_6_3 (S63 32/61, P63 16/23, L63 2/24), SHA trong manifest. Tất cả là dữ liệu phát triển. Không thay nhãn. Chưa sửa runtime. Dùng runner 6.2 qua $a/work/reuse.py, riêng output 6.3. Tiếp theo chạy baseline Chrome và test đỏ, sửa và hồi quy. Không chạy đè hoặc xóa bằng chứng.
- Trước sửa 56/108 đạt, API và Chrome khớp 108/108, 52 lượt lỗi. Bản kiểm tra Lỗi giả lập ở before/loss.json, before/loss63.json là lượt không tiêm, loại khỏi kết quả. Lần đầu định ghi vào timeout.json và web0 đã được chặn vì trùng tên với lịch sử, không ghi đè. Dùng scope/ và loss.json riêng. P0 gồm N10, N14, N15, N29.
- fix1 70/108, fix2 107/108, fix3 108/108. Phát hiện R600-20 và test chuyển khám bị ảnh hưởng trong fix3 cùng lỗi X11, X15–17 ở probe. Đã sửa, fix4 108/108 và 18/18 kiểm thử trọng tâm sau bổ sung X24. Mã runtime tại nlp.py, conversation.py, chatbot.py, intent_router.py, app.py. Bổ sung tests/test_causal_scope.py, nối dữ liệu reported vào runner API và JS, thêm lệnh cho workflow Chrome tự chọn.
- Đang đo và chạy hồi quy cuối. $p = .venv/Scripts/python.exe. Dùng $a/work/reuse.py gọi lại work 6.2 dưới thư mục 6.3, work/measure.py cho bộ mới. Chạy perf.py riêng. Cần đối chiếu ID, asset và báo cáo trước khi kết luận.

## Tiếp quản 23/12/2026

- Đã đối chiếu lần final với before qua work/compare.py, regression.json. 307/307, 236 lượt UI, không đổi ID lỗi trong 29 nhóm. SQLite lưu snapshot cuối mỗi phiên, sửa kiểm tra tổng hợp thành đối chiếu đúng cặp ID và lượt cuối từng phiên. Nội dung API và DOM vẫn so từng lượt. Hai tiến trình dùng chung cổng ở after đã gây 429, nay cấp cổng động trong scripts/check_phase3_followup_live.py. Hồi quy ở L05 của Phase 5.3.1 và nhầm “sổ mũi” đã sửa trước final. Không xóa log lỗi. Lần đo final chậm, có đối chứng remeasure riêng.
- Đọc lại 32 phiên khám phá phát hiện X26. Test mới trong test_fear_list_and_new_assertion tái hiện hai lỗi xác nhận sai mục thứ hai sau “lo bị/sợ mắc” ở sealed/red.log. Sửa phạm vi danh sách có “và” trong nlp._assertion_views. Sau sửa test đích đạt, sealed/auto, fallback, loss đều 108/108. Chưa dùng lại số final cho nghiệm thu bản này.
- Đợt sau X26 dùng work/sealed.py, đầu ra sealed và browser/sealed, literal3, edge3. Cần xác minh work/compare_sealed.py, đo perf riêng khi hồi quy dừng, cập nhật sổ lỗi, manifest, báo cáo, kiểm tra audit. Không chạy lại runner vào thư mục đã có.

## Điểm dừng cuối Phase 6.3 · CONDITIONAL

- sealed là lần kiểm tra sau X26. Đạt 307/307 Unit/API, 108/108 lượt mới ở cả 3 chế độ, 236/236 Chrome gồm 128 lượt 6.2, 4/4 đối chứng X26, 269/269 Chrome lịch sử, reset giữa phản hồi và hai tab/khởi động lại Flask. Đã sửa đường dẫn đầu ra 62api sau khi chế độ tạo mới chặn ghi trùng, xem 62api_retry. 29 nhóm lịch sử cùng ID lỗi. work/compare_sealed.py trả 0. 21/21 tài sản khớp, bảng metadata DB không đổi. Không chạy live hoặc CI từ xa.
- [Biên bản và lệnh tái lập](01_NGHIEM_THU.md), [danh mục minh chứng](02_MINH_CHUNG_BAO_CAO.md), [manifest](../../../artifacts/phase_6_3/9478129f-01/manifest.json). Đo riêng API p95 18,54 ms và Chrome p95 139,77 ms, cold biến động. Các script tổng hợp tạo mới, không chạy đè vào lần 9478129f-01.
- Dừng đúng phạm vi. Không stage, commit, push, train, cleanup hay viết cuốn báo cáo. Mốc sau nếu được yêu cầu là đối chiếu HEAD và hash mã với manifest, rà nhãn độc lập, xác nhận tên đề tài và kiểm tra lại hiệu năng cold. Không gọi tập đã mở là kiểm định độc lập.

