from pathlib import Path
import re
import sys

from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None
    ImageDraw = None


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "week1.docx"
TMP = ROOT / "output" / "_docx_assets"

FONT = "Arial"
PAGE_WIDTH_IN = 8.5
PAGE_HEIGHT_IN = 11
PAGE_MARGIN_X_IN = 0.62
PAGE_MARGIN_Y_IN = 0.55
CONTENT_WIDTH_DXA = int((PAGE_WIDTH_IN - PAGE_MARGIN_X_IN * 2) * 1440)
READ_WIDTH_DXA = int(5.85 * 1440)
INK = RGBColor(0, 0, 0)
BLACK = "000000"
GRAY = "B8B8B8"
SOFT_GRAY = "F3F3F3"
PALE_GRAY = "FAFAFA"

ICONS = {
    "Shark Scanner": "🔍",
    "Evidence Hunt": "🕵",
    "Draw and Label": "🎨",
    "Mood Meter": "⚡",
    "Detective Notes": "✏",
    "Word Detector": "🔎",
    "Invent a Creature": "✨",
    "Space Word Hunt": "🚀",
    "Stronger Picture": "⭐",
    "Speech Bubbles": "💬",
    "Explorer Checklist": "✅",
    "True or False?": "☑",
    "Explorer's Advice": "!",
    "Cave Map": "🗺",
    "Guest Finder": "🔍",
    "Best Room": "🏨",
    "Fact Card": "★",
    "Award Words": "🏅",
    "Pick the Winner": "⭐",
    "Comic Strip": "🎨",
}


def qn_tag(tag):
    return qn(f"w:{tag}")


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn_tag("shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn_tag("fill"), fill)


def set_cell_border(cell, color=BLACK, size="10"):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = tc_pr.first_child_found_in("w:tcBorders")
    if tc_borders is None:
        tc_borders = OxmlElement("w:tcBorders")
        tc_pr.append(tc_borders)
    for edge in ("top", "left", "bottom", "right"):
        element = tc_borders.find(qn_tag(edge))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            tc_borders.append(element)
        element.set(qn_tag("val"), "single")
        element.set(qn_tag("sz"), size)
        element.set(qn_tag("space"), "0")
        element.set(qn_tag("color"), color)


def clear_cell_border(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = tc_pr.first_child_found_in("w:tcBorders")
    if tc_borders is None:
        tc_borders = OxmlElement("w:tcBorders")
        tc_pr.append(tc_borders)
    for edge in ("top", "left", "bottom", "right"):
        element = tc_borders.find(qn_tag(edge))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            tc_borders.append(element)
        element.set(qn_tag("val"), "nil")


def set_cell_width(cell, width_dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn_tag("tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn_tag("type"), "dxa")
    tc_w.set(qn_tag("w"), str(width_dxa))


def set_table_width(table, width_dxa=CONTENT_WIDTH_DXA, column_widths=None):
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn_tag("tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn_tag("type"), "dxa")
    tbl_w.set(qn_tag("w"), str(width_dxa))
    tbl_ind = tbl_pr.find(qn_tag("tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn_tag("type"), "dxa")
    tbl_ind.set(qn_tag("w"), "0")
    layout = tbl_pr.find(qn_tag("tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn_tag("type"), "fixed")
    if table.rows:
        col_count = len(table.rows[0].cells)
        widths = column_widths or [int(width_dxa / max(col_count, 1))] * col_count
        tbl_grid = table._tbl.tblGrid
        for child in list(tbl_grid):
            tbl_grid.remove(child)
        for width in widths:
            grid_col = OxmlElement("w:gridCol")
            grid_col.set(qn_tag("w"), str(width))
            tbl_grid.append(grid_col)
        for row in table.rows:
            for i, cell in enumerate(row.cells):
                set_cell_width(cell, widths[min(i, len(widths) - 1)])


def set_row_cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn_tag("cantSplit")) is None:
        tr_pr.append(OxmlElement("w:cantSplit"))


def set_cell_margins(table, top=120, start=150, bottom=120, end=150):
    tbl_pr = table._tbl.tblPr
    mar = tbl_pr.find(qn_tag("tblCellMar"))
    if mar is None:
        mar = OxmlElement("w:tblCellMar")
        tbl_pr.append(mar)
    for tag_name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = mar.find(qn_tag(tag_name))
        if node is None:
            node = OxmlElement(f"w:{tag_name}")
            mar.append(node)
        node.set(qn_tag("w"), str(value))
        node.set(qn_tag("type"), "dxa")


def set_keep_together(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    if p_pr.find(qn_tag("keepLines")) is None:
        p_pr.append(OxmlElement("w:keepLines"))


def paragraph_text(paragraph, text, size=13.2, bold=False, italic=False, color=INK):
    run = paragraph.add_run(text)
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return run


def set_para_spacing(paragraph, before=0, after=4, line=1.25):
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line


def add_para(container, text="", size=13.2, bold=False, italic=False, after=4, before=0, align=None):
    p = container.add_paragraph()
    if align is not None:
        p.alignment = align
    set_para_spacing(p, before=before, after=after)
    if text:
        paragraph_text(p, text, size=size, bold=bold, italic=italic)
    return p


def add_spacer(doc, height_pt=8):
    p = doc.add_paragraph()
    set_para_spacing(p, after=height_pt, line=1.0)
    paragraph_text(p, " ", size=1)


def parse_day(path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    title = lines[0].lstrip("# ").strip()
    sections = {}
    current = None
    buf = []
    for line in lines[1:]:
        if line.startswith("## "):
            if current:
                sections[current] = "\n".join(buf).strip()
            current = line[3:].strip()
            buf = []
        elif current:
            buf.append(line)
    if current:
        sections[current] = "\n".join(buf).strip()

    activities = []
    raw = sections.get("Activities", "")
    current_title = None
    buf = []
    for line in raw.splitlines():
        if line.startswith("### "):
            if current_title:
                activities.append((current_title, "\n".join(buf).strip()))
            current_title = line[4:].strip()
            buf = []
        else:
            buf.append(line)
    if current_title:
        activities.append((current_title, "\n".join(buf).strip()))

    return {
        "title": title,
        "mission": sections.get("Mission Focus", ""),
        "read": sections.get("Read", ""),
        "activities": activities,
    }


def clean_lines(body):
    return [line.strip() for line in body.splitlines() if line.strip()]


def add_title(doc, title):
    p = doc.add_paragraph()
    set_para_spacing(p, after=5, line=1.0)
    paragraph_text(p, title, size=22, bold=True)


def add_mission(doc, text):
    p = doc.add_paragraph()
    set_para_spacing(p, after=8, line=1.15)
    paragraph_text(p, "Mission Focus: ", size=10.5, bold=True, color=RGBColor(80, 80, 80))
    paragraph_text(p, text, size=10.5, italic=True, color=RGBColor(80, 80, 80))


def add_section_heading(doc, label, icon):
    p = doc.add_paragraph()
    set_para_spacing(p, before=2, after=5, line=1.0)
    paragraph_text(p, f"{icon} {label}", size=16, bold=True)


def add_read_panel(doc, read_text):
    add_section_heading(doc, "Read", "📖")
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_width(table, READ_WIDTH_DXA)
    set_cell_margins(table, top=150, bottom=150, start=170, end=170)
    cell = table.cell(0, 0)
    set_cell_border(cell, color=BLACK, size="12")
    set_cell_shading(cell, PALE_GRAY)
    for block in [b.strip() for b in read_text.split("\n\n") if b.strip()]:
        if block.startswith("**") and block.endswith("**"):
            p = cell.add_paragraph()
            set_para_spacing(p, after=6, line=1.2)
            paragraph_text(p, block.strip("*"), size=13.2, bold=True)
            continue
        p = cell.add_paragraph()
        set_para_spacing(p, after=7, line=1.35)
        paragraph_text(p, block.strip("*"), size=13.1, italic=block.startswith("*") and block.endswith("*"))
    if cell.paragraphs and not cell.paragraphs[0].text:
        cell._tc.remove(cell.paragraphs[0]._p)


def start_activity_card(doc, title):
    add_spacer(doc, 7)
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_width(table, CONTENT_WIDTH_DXA)
    set_cell_margins(table, top=150, bottom=150, start=170, end=170)
    cell = table.cell(0, 0)
    set_row_cant_split(table.rows[0])
    set_cell_border(cell, color=BLACK, size="10")
    set_cell_shading(cell, "FFFFFF")
    p = cell.paragraphs[0]
    set_para_spacing(p, after=8, line=1.05)
    paragraph_text(p, f"{ICONS.get(title, '✦')} {title}", size=16, bold=True)
    return cell


def add_checkbox_list(cell, lines):
    for line in lines:
        p = cell.add_paragraph()
        set_para_spacing(p, after=6, line=1.25)
        paragraph_text(p, line, size=13.2)


def add_writing_line(cell, label, width="______________________________"):
    p = cell.add_paragraph()
    set_para_spacing(p, after=9, line=1.35)
    paragraph_text(p, f"{label} {width}", size=13.2)


def add_open_space(cell, height_in=1.2):
    table = cell.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_width(table, int((PAGE_WIDTH_IN - PAGE_MARGIN_X_IN * 2 - 0.35) * 1440))
    set_cell_margins(table, top=60, bottom=60, start=60, end=60)
    c = table.cell(0, 0)
    clear_cell_border(c)
    row = table.rows[0]
    row.height = Inches(height_in)
    row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
    paragraph_text(c.paragraphs[0], " ", size=1)


def add_bordered_box(cell, height_in=1.1, fill="FFFFFF"):
    table = cell.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_width(table, int((PAGE_WIDTH_IN - PAGE_MARGIN_X_IN * 2 - 0.35) * 1440))
    set_cell_margins(table, top=80, bottom=80, start=80, end=80)
    c = table.cell(0, 0)
    set_cell_border(c, color=BLACK, size="10")
    set_cell_shading(c, fill)
    row = table.rows[0]
    row.height = Inches(height_in)
    row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
    paragraph_text(c.paragraphs[0], " ", size=1)


def add_evidence_activity(cell, lines):
    if lines:
        add_para(cell, lines[0], size=13.1, after=8)
    for prompt in [line for line in lines[1:] if "___" not in line]:
        add_para(cell, prompt, size=13.2, after=2)
        add_writing_line(cell, "", "________________________________________")


def add_true_false(cell, lines):
    instruction = lines[0] if lines else ""
    add_para(cell, instruction, size=13.1, after=8)
    statements = [line.replace("______", "").strip() for line in lines[1:] if "______" in line]
    table = cell.add_table(rows=1 + len(statements) * 2, cols=3)
    set_table_width(table, int((PAGE_WIDTH_IN - PAGE_MARGIN_X_IN * 2 - 0.4) * 1440), [7200, 700, 700])
    set_cell_margins(table, top=80, bottom=80, start=110, end=110)
    headers = ("Statement", "T", "F")
    for i, header in enumerate(headers):
        c = table.cell(0, i)
        set_cell_border(c, color=BLACK, size="8")
        set_cell_shading(c, SOFT_GRAY)
        p = c.paragraphs[0]
        set_para_spacing(p, after=0)
        paragraph_text(p, header, size=12.5, bold=True)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i else WD_ALIGN_PARAGRAPH.LEFT
    row_idx = 1
    for statement in statements:
        row = table.rows[row_idx]
        row.height = Inches(0.55)
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        set_row_cant_split(row)
        for c_idx in range(3):
            c = table.cell(row_idx, c_idx)
            set_cell_border(c, color=GRAY, size="6")
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        paragraph_text(table.cell(row_idx, 0).paragraphs[0], statement, size=12.7)
        for c_idx in (1, 2):
            p = table.cell(row_idx, c_idx).paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph_text(p, "□", size=15)
        evidence_row = table.rows[row_idx + 1]
        set_row_cant_split(evidence_row)
        merged = table.cell(row_idx + 1, 0).merge(table.cell(row_idx + 1, 2))
        set_cell_border(merged, color=GRAY, size="6")
        p = merged.paragraphs[0]
        set_para_spacing(p, after=0, line=1.3)
        paragraph_text(p, "Evidence: ______________________________________________", size=12.3)
        row_idx += 2


def add_matching(cell, lines):
    instruction = lines[0] if lines else ""
    add_para(cell, instruction, size=13.1, after=8)
    pairs = [line for line in lines[1:] if line and "Underline" not in line]
    table = cell.add_table(rows=len(pairs), cols=3)
    set_table_width(table, int((PAGE_WIDTH_IN - PAGE_MARGIN_X_IN * 2 - 0.6) * 1440), [2600, 1200, 3000])
    set_cell_margins(table, top=90, bottom=90, start=110, end=110)
    for r, line in enumerate(pairs):
        parts = re.split(r"\s{2,}", line)
        left = parts[0].strip() if parts else line.strip()
        right = parts[-1].strip() if len(parts) > 1 else ""
        for c in table.rows[r].cells:
            clear_cell_border(c)
        paragraph_text(table.cell(r, 0).paragraphs[0], left, size=13.2)
        mid = table.cell(r, 1).paragraphs[0]
        mid.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph_text(mid, "→", size=15, bold=True)
        paragraph_text(table.cell(r, 2).paragraphs[0], right, size=13.2)
    for line in lines:
        if "Underline" in line:
            add_para(cell, line, size=13.1, after=2, before=6)


def add_fact_card(cell, lines):
    add_para(cell, lines[0], size=13.1, after=8)
    table = cell.add_table(rows=4, cols=2)
    set_table_width(table, int((PAGE_WIDTH_IN - PAGE_MARGIN_X_IN * 2 - 0.45) * 1440), [4300, 4300])
    set_cell_margins(table, top=120, bottom=120, start=130, end=130)
    for row in table.rows:
        for c in row.cells:
            set_cell_border(c, color=BLACK, size="8")
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
    table.cell(0, 0).merge(table.cell(0, 1))
    p = table.cell(0, 0).paragraphs[0]
    paragraph_text(p, "Name: ______________________________", size=13.2, bold=True)
    table.cell(1, 0).merge(table.cell(2, 0))
    pic = table.cell(1, 0)
    set_cell_shading(pic, PALE_GRAY)
    pic.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph_text(pic.paragraphs[0], "Picture", size=13, bold=True)
    table.rows[1].height = Inches(1.15)
    table.rows[2].height = Inches(1.15)
    labels = ["Special feature:", "Warning:", "Interesting words:"]
    targets = [table.cell(1, 1), table.cell(2, 1), table.cell(3, 0)]
    table.cell(3, 0).merge(table.cell(3, 1))
    for label, target in zip(labels, targets):
        p = target.paragraphs[0]
        paragraph_text(p, label, size=12.8, bold=True)
        p2 = target.add_paragraph()
        set_para_spacing(p2, after=0, line=1.35)
        paragraph_text(p2, "____________________________________", size=12.8)


def create_speech_bubble(path):
    if Image is None:
        return None
    img = Image.new("RGB", (900, 320), "white")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((18, 18, 870, 245), radius=42, outline="black", width=5)
    draw.line((190, 245, 130, 305), fill="black", width=5)
    draw.line((250, 245, 130, 305), fill="black", width=5)
    img.save(path)
    return path


def add_speech_bubbles(cell, lines):
    for line in lines:
        if "____" not in line:
            add_para(cell, line, size=13.1, after=4)
    TMP.mkdir(exist_ok=True)
    bubble = create_speech_bubble(TMP / "speech_bubble.png")
    if not bubble:
        add_bordered_box(cell, 1.2)
        add_bordered_box(cell, 1.2)
        return
    table = cell.add_table(rows=2, cols=2)
    set_table_width(table, int((PAGE_WIDTH_IN - PAGE_MARGIN_X_IN * 2 - 0.4) * 1440))
    set_cell_margins(table, top=30, bottom=30, start=30, end=30)
    for i, label in enumerate(("Robot", "Astronaut")):
        c = table.cell(0, i)
        clear_cell_border(c)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph_text(p, label, size=12.5, bold=True)
    for i in range(2):
        c = table.cell(1, i)
        clear_cell_border(c)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(bubble), width=Inches(3.0))


def add_comic(cell, lines):
    for line in lines:
        if line not in ("Beginning", "Middle", "End") and not line.startswith("+") and not line.startswith("|"):
            add_para(cell, line, size=13.1, after=5)
    table = cell.add_table(rows=2, cols=3)
    set_table_width(table, int((PAGE_WIDTH_IN - PAGE_MARGIN_X_IN * 2 - 0.45) * 1440))
    set_cell_margins(table, top=80, bottom=80, start=80, end=80)
    for i, label in enumerate(("Beginning", "Middle", "End")):
        c = table.cell(0, i)
        set_cell_border(c, color=BLACK, size="8")
        set_cell_shading(c, SOFT_GRAY)
        paragraph_text(c.paragraphs[0], label, size=12.5, bold=True)
    table.rows[1].height = Inches(2.15)
    table.rows[1].height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
    for i in range(3):
        c = table.cell(1, i)
        set_cell_border(c, color=BLACK, size="10")
        paragraph_text(c.paragraphs[0], " ", size=1)


def add_standard_activity_body(cell, title, body):
    lines = clean_lines(body)
    if title in {"Evidence Hunt"}:
        add_evidence_activity(cell, lines)
    elif title == "True or False?":
        add_true_false(cell, lines)
    elif title == "Best Room":
        add_matching(cell, lines)
    elif title == "Fact Card":
        add_fact_card(cell, lines)
    elif title == "Speech Bubbles":
        add_speech_bubbles(cell, lines)
    elif title == "Comic Strip":
        add_comic(cell, lines)
    elif title in {"Draw and Label", "Cave Map"}:
        for line in lines:
            if "____" not in line and not line.startswith("+") and not line.startswith("|"):
                add_para(cell, line, size=13.1, after=4)
        add_open_space(cell, 2.3 if title == "Cave Map" else 2.0)
    elif title in {"Invent a Creature"}:
        for line in lines:
            if "____" in line:
                label = line.split(":")[0] + ":"
                add_writing_line(cell, label, "_______________________________")
            else:
                add_para(cell, line, size=13.1, after=5)
        add_open_space(cell, 0.7)
    else:
        for line in lines:
            if line.startswith("□"):
                add_checkbox_list(cell, [line])
            elif "____" in line:
                add_para(cell, line, size=13.1, after=10)
            else:
                add_para(cell, line, size=13.1, after=5)


def add_activity_card(doc, title, body):
    cell = start_activity_card(doc, title)
    add_standard_activity_body(cell, title, body)


def add_day(doc, day, index):
    if index > 0:
        doc.add_page_break()
    add_title(doc, day["title"])
    add_mission(doc, day["mission"])
    add_read_panel(doc, day["read"])
    add_spacer(doc, 8)
    add_section_heading(doc, "Activities", "🎯")
    for title, body in day["activities"]:
        add_activity_card(doc, title, body)


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Inches(PAGE_WIDTH_IN)
    section.page_height = Inches(PAGE_HEIGHT_IN)
    section.top_margin = Inches(PAGE_MARGIN_Y_IN)
    section.bottom_margin = Inches(PAGE_MARGIN_Y_IN)
    section.left_margin = Inches(PAGE_MARGIN_X_IN)
    section.right_margin = Inches(PAGE_MARGIN_X_IN)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = FONT
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.font.size = Pt(13.2)
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(4)


def main():
    doc = Document()
    configure_document(doc)
    for i in range(1, 8):
        add_day(doc, parse_day(ROOT / "week1" / f"day{i:02d}.md"), i - 1)
    OUT.parent.mkdir(exist_ok=True)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    sys.exit(main())
