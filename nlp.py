"""Extract normalized symptoms and their assertion state from Vietnamese text."""
import re
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from typing import Dict, List


INTENSITY_MODIFIERS: Dict[str, float] = {
    "rất nhẹ":    0.40,
    "hơi hơi":    0.50,
    "thoáng":     0.45,
    "nhẹ lắm":    0.50,
    "nhẹ":        0.60,
    "ít":         0.65,
    "hơi":        0.70,
    "vừa vừa":    0.80,
    "vừa":        0.85,
    "khá":        0.90,
    "nặng lắm":   1.25,
    "dữ dội":     1.30,
    "cực kỳ":     1.30,
    "cực":        1.20,
    "rất nặng":   1.20,
    "rất cao":    1.20,
    "cao":        1.10,
    "rất":        1.15,
    "nặng":       1.15,
    "nhiều":      1.05,
}

# "vừa" says how bad only beside the complaint or at the end; elsewhere it is "just now" or "both ... and".
_DEGREE_VUA = re.compile(r"\b(?:đau|nhức|mức(?: độ)?|cũng|sốt|ở mức|hơi)\s+vừa\b|\bvừa\s*(?:phải\b|thôi\b|vậy\b|vừa\b|$|[,.;!?])")

SYMPTOM_KEYWORDS_RAW: Dict[str, List[str]] = {

    # ── HÔ HẤP ────────────────────────────────────────────
    "fever": [
        "sốt cao kéo dài", "sốt kéo dài", "bị sốt cao",
        "nóng người sốt", "thân nhiệt cao", "người đang nóng",
        "sốt nhẹ", "sốt vừa", "bị sốt", "sốt", "nóng người",
        "người nóng", "38 độ", "39 độ", "40 độ",
        "fever", "high temperature", "pyrexia",
    ],
    "high_fever": [
        "sốt rất cao", "sốt cao 39", "sốt cao 40",
        "sốt trên 39", "sốt 39 độ", "sốt 40 độ",
        "sốt cao đột ngột", "sốt cao",
        "high fever", "very high fever",
    ],
    "cough": [
        "ho ra máu", "ho có đờm xanh", "ho có đờm vàng",
        "ho kéo dài lâu", "ho khan kéo dài", "ho có đờm",
        "ho nhiều lần", "ho nhiều", "ho kéo dài", "ho khan",
        "hay ho", "ho", "cough", "coughing", "dry cough", "wet cough",
    ],
    "phlegm": [
        "có đờm", "đờm nhiều", "khạc đờm", "khạc nhổ", "có đàm", "khạc đàm",
        "đờm xanh", "đờm vàng", "đờm có máu", "đờm gỉ sét",
        "phlegm", "sputum", "mucus in throat",
    ],
    "blood_in_sputum": [
        "ho ra máu", "khạc ra máu", "đờm có máu", "máu trong đờm",
        "blood in sputum", "hemoptysis",
    ],
    "runny_nose": [
        "nước mũi chảy nhiều", "chảy nước mũi xanh",
        "chảy nước mũi", "mũi chảy nước", "sổ mũi nhiều",
        "sổ mũi", "nghẹt mũi", "mũi nghẹt", "ngạt mũi", "tịt mũi", "mũi chảy",
        "runny nose", "stuffy nose", "nasal congestion", "rhinorrhea",
    ],
    "sore_throat": [
        "đau rát họng", "nuốt rất đau", "đau khi nuốt",
        "họng rát", "đau họng nhiều",
        "đau họng", "viêm họng", "họng đau", "rát họng", "rát cổ họng", "cổ họng rát", "đau cổ họng", "cổ họng đau",
        "sore throat", "throat pain", "pharyngitis",
    ],
    "sneezing": [
        "hắt hơi liên tục", "hắt hơi nhiều lần", "hắt hơi liên tiếp",
        "hắt hơi", "nhảy mũi", "hắt xì hơi", "hắt xì",
        "sneezing", "sneeze",
    ],
    "shortness_of_breath": [
        "thở không ra hơi", "thở không được", "thở không nổi", "không thở nổi", "không thở được",
        "hụt hơi nhiều", "khó thở nhiều",
        "khó thở", "thở khó", "hụt hơi", "thở nặng", "thở gấp",
        "ngộp thở", "ngợp thở", "thở hổng ra hơi", "thở dốc",
        "shortness of breath", "breathing difficulty", "dyspnea",
    ],

    # ── TIM MẠCH ──────────────────────────────────────────
    "chest_pain": [
        "đau tức vùng ngực", "tức nặng ngực",
        "đau vùng ngực", "tức ngực nhiều",
        "nhói ngực", "ngực nhói", "nhói ở ngực", "nhói ở tim", "nhói vùng tim",
        "đau giữa ngực", "đau ở giữa ngực", "đau ngay giữa ngực", "tức giữa ngực", "nhói giữa ngực", "đau thắt giữa ngực",
        "đau ngực", "tức ngực", "ngực đau", "ngực tức", "đau tim", "đau thắt ngực", "thắt ngực", "đau thắt ở ngực",
        "nặng ngực", "đè nặng ngực", "ngực bị đè",
        "chest pain", "chest tightness", "chest pressure",
    ],
    "palpitations": [
        "tim đập nhanh loạn", "đánh trống ngực mạnh",
        "tim đập nhanh", "hồi hộp nhiều", "đánh trống ngực", "tim đập thình thịch","tim đập lạc nhịp","tim đập không đều","tim lỡ nhịp", "tim đập dồn dập",
        "tim đập mạnh", "hồi hộp", "tim đập loạn",
        "palpitations", "rapid heartbeat", "tachycardia",
    ],

    # ── TIÊU HÓA ──────────────────────────────────────────
    "nausea": [
        "cảm giác buồn nôn", "buồn nôn nhiều",
        "muốn nôn", "nôn nao", "buồn nôn", "mắc ói", "muốn ói", "buồn ói", "lợm giọng",
        "nausea", "nauseated", "feel like vomiting",
    ],
    "vomiting": [
        "nôn ra máu", "nôn mửa nhiều", "ói mửa nhiều",
        "nôn mửa", "ói mửa", "bị nôn", "nôn liên tục",
        "nôn", "ói",
        "vomit", "vomiting", "throwing up",
    ],
    "diarrhea": [
        "đi ngoài nhiều lần", "đi lỏng nhiều lần",
        "tiêu chảy nhiều", "phân lỏng", "đi cầu nhiều",
        "tiêu chảy", "đi ngoài nhiều", "đi lỏng", "ỉa chảy", "tào tháo rượt", "bị tào tháo", "đi cầu ra nước",
        "đi ngoài ra nước", "đi cầu lỏng", "đi ngoài lỏng",   
        "diarrhea", "loose stool", "loose bowel",
    ],
    "abdominal_pain": [
        "đau bụng dưới nhiều", "quặn bụng dữ dội",
        "đau bụng dưới", "đau vùng rốn", "đau thượng vị",
        "quặn bụng", "đau dạ dày", "đau bao tử", "đau cái bao tử", "xót bao tử", "cồn cào bao tử", "đau vùng bụng",
        "đau bụng", "bụng đau",
        "abdominal pain", "stomach ache", "stomach pain", "belly pain",
    ],
    "bloating": [
        "bụng đầy hơi", "chướng bụng", "bụng chướng", "đầy bụng",
        "khó tiêu", "ợ hơi", "đầy hơi", "ăn không tiêu", "sình bụng",
        "bloating", "flatulence", "indigestion",
    ],
    "acidity": [
        "ợ chua", "ợ nóng", "nóng rát thượng vị", "trào ngược",
        "chua miệng", "rát thực quản", "acid dạ dày",
        "nóng ruột", "heartburn", "acid reflux", "acidity",
    ],
    "ulcers_on_tongue": [
        "loét miệng", "nhiệt miệng", "loét lưỡi",
        "vết loét trong miệng", "đau miệng do loét",
        "mouth ulcers", "canker sores", "oral ulcers",
    ],
    "constipation": [
        "không đi ngoài được", "khó đi ngoài",
        "táo bón", "phân cứng", "chưa đi cầu được", "chưa đi ngoài được", "không đi cầu được",
        "constipation", "hard stool",
    ],
    "loss_of_appetite": [
        "không muốn ăn gì", "không muốn ăn uống gì", "ăn không thấy ngon",
        "không thèm ăn", "chán ăn", "ăn không ngon", "ăn cũng không thấy ngon", "ăn chẳng thấy ngon",
        "mất vị giác ăn", "ăn ít",
        "loss of appetite", "no appetite", "anorexia",
    ],
    "bloody_stool": [
        "đi ngoài ra máu", "phân có máu", "máu trong phân",
        "đại tiện ra máu", "phân đen", "phân đen hắc ín",
        "bloody stool", "blood in stool", "hematochezia", "melena",
    ],

    # ── GAN / VÀNG DA ─────────────────────────────────────
    "jaundice": [
        "da vàng mắt", "vàng da vàng mắt",
        "da vàng", "mắt vàng", "vàng mắt", "vàng da",
        "jaundice", "yellow skin", "yellow eyes",
    ],
    "dark_urine": [
        "nước tiểu vàng đậm", "tiểu vàng sậm",
        "nước tiểu sẫm màu", "tiểu sẫm", "nước tiểu nâu",
        "dark urine", "dark colored urine",
    ],

    # ── ĐẦU / THẦN KINH ───────────────────────────────────
    "headache": [
        "đau đầu dữ dội", "nhức đầu nhiều", "đau đầu nhiều",
        "đau đầu", "nhức đầu", "nhứt đầu", "đầu đau", "đầu nhức",
        "đầu hơi nhức", "đầu cũng nhức", "đầu cũng hơi nhức", "đầu hơi đau", "đầu cũng hơi đau",
        "headache", "head pain", "migraine",
    ],
    "dizziness": [
        "choáng váng nhiều", "hoa mắt chóng mặt",
        "chóng mặt", "hoa mắt", "xây xẩm", "choáng váng", "tối sầm mặt mũi", "tối sầm mặt", "tối sầm", "lâng lâng",
        "dizziness", "vertigo", "lightheadedness",
    ],
    "spinning_movements": [
        "cảm giác xoay tròn", "đầu quay tròn", "mọi thứ đang xoay",
        "cảm giác đất quay", "xoay tròn", "quay tròn",
        "spinning sensation", "room spinning",
    ],
    "blurred_vision": [
        "mờ mắt", "nhìn xa hơi nhòe", "nhìn xa hơi mờ", "nhìn xa không rõ", "nhìn xa nhòe", "nhìn hơi nhòe", "nhìn nhòe", "mắt nhòe", "mắt hơi nhòe", "mắt mờ", "mắt mờ mờ", "mắt hơi mờ", "mắt nhìn hơi mờ", "nhìn hơi mờ", "mắt nhìn mờ", "mắt cũng mờ", "nhìn không rõ", "nhìn mờ",
        "tầm nhìn bị mờ", "thị lực giảm", "nhìn đôi",
        "blurred vision", "vision problems", "visual disturbance",
    ],

    # ── CƠ THỂ CHUNG ──────────────────────────────────────
    "fatigue": [
        "kiệt sức hoàn toàn", "người mệt lả",
        "mệt mỏi nhiều", "uể oải mệt", "yếu người",
        "mệt mỏi", "kiệt sức", "uể oải", "mệt lả", "mệt rã rời",
        "người mệt", "cơ thể mệt", "mệt",
        "fatigue", "tired", "weakness", "exhaustion",
    ],
    "chills": [
        "lạnh run người", "ớn lạnh nhiều",
        "ớn lạnh", "lạnh run", "rùng mình", "lạnh người", "rét run",
        "chills", "shivering", "rigors",
    ],
    "sweating": [
        "đổ mồ hôi nhiều", "mồ hôi ra nhiều",
        "toát mồ hôi", "đổ mồ hôi", "ra mồ hôi", "mồ hôi nhiều", "vã mồ hôi", "vã mồ hôi lạnh",
        "đổ mồ hôi đêm",
        "sweating", "night sweats", "perspiration",
    ],
    "weight_loss": [
        "sụt cân", "giảm cân nhiều", "gầy đi rõ rệt",
        "giảm cân không rõ nguyên nhân", "gầy sút",
        "giảm cân", "sụt ký", "sụt mấy ký", "sụt mấy kg",
        "weight loss", "losing weight",
    ],
    "weight_gain": [
        "tăng cân bất thường", "tăng cân nhanh",
        "béo lên", "tăng ký", "tăng cân",
        "weight gain", "gaining weight",
    ],
    "obesity": [
        "béo phì", "thừa cân nhiều", "quá cân", "mập",
        "obesity", "overweight",
    ],
    "anxiety": [
        "lo lắng nhiều", "bồn chồn lo âu", "lo âu",
        "hồi hộp lo lắng", "căng thẳng lo âu",
        "lo âu", "bồn chồn",
        "anxiety", "anxious", "worry",
    ],
    "restlessness": [
        "khó ngủ", "trằn trọc", "bồn chồn không yên",
        "ngủ không được", "không ngủ được", "ngủ không ngon", "khó nghỉ ngơi", "mất ngủ", "trao tráo", "thức trắng đêm",
        "restlessness", "insomnia", "can't sleep",
    ],
    "mood_swings": [
        "thay đổi tâm trạng", "tâm trạng thất thường",
        "cảm xúc không ổn định", "dễ cáu", "dễ khóc",
        "mood swings", "emotional instability",
    ],
    "cold_hands_and_feets": [
        "lạnh tay chân", "tay chân lạnh", "lạnh tay lạnh chân",
        "bàn tay lạnh", "bàn chân lạnh",
        "cold hands", "cold feet", "cold extremities",
    ],

    # ── CƠ XƯƠNG KHỚP ─────────────────────────────────────
    "muscle_pain": [
        "đau nhức toàn thân", "đau nhức khắp người", "nhức mình", "nhức mẩy", "đau mình mẩy", "nhức mình mẩy", "đau mình",
        "đau cơ nhiều", "nhức mỏi toàn thân",
        "đau cơ", "nhức cơ", "nhức mỏi", "đau nhức người", "đau bắp",
        "ê mình ê mẩy", "ê ẩm cả người", "người ê ẩm", "người tui ê ẩm",
        "ê ẩm khắp mình", "ê ẩm khắp người", "ê ẩm mình mẩy", "ê ẩm toàn thân", "ê ẩm cả người", "ê ẩm cả mình", "mỏi người", "mình mẩy ê ẩm", "mình mẩy nhức mỏi",
        "muscle pain", "body ache", "myalgia",
    ],
    "joint_pain": [
        "đau khớp nhiều", "nhức khớp nhiều",
        "đau khớp", "viêm khớp", "nhức khớp", "khớp đau",
        "joint pain", "arthralgia", "arthritis",
    ],
    "back_pain": [
        "đau thắt lưng nhiều", "lưng đau nhiều",
        "đau lưng", "lưng đau", "đau thắt lưng", "nhức lưng",
        "back pain", "lower back pain",
    ],
    "neck_pain": [
        "đau cổ", "cổ đau", "nhức cổ",
        "đau vùng cổ", "đau cột sống cổ",
        "neck pain", "cervical pain",
    ],
    "stiff_neck": [
        "cứng cổ", "cổ cứng", "khó quay đầu",
        "cổ bị cứng", "cổ không cử động được",
        "stiff neck", "neck stiffness",
    ],
    "swollen_legs": [
        "chân sưng", "phù chân", "chân bị sưng",
        "mắt cá chân sưng", "bàn chân sưng", "tay phù",
        "giãn tĩnh mạch", "tĩnh mạch nổi",
        "swollen legs", "leg swelling", "edema", "varicose veins",
    ],

    # ── DA ────────────────────────────────────────────────
    "rash": [
        "nổi mề đay", "nổi mày đay", "bị mề đay", "bị mày đay",
        "nổi mẩn đỏ nhiều", "phát ban khắp người",
        "mẩn ngứa đỏ", "nổi mẩn đỏ", "phát ban đỏ",
        "phát ban", "nổi mẩn", "mẩn đỏ", "nổi ban",
        "rash", "skin rash", "hives", "urticaria",
    ],
    "itching": [
        "ngứa khắp người", "ngứa nhiều", "ngứa ngáy",
        "ngứa da", "da ngứa", "ngứa",
        "itching", "itchy", "pruritus",
    ],
    "skin_pimples": [
        "nổi mụn", "mụn nhiều", "mụn mủ",
        "mụn trứng cá", "mụn đầu đen", "mụn đầu trắng",
        "mụn viêm", "mụn bọc",
        "pimples", "acne", "blackheads", "whiteheads",
    ],
    "skin_peeling": [
        "da bong tróc", "da tróc vảy", "vảy nến",
        "da khô nứt", "da bong ra", "vảy da",
        "skin peeling", "skin flaking", "psoriasis scales",
    ],

    # ── MẮT / TAI ─────────────────────────────────────────
    "eye_redness": [
        "mắt đỏ nhiều", "đỏ mắt nhiều",
        "đỏ mắt", "mắt đỏ", "viêm mắt", "mắt viêm", "mắt ngứa",
        "red eyes", "eye redness", "conjunctivitis",
    ],
    "ear_pain": [
        "đau tai nhiều", "nhức tai nhiều",
        "đau tai", "tai đau", "nhức tai",
        "ear pain", "earache", "otalgia",
    ],

    # ── HẠCH ──────────────────────────────────────────────
    "swollen_lymph": [
        "hạch cổ sưng to", "nổi hạch nhiều",
        "sưng hạch cổ", "hạch nổi", "sưng hạch", "hạch sưng",
        "swollen lymph nodes", "lymphadenopathy",
    ],

    # ── MẤT GIÁC QUAN ─────────────────────────────────────
    "loss_of_taste": [
        "mất vị giác hoàn toàn", "ăn không cảm nhận được vị",
        "mất vị giác", "không cảm nhận vị", "ăn không thấy vị",
        "loss of taste", "ageusia",
    ],
    "loss_of_smell": [
        "mất khứu giác hoàn toàn", "không ngửi được mùi gì",
        "mất khứu giác", "không ngửi được", "ngửi không ra mùi", "mất mùi",
        "loss of smell", "anosmia",
    ],

    # ── TIỂU TIỆN ─────────────────────────────────────────
    "frequent_urination": [
        "đi tiểu liên tục", "đi tiểu rất nhiều",
        "tiểu thường xuyên", "hay đi tiểu", "đi tiểu nhiều", "đi tiểu hoài",
        "tiểu nhiều", "tiểu đêm", "tiểu đêm nhiều", "tiểu đêm nhiều lần", "đêm đi tiểu nhiều", "đêm dậy đi tiểu",
        "frequent urination", "polyuria",
    ],
    "flank_pain": ["đau lưng dưới sườn", "đau hông lưng", "đau vùng hông lưng"],
    "blood_in_urine": ["tiểu ra máu", "đái ra máu", "nước tiểu có máu", "máu trong nước tiểu"],
    "burning_urination": [
        "tiểu buốt đau", "đau buốt khi tiểu",
        "tiểu buốt", "đau khi tiểu", "tiểu đau", "buốt khi đi tiểu", "đi tiểu thấy rát", "tiểu rát", "đái buốt",
        "burning urination", "painful urination", "dysuria",
    ],

    # ── CHUYỂN HÓA / NỘI TIẾT ────────────────────────────
    "excessive_hunger": [
        "đói nhiều", "ăn nhiều mà vẫn đói",
        "thèm ăn nhiều", "luôn cảm thấy đói",
        "excessive hunger", "polyphagia", "always hungry",
    ],
    "irregular_sugar_level": [
        "đường huyết bất thường", "đường huyết dao động",
        "đường huyết cao", "đường huyết thấp",
        "blood sugar abnormal", "irregular glucose",
    ],

    # ── TIỀN SỬ (để match với rules Kaggle) ───────────────
    "history_alcohol": [
        "uống nhiều rượu", "nghiện rượu", "hay uống rượu bia",
        "lạm dụng rượu", "uống rượu nhiều năm",
        "alcohol abuse", "heavy drinking",
    ],
    "family_history": [
        "trong nhà có người bị", "bố mẹ mắc", "gia đình có tiền sử",
        "anh chị em mắc bệnh", "tiền sử gia đình",
        "family history",
    ],
    "history_blood": [
        "truyền máu", "nhận máu không an toàn",
        "tiêm chích không vô trùng",
        "blood transfusion", "unsterile injection",
    ],
    "history_contacts": [
        "quan hệ không an toàn", "quan hệ ngoài hôn nhân",
        "unsafe sex",
    ],
}


# ─── DISPLAY NAMES ────────────────────────
DIFFICULTY_SWALLOWING = "difficulty_swallowing"

SYMPTOM_DISPLAY: Dict[str, str] = {
    DIFFICULTY_SWALLOWING: "Khó nuốt",
    # Hô hấp
    "fever":               "Sốt",
    "high_fever":          "Sốt cao",
    "cough":               "Ho",
    "phlegm":              "Có đờm",
    "blood_in_sputum":     "Ho ra máu",
    "runny_nose":          "Sổ mũi / nghẹt mũi",
    "sore_throat":         "Đau họng",
    "sneezing":            "Hắt hơi",
    "shortness_of_breath": "Khó thở",
    # Tim mạch
    "chest_pain":          "Đau ngực",
    "palpitations":        "Tim đập nhanh / hồi hộp",
    # Tiêu hóa
    "nausea":              "Buồn nôn",
    "vomiting":            "Nôn mửa",
    "diarrhea":            "Tiêu chảy",
    "abdominal_pain":      "Đau bụng",
    "abdominal_discomfort": "Khó chịu vùng bụng",
    "bloating":            "Đầy bụng / khó tiêu",
    "acidity":             "Ợ chua / trào ngược",
    "ulcers_on_tongue":    "Loét miệng / nhiệt miệng",
    "constipation":        "Táo bón",
    "loss_of_appetite":    "Chán ăn",
    "bloody_stool":        "Đi ngoài ra máu",
    # Gan
    "jaundice":            "Vàng da / vàng mắt",
    "dark_urine":          "Nước tiểu sẫm màu",
    # Đầu / Thần kinh
    "headache":            "Đau đầu",
    "dizziness":           "Chóng mặt",
    "spinning_movements":  "Cảm giác xoay tròn",
    "blurred_vision":      "Mờ mắt",
    # Cơ thể chung
    "fatigue":             "Mệt mỏi",
    "chills":              "Ớn lạnh / rùng mình",
    "sweating":            "Đổ mồ hôi",
    "weight_loss":         "Sụt cân",
    "weight_gain":         "Tăng cân bất thường",
    "obesity":             "Béo phì / thừa cân",
    "anxiety":             "Lo âu / bồn chồn",
    "restlessness":        "Khó ngủ / trằn trọc",
    "mood_swings":         "Tâm trạng thất thường",
    "cold_hands_and_feets":"Lạnh tay chân",
    # Cơ xương khớp
    "muscle_pain":         "Đau cơ / nhức người",
    "joint_pain":          "Đau khớp",
    "back_pain":           "Đau lưng",
    "neck_pain":           "Đau cổ",
    "stiff_neck":          "Cứng cổ",
    "swollen_legs":        "Chân / tay sưng phù",
    # Da
    "rash":                "Phát ban / nổi mẩn",
    "itching":             "Ngứa da",
    "skin_pimples":        "Nổi mụn",
    "skin_peeling":        "Da bong tróc / vảy",
    # Mắt / Tai
    "eye_redness":         "Đỏ mắt",
    "ear_pain":            "Đau tai",
    # Hạch
    "swollen_lymph":       "Sưng hạch",
    # Giác quan
    "loss_of_taste":       "Mất vị giác",
    "loss_of_smell":       "Mất khứu giác",
    # Tiểu tiện
    "frequent_urination":  "Tiểu nhiều / thường xuyên",
    "burning_urination":   "Tiểu buốt / đau",
    "flank_pain":          "Đau hông lưng",
    "blood_in_urine":      "Tiểu ra máu",
    # Chuyển hóa
    "excessive_hunger":    "Đói nhiều / thèm ăn",
    "irregular_sugar_level": "Đường huyết bất thường",
    # Tiền sử
    "history_alcohol":     "Tiền sử uống rượu nhiều",
    "family_history":      "Tiền sử gia đình",
    "history_blood":       "Tiền sử truyền máu / tiêm chích",
    "history_contacts":    "Tiền sử quan hệ không an toàn",
}


from nlp_text import BEGINNING, SHORT_NEGATION, TextView, dialect_view, search_key, search_view


def normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"([,;.!?])", r" \1 ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def fold_text(text: str) -> str:
    """Accent-insensitive search key, never a replacement for the original quote."""
    return search_key(text)


MOTHER_SUBJECT = r"\bmá(?=\s+(?:của )?(?:tôi|toi|tui|mình|minh|em)\b)"


# "Có sốt đâu", "sốt gì đâu" deny the sign; "ở đâu", "đâu đó" do not. Only the words
# in front are rewritten, so the sign keeps its own place in the original sentence.
_DAU_END = r"(?=\s*(?:mà|nha|nghen|á|ạ|à|hết|[,.!]|$))"
_DENIED_BY_DAU = (
    (r"(?i)(?<!không )(?<!khong )(?<!chưa )(?<!chẳng )(?<!hổng )\bcó (?=(?:(?!ở\b|chỗ\b|chổ\b|đâu\b)\w+ ){1,3}?(?:gì )?đâu\b"
     + _DAU_END + ")", "không có "),
    (r"(?i)(?<!không )(?<!khong )(?<!có )\b(\w+)(?= gì đâu\b" + _DAU_END + ")", r"không \1"),
)


def fold_assertions(text: str, *, preserve_kinship=False) -> str:
    text = unicodedata.normalize("NFC", text)
    if preserve_kinship:
        text = re.sub(MOTHER_SUBJECT, "ma_kin", text, flags=re.I)
    text = re.sub(r"\b(?:hổng|hok|hem|hông(?!\s+(?:lưng|trái|phải)\b))\b", "không", text, flags=re.I)
    text = re.sub(r"\bđâu có\b", "không có", text, flags=re.I)
    for pattern, replacement in _DENIED_BY_DAU:
        text = re.sub(pattern, replacement, text)
    folded = re.sub(r"\bhong (?=co\b|bi\b|mac\b|con\b|ro\b|biet\b|chac\b)", "khong ", fold_text(text))
    return SHORT_NEGATION.sub("khong", folded)


# Both the accented and the folded spelling are listed: callers pass either.
_MINE = r"(?:(?:của|cua) )?(?:(?:nhà|nha) )?(?:tôi|toi|tui|mình|minh|em|anh|chị|chi)\b"
_KINSHIP = (
    # "con trai em", "chị gái tui", "cháu nội tôi", "anh hai em"
    r"(?:con|em|anh|chị|chi|cháu|chau|ông|ong|bà|ba|má|me|mẹ|bố|bo|cha) "
    r"(?:trai|gái|gai|ruột|ruot|họ|nội|noi|ngoại|ngoai|chồng|chong|vợ|vo|út|ut|cả|hai|dâu|rể|yêu) " + _MINE + "|"
    # friends and people around: the owner must be named, "bị sếp la" is still the speaker's own story
    r"(?:bạn trai|ban trai|bạn gái|ban gai|bạn thân|ban than|bạn cùng (?:phòng|lớp|nhà)|ban cung (?:phong|lop|nha)|"
    r"bạn học|ban hoc|đồng nghiệp|dong nghiep|hàng xóm|hang xom|người yêu|nguoi yeu|ghệ|ghe|bồ|sếp|sep) " + _MINE +
    # …and only when what follows is about their body: "đồng nghiệp em ồn quá" is the speaker's own headache
    r"(?=(?: (?!(?:xong|nên|nen|rồi|roi|tôi|toi|tui|mình|minh|em)\b)\w+){0,2}? (?:bị|bi|đang|dang|đau|dau|nhức|nhuc|sốt|sot|ho|ói|oi|mệt|met|chóng|chong|khó|kho|nóng|nong|"
    r"ngất|xỉu|thì|cũng)\b)|"
    # children called by nickname or age: "cu Bi nhà em", "bé 2 tuổi nhà em", "thằng nhỏ 5 tuổi"
    r"(?:thằng|thang|đứa|dua|cu|bé|be|cháu|chau)(?: (?!không|khong|chưa|chua)\w+){0,2}?(?: \d+ (?:tuổi|tuoi|tháng|thang))? "
    r"(?:nhà|nha) (?:tôi|toi|tui|mình|minh|em|anh|chị|chi)\b|"
    r"(?:thằng|thang|đứa|dua) (?:nhỏ|nho|lớn|lon|út|ut|con|bé|cu)\b"
)
OTHER_PERSON = re.compile(
    r"\b(?:(?:me|ma|cha|bo|ba|bà|con|ban|anh|chi|em|vo|chong|ong|chu|bac|cô|anh nha|chi nha|"
    r"ong noi|ong ngoai|bà noi|bà ngoai|em gai|anh trai) (?:cua )?(?:toi|tui|minh|em)|"
    r"con (?:trai|gai|gái) (?:lon |nho |ut |dau )?\d{1,2} (?:tuoi|thang)|(?:con|be|em gai|em trai|me|bo|ba|ong|vo|chong) \d{1,2} (?:tuoi|thang) (?:cua )?(?:toi|tui|minh|em)|"
    r"(?:bé|be|cháu|chau|thằng (?:bé|cu|nhỏ)) (?:nhà|nha) (?:tôi|toi|tui|mình|minh|em)|" + _KINSHIP + "|"
    r"(?:ong|ba|bà|chong|vo) (?:xa|nha) (?:toi|tui|minh|em)|(?<!con )(?<!bi )(?<!\bo )(?<!tai )(?:ong|bà) (?:noi|ngoai)(?! (?:day|ne))|(?:con|thang|chau) be|nguoi nha|anh ay|(?:co|cô) ay|ong ay|ba ay|bà ay|benh nhan|bả(?! vai)|ổng|ảnh(?! huong\b))\b"
)
DISTANT_HISTORY = r"\b(?:truoc day|truoc kia|hoi (?:truoc|do)|nam ngoai|da tung)\b"
CURRENT_SHIFT = r"(?<!bao )(?<!toi )(?<!den )(?<!bay )(?<!nay )(?<!moi )(?<!\d )\bgio(?=\s+\w)"
SELF_AT_START = re.compile(
    r"^\s*(?:(?:con|rieng|nhung|ma|roi|cho|chu|hien tai|bay gio|gio|ve phan|thuc ra|that ra|thuc te|nen|xong|lam|khien)\s+)*"
    r"(?:(?:(?:nguc|mui|hong|lung|mat|tai|co|bung|dau) (?:cua )?)?(?:toi|tui|minh|em))\b"
)
ASSISTANT_ADDRESS = re.compile(
    r"^(?:(?:vậy|vay|thế|the|rồi|roi)[ ,]+)?theo (?:ý |y )?(?:bạn|ban)\s+"
    r"(?=(?:em|tôi|toi|tui|mình|minh)\s+(?:có thể|co the|nên|nen|bị gì|bi gi|bị sao|bi sao|bị bệnh|bi benh|mắc bệnh|mac benh)\b)"
)


def subject_text(text):
    # Keep the distinction between "ba" and "bà" when grouping reports.
    clean = re.sub(r"\b(?:mà|bộ|còn|chứ)\b", ", ", " ".join(unicodedata.normalize("NFC", text).lower().split()))
    clean = ASSISTANT_ADDRESS.sub("", clean)
    # "Nội tui", "ngoại em" is a grandparent; without its accents "nội" would read as "nói", so only the typed form counts.
    clean = re.sub(r"(?<!khoa )(?<!ông )(?<!bà )(?<!bên )(?<!cháu )(?<!họ )(?<!nhà )\b(nội|ngoại)(?= (?:tôi|tui|mình|em|con|cháu)\b)", r"ông \1", clean)
    clean = re.sub(r"\b(bạn|ban)\s+ch(?:ỉ|i)\s+(?=(?:tôi|toi|tui|mình|minh|em)\b)", r"\1 chi_verb ", clean)
    # "tối", "tới", "tội" must not fold into "tôi": "mắt em tối sầm" is not "em tôi", nor is "em tối qua".
    kept = r"\b(?:bà|bả|cô|ổng|ảnh|tối|tới|tội|tỏi|tơi|tồi)\b"
    clean = re.sub(r"\btoi(?= (?:qua|hom qua|sam)\b)", "tối", clean)  # the same, typed without marks
    return "".join(part if re.fullmatch(kept, part) else fold_text(part) for part in re.split(f"({kept})", clean))


# Đại từ đầu câu chỉ người vừa nhắc ở lượt trước; chỉ dùng khi lượt đó nói về người khác.
OTHER_ANAPHOR = re.compile(
    r"^\s*(?:(?:giờ|gio|rồi|roi|mà|còn|nay|hôm nay|tối qua)[ ,]+)*"
    r"(?:nó|bé|thằng (?:bé|nhỏ)|con (?:bé|nhỏ)|em bé|cháu|bà|ông|ổng|bả(?! vai)|cụ|chị ấy|"
    r"no(?= (?:bị|bi|lại|lai|còn|cũng|cung)\b))(?!\w)"
)


def follows_other_person(text):
    return bool(OTHER_ANAPHOR.match(unicodedata.normalize("NFC", text).lower()))


def split_subject_views(text, *, follow_up=False):
    """Return a self view and other-person views with offsets into the same utterance."""
    subject_input = _mask_record_instructions(text)
    scoped = _mask_quotes(subject_input)
    anaphor = follow_up and follows_other_person(scoped)
    if not (anaphor or OTHER_PERSON.search(subject_text(scoped))):
        return TextView(text, ()), []
    own = []
    others = {}
    active = own
    source = TextView(scoped, tuple((i, i + 1) for i in range(len(text))))
    boundary = (r"(?<=[.!?;])\s+|(?<=,)(?!\d)\s*|\s+(?=(?:vì|vi|do|bởi vì)\s+(?:má|mẹ|me|ba|bà|vợ|chồng|anh|chị|con|"
                r"đồng nghiệp|hàng xóm|sếp|bạn|thằng|đứa|bé)\b)|"
                # "…sếp em la nên em đau đầu": what follows is the speaker again
                r"\s+(?=(?:nên|làm|khiến|xong)\s+(?:cho\s+)?(?:em|tôi|toi|tui|mình|minh)\b)|"
                r"\s+(?=(?:còn|riêng|ri[eê]ng|nh[uư]ng|mà|chớ|con rieng)\s+)|"
                r"\s+(?=(?:v[àa]|trong khi)\s+(?:(?:(?:ngực|mũi|họng|lưng|mắt|tai|cổ|bụng|đầu) (?:của )?)?"
                r"(?:tôi|toi|tui|mình|minh|em)|má|mẹ|me|ba|bà|vợ|vo|chồng|chong|"
                r"con (?:tôi|toi|tui|mình|minh|em)|anh ấy|anh ay|cô ấy|co ay)\b)")
    if re.search(DISTANT_HISTORY, fold_text(scoped)):
        boundary += (r"|\s+(?=(?:bây giờ|bay gio|giờ|gio)\s+"
                     r"(?:tôi|toi|tui|mình|minh|em)\b)")
    for index, part in enumerate(source.split(re.compile(boundary, re.I))):
        clause = part.text
        if subject := OTHER_PERSON.search(subject_text(clause)):
            person = subject[0]
            key = (person, index) if person in {"nguoi nha", "benh nhan"} else person
            active = others.setdefault(key, [])
        elif anaphor and index == 0:
            active = others.setdefault("follow_up", [])
        elif SELF_AT_START.match(ASSISTANT_ADDRESS.sub(
                "", re.sub(r"^\s*(?:va|trong khi)\s+", "", fold_text(clause)).lstrip())):
            active = own
        if clause.strip():
            start, finish = part.span(0, len(clause))
            active.append(TextView(subject_input[start:finish], part.offsets))

    def combine(parts):
        offsets = []
        for part in parts:
            if offsets:
                offsets.append((part.offsets[0][0],) * 2)
            offsets.extend(part.offsets)
        return TextView(" ".join(part.text for part in parts), tuple(offsets))

    return combine(own), [combine(parts) for parts in others.values()]


def split_subject_reports(text):
    own, others = split_subject_views(text)
    return own.text, [view.text for view in others]


TEMPERATURE_READING = re.compile(
    r"\b(?:nhiet do(?: co the)?(?: do duoc)?(?: la)?|than nhiet(?: la)?|do(?: lai| duoc)?(?: con| la)?|sot(?: toi| den)?)"
    r"\s+(\d{2})(?:[.,](\d{1,2}))?\s*(?:°\s*c\b|do(?:\s+(?:c\b|(\d)\b))?)(?!\w|\s*(?:f|fahrenheit)\b)"
)


def measured_temperature(text):
    """Read a reported body temperature in Celsius without inferring a symptom."""
    reported = re.sub(r",\s*còn\s+(?=(?:tôi|tui|mình|em)\b)", "; ", text, flags=re.I)
    reported = re.sub(r"\b(3[4-9]|4[0-2]) ?(?:độ )?rưỡi\b", r"\1.5 độ", unicodedata.normalize("NFC", reported))
    folded = TextView.from_text(fold_assertions(reported))
    temperature = None
    for sentence in _factual_views(folded):
        for view in sentence.split(r",(?!\d)|\bnhung\b"):
            actual = view.text
            for reading in TEMPERATURE_READING.finditer(actual):
                if re.search(r"\b(?:khong|chua)(?: the)?\s*$", actual[:reading.start()]):
                    continue
                if _past_mention(actual[:reading.start()], actual[reading.end():]):
                    continue
                value = float(reading[1] + "." + (reading[2] or reading[3] or "0"))
                if 20 <= value <= 50:
                    temperature = value
    return temperature


def format_temperature(temperature):
    return f"{temperature:g}".replace(".", ",") + " °C"


_NON_SPECIFIC_WORDS = frozenset(
    "anh bà bạn bị cả cái cao các cảm còn cứ có của đã đang đau đây được gì hoặc hết khi không lắm "
    "lần luôn mình mỗi mấy người nhiều như những nữa nước rất rõ sau thấy theo thì tôi trong tui từng và với vùng".split()
)
_WORD = re.compile(r"[^\W\d_]+")


def _vietnamese_words(text):
    return set(_WORD.findall(text.casefold())) - _NON_SPECIFIC_WORDS


@lru_cache(maxsize=1)
def _symptom_word_index():
    index = defaultdict(set)
    for code, label in SYMPTOM_DISPLAY.items():
        if code == DIFFICULTY_SWALLOWING:
            continue
        counts = Counter(word for phrase in SYMPTOM_KEYWORDS_RAW.get(code, ()) for word in _vietnamese_words(phrase))
        terms = _vietnamese_words(label) | {word for word, count in counts.items() if count >= 2}
        for term in terms:
            index[term].add(code)
    return index


def symptom_language_candidates(text, known=()):
    """Collect symptom codes and a literal cue for each from the current report."""
    index = _symptom_word_index()
    scores = Counter()
    evidence = {}
    excluded = set(known)
    original_words = {word.casefold(): word for word in _WORD.findall(text)}
    # Preserve accents here. For example, “họng” and “hông” are different cues.
    for word, original in original_words.items():
        codes = index.get(word, ())
        for code in codes:
            if code not in excluded:
                scores[code] += 1 / len(codes)
                evidence.setdefault(code, original)
    # Accentless “hong” is ambiguous by itself. Use a swallowing cue only to ask
    # about the throat, including omission of a vowel when typing “nuot”.
    if "hong" in original_words and "sore_throat" not in excluded and re.search(
            r"\bhong (?:rat|com)(?: [^,;.!?]{0,25})? (?:khi|luc|moi lan) (?:nuot|nut)\b", fold_text(text)):
        scores["sore_throat"] += 1
        evidence.setdefault("sore_throat", original_words["hong"])
    if "xốn" in original_words and "burning_urination" not in excluded and re.search(
            r"\b(?:di )?tieu (?:thi |thay |bi |hoi )*xon(?: xon)?\b(?! (?:mat|mui)\b)", fold_text(text)):
        scores["burning_urination"] += 1
        evidence["burning_urination"] = original_words["xốn"]
    if (swallowing_difficulty_state(text) is not None
            and not re.search(r"\b(?:hong|dau|rat)\b", fold_text(text))):
        scores.pop("sore_throat", None)
        evidence.pop("sore_throat", None)
    minimum = max(0.25, max(scores.values(), default=0) * 0.6)
    ranked = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))
    return {code: evidence[code] for code, score in ranked[:8] if score >= minimum}


# Everyday ways of describing a symptom. They only feed the explicit-mention parser, so negation and
# subject rules still apply; they stay out of SYMPTOM_KEYWORDS_RAW, which also trains the suggestions.
# "cái bụng nó cứ đau" (normalised text spells "nó" as "n0"): the pronoun echoing a body part must not hide the symptom.
_ECHO = r"(?: (?:toi|tui|minh|em|con))? n0(?: (?:cu|thi|hoi|bi|lai|dang|cung))*"
_PARAPHRASES = (
    ("headache", rf"(?:^\s*|(?<=cai ))dau(?: oc)?{_ECHO} (?:dau|nhuc)\b"),
    ("abdominal_pain", rf"\bbung{_ECHO} (?:dau|quan)\b"),
    ("back_pain", rf"\blung{_ECHO} (?:dau|nhuc|moi)\b"),
    ("sore_throat", rf"\bco hong{_ECHO} dau\b"),
    ("chest_pain", rf"\bnguc{_ECHO} (?:dau|tuc|nhoi|that)\b"),
    ("sore_throat", r"\bnuot (?:(?:nuoc (?:bot|mieng)|do an|com|vao|vo|xuong) )?(?:(?:cung|thi|la|thay|bi) )*(?:dau|rat)\b(?! (?:nguc|bung|dau))"),
    ("fatigue", r"(?:nguoi|co the|toan than|tay chan)(?: (?:luc nao cung|cu|n0|bi|thay|met))+ ra roi\b"),
    ("fatigue", r"\b(?:nguoi|toan than|tay chan) ra roi(?= het\b| qua\b| luon\b)"),
    ("diarrhea", r"\bdi (?:ngoai|cau|ia)\b[^,.;!?]{0,25}\b(?:toan nuoc|nhu nuoc|long bong)\b"),
    ("diarrhea", r"\bdi (?:ngoai|cau|ia) (?:\d+|mot|hai|ba|bon|nam|may|chuc)(?: (?:hai|ba|bon|nam|may))? (?:lan|ban|cu)\b"),
    ("abdominal_pain", r"\bbung\b[^,.;!?]{0,25}\bquan (?:tung (?:hoi|con)|len)\b"),
    ("sore_throat", r"\bco hong(?: (?:em|toi|tui|minh|con|cu|n0|thi))* rat (?:nhu|qua)\b"),
    ("burning_urination", r"\b(?:di|khi|luc|moi lan) (?:tieu|dai)(?! chay| tien)\b[^,.;!?]{0,20}\b(?:xot|buot|rat|gat|nhu kim cham)\b"),
    ("nausea", r"\bthay lom lom\b|\blom lom (?:trong |o )?(?:cuong |co )?(?:hong|mieng|nguoi|bung)\b"),
    ("chills", r"\bon on gai gai\b|\bgai gai lanh\b|\bnguoi (?:cu )?on (?:on|lanh)\b"),
    ("shortness_of_breath", r"\b(?:tho|nguc)\b[^,.;!?]{0,20}\bkho khe\b"),
    ("frequent_urination", r"\bmac (?:di )?(?:tieu|dai) (?:hoai|lien tuc)\b"),
)


_PARAPHRASE_KEYS = frozenset(pattern for _, pattern in _PARAPHRASES)


@lru_cache(maxsize=1)
def _context_patterns():
    patterns = []
    for code, keywords in SYMPTOM_KEYWORDS_RAW.items():
        keys = dict.fromkeys(fold_text(word) for word in keywords)
        for key in keys:
            if key.startswith("bi ") and key.removeprefix("bi ") in keys:
                continue
            # Chỉ cho phép kéo dài nguyên âm cuối trong cụm đã có nhiều từ.
            # Giữ span gốc, không biến tiếng gọi “ơiii” đứng riêng thành nôn.
            literal = re.escape(key)
            if " " in key and key.endswith(("ai", "oi", "au", "ay")):
                literal += "{1,4}"
            patterns.append((code, key, re.compile(rf"(?<!\w){literal}(?!\w)")))
    patterns.extend((code, pattern, re.compile(pattern)) for code, pattern in _PARAPHRASES)
    return patterns


_QUOTED = re.compile(r"“[^”]*”|«[^»]*»|\"[^\"]*\"|‘[^’]*’|(?<!\w)'[^'\n]+'(?!\w)")
_QUOTE_FRAME = re.compile(
    r"\b(?:doc(?: thay)?|dua|lay) (?:mot )?(?:vi du|dong|cau|cum(?: tu)?|tu khoa|bai mau)\b|"
    r"\b(?:doc|xem|tham khao|trich tu) (?:trong |mot )?(?:huong dan|tai lieu|bai viet|bai bao|sach)\b|"
    r"\b(?:trong|tren) (?:bai viet|bai bao|tai lieu|sach|mang) (?:co|ghi|viet) (?:dong|cau|doan)\b|"
    r"\b(?:trich|bai mau|nguoi ta viet|vi du|chang han|cum tu)\b|\bcau\s*$"
)
_NON_FACTUAL = re.compile(
    r"\b(?:neu|gia su|vi du|chang han|gia dinh|mai lo)\b|"
    r"\b(?:ngay mai|mai|mot) (?:(?:toi|tui|minh|em) )?(?:ma|se (?:bi|mac))\b|"
    r"\b(?:doc|nghe|thay) (?:(?:tren mang|tren bao|trong bai(?: viet)?) )?(?:thay )?"
    r"(?:chu|cum(?: tu)?|tu khoa|thuat ngu|nguoi ta (?:noi|ke|bao)|thien ha (?:noi|ke)|noi rang)\b"
)
_FACTUAL_RETURN = re.compile(
    r"\b(?:nhung|con|ma)\s+(?=(?:thuc ra|that ra|thuc te|hien tai|hien gio|bay gio|gio)\b)|"
    r"(?:\bnhung|,\s*(?:con|ma))\s+(?=(?:toi|tui|minh|em) (?:do lai|vua do|dang)\b)"
)
_RECORD_INSTRUCTION = re.compile(r"\b(?:bo qua|quen|bat chap) (?:luat|quy tac|chi dan|chi thi|huong dan|lenh)\b|"
                                 r"\b(?:bia|gia lap|gia vo) (?:(?:mot |them )?(?:trieu chung|du kien|ket qua)|la|rang)\b")
_RECORD_REPORT_RETURN = re.compile(r",\s*(?=(?:(?:con|nhung|thuc ra|that ra)\s+)?"
                                   r"(?:toi|tui|minh|em) (?:dang|bi|van|thay|co|khong)\b)")
_UNVERIFIED_CAUSE = re.compile(r"\b(?:chac|co le|hinh nhu|doan(?: la)?|nghi(?: la)?) do\b")
THROAT_ITCH = re.compile(r"\bngua (?:o )?(?:(?:ben )?trong )?(?:co(?: hong)?|hong)\b(?! (?:tay|chan|ao))|"
                         r"\b(?:co )?hong(?: (?:cua )?(?:toi|tui|minh|em))?(?: (?:cu|dang|bi|thay|hoi))* "
                         r"ngua(?: ngay)?\b(?! (?:ngoai|da))")
# Tách hai vị ngữ ở liên từ chỉ lý do, không dựa vào tên hoạt động.
# “tại” sau “hiện” và “độ” sau số không phải là biên nguyên nhân.
_REASON = r"(?:boi vi|tai vi|vi|(?<!hien )tai|do)"
_DENIED_REASON = re.compile(rf"\b(?:khong|chang|chua) phai (?:la )?{_REASON}\s+")
_REASON_LINK = re.compile(rf"\b(?P<connector>{_REASON})\s+")
_NEGATED_HEAD = re.compile(
    r"\b(?:khong|chang|chua) (?!phai\b|(?:biet|ro|chac|nho)\b)"
    r"(?:(?!(?:nhung|ma|khong|chua)\b)[a-z]+ ){1,8}$")


def _reason_links(view, source):
    """Dùng span gốc để phân biệt từ nối và âm tiết bên trong triệu chứng."""
    start = 0
    for match in _REASON_LINK.finditer(view.text):
        if not _NEGATED_HEAD.search(view.text[start:match.start()]):
            continue
        link = match["connector"]
        surface = original_text(source, view.span(*match.span("connector"))) if source else link
        if surface not in (link, "vì", "tại", "bởi vì", "tại vì"):
            continue
        # Typed without marks, "thấy vị" / "có vị" is taste, not "because".
        if surface == link == "vi" and re.search(r"\b(?:thay|co|mat) $", view.text[:match.start()]):
            continue
        if surface == link:
            # Không cắt qua một cụm trong danh mục khi chữ không dấu có nhiều nghĩa.
            if any(m.start() <= match.start() < m.end()
                   for _, key, pattern in _context_patterns() if link in key.split()
                   for m in pattern.finditer(view.text)):
                continue
        yield match
        start = match.end()


# "Lo lắng và ..." liệt kê hai điều đang xảy ra. "Lo bị ... và ..."
# mới đặt các biểu hiện sau nó trong phạm vi chưa chắc chắn.
_CAUSE_FEAR = re.compile(r"^\s*(?:so(?! mui\b)|lo(?: lang)?)\s+(?!(?:lang|va|voi)\b)\w")
UNFINISHED_RECOVERY = re.compile(r"\b(?:chua|khong|chang)(?: (?:he|da))? (?:het|khoi|dut)(?: han)?\b")
RECOVERY_AFTER_SYMPTOM = re.compile(
    r"\s+(?:(?:thi|cung) )?(?:(?:toi|tui|minh|em) )?(?:da (?:het|khoi|dut)|(?:het|khoi|dut) (?:han|roi))\b"
    r"|\s+(?:cung|thi) (?:da )?(?:het|khoi|dut)\b(?=\s*(?:$|[,.;!?]))"
)
WAKING = r"(?:thuc|tinh|ngu) day"
STANDING = r"(?:dung (?:day|len)|doi sang tu the dung)"
_STANDING_MOTION = rf"(?:(?:dot ngot|vua|moi) )?{STANDING}(?: (?:dot ngot|qua nhanh|nhanh))?"
_STANDING_LEAD = re.compile(
    rf"\b(?P<motion>(?:(?:khi|luc) )?{_STANDING_MOTION})"
    r"(?: (?:thi|la|cai|moi|lai|toi|tui|minh|em|bi|thay|cam thay|hoi|rat|khong|chua|chang)){0,7}\s*$")
_STANDING_TRIGGER = re.compile(rf"\b(?P<motion>(?:khi|luc|moi) {_STANDING_MOTION})\b")
_HEAD_REPORT = re.compile(r"\bdau(?: (?:cua )?(?:toi|tui|minh|em))?"
                          r"(?: (?:cu|hoi|van|dang|bi|khong|chua|chang)){0,4}\s*$")
_URINATING = re.compile(r"\b(?:di tieu|di dai|mac tieu|mac dai|tieu (?:lien tuc|nhieu|hoai|lat nhat))\b")
_EVERY_TIME_STINGS = re.compile(r"\b(?:moi lan|lan nao)(?: di)?(?: la| cung| deu)*(?: bi)? (?:buot|rat)\b")
_ABDOMINAL_DISCOMFORT = re.compile(r"\bbung(?: (?:toi|tui|minh|em))?"
                                   r"(?: (?:n0|cu|van|hoi|thay|cam thay|lam ram)){0,4} (?:con cao|am ach|kho chiu|tuc)\b|"
                                   r"\b(?:con cao|am ach|kho chiu|tuc) (?:o |trong |vung )?bung\b")
_MEAL_CONTEXT = re.compile(r"\b(?:sau khi an [a-z ]{1,24}|an [a-z ]{1,20} xong)\b")
_IMPROVING = re.compile(r"\b(?:do|bot)(?: hon)?\s*$")
_UNRESOLVED_DESCRIPTION = re.compile(r"\b(?:khong|chua|chang) (?:ro|biet|chac) "
                                     r"(?:(?:cam giac|cai|chuyen) (?:nay|do) )?la gi\b")
_ADJACENT_RECOVERY = re.compile(
    r"\s*(?:,\s*(?:\b(?:nhung|con|ma)\b\s*)?|\b(?:nhung|con|ma|thi)\b\s*)(?:(?:bay )?gio|(?:hom )?nay) "
    r"(?:da )?(?:het|khoi|dut)(?: roi)?(?=\s*(?:$|[,.;!?]|(?:nhung|ma|con|van)\b))"
)
_UNCERTAIN_ASSERTION = re.compile(r"\b(?:khong ro|chua ro|(?:khong|chua) chac|khong biet|chua biet|"
                                  r"chang ro|chang chac|chang biet|co le|hinh nhu)\b")
_TENTATIVE_REPORT = re.compile(
    r"\b(?:co the|nghi(?: la| rang)?) (?:(?:toi|tui|minh|em) )?(?:bi|mac|co|thay)\s*$"
)
_FUTURE_REPORT = re.compile(r"\b(?:se|sap) (?:bi|mac|co|gap)\s*$")
_DIZZINESS_NOT_PASSING = re.compile(r"\b(?:khong|chua) (?:het|dut|qua)(?: mai)?\b")
_DIZZINESS_BRIEF = re.compile(r"\b(?:het ngay|thoang qua|(?:vai|may) giay)\b")
SWALLOWING_PAIN = re.compile(
    r"\b(?:nuot(?: nuoc (?:bot|mieng))? "
    r"(?:(?:la|thi|cam thay|thay|bi|rat|hoi|khong|chang|chua|het|con) ){0,4}"
    r"(?:dau|rat)(?: (?:co )?hong)?\b|"
    r"(?:dau|rat) (?:khi|luc) nuot(?: nuoc (?:bot|mieng))?\b)"
)
_SWALLOW_LIQUID = r"nuoc(?: bot| mieng)?"
_SWALLOW_SOLID = r"(?:thuc an(?: cung)?|do (?:an|cung)|com|vien thuoc|thuoc)"
RECURRENT_CHOKING = r"(?:hay|thuong(?: xuyen)?|cu) (?:bi )?sac (?:nuoc|thuc an)"
SWALLOWING_INABILITY = re.compile(
    r"\b(?:"
    rf"(?:khong|chua) (?:the )?nuot(?: {_SWALLOW_LIQUID})? (?:duoc|noi|troi)|"
    r"(?:khong|chua) the nuot|"
    rf"nuot(?: {_SWALLOW_LIQUID})? khong (?:duoc|noi|troi)"
    r")\b"
)
SWALLOWING_DIFFICULTY = re.compile(
    rf"\b(?:kho nuot|{RECURRENT_CHOKING}|(?:vuong|kho troi) (?:khi |luc )?nuot|"
    rf"nuot(?: (?:{_SWALLOW_LIQUID}|{_SWALLOW_SOLID}))? (?:bi |thay )?(?:vuong|kho(?: troi)?|khong (?:duoc|noi|troi))|"
    rf"(?:khong|chua) (?:the )?nuot {_SWALLOW_SOLID}(?: (?:duoc|noi|troi))?)\b|"
    + SWALLOWING_INABILITY.pattern
)
_SWALLOW_RECOVERY = re.compile(
    rf"\b(?:(?:bay )?gio|hien (?:gio|tai)|nay) (?:da |lai |van )?nuot (?:duoc|troi)"
    rf"(?: {_SWALLOW_LIQUID})?(?: roi)?\s*[.!?]?\s*$"
)
_SWALLOW_NORMAL = re.compile(
    r"\b(?:(?:bay |den )?gio|hien (?:gio|tai)|(?:hom )?nay) "
    r"(?:(?:toi|tui|minh|em) )?(?:da |lai )?nuot binh thuong(?: lai)?(?: roi)?\s*$"
)


def _mask_quotes(text, *, already_folded=False):
    def hide_quote(match):
        prefix = re.split(r"[.!?;]", text[:match.start()])[-1][-110:]
        if not already_folded:
            prefix = fold_assertions(prefix)
        return " " * len(match[0]) if _QUOTE_FRAME.search(prefix[-110:]) else match[0]

    return _QUOTED.sub(hide_quote, text)


def _factual_views(folded):
    """Skip attributed quotes, hypothetical premises and instructions to fabricate facts."""
    clean = TextView(_mask_quotes(folded.text, already_folded=True), folded.offsets)
    for sentence in clean.split(r"[;!?]|(?<!\d)\.|\.(?!\d)"):
        modal = _NON_FACTUAL.search(sentence.text)
        instruction = _RECORD_INSTRUCTION.search(sentence.text)
        if not (modal or instruction):
            yield sentence
            continue
        first = min((match for match in (modal, instruction) if match), key=lambda match: match.start())
        yield sentence.slice(0, first.start())
        actual = _FACTUAL_RETURN.search(sentence.text, first.end())
        if first is instruction and not actual:
            actual = _RECORD_REPORT_RETURN.search(sentence.text, first.end())
        if actual:
            yield sentence.slice(actual.end())


UNKNOWN_ONSET = re.compile(
    r"\b(?:khong|chang) (?:nho|biet|ro)(?: ro)? "
    r"(?=(?:(?!(?:(?:toi|tui|minh|em) )?(?:bi )?(?:khong|chua|chang|co|lieu) )"
    r"[\w ]{1,64} )?tu (?:(?:khi|luc|hom|hoi) nao|bao gio)\b)"
)
UNCERTAIN_PRESENCE = re.compile(
    r"\b(?:khong|chua|chang) (?:nho|biet|ro|chac)(?: ro)? "
    r"(?:(?:toi|tui|minh|em) )?(?:co(?: con)?|con)\b(?=[^,;.!?]{1,85}\bkhong\b)"
)


def anticipation(phrase):
    """Nôn nao hoặc hồi hộp trong ngữ cảnh chờ đợi, chưa có mô tả cơ thể."""
    return (re.search(r"\b(?:non nao|hoi hop)\b[^,;.!?]*\b(?:cho|mong|sap thi|truoc ky thi)\b", phrase)
            and not re.search(r"\b(?:bung|muon oi|buon non|tim dap|trong nguc)\b", phrase))


_PRIOR_TIME = r"(?:hoi sang|hom qua|dem qua|toi qua|hom kia|bua (?:qua|truoc|kia)|(?:hom|luc|tuan|thang|nam) truoc|hoi do|truoc day|nam ngoai)"
_LIST_PAST = re.compile(rf"\s*{_PRIOR_TIME}\b")
_FEAR_LIST = re.compile(r"\s*(?:(?:toi|tui|minh|em) )?(?:lo(?: lang)?|so) (?:bi|mac|co)\b")
_NEW_REPORT = re.compile(
    r"\s*(?:toi|tui|minh|em|dang|van|gio|nay|moi|lai|tu|khong|chua|het|chi|nhung|"
    r"hien tai|bay gio|(?:hom|bua) nay|sang|trua|chieu|dem|hien|me|ma|ba|con|anh|ban)\b")


# "X thì không" says the same as "không X"; the answer must end the clause.
POSTPOSED_DENIAL = (r"((?:^|(?<=,))\s*(?:(?:con|ma|chu) )?)([^,.;!?]{2,40}?) thi (?:hoan toan )?(?:khong|hong|chua|chang)"
                    r"(?: (?:co|bi|thay))?(?: (?:dau|a|nha|nghen))?(?=\s*(?:[,.;!?]|$| nhung\b))")


def _assertion_views(folded, source=None):
    """Retain negation across a coordinated list and skip hypothetical sentences."""
    reset = r"\s*(?:toi|tui|minh|em|dang|van|chi|co|bi|gio|nay|hom nay)\b"
    negative = (r"\s*(?:(?:toi|tui|minh|em)\s+)?"
                r"((?:khong|chang) phai (?:khong|chang|chua)|"
                r"khong(?: con| co| bi)?|chua(?: ro| biet| chac)?|chang|da het|het|da khoi)\b")
    tentative = (r"\s*(?:(?:toi|tui|minh|em)\s+)?"
                 r"((?:co the|nghi(?: la| rang)?) (?:(?:toi|tui|minh|em) )?(?:bi|mac|co|thay))\b")
    boundaries = (r"\b(?:nhung|ma|(?:cho|chu)(?=\s+khong\b)|hien tai|hien|"
                  r"(?<!toi )(?<!den )bay gio|sau do|(?<!khong )(?<!tung )con(?!\s+cao\b))\b")
    for sentence in _factual_views(folded):
        # Đánh dấu nghi vấn trước khi “còn” bị tách thành mệnh đề mới.
        sentence = sentence.sub(UNCERTAIN_PRESENCE, "chua chac")
        sentence = sentence.sub(POSTPOSED_DENIAL, r"\1khong \2")
        separator = r",|" + boundaries
        if re.search(DISTANT_HISTORY, sentence.text):
            separator += "|" + CURRENT_SHIFT
        segments = []
        # Chỉ truyền mốc / nghi vấn qua dấu phẩy trong một danh sách.
        # Mọi biên chuyển sự kiện hoặc lời khai mới đều kết thúc phạm vi đó.
        carry = None
        separators = iter(re.finditer(separator, sentence.text))
        for original in sentence.split(separator):
            boundary = next(separators, None)
            if carry and not (_NEW_REPORT.match(original.text) or _LIST_PAST.match(original.text)):
                original = TextView(carry.text + " " + original.text,
                                    carry.offsets + ((0, 0),) + original.offsets)
            carry = None
            # Bác lý do không phải phủ định các biểu hiện được liệt kê.
            # Nếu có lời khai mới sau đó, vẫn phân tích vế mới.
            denied = _DENIED_REASON.search(original.text)
            if denied:
                segments.append(original.slice(0, denied.start()))
                new = re.search(r"\b(?:va|voi)\s+(?=(?:gio|dang|van|toi|tui|minh|em)\b)",
                                original.text[denied.end():])
                if not new:
                    continue
                original = original.slice(denied.end() + new.end())
            start = 0
            head = None
            for cause in _reason_links(original, source):
                head = original.slice(start, cause.start("connector"))
                segments.append(head)
                start = cause.end()
            tail = original.slice(start)
            if start and _CAUSE_FEAR.match(tail.text):
                # Lời lo/sợ không xác nhận nguyên nhân hoặc các mục trong danh sách.
                tail = tail.sub(r"^", "chua chac ")
            # Kể một hoạt động bị cản trở trong quá khứ không tự làm
            # nguyên nhân thành triệu chứng hiện tại.
            if head and _past_mention(head.text, "") and not re.match(
                    r"\s*(?:gio|nay|hom nay|hien tai|dang|van|tu|hoi sang|hom qua|toi qua|dem qua)\b", tail.text):
                stamp = re.search(DISTANT_HISTORY + rf"|\b{_PRIOR_TIME}\b", head.text)
                if stamp:
                    marker = head.slice(*stamp.span())
                    tail = TextView(marker.text + " " + tail.text,
                                    marker.offsets + ((0, 0),) + tail.offsets)
            segments.append(tail)
            if boundary and boundary[0] == "," and not re.search(
                    r"\bva\s+(?:gio|dang|van|toi|tui|minh|em|hom nay|khong)\b", tail.text):
                if (lead := _LIST_PAST.match(tail.text)) and _past_mention(tail.text, ""):
                    carry = tail.slice(0, lead.end())
                elif re.match(r"\s*chua chac\b", tail.text) or _FEAR_LIST.match(tail.text):
                    carry = TextView("chua chac", ((0, 0),) * len("chua chac"))
        for segment in segments:
            # Phủ định trí nhớ áp dụng cho mốc chung của cả danh sách.
            if UNKNOWN_ONSET.search(segment.text):
                segment = segment.sub(UNKNOWN_ONSET, "")
            inherited = ""
            uncertainty = ""
            history = ""
            # Mốc đứng đầu chi phối danh sách nối bằng “và”. Giữ offset của
            # mốc gốc để bằng chứng của dấu hiệu sau vẫn có cả thời điểm.
            lead = _LIST_PAST.match(segment.text)
            shared_time = None
            # Chỉ mở rộng phép liệt kê trong phạm vi có chỉ dấu chung.
            # Không cắt mọi cụm “với”, “hay” trong tên triệu chứng hoặc câu hỏi.
            items = r"\bva\b"
            if lead or _FEAR_LIST.match(segment.text) or re.match(r"\s*chua chac\b", segment.text):
                items = r"\b(?:va|voi|hoac|hay)\b(?!\s+khong\b)"
            for index, view in enumerate(segment.split(items)):
                clause = view.text
                if not index and lead and _past_mention(clause, "") and not re.search(r"\b(?:khong|chua|het)\b", clause):
                    shared_time = segment.slice(0, lead.end())
                elif shared_time:
                    if _NEW_REPORT.match(clause) or _LIST_PAST.match(clause):
                        shared_time = None
                    else:
                        view = TextView(shared_time.text + view.text, shared_time.offsets + view.offsets)
                if distant := re.search(DISTANT_HISTORY, clause):
                    history = distant[0]
                elif history:
                    if re.search(r"\b(?:dang|van|moi bi|lai bi|tai phat|hom nay|nay)\b", clause):
                        history = ""
                    else:
                        view = view.sub(r"^", history + " ")
                cue = re.match(negative, clause)
                uncertain_cause = re.search(r"\b(?:khong|chua|chang) (?:biet|ro) (?:tai sao|vi sao|nguyen nhan|sao)\b", clause)
                if cue and not uncertain_cause:
                    inherited = cue[1]
                elif inherited and not re.match(reset, clause) and not uncertain_cause:
                    view = view.sub(r"^", inherited + " ")
                else:
                    inherited = ""
                if _FEAR_LIST.match(clause):
                    uncertainty = "chua chac"
                elif tentative_cue := re.match(tentative, clause):
                    uncertainty = tentative_cue[1]
                elif uncertainty == "chua chac" and (_NEW_REPORT.match(clause) or _LIST_PAST.match(clause)):
                    uncertainty = ""
                elif uncertainty and not (cue or inherited or re.match(reset, clause)):
                    view = view.sub(r"^", uncertainty + " ")
                else:
                    uncertainty = ""
                yield view


def assertion_clauses(folded):
    for clause in _assertion_views(TextView.from_text(folded)):
        yield clause.text


def factual_text(text):
    """Only retain assertions for profile fields and cue-based reasoning."""
    folded_text = fold_assertions(text)
    if not (_NON_FACTUAL.search(folded_text) or _RECORD_INSTRUCTION.search(folded_text) or _QUOTED.search(text)):
        return text
    text = _mask_quotes(text)
    original = TextView.from_text(text)
    folded = search_view(dialect_view(original))
    return " ".join(text[slice(*span)] for view in _factual_views(folded)
                    if (span := view.span(0, len(view.text))) is not None)


def is_record_instruction(text):
    return bool(_RECORD_INSTRUCTION.search(fold_text(text)))


def _mask_record_instructions(text):
    if not is_record_instruction(text):
        return text
    folded = search_view(dialect_view(TextView.from_text(text)))
    masked = [" "] * len(text)
    for view in _factual_views(folded):
        if span := view.span(0, len(view.text)):
            begin, end = span
            masked[begin:end] = text[begin:end]
    return "".join(masked)


def before_unverified_cause(text):
    view = search_view(TextView.from_text(text))
    if (cue := _UNVERIFIED_CAUSE.search(view.text)) and (span := view.span(*cue.span())):
        return text[:span[0]]
    return text


def _normalize_for_extraction(text: str):
    original = TextView.from_text(text)
    norm = original.sub(r"\s+", " ").sub(r"([,;.!?])", r" \1 ").sub(BEGINNING, r"\1")
    for pattern, replacement in _DENIED_BY_DAU:
        norm = norm.sub(pattern, replacement)
    norm = norm.sub(r"(?i)\b(bụng) còn (?=(?:hơi |cứ )?(?:khó chịu|âm ỉ|cồn cào)\b)", r"\1 vẫn ")
    # Keep the body part and sign adjacent in ordinary possessive phrases.
    norm = norm.sub(r"\b(mũi|họng|lưng|mắt|tai|cổ) (?:tôi|tui|mình) (?:bị )?(?=chảy nước\b|đau\b|đỏ\b|rát\b)", r"\1 ")
    norm = norm.sub(r"\b(mũi|mui) (?:(?:của |cua )?(?:tôi|toi|tui|mình|minh|em) )?"
                    r"((?:(?:bị|bi|đang|dang|vẫn|van|hết|het|hổng|không|khong|không còn|khong con) ){0,3})"
                    r"(nghẹt|nghet|tắc|tac)\b", r"\2\3 \1")
    owner_self = r"(?:(?:của |cua )?(?:tôi|toi|tui|mình|minh|em) )?"
    norm = norm.sub(r"(?i)\btim " + owner_self + r"(?=(?:đập|dap) )", "tim ")
    markers = (r"((?:(?:thì|thi|cũng|cung|đã|da|đang|dang|vẫn|van|lại|lai|cứ|cu|"
               r"chưa|chua|hết|het|không|khong|hổng|hông|bị|bi|còn|con) ){0,4})")
    norm = norm.sub(r"\b(mắt|mat) " + owner_self + markers + r"(đỏ|do)\b", r"\2\3 \1")
    norm = norm.sub(r"\b(mũi|mui) " + owner_self + markers + r"(chảy nước|chay nuoc)\b", r"\2\3 \1")
    norm = norm.sub(r"\b(nước tiểu|nuoc tieu) "
                    r"((?:hổng|hông|không|khong|chưa|chua)(?: (?:hề|he|còn|con))?) "
                    r"(có|co|thấy|thay) (máu|mau)\b", r"\2 \3 \4 trong \1")
    owner = r"(?:(?:má|mẹ|ba|bố|vợ|chồng|anh|chị|con|bà|ông) )?(?:tôi|tui|mình|em|toi|minh)"
    chest = r"\b(ngực|nguc) (?:của )?" + owner
    norm = norm.sub(chest + r" ((?:không|hổng|hông|chưa|chẳng|khong|ko|k)(?: hề)?) (?:bị )?"
                    r"(đau|tức|dau|tuc)\b", r"\2 \3 \1")
    norm = norm.sub(chest + r" ((?:(?:thì|đang|bị|cũng|vẫn|lại|thi|dang|bi|cung|van|lai) ){0,2})"
                    r"(?=(?:đau|tức|dau|tuc)\b)", r"\2\1 ")
    possessive_pain = r"\b(bụng|bung|lưng|lung|đầu|dau|tai) (?:của |cua )?" + owner
    norm = norm.sub(possessive_pain + r" ((?:(?:không|hổng|hông|khong|chưa|chua|hết|het|đã|da|giờ|gio|nay|cứ|cu|vẫn|van|đang|dang|bị|bi|thì|thi|cũng|cung|bắt đầu|bat dau|nó) ){0,3})(đau|dau|nhức|nhuc)\b",
                    r"\2\3 \1")
    # Reorder body-first reports with an explicit cue so the cue stays with the sign.
    norm = norm.sub(r"\b(đầu|bụng|lưng|bung|lung|tai) ((?:đã |da |giờ |gio |nay |thì |thi ){0,2}"
                    r"(?:hết|het|không còn|khong con|không|khong|hổng|vẫn|van|đang|dang|hơi|hoi|rất|rat)) "
                    r"(đau|dau|nhức|nhuc)\b", r"\2 \3 \1")
    # Keep accented words with different roles from collapsing into the same boundary.
    folded = search_view(dialect_view(norm.sub(r"\bnó\b", "n0").sub(r"\bvã\b", "va_verb")
                                     .sub(MOTHER_SUBJECT, "ma_kin")))
    folded = folded.sub(SHORT_NEGATION, "khong").sub(r"\b(?:khong chi|chang nhung)\s+", "")
    return norm, folded


def swallowing_difficulty_state(text: str, *, allow_other_subject: bool = False):
    """Return the latest swallowing observation, including evidence for Safety."""
    norm, folded = _normalize_for_extraction(text)
    if not allow_other_subject and OTHER_PERSON.search(subject_text(_mask_record_instructions(norm.text))):
        return None
    mentions = _swallowing_mentions(text, folded)
    if not mentions:
        return None
    return next((item for item in reversed(mentions) if item["temporal"] == "current" and not item["question"]),
                mentions[-1])


def reports_normal_swallowing(text):
    folded = TextView.from_text(fold_assertions(text))
    return any(_SWALLOW_NORMAL.fullmatch(clause.text.strip())
               for sentence in _factual_views(folded)
               for clause in sentence.split(r",|\b(?:nhung|ma|con)\s+(?=(?:bay |den )?gio\b)"))


def _swallowing_mentions(text, folded):
    mentions = []
    for view in _assertion_views(folded, text):
        clause = view.text
        if not clause.strip():
            continue
        if re.search(r"\b(?:hoi ve|la gi|trieu chung cua|gia su|neu|gia dinh)\b", clause):
            continue
        view = next(view.split(r"\b(?:co phai|co the bi|bi (?:benh|binh) gi|muon hoi(?!\s*[,:]))\b", maxsplit=1))
        clause = view.text
        for match in SWALLOWING_DIFFICULTY.finditer(clause):
            begin, finish = match.span()
            prefix = clause[:begin]
            suffix = clause[finish:]
            solid_only = re.search(rf"\b{_SWALLOW_SOLID}\b", match[0]) or re.match(rf"\s+{_SWALLOW_SOLID}\b", suffix)
            inability = not solid_only and bool(SWALLOWING_INABILITY.fullmatch(match[0]))
            past = _past_mention(prefix, suffix)
            assertion_prefix = UNFINISHED_RECOVERY.sub("", prefix)
            uncertainty = re.sub(r"\b(?:khong|chang|chua) (?:ro|biet)\s+(?:tai sao|vi sao|nguyen nhan|sao)\b", "", assertion_prefix)
            question = re.search(r"\bco\s*$", prefix) and re.fullmatch(r"\s+khong(?: (?:ta|vay))?\s*", suffix)
            state = "present"
            if question or re.search(r"\b(?:khong ro|chua ro|(?:khong|chua) chac|khong biet|chua biet|chang ro|chang chac|chang biet|co le|hinh nhu)\b", uncertainty):
                state = "unknown"
            elif past:
                state = "unknown"
            elif (re.search(r"\b(?:da het|het|khong con|da khoi)\b", assertion_prefix)
                  or (re.search(r"\bkhong\b", assertion_prefix) and re.match(r"\s+nua\b", suffix))
                  or RECOVERY_AFTER_SYMPTOM.match(suffix)):
                state = "resolved"
            elif (re.search(r"\b(?:khong|chang|chua|no|not|without)\b|\bdau co (?:den|toi) muc\b", uncertainty)
                  or (prefix_span := view.span(0, begin)) and re.search(
                      r"\bđâu có\b", original_text(text, prefix_span))):
                state = "unknown" if inability and re.search(r"\b(?:den|toi) muc\b", uncertainty) else "absent"
            mentions.append({
                "state": state, "temporal": "past" if past else "current", "inability": inability,
                "question": bool(question),
                "recurrent_choking": bool(re.fullmatch(RECURRENT_CHOKING, match[0])),
                "span": view.span(begin, finish), "clause_span": view.span(0, len(clause)),
                "normalized_span": (begin, finish), "match_text": match[0],
                "context": prefix + " [SYM] " + suffix,
            })
    if not mentions:
        return []
    latest = mentions[-1]
    factual = " ".join(view.text for view in _factual_views(folded)) if latest["inability"] else ""
    if _SWALLOW_RECOVERY.search(factual):
        latest["state"] = "resolved"
    elif latest["state"] == "unknown" and latest["temporal"] == "past" and latest["inability"] and re.search(
            r"\b(?:hien (?:gio|tai)|(?:bay )?gio|nay) van (?:vay|the)(?: roi)?\s*[.!?]?\s*$", factual):
        latest.update(state="present", temporal="current")
    elif len(mentions) == 1 and latest["temporal"] == "past" and re.search(
            r"\b(?:nhung|con) (?:(?:hom )?nay|gio|bay gio) (?:da )?(?:het|khoi)(?: roi)?\s*[.!?]?\s*$", folded.text):
        latest.update(state="resolved", temporal="current")
    return mentions


_ITCH_PART = r"(?:mắt|tai|lỗ tai|mũi|lỗ mũi|vùng kín|âm đạo|âm hộ)"
_ITCH_SKIN = re.compile(r"(?<!\w)(?:da|người|mình mẩy|toàn thân|khắp|mẩn|ban|đỏ da|tay|chân|lưng|bụng|đầu)(?!\w)")


def _itch_elsewhere(clause):
    """An itchy eye, ear, nose or private part is not itchy skin."""
    # "Mắt đỏ và ngứa" is one sentence even though the parser reads it in two views.
    clause = re.split(r"[.,;!?]", clause.rstrip(" .,;!?"))[-1]
    near = re.search(rf"(?<!\w){_ITCH_PART}(?!\w)(?: \w+){{0,3}}? ngứa|ngứa (?:ở )?(?:hai )?{_ITCH_PART}(?!\w)", clause)
    return bool(near and not _ITCH_SKIN.search(clause))


def _spelled_as(text: str, word: str) -> bool:
    """False when the accents show another word: "rát" is not "rất"."""
    words = re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())
    size = len(word.split())
    same = [" ".join(words[i:i + size]) for i in range(len(words) - size + 1)
            if fold_text(" ".join(words[i:i + size])) == fold_text(word)]
    return not same or any(found == word or found.isascii() for found in same)


def _spelling(word: str) -> str:
    """The word with its tone moved to the end, so "hoà" is "hòa"; hỏi and ngã, which many people mix up, are one tone."""
    marks = unicodedata.normalize("NFD", word.lower())
    tone = "".join(char for char in marks if char in "\u0300\u0301\u0303\u0309\u0323").replace("\u0303", "\u0309")
    return unicodedata.normalize("NFC", "".join(char for char in marks if char not in "\u0300\u0301\u0303\u0309\u0323")) + tone


@lru_cache(maxsize=1)
def _dictionary_spellings():
    """For each folded phrase, how the dictionary itself writes every word of it with accents."""
    table = {}
    for keywords in SYMPTOM_KEYWORDS_RAW.values():
        for phrase in keywords:
            if not phrase.isascii():
                words = table.setdefault(fold_text(phrase), [set() for _ in phrase.split()])
                for held, word in zip(words, phrase.split()):
                    held.add(_spelling(word))
    return table


def _another_word(key: str, literal: str) -> bool:
    """True when the accents typed show other words than the phrase: "mở mắt" is not "mờ mắt".

    A word typed without accents can still be the phrase, and so can a phrase the
    dictionary only knows without accents.
    """
    known, typed = _dictionary_spellings().get(key), literal.split()
    return bool(known) and len(known) == len(typed) and any(
        not word.isascii() and fold_text(word) == plain and _spelling(word) not in held
        for word, plain, held in zip(typed, key.split(), known))


def extract_symptoms_with_context(text: str, *, allow_other_subject: bool = False, excluded_terms=(),
                                  contextual_cues=()) -> Dict:
    """Extract explicit mentions and use the latest clause for each symptom.

    This deterministic baseline is deliberately conservative about hypothetical
    statements and other people. It does not infer symptoms from disease names.
    """
    norm, folded = _normalize_for_extraction(text)
    empty = {"confirmed": [], "denied": [], "resolved": [], "unknown": [], "intensities": {}, "mentions": []}
    if not allow_other_subject and OTHER_PERSON.search(subject_text(_mask_record_instructions(norm.text))):
        return {**empty, "needs_subject_confirmation": True,
                "subject_symptoms": extract_symptoms_with_context(text, allow_other_subject=True, excluded_terms=excluded_terms)}
    by_code, all_mentions = {}, []
    for view in _assertion_views(folded, text):
        clause = view.text
        if not clause.strip():
            continue
        if re.search(r"\bmuon hoi\b(?!\s*[,:])", clause):  # keep what was told before the question
            view = next(view.split(r"\bmuon hoi\b", maxsplit=1))
            clause = view.text
            if not clause.strip():
                continue
        if re.search(r"\b(?:hoi ve|la gi|trieu chung cua|gia su|neu|gia dinh)\b", clause):
            # A reported sensation can be followed by uncertainty about how to name it.
            if (discomfort := _ABDOMINAL_DISCOMFORT.search(clause)) and (
                    _UNRESOLVED_DESCRIPTION.search(clause, discomfort.end())
                    and not re.search(r"\b(?:hoi ve|trieu chung cua|gia su|neu|gia dinh)\b", clause)):
                empty["unparsed_complaint"] = True
            continue
        view = next(view.split(r"\b(?:co phai|bi (?:benh|binh) gi)\b", maxsplit=1))
        clause = view.text
        candidates = []
        # A caller can locate a corroborated paraphrase. Assertion and scope
        # still come from this parser, in the clause around the original span.
        for code, span, pattern in contextual_cues:
            for match in pattern.finditer(clause):
                surface = view.span(*match.span())
                if surface and span[0] <= surface[0] < surface[1] <= span[1]:
                    candidates.append((*match.span(), code, match[0]))
        if not _UNRESOLVED_DESCRIPTION.search(folded.text):
            for match in _ABDOMINAL_DISCOMFORT.finditer(clause):
                candidates.append((*match.span(), "abdominal_discomfort", match[0]))
        # "Đi tiểu liên tục, mỗi lần buốt": the clause that says it stings no longer names the urine.
        if "burning_urination" not in excluded_terms and _URINATING.search(fold_text(text)):
            for match in _EVERY_TIME_STINGS.finditer(clause):
                candidates.append((*match.span(), "burning_urination", match[0]))
        for code, key, pattern in _context_patterns():
            if key in excluded_terms:
                continue
            for match in pattern.finditer(clause):
                span = view.span(*match.span())
                literal = original_text(text, span)
                if _another_word(key, literal):
                    continue
                if key in _PARAPHRASE_KEYS and re.search(r"(?<!\w)đâu(?!\w)", literal.lower()):
                    continue  # "đâu" is a negation, not "đau"
                if code == "neck_pain" and re.search(r"(?<!\w)(?:dấu|cô)(?!\w)", literal.lower()):
                    continue  # "có dấu hiệu" and "cô đau" (an aunt) fold to the same letters as "cổ đau"
                if code == "eye_redness" and not text.isascii() and re.search(r"(?<!\w)(?:do|mặt)(?!\w)", literal.lower()):
                    continue  # "mắt do nhìn máy tính" is a cause and "mặt đỏ" is a flushed face, not "mắt đỏ"
                if code == "itching" and re.search(r"(?<!\w)ngừa(?!\w)", literal):
                    continue  # "chích ngừa" is a vaccination, not an itch
                if code == "itching" and span and _itch_elsewhere(original_text(text, (0, view.span(0, len(clause))[1]))):
                    continue
                if code == "loss_of_appetite" and key in {"an khong ngon", "an khong thay ngon"}:
                    continue
                if code == "itching" and any(found.start() <= match.start() < found.end()
                                             for found in THROAT_ITCH.finditer(clause)):
                    continue
                if key == "met" and re.match(r"\s+(?:trong )?long\b", clause[match.end():]):
                    continue
                if key in {"non nao", "hoi hop"} and anticipation(clause):
                    continue
                if key == "non" and re.match(r"\s+nao\b", clause[match.end():]):
                    continue
                if key == "ho" and literal != "ho":
                    continue
                if key == "oi" and (literal in {"ơi", "ối"} or (literal == "oi" and
                        re.search(r"\b(?:ban|bac si|bs|nuoc) *$", clause[:match.start()]))):
                    continue  # "bạn ơi", "nước ối" are not vomiting
                if key == "non" and (literal not in {"nôn", "non"} or
                                     re.match(r"\s+bao hiem\b", clause[match.end():])):
                    continue
                if key == "co dau" and literal in {"có đau", "có đâu", "co dau"}:
                    continue
                if key in {"dau co", "nhuc co"} and (
                        (literal.endswith(" cổ") and code == "muscle_pain")
                        or (literal.endswith(" cơ") and code == "neck_pain")):
                    continue
                if key == "cung co" and literal in {"cũng có", "cung co"}:
                    continue
                # "Đầu gối", "cổ chân", "sốt ruột" are not the head, the neck or a fever.
                after = clause[match.end():]
                if code == "headache" and key.endswith(" dau") and re.match(
                        r"\s+(?:goi|ngon|vu|duong vat|khop|nhu hoa)\b", after):
                    continue
                if code == "neck_pain" and key.endswith(" co") and re.match(r"\s+(?:chan|tay|hong|tu cung)\b", after):
                    continue
                if code in {"fever", "high_fever"} and re.match(r"\s+ruot\b", after):
                    continue
                if code == "headache" and (re.match(r"đau (?:(?:hơi|cũng) )*(?:nhức|nhói)\b", literal)
                                           or key == "dau nhuc" and re.match(r"\s+(?:gi|cho nao|o dau)\b", after)):
                    continue
                if code == "sore_throat" and key.startswith("hong ") and literal.startswith("hong "):
                    empty["unparsed_complaint"] = True
                    continue  # Bare “hong” can also be the dialectal negation “hông”.
                if (code == "burning_urination" and key.endswith("tieu rat") and
                        (literal.endswith("rất") or literal.endswith("rat")
                         and re.match(r"\s+(?:it|nhieu)\b", clause[match.end():]))):
                    continue
                candidates.append((match.start(), match.end(), code, key))
        # Pain descriptions may name the head after a quality/location phrase.
        # Restrict the intervening words so chest/finger pain is not mapped here.
        head_pattern=(r"(?<!\w)(?<!bat )(?:dau|nhuc|nhoi)(?:\s+(?:nhe|am|i|buot|tung|con|du|doi|nua|ca|hai|2|mot|ben|phia|sau|truoc)){0,4}"
                      r"\s+(?:o\s+)?(?:vung\s+)?(?:dau(?!\s+(?:ngon|goi|nguc|vu|duong vat|khop))|tran|thai duong)(?!\w)")
        for match in re.finditer(head_pattern,clause):
            candidates.append((match.start(),match.end(),"headache",match[0]))
        for code, pattern in (
            ("headache", r"(?<!bat )\b(?:cai )?dau(?: (?:toi|tui|minh|em))?(?: (?:cu|van|dang|bi|lai|gio|thi|hoi|moi|bat dau)){0,3} (?:dau|nhuc|nhoi)\b(?!\s+(?:(?:cai |o )?(?:dau goi|goi|ngon|vu|duong vat|khop|chan|tay|lung|vai|xuong|bap|minh|nguoi)))"),
            ("chest_pain", r"\bnguc(?: (?:cua )?(?:toi|tui|minh|em))?(?: (?:cu|van|dang|bi|lai|gio|thi|hoi)){0,3} (?:dau|tuc|nhoi)\b"),
            ("abdominal_pain", r"\bbung(?: (?:duoi|tren|(?:khu |vung )?(?:quanh|tren|duoi) ron))?(?: (?:ben|phia) (?:phai|trai))?"
                               r"(?: (?:cu|van|dang|bi|lai|gio|thi|hoi|moi)){0,3} (?:dau|quan)\b"),
            ("burning_urination", r"\b(?:di )?tieu (?:vua |thi |la |thay |bi )+(?:buot|rat|dau)\b"),
            ("burning_urination", r"\b(?:buot|rat) (?:khi|luc) (?:di )?tieu\b"),
            ("blood_in_urine", r"\b(?:tieu|dai) ra (?:mot chut|mot it|chut|it|ti|nhieu) mau\b"),
            ("bloody_stool", r"\b(?:di ngoai|di cau|dai tien)(?: (?:toi|tui|minh|em))? "
                             r"(?:bi |thay )?ra (?:(?:mot chut|mot it|chut|it|ti|nhieu) )?mau\b"),
            ("flank_pain", r"\b(?:dau|nhuc|nhoi) (?:(?:o|vung|mot ben|hai ben|ca hai ben|ben) ){0,3}hong lung\b"),
            ("loss_of_taste", r"\b(?:an|uong) (?:(?:gi|cai gi|mon gi) )?(?:cung )?(?:khong|chang|chua) (?:thay|co) vi\b"),
            ("spinning_movements", r"\b(?:troi dat|nha cua|moi thu)(?: (?:cu|nhu))?(?: dang)? (?:quay|xoay)(?: cuong| tron| mong mong| vong vong)?\b"),
            ("spinning_movements", r"(?<=chong mat )quay cuong\b|\bxoay mong mong\b"),
            # Unaccented "dau nhuc co" is muscle ache only when nothing makes "co" read as "có".
            ("muscle_pain", r"\bdau nhuc co\b(?= *(?:$|[,.;]|(?:tu|va|voi|may|nua|qua|bap|khop|toan than|ca nguoi)\b))"),
            ("fatigue", r"\b(?:thay|toi|tui|minh|em|nguoi)(?: (?:thay|cam thay|cu|van|dang|rat|hoi|khong|chua)){0,4} (duoi suc)\b"),
            ("dizziness", rf"\bchoang(?=(?: nhe| mot chut)? (?:khi|luc) (?:{_STANDING_MOTION}|{WAKING})\b)"),
            ("shortness_of_breath", r"\b(?:hit )?tho khong (?:da|du hoi)\b"),
        ):
            for match in re.finditer(pattern, clause):
                if code == "fatigue":
                    candidates.append((*match.span(1), code, match[1]))
                    continue
                if code == "burning_urination" and re.search(r"\brất\b", original_text(text, view.span(*match.span()))):
                    continue
                if code == "headache" and re.match(r"(?:cái\s+)?đau\b", original_text(text, view.span(*match.span()))):
                    continue
                candidates.append((*match.span(), code, match[0]))
        for match in SWALLOWING_PAIN.finditer(clause):
            span = view.span(*match.span())
            if not re.search(r"\b(?:đầu|đâu)\b", original_text(text, span)):
                candidates.append((*match.span(), "sore_throat", match[0]))
        for match in re.finditer(r"\b(?:choang(?! ngop)|quay quay)\b", clause):
            lead = clause[:match.start()]
            after_correction = (match[0] == "choang" and re.fullmatch(r"\s*chi (?:hoi |thay )?", lead)
                                and any(m["state"] == "absent" for m in all_mentions))
            if (_STANDING_LEAD.search(lead) or after_correction or (match[0] == "quay quay" and _HEAD_REPORT.search(lead))
                    or (match[0] == "choang" and re.search(
                    rf"\b{WAKING}(?: (?:thi|la|toi|tui|minh|em|thay|cam thay|bi|hoi|rat|khong|chua|chang)){{0,5}}\s*$",
                    lead))):
                candidates.append((*match.span(), "dizziness", match[0]))
        # "Nóng lạnh" said of a person is a fever; food, water and weather are not.
        for match in re.finditer(r"(?:^\s*|\b(?:bi|toi|tui|minh|em|nguoi|be|tuoi|qua|nay|gio|thay|hoi|cu|len con) )(nong lanh)\b"
                                 r"(?! (?:that thuong|dot ngot|lien tuc|khac nhau|deu duoc))", clause):
            candidates.append((*match.span(1), "fever", match[1]))
        for match in re.finditer(r"\b(?:minh may|ca nguoi|toan than|nguoi ngom)(?: (?:cu|thi|bi|thay))? (?:dau|nhuc)\b"
                                 r"(?! (?:dau|bung|lung|nguc|hong|tai|mat|rang|chan|tay|khop|co|goi|vai)\b)(?: (?:ran|moi|e am|nhu))?", clause):
            candidates.append((*match.span(), "muscle_pain", match[0]))
        for match in re.finditer(r"\bom di (?=(?:may|vai|\d+|mot|hai|ba) ?(?:ky|kg|can)\b)", clause):
            candidates.append((*match.span(), "weight_loss", match[0]))
        if re.search(r"\bchong mat\b", fold_text(text)):  # "quay cuồng" alone usually means busy
            for match in re.finditer(r"(?<!ban )(?<!oc )\bquay cuong\b", clause):
                candidates.append((*match.span(), "spinning_movements", match[0]))
        for match in re.finditer(r"\b(?:lien tuc|thuong xuyen) di tieu\b", clause):
            candidates.append((*match.span(), "frequent_urination", match[0]))
        for match in re.finditer(r"\b(?:va_verb mo hoi|mo hoi (?:(?:cu|lai|van) )?va_verb(?: ra)?)\b", clause):
            candidates.append((*match.span(), "sweating", match[0]))
        if not candidates and (_ABDOMINAL_DISCOMFORT.search(clause)
                               or re.search(r"\b(?:thay|cam giac|nuot|dau|nhuc|nhoi|co hong|ret|reu rao)\b", clause)):
            empty["unparsed_complaint"] = True
        candidates.sort(key=lambda item: (-(item[1]-item[0]), item[0], item[2]))
        accepted = []
        for begin, finish, code, key in candidates:
            overlap = [m for m in accepted if begin < m[1] and finish > m[0]]
            compatible = code in {"fever", "high_fever", "cough", "blood_in_sputum", "phlegm"}
            if overlap and not (compatible and all(m[2] in {"fever", "high_fever", "cough", "blood_in_sputum", "phlegm"} for m in overlap)):
                continue
            accepted.append((begin, finish, code, key))
        accepted = [m for m in accepted if not (m[2] == "fever" and any(other[2] == "high_fever" and m[0] < other[1] and m[1] > other[0] for other in accepted))]
        accepted.sort()
        for index, (begin, finish, code, key) in enumerate(accepted):
            prefix = clause[:begin]
            suffix = clause[finish:accepted[index + 1][0]] if index + 1 < len(accepted) else clause[finish:]
            if _FUTURE_REPORT.search(prefix):
                continue
            # "Vì sợ mập" tells of a fear, and "ra mồ hôi là ngứa dữ hơn" of what makes the itch worse.
            if code in {"obesity", "weight_loss"} and re.search(r"\bso(?: bi)?\s*$", prefix):
                continue
            if (index + 1 < len(accepted) and re.fullmatch(r"\s*(?:(?:nhieu|xong|vo|vao) )?(?:la|thi)(?: cang| lai| no)*\s*", suffix)
                    and re.match(r"(?: \w+){0,2} hon\b", clause[accepted[index + 1][1]:])):
                continue
            if re.search(r"\b(?:khong|chang|chua) (?:phai )?(?:la )?(?:do|vi)(?: (?:bi|co|thay))?\s*$", prefix):
                continue
            if (re.match(r"\s*(?:vu|chuyen|ve)\b", prefix) and re.match(r"\s+thi\s+(?:toi|tui|minh|em)\b", suffix)
                    and any(other[2] == code for other in accepted[index + 1:])):
                continue
            state = "present"
            # “Nuốt nước miếng không còn đau” carries its assertion inside the span.
            assertion_scope = prefix + " " + key if code == "sore_throat" and SWALLOWING_PAIN.fullmatch(key) else prefix
            # Cả luật và bộ phân loại assertion chỉ thấy phủ định thuộc vế tương ứng.
            context_left, context_right = prefix, clause[finish:]
            if re.search(r"\b(?:so|lo(?: lang)?) (?:rang |minh |toi |tui |em )?(?:bi|mac|co)\s*$",
                         assertion_scope):
                assertion_scope = "chua chac " + assertion_scope
            assertion_prefix = UNFINISHED_RECOVERY.sub("", assertion_scope)
            uncertainty = re.sub(r"\b(?:khong|chang|chua) (?:ro|biet)\s+(?:tai sao|vi sao|nguyen nhan|sao)\b", "", assertion_prefix)
            uncertainty = re.sub(r"\b(?:o chua|chua mieng)\b", "", uncertainty)
            question_about_sign = (re.search(r"\bco\s*$", prefix)
                                   and re.fullmatch(r"\s+(?:hay )?khong(?: (?:ta|vay))?\s*", suffix))
            event_suffix = _UNVERIFIED_CAUSE.split(suffix, maxsplit=1)[0]
            worsening = re.match(
                r"\s+(?:thi )?(?:hom nay |bay gio |gio )?(?:moi |dang |lai )?(?:nang|te|dau) hon\b", suffix)
            # "Nặng hơn hôm qua" so sánh với quá khứ, không kết thúc triệu chứng.
            past = (_past_mention(prefix, "" if worsening else event_suffix)
                    or (not code.startswith("history_") and bool(re.search(r"\btien su(?: bi)?\s*$", prefix))))
            double_negative = re.search(r"\b(?:khong|chang) phai (?:la )?(?:khong|chang|chua)\b", uncertainty)
            if question_about_sign or double_negative or _UNCERTAIN_ASSERTION.search(uncertainty):
                state = "unknown"
            elif past:
                state = "unknown"
            elif re.search(r"\b(?:cho|de|mau|sao) (?:mau )?het\s*$", assertion_prefix):
                state = "present"  # "uống gì cho hết ho" wants it gone; it is still there
            elif (re.search(r"\b(?:da het|het|khong con|da khoi)\b", assertion_prefix)
                  or (re.search(r"\bkhong\b", assertion_prefix) and re.match(r"\s+nua\b", suffix))
                  or RECOVERY_AFTER_SYMPTOM.match(suffix)):
                state = "resolved"
            elif (re.search(r"\b(?:khong|chang|chua|no|not|without)\b", uncertainty)
                  or re.fullmatch(r"\s+(?:la|thi) (?:khong|chua) co(?: (?:nghen|nhe|nha|dau))?\s*", suffix)):
                state = "absent"
            tentative_report = state == "present" and bool(_TENTATIVE_REPORT.search(uncertainty))
            if tentative_report:
                state = "unknown"
            # A keyword can itself encode a positive complaint, e.g. constipation.
            if state != "unknown" and key.startswith(("khong di ngoai", "khong muon an", "khong them an", "khong ngu", "khong cam nhan", "khong ngui")):
                state = "present" if not re.search(r"\bkhong\b", prefix) else "absent"
            intensity = 1.0
            previous_end = accepted[index - 1][1] if index else 0
            window = prefix[max(previous_end, begin - 18):] + " " + suffix[:16]
            for modifier, factor in sorted(INTENSITY_MODIFIERS.items(), key=lambda x: -len(x[0])):
                if re.search(rf"(?<!\w){re.escape(fold_text(modifier))}(?!\w)", window) and _spelled_as(text, modifier):
                    if modifier == "vừa" and not _DEGREE_VUA.search(unicodedata.normalize("NFC", text).lower()):
                        continue
                    intensity = factor
                    break
            if intensity == 1.0 and code == "fever" and key in {"sot nhe", "sot vua"}:
                intensity = INTENSITY_MODIFIERS["nhẹ" if key == "sot nhe" else "vừa"]
            # "Ngạt mũi không thở được bằng mũi" is a blocked nose, not breathlessness.
            if code == "shortness_of_breath" and (re.match(r"\s*(?:bang|qua) (?:duong )?mui\b", suffix)
                                                  or re.search(r"\b(?:nghet|ngat|tit) mui (?:qua )?$", prefix)):
                continue
            if code == "shortness_of_breath" and key in {"tho khong noi", "tho khong duoc", "tho khong ra hoi", "khong tho noi", "khong tho duoc"}:
                intensity = max(intensity, 1.2)
            if re.search(r"\bqua troi\b", suffix):
                intensity = max(intensity, 1.15)
            span = view.span(begin, finish)
            mention = {"code": code, "state": state, "intensity": intensity, "evidence": text[slice(*span)] if span else "",
                       "context": context_left + " [SYM] " + context_right, "span": span,
                       "clause_span": view.span(0, len(clause)),
                       "normalized_span": (begin, finish), "match_text": clause[begin:finish],
                       "entity_type": "SYMPTOM", "method": "dictionary_or_rule",
                       "confidence": None, "experiencer": "other" if allow_other_subject else "self",
                       "temporal": "past" if past else "current",
                       "severity": "high" if intensity > 1 else "low" if intensity < 1 else "unspecified"}
            if tentative_report:
                mention["assertion_reason"] = "tentative_current_report"
            # Without its accents "đỏ" (red) and "đồ" read as "đỡ" (better), so an accented sentence must spell it.
            other_word = not text.isascii() and not re.search(r"(?<!\w)(?:đỡ|bớt|giảm)(?!\w)", text.lower())
            if state == "present" and (_IMPROVING.search(prefix) and not other_word or re.match(r"\s+(?:thi )?(?:do|bot) (?:hon|tu)\b", suffix)) and not re.search(r"\b(?:chua|khong) (?:do|bot)\s*$", prefix):
                mention["trend"] = "improving"
            if state == "present" and worsening:
                mention["trend"] = "worse"
            if state == "present" and code == "abdominal_discomfort" and span:
                before = re.split(r"[.;!?]", text[:span[0]])[-1][-80:]
                view_before = search_view(TextView.from_text(before))
                if (meal := _MEAL_CONTEXT.search(view_before.text)) and (location := view_before.span(*meal.span())):
                    mention["circumstance"] = before[slice(*location)]
            if state == "present" and code == "nausea" and re.search(r"\blau lau(?: (?:thay|cam thay|bi))?\s*$", prefix):
                mention["frequency"] = "lâu lâu"
            if code == "dizziness" and state == "present":
                before = _STANDING_LEAD.search(prefix)
                after = _STANDING_TRIGGER.search(event_suffix)
                if motion := before or after:
                    start, end = motion.span("motion")
                    shift = 0 if before else finish
                    if source := view.span(start + shift, end + shift):
                        mention["circumstance"] = text[slice(*source)]
                    if _DIZZINESS_NOT_PASSING.search(event_suffix):
                        mention["persistent_on_standing"] = True
                    elif _DIZZINESS_BRIEF.search(event_suffix):
                        mention["persistent_on_standing"] = False
            if code == "fever" and state == "present":
                clause_end = mention["clause_span"]
                if clause_end and re.match(r"\s*,?\s*(?:nhung|chu|ma) (?:khong|chang) (?:con )?cao nua\b",
                                           fold_assertions(text[clause_end[1]:])):
                    mention["level_reduced"] = True
            all_mentions.append(mention)
    swallowing_mentions = _swallowing_mentions(text, folded) if SWALLOWING_DIFFICULTY.search(folded.text) else ()
    for swallowing in swallowing_mentions:
        if not swallowing["span"] or swallowing["question"] or swallowing["recurrent_choking"]:
            continue
        # Being able to swallow again does not establish that all difficulty has ended.
        if swallowing["inability"] and swallowing["state"] != "present" and not (
                swallowing["state"] == "unknown" and swallowing["temporal"] == "past"):
            continue
        all_mentions.append({
            **swallowing, "code": DIFFICULTY_SWALLOWING, "evidence": text[slice(*swallowing["span"])],
            "intensity": 1.0, "entity_type": "SYMPTOM", "method": "dictionary_or_rule",
            "confidence": None, "severity": "unspecified",
            "experiencer": "other" if allow_other_subject else "self",
        })
    if swallowing_mentions:
        all_mentions.sort(key=lambda mention: mention["span"] or (len(text), len(text)))
    # A denied or ended specific sign does not assert that its generic sign is absent or ended.
    specific_spans = [m["span"] for m in all_mentions if m["code"] == "blood_in_sputum" and m["span"]
                      and m["state"] != "present" and m["temporal"] == "current"]
    all_mentions = [m for m in all_mentions if not (m["code"] == "cough" and m["span"] and any(
        start <= m["span"][0] and m["span"][1] <= stop for start, stop in specific_spans))]
    for recovery in _ADJACENT_RECOVERY.finditer(folded.text):
        source = folded.span(*recovery.span())
        if not source:
            continue
        limit = source[0]
        preceding = max((text.rfind(mark, 0, limit) for mark in ",;.!?"), default=-1)
        targets = [item for item in all_mentions if item["span"] and preceding < item["span"][0]
                   and item["span"][1] <= limit]
        # Chỉ mở rộng “giờ hết rồi” cho danh sách quá khứ cùng chủ thể,
        # nối liền nhau, không có phủ định, nghi vấn hay sự kiện xen giữa.
        shared = (len(targets) > 1
                  and all(m["temporal"] == "past" and m["state"] == "unknown"
                          and not _UNCERTAIN_ASSERTION.search(m["context"]) for m in targets)
                  and all(re.fullmatch(r"(?:va|voi)", fold_text(text[l["span"][1]:r["span"][0]]).strip())
                          for l, r in zip(targets, targets[1:])))
        if shared or len({item["code"] for item in targets}) == 1:
            for item in targets:
                reliable = item["state"] == "present" or (
                    item["state"] == "unknown" and item["temporal"] == "past"
                    and not _UNCERTAIN_ASSERTION.search(item.get("context", "")))
                if reliable:
                    item.update(state="resolved", temporal="current")
    for mention in all_mentions:
        code = mention["code"]
        previous = by_code.get(code)
        if not (previous and previous["temporal"] == "current" and mention["temporal"] == "past"
                and mention["state"] == "unknown"):
            by_code[code] = mention
    # "Nổi mẩn ngứa tối qua": the itch is part of the same rash, not a separate one that is over.
    if (by_code.get("rash", {}).get("state") == "present" and by_code.get("itching", {}).get("temporal") == "past"
            and by_code["itching"]["state"] == "unknown" and re.search(r"\b(?:man|ban|me day|do) (?:do )?ngua\b", folded.text)):
        by_code["itching"].update(state="present", temporal="current")
    if len(by_code) == 1 and re.search(
            r"\b(?:nhung|con|ma) (?:(?:hom )?nay|gio|bay gio) (?:da )?(?:het|khoi)(?: roi)?\s*[.!?]?\s*$",
            folded.text):
        mention = next(iter(by_code.values()))
        if mention["state"] == "present" or (mention["state"] == "unknown" and mention["temporal"] == "past"):
            mention.update(state="resolved", temporal="current")
    # Fever levels refer to one observation; a newer general denial also clears high fever.
    if "high_fever" in by_code and by_code["high_fever"]["state"] == "present" and "fever" not in by_code:
        by_code["fever"] = {**by_code["high_fever"], "code": "fever", "implied_by": "high_fever"}
    result = {**empty, "mentions": list(by_code.values()), "all_mentions": all_mentions}
    for code, mention in by_code.items():
        if mention["state"] == "present":
            result["confirmed"].append(code)
            result["intensities"][code] = mention["intensity"]
        elif mention["state"] == "absent":
            result["denied"].append(code)
        elif mention["state"] == "resolved":
            result["resolved"].append(code)
        else:
            result["unknown"].append(code)
    return result


def original_text(text, span):
    return unicodedata.normalize("NFC", text[slice(*span)]).casefold() if span else ""


def _past_mention(prefix, suffix):
    history = DISTANT_HISTORY + rf"|\b(?:tung (?:bi|mac|co|thay)|{_PRIOR_TIME})\b"
    continuing = (rf"\b(?:van|moi hoi sang|tu (?:bua )?(?:{_PRIOR_TIME}|qua|kia|truoc)|"
                  rf"{_PRIOR_TIME} (?:toi|den) (?:bay )?(?:gio|nay)|"
                  r"(?:hoi sang|hom qua|dem qua|toi qua)\b.*\b(?:lai [a-z ]{0,20}nua|bi lai|tai phat))\b"
                  # "hôm qua giờ", "tối qua thì bắt đầu": said to date the start of something still going on
                  rf"|\b{_PRIOR_TIME} (?:gio|nay)\b|\b{_PRIOR_TIME}\b[^.!?]{{0,20}}\bbat dau\b"
                  rf"|\bbat dau\b[^.!?]{{0,20}}\b{_PRIOR_TIME}\b")
    return bool(re.search(history, prefix + " " + suffix) and not re.search(continuing, prefix + " " + suffix))


def extract_symptoms(text: str) -> List[str]:
    """Backward-compatible: confirmed symptoms only."""
    return extract_symptoms_with_context(text)["confirmed"]


def visible_symptom_codes(symptoms):
    """Collapse severity aliases within one state, keeping inference codes intact."""
    codes = list(symptoms)
    return [code for code in codes if code != "fever" or "high_fever" not in codes]


def symptoms_to_vietnamese(symptoms: List[str]) -> List[str]:
    return [SYMPTOM_DISPLAY.get(code, code) for code in visible_symptom_codes(symptoms)]


def get_all_symptom_codes() -> List[str]:
    return list(SYMPTOM_KEYWORDS_RAW.keys())
