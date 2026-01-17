"""
BullShip API - FastAPI application for freight quote management.
"""

import os

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import crud, schemas
from .services.quote_processor import process_quote_request
from .auth import (
    create_session_token,
    get_current_user,
    invalidate_token,
    verify_credentials,
)
from .database import Base, engine, get_db
from .routers import quote_requests, quotes, rate_sheets, sops

# API key for receiving quote requests from external services
RECEIVE_QUOTE_API_KEY = os.getenv("RECEIVE_QUOTE_API_KEY", "")

# Drop and recreate all tables on each deployment (nukes old data - fine for hackathon)
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="BullShip API",
    description="API for managing freight quote requests and sent quotes",
    version="0.1.0",
)

# Get allowed origins from environment or use defaults
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:3000",
).split(",")

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Auth models
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    username: str


class MessageResponse(BaseModel):
    message: str


# Auth endpoints (not protected)
@app.post("/api/auth/login", response_model=LoginResponse)
def login(request: LoginRequest):
    """Login with username and password."""
    if not verify_credentials(request.username, request.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_session_token()
    return LoginResponse(token=token, username=request.username)


@app.post("/api/auth/logout", response_model=MessageResponse)
def logout(user: str = Depends(get_current_user)):
    """Logout and invalidate the current token."""
    # Token is validated in get_current_user, we just acknowledge logout
    return MessageResponse(message="Logged out successfully")


@app.get("/api/auth/me")
def get_me(user: str = Depends(get_current_user)):
    """Get current authenticated user."""
    return {"username": user}


# Include routers with authentication dependency
app.include_router(
    quote_requests.router,
    prefix="/api",
    dependencies=[Depends(get_current_user)],
)
app.include_router(
    quotes.router,
    prefix="/api",
    dependencies=[Depends(get_current_user)],
)
app.include_router(
    rate_sheets.router,
    prefix="/api",
    dependencies=[Depends(get_current_user)],
)
app.include_router(
    sops.router,
    prefix="/api",
    dependencies=[Depends(get_current_user)],
)


@app.get("/")
def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "BullShip API"}


@app.get("/api/health")
def health_check():
    """API health check."""
    return {"status": "healthy"}


# External endpoint for receiving quote requests (API key auth)
@app.post("/api/quote-requests/receive", status_code=201)
def receive_quote_request(
    shipment: schemas.ShipmentRequest,
    db: Session = Depends(get_db),
    x_api_key: str = Header(...),
):
    """Receive a fully parsed ShipmentRequest from FATRES and process it.

    The FATRES service handles LLM parsing of the email and produces a
    ShipmentRequest with nested Location/Cargo objects. This endpoint
    transforms it to the database format and triggers the quote pipeline.
    """
    if x_api_key != RECEIVE_QUOTE_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )

    def _infer_request_status(
        request: schemas.ShipmentRequest,
    ) -> schemas.RequestStatus:
        """Infer completeness from provided route/cargo data."""
        if not request.routes:
            return schemas.RequestStatus.INCOMPLETE
        for route in request.routes:
            if not route.origin.raw or not route.destination.raw:
                return schemas.RequestStatus.INCOMPLETE
            if route.mode == schemas.FreightMode.UNKNOWN:
                return schemas.RequestStatus.INCOMPLETE
            if route.mode == schemas.FreightMode.SEA:
                if not route.cargo.container_size or not route.cargo.container_quantity:
                    return schemas.RequestStatus.INCOMPLETE
            elif route.mode == schemas.FreightMode.AIR:
                if route.cargo.weight_kg is None and route.cargo.volume_cbm is None:
                    return schemas.RequestStatus.INCOMPLETE
        return schemas.RequestStatus.COMPLETE

    # Transform FATRES ShipmentRequest to backend QuoteRequestCreate
    routes = [
        schemas.RouteCreate(
            origin_raw=route.origin.raw,
            origin_normalized=route.origin.normalized,
            origin_code=route.origin.code,
            origin_country=route.origin.country,
            destination_raw=route.destination.raw,
            destination_normalized=route.destination.normalized,
            destination_code=route.destination.code,
            destination_country=route.destination.country,
            mode=route.mode,
            container_size=route.cargo.container_size,
            container_quantity=route.cargo.container_quantity,
            weight_kg=route.cargo.weight_kg,
            volume_cbm=route.cargo.volume_cbm,
            commodity=route.cargo.commodity,
        )
        for route in shipment.routes
    ]

    inferred_status = _infer_request_status(shipment)
    request_status = (
        inferred_status
        if inferred_status == schemas.RequestStatus.COMPLETE
        else shipment.status
    )

    quote_request_data = schemas.QuoteRequestCreate(
        sender_email=shipment.sender,
        recipient_email=shipment.recipient,
        subject=shipment.subject,
        body=shipment.body,
        status=request_status,
        routes=routes,
    )

    # Create the quote request in the database
    quote_request = crud.create_quote_request(db, quote_request_data)

    # Process the quote request through the pipeline (skips parsing since routes exist)
    sent_quote = process_quote_request(db, quote_request.id)

    if sent_quote:
        return {
            "status": "ok",
            "quote_request_id": quote_request.id,
            "sent_quote_id": sent_quote.id,
            "grand_total": str(sent_quote.grand_total),
            "currency": sent_quote.currency,
        }
    else:
        return {
            "status": "ok",
            "quote_request_id": quote_request.id,
            "message": "Quote request received but processing failed",
        }
