# Báo cáo tiếp quản và nghiệm thu (27/12/2026)

## Trả lời nhanh

- **Trạng thái:** ứng dụng chạy offline, các kiểm thử phần mềm đã chạy đều đạt. Chưa có thẩm định y khoa, chưa có người rà soát độc lập.
- **Trước đó đã làm:** Phase 1–6.4 có báo cáo lịch sử; Phase 6.5 đã commit (`9890ca3`). Phase 6.6 và 6.7 do Claude làm, **chưa commit**.
- **Thay đổi có thật:** xem `git status`; lỗi và test tương ứng ở [loi.csv](loi.csv).
- **Lỗi còn mở:** M-01, M-02, M-03.
- **Nguy cơ mất dữ liệu / sai lệch nghiên cứu:** đợt này không xóa, không ghi đè dataset, checkpoint hay run cũ. Hai run DDXPlus cho số khác nhau vì cách chia dữ liệu đổi, không được trộn ([giải thích](02_DOI_CHIEU_DDXPLUS.md)).
- **Bước tiếp theo:** các mục cần người thật ở cuối trang.

## Tiếp quản

| # | Mục | Nội dung |
|---|---|---|
| 1 | Kiến trúc | Flask + SQLite, chat JSON/SSE, NLP theo luật, Safety, Knowledge Base, model phụ trợ. [Sơ đồ](../../architecture/PROJECT_STRUCTURE.md) |
| 2 | Module chính | `app.py`, `conversation.py`, `nlp.py`, `intent_router.py`, `chatbot.py`, `safety.py`, `storage.py`, `diagnosis*.py`, `assertion_model.py`, `providers.py` |
| 3 | Luồng dữ liệu | UI → API → phân tích lượt nói → Safety → Knowledge Base/đánh giá → phản hồi → SQLite → UI |
| 4 | Dữ liệu | DDXPlus, UCI Early Stage Diabetes, UCI Acute Inflammations; dùng riêng (`data/datasets.json`) |
| 5 | Model | 7 họ × 3 bộ = 21 kết quả. Chat chỉ gọi assertion LogisticRegression; DDXPlus là `research_only`; model UCI không được gọi |
| 6 | Phase | 6.6: lỗi người lớn/trẻ em, Safety, từ đồng nghĩa. 6.7: nhiều người kể, sửa lời, cách nói miền Nam, đối chiếu DDXPlus |
| 7 | Lỗi đã biết | [loi.csv](loi.csv) |
| 8 | Thay đổi của agent trước | Phase 6.5 đã nằm trong HEAD; không phát hiện mất thay đổi |
| 9 | Đã kiểm chứng | Bảng kiểm thử bên dưới |
| 10 | Chưa kiểm chứng | Provider thật, máy sạch, GitHub Actions từ xa, hiệu quả y khoa, khả năng tổng quát hóa NLP |
| 11 | Còn thiếu | Slide `.pptx` (mới có dàn ý), bìa và danh mục bảng/hình đúng mẫu trường, tên đề tài |
| 12 | Rủi ro | Fixture do AI viết; nhiều người thân chưa có định danh riêng; DDXPlus yếu khi thiếu triệu chứng |
| 13 | Lộ trình | Commit → rà soát độc lập → giảng viên xác nhận đề tài → hoàn thiện mẫu báo cáo và slide |

**Lệch thông tin:** `CLAUDE.md`, `PROJECT_STRUCTURE.md` và đề bài ghi repo `fmdev23/y-ai`, còn `origin` thật là `fmdev23/Medical_ExpertSystem`. Nhánh `main`.

## Kiểm thử đã chạy

Môi trường: Windows 11, Python 3.14.3 (`.venv`), `CHAT_PROVIDER=disabled`, `ALLOW_CLOUD_CHAT=false`, SQLite test riêng.

| Kiểm thử | Kết quả | Minh chứng (trong `artifacts/phase_6_7/`) |
|---|---|---|
| `python -B -m unittest -v` | 350/350 | chạy ngày 27/12/2026 |
| Hồi quy lịch sử | 23/23 nhóm exit 0 | `regression-02/` |
| App thật `python -B app.py`, cổng 10000, Chrome 158, kịch bản A–Q (không có M, N) | 61 lượt HTTP 200, không lỗi console; trung vị 45 ms, p95 80 ms, lớn nhất 470 ms (đo cục bộ trên máy phát triển) | `chrome-03/` |
| 5 bước Chrome của CI (headless) | cả 5 exit 0; phạm vi 236 lượt và Phase 6.4 81 lượt, 0 lỗi | `ci-chrome-01/` |
| Dashboard | 10 mục, 125 liên kết, 0 hỏng, 0 lỗi JS | `artifacts/dashboard/` |

Kịch bản M, N cần provider thật nên chưa chạy.

## Provider ngoài (đọc mã, không gọi thật)

| Provider | Vai trò trong mã |
|---|---|
| LM Studio | phân tích câu cục bộ, chỉ loopback |
| Groq, Gemini, OpenAI | lựa chọn chat trong `providers.py` |
| Groq, OpenRouter, TokenRouter | transport của `semantic_cloud.py`; TokenRouter còn dùng ở `shadow_mode.py` |

Lỗi 401/403/429/5xx, timeout, JSON sai có test giả lập (`tests/test_phase5_1.py`, `test_phase5_3.py`, `test_phase5_3_1.py`) và lùi về Knowledge Base. Chưa thử với dịch vụ thật.

## Ứng viên dọn dẹp (chỉ liệt kê, chờ duyệt, chưa xóa gì)

- `dist/YAI-demo/6.1.0`, `6.1.1`, `6.1.2`: bản đóng gói cũ, có bản sao mã nguồn.
- `context_y-ai/`: ghi chú của đợt audit cũ.
- `docs/Bao_cao_Do_an_2_Y_AI.md` và `.pdf`: báo cáo cũ, đã có bản mới trong `docs/thesis/`.
- Nhiều `experiments.json` dưới `artifacts/`: là minh chứng lịch sử, **nên giữ**.

## Bảo mật

Không mở `.env`. Khóa từng dán vào hội thoại nên được thu hồi/đổi tại nhà cung cấp.

## Cần người thật

1. Người rà soát thứ hai: [phiếu và thang chấm](03_PHIEU_RA_SOAT.md).
2. Người có chuyên môn y khoa duyệt luật co giật và mất ý thức mới.
3. Giảng viên xác nhận tên đề tài; điền họ tên, MSSV.
4. Cho phép và cấp key qua biến môi trường nếu muốn thử provider thật.
5. Chạy lại trên máy sạch.
