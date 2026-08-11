from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import HealthOut
from app.security import get_current_user
from app.services.llm_nvidia import check_model_health

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("", response_model=HealthOut)
async def health(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return await check_model_health()
