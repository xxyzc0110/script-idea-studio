from __future__ import annotations

from io import BytesIO

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..helpers import as_dict, as_list
from ..models import Beat, Chapter, Character, Material, Project, Prop, Scene
from ..schemas import MaterialCreate, MaterialTextUpdate, ReconstructRequest
from ..services import ai

router = APIRouter(prefix="/api", tags=["materials"])

MAX_UPLOAD = 20 * 1024 * 1024
ALLOWED = {".txt", ".md", ".markdown", ".docx", ".pdf"}


def _parse_docx(data: bytes) -> str:
    from docx import Document
    doc = Document(BytesIO(data))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _parse_pdf(data: bytes) -> str:
    from pypdf import PdfReader
    reader = PdfReader(BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _parse_text(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="ignore")


def _decode(filename: str, data: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".docx"):
        return _parse_docx(data)
    if lower.endswith(".pdf"):
        return _parse_pdf(data)
    return _parse_text(data)


def _get_material(db: Session, mid: int) -> Material:
    material = db.get(Material, mid)
    if not material:
        raise HTTPException(status_code=404, detail="素材不存在")
    return material


@router.get("/projects/{pid}/materials")
def list_materials(pid: int, db: Session = Depends(get_db)):
    return as_list(
        db.query(Material).filter(Material.project_id == pid).order_by(Material.id.desc()).all()
    )


@router.post("/projects/{pid}/materials", status_code=201)
def create_material(pid: int, payload: MaterialCreate, db: Session = Depends(get_db)):
    project = db.get(Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    material = Material(**payload.model_dump(), project_id=pid)
    db.add(material)
    db.commit()
    db.refresh(material)
    return as_dict(material)


@router.post("/projects/{pid}/materials/upload", status_code=201)
async def upload_material(
    pid: int,
    file: UploadFile = File(...),
    name: str | None = Form(None),
    copyright_source: str = Form("team"),
    db: Session = Depends(get_db),
):
    project = db.get(Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    filename = file.filename or "未命名.txt"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ".txt"
    if ext not in ALLOWED:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型：{ext}，仅支持 docx/txt/md/pdf")
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="文件超过 20MB 上限")
    content = _decode(filename, data)
    if not content.strip():
        raise HTTPException(status_code=400, detail="未能从文件中解析出文本内容")
    material = Material(
        project_id=pid,
        name=name or filename,
        format=ext.lstrip("."),
        content=content,
        copyright_source=copyright_source,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return as_dict(material)


@router.get("/materials/{mid}")
def get_material(mid: int, db: Session = Depends(get_db)):
    return as_dict(_get_material(db, mid))


@router.patch("/materials/{mid}")
def update_material(mid: int, payload: MaterialTextUpdate, db: Session = Depends(get_db)):
    material = _get_material(db, mid)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(material, k, v)
    db.commit()
    db.refresh(material)
    return as_dict(material)


@router.delete("/materials/{mid}")
def delete_material(mid: int, db: Session = Depends(get_db)):
    material = _get_material(db, mid)
    chapters = db.query(Chapter).filter(Chapter.material_id == mid).all()
    for ch in chapters:
        db.query(Beat).filter(Beat.chapter_id == ch.id).delete()
        db.delete(ch)
    db.delete(material)
    db.commit()
    return {"ok": True}


@router.post("/materials/{mid}/decompose")
async def decompose_material(mid: int, db: Session = Depends(get_db)):
    material = _get_material(db, mid)
    project = db.get(Project, material.project_id)
    if not material.content.strip():
        raise HTTPException(status_code=400, detail="素材内容为空，无法拆解，请先粘贴或上传文本")
    known = [c.name for c in db.query(Character).filter(Character.project_id == project.id).all()]
    data, engine = await ai.decompose(
        text=material.content, title=material.name, known_names=known, genre=project.genre
    )

    # 替换该素材此前生成的章节与事件点
    old_chapters = db.query(Chapter).filter(Chapter.material_id == material.id).all()
    for ch in old_chapters:
        db.query(Beat).filter(Beat.chapter_id == ch.id).delete()
        db.delete(ch)
    db.flush()

    max_order = -1
    for ch in db.query(Chapter).filter(Chapter.project_id == project.id).all():
        max_order = max(max_order, ch.order_index or 0)

    chapters = data.get("chapters") or []
    beats = data.get("beats") or []
    created_chapters = []
    for i, ch_data in enumerate(chapters):
        chapter = Chapter(
            project_id=project.id,
            material_id=material.id,
            order_index=max_order + 1 + i,
            title=ch_data.get("title") or f"第{i + 1}章",
            content=ch_data.get("content") or "",
            summary=ch_data.get("summary") or "",
            time_span=ch_data.get("time_span") or "",
            main_event=ch_data.get("main_event") or "",
        )
        db.add(chapter)
        db.flush()
        created_chapters.append(chapter)

    created_beats = []
    beat_order = max([b.order_index for b in db.query(Beat).filter(Beat.project_id == project.id).all()] or [0]) + 1
    for i, b_data in enumerate(beats):
        chapter_id = None
        ci = b_data.get("chapter_index")
        if created_chapters:
            if isinstance(ci, int) and 0 <= ci < len(created_chapters):
                chapter_id = created_chapters[ci].id
            else:
                target = created_chapters[min(i * len(created_chapters) // max(1, len(beats)), len(created_chapters) - 1)]
                chapter_id = target.id
        beat = Beat(
            project_id=project.id,
            chapter_id=chapter_id,
            order_index=beat_order + i,
            function_tag=b_data.get("function_tag") or "日常铺垫",
            title=b_data.get("title") or f"事件点 {i + 1}",
            trigger_event=b_data.get("trigger_event") or "",
            conflict_escalation=b_data.get("conflict_escalation") or "",
            motivation=b_data.get("motivation") or "",
            cost=b_data.get("cost") or "",
            impact=b_data.get("impact") or "",
            payoff=b_data.get("payoff") or "",
            score=int(b_data.get("score") or 0),
            risk=b_data.get("risk") or "",
            status="selected",
            source_type="decompose",
        )
        db.add(beat)
        created_beats.append(beat)
    db.flush()

    material.summary = data.get("summary") or material.summary
    material.status = "decomposed"

    # 去重入库人物/场景/道具
    existing_chars = {c.name for c in db.query(Character).filter(Character.project_id == project.id).all()}
    new_chars = 0
    for c_data in data.get("characters") or []:
        cname = (c_data.get("name") or "").strip()
        if not cname or cname in existing_chars:
            continue
        existing_chars.add(cname)
        db.add(Character(
            project_id=project.id, name=cname, role=c_data.get("role") or "",
            age=str(c_data.get("age") or ""), appearance=c_data.get("appearance") or "",
            expression=c_data.get("expression") or "", body_language=c_data.get("body_language") or "",
            physical=c_data.get("physical") or "", psychology=c_data.get("psychology") or "",
            arc=c_data.get("arc") or [], relations=c_data.get("relations") or [],
            snapshot=c_data.get("snapshot") or {},
        ))
        new_chars += 1

    existing_scenes = {s.name for s in db.query(Scene).filter(Scene.project_id == project.id).all()}
    new_scenes = 0
    for s_data in data.get("scenes") or []:
        sname = (s_data.get("name") or "").strip()
        if not sname or sname in existing_scenes:
            continue
        existing_scenes.add(sname)
        db.add(Scene(
            project_id=project.id, name=sname, tags=s_data.get("tags") or [],
            elements=s_data.get("elements") or {}, variants=s_data.get("variants") or [],
        ))
        new_scenes += 1

    existing_props = {p.name for p in db.query(Prop).filter(Prop.project_id == project.id).all()}
    new_props = 0
    for p_data in data.get("props") or []:
        pname = (p_data.get("name") or "").strip()
        if not pname or pname in existing_props:
            continue
        existing_props.add(pname)
        db.add(Prop(
            project_id=project.id, name=pname, alias=p_data.get("alias") or "",
            appearance=p_data.get("appearance") or "", material_size=p_data.get("material_size") or "",
            function=p_data.get("function") or "", narrative_role=p_data.get("narrative_role") or "线索",
            first_appearance=p_data.get("first_appearance") or "",
            state_sequence=p_data.get("state_sequence") or [],
            related_characters=p_data.get("related_characters") or [],
        ))
        new_props += 1

    db.commit()
    return {
        "engine": engine,
        "summary": data.get("summary"),
        "chapters": as_list(created_chapters),
        "beats": as_list(created_beats),
        "characters_created": new_chars,
        "scenes_created": new_scenes,
        "props_created": new_props,
    }


@router.post("/materials/{mid}/reconstruct")
async def reconstruct_material(mid: int, payload: ReconstructRequest, db: Session = Depends(get_db)):
    material = _get_material(db, mid)
    result, engine = await ai.reconstruct(
        text=material.content, mode=payload.mode, instruction=payload.instruction, title=material.name
    )
    result["engine"] = engine
    return result

