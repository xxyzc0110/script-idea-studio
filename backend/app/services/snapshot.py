from datetime import datetime

from ..helpers import as_dict
from ..models import (
    Beat,
    Chapter,
    Character,
    Material,
    Prediction,
    Project,
    Prop,
    Scene,
    Shot,
)


def project_snapshot(db, project: Project) -> dict:
    pid = project.id
    return {
        "generated_at": datetime.utcnow().isoformat(),
        "project": as_dict(project),
        "materials": [as_dict(x) for x in db.query(Material).filter(Material.project_id == pid).order_by(Material.id).all()],
        "chapters": [as_dict(x) for x in db.query(Chapter).filter(Chapter.project_id == pid).order_by(Chapter.order_index).all()],
        "beats": [as_dict(x) for x in db.query(Beat).filter(Beat.project_id == pid).order_by(Beat.order_index).all()],
        "predictions": [as_dict(x) for x in db.query(Prediction).filter(Prediction.project_id == pid).order_by(Prediction.id).all()],
        "characters": [as_dict(x) for x in db.query(Character).filter(Character.project_id == pid).order_by(Character.id).all()],
        "scenes": [as_dict(x) for x in db.query(Scene).filter(Scene.project_id == pid).order_by(Scene.id).all()],
        "props": [as_dict(x) for x in db.query(Prop).filter(Prop.project_id == pid).order_by(Prop.id).all()],
        "shots": [as_dict(x) for x in db.query(Shot).filter(Shot.project_id == pid).order_by(Shot.order_index).all()],
    }
