from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.events import AlertBanner
from backend.schemas.alerts import AlertSchema

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertSchema])
def get_alerts(db: Session = Depends(get_db)):
    return (
        db.query(AlertBanner)
        .filter(
            AlertBanner.dismissed == False,  # noqa: E712
            AlertBanner.expires_at > datetime.utcnow(),
        )
        .order_by(AlertBanner.created_at.desc())
        .all()
    )


@router.post("/{alert_id}/dismiss", response_model=AlertSchema)
def dismiss_alert(alert_id: int, db: Session = Depends(get_db)):
    banner = db.query(AlertBanner).filter_by(id=alert_id).first()
    if not banner:
        raise HTTPException(status_code=404, detail="Alert not found")
    banner.dismissed = True
    db.commit()
    db.refresh(banner)
    return banner
