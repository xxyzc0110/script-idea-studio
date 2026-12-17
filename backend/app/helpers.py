from datetime import datetime

from sqlalchemy import inspect


def as_dict(obj) -> dict:
    out = {}
    for col in inspect(obj).mapper.column_attrs:
        value = getattr(obj, col.key)
        if isinstance(value, datetime):
            value = value.isoformat()
        out[col.key] = value
    return out


def as_list(objs) -> list[dict]:
    return [as_dict(o) for o in objs]
