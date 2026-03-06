from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_dep
from app.models import ChatSession, User
from app.schemas.report import ReportTextRequest, ReportUploadResponse
from app.services.pdf import extract_text_from_pdf


router = APIRouter(prefix="/sessions", tags=["report"])


@router.post("/{session_id}/upload-report", response_model=ReportUploadResponse)
async def upload_report(
    session_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db_dep),
    current_user: User = Depends(get_current_user),
) -> ReportUploadResponse:
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    text = await extract_text_from_pdf(file)
    session.report_text = text
    db.commit()

    preview = text[:1000]
    return ReportUploadResponse(success=True, report_preview=preview)


@router.post("/{session_id}/set-report-text", response_model=ReportUploadResponse)
def set_report_text(
    session_id: str,
    payload: ReportTextRequest,
    db: Session = Depends(get_db_dep),
    current_user: User = Depends(get_current_user),
) -> ReportUploadResponse:
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    text = payload.report_text.strip()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report text cannot be empty.",
        )

    session.report_text = text
    db.commit()

    preview = text[:1000]
    return ReportUploadResponse(success=True, report_preview=preview)

