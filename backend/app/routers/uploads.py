
"""
Upload router — CSV upload, upload history, and active upload selection.

Note: This router handles CSV-based brokerages (Fidelity, WellsTrade).
Robinhood uses API import via /robinhood/import endpoint.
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

    Parses the file and persists the new holdings to the database.
    The new upload is automatically set as the active one for its brokerage.
    
    Supported CSV brokerages: Fidelity, WellsTrade
    Note: Robinhood uses API import - see /robinhood/import endpoint
    """
    brokerage = brokerage.lower().strip()
    
    # Explicit check for Robinhood to give helpful error
    if brokerage == "robinhood":
        raise HTTPException(
            400,
            "Robinhood uses API import, not CSV. "
            "Please use the 'Connect & Import' button or POST to /robinhood/import"
        )
    
    if brokerage not in ParserFactory.supported_brokerages():
        raise HTTPException(
            400,
            f"Unsupported brokerage for CSV import: '{brokerage}'. "
            f"Supported: {ParserFactory.supported_brokerages()}"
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


@router.get("/by-brokerage/{brokerage}")
async def get_uploads_for_brokerage(
    brokerage: str,
    session: AsyncSession = Depends(get_session),
):
    """
    Return all non-failed uploads for a specific brokerage, ordered by date desc.
    
    Note: This is primarily for CSV-based brokerages (Fidelity, WellsTrade).
    Robinhood API imports also create upload records, but switching between them
    isn't typically needed since the API always fetches current live data.
    """
    service = UploadService(session)
    uploads = await service.get_uploads_for_brokerage(brokerage.lower().strip())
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


@router.put("/{upload_id}/activate")
async def activate_upload(
    upload_id: str,
    session: AsyncSession = Depends(get_session),
):
    """
    Set a specific upload as the active one for its brokerage.
    All other uploads for the same brokerage (and same demo status) are superseded.
    
    Use case: Switch between different historical CSV snapshots for Fidelity/WellsTrade.
    """
    service = UploadService(session)
    try:
        upload = await service.activate_upload(upload_id)
    except ValueError as e:
        raise HTTPException(404, str(e))

    return {
        "message": f"Upload '{upload.filename}' is now active for {upload.brokerage}",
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


@router.delete("/{upload_id}")
async def delete_upload(
    upload_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Delete a specific upload and its holdings."""
    service = UploadService(session)
    try:
        result = await service.delete_upload(upload_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return result