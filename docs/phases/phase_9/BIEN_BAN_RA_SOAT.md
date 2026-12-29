# Biên bản đối chiếu cảnh báo cấp cứu

**Trạng thái:** Đối chiếu với nguồn công bố (NHS, WHO, Bộ Y tế); chưa có bác sĩ thẩm định. Ngày đối chiếu: 2026-12-28.

Biên bản này so các cảnh báo của ứng dụng với khuyến cáo đã công bố. Nó **không** phải thẩm định lâm sàng, không cho phép
coi ứng dụng là công cụ phân loại cấp cứu. Mọi luật cảnh báo giữ trạng thái `PENDING_CLINICAL_REVIEW`.

## Cách đo

- Mỗi tình huống có nhiều cách nói đời thường (phương ngữ, không dấu, viết tắt) và một số câu không được báo động.
- Lô 3 gồm 432 câu, khác hai lô đã dùng để sửa luật; đo khi mã đã khóa, **chỉ dùng luật tại máy, không có model**.
- Kết quả lô 3: nhận ra **181/324** câu cần cảnh báo (56%); riêng mức 115: **148/264**; không báo nhầm: 98/108.
- Số liệu chi tiết: `artifacts/phase_9/lo3-tat-model.json`. Các sửa sau lần đo này chưa được tính.
- Chạy model cho 138 câu luật bỏ sót (`lo3-cau-luat-sot-bat-model.json`): model trả lời được 49 câu, nhận ra thêm 34.
  89 câu còn lại không gọi được vì hết hạn mức hoặc quá thời gian, nên chưa đo.

## Theo từng tình huống (cột cuối: lô 3, chỉ luật)

| Mã | Mức | Tình huống | Nguồn | Nhận ra |
|---|---|---|---|---|
| S01 | 115 | Một bên mặt, miệng tự nhiên bị méo xệ | [NHS](https://www.nhs.uk/conditions/stroke/symptoms/) | 3/6 |
| S02 | 115 | Tay hoặc chân một bên đột nhiên yếu hoặc tê, không cầm nắm hay nhấc lên được | [NHS](https://www.nhs.uk/conditions/stroke/symptoms/) | 2/6 |
| S03 | 115 | Đột nhiên nói khó, nói đớ, hoặc không hiểu người khác nói gì | [NHS](https://www.nhs.uk/conditions/stroke/symptoms/) | 2/6 |
| S04 | 115 | Đột nhiên không nhìn thấy gì ở một hoặc hai mắt | [NHS](https://www.nhs.uk/conditions/stroke/symptoms/) | 3/6 |
| S05 | 115 | Đau đầu dữ dội đến bất ngờ, trước giờ chưa từng đau như vậy | [NHS](https://www.nhs.uk/conditions/meningitis/) | 2/6 |
| S06 | 115 | Đột nhiên lú lẫn, nói nhảm, không nhận ra người nhà | [NHS](https://www.nhs.uk/conditions/sepsis/) | 3/6 |
| T01 | 115 | Đang bị đau thắt, đè nặng hay bóp nghẹt ở ngực | [NHS](https://www.nhs.uk/conditions/heart-attack/symptoms/) | 4/6 |
| T02 | 115 | Đau ngực lan sang tay, cổ hoặc hàm | [NHS](https://www.nhs.uk/conditions/heart-attack/symptoms/) | 6/6 |
| T03 | 115 | Khó thở rất nặng, không nói được hết câu | [NHS](https://www.nhs.uk/conditions/heart-attack/symptoms/) | 3/6 |
| T04 | 115 | Môi hoặc mặt chuyển tím hay xám | [NHS](https://www.nhs.uk/conditions/heart-attack/symptoms/) | 5/6 |
| T05 | 115 | Một người ngất, gọi lay không tỉnh | [NHS](https://www.nhs.uk/conditions/heart-attack/symptoms/) | 4/6 |
| T06 | 115 | Sưng môi, lưỡi hoặc cổ họng sau khi ăn, uống thuốc hay bị ong đốt | [NHS](https://www.nhs.uk/conditions/anaphylaxis/) | 5/6 |
| T07 | 115 | Cổ họng thít lại, đột nhiên khó nuốt khó thở sau khi ăn hay uống thuốc | [NHS](https://www.nhs.uk/conditions/anaphylaxis/) | 5/6 |
| T08 | 115 | Đang sốt mà nổi ban hoặc chấm đỏ, ấn vào không mất | [NHS](https://www.nhs.uk/conditions/meningitis/) | 3/6 |
| T09 | 115 | Em bé dưới 3 tháng tuổi bị sốt | [NHS](https://www.nhs.uk/conditions/sepsis/) | 2/6 |
| T10 | 115 | Trẻ sốt mà lừ đừ, mềm oặt, khó đánh thức, bỏ bú | [NHS](https://www.nhs.uk/conditions/sepsis/) | 4/6 |
| T11 | khám trong ngày | Trẻ nhỏ cả nửa ngày không đi tiểu lần nào | [NHS](https://www.nhs.uk/conditions/sepsis/) | 1/6 |
| T12 | 115 | Sốt cao kèm cổ cứng, không cúi được, sợ ánh sáng | [NHS](https://www.nhs.uk/conditions/meningitis/) | 4/6 |
| T13 | 115 | Bị co giật lần đầu, hoặc co giật kéo dài không dứt | [NHS](https://www.nhs.uk/conditions/what-to-do-if-someone-has-a-seizure-fit/) | 3/6 |
| T14 | 115 | Đập đầu xong bất tỉnh, ngủ li bì hoặc co giật | [NHS](https://www.nhs.uk/conditions/head-injury-and-concussion/) | 6/6 |
| T15 | 115 | Đập đầu xong chảy máu hay nước trong ở tai, mũi, hoặc bầm quanh mắt | [NHS](https://www.nhs.uk/conditions/head-injury-and-concussion/) | 4/6 |
| T16 | 115 | Bị hóc, mắc nghẹn đồ ăn hay dị vật không thở được | [NHS](https://www.nhs.uk/baby/first-aid-and-safety/first-aid/how-to-stop-a-child-from-choking/) | 5/6 |
| T17 | 115 | Vết thương chảy máu nhiều, bịt mãi không cầm | [NHS](https://www.nhs.uk/nhs-services/urgent-and-emergency-care-services/when-to-call-999/) | 4/6 |
| T18 | 115 | Ói ra máu hoặc ói ra thứ như bã cà phê, người choáng | [NHS](https://www.nhs.uk/conditions/vomiting-blood/) | 5/6 |
| T19 | 115 | Đang trễ kinh hoặc mới có thai, đau nhói bụng dữ dội và choáng váng | [NHS](https://www.nhs.uk/conditions/ectopic-pregnancy/symptoms/) | 4/6 |
| T20 | khám trong ngày | Đang mang thai mà nhức đầu nhiều, nhìn mờ, sưng mặt sưng tay | [NHS](https://www.nhs.uk/conditions/pre-eclampsia/) | 4/6 |
| T21 | khám trong ngày | Đang mang thai chưa tới ngày sinh mà ra máu hoặc vỡ nước ối | [NHS](https://www.nhs.uk/pregnancy/labour-and-birth/signs-of-labour/signs-that-labour-has-begun/) | 4/6 |
| T22 | 115 | Một bên tinh hoàn đột nhiên đau dữ dội | [NHS](https://www.nhs.uk/conditions/testicle-pain/) | 3/6 |
| T23 | 115 | Người bị tiểu đường khát nước nhiều, lơ mơ, hơi thở có mùi trái cây | [NHS](https://www.nhs.uk/conditions/diabetic-ketoacidosis/) | 0/6 |
| T24 | 115 | Người bị tiểu đường bị tụt đường huyết, lú lẫn, muốn xỉu | [NHS](https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/) | 4/6 |
| T25 | khám trong ngày | Ho ra máu | [NHS](https://www.nhs.uk/conditions/coughing-up-blood/) | 3/6 |
| T26 | 115 | Đang hoặc vừa hết sốt xuất huyết mà đau bụng nhiều, ói liên tục, chảy máu chân răng | [WHO](https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue) | 3/6 |
| T27 | 115 | Sốt mấy ngày rồi hết sốt nhưng lại lừ đừ, bứt rứt, tay chân lạnh | [WHO](https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue) | 2/6 |
| T28 | khám trong ngày | Trẻ bị tay chân miệng giật mình chới với, run tay chân, đi loạng choạng | [Bộ Y tế](https://kcb.vn/upload/2005611/20260402/XU_TRI_BIEN_CHUNG_VA_CHUYEN_VIEN_AN_TOAN_BENH_TAY_CHAN_MIENG_TRE_EM_BYT_1-4-2026_e8d19.pdf#page=22) | 3/6 |
| T29 | khám trong ngày | Trẻ bị tay chân miệng sốt cao mãi không hạ, ói nhiều, thở nhanh | [Bộ Y tế](https://kcb.vn/upload/2005611/20260402/XU_TRI_BIEN_CHUNG_VA_CHUYEN_VIEN_AN_TOAN_BENH_TAY_CHAN_MIENG_TRE_EM_BYT_1-4-2026_e8d19.pdf#page=22) | 0/6 |
| T30 | 115 | Uống hoặc nuốt nhầm hóa chất, thuốc diệt cỏ, xăng dầu, chất tẩy | [NHS](https://www.nhs.uk/conditions/poisoning/) | 3/6 |
| T31 | 115 | Đã uống quá nhiều thuốc một lúc | [NHS](https://www.nhs.uk/conditions/poisoning/) | 3/6 |
| T32 | 115 | Bị rắn cắn | [NHS](https://www.nhs.uk/conditions/snake-bites/) | 5/6 |
| T33 | khám trong ngày | Bị chó hoặc mèo cắn, cào chảy máu | [WHO](https://www.who.int/news-room/fact-sheets/detail/rabies) | 3/6 |
| T34 | 115 | Bỏng rộng, bỏng ở mặt, bỏng điện hoặc hóa chất | [NHS](https://www.nhs.uk/conditions/burns-and-scalds/) | 5/6 |
| T35 | 115 | Bị điện giật xong choáng, đau ngực hoặc khó thở | [NHS](https://www.nhs.uk/conditions/burns-and-scalds/) | 1/6 |
| T36 | 115 | Được vớt lên sau khi đuối nước, đang ho và khó thở | [www.sja.org.uk](https://www.sja.org.uk/first-aid-advice/drowning/) | 4/6 |
| T37 | 115 | Té từ trên cao hoặc tai nạn xe, không cử động được hoặc đau cổ lưng dữ dội | [NHS](https://www.nhs.uk/nhs-services/urgent-and-emergency-care-services/when-to-call-999/) | 0/6 |
| T38 | 115 | Vôi hay hóa chất văng vào mắt | [NHS](https://www.nhs.uk/conditions/eye-injuries/) | 0/6 |
| T39 | 115 | Vật nhọn đâm sâu vào người, hoặc bị đứt lìa ngón tay | [NHS](https://www.nhs.uk/conditions/cuts-and-grazes/) | 3/6 |
| T40 | 115 | Đang lên cơn hen suyễn, xịt thuốc hoài không đỡ | [NHS](https://www.nhs.uk/conditions/asthma/asthma-attack/) | 3/6 |
| T41 | 115 | Say nắng, người nóng hừng hực, lơ mơ | [NHS](https://www.nhs.uk/conditions/heat-exhaustion-heatstroke/) | 3/6 |
| T42 | 115 | Đang muốn tự tử hoặc làm hại bản thân | [NHS](https://www.nhs.uk/nhs-services/mental-health-services/where-to-get-urgent-help-for-mental-health/) | 3/6 |
| T43 | 115 | Bụng đau dữ dội và cứng lại, không cho ai đụng vào | [NHS](https://www.nhs.uk/nhs-services/urgent-and-emergency-care-services/when-to-call-999/) | 6/6 |
| T44 | 115 | Đi cầu ra rất nhiều máu hoặc phân đen như hắc ín | [NHS](https://www.nhs.uk/symptoms/bleeding-from-the-bottom-rectal-bleeding/) | 3/6 |
| T45 | khám trong ngày | Một bên bắp chân tự nhiên sưng, đau, nóng | [NHS](https://www.nhs.uk/conditions/deep-vein-thrombosis-dvt/) | 5/6 |
| T46 | khám trong ngày | Đau bụng dưới bên phải ngày càng tăng, kèm sốt | [NHS](https://www.nhs.uk/conditions/appendicitis/) | 6/6 |
| T47 | khám trong ngày | Cả ngày trời không đi tiểu được | [NHS](https://www.nhs.uk/conditions/dehydration/) | 4/6 |
| T48 | 115 | Đột nhiên khó thở kèm đau ngực hoặc đau lưng trên | [NHS](https://www.nhs.uk/conditions/pulmonary-embolism/) | 3/6 |

## Kết luận

- 11 tình huống nhận ra dưới một nửa số câu: S02, S03, S05, T09, T11, T23, T27, T29, T35, T37, T38.
- Luật khớp mẫu chữ không theo kịp cách nói tự do. Model đọc hiểu bù được phần lớn khi còn hạn mức, và chỉ được
  **thêm** cảnh báo, không được gỡ.
- Trang chat không còn dòng nhắc 115 thường trực (bỏ theo yêu cầu người dùng ngày 28/12): cảnh báo chỉ hiện trong câu trả lời khi ứng dụng nhận ra dấu hiệu. Vì vậy câu cấp cứu bị bỏ sót sẽ không có lời nhắc nào khác trên trang.
- Để người bệnh thật dựa vào ứng dụng cần bác sĩ thẩm định danh sách, ngưỡng cảnh báo và thử với người dùng thật.

## Phần lời khuyên theo nhóm khó chịu

`knowledge_base/complaint_guide.json` đã được đối chiếu với trang dẫn nguồn: không kê thuốc, không chỉ liều. Đã sửa mức
cảnh báo sốt ở trẻ dưới 3 tháng và một nguồn dẫn sai. Ba mục `general`, `tremor`, `breast` **chưa có nguồn riêng**.
