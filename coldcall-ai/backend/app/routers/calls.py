from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Campaign, Contact, Call, CallMessage
from app.schemas import CallStart, CallOut, CallMessageOut
from app.security import require_admin
from app.services.telephony.vicidial import place_outbound_call

router = APIRouter(prefix="/api/calls", tags=["calls"])


@router.post("/start", response_model=CallOut)
async def start_call(
    payload: CallStart,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = db.query(Campaign).filter(Campaign.id == payload.campaign_id).first()
    contact = db.query(Contact).filter(Contact.id == payload.contact_id).first()

    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    if contact.dnc:
        raise HTTPException(status_code=400, detail="Contact is on DNC list")

    if settings.require_consent and not contact.consent:
        raise HTTPException(
            status_code=400,
            detail="Contact does not have consent for outbound calls"
        )

    call = Call(
        campaign_id=campaign.id,
        contact_id=contact.id,
        direction=payload.direction,
        status="INITIATED",
        started_at=datetime.utcnow()
    )
    db.add(call)
    db.flush()

    try:
        await place_outbound_call(db, call, campaign, contact)
    except Exception:
        raise HTTPException(status_code=502, detail="Telephony provider call failed")

    db.refresh(call)
    return call


@router.get("", response_model=List[CallOut])
def list_calls(
    limit: int = 100,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return db.query(Call).order_by(Call.id.desc()).limit(limit).all()


@router.get("/live", response_model=List[CallOut])
def live_calls(
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    statuses = ["INITIATED", "RINGING", "CONNECTED", "LIVE", "SIMULATED"]
    return (
        db.query(Call)
        .filter(Call.status.in_(statuses))
        .order_by(Call.id.desc())
        .all()
    )


@router.get("/{call_id}/messages", response_model=List[CallMessageOut])
def call_messages(
    call_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return (
        db.query(CallMessage)
        .filter(CallMessage.call_id == call_id)
        .order_by(CallMessage.id.asc())
        .all()
    )
