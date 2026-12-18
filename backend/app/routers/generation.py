from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..helpers import as_dict, as_list
from ..models import Beat, Chapter, Character, Prediction, Project, Prop, Scene, Shot
from ..schemas import (
    BeatPayload,
    BeatUpdate,
    CharacterPayload,
    CharacterUpdate,
    ChooseRequest,
    GenerateRequest,
    PredictionRequest,
    PropPayload,
    PropUpdate,
    ScenePayload,
    SceneUpdate,
    ShotUpdate,
)
from ..services import ai
from ..services.local_engine import ART_STYLES

router = APIRouter(prefix="/api", tags=["generation"])


def _project(db: Session, pid: int) -> Project:
    project = db.get(Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def _base_context(db: Session, project: Project) -> dict:
    pid = project.id
    chapters = db.query(Chapter).filter(Chapter.project_id == pid).order_by(Chapter.order_index).all()
    chars = db.query(Character).filter(Character.project_id == pid).order_by(Character.id).all()
    scenes = db.query(Scene).filter(Scene.project_id == pid).all()
    props = db.query(Prop).filter(Prop.project_id == pid).all()
    beats = db.query(Beat).filter(Beat.project_id == pid).order_by(Beat.order_index).all()
    return {
        "title": project.title,
        "genre": project.genre,
        "art_style": project.art_style,
        "art_style_params": ART_STYLES.get(project.art_style, []),
        "episode_count": project.episode_count,
        "synopsis": project.synopsis,
        "chapters": [
            {"title": c.title, "summary": c.summary, "main_event": c.main_event, "time_span": c.time_span}
            for c in chapters[-4:]
        ],
        "characters": [
            {
                "name": c.name, "role": c.role, "appearance": c.appearance,
                "expression": c.expression, "body_language": c.body_language,
                "physical": c.physical, "psychology": c.psychology, "snapshot": c.snapshot,
            }
            for c in chars
        ],
        "scenes": [{"name": s.name, "tags": s.tags, "elements": s.elements} for s in scenes],
        "props": [
            {"name": p.name, "function": p.function, "narrative_role": p.narrative_role}
            for p in props
        ],
        "beats": [
            {"function_tag": b.function_tag, "title": b.title, "trigger_event": b.trigger_event, "payoff": b.payoff}
            for b in beats[-6:]
        ],
    }


# ---------------- 走向推演 ----------------

@router.post("/projects/{pid}/predictions", status_code=201)
async def predict(pid: int, payload: PredictionRequest, db: Session = Depends(get_db)):
    project = _project(db, pid)
    base = _base_context(db, project)
    chars = db.query(Character).filter(Character.project_id == pid).all()
    beats = db.query(Beat).filter(Beat.project_id == pid).order_by(Beat.order_index).all()
    ctx = {
        **base,
        "episode": project.episode_count,
        "novelty": payload.novelty,
        "core_conflict": payload.core_conflict or project.synopsis or project.title,
        "constraints": payload.constraints,
        "names": [c.name for c in chars],
        "recent_summaries": [c["summary"] for c in base["chapters"] if c.get("summary")],
        "character_states": [{"name": c.name, "role": c.role, **c.snapshot} for c in chars],
        "open_payoffs": [b.payoff for b in beats if b.payoff][-5:],
        "used_tags": sorted({b.function_tag for b in beats}),
        "existing_scenes": [s["name"] for s in base["scenes"]],
        "names": [c.name for c in chars],
        "extra_context": payload.extra_context,
    }
    anchor = db.get(Beat, payload.anchor_beat_id) if payload.anchor_beat_id else None
    if anchor:
        ctx["anchor"] = as_dict(anchor)
    count = _clamp(payload.count, 1, 6)
    candidates, engine = await ai.predict(ctx, count=count, novelty=payload.novelty)
    prediction = Prediction(
        project_id=pid,
        anchor_beat_id=payload.anchor_beat_id,
        core_conflict=ctx["core_conflict"],
        constraints=payload.constraints,
        novelty=payload.novelty,
        context=ctx,
        candidates=candidates,
        engine=engine,
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)
    return as_dict(prediction)


def _body_context(db: Session, beat: Beat) -> dict:
    """构造正文生成所需的上下文：项目、章节、人物、场景与前后事件点。"""
    project = _project(db, beat.project_id)
    chapter = db.get(Chapter, beat.chapter_id) if beat.chapter_id else None
    chars = db.query(Character).filter(Character.project_id == project.id).order_by(Character.id).all()
    scenes = db.query(Scene).filter(Scene.project_id == project.id).all()
    prev = (
        db.query(Beat)
        .filter(Beat.project_id == project.id, Beat.order_index < beat.order_index)
        .order_by(Beat.order_index.desc())
        .limit(3)
        .all()
    )
    prev = list(reversed(prev))
    nxt = (
        db.query(Beat)
        .filter(Beat.project_id == project.id, Beat.order_index > beat.order_index)
        .order_by(Beat.order_index.asc())
        .first()
    )
    return {
        "project": {
            "title": project.title,
            "genre": project.genre,
            "art_style": project.art_style,
            "episode_count": project.episode_count,
            "synopsis": project.synopsis,
        },
        "chapter": {
            "title": chapter.title if chapter else "",
            "summary": chapter.summary if chapter else "",
        },
        "beat": {
            "function_tag": beat.function_tag,
            "title": beat.title,
            "trigger_event": beat.trigger_event,
            "conflict_escalation": beat.conflict_escalation,
            "motivation": beat.motivation,
            "cost": beat.cost,
            "impact": beat.impact,
            "payoff": beat.payoff,
            "risk": beat.risk,
        },
        "characters": [
            {
                "name": c.name,
                "role": c.role,
                "appearance": c.appearance,
                "expression": c.expression,
                "body_language": c.body_language,
                "physical": c.physical,
                "psychology": c.psychology,
                "snapshot": c.snapshot,
            }
            for c in chars
        ],
        "scenes": [{"name": s.name, "tags": s.tags, "elements": s.elements} for s in scenes],
        "previous_beats": [
            {"title": b.title, "trigger_event": b.trigger_event, "impact": b.impact} for b in prev
        ],
        "next_beat": {"title": nxt.title, "trigger_event": nxt.trigger_event} if nxt else None,
    }


def _linked_beat(db: Session, prediction: Prediction) -> Beat | None:
    beat = (
        db.query(Beat)
        .filter(Beat.prediction_id == prediction.id)
        .order_by(Beat.id.desc())
        .first()
    )
    if beat is not None or prediction.chosen_index is None:
        return beat
    candidates = prediction.candidates or []
    idx = prediction.chosen_index
    if idx < 0 or idx >= len(candidates):
        return None
    title = (candidates[idx] or {}).get("title") or ""
    # 兼容旧数据：此前锁定的事件点没有记录 prediction_id，按标题回填关联。
    beat = (
        db.query(Beat)
        .filter(
            Beat.project_id == prediction.project_id,
            Beat.source_type == "prediction",
            Beat.prediction_id.is_(None),
            Beat.title == title,
        )
        .order_by(Beat.id.desc())
        .first()
    )
    if beat is not None:
        beat.prediction_id = prediction.id
        db.flush()
    return beat


@router.get("/projects/{pid}/predictions")
def list_predictions(pid: int, db: Session = Depends(get_db)):
    _project(db, pid)
    rows = (
        db.query(Prediction)
        .filter(Prediction.project_id == pid)
        .order_by(Prediction.id.desc())
        .all()
    )
    items = []
    for prediction in rows:
        item = as_dict(prediction)
        beat = _linked_beat(db, prediction)
        item["beat"] = as_dict(beat) if beat else None
        items.append(item)
    db.commit()
    return items


@router.get("/predictions/{pred_id}")
def get_prediction(pred_id: int, db: Session = Depends(get_db)):
    prediction = db.get(Prediction, pred_id)
    if not prediction:
        raise HTTPException(status_code=404, detail="推演记录不存在")
    return as_dict(prediction)


@router.post("/predictions/{pred_id}/choose")
async def choose_prediction(pred_id: int, payload: ChooseRequest, db: Session = Depends(get_db)):
    prediction = db.get(Prediction, pred_id)
    if not prediction:
        raise HTTPException(status_code=404, detail="推演记录不存在")
    candidates = prediction.candidates or []
    if payload.candidate_index < 0 or payload.candidate_index >= len(candidates):
        raise HTTPException(status_code=400, detail="候选走向序号越界")
    cand = candidates[payload.candidate_index]

    # 幂等：已经锁定过事件点的推演，再次锁定只重新生成正文，不重复创建事件点。
    linked = _linked_beat(db, prediction)
    if linked is not None:
        if prediction.chosen_index is not None and prediction.chosen_index != payload.candidate_index:
            raise HTTPException(status_code=400, detail="该推演记录已锁定事件点")
        prediction.chosen_index = payload.candidate_index
        body, engine = await ai.write_body(_body_context(db, linked), min_chars=400)
        linked.body = body
        db.commit()
        db.refresh(linked)
        db.refresh(prediction)
        return {"beat": as_dict(linked), "prediction": as_dict(prediction), "engine": engine}

    chapter_id = None
    if prediction.anchor_beat_id:
        anchor = db.get(Beat, prediction.anchor_beat_id)
        if anchor:
            chapter_id = anchor.chapter_id
    if chapter_id is None:
        last_chapter = (
            db.query(Chapter)
            .filter(Chapter.project_id == prediction.project_id)
            .order_by(Chapter.order_index.desc())
            .first()
        )
        if last_chapter:
            chapter_id = last_chapter.id
        else:
            chapter = Chapter(
                project_id=prediction.project_id, title="推演", order_index=0, content="", summary=""
            )
            db.add(chapter)
            db.flush()
            chapter_id = chapter.id

    all_beats = db.query(Beat).filter(Beat.project_id == prediction.project_id).all()
    order = max([b.order_index for b in all_beats] or [0]) + 1
    beat = Beat(
        project_id=prediction.project_id,
        chapter_id=chapter_id,
        order_index=order,
        function_tag=cand.get("function_tag") or "推演",
        title=cand.get("title") or "推演事件",
        trigger_event=cand.get("trigger_event") or "",
        conflict_escalation=cand.get("conflict_escalation") or "",
        motivation=cand.get("motivation") or "",
        cost=cand.get("cost") or "",
        impact=cand.get("impact") or "",
        payoff=cand.get("payoff") or "",
        score=int(cand.get("score") or 0),
        risk=cand.get("risk") or "",
        status="selected",
        source_type="prediction",
        prediction_id=prediction.id,
    )
    db.add(beat)
    prediction.chosen_index = payload.candidate_index
    db.flush()

    chapter = db.get(Chapter, chapter_id) if chapter_id else None
    if chapter is not None:
        later_ids = [
            c.id
            for c in db.query(Chapter)
            .filter(Chapter.project_id == prediction.project_id, Chapter.order_index > chapter.order_index)
            .all()
        ]
        if later_ids:
            db.query(Beat).filter(
                Beat.chapter_id.in_(later_ids),
                Beat.status == "selected",
                Beat.source_type == "prediction",
            ).update({"status": "needs_recalc"}, synchronize_session=False)

    # 选定为事件点后，立即生成这个事件点可能的正文（至少 400 字）。
    body, engine = await ai.write_body(_body_context(db, beat), min_chars=400)
    beat.body = body
    db.commit()
    db.refresh(beat)
    db.refresh(prediction)
    return {"beat": as_dict(beat), "prediction": as_dict(prediction), "engine": engine}


# ---------------- 事件点 ----------------

@router.get("/projects/{pid}/beats")
def list_beats(pid: int, db: Session = Depends(get_db)):
    _project(db, pid)
    return as_list(
        db.query(Beat).filter(Beat.project_id == pid).order_by(Beat.order_index, Beat.id).all()
    )


@router.post("/projects/{pid}/beats", status_code=201)
def create_beat(pid: int, payload: BeatPayload, db: Session = Depends(get_db)):
    _project(db, pid)
    all_beats = db.query(Beat).filter(Beat.project_id == pid).all()
    order = max([b.order_index for b in all_beats] or [0]) + 1
    data = payload.model_dump()
    beat = Beat(project_id=pid, order_index=order, status="selected", **data)
    db.add(beat)
    db.commit()
    db.refresh(beat)
    return as_dict(beat)


@router.patch("/beats/{bid}")
def update_beat(bid: int, payload: BeatUpdate, db: Session = Depends(get_db)):
    beat = db.get(Beat, bid)
    if not beat:
        raise HTTPException(status_code=404, detail="事件点不存在")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(beat, k, v)
    db.commit()
    db.refresh(beat)
    return as_dict(beat)


@router.post("/beats/{bid}/write_body")
async def write_beat_body(bid: int, db: Session = Depends(get_db)):
    """为指定事件点生成（或重新生成）可能的正文内容，至少 400 字。"""
    beat = db.get(Beat, bid)
    if not beat:
        raise HTTPException(status_code=404, detail="事件点不存在")
    body, engine = await ai.write_body(_body_context(db, beat), min_chars=400)
    beat.body = body
    db.commit()
    db.refresh(beat)
    return {"beat": as_dict(beat), "body": beat.body, "length": len(beat.body), "engine": engine}


@router.post("/beats/{bid}/revert")
def revert_beat(bid: int, db: Session = Depends(get_db)):
    beat = db.get(Beat, bid)
    if not beat:
        raise HTTPException(status_code=404, detail="事件点不存在")
    beat.status = "archived"
    db.commit()
    db.refresh(beat)
    return as_dict(beat)


@router.delete("/beats/{bid}")
def delete_beat(bid: int, db: Session = Depends(get_db)):
    beat = db.get(Beat, bid)
    if not beat:
        raise HTTPException(status_code=404, detail="事件点不存在")
    db.delete(beat)
    db.commit()
    return {"ok": True}


# ---------------- 人物 ----------------

@router.get("/projects/{pid}/characters")
def list_characters(pid: int, db: Session = Depends(get_db)):
    _project(db, pid)
    return as_list(
        db.query(Character).filter(Character.project_id == pid).order_by(Character.id).all()
    )


@router.post("/projects/{pid}/characters", status_code=201)
def create_character(pid: int, payload: CharacterPayload, db: Session = Depends(get_db)):
    _project(db, pid)
    data = payload.model_dump()
    data["arc"] = data.get("arc") or []
    data["relations"] = data.get("relations") or []
    data["snapshot"] = data.get("snapshot") or {}
    char = Character(project_id=pid, **data)
    db.add(char)
    db.commit()
    db.refresh(char)
    return as_dict(char)


@router.post("/projects/{pid}/characters/generate")
async def generate_characters(pid: int, payload: GenerateRequest, db: Session = Depends(get_db)):
    project = _project(db, pid)
    base = _base_context(db, project)
    existing = {c.name for c in db.query(Character).filter(Character.project_id == pid).all()}
    ctx = {**base, "instruction": payload.instruction, "existing_names": sorted(existing)}
    count = _clamp(payload.count or 3, 1, 8)
    items, engine = await ai.generate_characters(ctx, count=count)
    created = []
    for item in items:
        name = (item.get("name") or "").strip()
        if not name or name in existing:
            continue
        existing.add(name)
        char = Character(
            project_id=pid,
            name=name,
            alias=item.get("alias") or "",
            role=item.get("role") or "",
            age=str(item.get("age") or ""),
            appearance=item.get("appearance") or "",
            expression=item.get("expression") or "",
            body_language=item.get("body_language") or "",
            physical=item.get("physical") or "",
            psychology=item.get("psychology") or "",
            arc=item.get("arc") or [],
            relations=item.get("relations") or [],
            snapshot=item.get("snapshot") or {},
        )
        db.add(char)
        created.append(char)
    db.commit()
    for char in created:
        db.refresh(char)
    return {"engine": engine, "items": as_list(created), "created": len(created)}


@router.patch("/characters/{cid}")
def update_character(cid: int, payload: CharacterUpdate, db: Session = Depends(get_db)):
    char = db.get(Character, cid)
    if not char:
        raise HTTPException(status_code=404, detail="人物不存在")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(char, k, v)
    db.commit()
    db.refresh(char)
    return as_dict(char)


@router.delete("/characters/{cid}")
def delete_character(cid: int, db: Session = Depends(get_db)):
    char = db.get(Character, cid)
    if not char:
        raise HTTPException(status_code=404, detail="人物不存在")
    db.delete(char)
    db.commit()
    return {"ok": True}


# ---------------- 场景 ----------------

@router.get("/projects/{pid}/scenes")
def list_scenes(pid: int, db: Session = Depends(get_db)):
    _project(db, pid)
    return as_list(db.query(Scene).filter(Scene.project_id == pid).order_by(Scene.id).all())


@router.post("/projects/{pid}/scenes", status_code=201)
def create_scene(pid: int, payload: ScenePayload, db: Session = Depends(get_db)):
    _project(db, pid)
    scene = Scene(project_id=pid, **payload.model_dump())
    db.add(scene)
    db.commit()
    db.refresh(scene)
    return as_dict(scene)


@router.post("/projects/{pid}/scenes/generate")
async def generate_scenes(pid: int, payload: GenerateRequest, db: Session = Depends(get_db)):
    project = _project(db, pid)
    base = _base_context(db, project)
    existing = {s.name for s in db.query(Scene).filter(Scene.project_id == pid).all()}
    ctx = {
        **base,
        "instruction": payload.instruction,
        "existing_names": sorted(existing),
        "existing_scenes": base["scenes"],
        "scene_names": [
            f"{project.title}·主场景", f"{project.title}·第二场景",
            f"{project.title}·第三场景", f"{project.title}·第四场景",
            f"{project.title}·第五场景", f"{project.title}·第六场景",
        ],
    }
    count = _clamp(payload.count or 2, 1, 6)
    items, engine = await ai.generate_scenes(ctx, count=count)
    created = []
    for item in items:
        name = (item.get("name") or "").strip()
        if not name or name in existing:
            continue
        existing.add(name)
        scene = Scene(
            project_id=pid,
            name=name,
            tags=item.get("tags") or [],
            elements=item.get("elements") or {},
            variants=item.get("variants") or [],
        )
        db.add(scene)
        created.append(scene)
    db.commit()
    for scene in created:
        db.refresh(scene)
    return {"engine": engine, "items": as_list(created), "created": len(created)}


@router.patch("/scenes/{sid}")
def update_scene(sid: int, payload: SceneUpdate, db: Session = Depends(get_db)):
    scene = db.get(Scene, sid)
    if not scene:
        raise HTTPException(status_code=404, detail="场景不存在")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(scene, k, v)
    db.commit()
    db.refresh(scene)
    return as_dict(scene)


@router.delete("/scenes/{sid}")
def delete_scene(sid: int, db: Session = Depends(get_db)):
    scene = db.get(Scene, sid)
    if not scene:
        raise HTTPException(status_code=404, detail="场景不存在")
    db.query(Shot).filter(Shot.scene_id == sid).delete()
    db.delete(scene)
    db.commit()
    return {"ok": True}


# ---------------- 道具 ----------------

@router.get("/projects/{pid}/props")
def list_props(pid: int, db: Session = Depends(get_db)):
    _project(db, pid)
    return as_list(db.query(Prop).filter(Prop.project_id == pid).order_by(Prop.id).all())


@router.post("/projects/{pid}/props", status_code=201)
def create_prop(pid: int, payload: PropPayload, db: Session = Depends(get_db)):
    _project(db, pid)
    prop = Prop(project_id=pid, **payload.model_dump())
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return as_dict(prop)


@router.post("/projects/{pid}/props/generate")
async def generate_props(pid: int, payload: GenerateRequest, db: Session = Depends(get_db)):
    project = _project(db, pid)
    base = _base_context(db, project)
    existing = {p.name for p in db.query(Prop).filter(Prop.project_id == pid).all()}
    ctx = {**base, "instruction": payload.instruction, "existing_names": sorted(existing)}
    count = _clamp(payload.count or 2, 1, 6)
    items, engine = await ai.generate_props(ctx, count=count)
    created = []
    for item in items:
        name = (item.get("name") or "").strip()
        if not name or name in existing:
            continue
        existing.add(name)
        prop = Prop(
            project_id=pid,
            name=name,
            alias=item.get("alias") or "",
            appearance=item.get("appearance") or "",
            material_size=item.get("material_size") or "",
            function=item.get("function") or "",
            narrative_role=item.get("narrative_role") or "线索",
            first_appearance=item.get("first_appearance") or "",
            state_sequence=item.get("state_sequence") or [],
            related_characters=item.get("related_characters") or [],
        )
        db.add(prop)
        created.append(prop)
    db.commit()
    for prop in created:
        db.refresh(prop)
    return {"engine": engine, "items": as_list(created), "created": len(created)}


@router.patch("/props/{pid_}")
def update_prop(pid_: int, payload: PropUpdate, db: Session = Depends(get_db)):
    prop = db.get(Prop, pid_)
    if not prop:
        raise HTTPException(status_code=404, detail="道具不存在")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(prop, k, v)
    db.commit()
    db.refresh(prop)
    return as_dict(prop)


@router.delete("/props/{pid_}")
def delete_prop(pid_: int, db: Session = Depends(get_db)):
    prop = db.get(Prop, pid_)
    if not prop:
        raise HTTPException(status_code=404, detail="道具不存在")
    db.delete(prop)
    db.commit()
    return {"ok": True}


# ---------------- 分镜 ----------------

@router.get("/projects/{pid}/shots")
def list_shots(pid: int, scene_id: int | None = None, db: Session = Depends(get_db)):
    _project(db, pid)
    query = db.query(Shot).filter(Shot.project_id == pid)
    if scene_id is not None:
        query = query.filter(Shot.scene_id == scene_id)
    return as_list(query.order_by(Shot.order_index, Shot.id).all())


@router.post("/projects/{pid}/shots/generate")
async def generate_shots(pid: int, payload: GenerateRequest, db: Session = Depends(get_db)):
    project = _project(db, pid)
    scene = None
    if payload.scene_id:
        scene = db.get(Scene, payload.scene_id)
        if not scene or scene.project_id != pid:
            raise HTTPException(status_code=404, detail="场景不存在")
    else:
        scene = db.query(Scene).filter(Scene.project_id == pid).order_by(Scene.id).first()
    if not scene:
        raise HTTPException(status_code=400, detail="请先生成或创建场景卡，再生成分镜")

    chars = db.query(Character).filter(Character.project_id == pid).order_by(Character.id).all()
    beat = db.get(Beat, payload.beat_id) if payload.beat_id else None
    count = _clamp(payload.count or 6, 1, 12)
    ctx = {
        "project_title": project.title,
        "genre": project.genre,
        "art_style": project.art_style,
        "art_style_params": ART_STYLES.get(project.art_style, []),
        "episode": project.episode_count,
        "scene": as_dict(scene),
        "characters": [
            {
                "name": c.name, "role": c.role, "appearance": c.appearance,
                "expression": c.expression, "body_language": c.body_language,
                "physical": c.physical, "psychology": c.psychology, "snapshot": c.snapshot,
            }
            for c in chars[:6]
        ],
        "beat": as_dict(beat) if beat else {},
        "names": [c.name for c in chars],
        "instruction": payload.instruction,
        "count": count,
    }
    items, engine = await ai.generate_shots(ctx, count=count)

    db.query(Shot).filter(Shot.scene_id == scene.id).delete()
    all_shots = db.query(Shot).filter(Shot.project_id == pid).all()
    base_order = max([s.order_index for s in all_shots] or [0]) + 1
    created = []
    for i, item in enumerate(items):
        try:
            duration = float(item.get("duration") or 3)
        except (TypeError, ValueError):
            duration = 3.0
        shot = Shot(
            project_id=pid,
            scene_id=scene.id,
            order_index=base_order + i,
            shot_no=item.get("shot_no") or f"S{scene.id:02d}-{i + 1:02d}",
            duration=duration,
            shot_size=item.get("shot_size") or "中景",
            camera_angle=item.get("camera_angle") or "平视",
            movement=item.get("movement") or "固定",
            lens=item.get("lens") or "标准 35mm",
            depth=item.get("depth") or "浅焦",
            lighting=item.get("lighting") or "",
            composition=item.get("composition") or "三分构图",
            description=item.get("description") or "",
            dialogue=item.get("dialogue") or "",
            sfx=item.get("sfx") or "",
            prompt_positive=item.get("prompt_positive") or "",
            prompt_negative=item.get("prompt_negative") or "",
        )
        db.add(shot)
        created.append(shot)
    db.commit()
    for shot in created:
        db.refresh(shot)
    return {"engine": engine, "scene_id": scene.id, "items": as_list(created), "created": len(created)}


@router.patch("/shots/{sid}")
def update_shot(sid: int, payload: ShotUpdate, db: Session = Depends(get_db)):
    shot = db.get(Shot, sid)
    if not shot:
        raise HTTPException(status_code=404, detail="分镜不存在")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(shot, k, v)
    db.commit()
    db.refresh(shot)
    return as_dict(shot)


@router.delete("/shots/{sid}")
def delete_shot(sid: int, db: Session = Depends(get_db)):
    shot = db.get(Shot, sid)
    if not shot:
        raise HTTPException(status_code=404, detail="分镜不存在")
    db.delete(shot)
    db.commit()
    return {"ok": True}




