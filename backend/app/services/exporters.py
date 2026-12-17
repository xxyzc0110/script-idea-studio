from io import BytesIO

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .local_engine import ART_STYLES

SHOT_HEADERS = [
    "镜号", "时长(s)", "景别", "机位/角度", "运镜", "镜头/焦段", "景深/焦点",
    "光线", "构图", "画面描述", "台词", "音效", "正向提示词", "负向提示词",
]


def build_storyboard_xlsx(shots: list) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "分镜表"
    ws.append(SHOT_HEADERS)
    header_fill = PatternFill("solid", fgColor="1F2937")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for s in shots:
        ws.append([
            s.shot_no, s.duration, s.shot_size, s.camera_angle, s.movement, s.lens,
            s.depth, s.lighting, s.composition, s.description, s.dialogue, s.sfx,
            s.prompt_positive, s.prompt_negative,
        ])
    widths = [10, 8, 8, 10, 8, 14, 16, 28, 10, 36, 20, 20, 40, 26]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    bio = BytesIO()
    wb.save(bio)
    return bio.getvalue()


def _set_font(run, name="微软雅黑", size=10.5):
    run.font.name = name
    run.font.size = Pt(size)
    rpr = run._element
    rpr.rPr.rFonts.set(qn("w:eastAsia"), name)


def _add_para(doc, text, bold=False, style=None, size=10.5):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    run = p.add_run(text or "")
    run.bold = bold
    _set_font(run, size=size)
    return p


def build_settings_docx(project, characters: list, scenes: list, props: list, beats: list, episodes: dict | None = None) -> bytes:
    doc = Document()
    title = doc.add_heading(f"{project.title} · 设定集", level=0)
    for run in title.runs:
        _set_font(run, size=22)

    info = (
        f"题材：{project.genre}｜集数：{project.episode_count}｜单集时长：{project.episode_minutes} 分钟｜"
        f"画风预设：{project.art_style}"
    )
    _add_para(doc, info)
    if project.synopsis:
        _add_para(doc, f"项目简介：{project.synopsis}")

    doc.add_heading("一、人物卡", level=1)
    if not characters:
        _add_para(doc, "暂无人物卡。")
    for c in characters:
        doc.add_heading(f"{c.name}（{c.role or '角色'}）", level=2)
        _add_para(doc, f"形容描述：{c.appearance}")
        _add_para(doc, f"神态：{c.expression}")
        _add_para(doc, f"肢体：{c.body_language}")
        _add_para(doc, f"体感：{c.physical}")
        _add_para(doc, f"心理感受：{c.psychology}")
        arc = "；".join(f"{a.get('stage', '')}：{a.get('state', '')}" for a in (c.arc or []))
        if arc:
            _add_para(doc, f"人物弧光：{arc}")
        rel = "；".join(
            f"{r.get('target', '')}（{r.get('relation', '')}，信息差：{r.get('info_gap', '')}）"
            for r in (c.relations or [])
        )
        if rel:
            _add_para(doc, f"关系图：{rel}")
        snap = c.snapshot or {}
        if snap:
            _add_para(doc, "状态快照：" + "，".join(f"{k}：{v}" for k, v in snap.items()))

    doc.add_heading("二、场景卡", level=1)
    if not scenes:
        _add_para(doc, "暂无场景卡。")
    for s in scenes:
        doc.add_heading(s.name, level=2)
        if s.tags:
            _add_para(doc, "标签：" + "、".join(s.tags))
        for k, v in (s.elements or {}).items():
            _add_para(doc, f"{k}：{v}")
        for v in (s.variants or []):
            _add_para(doc, f"状态变体「{v.get('name', '')}」：" + "；".join(
                f"{k}→{val}" for k, val in (v.get("overrides") or {}).items()
            ))

    doc.add_heading("三、道具卡", level=1)
    if not props:
        _add_para(doc, "暂无道具卡。")
    for p in props:
        doc.add_heading(p.name, level=2)
        _add_para(doc, f"别称：{p.alias}｜材质与尺寸：{p.material_size}｜剧情作用：{p.narrative_role}")
        _add_para(doc, f"外观：{p.appearance}")
        _add_para(doc, f"功能用途：{p.function}")
        _add_para(doc, f"首次出现：{p.first_appearance}")
        seq = "；".join(f"{x.get('at', '')}：{x.get('state', '')}" for x in (p.state_sequence or []))
        if seq:
            _add_para(doc, f"状态序列：{seq}")
        if p.related_characters:
            _add_para(doc, "关联人物：" + "、".join(p.related_characters))

    doc.add_heading("四、事件点", level=1)
    if not beats:
        _add_para(doc, "暂无事件点。")
    for b in beats:
        doc.add_heading(f"{b.function_tag}｜{b.title}", level=2)
        _add_para(doc, f"触发事件：{b.trigger_event}")
        _add_para(doc, f"冲突升级：{b.conflict_escalation}")
        _add_para(doc, f"人物动机：{b.motivation}")
        _add_para(doc, f"代价：{b.cost}")
        _add_para(doc, f"后续影响：{b.impact}")
        _add_para(doc, f"伏笔动作：{b.payoff}")

    doc.add_heading("附：画风预设参考", level=1)
    for name, params in ART_STYLES.items():
        _add_para(doc, f"{name}：{'、'.join(params)}")

    bio = BytesIO()
    doc.save(bio)
    return bio.getvalue()
