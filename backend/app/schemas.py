"""
Pydantic schemas for API request/response validation.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class FreightMode(str, Enum):
    SEA = "sea"
    AIR = "air"
    UNKNOWN = "unknown"


class ContainerSize(str, Enum):
    TWENTY_FT = "20ft"
    FORTY_FT = "40ft"


class RequestStatus(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"


class AgentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    AWAITING_CLARIFICATION = "awaiting_clarification"
    QUOTED = "quoted"
    ERROR = "error"


class ActivityType(str, Enum):
    RECEIVED = "received"
    PARSING = "parsing"
    PARSED = "parsed"
    LOOKING_UP_RATES = "looking_up_rates"
    CALCULATING_QUOTE = "calculating_quote"
    QUOTE_READY = "quote_ready"
    SENDING_QUOTE = "sending_quote"
    QUOTE_SENT = "quote_sent"
    CLARIFICATION_NEEDED = "clarification_needed"
    HUMAN_RESPONDED = "human_responded"
    ERROR = "error"


# Agent Activity schemas
class AgentActivityBase(BaseModel):
    activity_type: ActivityType
    message: str
    details: Optional[str] = None


class AgentActivityCreate(AgentActivityBase):
    quote_request_id: int


class AgentActivityResponse(AgentActivityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quote_request_id: int
    created_at: datetime


# Route schemas
class RouteBase(BaseModel):
    origin_raw: str
    origin_normalized: Optional[str] = None
    origin_code: Optional[str] = None
    origin_country: Optional[str] = None
    destination_raw: str
    destination_normalized: Optional[str] = None
    destination_code: Optional[str] = None
    destination_country: Optional[str] = None
    mode: FreightMode = FreightMode.UNKNOWN
    container_size: Optional[ContainerSize] = None
    container_quantity: Optional[int] = None
    weight_kg: Optional[Decimal] = None
    volume_cbm: Optional[Decimal] = None
    commodity: Optional[str] = None


class RouteCreate(RouteBase):
    pass


class RouteResponse(RouteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quote_request_id: int


# Quote Request schemas
class QuoteRequestBase(BaseModel):
    sender_email: EmailStr
    sender_name: Optional[str] = None
    recipient_email: EmailStr
    subject: str
    body: str
    status: RequestStatus = RequestStatus.INCOMPLETE


class QuoteRequestCreate(QuoteRequestBase):
    received_at: Optional[datetime] = None
    routes: list[RouteCreate] = Field(default_factory=list)


class QuoteRequestUpdate(BaseModel):
    status: Optional[RequestStatus] = None
    agent_status: Optional[AgentStatus] = None
    requires_human_review: Optional[bool] = None
    clarification_reason: Optional[str] = None


class QuoteRequestResponse(QuoteRequestBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    received_at: datetime
    agent_status: AgentStatus
    requires_human_review: bool
    clarification_reason: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    routes: list[RouteResponse] = Field(default_factory=list)
    activity_log: list[AgentActivityResponse] = Field(default_factory=list)


class QuoteRequestListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sender_email: str
    sender_name: Optional[str] = None
    subject: str
    status: RequestStatus
    agent_status: AgentStatus
    requires_human_review: bool
    received_at: datetime
    created_at: datetime
    route_count: int = 0


# Quote Line Item schemas
class QuoteLineItemBase(BaseModel):
    origin: str
    destination: str
    mode: FreightMode
    base_rate: Decimal
    total: Decimal
    transit_days: Optional[int] = None
    container_size: Optional[ContainerSize] = None
    container_quantity: Optional[int] = None
    chargeable_weight_kg: Optional[Decimal] = None
    rate_per_kg: Optional[Decimal] = None
    min_charge: Optional[Decimal] = None


class QuoteLineItemCreate(QuoteLineItemBase):
    pass


class QuoteLineItemResponse(QuoteLineItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sent_quote_id: int


# Sent Quote schemas
class SentQuoteBase(BaseModel):
    grand_total: Decimal
    currency: str = "USD"
    notes: Optional[str] = None


class SentQuoteCreate(SentQuoteBase):
    quote_request_id: int
    line_items: list[QuoteLineItemCreate] = Field(default_factory=list)


class SentQuoteResponse(SentQuoteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quote_request_id: int
    sent_at: datetime
    line_items: list[QuoteLineItemResponse] = Field(default_factory=list)


class SentQuoteListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quote_request_id: int
    grand_total: Decimal
    currency: str
    sent_at: datetime
    line_item_count: int = 0


# Rate Sheet schemas
class RateSheetMode(str, Enum):
    SEA = "sea"
    AIR = "air"
    BOTH = "both"


class ParsingStatus(str, Enum):
    PENDING = "pending"
    PARSING = "parsing"
    PARSED = "parsed"
    ERROR = "error"


# Parsed rate schemas
class ParsedSeaRateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rate_sheet_id: int
    origin: str
    destination: str
    price_20ft: Decimal
    price_40ft: Decimal
    transit_days: int


class ParsedAirRateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rate_sheet_id: int
    origin: str
    destination: str
    rate_per_kg: Decimal
    min_charge: Decimal
    transit_days: int


class LocationAliasResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rate_sheet_id: int
    alias: str
    canonical_name: str


class RateSheetBase(BaseModel):
    name: str
    description: Optional[str] = None
    mode: RateSheetMode = RateSheetMode.BOTH
    carrier: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None


class RateSheetCreate(RateSheetBase):
    filename: str
    file_path: str
    file_size: Optional[int] = None


class RateSheetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    mode: Optional[RateSheetMode] = None
    carrier: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    is_active: Optional[bool] = None


class RateSheetResponse(RateSheetBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_path: str
    file_size: Optional[int] = None
    is_active: bool
    parsing_status: ParsingStatus
    parsing_error: Optional[str] = None
    parsed_at: Optional[datetime] = None
    uploaded_at: datetime
    created_at: datetime
    updated_at: Optional[datetime] = None


class RateSheetDetailResponse(RateSheetResponse):
    """Full rate sheet response including parsed rates."""

    sea_rates: list[ParsedSeaRateResponse] = Field(default_factory=list)
    air_rates: list[ParsedAirRateResponse] = Field(default_factory=list)
    location_aliases: list[LocationAliasResponse] = Field(default_factory=list)


class RateSheetListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    mode: RateSheetMode
    carrier: Optional[str] = None
    filename: str
    file_size: Optional[int] = None
    is_active: bool
    parsing_status: ParsingStatus
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    uploaded_at: datetime
    sea_rate_count: int = 0
    air_rate_count: int = 0


# Email Input schema (legacy - kept for backwards compatibility)
class EmailInput(BaseModel):
    title: str
    body: str
    from_address: str
    to_address: str


# FATRES Fetcher models - matches the fetcher's ShipmentRequest structure
class FetcherLocation(BaseModel):
    """Location as produced by FATRES fetcher."""
    raw: str
    normalized: Optional[str] = None
    code: Optional[str] = None
    country: Optional[str] = None
    is_ambiguous: bool = False


class FetcherCargo(BaseModel):
    """Cargo details as produced by FATRES fetcher."""
    container_size: Optional[ContainerSize] = None
    container_quantity: Optional[int] = None
    weight_kg: Optional[Decimal] = None
    volume_cbm: Optional[Decimal] = None
    commodity: Optional[str] = None


class FetcherRoute(BaseModel):
    """Route as produced by FATRES fetcher."""
    origin: FetcherLocation
    destination: FetcherLocation
    mode: FreightMode = FreightMode.UNKNOWN
    cargo: FetcherCargo = Field(default_factory=FetcherCargo)


class ShipmentRequest(BaseModel):
    """
    Shipment request as produced by FATRES fetcher's LLM parsing.
    This is the input format from the email processing pipeline.
    """
    sender: EmailStr
    recipient: EmailStr
    subject: str
    body: str
    routes: list[FetcherRoute] = Field(default_factory=list)
    status: RequestStatus = RequestStatus.INCOMPLETE
    notes: list[str] = Field(default_factory=list)


# SOP (Standard Operating Procedure) schemas
class SOPModeRestriction(str, Enum):
    SEA = "sea"
    AIR = "air"


class VolumeDiscountTier(BaseModel):
    """Volume discount tier configuration."""
    min_containers: int
    max_containers: Optional[int] = None  # None means unlimited
    discount_percent: Decimal


class SpecialFee(BaseModel):
    """Special fee configuration."""
    condition: str  # e.g., "Australia destination"
    fee_amount: Decimal
    description: Optional[str] = None


class OutputPreferences(BaseModel):
    """Quote output formatting preferences."""
    show_transit_time: bool = True
    show_weight_breakdown: bool = False
    hide_margin: bool = False
    show_subtotals: bool = True


class SOPBase(BaseModel):
    customer_name: str
    customer_email: EmailStr
    account_type: Optional[str] = None
    mode_restriction: Optional[SOPModeRestriction] = None
    discount_percent: Optional[Decimal] = None
    margin_percent: Optional[Decimal] = None
    volume_discounts: Optional[list[VolumeDiscountTier]] = None
    allowed_origins: Optional[list[str]] = None
    allowed_destinations: Optional[list[str]] = None
    special_fees: Optional[list[SpecialFee]] = None
    output_preferences: Optional[OutputPreferences] = None
    rules_text: Optional[str] = None


class SOPCreate(SOPBase):
    filename: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None


class SOPUpdate(BaseModel):
    customer_name: Optional[str] = None
    customer_email: Optional[EmailStr] = None
    account_type: Optional[str] = None
    mode_restriction: Optional[SOPModeRestriction] = None
    discount_percent: Optional[Decimal] = None
    margin_percent: Optional[Decimal] = None
    volume_discounts: Optional[list[VolumeDiscountTier]] = None
    allowed_origins: Optional[list[str]] = None
    allowed_destinations: Optional[list[str]] = None
    special_fees: Optional[list[SpecialFee]] = None
    output_preferences: Optional[OutputPreferences] = None
    rules_text: Optional[str] = None
    is_active: Optional[bool] = None


class SOPResponse(SOPBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None


class SOPListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    customer_email: str
    account_type: Optional[str] = None
    mode_restriction: Optional[SOPModeRestriction] = None
    discount_percent: Optional[Decimal] = None
    is_active: bool
    created_at: datetime
