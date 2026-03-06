from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, Tuple
from uuid import UUID

import groq
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.prompts import SPECIALIST_PROMPTS
from app.models import AnalysisRequest, ChatMessage, ChatSession, User


class ModelTier(Enum):
    PRIMARY = "primary"
    SECONDARY = "secondary"
    TERTIARY = "tertiary"
    FALLBACK = "fallback"


class ModelManager:
    MODEL_CONFIG = {
        ModelTier.PRIMARY: {
            "provider": "groq",
            "model": "meta-llama/llama-4-maverick-17b-128e-instruct",
            "max_tokens": 2000,
            "temperature": 0.7,
        },
        ModelTier.SECONDARY: {
            "provider": "groq",
            "model": "llama-3.3-70b-versatile",
            "max_tokens": 2000,
            "temperature": 0.7,
        },
        ModelTier.TERTIARY: {
            "provider": "groq",
            "model": "llama-3.1-8b-instant",
            "max_tokens": 2000,
            "temperature": 0.7,
        },
        ModelTier.FALLBACK: {
            "provider": "groq",
            "model": "llama3-70b-8192",
            "max_tokens": 2000,
            "temperature": 0.7,
        },
    }

    def __init__(self) -> None:
        settings = get_settings()
        self.clients: dict[str, groq.Groq] = {
            "groq": groq.Groq(api_key=settings.GROQ_API_KEY)
        }

    def generate_analysis(self, data: Dict[str, Any], system_prompt: str, retry_count: int = 0) -> Dict[str, Any]:
        if retry_count > 3:
            return {"success": False, "error": "All models failed after multiple retries"}

        if retry_count == 0:
            tier = ModelTier.PRIMARY
        elif retry_count == 1:
            tier = ModelTier.SECONDARY
        elif retry_count == 2:
            tier = ModelTier.TERTIARY
        else:
            tier = ModelTier.FALLBACK

        config = self.MODEL_CONFIG[tier]
        provider = config["provider"]
        model = config["model"]

        client = self.clients.get(provider)
        if not client:
            return self.generate_analysis(data, system_prompt, retry_count + 1)

        try:
            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": str(data)},
                ],
                temperature=config["temperature"],
                max_tokens=config["max_tokens"],
            )
            return {
                "success": True,
                "content": completion.choices[0].message.content,
                "model_used": f"{provider}/{model}",
            }
        except Exception as exc:  # noqa: BLE001
            error_message = str(exc).lower()
            if "rate limit" in error_message or "quota" in error_message:
                # Brief backoff before trying a different model
                return self.generate_analysis(data, system_prompt, retry_count + 1)
            return {"success": False, "error": str(exc)}


class AnalysisService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.model_manager = ModelManager()

    def check_rate_limit(self, db: Session, user_id: UUID) -> Tuple[bool, str | None]:
        now = datetime.utcnow()
        since = now - timedelta(days=1)
        count = (
            db.query(AnalysisRequest)
            .filter(AnalysisRequest.user_id == user_id, AnalysisRequest.created_at >= since)
            .count()
        )
        if count >= self.settings.DAILY_ANALYSIS_LIMIT:
            remaining = since + timedelta(days=1) - now
            hours, remainder = divmod(remaining.seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            msg = f"Daily limit reached. Try again in {hours}h {minutes}m"
            return False, msg
        return True, None

    def create_usage_record(self, db: Session, user_id: UUID, session_id: UUID) -> None:
        record = AnalysisRequest(user_id=user_id, session_id=session_id)
        db.add(record)

    def analyze(
        self,
        db: Session,
        user: User,
        session: ChatSession,
        patient_name: str,
        age: int,
        gender: str,
        report_text: str,
    ) -> Dict[str, Any]:
        can_analyze, error_msg = self.check_rate_limit(db, user.id)
        if not can_analyze:
            return {"success": False, "error": error_msg}

        data = {
            "patient_name": patient_name,
            "age": age,
            "gender": gender,
            "report": report_text,
        }
        system_prompt = SPECIALIST_PROMPTS["comprehensive_analyst"]
        result = self.model_manager.generate_analysis(data, system_prompt)
        if not result.get("success"):
            return result

        self.create_usage_record(db, user.id, session.id)

        # Persist report text on the session for future RAG usage
        session.report_text = report_text

        # Persist messages similar to the existing Streamlit app
        user_msg = ChatMessage(
            session_id=session.id,
            role="user",
            content=f"Analyzing report for patient: {patient_name}",
        )
        report_metadata = f"__REPORT_TEXT__\n{report_text}\n__END_REPORT_TEXT__"
        system_msg = ChatMessage(
            session_id=session.id,
            role="system",
            content=report_metadata,
        )
        content = result["content"]
        if "model_used" in result:
            content += f"\n\n*Analysis generated using {result['model_used']}*"
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=content,
        )

        db.add_all([user_msg, system_msg, assistant_msg])
        db.commit()
        db.refresh(session)

        return {"success": True, "content": content, "model_used": result.get("model_used")}

