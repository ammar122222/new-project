from sqlalchemy.orm import Session

from app.models import Call, Contact, Campaign, CallMessage
from app.services.llm_nvidia import generate_response
from app.services.prompting import build_messages
from app.services.utils import add_log

STOP_PHRASES = [
    "stop",
    "do not call",
    "dont call",
    "don't call",
    "remove me",
    "unsubscribe",
    "take me off",
    "never call me",
]


def is_opt_out(text: str) -> bool:
    lowered = text.lower()
    return any(phrase in lowered for phrase in STOP_PHRASES)


async def handle_user_text(
    db: Session,
    call_id: int,
    text: str
):
    call = db.query(Call).filter(Call.id == call_id).first()
    if not call:
        raise ValueError("Call not found")

    contact = db.query(Contact).filter(Contact.id == call.contact_id).first()
    campaign = db.query(Campaign).filter(Campaign.id == call.campaign_id).first()

    if call.status in ["ENDED", "FAILED", "ERROR"]:
        return "This call has already ended.", True

    if call.status == "INITIATED":
        call.status = "LIVE"

    db.add(
        CallMessage(
            call_id=call.id,
            role="user",
            content=text
        )
    )
    db.flush()

    if is_opt_out(text):
        contact.dnc = True
        call.outcome = "DNC"
        call.status = "ENDED"

        reply = "Understood. I will remove this number from our calling list. Have a good day."
        db.add(
            CallMessage(
                call_id=call.id,
                role="assistant",
                content=reply
            )
        )
        add_log(
            db,
            "INFO",
            "orchestrator",
            "Opt-out detected during call",
            {"call_id": call.id}
        )
        db.commit()
        return reply, True

    history = (
        db.query(CallMessage)
        .filter(CallMessage.call_id == call.id)
        .order_by(CallMessage.id.asc())
        .all()
    )

    messages = build_messages(campaign, contact, history)
    reply = await generate_response(messages)

    db.add(
        CallMessage(
            call_id=call.id,
            role="assistant",
            content=reply
        )
    )

    add_log(
        db,
        "INFO",
        "orchestrator",
        "Generated assistant reply",
        {"call_id": call.id}
    )

    db.commit()
    return reply, False
