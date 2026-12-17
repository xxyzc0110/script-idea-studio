from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Beat, Character, Project, Prop, Scene, Shot
from ..services.exporters import build_settings_docx, build_storyboard_xlsx
from ..services.snapshot import project_snapshot

router = APIRouter(prefix="/api", tags=["exports"])


def _project(db: Session, pid: int) -> Project:
    project = db.get(Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


@router.get("/projects/{pid}/export/project")
def export_project(pid: int, db: Session = Depends(get_db)):
    project = _project(db, pid)
    snapshot = project_snapshot(db, project)
    return JSONResponse(
        content=snapshot,
        headers={"Content-Disposition": f'attachment; filename="project_{pid}.json"'},
    )


@router.get("/projects/{pid}/export/settings")
def export_settings(pid: int, db: Session = Depends(get_db)):
    project = _project(db, pid)
    characters = db.query(Character).filter(Character.project_id == pid).order_by(Character.id).all()
    scenes = db.query(Scene).filter(Scene.project_id == pid).order_by(Scene.id).all()
    props = db.query(Prop).filter(Prop.project_id == pid).order_by(Prop.id).all()
    beats = db.query(Beat).filter(Beat.project_id == pid).order_by(Beat.order_index).all()
    content = build_settings_docx(project, characters, scenes, props, beats)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="settings_{pid}.docx"'},
    )


@router.get("/projects/{pid}/export/storyboard")
def export_storyboard(pid: int, db: Session = Depends(get_db)):
    _project(db, pid)
    shots = db.query(Shot).filter(Shot.project_id == pid).order_by(Shot.order_index, Shot.id).all()
    content = build_storyboard_xlsx(shots)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="storyboard_{pid}.xlsx"'},
    )
