"""
Robinhood API import router — authenticates via robin_stocks and imports positions.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.services.robinhood_service import RobinhoodService
from app.services.upload_service import UploadService

router = APIRouter(prefix="/robinhood", tags=["robinhood"])


class RobinhoodLoginRequest(BaseModel):
    """Request body for Robinhood API import."""
    username: str
    password: str
    account_label: str | None = None


@router.post("/import")
async def import_from_robinhood(
        body: RobinhoodLoginRequest,
        session: AsyncSession = Depends(get_session),
):
    """
    Authenticate with Robinhood and import current holdings.

    Logs in via robin_stocks, fetches all open stock positions,
    and persists them through the standard upload pipeline.

    If MFA is enabled on your Robinhood account, you'll receive
    a push notification on your phone to approve the login.
    """
    rh_service = RobinhoodService()

    # 1. Authenticate
    try:
        rh_service.login(
            username=body.username,
            password=body.password,
        )
    except ValueError as e:
        raise HTTPException(401, str(e))

    # 2. Fetch holdings
    try:
        parsed_holdings = rh_service.fetch_holdings(
            account_label=body.account_label or "",
        )
    except ValueError as e:
        raise HTTPException(422, str(e))
    finally:
        # Always log out after fetching data
        rh_service.logout()

    # 3. Persist through the upload service using the new direct-import method
    upload_service = UploadService(session)
    try:
        upload = await upload_service.process_direct_import(
            brokerage="robinhood",
            holdings=parsed_holdings,
            source_label="Robinhood API",
            account_label=body.account_label or "",
        )
    except ValueError as e:
        raise HTTPException(422, str(e))

    return {
        "message": f"Successfully imported {upload.holdings_count} holdings from Robinhood",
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