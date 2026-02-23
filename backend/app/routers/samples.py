"""
Samples router — demo data endpoints for testing.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.services.sample_service import SampleDataService

router = APIRouter(prefix="/samples", tags=["samples"])


@router.post("/generate")
async def generate_sample_files(session: AsyncSession = Depends(get_session)):
    """Generate sample CSV files on disk (does not load into DB)."""
    service = SampleDataService(session)
    files = service.generate_sample_files()
    return {
        "message": "Sample CSV files generated",
        "files": [str(f) for f in files],
    }


@router.post("/load")
async def load_sample_data(session: AsyncSession = Depends(get_session)):
    """Generate sample files AND load them into the database."""
    service = SampleDataService(session)
    result = await service.load_samples()
    return result
