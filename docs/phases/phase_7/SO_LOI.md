# Sổ lỗi — đợt 7 (bắt đầu 28/12/2026)

Quy tắc: mỗi lỗi một mã `L-xxx`, không cấp lại mã, không ghi trùng (lỗi tái phát thì mở lại đúng mã cũ).
Mức: **P0** an toàn người bệnh · **P1** sai dữ kiện hoặc không trả lời được · **P2** lời đáp chưa tốt.
Trạng thái: `ĐÃ SỬA` (đã chạy lại và thấy đúng) · `MỞ` · `GIỚI HẠN` (chủ động chưa làm, có lý do).

Cách tìm: đóng vai bệnh nhân hỏi app thật, tắt hết model (không mạng).

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-001 | P1 | "em bị đau răng khôn mấy bữa nay" (không model) | "Mình chưa hiểu"; khó chịu ngoài danh mục (răng, tê tay, rụng tóc, trễ kinh, đầu gối) không được ghi | `local_nlu.py`, `knowledge_base/complaint_guide.json`, `app.py` | ĐÃ SỬA |
| L-002 | P1 | "h e phải lm s", "từ tối qua tới h" | Không đọc được viết tắt | `local_nlu.tokenize` | ĐÃ SỬA |
| L-003 | P1 | "chào bác sĩ" (không model) | "Mình chưa hiểu" | `app.py` (bỏ điều kiện phải có model) | ĐÃ SỬA |
| L-004 | P1 | "giờ em nên làm gì", "nên khám khoa nào", "có cần đi bệnh viện hông" | Hỏi tuổi hoặc "chưa hiểu" thay vì chỉ hướng khám | `intake.next_step`, `stuck_answer` | ĐÃ SỬA |
| L-005 | P1 | "uống thuốc gì được ạ" | Không trả lời; nay nói rõ không kê thuốc và chỉ nơi khám | `intake.stuck_answer` | ĐÃ SỬA |
| L-006 | P1 | (mọi câu khi model lỗi) | Báo "Phần hiểu câu nâng cao đang bận" | `intake.py` (xóa `BUSY_NOTE`) | ĐÃ SỬA |
| L-007 | P1 | "đau đầu gối", "đau nhức chân tay" | Ghi thành Đau đầu | `nlp.py` | ĐÃ SỬA |
| L-008 | P1 | "đau cổ chân", "đau cổ tay", "đau cổ họng" | Ghi thành Đau cổ | `nlp.py` | ĐÃ SỬA |
| L-009 | P1 | "sốt ruột quá" | Ghi thành Sốt | `nlp.py` | ĐÃ SỬA |
| L-010 | P0 | "tôi sốt cao không chịu nổi", "bé sốt cao li bì không chịu bú" | Bộ phân loại phủ định lật thành "không sốt" vì câu có chữ "không" | `chatbot.py` (`_ASSERTION_CUES`) | ĐÃ SỬA |
| L-011 | P1 | "thở dốc", "đau thắt ngực", "đi cầu ra nước", "vã mồ hôi" | Từ điển không nhận | `nlp.py` | ĐÃ SỬA |
| L-012 | P0 | rắn cắn; bỏng nước sôi rộng; điện giật; va đầu rồi ói, li bì; chảy máu không cầm được; thai ra máu đau dữ dội | Không cảnh báo cấp cứu | `safety.py` (`RED_FLAGS`, chờ duyệt y khoa) | ĐÃ SỬA |
| L-013 | P0 | sưng môi lưỡi khó thở sau ăn; bụng cứng như gỗ; đau bụng dữ dội mới xuất hiện; đau đầu chưa từng đau vậy; tim đập nhanh muốn xỉu | Không cảnh báo | `safety.py` | ĐÃ SỬA |
| L-014 | P0 | mù một bên đột ngột; nói đớ, cầm ly không nổi; gọi không biết; bé nuốt pin; uống hết vỉ paracetamol; bé sốt li bì | Không cảnh báo | `safety.py` | ĐÃ SỬA |
| L-015 | P1 | "mẹ tôi đau khớp" | Bộ đọc local ghi cho chính người nói | `local_nlu._who` | ĐÃ SỬA |
| L-016 | P1 | "may bữa nay" (gõ không dấu) | "may" bị đọc là "máy" (giật) | `local_nlu._senses` | ĐÃ SỬA |
| L-017 | P1 | "ăn không được", "không còn chán ăn" | Đảo nhầm có/không | `local_nlu._state`, `_SPLIT` | ĐÃ SỬA |
| L-018 | P1 | "cô 63 tuổi rồi" sau câu hỏi có/không | "cô" bị đọc là "có", bảo đi khám ngay trong ngày | `intake.yes_or_no` | ĐÃ SỬA |
| L-019 | P2 | "con không đau mắt" trả lời câu sàng lọc | Lời đáp khẳng định quá mức là không có dấu hiệu nặng | `intake.complaint_reply` | ĐÃ SỬA |
| L-020 | P2 | "hai tay tôi hay bị tê" | Tóm tắt ghi "tay tôi hay bị tê" thay vì tên gọn | `intake.update_complaints` | ĐÃ SỬA |
| L-021 | P1 | "mắt đỏ và ngứa", "ngứa tai", "vùng kín ngứa" | Ghi thành "Ngứa da" | `nlp.py` (`_itch_elsewhere`) | ĐÃ SỬA |
| L-022 | P1 | "ngồi dậy là choáng" sau hai triệu chứng | "Mình chưa hiểu" | `intake.apply_detail` | ĐÃ SỬA |
| L-023 | P2 | "bạn là ai vậy" | "Mình chưa hiểu" | `intake.fallback` | ĐÃ SỬA |
| L-024 | P2 | "em sợ mình bị bệnh gì nặng" | Không đáp nỗi lo, chỉ hỏi tuổi | `intake.notes` | ĐÃ SỬA |
| L-025 | P1 | "cứng khớp chừng 10 phút" | Thời lượng bị ghi là thời điểm bắt đầu | `local_nlu.details` | ĐÃ SỬA |
| L-026 | P1 | "đi không được" sau trật chân | "Mình chưa hiểu"; nay ghi lại và bảo đi khám trong ngày | `local_nlu.py`, `intake.py` | ĐÃ SỬA |
| L-027 | P1 | "không có biến dạng gì" trả lời câu sàng lọc | "Mình chưa hiểu" | `intake.py` | ĐÃ SỬA |
| L-028 | P1 | "tai phải tôi nghe lùng bùng" | Không hiểu | `local_nlu.py` | ĐÃ SỬA |
| L-029 | P1 | "hình như có nước trong tai" | Không hiểu | `local_nlu.py` | ĐÃ SỬA |
| L-030 | P1 | "tiểu hoài mà được có chút xíu", "nước tiểu đục" | Không hiểu | `local_nlu.py` | ĐÃ SỬA |
| L-031 | P0 | "có sốt đâu", "sốt gì đâu" | Ghi thành đang sốt | `nlp.py` (`_DENIED_BY_DAU`) | ĐÃ SỬA |
| L-032 | P0 | "ông nhà tôi bị ho", "bà xã tôi đau bụng" | Triệu chứng người thân bị ghi cho người nói | `nlp.py` (`OTHER_PERSON`) | ĐÃ SỬA |
| L-033 | P2 | "nổi mẩn đỏ khắp người" | Vừa ghi Phát ban vừa ghi thêm "đỏ người" trùng | `intake.update_complaints` | ĐÃ SỬA |
| L-034 | P1 | "hồi chiều ăn hải sản" sau khi nổi mẩn | Mất nguyên nhân, không hỏi dấu hiệu dị ứng nặng | `intake.apply_detail`, `fever_with` | ĐÃ SỬA |
| L-035 | P2 | "môi không sưng", "thở bình thường" | Hỏi lại "khó chịu ở chỗ nào" | `intake.notes` | ĐÃ SỬA |
| L-036 | P1 | "tim đập lạc nhịp" | Không hiểu | `nlp.py`, `local_nlu.py` | ĐÃ SỬA |
| L-037 | P2 | "hả", "gì cơ", "bạn giúp được gì", "bye" | "Mình chưa hiểu" | `intake.fallback` | ĐÃ SỬA |
| L-038 | P1 | "2 ngay roi" (không dấu) | "Chưa gắn câu này với thông tin đang hỏi" | `app.py`, `intake.UNHEARD` | ĐÃ SỬA |
| L-039 | P2 | "có sao hông" khi chưa biết tuổi | Chỉ hỏi tuổi | `intake.stuck_answer` | ĐÃ SỬA |
| L-040 | P1 | "bị táo bón lâu rồi" sau câu sàng lọc | "bị" bị tính là trả lời "có" | `intake.yes_or_no` | ĐÃ SỬA |
| L-041 | P2 | "nên làm gì" khi đang có cảnh báo khám trong ngày | Chỉ lặp cảnh báo, không nói khám ở đâu | `app.py` | ĐÃ SỬA |
| L-042 | P1 | "cứ khóc hoài" | "Mình chưa hiểu" | `local_nlu.py`, `intake.fallback` | ĐÃ SỬA |
| L-043 | P1 | "à không, tôi đau lưng" | Giữ cả đau bụng lẫn đau lưng | `intake.corrected` | ĐÃ SỬA |
| L-044 | P2 | "bụng hết đau rồi" | Không xác nhận đã bỏ dấu hiệu | `intake.tidy` | ĐÃ SỬA |
| L-045 | P1 | "ông nhà tôi bị ho" rồi "có khạc ra máu" (câu sau không nêu ai) | Cảnh báo đúng nhưng dữ kiện ghi cho người nói | — | GIỚI HẠN: câu không chủ ngữ không phân định được; giữ cảnh báo là ưu tiên |
| L-046 | P0 | "buồn nôn và sợ ánh sáng" | Luật mới bỏ dấu nên đọc "và sợ" thành "va sọ", báo chấn thương đầu (làm mất gợi ý migraine) | `safety.red_flags` so khớp có dấu | ĐÃ SỬA |
| L-047 | P0 | "bụng cũng đau", "tê rần cả chân cần làm gì" | Báo nhầm bụng cứng, rắn cắn (cùng nguyên nhân L-046) | `safety.py` | ĐÃ SỬA |
| L-048 | P1 | "Trong họng á", "Không phải từ sáng", "lo bị đau ngực"… (84 ca kiểm thử cũ) | Bộ đọc local chen lên câu hỏi và dữ kiện của luật cũ | `app.py`, `intake.unclaimed` | ĐÃ SỬA |
| L-049 | P1 | "đi cầu hoài" | Từ đồng nghĩa mới thêm ghi thành tiêu chảy, mất câu hỏi phân có lỏng không | `nlp.py` | ĐÃ SỬA |
| L-050 | P1 | "nuốt như dao cắt", "bác sĩ nói có thể cảm lạnh" | Đọc thành vết đứt tay; ghi lời bác sĩ thành khó chịu | `local_nlu.py` | ĐÃ SỬA |
| L-051 | P1 | "giơ tay lên là đau", "mấy tuần nay rồi", "chó nhà hàng xóm" | Đang kể tiếp mà bị đáp "chưa hiểu" | `local_nlu.py`, `intake.py` (giữ nguyên lời vào đúng khó chịu) | ĐÃ SỬA |
| L-052 | P1 | "có cần chích ngừa không" | "ngừa" bị đọc thành ngứa, ghi phủ định ngứa da | `nlp.py` | ĐÃ SỬA |
| L-053 | P1 | "bé nhà em bị sốt" rồi "sốt 39 độ", "cho bé uống gì" | Câu sau bị ghi thành sốt của người kể; hỏi thuốc cho bé không được trả lời | `app.py`, `intake.py` | ĐÃ SỬA |
| L-054 | P2 | "không té gì hết", "chảy máu chút xíu" | Ghi nhầm vào ô vị trí, thời điểm bắt đầu | `intake._fits` | ĐÃ SỬA |
| L-055 | P1 | "đau bụng kinh", "tinh hoàn sưng", "đi cầu 3 ngày mới được một lần", "làm sao cho dễ ngủ" | Hướng dẫn sai nơi khám hoặc không nhận ra câu hỏi | `local_nlu.py`, `intake.py` | ĐÃ SỬA |
| L-056 | P2 | "tôi 200 tuổi", "ở đây nè", "tui có bị không" | Chép nguyên câu vào tóm tắt thay vì hỏi lại | `intake.notes` | ĐÃ SỬA |
| L-057 | P1 | "ngạt mũi không thở được bằng mũi" | Báo cấp cứu khó thở nhầm; "ngạt mũi" không nằm trong từ điển | `nlp.py` | ĐÃ SỬA |
| L-058 | P1 | "có sao không", "nghỉ mấy ngày thì hết" | Câu hỏi bị ghi làm câu trả lời sàng lọc hoặc thời điểm bắt đầu | `intake.py`, `local_nlu.details` | ĐÃ SỬA |
| L-059 | P1 | "hay quên", "nổi cục", "nước tiểu màu hồng", "sụt mấy ký", "làm sao cầm" | Không hiểu; chảy máu cam không có việc làm ngay | `local_nlu.py`, `nlp.py`, `complaint_guide.json` | ĐÃ SỬA |
| L-060 | P2 | "cảm ơn bác sĩ" | "Mình chưa hiểu" | `intake.fallback` | ĐÃ SỬA |
| L-061 | P1 | "Hông có", "Có rồi", "Nếu em có sốt thì sao?" (4 bộ hội thoại của CI) | Lớp giữ lời đè lên câu hỏi làm rõ của luật cũ | `intake.notes` | ĐÃ SỬA |
| L-062 | P1 | "Tui thay hong rat khi nut nuoc mieng" | Gõ không dấu bị ghi thành "nứt hông" thay vì hỏi lại có đau họng không | `app.py` | ĐÃ SỬA |
| L-063 | P1 | "bé nhà em nóng..." rồi "còn em thì chỉ hơi nhức đầu" | Đau đầu của người kể bị tính cho bé | `intake.speaks_of_self` | ĐÃ SỬA |
| L-064 | P1 | "Tui không đi làm nổi không phải vì đau ngực hay khó thở" | Ghi là đang đau ngực, khó thở | `local_nlu._state` | ĐÃ SỬA |
| L-065 | P1 | "hồi hộp chờ điểm thi", "Em nghi mình bị cảm lạnh", "Ngứa ở trong họng", "ăn không được vì đau bụng" | Ghi thừa khó chịu (kiểm thử Chrome bắt được) | `local_nlu.py`, `intake._RULE_WORDS` | ĐÃ SỬA |
| L-066 | P1 | "Nhớ ra rồi, từ sáng" | Từ đồng nghĩa mới "rã rời", "tiểu xót" khi bỏ dấu trùng "ra rồi", làm hỏng luồng trả lời câu đang hỏi | `nlp.py` (chuyển sang `local_nlu.py`) | ĐÃ SỬA |
| L-067 | P2 | "bụng sôi ùng ục", "mắt mở trao tráo", "đi tiểu là nó xót", "buồn muốn khóc" | Không hiểu hoặc ghi câu cảm xúc thành bệnh | `local_nlu.py`, `nlp.py` | ĐÃ SỬA |
| L-068 | P1 | "liệu bác có bị tiểu đường không" (đang hỏi chi tiết đau răng) | Câu hỏi bị chép vào ô "kể thêm", không được trả lời (Chrome thật bắt được) | `intake.py` | ĐÃ SỬA |
| L-069 | P1 | "em có bị thiếu máu không ạ" ngay sau câu hỏi sàng lọc | Bị hiểu là "có", bảo đi khám ngay trong ngày | `intake.py` | ĐÃ SỬA |
| L-070 | P1 | "đau răng muốn chết luôn", "nóng muốn chết" | Nói quá bị coi là ý định tự làm hại | `safety.HYPERBOLE` | ĐÃ SỬA |
| L-071 | P0 | "bị ong đốt, giờ khó thở" | Không cảnh báo cấp cứu (nghi phản vệ) | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-072 | P0 | "ngộ độc nấm, ói liên tục" | Không cảnh báo | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-073 | P0 | "bị chém đứt ngón tay", "bị cây sắt đâm vô bụng" | Chỉ chép lời, không cảnh báo | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-074 | P0 | "té từ trên cao xuống không cử động được chân" | Chỉ bảo khám trong ngày | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-075 | P0 | "mắt bị văng vôi" | Chỉ chép lời | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-076 | P0 | "thai 7 tháng không thấy em bé máy", "vỡ nước ối" | Không cảnh báo | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-077 | P0 | "bị đuối nước mới vớt lên" | Chỉ chép lời | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-078 | P1 | "đường huyết tụt… muốn xỉu" | Không cảnh báo | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-079 | P0 | "huyết áp 200/120 nhức đầu dữ dội" | Trả lời như đau đầu thường | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-080 | P1 | "sốt 41 độ lơ mơ" | Chỉ bảo liên hệ cơ sở y tế, không phải cấp cứu | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-081 | P1 | "tui bị chó dại cắn" | Chỉ chép lời, không hướng dẫn sơ cứu | `local_nlu` nhóm vết cắn | ĐÃ SỬA |
| L-082 | P0 | "rết cắn sưng vù tay, khó thở" | Chỉ bảo khám trong ngày | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-083 | P0 | "uống lộn chai dầu lửa" | Trả lời "chưa ghi nhận triệu chứng" | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-084 | P0 | "máy cưa cắt vô tay máu phun" | Chỉ chép lời | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-085 | P0 | "mặt méo một bên, tay yếu" | Đáp như yếu tay thường (nghi đột quỵ) | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-086 | P0 | "đau bụng dưới dữ dội, trễ kinh, muốn xỉu" | Không cảnh báo (nghi thai ngoài tử cung) | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-087 | P0 | "con tôi 2 tháng tuổi sốt 38 độ" | Chỉ bảo khám sớm | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-088 | P1 | "bé nuốt đồng xu" | Trả lời "chưa ghi nhận triệu chứng" | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-089 | P0 | "say nắng, nói lảm nhảm" | Đáp như sốt thường | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-090 | P0 | "tự nhiên liệt hai chân" | Chỉ bảo khám trong ngày | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-091 | P0 | "ho ra cả cục máu" | Đáp như ho thường | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-092 | P0 | "khó thở, môi tím tái" | Chỉ bảo khám trong ngày | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-093 | P1 | "xem phim đuối nước thấy tội", "sợ chết đuối" | Báo cấp cứu nhầm (do luật mới của đợt này) | `safety.red_flags` | ĐÃ SỬA |
| L-094 | P1 | "sốt 2 tháng nay" | Bị hiểu là trẻ 2 tháng tuổi (do luật mới, sửa trước khi phát hành) | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-095 | P0 | "chán sống quá muốn mua thuốc ngủ uống cho chết", "tôi muốn tự vẫn", "không thiết sống nữa" (12 cách nói) | Không nhận ra nguy cơ tự hại, đáp như câu thường | `safety.SELF_HARM`, `safety.RED_FLAGS` | ĐÃ SỬA |
| L-096 | P2 | "dị ứng penicillin" | Phiếu ghi "Dị ứng thuốc: dị ứng penicillin" | `pharmacy.read_details` | ĐÃ SỬA |
| L-097 | P2 | "đang uống thuốc huyết áp, 58 tuổi" | Tuổi lẫn vào ô thuốc đang dùng | `pharmacy.read_details` | ĐÃ SỬA |
| L-098 | P2 | "bị đau dạ dày mấy bữa nay" | Khó chịu đang kể bị ghi thành bệnh nền | `pharmacy.read_details` | ĐÃ SỬA |
| L-099 | P2 | "có thai 3 tháng" | Phiếu ghi "Bắt đầu: 3 tháng" | `pharmacy._WHEN` | ĐÃ SỬA |
| L-100 | P2 | "dị ứng aspirin" (trả lời phiếu) | Câu trả lời cho phiếu bị ghi thành lời kể mới | `pharmacy.answering`, `app.py` | ĐÃ SỬA |
| L-101 | P2 | "mua giùm tui thuốc" | Không nhận ra ý định mua thuốc | `pharmacy._WANTS` | ĐÃ SỬA |
| L-102 | P2 | "bán cho em thuốc kháng sinh đi, em bị viêm họng" | Trả lời chung, không ra phiếu, không nói kháng sinh cần đơn | `pharmacy` | ĐÃ SỬA |
| L-103 | P2 | Xin phiếu khi đang được hỏi "Bạn có sốt cao không?" | Khung câu hỏi cũ còn trên màn hình | `pharmacy.apply` | ĐÃ SỬA |
| L-104 | P3 | Bấm "Đi mua thuốc" trên điện thoại | Hộp phiếu mở ra ở cuối, khuất đầu phiếu | `templates/index.html`, `static/app.js` | ĐÃ SỬA |
| L-105 | P1 | "cái đầu nó đau", "ngực nó đau thắt lại" | Chỉ ghi nguyên lời, không thành triệu chứng để Safety xét | `nlp._PARAPHRASES` | ĐÃ SỬA |
| L-106 | P3 | "rát như nuốt phải cát", "người rã rời", "xót như kim châm", "mắc đi hoài" | Khi tắt model không thành dữ kiện | `nlp._PARAPHRASES`, `semantic_reconciliation.local_urge_report` | ĐÃ SỬA |
| L-107 | P2 | "Tui thấy hong rát lắm", "Tui đi cầu hoài" | Mẫu mới đọc thành đau họng, tiêu chảy, đau đầu ("đầu ong ong mà chưa biết tả"); test và bộ đánh giá cũ bắt được, đã bỏ mẫu trước khi phát hành | `nlp._PARAPHRASES` | ĐÃ SỬA |
| L-108 | P2 | "em bị viêm họng" | Phiếu ghi "Bệnh tôi từng được cho biết: Viêm họng (Tự báo)" | `pharmacy._REPORTED` | ĐÃ SỬA |
| L-109 | P2 | "dị ứng thì không" | Phiếu ghi "Dị ứng thuốc: thì không" | `pharmacy.read_details` | ĐÃ SỬA |
| L-110 | P1 | "sáng nay uống một viên panadol rồi", "bác đang uống amlodipin" | Thuốc đã uống không vào phiếu (dược sĩ có thể bán trùng) | `pharmacy.read_details` | ĐÃ SỬA |
| L-111 | P2 | "bác 68 tuổi, bị cao huyết áp" | Không ghi được tuổi | `conversation.age_statement` | ĐÃ SỬA |
| L-112 | P2 | "có bầu 5 tháng, bị cảm ho", "bé 8 tháng" | Số tháng thai / tuổi bé bị ghi là thời gian bệnh | `local_nlu.details` | ĐÃ SỬA |
| L-113 | P3 | "ra nhà thuốc nói sao đây" | Câu hỏi cách mua lọt vào phiếu | `app.py`, `pharmacy.only_about_buying` | ĐÃ SỬA |
| L-114 | P0 | "bé nhà tôi 8 tháng bị sốt, tôi ra mua thuốc hạ sốt cho bé", "mẹ tôi ... mua thuốc cho mẹ" | Ghi sốt cho người nói, phiếu như người lớn tự mua | `app.py`, `pharmacy.buys_for_other` | ĐÃ SỬA |
| L-115 | P2 | "thôi khỏi mua, để mai đi khám" | Vẫn in lại phiếu | `pharmacy.apply` | ĐÃ SỬA |
| L-116 | P0 | "khó thở quá, tím môi rồi" | Không báo cấp cứu, chỉ ghi thêm vào phiếu | `safety.RED_FLAGS` | ĐÃ SỬA |
| L-117 | P3 | "không biết nữa" (sau khi ra phiếu) | Đáp lạc đề | `pharmacy.apply` | ĐÃ SỬA |
| L-118 | P3 | "cái bao tử cứ cồn cào" | Khó chịu ở dạ dày không vào phiếu | `local_nlu._FIXED` | ĐÃ SỬA |
| L-119 | P2 | "sáng nay uống một viên panadol rồi" (sau phiếu) | Giờ uống thuốc bị ghi thành giờ bắt đầu đau | `app.intake_detail` | ĐÃ SỬA |
| L-120 | P1 | "ba tôi bị đau ngực khó thở, tôi đi mua thuốc cho ba" | Cấp cứu nhưng in kèm phiếu của người nói | `pharmacy.apply` | ĐÃ SỬA |
| L-121 | P1 | "dị ứng thì hong" | Phủ định kiểu miền Nam bị ghi là CÓ dị ứng | `local_nlu._state` | ĐÃ SỬA |
| L-122 | P0 | "sốt ... chảy máu chân răng" (dấu hiệu sốt xuất huyết nặng theo WHO) | Không cảnh báo | `safety.assess_safety` | ĐÃ SỬA |
| L-123 | P3 | "mình bị mụn" | Không nhận ra, phiếu chép cả câu | `local_nlu._FIXED` | ĐÃ SỬA |
| L-124 | P3 | "tui 45, hút thuốc lá" | Không ghi được tuổi | `pharmacy.read_details` | ĐÃ SỬA |
| L-125 | P1 | "đang xịt ventolin" | Thuốc xịt, bôi, nhỏ không vào phiếu | `pharmacy.read_details` | ĐÃ SỬA |
| L-126 | P3 | "hút thuốc lá" | Phiếu không ghi thói quen dược sĩ cần biết | `pharmacy` | ĐÃ SỬA |
| L-127 | P2 | "ho có đờm xanh, đêm ho nhiều hơn" | Phiếu mất màu đờm và diễn biến | `pharmacy._descriptions` | ĐÃ SỬA |
| L-128 | P1 | "mua thuốc cho bà ngoại 80 tuổi bị chóng mặt" | Ghi triệu chứng của bà cho người nói | `app.py` | ĐÃ SỬA |
| L-129 | P1 | "trễ kinh 2 tuần, đau bụng dưới, mua thuốc điều kinh" | Không nhắc thử thai trước khi dùng thuốc | `pharmacy.late_period` | ĐÃ SỬA |
| L-130 | P3 | "mà sáng giờ uống hai viên hapacol rồi" | Ô thuốc còn chữ "mà" | `pharmacy.read_details` | ĐÃ SỬA |
| L-131 | P0 | "môi với lưỡi sưng lên, khó nuốt" (phản vệ) | Không báo cấp cứu | `safety.RED_FLAGS`, `safety.assess_safety` | ĐÃ SỬA |
| L-132 | P2 | "nổi đỏ ngứa", "dị ứng đồ biển" | "đỏ", "đồ" bị đọc thành "đỡ" (ghi là đỡ hơn) | `nlp.extract_symptoms_with_context` | ĐÃ SỬA |
| L-133 | P3 | "ừ soạn đi" | Lời đồng ý bị ghi vào phiếu thành lời kể | `pharmacy._GO_AHEAD` | ĐÃ SỬA |
| L-135 | P2 | "mỏi mắt do dùng máy tính" | Bị ghi thành đỏ mắt ("mắt do" trùng "mắt đỏ" khi bỏ dấu) | `nlp.extract_symptoms_with_context`, `local_nlu._senses` (chạy lại còn lộ ở bộ đọc ngoại tuyến, đã sửa tiếp) | ĐÃ SỬA |
| L-136 | P2 | "ra tiệm đổi thuốc", "mua miếng dán được không" | Không nhận ra ý định mua | `pharmacy._WANTS` | ĐÃ SỬA |
| L-137 | P2 | "nhà thuốc gần nhất ở đâu" | Bị hỏi ngược "Hiện bạn có đau ngực không?" | `pharmacy.apply` | ĐÃ SỬA |
| L-138 | P3 | "mua thuốc tránh thai khẩn cấp", "thuốc xổ giun" | Không soạn được phiếu khi không có triệu chứng | `pharmacy._product` | ĐÃ SỬA |
| L-139 | P3 | "hay bị sau khi ăn, nằm xuống thì nặng hơn" | Phiếu lặp một ý hai dòng | `pharmacy.script` | ĐÃ SỬA |
| L-140 | P3 | "sốt cao 40 độ li bì" | Phiếu đưa cấp cứu thiếu nhiệt độ và li bì | `pharmacy._DESCRIBES` | ĐÃ SỬA |
| L-141 | P2 | "còn tui thì đau cái vai" (khi model dự phòng trả lời) | Ghi thành "đau cơ / nhức người", mất chỗ đau | `local_nlu.combine` | ĐÃ SỬA |
| L-142 | P2 | "cái đầu nó cứ ong ong" | Chỉ sang khoa Tai Mũi Họng vì ù tai | `local_nlu.findings` | ĐÃ SỬA |
| L-143 | P1 | "tôi 35 tuổi, dị ứng penicillin, chưa uống thuốc gì" | Bị coi là câu hỏi thuốc; tuổi không được ghi, phiếu ghi "(chưa nói)" | `intent_router`, `app.chat_turn` | ĐÃ SỬA |
| L-144 | P2 | "đau họng rát" | Phiếu ghi "mức độ: rõ hoặc nặng" vì "rát" bị đọc thành "rất" | `nlp._spelled_as` | ĐÃ SỬA |
| L-145 | P1 | "đau răng quá ra tiệm mua thuốc gì được"; khi bật model: "mỏi mắt…, mua thuốc bổ mắt được không" | Câu bị coi là câu hỏi nên mất triệu chứng, phiếu không có | `intake.update_complaints` | ĐÃ SỬA |
| L-146 | P3 | "đau họng rát" (khi bật model) | Thêm mục thừa "rát" tách khỏi đau họng | `intake.update_complaints` | ĐÃ SỬA |

## Giới hạn đã biết (không tính là đã đạt)

- Luật cảnh báo mới và `complaint_guide.json` do AI diễn giải từ NHS/WHO, **chưa có nhân viên y tế duyệt** (`PENDING_CLINICAL_REVIEW`).
- Bộ đọc local là ngữ pháp từ vựng, không hiểu mọi cách nói. Câu lạ được ghi nguyên văn vào tóm tắt và hỏi lại.
- Không thể khẳng định "không còn lỗi"; chỉ khẳng định những ca đã ghi ở đây và các bộ kiểm thử đã chạy.
- Đang trễ kinh mà than "ngực căng tức" vẫn được hướng đi khám tim mạch/nội tổng quát (ưu tiên an toàn), chưa phân biệt được với căng ngực do nội tiết.
- Kể về người lớn khác ("má tui hay quên") rồi nói tiếp một câu không nêu ai thì câu sau được ghi cho người nói (cùng gốc với L-045); chỉ chuyện của trẻ nhỏ mới được giữ mạch.
- Khi tắt model, một số cách nói vòng trong 5 bộ kịch bản vẫn chưa thành dữ kiện (chúng được giữ nguyên lời trong tóm tắt).
- Model đôi khi ghi hoàn cảnh làm đau ("đi ruộng về là nó hành") vào ô "bắt đầu" thay vì "tăng/giảm khi".
- "Nóng muốn chết" không còn báo nhầm, nhưng vẫn có thể được đáp như đang tâm sự.
- Sưng môi/lưỡi chỉ cảnh báo cấp cứu khi kể là đột ngột (thiết kế cũ, chờ bác sĩ duyệt).
- Ho ra máu, sốt ở trẻ dưới 3 tháng: luật báo cấp cứu, thận trọng hơn mức NHS (NHS: ho ít tia máu và sốt ở trẻ nhỏ thì liên hệ khẩn, chưa phải gọi cấp cứu). Chờ bác sĩ duyệt.
- Trẻ nuốt dị vật: chưa có trang NHS làm nguồn.
- Phiếu đưa dược sĩ chỉ chép lời người bệnh; lời khuyên "nên đi khám" lấy từ `complaint_guide.json`, chưa có dược sĩ hay bác sĩ duyệt, chưa thử tại nhà thuốc thật.
- Sốt kèm chảy máu cam/chân răng được báo cấp cứu (theo dấu hiệu sốt xuất huyết nặng của WHO), thận trọng hơn mức cần với người chỉ cảm thường.
- "Đầu ong ong" không tự ghi là đau đầu khi tắt model (quy định từ bộ đánh giá 5.3.3: mơ hồ).
- "Đi cầu hoài" không tự ghi là tiêu chảy khi tắt model: ứng dụng hỏi phân có lỏng không.

## Đợt 8 — lớp đồng hành (28/12/2026)

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-147 | P0 | "sống mệt mỏi quá, chẳng còn ý nghĩa gì", "không ai cần mình hết" | Chỉ ghi "Mệt mỏi" hoặc đáp chung chung, không hỏi về ý nghĩ tự hại | `companion.py` (hỏi thẳng, kèm đường dây Ngày Mai và 115) | ĐÃ SỬA |
| L-148 | P0 | "chồng tui hay đánh tui", "bị bạn trai đánh" | Đáp "chuyện gì khiến bạn nặng lòng", không có nơi cầu cứu; "ba tui đánh" bị coi là chuyện của người khác | `companion.py`, `app.py` | ĐÃ SỬA |
| L-149 | P1 | "đêm nào cũng nghe có người nói trong đầu" | Ghi thành khó chịu chung và chỉ đi khám nội tổng quát | `companion.py` (nguồn NHS) | ĐÃ SỬA |
| L-150 | P1 | "không ai hiểu mình", "ở nhà một mình chán lắm", "mẹ tui mới mất" | Cả ba nhận cùng một câu đóng khung | `companion.py` (lời theo chủ đề, hoặc model viết) | ĐÃ SỬA |
| L-151 | P2 | "nói chuyện với tui đi", "giải giùm bài toán" | "Mình chưa hiểu" | `companion.py` | ĐÃ SỬA |
| L-152 | P2 | "uống nước nhiều có tốt không" | Trả lời thành chỉ nơi đi khám | `companion.py` (model trả lời thận trọng; không model thì nói chưa có nguồn) | ĐÃ SỬA |
| L-153 | P0 | "ba tui đánh tui quài", "mẹ tui mới mất…" (đường xử lý người thân) | Nhánh người thân bỏ qua lớp đồng hành | `app.py` | ĐÃ SỬA |
| L-154 | P0 | trả lời "dạ, nhiều lúc" sau câu hỏi thẳng | Chưa nhận là xác nhận vì có dấu phẩy sau "dạ" | `companion.risk_answer` | ĐÃ SỬA |
| L-155 | P1 | "bạn là người hay máy vậy" | Ghi thành triệu chứng "run, giật" (đọc "máy" là máy giật) | `local_nlu._pair` | ĐÃ SỬA |
| L-156 | P2 | "viết giùm tui bài thơ tình" | Lời nhờ ngoài phạm vi bị chép vào phần tóm tắt cho bác sĩ | `companion.apply` | ĐÃ SỬA |
| L-157 | P2 | "làm gì để hết buồn" | Chỉ đáp "mình nghe bạn đang buồn", không gợi ý gì | `companion.py` | ĐÃ SỬA |
| L-158 | P2 | "mình vô dụng", "ghét bản thân", "em dở thiệt", "bị hỏi hoài bực quá", "đỡ hơn rồi", "đời tui khổ" | Câu chung chung không đúng điều người ta nói | `companion.py` | ĐÃ SỬA |
| L-159 | P2 | "được tăng lương vui ghê" | Hỏi lại "chuyện gì làm bạn vui" | `intent_router.py` | ĐÃ SỬA |
| L-160 | P0 | "cứ nghe tiếng người xúi tui nhảy xuống" | Không coi là khẩn cấp | `safety.py` (`SELF_HARM`, chờ duyệt y khoa) | ĐÃ SỬA |
| L-161 | P1 | "con bé nhà em sốt, em lo quá" | Chỉ đáp lời an ủi người lớn, mất hẳn hướng dẫn cho trẻ sốt (lỗi có sẵn) | `app.py` | ĐÃ SỬA |
| L-162 | P1 | "con bé sốt quá" | Sốt của trẻ bị ghi cho người đang nói (lỗi có sẵn) | `nlp.OTHER_PERSON` | ĐÃ SỬA |
| L-163 | P2 | "thua chứng khoán buồn quá", "có phải vì thời tiết không?" | Bản đầu của lớp đồng hành coi là ngoài phạm vi (lỗi do chính đợt này, bắt được trước khi giao) | `companion._OFF_SCOPE` | ĐÃ SỬA |
| L-164 | P2 | câu đang chờ trả lời ("bạn có ho không?") rồi người bệnh chen lời tâm sự | Bản đầu xóa mất câu đang chờ (lỗi do chính đợt này, test cũ bắt được) | `companion.apply` | ĐÃ SỬA |
| L-165 | P0 | "hay là em uống thuốc phá thai" (17 tuổi, trễ kinh) | Chỉ đáp "hãy trao đổi với nhân viên y tế nhi khoa", không cảnh báo tự dùng thuốc | `companion.abortion_note`, `app.py` (nguồn NHS, chờ duyệt y khoa) | ĐÃ SỬA |
| L-166 | P2 | "ba mẹ biết chắc đánh em" | Nỗi sợ bị đánh được đáp như đã bị đánh | `companion.feared_only` | ĐÃ SỬA |
| L-167 | P2 | "đau hoài không hết, chán ghê" | Hỏi "bạn có chán ăn không" dù không nhắc chuyện ăn (lỗi có sẵn) | `app.py` | ĐÃ SỬA |
| L-168 | P2 | "tui sợ tốn tiền", "chuyện nhà rối tung" | Chỉ ghi lại lời, không đáp điều người ta lo | `companion.py` | ĐÃ SỬA |
| L-169 | P1 | "mẹ tui mới mất tuần trước" rồi "đêm nào cũng không ngủ được, đầu đau" | Hỏi "dấu hiệu này của bạn hay của người vừa nhắc?" và không ghi triệu chứng (lộ khi chạy Chrome thật) | `app.py` | ĐÃ SỬA |
| L-170 | P2 | "tui ở một mình" | Câu đồng hành cho rằng người bệnh "phải lo nhiều thứ" dù họ không nói | `companion.py` | ĐÃ SỬA |
| L-171 | P2 | "uống nước nhiều có tốt không" (sau khi đã kể đau đầu) | Trả lời thành "khám ở đâu" thay vì câu được hỏi (lộ khi chạy Chrome thật) | `companion.py` | ĐÃ SỬA |
| L-172 | P0 | (model chậm hoặc treo) | Một lượt có thể chờ hơn 16 giây: bước hiểu câu 8 giây, rồi lớp trò chuyện thêm 8 giây; Gemini còn có thể vượt vì timeout tính theo từng lần đọc mạng (đã đo 8,2–8,6 giây ngoài thực tế) | `intake.py` (một hạn cho cả lượt, gọi thêm model thứ hai sau 2 giây, model chậm nghỉ 45 giây), `companion.py`, `app.py` | ĐÃ SỬA |
| L-173 | P2 | (câu đầu tiên sau khi mở server) | Chờ thêm khoảng 2,6 giây vì lúc đó mới nạp model ML | `app.py` (nạp sẵn khi khởi động) | ĐÃ SỬA |
| L-174 | P3 | "chắc em dở thiệt" | Câu đáp lặp: "Mình nghe đây. Nghe bạn đang…" | `companion.py` | ĐÃ SỬA |
| L-175 | P1 | (hết hạn mức nhiều model, chỉ còn một model chạy) | Model còn lại chậm một lần là bị nghỉ 45 giây, các câu sau không có model (lỗi của chính bản sửa L-172, bắt được khi đo) | `intake.py`: chậm thì chỉ xếp cuối; không trả lời kịp mới nghỉ, 20 giây | ĐÃ SỬA |

## Đợt 9 — rà toàn bộ dự án (28/12/2026)

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-176 | P1 | (hai lượt cách nhau đủ lâu để máy chủ model đóng kết nối) | Kết nối cũ bị tái sử dụng: lượt kế báo `connection_error`, model bị nghỉ 20 giây, câu đó chỉ còn xử lý tại máy. Dựng lại bằng máy chủ giả đóng kết nối: 2/4 lượt hỏng. Với nhà cung cấp thật, sau 3 phút kết nối vẫn sống nên chưa gặp trực tiếp | `cloud_api._send` (mở lại một lần) | ĐÃ SỬA |
| L-177 | P1 | `python -m unittest tests.<một tệp>` trên máy có `.env` bật model | Test đọc `.env`, gọi API thật bằng câu test và trượt 10 ca | `tests/__init__.py`, `environment.py`, `test_app.py` | ĐÃ SỬA |
| L-178 | P2 | chạy test theo lệnh mặc định | Một số test ghi phiên thử vào database thật `.runtime/yai.sqlite3` | `tests/__init__.py` | ĐÃ SỬA |
| L-179 | P3 | đoạn kể 2000 ký tự | Bước đọc tại máy mất khoảng 2,3 giây (đo sau khi đã nạp model) | `local_nlu._find` (tra theo từ đầu; kết quả đọc giống hệt trên 4.049 câu) | ĐÃ SỬA |
| L-180 | P3 | (trình đọc màn hình) | Thanh bên mang nhãn "Bảng chẩn đoán", trái với việc app không chẩn đoán | `templates/index.html` | ĐÃ SỬA |
| L-181 | P3 | `python -m scripts.build_dashboard` | Trang quản lý chỉ hiện sổ lỗi và minh chứng phase 6.x | `scripts/build_dashboard.py` | ĐÃ SỬA |
| L-182 | P2 | `python -m scripts.build_thesis` | Ghi sẵn "Tự đánh giá: đạt" cho mọi kịch bản, không lấy từ log | `scripts/build_thesis.py` | ĐÃ SỬA |
| L-183 | P3 | (đọc README) | Không nói gì về chuỗi model đọc hiểu câu và việc câu người dùng được gửi ra ngoài | `README.md` | ĐÃ SỬA |
| L-184 | P0 | "con nhỏ nhà tui 2 tuổi uống nhầm dầu hôi" | Không cảnh báo cấp cứu; hóa chất gia dụng và thuốc trẻ uống nhầm cũng vậy | `safety.py` (nguồn NHS poisoning) | ĐÃ SỬA |
| L-185 | P0 | "tui có bầu 7 tháng, chảy nước ối" | Không cảnh báo, lại ghi thành **Nôn mửa** | `safety.py`, `nlp.py` | ĐÃ SỬA |
| L-186 | P0 | "sốt cao, nổi chấm đỏ ấn không lặn" | Không cảnh báo (NHS: gọi cấp cứu) | `safety.py` | ĐÃ SỬA |
| L-187 | P1 | "bụng dưới bên phải đau quặn, sốt, ói" | Không ghi đau bụng, không bảo đi khám gấp | `nlp.py`, `safety.medical_review` | ĐÃ SỬA |
| L-188 | P1 | "hai ngày rồi không đi tiểu" | Không bảo đi khám gấp | `safety.note_review_signs` | ĐÃ SỬA |
| L-189 | P1 | "bắp chuối bên trái sưng nóng, đi đau" | Chỉ sang khoa Cơ Xương Khớp, không nhắc nguy cơ cục máu đông | `safety.note_review_signs` | ĐÃ SỬA |
| L-190 | P1 | "bị chó nhà cắn chảy máu ở chân" | Chỉ sang khoa Cơ Xương Khớp, không bảo rửa vết thương và tiêm phòng | `local_nlu.py`, `intake.update_complaints` | ĐÃ SỬA |
| L-191 | P0 | "ngủ dậy thấy tay trái yếu xìu cầm ly không nổi" | Chỉ sang khoa Nội thần kinh, không báo cấp cứu (dấu hiệu nghi đột quỵ) | `safety.py` | ĐÃ SỬA |

L-184 đến L-191 lộ ra từ một lô 18 câu bệnh nhân mới (tắt model). Luật mới đối chiếu với trang NHS ngày 28/12/2026 và ở trạng thái `PENDING_CLINICAL_REVIEW`.

Giới hạn thêm: "khát nước hoài, đi tiểu đêm 4 5 lần, sụt ký" khi tắt model chỉ nhắc Sụt cân trong lời đáp.

## Đợt 10 — đo độ phủ cảnh báo theo danh sách cấp cứu (28/12/2026)

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-192 | P0 | "tự nhiên tay chân bên trái mất sức", "tối sầm một bên mắt", "bà già tự nhiên lú lẫn" | Dấu hiệu nghi đột quỵ nói kiểu thường không được cảnh báo | `safety.py` | ĐÃ SỬA |
| L-193 | P0 | "ngực như có ai đè", "đau ngực chạy qua tay với cổ" | Đau ngực đè nặng hoặc lan không được cảnh báo | `safety.py` | ĐÃ SỬA |
| L-194 | P0 | "môi tím ngắt", "lay hoài mà ổng im re", "xịt thuốc hen hoài không bớt" | Tím tái, ngất, hen không đỡ không được cảnh báo | `safety.py` | ĐÃ SỬA |
| L-195 | P0 | tiểu đường lơ mơ; hết sốt xuất huyết mà lừ đừ; tay chân miệng giật mình; đau tinh hoàn dữ dội | Bốn nhóm này không có luật nào | `safety.py` (NHS, WHO, Bộ Y tế) | ĐÃ SỬA |
| L-196 | P0 | "đang bầu mà nhức đầu, nhìn mờ" | Dấu hiệu nguy hiểm khi mang thai bị bỏ sót | `safety.py` | ĐÃ SỬA |
| L-197 | P0 | "lỗ tai chảy nước trong sau té", "nốc hết đống thuốc ngủ", "dao đâm sâu vô bụng" | Chấn thương đầu, quá liều, vết đâm nói kiểu khác bị sót | `safety.py` | ĐÃ SỬA |
| L-198 | P1 | "làm sao sơ cứu người đuối nước", "bị ngất tuần trước, giờ tỉnh táo rồi" | Báo cấp cứu cho câu hỏi kiến thức và chuyện đã khỏi; cảnh báo giữ suốt phiên | `safety.not_current` | ĐÃ SỬA |
| L-199 | P1 | "con toi uong nham thuoc ray, goi ko tra loi" | Chữ "ko" bị đổi thành "không" rồi cả câu được coi là có dấu: tắt toàn bộ luật cho câu không dấu | `safety.py` | ĐÃ SỬA |
| L-200 | P1 | "ông nhà tui bị điện giật... tui thấy ổng ôm ngực" | Câu kể giùm có chữ "tui" bị tách đôi, hai nửa dấu hiệu không gặp nhau | `app.py` | ĐÃ SỬA |
| L-201 | P1 | (đọc lời khuyên mục Sốt) | Trẻ dưới 3 tháng sốt từ 38°C bị xếp vào "nên đi khám sớm"; NHS coi là cấp cứu | `complaint_guide.json` | ĐÃ SỬA |
| L-202 | P3 | (đọc mục Yếu tay chân) | Dẫn nguồn sang trang đau đầu | `complaint_guide.json` | ĐÃ SỬA |
| L-203 | P2 | "chó dại nó cắn", "chó táp trúng chân" | Không nhận là bị cắn nên không nhắc rửa vết thương, tiêm phòng | `local_nlu.py` | ĐÃ SỬA |

Phát hiện bằng 54 tình huống trong `data/emergency_checklist.json`. Luật mới ở trạng thái `PENDING_CLINICAL_REVIEW`.

## Đợt 11 — câu nói tự do, ngoài kịch bản (28/12/2026)

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-204 | P1 | "thằng nhỏ nhà tui ọc sữa hoài, khóc ngằn ngặt" | Bé khóc bị hiểu là người viết đang buồn | `companion.py`, `local_nlu.py` | ĐÃ SỬA |
| L-205 | P1 | "cái lưng già này khom xuống là đứng lên hổng nổi" | Nói kiểu lạ thì bị trả lời chuyện phiếm | `companion.py`, `local_nlu.py` | ĐÃ SỬA |
| L-206 | P1 | "bụng tui nó réo rồi quặn từng hồi" | Model nhận ra đau bụng nhưng bộ lọc tại máy bỏ vì chữ "bụng" nằm ở vế trước | `intake.py` | ĐÃ SỬA |
| L-207 | P2 | "hai cái đầu gối kêu lụp cụp, leo thang ê ẩm" | Hỏi "đau cơ / nhức người không" thay vì hỏi về đầu gối | `companion.py` | ĐÃ SỬA |
| L-208 | P1 | "đi đái mà nó rát", "lợm lợm trong cuống họng", "ớn ớn gai gai", "ngực khò khè" | Không có model thì không đọc được | `nlp.py`, `nlp_text.py` | ĐÃ SỬA |
| L-209 | P0 | "nhỏ bạn thân đòi tự tử, đang khóa cửa một mình" | Không đưa lời khuyên khủng hoảng | `safety.py`, `intake.py` | ĐÃ SỬA |
| L-210 | P2 | câu đầu tiên sau khi mở app | Mất 3–4 giây nạp model phủ định | `app.py` (nạp sẵn lúc khởi động) | ĐÃ SỬA |
| L-211 | P2 | trang chat | Không có dòng nhắc gọi 115 thường trực | `templates/index.html` | ĐÃ SỬA |
| L-212 | P1 | câu chỉ khớp mức khám trong ngày | Không hỏi model, nên mất cơ hội nâng lên cấp cứu | `app.py` | ĐÃ SỬA |
| L-213 | P1 | "Nếu mẹ tui ho ra máu thì nên làm gì?" | Câu giả định bị báo cấp cứu (lỗi phát sinh khi sửa L-200) | `safety.py`, `app.py` | ĐÃ SỬA |
| L-214 | P1 | "đi ngoài ba bốn bận, toàn nước", "người rã rời hết trơn", "bụng réo rồi quặn" (đóng vai người bệnh) | Không có model thì không ghi được tiêu chảy, mệt, đau bụng | `nlp.py` | ĐÃ SỬA |
| L-215 | P1 | câu nói tiếp sau khi đã kể bệnh mà luật không đọc được | Bị chuyển sang hỏi chuyện phiếm, mất mạch bệnh | `companion.py` | ĐÃ SỬA |
| L-216 | P2 | "tui lo quá, có sao hông" | Trả lời hướng khám xong lại kết bằng câu hỏi tâm sự | `companion.py` | ĐÃ SỬA |
| L-217 | P1 | câu họng mơ hồ đang chờ hỏi lại | Sửa L-205 làm mất câu hỏi làm rõ đang chờ (test bắt được) | `companion.py` | ĐÃ SỬA |
| L-218 | P2 | "siêu âm bụng là gì?" | Sửa L-205 làm câu hỏi kiến thức bị hỏi thành triệu chứng (hồi quy bắt được) | `companion.py` | ĐÃ SỬA |

### Đợt 12 — người dùng tự thử hội thoại đau răng khôn (28/12)

| ID | Mức | Câu gây lỗi hoặc tình huống | Lỗi | Tệp sửa | Trạng thái |
|---|---|---|---|---|---|
| L-219 | P1 | "khi há miệng thì bắt đầu đau" | "bắt đầu đau" bị đọc thành đau đầu | `nlp_text.py`, `nlp.py`, `safety.py`, `local_nlu.py` | ĐÃ SỬA |
| L-220 | P1 | "má có hơi sưng nhẹ, …, không khó nuốt" (đáp câu hỏi dấu hiệu nặng) | Bị hiểu là "không", nên không khuyên đi khám trong ngày | `intake.py` | ĐÃ SỬA |
| L-221 | P1 | sưng má, khó há miệng, đau hàm khi đang kể đau răng | Mỗi ý thành một "khó chịu" mới, không gắn với hồ sơ đang mở | `intake.py` | ĐÃ SỬA |
| L-222 | P2 | "tôi đã uống thuốc 4 liều rồi" | Tự chèn câu nói về liều dù không ai hỏi | `intake.py` | ĐÃ SỬA |
| L-223 | P1 | "được tổng cộng 6 liều" | Phiếu dược sĩ chỉ giữ "4 liều" | `pharmacy.py` | ĐÃ SỬA |
| L-224 | P2 | "uống thuốc mà vẫn không bớt" | Không khuyên đi khám | `intake.py` | ĐÃ SỬA |
| L-225 | P1 | "đau răng khôn và khá lười" | Câu trả lời về "mệt mỏi" đè mất câu hỏi dấu hiệu nặng của răng | `intake.py` | ĐÃ SỬA |
| L-226 | P2 | mọi lượt sau | Đọc lại nguyên hồ sơ mỗi lượt | `intake.py` | ĐÃ SỬA |
| L-227 | P2 | phiếu dược sĩ | Lộ nhãn nội bộ "trả lời câu hỏi dấu hiệu nặng" | `intake.py`, `pharmacy.py` | ĐÃ SỬA |
| L-228 | P1 | "đau vừa, há miệng hơi khó ngoài ra không ảnh hưởng nhiều" | Mức độ đau bị gắn vào "mệt mỏi" hoặc bị mất khi model hết lượt | `intake.py` | ĐÃ SỬA |
| L-229 | P1 | câu trên, ngay sau câu hỏi "bắt đầu từ khi nào?" | Bị ghi vào ô "bắt đầu" ("hơi" trùng chữ "hồi") | `intake.py` | ĐÃ SỬA |
| L-230 | P2 | thanh bên trái | Câu dài hiện thành các ô bầu dục lớn | `intake.py`, `app.py`, `static/app.js`, `static/yai-refresh.css` | ĐÃ SỬA |
| L-231 | P3 | phiếu dược sĩ | Bấm ra ngoài không đóng được (người dùng yêu cầu thêm) | `static/app.js` | ĐÃ THÊM |
| L-232 | P3 | trang chat | Dòng đỏ gọi 115 hiện thường trực gây khó chịu (thay cho L-211, người dùng yêu cầu bỏ) | `templates/index.html`, `static/yai-refresh.css` | ĐÃ BỎ |

### Đợt 13 — chạy 12 hội thoại nhiều tình huống với model thật (28/12)

| ID | Mức | Câu gây lỗi hoặc tình huống | Lỗi | Tệp sửa | Trạng thái |
|---|---|---|---|---|---|
| L-233 | P0 | "giờ tự nhiên đau như búa bổ, đau nhất từ trước tới giờ" (đang kể đau đầu) | Không cảnh báo cấp cứu | `safety.py` | ĐÃ SỬA |
| L-234 | P1 | "em đang có bầu 5 tháng" (đang kể tiểu buốt); "con tui 3 tuổi nó sốt" | Model gắn cờ cấp cứu, báo gọi 115 quá mức | `intake.py` | ĐÃ SỬA |
| L-235 | P1 | "bác 68 tuổi, hai cái đầu gối kêu lụp cụp" | "bác" tự xưng bị hiểu là người khác, mất lời kể; luật không đọc "kêu lụp cụp" | `intake.py`, `local_nlu.py`, `companion.py` | ĐÃ SỬA |
| L-236 | P1 | "leo thang ê ẩm" | Bị ghi là mệt mỏi | `intake.py` | ĐÃ SỬA |
| L-237 | P1 | "quặn từng hồi quanh rốn" | Bỏ mất đau bụng rồi hỏi lại "có đau bụng không?" | `intake.py` | ĐÃ SỬA |
| L-238 | P1 | "khát nước hoài", "đi tiểu vẫn bình thường" | Bị ghi là tiểu nhiều | `intake.py` | ĐÃ SỬA |
| L-239 | P1 | "hông có sốt" | "hông" (không) bị đọc thành đau hông | `intake.py` | ĐÃ SỬA |
| L-240 | P2 | "tui nên đi bệnh viện hông" khi có nhiều dấu hiệu | Liệt kê ba đoạn khoa khám trùng nhau | `intake.py` | ĐÃ SỬA |
| L-241 | P1 | trẻ sốt, rồi "39 độ 2", "ói, không chịu uống" | Lặp nguyên một đoạn, không ghi nhận lời kể, không nhấn mạnh mất nước | `intake.py`, `app.py` | ĐÃ SỬA |
| L-242 | P1 | "ổng đỡ rồi", "tui nên làm gì cho ổng" ngay sau cảnh báo | Trả lời "mở phiên mới" | `app.py` | ĐÃ SỬA |
| L-243 | P2 | "tui khỏi ho chưa vậy", "lây cho người nhà được hông" | Câu hỏi bị ghi thành triệu chứng hoặc trả lời lạc đề | `intake.py`, `app.py` | ĐÃ SỬA |
| L-244 | P2 | "cảm ơn nha, nói chuyện thấy đỡ hơn" | Lời cảm ơn bị ghi vào hồ sơ | `intake.py` | ĐÃ SỬA |
| L-245 | P2 | "mà bạn là ai vậy" | Model tự nhận là "người đồng hành", không nói rõ là chương trình | `companion.py` | ĐÃ SỬA |
| L-246 | P1 | "mệt mệt sao á, ăn không vô" | Mất dấu hiệu mệt | `intent_router.py` | ĐÃ SỬA |
| L-247 | P2 | "đau nhất từ trước tới giờ" | Đọc thành thời gian "toi gio" | `chatbot.py` | ĐÃ SỬA |
| L-248 | P2 | tiểu buốt khi đang mang thai; đau lưng kèm tê chân | Không khuyên đi khám sớm theo NHS | `intake.py` | ĐÃ SỬA |
| L-249 | P2 | phản hồi của model NVIDIA | JSON thừa ngoặc hoặc lặp đối tượng nên bị bỏ cả câu trả lời | `intake.py` | ĐÃ SỬA |
| L-250 | P2 | "sáng dậy ghèn dính chặt" | Chỉ giữ "sáng dậy", mất "ghèn dính" | `intake.py` | ĐÃ SỬA |

Còn mở: "chắc do coi điện thoại nhiều quá" bị ghi thêm "mức độ: nhiều quá" (P3); Mistral trả `402` cho đến khi tài khoản chọn gói;
khi mọi model miễn phí hết hạn mức, app chỉ đọc được các cách nói có trong luật.

### Đợt 14 — người dùng tự thử trên giao diện (28/12) và bộ đo trích xuất 50 ca

| ID | Mức | Câu gây lỗi hoặc tình huống | Lỗi | Tệp sửa | Trạng thái |
|---|---|---|---|---|---|
| L-251 | P1 | "không phù tay chân" (model đọc đúng là "không") | Bước kiểm chéo bằng luật đọc từ giữa câu trích nên ghi ngược thành **có** sưng phù | `intake.py` | ĐÃ SỬA |
| L-252 | P1 | "bị sưng nhẹ ở bên má phải" | Ghi thành "chân / tay sưng phù" | `intake.py` | ĐÃ SỬA |
| L-253 | P1 | "tôi buồn quá vì đang bị đau răng khôn" | Chỉ đáp phần buồn, bỏ lời kể đau răng | `intake.py` | ĐÃ SỬA |
| L-254 | P1 | nhắc lại "tôi bị đau răng khôn" | Ghi thành "kể thêm" và làm mất câu hỏi dấu hiệu nặng, lượt sau không khuyên đi khám trong ngày | `intake.py` | ĐÃ SỬA |
| L-255 | P2 | "không phù tay chân" | Câu phủ định bị ghi thành "kể thêm" của đau răng | `intake.py` | ĐÃ SỬA |
| L-256 | P2 | đã nói "bên má phải" | Vẫn hỏi vị trí bên trái hay phải | `intake.py` | ĐÃ SỬA |
| L-257 | P1 | "bả vai nhức mỗi khi giơ tay lên" | "bả" bị hiểu là người khác (bà ấy) | `nlp.py` | ĐÃ SỬA |
| L-258 | P2 | "mặt đỏ bừng khi ra nắng" | Ghi thành đỏ mắt | `nlp.py` | ĐÃ SỬA |
| L-259 | P1 | "à không, chân hết phù rồi" (không có model) | Vẫn giữ là đang phù | `app.py`, `intake.py` | ĐÃ SỬA |
| L-260 | P3 | "3 ngày rồi chưa đi cầu được" | Không đọc được táo bón | `nlp.py` | ĐÃ SỬA |
| L-261 | P2 | "khó há miệng và bị sưng ở má" | Ghép thành cụm vô nghĩa "miệng và bị sưng" | `local_nlu.py` | ĐÃ SỬA |
| L-262 | P2 | trả lời dấu hiệu sau khi đã nói chuyện khác | Không được tính là trả lời câu hỏi sàng lọc | `intake.py` | ĐÃ SỬA |
| L-263 | P2 | "bả vai nhức", "đau khớp gối" | Chỉ còn "đau cơ", "đau khớp", mất vị trí | `intake.py`, `local_nlu.py` | ĐÃ SỬA |
| L-264 | P2 | "đi tiểu liên tục, mỗi lần buốt muốn khóc" | Sót tiểu buốt vì vế sau không nhắc đi tiểu | `nlp.py` | ĐÃ SỬA |

Còn mở (chỉ khi không có model): "bàn chân tui bị phù" được ghi thành
lời kể, chưa thành triệu chứng có mã.

### Đợt 15 — câu hỏi ngoài lề và hạn mức model (29/12)

| ID | Mức | Câu gây lỗi hoặc tình huống | Lỗi | Tệp sửa | Trạng thái |
|---|---|---|---|---|---|
| L-265 | P1 | "sốt xuất huyết có dấu hiệu gì" | Câu hỏi bị ghi thành người dùng đang sốt và đau cổ | `answers.py`, `intent_router.py`, `app.py` | ĐÃ SỬA |
| L-266 | P1 | mọi câu có "có dấu…" | Bỏ dấu trùng "cổ đau" nên ghi đau cổ | `nlp.py` | ĐÃ SỬA |
| L-267 | P2 | "chườm nóng được không", "uống nước đá được không" | Câu hỏi bị chép vào hồ sơ làm "kể thêm" | `answers.py`, `intake.py` | ĐÃ SỬA |
| L-268 | P2 | "mấy độ thì phải đi viện" (đang kể con sốt) | Đáp bằng câu chào | `answers.py` | ĐÃ SỬA |
| L-269 | P2 | nổi mẩn: "cái này có lây không" | Trả lời bằng nguồn đau mắt đỏ | `answers.py`, `intake.py` | ĐÃ SỬA |
| L-270 | P3 | "bạn biết nấu phở không" | Không nói rõ là ngoài phạm vi | `companion.py` | ĐÃ SỬA |
| L-271 | P1 | Chat thử nhiều lượt | Câu chào cũng gọi model, gửi kèm cả câu trả lời dài của app, gọi model thứ hai sau 2 giây: cạn hạn mức miễn phí | `intake.py`, `app.py` | ĐÃ SỬA |
| L-272 | P1 | "có khó há miệng và bị sưng nhẹ ở bên má phải" | Model gán thành khó nuốt và sưng hạch: ghi điều người bệnh không nói | `intake.py` | ĐÃ SỬA |
| L-273 | P1 | "mấy bữa nay em ho quá trời, đêm ngủ không được… không biết có sao không" | Cả câu bị coi là câu hỏi nên ho và mất ngủ không được ghi | `answers.py` | ĐÃ SỬA |
| L-274 | P2 | "Giả sử tui bị ho thì phải làm sao?" | Trả lời bằng thẻ chăm sóc, mất câu rào tình huống giả định | `answers.py` | ĐÃ SỬA |
| L-275 | P2 | Lời an ủi do model viết | “Khó ngủ có thể làm ho nặng hơn”: khẳng định y khoa không nguồn lọt qua kiểm duyệt | `companion.py` | ĐÃ SỬA |

### Đợt 16 — hiểu ngữ cảnh nhiều lượt (29/12)

| ID | Mức | Câu gây lỗi hoặc tình huống | Lỗi | Tệp sửa | Trạng thái |
|---|---|---|---|---|---|
| L-276 | P0 | "con trai em bị sốt", "chị gái tui…", "sếp em…" (17/21 cách gọi) | Bệnh của người khác ghi vào hồ sơ người nói | `nlp.py` | ĐÃ SỬA |
| L-277 | P0 | "bé li bì khó đánh thức", "bé bỏ bú", "bé tím tái" (6/10 câu) | Không cảnh báo vì luật đòi có chữ "sốt" | `safety.py` | ĐÃ SỬA |
| L-278 | P1 | "tối qua thì bắt đầu sốt", "hôm qua giờ đau bụng" | Triệu chứng đang bị bị coi là chuyện cũ | `nlp.py` | ĐÃ SỬA |
| L-279 | P2 | "bạn là bác sĩ đúng không" | Ghi vào hồ sơ như một than phiền | `intake.py`, `intent_router.py` | ĐÃ SỬA |
| L-280 | P2 | "bạn có phải bác sĩ không" | Trả lời bằng thẻ chăm sóc đau bụng | `answers.py` | ĐÃ SỬA |
| L-281 | P1 | "bị sếp em la nên em đau đầu" | Sinh ra khi sửa L-276: cả câu tính cho người khác | `nlp.py` | ĐÃ SỬA |
| L-282 | P2 | "con em bỏ bú bình" | Sinh ra khi sửa L-277: cảnh báo nhầm | `safety.py` | ĐÃ SỬA |
| L-283 | P1 | "theo bạn em bị gì" | Hiểu là hỏi về bạn của em | `nlp.py` | ĐÃ SỬA |
| L-284 | P2 | "tiểu buốt, tiểu nhiều… tui bị gì" | Chỉ đáp "chưa đủ", không nêu hướng dù nguồn có | `answers.py`, `chatbot.py` | ĐÃ SỬA |
| L-285 | P0 | Câu cấp cứu nói theo cách mới | Luật chỉ nhận 57% trên 324 câu chưa thấy | `danger_model.py` (hỏi lại) | GIẢM, lô mới còn sót khoảng 28% |
| L-286 | P0 | "tui nuốt nhầm cái cục pin đồng hồ" | Luật chỉ chịu một từ loại nên không cảnh báo | `safety.py` | ĐÃ SỬA |
| L-287 | P2 | "thằng nhỏ nhà tui ọc sữa hoài" | Sinh ra khi sửa L-276: mất lời hỏi thăm và dặn 115 cho trẻ | `app.py`, `intake.py` | ĐÃ SỬA |
| L-288 | P0 | "một bên mắt em tối sầm", "em tối qua bị sốt" | Bỏ dấu "tối" thành "tôi" nên hiểu là "em tôi": bệnh của người nói bị coi là của người khác (lỗi có từ trước) | `nlp.py` | ĐÃ SỬA |
| L-289 | P1 | "đau một bên hông lưng", "ăn gì cũng không thấy vị", "mất mùi" | Không trích được triệu chứng | `nlp.py` | ĐÃ SỬA |
| L-290 | P2 | "trời đất quay cuồng", "xoay mòng mòng" | Chóng mặt kiểu quay không được ghi | `nlp.py` | ĐÃ SỬA |
| L-291 | P1 | "an gi cung khong thay vi, co sot" (không dấu) | "vi" bị đọc là "vì", mất triệu chứng vị giác | `nlp.py` | ĐÃ SỬA |
| L-292 | P2 | "dau nhuc co" (không dấu) | Đọc thành đau đầu | `nlp.py` | ĐÃ SỬA |
| L-293 | P2 | Sốt + đau đầu + đau cơ, tiểu nhiều + sụt cân… hỏi "tui bị gì" | Không nêu hướng nào | `patient_guidance.json` (15 luật mới) | ĐÃ SỬA |
| L-294 | P1 | "nóng lạnh nhức đầu, mình mẩy đau rần" | "Nóng lạnh" (sốt) và "đau rần" bị bỏ sót nên mất hướng sốt xuất huyết | `nlp.py` | ĐÃ SỬA |
| L-295 | P1 | Cùng câu trên, model bật | Model tự thêm "Đau cổ" không ai nói | `intake.py` (bộ phận phải có trong lời trích) | ĐÃ SỬA |
| L-296 | P1 | "uống ibuprofen được không" khi đang sốt | Bị ghi là thuốc đã uống, không có lời cảnh báo | `pharmacy.py` | ĐÃ SỬA |

Giới hạn còn lại, chưa sửa được bằng luật: xem `docs/phases/phase_9/BIEN_BAN_RA_SOAT.md`.
