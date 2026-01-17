"""
CRUD operations for database models.
"""

import json
from datetime import datetime

from sqlalchemy.orm import Session

from . import models, schemas


# Quote Request CRUD
def get_quote_requests(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    status: schemas.RequestStatus | None = None,
    agent_status: schemas.AgentStatus | None = None,
    requires_human_review: bool | None = None,
):
    query = db.query(models.QuoteRequest)
    if status:
        query = query.filter(models.QuoteRequest.status == status.value)
    if agent_status:
        query = query.filter(models.QuoteRequest.agent_status == agent_status.value)
    if requires_human_review is not None:
        query = query.filter(models.QuoteRequest.requires_human_review == requires_human_review)
    return query.order_by(models.QuoteRequest.created_at.desc()).offset(skip).limit(limit).all()


def get_quote_request(db: Session, quote_request_id: int):
    return db.query(models.QuoteRequest).filter(models.QuoteRequest.id == quote_request_id).first()


def create_quote_request(db: Session, quote_request: schemas.QuoteRequestCreate):
    db_quote_request = models.QuoteRequest(
        sender_email=quote_request.sender_email,
        sender_name=quote_request.sender_name,
        recipient_email=quote_request.recipient_email,
        subject=quote_request.subject,
        body=quote_request.body,
        status=quote_request.status.value,
        received_at=quote_request.received_at or datetime.utcnow(),
    )
    db.add(db_quote_request)
    db.flush()

    # Add initial activity
    db_activity = models.AgentActivity(
        quote_request_id=db_quote_request.id,
        activity_type="received",
        message="Quote request received via email",
    )
    db.add(db_activity)

    for route in quote_request.routes:
        db_route = models.Route(
            quote_request_id=db_quote_request.id,
            origin_raw=route.origin_raw,
            origin_normalized=route.origin_normalized,
            origin_code=route.origin_code,
            origin_country=route.origin_country,
            destination_raw=route.destination_raw,
            destination_normalized=route.destination_normalized,
            destination_code=route.destination_code,
            destination_country=route.destination_country,
            mode=route.mode.value,
            container_size=route.container_size.value if route.container_size else None,
            container_quantity=route.container_quantity,
            weight_kg=route.weight_kg,
            volume_cbm=route.volume_cbm,
            commodity=route.commodity,
        )
        db.add(db_route)

    db.commit()
    db.refresh(db_quote_request)
    return db_quote_request


def update_quote_request(
    db: Session,
    quote_request_id: int,
    quote_request_update: schemas.QuoteRequestUpdate,
):
    db_quote_request = get_quote_request(db, quote_request_id)
    if db_quote_request is None:
        return None

    if quote_request_update.status is not None:
        db_quote_request.status = quote_request_update.status.value

    if quote_request_update.agent_status is not None:
        db_quote_request.agent_status = quote_request_update.agent_status.value

    if quote_request_update.requires_human_review is not None:
        db_quote_request.requires_human_review = quote_request_update.requires_human_review

    if quote_request_update.clarification_reason is not None:
        db_quote_request.clarification_reason = quote_request_update.clarification_reason

    db.commit()
    db.refresh(db_quote_request)
    return db_quote_request


def delete_quote_request(db: Session, quote_request_id: int):
    db_quote_request = get_quote_request(db, quote_request_id)
    if db_quote_request is None:
        return False
    db.delete(db_quote_request)
    db.commit()
    return True


# Agent Activity CRUD
def create_agent_activity(db: Session, activity: schemas.AgentActivityCreate):
    db_activity = models.AgentActivity(
        quote_request_id=activity.quote_request_id,
        activity_type=activity.activity_type.value,
        message=activity.message,
        details=activity.details,
    )
    db.add(db_activity)
    db.commit()
    db.refresh(db_activity)
    return db_activity


def get_agent_activities(db: Session, quote_request_id: int):
    return (
        db.query(models.AgentActivity)
        .filter(models.AgentActivity.quote_request_id == quote_request_id)
        .order_by(models.AgentActivity.created_at.desc())
        .all()
    )


# Sent Quote CRUD
def get_sent_quotes(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    quote_request_id: int | None = None,
):
    query = db.query(models.SentQuote)
    if quote_request_id:
        query = query.filter(models.SentQuote.quote_request_id == quote_request_id)
    return query.order_by(models.SentQuote.sent_at.desc()).offset(skip).limit(limit).all()


def get_sent_quote(db: Session, sent_quote_id: int):
    return db.query(models.SentQuote).filter(models.SentQuote.id == sent_quote_id).first()


def create_sent_quote(db: Session, sent_quote: schemas.SentQuoteCreate):
    db_sent_quote = models.SentQuote(
        quote_request_id=sent_quote.quote_request_id,
        grand_total=sent_quote.grand_total,
        currency=sent_quote.currency,
        notes=sent_quote.notes,
    )
    db.add(db_sent_quote)
    db.flush()

    for item in sent_quote.line_items:
        db_item = models.QuoteLineItem(
            sent_quote_id=db_sent_quote.id,
            origin=item.origin,
            destination=item.destination,
            mode=item.mode.value,
            base_rate=item.base_rate,
            total=item.total,
            transit_days=item.transit_days,
            container_size=item.container_size.value if item.container_size else None,
            container_quantity=item.container_quantity,
            chargeable_weight_kg=item.chargeable_weight_kg,
            rate_per_kg=item.rate_per_kg,
            min_charge=item.min_charge,
        )
        db.add(db_item)

    db.commit()
    db.refresh(db_sent_quote)
    return db_sent_quote


def delete_sent_quote(db: Session, sent_quote_id: int):
    db_sent_quote = get_sent_quote(db, sent_quote_id)
    if db_sent_quote is None:
        return False
    db.delete(db_sent_quote)
    db.commit()
    return True


# Rate Sheet CRUD
def get_rate_sheets(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    mode: schemas.RateSheetMode | None = None,
    is_active: bool | None = None,
):
    query = db.query(models.RateSheet)
    if mode:
        query = query.filter(models.RateSheet.mode == mode.value)
    if is_active is not None:
        query = query.filter(models.RateSheet.is_active == is_active)
    return query.order_by(models.RateSheet.uploaded_at.desc()).offset(skip).limit(limit).all()


def get_rate_sheet(db: Session, rate_sheet_id: int):
    return db.query(models.RateSheet).filter(models.RateSheet.id == rate_sheet_id).first()


def get_active_rate_sheet(db: Session):
    return db.query(models.RateSheet).filter(models.RateSheet.is_active == True).first()


def create_rate_sheet(db: Session, rate_sheet: schemas.RateSheetCreate):
    db_rate_sheet = models.RateSheet(
        name=rate_sheet.name,
        description=rate_sheet.description,
        filename=rate_sheet.filename,
        file_path=rate_sheet.file_path,
        file_size=rate_sheet.file_size,
        mode=rate_sheet.mode.value,
        carrier=rate_sheet.carrier,
        valid_from=rate_sheet.valid_from,
        valid_to=rate_sheet.valid_to,
    )
    db.add(db_rate_sheet)
    db.commit()
    db.refresh(db_rate_sheet)
    return db_rate_sheet


def update_rate_sheet(
    db: Session,
    rate_sheet_id: int,
    rate_sheet_update: schemas.RateSheetUpdate,
):
    db_rate_sheet = get_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        return None

    update_data = rate_sheet_update.model_dump(exclude_unset=True)

    # Handle is_active specially - deactivate others first
    if update_data.get("is_active") is True:
        db.query(models.RateSheet).filter(
            models.RateSheet.id != rate_sheet_id
        ).update({"is_active": False})

    for field, value in update_data.items():
        if field == "mode" and value is not None:
            value = value.value
        setattr(db_rate_sheet, field, value)

    db.commit()
    db.refresh(db_rate_sheet)
    return db_rate_sheet


def set_active_rate_sheet(db: Session, rate_sheet_id: int):
    """Set a rate sheet as active and deactivate all others."""
    # Deactivate all rate sheets
    db.query(models.RateSheet).update({"is_active": False})

    # Activate the specified one
    db_rate_sheet = get_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        return None

    db_rate_sheet.is_active = True
    db.commit()
    db.refresh(db_rate_sheet)
    return db_rate_sheet


def delete_rate_sheet(db: Session, rate_sheet_id: int):
    db_rate_sheet = get_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        return False
    db.delete(db_rate_sheet)
    db.commit()
    return True


def update_rate_sheet_parsing_status(
    db: Session,
    rate_sheet_id: int,
    status: str,
    error: str | None = None,
):
    """Update the parsing status of a rate sheet."""
    db_rate_sheet = get_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        return None

    db_rate_sheet.parsing_status = status
    db_rate_sheet.parsing_error = error

    if status == "parsed":
        db_rate_sheet.parsed_at = datetime.utcnow()

    db.commit()
    db.refresh(db_rate_sheet)
    return db_rate_sheet


def save_parsed_rates(
    db: Session,
    rate_sheet_id: int,
    sea_rates: list[dict],
    air_rates: list[dict],
    aliases: dict[str, str],
):
    """Save parsed rates from the Excel agent to the database."""
    db_rate_sheet = get_rate_sheet(db, rate_sheet_id)
    if db_rate_sheet is None:
        return None

    # Clear any existing parsed data
    db.query(models.ParsedSeaRate).filter(
        models.ParsedSeaRate.rate_sheet_id == rate_sheet_id
    ).delete()
    db.query(models.ParsedAirRate).filter(
        models.ParsedAirRate.rate_sheet_id == rate_sheet_id
    ).delete()
    db.query(models.LocationAlias).filter(
        models.LocationAlias.rate_sheet_id == rate_sheet_id
    ).delete()

    # Add sea rates
    for rate in sea_rates:
        db_rate = models.ParsedSeaRate(
            rate_sheet_id=rate_sheet_id,
            origin=rate["origin"],
            destination=rate["destination"],
            price_20ft=rate["price_20ft"],
            price_40ft=rate["price_40ft"],
            transit_days=rate["transit_days"],
        )
        db.add(db_rate)

    # Add air rates
    for rate in air_rates:
        db_rate = models.ParsedAirRate(
            rate_sheet_id=rate_sheet_id,
            origin=rate["origin"],
            destination=rate["destination"],
            rate_per_kg=rate["rate_per_kg"],
            min_charge=rate["min_charge"],
            transit_days=rate["transit_days"],
        )
        db.add(db_rate)

    # Add location aliases
    for alias, canonical_name in aliases.items():
        db_alias = models.LocationAlias(
            rate_sheet_id=rate_sheet_id,
            alias=alias,
            canonical_name=canonical_name,
        )
        db.add(db_alias)

    # Update parsing status
    db_rate_sheet.parsing_status = "parsed"
    db_rate_sheet.parsed_at = datetime.utcnow()
    db_rate_sheet.parsing_error = None

    db.commit()
    db.refresh(db_rate_sheet)
    return db_rate_sheet


# SOP CRUD
def _serialize_json_field(value):
    """Serialize a Pydantic model or list to JSON string."""
    if value is None:
        return None
    if isinstance(value, list):
        return json.dumps([v.model_dump() if hasattr(v, "model_dump") else v for v in value])
    if hasattr(value, "model_dump"):
        return json.dumps(value.model_dump())
    return json.dumps(value)


def _deserialize_json_field(value, model_class=None):
    """Deserialize a JSON string to Python object."""
    if value is None:
        return None
    data = json.loads(value)
    if model_class and isinstance(data, list):
        return [model_class(**item) for item in data]
    if model_class and isinstance(data, dict):
        return model_class(**data)
    return data


def get_sops(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    is_active: bool | None = None,
    customer_email: str | None = None,
):
    """List SOPs with optional filters."""
    query = db.query(models.SOP)
    if is_active is not None:
        query = query.filter(models.SOP.is_active == is_active)
    if customer_email:
        query = query.filter(models.SOP.customer_email == customer_email)
    return query.order_by(models.SOP.created_at.desc()).offset(skip).limit(limit).all()


def get_sop(db: Session, sop_id: int):
    """Get a specific SOP by ID."""
    return db.query(models.SOP).filter(models.SOP.id == sop_id).first()


def get_sop_by_email(db: Session, customer_email: str):
    """Get an active SOP by customer email."""
    return (
        db.query(models.SOP)
        .filter(models.SOP.customer_email == customer_email, models.SOP.is_active == True)
        .first()
    )


def create_sop(db: Session, sop: schemas.SOPCreate):
    """Create a new SOP."""
    db_sop = models.SOP(
        customer_name=sop.customer_name,
        customer_email=sop.customer_email,
        account_type=sop.account_type,
        filename=sop.filename,
        file_path=sop.file_path,
        file_size=sop.file_size,
        mode_restriction=sop.mode_restriction.value if sop.mode_restriction else None,
        discount_percent=sop.discount_percent,
        margin_percent=sop.margin_percent,
        volume_discounts=_serialize_json_field(sop.volume_discounts),
        allowed_origins=_serialize_json_field(sop.allowed_origins),
        allowed_destinations=_serialize_json_field(sop.allowed_destinations),
        special_fees=_serialize_json_field(sop.special_fees),
        output_preferences=_serialize_json_field(sop.output_preferences),
        rules_text=sop.rules_text,
    )
    db.add(db_sop)
    db.commit()
    db.refresh(db_sop)
    return db_sop


def update_sop(db: Session, sop_id: int, sop_update: schemas.SOPUpdate):
    """Update an existing SOP."""
    db_sop = get_sop(db, sop_id)
    if db_sop is None:
        return None

    update_data = sop_update.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if field == "mode_restriction" and value is not None:
            value = value.value
        elif field in ("volume_discounts", "allowed_origins", "allowed_destinations", "special_fees", "output_preferences"):
            value = _serialize_json_field(value)
        setattr(db_sop, field, value)

    db.commit()
    db.refresh(db_sop)
    return db_sop


def delete_sop(db: Session, sop_id: int):
    """Delete an SOP."""
    db_sop = get_sop(db, sop_id)
    if db_sop is None:
        return False
    db.delete(db_sop)
    db.commit()
    return True


def sop_to_response(db_sop: models.SOP) -> dict:
    """Convert a database SOP to a response dict with deserialized JSON fields."""
    return {
        "id": db_sop.id,
        "customer_name": db_sop.customer_name,
        "customer_email": db_sop.customer_email,
        "account_type": db_sop.account_type,
        "filename": db_sop.filename,
        "file_path": db_sop.file_path,
        "file_size": db_sop.file_size,
        "mode_restriction": db_sop.mode_restriction,
        "discount_percent": db_sop.discount_percent,
        "margin_percent": db_sop.margin_percent,
        "volume_discounts": _deserialize_json_field(db_sop.volume_discounts, schemas.VolumeDiscountTier),
        "allowed_origins": _deserialize_json_field(db_sop.allowed_origins),
        "allowed_destinations": _deserialize_json_field(db_sop.allowed_destinations),
        "special_fees": _deserialize_json_field(db_sop.special_fees, schemas.SpecialFee),
        "output_preferences": _deserialize_json_field(db_sop.output_preferences, schemas.OutputPreferences),
        "rules_text": db_sop.rules_text,
        "is_active": db_sop.is_active,
        "created_at": db_sop.created_at,
        "updated_at": db_sop.updated_at,
    }
