"""Search text with spans in the original Python Unicode string."""
from dataclasses import dataclass
import re
import unicodedata


@dataclass(frozen=True)
class TextView:
    text: str
    offsets: tuple

    @classmethod
    def from_text(cls, text):
        chunks, offsets = [], []
        for cluster in re.finditer(r".[\u0300-\u036f]*|\n", text, re.DOTALL):
            value = unicodedata.normalize("NFC", cluster[0]).lower()
            chunks.append(value)
            offsets.extend([cluster.span()] * len(value))
        return cls("".join(chunks), tuple(offsets))

    def span(self, start, end):
        offsets = [p for p in self.offsets[start:end] if p[0] != p[1]]
        return (offsets[0][0], offsets[-1][1]) if offsets else None

    def slice(self, start, end=None):
        return TextView(self.text[start:end], self.offsets[start:end])

    def sub(self, pattern, replacement):
        parts, offsets, end = [], [], 0
        for item in re.finditer(pattern, self.text):
            start, stop = item.span()
            value = replacement(item) if callable(replacement) else item.expand(replacement)
            parts.extend((self.text[end:start], value))
            point = self.offsets[start][0] if start < len(self.offsets) else (self.offsets[-1][1] if self.offsets else 0)
            offsets.extend(self.offsets[end:start])
            offsets.extend([self.span(start, stop) or (point, point)] * len(value))
            end = stop
        parts.append(self.text[end:])
        offsets.extend(self.offsets[end:])
        return TextView("".join(parts), tuple(offsets))

    def split(self, pattern, maxsplit=0):
        end = 0
        for count, item in enumerate(re.finditer(pattern, self.text)):
            if maxsplit and count >= maxsplit:
                break
            yield self.slice(end, item.start())
            end = item.end()
        yield self.slice(end)


# "Bắt đầu đau" is when it started, not a headache: here "đầu" means "first".
BEGINNING = (r"(?i)\b(?<!mỗi )(?<!moi )(bắt|ban|lúc|lần|hồi|từ|khởi|bat|luc|lan|hoi|"
             r"(?:ngày|hôm|tuần|tháng|bữa|đợt|ngay|hom|tuan|thang|bua|dot)(?= (?:đầu|dau) (?:là|thì|la|thi) )) (?:đầu|dau)"
             r"(?= (?:(?:là|thì|bị|thấy|la|thi|bi|thay|cái|cai) ){0,2}(?:đau|nhức|dau|nhuc)\b)")


def search_key(text):
    folded = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(c for c in folded if unicodedata.category(c) != "Mn")


def dialect_view(view):
    view = view.sub(r"\b(?:hổng|hok|hem|hông(?!\s+(?:lưng|trái|phải)\b))\b", "không")
    view = view.sub(r"\bchưn\b", "chân")
    # "Tôi muốn xỉu quá" on its own is feeling faint; "đói muốn xỉu" only says how hungry.
    view = view.sub(r"(?:^|(?<=[,.;!] ))((?:(?:tôi|tui|mình|em|con|tự nhiên|nãy giờ|cứ|thấy|bị|đang|hơi) )*)(?:muốn|sắp) xỉu\b",
                    r"\1choáng váng muốn xỉu")
    view = view.sub(r"\bđêm (?:nào cũng )?(?:dậy )?(?:đi )?(?:tiểu|đái) (?=\d)", "tiểu đêm ")
    # "Tim em hay đập nhanh", "sụt 2kg": filler or a number splits the words the sign list knows.
    view = view.sub(r"\btim (?:(?:em|mình|tôi|tui|con|cứ|hay|bị|lại|nó|thỉnh thoảng) )+(?=đập|lỡ|loạn)", "tim ")
    view = view.sub(r"\b(?:sụt|sút|giảm) (?:mất |hết )?\d+(?:[.,]\d)? ?(?:kg|ký|kí|cân)\b", "sụt cân")
    view = view.sub(r"(?i)\b(đau |dau )?(bụ|bu)q\b", r"\1\2ng")  # "đau bụq": q typed for g
    # "Nhức cái lưng", "đau hai cái chân": the classifier sits between the pain and the body part.
    view = view.sub(r"\b(đau|nhức|mỏi|buốt|dau|nhuc|moi)((?: ngay| cả)?)(?: hai| mấy)? (?:cái|cai) "
                    r"(?=(?:lưng|bụng|đầu|chân|vai|cổ|gối|ngực|hông|lung|bung|chan|goi|nguc)\b)", r"\1\2 ")
    # "Đi đái mà nó rát": the filler must not split the complaint from what it is about.
    view = view.sub(r"\b(đái|tiểu) mà (?:nó|n0) (?=(?:rát|buốt|gắt|xót)\b)", r"\1 ")
    return view.sub(r"\bđâu có\b", "không có")


def search_view(view):
    view = view.sub(r"[^\x00-\x7f]", lambda char: search_key(char[0]))
    return view.sub(r"\bhong (?=co\b|bi\b|mac\b|con\b|ro\b|biet\b|chac\b)", "khong ")


SHORT_NEGATION = re.compile(
    r"\b(?:ko|k0|khum)\b|\bk(?=\s+(?:co|bi|mac|thay|con|the|biet|ro|sot|ho|dau|chac|muon)\b)"
)
