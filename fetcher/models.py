"""
Shipment Request Data Models

Plain Pydantic models for standardizing communication between subagents.
No computed fields - just data structures.
"""

from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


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


class Location(BaseModel):
    """Origin or destination."""

    raw: str = Field(..., description="Original value from email")
    normalized: Optional[str] = Field(default=None, description="Canonical name after resolution")
    code: Optional[str] = Field(default=None, description="Port/airport code")
    country: Optional[str] = Field(default=None)
    is_ambiguous: bool = Field(default=False)


class Cargo(BaseModel):
    """Cargo details for sea or air freight."""

    # Sea freight
    container_size: Optional[ContainerSize] = None
    container_quantity: Optional[int] = Field(default=None, ge=1)

    # Air freight
    weight_kg: Optional[Decimal] = Field(default=None, ge=0)

    # Shared
    volume_cbm: Optional[Decimal] = Field(default=None, ge=0)
    commodity: Optional[str] = None


class Route(BaseModel):
    """A single shipping route."""

    origin: Location
    destination: Location
    mode: FreightMode = FreightMode.UNKNOWN
    cargo: Cargo = Field(default_factory=Cargo)


class ShipmentRequest(BaseModel):
    """
    Shipment quote request parsed from an email.

    Covers all edge cases:
    - Single route (emails 01, 02, 04, 05, 07, 08, 09, 10)
    - Multi-route (email 06: Busan → Hamburg + Rotterdam)
    - Incomplete (email 03: missing origin city, mode, size)
    - Volume only (email 09: 50 CBM, no container specified)
    - Weight + volume (emails 02, 07, 10: for volumetric calc)
    """

    # Email info
    sender: EmailStr
    recipient: EmailStr
    subject: str
    body: str

    # Parsed routes
    routes: list[Route] = Field(default_factory=list)

    # Status
    status: RequestStatus = RequestStatus.INCOMPLETE
    notes: list[str] = Field(default_factory=list)


class Quote(BaseModel):
    """Quote for a single route."""

    origin: Location
    destination: Location
    mode: FreightMode
    base_rate: Decimal = Field(ge=0)
    total: Decimal = Field(ge=0, description="With margin applied")
    transit_days: Optional[int] = None

    # Sea freight details
    container_size: Optional[ContainerSize] = None
    container_quantity: Optional[int] = None

    # Air freight details
    chargeable_weight_kg: Optional[Decimal] = None
    rate_per_kg: Optional[Decimal] = None
    min_charge: Optional[Decimal] = None


class ShipmentQuote(BaseModel):
    """Complete quote response."""

    quotes: list[Quote]
    grand_total: Decimal
    currency: str = "USD"
