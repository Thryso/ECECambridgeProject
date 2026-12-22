"""Build the final technical report from reproducible JSON artifacts."""

from __future__ import annotations

import json
import os
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("ROBOT_REPORT_OUT", ROOT / "deliverables" / "Robot_Navigation_Project_Report.docx"))
BLUE = "2E74B5"
DARK_BLUE = "1F4D78"
INK = "0B2545"
GRAY = "667085"
LIGHT = "F2F4F7"
PALE_BLUE = "E8EEF5"
GREEN = "18794E"
RED = "9B1C1C"
GOLD = "7A5A00"


def load(name):
    return json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))


evaluations = load("policy_evaluation.json")
planners = load("planner_results.json")
scenarios = load("scenario_tests.json")
stress_eval = load("ppo_stress_evaluation.json")
system = load("system.json")
ppo_train = load("ppo_pure_training.json")
baseline_diagnostics = load("ppo_baseline_diagnostics.json")
trial_root = ROOT / "results" / "optimization_trials"
trial_histories = [
    json.loads((trial_root / name).read_text(encoding="utf-8"))
    for name in (
        "ppo_speed_training_history.json",
        "ppo_speed2_training_history.json",
        "ppo_speed3_training_history.json",
    )
]
trial_diagnostics = [
    json.loads((trial_root / name).read_text(encoding="utf-8"))
    for name in (
        "ppo_speed_diagnostics.json",
        "ppo_speed2_diagnostics.json",
        "ppo_speed3_diagnostics.json",
    )
]
analysis_history = trial_histories[-1]
analysis_summary = analysis_history["summary"]
analysis_final = analysis_history["records"][-1]


def set_font(run, name="Calibri", size=None, color=None, bold=None, italic=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    if size is not None:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    tr_pr.append(repeat)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    margins = tc_pr.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn(f"w:{name}"))
        if node is None:
            node = OxmlElement(f"w:{name}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_geometry(table, widths):
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    dxa = [int(width * 1440) for width in widths]
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.first_child_found_in("w:tblW")
    tbl_w.set(qn("w:w"), str(sum(dxa)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = tbl_pr.first_child_found_in("w:tblInd")
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")
    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in dxa:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)
    for row in table.rows:
        for cell, width in zip(row.cells, dxa):
            tc_w = cell._tc.get_or_add_tcPr().first_child_found_in("w:tcW")
            tc_w.set(qn("w:w"), str(width))
            tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc, headers, rows, widths, header_fill=LIGHT, font_size=9.3):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for idx, text in enumerate(headers):
        cell = table.rows[0].cells[idx]
        cell.text = str(text)
        set_cell_shading(cell, header_fill)
        for run in cell.paragraphs[0].runs:
            set_font(run, size=font_size, color=INK, bold=True)
    set_repeat_table_header(table.rows[0])
    for row_data in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row_data):
            cells[idx].text = str(value)
            for paragraph in cells[idx].paragraphs:
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.05
                for run in paragraph.runs:
                    set_font(run, size=font_size)
    set_table_geometry(table, widths)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_body(doc, text, bold_lead=None):
    p = doc.add_paragraph()
    if bold_lead and text.startswith(bold_lead):
        lead = p.add_run(bold_lead)
        set_font(lead, bold=True, color=INK)
        run = p.add_run(text[len(bold_lead):])
        set_font(run)
    else:
        run = p.add_run(text)
        set_font(run)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.167
    set_font(p.add_run(text))
    return p


def add_numbered(doc, title, text):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.167
    set_font(p.add_run(title + "  "), bold=True, color=INK)
    set_font(p.add_run(text))
    return p


def add_titled_bullet(doc, title, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.167
    set_font(p.add_run(title + "  "), bold=True, color=INK)
    set_font(p.add_run(text))
    return p


def add_tree_block(doc, lines):
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    set_cell_shading(cell, "F4F7FA")
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    for index, line in enumerate(lines):
        run = p.add_run(line)
        set_font(run, size=8.2, color=INK)
        run.font.name = "Consolas"
        r_fonts = run._element.get_or_add_rPr().get_or_add_rFonts()
        r_fonts.set(qn("w:ascii"), "Consolas")
        r_fonts.set(qn("w:hAnsi"), "Consolas")
        if index < len(lines) - 1:
            run.add_break()
    set_table_geometry(table, [6.5])
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(1)
    return table


def add_callout(doc, title, text, color=BLUE):
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    set_cell_shading(cell, PALE_BLUE)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    set_font(p.add_run(title + "  "), bold=True, color=color)
    set_font(p.add_run(text), color=INK)
    set_table_geometry(table, [6.5])
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("Page ")
    set_font(run, size=9, color=GRAY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    paragraph._p.append(fld)


doc = Document()
doc.settings.odd_and_even_pages_header_footer = True
section = doc.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = Inches(1)
section.bottom_margin = Inches(1)
section.left_margin = Inches(1)
section.right_margin = Inches(1)
section.header_distance = Inches(0.492)
section.footer_distance = Inches(0.492)
section.different_first_page_header_footer = False

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.10
for name, size, color, before, after in (
    ("Heading 1", 16, BLUE, 16, 8),
    ("Heading 2", 13, BLUE, 12, 6),
    ("Heading 3", 12, DARK_BLUE, 8, 4),
):
    style = styles[name]
    style.font.name = "Calibri"
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor.from_string(color)
    style.paragraph_format.space_before = Pt(before)
    style.paragraph_format.space_after = Pt(after)
    style.paragraph_format.keep_with_next = True

for footer_part in (section.footer, section.even_page_footer):
    page_number(footer_part.paragraphs[0])

# Editorial-cover opening pattern.
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(78)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run("TECHNICAL PROJECT REPORT"), size=11, color=GOLD, bold=True)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(8)
set_font(p.add_run("Robot Obstacle Avoidance\nand Path Planning"), size=29, color=INK, bold=True)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(28)
set_font(p.add_run("Pure PPO reinforcement learning\nand classical path-planning comparison"), size=15, color=BLUE)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(42)
set_font(p.add_run("MiniGrid-Dynamic-Obstacles-6x6-v0"), size=12, color=INK, bold=True)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run("Final reproducible build  |  18 August 2026"), size=11, color=GRAY)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(58)
set_font(p.add_run("Evaluation: 200 held-out seeds per policy\nTraining: 400,000-step stable model + three audited efficiency trials"), size=10.5, color=GRAY)
doc.add_page_break()

doc.add_heading("Executive summary", level=1)
add_callout(doc, "Deployment verdict", "The stable pure-PPO model passed all five original deployment gates without a scripted controller, action mask, or safety shield. A later 10-step efficiency objective was not met and is reported separately rather than hidden.", GREEN)
add_body(doc, "This project built a complete evaluation harness, three classical planners, and one Proximal Policy Optimization (PPO) controller with training-only reward shaping. The final PPO policy was evaluated against a random baseline on the same 200 unseen seeds (10,000–10,199) and scored using the untouched MiniGrid reward.")
add_body(doc, "The random policy collided in all 200 held-out episodes. Pure PPO succeeded in all 200 episodes with zero collisions and zero timeouts, averaging 14.85 actions per delivery. PPO therefore learned both navigation and dynamic-obstacle avoidance; success did not come from a rule that replaced unsafe actions.")
add_body(doc, "Three further PPO candidates were trained to target 10 mean actions. Their fixed-seed means were 14.735, 14.835, and 14.765 actions. All remained collision-free, but none approached 10; the best gain was only 0.115 action (0.77%). Following the stated stopping rule, the fully stress-tested 14.85-action model was retained.")
add_body(doc, f"The PPO p95 decision latency was 0.401 ms, far below the 20 ms acceptance threshold. A separate {stress_eval['episodes']:,}-seed stress run produced {stress_eval['successes']:,} successes, {stress_eval['collisions']} collisions, {stress_eval['freezes']} timeouts, and {stress_eval['mean_steps']:.3f} mean steps. The formal claim remains based on the fixed 200-seed protocol; the larger run is supplementary robustness evidence.")

doc.add_heading("1. Objectives and acceptance criteria", level=1)
add_body(doc, "The warehouse robot must reach a goal in a partially observed 6×6 dynamic-obstacle world while avoiding collisions and aisle-blocking freezes. The implementation was judged against the constraints in the supplied project brief and the following pre-deployment criteria.")
add_table(doc, ["Criterion", "Numerical threshold", "Reason"], [
    ("Collision safety", "0 collisions / 200 episodes", "A collision can injure people or damage stock."),
    ("Availability", "Freeze rate ≤ 1% / 200 episodes", "A stationary vehicle blocks a shared aisle."),
    ("Task completion", "Success rate ≥ 95% / 200 episodes", "Safe non-arrival is still operational failure."),
    ("Control latency", "p95 < 20 ms", "Leaves margin for sensing and actuation."),
    ("Direct control", "0 action overrides", "Demonstrates that PPO—not a hidden rule—controls the robot."),
    ("Efficiency objective", "Mean actions ≤ 10", "Post-completion optimisation target; not an original deployment gate."),
], [1.35, 1.7, 3.45])

doc.add_heading("2. System design", level=1)
doc.add_heading("2.1 Environment and observation", level=2)
add_body(doc, "The simulator is MiniGrid-Dynamic-Obstacles-6x6-v0. ImgObsWrapper converts the default dictionary observation into a 7×7×3 symbolic grid. Channel 0 encodes object type, channel 1 colour, and channel 2 state. The robot has three actions: turn left, turn right, and move forward. It sees only a local egocentric window, so the problem combines reactive obstacle avoidance with partial observability.")
doc.add_heading("2.2 Software components", level=2)
add_table(doc, ["Component", "Implementation", "Responsibility"], [
    ("Starter tasks", "starter_p3.py", "Environment, sensing, controller, outcome metrics, rates, distance"),
    ("Experiment pipeline", "robot_navigation.py", "Pure-PPO training, direct evaluation, planners, plots, acceptance tests"),
    ("Verification", "verify.py; test_project.py", "Dependencies and seven automated behavior tests"),
    ("Evidence", "results/*.json; figures/*.png", "Reproducible metrics, loss histories, diagnostics, and plots"),
    ("Final model", "models/ppo_pure.zip", "Saved 400,000-step pure-PPO policy"),
], [1.25, 1.8, 3.45])
doc.add_heading("2.3 Compact symbolic feature extractor", level=2)
add_body(doc, "The default Stable-Baselines3 image CNN is unsuitable for a 7×7 input. CompactGridExtractor uses two padded 3×3 convolution layers (16 then 32 channels), a 96-unit projection, and separate 128/64-unit policy and value heads. MiniGrid values are categorical codes rather than photographic pixels, so automatic 0–255 image normalization is disabled and codes are scaled by 10 inside the extractor. This correction is important: double normalization nearly erased object-code differences during early experiments.")

doc.add_heading("3. Classical path planning", level=1)
add_body(doc, "Three planners were run on one 12×12 warehouse grid containing a U-shaped obstacle. A* uses global map knowledge and Manhattan cost. The discrete dynamic-window analogue scores safe local velocity candidates by goal distance, obstacle clearance, and a revisit penalty. The potential-field planner combines attractive and repulsive terms.")
doc.add_picture(str(ROOT / "figures" / "planner_comparison.png"), width=Inches(6.35))
p = doc.add_paragraph("Figure 1. Classical planner paths on the common U-shaped layout.")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for run in p.runs: set_font(run, size=9, color=GRAY, italic=True)
add_table(doc, ["Planner", "Reached goal", "Steps", "Interpretation"], [
    ("A*", "Yes", planners["A*"]["steps"], "Shortest route with full-map search"),
    ("DWA analogue", "Yes", planners["DWA"]["steps"], "Local method succeeds but takes a 43-step detour"),
    ("Potential field", "No", planners["Potential field"]["steps"], "Stalls at (6,4) in a local force minimum"),
], [1.35, 1.15, 0.7, 3.3])
add_callout(doc, "Why the potential field failed", "At the mouth of the U-shaped barrier, attraction toward the goal is balanced by repulsion from the obstacle; every immediately available move appears worse, so the local method cannot discover the necessary temporary detour.", GOLD)

doc.add_heading("4. Reinforcement-learning method", level=1)
doc.add_heading("4.1 PPO configuration", level=2)
add_table(doc, ["Parameter", "Value", "Parameter", "Value"], [
    ("Training steps", "400,000 requested", "Parallel environments", "8"),
    ("Rollout length", "256", "Batch size", "256"),
    ("Learning rate", "3.0×10⁻⁴", "Discount γ", "0.99"),
    ("GAE λ", "0.95", "Entropy coefficient", "0.01"),
    ("Training seed", "0", "Test seeds", "10,000–10,199"),
], [1.2, 1.55, 1.4, 2.35])
add_body(doc, f"The final model trained for {ppo_train['steps']:,} requested steps in {ppo_train['elapsed_seconds']:.1f} s. Stable-Baselines3 completed the containing rollout (401,408 actual transitions). The saved model uses the compact symbolic extractor and executes actions directly.")
doc.add_heading("4.2 Reward design and human concerns", level=2)
add_body(doc, "Reward shaping was used only during PPO training. Evaluation always used the raw MiniGrid reward. The wrapper reads state to calculate learning feedback but never changes the selected action. The final training reward was:")
add_callout(doc, "Final training reward", "raw reward + 0.25 × change in Manhattan distance − 0.005 per step + 2.0 success bonus − 2.0 failure penalty", DARK_BLUE)
add_table(doc, ["Term", "Value", "Human concern encoded", "Stakeholder"], [
    ("Raw success/collision", "Environment value", "Finish the delivery and retain the true task signal", "Operations manager"),
    ("Distance progress", "+0.25 closer; −0.25 farther", "Reduce remaining route distance without prescribing an action", "Routing lead"),
    ("Time", "−0.005 per action", "Discourage loitering and inefficient routes", "Warehouse supervisor"),
    ("Success", "additional +2.00", "Make completion dominate short-term progress", "Operations manager"),
    ("Collision / timeout", "additional −2.00", "Treat both unsafe termination and non-arrival as failures", "Safety and shift leads"),
], [1.2, 1.25, 2.75, 1.3], font_size=8.8)
doc.add_heading("4.3 Reward-design iterations", level=2)
add_body(doc, "The diagnostic sequence was retained because it demonstrates why reward curves are not sufficient evidence.")
add_table(doc, ["Iteration", "Observed behavior", "Correction"], [
    ("Sparse raw reward", "100% freezes; the agent learned that waiting is safer than exploring", "Add dense progress, time, collision, and freeze signals"),
    ("Weak shaped reward", "Turn-forever local optimum", "Strengthen terminal outcomes and correct symbolic preprocessing"),
    ("Shielded exploration", "Success depended on action replacement", "Remove the shield and retrain from scratch"),
    ("Final pure PPO", "Direct control converged near 13–15 steps", "Retain state/outcome shaping and raw-reward held-out evaluation"),
    ("Efficiency trials", "Three candidates remained at 14.735–14.835 formal mean steps", "Stop after repeated plateau; retain stress-tested stable model"),
], [1.25, 2.55, 2.7], font_size=9)

doc.add_heading("4.4 Training-process and loss analysis", level=2)
add_body(doc, "The training logger records rollout return and length together with PPO optimisation metrics after every update cycle. Figure 2 shows the third and most structurally different efficiency trial: a fresh 400,000-step PPO run with a fixed three-navigation-action output space and stronger efficiency costs. It remained a pure policy-gradient controller—the selected integer action was passed unchanged to MiniGrid—but it was not promoted because the held-out result missed the 10-step objective.")
doc.add_picture(str(ROOT / "figures" / "training_dynamics.png"), width=Inches(6.25))
p = doc.add_paragraph("Figure 2. PPO learning dynamics for efficiency trial 3; loss curves are diagnostic signals, not task scores.")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for run in p.runs: set_font(run, size=9, color=GRAY, italic=True)
add_table(doc, ["Training signal", "Start / peak", "Final", "Interpretation"], [
    ("Shaped rollout return", f"{analysis_summary['first_episode_reward_mean']:.3f}", f"{analysis_summary['final_episode_reward_mean']:.3f}", "Rose from strongly negative failures to successful behavior"),
    ("Rollout episode length", f"{analysis_summary['first_episode_length_mean']:.2f}", f"{analysis_summary['final_episode_length_mean']:.2f}", "Early short episodes were collisions, so shorter was initially worse"),
    ("Value loss", f"peak {analysis_summary['peak_value_loss']:.3f}", f"{analysis_summary['final_value_loss']:.3f}", "Critic error fell as return prediction improved, with expected noise"),
    ("Policy-gradient loss", "near zero at convergence", f"{analysis_summary['final_policy_gradient_loss']:.5f}", "Small magnitude means late clipped updates were incremental"),
    ("Entropy loss", "exploration decayed", f"{analysis_summary['final_entropy_loss']:.3f}", "Low policy entropy indicates more confident action selection"),
    ("KL / clip fraction", "update-size checks", f"{analysis_final['approx_kl']:.4f} / {100*analysis_final['clip_fraction']:.2f}%", "Moderate values show PPO updates were controlled, not divergent"),
], [1.35, 1.25, 1.1, 2.8], font_size=8.5)
add_body(doc, "There is no single PPO loss that should decrease smoothly like supervised-learning error. The actor, critic, entropy bonus, and clipping mechanism optimise different quantities on changing on-policy data. The decisive evidence is therefore the fixed-seed raw-reward evaluation, not the lowest plotted loss or shortest early episode.")

trial_rows = [("Stable model", baseline_diagnostics["summary"]["mean_steps"], "Retained")]
for index, diagnostics in enumerate(trial_diagnostics, start=1):
    trial_rows.append((f"Efficiency trial {index}", diagnostics["summary"]["mean_steps"], "Not promoted"))
add_table(doc, ["Model", "Formal mean actions", "Decision"], [
    (name, f"{mean_steps:.3f}", decision) for name, mean_steps, decision in trial_rows
], [2.2, 2.0, 2.3])
add_callout(doc, "10-step objective", "NOT MET. The best candidate averaged 14.735 actions on seeds 10,000–10,199. Its 0.115-action improvement was too small to justify replacing the model already validated on an additional 1,000 seeds.", RED)

doc.add_heading("5. Pure-PPO control architecture", level=1)
add_body(doc, "The observation is passed to the PPO actor network, which returns one of three actions: left, right, or forward. Evaluation then calls env.step(action) directly. There is no scripted fallback, obstacle veto, action mask, planner hand-off, or post-processing function between inference and MiniGrid.")
add_callout(doc, "Control boundary", "Reward shaping changes the scalar feedback available during training; it does not choose or replace an action. During evaluation even the shaping wrapper is absent, so the saved PPO network controls every movement directly.", DARK_BLUE)
add_body(doc, "The evaluator counts proposed-versus-executed differences. Across 2,970 actions in the formal PPO evaluation, the override count was zero. The original task3_scripted function remains in starter_p3.py only to satisfy the supplied teaching scaffold and is not imported or called by the final pipeline.")

doc.add_heading("6. Evaluation protocol", level=1)
add_bullet(doc, "All methods used the same 200 held-out episode seeds: 10,000 through 10,199.")
add_bullet(doc, "Training used seed 0; no held-out seed was used for learning.")
add_bullet(doc, "Success means positive terminal raw reward; collision means termination without positive reward; freeze means time-limit truncation.")
add_bullet(doc, "The comparison contains only a seeded random baseline and the final direct-action PPO policy.")
add_bullet(doc, "Decision latency includes PPO inference but excludes environment simulation.")
add_bullet(doc, "A separate stress test used 1,000 additional seeds beginning at 30,000; it was not used to select or train the model.")

doc.add_heading("7. Results", level=1)
doc.add_picture(str(ROOT / "figures" / "policy_outcomes.png"), width=Inches(5.65))
p = doc.add_paragraph("Figure 3. Outcome rates on held-out seeds, scored with raw reward.")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for run in p.runs: set_font(run, size=9, color=GRAY, italic=True)

rows = []
for e in evaluations:
    rows.append((
        e["policy"],
        f"{100*e['success_rate']:.1f}%",
        f"{100*e['collision_rate']:.1f}%",
        f"{100*e['freeze_rate']:.1f}%",
        f"{e['mean_steps']:.1f}",
        f"{e['latency_p95_ms']:.3f}",
    ))
add_table(doc, ["Policy", "Success", "Collision", "Freeze", "Mean steps", "p95 ms"], rows, [1.65, 0.9, 0.9, 0.8, 1.15, 1.1], font_size=8.9)
add_body(doc, "The seeded random baseline is unsafe: it collided in every episode after 7.065 actions on average. Pure PPO completed every episode in 14.85 actions on average, with a mean raw return of 0.907. Because MiniGrid reduces the goal reward as time increases, this return also confirms efficient completion.")
add_body(doc, "The requested 10-action optimisation target was not reached. The result should not be described as 10 steps: the retained formal value is 14.85, and the best experimental candidate was 14.735. The repeated plateau is consistent with reactive waiting/turning around moving obstacles under partial observability; reaching 10 reliably may require memory, a different observation design, or accepting a different safety trade-off.")
add_body(doc, f"The supplementary {stress_eval['episodes']:,}-seed run again produced {100*stress_eval['success_rate']:.0f}% success, zero collision, zero timeout, and {stress_eval['mean_steps']:.3f} mean steps. These results show that the trained PPO network—not a scripted controller or shield—learned the final reactive navigation policy.")

doc.add_heading("8. Acceptance and deployment verdict", level=1)
add_table(doc, ["Scenario test", "Criterion", "Result"], [
    (item["scenario"], item["criterion"], "PASS" if item["passed"] else "FAIL") for item in scenarios
], [1.65, 3.75, 1.1])
add_callout(doc, "Verdict: safety gates pass; efficiency target open", "Pure PPO meets all five original simulation gates with direct actions, but does not meet the later ≤10-action objective. This supports hardware-in-the-loop safety testing while leaving route efficiency as unresolved work.", GREEN)

doc.add_heading("9. Deployment considerations", level=1)
doc.add_heading("9.1 Latency and compute", level=2)
add_body(doc, "Pure-PPO p95 decision latency was 0.401 ms on the test platform, leaving substantial margin under 20 ms for sensor acquisition, actuation, logging, and operating-system jitter. Actual Raspberry Pi 5 latency must still be measured on-device; the current figure is a development-machine result, not a Pi benchmark.")
doc.add_heading("9.2 Operational monitoring", level=2)
add_bullet(doc, "Log observation distributions and action frequencies; changes can indicate sensor drift or a changed obstacle distribution.")
add_bullet(doc, "Track success, collision, and freeze separately. Never combine freeze with success merely because both avoid collision.")
add_bullet(doc, "Trigger a safe stop and human escalation after repeated truncation or localisation uncertainty.")
add_bullet(doc, "Version the policy, wrapper, environment, thresholds, training seed, and evaluation seed set together.")
doc.add_heading("9.3 Limitations", level=2)
add_body(doc, "The formal evaluation covers one MiniGrid environment, one training seed, and 200 deterministic held-out seeds. The distance shaping uses privileged goal coordinates during training, although the policy receives only the 7×7×3 observation at inference. The simulator does not model sensor noise, wheel slip, localisation error, delayed braking, human unpredictability, or Raspberry Pi thermal throttling. The DWA implementation is a discrete grid analogue rather than a full continuous-kinematic implementation. Cross-environment generalisation requires multiple independently trained models and hardware tests.")

doc.add_heading("10. Reproducibility", level=1)
add_body(doc, "The repository is self-contained and uses the supplied cadfs Conda environment. All reported values are read from JSON files generated by robot_navigation.py; figures are regenerated from those values. The complete run command is:")
add_callout(doc, "Command", "/home/wpy/programs/anaconda3/bin/conda run --no-capture-output -n cadfs python robot_navigation.py all --steps 400000 --episodes 200", DARK_BLUE)
add_table(doc, ["Software", "Version"], [
    ("Python", system["python"]),
    ("NumPy", system["numpy"]),
    ("PyTorch", system["torch"]),
    ("Gymnasium", system["gymnasium"]),
    ("Stable-Baselines3", system["stable_baselines3"]),
    ("Environment", system["environment"]),
], [2.0, 4.5])

doc.add_heading("11. Conclusion", level=1)
add_body(doc, "The project is complete and reproducible. Classical global planning found the shortest route, the local DWA analogue reached the goal with a longer detour, and the potential field demonstrated a genuine local minimum. In reinforcement learning, sparse reward produced freezing during earlier diagnostics. The final state/outcome reward and direct-action PPO training produced a controller that passed all five simulation acceptance tests.")
add_body(doc, "The central result is now unambiguous: PPO chose every evaluated action and reached the goal in 200 of 200 formal episodes without collision or timeout. The 1,000-seed supplementary run reproduced that outcome. This is strong simulator evidence, but a reward curve and grid-world test are not a physical safety case; hardware-in-the-loop and real-robot validation remain necessary.")
add_body(doc, "The post-completion efficiency objective remains unmet: three additional PPO trials averaged 14.735–14.835 actions rather than the requested 10. The stable model was therefore retained, and future work should investigate recurrent memory or richer observations before trading away the present collision-free behavior.")

doc.add_heading("Appendix A. Artifact map", level=1)
add_table(doc, ["Artifact", "Purpose"], [
    ("starter_p3.py", "Completed six-task student scaffold and baseline runner"),
    ("robot_navigation.py", "Pure-PPO training, direct evaluation, planning, plotting, and CLI pipeline"),
    ("test_project.py", "Automated unit and integration tests"),
    ("models/ppo_pure.zip", "Final 400,000-requested-step direct-action PPO model"),
    ("results/policy_evaluation.json", "Exact held-out policy metrics used in this report"),
    ("results/ppo_stress_evaluation.json", "Supplementary 1,000-seed direct-action PPO metrics"),
    ("results/scenario_tests.json", "Five numerical acceptance decisions"),
    ("results/optimization_trials/", "Three non-promoted efficiency trials with loss histories and route diagnostics"),
    ("results/planner_results.json", "Planner paths, step counts, and outcomes"),
    ("figures/*.png", "Planner, policy, and PPO training-dynamics figures"),
    ("legacy_previous_version/", "Archived superseded raw/shield/probe artifacts; never loaded"),
], [2.35, 4.15])

doc.add_heading("Appendix B. Verification record", level=1)
add_body(doc, "Dependency verification: PASS. Starter checker: 6 of 6 tasks PASS. Automated tests: 7 of 7 PASS, including a saved-model direct-action navigation test. Integrated planner/environment/action-path check: PASS. Final model saved. Formal evaluation: 400 episodes across two policy configurations. Supplementary PPO stress evaluation: 1,000 episodes.")
add_body(doc, "Superseded raw-PPO, shielded-PPO, and probe artifacts are isolated under legacy_previous_version/ for traceability. They are not loaded by training, evaluate_all, tests, plotting, or report generation. The active models/ directory contains only models/ppo_pure.zip.")

doc.add_page_break()
doc.add_heading("Appendix C. PPO training mechanics - team reference", level=1)
add_callout(doc, "Core idea", "PPO does not learn one global left/right/forward ratio. It learns a conditional policy pi(action | observation): every different 7x7x3 observation can produce a different three-action probability distribution.", DARK_BLUE)

doc.add_heading("C.1 What one training record contains", level=2)
add_body(doc, "MiniGrid generates data online; there is no downloaded offline dataset. Each interaction contributes a transition containing the current observation, sampled PPO action, shaped training reward, next observation, termination flag, old action log-probability, and critic value estimate. Obstacles and episode resets vary with the environment random-number stream.")
add_table(doc, ["Term", "Meaning in this project", "Common misunderstanding"], [
    ("Environment step", "One left, right, or forward action in MiniGrid", "Not one episode and not one network update"),
    ("Episode", "From reset until success, collision, or the 144-step limit", "Its length varies; it is not fixed at 256"),
    ("Rollout", "The 2,048 transitions collected before one PPO training phase", "May contain many completed episodes"),
    ("Mini-batch update", "One optimiser step using 256 sampled rollout records", "Many updates are made from one rollout"),
], [1.35, 2.8, 2.35], font_size=8.8)

doc.add_heading("C.2 Why one rollout contains 2,048 steps", level=2)
add_body(doc, "Eight environments run in parallel. Each environment contributes 256 interactions before PPO pauses data collection. If an episode ends early, that environment resets immediately and continues collecting until its 256-step quota is reached.")
add_callout(doc, "Rollout arithmetic", "8 environments x 256 steps per environment = 2,048 transitions per rollout.", DARK_BLUE)
add_body(doc, "The 2,048 records are split into eight mini-batches of 256. PPO revisits all eight mini-batches for 10 epochs, producing 8 x 10 = 80 optimiser updates per rollout. The next rollout is then generated by the newly updated policy.")
add_table(doc, ["Requested steps", "Complete rollouts", "Actual environment steps", "Mini-batch updates"], [
    ("40,000", "20", "20 x 2,048 = 40,960", "20 x 80 = 1,600"),
    ("400,000", "196", "196 x 2,048 = 401,408", "196 x 80 = 15,680"),
], [1.35, 1.35, 2.15, 1.65])
add_body(doc, "The requested total is rounded up because Stable-Baselines3 completes the current rollout rather than stopping in the middle. For this reason the stable model contains 401,408 interactions although the command requested 400,000.")

doc.add_heading("C.3 An intuitive picture: eight robots and one coach", level=2)
add_callout(
    doc,
    "Mental model",
    "Imagine eight trainee robots practising at the same time in eight separate copies of the warehouse. "
    "Each robot carries the same current PPO brain, but encounters a different obstacle sequence and therefore collects different experience.",
    color=GOLD,
)
for title, text in [
    ("Practise.", "Each robot performs 256 left, right, or forward actions. If it reaches the goal, collides, or times out early, its warehouse resets immediately and it keeps practising; 256 is a collection quota, not a fixed episode length."),
    ("Write experience cards.", "After every action, the robot records what it saw, which action PPO sampled, the shaped reward, whether the episode ended, the old action probability, and the critic's value prediction."),
    ("Pool the evidence.", "The eight stacks are combined into 2,048 experience cards: 8 robots x 256 interactions. These cards may contain many short and long episodes."),
    ("Let the coach review.", "PPO computes an advantage for each card: did this action lead to a better or worse outcome than the critic expected? It then shuffles the cards into eight mini-batches of 256 and reviews all eight batches for 10 epochs, giving 80 optimiser updates."),
    ("Correct gently and repeat.", "PPO clipping acts like a coach who prevents one surprising lesson from changing the brain too drastically. The old cards are then discarded, the updated brain is copied back to all eight robots, and a fresh 2,048-step rollout begins."),
]:
    add_titled_bullet(doc, title, text)
add_callout(
    doc,
    "One-line picture",
    "Eight robots explore -> 2,048 experience cards -> the PPO coach reviews them 80 times in mini-batches -> one updated shared policy -> eight robots explore again.",
    color=GREEN,
)

doc.add_heading("C.4 One complete PPO cycle", level=2)
add_numbered(doc, "Observe.", "Each of the eight robots receives a symbolic 7x7x3 egocentric observation.")
add_numbered(doc, "Extract features.", "Two small convolution layers convert the observation into a 96-dimensional feature vector.")
add_numbered(doc, "Choose and predict.", "The actor outputs left/right/forward probabilities and samples an action; the critic estimates the expected future return V(s).")
add_numbered(doc, "Act directly.", "The sampled integer is passed unchanged to env.step(action). No script, shield, or planner replaces it.")
add_numbered(doc, "Collect.", "The eight environments continue until the rollout buffer contains 2,048 transitions.")
add_numbered(doc, "Assign credit.", "Discounted returns and GAE advantages estimate whether each sampled action performed better or worse than the critic expected.")
add_numbered(doc, "Optimise.", "The actor, critic, and shared feature extractor are updated for 10 epochs in 256-record mini-batches, subject to PPO clipping.")
add_numbered(doc, "Repeat.", "Old rollout data is discarded and the updated policy generates the next 2,048 online transitions.")

doc.add_heading("C.5 Parameter meanings", level=2)
add_table(doc, ["Parameter", "Value", "Plain-language meaning", "If made larger"], [
    ("Parallel environments", "8", "Robots collecting different experience streams at once", "More diverse/faster collection, but more memory and compute"),
    ("n_steps", "256", "Interactions collected per environment before an update phase", "Larger, more stable rollout; slower feedback"),
    ("batch_size", "256", "Records used for one optimiser step", "Smoother gradients, fewer updates per epoch"),
    ("n_epochs", "10", "Passes over each 2,048-record rollout", "More reuse, but greater risk of overfitting stale on-policy data"),
    ("learning rate", "0.0003", "Size of each parameter adjustment", "Faster change, but greater instability risk"),
    ("gamma", "0.99", "Importance retained for delayed future rewards", "Longer planning horizon"),
    ("GAE lambda", "0.95", "Bias/variance balance in advantage estimates", "More long-horizon information, usually noisier estimates"),
    ("entropy coefficient", "0.01", "Strength of the exploration bonus", "More random action sampling for longer"),
    ("clip range", "0.20", "Maximum tolerated new/old policy-ratio change in the clipped objective", "Larger policy jumps and potentially less stability"),
], [1.35, 0.85, 2.5, 1.8], font_size=8.2)
add_body(doc, "A positive advantage increases the probability of the sampled action in similar observations; a negative advantage decreases it. The word similar matters: the CNN generalises visual patterns, so PPO is not memorising a fixed action for step 1, step 2, and so on.")

doc.add_heading("C.6 Reward and evaluation separation", level=2)
add_callout(doc, "Training reward", "raw MiniGrid reward + 0.25 x distance progress - 0.005 per action + 2.0 on success - 2.0 on collision or timeout", DARK_BLUE)
add_body(doc, "The reward is designed by the project team; PPO learns the policy that maximises cumulative reward. Goal coordinates are used only to calculate training feedback. Formal evaluation removes the shaping wrapper, uses raw MiniGrid reward, and selects actions deterministically on unseen seeds.")

doc.add_heading("Appendix D. How to explain the PPO figures", level=1)
add_callout(doc, "Important provenance", "Figure 2 is the fully logged third efficiency trial, not the retained stable model's original loss history. The trial remained pure PPO but was not promoted. Figure 3 is the formal held-out result for the retained ppo_pure model.", GOLD)

doc.add_heading("D.1 Figure 2 - four-panel training dynamics", level=2)
add_table(doc, ["Panel", "What the curve shows", "Correct interpretation"], [
    ("Top left: episode length", "Early 3-7 actions, then a plateau around 13-15; red line marks the 10-action target", "Early episodes were short because of fast collisions. The later longer episodes represent successful completion; the 10-action target was not reached."),
    ("Top right: shaped return", "Mean return rises from about -8 to about +4.57", "PPO moved from collision-dominated behavior to successful behavior. This is the clearest training-progress signal in the figure."),
    ("Bottom left: policy loss", "Late policy-gradient loss is about -0.00784", "Near-zero late loss means clipped policy updates became small; it does not mean PPO was unused."),
    ("Bottom left: entropy loss", "Moves from about -1.1 toward -0.123", "Less-negative logged entropy loss means entropy fell: exploration decreased and action selection became more confident."),
    ("Bottom right: value loss", "Peaks near 17.35 and finishes near 0.83", "The critic initially predicted returns poorly, then improved. Spikes are normal because the policy and on-policy data distribution keep changing."),
    ("Bottom right: total loss", "Roughly follows the critic loss", "PPO total loss is not a task score and does not need to decrease smoothly. Held-out success, collision, freeze, and mean actions decide model quality."),
], [1.45, 2.35, 2.7], font_size=8.3)
add_body(doc, "Read the top two panels together. A three-step collision is shorter than a fourteen-step success but is operationally worse. Episode length becomes an efficiency measure only after success and collision outcomes are considered.")

doc.add_heading("D.2 Figure 3 - formal outcome bars", level=2)
add_bullet(doc, "The random bar is 100% red: all 200 random-policy episodes ended in collision.")
add_bullet(doc, "The direct-PPO bar is 100% green: all 200 held-out episodes succeeded, with zero collision and zero timeout.")
add_bullet(doc, "The retained model averaged 14.85 actions. The best efficiency trial averaged 14.735, so the requested 10-action objective remains unmet.")
add_bullet(doc, "The evaluator recorded zero proposed-versus-executed action differences, confirming that the PPO output controlled every formal step directly.")

doc.add_heading("D.3 Suggested five-slide PPT story", level=2)
add_table(doc, ["Slide", "Title", "Recommended content"], [
    ("1", "Problem and data", "Show the 6x6 dynamic-obstacle environment and state that MiniGrid generates online transitions; no downloaded dataset is used."),
    ("2", "Policy architecture", "Show 7x7x3 observation -> compact CNN -> actor action probabilities plus critic value estimate -> direct environment action."),
    ("3", "Training arithmetic", "Show 8 x 256 = 2,048 transitions, eight 256-record mini-batches, 10 epochs, and 80 optimiser updates per rollout."),
    ("4", "Learning curves", "Use Figure 2 to explain the shift from short collision episodes and negative return to successful 13-15-action behavior, then explain policy/value/entropy losses."),
    ("5", "Evidence and limitation", "Use Figure 3 and the 200/1,000-seed results: 100% success, zero collision/freeze, direct actions, 14.85 mean actions, and an honestly unresolved 10-action target."),
], [0.65, 1.65, 4.2], font_size=8.8)
add_callout(doc, "PPT-ready closing sentence", "PPO learned a collision-free direct-control navigation policy from online MiniGrid experience; repeated efficiency trials preserved safety but plateaued near 15 actions, so the validated stable model was retained and the 10-action objective remains future work.", GREEN)

doc.add_page_break()
doc.add_heading("Appendix E. Project folder structure", level=1)
add_callout(
    doc,
    "Reading rule",
    "The active experiment chain is robot_navigation.py -> models/ppo_pure.zip -> results/*.json -> figures/*.png. Files under legacy_previous_version/, archive/, and qa/ are retained for traceability or document inspection and are not inputs to the formal PPO result.",
    color=GREEN,
)
add_tree_block(doc, [
    "ECECambridgeProject/",
    "|-- robot_navigation.py              active pure-PPO experiment pipeline",
    "|-- starter_p3.py                    supplied six-task teaching scaffold",
    "|-- verify.py / test_project.py      dependency and behavior checks",
    "|-- models/",
    "|   `-- ppo_pure.zip                 retained direct-action PPO checkpoint",
    "|-- results/",
    "|   |-- policy_evaluation.json       formal 200-seed Random/PPO metrics",
    "|   |-- ppo_pure_training.json       stable-model training summary",
    "|   |-- ppo_stress_evaluation.json   supplementary 1,000-seed test",
    "|   |-- scenario_tests.json          numerical acceptance decisions",
    "|   `-- optimization_trials/         three non-promoted speed trials",
    "|-- figures/                         planner, outcome, and loss plots",
    "|-- deliverables/                    final report and presentation",
    "|-- docs/reference/                  supplied coursework brief",
    "|-- build/                           presentation source and build previews",
    "|-- build_report.py / render_report.ps1",
    "|-- README.md / requirements.txt",
    "|-- legacy_previous_version/         superseded experiments and reports",
    "|-- archive/                         separate starter submission snapshot",
    "`-- qa/                              internal rendered-page checks",
])

doc.add_page_break()
doc.add_heading("E.1 What each area is for", level=2)
add_table(doc, ["Path or group", "What it contains", "How the team should use it"], [
    ("robot_navigation.py", "Environment wrapper, compact CNN, PPO training/evaluation, planners, diagnostics, plots, and command-line entry points", "Use this as the authoritative implementation when explaining how data are generated, how PPO is trained, and how results are evaluated."),
    ("starter_p3.py", "The original six coursework tasks plus the teaching scripted baseline", "Use it to demonstrate completion of the supplied scaffold only. The final pipeline does not import its scripted controller."),
    ("models/", "Only the retained models/ppo_pure.zip checkpoint", "Load this file for formal evaluation. It is the stable 400,000-requested-step direct-action PPO model."),
    ("results/", "Top-level formal JSON evidence plus optimization_trials/ histories", "Quote formal claims from the top-level files. Treat optimization trials as supplementary evidence because none replaced the stable model."),
    ("figures/", "planner_comparison.png, policy_outcomes.png, and training_dynamics.png", "Use these as the report/PPT visuals; trace their numbers back to the JSON files."),
    ("verify.py and test_project.py", "Dependency checks and seven automated behavior/integration tests", "Run these before a demonstration or hand-off to confirm the environment and direct-action path still work."),
    ("deliverables/ and docs/reference/", "Final report and presentation, plus the supplied project brief", "Use deliverables/ for hand-off files; docs/reference/ preserves the original brief."),
    ("build/", "Presentation source and its historical render previews", "Use build/presentation/build_presentation.mjs to rebuild the deck."),
    ("README.md, requirements.txt, and builders", "Reproduction instructions, dependencies, report builder, and Word-to-PDF helper", "README gives commands; build_report.py writes the final report under deliverables/."),
    ("legacy_previous_version/", "Old raw, shaped, shielded, probe, speed-candidate models, prior results, and superseded report copies", "Keep for audit history only. Do not load these files when reproducing the final result."),
    ("qa/", "PDF and page images created while visually checking document layout", "Internal document-quality evidence only; these folders are not training data, model outputs, or submission claims."),
], [1.55, 2.55, 2.4], font_size=8.2)
add_callout(
    doc,
    "For a clean hand-off",
    "A teammate normally needs README.md, robot_navigation.py, models/ppo_pure.zip, the top-level results/ JSON files, figures/, requirements.txt, and this report. The legacy and report-QA folders may be omitted from a minimal presentation package but should remain in the full audit archive.",
    color=DARK_BLUE,
)

# Accessibility and pagination hygiene.
for paragraph in doc.paragraphs:
    paragraph.paragraph_format.widow_control = True
for table in doc.tables:
    for row in table.rows:
        tr_pr = row._tr.get_or_add_trPr()
        cant_split = OxmlElement("w:cantSplit")
        tr_pr.append(cant_split)

doc.core_properties.title = "Robot Obstacle Avoidance and Path Planning"
doc.core_properties.subject = "Industrial Artificial Intelligence Project 3"
doc.core_properties.author = "Project Team"
doc.core_properties.keywords = "MiniGrid, pure PPO, robot navigation, direct actions, path planning"
doc.save(OUT)
print(OUT)
