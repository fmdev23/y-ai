"""A short script the patient can read to a pharmacist.

It restates only what the patient said, in their own facts, and asks once for what a pharmacist needs.
It never names a medicine or a dose: choosing one is the pharmacist's job (Thông tư 02/2018/TT-BYT).
PENDING_CLINICAL_REVIEW: the "see a doctor instead" wording.
"""
import re
import unicodedata

import intake
from chatbot import symptom_details
from conversation import visible_fact_items
from nlp import SYMPTOM_DISPLAY, fold_text

GPP = "[Thông tư 02/2018/TT-BYT](https://datafiles.chinhphu.vn/cpp/files/vbpq/2021/09/05byt.pdf)"
NHS = "[NHS](https://www.nhs.uk/nhs-services/pharmacies/how-pharmacies-can-help/)"
ECTOPIC = "[NHS](https://www.nhs.uk/conditions/ectopic-pregnancy/)"
NOT_PRESCRIBING = ("Mình không chọn thuốc hay liều, đó là việc của dược sĩ. Thuốc kê đơn (như kháng sinh) cần đơn "
                   f"bác sĩ, đừng dùng đơn của người khác. Nguồn: {GPP} · {NHS}")

# Buying, going to a pharmacy, or asking how to say it at the counter.
_WANTS = re.compile(
    r"\b(?:(?:mua|kiem)(?: (?:it|vai|do|tam|gium|giup|cho|em|toi|tui|minh|con|me|ba|bo|be|chau|vo|chong))* "
    r"(?:thuoc(?! (?:la\b|lao\b|tru sau|diet|chuot))|khang sinh)|"
    r"(?:ra|toi|den|di|ghe|qua) (?:ngoai )?(?:tiem|nha|hieu|quay) thuoc|mua (?:cai )?gi (?:de )?uong|"
    r"ban (?:cho (?:em|toi|tui|minh|con) )?(?:it |vai |lieu )thuoc|ban cho (?:em|toi|tui|minh|con) thuoc|"
    r"duoc si|(?:nguoi|chi|anh|co|chu) ban thuoc|"
    r"(?:ra|toi|den|ghe|qua) tiem (?:\w+ )?thuoc|mua (?:(?:mieng|cao) dan|thuoc (?:boi|nho|dan|xit))|"
    r"phieu (?:mua thuoc|(?:dua |cho )?duoc si)|(?:tiem|nha|hieu|quay) thuoc[^.;!?]{0,25}\bnoi (?:sao|gi|the nao))\b")
# Already bought, or saying they will not buy.
_DONE = re.compile(r"\b(?:da|moi|vua|hom qua|hom truoc|hom kia|bua truoc)(?: ra (?:tiem|nha|hieu|quay) thuoc)? (?:di )?mua\b|"
                   r"\bmua thuoc (?:uong )?(?:roi|ma (?:khong|chua))\b|"
                   r"\b(?:khong|khoi|dung|chang|ko)(?: (?:can|muon|dam|nen|di))? (?:mua|ra (?:tiem|nha|hieu) thuoc)\b")
_NO_TIME = re.compile(r"\b(?:khong|chua|hong|ko|chang|kho)(?: co)? (?:thoi gian|ranh|dip|tien)\b[^.;!?]{0,30}\b(?:bac si|kham|benh vien)\b|"
                      r"\bngai (?:di )?(?:kham|bac si|benh vien)\b|\bban (?:qua|lam)\b[^.;!?]{0,30}\b(?:kham|bac si)\b")
_ASKS_WHICH = re.compile(r"(?<!chua uong )(?<!khong uong )(?<!chua dung )(?<!khong dung )\bthuoc (?:gi|nao)\b|"
                         r"(?<!chua )(?<!khong )\buong gi\b")
_WHEN = re.compile(r"(?<!thai )(?<!bau )(?<!thai duoc )(?<!bau duoc )\b(?:tu )?(?:\d{1,2}|mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi|may|vai|nua|ca) "
                   r"(?:ngay|hom|bua|tuan|thang|gio|tieng)(?: (?:nay|roi))?\b|"
                   r"\btu (?:hom qua|hom kia|toi qua|dem qua|sang(?: nay| som)?|trua(?: nay)?|chieu(?: nay| qua)?|bua gio)\b|\bbua gio\b")
# A bare "cho con" can be the speaker ("bán cho con thuốc ho"), so a relative needs to be unmistakable.
_OTHER_BUYER = re.compile(r"\b(?:mua|kiem)\b[^.;!?]{0,30}\bcho (?:con (?:toi|tui|minh|em|gai|trai|nho)|(?:dua )?be|chau|me|ma|ba|bo|vo|chong|"
                          r"(?:ong|ba) (?:xa|noi|ngoai)|anh trai|chi gai|em trai|em gai|nguoi nha)\b")

_UNSURE = re.compile(r"(?:(?:da|u|um|thi) )?(?:(?:toi|tui|em|minh|bac|co|chu|con) )?(?:cung )?(?:khong|hong|ko|chua) (?:biet|ro|nho)"
                     r"(?: (?:nua|luon|het|a|nha|nghen|dau))*[ .!]*")
_GO_AHEAD = re.compile(r"(?:(?:da|u|um|ok|oke|vang|duoc|roi) ?)+(?:soan|lam|viet)?(?: (?:di|giup|gium|cho (?:toi|tui|em)))*(?: (?:a|nha|nghen))?[ .!]*"
                       r"|(?:soan|lam|viet) (?:di|giup|gium)(?: (?:di|a|nha))*[ .!]*")
_WHERE = re.compile(r"\b(?:nha|tiem|hieu|quay) thuoc\b[^.;!?]{0,30}\b(?:o dau|gan (?:nhat|day|nha))\b")
_DRUG = (r"penicillin|amoxicillin|amoxicilin|augmentin|cephalexin|aspirin|paracetamol|panadol|efferalgan|hapacol|decolgen|tiffy|"
         r"ibuprofen|diclofenac|meloxicam|alaxan|berberin|smecta|oresol|omeprazol|omeprazole|phosphalugel|loratadin|loratadine|cetirizin|"
         r"cetirizine|amlodipin|amlodipine|losartan|metformin|insulin|corticoid|prednisolon|ventolin|salbutamol|khang sinh|sulfa")
_SAID_NO = r"(?: thi)? (?:khong|hong|ko)(?: co)?(?=\s*(?:[,.;!]|$| a\b| nha\b| nghen\b| dau\b))"
_FIELDS = (("age", "Tuổi"), ("pregnancy", "Có thai hoặc cho con bú"), ("allergy", "Dị ứng thuốc"),
           ("conditions", "Bệnh nền"), ("medicines", "Thuốc đang dùng hoặc đã uống"), ("smoking", "Thói quen"))
_BARE_NO = re.compile(r"(?:(?:da|u|um) )?(?:khong|hong|ko|chua)(?: co)?(?: (?:gi|chi)(?: (?:het|ca))?| het| ca)?"
                      r"(?: (?:a|nha|nghen|dau|luon))*[ .!]*")


_REPORTED = (("reported", "Tôi nói mình bị"), ("suspected", "Tôi nghi mình bị"),
             ("clinician_reported", "Bác sĩ từng chẩn đoán"), ("test_positive", "Xét nghiệm dương tính"),
             ("test_negative", "Xét nghiệm âm tính"), ("past", "Từng mắc hoặc đã khỏi"))


_CAN_I = re.compile(r"\b(?:duoc (?:khong|hong|ko|k)|duoc chang|co sao (?:khong|hong)|co nen|nen (?:uong|dung) (?:khong|hong))\b")
_ANTI_INFLAMMATORY = re.compile(r"\b(?:ibuprofen|aspirin|diclofenac|meloxicam|alaxan|naproxen|khang viem)\b")
_TAKEN = re.compile(r"\b(?:da|moi|vua|roi|lo uong|uong nham|lo dung)\b")
FEVER_CAUTION = ("**Đang sốt thì đừng tự uống ibuprofen, aspirin hay thuốc kháng viêm khác**: nếu là sốt xuất huyết, các thuốc "
                 "này có thể gây chảy máu. Nguồn: [NHS](https://www.nhs.uk/conditions/dengue/)")


def _feverish(conv):
    facts = conv.get("facts", {})
    return any(facts.get(code, {}).get("state") == "present" for code in ("fever", "high_fever"))


def _asks_to_take(said):
    """"Uống ibuprofen được không": a question before taking, not a report of what was taken."""
    return bool(_CAN_I.search(said) and re.search(rf"\b(?:{_DRUG}|thuoc)\b", said) and not _TAKEN.search(said)
                and re.search(r"\b(?:uong|dung|xai)\b", said))


def wants(message):
    said = fold_text(message)
    if _DONE.search(said):
        return False
    return bool(_WANTS.search(said) or _NO_TIME.search(said))


def _quote(message, folded, pattern):
    found = re.search(pattern, folded)
    return message[found.start():found.end()].strip() if found else None


def tells_medicine(message):
    return "medicines" in read_details(message)


def only_about_buying(message, reading):
    """Asking how to buy, with no complaint of its own to keep."""
    return wants(message) and not (reading or {}).get("findings")


def buys_for_other(message, own_words):
    """A sentence about buying for a relative, with nothing about the speaker's own body."""
    return bool(_OTHER_BUYER.search(fold_text(message))
                and not re.search(r"\b(?:toi|tui|minh|em|con) (?:cung )?(?:bi|dang|thay)\b", fold_text(own_words)))


def read_details(message, *, awaiting=False, described=False):
    """What a pharmacist needs beyond the symptoms, taken from the patient's own words."""
    text = unicodedata.normalize("NFC", message)
    said = fold_text(text)
    found = {}
    if re.search(r"\b(?:khong|hong|ko|chua)(?: (?:bi|co|tung bi|he))?(?: tien su)? di ung\b(?! (?:thoi tiet|phan|long))|"
                 rf"\bdi ung(?: thuoc)?{_SAID_NO}", said):
        found["allergy"] = "không"
    elif awaiting or re.search(rf"\bdi ung\b.{{0,15}}\b(?:thuoc|{_DRUG})\b", said):
        if quote := _quote(text, said, r"\bdi ung(?: voi)?(?: thuoc)?(?: [a-z0-9]+){1,3}"):
            found["allergy"] = re.sub(r"^\S+ \S+(?: với| voi)?(?: thuốc| thuoc)? +(?=\S)", "", quote)
    if re.search(r"\b(?:khong|hong|ko|chua)(?: (?:co|dang))? (?:thai|bau|mang thai)\b", said):
        found["pregnancy"] = "không"
    elif quote := _quote(text, said, r"\b(?:dang )?(?:co thai|co bau|mang thai|mang bau|cho con bu)"
                                     r"(?: (?:duoc )?\d{1,2} (?:tuan|thang))?"):
        if not re.search(r"\b(?:khong|hong|ko|chua)(?: co)? cho con bu\b", said):
            found["pregnancy"] = quote
    if re.search(r"\b(?:chua|khong|hong|ko) (?:co )?(?:uong|dung|xai)(?: (?:thuoc|vien))?(?: (?:gi|chi|nao))?(?: (?:het|ca))?\b", said):
        found["medicines"] = "chưa dùng gì"
    else:
        # The whole clause is kept, so the time and the amount reach the pharmacist too.
        named = (rf"\b(?:uong|dung|xai|xit|boi|nho|ngam|chich|tiem)\b[^.;!?,]{{0,25}}?\b(?:{_DRUG})\b|"
                 r"\b(?:dang|da|moi|co|vua) (?:(?:uong|dung|xai) thuoc|(?:xit|boi|ngam|chich|tiem) (?!ngua\b)\w+)\b|"
                 r"\b(?:uong|dung|xai) (?:\d+|mot|hai|ba|nua|vai|may) (?:vien|goi|lieu)\b|"
                 r"\btong cong (?:la )?\d+ (?:vien|goi|lieu)\b")
        told = [re.sub(r"^(?:mà|rồi|còn|với|nhưng) +", "", part[0].strip())
                for part in re.finditer(r"[^.;!?,]+", text)
                if re.search(named, fold_text(part[0])) and not wants(part[0]) and not _asks_to_take(fold_text(part[0]))]
        if told:
            found["medicines"] = ", ".join(told)
    if re.search(r"\b(?:khong|hong|ko|chua)(?: (?:co|bi|mac))? (?:benh nen|benh gi|benh man tinh|benh ly gi)\b|"
                 rf"\bbenh nen{_SAID_NO}", said):
        found["conditions"] = "không"
    elif described and not _WHEN.search(said) and (quote := _quote(text, said, r"\b(?:dau|viem|loet|viem loet) (?:da day|bao tu)\b|"
                                                  r"\bbenh (?:gan|than|tim)\b|\b(?:hen suyen|hen|suyen|tieu duong|cao huyet ap|huyet ap cao)\b")):
        found["conditions"] = quote
    if re.search(r"\bhut thuoc\b", said) and not re.search(r"\b(?:khong|hong|ko|bo|chua) (?:\w+ )?hut thuoc\b", said):
        found["smoking"] = "hút thuốc lá"
    if awaiting and (lead := re.search(r"(?<!\w)(?:toi|tui|minh|em|chu|co|bac|con) (\d{2})(?: tuoi)?\s*(?=[,.;!]|$)", said)):
        found["age"] = lead[1]
    if awaiting and _BARE_NO.fullmatch(said.strip()):
        found.update({key: found.get(key, "không") for key in ("allergy", "conditions", "medicines")})
    return found


def _since(conv):
    """The first time the patient gave for how long this has been going on."""
    for row in conv.get("messages", ()):
        if row["role"] != "user" or intake.OTHER_PERSON.search(row["content"].lower()):
            continue
        text = unicodedata.normalize("NFC", row["content"])
        if found := _WHEN.search(fold_text(text)):
            return text[found.start():found.end()]
    return None


def answering(message, conv):
    """True when this turn answers what the note asked for, so its words are not a new complaint."""
    state = conv.get("pharmacy", {})
    said = fold_text(message)
    return state.get("asked") == conv["turn_count"] - 1 and bool(
        read_details(message, awaiting=True, described=True) or _DONE.search(said) or _UNSURE.fullmatch(said.strip())
        or _GO_AHEAD.fullmatch(said.strip()))


def _sick_lines(conv, reports, message=""):
    details = {group["code"]: group["details"] for group in symptom_details(conv)}
    present, absent, resolved = [], [], []
    for code, fact in visible_fact_items(conv):
        name = SYMPTOM_DISPLAY.get(code, code).lower()
        if fact["state"] == "present":
            extra = "; ".join(f"{item['label'].lower()}: {item['value']}" for item in details.get(code, ()))
            present.append(name + (f" ({extra})" if extra else ""))
        elif fact["state"] == "absent":
            absent.append(name)
        elif fact["state"] == "resolved":
            resolved.append(name)
    # Medicines have a line of their own on the note.
    present += [line for entry, line in zip(conv.get("complaints", ()), intake.complaint_lines(conv, skip=("medicine",)))
                if entry["state"] in {"present", "unsure"}]
    lines = []
    if present:
        lines.append("• Đang bị: " + "; ".join(present))
        timed = (any(item["field"] in {"duration", "elapsed_duration"} for rows in details.values() for item in rows)
                 or any("onset" in entry["details"] for entry in conv.get("complaints", ())))
        since = _since({"messages": [*conv.get("messages", ()), {"role": "user", "content": message}]})
        if since and not timed and since not in present[0] and not any(since in line for line in present):
            lines.append("• Bắt đầu: " + since)
    notes = [note for note in conv.get("notes", ())
             if not (wants(note) or _DONE.search(fold_text(note)) or read_details(note, awaiting=True))]
    if notes:
        lines.append("• Tôi kể thêm: " + "; ".join(notes))
    elif not present and intake._HEALTH.search(fold_text(message)):
        notes = [message.strip()[:200]]
        lines.append(f"• Tôi kể: “{notes[0]}”")
    if absent:
        lines.append("• Không có: " + ", ".join(absent))
    if resolved:
        lines.append("• Đã hết: " + ", ".join(resolved))
    if (temperature := conv["profile"].get("temperature_c")) is not None:
        lines.append(f"• Nhiệt độ đo được: {temperature:g}".replace(".", ",") + " °C")
    # A condition is worded by how the patient reported it, so "I have" never reads as a past diagnosis.
    for state, heading in _REPORTED:
        if names := [r["name"] for r in reports if r["state"] == state]:
            lines.append(f"• {heading}: " + "; ".join(names))
    return lines, bool(present or notes)


_DESCRIBES = re.compile(r"\b(?:mau (?:xanh|vang|den|do|trang|hong)|(?:dom|mu|phan|nuoc tieu|nuoc mui)(?: co)? (?:xanh|vang|den|do|trang|dac|loang|nhot)|"
                        r"nhieu hon|nang hon|do hon|ve dem|ban dem|sau khi|moi khi|moi lan|khi (?:an|nam|di|noi|nuot|cu dong|tho)|tung con|"
                        r"quan|am i|nhoi|lan (?:ra|xuong|len)|mot ben|ca hai ben|li bi|lo mo|me man|(?:3[5-9]|4[0-2])(?:[.,]\d)? do)\b")


def _descriptions(conv, message):
    """Short clauses, as the patient said them, that the tidy lines above would lose."""
    said = [row["content"] for row in conv.get("messages", ()) if row["role"] == "user"
            and not intake.OTHER_PERSON.search(row["content"].lower())] + [message]
    kept = []
    for text in said:
        for part in re.split(r"[.,;!?]+", unicodedata.normalize("NFC", text)):
            part = re.sub(r"^(?:(?:chị|anh|cô|chú|bác|bạn|dạ|mà|rồi|giờ|với)(?: ơi)? +)+", "", part.strip(), flags=re.I)
            folded = fold_text(part)
            if _DESCRIBES.search(folded) and not wants(part) and not _NO_TIME.search(folded) and part.lower() not in map(str.lower, kept):
                kept.append(part)
    return "; ".join(kept[:3])[:200]


def late_period(conv, message=""):
    """PENDING_CLINICAL_REVIEW: NHS asks for a pregnancy check before anything else when a period is late."""
    said = " . ".join([row["content"] for row in conv.get("messages", ()) if row["role"] == "user"
                       and not intake.OTHER_PERSON.search(row["content"].lower())] + [message])
    return bool(re.search(r"(?<!khong )(?<!hong )(?<!het )\b(?:tre|cham|mat) kinh\b|\btre thang\b", fold_text(said)))


def _known(conv):
    given = dict(conv.get("pharmacy", {}).get("details", {}))
    if age := conv["profile"].get("age"):
        given["age"] = str(age)
    elif group := conv["profile"].get("age_group"):
        given["age"] = "người lớn" if group == "adult" else "dưới 18"
    if conv.get("background"):
        given["conditions"] = "; ".join(conv["background"])
    return given


def missing(conv, message=""):
    given = _known(conv)
    age = conv["profile"].get("age")
    male = any(row["role"] == "user" and re.search(r"\b(?:toi|tui|minh|em|chu|bac) (?:la )?(?:nam|con trai|dan ong)\b(?! (?:nay|ngoai|truoc))",
                                                   fold_text(row["content"]))
               for row in [*conv.get("messages", ()), {"role": "user", "content": message}])
    return [label for key, label in _FIELDS
            if key not in given and key != "smoking" and not (key == "pregnancy" and (male or age and not 12 <= age <= 55))]


_PRODUCT = re.compile(r"\bmua (?:(?:it|vai|gium|giup|cho (?:toi|tui|em|minh)) )?(?:(?:vi|hop|chai|tuyp) )?"
                      r"(thuoc (?!gi\b|nao\b|uong\b|la\b)[a-z0-9 ]{2,50}|(?:mieng|cao) dan[a-z0-9 ]{0,30})")


def _product(message):
    text = unicodedata.normalize("NFC", message)
    found = _PRODUCT.search(fold_text(text))
    if not found:
        return None
    return re.sub(r"\s+(?:(?:có )?được (?:không|hông)|không|hông|giùm|giúp|nha|nhé|ạ|với|đi)\b.*$", "",
                  text[found.start(1):found.end(1)].strip(), flags=re.I)


def script(conv, reports=(), message=""):
    """Plain text to read out or show; None when there is nothing to tell yet."""
    lines, told = _sick_lines(conv, reports, message)
    if not told:
        asked = next(filter(None, (_product(row) for row in [message, *reversed(
            [m["content"] for m in conv.get("messages", ()) if m["role"] == "user"])])), None)
        if not asked:
            return None
        lines.append("• Tôi muốn hỏi mua: " + asked)
    told_already = fold_text(" ".join(lines))
    if own := "; ".join(part for part in _descriptions(conv, message).split("; ") if part and fold_text(part) not in told_already):
        lines.append("• Tôi tả thêm: “" + own + "”")
    given = _known(conv)
    unasked = set(missing(conv, message))
    if late_period(conv, message) and "pregnancy" not in given:
        given["pregnancy"] = "chưa biết, đang trễ kinh"
    for key, label in _FIELDS:
        if key in given:
            lines.append(f"• {label}: {given[key]}")
        elif label in unasked:
            lines.append(f"• {label}: (chưa nói)")
    return "\n".join(["Chào anh/chị, tôi muốn mua thuốc, nhờ anh/chị tư vấn giúp.", *lines,
                      "Nếu anh/chị thấy cần đi khám thì nói giúp tôi."])


def doctor_first(conv):
    """When the counter is not enough, from the same guide the rest of the app uses."""
    kinds = intake._kinds(conv)[:3]
    signs = list(dict.fromkeys(intake._entry_guide(kind)["soon"] for kind in kinds)) if kinds else []
    urgent = list(dict.fromkeys(intake._entry_guide(kind)["urgent"] for kind in kinds)) if kinds else []
    text = "**Nên đi khám thay vì chỉ mua thuốc** nếu khó chịu kéo dài nhiều ngày, nặng lên, uống thuốc không đỡ"
    text += (", hoặc " + "; ".join(signs)) if signs else ""
    text += ". Người mang thai, trẻ nhỏ, người cao tuổi và người có bệnh nền cũng nên được bác sĩ xem."
    if urgent:
        text += "\n\n**Gọi 115, không ra nhà thuốc**, nếu có: " + "; ".join(urgent) + "."
    return text


def card(conv, reports=(), *, same_day=False, message=""):
    text = script(conv, reports, message)
    if text is None:
        return ("Mình soạn được đoạn nói với dược sĩ cho bạn. Bạn kể một lần: đang khó chịu gì, từ khi nào, "
                "tuổi, có dị ứng thuốc, bệnh nền hay đang uống thuốc gì không.")
    parts = []
    if same_day:
        parts.append("**Tình trạng bạn kể nên được khám trong ngày**, đừng chỉ mua thuốc rồi chờ. Nếu vẫn ghé nhà "
                     "thuốc, hãy đưa đoạn dưới đây và đi khám.")
    if late_period(conv, message):
        parts.append("**Đang trễ kinh: thử thai trước khi uống bất kỳ thuốc gì** và đi khám sớm. Đau dữ dội một bên bụng "
                     f"dưới, ra máu hoặc choáng váng thì đi cấp cứu. Nguồn: {ECTOPIC}")
    parts.append("**Đọc hoặc đưa đoạn này cho dược sĩ:**\n\n---\n" + text + "\n---")
    if _feverish(conv):
        parts.append(FEVER_CAUTION)
    if "khang sinh" in fold_text(message):
        parts.append("**Kháng sinh là thuốc kê đơn:** dược sĩ chỉ bán khi có đơn của bác sĩ.")
    if wanted := missing(conv, message):
        example = {"Tuổi": "25 tuổi", "Có thai hoặc cho con bú": "không có thai", "Dị ứng thuốc": "không dị ứng",
                   "Bệnh nền": "không bệnh nền", "Thuốc đang dùng hoặc đã uống": "chưa uống gì"}
        parts.append(f"Để phiếu đủ, bạn trả lời một lần: {', '.join(label.lower() for label in wanted)}. "
                     f"Ví dụ: “{', '.join(example[label] for label in wanted)}”.")
    if not same_day:
        parts.append(doctor_first(conv))
    parts.append(NOT_PRESCRIBING)
    return "\n\n".join(parts)


def _relative_card(message, names, advice=""):
    told = "; ".join(filter(None, [", ".join(names).lower(), f"tôi kể: “{message.strip()[:300]}”"]))
    told = told[0].upper() + told[1:]
    age = re.search(r"\b\d{1,3} (?:tuổi|tháng)\b", message)
    lines = ["Chào anh/chị, tôi mua thuốc cho người nhà, nhờ anh/chị tư vấn giúp.",
             ("• Tình trạng: " if names else "• ") + told,
             f"• Tuổi: {age[0] if age else '(chưa nói)'}; cân nặng: (chưa nói)", "• Dị ứng thuốc, bệnh nền: (chưa nói)",
             "• Thuốc đang dùng hoặc đã uống: (chưa nói)", "Nếu cần đi khám thì anh/chị nói giúp tôi."]
    return ("**Đọc hoặc đưa đoạn này cho dược sĩ** (điền giúp các chỗ chưa nói):\n\n---\n" + "\n".join(lines)
            + "\n---\n\nTrẻ nhỏ, người mang thai, người cao tuổi hoặc có bệnh nền nên được bác sĩ xem; nếu lơ mơ, "
              "khó thở, co giật hoặc nặng lên nhanh thì gọi 115.\n\n" + (advice + "\n\n" if advice else "") + NOT_PRESCRIBING)


def apply(message, conv, reply, *, urgent=False, self_harm=False, same_day=False, other=False,
          other_names=(), reports=()):
    """Turn the reply into a pharmacy script when the patient is heading to a pharmacy."""
    if self_harm or reply.startswith("**Ưu tiên an toàn ngay lúc này") or "self_harm_risk" in conv.get("safety_flags", ()):
        return reply
    state = conv.get("pharmacy", {})
    awaiting = state.get("asked") == conv["turn_count"] - 1
    asked_now = wants(message)
    if urgent:
        if not asked_now:
            return reply
        text = None if other else script(conv, reports, message)
        note = "**Đừng ra nhà thuốc tự mua thuốc lúc này.** Hãy gọi 115 hoặc đến cấp cứu trước."
        if text:
            note += "\n\nĐưa đoạn này cho nhân viên y tế:\n\n---\n" + text.replace("tôi muốn mua thuốc, nhờ anh/chị tư vấn giúp",
                                                                                "tôi cần được xem gấp") + "\n---"
        return reply + "\n\n" + note
    if other:
        if not (asked_now or _OTHER_BUYER.search(fold_text(message))):
            return reply
        return _relative_card(message, other_names, reply.rsplit("\n\n", 1)[0] if "\n\n" in reply else "")
    said = fold_text(message)
    if _asks_to_take(said) and not wants(message):
        if awaiting:  # the pharmacy note is still open for the next answer
            state["asked"] = conv["turn_count"]
        if _feverish(conv) and _ANTI_INFLAMMATORY.search(said):
            return reply + "\n\n" + FEVER_CAUTION
        return reply
    if _WHERE.search(said) and not urgent:
        return ("Mình không biết vị trí của bạn nên không chỉ được nhà thuốc gần nhất; bạn tìm trên bản đồ giúp mình. "
                "Trong lúc đó mình soạn sẵn đoạn cần nói: bạn nhắn “soạn phiếu cho dược sĩ”.")
    if awaiting and _GO_AHEAD.fullmatch(said.strip()):
        state["asked"] = conv["turn_count"]
        return card(conv, reports, same_day=same_day, message=message)
    if awaiting and not asked_now and _DONE.search(said):
        conv.pop("pharmacy", None)
        return ("Được, mình dừng phiếu ở đây; khi cần bạn bấm “Đi mua thuốc” để xem lại. "
                "Muốn đi khám, bạn nhắn “tóm tắt” để mang theo, hoặc hỏi “khám khoa nào”.")
    if awaiting and _UNSURE.fullmatch(said.strip()):
        return "Không sao, chỗ nào chưa biết bạn cứ để trống, dược sĩ sẽ hỏi trực tiếp."
    found = read_details(message, awaiting=awaiting, described=awaiting and bool(state.get("shown")))
    if found or asked_now:
        state = conv.setdefault("pharmacy", {})
        state.setdefault("details", {}).update(found)
    if asked_now or awaiting:
        told = script(conv, reports, message)
        if asked_now or found or told != state.get("shown"):
            state = conv.setdefault("pharmacy", {})
            state.update(asked=conv["turn_count"], shown=told)
            # The note replaces the interview for this turn, so no older question stays on screen.
            conv["pending_question"] = None
            conv.pop("pending_paused", None)
            updated = "" if asked_now or told is None else "Đã bổ sung vào phiếu.\n\n"
            return updated + card(conv, reports, same_day=same_day, message=message)
    if _ASKS_WHICH.search(fold_text(message)) and "phiếu" not in reply:
        return reply + "\n\nNếu bạn định ra nhà thuốc, nhắn “soạn phiếu cho dược sĩ” để mình viết sẵn đoạn cần nói."
    return reply
