"""随机配对提示词接口：场景空镜 + 人物六视图 + 配对画面 + 自定义模板组。"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..helpers import as_dict
from ..models import PromptGroup
from ..schemas import PromptGroupPayload
from ..services import prompt_library

router = APIRouter(prefix="/api/prompt", tags=["prompt"])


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
