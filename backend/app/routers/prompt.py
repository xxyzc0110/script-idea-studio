"""随机配对提示词接口：场景空镜 + 人物六视图 + 配对画面 + 自定义模板组。"""

import re
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..helpers import as_dict
from ..models import PromptGroup
from ..schemas import PromptGroupPayload
from ..services import prompt_library
from .materials import ALLOWED as MATERIAL_ALLOWED, MAX_UPLOAD, _decode

router = APIRouter(prefix="/api/prompt", tags=["prompt"])

# 候选提示词区块的标题行：中文序号（一、）、括号序号（（一））、第X节、
# 多级编号（4.1 xxx）、单级编号（1. xxx / 1、xxx / 1.5 不匹配避免误伤尺寸）
_HEADING_RE = re.compile(
    r"^(?:"
    r"[一二三四五六七八九十]+[、.．]"
    r"|[（(][一二三四五六七八九十]+[)）]"
    r"|第[一二三四五六七八九十百0-9]+[章节部分篇]"
    r"|\d+(?:\.\d+)+\s+"
    r"|\d+[、．]\s*"
    r"|\d+\.(?!\d)\s*"
    r")"
)


def _clean_block(lines: list[str]) -> str:
    return "\n".join(line for line in lines if line.strip() and line.strip() != "代码块").strip()


def _split_blocks(text: str) -> list[dict]:
    """把文档按标题行切分成候选提示词区块；没有结构化标题时返回空列表。"""
    lines = [line.rstrip() for line in text.splitlines()]
    blocks: list[dict] = []
    title: Optional[str] = None
    body: list[str] = []

    def flush() -> None:
        nonlocal title, body
        if title is not None:
            content = _clean_block(body)
            if len(content) >= 20:
                blocks.append({"title": title, "content": content[:20000]})
        title = None
        body = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        probe = re.sub(r"^#{1,6}\s*", "", stripped)
        if _HEADING_RE.match(probe) and len(stripped) <= 80:
            flush()
            title = probe.strip()
            continue
        if title is not None:
            body.append(stripped)
    flush()
    return blocks[:30]


@router.post("/extract")
async def extract_prompt_file(file: UploadFile = File(...)):
    """上传文档（txt/md/docx/pdf），识别并提取其中的提示词文字。"""
    filename = file.filename or "未命名文件"
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""
    if ext not in MATERIAL_ALLOWED:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型：{ext or '未知'}，仅支持 docx/txt/md/pdf")
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=400, detail="文件过大，最大支持 20MB")
    try:
        text = _decode(filename, data).replace("\r\n", "\n").replace("\r", "\n")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"文件解析失败：{exc}") from exc
    # 去掉每行首尾空白与多余空行
    cleaned = "\n".join(line.strip() for line in text.splitlines())
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="未能从文件中解析出文本内容，请确认文档不是扫描图片/空文件")
    blocks = _split_blocks(cleaned)
    title_hint = filename.rsplit(".", 1)[0].strip()
    generic = {"doc", "document", "untitled", "new", "新建", "未命名", "未命名文档", "新建 microsoft word 文档"}
    if (not title_hint or title_hint.lower() in generic or len(title_hint) <= 2) and blocks:
        title_hint = blocks[0]["title"]
    return {
        "filename": filename,
        "text": cleaned[:200000],
        "length": len(cleaned),
        "title_hint": title_hint,
        "blocks": blocks,
    }


def _custom_groups(db: Session, kind: str) -> list[dict]:
    rows = db.query(PromptGroup).filter(PromptGroup.kind == kind).order_by(PromptGroup.id.asc()).all()
    return [
        {
            "id": f"custom-{row.id}",
            "name": row.name,
            "summary": row.summary,
            "prompt": row.prompt,
            "negative": row.negative,
            "pair_desc": row.pair_desc,
        }
        for row in rows
    ]


@router.get("/random")
def random_prompt(
    seed: Optional[int] = Query(default=None, description="随机种子，相同种子结果可复现"),
    scene_id: Optional[str] = Query(default=None, description="固定场景模板 id"),
    character_id: Optional[str] = Query(default=None, description="固定人物模板 id"),
    db: Session = Depends(get_db),
):
    try:
        return prompt_library.generate(
            seed=seed,
            scene_id=scene_id,
            character_id=character_id,
            custom_scenes=_custom_groups(db, "scene"),
            custom_characters=_custom_groups(db, "character"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/options")
def prompt_options(db: Session = Depends(get_db)):
    return prompt_library.options(
        custom_scenes=_custom_groups(db, "scene"),
        custom_characters=_custom_groups(db, "character"),
    )


@router.get("/groups")
def list_groups(
    kind: Optional[str] = Query(default=None, description="scene 或 character，不传返回全部"),
    db: Session = Depends(get_db),
):
    query = db.query(PromptGroup)
    if kind:
        query = query.filter(PromptGroup.kind == kind)
    rows = query.order_by(PromptGroup.id.desc()).all()
    return {
        "groups": [as_dict(row) for row in rows],
        "builtin": {"scenes": len(prompt_library.SCENES), "characters": len(prompt_library.CHARACTERS)},
    }


@router.post("/groups", status_code=201)
def create_group(payload: PromptGroupPayload, db: Session = Depends(get_db)):
    data = payload.model_dump()
    data["name"] = data["name"].strip()
    data["prompt"] = data["prompt"].strip()
    if not data["name"] or not data["prompt"]:
        raise HTTPException(status_code=400, detail="组名称与提示词正文不能为空")
    group = PromptGroup(**data)
    db.add(group)
    db.commit()
    db.refresh(group)
    return as_dict(group)


@router.delete("/groups/{group_id}")
def delete_group(group_id: int, db: Session = Depends(get_db)):
    group = db.get(PromptGroup, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="模板组不存在")
    db.delete(group)
    db.commit()
    return {"ok": True}
