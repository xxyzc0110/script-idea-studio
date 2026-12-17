from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..helpers import as_dict, as_list
from ..models import Beat, Chapter, Character, Material, Prediction, Project, Prop, Scene, Shot, Version
from ..schemas import ProjectCreate, ProjectUpdate, VersionRequest
from ..services.llm import llm_available
from ..services.local_engine import ART_STYLES, FUNCTION_TAGS
from ..services.snapshot import project_snapshot

router = APIRouter(prefix="/api", tags=["projects"])


def get_project(db: Session, pid: int) -> Project:
    project = db.get(Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


@router.get("/health")
def health():
    return {"status": "ok", "llm": llm_available(), "art_styles": list(ART_STYLES.keys())}


@router.get("/style-presets")
def style_presets():
    return {
        "art_styles": [{"name": k, "params": v} for k, v in ART_STYLES.items()],
        "function_tags": FUNCTION_TAGS,
    }


@router.get("/projects")
def list_projects(db: Session = Depends(get_db)):
    return as_list(db.query(Project).order_by(Project.updated_at.desc()).all())


@router.post("/projects", status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return as_dict(project)


@router.get("/projects/{pid}")
def get_one(pid: int, db: Session = Depends(get_db)):
    project = get_project(db, pid)
    data = as_dict(project)
    data["counts"] = {
        "chapters": db.query(Chapter).filter(Chapter.project_id == pid).count(),
        "beats": db.query(Beat).filter(Beat.project_id == pid).count(),
        "characters": db.query(Character).filter(Character.project_id == pid).count(),
        "scenes": db.query(Scene).filter(Scene.project_id == pid).count(),
        "props": db.query(Prop).filter(Prop.project_id == pid).count(),
        "shots": db.query(Shot).filter(Shot.project_id == pid).count(),
        "predictions": db.query(Prediction).filter(Prediction.project_id == pid).count(),
    }
    return data


@router.patch("/projects/{pid}")
def update_project(pid: int, payload: ProjectUpdate, db: Session = Depends(get_db)):
    project = get_project(db, pid)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(project, k, v)
    db.commit()
    db.refresh(project)
    return as_dict(project)


@router.delete("/projects/{pid}")
def delete_project(pid: int, db: Session = Depends(get_db)):
    project = get_project(db, pid)
    for model in (Shot, Prop, Scene, Character, Prediction, Beat, Chapter, Material, Version):
        db.query(model).filter(model.project_id == pid).delete()
    db.delete(project)
    db.commit()
    return {"ok": True}


@router.get("/projects/{pid}/tree")
def project_tree(pid: int, db: Session = Depends(get_db)):
    get_project(db, pid)
    chapters = (
        db.query(Chapter)
        .filter(Chapter.project_id == pid)
        .order_by(Chapter.order_index, Chapter.id)
        .all()
    )
    beats = db.query(Beat).filter(Beat.project_id == pid).order_by(Beat.order_index, Beat.id).all()
    by_chapter: dict[int, list] = {}
    unassigned = []
    for b in beats:
        if b.chapter_id is None:
            unassigned.append(as_dict(b))
        else:
            by_chapter.setdefault(b.chapter_id, []).append(as_dict(b))
    return {
        "chapters": [{**as_dict(c), "beats": by_chapter.get(c.id, [])} for c in chapters],
        "unassigned_beats": unassigned,
    }


@router.post("/projects/{pid}/versions", status_code=201)
def create_version(pid: int, payload: VersionRequest, db: Session = Depends(get_db)):
    project = get_project(db, pid)
    snap = project_snapshot(db, project)
    version = Version(project_id=pid, label=payload.label or "快照", snapshot=snap)
    db.add(version)
    db.commit()
    db.refresh(version)
    return {"id": version.id, "label": version.label, "created_at": version.created_at.isoformat()}


@router.get("/projects/{pid}/versions")
def list_versions(pid: int, db: Session = Depends(get_db)):
    get_project(db, pid)
    versions = (
        db.query(Version)
        .filter(Version.project_id == pid)
        .order_by(Version.created_at.desc())
        .all()
    )
    return [{"id": v.id, "label": v.label, "created_at": v.created_at.isoformat()} for v in versions]


@router.get("/versions/{vid}")
def get_version(vid: int, db: Session = Depends(get_db)):
    version = db.get(Version, vid)
    if not version:
        raise HTTPException(status_code=404, detail="快照不存在")
    return {"id": version.id, "label": version.label, "created_at": version.created_at.isoformat(), "snapshot": version.snapshot}


@router.get("/projects/{pid}/snapshot")
def project_json(pid: int, db: Session = Depends(get_db)):
    return JSONResponse(project_snapshot(db, get_project(db, pid)))

