from pydantic import BaseModel


class ReportUploadResponse(BaseModel):
    success: bool
    report_preview: str | None = None


class ReportTextRequest(BaseModel):
    report_text: str

