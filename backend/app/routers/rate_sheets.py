"""
API routes for rate sheets.
"""

import asyncio
import os
import shutil
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db, SessionLocal

router = APIRouter(prefix="/rate-sheets", tags=["rate-sheets"])

# Upload directory for rate sheets
UPLOAD_DIR = Path("uploads/rate_sheets")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("", response_model=list[schemas.RateSheetListResponse])
def list_rate_sheets(
    skip: int = 0,
    limit: int = 100,
    mode: schemas.RateSheetMode | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
):
    """List all rate sheets with optional filters."""
    rate_sheets = crud.get_rate_sheets(
        db, skip=skip, limit=limit, mode=mode, is_active=is_active
    )
    # Add counts for the list response
    return [
        schemas.RateSheetListResponse(
            id=rs.id,
            name=rs.name,
            mode=rs.mode,
            carrier=rs.carrier,
            filename=rs.filename,
            file_size=rs.file_size,
            is_active=rs.is_active,
            parsing_status=rs.parsing_status,
            valid_from=rs.valid_from,
            valid_to=rs.valid_to,
            uploaded_at=rs.uploaded_at,
            sea_rate_count=len(rs.sea_rates),
            air_rate_count=len(rs.air_rates),
        )
        for rs in rate_sheets
    ]


@router.get("/active", response_model=schemas.RateSheetDetailResponse | None)
def get_active_rate_sheet(db: Session = Depends(get_db)):
    """Get the currently active rate sheet with parsed rates."""
    return crud.get_active_rate_sheet(db)


@router.get("/{rate_sheet_id}", response_model=schemas.RateSheetDetailResponse)
def get_rate_sheet(rate_sheet_id: int, db: Session = Depends(get_db)):
    """Get a specific rate sheet by ID with parsed rates."""
    db_rate_sheet = crud.get_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        raise HTTPException(status_code=404, detail="Rate sheet not found")
    return db_rate_sheet


@router.post("", response_model=schemas.RateSheetResponse, status_code=201)
async def upload_rate_sheet(
    file: UploadFile = File(...),
    name: str = Form(...),
    description: str | None = Form(None),
    mode: schemas.RateSheetMode = Form(schemas.RateSheetMode.BOTH),
    carrier: str | None = Form(None),
    valid_from: datetime | None = Form(None),
    valid_to: datetime | None = Form(None),
    db: Session = Depends(get_db),
):
    """Upload a new rate sheet file."""
    # Validate file type
    allowed_extensions = {".xlsx", ".xls", ".csv"}
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed types: {', '.join(allowed_extensions)}",
        )

    # Generate unique filename
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{file.filename}"
    file_path = UPLOAD_DIR / safe_filename

    # Save file
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Get file size
    file_size = os.path.getsize(file_path)

    # Create rate sheet record
    rate_sheet_create = schemas.RateSheetCreate(
        name=name,
        description=description,
        filename=file.filename,
        file_path=str(file_path),
        file_size=file_size,
        mode=mode,
        carrier=carrier,
        valid_from=valid_from,
        valid_to=valid_to,
    )

    return crud.create_rate_sheet(db, rate_sheet_create)


@router.patch("/{rate_sheet_id}", response_model=schemas.RateSheetResponse)
def update_rate_sheet(
    rate_sheet_id: int,
    rate_sheet_update: schemas.RateSheetUpdate,
    db: Session = Depends(get_db),
):
    """Update a rate sheet's metadata."""
    db_rate_sheet = crud.update_rate_sheet(db, rate_sheet_id, rate_sheet_update)
    if db_rate_sheet is None:
        raise HTTPException(status_code=404, detail="Rate sheet not found")
    return db_rate_sheet


@router.post("/{rate_sheet_id}/activate", response_model=schemas.RateSheetResponse)
def activate_rate_sheet(rate_sheet_id: int, db: Session = Depends(get_db)):
    """Set a rate sheet as the active one (deactivates all others)."""
    db_rate_sheet = crud.set_active_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        raise HTTPException(status_code=404, detail="Rate sheet not found")
    return db_rate_sheet


@router.delete("/{rate_sheet_id}", status_code=204)
def delete_rate_sheet(rate_sheet_id: int, db: Session = Depends(get_db)):
    """Delete a rate sheet and its file."""
    db_rate_sheet = crud.get_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        raise HTTPException(status_code=404, detail="Rate sheet not found")

    # Try to delete the file
    try:
        if os.path.exists(db_rate_sheet.file_path):
            os.remove(db_rate_sheet.file_path)
    except Exception:
        pass  # Continue even if file deletion fails

    if not crud.delete_rate_sheet(db, rate_sheet_id):
        raise HTTPException(status_code=404, detail="Rate sheet not found")


def _run_parsing_task(rate_sheet_id: int, file_path: str):
    """Background task to parse a rate sheet using the Excel agent."""
    db = SessionLocal()
    try:
        # Update status to parsing
        crud.update_rate_sheet_parsing_status(db, rate_sheet_id, "parsing")

        # Import and run the Excel agent (use asyncio.run for the async function)
        from app.excel_agent import parse_xlsx_async

        calculator = asyncio.run(parse_xlsx_async(file_path))
        rate_sheet = calculator.rate_sheet

        # Convert Pydantic models to dicts
        sea_rates = [
            {
                "origin": r.origin,
                "destination": r.destination,
                "price_20ft": r.price_20ft,
                "price_40ft": r.price_40ft,
                "transit_days": r.transit_days,
            }
            for r in rate_sheet.sea_rates
        ]
        air_rates = [
            {
                "origin": r.origin,
                "destination": r.destination,
                "rate_per_kg": r.rate_per_kg,
                "min_charge": r.min_charge,
                "transit_days": r.transit_days,
            }
            for r in rate_sheet.air_rates
        ]

        # Save parsed rates to database
        crud.save_parsed_rates(
            db,
            rate_sheet_id,
            sea_rates=sea_rates,
            air_rates=air_rates,
            aliases=rate_sheet.aliases,
        )
    except Exception as e:
        # Update status to error
        crud.update_rate_sheet_parsing_status(
            db, rate_sheet_id, "error", error=str(e)
        )
    finally:
        db.close()


@router.post("/{rate_sheet_id}/parse", response_model=schemas.RateSheetResponse)
async def parse_rate_sheet(
    rate_sheet_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Trigger parsing of a rate sheet using the Excel agent.

    Parsing runs in the background. Poll the rate sheet to check parsing_status.
    """
    db_rate_sheet = crud.get_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        raise HTTPException(status_code=404, detail="Rate sheet not found")

    # Check if already parsing
    if db_rate_sheet.parsing_status == "parsing":
        raise HTTPException(status_code=400, detail="Rate sheet is already being parsed")

    # Update status to parsing immediately
    crud.update_rate_sheet_parsing_status(db, rate_sheet_id, "parsing")

    # Queue the parsing task
    background_tasks.add_task(
        _run_parsing_task,
        rate_sheet_id,
        db_rate_sheet.file_path,
    )

    # Refresh and return
    db.refresh(db_rate_sheet)
    return db_rate_sheet
