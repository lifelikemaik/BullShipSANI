"""
API routes for SOPs (Standard Operating Procedures).
"""

import os
import shutil
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/sops", tags=["sops"])

# Upload directory for SOP documents
UPLOAD_DIR = Path("uploads/sops")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("", response_model=list[schemas.SOPListResponse])
def list_sops(
    skip: int = 0,
    limit: int = 100,
    is_active: bool | None = None,
    customer_email: str | None = None,
    db: Session = Depends(get_db),
):
    """List all SOPs with optional filters."""
    sops = crud.get_sops(
        db, skip=skip, limit=limit, is_active=is_active, customer_email=customer_email
    )
    return [
        schemas.SOPListResponse(
            id=sop.id,
            customer_name=sop.customer_name,
            customer_email=sop.customer_email,
            account_type=sop.account_type,
            mode_restriction=sop.mode_restriction,
            discount_percent=sop.discount_percent,
            is_active=sop.is_active,
            created_at=sop.created_at,
        )
        for sop in sops
    ]


@router.get("/{sop_id}", response_model=schemas.SOPResponse)
def get_sop(sop_id: int, db: Session = Depends(get_db)):
    """Get a specific SOP by ID."""
    db_sop = crud.get_sop(db, sop_id)
    if db_sop is None:
        raise HTTPException(status_code=404, detail="SOP not found")
    return crud.sop_to_response(db_sop)


@router.get("/by-email/{customer_email}", response_model=schemas.SOPResponse | None)
def get_sop_by_email(customer_email: str, db: Session = Depends(get_db)):
    """Get an active SOP by customer email. Used for quote calculation."""
    db_sop = crud.get_sop_by_email(db, customer_email)
    if db_sop is None:
        return None
    return crud.sop_to_response(db_sop)


@router.post("", response_model=schemas.SOPResponse, status_code=201)
async def create_sop(
    file: UploadFile | None = File(None),
    customer_name: str = Form(...),
    customer_email: str = Form(...),
    account_type: str | None = Form(None),
    mode_restriction: schemas.SOPModeRestriction | None = Form(None),
    discount_percent: float | None = Form(None),
    margin_percent: float | None = Form(None),
    rules_text: str | None = Form(None),
    db: Session = Depends(get_db),
):
    """Create a new SOP with optional document upload."""
    file_path = None
    filename = None
    file_size = None

    if file:
        # Validate file type
        allowed_extensions = {".docx", ".doc", ".pdf", ".txt"}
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
            file_size = os.path.getsize(file_path)
            filename = file.filename
            file_path = str(file_path)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Create SOP record
    sop_create = schemas.SOPCreate(
        customer_name=customer_name,
        customer_email=customer_email,
        account_type=account_type,
        mode_restriction=mode_restriction,
        discount_percent=discount_percent,
        margin_percent=margin_percent,
        rules_text=rules_text,
        filename=filename,
        file_path=file_path,
        file_size=file_size,
    )

    db_sop = crud.create_sop(db, sop_create)
    return crud.sop_to_response(db_sop)


@router.patch("/{sop_id}", response_model=schemas.SOPResponse)
def update_sop(
    sop_id: int,
    sop_update: schemas.SOPUpdate,
    db: Session = Depends(get_db),
):
    """Update an SOP's configuration."""
    db_sop = crud.update_sop(db, sop_id, sop_update)
    if db_sop is None:
        raise HTTPException(status_code=404, detail="SOP not found")
    return crud.sop_to_response(db_sop)


@router.delete("/{sop_id}", status_code=204)
def delete_sop(sop_id: int, db: Session = Depends(get_db)):
    """Delete an SOP and its file."""
    db_sop = crud.get_sop(db, sop_id)
    if db_sop is None:
        raise HTTPException(status_code=404, detail="SOP not found")

    # Try to delete the file
    if db_sop.file_path:
        try:
            if os.path.exists(db_sop.file_path):
                os.remove(db_sop.file_path)
        except Exception:
            pass  # Continue even if file deletion fails

    if not crud.delete_sop(db, sop_id):
        raise HTTPException(status_code=404, detail="SOP not found")
