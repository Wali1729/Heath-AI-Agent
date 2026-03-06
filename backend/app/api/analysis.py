from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_dep
from app.models import ChatSession, User
from app.schemas.analysis import AnalysisRequest, AnalysisResult
from app.services.ai import AnalysisService


router = APIRouter(prefix="/sessions", tags=["analysis"])


@router.post("/{session_id}/analyze", response_model=AnalysisResult)
def analyze_session(
    session_id: str,
    payload: AnalysisRequest,
    db: Session = Depends(get_db_dep),
    current_user: User = Depends(get_current_user),
) -> AnalysisResult:
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    service = AnalysisService()

    if payload.check_only:
        can_analyze, error_msg = service.check_rate_limit(db, current_user.id)
        if not can_analyze:
            return AnalysisResult(success=False, error=error_msg)
        return AnalysisResult(success=True, content=None)

    report_text = payload.report or session.report_text
    if not report_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No report text available. Upload a report first.",
        )

    result_dict = service.analyze(
        db=db,
        user=current_user,
        session=session,
        patient_name=payload.patient_name,
        age=payload.age,
        gender=payload.gender,
        report_text=report_text,
    )
    if not result_dict.get("success"):
        return AnalysisResult(
            success=False,
            error=result_dict.get("error"),
        )

    return AnalysisResult(
        success=True,
        content=result_dict.get("content"),
        model_used=result_dict.get("model_used"),
    )

