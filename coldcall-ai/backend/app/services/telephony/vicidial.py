import uuid

import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Call, Campaign, Contact
from app.services.utils import add_log


async def place_outbound_call(
    db: Session,
    call: Call,
    campaign: Campaign,
    contact: Contact
):
    """
    Placeholder Vicidial bridge.

    In production, this should call your Vicidial API / Asterisk bridge / media gateway.
    The exact endpoint depends on how you integrate Vicidial:
      - Vicidial non-agent API
      - Asterisk ARI
      - SIP trunk bridge
      - external webhook dialer
    """

    if not settings.vicidial_base_url:
        call.status = "SIMULATED"
        call.vicidial_call_id = f"SIM-{uuid.uuid4().hex[:12]}"
        add_log(
            db,
            "WARNING",
            "telephony",
            "Vicidial not configured. Simulated call created.",
            {"call_id": call.id}
        )
        db.commit()
        return {
            "simulated": True,
            "call_id": call.id,
            "vicidial_call_id": call.vicidial_call_id
        }

    payload = {
        "source": "coldcall_ai",
        "user": settings.vicidial_user,
        "pass": settings.vicidial_pass,
        "function": "place_call",
        "phone_number": contact.phone,
        "campaign_id": campaign.name,
        "lead_id": contact.id,
        "call_id": call.id,
        "web_callback_url": f"{settings.web_public_url}/api/telephony/vicidial/events",
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            # IMPORTANT:
            # Change this URL to your real Vicidial / bridge endpoint.
            response = await client.post(
                f"{settings.vicidial_base_url.rstrip('/')}/api/call",
                json=payload
            )
            response.raise_for_status()

            try:
                data = response.json()
            except Exception:
                data = {}

            call.vicidial_call_id = str(
                data.get("call_id")
                or data.get("vicidial_call_id")
                or uuid.uuid4().hex
            )
            call.status = "INITIATED"

            add_log(
                db,
                "INFO",
                "telephony",
                "Vicidial call request accepted",
                {
                    "call_id": call.id,
                    "response": data
                }
            )
            db.commit()

            return data

    except Exception as exc:
        call.status = "ERROR"
        call.outcome = "ERROR"
        add_log(
            db,
            "ERROR",
            "telephony",
            f"Vicidial call failed: {exc}",
            {"call_id": call.id}
        )
        db.commit()
        raise
