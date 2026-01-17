"""
Quote processing pipeline service.

Handles the full flow from receiving an email to sending a quote:
1. Parse email to extract route information (dummy for now)
2. Look up rates from active rate sheet
3. Calculate quote pricing
4. Send quote to customer
"""

import logging
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from .. import crud, models, schemas
from .email_service import send_quote_email

# Configure logging
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


# =============================================================================
# Email Parsing (Dummy Implementation)
# =============================================================================

def parse_email(quote_request: models.QuoteRequest) -> list[schemas.RouteCreate]:
    """
    Parse an email to extract route information.

    TODO: Replace with actual LLM-based email parsing.
    For now, returns dummy test routes.
    """
    # Dummy parsed routes - in reality this would use an LLM to parse the email
    return [
        schemas.RouteCreate(
            origin_raw="Shanghai",
            origin_normalized="Shanghai, China",
            origin_code="SHA",
            origin_country="China",
            destination_raw="Los Angeles",
            destination_normalized="Los Angeles, USA",
            destination_code="LAX",
            destination_country="USA",
            mode=schemas.FreightMode.SEA,
            container_size=schemas.ContainerSize.FORTY_FT,
            container_quantity=2,
            commodity="Electronics",
        ),
    ]


# =============================================================================
# Rate Lookup & Quote Calculation
# =============================================================================

def find_matching_rate(
    rate_sheet: models.RateSheet,
    origin: str,
    destination: str,
    mode: schemas.FreightMode,
) -> Optional[models.ParsedSeaRate | models.ParsedAirRate]:
    """Find a matching rate from the rate sheet."""
    origin_lower = origin.lower() if origin else ""
    destination_lower = destination.lower() if destination else ""

    if mode == schemas.FreightMode.SEA:
        for rate in rate_sheet.sea_rates:
            if (origin_lower in rate.origin.lower() and
                destination_lower in rate.destination.lower()):
                return rate
    elif mode == schemas.FreightMode.AIR:
        for rate in rate_sheet.air_rates:
            if (origin_lower in rate.origin.lower() and
                destination_lower in rate.destination.lower()):
                return rate

    return None


def calculate_line_item(
    route: schemas.RouteCreate,
    rate: Optional[models.ParsedSeaRate | models.ParsedAirRate],
    margin_percent: Decimal = Decimal("0.15"),
) -> schemas.QuoteLineItemCreate:
    """
    Calculate a quote line item for a route with margin applied.
    
    Args:
        route: The route to quote
        rate: The rate from the rate sheet (if found)
        margin_percent: Margin to apply on top of base price (default 15%)
    
    Returns:
        QuoteLineItemCreate with margin applied to total
    """
    origin = route.origin_normalized or route.origin_raw
    destination = route.destination_normalized or route.destination_raw

    if rate is None:
        # No rate found - use dummy pricing
        if route.mode == schemas.FreightMode.SEA:
            base_rate = Decimal("2500.00")
            quantity = route.container_quantity or 1
            subtotal = base_rate * quantity
            total = subtotal * (Decimal("1") + margin_percent)
            return schemas.QuoteLineItemCreate(
                origin=origin,
                destination=destination,
                mode=route.mode,
                base_rate=base_rate,
                total=total,
                transit_days=21,
                container_size=route.container_size,
                container_quantity=route.container_quantity,
            )
        else:  # AIR or UNKNOWN
            rate_per_kg = Decimal("4.50")
            weight = route.weight_kg or Decimal("100")
            min_charge = Decimal("150.00")
            subtotal = max(rate_per_kg * weight, min_charge)
            total = subtotal * (Decimal("1") + margin_percent)
            return schemas.QuoteLineItemCreate(
                origin=origin,
                destination=destination,
                mode=schemas.FreightMode.AIR if route.mode == schemas.FreightMode.AIR else schemas.FreightMode.SEA,
                base_rate=rate_per_kg,
                total=total,
                transit_days=5,
                chargeable_weight_kg=weight,
                rate_per_kg=rate_per_kg,
                min_charge=min_charge,
            )

    # Use actual rate from rate sheet
    if isinstance(rate, models.ParsedSeaRate):
        if route.container_size == schemas.ContainerSize.TWENTY_FT:
            base_rate = rate.price_20ft
        else:
            base_rate = rate.price_40ft
        quantity = route.container_quantity or 1
        subtotal = base_rate * quantity
        total = subtotal * (Decimal("1") + margin_percent)
        return schemas.QuoteLineItemCreate(
            origin=origin,
            destination=destination,
            mode=schemas.FreightMode.SEA,
            base_rate=base_rate,
            total=total,
            transit_days=rate.transit_days,
            container_size=route.container_size,
            container_quantity=route.container_quantity,
        )
    else:  # ParsedAirRate
        weight = route.weight_kg or Decimal("100")
        subtotal = max(rate.rate_per_kg * weight, rate.min_charge)
        total = subtotal * (Decimal("1") + margin_percent)
        return schemas.QuoteLineItemCreate(
            origin=origin,
            destination=destination,
            mode=schemas.FreightMode.AIR,
            base_rate=rate.rate_per_kg,
            total=total,
            transit_days=rate.transit_days,
            chargeable_weight_kg=weight,
            rate_per_kg=rate.rate_per_kg,
            min_charge=rate.min_charge,
        )


def calculate_quote(
    routes: list[schemas.RouteCreate],
    rate_sheet: Optional[models.RateSheet],
) -> tuple[list[schemas.QuoteLineItemCreate], Decimal]:
    """
    Calculate quote line items and grand total for the given routes.

    Returns:
        Tuple of (line_items, grand_total)
    """
    line_items = []
    grand_total = Decimal("0")

    for route in routes:
        # Try to find matching rate
        rate = None
        if rate_sheet:
            rate = find_matching_rate(
                rate_sheet,
                route.origin_normalized or route.origin_raw,
                route.destination_normalized or route.destination_raw,
                route.mode,
            )

        line_item = calculate_line_item(route, rate)
        line_items.append(line_item)
        grand_total += line_item.total

    return line_items, grand_total


# =============================================================================
# Quote Sending (Placeholder)
# =============================================================================

def send_quote(
    quote_request: models.QuoteRequest,
    sent_quote: models.SentQuote,
) -> bool:
    """
    Send the quote to the customer via email using SMTP with PDF attachment.
    """
    logger.info("\n" + "=" * 80)
    logger.info("🚀 INITIATING QUOTE EMAIL SEND")
    logger.info("=" * 80)
    logger.info(f"📧 Recipient: {quote_request.sender_email}")
    logger.info(f"📋 Subject: RE: {quote_request.subject}")
    logger.info(f"🔢 Quote ID: {sent_quote.id}")
    logger.info(f"🔢 Quote Request ID: {quote_request.id}")
    logger.info(f"💰 Grand Total: {sent_quote.currency} {sent_quote.grand_total}")
    logger.info(f"📦 Line Items: {len(sent_quote.line_items)}")
    logger.info("-" * 80)

    # Validate email address
    if not quote_request.sender_email:
        logger.error("❌ ERROR: Quote request has no sender email address!")
        logger.error(f"   Quote Request ID: {quote_request.id}")
        return False
    
    # Validate quote has line items
    if not sent_quote.line_items or len(sent_quote.line_items) == 0:
        logger.warning("⚠️  WARNING: Quote has no line items!")
        logger.warning(f"   Quote ID: {sent_quote.id}")

    # Send the actual email
    logger.info("📤 Calling email service...")
    try:
        result = send_quote_email(
            to_email=quote_request.sender_email,
            subject=quote_request.subject,
            quote_request=quote_request,
            sent_quote=sent_quote,
        )

        if result["success"]:
            logger.info("=" * 80)
            logger.info(f"✅ EMAIL SENT SUCCESSFULLY!")
            logger.info(f"   Email ID: {result.get('id')}")
            logger.info(f"   Recipient: {quote_request.sender_email}")
            logger.info(f"   Quote ID: {sent_quote.id}")
            logger.info("=" * 80 + "\n")
        else:
            logger.error("=" * 80)
            logger.error(f"❌ EMAIL SENDING FAILED!")
            logger.error(f"   Error: {result.get('message')}")
            logger.error(f"   Recipient: {quote_request.sender_email}")
            logger.error(f"   Quote ID: {sent_quote.id}")
            logger.error("=" * 80 + "\n")

        return result["success"]
        
    except Exception as e:
        logger.error("=" * 80)
        logger.error("❌ EXCEPTION IN SEND_QUOTE")
        logger.error("=" * 80)
        logger.error(f"Exception type: {type(e).__name__}")
        logger.error(f"Exception message: {str(e)}")
        logger.error(f"Quote ID: {sent_quote.id}")
        logger.error(f"Recipient: {quote_request.sender_email}")
        import traceback
        logger.error(traceback.format_exc())
        logger.error("=" * 80 + "\n")
        return False


# =============================================================================
# Main Pipeline
# =============================================================================

def process_quote_request(db: Session, quote_request_id: int) -> Optional[models.SentQuote]:
    """
    Process a quote request through the full pipeline:
    1. Check for pre-parsed routes from FATRES (or parse email if none)
    2. Check if request needs human review (incomplete/unknown mode)
    3. Look up active rate sheet
    4. Calculate quote
    5. Save sent quote to database
    6. Send quote to customer

    Returns the created SentQuote or None if processing failed or needs review.
    """
    # Get the quote request
    quote_request = crud.get_quote_request(db, quote_request_id)
    if quote_request is None:
        print(f"Quote request {quote_request_id} not found")
        return None

    # Update status to processing
    crud.update_quote_request(
        db, quote_request_id,
        schemas.QuoteRequestUpdate(agent_status=schemas.AgentStatus.PROCESSING)
    )

    # Step 1: Check if routes already exist (from FATRES) or need parsing
    if quote_request.routes and len(quote_request.routes) > 0:
        # Routes already provided by FATRES - use them directly
        crud.create_agent_activity(db, schemas.AgentActivityCreate(
            quote_request_id=quote_request_id,
            activity_type=schemas.ActivityType.PARSED,
            message=f"Using {len(quote_request.routes)} pre-parsed route(s) from FATRES",
        ))

        # Convert DB routes to RouteCreate schemas for processing
        parsed_routes = [
            schemas.RouteCreate(
                origin_raw=r.origin_raw,
                origin_normalized=r.origin_normalized,
                origin_code=r.origin_code,
                origin_country=r.origin_country,
                destination_raw=r.destination_raw,
                destination_normalized=r.destination_normalized,
                destination_code=r.destination_code,
                destination_country=r.destination_country,
                mode=schemas.FreightMode(r.mode),
                container_size=schemas.ContainerSize(r.container_size) if r.container_size else None,
                container_quantity=r.container_quantity,
                weight_kg=r.weight_kg,
                volume_cbm=r.volume_cbm,
                commodity=r.commodity,
            )
            for r in quote_request.routes
        ]
    else:
        # No routes from FATRES - parse email (legacy flow)
        crud.create_agent_activity(db, schemas.AgentActivityCreate(
            quote_request_id=quote_request_id,
            activity_type=schemas.ActivityType.PARSING,
            message="Parsing email to extract route information",
        ))

        parsed_routes = parse_email(quote_request)

        crud.create_agent_activity(db, schemas.AgentActivityCreate(
            quote_request_id=quote_request_id,
            activity_type=schemas.ActivityType.PARSED,
            message=f"Extracted {len(parsed_routes)} route(s) from email",
        ))

        # Save parsed routes to the quote request
        for route in parsed_routes:
            db_route = models.Route(
                quote_request_id=quote_request_id,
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

    # Step 2: Check if request needs human review
    needs_review = False
    review_reasons = []

    # Check if status is incomplete
    if quote_request.status == "incomplete":
        needs_review = True
        review_reasons.append("Request marked as incomplete")

    # Check if any route has unknown mode
    for route in parsed_routes:
        if route.mode == schemas.FreightMode.UNKNOWN:
            needs_review = True
            review_reasons.append(f"Route {route.origin_raw} -> {route.destination_raw} has unknown freight mode")
            break

    # Check if no routes were parsed
    if len(parsed_routes) == 0:
        needs_review = True
        review_reasons.append("No routes could be extracted from the request")

    if needs_review:
        clarification_reason = "; ".join(review_reasons)
        crud.create_agent_activity(db, schemas.AgentActivityCreate(
            quote_request_id=quote_request_id,
            activity_type=schemas.ActivityType.CLARIFICATION_NEEDED,
            message=f"Human review required: {clarification_reason}",
        ))
        crud.update_quote_request(
            db, quote_request_id,
            schemas.QuoteRequestUpdate(
                agent_status=schemas.AgentStatus.AWAITING_CLARIFICATION,
                requires_human_review=True,
                clarification_reason=clarification_reason,
            )
        )
        print(f"Quote request {quote_request_id} needs human review: {clarification_reason}")
        return None

    # Log: Looking up rates
    crud.create_agent_activity(db, schemas.AgentActivityCreate(
        quote_request_id=quote_request_id,
        activity_type=schemas.ActivityType.LOOKING_UP_RATES,
        message="Looking up rates from active rate sheet",
    ))

    # Step 2: Get active rate sheet
    rate_sheet = crud.get_active_rate_sheet(db)
    if rate_sheet:
        print(f"Using rate sheet: {rate_sheet.name}")
    else:
        print("No active rate sheet found, using default rates")

    # Log: Calculating quote
    crud.create_agent_activity(db, schemas.AgentActivityCreate(
        quote_request_id=quote_request_id,
        activity_type=schemas.ActivityType.CALCULATING_QUOTE,
        message="Calculating quote based on rates",
    ))

    # Step 3: Calculate quote
    line_items, grand_total = calculate_quote(parsed_routes, rate_sheet)

    # Log: Quote ready
    crud.create_agent_activity(db, schemas.AgentActivityCreate(
        quote_request_id=quote_request_id,
        activity_type=schemas.ActivityType.QUOTE_READY,
        message=f"Quote calculated: {grand_total} USD",
    ))

    # Step 4: Save sent quote
    sent_quote_data = schemas.SentQuoteCreate(
        quote_request_id=quote_request_id,
        grand_total=grand_total,
        currency="USD",
        notes="Quote valid for 7 days. Prices subject to fuel surcharge adjustments.",
        line_items=[schemas.QuoteLineItemCreate(**item.model_dump()) for item in line_items],
    )
    sent_quote = crud.create_sent_quote(db, sent_quote_data)

    # Log: Sending quote
    crud.create_agent_activity(db, schemas.AgentActivityCreate(
        quote_request_id=quote_request_id,
        activity_type=schemas.ActivityType.SENDING_QUOTE,
        message=f"Sending quote to {quote_request.sender_email}",
    ))

    # Step 5: Send quote
    send_quote(quote_request, sent_quote)

    # Log: Quote sent
    crud.create_agent_activity(db, schemas.AgentActivityCreate(
        quote_request_id=quote_request_id,
        activity_type=schemas.ActivityType.QUOTE_SENT,
        message="Quote sent successfully",
    ))

    # Update status to quoted
    crud.update_quote_request(
        db, quote_request_id,
        schemas.QuoteRequestUpdate(
            status=schemas.RequestStatus.COMPLETE,
            agent_status=schemas.AgentStatus.QUOTED,
        )
    )

    return sent_quote
