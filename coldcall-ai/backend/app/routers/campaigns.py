from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Campaign, Contact
from app.schemas import (
    CampaignCreate,
    CampaignUpdate,
    CampaignOut,
    ContactCreate,
    ContactOut,
    ConsentBody,
    DncBody,
)
from app.security import require_admin

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])


@router.post("", response_model=CampaignOut)
def create_campaign(
    payload: CampaignCreate,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = Campaign(**payload.model_dump(exclude_unset=True))
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@router.get("", response_model=List[CampaignOut])
def list_campaigns(
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return db.query(Campaign).order_by(Campaign.id.desc()).all()


@router.get("/{campaign_id}", response_model=CampaignOut)
def get_campaign(
    campaign_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.put("/{campaign_id}", response_model=CampaignOut)
def update_campaign(
    campaign_id: int,
    payload: CampaignUpdate,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(campaign, key, value)

    db.commit()
    db.refresh(campaign)
    return campaign


@router.post("/{campaign_id}/contacts", response_model=ContactOut)
def add_contact(
    campaign_id: int,
    payload: ContactCreate,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    contact = Contact(
        campaign_id=campaign_id,
        **payload.model_dump(exclude_unset=True)
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.get("/{campaign_id}/contacts", response_model=List[ContactOut])
def list_contacts(
    campaign_id: int,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    return (
        db.query(Contact)
        .filter(Contact.campaign_id == campaign_id)
        .order_by(Contact.id.desc())
        .all()
    )


@router.post("/{campaign_id}/contacts/{contact_id}/consent", response_model=ContactOut)
def set_consent(
    campaign_id: int,
    contact_id: int,
    payload: ConsentBody,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    contact = (
        db.query(Contact)
        .filter(Contact.id == contact_id, Contact.campaign_id == campaign_id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.consent = payload.consent
    db.commit()
    db.refresh(contact)
    return contact


@router.post("/{campaign_id}/contacts/{contact_id}/dnc", response_model=ContactOut)
def set_dnc(
    campaign_id: int,
    contact_id: int,
    payload: DncBody,
    db: Session = Depends(get_db),
    user=Depends(require_admin)
):
    contact = (
        db.query(Contact)
        .filter(Contact.id == contact_id, Contact.campaign_id == campaign_id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.dnc = payload.dnc
    db.commit()
    db.refresh(contact)
    return contact
