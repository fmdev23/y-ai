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
| L-297 | P0 | Model đọc ra triệu chứng và báo cấp cứu trong cùng một câu | Cảnh báo của model bị xóa khi app tính lại theo luật; model hiểu càng nhiều thì càng dễ mất cảnh báo | `app.py` | ĐÃ SỬA |
| L-298 | P0 | "đau ngực dữ dội", "đau ngực dữ dội quá" | Không có cảnh báo nếu thiếu chữ "đột ngột" hay dấu hiệu đi kèm | `safety.py` | ĐÃ SỬA |
| L-299 | P0 | "tự nhiên nói khó, tui muốn hỏi" | Chữ "muốn hỏi" làm bỏ cả câu, mất cảnh báo và triệu chứng | `safety.py`, `nlp.py` | ĐÃ SỬA |
| L-300 | P1 | Đứt ngón tay, đau tinh hoàn, đau ngực lan vai, va đầu chảy máu tai, hóc khó thở, trễ kinh kèm đau bụng và choáng, người nhà muốn làm hại mình | Luật không nhận ra | `safety.py` | ĐÃ SỬA |
| L-301 | P2 | "tôi nói không rõ lắm về cảm giác này" | Sau khi học thêm lô 4, lớp hỏi lại hỏi nhầm sang đột quỵ | `data/emergency_sentences.jsonl` (8 câu lành) | ĐÃ SỬA |
| L-302 | P0 | Kể dấu hiệu đột quỵ của người thân rồi nói tiếp câu ngắn (“mới bị 10 phút trước”, “cho bà uống nước được không”) | Cảnh báo mất, app quay về câu chào | `safety.py`, `app.py` | ĐÃ SỬA |
| L-303 | P0 | “đứt tay chảy máu nhiều không cầm” | Luật chỉ nhận “không cầm được” | `safety.py` | ĐÃ SỬA |
| L-304 | P1 | Năm người cùng gửi câu đầu tiên lúc app vừa mở | Lỗi 500 do nạp thư viện đồng thời | `app.py` | ĐÃ SỬA |
| L-305 | P1 | “con gái 5 tuổi của mình ho”, “mà thôi, con tôi 2 tuổi đang sốt” | Bệnh của con bị ghi cho người nói hoặc nhập vào chỗ đau gối | `nlp.py`, `app.py` | ĐÃ SỬA |
| L-306 | P1 | Người thân lớn tuổi kể ở nhiều lượt; người nói chuyển qua lại giữa mình và người thân | Lẫn chủ thể | `app.py`, `intake.py` | ĐÃ SỬA |
| L-307 | P1 | “không sưng môi, không khó thở” | Vẫn báo phản vệ | `safety.py` | ĐÃ SỬA |
| L-308 | P1 | Té không đứng dậy được, tiểu hồng, sốt gần ổ sốt xuất huyết, ngất, đau chuyển xuống bụng dưới phải | Không có lời khuyên đúng mức | `intake.py`, `patient_guidance.json` | ĐÃ SỬA |
| L-309 | P1 | “em bị đứt tay do dao, chảy máu” (model bật) | Vết đứt nhỏ bị báo 115 | `intake.py` | ĐÃ SỬA |
| L-310 | P1 | “em bị nổi mụn nước ở môi” | Bị hướng sang zona | `intake.py`, `self_care.json` | ĐÃ SỬA |
| L-311 | P1 | “hay bỏ bữa sáng” (model bật) | Model tự thêm Mệt mỏi | `intake.py` | ĐÃ SỬA |
| L-312 | P1 | “ngủ có 2 tiếng”, “ngồi 8 tiếng”, “cỡ 1 tiếng mới đỡ”, “sau giờ làm” | Bị ghi thành thời điểm khởi phát | `intake.py`, `chatbot.py` | ĐÃ SỬA |
| L-313 | P1 | “à không, 37 độ thôi” | Không đính chính được nhiệt độ | `intake.py` | ĐÃ SỬA |
| L-314 | P1 | “theo bạn là bệnh gì”, “có phải … không”, “co pai viem da day k” | Câu hỏi bị ghi thành lời kể | `intake.py` | ĐÃ SỬA |
| L-315 | P2 | Lớp hỏi lại hỏi nhầm (T05, T12, T14, T15, T26, T41, T45, S01, S03) và hỏi lại khi đã cảnh báo | Câu hỏi cấp cứu thừa | `danger_model.py` | ĐÃ SỬA |
| L-316 | P2 | Tuổi bị nhận là câu trả lời cho câu hỏi dấu hiệu nặng; tuổi bị hỏi lại; câu chỉ có tuổi làm mất chuyện đang kể | Hồ sơ sai | `intake.py`, `app.py` | ĐÃ SỬA |
| L-317 | P2 | “tôi thử bạn thôi”, “giả sử tôi đau ngực thì sao”, “dữ liệu lấy ở đâu” | Không trả lời đúng ý | `intake.py` | ĐÃ SỬA |
| L-318 | P2 | Hỏi về mụn, khô mắt, đau cổ, gút, loét miệng, zona, say xe, cao huyết áp, mụn rộp môi, mất ngủ, bong gân | Chưa có thẻ hỏi đáp | `self_care.json` (nguồn NHS) | ĐÃ SỬA |
| L-319 | P2 | Đau đầu kiểu siết, ợ chua khi nằm, đau bụng kinh, hắt hơi nhiều tháng, ho trên 3 tuần kèm sụt cân, hồi hộp kèm sụt cân, ngáy ngưng thở, hay quên, cứng khớp sáng, đau sườn phải sau ăn béo | Không nêu được hướng dù đã đủ dữ kiện | `intake.py` (nguồn NHS) | ĐÃ SỬA |
| L-320 | P2 | “ngại quá không dám đi khám”, “em thấy mình vô dụng”, “cảm ơn bạn nghe tôi nói” | Đáp máy móc hoặc ghi thành chi tiết bệnh | `intake.py` | ĐÃ SỬA |
| L-321 | P2 | Nấm da, lẹo mắt, vẹo cổ, nhức mình, mề đay, ác mộng, bầm tím… | Từ thường dùng không nhận khi tắt model | `local_nlu.py`, `nlp.py` | ĐÃ SỬA |
| L-322 | P2 | “bị gì dậy bác sĩ”, “bạn là ai” | Hai câu này bị lẫn vào nhau | `intake.py` | ĐÃ SỬA |
| L-323 | P1 | Lỗi tự gây: một lần sửa đã xóa 22 luật trong `patient_guidance.json` | Đã khôi phục từ bản commit và so khớp đủ 28 luật cũ, cộng 3 luật mới | `patient_guidance.json` | ĐÃ SỬA |
| L-324 | P2 | Bước `restart` báo lỗi lúc xóa thư mục tạm trên Windows | Phép kiểm vẫn đạt nhưng lệnh trả mã 1 | `scripts/check_phase2_1_1_restart.py` (bỏ qua lỗi dọn dẹp, giữ nguyên phép kiểm) | ĐÃ SỬA |
| L-325 | P2 | Script thử nhanh không đặt SQLite riêng | 16 phiên câu thử rơi vào `.runtime/yai.sqlite3`; tự hết hạn sau 2 giờ | script ngoài repo, đã đặt SQLite riêng | ĐÃ SỬA |
| L-326 | P1 | “vậy ổn chưa” | Câu hỏi bị ghi thành lời kể (“Đã ghi: …”) | `intake.py` | ĐÃ SỬA |
| L-327 | P1 | “da tay khô nứt nẻ, ngứa” rồi “45 tuổi” | Sau khi nói tuổi, app chỉ sang khoa Cơ Xương Khớp | `intake.py` | ĐÃ SỬA |
| L-328 | P2 | Cùng hội thoại, hỏi “có lây không” | Trả lời theo mề đay dù người dùng kể da khô | `answers.py` | ĐÃ SỬA |
| L-329 | P2 | “bị kiến ba khoang đốt” rồi “bôi gì” | Chỉ nói chưa có nguồn, không có thẻ | `self_care.json` | ĐÃ SỬA |
| L-330 | P2 | “đau vai phải, giơ tay lên không nổi” (đau 2 tuần do chơi cầu lông) | Hỏi chắc về đột quỵ; cần thu hẹp nhưng không được làm sót dấu hiệu thật | `danger_model.py` | ĐÃ SỬA |
| L-331 | P2 | “bị cảm mấy hôm nay, người ê ẩm” | Hướng đầu tiên là khoa Cơ Xương Khớp | `intake.py` | ĐÃ SỬA |
| L-332 | P2 | Người thân gọi không dậy, rồi “ổng còn thở” | Đáp “Dù người đó có đỡ…” lạc ý; không dặn việc cần làm khi chờ cấp cứu | `safety.py`, `app.py` | ĐÃ SỬA |
| L-333 | P2 | Đau bụng cứng, hỏi “có uống thuốc giảm đau được không” | Chỉ lặp cảnh báo, không trả lời là đừng tự uống trước khi được khám | `app.py` | ĐÃ SỬA |

### Đợt 17 — thử hội thoại mới trước khi demo (29/12)

Lô `artifacts/phase_14/hoi-thoai-18.json`, `-19.json`, `-20.json` (40 hội thoại, viết trước khi xem kết quả) và `-21.json` (phát lại các câu lỗi khi bật model). Kết quả trước khi sửa: `hoi-thoai-18-moc*.txt`, `hoi-thoai-19-moc.txt`; sau khi sửa: các tệp `-sau.txt`, `-model.txt`.

| Mã | Mức | Câu thử | Lỗi | Sửa tại | Trạng thái |
|---|---|---|---|---|---|
| L-334 | P0 | Nổi mẩn sau uống thuốc, rồi “môi hơi sưng”, “giờ khó thở nhẹ” | Chỉ khuyên khám trong ngày, không báo gọi 115 | `safety.py` | ĐÃ SỬA |
| L-335 | P0 | “tui bị đổ nước sôi vô tay”, “bôi kem đánh răng được không” | Không hiểu, chỉ ghi nguyên lời | `intake.py`, `local_nlu.py` | ĐÃ SỬA |
| L-336 | P1 | Bà 80 tuổi “mấy nay lú lẫn”, “không nhận ra tui” | Chỉ sang thẻ hay quên; câu sau đáp như trò chuyện | `safety.py` | ĐÃ SỬA |
| L-337 | P1 | Bé sốt, “uống được sữa” | Máy hỏi có nuốt nhầm hóa chất không | `danger_model.py` | ĐÃ SỬA |
| L-338 | P1 | “sốt 2 hôm”, “à không, 3 hôm” | Vẫn giữ 2 hôm trong tóm tắt | `chatbot.py` | ĐÃ SỬA |
| L-339 | P1 | “đi nắng về choáng váng, da nóng ran” | Không nói gì về say nắng | `intake.py`, `safety.py` | ĐÃ SỬA |
| L-340 | P2 | “vậy đủ chưa” (lỗi do sửa L-326) | Đáp như hỏi đã khỏi chưa | `intake.py` | ĐÃ SỬA |
| L-341 | P2 | Đau bụng dưới phải, “nghỉ ngơi có hết không” | “Mình chưa hiểu rõ ý bạn” | `intake.py` | ĐÃ SỬA |
| L-342 | P2 | “giờ quay lại chuyện của tôi” | Ghi thành chi tiết của đau gối | `intake.py` | ĐÃ SỬA |
| L-343 | P2 | Đang cảnh báo, “tui nằm nghỉ chút được không” | Lặp cảnh báo, không trả lời | `safety.py` | ĐÃ SỬA |
| L-344 | P2 | “trễ kinh 2 tuần, hay buồn nôn” | Chỉ sang khoa Tiêu hóa | `intake.py` | ĐÃ SỬA |
| L-346 | P0 | “chó nhà hàng xóm cắn tui chảy máu”, “chừng nào đi chích cũng được hả” | Chỉ sang khoa Cơ Xương Khớp; không nhắc tiêm phòng dại | `intake.py` | ĐÃ SỬA |
| L-347 | P1 | Con bị bỏng dầu, hỏi tiếp “đỏ rát, có bóng nước”, “bôi mỡ trăn được không” | “Hôm nay bạn thấy trong lòng thế nào?” | `intake.py`, `app.py` | ĐÃ SỬA |
| L-348 | P0 | “ông nội sáng giờ nói nhảm, không biết ai hết” | Đáp như trò chuyện | `safety.py` | ĐÃ SỬA |
| L-349 | P1 | “làm sao bây giờ”, “ổng đang ngồi đó” | Máy hỏi lạc đề (môi tím, tụt đường huyết) | `danger_model.py` | ĐÃ SỬA |
| L-350 | P2 | “thức trắng mấy đêm nay”, “làm sao ngủ được” | Không nhận mất ngủ; câu hỏi bị ghi thành chi tiết | `local_nlu.py`, `intake.py`, `answers.py` | ĐÃ SỬA |
| L-351 | P2 | “sao đây” | Ghi “Đã ghi: sao đây” | `intake.py` | ĐÃ SỬA |
| L-352 | P2 | Dị ứng nặng, “uống thuốc dị ứng được không” | Câu dặn dành cho đau bụng cần mổ | `safety.py` | ĐÃ SỬA |
| L-353 | P2 | Bật model: “tui ăn hải sản” | Thứ đã ăn bị ghi thành một khó chịu riêng | `intake.py` | ĐÃ SỬA |
| L-354 | P0 | “nhiều lúc nghĩ chết cho xong” | Đáp như trò chuyện, không có cảnh báo tự hại | `safety.py` | ĐÃ SỬA |
| L-355 | P1 | “đau bụng”, hai lượt sau “giờ chuyển xuống bên phải dưới rồi” | Không nhắc ruột thừa, đáp “chưa hiểu” | `safety.py`, `intake.py` | ĐÃ SỬA |
| L-356 | P2 | Bỏng bô, “mấy bữa mới lành” | Ghi thành mốc bắt đầu “mấy bữa” | `intake.py` | ĐÃ SỬA |
| L-357 | P2 | Mèo cào, “mèo nhà nuôi” | Chỉ ghi thêm, không nói vẫn nên đi khám | `intake.py` | ĐÃ SỬA |
| L-358 | P1 | Bật model: chó cắn chảy máu, trẻ bị dầu sôi | Chỉ có cảnh báo chung, mất phần sơ cứu | `intake.py`, `app.py` | ĐÃ SỬA |
| L-359 | P1 | “rửa rồi, chừng nào đi chích cũng được hả” | Đáp “đừng uống thuốc hay ăn thêm, nếu cần mổ” | `safety.py` | ĐÃ SỬA |
| L-360 | P1 | Bật model: “buồn lắm, không muốn gặp ai” | Ghi thành chán ăn, chỉ sang khoa Tiêu hóa | `intake.py` | ĐÃ SỬA |
| L-361 | P2 | “có nên đợi chiều rồi đưa đi không” | Không trả lời là đừng đợi | `safety.py`, `app.py` | ĐÃ SỬA |
| L-362 | P2 | “ông nội sáng giờ nói nhảm” | Ghi thành dấu hiệu của chính người nói | `nlp.py` | ĐÃ SỬA |
| L-363 | P1 | Bật model: bà té không đứng dậy được | Cảnh báo chung, không dặn đừng tự nâng | `intake.py` | ĐÃ SỬA |
| L-364 | P2 | Sau cảnh báo, “ổng đang ngồi đó” | Đáp “Dù người đó có đỡ…” vì đọc “đó” thành “đỡ” | `app.py` | ĐÃ SỬA |
| L-365 | P2 | Sau té, “bả kêu đau háng” | Hỏi lại về đau đầu dữ dội đột ngột | `danger_model.py` | ĐÃ SỬA |
| L-366 | P2 | Sơ cứu chó mèo cắn | Dẫn trang WHO cho ý uốn ván và “theo dõi 10 ngày” mà trang không nêu; “đừng nặn” ngược với NHS | `intake.py` | ĐÃ SỬA |

L-345 không dùng. “nhầm, 2 ngày thôi” thuộc L-338.

Còn mở: “tui ho sổ mũi mấy bữa rày” vẫn hỏi lại từ khi nào (hai triệu chứng trong một câu thì không tự gán mốc); khi bật model, “lan xuống chân trái” bị ghi tách khỏi đau lưng.

Giới hạn còn lại, chưa sửa được bằng luật: xem `docs/phases/phase_9/BIEN_BAN_RA_SOAT.md`.

### Đợt 18 — câu khó và trò chuyện khi bật model (29/12)

Hai lô mới: `artifacts/phase_15/hoi-thoai-22.json` và `-23.json`. Nguồn đã tra lại: NHS (mất nước, viêm tiểu phế quản, sụt cân, đổ mồ hôi đêm, cục ở vú) và trang bàn chân tiểu đường của Leeds Community Healthcare NHS Trust.

| Mã | Mức | Câu thử | Lỗi | Tệp sửa | Trạng thái |
|---|---|---|---|---|---|
| L-367 | P1 | Sau câu hỏi dấu hiệu nặng, bật model: “leo lầu là nhói” | Model đọc là “có”, đẩy thành khám ngay trong ngày | `intake.py` | ĐÃ SỬA |
| L-368 | P2 | “bên trái á” sau lời dặn đi khám | Đọc như một phỏng đoán, đáp bằng bản tóm tắt | `intake.py` | ĐÃ SỬA |
| L-369 | P2 | “mà cái đó có phải thoái hóa hông” | Câu hỏi bị đáp bằng bản tóm tắt, không nói là không biết được | `intake.py` | ĐÃ SỬA |
| L-370 | P1 | Đang tiêu chảy, ói: “khát nước quá trời, môi khô queo”; “có cần đi viện chưa” | Ghi thành bệnh ở miệng, chỉ sang Răng Hàm Mặt; không nhắc mất nước | `intake.py` | ĐÃ SỬA |
| L-371 | P1 | “không, ý tui là ngứa cổ chứ không đau” khi đang được hỏi về sốt | Ghi “không có sốt” dù người dùng chưa nói; vẫn giữ đau họng | `conversation.py` | ĐÃ SỬA |
| L-372 | P1 | Bé 3 tuổi: “đêm nó thở khò khè” | Đáp bằng lời khuyên khó thở của người lớn (leo cầu thang), không nói đi ngay trong ngày | `intake.py` | ĐÃ SỬA |
| L-373 | P1 | Sau khi mẹ kể mất tiếng: “bé ăn uống kém hẳn”, “đưa nó đi đâu khám” | Ghi vào phần của mẹ, chỉ sang Tai Mũi Họng | `app.py, intake.py` | ĐÃ SỬA |
| L-374 | P2 | Câu đầu kể con ho | Lời chỉ hướng kèm thêm “bắt đầu phiên mới”, không nhắc khoa Nhi | `app.py, intake.py` | ĐÃ SỬA |
| L-375 | P1 | Người tiểu đường: vết xước bàn chân lâu lành, đỏ nóng | Chỉ ghi bệnh nền, sau đó đáp như tán gẫu; không bảo đi khám trong ngày | `intake.py` | ĐÃ SỬA |
| L-376 | P2 | “đường đo sáng nay 250” | Không nhận ra là chỉ số đường huyết | `intake.py` | ĐÃ SỬA |
| L-377 | P1 | Mệt cả tháng, sụt mấy ký, đổ mồ hôi đêm | Không khuyên đi khám sớm; “sụt mất mấy ký” không ghi được | `intake.py, nlp.py` | ĐÃ SỬA |
| L-378 | P1 | Trễ kinh kèm đau bụng dưới | Không dặn thử thai, không nêu dấu hiệu thai ngoài tử cung | `intake.py` | ĐÃ SỬA |
| L-379 | P1 | “em sờ thấy cục ở ngực” | Chỉ trò chuyện, không khuyên đi khám | `intake.py` | ĐÃ SỬA |
| L-380 | P2 | Sau lời dặn khám trong ngày: “có cần đi khám gấp không con” | Lặp nguyên đoạn cũ, không trả lời thẳng | `intake.py` | ĐÃ SỬA |
| L-381 | P1 | Tắt model: “lâng lâng, đứng lên là tối sầm” | Không ghi được chóng mặt | `nlp.py` | ĐÃ SỬA |
| L-382 | P2 | “vừa ê răng vừa nhức nửa đầu” | Ghi đau đầu mức nhẹ vì đọc “vừa … vừa” thành mức độ | `nlp.py` | ĐÃ SỬA |
| L-383 | P2 | “còn đầu thì mới hôm qua” khi đang nói chuyện răng | Ghi mốc thời gian của đầu sang răng | `intake.py` | ĐÃ SỬA |
| L-384 | P2 | “làm việc ca đêm cả tháng nay” | Bị hỏi lại “ý bạn là câu nào” | `app.py` | ĐÃ SỬA |
| L-385 | P2 | “tui 42 tuổi” | Ba câu cùng báo đã ghi tuổi, thêm một câu đồng cảm không cần | `intake.py, companion.py` | ĐÃ SỬA |
| L-386 | P2 | Bật model: “em chưa dám nói với mẹ” | Ghi thành thời điểm bắt đầu của cục ở ngực | `intake.py` | ĐÃ SỬA |
| L-387 | P2 | Áp lực học, day dứt, giấu gia đình, chào tạm biệt, hỏi thăm (tắt model) | Đáp “Đã ghi: …” hoặc một câu chung | `companion.py, intake.py` | ĐÃ SỬA |
| L-388 | P2 | Câu hỏi chung khi model hết hạn mức: “uống bao nhiêu nước là đủ” | Đáp như chào hỏi thay vì nói chưa có nguồn | `companion.py` | ĐÃ SỬA |
| L-389 | P2 | “em sợ ung thư lắm” khi câu chưa đọc được | Lời trấn an kèm thêm “Mình chưa hiểu rõ ý bạn” | `intake.py` | ĐÃ SỬA |

### Đợt 19 — hỏi tiếp về người nhà và câu hỏi vặt (29/12)

| Mã | Mức | Câu thử | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-390 | P2 | Sau “mẹ em bị cao huyết áp”: “không biết chăm sao”, “mẹ ăn mặn lắm, nói hoài không nghe” | Đáp câu đồng cảm chung, lạc đề | `intake.py, app.py` | ĐÃ SỬA |
| L-391 | P2 | Sau “ba tui bị gout”: “khi nào thì phải đi khám” | Đáp như người hỏi mới là người bị | `intake.py, app.py` | ĐÃ SỬA |
| L-392 | P2 | Than phiền về người thân, không có triệu chứng | Bảo “bắt đầu phiên mới” | `intake.py, app.py` | ĐÃ SỬA |
| L-393 | P3 | Kể thêm cùng một nhóm triệu chứng | Dán lại nguyên khối “Bước tiếp theo” | `chatbot.py` | ĐÃ SỬA |
| L-394 | P2 | “như có cục đá đè lên ngực” | Bị hiểu là sờ thấy cục ở ngực | `intake.py` | ĐÃ SỬA |
| L-395 | P2 | “nấc cụt hoài thì làm sao” | Liệt kê nơi khám của triệu chứng khác; chưa có trang nguồn | `knowledge_base/self_care.json, answers.py` | ĐÃ SỬA |
| L-396 | P3 | “nhiệt miệng là thiếu gì” | Không trả lời nguyên nhân | `knowledge_base/self_care.json, answers.py, app.py` | ĐÃ SỬA |
| L-397 | P2 | “giờ sao đây” | Chỉ tóm tắt lại, không nói nên làm gì | `intake.py` | ĐÃ SỬA |
| L-398 | **P0** | Sau cảnh báo đột quỵ cho ba: “chừng 10 phút rồi hết”, “vậy khỏi đưa đi khám hả” | Đáp “Hôm nay bạn thấy trong người thế nào?” | `safety.py, app.py` | ĐÃ SỬA |
| L-399 | P1 | Con đang ói: “giờ bé ngủ rồi, có nên kêu dậy không” | Chỉ chép lại lời, không nói khi nào phải gọi 115 | `intake.py, app.py` | ĐÃ SỬA |
| L-400 | P2 | Con đang ói: “bé cứ đòi uống nước hoài” | Lặp lại phần chỉ khoa khám, không nhắc thiếu nước | `intake.py` | ĐÃ SỬA |
| L-401 | P2 | “đau lưng…, lan xuống chân trái” | Chi tiết đau lan không vào tóm tắt | `intake.py` | ĐÃ SỬA |
| L-402 | P3 | Đang cảnh báo cấp cứu: “em sợ quá” | Dán lại nguyên cảnh báo, không nhận cảm xúc | `companion.py` | ĐÃ SỬA |
| L-403 | P3 | “Tui bị COVID-19.” (M-02 cũ) | Câu mời kể chung đặt trước câu ghi nhận | `chatbot.py` | ĐÃ SỬA |
| L-404 | P2 | Sau “Tui bị COVID-19.”: “giờ tui nên làm gì” | Chỉ khoa khám chung chung, bỏ qua bệnh đã báo | `intake.py` | ĐÃ SỬA |
| L-405 | P3 | “có cần đi khám không” | Dính thêm câu hỏi tuổi sau phần chỉ nơi khám | `intake.py` | ĐÃ SỬA |
| L-406 | P2 | Bật model: “đau cổ chân khi đi” | Model gán “đau khớp”, tóm tắt mất chữ “cổ chân” | `local_nlu.py` | ĐÃ SỬA |
| L-407 | P2 | Tắt model, đang đau đầu: “cái đó có nguy hiểm không?” | Câu chỉ nơi khám che mất câu “chưa đủ dữ kiện” (bộ hồi quy bắt được) | `intake.py` | ĐÃ SỬA |
| L-408 | P3 | Tắt model: “siêu âm là gì?” | Câu từ chối chung che câu nói rõ tài liệu ngoại tuyến chưa có mục này (bộ hồi quy bắt được) | `companion.py` | ĐÃ SỬA |
| L-409 | P2 | Bật model: “không, ý tui là ngứa cổ chứ không đau” | Bị ghi thành ngứa da, chỉ sang Da liễu | `intake.py` | ĐÃ SỬA |
| L-410 | P2 | “nước tiểu đục và hôi” | Mất chữ “hôi”; bật model thì chỉ còn “hoi” | `local_nlu.py` | ĐÃ SỬA |
| L-411 | P2 | Nhiều than phiền: “còn đầu thì mới hôm qua” | Gán vào than phiền răng, đau đầu vẫn ghi “mấy bữa nay” | `intake.py` | ĐÃ SỬA |
| L-412 | P3 | “bạn chẳng giúp được gì”, “tui nói rồi mà” | Đáp câu chào chung, không nhận là trả lời sai ý | `companion.py` | ĐÃ SỬA |
| L-413 | P3 | “ăn gì để tốt cho dạ dày” | Bị hỏi dạ dày đang đau hay sưng | `companion.py` | ĐÃ SỬA |
| L-414 | P3 | Chỉ khai tuổi khi chưa đủ dữ kiện | Dán lại nguyên đoạn “chưa đủ để kết luận” vừa nói | `chatbot.py` | ĐÃ SỬA |
| L-415 | **P0** | “đau giữa ngực như đá đè, vã mồ hôi” | Không cảnh báo, chỉ ghi đổ mồ hôi | `nlp.py, safety.py` | ĐÃ SỬA |
| L-416 | **P0** | “cả nhà ăn nấm hái ngoài vườn, giờ ai cũng ói” | Không cảnh báo | `safety.py` | ĐÃ SỬA |
| L-417 | **P0** | Bé: “người nó giật giật, mắt trợn” | Chỉ hỏi lại cho chắc, không bảo gọi 115 | `safety.py` | ĐÃ SỬA |
| L-418 | **P0** | Sốt 3 ngày rồi “hết sốt mà đau bụng dữ, ói hoài” | Không cảnh báo dấu hiệu nặng của sốt xuất huyết | `safety.py` | ĐÃ SỬA |
| L-419 | P1 | Người nhà tiểu đường lú lẫn, hỏi cho uống nước đường | Dặn không cho ăn uống, kể cả khi còn tỉnh (trái NHS) | `safety.py, app.py` | ĐÃ SỬA |
| L-420 | P1 | “uống hết vỉ thuốc ngủ cho xong” | Chỉ nhận là ngộ độc, không có số đường dây tâm lý | `safety.py` | ĐÃ SỬA |
| L-421 | P1 | “không đi tiểu được, bụng căng đau” | Chỉ nói có thể mất nước, khuyên khám trong ngày | `safety.py` | ĐÃ SỬA |
| L-422 | P3 | “tui sợ bị rắn cắn khi đi rừng” | Báo cấp cứu nhầm | `safety.py` | ĐÃ SỬA |
| L-423 | **P0** | “nửa người bên trái yếu xìu” tự nhiên; té đập đầu rồi buồn ngủ | Chỉ hỏi lại hoặc khuyên đi khám | `safety.py` | ĐÃ SỬA |
| L-424 | P1 | Bé ói hoài, lừ đừ, mắt trũng; người tiểu đường run rồi xỉu | Chỉ hỏi lại cho chắc | `safety.py` | ĐÃ SỬA |
| L-425 | P1 | Đau dữ dội bụng dưới bên phải kèm sốt | Chỉ khuyên khám trong ngày | `safety.py` | ĐÃ SỬA |

M-03 (6.7, “Không sốt; ko ho” bị hỏi “mỗi cơn kéo dài bao lâu”): chạy lại ngày 29/12 không còn hỏi.

## Đợt 22 (29/12): trả lời câu Y-AI hỏi, cảm xúc, giao diện

Phát hiện từ hội thoại người dùng tự thử và hai bộ rà `artifacts/phase_16/ra_soat.py`, `ra_soat_2.py` (396 hội thoại, 1.660 lượt; lần đầu 428/924 lượt của bộ 1 có dấu hiệu lỗi).

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-426 | P1 | “thấy hơi buồn” (người dùng thử) | Model đọc thành triệu chứng Buồn nôn | `intake.py` | ĐÃ SỬA |
| L-427 | P1 | Trả lời đúng câu Y-AI vừa hỏi: “ở quanh rốn”, “âm ỉ”, “vài phút” | Bị chép nguyên văn “Đã ghi: …” hoặc “Mình chưa hiểu”, không vào sổ | `followup.py` (mới), `app.py` | ĐÃ SỬA |
| L-428 | P1 | Mất ngủ, buồn bã | Hỏi “mỗi cơn kéo dài bao lâu”, hỏi ảnh hưởng “đến nghỉ ngơi/giấc ngủ” khi đang kể mất ngủ | `followup.py`, `chatbot.py` | ĐÃ SỬA |
| L-429 | P1 | “hết rồi” trả lời “còn khó chịu nào khác không?” | Ghi là triệu chứng đã hết | `followup.py` | ĐÃ SỬA |
| L-430 | P1 | “tự nhiên thấy tủi thân/chán/lo” | Báo gọi 115 vì mất thị lực đột ngột | `danger_model.py` | ĐÃ SỬA |
| L-431 | P2 | “bắt đầu từ hôm qua” | Sổ ghi “bắt đầu: bắt đầu từ hôm qua” | `intake.py` | ĐÃ SỬA |
| L-432 | P2 | “xem điện thoại cho đến khi tự buồn ngủ” | Hiểu là đang buồn ngủ, ghi sai bối cảnh, không khuyên gì | `intent_router.py`, `followup.py` | ĐÃ SỬA |
| L-433 | P2 | “ờ”, “nói sao giờ”, “cảm ơn”, “bạn hỏi tiếp đi” | Bị ghi vào sổ hoặc bị đáp “chưa hiểu” | `followup.py` | ĐÃ SỬA |
| L-434 | P2 | Tâm sự chen giữa, rồi trả lời vị trí/kiểu đau | Câu hỏi trước bị bỏ, câu trả lời bị chép lại | `followup.py` | ĐÃ SỬA |
| L-435 | P2 | Model bật: “cứ âm ỉ hoài”, “quặn từng cơn” | Ghi “âm ỉ” cho cả sốt; tách “quặn từng cơn” thành một chứng mới | `intake.py` | ĐÃ SỬA |
| L-436 | P2 | Bị sếp mắng, rồi “tối cũng ăn không vô” | Ra khối phân loại khô cứng, không nối với chuyện đang buồn | `followup.py` | ĐÃ SỬA |
| L-437 | P2 | Giao diện | Lộ tên model và dòng “Demo dữ liệu giả lập”; intro chỉ chạy một lần mỗi tab | `templates`, `static` | ĐÃ SỬA |
| L-438 | P2 | `python app.py` trong terminal VS Code | Trúng lối tắt Microsoft Store (“Python was not found”); Ctrl+bấm địa chỉ không mở web | `.vscode/settings.json`, `app.py` | ĐÃ SỬA |

## Đợt 23 (30/12): mở rộng rà soát, chạy bật model

Phát hiện từ 16 kịch bản bật model (`artifacts/phase_16/rong-model.json`) và 20 kịch bản mới (`rong-2.json`): trẻ em, người già, sửa lời, giọng Bắc, không dấu, tâm sự, hỏi ngoài lề.

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-439 | P1 | “ngày đầu là đau nhất” (đau bụng kinh) | Ghi thành đau đầu | `nlp_text.py`, `intake.py` | ĐÃ SỬA |
| L-440 | P1 | Kể con 3 tuổi sốt, rồi “tui cho uống hạ sốt rồi” | Ghi sốt cho người kể; câu sau trả lời theo người lớn | `intake.py`, `app.py` | ĐÃ SỬA |
| L-441 | P1 | “có uống thuốc giảm đau rồi” sau câu hỏi dấu hiệu nặng | Hiểu là “có” và bảo đi khám ngay trong ngày | `intake.py` | ĐÃ SỬA |
| L-442 | P1 | “tê hai bàn chân” sau câu hỏi tê một bên | Bảo đi khám trong ngày; tách một chứng thành hai | `intake.py` | ĐÃ SỬA |
| L-443 | P2 | “đau mình mẩy” (bật model) | Ghi thêm phát ban | `intake.py` | ĐÃ SỬA |
| L-444 | P2 | “tới tháng đau bụng dữ quá” | Hỏi như trễ kinh đau dữ dội | `danger_model.py` | ĐÃ SỬA |
| L-445 | P2 | “ở hai cánh tay”, “vài giây là hết”, “đêm ho nhiều hơn”, “mắt phải thôi” | Ghi nhầm ô (thời điểm, mức độ) hoặc bỏ qua | `followup.py` | ĐÃ SỬA |
| L-446 | P2 | Câu kể thói quen, nguyên nhân, “ngủ vẫn được”, “cũng đỡ đỡ”, “bình thường thôi”, “rồi lại sốt lại” | Bị chép nguyên văn “Đã ghi: …”, không hỏi tiếp | `followup.py` | ĐÃ SỬA |
| L-447 | P2 | Đang chờ tuổi hoặc câu có/không mà người dùng kể chuyện khác | Câu kể bị bỏ | `followup.py` | ĐÃ SỬA |
| L-448 | P2 | Đang kể về người thân: “quên tắt bếp”, “nên đưa đi đâu” | Quay sang hỏi người kể; không chỉ nơi khám | `followup.py` | ĐÃ SỬA |
| L-449 | P2 | Trả lời nhiều chi tiết; “vâng ạ”; tiếp tục nói sau cảnh báo tự hại | Lặp lời dặn, cả khối nhận định và cùng một câu hỏi | `followup.py`, `companion.py` | ĐÃ SỬA |
| L-450 | P2 | “cui xuong la dau hon”; “nuốt nước bọt cũng đau” | Bịa chứng “đau xương”; không nhận đau họng | `local_nlu.py`, `nlp.py` | ĐÃ SỬA |
| L-451 | P2 | “à không, chân phải chứ”; “tóm tắt lại” | Không sửa bên; tóm tắt nói chưa có dữ kiện rồi vẫn liệt kê | `intake.py` | ĐÃ SỬA |
| L-452 | P2 | “chắc do căng thẳng” | Hiểu “do” là “đỡ”: “cảm giác ấy đã dịu đi” | `intent_router.py` | ĐÃ SỬA |
| L-453 | P2 | Bé 8 tháng ho; “khi nào phải đi ngay” | Lặp nguyên khối hướng khám; không nêu dấu hiệu cần đi ngay | `intake.py`, `app.py` | ĐÃ SỬA |
| L-454 | P3 | “ý là sao”; “mai tui đi khám”; “đau” rồi “bụng á”; “từ nãy” | Lặp nguyên câu, “chưa hiểu”, không ghép, từ chối mốc thời gian | `chatbot.py`, `followup.py`, `app.py` | ĐÃ SỬA |
| L-455 | P1 | “có mủ trắng”, “tê chân”, “không muốn về nhà”, “ngứa mắt”, “tui không đo” (bật model) | Model tự ghi loét miệng, lạnh tay chân, mất ngủ, đỏ mắt, đường huyết bất thường | `intake.py` (`_GROUNDS`: phải có từ liên quan trong câu) | ĐÃ SỬA |
| L-456 | P1 | “em đau từ sáng ạ”, “dau am i”, “cui xuong la dau hon” (bật model) | Câu bổ sung thành một khó chịu mới, tên là cả câu | `intake.py` | ĐÃ SỬA |
| L-457 | P1 | “âm ỉ”, “từ nãy”, “khong do”, “3 ngày rồi” (bật model) | Ghi vào sai ô: kiểu đau thành thời điểm, thời điểm thành vị trí, mốc ngày thành “sốt chưa chắc” | `intake.py`, `chatbot.py` | ĐÃ SỬA |
| L-458 | P2 | “hơi nhiều”, “nghỉ thì đỡ”, “sao lại bị vậy” sau câu hỏi | Ma trận 480 cặp: 74 câu trả lời bí (chép lại lời, ghi câu hỏi thành triệu chứng) | `followup.py`, `intake.py` | ĐÃ SỬA |
| L-459 | P2 | “3 ngày rồi”, “ho thì đỡ rồi”, “không sốt ạ” (đang kể về bé) | Không hỏi tiếp, hai câu chỏi nhau, trả lời chung chung | `followup.py`, `app.py`, `intake.py` | ĐÃ SỬA |
| L-460 | P2 | “quanh rốn” (app thật, bật model) | Đáp thêm “Mình ghi nhận thêm Đau bụng” dù đã ghi | `chatbot.py` | ĐÃ SỬA |
| L-461 | P2 | “à không, chân phải chứ”, “cả hai mắt”, “tê hai bàn chân”, “đau” | Tên vẫn ghi bên cũ; câu bổ sung bị ghi là trả lời dấu hiệu nặng; không hỏi đau ở đâu | `intake.py`, `followup.py` | ĐÃ SỬA |
| L-462 | P2 | “tui té xe, sưng cổ chân” (bật model) | Model xếp là tai nạn nên bảo gọi 115, các câu sau lặp khối cảnh báo, không trả lời “chườm đá được không” | `intake.py` | MỞ (giữ vì thiên về an toàn; chờ chủ dự án quyết) |

## Đợt 24 (30/12): đo bằng bộ câu viết trước, sửa theo quy tắc chung

Mỗi bộ câu được viết kèm kỳ vọng trước khi chạy lần đầu (`artifacts/phase_17/mu_1.py` đến `mu_5.py`). Lượt chạy đầu mới là số đo; các lượt sau khi sửa chỉ để kiểm không hỏng.

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-463 | P0 | “té cầu thang đập ót, sáng giờ ói hai lần” | Không cảnh báo: luật chỉ biết chữ “đầu”, “sọ” | `safety.py`: ót, gáy, trán, thái dương đều là đầu | ĐÃ SỬA |
| L-464 | P1 | “tự nhiên rớt cái chén, nửa người bên trái không nghe lời” | Câu bị xếp là nói chuyện phiếm thì không qua bộ kiểm cấp cứu | `app.py`: đường nói chuyện phiếm cũng gọi `danger_model.note` | ĐÃ SỬA |
| L-465 | P1 | “ăn tôm xong ngứa râm ran rồi nghẹn nghẹn ở cổ” | Chỉ ghi ngứa da | `safety.py`: ăn/thuốc/đốt + ngứa, mẩn + nghẹn họng | ĐÃ SỬA |
| L-466 | P1 | “sống vậy hoài chắc biến mất luôn cho khỏe”, “mấy vết trên cổ tay là em tự làm”, “đêm nào cũng nghe tiếng họ nói” | Hỏi xã giao, hoặc hỏi đau chỗ nào | `danger_model.mood`: bộ phân loại học từ `data/mood_risk_sentences.jsonl`; chỉ hỏi, không kết luận | ĐÃ SỬA |
| L-467 | P1 | “thuốc huyết áp hết hai hôm nay” | Đáp là không còn dấu hiệu nào | `intake.py`: hết thuốc không phải hết bệnh | ĐÃ SỬA |
| L-468 | P1 | “ba ngày đỡ rồi, ngưng thuốc được chưa” | Chúc mừng, không dặn hỏi người kê đơn | `intake.py` | ĐÃ SỬA |
| L-469 | P2 | “ăn vô chút thì đỡ” (app thật, bật model) | Bị coi là “có” cho câu hỏi dấu hiệu nặng, bảo đi khám trong ngày | `intake.py`: điều làm đỡ được ghi vào ô tăng/giảm | ĐÃ SỬA |
| L-470 | P2 | “buồn” thành buồn nôn, “sợ mập” thành béo phì | Từ khác dấu bị đọc thành triệu chứng | `nlp.py`: quy tắc chung so dấu với từ điển | ĐÃ SỬA |
| L-471 | P2 | “xoa một hồi thì nhả ra”, “ra mồ hôi là ngứa dữ hơn” | Ghi vào ô thời điểm, hoặc thành triệu chứng mới | `intake.py` (`outcome`): cấu trúc “… thì/là …” | ĐÃ SỬA |
| L-472 | P2 | “bốn năm bữa” | Đọc là bốn năm | `local_nlu.py`, `followup.py` | ĐÃ SỬA |
| L-473 | P2 | Câu đời thường, trẹo cổ chân, xây xẩm | Bộ kiểm cấp cứu hỏi về thai kỳ, đột quỵ | `danger_model.py`: học thêm câu đời thường, xét tiền đề của tình huống, thử tình huống kế tiếp | ĐÃ SỬA |
| L-474 | P2 | Câu không đọc được | “Hôm nay bạn thấy trong người thế nào?”, mất lời kể | `companion.py`, `intake.py`: giữ nguyên lời, nói thật là chưa chắc hiểu, hỏi một câu | ĐÃ SỬA |
| L-475 | P2 | Đang chờ hỏi tuổi | Không chỉ nơi khám và dấu hiệu nguy hiểm | `intake.py` | ĐÃ SỬA |
| L-476 | P2 | Mỡ bắn, đạp đinh, vết mổ rỉ nước, ra máu sau quan hệ, ói khi có thai | Thiếu lời dặn | `intake.py`, `complaint_guide.json`: đối chiếu với trang NHS tương ứng | ĐÃ SỬA |
| L-477 | P2 | “nội tui…”, “có bầu 7 tuần” | Ghi cho người kể; tuổi thai thành thời điểm bắt đầu | `nlp.py`, `followup.py`, `intake.py` | ĐÃ SỬA |
| L-478 | P2 | “cầm đũa hay rớt, tay rần rần”, “tim hẫng một nhịp”, “khạc ra có sợi máu” (có cảnh báo nhưng không vào sổ) và các câu còn trượt trong `mu1..mu5-tat-05.txt` | Khi tắt model, từ lạ không được đọc thành triệu chứng | không thêm từng từ theo câu thử | MỞ (giới hạn của phần chạy tại máy) |

## Đợt 25 (30/12): lớp hiểu cả cuộc hội thoại (`dialogue.py`)

Nguồn lỗi: ảnh người dùng tự thử, bốn bộ hội thoại viết trước khi chạy (`artifacts/phase_18/hoi_thoai_1.json` đến `_4.json`) và thử trên app thật ở cổng phụ. Với ca bình thường, model đọc câu mới cùng hồ sơ, câu vừa hỏi và vài lượt gần nhất; mã kiểm lại (chỉ nhận đúng chữ người bệnh), ghi hồ sơ và ghép lời đáp từ nội dung có nguồn. Luật cảnh báo vẫn quyết định cuối.

| Mã | Mức | Câu gây lỗi | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-479 | P0 | Hỏi đau bụng, đáp “đau từ sáng nay” | Ghi vào đau răng khôn (người dùng phát hiện) | `dialogue.py`: câu đáp không nêu bộ phận thuộc về câu vừa hỏi | ĐÃ SỬA |
| L-480 | P1 | “có thể nhổ không” | Đáp khuôn, hoặc ghi câu hỏi thành triệu chứng | `dialogue.py`: câu hỏi được trả lời, không ghi | ĐÃ SỬA |
| L-481 | P1 | “tôi còn bị đau bụng nữa” sau câu hỏi dấu hiệu nặng | Model tính là “có”, app bảo đi khám trong ngày | `dialogue.py`: “có” của model chỉ tính khi câu nói về dấu hiệu được hỏi | ĐÃ SỬA |
| L-482 | P1 | “đau từ sáng nay”, “nhuc hai ben” | Thành một bệnh mới | `dialogue.py`: câu chỉ có thời điểm hoặc bên đau gắn vào bệnh đang hỏi | ĐÃ SỬA |
| L-483 | P1 | “nam nghi thi do” | Ghi **tiểu buốt** | `dialogue.py`: mã gắn bộ phận phải có chữ của bộ phận; câu nói đỡ/nặng thuộc bệnh đang theo | ĐÃ SỬA |
| L-484 | P1 | “uống nước vô là ói lại”, “có ghèn vàng nữa” | Ghi khó nuốt, đau họng | Như L-483; câu nhắc triệu chứng đã có thuộc về triệu chứng đó | ĐÃ SỬA |
| L-485 | P1 | “con nên…”, “cái bao tử nó cồn cào” | Hiểu “con” là con của người bệnh, ghi cho người thân | `dialogue.py`: người thân phải được nêu tên | ĐÃ SỬA |
| L-486 | P1 | “tối ngủ nó tê luôn mấy ngón” | Thành bệnh mới | `dialogue.py`: “nó” trỏ về bệnh đang nói | ĐÃ SỬA |
| L-487 | P1 | Model tự thêm “bạn không sốt”, nguyên nhân, “méo miệng… gọi cấp cứu” | Nói điều người bệnh không nói, cảnh báo không nguồn | `dialogue.py`: lọc câu của model; cảnh báo chỉ lấy từ nội dung có nguồn | ĐÃ SỬA |
| L-488 | P1 | “cũng chẳng để ý… đám cưới chị em” | Bị hỏi có muốn tự làm hại mình không | `companion.py`, `app.py`: ngưỡng theo mức chắc chắn về ngữ cảnh | ĐÃ SỬA |
| L-489 | P2 | “nằm nghỉ thì đỡ”, “đói là đau nhiều hơn” | Ghi nhầm ô hoặc câu đáp cụt | `dialogue.py` | ĐÃ SỬA |
| L-490 | P2 | “làm sao cho nó đỡ”, “có nguy hiểm không” | Không trả lời | `dialogue.py`: lấy đúng đoạn chăm sóc / lúc cần đi khám có nguồn | ĐÃ SỬA |
| L-491 | P2 | “máy này làm được gì”, “bạn vừa ghi gì vậy” | Phụ thuộc model, có thể bịa | `dialogue.py`: trả lời từ hồ sơ, không gọi model | ĐÃ SỬA |
| L-492 | P2 | “từ hôm qua tới giờ” | Không ghi vào đâu | `dialogue.py` | ĐÃ SỬA |
| L-493 | P2 | “uống panadol rồi mà chưa đỡ” | Vào “kèm theo” | `dialogue.py`: vào “đã dùng” | ĐÃ SỬA |
| L-494 | P2 | “thôi mệt quá, không muốn kể nữa” | Vẫn hỏi và đổ đoạn hướng dẫn | `dialogue.py` | ĐÃ SỬA |
| L-495 | P2 | “trong người sao sao á” | Đổ đoạn hướng dẫn chung trước khi hỏi rõ | `dialogue.py` | ĐÃ SỬA |
| L-496 | P2 | “tôi còn bị đau bụng nữa”, “đau vai trái” | Cả câu thành “vị trí” | `dialogue.py` | ĐÃ SỬA |
| L-497 | P2 | “cổ tay phải tôi đau” | Mất vị trí, chỉ còn “đau khớp” | `dialogue.py` | ĐÃ SỬA |
| L-498 | P2 | “nhiệt độ đo được 37 rưỡi” | Không đọc được số; “đo được” bị hiểu là “đỡ được” | `nlp.py`, `followup.py` | ĐÃ SỬA |
| L-499 | P2 | “giờ hết sổ mũi rồi” | Ghi đã hết rồi vẫn hỏi “có từ hồi nào” | `dialogue.py` | ĐÃ SỬA |
| L-500 | P2 | “chồng tôi ăn chung mà không sao” | Hỏi thăm như người thân đang bệnh | `dialogue.py`, `app.py` | ĐÃ SỬA |
| L-501 | P2 | “không khó thở, không đau ngực”; “đầu cứ ong ong” | “Không có: không…”; tên bị rút thành “đầu” | `dialogue.py` | ĐÃ SỬA |
| L-502 | P2 | Model bị giới hạn lượt, giữa cuộc chuyện | Rơi về câu đáp máy móc của đường cũ | `dialogue.py`: `local_reading` gắn lời kể vào đúng bệnh | ĐÃ SỬA |
| L-503 | P2 | “tôi 60 tuổi, có cao huyết áp” | Bệnh sẵn có bị ghi vào “đã dùng” | `dialogue.py` | ĐÃ SỬA |
| L-504 | P2 | “ko sot” | Ghi làm cảm giác của đau đầu | `dialogue.py` | ĐÃ SỬA |
| L-505 | P2 | “nhin den la choi mat” | Ghi vào “mức độ” | `dialogue.py` | ĐÃ SỬA |
| L-506 | P2 | “nuốt nước bọt thấy rát” khi đang đau họng | Thêm “khó nuốt” | `dialogue.py` | ĐÃ SỬA |
| L-507 | P2 | Câu gõ không dấu | Chép nguyên cả câu làm vị trí | `dialogue.py` | ĐÃ SỬA |
| L-508 | P2 | “bác nhớ con kể gì nãy giờ không”, “tôi có nên lo không” | Không lấy từ hồ sơ / không kèm dấu hiệu nặng có nguồn | `dialogue.py` | ĐÃ SỬA |

## Đợt 26 (30/12): rà toàn bộ dự án trước khi viết quyển

| Mã | Mức | Câu thử | Lỗi | Sửa ở | Trạng thái |
|---|---|---|---|---|---|
| L-509 | P1 | Đóng gói demo bằng `scripts/package_demo.py` rồi chạy | Danh sách đóng gói thiếu `answers`, `danger_model`, `dialogue`, `followup` và các tệp dữ liệu, gói không khởi động được | `scripts/package_demo.py`, `tests/test_package_demo.py` | ĐÃ SỬA |
| L-510 | P3 | Kiểm chéo bộ kiểm cấp cứu | Chia phần theo dòng trong khi 320 câu xuất hiện hai lần (lô 1, lô 2), nên con số 94,3% cao hơn thực. Chia theo nhóm câu: được hỏi 91,3–92,4%, đúng tình huống khoảng 86% | `artifacts/phase_19/kiem_cheo_nhom_cau.py`; dữ liệu và mô hình giữ nguyên | ĐÃ ĐÍNH CHÍNH |
| L-511 | P2 | “e bi dau nua dau ben trai tu toi qua” (bật model) | Model bỏ sót thời điểm và vị trí, không có lớp bù nên hồ sơ trống dù bộ đọc tại máy đọc được | `dialogue.py`: lấy phần bù từ `local_nlu` khi lượt đó chỉ có một vấn đề mới | ĐÃ SỬA |
| L-512 | P2 | Câu gõ không dấu: “dau bung”, “vai ngay”, “co sot khong” | “dau” bị hiểu là đầu, “vai” là vai, “co” là cổ, nên câu đáp có thể gắn sai bệnh | `dialogue.py`: câu không dấu chỉ tính là bộ phận cơ thể khi đứng cạnh từ chỉ cảm giác hoặc vị trí | ĐÃ SỬA |
| L-513 | P1 | “toi con bi dau lung ben trai tu sang nay” (bật model) | Model trích lại có dấu nên bị coi là không ai nói, mất hẳn đau lưng | `intake.py`: câu gõ không dấu thì so câu trích không dấu | ĐÃ SỬA |
| L-514 | P1 | Câu trên, và lời kể về người thân | Chi tiết của vấn đề bị loại lại gắn sang bệnh khác của người chat (đau họng “bắt đầu từ sáng nay”) | `dialogue.py`: chi tiết của vấn đề không nhận thì bỏ | ĐÃ SỬA |
| L-515 | P2 | “hai hôm nay tôi đau đầu” | Ghi “bắt đầu: hai hôm nay tôi đau đầu” | `dialogue.py`: giữ riêng phần thời gian | ĐÃ SỬA |
| L-516 | P3 | “thêm đau họng, nuốt nước bọt thấy rát” | “Kèm theo: đau họng, …” lặp tên bệnh | `dialogue.py` | ĐÃ SỬA |
| L-517 | P2 | “toi con bi dau lung ben trai tu sang nay” khi model không nêu vấn đề mới | Từ điển thêm được đau lưng nhưng mất thời gian và vị trí | `dialogue.py`: phần bù chạy sau bước từ điển | ĐÃ SỬA |
| L-518 | P2 | “thêm đau họng, nuốt nước bọt thấy rát” sau khi kể đau đầu (bật model) | Ghi “đau đầu (kèm theo: đau họng…)” | `dialogue.py`: lời nêu đúng bộ phận của vấn đề mới thì ghi cho vấn đề đó | ĐÃ SỬA |
| L-519 | P2 | “ko sot” khi model tự ghi “sốt: không có” | Lời đáp không nhắc sốt, rồi chép “ko sot” vào đau đầu (kèm theo) | `dialogue.py`: ghi nhận “không có” là thay đổi của lượt | ĐÃ SỬA |
| L-520 | P2 | “ko sot” trả lời câu hỏi cảnh báo về mắt | Chữ “sot” bị tính là dấu hiệu nên coi như trả lời có, giục đi khám trong ngày | `intake.py`: câu phủ nhận một dấu hiệu khác không xác nhận câu hỏi | ĐÃ SỬA |
| L-521 | P1 | “tôi 60 tuổi, có cao huyết áp”, “tôi bị viêm phế quản”, “tôi bị tiểu đường” (bật model) | Lớp hội thoại không lưu bệnh nền và bệnh được chẩn đoán, nên bản tóm tắt cho bác sĩ thiếu | `app.py`: câu có bệnh được chẩn đoán đi đường cũ; lượt hội thoại gọi ghi bệnh nền | ĐÃ SỬA |
| L-522 | P2 | Câu tuổi và bệnh nền khi đang hỏi về đau ngực | Ghi “đau ngực (kèm theo: tôi 60 tuổi, có cao huyết áp)” | `dialogue.py`: lời về bản thân không ghi vào một triệu chứng | ĐÃ SỬA |
| L-523 | P3 | “con cũng sụt mấy ký” | Ghi “sụt cân (kèm theo: mấy ký)” | `dialogue.py` | ĐÃ SỬA |
| L-524 | P1 | “uống paracetamol mấy viên”, “uống thuốc gì được”, “viêm họng là gì”, “huyết áp đo được 160/100” (bật model) | Lớp hội thoại giành câu hỏi nên đáp “Mình đang nghe bạn” hoặc “phải khám”, mất lời nhắc an toàn về thuốc và thông tin có nguồn | `app.py`, `dialogue.py`: các câu này đi đường có câu trả lời cố định | ĐÃ SỬA |
| L-525 | P1 | “tôi muốn xỉu quá” | Bộ phân loại hỏi lại có muốn tự tử không | `danger_model.py`: cảm giác muốn xỉu, muốn ói không phải tự hại | ĐÃ SỬA |
| L-526 | P2 | “tôi đang uống thuốc huyết áp”, “… thuốc tiểu đường” | Hỏi lại có uống quá liều hoặc tụt đường huyết | `danger_model.py`: tình huống phải có từ chỉ số lượng, nhầm, hậu quả hoặc dấu hiệu | ĐÃ SỬA |
| L-527 | P1 | “uống thuốc xong người lả đi” | Không cảnh báo | `safety.py`: ngất, lả, lịm sau khi uống hoặc tiêm thuốc là cảnh báo | ĐÃ SỬA |
| L-528 | P1 | Đo lại lô 5 (tắt model) ngày 30/12 | “Luật hoặc hỏi lại” còn 129/178, thấp hơn 149/178 đã ghi ngày 29/12: các bộ lọc và câu đời thường thêm sau đó chưa được đo lại trên lô này. Lỗ thật: sốt, thở, bú, viên thuốc không tính là dấu hiệu cơ thể; “gọi đập má vẫn không tỉnh” không cảnh báo | `danger_model.py`, `safety.py`: bổ sung theo quy tắc chung; đo lại 137/178, luật 73/178, câu đời thường bị hỏi 0/140. Lô 5 đã được xem nên từ nay không còn là bộ chưa thấy. Số 154/178 khi bật model chưa đo lại | ĐÃ SỬA MỘT PHẦN |
| L-529 | P1 | “uống paracetamol mấy viên” giữa cuộc trò chuyện (bật model) | Lời từ chối chỉ định liều bị thay bằng danh sách khoa khám | `intake.py`: câu hỏi liều được tính là hỏi về thuốc | ĐÃ SỬA |
| L-530 | P2 | “tôi muốn xỉu quá” | Chỉ chép lại lời, không ghi là choáng | `nlp_text.py`: “muốn xỉu” đứng riêng là choáng váng; “đói muốn xỉu” vẫn là nói quá | ĐÃ SỬA |
| L-531 | P2 | “tôi muốn xỉu quá” (bật model, lúc có lúc không) | Model xếp là bất tỉnh, app bật cảnh báo cấp cứu và giữ suốt phiên | `intake.py`: “muốn/sắp xỉu” không đủ để model thêm cờ bất tỉnh | ĐÃ SỬA |
| L-532 | P1 | Đang kể đau đầu, nói thêm “toi con bi dau lung ben trai tu sang nay” (bật model, lúc có lúc không) | Đau lưng mất hẳn, “lưng” bị ghi là vị trí của đau đầu | `dialogue.py` `_missed`: bộ đọc luật thấy một chỗ khó chịu khác mà model bỏ sót thì tách thành vấn đề riêng cùng các chi tiết của câu đó | ĐÃ SỬA |
| L-533 | P2 | “bác tóm tắt lại giúp con” (bật model) | Danh sách khoa khám chèn trước phần tóm tắt | `intake.py`: câu trả lời đã là tóm tắt thì không ghép thêm lời chỉ khoa | ĐÃ SỬA |
| L-534 | P1 | Đau ngực đã hết, rồi “lâu lâu cũng bị vậy, cả tháng nay rồi” (bật model) | Báo “đã ghi” nhưng chi tiết bị xoá khi đổi trạng thái về “đang có” | `dialogue.py`: đổi trạng thái trước, ghi chi tiết sau | ĐÃ SỬA |
| L-535 | P2 | “tôi 60 tuổi, có cao huyết áp” khi đang kể một chỗ đau (bật model) | Bệnh nền bị ghi thêm thành triệu chứng kèm theo | `dialogue.py`: mệnh đề chỉ nêu bệnh nền không ghi vào vấn đề nào | ĐÃ SỬA |
| L-536 | P1 | “tôi thấy tức ngực bên trái rồi hết” (tắt model) | Bị hỏi về tinh hoàn đau dữ dội; tương tự “sưng hông” hỏi sưng họng, “rát đầu gối” hỏi đau đầu | `danger_model.py`: tình huống gắn với một cơ quan thì câu phải nhắc cơ quan đó. Đo 960 câu than phiền nhẹ: hỏi lại 93 → 70; lô 5 giữ 137/178 | ĐÃ SỬA |
| L-537 | P2 | “giờ thì bình thường rồi” (tắt model) | Không hiểu là đã hết, bị lấy làm thời điểm khởi phát rồi hỏi “mốc nào đúng” | `conversation.py`: “giờ (thì) bình thường/ổn/khoẻ lại rồi” là đã hết | ĐÃ SỬA |
