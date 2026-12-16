"""Endpoint-ul modulului AI (Task 14).

Primeste textul unui comunicat si intoarce o ciorna de intreruperi.
Nu salveaza nimic: dispecerul verifica ciorna inainte de publicare.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.api.routers.auth import require_roles
from app.core.config import settings
from app.models.models import User
from app.schemas.ai import AnnouncementParseRequest, AnnouncementParseResponse
from app.services.ai_parser import AIParserError, parse_announcement

router = APIRouter(prefix="/api/ai", tags=["AI"])


@router.post(
    "/parse-announcement",
    response_model=AnnouncementParseResponse,
    responses={
        502: {"description": "Gemini nu a raspuns sau a raspuns invalid"},
        503: {"description": "Modulul AI nu este configurat (lipseste GEMINI_API_KEY)"},
    },
)
async def parse_announcement_endpoint(
    payload: AnnouncementParseRequest,
    _user: User = Depends(require_roles("dispatcher", "admin")),
) -> AnnouncementParseResponse:
    try:
        return await parse_announcement(
            payload.text,
            api_key=settings.GEMINI_API_KEY,
            reference_date=payload.reference_date,
        )
    except AIParserError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
