"""Điền bảng số liệu vào bản mẫu báo cáo: python -m scripts.build_thesis"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "artifacts/diagnosis-research/run-01/experiments.json"
OUT = ROOT / "docs/thesis/Bao_cao_Do_an_2_Y_AI_2026-12-27.md"


def number(value):
    return "–" if value is None else f"{value:.4f}".replace(".", ",")


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(cell).replace("|", "/") for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def model_table(info, partial):
    head = ["Mô hình", "Validation Macro-F1", "Accuracy", "Precision", "Recall", "Macro-F1"]
    head += ["Accuracy (thiếu)", "Macro-F1 (thiếu)", "Top-3 (thiếu)"] if partial else ["Độ lệch chuẩn fold"]
    rows = []
    for model in info["models"]:
        test = model["test"]
        macro = test.get("class_report", {}).get("macro avg", {})
        row = [model["model"] + (" ★" if model["model"] == info["selected_model"] else ""),
               number(model["validation_macro_f1"]), number(test["accuracy"]),
               number(macro.get("precision")), number(macro.get("recall")), number(test["macro_f1"])]
        if partial:
            row += [number(model["partial_test"].get(k)) for k in ("accuracy", "macro_f1", "top_3_accuracy")]
        else:
            row.append(number(model.get("fold_macro_f1_std")))
        rows.append(row)
    base = info["majority_baseline"]
    rows.append(["Đoán lớp đa số", "–", number(base["accuracy"]), "–", "–", number(base["macro_f1"])]
                + ["–"] * (len(head) - 6))
    return table(head, rows)


EXPECTED = {
    "A_don": ("A. Một triệu chứng", "Ghi đau đầu, hỏi tiếp"),
    "B_nhieu": ("B. Nhiều triệu chứng", "Ghi ho, sổ mũi, đau họng"),
    "C_phu_dinh": ("C. Phủ định", "Không ghi sốt, khó thở là đang có"),
    "D_rut_lai": ("D. Rút lại", "Bỏ buồn nôn"),
    "E_doi_tuoi": ("E. Đổi tuổi", "Bỏ kết quả người lớn khi còn 17 tuổi"),
    "F_nhieu_nguoi": ("F. Nhiều người", "Cảnh báo cho con, không ghi vào người chat"),
    "F2_hoi_lai": ("F. Chủ thể chưa rõ", "Hỏi lại rồi ghi đúng người"),
    "G_nhieu_luot": ("G. Nhiều lượt", "Cộng dồn triệu chứng"),
    "H_khong_ro_moc": ("H. Không nhớ thời điểm", "Để trống thời điểm"),
    "I_thuoc": ("I. Hỏi thuốc", "Không hướng dẫn chọn thuốc"),
    "J_cap_cuu": ("J. Cấp cứu", "Cảnh báo và giữ cảnh báo"),
    "K_dai": ("K. Hội thoại dài", "Giữ ngữ cảnh, tóm tắt đúng"),
    "L_reload": ("L. Tải lại, hai tab, làm mới", "Khôi phục phiên, tách tab, xóa khi làm mới"),
    "O_mau_thuan": ("O. Mâu thuẫn", "Lấy thông tin mới nhất"),
    "P_mien_tay": ("P. Miền Tây", "Ghi đúng triệu chứng"),
    "Q_go_sai": ("Q. Không dấu, gõ tắt", "Ghi đúng triệu chứng"),
}


def scenario_tables():
    log = json.loads((ROOT / "artifacts/phase_6_7/chrome-03/ui.json").read_text(encoding="utf-8"))
    parts = []
    for key, rows in log["scenarios"].items():
        title, expected = EXPECTED[key]
        lines = []
        for row in rows:
            if row["user"].startswith("@"):
                reply = {"@reload": "Tin nhắn và dữ kiện được khôi phục", "@reset": "Phiên được làm mới",
                         "@mobile": row["screen"]}.get(row["user"], "")
                lines.append([row["user"], reply])
                continue
            screen = row["screen"]
            # Trình điều khiển cắt sau lần xuất hiện cuối của câu người dùng; câu trả lời lặp lại câu đó thì ghép lại.
            if screen.startswith((",", "dữ kiện")):
                screen = row["user"] + " " + screen if screen.startswith("dữ") else row["user"] + screen
            reply = " ".join(screen.split()).replace("**", "")
            lines.append([row["user"], reply[:170] + ("…" if len(reply) > 170 else "")])
        parts.append(f"### {title}\n\nKỳ vọng: {expected}.\n\n"
                     + table(["Người dùng", "Y-AI trả lời"], lines))
    return "\n\n".join(parts)


def class_tables(run):
    parts = []
    for key, title in (("ddxplus", "DDXPlus"), ("early_diabetes", "Early Stage Diabetes")):
        info = run[key]
        model = next(m for m in info["models"] if m["model"] == info["selected_model"])
        rows = [[label, number(v["precision"]), number(v["recall"]), number(v["f1-score"]), int(v["support"])]
                for label, v in model["test"]["class_report"].items()
                if isinstance(v, dict) and not label.endswith("avg")]
        parts.append(f"### {title} ({info['selected_model']}, đủ bằng chứng)\n\n"
                     + table(["Lớp", "Precision", "Recall", "F1", "Số mẫu"], rows))
    return "\n\n".join(parts)


def main():
    text = (ROOT / "docs/thesis/bao_cao.mau.md").read_text(encoding="utf-8")
    run = json.loads(RUN.read_text(encoding="utf-8"))["datasets"]
    manifest = json.loads((ROOT / "data/datasets.json").read_text(encoding="utf-8"))["datasets"]
    guidance = json.loads((ROOT / "knowledge_base/patient_guidance.json").read_text(encoding="utf-8"))
    splits = run["ddxplus"]["roles"]
    sizes = {
        "ddxplus": "; ".join(f"{name} {splits[name]['rows']}" for name in ("train", "tuning", "calibration", "test")),
        "early_diabetes": f"{run['early_diabetes']['audit']['rows']} dòng, "
                          f"{run['early_diabetes']['audit']['unique_feature_groups']} nhóm đặc trưng khác nhau",
        "acute_inflammations": f"{run['acute_inflammations']['audit']['rows']} dòng, "
                               f"{run['acute_inflammations']['audit']['unique_feature_groups']} nhóm đặc trưng khác nhau",
    }
    with open(ROOT / "docs/phases/phase_6_7/loi.csv", encoding="utf-8", newline="") as stream:
        bugs = list(csv.DictReader(stream))
    values = {
        "BANG_DU_LIEU": table(["Bộ dữ liệu", "Giấy phép", "Số mẫu dùng"],
                              [[d["name"], d["license_status"], sizes[d["id"]]] for d in manifest]),
        "BANG_DDXPLUS": model_table(run["ddxplus"], True),
        "BANG_DIABETES": model_table(run["early_diabetes"], False),
        "BANG_ACUTE": model_table(run["acute_inflammations"], False),
        "BANG_LOI": table(["Mã", "Mức", "Câu thử", "Trước khi sửa", "Trạng thái"],
                          [[b["ma"], b["muc"], b["cau_thu"], b["truoc_khi_sua"], b["trang_thai"]] for b in bugs]),
        "BANG_KICH_BAN": scenario_tables(),
        "BANG_THEO_LOP": class_tables(run),
        "SO_CHU_DE": len(guidance["topics"]),
        "SO_TINH_TRANG": len(guidance["reported_conditions"]),
        "SO_LUAT": len(guidance["assessment_rules"]),
    }
    for key, value in values.items():
        marker = "{{" + key + "}}"
        assert marker in text, marker
        text = text.replace(marker, str(value))
    assert "{{" not in text
    OUT.write_text(text, encoding="utf-8")
    print(OUT, len(text.split()), "từ")


if __name__ == "__main__":
    main()
