from pathlib import Path
from io import BytesIO
import math

from PIL import Image, ImageDraw, ImageFont

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / ".report_build"
ASSETS = BUILD / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
OUTPUT = ROOT / "Robot_Navigation_Final_Report.docx"

NAVY = "17365D"
BLUE = "2E74B5"
DARK_BLUE = "1F4D78"
INK = "20242A"
MUTED = "5D6673"
LIGHT = "F2F4F7"
PALE_BLUE = "E8EEF5"
GREEN = "168A45"
RED = "B42318"
GOLD = "9A6700"
WHITE = "FFFFFF"
RULE = "D4DAE2"

PAGE_WIDTH_DXA = 12240
CONTENT_WIDTH_DXA = 9360
TABLE_INDENT_DXA = 120
CELL_MARGINS = {"top": 80, "bottom": 80, "start": 120, "end": 120}


def set_run_font(run, name="Calibri", size=11, color=INK, bold=None, italic=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for key, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn(f"w:{key}"))
        if node is None:
            node = OxmlElement(f"w:{key}")
            tcMar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcPr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_border(cell, color=RULE, size=6):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.first_child_found_in("w:tcBorders")
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = qn(f"w:{edge}")
        node = tcBorders.find(tag)
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tcBorders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), str(size))
        node.set(qn("w:color"), color)


def set_table_geometry(table, widths_dxa, indent_dxa=TABLE_INDENT_DXA):
    assert sum(widths_dxa) == CONTENT_WIDTH_DXA
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblW = tblPr.first_child_found_in("w:tblW")
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(CONTENT_WIDTH_DXA))
    tblW.set(qn("w:type"), "dxa")
    tblInd = tblPr.first_child_found_in("w:tblInd")
    if tblInd is None:
        tblInd = OxmlElement("w:tblInd")
        tblPr.append(tblInd)
    tblInd.set(qn("w:w"), str(indent_dxa))
    tblInd.set(qn("w:type"), "dxa")
    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths_dxa:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            tcW = cell._tc.get_or_add_tcPr().first_child_found_in("w:tcW")
            if tcW is None:
                tcW = OxmlElement("w:tcW")
                cell._tc.get_or_add_tcPr().append(tcW)
            tcW.set(qn("w:w"), str(widths_dxa[idx]))
            tcW.set(qn("w:type"), "dxa")
            set_cell_margins(cell, **CELL_MARGINS)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def format_cell_text(cell, size=9.5, color=INK, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    for p in cell.paragraphs:
        p.alignment = align
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        for r in p.runs:
            set_run_font(r, size=size, color=color, bold=bold)


def add_table(doc, headers, rows, widths_dxa, aligns=None, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        hdr.cells[i].text = str(h)
        set_cell_shading(hdr.cells[i], LIGHT)
        set_cell_border(hdr.cells[i])
        format_cell_text(hdr.cells[i], size=9, color=NAVY, bold=True,
                         align=(aligns[i] if aligns else WD_ALIGN_PARAGRAPH.LEFT))
    repeat_table_header(hdr)
    for row_data in rows:
        row = table.add_row()
        for i, value in enumerate(row_data):
            row.cells[i].text = str(value)
            set_cell_border(row.cells[i])
            format_cell_text(row.cells[i], size=font_size,
                             align=(aligns[i] if aligns else WD_ALIGN_PARAGRAPH.LEFT))
    set_table_geometry(table, widths_dxa)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_table_source(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    set_run_font(r, size=8.5, color=MUTED, italic=True)
    return p


def set_picture_alt(inline_shape, alt):
    docPr = inline_shape._inline.docPr
    docPr.set("descr", alt)
    docPr.set("title", alt)


def add_figure(doc, image_path, width_inches, caption, alt):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(4)
    shape = p.add_run().add_picture(str(image_path), width=Inches(width_inches))
    set_picture_alt(shape, alt)
    cap = doc.add_paragraph()
    cap.style = doc.styles["Caption"]
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(0)
    cap.paragraph_format.space_after = Pt(8)
    r = cap.add_run(caption)
    set_run_font(r, size=9, color=MUTED, italic=True)
    return shape


def add_body(doc, text, bold_lead=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.10
    if bold_lead and text.startswith(bold_lead):
        first = p.add_run(bold_lead)
        set_run_font(first, bold=True)
        rest = p.add_run(text[len(bold_lead):])
        set_run_font(rest)
    else:
        r = p.add_run(text)
        set_run_font(r)
    return p


def add_callout(doc, label, text, fill=PALE_BLUE, accent=NAVY):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    set_cell_border(cell, color=fill, size=0)
    set_cell_margins(cell, top=130, start=180, bottom=130, end=180)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(label.upper())
    set_run_font(r, size=9, color=accent, bold=True)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.05
    r2 = p2.add_run(text)
    set_run_font(r2, size=10.5, color=INK, bold=True)
    set_table_geometry(table, [CONTENT_WIDTH_DXA])
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)


def add_code_block(doc, lines):
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F7F8FA")
    set_cell_border(cell, color=RULE, size=6)
    set_cell_margins(cell, top=120, start=160, bottom=120, end=160)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    for i, line in enumerate(lines):
        if i:
            p.add_run().add_break()
        r = p.add_run(line)
        set_run_font(r, name="Consolas", size=8.8, color=INK)
    set_table_geometry(table, [CONTENT_WIDTH_DXA])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_page_number(paragraph):
    run = paragraph.add_run()
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = " PAGE "
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    set_run_font(run, size=9, color=MUTED)


def prepare_assets():
    # Final GIF frame: existing team artifact, not a newly simulated result.
    gif = Image.open(ROOT / "ppo_run.gif")
    gif.seek(gif.n_frames - 1)
    last = gif.convert("RGB")
    last.save(ASSETS / "ppo_last_frame.png")

    def font(size, bold=False):
        filename = "arialbd.ttf" if bold else "arial.ttf"
        path = Path("C:/Windows/Fonts") / filename
        try:
            return ImageFont.truetype(str(path), size=size)
        except OSError:
            return ImageFont.load_default()

    # Reproducible baseline chart measured from the current code in cadfs.
    img = Image.new("RGB", (1400, 660), "white")
    draw = ImageDraw.Draw(img)
    draw.text((700, 30), "Reproduced 200-episode baseline evaluation",
              font=font(36, True), fill="#17365D", anchor="ma")
    left, top, right, bottom = 150, 115, 1320, 520
    for k in range(6):
        y = bottom - (bottom - top) * k / 5
        draw.line((left, y, right, y), fill="#D4DAE2", width=2)
        draw.text((left - 20, y), f"{k/5:.1f}", font=font(21), fill="#5D6673", anchor="rm")
    draw.line((left, top, left, bottom), fill="#5D6673", width=3)
    draw.line((left, bottom, right, bottom), fill="#5D6673", width=3)
    groups = [(470, "Random", [0.000, 1.000, 0.000]),
              (1010, "Scripted", [0.995, 0.000, 0.005])]
    colors = ["#168A45", "#B42318", "#E49B0F"]
    names = ["Success", "Collision", "Freeze"]
    for center, label, vals in groups:
        for j, (value, color) in enumerate(zip(vals, colors)):
            x0 = center - 150 + j * 105
            x1 = x0 + 72
            y0 = bottom - value * (bottom - top)
            draw.rectangle((x0, y0, x1, bottom), fill=color)
            if value >= 0.95:
                label_y = top + 34
                label_color = "#FFFFFF"
            else:
                label_y = y0 - 12
                label_color = color
            draw.text(((x0+x1)/2, label_y), f"{value:.3f}",
                      font=font(19, True), fill=label_color, anchor="ms")
        draw.text((center-45, 555), label, font=font(25, True), fill="#20242A", anchor="ma")
    legend_x = 350
    for j, (name, color) in enumerate(zip(names, colors)):
        x = legend_x + j * 260
        draw.rectangle((x, 610, x+28, 632), fill=color)
        draw.text((x+40, 621), name, font=font(20), fill="#20242A", anchor="lm")
    img.save(ASSETS / "baseline_results.png")

    # Architecture overview derived from model.py and starter_p3.py.
    img = Image.new("RGB", (1800, 560), "white")
    draw = ImageDraw.Draw(img)
    draw.text((900, 34), "Final PPO inference path", font=font(38, True), fill="#17365D", anchor="ma")
    blocks = [
        (45, 175, 300, 370, "Observation", "3 × 7 × 7", "#F2F4F7"),
        (410, 125, 790, 420, "MinigridCustomCNN", "Conv 32 → Conv 64\nFC 128 → 64", "#E8EEF5"),
        (865, 125, 1225, 420, "PPO actor–critic", "Shared features\nseparate heads", "#F2F4F7"),
        (1310, 130, 1515, 300, "Action", "L / R / F", "#E9F6EE"),
        (1555, 325, 1760, 495, "Value", "V(s)", "#FFF4D8"),
    ]
    for x0, y0, x1, y1, title, detail, fill in blocks:
        draw.rounded_rectangle((x0, y0, x1, y1), radius=22, fill=fill, outline="#17365D", width=4)
        draw.text(((x0+x1)/2, y0+(y1-y0)*0.38), title, font=font(28, True), fill="#20242A", anchor="mm")
        detail_lines = detail.split("\n")
        dy = y0+(y1-y0)*0.68 - (len(detail_lines)-1)*18
        for line in detail_lines:
            draw.text(((x0+x1)/2, dy), line, font=font(24), fill="#20242A", anchor="mm")
            dy += 42
    def arrow(start, end):
        draw.line((*start, *end), fill="#2E74B5", width=8)
        ex, ey = end
        draw.polygon([(ex, ey), (ex-24, ey-15), (ex-24, ey+15)], fill="#2E74B5")
    arrow((345, 272), (405, 272))
    arrow((790, 272), (860, 272))
    arrow((1225, 225), (1305, 225))
    arrow((1225, 340), (1550, 390))
    img.save(ASSETS / "architecture_overview.png")


def configure_styles(doc):
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    heading_tokens = {
        "Heading 1": (16, BLUE, 16, 8),
        "Heading 2": (13, BLUE, 12, 6),
        "Heading 3": (12, DARK_BLUE, 8, 4),
    }
    for name, (size, color, before, after) in heading_tokens.items():
        style = styles[name]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    caption = styles["Caption"]
    caption.font.name = "Calibri"
    caption._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    caption._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    caption.font.size = Pt(9)
    caption.font.italic = True
    caption.font.color.rgb = RGBColor.from_string(MUTED)


def configure_section(section):
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)
    section.different_first_page_header_footer = True

    header = section.header
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("ROBOT NAVIGATION  |  TECHNICAL REPORT")
    set_run_font(r, size=8.5, color=MUTED, bold=True)

    footer = section.footer
    p = footer.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.add_run("Project 3 · Final team report")
    for r in p.runs:
        set_run_font(r, size=9, color=MUTED)
    p.add_run("\t")
    tabs = p.paragraph_format.tab_stops
    tabs.add_tab_stop(Inches(6.2))
    add_page_number(p)


def add_cover(doc):
    for _ in range(5):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(7)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(18)
    r = p.add_run("INDUSTRIAL ARTIFICIAL INTELLIGENCE · PROJECT 3")
    set_run_font(r, size=10.5, color=BLUE, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("Reinforcement Learning for\nObstacle Avoidance and Path Planning")
    set_run_font(r, size=28, color=NAVY, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(28)
    r = p.add_run("A MiniGrid study using PPO and the final MinigridCustomCNN feature extractor")
    set_run_font(r, size=13.5, color=MUTED, italic=True)

    add_figure(doc, ROOT / "Figure_1.png", 4.55,
               "Representative PPO navigation snapshot supplied with the final project.",
               "MiniGrid navigation plot with walls, moving obstacles, goal, start, path and PPO agent")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(15)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("FINAL TEAM REPORT")
    set_run_font(r, size=11, color=NAVY, bold=True)
def build_report():
    prepare_assets()
    doc = Document()
    configure_styles(doc)
    configure_section(doc.sections[0])
    doc.core_properties.title = "Robot Obstacle Avoidance and Path Planning — Final Team Report"
    doc.core_properties.subject = "MiniGrid PPO navigation with MinigridCustomCNN"
    doc.core_properties.author = "Project 3 Team"
    doc.core_properties.keywords = "PPO, MiniGrid, obstacle avoidance, path planning, MinigridCustomCNN"

    add_cover(doc)

    doc.add_heading("Executive Summary", level=1)
    add_callout(doc, "Final architecture decision",
                "The team’s final PPO result uses MinigridCustomCNN. EnhancedMinigridCNN128d was explored as an alternative, but it was not the final selected model because the team observed better task performance with MinigridCustomCNN.")
    add_body(doc, "This project develops and evaluates robot navigation policies in MiniGrid-Dynamic-Obstacles-6x6-v0. The simulated agent observes a local symbolic grid and chooses one of three direct actions: turn left, turn right, or move forward. The work combines a transparent scripted controller, a reproducible evaluation harness, optional reward shaping, and PPO with a custom convolutional feature extractor.")
    add_body(doc, "All six required implementation tasks pass in the cadfs environment, and the dependency verification script reports PASS. A fresh 200-episode evaluation of the current code gives the random policy 0.0% success and 100.0% collision, while the scripted controller reaches 99.5% success with 0.0% collision and 0.5% freeze. The supplied PPO trajectory figure and animation provide qualitative evidence for the final learned policy. The exact trained checkpoint and a saved numerical PPO evaluation table are not present in the current Project_Final folder, so this report does not invent a quantitative PPO rate.")
    add_body(doc, "The main engineering conclusion is that representation choice matters: the final 64-dimensional MinigridCustomCNN pipeline performed better for the team than the attempted 128-dimensional residual alternative. The evidence package also shows why learned-policy claims must be separated from baseline measurements and from reward-shaping signals.")

    doc.add_heading("1. Problem Definition and Engineering Objectives", level=1)
    add_body(doc, "The scenario is a warehouse robot moving through a small room containing walls, a goal, and moving obstacles. Although the map is only 6×6, the task remains sequential and partially observed: the agent sees a 7×7×3 symbolic observation from its current viewpoint rather than a guaranteed global route. Each cell encodes object identity, colour, and state.")
    add_body(doc, "A useful controller must satisfy three distinct objectives. It should reach the goal, avoid collisions, and avoid freezing until the episode time limit. These outcomes are deliberately classified separately because a robot that never crashes but never arrives still blocks the operational process.")
    add_table(doc,
              ["Objective", "Operational interpretation", "Metric"],
              [
                  ("Success", "The agent reaches the goal before termination.", "success rate"),
                  ("Collision safety", "The episode terminates without a positive goal reward.", "collision rate"),
                  ("Liveness", "The agent does not wander or stall until truncation.", "freeze rate"),
                  ("Efficiency", "The agent completes successful navigation using fewer actions.", "mean episode length"),
              ],
              [1800, 4860, 2700],
              aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER])
    add_table_source(doc, "Source: outcome logic and evaluation harness in starter_p3.py.")

    doc.add_heading("2. System Framework and Online Data Generation", level=1)
    add_figure(doc, ASSETS / "architecture_overview.png", 6.45,
               "Figure 1. Final inference framework based on the project code.",
               "Flow diagram from MiniGrid observation through MinigridCustomCNN and PPO actor critic heads to action and state value")
    add_body(doc, "There is no offline dataset. Training data are generated online by interacting with MiniGrid. At each environment step the policy receives an observation, samples or selects an action, obtains a reward and termination signal, and observes the next state. PPO stores these transitions in a rollout buffer and then updates the shared actor–critic network.")
    add_body(doc, "The ImgObsWrapper converts the environment’s dictionary observation into a numeric image-like tensor. Stable-Baselines3 automatically transposes the 7×7×3 array into channel-first form, 3×7×7, for the convolutional policy. The action space contains three actions: left, right, and forward.")

    doc.add_heading("3. Core Implementation", level=1)
    doc.add_heading("3.1 Completed project tasks", level=2)
    add_table(doc,
              ["Task", "Implementation", "Verification"],
              [
                  ("1", "Create and wrap the MiniGrid environment.", "PASS"),
                  ("2", "Read the object code directly ahead of the agent.", "PASS"),
                  ("3", "Implement the clear-forward / blocked-turn controller.", "PASS"),
                  ("4", "Classify success, collision, and freeze.", "PASS"),
                  ("5", "Convert outcome counts into comparable rates.", "PASS"),
                  ("6", "Compute Manhattan distance to the goal.", "PASS"),
              ],
              [900, 6660, 1800],
              aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER])
    add_table_source(doc, "Reproduced with: cadfs Python 3.10.20, starter_p3.py --check, 20 August 2026.")

    doc.add_heading("3.2 Scripted baseline", level=2)
    add_body(doc, "The scripted controller is intentionally simple. It moves forward when the cell ahead is empty or contains the goal; otherwise it turns left. This controller is not used inside PPO. It provides a strong, transparent baseline that reveals whether learning adds efficiency or merely reproduces a three-line rule.")
    add_callout(doc, "Baseline lesson",
                "A high learned-policy success rate is not meaningful by itself. It must be interpreted against the scripted controller’s safety, liveness, and episode length.", fill="FFF4D8", accent=GOLD)

    doc.add_heading("4. Reward Design", level=1)
    add_body(doc, "The code supports both the raw MiniGrid reward and an optional shaped-reward wrapper. The wrapper subtracts 0.01 on every step and adds 0.05 times the reduction in Manhattan distance to the goal. A step that moves closer therefore receives a positive progress term; a step that moves farther away receives a negative term.")
    add_table(doc,
              ["Reward component", "Implementation", "Human concern encoded"],
              [
                  ("Environment reward", "The original goal reward from MiniGrid.", "Reach the correct destination."),
                  ("Step penalty", "−0.01 for every transition.", "Avoid wasting time, oscillation, and aisle blocking."),
                  ("Distance progress", "+0.05 × (previous distance − current distance).", "Prefer movement that reduces remaining route distance."),
              ],
              [2100, 3300, 3960])
    add_table_source(doc, "Source: RewardShapingWrapper in starter_p3.py.")
    add_body(doc, "Reward shaping is a training aid, not an evaluation metric. Honest policy comparison should still report outcomes under the raw environment definition. The current folder does not record the exact command used to produce the supplied PPO animation, so this report describes both supported modes without asserting an unrecorded training flag.")

    doc.add_heading("5. PPO Training Configuration", level=1)
    add_body(doc, "The implementation uses Stable-Baselines3 PPO with one policy shared across eight parallel environments. Each environment contributes 256 transitions per rollout, producing 2,048 transitions before an update phase. With batch_size=256 there are eight mini-batches per epoch. Stable-Baselines3 2.9.0 uses ten PPO epochs by default, so one rollout produces 80 mini-batch optimizer updates.")
    add_table(doc,
              ["Parameter", "Value", "Interpretation"],
              [
                  ("Policy", "CnnPolicy", "Convolutional features with actor and critic heads."),
                  ("Parallel environments", "8", "Eight independent trajectories share one policy."),
                  ("n_steps", "256", "Transitions collected per environment per rollout."),
                  ("Rollout size", "2,048", "8 environments × 256 steps."),
                  ("batch_size", "256", "Eight mini-batches per epoch."),
                  ("n_epochs", "10 (SB3 default)", "Eighty optimizer mini-batch updates per rollout."),
                  ("learning_rate", "3 × 10⁻⁴", "Fixed PPO optimizer learning rate."),
                  ("entropy coefficient", "0.01", "Maintains exploration pressure."),
                  ("training seed", "0", "Controls reproducibility of training initialization."),
                  ("requested timesteps", "1,000,000", "Default training budget in train()."),
              ],
              [2500, 1800, 5060], font_size=9.1)
    add_table_source(doc, "Source: train() in starter_p3.py and Stable-Baselines3 2.9.0 defaults.")

    doc.add_heading("6. CNN Architecture Decision", level=1)
    doc.add_heading("6.1 Final model: MinigridCustomCNN", level=2)
    add_body(doc, "MinigridCustomCNN is the final feature extractor used for the team’s reported result. It applies two 2×2 convolutions with 32 and 64 output channels, BatchNorm and ReLU after each convolution, then flattens the feature map. A 5,184-to-128 fully connected layer, ReLU, dropout with p=0.2, and a 128-to-64 projection produce the final latent feature vector.")
    add_body(doc, "The feature extractor contains 680,800 trainable parameters for a 3×7×7 input. Most parameters lie in the first fully connected layer after flattening. The 64-dimensional output is then processed by the default Stable-Baselines3 actor and critic multilayer perceptrons.")

    doc.add_heading("6.2 Alternative tried: EnhancedMinigridCNN128d", level=2)
    add_body(doc, "EnhancedMinigridCNN128d uses three convolutional stages, GroupNorm, LeakyReLU, a residual shortcut, and a 128-dimensional feature vector. Its feature extractor contains 216,832 trainable parameters. When selected, the project also enlarges the actor and critic networks to [128, 128, 64].")
    add_table(doc,
              ["Feature", "MinigridCustomCNN — final", "EnhancedMinigridCNN128d — alternative"],
              [
                  ("Convolution stack", "32 → 64 channels; 2×2 kernels", "8 → 16 → 32 channels; 3×3 kernels"),
                  ("Normalization", "BatchNorm2d", "GroupNorm"),
                  ("Activation", "ReLU", "LeakyReLU(0.1)"),
                  ("Residual path", "No", "16-to-32 channel shortcut"),
                  ("Latent size", "64", "128"),
                  ("Feature-extractor parameters", "680,800", "216,832"),
                  ("Selection status", "Final team model", "Explored, not final"),
                  ("Observed outcome", "Better final task performance", "Inferior to CustomCNN in team experiments"),
              ],
              [1800, 3780, 3780], font_size=8.8)
    add_table_source(doc, "Architecture source: model.py. Selection and relative performance: team-provided final-model note.")
    add_callout(doc, "Interpretation",
                "The better result does not come from a larger latent dimension: the 128-dimensional alternative was not the winner. For this small symbolic observation, the final 64-dimensional CustomCNN provided the more effective representation in the team’s experiments.")

    doc.add_heading("7. Evaluation Methodology and Results", level=1)
    add_body(doc, "The evaluation harness resets the environment with a deterministic held-out seed sequence, runs each episode until termination or truncation, classifies the outcome, and records episode length and cumulative raw reward. For the reproduced baseline run, seeds 1,000,000 through 1,000,199 were used.")
    add_figure(doc, ASSETS / "baseline_results.png", 6.3,
               "Figure 2. Reproduced baseline outcome rates over 200 episodes.",
               "Grouped bar chart comparing random and scripted success collision and freeze rates")
    add_table(doc,
              ["Policy", "Success", "Collision", "Freeze", "Mean steps", "Mean reward"],
              [
                  ("Random", "0.000", "1.000", "0.000", "7.4", "−1.000"),
                  ("Scripted", "0.995", "0.000", "0.005", "36.2", "0.773"),
                  ("PPO + MinigridCustomCNN", "Not preserved", "Not preserved", "Not preserved", "Not preserved", "Qualitative artifact only"),
              ],
              [2100, 1200, 1320, 1100, 1450, 2190],
              aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                      WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
              font_size=8.8)
    add_table_source(doc, "Random/scripted results reproduced from the current code in cadfs on 20 August 2026. PPO metrics are not inferred because ppo_starter.zip and a saved results table are absent from Project_Final.")

    doc.add_heading("7.1 Qualitative PPO trajectory evidence", level=2)
    add_figure(doc, ROOT / "Figure_1.png", 5.2,
               "Figure 3. Supplied PPO trajectory snapshot for seed 1,000,000.",
               "PPO path approaching the goal while moving obstacles occupy other cells")
    add_body(doc, "The supplied snapshot shows a path from the start toward the goal while avoiding the current positions of dynamic obstacles. It is useful for explaining what the policy does spatially, but one episode cannot establish a success rate or safety guarantee.")
    add_figure(doc, ASSETS / "ppo_last_frame.png", 4.7,
               "Figure 4. Final frame extracted from the supplied ppo_run.gif artifact.",
               "Final frame of the supplied PPO MiniGrid animation")

    doc.add_heading("8. Training Diagnostics", level=1)
    add_body(doc, "LossPlotCallback records total loss, policy-gradient loss, and value loss at rollout boundaries. At training end it saves a 300 dpi plot. These curves are diagnostic rather than final performance measures: a stable loss curve can coexist with a policy that collides, freezes, or exploits shaped reward.")
    add_table(doc,
              ["Diagnostic", "What it reflects", "How to use it"],
              [
                  ("Total loss", "Combined PPO optimization objective.", "Check for gross instability or divergence."),
                  ("Policy-gradient loss", "Direction and magnitude of actor updates.", "Interpret with entropy and held-out outcomes."),
                  ("Value loss", "Critic prediction error for expected return.", "Use to diagnose an inaccurate baseline, not navigation quality by itself."),
                  ("Episode outcomes", "Success, collision, and freeze on held-out seeds.", "Primary evidence for deployment-oriented conclusions."),
              ],
              [2100, 3420, 3840])
    add_table_source(doc, "Source: LossPlotCallback in loss_ploter.py and evaluate() in starter_p3.py.")
    add_body(doc, "The current folder does not include the generated loss_curve.png or the numeric training log. Therefore, the report documents the implemented analysis mechanism but does not fabricate a loss history.")

    doc.add_heading("9. Findings, Limitations, and Safety", level=1)
    add_body(doc, "The random policy establishes the difficulty of uninformed action selection: every reproduced episode ends in collision. The scripted controller is already extremely safe and successful, but it is relatively slow. This is the correct baseline against which PPO should be judged.")
    add_body(doc, "The final network-selection finding is that MinigridCustomCNN outperformed EnhancedMinigridCNN128d for the team’s final result. This demonstrates that a more elaborate residual architecture and a wider feature vector do not automatically improve reinforcement-learning performance on a small symbolic grid.")
    add_body(doc, "Several limitations remain. The final PPO checkpoint, quantitative evaluation table, training log, and loss plot are absent from the current folder. As a result, the numerical baseline results are reproducible, while the final PPO evidence is qualitative. The project also does not implement an independent action shield: collision avoidance depends on the learned or scripted policy itself. For a safety-critical warehouse system, a verified veto layer should reject forward motion into an occupied cell and log its intervention rate.")
    add_callout(doc, "Deployment boundary",
                "The current result is a simulation study. It is not evidence that the policy is safe on a physical robot, in a larger room, under sensor noise, or with unfamiliar obstacle density.", fill="FDECEC", accent=RED)

    doc.add_heading("10. Reproducibility Guide", level=1)
    add_body(doc, "The project is designed to run from the Project_Final folder. The following commands match the implemented entry points. The cadfs environment was used for the checks reported in this document.")
    add_code_block(doc, [
        "/home/wpy/programs/anaconda3/bin/conda run -n cadfs python verify.py",
        "/home/wpy/programs/anaconda3/bin/conda run -n cadfs python starter_p3.py --check",
        "/home/wpy/programs/anaconda3/bin/conda run -n cadfs python starter_p3.py --train --shaped_reward",
        "/home/wpy/programs/anaconda3/bin/conda run -n cadfs python starter_p3.py --run --episodes 200",
    ])
    add_body(doc, "Do not add --enhanced_cnn when reproducing the final team architecture. Without that flag, train() selects MinigridCustomCNN with a 64-dimensional feature output. After training, the expected checkpoint is ppo_starter.zip; --run evaluates the learned policy and regenerates ppo_run.gif.")

    doc.add_heading("10.1 Current folder roles", level=2)
    add_table(doc,
              ["File", "Role"],
              [
                  ("starter_p3.py", "Environment, tasks, baselines, reward shaping, PPO training, evaluation, and animation."),
                  ("model.py", "MinigridCustomCNN and EnhancedMinigridCNN128d feature extractors."),
                  ("loss_ploter.py", "Training callback that records and plots PPO losses."),
                  ("verify.py", "Dependency verification."),
                  ("README.md", "Architecture flow diagram for the final CustomCNN pipeline."),
                  ("Figure_1.png", "Representative PPO navigation snapshot."),
                  ("ppo_run.gif", "Supplied PPO navigation animation."),
                  ("pyproject.toml", "Python version and dependency specification."),
              ],
              [2350, 7010], font_size=9.2)
    add_table_source(doc, "Source: current Project_Final folder contents.")

    doc.add_heading("11. Conclusion", level=1)
    add_body(doc, "The project implements a complete MiniGrid obstacle-avoidance workflow: online data generation, transparent baselines, outcome-aware evaluation, optional reward shaping, PPO training, custom visual feature extraction, and trajectory visualization. The six required tasks and the software environment are reproducibly complete.")
    add_body(doc, "The final architecture decision is unambiguous: the team’s final result uses MinigridCustomCNN, not EnhancedMinigridCNN128d. The CustomCNN’s 64-dimensional representation, BatchNorm-ReLU convolution stack, and fully connected projection produced the better practical result in the team’s experiments. The next evidence priority is to preserve the final ppo_starter.zip, loss curve, training metadata, and held-out 200-episode PPO results alongside the code so that the headline improvement can be independently reproduced.")

    doc.add_page_break()
    doc.add_heading("Appendix A. Presentation-Ready Technical Summary", level=1)
    add_table(doc,
              ["Question", "Evidence-based answer"],
              [
                  ("Where does the data come from?", "The simulation generates transitions online; there is no downloaded dataset."),
                  ("What does the agent observe?", "A symbolic 7×7×3 local grid, transposed to 3×7×7 for the CNN."),
                  ("What actions can PPO choose?", "Turn left, turn right, or move forward."),
                  ("Which CNN is final?", "MinigridCustomCNN with a 64-dimensional feature vector."),
                  ("Was EnhancedMinigridCNN128d used finally?", "No. It was an alternative experiment; CustomCNN produced the better final result."),
                  ("How is PPO trained?", "Eight environments collect 2,048 transitions per rollout, followed by 80 mini-batch updates under SB3 defaults."),
                  ("What are the reproducible baselines?", "Random: 0% success, 100% collision, 7.4 steps. Scripted: 99.5% success, 0% collision, 0.5% freeze, 36.2 steps."),
                  ("What evidence is still missing?", "The final PPO checkpoint, saved evaluation table, and loss curve are not included in the folder."),
              ],
              [3300, 6060], font_size=9.2)
    add_table_source(doc, "Prepared directly from the final code, reproduced checks, team architecture note, and supplied visual artifacts.")

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build_report()
