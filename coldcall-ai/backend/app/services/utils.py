from sqlalchemy.orm import Session

from app.models import Log


def add_log(
    db: Session,
    level: str,
    source: str,
    message: str,
    meta: dict | None = None
):
    db.add(
        Log(
            level=level,
            source=source,
            message=message,
            meta=meta or {}
        )
    )
    db.flush()
