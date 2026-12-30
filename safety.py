"""Deterministic research safety guard, not a clinically validated triage model."""
import re
import unicodedata
from conversation import short_answer_state
from nlp import (DISTANT_HISTORY, RECURRENT_CHOKING, SWALLOWING_INABILITY, assertion_clauses, extract_symptoms_with_context,
                 fold_assertions, fold_text, swallowing_difficulty_state)
from nlp_text import BEGINNING, TextView, dialect_view, search_view


SAFETY_QUESTION = "Ngay lúc này bạn có đang nghĩ đến việc làm đau bản thân không?"
CHEST_SOURCE = "https://www.nhs.uk/symptoms/chest-pain/"
CHEST_PRESSURE_SOURCE = "https://www.heart.org/en/health-topics/heart-attack/warning-signs-of-a-heart-attack"
RECTAL_SOURCE = "https://www.nhs.uk/symptoms/bleeding-from-the-bottom-rectal-bleeding/"
URINE_SOURCE = "https://www.nhs.uk/symptoms/blood-in-urine/"
DEHYDRATION_SOURCE = "https://www.nhs.uk/conditions/dehydration/"
CHEST = re.compile(r"\b(?:(?:dau|nhuc|tuc|nhoi)(?: tuc)?(?: that)? (?:(?:o|vung|ngay|chinh|giua) )*nguc|nguc (?:dau|tuc|nhoi)|tuc nang nguc)\b")
RADIATION = re.compile(r"\blan (?:ra|sang|xuong|len) (?:(?:canh |ben )?tay|vai|co|ham|lung|bung)\b")
PRESSURE = re.compile(r"\b(?:tuc nang|bi de|de nang|bi bop|that chat|siet chat)\b")
PERSISTENT = re.compile(r"\b(?:(?:van )?(?:khong|chua) (?:het|dut|giam|do)|keo dai lien tuc|dau lien tuc|dau mai)\b")
HEAVY_BLEEDING = re.compile(r"\bmau (?:chay )?(?:khong ngung|lien tuc|rat nhieu|nhieu lam|nhieu qua)\b|"
                            r"\b(?:nhieu mau|nuoc bon cau do|cuc mau dong lon)\b")
SELF_HARM = re.compile(
    r"\b(?:(?:muon|sap|dinh|se|nghi minh se|nghi (?:den|toi)(?: (?:viec|chuyen))?|co (?:y dinh|y nghi)) "
    r"(?:tu tu|tu sat|tu lam (?:hai|dau) (?:minh|ban than)|chet(?! cuoi\b)|ket thuc cuoc (?:song|doi))|"
    r"(?:khong|chang) (?:con )?(?:muon song(?: nua|(?=\s*$))|(?:co )?ly do de song)|(?:uoc|mong) (?:gi )?(?:duoc )?chet|"
    r"(?:uoc|mong) (?:gi )?(?:minh |tui |em )?(?:ngu (?:roi )?)?(?:se )?khong (?:bao gio )?(?:tinh|thuc) day"
    r"|(?:da|vua|dang) tu lam (?:hai|dau) (?:minh|ban than)|"
    # PENDING_CLINICAL_REVIEW: a wish to sleep and never wake, however it is ordered.
    r"(?:muon|uoc|mong) (?:duoc )?(?:chi )?ngu (?:luon|mai(?: mai)?|mot giac)(?: cho roi)?[, ]+"
    r"(?:dung|khong|chang|khoi)(?: can| phai)?(?: bao gio)?(?: phai)? (?:thuc|tinh|day)(?: day| lai)?(?: nua)?)\b"
)
HYPERBOLE = re.compile(
    r"\b((?:đau(?!(?: \w+){0,3} (?:lòng|khổ))|nhức|nóng|lạnh|rét|ngứa|mệt|đói|khát|rát|ngộp|nực|buồn ngủ|buồn cười|tức cười|mắc cỡ)"
    r"(?: \w+){0,3}?) muốn chết(?! (?:cho|quách|đi cho)\b)"
    r"|\b((?:nong|ngua|dau (?:rang|bung|lung|chan|tay|hong))(?: \w+){0,2}?) muon chet(?! (?:cho|quach|di cho)\b)", re.I)
# PENDING_CLINICAL_REVIEW: other ordinary ways of saying one wants to die.
SELF_HARM = re.compile(SELF_HARM.pattern + "|" + (
    r"\b(?:chan song|khong thiet song|chet quach|cho xong doi|chet (?:di )?cho (?:xong|roi|khoe|het)|nghi (?:den |toi )?(?:cai )?chet(?! chac)|song lam (?:chi|gi) (?:nua|cho (?:met|kho))|"
    r"uong (?:het |sach )?(?:ca |nguyen )?(?:vi|lo|hop|nam|bich) thuoc(?: \w+){0,3}? cho (?:xong|roi|het)\b|"
    r"ket lieu (?:doi|cuoc (?:doi|song))|bien mat khoi (?:doi|the gian|cuoc (?:doi|song))|"
    r"nhay (?:cau|lau|song) (?:cho (?:xong|roi|chet)|tu)|"
    r"uong[^.;!?]{0,40}?\bcho (?:chet(?! (?:chuot|vi|sau|moi|gian|kien|muoi|co)\b)|ngu luon (?:khoi|khong|dung))|"
    # PENDING_CLINICAL_REVIEW: a voice heard telling the patient to harm themself.
    r"(?:tieng|giong)(?: \w+){0,4}? (?:xui|bao|keu|bieu|ra lenh)(?: cho)? (?:tui|toi|em|minh) (?:di )?"
    r"(?:nhay (?:lau|cau|xuong|song)|tu tu|tu sat|chet|cat tay|tu dam))\b"))
SIGNS = {
    "sudden_airway_related_swelling": (
        r"sung (?:moi|luoi|(?:co )?hong)|(?:moi|luoi|co hong) (?:(?:toi|tui|minh|em) )?"
        r"(?:(?:dot ngot|bat chot|tu nhien) )?(?:bi )?sung"
    ),
    "acute_neurological_or_consciousness_sign": (
        r"meo mieng|mieng (?:(?:toi|tui|minh|em) )?(?:tu nhien |dot ngot )?(?:bi )?meo|"
        r"yeu nua nguoi|liet nua nguoi|noi ngong dot ngot|noi kho dot ngot|dot ngot kho noi|bat tinh|"
        r"te (?:ran |liet )?nua (?:nguoi|than|mat)|yeu (?:han )?mot ben (?:tay|chan|nguoi)|"
        r"mot ben (?:tay|chan|nguoi|mat) (?:bi )?(?:yeu|liet)|noi (?:khong|kho) (?:ro|thanh) (?:loi|tieng)|"
        r"bi hon me|mat y thuc|(?:goi|lay)(?: mai)? (?:khong|chang) (?:tinh|day)"
    ),
    "bleeding_or_fainting_sign": r"(?:non|oi|oc|hoc) (?:ra )?(?:toan )?mau(?! (?:vang|xanh|trang|nau|cam)\b)|phan den|ngat xiu",
    "seizure_sign": r"co giat(?! (?:mi|mat|co mat|co mi|nhe o mi))|giat kinh phong",
    "possible_toxic_ingestion": (
        r"(?:lo (?:uong|nuot)|(?:uong|nuot) (?:nham|phai)) "
        r"(?:thuoc (?:tru sau|diet co|diet chuot)|nuoc tay rua|hoa chat doc)|"
        # PENDING_CLINICAL_REVIEW: a whole strip or bottle swallowed, or a stated overdose.
        r"(?:uong|nuot) (?:het )?(?:ca|nguyen) (?:vi|lo|hop|chai|bich|nam) thuoc|"
        r"(?:uong|nuot) (?:het )?(?:vi|lo|hop|chai) thuoc ngu|(?:uong|nuot) (?:thuoc )?qua lieu"
    ),
    "choking_or_airway_obstruction": r"nghen tho|hoc di vat|sac (?:thuc an|nuoc|di vat)",
}
# PENDING_CLINICAL_REVIEW: emergencies that need two things said together, or words a
# plain sign list cannot hold. Each follows the NHS page cited in emergency_reply.
# Patterns are written with accents, because accents carry meaning ("và sợ" is not
# "va sọ", "bụng cũng" is not "bụng cứng"). Text typed without accents is matched by the
# same pattern stripped of accents, unless a stricter one is given as the second item.
_HEAD_BLOW = (r"\b(?:(?:té|ngã|va|đập|đụng|bị đánh|trúng)(?: \w+){0,3} (?:đầu(?! (?:gối|ngón))|sọ|ót|gáy|trán|thái dương|màng tang)|chấn thương (?:đầu|sọ não))\b",
              r"\b(?:(?:dap|va) dau|chan thuong (?:dau|so nao))\b")
_FAST = r"(?:đột ngột|bất chợt|tự nhiên|bỗng dưng|đột nhiên|tự dưng)"
_SUDDEN_FLAG = r"\b(?:đột ngột|bất chợt|tự nhiên|bỗng dưng|bỗng|đột nhiên|tự dưng)\b"
RED_FLAGS = (
    # (flag, every one of these must be said and not denied)
    ("snake_bite", (r"\b(?:rắn(?: \w+){0,3} cắn|bị rắn)\b",)),
    ("serious_burn", (r"\b(?:bị (?:bỏng|phỏng)|(?:bỏng|phỏng) (?:nước sôi|lửa|điện|hóa chất|hoá chất|a xít|axit|dầu|mỡ))\b",
                      r"\b(?:cả (?:cánh tay|tay|chân|người|lưng|bụng|mặt|đùi)|nguyên|rộng|mảng lớn|khắp|ở mặt|vùng kín|hóa chất|hoá chất|a xít|axit|điện)\b")),
    ("electric_injury", (r"\bđiện giật\b", r"\b(?:tê|té|bất tỉnh|ngất|bỏng|phỏng|đau ngực|khó thở|lú lẫn|co giật)\b")),
    ("head_injury_warning", (_HEAD_BLOW,
                             r"\b(?:ói|nôn|ngủ li bì|li bì|lơ mơ|bất tỉnh|ngất|co giật|nói (?:khó|ngọng|nhảm)|chảy (?:máu|nước) (?:tai|mũi)|buồn ngủ (?:quá|hoài|díp)|không tỉnh táo)\b")),
    ("severe_bleeding", (r"\b(?:máu (?:chảy|ra|tuôn|phun)|chảy (?:rất )?(?:nhiều )?máu|ra (?:nhiều )?máu)\b",
                         r"\b(?:(?:không|chưa|hông|hổng) cầm(?! nắm)|cầm hoài không (?:được|ngừng)|hoài không (?:ngừng|cầm)|không ngừng|xối xả|tuôn như|phun (?:thành tia|ra|quá trời|mạnh)|máu phun|ướt đẫm)\b")),
    ("pregnancy_emergency", (r"\b(?:có thai|có bầu|mang thai|đang bầu|bầu (?:được )?\d+ (?:tuần|tháng))\b",
                             r"\b(?:đau bụng (?:dữ dội|quằn quại|quá)|đau (?:dữ dội|quằn quại)|ra (?:nhiều )?(?:máu|huyết) (?:nhiều|đỏ|ồ ạt)|ra máu(?=.*đau bụng)|ngất|xỉu|co giật)\b")),
    ("sudden_airway_related_swelling", (
        r"\b(?:sưng (?:cả )?(?:môi|lưỡi|cổ họng|họng|mặt)|(?:môi|lưỡi|cổ họng|mặt)(?: (?!không|chẳng|chưa|hông|hổng|hết)\w+){0,2} sưng)\b",
        r"\b(?:khó thở|thở không|không thở|nghẹn|nuốt (?:không|khó)|khàn tiếng|sau khi (?:ăn|uống|tiêm|chích)|(?:ăn|uống|tiêm|chích)(?: \w+){0,3} xong|ong (?:đốt|chích))\b")),
    # NHS anaphylaxis: a throat that closes up together with itching or hives after food, medicine or a sting.
    ("sudden_airway_related_swelling", (r"\b(?:ăn|uống|tiêm|chích|đốt|cắn)\b", r"\b(?:ngứa|mề đay|mày đay|nổi mẩn|phát ban|nổi ban|dị ứng)\b",
                                        r"\b(?:(?:nghẹn|thít|thắt|nghẹt|vướng|sưng)(?: \w+){0,3} (?:cổ|họng)|(?:cổ|họng)(?: \w+){0,2} (?:nghẹn|thít|thắt|nghẹt|sưng)|khó (?:thở|nuốt)|khò khè)\b")),
    # A sore, swollen throat is common with tonsillitis, so only lips and tongue pair with trouble swallowing.
    ("sudden_airway_related_swelling", (r"\b(?:sưng (?:cả )?(?:môi|lưỡi)|(?:môi|lưỡi)(?: (?!không|chẳng|chưa|hông|hổng|hết)\w+){0,2} sưng)\b",
                                        r"\b(?:khó (?:nuốt|nói)|nuốt vướng)\b")),
    ("sudden_severe_pain", (r"\b(?:đau bụng|bụng đau)\b", r"\b(?:dữ dội|không chịu (?:nổi|được)|quằn quại)\b",
                            r"\b(?:nãy giờ|vừa|mới|" + _FAST + r")\b")),
    ("sudden_severe_pain", (r"\b(?:đau đầu|nhức đầu|đầu(?: \w+){0,3} đau)\b",
                            r"\b(?:chưa bao giờ (?:bị )?(?:đau|nhức)|như sét đánh)\b")),
    ("rigid_abdomen", ((r"\bbụng (?:cứng|gồng cứng)\b", r"\bbung (?:gong cung|cung (?:nhu go|ngac))\b"), r"\bđau\b")),
    ("palpitations_with_faintness", (r"\btim (?:đập (?:nhanh|mạnh|loạn|dồn dập|thình thịch)|loạn nhịp)\b",
                                     r"\b(?:muốn xỉu|sắp xỉu|xỉu|ngất|choáng muốn ngã|đau ngực|khó thở)\b")),
    ("drowsy_child", (r"\b(?:bé|con(?! (?:gì|này))|cháu|trẻ|em bé)\b", r"\bsốt\b",
                      r"\b(?:li bì|khó đánh thức|lơ mơ|gọi không dậy|bỏ bú|không chịu bú|co giật|tím tái)\b")),
    # PENDING_CLINICAL_REVIEW: WHO IMCI general danger signs in a child, with or without a fever.
    ("drowsy_child", (r"\b(?:bé|em bé|cháu|trẻ|thằng (?:bé|cu|nhỏ)|con (?:trai|gái|em|tôi|tui|mình)|(?:con|bé) nhà)\b",
                      r"\b(?:li bì|khó đánh thức|(?:gọi|kêu|lay)(?: mãi| hoài)? (?:không|chẳng)(?: chịu)? (?:dậy|tỉnh)|"
                      r"tím tái|rút lõm(?: lồng)? ngực|bỏ bú(?! bình))\b")),
    ("unresponsive", (r"\b(?:gọi|lay|kêu)(?: mãi| hoài)? (?:không|chẳng) (?:biết|phản ứng|trả lời|tỉnh|dậy|nhúc nhích)\b",)),
    ("unresponsive", (r"\b(?:gọi|lay|kêu)\b[^.!?]{0,30}?\b(?:vẫn|mà vẫn|cũng) (?:không|chẳng) (?:tỉnh|phản ứng|nhúc nhích|cử động)\b",)),
    ("sting_reaction", (r"\b(?:ong|kiến|côn trùng|rết|bọ cạp|nhện|sứa)(?: \w+){0,2} (?:đốt|chích|cắn|chạm)\b",
                        r"\b(?:khó thở|thở (?:không|hổng|rít)|sưng (?:môi|lưỡi|mặt|họng|cổ)|choáng|ngất|xỉu|(?:mẩn|mề đay|phát ban) khắp)\b")),
    ("possible_toxic_ingestion", (
        r"\b(?:ngộ độc (?:nấm|thuốc|hóa chất|hoá chất|cá nóc|khí (?:than|ga|độc))|"
        r"(?:uống|ăn|nuốt|hít)(?: phải| nhầm| lộn)*(?: (?:chai|ly|nguyên chai))? (?:thuốc (?:diệt cỏ|trừ sâu|chuột|tẩy)|nước tẩy|xăng|dầu hỏa|dầu hoả|dầu lửa|dầu hôi|thuốc (?:rầy|sâu|xịt (?:muỗi|côn trùng)|diệt (?:kiến|gián|côn trùng))|nước (?:lau (?:nhà|sàn)|rửa (?:chén|bồn)|thông cống|javel)|nấm (?:độc|lạ)|cá nóc|khí (?:ga|độc)))\b",)),
    ("possible_toxic_ingestion", (
        r"\b(?:(?:bé|cháu|trẻ|con nhỏ|em bé|con(?= (?:tôi|tui|mình|em)\b))(?: (?!(?:không|chưa|chẳng)\b)\w+){0,4} (?:uống|nuốt|ăn) (?:nhầm|lộn) (?:\w+ )?thuốc)\b",)),
    ("non_blanching_rash", (r"\b(?:ban|chấm|nốt|đốm|mẩn)\b",
                            r"\b(?:(?:ấn|đè|ép|miết)(?: \w+){0,3} (?:không|chẳng) (?:lặn|mất|biến mất|phai)|"
                            r"(?:không|chẳng) (?:lặn|mất|phai)(?: \w+){0,2} (?:khi )?(?:ấn|đè|ép))\b")),
    # Fainting or going limp after taking a medicine (NHS anaphylaxis and poisoning pages).
    ("possible_toxic_ingestion", (r"\b(?:uống|tiêm|chích)(?: (?!(?:không|chưa)\b)\w+){0,2} thuốc(?: (?!(?:không|chưa|chẳng|hổng|hết)\b)\w+){0,6} "
                                  r"(?:(?:lả|lịm)(?: người)? đi|ngất|xỉu)\b",)),
    # A medicine meant for someone else, or taken by mistake, followed by feeling unwell.
    ("possible_toxic_ingestion", (
        r"\b(?:uống|nuốt)(?: \w+){0,2} (?:nhầm|lộn|lố|quá liều)\b|"
        r"\b(?:uống|nuốt)(?: \w+){0,3} (?:thuốc|viên|vỉ|toa)(?: \w+){0,4} (?:của|cho) (?:mẹ|má|ba|bố|cha|ông|bà|vợ|chồng|anh|chị|em|bạn|con|cô|chú|bác|dì|người)\b",
        r"\b(?:thuốc|viên|vỉ|toa)\b",
        r"\b(?:choáng|chóng mặt|xỉu|ngất|lơ mơ|khó thở|tim đập|run|vã mồ hôi|lú lẫn|co giật|mệt lả|buồn ngủ quá|ói|nôn|tím)\b")),
    ("severed_or_stabbed", (
        r"\b(?:(?:chém|cắt|cưa|kẹp|máy)(?: \w+){0,3} đứt (?:lìa |rời )?(?:ngón|bàn tay|cánh tay|bàn chân|chân)|"
        r"đứt (?:lìa|rời)|(?:dao|sắt|cây sắt|thanh sắt|kéo|gỗ|mảnh kính)(?: \w+){0,2} đâm (?:vô|vào|thủng|xuyên)(?: \w+){0,1} (?:bụng|ngực|cổ|đầu|lưng|mắt)|"
        r"bị (?:đâm|bắn) (?:vô|vào) (?:bụng|ngực|cổ|đầu))\b",)),
    ("serious_fall_or_crash", (
        r"\b(?:(?:té|ngã|rơi) (?:từ )?(?:trên )?(?:cao|lầu|mái nhà|giàn giáo|cây)|tai nạn (?:giao thông|xe)|đụng xe|tông xe)\b",
        r"\b(?:(?:không|hổng) (?:cử động|nhúc nhích|nhấc|đứng|đi|di chuyển)(?: (?:được|nổi))?|bất tỉnh|ngất|tê (?:hai|cả) chân|đau (?:cổ|lưng|ngực|bụng)(?: \w+){0,2} (?:dữ dội|quá)|chảy máu tai)\b")),
    ("chemical_in_eye", ((
        r"\b(?:mắt(?: \w+){0,3} (?:văng|bắn|dính|vô|vào)(?: phải)? (?:vôi|hóa chất|hoá chất|a ?xít|axit|xút|thuốc tẩy|nước tẩy|xi măng)|"
        r"(?:vôi|hóa chất|hoá chất|a ?xít|axit|xút|thuốc tẩy|nước tẩy|xi măng)(?: \w+){0,2} (?:văng|bắn|vô|vào|dính) (?:trong |vô |vào )?mắt)\b",
        r"\b(?:(?:voi|hoa chat|axit) (?:van|vang|ban) vao mat|mat bi (?:vang|ban) (?:voi|hoa chat|axit))\b"),)),
    ("pregnancy_emergency", ((r"\b(?:vỡ|bể|rỉ|chảy|ra) nước ối\b|\b(?:vỡ|bể|rỉ) ối\b|\b(?:nước ối|ối) (?:vỡ|chảy|bể|rỉ)\b", r"\b(?:vo|be|ri|chay|ra) nuoc oi\b"),)),
    ("pregnancy_emergency", (
        r"\b(?:có thai|có bầu|mang thai|bụng bầu|bà bầu|đang bầu|bầu (?:được )?\d+ (?:tuần|tháng)|thai \d+ (?:tuần|tháng))\b",
        r"\b(?:(?:không|hổng|ít) (?:thấy )?(?:em bé|thai nhi|thai|con|bé) (?:máy|đạp|cử động)|"
        r"(?:em bé|thai nhi|thai|con|bé) (?:không|hổng|ít|ngừng) (?:thấy )?(?:máy|đạp|cử động)|"
        r"ra nước (?:nhiều|ối)|đau(?: bụng)? từng cơn)\b")),
    ("self_harm_risk", (r"\b(?:đòi|dọa|định|muốn|tính)(?: (?!(?:không|chưa|chẳng)\b)\w+){0,3}? (?:tự tử|tự sát|tự vẫn|nhảy lầu|nhảy sông|nhảy cầu|rạch tay|cắt cổ tay)\b",)),
    ("self_harm_risk", ((r"\b(?:muốn|định)(?: \w+){0,3} tự (?:tử|sát|vẫn)\b|\btự vẫn\b",
                         r"\b(?:muon|dinh) uong thuoc tu (?:tu|sat)\b"),)),
    ("drowning", ((r"\b(?:đuối nước|chết đuối|ngạt nước)\b", r"\bbi duoi nuoc\b"),)),
    ("low_blood_sugar_danger", (r"\b(?:đường huyết(?: \w+){0,1} (?:tụt|thấp|hạ)|(?:tụt|hạ) đường(?: huyết)?)\b",
                                r"\b(?:muốn xỉu|sắp xỉu|xỉu|ngất|lơ mơ|lú lẫn|co giật|nói (?:nhảm|đớ))\b")),
    ("very_high_blood_pressure", (r"\bhuyết áp(?: \w+){0,3} (?:(?:1[89]\d|2\d\d)(?: ?/ ?| trên )\d+|2\d\d)\b",
                                  r"\b(?:nhức đầu|đau đầu|đầu(?: \w+){0,2} (?:đau|nhức)|đau ngực|khó thở|mờ mắt|nhìn mờ|tê|yếu|lơ mơ|chóng mặt|ói|nôn)\b")),
    ("pregnancy_emergency", (r"\b(?:trễ|chậm|mất) kinh\b", r"\bđau bụng(?: dưới)?(?: \w+){0,2} (?:dữ dội|quằn quại)\b")),
    ("acute_neurological_or_consciousness_sign", (_SUDDEN_FLAG, r"\bnửa người(?: (?:bên )?(?:trái|phải))?(?: \w+){0,2}? (?:yếu|liệt|tê cứng|đơ)\b")),
    # WHO IMCI: a child who is listless with sunken eyes or who keeps vomiting needs help at once.
    ("drowsy_child", (r"\b(?:bé|em bé|cháu|trẻ|con (?:trai|gái|em|tôi|tui|mình)|(?:con|bé) nhà)\b", r"\b(?:lừ đừ|lờ đờ|mềm oặt)\b",
                      r"\b(?:mắt trũng|ói hoài|nôn hoài|tiêu chảy|không uống được|khóc không (?:ra |có )?nước mắt)\b")),
    ("sudden_severe_pain", (r"\b(?:đau bụng|bụng đau)\b", r"\bdữ dội\b",
                            r"\b(?:bên phải (?:bụng )?dưới|(?:bụng )?dưới (?:bên )?phải|hố chậu phải)\b")),
    ("low_blood_sugar_danger", (r"\b(?:tiểu đường|đái tháo đường)\b", r"\b(?:run(?: tay| rẩy)?|(?:vã|đổ|toát) mồ hôi)\b",
                                r"(?<!muốn )(?<!sắp )\b(?:xỉu|ngất)\b")),
    ("urinary_retention", (r"\b(?:không (?:đi )?(?:tiểu|đái|tè) được|bí (?:tiểu|đái)|(?:tiểu|đái) không (?:được|ra))\b",
                           r"\b(?:bụng(?: dưới)?(?: \w+){0,2} (?:căng|cứng|đau|tức|chướng)|(?:căng|đau|tức|chướng) (?:bụng|bàng quang)|đau (?:quá|dữ))\b")),
    ("young_baby_fever", (r"\b(?:[0-2] tháng tuổi|sơ sinh|(?:mấy|\d) tuần tuổi|(?:bé|con|cháu|trẻ)(?: \w+){0,3} [0-2] tháng(?! (?:nay|rồi|trước|liền|qua)))\b", r"\bsốt\b")),
    ("swallowed_object", (r"\bnuốt(?: phải| nhầm| lộn)*(?: (?:cái|cục|viên|cây|cọng|chiếc)){0,2} (?:đồng xu|nam châm|dị vật|kim|đinh|lưỡi lam|pin)\b",)),
    ("heat_stroke", (r"\bsay (?:nắng|nóng)\b", r"\b(?:nói (?:lảm )?nhảm|lơ mơ|lú lẫn|ngất|xỉu|co giật|mê man)\b")),
    ("blue_lips", (r"\b(?:(?:môi|mặt|đầu ngón tay)(?: \w+){0,1} (?:tím|xanh tái)|tím (?:tái|môi|mặt|hết (?:môi|mặt)))\b",
                   r"\b(?:khó thở|thở (?:không|hổng|rít|gấp)|ngộp|nghẹt thở)\b")),
    ("blood_in_sputum", (r"\b(?:ho|khạc)(?: ra)?(?: \w+){0,2} (?:cục máu|máu cục)\b",)),
    ("high_fever_with_confusion", (r"\bsốt (?:cao|(?:(?:lên|tới|đến) )?4\d)",
                                   r"\b(?:lơ mơ|li bì|mê sảng|lú lẫn|nói nhảm|gọi không (?:biết|dậy))\b")),
)
# Words whose accents matter even more: these are only matched as written.
ACCENTED_FLAGS = (
    ("sudden_vision_loss", r"(?:đột ngột|bỗng dưng|tự nhiên|đột nhiên|tự dưng)[^,.!?]{0,30}(?:mù|không (?:còn )?(?:nhìn )?thấy (?:gì|đường)|mất thị lực)|"
                           r"mắt (?:bị )?mù (?:một|1) bên|mất thị lực"),
    ("acute_neurological_or_consciousness_sign",
     r"(?:đột ngột|bỗng dưng|tự nhiên|đột nhiên|tự dưng)[^.!?]{0,40}(?:nói (?:bị )?(?:đớ|ngọng|líu|nhịu|không ra lời)|cầm[^,.!?]{0,15}không nổi|(?:tay|chân)[^,.!?]{0,15}(?:không (?:cử động|nhấc|giơ) (?:được|lên)|yếu hẳn|liệt))|nói đớ"),
    ("acute_neurological_or_consciousness_sign",  # one side newly weak on waking is a stroke warning sign
     r"(?:ngủ dậy|thức dậy|sáng dậy)[^.!?]{0,30}(?:(?:tay|chân|nửa người)(?: bên)? (?:trái|phải)(?:(?!không|chưa|chẳng)[^,.!?]){0,15}"
     r"(?:yếu|liệt|không (?:nhấc|giơ|cử động) (?:được|lên|nổi))|miệng (?:bị )?méo|nói (?:đớ|ngọng))"),
    ("severe_breathing_difficulty", r"(?:khó thở|thở)[^,.!?]{0,20}không (?:nói (?:nổi|được|thành (?:lời|câu)))"),
    ("acute_neurological_or_consciousness_sign",
     r"(?:mặt|miệng) (?:bị )?(?:méo|xệ|lệch)(?: (?:một|1) bên)?|liệt (?:hai|cả) (?:chân|tay)|liệt (?:một|1) bên"),
    ("possible_toxic_ingestion",
     r"(?:uống|nuốt) (?:hết )?(?:cả |nguyên )?(?:vỉ|lọ|hộp|chai|nắm) (?:thuốc|paracetamol|panadol|hapacol|efferalgan|seduxen)|"
     r"nuốt (?:phải |nhầm )?(?:cục |viên )?pin"),
)

# PENDING_CLINICAL_REVIEW: the situations of data/emergency_checklist.json in everyday words.
def _gap(most):
    """Up to `most` words in between, none of them a denial."""
    return rf"(?: (?!(?:không|chưa|chẳng)\b)\w+){{0,{most}}}?"


_SUDDEN = r"\b(?:đột ngột|bất chợt|tự nhiên|bỗng dưng|bỗng|đột nhiên|tự dưng|thình lình|ngang xương)\b"
# NHS: a headache that is the worst ever, or arrives like a blow, is an emergency.
_WORST_EVER = r"\b(?:đau|nhức)(?: đầu)? (?:nhất|dữ nhất|kinh khủng nhất) (?:từ (?:trước|đó) (?:tới|đến) (?:giờ|nay)|trong đời|đời (?:tui|tôi|mình|em))"
_HEADACHE = rf"\b(?:đau đầu|nhức đầu|đau{_gap(2)} đầu|đầu{_gap(4)} (?:đau|nhức))\b"
_PREGNANT = r"\b(?:có thai|có bầu|mang thai|đang bầu|bầu bì|bà bầu|cấn bầu|bụng bầu|bầu (?:được )?\d+ (?:tuần|tháng)|ngày (?:dự )?sinh|ngày đẻ)\b"
_DIABETES = r"\b(?:tiểu đường|đái tháo đường)\b"
_HFMD = r"\btay chân miệng\b"
_SEVERE = r"(?:dữ dội|dữ lắm|dữ thần|(?<=đau )dữ(?! liệu)|quá trời|thấu trời|không chịu (?:nổi|được)|chịu (?:hết |không )nổi|quằn quại)"
RED_FLAGS += (
    ("acute_neurological_or_consciousness_sign", (  # the face pulled to one side
        rf"\b(?:miệng|mặt){_gap(4)} (?:méo|xệ|quẹo|lệch|giật xọm){_gap(3)} (?:một bên|1 bên|qua bên|sang bên)\b",)),
    ("acute_neurological_or_consciousness_sign", (  # an arm or leg suddenly failing
        _SUDDEN, rf"\b(?:tay|chân){_gap(6)} (?:đơ(?: cứng)?|mất sức|yếu xìu|yếu hẳn|bị liệt|liệt|(?:nhấc|giơ)(?: lên)? không (?:nổi|được|lên)|không (?:nhấc|giơ|cử động)(?: lên)? (?:được|nổi))\b")),
    ("acute_neurological_or_consciousness_sign", (
        rf"\b(?:(?:tê cứng|liệt) nửa người|tê(?: rần)?(?: hết)? (?:một|1|nửa) (?:bên )?người|(?:tay|chân)(?: bên)? (?:trái|phải){_gap(3)} (?:liệt|mất sức|(?:bị )?yếu{_gap(2)} không (?:nhấc|giơ|cử động)))\b",)),
    ("acute_neurological_or_consciousness_sign", (  # speech suddenly failing, not a hoarse throat
        _SUDDEN, rf"\b(?:ngọng|ngọng nghịu|đớ lưỡi|líu lưỡi|nói đớ|nói khó|nói không (?:ra|được|rõ)|không (?:rõ (?:chữ|lời|tiếng))|phát âm không|không (?:thể )?(?:thốt|nói){_gap(3)} (?:được|nên lời|ra câu)|không thể nói chuyện|ú ớ|đớ đớ)\b")),
    ("acute_neurological_or_consciousness_sign", (r"\bđớ lưỡi\b", r"\bkhông (?:thốt|nói)(?: \w+){0,3} (?:được|nên lời|ra)\b")),
    ("acute_neurological_or_consciousness_sign", (  # sudden confusion
        _SUDDEN, r"\b(?:lú lẫn|lẩm cẩm|nói (?:lảm )?nhảm|nói năng lảm nhảm|không (?:nhận ra|biết) (?:ai|người|tui|tôi|mình)|hỏi ai vậy|mất trí|không hiểu gì)\b")),
    ("acute_neurological_or_consciousness_sign", (  # confusion that began today or in the last few days
        r"\b(?:(?:mấy|vài|hai|ba) (?:bữa|hôm|ngày) (?:nay|rày)|mấy nay|hổm rày|hổm nay|nãy giờ|mấy bữa giờ|(?:sáng|trưa|chiều|tối) giờ|hôm nay|bữa nay|sáng nay|trưa nay|chiều nay|tối nay|từ (?:sáng|trưa|chiều|tối|hôm qua))\b",
        r"\b(?:lú lẫn|lẫn lộn(?: hết)?|nói (?:lảm )?nhảm|không (?:còn )?biết ai (?:hết|cả)|(?:không|hổng|hông) (?:còn )?nhận ra (?:ai|người nhà|người thân|con(?: cháu)?|cháu|tui|tôi|mình(?! (?:bị|đã|có|đang)))(?! (?:bị|đã|có|đang)))\b")),
    ("heat_stroke", (r"\b(?:đi nắng|phơi nắng|ngoài nắng|trời nắng|say nắng)\b",
        r"\b(?:da (?:nóng )?(?:khô|đỏ) (?:và |mà )?(?:không|hổng) (?:ra |đổ )?mồ hôi|(?:không|hết) (?:ra|đổ) mồ hôi|da (?:nóng )?khô)\b")),
    ("sudden_vision_loss", (rf"(?:{_SUDDEN}|\b(?:một|1) bên\b)",
        rf"\b(?:mắt{_gap(5)} (?:tối (?:thui|om|sầm|đen)|đen thui|mù|mờ tịt|không (?:còn )?(?:thấy|nhìn thấy) (?:gì|đường))|(?:tối (?:thui|om|sầm)|mù)(?: một bên| 1 bên)? mắt)\b")),
    ("sudden_vision_loss", (r"\bkhông (?:còn )?(?:nhìn )?thấy gì(?: \w+){0,4} mắt\b",)),
    ("sudden_severe_pain", (_HEADACHE, r"\b(?:muốn (?:nổ|bể)|nổ tung|chịu (?:hết |không )nổi|không chịu (?:nổi|được)|chưa (?:bao giờ|từng)|dữ thần|(?:đau|nhức) muốn xỉu)\b")),
    ("sudden_severe_pain", (_HEADACHE, r"\bdữ dội\b", rf"(?:{_SUDDEN}|\bcứu\b|\bchưa (?:bao giờ|từng)\b|\bnổ\b)")),
    ("sudden_severe_pain", (_HEADACHE, _WORST_EVER)),
    ("sudden_severe_pain", (_HEADACHE, _SUDDEN, r"\b(?:búa bổ|sét đánh)\b")),
    ("chest_pain_high_risk", (  # crushing or squeezing chest pain
        rf"\b(?:đau thắt{_gap(1)} ngực|thắt ngực|ngực{_gap(5)} (?:đè nặng|thắt lại|đau thắt|bóp nghẹt|siết)|(?:đè|bóp)(?: nặng| chặt)?(?: lên)?{_gap(1)} ngực|ngực{_gap(5)} (?:ai|vật|cục đá){_gap(3)} đè)\b",)),
    ("chest_pain_high_risk", (r"\bngực\b",
        rf"\b(?:lan|chạy){_gap(2)} (?:qua|sang|ra|lên|xuống|tới|đến){_gap(3)} (?:tay|cánh tay|cổ|hàm)\b")),
    ("severe_breathing_difficulty", (r"\b(?:khó thở|ngộp thở|thở không|nghẹt thở|thở hổn hển|thở rất khó)\b",
        r"\b(?:không (?:thể )?nói (?:được )?(?:hết|trọn) (?:câu|lời)|không (?:hít|thở)(?: \w+){0,2} (?:được|nổi|vô)|nói không (?:ra hơi|được|nổi)|không nói được|thở nặng lắm|khó thở nặng)\b")),
    ("severe_breathing_difficulty", (r"\bkhó thở\b",  # with chest or upper back pain: a clot warning
        r"\b(?:đau(?: \w+){0,3} (?:sau lưng|lưng trên)|(?:ngực|lưng)(?: \w+){0,4} đau nhói)\b")),
    ("severe_breathing_difficulty", (r"\b(?:hen|suyễn)\b",
        r"\b(?:xịt(?: \w+){0,6} (?:không|hổng)(?: thấy)? (?:đỡ|bớt|đỏ|do)|tím tái|nói không (?:được|nổi))\b")),
    ("blue_lips", (rf"\b(?:(?:môi|mặt){_gap(8)} (?:tím(?! nhẹ)(?: tái| ngắt| ngoét)?|xám (?:xịt|ngoét|ngắt|lại))|(?:tím tái|tím ngắt)(?: hết)?(?: cả)? (?:môi|mặt|người)|(?:môi|mặt){_gap(4)} (?:màu (?:tím|xám)|xanh xám))\b",)),
    ("unresponsive", (r"\b(?:xỉu|ngất|lăn đùng)\b[^.!?]{0,60}?\b(?:không(?: thấy)? (?:nhúc nhích|tỉnh|phản ứng|biết gì)|im re)\b",)),
    ("unresponsive", (r"\b(?:xỉu|ngất|té|ngã)\b[^.!?]{0,30}?\bkhông tỉnh(?! táo)\b",)),
    ("sudden_airway_related_swelling", (r"\b(?:(?:uống|ăn|tiêm|chích)(?: \w+){0,2} (?:xong|vô|vào)|sau khi (?:ăn|uống|tiêm|chích))\b",
        r"\b(?:nghẹn cổ|thít lại|khó thở|khó nuốt)\b", r"\b(?:cổ|họng)\b")),
    ("sudden_airway_related_swelling", (rf"\b(?:cổ họng|họng){_gap(3)} thít lại\b", r"\bkhó (?:thở|nuốt)\b")),
    ("non_blanching_rash", (r"\b(?:ban|chấm|nốt|đốm|mẩn)\b",
        r"\b(?:ấn|đè)(?: \w+){0,5}? (?:(?:không|hổng)(?: có)? (?:lặn|mất)|y nguyên|còn nguyên)\b")),
    ("young_baby_fever", (r"\b(?:(?:chưa (?:đầy|được|tới|đến)|dưới) (?:3|ba) tháng)\b", r"\bsốt\b")),
    ("stiff_neck_with_high_fever", (r"\bsốt\b", rf"\b(?:cổ{_gap(3)} (?:cứng(?: ngắc| đơ)?|không cúi)|cứng cổ)\b")),
    ("seizure_sign", (r"\b(?:giật đùng đùng|giật liên hồi|(?:bị|lên cơn) giật(?! mình| mắt| mí| cơ)(?: \w+){0,5}? (?:chưa|không) dứt)\b",)),
    ("head_injury_warning", (r"\b(?:(?:té|ngã) (?:xe|cầu thang|thang)|đụng xe|(?:té|ngã)(?: \w+){0,2} đầu)\b",
        r"\b(?:(?:nước|dịch|máu)(?: trong)?(?: \w+){0,2} (?:ra )?(?:từ |ở )(?:lỗ )?(?:tai|mũi)|(?:lỗ )?tai(?: \w+){0,3} chảy (?:nước|máu|dịch)|mũi(?: thì)? chảy máu|mắt bầm|bầm(?: \w+){0,2} mắt|bất tỉnh|li bì)\b")),
    ("choking_or_airway_obstruction", (r"\b(?:mắc nghẹn|hóc|nghẹn)\b", r"\b(?:tím (?:ngắt|tái)|không thở|thở không (?:được|nổi))\b")),
    ("severe_bleeding", (r"\b(?:máu (?:chảy|ra|tuôn|phun|cứ)|chảy (?:rất )?(?:nhiều )?máu|đứt (?:tay|chân) sâu|máy cắt)\b",
        r"\b(?:bịt(?: \w+){0,3} (?:thấm|không|vẫn)|thấm ra hoài|(?:ép|bịt|đè)(?: \w+){0,2} không (?:cầm|ngừng))\b")),
    ("bleeding_or_fainting_sign", (r"\b(?:ói|nôn|ọc)(?: \w+){0,7}? (?:bã cà phê|đen như|máu đông)\b",)),
    ("sudden_severe_pain", (rf"\b(?:đau bụng|bụng(?: dưới)?{_gap(2)} đau)\b",
        r"\b(?:lả đi|lả người|mệt lả|xây xẩm|không đứng vững)\b")),
    ("pregnancy_emergency", (_PREGNANT, rf"\b(?:đau bụng|bụng(?: dưới)?{_gap(2)} đau)\b",
        rf"(?:{_SEVERE}|\b(?:lả|chóng mặt|xỉu|ngất)\b)")),
    ("pregnancy_emergency", (_PREGNANT, r"\bra (?:\w+ )?máu\b")),
    ("pregnancy_emergency", (_PREGNANT, rf"\b(?:mờ mắt|nhìn{_gap(5)} mờ|mắt{_gap(3)} (?:mờ|không rõ))\b")),
    ("pregnancy_emergency", (_PREGNANT, _HEADACHE, rf"\b(?:(?:mặt|tay chân|tay){_gap(3)} sưng|sưng (?:phù )?(?:mặt|tay)|kinh khủng|dữ dội|muốn nổ)\b")),
    ("testicle_pain", (r"\b(?:tinh hoàn|hòn dái|hòn bi|bìu)\b", r"\b(?:đau|nhói|thốn|buốt)\b",
        rf"(?:{_SUDDEN}|{_SEVERE}|\b(?:muốn xỉu|không đi lại|sưng to|đau (?:buốt|quá|như)|ói|nôn|ngã(?: xuống)?)\b)")),
    # NHS heart attack: the pain may spread to the shoulder too, or come with a numb arm.
    ("chest_pain_high_risk", (rf"\b(?:đau (?:ở )?ngực|ngực{_gap(3)} (?:đau|tức|nặng))\b",
        rf"\b(?:(?:lan|chạy){_gap(2)} (?:qua|sang|ra|lên|xuống|tới|đến){_gap(2)} vai|(?:tay|cánh tay)(?: trái)?(?: cũng)?(?: bị)? tê(?! tê))\b")),
    # Severe chest pain happening now is treated as an emergency; the severity must belong to the chest.
    ("chest_pain_high_risk", (rf"\b(?:đau (?:ở )?ngực(?: (?:bên )?(?:trái|phải))?|ngực(?: (?:bên )?(?:trái|phải))?{_gap(2)} (?:đau|tức)){_gap(2)} "
                              rf"(?:dữ dội|dữ lắm|dữ thần|quằn quại|không chịu (?:nổi|được)|chịu (?:hết |không )nổi)\b|"
                              rf"\bđau (?:dữ dội|dữ lắm|dữ thần|quằn quại)(?: (?:ở|vùng))? ngực\b",)),
    ("severed_or_stabbed", (r"\bđứt (?:cả|luôn|mất|lìa|rời|lả)(?: (?:một|1|hai|2))? (?:ngón|bàn tay|bàn chân)\b",)),
    # A knock to the head, then blood or fluid from the ear or nose.
    ("head_injury_warning", (r"\b(?:(?:đập|va|đụng)(?: \w+){0,1} đầu|(?:té|ngã)(?: \w+){0,2} đầu)\b",
        r"\bchảy (?:máu|nước)(?: trong)?(?: (?:ở|từ|ra))?(?: lỗ)? (?:tai|mũi)\b|\bbầm(?: \w+){0,2} mắt\b")),
    ("choking_or_airway_obstruction", (r"\b(?:hóc|mắc nghẹn)\b", r"\bkhó thở\b")),
    # NHS ectopic pregnancy: a late period with tummy pain and faintness.
    ("pregnancy_emergency", (r"\b(?:(?:trễ|chậm|mất) kinh|chưa (?:về|có) kinh)\b", rf"\b(?:đau bụng|bụng(?: dưới)?{_gap(2)} đau)\b",
        r"\b(?:choáng|chóng mặt|xỉu|ngất|lả)\b")),
    ("self_harm_risk", (r"\b(?:muốn|định|đòi|dọa|tính)(?: (?!(?:không|chưa|chẳng)\b)\w+){0,2}? (?:làm hại|hại|làm đau) (?:bản thân|chính mình)\b",)),
    ("diabetic_emergency", (_DIABETES, r"\b(?:lơ mơ|lờ đờ|không tỉnh táo|(?:nói (?:năng )?)?lảm nhảm|mùi trái cây|li bì|hôn mê)\b")),
    ("low_blood_sugar_danger", (r"\b(?:hạ đường|đường huyết(?: \w+){0,1} (?:tụt|thấp|hạ))\b", r"\b(?:lờ đờ|không biết gì)\b")),
    ("blood_in_sputum", (rf"\b(?:ho|khạc) (?:ra|nguyên|một|toàn|cả){_gap(3)} máu\b",)),
    ("fever_with_bleeding", (r"\bsốt\b", r"\b(?:chân răng|nướu|lợi)(?: \w+){0,2} chảy máu\b")),
    ("dengue_warning", (r"\bsốt xuất huyết\b", rf"\b(?:đau bụng(?: \w+){{0,2}} (?:nhiều|{_SEVERE})|ói (?:hoài|liên tục|không ngừng|quá trời)|nôn(?: ói)? (?:liên tục|không ngừng))\b")),
    ("dengue_warning", (r"\b(?:hết sốt|sốt(?: \w+){0,4} hết)\b",
        r"\b(?:lừ đừ|đừ đừ|lờ đờ|bứt rứt|(?:tay chân|người)(?: \w+){0,2} lạnh (?:ngắt|toát|lạnh)|tay chân lạnh)\b")),
    # WHO: severe belly pain or vomiting that will not stop, as a fever goes, is a warning sign even before dengue is named.
    ("dengue_warning", (r"\b(?:hết sốt|(?:đỡ|bớt|giảm) sốt|sốt(?: \w+){0,4} hết)\b",
                        r"\b(?:đau bụng (?:dữ(?: dội| lắm)?|quằn quại)|(?:ói|nôn) (?:hoài|liên tục|không ngừng))\b")),
    ("seizure_sign", (r"\b(?:giật giật|giật đùng đùng|(?:người|bé|cháu|con)(?: nó| bé)? giật)\b",
                      r"\b(?:mắt(?: nó| bé| cháu)? (?:trợn|đảo ngược)|trợn (?:mắt|ngược|trắng)|sùi bọt mép|cứng (?:cả )?người|người cứng đờ)\b")),
    ("possible_toxic_ingestion", (r"\băn(?: phải| nhầm| lộn)?(?: \w+)? nấm (?:dại|rừng|lạ|độc|hái|mọc)\b",
                                  r"\b(?:ói|nôn|mửa|đau bụng|tiêu chảy|đi (?:cầu|ngoài)|chóng mặt|lơ mơ|co giật|buồn nôn|vã mồ hôi)\b")),
    ("hfmd_warning", (_HFMD, r"\b(?:giật mình|chới với|run(?: rẩy| bần bật)?|loạng choạng|xiêu vẹo)\b")),
    ("hfmd_warning", (_HFMD, r"\b(?:sốt cao (?:không|hoài|miết)|sốt (?:hoài|miết)|(?:không|chẳng) hạ|ói (?:nhiều|liên tục|dữ|quá trời)|thở (?:nhanh|gấp|mệt|thấy mệt))\b")),
    ("possible_toxic_ingestion", (
        r"\b(?:uống|nuốt|ăn) (?:lỡ |nhầm |lộn |trúng |phải )+(?:(?:chai|ly|chén|nguyên chai) )?(?:dầu hôi|dầu hỏa|xăng|hóa chất|hoá chất|chất tẩy|thuốc (?:diệt|trừ|rầy|sâu))\b",)),
    ("possible_toxic_ingestion", ((
        r"\b(?:(?:uống|nốc|nuốt)(?: \w+){0,2} (?:cả|nguyên|hết sạch|hết) (?:vỉ|lọ|hộp|chai|đống|nắm) thuốc(?! bổ)(?: ngủ)?|(?:uống|nốc|nuốt)(?: \w+){0,3} (?:quá nhiều thuốc(?! bổ)|đống thuốc))\b",
        r"\b(?:(?:uong|noc|nuot)(?: \w+){0,3} (?:qua nhieu thuoc(?! bo)|dong thuoc)|(?:uong|noc|nuot)(?: \w+){0,2} (?:ca|nguyen|het sach) (?:vi|lo|hop|chai|nam) thuoc)\b"),)),
    ("serious_burn", (r"\b(?:hóa chất|hoá chất|a ?xít|axit|xút)(?: \w+){0,2} (?:văng|bắn|tạt|dính|đổ)(?: \w+){0,2} (?:mặt|người|tay|chân)\b",)),
    ("chemical_in_eye", (r"\b(?:hóa chất|hoá chất|a ?xít|axit|xút|vôi|thuốc tẩy)(?: \w+){0,2} (?:văng|bắn|tạt)(?: trúng)? mắt\b",)),
    ("electric_injury", (r"\bđiện giật\b", r"\b(?:tức ngực|ôm ngực|thở dốc|choáng váng)\b")),
    ("drowning", (r"\b(?:vớt(?: \w+){0,4} (?:đuối nước|dưới nước|lên)|người đuối nước)\b", r"\b(?:ho|khó thở|đuối|bất tỉnh|tím)\b", r"\bnước\b")),
    ("serious_fall_or_crash", (r"\b(?:(?:té|ngã) (?:xe|thang|cầu thang|từ(?: trên)? cao|trên gác))\b",
        rf"\b(?:(?:không|hổng) (?:cử động|nhúc nhích)|đau{_gap(1)} (?:cổ|lưng){_gap(2)} {_SEVERE})\b")),
    ("severed_or_stabbed", (r"\b(?:dao|vật nhọn|cây nhọn|sắt|kéo)(?: \w+){0,2} đâm sâu (?:vô|vào)\b",)),
    ("heat_stroke", (r"\b(?:đi nắng|phơi nắng|ngoài nắng|say nắng)\b", r"\b(?:nói (?:lảm )?nhảm|lơ mơ|li bì|muốn xỉu|ngất|mê man)\b", r"\bnóng\b")),
    ("rigid_abdomen", (r"\bbụng\b[^.!?]{0,40}?\b(?:cứng (?:ngắt|ngắc|đơ|như)|gồng cứng)\b", r"\b(?:đau|(?:không cho )?ai(?: mà)? (?:đụng|chạm|rờ))\b")),
    ("heavy_rectal_bleeding", (r"\bphân(?: \w+){0,3}? đen (?:thui |sì )?như\b",)),
    ("heavy_rectal_bleeding", (rf"\bđi (?:cầu|tiêu|ngoài){_gap(4)} máu{_gap(3)} (?:rất nhiều|quá trời|xối xả)\b",)),
    ("heavy_rectal_bleeding", (rf"\bđi (?:cầu|tiêu|ngoài){_gap(3)} (?:toàn máu|(?:rất )?nhiều máu|hắc ín)\b",)),
)
# Asking how something is prevented or treated, or an old episode that has healed, is not an emergency.
# A sign that stopped a moment ago still is one (NHS: stroke signs that have gone still need 999).
_ASKS_ONLY = re.compile(r"\b(?:lam (?:sao|the nao) (?:de )?(?:phong|so cuu|chua)|cach (?:phong|so cuu)|phong tranh|"
                        r"co chua duoc khong|bam sinh|thuoc bo|thuoc sat|co phai (?:la )?(?:bi )?(?:ngat(?: xiu)?|co giat|ho ra mau) khong)\b")
_HAPPENING = re.compile(r"\b(?:dang|vua|nay gio|bay gio|cuu (?:tui|toi|em|minh|voi))\b")
_OVER = re.compile(r"(?=.*\b(?:tuan truoc|thang truoc|hom truoc|hoi truoc|lau roi)\b)(?!.*\b(?:nhung|lai bi|tai phat)\b)"
                   r".*\b(?:da (?:lanh|khoi|het)|(?:gio|nay) (?:da )?(?:lanh|khoi|het|tinh tao|binh thuong))\b")


def not_current(sentence):
    plain = _plain(sentence.lower())
    return bool(_OVER.search(plain) or _ASKS_ONLY.search(plain) and not _HAPPENING.search(plain))


def _plain(text):
    """Strip accents one letter for one letter, so match positions stay valid."""
    return "".join(unicodedata.normalize("NFD", char)[0] for char in text).replace("đ", "d").replace("Đ", "D")


def told_red_flags(text):
    """red_flags, but nothing for a supposed or long past situation."""
    # "Đau ngực dữ dội, tui muốn hỏi" still tells; only what comes after "muốn hỏi" is the thing asked about.
    text = re.sub(r"(?i)\b(?:muốn hỏi|muon hoi)\b(?!\s*[,:])[^.!?;]*", "", text)
    if re.search(r"\b(?:neu|gia su|hoi ve|la gi)\b|" + DISTANT_HISTORY, fold_assertions(text, preserve_kinship=True)):
        return []
    return red_flags(text)


def red_flags(text):
    """Emergencies spelt out in everyday words; a denied sign never counts."""
    written = unicodedata.normalize("NFC", text).lower()
    written = " ".join(part for part in re.split(r"(?<=[.!?;])\s+", written) if not not_current(part))
    accented = written != _plain(written)  # decided before "ko" is spelled out below
    written = re.sub(r"\b(?:hổng|hông(?! (?:lưng|trái|phải))|hok|hem|ko)\b", "không", written)
    written = re.sub(BEGINNING, r"\1", written)
    plain = _plain(written)
    found = []
    for flag, patterns in RED_FLAGS:
        matches = []
        for pattern in patterns:
            strict = pattern if isinstance(pattern, tuple) else (pattern, _plain(pattern))
            regex, haystack = (strict[0], written) if accented else (strict[1], plain)
            matches.append(next((m for m in re.finditer(regex, haystack) if asserted(plain[:m.end()], m)
                                 and not (flag == "drowning" and re.search(r"\b(?:xem|phim|tin tuc|doc bao|truyen)\b", plain))
                                 and not (flag in ("drowning", "possible_toxic_ingestion")
                                          and re.search(r"\b(?:so|tranh|phong(?: ngua| tranh| chong)?)(?: (?:bi|la))*\s*$", plain[:m.start()]))
                                 # "Sợ bị rắn cắn khi đi rừng" is a worry about later, not a bite.
                                 and not (flag == "snake_bite" and re.search(r"\b(?:so|tranh|phong)(?: bi)?\s*$", plain[:m.start()])
                                          and re.search(r"\b(?:khi|luc) (?:di|vo|vao|o|lam)\b", plain[m.end():]))), None))
        if all(matches):
            found.append(flag)
    for flag, pattern in ACCENTED_FLAGS:
        match = re.search(pattern, written)
        if match and not re.search(r"(?:không|chưa|chẳng|nếu)(?: (?:bị|có|phải))?\s*$", written[:match.start()]):
            found.append(flag)
    return found


EYE_TWITCH = re.compile(r"\b(?:mi mat|mi|mat|co mat|bap (?:chan|tay))(?: (?:trai|phai))?(?: (?:cua )?(?:toi|tui|minh|em))?"
                        r"(?: (?:cu|bi|hay|dang))*\s*$")
SIGN_MENTION = re.compile(r"\b(?:" + "|".join(SIGNS.values()) + r")\b|" + SWALLOWING_INABILITY.pattern)
INFORMATION_CUE = re.compile(r"\b(?:la gi|co nguy hiem khong|trieu chung cua|hoi ve|co lay khong|co phai (?:do|vi))\b")
SELF_REPORT = re.compile(r"\b(?:toi|tui|minh|em) (?:hien |gio )?(?:dang|vua|bi|thay|dau|kho tho|ho|khong nuot|nuot)\b|"
                         r"\b(?:dau|nguc|mui|moi|luoi|mieng) (?:toi|tui|minh|em)\b")
RETURN_TO_REPORT = re.compile(
    r"\b(?:vi|do|nhung|ma|con)\s+(?=(?:(?:toi|tui|minh|em) )?(?:dang|vua|hien tai|hien gio|bay gio|"
    r"gio|ngay luc nay|thuc ra|that ra)\b)"
)
NORMAL_BREATHING = re.compile(
    r"(?:^\s*|\b(?:gio|hien (?:gio|tai)|van) )(?:da |van |lai )?tho binh thuong\b"
)


def safety_report(text):
    """Mask a question's introductory phrase while retaining the reported facts and offsets."""
    if not INFORMATION_CUE.search(fold_assertions(text)):
        return text
    folded = search_view(dialect_view(TextView.from_text(text)))
    masked = list(text)
    for sentence in folded.split(r"[!?;]|\.(?!\d)"):
        if not (cue := INFORMATION_CUE.search(sentence.text)):
            continue
        actual = RETURN_TO_REPORT.search(sentence.text, cue.end())
        if actual:
            end = actual.end()
        elif not SELF_REPORT.search(sentence.text):
            end = len(sentence.text)
        else:
            continue
        if span := sentence.span(0, end):
            start, stop = span
            masked[start:stop] = " " * (stop - start)
    return "".join(masked)


def safety_check_is_current(conv):
    asked = conv.get("safety_question")
    return asked is not None and (asked is True or asked == conv.get("turn_count", 0) - 1)


def safety_case(conv, understood):
    """Retain precautions for locally observed possible signs without confirming them."""
    possible = [item for item in understood.get("mentions", ())
                if item.get("assertion_reason") == "tentative_current_report" and item["state"] == "unknown"
                and item.get("method") != "semantic_reconciled"]
    if not possible:
        return conv
    present = set(conv["confirmed_symptoms"])
    return {**conv, "confirmed_symptoms": list(present | {item["code"] for item in possible}),
            "intensities": {**{item["code"]: item["intensity"] for item in possible}, **conv["intensities"]},
            "facts": {**conv["facts"], **{item["code"]: {"state": "present"}
                                        for item in possible if item["code"] not in present}}}


def asserted(clause, match):
    # Scope the negative cue to this sign, including a list such as “không X hay Y”.
    prefix = re.split(r"\b(?:roi|van|lai|dot nhien|bat dau|chuyen sang|nhung|thi thay|thi bi)\b", clause[:match.start()])[-1]
    prefix = re.sub(r"\b(?:khong|chua) (?:biet|ro) (?:tai sao|vi sao|nguyen nhan|sao)\b", "", prefix)
    if re.search(r"\b(?:khong|chua|chang|het|khoi|phu nhan)(?: (?:he|phai|con|co|bi|thay|nghi|dang|dinh|muon|bao gio|dot ngot))*\s*$", prefix):
        return False
    if re.search(r"\b(?:khong|chua|het)\b.*\b(?:hay|hoac)\s*$", prefix):
        return False
    return not re.match(r"\s+(?:la )?(?:khong co|da het|la gi)\b", clause[match.end():])


_TRIGGER = re.compile(r"\b(?:di ung|me day|noi man|phat ban|ong (?:dot|chich)|sau khi (?:uong|an|tiem|chich)|"
                      r"(?:uong|an|tiem|chich)(?: \w+){0,3} xong|(?:uong|tiem) thuoc|an (?:hai san|tom|cua|dau phong|do la))\b")
_SWOLLEN = re.compile(r"\b(?:(?:moi|luoi|co hong|hong)(?: (?!khong|chang|chua|hong|het)\w+){0,2} sung|sung (?:ca )?(?:moi|luoi|co hong|hong))\b")
_HARD_TO_BREATHE = re.compile(r"\b(?:kho tho|tho rit|nghet tho|nuot (?:kho|khong))\b")


def anaphylaxis_story(text, conv):
    """NHS anaphylaxis: swelling lips or hard breathing after a medicine, food, sting or rash, however many turns it took."""
    said = fold_assertions(text)
    if re.search(r"\bhông\b", text.lower()):  # hip, or the southern "no": not a throat
        said = re.sub(r"(?<!co )\bhong\b", "khong", said)
    swelling = any(asserted(said, m) for m in _SWOLLEN.finditer(said))
    breathing = any(asserted(said, m) for m in _HARD_TO_BREATHE.finditer(said))
    if not (swelling or breathing) or re.search(r"\b(?:neu|gia su)\b", said):
        return False
    story = fold_assertions(" . ".join([row["content"] for row in conv.get("messages", ()) if row.get("role") == "user"] + [text]))
    if not _TRIGGER.search(story):
        return False
    return swelling or any(asserted(story, m) for m in _SWOLLEN.finditer(story)) or bool(re.search(r"\b(?:noi man|me day|phat ban)\b", story))


def assess_safety(text, conv):
    present = set(conv["confirmed_symptoms"])
    flags = []
    if "shortness_of_breath" in present and conv.get("intensities",{}).get("shortness_of_breath",1) >= 1.15:
        flags.append("severe_breathing_difficulty")
    if {"chest_pain", "sweating"} <= present:
        flags.append("chest_pain_with_sweating")
    if {"chest_pain", "shortness_of_breath"} <= present:
        flags.append("chest_pain_with_breathing_difficulty")
    # The head was named a few turns ago; "it is now the worst ever, like a blow" still means the head.
    if "headache" in present and not re.search(r"\b(?:răng|bụng|lưng|ngực|khớp|gối|chân|tay|họng|tai|mắt)\b", text.lower()):
        typed = unicodedata.normalize("NFC", text).lower()
        if not re.search(r"\b(?:không|hổng|hông|chưa) (?:phải |bị )?(?:đau|nhức)", typed) and (
                re.search(_WORST_EVER, typed) or (re.search(_SUDDEN, typed) and re.search(r"\b(?:búa bổ|sét đánh)\b", typed))):
            flags.append("sudden_severe_pain")
    if "blood_in_sputum" in present:
        flags.append("blood_in_sputum")
    # PENDING_CLINICAL_REVIEW: WHO lists bleeding gums or nose among severe dengue signs, often after the fever goes.
    said = fold_assertions(text)
    feverish = ({"fever", "high_fever"} & (present | set(conv.get("resolved_symptoms", ())))
                or any(asserted(said, m) for m in re.finditer(r"\bsot\b(?! (?:ruot|sang))", said)))
    if feverish and any(asserted(said, m) for m in re.finditer(r"\bchay mau (?:chan rang|nuou|loi|cam|mui)\b", said)):
        flags.append("fever_with_bleeding")
    # The same warning a turn or more after the fever was told.
    gone = ("fever" in conv.get("resolved_symptoms", ()) or "high_fever" in conv.get("resolved_symptoms", ())
            or re.search(r"\b(?:het|do|bot|giam) sot\b", said))
    if feverish and gone and any(asserted(said, m) for m in re.finditer(
            r"\bdau bung (?:du(?: doi| lam)?|quan quai)\b|\b(?:oi|non) (?:hoai|lien tuc|khong ngung)\b", said)):
        flags.append("dengue_warning")
    if ((present & {"itching", "skin_rash"} or re.search(r"\bdi ung\b", said))
            and any(asserted(said, m) for m in re.finditer(r"\b(?:sung (?:ca )?(?:moi|luoi)|(?:moi|luoi)(?: voi| va)?(?: (?!khong|chang|chua|hong|het)\w+)? sung)\b", said))
            and "sudden_airway_related_swelling" not in flags):
        flags.append("sudden_airway_related_swelling")
    if {"stiff_neck", "high_fever"} <= present:
        flags.append("stiff_neck_with_high_fever")
    if anaphylaxis_story(text, conv):
        flags.append("sudden_airway_related_swelling")
    swallowing = swallowing_difficulty_state(text, allow_other_subject=True)
    if swallowing and swallowing["state"] == "present" and swallowing["temporal"] == "current":
        if swallowing["inability"]:
            flags.append("inability_to_swallow")
        elif "shortness_of_breath" in extract_symptoms_with_context(text, allow_other_subject=True)["confirmed"]:
            flags.append("swallowing_with_breathing_difficulty")
    # Preserve the accented distinction between fainting (ngất) and congestion (ngạt).
    written = unicodedata.normalize("NFC", text)
    if not re.search(r"\b(?:chán|sống|đời|tuyệt vọng|một mình|chan|song)\b|buồn(?! (?:ngủ|cười))", written, re.I):
        written = HYPERBOLE.sub(lambda m: (m.group(1) or m.group(2)) + " quá", written)
    normalized = re.sub(r"\bngất\b(?!\s+xỉu)", "ngất xỉu", written, flags=re.I)
    # "hôn mê" có dấu; dạng không dấu trùng với "hơn mẹ".
    normalized = re.sub(r"\bhôn mê\b", "bị hôn mê", normalized, flags=re.I)
    # "màu" (colour) folds into the same letters as "máu" (blood).
    normalized = re.sub(r"\bmàu\b", "màuu", normalized, flags=re.I)
    folded = fold_assertions(normalized, preserve_kinship=True)
    clauses = [part for segment in assertion_clauses(folded) for part in re.split(
        r"\broi\s+(?=(?:toi|tui|minh|em|dot ngot|bat chot|thay|bi|bat dau|dau|nguc|non)\b)", segment)]
    stale = [fold_assertions(part, preserve_kinship=True) for part in re.split(r"(?<=[.!?;])\s+", normalized)
             if not_current(part)]
    previous_chest = previous_pressure = False
    for index, clause in enumerate(clauses):
        carried_chest, previous_chest = previous_chest, False
        carried_pressure, previous_pressure = previous_pressure, False
        clause = re.sub(r"\bmuon hoi\b(?!\s*[,:]).*$", "", clause)
        if re.search(r"\b(neu|gia su|hoi ve|la gi)\b",clause):
            continue
        if (re.search(DISTANT_HISTORY, clause)
                and not re.search(r"\b(?:van|tai phat|moi bi|dang bi|lai bi|tu (?:nam ngoai|hoi (?:do|truoc)))\b", clause)):
            continue
        if any(asserted(clause, m) and not re.search(r"\bcuoi\s*$", clause[:m.start()])
               for m in SELF_HARM.finditer(clause)):
            flags.append("self_harm_risk")
        # Negation of a symptom differs from 'I do not know why it hurts'.
        symptom=re.search(r"\b(?:dau|nhuc|nhoi)\b",clause)
        negative=bool(symptom and re.search(r"\b(?:khong|khong co|khong bi|het|da het|da khoi)\s*$",clause[:symptom.start()]))
        pain=bool(re.search(r"\b(?:dau|bung|tran|thai duong)\b",clause))
        sudden=bool(re.search(r"\b(?:dot ngot|bat chot|tu nhien)\b",clause)) and not re.search(
            r"\bkhong (?:phai )?(?:dot ngot|bat chot|tu nhien)\b",clause)
        severe=bool(re.search(r"\b(du doi|rat nang|cuc ky dau)\b",clause)) and not re.search(r"khong (?:he )?(?:du doi|rat nang|cuc ky dau)",clause)
        if symptom and pain and not negative and sudden and severe:
            flags.append("sudden_severe_pain")
        previous_chest = any(asserted(clause, match) for match in CHEST.finditer(clause))
        if "chest_pain" in present and not {"shortness_of_breath", "sweating"} & present:
            radiates = any(asserted(clause, match) and (previous_chest or (
                           carried_chest and re.fullmatch(r"\s*(?:con dau |dau )?", clause[:match.start()])))
                           for match in RADIATION.finditer(clause))
            previous_pressure = previous_chest and (sudden or any(
                asserted(clause, match) for match in PRESSURE.finditer(clause)))
            ongoing = PERSISTENT.search(clause)
            continuation = bool(ongoing and carried_pressure and re.fullmatch(
                r"\s*(?:(?:hon|khoang|da) )?\d+\s+(?:phut|gio)(?: roi)?\s*", clause[:ongoing.start()]))
            if radiates or (ongoing and (previous_pressure or continuation)):
                flags.append("chest_pain_high_risk")
        if ("bloody_stool" in present and re.search(r"\b(?:phan|dai tien|di ngoai|di cau|bon cau)\b", clause)
                and any(asserted(clause, match) for match in HEAVY_BLEEDING.finditer(clause))):
            flags.append("heavy_rectal_bleeding")
        for flag, pattern in SIGNS.items():
            if any(clause.strip(" .,!?;") in part for part in stale):
                break
            if flag == "sudden_airway_related_swelling" and not sudden:
                continue
            matches = re.finditer(r"\b(?:" + pattern + r")\b", clause)
            if flag == "choking_or_airway_obstruction" and "shortness_of_breath" not in present:
                # A recurrent cough on swallowing or a recovered episode is not proof of current obstruction.
                recurrent = re.search(r"\b" + RECURRENT_CHOKING + r"\b", clause)
                later_normal = any(NORMAL_BREATHING.search(part) for part in clauses[index + 1:])
                matches = (match for match in matches if match[0] not in {"sac nuoc", "sac thuc an"}
                           or not (recurrent or later_normal or NORMAL_BREATHING.search(clause[match.end():])))
            if flag == "seizure_sign":
                # Giật mí mắt hoặc giật cơ cục bộ không phải cơn co giật.
                matches = (match for match in matches if not EYE_TWITCH.search(clause[:match.start()]))
            if any(asserted(clause, m) for m in matches):
                flags.append(flag)
    flags += told_red_flags(text)
    if safety_check_is_current(conv) and short_answer_state(text) == "confirmed":
        flags.append("self_harm_risk")
    return {"urgent": bool(flags), "flags": sorted(set(flags)), "review_status": "research_unvalidated"}


# PENDING_CLINICAL_REVIEW: NHS asks for an urgent (same day) assessment for these, short of 999.
_HOURS = r"(?:(?:\d+|một|hai|ba|bốn|cả|suốt|nguyên) (?:ngày|buổi|đêm)(?: nay| rồi)?|từ (?:sáng|trưa|chiều|hôm qua|tối qua)(?: tới giờ| đến giờ| tới nay| đến nay)?)"
REVIEW_SIGNS = (
    ("lower_right_abdominal_pain", "https://www.nhs.uk/conditions/appendicitis/",
     r"(?=.*(?:đau|quặn|nhức))(?=.*\b(?:bụng(?: dưới)? (?:bên |phía )?phải|bên phải bụng dưới|hố chậu phải|hạ vị(?: bên)? phải)\b)"),
    ("lower_right_abdominal_pain", "https://www.nhs.uk/conditions/appendicitis/",
     r"(?!.*\blưng\b)(?=.*\b(?:bụng|rốn)\b)(?=.*\b(?:bên phải (?:phía |ở )?dưới|dưới (?:ở )?(?:bên )?phải)\b)"),
    ("no_urine", DEHYDRATION_SOURCE,
     rf"\b(?:(?:{_HOURS}|cả buổi)(?: \w+){{0,2}}? (?:không|chưa)(?: \w+){{0,2}}? (?:đi )?(?:tiểu|đái|tè)(?! (?:buốt|rát|nhiều|đêm|ra máu|lắt))|"
     rf"(?:không|chưa) (?:thể |chịu |thấy )?(?:đi )?(?:tiểu|đái|tè)(?: được)?(?: miếng nào| lần nào)? (?:cả|suốt|nguyên|từ) (?:ngày|buổi|đêm|sáng|trưa)|"
     rf"(?:không|chưa) (?:thể |thấy )?(?:đi )?(?:tiểu|đái|tè) (?:được|ra)(?! (?:nhiều|hết)))\b|\bbí tiểu\b|"
     rf"\bmắc (?:tiểu|đái)\b[^.!?]{{0,30}}?\bkhông (?:ra|được)\b"),
    ("one_leg_swelling", "https://www.nhs.uk/conditions/deep-vein-thrombosis-dvt/",
     r"(?=.*\b(?:sưng|phù)\b)(?!.*\b(?:trật|bong gân|bị té|bị ngã|va đập|đụng trúng|đụng phải|bị đụng|đụng xe|cả hai|hai bên|hai bắp|hai chân)\b)"
     r"(?:(?=.*\b(?:bắp chân|bắp chuối)\b)|(?=.*\bchân\b)(?=.*\b(?:một|1) bên\b)(?=.*\b(?:nóng|đau|nhức|ấm ấm|đỏ)\b)|(?=.*\b(?:sưng|phù) (?:một|1) (?:bên )?chân\b)|(?=.*\bchân\b)(?=.*\b(?:tự nhiên|đột nhiên)\b)(?=.*\bnóng\b))"),
)


_MOVED_LOW_RIGHT = (r"(?!.*\b(?:lưng|ngực|chân|gối|đùi|tay|vai|răng|hàm)\b).*\b(?:chuyển|dời|chạy|lan|qua|sang|xuống|đau|nhói)\b.{0,20}"
                    r"\b(?:bên phải (?:phía |ở )?dưới|dưới (?:ở )?(?:bên |phía )?phải|hố chậu phải)\b")


def note_review_signs(text, case):
    written = unicodedata.normalize("NFC", text).lower()
    typed_bare = written == _plain(written)  # no accents typed: read the rules without accents too
    written = re.sub(r"\b(?:hổng|hông(?! (?:lưng|trái|phải))|hok|hem|ko)\b", "không", written)
    if typed_bare:
        written = _plain(written)
    for sign, source, pattern in REVIEW_SIGNS:
        skipped = r"\b(?:nếu|là gì|hồi trước|đã (?:khỏi|hết)|phòng ngừa)\b"
        denied = r"\b(?:không|chưa|chẳng|hết)(?: (?:bị|còn|có))? (?:đau|sưng|phù)\b"
        if typed_bare:
            pattern, skipped, denied = _plain(pattern), _plain(skipped), _plain(denied)
        for clause in re.split(r"[.!?;]", written):
            if re.search(pattern, clause) and not re.search(skipped, clause) and not re.search(denied, clause):
                case.setdefault("review_signs", {})[sign] = source
    moved = _plain(_MOVED_LOW_RIGHT) if typed_bare else _MOVED_LOW_RIGHT
    if "abdominal_pain" in case.get("confirmed_symptoms", ()) and any(re.match(moved, part) for part in re.split(r"[.!?;]", written)):
        case.setdefault("review_signs", {})["lower_right_abdominal_pain"] = "https://www.nhs.uk/conditions/appendicitis/"
    return case


def medical_review(conv):
    """Return current signs needing an assessment outside the adult ranking."""
    present = set(conv["confirmed_symptoms"])
    items = []
    if "blood_in_urine" in present:
        items.append({"sign": "blood_in_urine", "action": "same_day", "source": URINE_SOURCE})
    if "bloody_stool" in present:
        items.append({"sign": "bloody_stool", "action": "same_day" if "diarrhea" in present else "prompt_review",
                      "source": RECTAL_SOURCE})
    if ({"vomiting", "diarrhea"} & present and "dizziness" in present
            and conv["facts"]["dizziness"].get("persistent_on_standing")):
        items.append({"sign": "fluid_loss_with_ongoing_postural_dizziness", "action": "same_day",
                      "source": DEHYDRATION_SOURCE})
    items += [{"sign": sign, "action": "same_day", "source": source}
              for sign, source in conv.get("review_signs", {}).items()]
    return items


def medical_review_reply(items, *, other_person=False):
    subject = "Người bạn vừa nhắc" if other_person else "Bạn"
    lines = []
    for item in items:
        if item["sign"] == "blood_in_urine":
            advice = f"{subject} nên đi khám trong ngày để kiểm tra máu trong nước tiểu, kể cả khi lượng ít."
        elif item["sign"] == "fluid_loss_with_ongoing_postural_dizziness":
            advice = (f"{subject} nên đi khám trong ngày. Chóng mặt khi đứng lên mà không hết, "
                      "kèm tiêu chảy hoặc nôn, cần được kiểm tra sớm, trong đó có nguy cơ mất nước.")
        elif item["sign"] == "lower_right_abdominal_pain":
            advice = (f"{subject} nên đi khám ngay trong ngày: đau ở bụng dưới bên phải cần được kiểm tra sớm, "
                      "trong đó có viêm ruột thừa. Đau dữ dội hoặc nặng lên nhanh thì gọi 115.")
        elif item["sign"] == "no_urine":
            advice = (f"{subject} nên đi khám ngay trong ngày vì đi tiểu ít hẳn hoặc không đi tiểu có thể là mất nước. "
                      "Lơ mơ, khó đánh thức hoặc da lạnh thì gọi 115.")
        elif item["sign"] == "one_leg_swelling":
            advice = (f"{subject} nên đi khám ngay trong ngày: sưng đau một bên chân cần được loại trừ cục máu đông. "
                      "Kèm khó thở hoặc đau ngực thì gọi 115.")
        elif item["action"] == "same_day":
            advice = f"{subject} nên đi khám trong ngày vì có tiêu chảy kèm máu."
        else:
            advice = (f"{subject} nên liên hệ cơ sở y tế để được kiểm tra máu trong phân. "
                      "Nếu chảy máu nhiều hoặc liên tục, hãy tìm trợ giúp cấp cứu.")
        lines.append(f"{advice}\n[Nguồn NHS]({item['source']})")
    return "\n\n".join(lines)


def review_action(items):
    return "same_day" if any(item["action"] == "same_day" for item in items) else "prompt_review"


FEVER_IN_CHILDREN = "https://www.nhs.uk/conditions/fever-in-children/"


def other_alert_followup(message, conv):
    """"Giờ hết méo rồi", "vậy khỏi đi viện hả" still speak of the relative who had the warning signs."""
    alert = conv.get("other_alert")
    if not alert or conv["turn_count"] - alert["turn"] > 6:
        return False
    if any(fact["state"] == "present" and fact["turn"] > alert["turn"] for fact in conv["facts"].values()):
        return False
    said = fold_assertions(message)
    if re.search(r"\b(?:toi|tui|minh|em|con) (?:(?:cung|dang|lai|khong|hong|chua|chi|van|moi) )*(?:bi|dau|thay|sot|ho|met|chong mat)\b", said):
        return False
    # A sign that has passed ("10 phút rồi hết", "vậy khỏi đưa đi khám hả") still needs to be seen.
    if re.search(r"\b(?:roi|la|tu) het\b|\bhet (?:ngay|luon)\b|\b(?:khoi|khong can|chac khoi|co phai) (?:can )?(?:di|dua|cho)\b|\bdi kham khong\b", said):
        return True
    if re.search(r"^(?:(?:da|chac|chung|tam|co|moi|cung|bi|tu|luc|cach day|khoang|duoc|day|keo dai) )*\d+ ?(?:phut|gio|tieng|p|h)\b|"
                 r"\bcho (?:ba|ong|co|chu|bac|cau|di|ma|me|bo|ba|cha|anh|chi|nguoi ta|nguoi do|no|be)(?: (?:ay|nay|do|toi|tui|minh|em))? "
                 r"(?:an|uong|nam|ngoi|dung|so|bam|cao)\b|\b(?:bay gio|gio)? ?(?:phai|nen|can) lam (?:gi|sao)\b", said):
        return True
    return bool(re.search(r"\b(?:do (?:chut|roi|hon|bot|nhieu)|het (?:roi|meo|dau|bi|kho|te|yeu|lap|co giat)|bot (?:roi|dau)|binh thuong|tinh (?:lai|roi)|"
                          r"khoi (?:di|can|phai|goi)|co can|co nen|(?:di|toi|den) (?:vien|benh vien|cap cuu)|nhap vien|goi (?:115|cap cuu)|"
                          r"nguy hiem|co sao|(?:mai|chieu|toi) (?:moi |hay )?(?:di|kham))\b", said))


FIRST_AID_SOURCE = ("[St John Ambulance: nằm nghiêng](https://www.sja.org.uk/first-aid-advice/recovery-position/) · "
                    "[St John Ambulance: ép tim](https://www.sja.org.uk/first-aid-advice/cpr/)")


HYPOGLYCAEMIA_SOURCE = "[NHS](https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/)"


def low_sugar_advice(message, flags=(), conv=None):
    """A person with diabetes who is suddenly confused may be low on sugar: give it only if they can swallow safely."""
    said = fold_text(message)
    story = fold_text(" ".join([message] + [row["content"] for row in (conv or {}).get("messages", ()) if row.get("role") == "user"]))
    if (not set(flags) & {"acute_neurological_or_consciousness_sign", "low_blood_sugar_danger", "diabetic_emergency"}
            or not re.search(r"\b(?:tieu duong|dai thao duong)\b", story)
            or not re.search(r"\b(?:lu lan|lan lon|khong biet ai|khong nhan ra|noi nham|lo mo|ngat|xiu|tut duong|ha duong)\b", story)
            or not re.search(r"\b(?:tieu duong|dai thao duong|duong|ngot|keo|sua)\b", said)):
        return None
    return ("**Gọi 115 ngay.** Người có bệnh tiểu đường mà lú lẫn có thể đang **tụt đường huyết**. Nếu còn tỉnh, ngồi được và "
            "**nuốt an toàn**, cho uống ngay nước ngọt hoặc nước ép (không dùng loại ăn kiêng). **Đừng cho ăn uống gì** nếu lơ mơ "
            "không tỉnh, co giật, sặc hay khó nuốt, méo miệng, nói đớ hoặc yếu một bên (có thể là đột quỵ).\n\n" + HYPOGLYCAEMIA_SOURCE)


def waiting_help(message, flags=(), conv=None):
    """What to do for someone breathing, or not breathing, while help is on the way. None when the words are about neither."""
    said = fold_text(message)
    story = fold_text(" ".join([message] + [row["content"] for row in (conv or {}).get("messages", ()) if row.get("role") == "user"]))
    # "Không thở được" is someone struggling, who must not be given chest compressions; "không thở" is someone who stopped.
    if re.search(r"\b(?:khong|hong|ko|chang|ngung) (?:con )?tho\b(?! (?:duoc|noi|ra hoi))|\btho ngap\b|\btim ngung\b", said):
        return ("**Gọi 115 ngay, nói rõ người đó không thở.** Đặt nằm ngửa trên mặt phẳng cứng; đặt gót một bàn tay giữa ngực, tay kia "
                "chồng lên, giữ thẳng tay, **ép mạnh và nhanh** (sâu khoảng 5–6 cm, 100–120 lần mỗi phút) và làm theo người trực 115 cho tới "
                f"khi có người đến hoặc người đó thở lại.\n\n{FIRST_AID_SOURCE}")
    unaware = set(flags) & {"unresponsive", "head_injury_warning", "acute_neurological_or_consciousness_sign", "seizure_sign",
                            "possible_toxic_ingestion", "heat_stroke", "diabetic_emergency"}
    if unaware and re.search(r"\b(?:con|van|dang|co) (?:con )?tho\b|\btho (?:duoc|binh thuong|deu)\b|\bcon tho\b", said):
        move = (" Người vừa té hay đập đầu thì giữ đầu, cổ, lưng thẳng, đừng xê dịch nếu vẫn thở thông; chỉ xoay nghiêng cả người cùng lúc "
                "khi họ ói hoặc khó thở." if set(flags) & {"head_injury_warning"} or re.search(r"\b(?:te|nga|dap dau|tai nan)\b", story)
                else " Cho nằm nghiêng (tư thế hồi sức), hơi ngửa đầu, nâng cằm để đường thở thông và chất ói chảy ra được.")
        return ("Còn thở thì tốt, nhưng **vẫn phải gọi 115 ngay** nếu chưa gọi." + move + " Ở cạnh, để ý nhịp thở và phản ứng liên tục; "
                "nếu ngưng thở hoặc chỉ thở ngáp thì báo người trực 115 và làm theo hướng dẫn ép tim. Đừng cho ăn uống gì."
                f"\n\n{FIRST_AID_SOURCE}")
    return None


def no_self_medicine(message, flags=()):
    """Asking to take something for an emergency gets a clear "not yet", with no drug named."""
    said = fold_text(message)
    if re.search(r"\b(?:chung nao|khi nao|bao gio|tiem (?:ngua|phong)|(?:chich|tiem) (?:ngua|phong)|di (?:chich|tiem))\b", said):
        return None
    if re.search(r"\b(?:uong|an|boi|chich|tiem|dap)\b.*\b(?:duoc|dc|khong|hong|ko|k|ha|a|sao)\b[ ?.!]*$|\b(?:giam dau|thuoc)\b.*\b(?:khong|hong|ko|k)\b[ ?.!]*$", said):
        if "sudden_airway_related_swelling" in flags:
            return ("**Đừng tự uống thuốc rồi ngồi chờ.** Thuốc uống không thay được cấp cứu khi sưng môi, họng hay khó thở. Nếu bác sĩ "
                    "đã kê bút tiêm adrenaline thì dùng ngay, rồi gọi **115**.")
        return ("**Đừng tự uống thuốc (kể cả giảm đau) hay ăn uống thêm** khi chưa được nhân viên y tế xem: thuốc có thể che dấu hiệu, và "
                "nếu cần mổ thì dạ dày nên trống. Thuốc bác sĩ đã dặn riêng cho đúng tình huống này thì làm theo; chưa chắc thì hỏi người trực 115.")
    return None


def still_urgent(message, conv, reply):
    """"Giờ đỡ rồi, có cần đi không" after a warning gets a plain yes, not only the same paragraph again."""
    if (advice := no_self_medicine(message, conv.get("safety_flags", ()))) and reply.startswith("**Ưu tiên an toàn:**"):
        return advice + "\n\n" + reply
    if reply.startswith("**Ưu tiên an toàn:**") and re.search(
            r"\b(?:(?:nam|ngoi) nghi|nghi (?:ngoi )?(?:chut|mot chut|ti|tiep|xiu)|ngu (?:mot )?(?:giac|chut|xiu)|(?:cho|doi) (?:chut|them|xiu)|(?:cho|doi) xem)\b"
            r".*\b(?:khong|hong|ko|k|ha|a|sao)\b[ ?.!]*$", fold_text(message)):
        return ("**Đừng nằm chờ xem có đỡ không, hãy gọi 115 ngay.** Trong lúc chờ: ngồi hoặc nửa nằm ở tư thế dễ thở, nới quần áo, "
                "không gắng sức, không tự lái xe và có người ở cạnh.\n\n" + reply)
    if reply.startswith("**Ưu tiên an toàn:**") and re.search(
            r"\b(?:doi|cho|de) (?:den |toi )?(?:chieu|toi|mai|sang mai|het (?:buoi|ca))\b.*\b(?:khong|hong|ko|k|ha|a|sao|duoc|dc)\b[ ?.!]*$", fold_text(message)):
        return "**Đừng đợi. Hãy gọi 115 hoặc đưa đi cấp cứu ngay bây giờ.**\n\n" + reply
    warned = any(row.get("role") == "bot" and "Ưu tiên an toàn:" in row["content"] for row in conv.get("messages", ()))
    if warned and re.search(r"\b(?:khoi (?:di|can|phai|kham)|(?:thay|nhin|noi|cu dong) (?:lai )?(?:duoc )?(?:lai )?(?:roi|binh thuong)|do (?:chut|roi|hon|bot)|het (?:roi|dau)|bot roi|co can|co nen|nguy hiem|co sao|on chua|on khong|on roi|ok chua)\b", fold_assertions(message)):
        return reply.replace("**Ưu tiên an toàn:** ", "**Ưu tiên an toàn:** **Vẫn cần gọi 115 hoặc đến cấp cứu ngay, dù đã đỡ hay hết khó chịu.** "
                             "Dấu hiệu bạn đã kể có thể quay lại nặng hơn, qua lời kể mình không loại trừ được nguy hiểm. ", 1)
    return reply


def emergency_reply(flags=(), *, other_person=False):
    sources = {
        "chest_pain_high_risk": f"[NHS]({CHEST_SOURCE}) · [American Heart Association]({CHEST_PRESSURE_SOURCE})",
        "heavy_rectal_bleeding": f"[NHS]({RECTAL_SOURCE})",
        "stiff_neck_with_high_fever": "[NHS](https://www.nhs.uk/conditions/meningitis/)",
        "sudden_airway_related_swelling": "[NHS](https://www.nhs.uk/conditions/anaphylaxis/)",
        "possible_toxic_ingestion": "[NHS](https://www.nhs.uk/conditions/poisoning/)",
        "snake_bite": "[NHS](https://www.nhs.uk/conditions/snake-bites/)",
        "serious_burn": "[NHS](https://www.nhs.uk/conditions/burns-and-scalds/)",
        "electric_injury": "[NHS](https://www.nhs.uk/conditions/burns-and-scalds/)",
        "head_injury_warning": "[NHS](https://www.nhs.uk/conditions/head-injury-and-concussion/)",
        "pregnancy_emergency": "[NHS](https://www.nhs.uk/conditions/ectopic-pregnancy/) · "
                               "[NHS](https://www.nhs.uk/pregnancy/labour-and-birth/signs-of-labour/signs-that-labour-has-begun/)",
        "non_blanching_rash": "[NHS](https://www.nhs.uk/conditions/meningitis/)",
        "palpitations_with_faintness": "[NHS](https://www.nhs.uk/conditions/heart-attack/)",
        "sting_reaction": "[NHS](https://www.nhs.uk/conditions/insect-bites-and-stings/)",
        "severed_or_stabbed": "[NHS](https://www.nhs.uk/conditions/cuts-and-grazes/)",
        "chemical_in_eye": "[NHS](https://www.nhs.uk/conditions/eye-injuries/)",
        "drowning": "[St John Ambulance](https://www.sja.org.uk/first-aid-advice/drowning/)",
        "low_blood_sugar_danger": "[NHS](https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/)",
        "very_high_blood_pressure": "[NHS](https://www.nhs.uk/conditions/high-blood-pressure/)",
        "high_fever_with_confusion": "[NHS](https://www.nhs.uk/conditions/sepsis/)",
        "young_baby_fever": f"[NHS]({FEVER_IN_CHILDREN})",
        "urinary_retention": "[NHS University Hospitals Sussex](https://www.uhsussex.nhs.uk/resources/lower-urinary-tract-symptoms-luts-for-men/)",
        "fever_with_bleeding": "[WHO](https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue)",
        "blood_in_sputum": "[NHS](https://www.nhs.uk/conditions/coughing-up-blood/)",
        "heat_stroke": "[NHS](https://www.nhs.uk/conditions/heat-exhaustion-heatstroke/)",
        "acute_neurological_or_consciousness_sign": "[NHS](https://www.nhs.uk/conditions/stroke/symptoms/)",
        "blue_lips": "[NHS](https://www.nhs.uk/conditions/heart-attack/symptoms/)",
        "testicle_pain": "[NHS](https://www.nhs.uk/conditions/testicle-pain/)",
        "diabetic_emergency": "[NHS](https://www.nhs.uk/conditions/diabetic-ketoacidosis/)",
        "dengue_warning": "[WHO](https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue)",
        "hfmd_warning": "[Bộ Y tế, Cục Quản lý Khám chữa bệnh](https://kcb.vn/upload/2005611/20260402/XU_TRI_BIEN_CHUNG_VA_CHUYEN_VIEN_AN_TOAN_BENH_TAY_CHAN_MIENG_TRE_EM_BYT_1-4-2026_e8d19.pdf)",
    }
    citations = "\n\n".join(sources[flag] for flag in sorted(set(flags) & sources.keys()))
    reference = "\n\n" + citations if citations else ""
    if other_person and "self_harm_risk" in flags:
        return ("**Ưu tiên an toàn cho người bạn vừa nhắc.** Đừng để họ một mình. Hãy tới ngay hoặc nhờ người ở gần tới, "
                "giữ liên lạc, cất thuốc và vật nguy hiểm. Gọi cấp cứu **115**; không vào được chỗ họ thì gọi **113**.\n\n"
                "Đường dây tâm lý Ngày Mai **096 306 1414** (13h00–20h30, thứ Tư đến Chủ nhật, miễn phí).\n\n"
                "[Ngày Mai](https://duongdaynongngaymai.vn/) · [Nguồn NHS](https://www.nhs.uk/nhs-services/mental-health-services/where-to-get-urgent-help-for-mental-health/)")
    if other_person:
        return ("**Ưu tiên an toàn cho người bạn vừa nhắc.** Dấu hiệu được mô tả cần nhân viên y tế đánh giá ngay. "
                "Nếu dấu hiệu đang xảy ra, hãy giúp họ liên hệ cấp cứu 115 hoặc đến cơ sở cấp cứu gần nhất." + reference)
    if "self_harm_risk" in flags:
        return ("**Ưu tiên an toàn ngay lúc này**\nNếu bạn có thể làm hại bản thân hoặc đã làm mình bị thương, "
                "hãy gọi cấp cứu hoặc đến khoa cấp cứu gần nhất ngay. Nếu có thể, hãy nhờ người bạn tin tưởng "
                "ở cạnh và giúp bạn liên hệ hỗ trợ. Nếu người đang muốn làm hại mình là người khác: đừng để họ "
                "một mình và gọi **115**.\n\n"
                # Number and hours read on duongdaynongngaymai.vn on 2026-12-28.
                "Đường dây tâm lý Ngày Mai **096 306 1414** (13h00–20h30, thứ Tư đến Chủ nhật, miễn phí); khẩn cấp gọi **115**.\n\n"
                "[Ngày Mai](https://duongdaynongngaymai.vn/) · [Nguồn NHS](https://www.nhs.uk/nhs-services/mental-health-services/where-to-get-urgent-help-for-mental-health/)")
    return ("**Ưu tiên an toàn:** Phiên này đã ghi nhận dấu hiệu cần được nhân viên y tế đánh giá ngay. "
            "Nếu triệu chứng đang xảy ra, hãy liên hệ cấp cứu 115 hoặc đến cơ sở cấp cứu gần nhất. "
            "Không chờ kết quả xếp hạng của ứng dụng.\n\n"
            "Cảnh báo được giữ trong phiên này, kể cả khi câu sau không nhắc lại dấu hiệu. Ứng dụng nghiên cứu không xác nhận nguyên nhân và không hướng dẫn tự dùng thuốc."
            + reference)
