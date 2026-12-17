"""首次启动时写入演示项目，便于直接体验完整链路。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from .models import Beat, Chapter, Character, Material, Project, Prop, Scene, Shot
from .services import local_engine

DEMO_TEXT = """第一章 雨夜来电
凌晨一点，沈砚在便利店值完夜班，接到一个没有来电显示的号码。电话那头只有雨声和一个女人的呼吸，三秒后挂断。他回拨过去，听筒里却传来自己的声音："别回家。"
沈砚跑回老城区的出租屋，发现门锁完好，屋里多了一把不属于他的旧钥匙。桌上压着一张泛黄的照片，照片背面写着"第七次"。

第二章 旧钥匙
第二天，林晚拿着同款钥匙找上门。她说自己昨晚也接到了电话，还说钥匙能打开城郊废弃钟楼的地下室。两人约定午夜一起去。出发前，沈砚在便利店监控里看到，昨晚进他房间的人穿着和自己一样的外套。

第三章 钟楼下的门
午夜，钟楼地下室的门被钥匙打开。里面摆着七张椅子，每张椅子上都放着照片，其中一张是沈砚和林晚的合影，拍摄日期是三天后。墙上用粉笔写着一行字："这一次，谁先回头？"
身后，铁门自己关上了。"""


def seed_demo_if_empty(db: Session) -> None:
    if db.query(Project).count() > 0:
        return
    project = Project(
        title="雾港来信",
        genre="悬疑",
        episode_count=6,
        episode_minutes=3,
        art_style="写实电影感",
        synopsis="一通午夜来电、一把旧钥匙和一座钟楼，把沈砚和林晚拖进循环发生的失踪事件。",
        novelty=55,
    )
    db.add(project)
    db.flush()

    material = Material(
        project_id=project.id,
        name="雾港来信·试读本",
        format="txt",
        content=DEMO_TEXT,
        copyright_source="team",
    )
    db.add(material)
    db.flush()

    data = local_engine.decompose(
        DEMO_TEXT, title=material.name, known_names=[], genre=project.genre
    )
    material.summary = data.get("summary", "")
    material.status = "decomposed"

    chapter_rows = []
    for i, ch in enumerate(data.get("chapters", [])):
        chapter = Chapter(
            project_id=project.id,
            material_id=material.id,
            order_index=i,
            title=ch.get("title") or f"第{i + 1}章",
            content=ch.get("content") or "",
            summary=ch.get("summary") or "",
            time_span=ch.get("time_span") or "",
            main_event=ch.get("main_event") or "",
        )
        db.add(chapter)
        db.flush()
        chapter_rows.append(chapter)

    for i, beat in enumerate(data.get("beats", [])):
        ci = beat.get("chapter_index")
        chapter_id = chapter_rows[ci].id if isinstance(ci, int) and 0 <= ci < len(chapter_rows) else None
        db.add(Beat(
            project_id=project.id,
            chapter_id=chapter_id,
            order_index=i,
            function_tag=beat.get("function_tag") or "日常铺垫",
            title=beat.get("title") or f"事件点 {i + 1}",
            trigger_event=beat.get("trigger_event") or "",
            conflict_escalation=beat.get("conflict_escalation") or "",
            motivation=beat.get("motivation") or "",
            cost=beat.get("cost") or "",
            impact=beat.get("impact") or "",
            payoff=beat.get("payoff") or "",
            score=int(beat.get("score") or 0),
            risk=beat.get("risk") or "",
            status="selected",
            source_type="decompose",
        ))

    for c in data.get("characters", []):
        db.add(Character(
            project_id=project.id,
            name=c.get("name") or "角色",
            alias=c.get("alias") or "",
            role=c.get("role") or "",
            age=str(c.get("age") or ""),
            appearance=c.get("appearance") or "",
            expression=c.get("expression") or "",
            body_language=c.get("body_language") or "",
            physical=c.get("physical") or "",
            psychology=c.get("psychology") or "",
            arc=c.get("arc") or [],
            relations=c.get("relations") or [],
            snapshot=c.get("snapshot") or {},
        ))

    scenes = data.get("scenes", [])
    for s in scenes:
        db.add(Scene(
            project_id=project.id,
            name=s.get("name") or "场景",
            tags=s.get("tags") or [],
            elements=s.get("elements") or {},
            variants=s.get("variants") or [],
        ))

    for p in data.get("props", []):
        db.add(Prop(
            project_id=project.id,
            name=p.get("name") or "道具",
            alias=p.get("alias") or "",
            appearance=p.get("appearance") or "",
            material_size=p.get("material_size") or "",
            function=p.get("function") or "",
            narrative_role=p.get("narrative_role") or "线索",
            first_appearance=p.get("first_appearance") or "",
            state_sequence=p.get("state_sequence") or [],
            related_characters=p.get("related_characters") or [],
        ))
    db.flush()

    first_scene = db.query(Scene).filter(Scene.project_id == project.id).order_by(Scene.id).first()
    if first_scene is not None:
        chars = db.query(Character).filter(Character.project_id == project.id).all()
        shots = local_engine.generate_shots(
            {
                "scene": {
                    "id": first_scene.id,
                    "name": first_scene.name,
                    "elements": first_scene.elements,
                },
                "names": [c.name for c in chars],
                "art_style": project.art_style,
                "episode": project.episode_count,
            },
            count=6,
        )
        for i, sh in enumerate(shots):
            db.add(Shot(
                project_id=project.id,
                scene_id=first_scene.id,
                order_index=i,
                shot_no=sh.get("shot_no") or f"S{first_scene.id:02d}-{i + 1:02d}",
                duration=float(sh.get("duration") or 3),
                shot_size=sh.get("shot_size") or "中景",
                camera_angle=sh.get("camera_angle") or "平视",
                movement=sh.get("movement") or "固定",
                lens=sh.get("lens") or "标准 35mm",
                depth=sh.get("depth") or "浅焦",
                lighting=sh.get("lighting") or "",
                composition=sh.get("composition") or "三分构图",
                description=sh.get("description") or "",
                dialogue=sh.get("dialogue") or "",
                sfx=sh.get("sfx") or "",
                prompt_positive=sh.get("prompt_positive") or "",
                prompt_negative=sh.get("prompt_negative") or "",
            ))

    db.commit()
