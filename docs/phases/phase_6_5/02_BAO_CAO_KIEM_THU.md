# Phase 6.5 — Báo cáo kiểm thử và kiểm toán độc lập

## Kết luận

Phase 6.5 đạt các cổng kiểm thử kỹ thuật đã chạy: full unittest, các hồi quy phase, evaluator revision, timeout giả lập, SQLite và Chrome. Hai lỗi logic Phase 6.4 được tái hiện rồi sửa; một vấn đề oracle được sửa bằng revision riêng, không sửa fixture gốc. Kết luận này chỉ áp dụng cho phần mềm và các tình huống tổng hợp đã kiểm tra. Rà soát người thứ hai, provenance training DDXPlus, xác nhận tên đồ án và thẩm định lâm sàng vẫn PENDING/UNKNOWN.

## Baseline và phương pháp

- Nhánh main; HEAD/origin/main đầu vào 36e3ea54764ea041fd3c59e0314c30400c895e8a; working tree sạch trước sửa.
- Baseline full unittest: 309 test, 0 fail, 0 error, 0 skip, 74,915 giây.
- Sau thay đổi, test discovery có thêm 12 kiểm tra Phase 6.5. Bản chạy cuối: 321 test, 0 fail, 0 error, 0 skip, 54,315 giây.
- Lệnh baseline và final: .venv\Scripts\python.exe -B -m unittest -v. Plain python bị Windows app execution alias chặn trước discovery, vì vậy các test dùng Python của venv.
- Fixture Phase 6.4 gốc giữ SHA-256 5fa4e166f7192c8396271eb1e32c9964462616648c9b7bc10de85a49547e399e. Revision Phase 6.5 giữ cùng 50 phiên/81 lượt, SHA-256 c52602da2efacd48afdb89b5d0d8b0dfa3284183ce4a5bc1da533daa271e4b23; sửa riêng A31/T02 để khai báo target cough và expected absent trước khi chạy. Revision thuộc development, không phải holdout, chưa có người rà soát thứ hai.

## Lỗi theo ID

| ID | Phát hiện và tái hiện | Nguyên nhân gốc | Kết quả |
|---|---|---|---|
| B1 / P1 | Oracle Phase 6.4 lấy trạng thái cough runtime sau câu trả lời ngắn rồi dùng nó đổi expected của chính test. Oracle strict độc lập cho fixture gốc đạt 80/81; lệch duy nhất A31/T02: “Không, tui đang khó thở dữ dội.” | Kỳ vọng được gắn với kết quả runtime thay vì định nghĩa target và trạng thái trước. | Bỏ tự cập nhật expected. Tạo revision Phase 6.5 có expected_question_target=cough, expected_answer_target=cough và cough=absent tường minh. API revision 81/81. Fixture 6.4 không đổi. |
| B2 / P1 | itch_location bỏ mệnh đề ngứa phía sau khi mệnh đề đầu đã nói hết ngứa; không cập nhật “không còn ngứa ngoài da nhưng vẫn ngứa trong họng”. | Hàm xử lý hồi phục rồi return sớm, thay vì xử lý các mệnh đề có thứ tự. | Duyệt mệnh đề theo thứ tự và giữ thay đổi theo từng symptom/location; kiểm thử cả câu có dấu, không dấu, nhiều vị trí và subject khác. |
| B3 / P1 | “Tui 30 tuổi, nhưng không phải 30, tui 17.” giữ age=30. | Lấy tuổi đầu tiên, không áp dụng correction tự thân có phủ định rõ. | Chấp nhận giá trị sửa trong cấu trúc correction rõ; giữ số lần bệnh và tuổi người thân ngoài profile self. |
| B4 / P2 | concern_topic không tạo bệnh đã khai từ câu hỏi; nhưng câu hỏi xác nhận triệu chứng trong phiên có facts/pending vẫn rơi vào fallback. | Router chưa liên kết câu hỏi ngôi thứ nhất về một symptom với facts của phiên; matcher bỏ dấu ban đầu cũng tạo false positive. | Bổ sung symptom_certainty có điều kiện theo context. Câu hỏi đứng riêng như “Tôi có khó nuốt không?” vẫn đi nhánh clarify, không tạo fact. |
| B5 | Kiểm tra negation/cause span với “không phải vì/do”, “không dám … vì”, đau tai, đỏ mắt, không đo nhiệt độ vì đau đầu, tai/tại. | Không tái hiện lỗi còn lại trong các cặp đã thử. | Không đổi _reason_links; assertions xác nhận span khớp chính xác text gốc. Không tuyên bố bao phủ mọi câu phủ định tiếng Việt. |
| B6 | Self Safety sticky qua lượt đổi chủ đề; lời kể người thân không vào facts self. | Không phát hiện regression trong các đường thử. Cờ người thân được giữ theo-lượt thay vì lưu danh tính lâu dài. | Không đổi Safety threshold/rules. Ghi rõ giới hạn: chưa có identity key bền cho nhiều người thân trong một phiên. |
| R1 / regression trong quá trình sửa | Bỏ dấu làm “họng” và “hông” đồng nhất, khiến câu kể “Tui bị sổ mũi với đau họng” vào nhánh câu hỏi. | Dùng text normalized bỏ dấu để nhận diện question tail. | Sửa theo văn bản gốc và cấu trúc vị ngữ; thêm negative test họng/hông. |
| R2 / regression trong quá trình sửa | “Tui không biết mình còn ho không” bị hiểu như đã hỏi xác nhận rõ, rồi “Không” không được nối pending. | Matcher nhận diện chuỗi “còn ho không” nhưng không xem xét phủ định tri thức “không biết”. | Yêu cầu predicate hỏi rõ; giữ unknown và mở pending ho. Câu trả lời “Không” cập nhật cough=absent. |
| R3 / mở rộng | “Tôi có khó nuốt không?” không có facts/pending bị route thành symptom_certainty sau mở rộng B4. | Contextual route áp dụng cả ngoài phiên đã có ngữ cảnh. | Chỉ route symptom_certainty khi phiên có facts hoặc pending; giữ Phase 3 clarification behavior cho câu độc lập. |

Các regression R1–R3 được phát hiện bởi full-suite và Phase 3 evaluator trong quá trình triển khai. Chúng đều được sửa trước khi chạy nghiệm thu cuối. Không thay ngưỡng Safety.

## Hồi quy và evaluator

| Nhóm | Lần chạy cuối | Kết quả |
|---|---:|---|
| Full unittest discovery | 321 | 321 pass, 0 fail/error/skip |
| Phase 1 | 96 lượt | 96/96 |
| Phase 2 | 133 lượt | 133/133 |
| Phase 2.1.1 development / regression | 15 / 42 lượt | 15/15 và 42/42 |
| Phase 2.1.2 / closure screenshot / closure holdout | 104 / 12 / 41 lượt | 104/104, 12/12, 41/41 |
| Hardening revision | 31 lượt | 31/31 |
| Phase 3, diagnosis disabled / auto | 39 / 39 lượt | 39/39 ở mỗi chế độ; auto vẫn trả DDXPlus research_only, không phải bằng chứng model diagnosis đã suy luận |
| Phase 3 Follow-up | 33 lượt | 33/33 theo evaluator; intent Macro-F1 0,8571 và strict span F1 1,0 được giữ riêng, không che nhóm intent |
| Phase 5.3.7 | 5 nhóm command | 5/5 lệnh exit 0; các evaluator không in một tổng số thống nhất |
| Phase 5.3.3 mock / offline | 57 / 57 | 57/57 ở mỗi chế độ |
| Phase 6.4 original dưới strict oracle | 81 lượt | 80/81; duy nhất A31/T02 mismatch với oracle cũ |
| Phase 6.5 revision API | 81 lượt | 81/81 |
| Phase 6.5 timeout injection | 81 lượt | 81 lượt, 0 evaluator error; 1 request timeout mô phỏng, 65 cooldown, 15 safety_first |
| SQLite restart | 5 phiên | 42 query reconciled; reset isolated, cùng cookie secret sau restart |
| Phase 6.2/6.3 combined evaluator | 236 lượt | 236/236 API và Chrome, 0 lỗi; 108 SQLite sessions, 149 screenshot |
| X26 | 1 test | 1/1 |
| NLP catalogue lịch sử | 1.302 ca | 1.225/1.302; 77 sai lệch lịch sử còn lại, không sửa hàng loạt |
| Phase 6.4 Chrome | 81 lượt / 50 phiên | 81 lượt được render/chấm, 0 page/console/network error, 69 screenshot |

B1 before/after: fixture 6.4 gốc 80/81 với oracle strict; Phase 6.5 revision 81/81 sau khi target/answer expectation được định nghĩa độc lập. Đây là thay đổi oracle có giải thích, không phải phép so sánh hai tập test độc lập và không chứng minh generalization ngoài các mẫu tổng hợp.

Timeout injection dùng semantic mock cục bộ; không gọi provider thật. Chế độ provider disabled là fallback offline. Lần Chrome chạy local dùng Playwright/Chrome 158.0.8127.108, database mới theo batch. API, DOM, sidebar, trạng thái pending, facts và SQLite được đối chiếu; tổng 50 phiên chia 24 + 20 + 6 ở ba batch.

## Model, Safety và hiệu năng

Checkpoint DDXPlus xác minh SHA nhưng trạng thái /api/status là research_only với runtime_policy rỗng. Tập Phase 6.4 có calls=[] cho xếp hạng DDXPlus; không được diễn giải kết quả 81/81 thành suy luận DDXPlus. Assertion LogisticRegression pipeline ml có trạng thái ready, SHA khớp RELEASE_HASHES và được chatbot gọi để hỗ trợ assertion. Assertion MLP khớp hash nhưng không được gọi trong runtime. Hai model UCI thuộc nghiên cứu, không được gọi trong chatbot. Không có model nào được huấn luyện lại.

Safety tests giữ kết quả và thứ tự ưu tiên; timeout fixture cho thấy 15 lượt safety_first, không gửi call cho safety turns. Self warning được kiểm tra qua đổi chủ đề, facts người thân không vào self. Đây là xác nhận kỹ thuật trên fixture, không phải thẩm định y khoa.

Chrome end-to-end p50 97,89 ms, p95 225,51 ms trên 81 lượt; HTTP p50 36,00 ms, p95 127,50 ms; render p50 31,55 ms, p95 39,51 ms. API evaluator Phase 6.4 p50 9,25 ms, p95 13,84 ms và max 1.687,33 ms. Bộ Phase 6.2/6.3 có end-to-end p50/p95 95,18/217,79 ms, HTTP 33,70/117,10 ms và render 31,46/43,20 ms. API max là lượt cold-start/ngoại lệ, nên không dùng riêng p50 để khẳng định app nhanh hơn baseline. So sánh hiệu năng lịch sử không phải benchmark kiểm soát phần cứng tuyệt đối.

## CI, an toàn dữ liệu và giới hạn

Workflow YAML parse được. Backend job giữ test hiện hành và chạy test Phase 6.4 oracle revision. Manual Windows Chrome job bổ sung cùng runner Chrome Phase 6.4. Causal scope Phase 6.2/6.3 được chạy bằng API và Chrome thật: 236 lượt, 0 lỗi đối chiếu. Lần khởi chạy đầu thiếu YAI_PLAYWRIGHT_PATH và thất bại trước UI; giữ log, sau đó chạy lại với Playwright driver trong evidence và thành công. Không kích hoạt GitHub Actions từ xa, vì vậy trạng thái remote CI không được xác nhận trong báo cáo này.

Mọi database Chrome/API là test-only; không dùng SQLite người dùng. Không có request cloud thật. Không sửa .env, raw datasets, checkpoint, các fixture Phase 6.4, hoặc training outputs. Bằng chứng Phase 6.5 nằm ở artifacts/phase_6_5/36e3ea5-01 và bị ignore; không stage/commit/push.

Còn pending: reviewer người thật chưa được chỉ định; dữ liệu tổng hợp chưa được independent second-review; training provenance DDXPlus chưa tái lập; tên đề tài chưa được giảng viên xác nhận; không có đánh giá lâm sàng. Phạm vi kiểm thử hữu hạn, không chứng minh mọi cách nói tiếng Việt hoặc an toàn lâm sàng. Kết luận là đạt cổng kỹ thuật Phase 6.5 trong phạm vi nêu trên, có các giới hạn nghiên cứu và thẩm định chưa đóng.