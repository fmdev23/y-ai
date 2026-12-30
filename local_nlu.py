"""Read a patient sentence locally: no network, no model.

Returns the same shape a model would (act, findings, details) from a small
Vietnamese clinical grammar (body part x sensation, plus fixed complaints), so
nothing depends on a provider answering. Quotes are the user's own characters.
"""
import os
import re
import unicodedata
from functools import lru_cache
from typing import NamedTuple

from nlp import OTHER_PERSON, fold_text, subject_text
from nlp_text import BEGINNING


class Token(NamedTuple):
    raw: str   # lower case, shorthand expanded
    bare: str  # without accents
    start: int
    end: int


class Hit(NamedTuple):
    first: int  # token positions, end exclusive
    last: int
    key: str


_WORD = re.compile(r"\d+|[^\W\d_]+")
_SHORTHAND = {
    "ko": "không", "k": "không", "kg": "không", "khg": "không", "hok": "không", "hổng": "không", "hem": "không",
    "đc": "được", "dc": "được", "wa": "quá", "wá": "quá", "qá": "quá", "j": "gì", "lm": "làm", "e": "em",
    "mk": "mình", "mik": "mình", "đg": "đang", "dg": "đang", "cx": "cũng", "ns": "nói", "chưn": "chân",
    "vs": "với", "r": "rồi", "h": "giờ", "mn": "mọi người", "bs": "bác",
}


def tokenize(message):
    # "Bắt đầu đau" names no head; blanking it keeps every other word where it was.
    message = re.sub(BEGINNING, lambda found: found[1] + " " * (len(found[0]) - len(found[1])), message)
    message = re.sub(r"(?i)\b(cúi|ngồi|nằm|bước|leo|hạ|tụt|sụt|cui|ngoi|nam|buoc|ha|tut|sut) (xuống|xuong)\b",
                     lambda found: found[1] + " " * (len(found[0]) - len(found[1])), message)
    words = [(match.group().lower(), match.start(), match.end()) for match in _WORD.finditer(message)]
    tokens = []
    for index, (raw, start, end) in enumerate(words):
        previous = tokens[-1].raw if tokens else ""
        following = words[index + 1][0] if index + 1 < len(words) else ""
        if raw == "hông":  # "hip" next to hip words, otherwise the Southern "không"
            raw = "hông" if following in {"lưng", "phải", "trái"} or previous in {"đau", "vùng", "bên", "nhức", "mỏi"} else "không"
        elif raw == "s" and previous in {"làm", "lm"}:
            raw = "sao"
        else:
            raw = _SHORTHAND.get(raw, raw)
        tokens.append(Token(raw, fold_text(raw), start, end))
    return tokens


def _compile(table):
    entries = []
    for key, phrases in table.items():
        for phrase in phrases.split("|"):
            words = tuple((word, fold_text(word)) for word in phrase.split())
            entries.append((words, key))
    return sorted(entries, key=lambda item: -len(item[0]))


def _same(token, word):
    # A word typed without accents may stand for the accented one; never the reverse.
    return token.raw == word[0] or (token.raw == token.bare and token.bare == word[1])


_FIRST_WORD = {}


def _by_first_word(entries):
    """A phrase can only start on a token spelled like its first word, accents aside."""
    index = _FIRST_WORD.get(id(entries))
    if index is None:
        index = _FIRST_WORD[id(entries)] = {}
        for words, key in entries:
            index.setdefault(words[0][1], []).append((words, key))
    return index


def _find(tokens, entries):
    """Longest non-overlapping matches, left to right."""
    hits, index, starting = [], 0, _by_first_word(entries)
    while index < len(tokens):
        for words, key in starting.get(tokens[index].bare, ()):
            if index + len(words) <= len(tokens) and all(map(_same, tokens[index:index + len(words)], words)):
                hits.append(Hit(index, index + len(words), key))
                index += len(words)
                break
        else:
            index += 1
    return hits


BODY = _compile({
    "head": "đầu|đầu óc|trán|thái dương|màng tang|đỉnh đầu|nửa đầu",
    "hair": "tóc|da đầu",
    "eye": "mắt|con mắt|mí mắt|đôi mắt",
    "ear": "tai|lỗ tai|vành tai",
    "nose": "mũi|lỗ mũi",
    "mouth": "miệng|mồm|môi|lưỡi|khoé miệng|khóe miệng",
    "wound": "vết mổ|vết thương|vết cắt|vết khâu|vết may|vết rạch|vết trầy|vết đứt|chỗ mổ|chỗ may|chỗ khâu",
    "tooth": "răng|răng khôn|răng cấm|răng hàm|hàm răng|chân răng|răng cửa|lợi|nướu",
    "jaw": "hàm|quai hàm|má|gò má",
    "throat": "họng|cổ họng|cuống họng|amidan|amiđan",
    "neck": "cổ|gáy|ót",
    "shoulder": "vai|bả vai|khớp vai",
    "chest": "ngực",
    "breast": "vú|bầu ngực|đầu ti|đầu vú",
    "heart": "tim",
    "back": "lưng|cột sống|thắt lưng|sống lưng",
    "abdomen": "bụng|bụng dưới|bụng trên|bao tử|dạ dày|rốn|thượng vị|ruột",
    "flank": "hông|hông lưng|sườn|mạn sườn|mạng sườn",
    "groin": "bẹn|háng",
    "anus": "hậu môn|lỗ đít|đít",
    "genital": "vùng kín|chỗ kín|bộ phận sinh dục",
    "genital_f": "âm đạo|âm hộ",
    "genital_m": "tinh hoàn|bìu|dương vật",
    "arm": "tay|cánh tay|bắp tay|cẳng tay|bàn tay|ngón tay|cổ tay|khuỷu tay|cùi chỏ|đầu ngón tay",
    "leg": "chân|đùi|bắp chân|bắp chuối|cẳng chân|cẳng|giò|cặp giò|bàn chân|ngón chân|gót chân|cổ chân|mắt cá chân|mắt cá|gót",
    "knee": "đầu gối|gối|khớp gối",
    "joint": "khớp|các khớp|xương khớp|xương|khớp tay|khớp chân",
    "muscle": "cơ|bắp thịt|bắp cơ",
    "face": "mặt|gương mặt|khuôn mặt",
    "skin": "da|người|mình mẩy|toàn thân|khắp người|cơ thể",
    "nail": "móng|móng tay|móng chân",
})

SENSE = _compile({
    "ache": "đau|đau nhức|nhức|đau nhói|nhói|đau âm ỉ|âm ỉ|ê ẩm|kêu lụp cụp|kêu lục cục|kêu rắc|kêu lạo xạo|kêu lắc rắc|đau quặn|quặn|buốt|ê buốt|đau buốt|đau rát|ê|nhức nhối|thốn",
    "sore": "mỏi|nhức mỏi|đau mỏi|rã rời",
    "numb": "tê|tê rần|tê rần rần|tê râm ran|tê cứng|tê bì|tê tê|châm chích|kiến bò|mất cảm giác",
    "itch": "ngứa|ngứa ngáy",
    "swell": "sưng|sưng phù|sưng vù|sưng húp|phù|phù nề|húp|húp híp|sưng to|sưng tấy|ấn lõm|ấn vô lõm|ấn vào lõm",
    "burn": "rát|bỏng rát|nóng rát|cay xè|cay",
    "red": "đỏ|đỏ ngầu|đỏ hoe|đỏ tấy",
    "lump": "nổi cục|cục u|nổi u|nổi hạch|hạch|nổi mụn|mọc mụn|mụn|nổi mẩn|mẩn đỏ|nổi đốm|nổi ban|phát ban|nổi hột|nổi|mọc",
    "bleed": "chảy máu|ra máu|rỉ máu",
    "discharge": "chảy mủ|chảy nước|chảy dịch|ra mủ|ra dịch|rỉ nước|rỉ dịch|rỉ mủ|rịn nước|rịn dịch|mưng mủ|đổ ghèn|ghèn|có mủ",
    "weak": "yếu|yếu đi|liệt|bủn rủn",
    "stiff": "cứng|cứng đơ|đơ",
    "tremor": "run|run rẩy|giật|co giật|máy|nháy",
    "loss": "rụng",
    "dry": "khô|khô khốc|khô rát",
    "bruise": "bầm|bầm tím|tím tái|thâm tím",
    "ulcer": "loét|lở|nhiệt|lở loét",
    "ring": "ù|ong ong|lùng bùng|lụp bụp|ù ù",
    "blur": "mờ|nhòe|nhoè|mờ mờ",
    "block": "nghẹt|tắc",
    "smell": "hôi|có mùi",
    "cramp": "chuột rút|vọp bẻ|co rút",
    "tight": "siết|siết chặt|bó chặt|thắt|thắt lại|căng|tức|căng tức|chướng|nặng|đầy|cộm",
    "cold": "lạnh|lạnh ngắt|lạnh toát",
    "hot": "nóng|nóng ran|hâm hấp",
    "taste": "đắng|đắng nghét|đắng ngắt|nhạt|nhạt nhẽo|lạt|lạt lẽo",
    "blister": "phồng rộp|rộp|nổi bọng nước|bọng nước|phồng nước",
    "peel": "tróc|bong tróc|bong|bong da|nứt nẻ|nứt",
})

# Unaccented, these spellings usually mean something else, so the body part must touch them.
_AMBIGUOUS = {"moi", "te", "rat", "do", "noi", "chay", "cung", "kho", "hoi", "mo", "lanh", "nong", "cang", "nang", "day",
              "may", "u", "e", "yeu", "rung", "bam", "lo", "tac", "do"}

# Fixed complaints: (name, category, code or None, phrases).
_FIXED = (
    ("trễ kinh", "menstrual", None, "trễ kinh|chậm kinh|trễ tháng|mất kinh|chưa có kinh|chưa thấy kinh|tắt kinh"),
    ("rong kinh", "menstrual", None, "rong kinh|kinh ra nhiều|rong huyết|ra máu âm đạo|ra huyết âm đạo"),
    ("khí hư bất thường", "genital_f", None, "khí hư|huyết trắng"),
    ("khàn tiếng", "voice", None, "khàn tiếng|khàn giọng|tắt tiếng|mất tiếng|khản tiếng|khản giọng"),
    ("hôi miệng", "mouth", None, "hôi miệng|miệng hôi|hơi thở có mùi"),
    ("chảy máu cam", "nose", None, "chảy máu cam|ra máu cam|chảy máu mũi|ra máu mũi"),
    ("chảy máu chân răng", "tooth", None, "chảy máu chân răng|chảy máu nướu|chảy máu lợi|ra máu chân răng"),
    ("chuột rút", "cramp", None, "chuột rút|vọp bẻ"),
    ("nổi mụn", "skin", None, "nổi mụn|bị mụn|mụn nhọt|mụn trứng cá|mụn bọc"),
    ("cồn cào bao tử", "gi", None, "bao tử cồn cào|bao tử cứ cồn cào|bụng cồn cào|bụng cứ cồn cào|cồn ruột"),
    ("chó, mèo cắn", "bite", None, "chó dại cắn|mèo cắn|mèo cào|chó cào|rết cắn|bọ cạp chích|chuột cắn"),
    ("hay quên", "memory", None, "quên trước quên sau|nói trước quên sau|trí nhớ kém|giảm trí nhớ|hay quên lắm|đãng trí|lú lẫn"),
    ("nổi cục", "skin", None, "nổi cục|nổi u|cục u|nổi mụn cóc"),
    ("bí tiểu", "bladder", None, "bí tiểu|tiểu không được|tiểu không ra|đi tiểu không được"),
    ("tiểu són", "bladder", None, "tiểu són|són tiểu|không nhịn tiểu được|tiểu không tự chủ"),
    ("dị ứng", "allergy", None, "dị ứng"),
    ("bỏng", "burn", None, "bị bỏng|bị phỏng|bỏng nước sôi|phỏng nước sôi|bỏng lửa|phỏng lửa|bỏng dầu|phỏng dầu|"
                        "bị đổ nước sôi|đổ nước sôi vô|đổ nước sôi vào|nước sôi đổ|nước sôi văng|nước sôi dội|dầu sôi văng|dầu văng trúng|phỏng bô|bỏng bô"),
    ("bị cắn, đốt", "bite", None, "chó táp|chó nó táp|đường nó táp|chó nó cắn|chó dại nó cắn|chó cắn|chó nhà cắn|chó hàng xóm cắn|chó lạ cắn|mèo nhà cắn|mèo cắn|mèo cào|chuột cắn|bị cắn|ong đốt|ong chích|côn trùng cắn|côn trùng đốt|"
                                   "kiến cắn|rết cắn|rắn cắn|sứa đốt"),
    ("đứt tay, chân", "injury", None, "đứt tay|đứt chân"),
    ("bong gân, trật khớp", "injury", None, "bong gân|trật khớp|trật chân|trật tay|lật cổ chân"),
    ("té ngã", "injury", None, "bị té|té xe|bị ngã|té ngã|ngã xe|té cầu thang|tai nạn|va đập|chấn thương"),
    ("va đập vào đầu", "head_injury", None, "đập đầu|va đầu|té đập đầu|chấn thương đầu|u đầu"),
    ("hay quên", "general", None, "hay quên|trí nhớ kém|giảm trí nhớ|đãng trí"),
    ("gàu", "hair", None, "gàu|nhiều gàu"),
    ("máy mắt", "tremor", None, "máy mắt|giật mí mắt|giật mắt|nháy mắt liên tục"),
    ("nấc cụt", "abdomen", None, "nấc cụt|nấc hoài"),
    ("ngủ ngáy", "sleep", None, "ngủ ngáy|ngáy to"),
    ("bệnh trĩ", "anus", None, "bị trĩ|búi trĩ|bệnh trĩ|lòi dom"),
    ("cảm", "cold", None, "bị cảm|cảm cúm|cảm lạnh|trúng gió|nhiễm lạnh"),
    ("ngất, xỉu", "general", None, "bị xỉu|bị ngất|ngất xỉu|té xỉu"),
    ("chàm, da khô ngứa", "skin", None, "bị chàm|nổi chàm"),
    ("nấm da", "skin", None, "nấm da|hắc lào|lang ben|bị ghẻ"),
    ("cồn cào ruột", "abdomen", None, "xót ruột|cồn cào ruột|cồn cào bao tử|ruột cồn cào"),
    ("nghe kém", "ear", None, "nghe kém|lãng tai|nghe không rõ"),
    ("đắng miệng", "mouth", None, "đắng miệng|miệng đắng"),
    ("kinh nguyệt không đều", "menstrual", None, "kinh nguyệt không đều|kinh không đều"),
    ("ngủ nhiều", "sleep", None, "ngủ nhiều|ngủ li bì cả ngày"),
    ("ác mộng", "sleep", None, "ác mộng|gặp ác mộng"),
    ("bầm tím", "skin", None, "bầm tím|dễ bầm"),
    ("mưng mủ", "skin", None, "mưng mủ"),
    ("lẹo mắt", "eye", None, "lẹo mắt|mọc lẹo|nổi lẹo|mắt nổi lẹo"),
    ("nổi khối u, cục", "general", None, "khối u|cục u"),
    ("gãy xương", "injury", None, "gãy tay|gãy chân|gãy xương"),
    ("người hâm hấp nóng", "fever", None, "hâm hấp nóng|nóng hâm hấp|hâm hấp|gây gấy|ngây ngấy|hầm hập"),
    ("cụp lưng", "back", "back_pain", "cụp lưng|cụp xương sống|trẹo lưng|sụm lưng|trật lưng"),
    ("vẹo cổ", "neck", None, "vẹo cổ|trẹo cổ"),
    ("đàm vướng cổ", "throat", None, "đàm vướng cổ|vướng đàm"),
    ("say tàu xe", "general", None, "say xe|say tàu xe|say sóng|say tàu"),
    ("nóng trong người", "general", None, "nóng trong người|nóng trong mình|bị nóng trong"),
    ("say nắng", "general", None, "say nắng|say nóng"),
    ("sụp mí", "eye", None, "sụp mí|sụp mi"),
    ("nhìn đôi", "eye", None, "nhìn đôi|nhìn một thành hai"),
    ("tiểu gắt", "urine", "burning_urination", "tiểu gắt|đái gắt|đái buốt|đái rát"),
    ("ăn không được", "gi", "loss_of_appetite", "ăn không được|ăn không nổi|ăn không vô|ăn hổng vô|chán ăn|biếng ăn|bỏ ăn"),
    ("khó ngủ", "sleep", "restlessness", "khó ngủ|mất ngủ|ngủ không được|ngủ không ngon|ngủ hổng được|trằn trọc|thức trắng|trắng đêm"),
    ("khó thở", "breath", "shortness_of_breath", "khó thở|hụt hơi|thở mệt|ngộp thở"),
    ("đau bụng kinh", "menstrual", "abdominal_pain", "đau bụng kinh|đau bụng khi hành kinh|hành kinh đau"),
    ("sút cân", "general", "weight_loss", "mất ký|mất mấy ký|mất vài ký|mất hai ký|mất ba ký|mất bốn ký|mất năm ký|mất mấy kg|sụt cân|sút cân|sụt ký|sụt mấy ký|sụt mấy kg|giảm cân không rõ|ốm đi|gầy đi"),
    ("mau no", "gi", None, "no ngang|mau no|nhanh no|ăn chút là no|ăn xíu là no|ăn vài miếng là no"),
    ("rụng tóc", "hair", None, "tóc rụng|rụng tóc|tóc vướng|tóc ra đầy|tóc rơi"),
    ("bật ngón tay", "joint", None, "ngón tay bật|bật ngón|ngón tay lò xo|ngón tay cò súng|kẹt ngón"),
    ("khát nước", "general", None, "khát nước|khát hoài|uống nước hoài|lúc nào cũng khát|khi nào cũng khát|cứ khát|hay khát|khát khô|khát cháy"),
    ("đổ mồ hôi", "general", "sweating", "đổ mồ hôi|ra mồ hôi|vã mồ hôi|mồ hôi trộm"),
    ("không đi, cử động được", "injury", None,
     "đi không được|không đi được|đi hổng được|đứng không được|không đứng được|không cử động được|cử động không được"),
    ("nước vào tai", "ear", None, "nước trong tai|nước vô tai|nước vào tai|nước trong lỗ tai"),
    ("tiểu nhiều lần", "urine", "frequent_urination",
     "tiểu hoài|đái hoài|đi tiểu hoài|tiểu liên tục|tiểu nhiều lần|tiểu lắt nhắt|tiểu rắt|mắc tiểu hoài"),
    ("nước tiểu bất thường", "urine", None, "nước tiểu đục|tiểu đục|nước tiểu có mùi|tiểu ra mủ"),
    ("nước tiểu đổi màu", "urine", None,
     "nước tiểu màu hồng|nước tiểu màu đỏ|nước tiểu đỏ|nước tiểu hồng|nước tiểu màu nâu|tiểu ra màu đỏ|đái ra máu"),
    ("tim đập bất thường", "chest", "palpitations",
     "tim đập muốn|tim đập thình thịch|tim đập dồn|tim đập loạn|tim đập liên hồi|tim đập bình bịch|tim đập lạc nhịp|tim đập không đều|tim đập nhanh|tim đập mạnh|hồi hộp|đánh trống ngực|hụt nhịp"),
    ("hay khóc", "mind", None, "khóc hoài|hay khóc|khóc suốt"),
    ("người rã rời", "general", None, "rã rời"),
    ("sôi bụng", "gi", None, "óc ách|ọc ạch|bụng kêu|sôi bụng|bụng sôi|sôi ùng ục|sôi ọc ọc"),
    ("tiểu xót", "urine", None, "tiểu là nó xót|tiểu là xót|tiểu bị xót|tiểu xót"),
    ("tiểu đêm", "urine", "frequent_urination", "tiểu đêm|đi tiểu đêm|đái đêm|dậy đi tiểu|dậy tiểu|dậy đi đái|thức dậy đi tiểu"),
    ("táo bón", "gi", "constipation", "mới đi cầu một lần|ngày mới được một lần|ngày mới đi một lần|ngày mới đi được|đi cầu khó|khó đi cầu|đi ngoài khó"),
)
FIXED = _compile({str(index): row[3] for index, row in enumerate(_FIXED)})

_CODES = {
    ("ache", "head"): "headache", ("ache", "chest"): "chest_pain", ("ache", "heart"): "chest_pain",
    ("tight", "chest"): "chest_pain", ("ache", "abdomen"): "abdominal_pain", ("ache", "back"): "back_pain",
    ("ache", "flank"): "flank_pain", ("ache", "neck"): "neck_pain", ("ache", "ear"): "ear_pain",
    ("ache", "throat"): "sore_throat", ("burn", "throat"): "sore_throat", ("ache", "joint"): "joint_pain",
    ("ache", "muscle"): "muscle_pain", ("ache", "skin"): "muscle_pain", ("sore", "skin"): "muscle_pain",
    ("stiff", "neck"): "stiff_neck", ("itch", "skin"): "itching", ("red", "eye"): "eye_redness",
    ("blur", "eye"): "blurred_vision", ("swell", "leg"): "swollen_legs", ("swell", "arm"): "swollen_legs",
    ("block", "nose"): "runny_nose", ("ulcer", "mouth"): "ulcers_on_tongue", ("cold", "arm"): "cold_hands_and_feets",
    ("cold", "leg"): "cold_hands_and_feets", ("itch", "face"): "itching",
}
_PART_KIND = {"head": "head", "hair": "hair", "eye": "eye", "ear": "ear", "nose": "nose", "mouth": "mouth",
              "tooth": "tooth", "jaw": "general", "throat": "throat", "neck": "neck", "shoulder": "shoulder",
              "chest": "chest", "breast": "breast", "heart": "chest", "back": "back", "abdomen": "abdomen",
              "flank": "back", "groin": "general", "anus": "anus", "genital": "genital", "genital_f": "genital_f",
              "genital_m": "genital_m", "wound": "wound", "arm": "joint", "leg": "joint", "knee": "knee", "joint": "joint",
              "muscle": "joint", "skin": "skin", "nail": "skin", "face": "general"}
# The sensation can matter more than the place when choosing what to advise.
_SENSE_KIND = {"numb": "numbness", "weak": "weakness", "tremor": "tremor", "swell": "swelling", "cramp": "cramp",
               "ring": "tinnitus"}
# Guide category for a symptom that is already in the catalogue. Aching all over is not a joint matter (L-331).
CODE_KIND = {
    "headache": "head", "back_pain": "back", "neck_pain": "neck", "stiff_neck": "neck", "joint_pain": "joint",
    "muscle_pain": "general","ear_pain": "ear", "eye_redness": "eye", "blurred_vision": "eye", "itching": "skin",
    "rash": "skin", "skin_pimples": "skin", "skin_peeling": "skin", "swollen_legs": "swelling",
    "sore_throat": "throat", "difficulty_swallowing": "throat", "runny_nose": "cold", "sneezing": "cold",
    "abdominal_pain": "abdomen", "abdominal_discomfort": "abdomen", "bloating": "abdomen", "acidity": "abdomen",
    "nausea": "gi", "vomiting": "gi", "diarrhea": "gi", "constipation": "gi", "bloody_stool": "gi",
    "loss_of_appetite": "gi", "chest_pain": "chest", "palpitations": "chest", "shortness_of_breath": "breath",
    "cough": "cough", "phlegm": "cough", "blood_in_sputum": "cough", "fever": "fever", "high_fever": "fever",
    "chills": "fever", "dizziness": "dizzy", "spinning_movements": "dizzy", "fatigue": "fatigue",
    "restlessness": "sleep", "anxiety": "mind", "mood_swings": "mind", "burning_urination": "urine",
    "frequent_urination": "urine", "blood_in_urine": "urine", "flank_pain": "urine",
    "ulcers_on_tongue": "mouth", "swollen_lymph": "general", "sweating": "general", "weight_loss": "general",
}

_PLACE_FIRST = {"wound", "genital", "genital_f", "genital_m", "anus", "breast", "eye", "ear", "mouth", "tooth", "throat", "chest", "knee"}
# What is seen or felt on the skin goes to the skin doctor even when it sits on a hand or a leg (L-327). On the neck
# "khô cổ", "ngứa cổ", "rát cổ" speak of the throat, so only marks seen from outside count there.
_SKIN_SENSES = {"blister", "peel", "dry", "itch", "lump", "red", "burn", "ulcer"}
_SKIN_PARTS = {"arm", "leg", "face", "shoulder", "back", "jaw", "groin"}
_NECK_MARKS = {"peel", "lump", "red"}
_AFTER_SENSE = {"cái", "cai", "ở", "trong", "vùng", "chỗ", "hai", "cả", "mấy", "bên", "ngay", "phần", "nguyên", "khắp",
                "trái", "phải", "mé", "phía", "quanh", "sau", "trước", "trên", "dưới", "giữa", "gần", "cạnh", "con", "hết", "hết cả", "luôn", "mỏi"}
_BEFORE_SENSE = set("""nghe bị hay cứ đang thấy cảm giác nó thì cũng hơi rất lại hai bên trái phải trên dưới của tôi tui mình em con
cháu bác chú cô anh chị dạo này nay thường xuyên luôn bỗng nhiên tự dưng khá lắm quá không chưa chẳng hết đỡ có là sau
trước bữa hôm giờ đó á nè và với vẫn còn mới vừa bắt đầu lúc càng ngày nhiều ít cả mấy khá nghe như ra cái chỗ vùng ngoài
trong phía ai hắn sáng tối đêm chiều trưa khi ngủ dậy hết""".split())
_COUNTED = {"bua", "ngay", "hom", "tuan", "thang", "nam", "lan", "gio", "phut", "tieng", "dem", "nay", "cai", "cho"}
_NEGATIONS = {"không", "chưa", "chẳng", "chả", "đâu"}
# "Không còn đau" keeps its "còn": there it is not a contrast.
_SPLIT = re.compile(r"[.,;:!?\n()]+|\b(?:nhưng|nhung)\b|(?<!không )(?<!hết )(?<!vẫn )\bcòn\b", re.I)


def _clauses(message, tokens):
    """Token ranges between punctuation or a contrast word."""
    cuts = [match.span() for match in _SPLIT.finditer(message)]
    ranges, start = [], 0
    for index, token in enumerate(tokens):
        inside = any(begin <= token.start < end for begin, end in cuts)
        broken = index > start and any(tokens[index - 1].end <= begin < token.start + 1 for begin, _ in cuts)
        if inside:
            if index > start:
                ranges.append((start, index))
            start = index + 1
        elif broken:
            ranges.append((start, index))
            start = index
    if start < len(tokens):
        ranges.append((start, len(tokens)))
    return ranges


def _pair(tokens, sense, bodies, senses):
    """The body part this sensation is about: just after it, or before it."""
    best = None
    bare = tokens[sense.first].raw == tokens[sense.first].bare and tokens[sense.first].bare in _AMBIGUOUS
    taken = {i for other in senses for i in range(other.first, other.last)}
    for body in bodies:
        if body.first >= sense.last:
            # "Sưng nhẹ ở bên má": how bad it is does not separate the sensation from the place.
            gap = [t for t in tokens[sense.last:body.first] if t.raw not in {"nhẹ", "nhiều", "lắm", "lên", "to"}]
            allowed = len(gap) <= 2 and all(t.raw in _AFTER_SENSE or t.bare in {"cai", "o", "vung", "hai", "ben"} for t in gap)
        elif body.last <= sense.first:
            gap = tokens[body.last:sense.first]
            # "Khó há miệng và bị sưng ở má": after "và bị" a new thing is being said.
            if any(a.raw in {"và", "với"} and b.raw == "bị" for a, b in zip(gap, gap[1:])):
                continue
            allowed = len(gap) <= 6 and all(
                t.raw in _BEFORE_SENSE or body.last + i in taken or t.raw == t.bare and t.bare in _FOLDED_BEFORE
                for i, t in enumerate(gap))
        else:
            continue
        if tokens[sense.first].raw in {"đầy", "chướng"} and body.key not in {"abdomen", "chest", "ear"}:
            continue  # "tóc vướng đầy tay" is a handful
        if not allowed or bare and gap or tokens[sense.first].raw == "máy" and tokens[body.first].raw == "người":
            continue
        score = (len(gap), 0 if body.first >= sense.last else 1)
        if best is None or score < best[0]:
            best = (score, body)
    return best and best[1]


_FOLDED_BEFORE = {fold_text(word) for word in _BEFORE_SENSE}


def _state(message, tokens, clause, first, last, *, fixed=False):
    """present, absent, resolved, unsure, or None when the words are not a report.

    A fixed complaint may hold "không" itself ("ăn không được"), so only the words
    around it can deny it.
    """
    begin, end = clause
    whole = " ".join(t.bare for t in tokens[begin:end])
    # A doctor's words or a question about a disease name are not the speaker's own report.
    if re.search(r"\b(?:(?:bac si|bs) (?:noi|bao|chan doan|ket luan)|duoc chan doan|co (?:chac|phai)\b.*\b(?:khong|hong))\b", whole):
        return None
    if re.search(r"\b(?:neu|gia su|vi du|chang han|la gi|trieu chung cua|hoi ve|muon hoi)\b", whole):
        return None
    if first > begin and tokens[first - 1].raw in {"thuốc", "thuoc"}:
        return None
    if re.search(r"\b(?:hoi nho|hoi xua|hoi truoc|truoc day|truoc kia|da tung|tung bi|nam ngoai)\b", whole) and not re.search(
            r"\b(?:van|gio|lai|tai phat)\b", whole):
        return None
    lead = [t.raw for t in tokens[max(begin, first - 3):first]]
    inner = [] if fixed else [t.raw for t in tokens[first:last]]
    tail = [t.raw for t in tokens[last:min(end, last + 4)]]
    lead_bare = " ".join(t.bare for t in tokens[max(begin, first - 4):first])
    # A guessed cold is a guess about the cause, not a complaint to follow up.
    if "cam" in [t.bare for t in tokens[first:last]] and re.search(r"\bnghi\b", lead_bare):
        return None
    # A fear of having something is not a report of it.
    if re.search(r"\b(?:lo|so)(?: minh| em| toi| tui)? (?:bi|mac|la)\b", lead_bare):
        return None
    if re.search(r"\b(?:hinh nhu|co le|chac(?: la)?|nghi(?: la)?|so (?:bi|la)|khong biet co|lieu)\b", lead_bare):
        return "unsure"
    if {"hết", "khỏi"} & set(lead[-2:] + inner) or re.match(r"(?:(?:thì|đã|cũng) )*(?:hết|khỏi)\b(?! (?:được|nổi|hẳn chưa))",
                                                            " ".join(tail)):
        return "resolved"
    negated = bool(_NEGATIONS & set(lead[-2:] + inner)) or "không còn" in " ".join(lead)
    if re.match(r"(?:(?:thì )?(?:không|chưa|chẳng)|thì (?:hong|hông|hổng|ko))(?: (?:có|bị))?(?: (?:đâu|ạ|à|nha|nghen))?$",
                " ".join(tail)):
        negated = True
    if negated:
        return "absent"
    after = " ".join(t.bare for t in tokens[last:end])
    words = " ".join(t.bare for t in tokens[first:last])
    # "Không phải vì đau ngực" rejects a cause; "ăn không được vì đau bụng" is that pain's effect.
    if re.search(r"\b(?:khong|chang|chua|hong) phai (?:la )?(?:vi|do|tai|boi)\b", " ".join(t.bare for t in tokens[begin:first])):
        return None
    if fixed and re.match(r"(?:la )?(?:vi|do|tai) ", after):
        return None
    if "hoi hop" in words and re.search(r"\b(?:cho (?:diem|ket qua)|di thi|thi cu|phong van|lo lang|hoi hop cho)\b", whole):
        return None
    if re.search(r"\bco phai\b", whole) and re.search(r"\b(?:khong|hong)$", after or whole):
        return "unsure"
    return "present"


_CHILD_SUBJECT = re.compile(r"^\s*(?:bé|em bé|con bé|thằng bé|thằng nhỏ|con nhỏ|con gái|con trai|ba|má|mẹ|bố) (?:bị|đang|nhà|của)\b")


def _who(message, tokens, clause, first):
    before = message[tokens[clause[0]].start:tokens[first].start]
    head = message[:tokens[first].start].lower()
    if OTHER_PERSON.search(subject_text(before)) or _CHILD_SUBJECT.search(head):
        return "other"
    return "self"


_QUALIFIERS = {"khôn", "cấm", "cửa", "hàm", "cái", "trỏ", "giữa", "áp", "út", "cá"}


def _surface(message, tokens, first, last):
    return message[tokens[first].start:tokens[last - 1].end]


# "nước tiểu đục và hôi": the second word belongs to the same complaint.
_ALSO_SO = re.compile(r"^(?:,| và| va| với| voi)(?: có)?(?: mùi)? (?:hôi|hoi|khai|tanh)\b", re.I)


def _quote_end(message, end):
    more = _ALSO_SO.match(message[end:])
    return end + more.end() if more else end


def _senses(tokens):
    # "may bua nay" is "mấy bữa nay" typed without accents, not a twitch.
    return [hit for hit in _find(tokens, SENSE)
            if not (tokens[hit.first].bare == "may" and hit.last < len(tokens) and tokens[hit.last].bare in _COUNTED)
            # In a sentence typed with accents, "do" means "because", not "đỏ".
            and not (hit.key == "red" and tokens[hit.first].raw == "do" and any(not t.raw.isascii() for t in tokens))]


def findings(message, tokens):
    bodies, senses = _find(tokens, BODY), _senses(tokens)
    fixed = _find(tokens, FIXED)
    covered = {i for hit in fixed for i in range(hit.first, hit.last)}
    clauses = _clauses(message, tokens)

    def clause_of(index):
        return next((span for span in clauses if span[0] <= index < span[1]), (index, index + 1))

    found = []
    for hit in fixed:
        name, kind, code, _ = _FIXED[int(hit.key)]
        clause = clause_of(hit.first)
        if hit.first and tokens[hit.first - 1].raw == "như":  # "đau như bị chó cắn" is a simile
            continue
        state = _state(message, tokens, clause, hit.first, hit.last, fixed=True)
        if state is None:
            continue
        found.append({"code": code or "other", "state": state, "who": _who(message, tokens, clause, hit.first),
                      "quote": message[tokens[hit.first].start:_quote_end(message, tokens[hit.last - 1].end)], "name": name, "kind": kind,
                      "span": (tokens[hit.first].start, tokens[hit.last - 1].end),
                      "sense_span": (tokens[hit.first].start, tokens[hit.last - 1].end)})
    for sense in senses:
        if covered & set(range(sense.first, sense.last)):
            continue
        clause = clause_of(sense.first)
        local = [b for b in bodies if clause[0] <= b.first and b.last <= clause[1]
                 and (b.last <= sense.first or b.first >= sense.last) and not covered & set(range(b.first, b.last))]
        body = _pair(tokens, sense, local, senses)
        if body is None:
            # "Chỉ đau ít thôi, ở cổ tay": the place comes in the next clause, led by "ở".
            after = next((span for span in clauses if span[0] >= clause[1]), None)
            body = next((b for b in bodies if after and tokens[after[0]].raw in {"ở", "ngay", "tại", "chỗ"}
                         and b.first - after[0] <= 3 and b.last <= after[1]), None) if not local else None
            if body is None:
                continue
            state = _state(message, tokens, clause, sense.first, sense.last)
            # "Không phải là không đau" is a pain.
            lead = " ".join(t.bare for t in tokens[clauses[0][0]:sense.first])
            if state == "absent" and re.search(r"\bkhong phai (?:la )?khong$", lead):
                state = "present"
            first, last = min(sense.first, body.first), max(sense.last, body.last)
        else:
            first, last = min(sense.first, body.first), max(sense.last, body.last)
            state = _state(message, tokens, clause, first, last)
        if state is None:
            continue
        end = body.last
        while end < clause[1] and tokens[end].raw in _QUALIFIERS and end - body.last < 2:
            end += 1
        start = body.first
        if start > clause[0] and tokens[start - 1].raw in {"hai", "mấy"}:
            start -= 1
        part = _surface(message, tokens, body.first, end)
        feeling = _surface(message, tokens, sense.first, sense.last)
        code = _CODES.get((sense.key, body.key))
        kind = _SENSE_KIND.get(sense.key) or _PART_KIND[body.key]
        if sense.key == "bleed" and body.key == "nose":
            kind = "nose"
        # "Đầu ong ong" is a heavy head; only ears ring.
        if sense.key == "ring" and body.key == "head" and "ong ong" in feeling.lower():
            kind = "head"
        if sense.key in _SKIN_SENSES and body.key in _SKIN_PARTS or sense.key in _NECK_MARKS and body.key == "neck":
            kind = "general" if "hạch" in feeling.lower() else "skin"
        # For these places the place decides where to go, whatever the sensation.
        if body.key in _PLACE_FIRST:
            kind = _PART_KIND[body.key]
        found.append({"code": code or "other", "state": state, "who": _who(message, tokens, clause, first),
                      "quote": message[tokens[first].start:_quote_end(message, tokens[max(last, end) - 1].end)],
                      "name": f"{feeling} {part}".lower(), "kind": kind, "sense": sense.key, "part": body.key,
                      "span": (tokens[first].start, tokens[max(last, end) - 1].end),
                      "sense_span": (tokens[sense.first].start, tokens[sense.last - 1].end)})
    unique = {}
    for item in sorted(found, key=lambda item: item["span"]):
        same = (item["sense"], item["part"]) if "sense" in item else item["name"]
        unique.setdefault((same, item["who"], item["state"]), item)
    return list(unique.values())


_NUMBER = r"(?:\d{1,3}|(?:một|hai|ba|bốn|năm|sáu|bảy|tám) (?:hai|ba|bốn|năm|sáu|bảy|tám|chín)(?= (?:phút|giờ|tiếng|ngày|hôm|bữa|tuần|tháng|năm|đêm))|một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười|mấy|vài|nửa|cả|một vài|hai ba|ba bốn|đôi)"
_UNIT = r"(?:phút|giờ|tiếng|ngày|hôm|bữa|tuần|tháng|năm|đêm)"
_MOMENT = (r"(?:hôm qua|hôm kia|hôm bữa|tối qua|tối hôm qua|đêm qua|sáng nay|sáng sớm|trưa nay|chiều nay|tối nay|hôm nay|"
           r"sáng hôm qua|chiều hôm qua|tuần trước|tuần rồi|tháng trước|tháng rồi|hồi sáng|hồi tối|hồi trưa|hồi chiều|"
           r"mới đây|nãy giờ|bữa giờ|dạo này|mấy nay|lâu nay|lâu rồi)")
_ONSET = (rf"(?:(?:từ|khoảng|chừng|tầm|gần|hơn|được|cách đây|đã|suốt|cỡ|mới) )*(?:{_NUMBER} {_UNIT}(?: (?:nay|rồi|trước|qua|này|hơn|rày|liền|trời))*"
          rf"|{_MOMENT})(?: (?:tới|đến) (?:giờ|nay))?(?: (?:nay|rồi))?")
_PLACE = (r"(?:(?:hàm|bụng|lưng|vùng) )?(?:(?:phía )?(?:trên|dưới|sau|trước) (?:bên )?(?:trái|phải)|bên (?:trái|phải|hông)|"
          r"(?:cả )?(?:hai|một) bên|(?:trên|dưới|quanh) rốn|phía (?:trên|dưới|sau|trước|trong|ngoài)|hàm (?:trên|dưới)|"
          r"bụng (?:trên|dưới)|sau gáy|thái dương|đỉnh đầu|chính giữa|ở giữa)(?: (?:bên )?(?:trái|phải))?")
_SEVERITY = (r"(?:(?:bị )?hoài à|thường xuyên|tái đi tái lại|dữ dội|chịu (?:không|hổng) nổi|không chịu nổi|chịu hết nổi|quá trời(?: đất)?|quá mạng|rất (?:đau|nhiều|nặng)|"
             r"(?:đau|nhiều|nặng) (?:lắm|quá)|âm ỉ|từng cơn|liên tục|nhẹ(?: thôi| nhàng)?|hơi hơi|vừa vừa|vừa phải|"
             r"ngày càng (?:nặng|đau|nhiều)|đỡ (?:hơn|nhiều|rồi)|\d{1,2} ?/ ?10)")
_TRIGGER_HEAD = r"(?:mỗi khi|mỗi lần|mỗi lúc|sau khi|khi|lúc|hễ|cứ|vừa)"
_DAYTIME = r"(?:sáng (?:ngủ )?dậy|(?:lúc )?(?:mới )?ngủ dậy|về đêm|ban đêm|ban ngày|buổi (?:sáng|trưa|chiều|tối))"
_MOVES = r"(?:giơ|nâng|với|quay|cử động|chạy|bước|cầm|mang|vác|cười|hít|thở|đọc|nhìn)"
_TRIGGER = (rf"(?:^|(?<=[,;.] )){_TRIGGER_HEAD}\b[^,.!?;]+|\b(?:sau khi|mỗi khi|mỗi lần|khi|lúc) [^,.!?;]+|"
            r"[^,.!?;]*\b(?:ăn|uống|nằm|ngồi|đứng|đi|leo|nhai|nuốt|ngủ|làm|cúi|xoay|vận động|gắng sức|trời lạnh|thức|"
            + _MOVES + r")\b[^,.!?;]*"
            r"(?: là | thì | (?:là )?(?:bị|đau|nhức|choáng|tê|mỏi|ho|khó thở|ngứa|nặng hơn|đỡ)\b)[^,.!?;]*|" + _DAYTIME)


@lru_cache(maxsize=None)
def _detail_pattern(body):
    return re.compile(rf"(?<!\w)(?:{body})(?!\w)", re.I)


def _unaccented(message):
    return all(ord(char) < 128 for char in message)


def _search(pattern, message):
    """Match accented text as written; fold both sides only for text typed without accents."""
    if not _unaccented(message):
        return _detail_pattern(pattern).search(message)
    return _detail_pattern(fold_text(pattern)).search(message)


def details(message):
    text = unicodedata.normalize("NFC", message)
    rows = []
    # "Không phải từ sáng", "không chắc", "từ sáng hay từ trưa" give no detail to record.
    # Neither does a question: "nghỉ mấy ngày thì hết" does not say when it began.
    if re.search(r"\b(?:khong phai|khong chac|khong ro|khong nho|chua ro|chua chac|hay tu|hay la|"
                 r"thi (?:het|khoi|do)|bao lau|lam sao|the nao|duoc khong)\b", fold_text(text)):
        return rows
    for field, pattern in (("onset", _ONSET), ("location", _PLACE), ("severity", _SEVERITY), ("trigger", _TRIGGER)):
        match = _search(pattern, text)
        if not match:
            continue
        quote = text[match.start():match.end()].strip()
        # "Có bầu 5 tháng" and "bé 8 tháng" give an age, not how long it has been going on.
        if field == "onset" and re.search(r"\b(?:bau|thai|be|con|chau)(?: (?:duoc|nha))?(?: (?:toi|tui|minh|em))?\s*$",
                                          fold_text(text[:match.start()])) and re.match(r"\d{1,2} (?:tuần|tháng)\b(?! (?:nay|rồi))", quote):
            continue
        # An age is not a duration, and "lúc nào" asks rather than tells.
        if field == "onset" and re.match(r"\s*(?:tuổi|tuoi|lần|lan)\b", text[match.end():]):
            continue
        # "Cứng khớp chừng 10 phút" says how long it lasts, not when it began.
        if field == "onset" and re.search(r"\b(?:phut|tieng|gio)\b", fold_text(quote)) and not re.search(
                r"\b(?:tu|cach|nay|roi|truoc|qua|toi|den)\b", fold_text(text[:match.end()])):
            continue
        if field == "trigger" and (re.search(r"\b(?:nào|nao)\b", quote) or len(quote) > 80
                                   or re.search(r"\b(?:binh thuong|khong sao|khong dau|khong bi)\b", fold_text(quote))):
            continue
        rows.append({"field": field, "quote": quote})
    return rows


_ACTS = (
    ("greeting", r"^(?:(?:xin )?chao|alo|hello|hi)(?: (?:ban|em|anh|chi|bac si|bac|shop|ad|a|nha|nhe|oi|ne))*"
                 r"(?: co ai(?: o do)? (?:khong|hong))?$"),
    ("ask_advice", r"\b(?:nen lam (?:gi|sao)|phai lam (?:gi|sao)|lam sao (?:gio|bay gio|day|vay|het)|(?:gio )?lam sao$|"
                   r"lam the nao|(?:kham|di) (?:khoa|o) (?:nao|dau)|di dau kham|kham (?:khoa )?gi|kham (?:o )?dau|"
                   r"co (?:can|nen) (?:phai )?(?:di )?(?:kham|benh vien|vien|bac si|cap cuu)|"
                   r"(?:can|nen) (?:phai )?(?:di )?(?:kham|benh vien|vien|bac si) (?:khong|hong)|uong (?:thuoc )?gi|thuoc gi|"
                   r"(?:chua|tri|xu ly|xu tri|cham soc) (?:sao|the nao|bang cach nao|kieu gi)|(?:kieng|nen an|nen uong|phai an) gi|"
                   r"lam sao (?:cho|de)\b|an gi (?:duoc|cho)|chich ngua (?:khong|hong)|"
                   r"(?:cam (?:mau )?sao|lam sao cam)|thi (?:het|khoi)$|bao lau (?:thi )?(?:het|khoi)|"
                   r"co (?:can|nen) (?:phai )?(?:cat|mo|tiem|chich|nhap vien|xet nghiem|sieu am)\b[a-z ]{0,15}(?:khong|hong)|"
                   r"(?:xin )?tu van|chi (?:minh|em|tui|toi) cach|hoi (?:ve )?thuoc|thuoc (?:dau|tri|chua|nao)|"
                   r"(?:gio|bay gio) sao)\b"),
    ("ask_result", r"\b(?:bi (?:gi|sao|benh gi|chung gi|cai gi)|la (?:benh|trieu chung|dau hieu) gi|benh gi (?:vay|day)|"
                   r"co sao (?:khong|hong)|co (?:nguy hiem|nang|dang lo|nghiem trong) (?:khong|hong)|nguy hiem (?:khong|hong)|"
                   r"sao vay (?:ta|ban|bac si)?|nguyen nhan|tai sao|vi sao|do dau)\b|\bco phai (?:la )?[a-z ]{2,40} (?:khong|hong)$"),
    ("about", r"\b(?:ban la ai|ban lam (?:duoc )?gi|ban ten gi|may la ai|day la gi)\b"),
    ("thanks", r"\b(?:cam on|thanks?|thank you)\b"),
)


def read(message):
    """The local reading of one turn, shaped like a decoded model answer."""
    text = unicodedata.normalize("NFC", message)
    tokens = tokenize(text)
    norm = " ".join(t.bare for t in tokens)
    found = findings(text, tokens)
    extra = details(text)
    named = {row["quote"].casefold() for row in found}
    extra = [row for row in extra if row["quote"].casefold() not in named]
    act = next((name for name, pattern in _ACTS if re.search(pattern, norm)), None)
    if act in {None, "thanks"} and found:
        act = "health_report"
    elif act is None and re.search(r"\b(?:lo(?: lang)?|so qua|so lam|so minh|hoang mang|buon|stress|chan nan|met moi trong long|khoc|khong muon lam gi)\b",
                                   # A child crying is something to look into, not the writer's feeling.
                                   re.sub(r"\bkhoc\b", " ", norm) if CHILD.search(norm) else norm):
        act = "emotion"
    elif act is None and extra:
        act = "answer"
    elif act is None and re.search(r"\b(?:troi (?:nong|lanh|mua)|ket xe|an com chua|khoe khong)\b", norm):
        act = "smalltalk"
    act = {"greeting": "smalltalk", "about": "smalltalk", "thanks": "smalltalk"}.get(act, act) or "other"
    return {"act": act, "findings": found, "details": extra, "offline": True, "topics": topics(tokens)}


def body_word(message):
    """The first body part the turn names, as the patient wrote it; "" if none."""
    text = unicodedata.normalize("NFC", message)
    tokens = tokenize(text)
    # "người", "mình" name no place to ask about.
    hits = [hit for hit in _find(tokens, BODY)
            if tokens[hit.first].raw != tokens[hit.first].bare and (hit.key != "skin" or tokens[hit.first].bare == "da")]
    return text[tokens[hits[0].first].start:tokens[hits[0].last - 1].end].lower() if hits else ""


# A baby or small child, however the parent says it; matched on text without accents.
CHILD = re.compile(r"\b(?:em be|so sinh|thang (?:be|nho|cu)|con (?:be|nho)|be nha|be (?:khoc|bi|no|khong|cu)|chau be)\b")


def topics(tokens):
    """Guide categories named in the turn, even inside a question ("thuốc đau răng gì")."""
    bodies = _find(tokens, BODY)
    named = [_FIXED[int(hit.key)][1] for hit in _find(tokens, FIXED)]
    for sense in _senses(tokens):
        body = _pair(tokens, sense, bodies, [sense])
        if body:
            named.append(_SENSE_KIND.get(sense.key) or _PART_KIND[body.key])
    return list(dict.fromkeys(named))


def active():
    return os.environ.get("YAI_LOCAL_NLU", "true").strip().lower() not in {"0", "false", "no", "off"}


def combine(model, local):
    """A model answer wins; the local reading fills whatever it left out."""
    if not model:
        return local
    quotes = [row["quote"].casefold() for row in model["findings"]]
    codes = {row["code"] for row in model["findings"] if row["code"] != "other"}
    extra = [row for row in local["findings"]
             if row["code"] not in codes and not any(row["quote"].casefold() in q or q in row["quote"].casefold() for q in quotes)]
    # A model quote carries no category; borrow the local one for the same words.
    kinds = {row["quote"].casefold(): row for row in local["findings"]}
    merged = []
    for row in model["findings"]:
        twin = next((value for key, value in kinds.items()
                     if key in row["quote"].casefold() or row["quote"].casefold() in key), None)
        # "Đau cái vai" is a shoulder complaint; a general muscle ache would lose where it hurts.
        if twin and row["code"] == "muscle_pain" and twin["code"] == "other" and twin.get("part"):
            merged.append(twin)
        elif twin and row["code"] == "joint_pain" and twin["code"] == "other" and twin.get("kind") in {"knee", "shoulder", "joint"}:
            merged += [row, twin]  # the listed sign, and which joint it is
        elif twin and row["code"] == "other" == twin["code"] and row["quote"].casefold() in twin["quote"].casefold():
            if twin not in merged:  # the model cut the patient's words short: "hôi" out of "nước tiểu đục và hôi"
                merged.append(twin)
        else:
            merged.append({**row, "kind": twin["kind"]} if twin and row["code"] == "other" else row)
    fields = {row["field"] for row in model["details"]}
    return {**model, "findings": merged + extra, "topics": local.get("topics", []),
            "details": model["details"] + [row for row in local["details"] if row["field"] not in fields],
            "act": local["act"] if model["act"] == "other" else model["act"]}
