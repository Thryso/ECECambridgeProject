from pathlib import Path
import shutil

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn

from build_final_report import (
    ROOT,
    OUTPUT,
    NAVY,
    BLUE,
    RED,
    PALE_BLUE,
    add_body,
    add_callout,
    add_table,
    add_table_source,
    set_run_font,
)


BACKUP = ROOT / ".report_build" / "Robot_Navigation_Final_Report_before_chinese_appendix.docx"


def set_chinese_font(run):
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), "Microsoft YaHei")


def add_cn_body(doc, text):
    p = add_body(doc, text)
    for run in p.runs:
        set_chinese_font(run)
    return p


def add_cn_labeled(doc, label, text, color=NAVY):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(f"{label}：")
    set_run_font(r, size=10.5, color=color, bold=True)
    set_chinese_font(r)
    r = p.add_run(text)
    set_run_font(r, size=10.5)
    set_chinese_font(r)
    return p


def add_cn_heading(doc, text, level=2):
    p = doc.add_heading(level=level)
    r = p.add_run(text)
    set_chinese_font(r)
    return p


def add_cn_slide_heading(doc, number, title, duration):
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"第 {number} 页｜{title}｜{duration}")
    set_run_font(r, size=13, color=BLUE, bold=True)
    set_chinese_font(r)
    return p


def apply_east_asia_to_table(table):
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    set_chinese_font(run)


def add_cn_table(doc, headers, rows, widths, aligns=None, font_size=9.0):
    table = add_table(doc, headers, rows, widths, aligns=aligns, font_size=font_size)
    apply_east_asia_to_table(table)
    return table


def add_cn_callout(doc, label, text, fill=PALE_BLUE, accent=NAVY):
    before = len(doc.tables)
    add_callout(doc, label, text, fill=fill, accent=accent)
    for table in doc.tables[before:]:
        apply_east_asia_to_table(table)


def append_chinese_mapping():
    if not OUTPUT.exists():
        raise FileNotFoundError(OUTPUT)
    shutil.copy2(OUTPUT, BACKUP)
    doc = Document(OUTPUT)

    doc.add_page_break()
    add_cn_heading(doc, "附录 C：十页 PPT 中文制作与组内沟通参考", level=1)
    add_cn_body(
        doc,
        "本附录是英文附录 B 的中文工作版，用于组内分工、制作 PPT 和排练。它依据项目要求文档中的十页结构，将每一页需要回答的问题与本报告中可以使用的证据对应起来。PPT 每页只保留一个主要结论，再用最少但可复现的数据支撑该结论。",
    )
    add_cn_callout(
        doc,
        "最重要的区分",
        "第 5 页比较的是网络架构：最终采用 MinigridCustomCNN，放弃 EnhancedMinigridCNN128d。第 6 页比较的是四种策略：Random、Scripted、使用原始奖励训练的 PPO、使用塑形奖励训练的 PPO。不要把两种 CNN 架构当成第 6 页的四方法比较。",
    )

    add_cn_heading(doc, "C.1 十页结构与报告章节对应表", level=2)
    mapping_rows = [
        ("1", "一句话问题；5 位成员姓名和分工", "0:30", "封面、执行摘要、第 1 节、附录 C.2"),
        ("2", "任务场景、约束和必须达到的数值指标", "1:00", "第 1、2、5、7 节"),
        ("3", "最简单可行方案及其得分", "1:00", "第 3.2、7 节，图 2"),
        ("4", "架构图：数据输入、特征提取、决策输出", "1:00", "第 2、5 节，图 1"),
        ("5", "核心决策、被拒绝方案及原因", "1:30", "第 6 节，CNN 对比表"),
        ("6", "四种策略的实际结果对比", "1:30", "第 7 节、附录 C.2 结果模板"),
        ("7", "哪里失败了，团队学到了什么", "1:00", "第 4、6、8、9 节"),
        ("8", "训练场景局限及真实仓库风险", "1:00", "第 1、7.1、9 节"),
        ("9", "如果再有三天：如何提高泛化能力", "0:45", "第 9、10 节"),
        ("10", "一句话部署建议", "0:45", "第 9、11 节"),
    ]
    add_cn_table(
        doc,
        ["页码", "必须回答的内容", "时间", "报告证据位置"],
        mapping_rows,
        [800, 3890, 950, 3720],
        aligns=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT,
                WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=8.8,
    )
    add_table_source(doc, "页序和时间依据 Project_3_Robot_Navigation.docx 的 Table 18，总讲解时间为 10:00。")

    add_cn_heading(doc, "C.2 每一页 PPT 的制作与讲解参考", level=2)

    add_cn_slide_heading(doc, 1, "标题、问题、成员与分工", "0:30")
    add_cn_labeled(
        doc,
        "一句话概括问题",
        "我们使用 PPO 训练 MiniGrid 仓库机器人，使其在动态障碍物环境中快速到达目标且不发生碰撞；在这个简单的 6×6 场景中，较简单的 MinigridCustomCNN 比带残差结构的 128 维模型更有效。",
    )
    add_cn_labeled(doc, "页面内容", "项目标题、一句话问题、5 位成员姓名，以及每个人对应的官方分工。每人只写一行，不在这一页展开技术细节。")
    add_cn_labeled(doc, "五人模板", "【姓名1】数据与证据负责人；【姓名2】方法负责人；【姓名3】评估负责人；【姓名4】部署与约束负责人；【姓名5】集成与报告负责人。")
    add_cn_labeled(doc, "报告来源", "封面、Executive Summary、第 1 节和第 10.1 节。")
    add_cn_labeled(doc, "建议画面", "使用 Figure_1.png 作为小型主视觉；本页不解释网络层。")
    add_cn_labeled(doc, "转场句", "“要判断这个系统是否真正有用，我们首先要明确任务要求和可量化指标。”")

    add_cn_slide_heading(doc, 2, "项目任务和必须达到的具体指标", "1:00")
    add_cn_labeled(doc, "任务", "机器人在部分可观测的 6×6 房间中，只能选择左转、右转或前进，需要到达目标，同时避免碰撞和超时冻结。")
    add_cn_labeled(doc, "项目要求中的数值", "每种策略在 200 个留出测试回合上评估；PPO 至少训练 250,000 个环境步；报告 success、collision、freeze、平均回合长度和原始平均回报。项目要求说明，若要部署，碰撞率必须接近于零。")
    add_cn_labeled(doc, "建议写在 PPT 上的验收线", "主要门槛：200 回合碰撞率为 0.000；辅助门槛：冻结率为 0.000，并且平均步数低于 Scripted 基线。0/200 是团队对“effectively zero”的操作化解释，不是要求文档直接规定的唯一阈值。")
    add_cn_labeled(doc, "可比较目标", "本报告复现的 Scripted 平均步数为 36.2，因此 PPO 至少应在保持近零碰撞和冻结的同时优于 36.2 步。")
    add_cn_labeled(doc, "建议画面", "一张 MiniGrid 场景图，加四个大数字：200 episodes、collision 0/200、training ≥250k steps、mean steps <36.2。")

    add_cn_slide_heading(doc, 3, "最简单可行方案及得分", "1:00")
    add_cn_labeled(doc, "最简单方案", "一个少于 15 行的反应式 Scripted 控制器：如果正前方为空或是目标就前进，否则左转。它不使用学习。")
    add_cn_labeled(doc, "复现实验结果", "测试种子 1,000,000–1,000,199，共 200 回合：success 0.995、collision 0.000、freeze 0.005、平均 36.2 步、原始平均回报 0.773。")
    add_cn_labeled(doc, "解释", "Scripted 已经非常安全且成功率很高。因此 PPO 的价值不能只说“能到达”，还必须体现在更少步数、更强能力或更好的泛化上。")
    add_cn_labeled(doc, "报告来源", "第 3.2、7 节，图 2 和结果表。")
    add_cn_labeled(doc, "建议画面", "左侧放三行伪代码，右侧放五个大号指标。")

    add_cn_slide_heading(doc, 4, "整体架构：数据如何产生，动作如何输出", "1:00")
    add_cn_labeled(doc, "推理流程", "MiniGrid 在线生成交互数据；ImgObsWrapper 输出 7×7×3 符号观测；Stable-Baselines3 转为 3×7×7；MinigridCustomCNN 提取 64 维特征；PPO actor–critic 输出动作概率和状态价值 V(s)。")
    add_cn_labeled(doc, "动作路径", "Observation → MinigridCustomCNN → PPO actor–critic → 左转 / 右转 / 前进。实际动作由 PPO 策略直接选择，不调用 Scripted 控制器。")
    add_cn_labeled(doc, "训练循环", "8 个并行环境每轮共收集 2,048 个 transition。batch_size=256、n_epochs=10，因此每轮共有 8 个 mini-batch × 10 轮，即 80 次小批量参数更新。")
    add_cn_labeled(doc, "报告来源", "第 2 节和图 1 解释推理，第 5 节解释训练。")
    add_cn_labeled(doc, "建议画面", "直接复用报告中的架构图；这一页不要堆公式或完整网络参数表。")

    add_cn_slide_heading(doc, 5, "核心决策：简单特征提取器优于残差复杂方案", "1:30")
    add_cn_callout(
        doc,
        "决策结论",
        "最终选择 MinigridCustomCNN，拒绝 EnhancedMinigridCNN128d。原因是 6×6 训练场景过于简单，不需要额外的残差结构和 128 维表示；团队实验中简单模型得到的实际效果更好。",
    )
    add_cn_labeled(doc, "最终模型", "两层卷积（32→64）、BatchNorm、ReLU、全连接 5184→128→64、dropout p=0.2，最终特征维度为 64。")
    add_cn_labeled(doc, "被拒绝方案", "三层卷积、GroupNorm、LeakyReLU、残差捷径和 128 维特征，并配合更大的 actor/critic 网络。")
    add_cn_labeled(doc, "工程原因", "场景中的动态小球需要局部避障，但静态墙主要只是外边界；机器人不需要学习绕过内部货架、封闭通道、迷宫拓扑或长距离全局规划。模型复杂度增加了，但感知问题没有相应变复杂。")
    add_cn_labeled(doc, "证据边界", "当前文件夹记录了两种架构和团队最终选择，但没有保存 CustomCNN 与 EnhancedCNN 的完整数值对比。若队友有原始实验记录，应填入真实数据；否则只把它表述为定性工程决策，不虚构提升幅度。")
    add_cn_labeled(doc, "建议画面", "左右两个模型方框：绿色为最终 CustomCNN，灰色为被拒绝的 residual 128d，中间写“场景复杂度不足以证明模型复杂度合理”。")

    add_cn_slide_heading(doc, 6, "结果：比较四种策略", "1:30")
    add_cn_labeled(doc, "必须比较", "Random、Scripted、原始奖励 PPO、塑形奖励 PPO（最终 CustomCNN）。这是项目要求中的四方法对比；两种 CNN 架构的选择应放在第 5 页。")
    add_cn_table(
        doc,
        ["策略", "成功率", "碰撞率", "冻结率", "平均步数", "原始平均回报", "训练步数"],
        [
            ("Random", "0.000", "1.000", "0.000", "7.4", "−1.000", "0"),
            ("Scripted", "0.995", "0.000", "0.005", "36.2", "0.773", "0"),
            ("PPO—原始奖励", "【待填】", "【待填】", "【待填】", "【待填】", "【待填】", "【待填，≥250k】"),
            ("PPO—塑形奖励 / 最终 CustomCNN", "【待填】", "【待填】", "【待填】", "【待填】", "【待填】", "【待填】"),
        ],
        [1850, 1000, 1120, 950, 1240, 1640, 1560],
        aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                WD_ALIGN_PARAGRAPH.CENTER],
        font_size=8.2,
    )
    add_table_source(doc, "Random 和 Scripted 来自当前代码的复现实验。所有【待填】必须用对应 PPO checkpoint 在留出种子上、按原始环境奖励评估后产生的终端输出替换。")
    add_cn_labeled(doc, "比较句式", "先说明 PPO 相比 36.2 步 Scripted 基线减少了多少步，再分别报告 collision 和 freeze。失败回合很短不能被称为“高效率”。")
    add_cn_labeled(doc, "建议画面", "一张四行结果表，加一个平均步数柱状图；只有填入真实数据后，才高亮最终 CustomCNN 行。")

    add_cn_slide_heading(doc, 7, "哪里失败了，团队学到了什么", "1:00")
    add_cn_labeled(doc, "失败一", "更复杂的 residual 128d 特征提取器没有改善最终任务，因此被放弃。最可能的原因是模型复杂度与简单 6×6 训练分布不匹配。")
    add_cn_labeled(doc, "失败二", "原始奖励较稀疏，可能长时间缺少有效学习信号。塑形奖励加入时间惩罚和距离进展项，但最终仍必须按原始奖励评估，避免只优化塑形分数。")
    add_cn_labeled(doc, "证据管理教训", "当前文件夹没有最终 checkpoint、raw-vs-shaped PPO 数值表和 loss 曲线。完整实验应把模型、种子范围、运行命令、训练步数和评估输出一起保存。")
    add_cn_labeled(doc, "建议画面", "失败 → 诊断 → 决策：复杂模型效果较差 → 场景过于简单 → 保留 CustomCNN，并扩大测试范围。")

    add_cn_slide_heading(doc, 8, "训练场景的局限性", "1:00")
    add_cn_labeled(doc, "核心局限", "只有动态物体会真正干扰路径；静态墙主要包围外边界，不会训练机器人绕过内部货架、托盘、被封锁的通道或迷宫式静态障碍。")
    add_cn_labeled(doc, "尚未证明的能力", "静态障碍绕行、全局路径规划、更大房间、未见过的布局、不同障碍密度和速度、传感器噪声、执行延迟、多机器人协作，以及独立安全屏蔽器下的可靠性。")
    add_cn_labeled(doc, "为什么重要", "策略可能只学会了适用于 6×6 房间的局部反应；当目标不可见、通道堵塞或必须长距离绕行时，这种反应可能失败。")
    add_cn_labeled(doc, "建议画面", "左侧为当前只有边界墙的场景；右侧为带内部货架和封闭通道的未训练仓库，明确标注“not trained”。")

    add_cn_slide_heading(doc, 9, "如果再有三天：提高泛化能力", "0:45")
    add_cn_labeled(doc, "第 1 天—扩展环境", "生成 5×5、随机 6×6、8×8 和 16×16 布局；加入内部静态障碍；随机化起点、终点、障碍数量、速度和 episode seed。")
    add_cn_labeled(doc, "第 2 天—重新训练", "仍以 MinigridCustomCNN 为基线，在混合随机环境上训练。只有当留出测试表明失败来自部分可观测性时，才考虑加入循环记忆，而不是直接扩大 CNN。")
    add_cn_labeled(doc, "第 3 天—未见场景测试", "用不再更新的 checkpoint 在未见布局上按原始奖励测试；报告 success、collision、freeze 和按环境步数上限归一化后的 episode length；加入简单独立动作屏蔽器，并报告 veto rate。")
    add_cn_labeled(doc, "建议验收门槛", "每种留出场景 200 回合零碰撞、freeze ≤1%、success ≥95%，且屏蔽器 veto rate 足够低，证明策略不是一直被安全层“救回来”。这些是建议门槛，不是已经取得的结果。")

    add_cn_slide_heading(doc, 10, "部署建议：目前不建议真实部署", "0:45")
    add_cn_callout(
        doc,
        "一句话结论",
        "目前不建议把该策略部署到真实仓库，因为它只在简单的 6×6 动态障碍场景中训练，尚未证明在未见静态布局中能够保持零碰撞、低冻结，也没有经过独立安全屏蔽器验证。",
        fill="FDECEC",
        accent=RED,
    )
    add_cn_labeled(doc, "现在可以怎样定位", "把本项目定位为成功的仿真概念验证，以及下一轮泛化和安全实验的基线。")
    add_cn_labeled(doc, "重新考虑部署前的条件", "保存最终 checkpoint 和完整评估表；通过未见布局验收；验证外部安全屏蔽器；在目标硬件上测量推理延迟；测试传感器与执行器故障。")
    add_cn_labeled(doc, "收尾句", "简单场景选择简单模型是正确的；下一步最重要的是提高测试难度，而不是继续增加网络复杂度。")

    add_cn_heading(doc, "C.3 五位成员的讲解分配", level=2)
    add_cn_body(doc, "以下安排与项目要求中的五个官方角色对应，保证每位成员至少讲解 1 分钟。排练前请将姓名占位符替换为真实姓名。")
    add_cn_table(
        doc,
        ["成员与官方角色", "负责页", "计划时间", "讲解责任"],
        [
            ("【姓名1】数据与证据负责人", "7、9", "1:45", "失败证据、证据局限和泛化计划"),
            ("【姓名2】方法负责人", "4、5", "2:30", "系统架构以及 CustomCNN 与 residual 模型的选择"),
            ("【姓名3】评估负责人", "3、6", "2:30", "Scripted 基线和四策略结果表"),
            ("【姓名4】部署与约束负责人", "2、8", "2:00", "数值要求和真实仓库局限"),
            ("【姓名5】集成与报告负责人", "1、10", "1:15", "开场、成员分工和最终建议"),
        ],
        [2800, 1200, 1400, 3960],
        aligns=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER,
                WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        font_size=8.8,
    )
    add_table_source(doc, "计划总时间 10:00。项目要求每位成员至少讲解 1 分钟。")

    doc.add_page_break()
    add_cn_heading(doc, "C.4 PPT 定稿前必须补齐的信息", level=2)
    add_cn_table(
        doc,
        ["必须补充的内容", "当前状态", "负责人", "使用位置"],
        [
            ("5 位成员姓名与官方角色对应", "【待填】", "集成负责人", "第 1 页、讲解分配"),
            ("原始奖励 PPO 的 200 回合指标", "当前文件夹没有", "评估负责人", "第 6 页"),
            ("塑形奖励 / 最终 CustomCNN 的 200 回合指标", "当前文件夹没有", "评估负责人", "第 6 页"),
            ("两次 PPO 的训练步数和准确命令", "仅部分记录", "方法负责人", "第 5–7 页"),
            ("最终 ppo_starter.zip checkpoint", "当前文件夹没有", "集成负责人", "复现和答辩"),
            ("CustomCNN 与 EnhancedCNN 的对比证据", "目前只有定性结论", "方法负责人", "第 5 页"),
            ("Loss 曲线及异常解释", "当前文件夹没有", "数据负责人", "第 7 页或答辩"),
            ("在干净环境中一条命令完成运行", "尚未记录", "集成负责人", "答辩"),
        ],
        [3300, 2350, 1650, 2060],
        font_size=8.7,
    )
    add_table_source(doc, "不要用估计值替代缺失实验。项目要求明确指出：无法由提交代码复现的数值不算有效结果。")
    add_cn_callout(
        doc,
        "最终沟通原则",
        "第 5、6、7 页最值得优先完成：第 5 页体现工程判断，第 6 页提供可复现实验数据，第 7 页诚实说明失败和教训。建议先完成并排练这三页，再补其余页面。",
    )

    # Keep the required paragraph after the final table, but collapse it to a
    # one-point hidden line so Word does not place it on an otherwise blank page.
    if doc.paragraphs and not doc.paragraphs[-1].text.strip():
        spacer = doc.paragraphs[-1]
        spacer.paragraph_format.space_before = Pt(0)
        spacer.paragraph_format.space_after = Pt(0)
        spacer.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        spacer.paragraph_format.line_spacing = Pt(1)
        run = spacer.add_run("\u200b")
        run.font.size = Pt(1)
        run.font.hidden = True

    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    append_chinese_mapping()
