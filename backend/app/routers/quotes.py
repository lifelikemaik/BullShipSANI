"""
API routes for sent quotes.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/quotes", tags=["quotes"])


@router.get("", response_model=list[schemas.SentQuoteListResponse])
def list_sent_quotes(
    skip: int = 0,
    limit: int = 100,
    quote_request_id: int | None = None,
    db: Session = Depends(get_db),
):
    """List all sent quotes with optional filter by quote request."""
    sent_quotes = crud.get_sent_quotes(
        db, skip=skip, limit=limit, quote_request_id=quote_request_id
    )
    return [
        schemas.SentQuoteListResponse(
            id=sq.id,
            quote_request_id=sq.quote_request_id,
            grand_total=sq.grand_total,
            currency=sq.currency,
            sent_at=sq.sent_at,
            line_item_count=len(sq.line_items),
        )
        for sq in sent_quotes
    ]


@router.get("/{sent_quote_id}", response_model=schemas.SentQuoteResponse)
def get_sent_quote(sent_quote_id: int, db: Session = Depends(get_db)):
    """Get a specific sent quote by ID."""
    db_sent_quote = crud.get_sent_quote(db, sent_quote_id)
    if db_sent_quote is None:
        raise HTTPException(status_code=404, detail="Sent quote not found")
    return db_sent_quote


@router.post("", response_model=schemas.SentQuoteResponse, status_code=201)
def create_sent_quote(
    sent_quote: schemas.SentQuoteCreate,
    db: Session = Depends(get_db),
):
    """Create a new sent quote."""
    # Verify the quote request exists
    db_quote_request = crud.get_quote_request(db, sent_quote.quote_request_id)
    if db_quote_request is None:
        raise HTTPException(status_code=404, detail="Quote request not found")

    return crud.create_sent_quote(db, sent_quote)


@router.delete("/{sent_quote_id}", status_code=204)
def delete_sent_quote(sent_quote_id: int, db: Session = Depends(get_db)):
    """Delete a sent quote."""
    if not crud.delete_sent_quote(db, sent_quote_id):
        raise HTTPException(status_code=404, detail="Sent quote not found")
