from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_dep
from app.models import ChatMessage, ChatSession, User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag import ChatRagService


router = APIRouter(prefix="/sessions", tags=["chat"])


@router.post("/{session_id}/chat", response_model=ChatResponse)
def chat_about_report(
    session_id: str,
    payload: ChatRequest,
    db: Session = Depends(get_db_dep),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if not session.report_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No report text available for this session.",
        )

    history_rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in history_rows]

    service = ChatRagService()
    answer = service.get_response(
        query=payload.question,
        report_text=session.report_text,
        chat_history=history,
    )

    user_msg = ChatMessage(session_id=session.id, role="user", content=payload.question)
    assistant_msg = ChatMessage(session_id=session.id, role="assistant", content=answer)
    db.add_all([user_msg, assistant_msg])
    db.commit()

    return ChatResponse(answer=answer)

