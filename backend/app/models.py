"""
SQLAlchemy models for BullShip database.
"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .database import Base


class QuoteRequest(Base):
    """Incoming quote request from email."""

    __tablename__ = "quote_requests"

    id = Column(Integer, primary_key=True, index=True)

    # Email fields
    sender_email = Column(String(255), nullable=False, index=True)
    sender_name = Column(String(255))
    recipient_email = Column(String(255), nullable=False)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    received_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # Request parsing status
    status = Column(
        Enum("complete", "incomplete", name="request_status"),
        default="incomplete",
        nullable=False,
    )

    # Agent processing status
    agent_status = Column(
        Enum(
            "pending",           # Not yet picked up by agent
            "processing",        # Agent is working on it
            "awaiting_clarification",  # Needs human input
            "quoted",            # Quote has been sent
            "error",             # Agent encountered an error
            name="agent_status"
        ),
        default="pending",
        nullable=False,
        index=True,
    )

    # Human clarification fields
    requires_human_review = Column(Boolean, default=False, nullable=False)
    clarification_reason = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    routes = relationship("Route", back_populates="quote_request", cascade="all, delete-orphan")
    sent_quotes = relationship("SentQuote", back_populates="quote_request", cascade="all, delete-orphan")
    activity_log = relationship("AgentActivity", back_populates="quote_request", cascade="all, delete-orphan", order_by="AgentActivity.created_at.desc()")


class AgentActivity(Base):
    """Log of agent actions on a quote request."""

    __tablename__ = "agent_activities"

    id = Column(Integer, primary_key=True, index=True)
    quote_request_id = Column(Integer, ForeignKey("quote_requests.id"), nullable=False)

    # Activity details
    activity_type = Column(
        Enum(
            "received",          # Email received
            "parsing",           # Parsing email content
            "parsed",            # Email parsed successfully
            "looking_up_rates",  # Looking up rates
            "calculating_quote", # Calculating quote
            "quote_ready",       # Quote calculated
            "sending_quote",     # Sending quote email
            "quote_sent",        # Quote sent successfully
            "clarification_needed",  # Human clarification needed
            "human_responded",   # Human provided clarification
            "error",             # Error occurred
            name="activity_type"
        ),
        nullable=False,
    )
    message = Column(Text, nullable=False)
    details = Column(Text)  # Additional JSON details if needed

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    quote_request = relationship("QuoteRequest", back_populates="activity_log")


class Route(Base):
    """Shipping route within a quote request."""

    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, index=True)
    quote_request_id = Column(Integer, ForeignKey("quote_requests.id"), nullable=False)

    # Origin
    origin_raw = Column(String(255), nullable=False)
    origin_normalized = Column(String(255))
    origin_code = Column(String(10))
    origin_country = Column(String(100))

    # Destination
    destination_raw = Column(String(255), nullable=False)
    destination_normalized = Column(String(255))
    destination_code = Column(String(10))
    destination_country = Column(String(100))

    # Mode and cargo
    mode = Column(
        Enum("sea", "air", "unknown", name="freight_mode"),
        default="unknown",
        nullable=False,
    )
    container_size = Column(Enum("20ft", "40ft", name="container_size"))
    container_quantity = Column(Integer)
    weight_kg = Column(Numeric(12, 2))
    volume_cbm = Column(Numeric(12, 2))
    commodity = Column(String(255))

    # Relationships
    quote_request = relationship("QuoteRequest", back_populates="routes")


class SentQuote(Base):
    """Quote sent to customer."""

    __tablename__ = "sent_quotes"

    id = Column(Integer, primary_key=True, index=True)
    quote_request_id = Column(Integer, ForeignKey("quote_requests.id"), nullable=False)
    grand_total = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    notes = Column(Text)

    # Relationships
    quote_request = relationship("QuoteRequest", back_populates="sent_quotes")
    line_items = relationship("QuoteLineItem", back_populates="sent_quote", cascade="all, delete-orphan")


class QuoteLineItem(Base):
    """Individual quote line item."""

    __tablename__ = "quote_line_items"

    id = Column(Integer, primary_key=True, index=True)
    sent_quote_id = Column(Integer, ForeignKey("sent_quotes.id"), nullable=False)

    # Route info
    origin = Column(String(255), nullable=False)
    destination = Column(String(255), nullable=False)
    mode = Column(
        Enum("sea", "air", "unknown", name="freight_mode"),
        nullable=False,
    )

    # Pricing
    base_rate = Column(Numeric(12, 2), nullable=False)
    total = Column(Numeric(12, 2), nullable=False)
    transit_days = Column(Integer)

    # Sea freight details
    container_size = Column(Enum("20ft", "40ft", name="container_size"))
    container_quantity = Column(Integer)

    # Air freight details
    chargeable_weight_kg = Column(Numeric(12, 2))
    rate_per_kg = Column(Numeric(12, 4))
    min_charge = Column(Numeric(12, 2))

    # Relationships
    sent_quote = relationship("SentQuote", back_populates="line_items")


class RateSheet(Base):
    """Uploaded rate sheet for pricing."""

    __tablename__ = "rate_sheets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)

    # File info
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # in bytes

    # Rate sheet metadata
    mode = Column(
        Enum("sea", "air", "both", name="rate_sheet_mode"),
        default="both",
        nullable=False,
    )
    carrier = Column(String(255))  # Optional carrier name
    valid_from = Column(DateTime)
    valid_to = Column(DateTime)

    # Status
    is_active = Column(Boolean, default=False, nullable=False, index=True)

    # Parsing status
    parsing_status = Column(
        Enum(
            "pending",    # Not yet parsed
            "parsing",    # Currently being parsed by agent
            "parsed",     # Successfully parsed
            "error",      # Parsing failed
            name="parsing_status"
        ),
        default="pending",
        nullable=False,
        index=True,
    )
    parsing_error = Column(Text)  # Error message if parsing failed
    parsed_at = Column(DateTime)  # When parsing completed

    # Timestamps
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    sea_rates = relationship("ParsedSeaRate", back_populates="rate_sheet", cascade="all, delete-orphan")
    air_rates = relationship("ParsedAirRate", back_populates="rate_sheet", cascade="all, delete-orphan")
    location_aliases = relationship("LocationAlias", back_populates="rate_sheet", cascade="all, delete-orphan")


class ParsedSeaRate(Base):
    """Parsed sea freight rate from a rate sheet."""

    __tablename__ = "parsed_sea_rates"

    id = Column(Integer, primary_key=True, index=True)
    rate_sheet_id = Column(Integer, ForeignKey("rate_sheets.id"), nullable=False)

    origin = Column(String(255), nullable=False, index=True)
    destination = Column(String(255), nullable=False, index=True)
    price_20ft = Column(Numeric(12, 2), nullable=False)
    price_40ft = Column(Numeric(12, 2), nullable=False)
    transit_days = Column(Integer, nullable=False)

    # Relationships
    rate_sheet = relationship("RateSheet", back_populates="sea_rates")


class ParsedAirRate(Base):
    """Parsed air freight rate from a rate sheet."""

    __tablename__ = "parsed_air_rates"

    id = Column(Integer, primary_key=True, index=True)
    rate_sheet_id = Column(Integer, ForeignKey("rate_sheets.id"), nullable=False)

    origin = Column(String(255), nullable=False, index=True)
    destination = Column(String(255), nullable=False, index=True)
    rate_per_kg = Column(Numeric(12, 4), nullable=False)
    min_charge = Column(Numeric(12, 2), nullable=False)
    transit_days = Column(Integer, nullable=False)

    # Relationships
    rate_sheet = relationship("RateSheet", back_populates="air_rates")


class LocationAlias(Base):
    """Location alias/mapping from a rate sheet."""

    __tablename__ = "location_aliases"

    id = Column(Integer, primary_key=True, index=True)
    rate_sheet_id = Column(Integer, ForeignKey("rate_sheets.id"), nullable=False)

    alias = Column(String(255), nullable=False, index=True)  # The code/abbreviation
    canonical_name = Column(String(255), nullable=False)  # The full location name

    # Relationships
    rate_sheet = relationship("RateSheet", back_populates="location_aliases")


class SOP(Base):
    """Standard Operating Procedure - customer-specific quotation rules."""

    __tablename__ = "sops"

    id = Column(Integer, primary_key=True, index=True)

    # Customer identification
    customer_name = Column(String(255), nullable=False, index=True)
    customer_email = Column(String(255), nullable=False, index=True)  # Primary email to match
    account_type = Column(String(100))  # e.g., "Strategic Partner", "Premium Air"

    # File storage (original document)
    filename = Column(String(255))
    file_path = Column(String(500))
    file_size = Column(Integer)

    # Mode restriction
    mode_restriction = Column(
        Enum("sea", "air", name="sop_mode_restriction"),
        nullable=True,  # null = no restriction
    )

    # Pricing overrides
    discount_percent = Column(Numeric(5, 2))  # Flat discount (e.g., 10.00 for 10%)
    margin_percent = Column(Numeric(5, 2))  # Override default margin (e.g., 8.00 for broker)

    # Volume discount tiers (JSON): [{"min_containers": 2, "max_containers": 4, "discount": 5}, ...]
    volume_discounts = Column(Text)

    # Origin/destination restrictions (JSON): ["Shanghai", "Ningbo"] or null for no restriction
    allowed_origins = Column(Text)
    allowed_destinations = Column(Text)

    # Special fees (JSON): [{"condition": "Australia destination", "fee": 150, "description": "Biosecurity"}]
    special_fees = Column(Text)

    # Output formatting preferences (JSON)
    # e.g., {"show_transit_time": true, "show_weight_breakdown": true, "hide_margin": false}
    output_preferences = Column(Text)

    # Free-form rules text (for reference/display)
    rules_text = Column(Text)

    # Status
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
