"""随机配对提示词接口：场景空镜 + 人物六视图 + 配对画面。"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from ..services import prompt_library

router = APIRouter(prefix="/api/prompt", tags=["prompt"])


@router.get("/random")
def random_prompt(
    seed: Optional[int] = Query(default=None, description="随机种子，相同种子结果可复现"),
    scene_id: Optional[str] = Query(default=None, description="固定场景模板 id"),
    character_id: Optional[str] = Query(default=None, description="固定人物模板 id"),
):
    try:
        return prompt_library.generate(seed=seed, scene_id=scene_id, character_id=character_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/options")
def prompt_options():
    return prompt_library.options()
