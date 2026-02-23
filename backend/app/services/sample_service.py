"""
Sample data service — generates realistic demo CSVs and loads them.
"""

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.services.upload_service import UploadService

SAMPLES_DIR = settings.EXPORT_DIR.parent / "samples"

_FIDELITY_CSV = """Account Number/Name,Symbol,Description,Quantity,Last Price,Current Value,Today's Gain/Loss Dollar,Today's Gain/Loss Percent,Total Gain/Loss Dollar,Total Gain/Loss Percent,Cost Basis Per Share,Cost Basis Total,Type
INDIVIDUAL - X12345678,AAPL,APPLE INC,50,$229.98,"$11,499.00",$125.00,+1.10%,"$2,499.00",+27.77%,$179.98,"$8,999.00",Cash
INDIVIDUAL - X12345678,MSFT,MICROSOFT CORP,30,$442.15,"$13,264.50",$78.00,+0.59%,"$3,264.50",+32.65%,$333.33,"$9,999.90",Cash
INDIVIDUAL - X12345678,GOOGL,ALPHABET INC CL A,25,$178.50,"$4,462.50",$45.00,+1.02%,"$712.50",+19.00%,$150.00,"$3,750.00",Cash
INDIVIDUAL - X12345678,VTI,VANGUARD TOTAL STOCK MARKET ETF,100,$265.80,"$26,580.00",$230.00,+0.87%,"$6,580.00",+32.90%,$200.00,"$20,000.00",Cash
INDIVIDUAL - X12345678,AMZN,AMAZON.COM INC,20,$198.75,"$3,975.00",$35.00,+0.89%,"$775.00",+24.22%,$160.00,"$3,200.00",Cash
INDIVIDUAL - X12345678,NVDA,NVIDIA CORP,40,$135.50,"$5,420.00",$280.00,+5.45%,"$2,220.00",+69.38%,$80.00,"$3,200.00",Cash
INDIVIDUAL - X12345678,SPAXX,FIDELITY GOVT MONEY MARKET,1,"$1.00","$5,340.00",$0.00,0.00%,$0.00,0.00%,$1.00,"$5,340.00",Cash
ROTH IRA - X98765432,VTI,VANGUARD TOTAL STOCK MARKET ETF,75,$265.80,"$19,935.00",$172.50,+0.87%,"$4,935.00",+32.90%,$200.00,"$15,000.00",Cash
ROTH IRA - X98765432,VXUS,VANGUARD TOTAL INTERNATIONAL ETF,120,$58.90,"$7,068.00",$48.00,+0.68%,"$1,068.00",+17.80%,$50.00,"$6,000.00",Cash
ROTH IRA - X98765432,BND,VANGUARD TOTAL BOND MARKET ETF,80,$71.25,"$5,700.00",-$16.00,-0.28%,"-$300.00",-5.00%,$75.00,"$6,000.00",Cash"""

_WELLSTRADE_CSV = """Account,Symbol,Security Description,Quantity,Price,Market Value,Cost Basis,Unrealized Gain/Loss,Unrealized Gain/Loss %
WFA-7891234,AAPL,APPLE INC COM,25,$229.98,"$5,749.50","$4,500.00","$1,249.50",27.77%
WFA-7891234,JPM,JPMORGAN CHASE & CO COM,40,$248.30,"$9,932.00","$7,200.00","$2,732.00",37.94%
WFA-7891234,JNJ,JOHNSON & JOHNSON COM,35,$155.70,"$5,449.50","$5,950.00","-$500.50",-8.41%
WFA-7891234,PG,PROCTER & GAMBLE CO COM,30,$168.45,"$5,053.50","$4,200.00","$853.50",20.32%
WFA-7891234,XOM,EXXON MOBIL CORP COM,50,$108.20,"$5,410.00","$4,500.00","$910.00",20.22%
WFA-7891234,VYM,VANGUARD HIGH DIVIDEND YIELD ETF,60,$119.55,"$7,173.00","$6,000.00","$1,173.00",19.55%
WFA-7891234,SCHD,SCHWAB US DIVIDEND EQUITY ETF,80,$82.40,"$6,592.00","$5,600.00","$992.00",17.71%
WFA-7891234,CASH,CASH BALANCE,1,$1.00,"$3,215.00","$3,215.00",$0.00,0.00%"""

_ROBINHOOD_CSV = """Instrument,Symbol,Quantity,Average Cost,Total Cost,Current Price,Equity,Total Return,Percent Change
NVIDIA Corp,NVDA,35,$82.50,"$2,887.50",$135.50,"$4,742.50","$1,855.00",64.26%
Tesla Inc,TSLA,15,$195.00,"$2,925.00",$248.30,"$3,724.50",$799.50,27.33%
Advanced Micro Devices,AMD,60,$112.00,"$6,720.00",$158.45,"$9,507.00","$2,787.00",41.47%
Palantir Technologies,PLTR,200,$15.50,"$3,100.00",$82.90,"$16,580.00","$13,480.00",434.84%
SoFi Technologies,SOFI,150,$7.80,"$1,170.00",$12.35,"$1,852.50",$682.50,58.33%
Apple Inc,AAPL,10,$165.00,"$1,650.00",$229.98,"$2,299.80",$649.80,39.38%
Bitcoin (BTC),BTC,0.5,"$42,000.00","$21,000.00","$97,500.00","$48,750.00","$27,750.00",132.14%
Ethereum (ETH),ETH,3.0,"$2,200.00","$6,600.00","$3,450.00","$10,350.00","$3,750.00",56.82%
VOO S&P 500 ETF,VOO,12,$420.00,"$5,040.00",$535.80,"$6,429.60","$1,389.60",27.57%"""


class SampleDataService:
    """Generates and loads sample brokerage data for demo/testing."""

    def __init__(self, session: AsyncSession):
        self._session = session

    def generate_sample_files(self) -> list[Path]:
        """Write sample CSV files to disk and return their paths."""
        SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

        files = []
        for name, content in [
            ("fidelity_sample.csv", _FIDELITY_CSV),
            ("wellstrade_sample.csv", _WELLSTRADE_CSV),
            ("robinhood_sample.csv", _ROBINHOOD_CSV),
        ]:
            path = SAMPLES_DIR / name
            path.write_text(content.strip())
            files.append(path)

        return files

    async def load_samples(self) -> dict:
        """Generate sample files, parse them, and load into the database."""
        self.generate_sample_files()

        upload_service = UploadService(self._session)
        total_count = 0
        brokerages_loaded = []

        for brokerage in ("fidelity", "wellstrade", "robinhood"):
            path = SAMPLES_DIR / f"{brokerage}_sample.csv"
            content = path.read_text()
            upload = await upload_service.process_upload(
                brokerage=brokerage,
                filename=f"{brokerage}_sample.csv",
                content=content,
                is_demo=True,
            )
            total_count += upload.holdings_count
            brokerages_loaded.append(brokerage)

        return {
            "message": f"Loaded {total_count} sample holdings across {len(brokerages_loaded)} brokerages",
            "count": total_count,
            "brokerages": brokerages_loaded,
        }
