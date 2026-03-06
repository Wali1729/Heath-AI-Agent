from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_dep
from app.models import ChatMessage, ChatSession, User
from app.schemas.session import ChatSessionCreate, ChatSessionRead, ChatThread


router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=ChatSessionRead)
def create_session(
    session_in: ChatSessionCreate,
    db: Session = Depends(get_db_dep),
    current_user: User = Depends(get_current_user),
) -> ChatSessionRead:
    title = session_in.title
    if not title:
        now = datetime.utcnow()
        title = f"{now.strftime('%d-%m-%Y')} | {now.strftime('%H:%M:%S')}"

    session = ChatSession(user_id=current_user.id, title=title)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("", response_model=List[ChatSessionRead])
def list_sessions(
    db: Session = Depends(get_db_dep),
    current_user: User = Depends(get_current_user),
) -> List[ChatSessionRead]:
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.created_at.desc())
        .all()
    )
    return sessions


@router.get("/{session_id}", response_model=ChatThread)
def get_session(
    session_id: str,
    db: Session = Depends(get_db_dep),
    current_user: User = Depends(get_current_user),
) -> ChatThread:
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return ChatThread(session=session, messages=messages)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: str,
    db: Session = Depends(get_db_dep),
    current_user: User = Depends(get_current_user),
) -> None:
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    db.delete(session)
    db.commit()

