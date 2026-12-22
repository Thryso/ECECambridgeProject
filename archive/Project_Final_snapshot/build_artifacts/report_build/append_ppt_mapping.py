from pathlib import Path
import shutil

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from build_final_report import (
    ROOT,
    OUTPUT,
    NAVY,
    BLUE,
    MUTED,
    GOLD,
    GREEN,
    RED,
    PALE_BLUE,
    add_body,
    add_callout,
    add_table,
    add_table_source,
    set_run_font,
)


BACKUP = ROOT / ".report_build" / "Robot_Navigation_Final_Report_before_ppt_mapping.docx"


def add_labeled(doc, label, text, color=NAVY):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(f"{label}: ")
    set_run_font(r, size=10.5, color=color, bold=True)
    r = p.add_run(text)
    set_run_font(r, size=10.5)
    return p


def add_slide_heading(doc, number, title, time):
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"Slide {number}. {title}  |  {time}")
    set_run_font(r, size=13, color=BLUE, bold=True)
    return p


def append_mapping():
    if not OUTPUT.exists():
        raise FileNotFoundError(OUTPUT)
    shutil.copy2(OUTPUT, BACKUP)
    doc = Document(OUTPUT)

    doc.add_page_break()
    doc.add_heading("Appendix B. Ten-Slide Presentation Mapping and Team Communication Guide", level=1)
    add_body(doc, "This appendix maps the ten-slide structure required by Project_3_Robot_Navigation.docx to the evidence already available in this report. It is intended as a production and speaking reference for the five team members, not as extra slide content. Each slide should carry one main message and only the evidence needed to support it.")
    add_callout(doc, "Important distinction",
                "Slide 5 compares the final MinigridCustomCNN with the rejected EnhancedMinigridCNN128d architecture. Slide 6 must compare four policies—Random, Scripted, PPO trained on raw reward, and PPO trained with shaped reward—because that is the four-method comparison required by the project brief.")

    doc.add_heading("B.1 Required 10-slide structure and report mapping", level=2)
    mapping_rows = [
        ("1", "Problem sentence; five names and roles", "0:30", "Cover; Executive Summary; Section 1; Appendix B.2"),
        ("2", "Scenario, constraint, and numerical acceptance target", "1:00", "Sections 1, 2 and 5; Appendix B.2"),
        ("3", "Simplest feasible baseline and its score", "1:00", "Section 3.2; Section 7; Figure 2"),
        ("4", "One architecture diagram: data in, decision out", "1:00", "Section 2; Figure 1; Section 5"),
        ("5", "Key decision and rejected alternative", "1:30", "Section 6; CNN comparison table"),
        ("6", "Four-policy results table with actual numbers", "1:30", "Section 7; Appendix B.2 results template"),
        ("7", "What failed and what the team learned", "1:00", "Sections 4, 6, 8 and 9"),
        ("8", "Honest limitations in a real plant", "1:00", "Sections 1, 7.1 and 9"),
        ("9", "Three more days: improve generalisation", "0:45", "Sections 9 and 10; Appendix B.2"),
        ("10", "One-sentence deployment recommendation", "0:45", "Sections 9 and 11"),
    ]
    add_table(doc,
              ["Slide", "Required content", "Time", "Use these report sections"],
              mapping_rows,
              [800, 3890, 950, 3720],
              aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT,
                      WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
              font_size=8.8)
    add_table_source(doc, "Slide sequence and timing follow Table 18 of Project_3_Robot_Navigation.docx. Total planned speaking time: 10:00.")

    doc.add_heading("B.2 Page-by-page production guidance", level=2)

    add_slide_heading(doc, 1, "Title, problem, team and roles", "0:30")
    add_labeled(doc, "One-sentence problem",
                "We trained a PPO warehouse robot in MiniGrid to reach its goal quickly without colliding with moving obstacles, and found that the simple MinigridCustomCNN feature extractor was more effective than a residual 128-dimensional alternative in this small 6×6 scene.")
    add_labeled(doc, "On-slide content",
                "Project title; the one-sentence problem; five names paired with the five official roles. Keep introductions to one line per person.")
    add_labeled(doc, "Five-member role template",
                "【姓名1】— Data and evidence lead; 【姓名2】— Method lead; 【姓名3】— Evaluation lead; 【姓名4】— Deployment and constraints lead; 【姓名5】— Integration and reporting lead.")
    add_labeled(doc, "Report evidence", "Cover, Executive Summary, Section 1 and Section 10.1.")
    add_labeled(doc, "Suggested visual", "Use Figure_1.png as a small hero image; do not explain the architecture yet.")
    add_labeled(doc, "Handover", "Integration lead: “To judge whether the system is useful, we first defined the operating target.”")

    add_slide_heading(doc, 2, "Scenario and measurable requirement", "1:00")
    add_labeled(doc, "Main message",
                "The robot must navigate a partially observed 6×6 room, choose among left/right/forward, and complete the task without collision or freeze.")
    add_labeled(doc, "Required numerical facts",
                "Evaluate every policy over 200 held-out episodes; train PPO for at least 250,000 environment steps; report success, collision, freeze, mean length and raw mean return. The project brief says collision must be effectively zero for deployment.")
    add_labeled(doc, "Recommended acceptance line for the slide",
                "Primary gate: collision rate 0.000 on 200 held-out episodes. Secondary gate: freeze rate 0.000, with mean episode length lower than the scripted baseline. Present 0/200 as the team’s operational interpretation of “effectively zero,” not as a number explicitly supplied by the brief.")
    add_labeled(doc, "Measured comparison target", "The reproduced scripted baseline averages 36.2 steps, so the learned policy should beat 36.2 while retaining near-zero collision and freeze.")
    add_labeled(doc, "Report evidence", "Sections 1, 2, 5 and 7.")
    add_labeled(doc, "Suggested visual", "One MiniGrid scene with a small metric strip: 200 episodes; collision target 0/200; training ≥250k steps; beat 36.2 steps.")

    add_slide_heading(doc, 3, "Simplest feasible solution and baseline score", "1:00")
    add_labeled(doc, "Simplest solution",
                "A reactive rule under fifteen lines: move forward if the cell ahead is empty or the goal; otherwise turn left. This is the simplest feasible obstacle-avoidance controller and does not use learning.")
    add_labeled(doc, "Reproduced score",
                "Over seeds 1,000,000–1,000,199: success 0.995; collision 0.000; freeze 0.005; mean length 36.2 steps; raw mean return 0.773.")
    add_labeled(doc, "Interpretation",
                "The scripted controller is already safe and highly successful. PPO must therefore justify itself through efficiency or broader capability, not merely by reaching the goal once.")
    add_labeled(doc, "Report evidence", "Section 3.2, Section 7, Figure 2 and the evaluation table.")
    add_labeled(doc, "Suggested visual", "Show the scripted rule as three lines of pseudocode beside five large result numbers.")
    add_labeled(doc, "Handover", "Evaluation lead: “Our baseline was strong, so the learned solution had to earn its complexity.”")

    add_slide_heading(doc, 4, "Architecture: data in, decision out", "1:00")
    add_labeled(doc, "Main message",
                "MiniGrid generates online interaction data; ImgObsWrapper provides a 7×7×3 symbolic observation; Stable-Baselines3 transposes it to 3×7×7; MinigridCustomCNN produces 64 features; PPO actor and critic heads output the action distribution and V(s).")
    add_labeled(doc, "Action path", "Observation → MinigridCustomCNN → PPO actor–critic → left / right / forward; the executed action is selected from the PPO policy.")
    add_labeled(doc, "Training loop",
                "Eight parallel environments collect 2,048 transitions per rollout. With batch size 256 and ten PPO epochs, one rollout produces 80 mini-batch updates.")
    add_labeled(doc, "Report evidence", "Section 2 and Figure 1 for inference; Section 5 for training mechanics.")
    add_labeled(doc, "Suggested visual", "Reuse the report architecture diagram. Do not add equations or layer-by-layer parameter tables on this slide.")

    add_slide_heading(doc, 5, "Core decision: simple feature extractor over residual complexity", "1:30")
    add_callout(doc, "Decision statement",
                "Select MinigridCustomCNN as the final feature extractor. Reject EnhancedMinigridCNN128d because the 6×6 training scene is too simple to benefit from the extra residual structure and wider 128-dimensional representation, while the simpler architecture produced the better practical result in the team’s experiments.")
    add_labeled(doc, "Selected model",
                "Two convolution layers (32→64), BatchNorm, ReLU, fully connected 5184→128→64 and dropout p=0.2. Final latent size: 64.")
    add_labeled(doc, "Rejected alternative",
                "Three convolution stages, GroupNorm, LeakyReLU, a residual shortcut and 128-dimensional features; when enabled, it also uses larger actor and critic networks.")
    add_labeled(doc, "Engineering reason",
                "The scene contains moving balls inside a simple boundary. Boundary walls do not require learning complex static-obstacle detours, map topology or long-range planning. Extra representational capacity increased architectural complexity without solving a correspondingly complex perception problem.")
    add_labeled(doc, "Evidence boundary",
                "The final folder records the architecture and the team’s selection, but not a saved numerical Custom-versus-Enhanced comparison. Use the team’s actual experiment record if available; otherwise make this a qualitative engineering decision and do not invent a margin.")
    add_labeled(doc, "Report evidence", "Section 6.1, Section 6.2 and the CNN comparison table.")
    add_labeled(doc, "Suggested visual", "Two side-by-side network blocks: final CustomCNN in green, rejected residual 128d model in grey; place “scene complexity did not justify model complexity” between them.")

    # Keep the complete four-policy result table together as a presentation-ready
    # reference instead of allowing its final row to split across two pages.
    doc.add_page_break()
    add_slide_heading(doc, 6, "Results: compare four policies", "1:30")
    add_labeled(doc, "Required comparison",
                "Use Random, Scripted, PPO trained on raw reward and PPO trained with shaped reward. This is the four-policy table required by the project brief. CNN architecture variants belong on Slide 5, not here.")
    add_table(doc,
              ["Policy", "Success", "Collision", "Freeze", "Mean steps", "Raw mean return", "Training steps"],
              [
                  ("Random", "0.000", "1.000", "0.000", "7.4", "−1.000", "0"),
                  ("Scripted", "0.995", "0.000", "0.005", "36.2", "0.773", "0"),
                  ("PPO — raw reward", "【待填】", "【待填】", "【待填】", "【待填】", "【待填】", "【待填，≥250k】"),
                  ("PPO — shaped reward / final CustomCNN", "【待填】", "【待填】", "【待填】", "【待填】", "【待填】", "【待填】"),
              ],
              [1850, 1000, 1120, 950, 1240, 1640, 1560],
              aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                      WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                      WD_ALIGN_PARAGRAPH.CENTER],
              font_size=8.2)
    add_table_source(doc, "Random and Scripted values were reproduced from the submitted code. Replace every 【待填】 with terminal output from the corresponding saved PPO checkpoint, evaluated on held-out seeds using raw environment reward.")
    add_labeled(doc, "Main comparison sentence",
                "State what learning bought relative to the 36.2-step scripted controller, while reporting collision and freeze separately. Do not call a short failed episode “efficient.”")
    add_labeled(doc, "Report evidence", "Section 7, Figure 2 and the current results table; add final PPO outputs when preserved.")
    add_labeled(doc, "Suggested visual", "One table plus a small mean-steps bar chart. Highlight the final CustomCNN-shaped row only after its exact values are filled.")

    add_slide_heading(doc, 7, "What went wrong and what was learned", "1:00")
    add_labeled(doc, "Failure to describe",
                "The more complex residual 128d feature extractor did not improve the final task and was rejected. The likely reason is a mismatch between model complexity and the simple 6×6 training distribution.")
    add_labeled(doc, "Additional learning issue",
                "Raw reward is sparse and can produce long periods with little learning signal; shaped reward adds time and progress terms, but must still be evaluated on raw reward to avoid reward-hacking claims.")
    add_labeled(doc, "Evidence-management lesson",
                "The final checkpoint, raw-versus-shaped PPO result table and loss curve are not included in the current folder. A strong engineering workflow must preserve model, seed range, command, training steps and evaluation output together.")
    add_labeled(doc, "Report evidence", "Sections 4, 6, 8 and 9.")
    add_labeled(doc, "Suggested visual", "Failure → diagnosis → decision: complex model underperformed → scene too simple → keep CustomCNN and improve evaluation coverage.")

    add_slide_heading(doc, 8, "Honest limitations of the training scene", "1:00")
    add_labeled(doc, "Core limitation",
                "Only moving objects meaningfully interfere with the route. Static walls mainly form the outer boundary and do not train the policy to route around internal shelves, pallets, blocked aisles or maze-like layouts.")
    add_labeled(doc, "What the policy has not demonstrated",
                "Static-obstacle detours; global path planning; larger rooms; unseen layouts; different obstacle densities or speeds; sensor noise; real actuation delays; multiple robots; and safety behind an independent verified shield.")
    add_labeled(doc, "Why this matters",
                "A policy may perform well by learning local reactions that are sufficient in the 6×6 room but fail when the goal is not visible, a corridor is blocked, or a long detour is required.")
    add_labeled(doc, "Report evidence", "Sections 1, 2, 7.1 and 9; Figure 3 and Figure 4 show the simplicity of the supplied scene.")
    add_labeled(doc, "Suggested visual", "Left: current boundary-only scene. Right: an unseen warehouse layout with internal shelves and a blocked aisle, labelled “not trained.”")

    add_slide_heading(doc, 9, "Three more days: improve generalisation", "0:45")
    add_labeled(doc, "Day 1 — broaden the environment",
                "Generate 5×5, random 6×6, 8×8 and 16×16 layouts; add internal static obstacles; randomise start, goal, obstacle count, obstacle speed and episode seed.")
    add_labeled(doc, "Day 2 — retrain without unnecessary architectural growth",
                "Keep MinigridCustomCNN as the baseline and train across the randomised environment mixture. Add recurrent memory only if held-out analysis shows failures caused by partial observability rather than insufficient visual features.")
    add_labeled(doc, "Day 3 — held-out generalisation test",
                "Evaluate unchanged checkpoints on unseen layouts using raw reward. Report success, collision, freeze and episode length normalised by each environment’s step limit. Add a simple independent action shield and report veto rate.")
    add_labeled(doc, "Proposed acceptance gates",
                "For each held-out scene: 0 collisions in 200 episodes; freeze ≤1%; success ≥95%; and shield veto rate low enough to show the policy is not being rescued continuously. These are proposed engineering gates, not results already achieved.")
    add_labeled(doc, "Report evidence", "Section 9, Section 10 and the deployment boundary callout.")
    add_labeled(doc, "Suggested visual", "Three-day timeline: diversify scenes → retrain CustomCNN → test unseen layouts and shield vetoes.")

    add_slide_heading(doc, 10, "Recommendation: do not deploy yet", "0:45")
    add_callout(doc, "One-sentence recommendation",
                "We do not recommend real-warehouse deployment yet because the final policy was trained in a simple 6×6 dynamic-obstacle scene and has not demonstrated zero-collision, low-freeze performance across unseen static layouts or behind an independent safety shield.",
                fill="FDECEC", accent=RED)
    add_labeled(doc, "What is recommended now",
                "Retain the project as a successful simulation proof of concept and as the baseline for a broader generalisation and safety study.")
    add_labeled(doc, "Conditions for reconsidering deployment",
                "Preserve the final checkpoint and exact evaluation table; pass the proposed unseen-layout gates; verify the external shield; measure inference latency on the intended hardware; and test sensor and actuation failures.")
    add_labeled(doc, "Report evidence", "Section 9 deployment boundary and Section 11 conclusion.")
    add_labeled(doc, "Closing line", "The simple model was the right choice for the simple scene; the next improvement must be a harder test, not a more complicated network.")

    # Start the team hand-off material on a clean page so the speaking table is
    # usable during rehearsal without a cross-page split.
    doc.add_page_break()
    doc.add_heading("B.3 Five-member speaking allocation", level=2)
    add_body(doc, "This allocation follows the five official project roles and gives every member at least one minute of speaking time. Replace the name placeholders before rehearsing.")
    add_table(doc,
              ["Member and official role", "Slides", "Planned time", "Responsibility in the talk"],
              [
                  ("【姓名1】 Data and evidence lead", "7 and 9", "1:45", "Failure evidence, limitations of evidence and generalisation plan"),
                  ("【姓名2】 Method lead", "4 and 5", "2:30", "Architecture and the CustomCNN-versus-residual decision"),
                  ("【姓名3】 Evaluation lead", "3 and 6", "2:30", "Scripted baseline and four-policy results table"),
                  ("【姓名4】 Deployment and constraints lead", "2 and 8", "2:00", "Numerical requirement and real-plant limitations"),
                  ("【姓名5】 Integration and reporting lead", "1 and 10", "1:15", "Opening, team roles and final recommendation"),
              ],
              [2800, 1200, 1400, 3960],
              aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER,
                      WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
              font_size=8.8)
    add_table_source(doc, "Planned total: 10:00. The project brief requires every member to speak for at least one minute.")

    doc.add_heading("B.4 Information to complete before the PPT is frozen", level=2)
    add_table(doc,
              ["Required item", "Current status", "Owner", "Where it is used"],
              [
                  ("Five member names matched to official roles", "【待填】", "Integration lead", "Slide 1 and speaking plan"),
                  ("PPO raw-reward 200-episode metrics", "Not in current folder", "Evaluation lead", "Slide 6"),
                  ("PPO shaped-reward / final CustomCNN 200-episode metrics", "Not in current folder", "Evaluation lead", "Slide 6"),
                  ("Training steps and exact commands for both PPO runs", "Partly documented", "Method lead", "Slides 5–7"),
                  ("Saved final ppo_starter.zip checkpoint", "Not in current folder", "Integration lead", "Reproducibility and defence"),
                  ("CustomCNN-versus-Enhanced comparison evidence", "Qualitative team decision only", "Method lead", "Slide 5"),
                  ("Loss curve and explanation of any anomaly", "Not in current folder", "Data/evidence lead", "Slide 7 or defence"),
                  ("One-command clean-machine run", "Not yet recorded", "Integration lead", "Defence"),
              ],
              [3300, 2350, 1650, 2060], font_size=8.7)
    add_table_source(doc, "Do not replace missing measurements with estimates. The project brief explicitly treats a number that cannot be reproduced from submitted code as no result.")

    add_callout(doc, "Final communication rule",
                "Slides 5, 6 and 7 carry most of the marks: Slide 5 must show judgement, Slide 6 must show reproducible evidence, and Slide 7 must show an honest failure and lesson. Build and rehearse those three slides first.",
                fill=PALE_BLUE, accent=NAVY)

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    append_mapping()
