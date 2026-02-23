"""
Upload router — CSV upload and upload history endpoints.
"""

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.parsers.factory import ParserFactory
from app.services.upload_service import UploadService

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/{brokerage}")
async def upload_csv(
    brokerage: str,
    file: UploadFile = File(...),
    account_label: str | None = Query(default=None, description="Custom account label"),
    session: AsyncSession = Depends(get_session),
):
    """
    Upload a brokerage CSV file.
    
    Parses the file, supersedes any previous upload for this brokerage,
    and persists the new holdings to the database.
    """
    brokerage = brokerage.lower().strip()
    if brokerage not in ParserFactory.supported_brokerages():
        raise HTTPException(
            400,
            f"Unsupported brokerage: '{brokerage}'. "
            f"Supported: {ParserFactory.supported_brokerages()}",
        )

    content = (await file.read()).decode("utf-8", errors="ignore")

    service = UploadService(session)
    try:
        upload = await service.process_upload(
            brokerage=brokerage,
            filename=file.filename or "unknown.csv",
            content=content,
            account_label=account_label or "",
        )
    except ValueError as e:
        raise HTTPException(422, str(e))

    return {
        "message": f"Successfully parsed {upload.holdings_count} holdings from {brokerage}",
        "upload": {
            "id": upload.id,
            "brokerage": upload.brokerage,
            "filename": upload.filename,
            "status": upload.status.value,
            "is_demo": upload.is_demo,
            "holdings_count": upload.holdings_count,
            "total_value": upload.total_value,
            "created_at": upload.created_at.isoformat() if upload.created_at else None,
        },
    }


@router.get("/")
async def get_upload_history(session: AsyncSession = Depends(get_session)):
    """Return all upload records ordered by date."""
    service = UploadService(session)
    uploads = await service.get_upload_history()
    return [
        {
            "id": u.id,
            "brokerage": u.brokerage,
            "filename": u.filename,
            "status": u.status.value,
            "is_demo": u.is_demo,
            "holdings_count": u.holdings_count,
            "total_value": u.total_value,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in uploads
    ]
