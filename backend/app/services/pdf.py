import io
from typing import Tuple

import pdfplumber
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings


def _validate_pdf_content(text: str) -> Tuple[bool, str | None]:
    medical_terms = [
        "blood",
        "test",
        "report",
        "laboratory",
        "lab",
        "patient",
        "specimen",
        "reference range",
        "analysis",
        "results",
        "medical",
        "diagnostic",
        "hemoglobin",
        "wbc",
        "rbc",
        "platelet",
        "glucose",
        "creatinine",
    ]

    if len(text.strip()) < 50:
        return False, "Extracted text is too short. Please ensure the PDF contains valid text."

    text_lower = text.lower()
    term_matches = sum(1 for term in medical_terms if term in text_lower)
    if term_matches < 3:
        return (
            False,
            "The uploaded file doesn't appear to be a medical report. Please upload a valid medical report.",
        )
    return True, None


async def extract_text_from_pdf(upload: UploadFile) -> str:
    settings = get_settings()

    if upload.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Please upload a PDF file.",
        )

    raw_bytes = await upload.read()
    file_size_mb = len(raw_bytes) / (1024 * 1024)
    if file_size_mb > settings.MAX_UPLOAD_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"File size ({file_size_mb:.1f}MB) exceeds "
                f"the {settings.MAX_UPLOAD_SIZE_MB}MB limit."
            ),
        )

    try:
        text = ""
        with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
            if len(pdf.pages) > settings.MAX_PDF_PAGES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"PDF exceeds maximum page limit of {settings.MAX_PDF_PAGES}",
                )

            for page in pdf.pages:
                extracted = page.extract_text()
                if not extracted:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            "Could not extract text from PDF. "
                            "Please ensure it's not a scanned document."
                        ),
                    )
                text += extracted + "\n"

        is_valid, error = _validate_pdf_content(text)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error or "Invalid PDF content.",
            )

        return text
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error extracting text from PDF: {str(exc)}",
        ) from exc

