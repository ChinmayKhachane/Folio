"""Pydantic schemas for Upload records."""

from pydantic import BaseModel


class UploadResponse(BaseModel):
    """Returned after a successful CSV upload."""
    id: str
    brokerage: str
    filename: str
    status: str
    holdings_count: int
    total_value: float
    created_at: str | None = None

    model_config = {"from_attributes": True}
