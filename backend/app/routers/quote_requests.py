"""
API routes for quote requests.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/quote-requests", tags=["quote-requests"])


@router.get("", response_model=list[schemas.QuoteRequestListResponse])
def list_quote_requests(
    skip: int = 0,
    limit: int = 100,
    status: schemas.RequestStatus | None = None,
    agent_status: schemas.AgentStatus | None = None,
    requires_human_review: bool | None = None,
    db: Session = Depends(get_db),
):
    """List all quote requests with optional filters."""
    quote_requests = crud.get_quote_requests(
        db,
        skip=skip,
        limit=limit,
        status=status,
        agent_status=agent_status,
        requires_human_review=requires_human_review,
    )
    return [
        schemas.QuoteRequestListResponse(
            id=qr.id,
            sender_email=qr.sender_email,
            sender_name=qr.sender_name,
            subject=qr.subject,
            status=qr.status,
            agent_status=qr.agent_status,
            requires_human_review=qr.requires_human_review,
            received_at=qr.received_at,
            created_at=qr.created_at,
            route_count=len(qr.routes),
        )
        for qr in quote_requests
    ]


@router.get("/{quote_request_id}", response_model=schemas.QuoteRequestResponse)
def get_quote_request(quote_request_id: int, db: Session = Depends(get_db)):
    """Get a specific quote request by ID."""
    db_quote_request = crud.get_quote_request(db, quote_request_id)
    if db_quote_request is None:
        raise HTTPException(status_code=404, detail="Quote request not found")
    return db_quote_request


@router.post("", response_model=schemas.QuoteRequestResponse, status_code=201)
def create_quote_request(
    quote_request: schemas.QuoteRequestCreate,
    db: Session = Depends(get_db),
):
    """Create a new quote request."""
    return crud.create_quote_request(db, quote_request)


@router.patch("/{quote_request_id}", response_model=schemas.QuoteRequestResponse)
def update_quote_request(
    quote_request_id: int,
    quote_request_update: schemas.QuoteRequestUpdate,
    db: Session = Depends(get_db),
):
    """Update a quote request's status or agent status."""
    db_quote_request = crud.update_quote_request(db, quote_request_id, quote_request_update)
    if db_quote_request is None:
        raise HTTPException(status_code=404, detail="Quote request not found")
    return db_quote_request


@router.delete("/{quote_request_id}", status_code=204)
def delete_quote_request(quote_request_id: int, db: Session = Depends(get_db)):
    """Delete a quote request."""
    if not crud.delete_quote_request(db, quote_request_id):
        raise HTTPException(status_code=404, detail="Quote request not found")


# Agent Activity endpoints
@router.post(
    "/{quote_request_id}/activities",
    response_model=schemas.AgentActivityResponse,
    status_code=201,
)
def create_activity(
    quote_request_id: int,
    activity: schemas.AgentActivityBase,
    db: Session = Depends(get_db),
):
    """Add an activity log entry for a quote request."""
    db_quote_request = crud.get_quote_request(db, quote_request_id)
    if db_quote_request is None:
        raise HTTPException(status_code=404, detail="Quote request not found")

    activity_create = schemas.AgentActivityCreate(
        quote_request_id=quote_request_id,
        activity_type=activity.activity_type,
        message=activity.message,
        details=activity.details,
    )
    return crud.create_agent_activity(db, activity_create)


@router.get(
    "/{quote_request_id}/activities",
    response_model=list[schemas.AgentActivityResponse],
)
def list_activities(quote_request_id: int, db: Session = Depends(get_db)):
    """Get all activity log entries for a quote request."""
    db_quote_request = crud.get_quote_request(db, quote_request_id)
    if db_quote_request is None:
        raise HTTPException(status_code=404, detail="Quote request not found")

    return crud.get_agent_activities(db, quote_request_id)
