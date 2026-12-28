"""Xuất báo cáo sang Word theo Quyết định 309: py -m scripts.export_thesis_docx (cần python-docx)."""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/thesis/Bao_cao_Do_an_2_Y_AI_2026-12-27.md"
OUT = SOURCE.with_suffix(".docx")


def field(paragraph, instruction):
    for kind, text in (("begin", None), (None, instruction), ("separate", None), ("end", None)):
        run = paragraph.add_run()
        if kind:
            node = OxmlElement("w:fldChar")
            node.set(qn("w:fldCharType"), kind)
        else:
            node = OxmlElement("w:instrText")
            node.set(qn("xml:space"), "preserve")
            node.text = text
        run._r.append(node)


def inline(paragraph, text):
    text = re.sub(r"`([^`]*)`", r"\1", text)
    for index, part in enumerate(text.split("**")):
        paragraph.add_run(part).bold = bool(index % 2)


def page_number(section, style, start=None):
    section.footer.is_linked_to_previous = False
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(paragraph, "PAGE")
    if style or start:
        node = OxmlElement("w:pgNumType")
        if style:
            node.set(qn("w:fmt"), style)
        if start:
            node.set(qn("w:start"), str(start))
        section._sectPr.append(node)


def build():
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.left_margin, section.right_margin = Cm(3.5), Cm(2)
    section.top_margin = section.bottom_margin = Cm(2.5)
    section.header_distance = section.footer_distance = Cm(1)
    for name, size in (("Normal", 13), ("Heading 1", 14), ("Heading 2", 13), ("Heading 3", 13)):
        style = document.styles[name]
        style.font.name, style.font.size = "Times New Roman", Pt(size)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        fonts = style.element.rPr.rFonts
        for attribute in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            fonts.attrib.pop(qn(attribute), None)
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before, style.paragraph_format.space_after = Pt(6), Pt(0)
        style.paragraph_format.line_spacing = 1.2
        if name != "Normal":
            style.font.bold = True

    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    front, index = True, 0
    # Trang bìa: mọi dòng trước tiêu đề "##" đầu tiên, không đánh số.
    while not lines[index].startswith("## "):
        text = lines[index].lstrip("#> ").strip()
        if text and not text.startswith("<!--"):
            paragraph = document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            inline(paragraph, text)
            if lines[index].startswith("# "):
                paragraph.runs[0].bold, paragraph.runs[0].font.size = True, Pt(20)
        index += 1
    roman = document.add_section(WD_SECTION.NEW_PAGE)
    page_number(roman, "lowerRoman", 1)
    document.add_paragraph("MỤC LỤC").alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(document.add_paragraph(), 'TOC \\o "1-2" \\h \\z')

    while index < len(lines):
        line = lines[index]
        if line.startswith("# CHƯƠNG 1"):
            body = document.add_section(WD_SECTION.NEW_PAGE)
            page_number(body, "decimal", 1)
            front = False
        if line.startswith("|"):
            block = []
            while index < len(lines) and lines[index].startswith("|"):
                if not set(lines[index]) <= set("|- "):
                    block.append([c.strip() for c in lines[index].strip("|").split("|")])
                index += 1
            grid = document.add_table(rows=len(block), cols=len(block[0]))
            grid.style = "Table Grid"
            size = Pt(10 if len(block[0]) > 5 else 12)
            for r, row in enumerate(block):
                for c, value in enumerate(row):
                    paragraph = grid.cell(r, c).paragraphs[0]
                    paragraph.paragraph_format.line_spacing = 1.0
                    paragraph.paragraph_format.space_before = Pt(0)
                    inline(paragraph, value)
                    for run in paragraph.runs:
                        run.font.size = size
                        run.bold = run.bold or r == 0
            continue
        picture = re.match(r"!\[.*\]\((.*)\)", line)
        heading = re.match(r"(#{1,3}) (.*)", line)
        if picture:
            document.add_picture(str((SOURCE.parent / picture[1]).resolve()), width=Cm(6 if "mobile" in picture[1] else 15))
            document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif heading:
            level, text = len(heading[1]), heading[2]
            if level == 1 and not front and not text.startswith("CHƯƠNG 1"):
                document.add_page_break()
            paragraph = document.add_heading(text, level)
            if level == 1:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.strip() and not line.startswith("<!--"):
            bullet = re.match(r"(- )(.*)", line)
            if bullet:
                paragraph = document.add_paragraph(style="List Bullet")
                inline(paragraph, bullet[2])
            else:
                paragraph = document.add_paragraph()
                caption = line.startswith(("Hình ", "Bảng "))
                if not caption:
                    paragraph.paragraph_format.first_line_indent = Cm(1)
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                else:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if line.startswith("Hình ") else None
                inline(paragraph, line.lstrip("> "))
        index += 1
    document.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
