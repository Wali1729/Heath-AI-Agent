from pydantic import BaseModel, Field


class AnalysisRequest(BaseModel):
    patient_name: str = Field(..., min_length=1)
    age: int = Field(..., ge=0, le=120)
    gender: str
    report: str | None = None
    check_only: bool = False


class AnalysisResult(BaseModel):
    success: bool
    content: str | None = None
    error: str | None = None
    model_used: str | None = None

