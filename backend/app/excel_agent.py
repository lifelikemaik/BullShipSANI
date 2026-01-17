"""
LLM-Driven Excel Rate Sheet Parser using Pydantic AI.

An agent that explores xlsx files in an E2B sandbox,
reasons about the structure, and generates a price calculator.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from e2b_code_interpreter import Sandbox
from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext

# Load environment variables from .env file
load_dotenv()


# ============== Shipment Models (Agent-Local) ==============


class FreightMode(str, Enum):
    SEA = "sea"
    AIR = "air"
    UNKNOWN = "unknown"


class ContainerSize(str, Enum):
    TWENTY_FT = "20ft"
    FORTY_FT = "40ft"


class Location(BaseModel):
    """Origin or destination."""

    raw: str = Field(..., description="Original value from email")
    normalized: Optional[str] = Field(
        default=None, description="Canonical name after resolution"
    )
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


# ============== Rate Data Models ==============


class SeaFreightRate(BaseModel):
    """A single sea freight rate entry."""

    origin: str
    destination: str
    price_20ft: Decimal
    price_40ft: Decimal
    transit_days: int


class AirFreightRate(BaseModel):
    """A single air freight rate entry."""

    origin: str
    destination: str
    rate_per_kg: Decimal
    min_charge: Decimal
    transit_days: int


class RateSheet(BaseModel):
    """Complete parsed rate sheet - the structured output from the agent."""

    sea_rates: list[SeaFreightRate]
    air_rates: list[AirFreightRate]
    aliases: dict[str, str] = {}


# ============== Price Calculator ==============


class PriceCalculator:
    """Callable that calculates quotes from routes."""

    def __init__(self, rate_sheet: RateSheet):
        self.rate_sheet = rate_sheet
        self._sea_index: dict[tuple[str, str], SeaFreightRate] = {}
        self._air_index: dict[tuple[str, str], AirFreightRate] = {}
        self._build_indexes()

    def _build_indexes(self) -> None:
        for rate in self.rate_sheet.sea_rates:
            key = (self._normalize(rate.origin), self._normalize(rate.destination))
            self._sea_index[key] = rate

        for rate in self.rate_sheet.air_rates:
            key = (self._normalize(rate.origin), self._normalize(rate.destination))
            self._air_index[key] = rate

    def _normalize(self, name: str) -> str:
        upper = name.upper().strip()
        if upper in self.rate_sheet.aliases:
            return self.rate_sheet.aliases[upper].upper()
        for alias, canonical in self.rate_sheet.aliases.items():
            if upper == canonical.upper():
                return upper
        return upper

    def _resolve_location(self, location: Location) -> str:
        name = location.normalized or location.raw
        return self._normalize(name)

    def __call__(self, route: Route, margin: Decimal = Decimal("0.15")) -> Quote:
        origin = self._resolve_location(route.origin)
        destination = self._resolve_location(route.destination)
        key = (origin, destination)

        if route.mode == FreightMode.SEA:
            return self._calculate_sea_quote(route, key, margin)
        if route.mode == FreightMode.AIR:
            return self._calculate_air_quote(route, key, margin)
        raise ValueError(f"Unknown freight mode: {route.mode}")

    def _calculate_sea_quote(
        self, route: Route, key: tuple[str, str], margin: Decimal
    ) -> Quote:
        rate = self._sea_index[key]
        cargo = route.cargo

        if cargo.container_size == ContainerSize.TWENTY_FT:
            unit_price = rate.price_20ft
        else:
            unit_price = rate.price_40ft

        quantity = cargo.container_quantity or 1
        base_rate = unit_price * quantity
        total = base_rate * (1 + margin)

        return Quote(
            origin=route.origin,
            destination=route.destination,
            mode=FreightMode.SEA,
            base_rate=base_rate,
            total=total,
            transit_days=rate.transit_days,
            container_size=cargo.container_size,
            container_quantity=quantity,
        )

    def _calculate_air_quote(
        self, route: Route, key: tuple[str, str], margin: Decimal
    ) -> Quote:
        rate = self._air_index[key]
        cargo = route.cargo

        actual_weight = cargo.weight_kg or Decimal("0")
        volume_weight = (cargo.volume_cbm or Decimal("0")) * 167
        chargeable_weight = max(actual_weight, volume_weight)

        calculated_price = chargeable_weight * rate.rate_per_kg
        base_rate = max(calculated_price, rate.min_charge)
        total = base_rate * (1 + margin)

        return Quote(
            origin=route.origin,
            destination=route.destination,
            mode=FreightMode.AIR,
            base_rate=base_rate,
            total=total,
            transit_days=rate.transit_days,
            chargeable_weight_kg=chargeable_weight,
            rate_per_kg=rate.rate_per_kg,
            min_charge=rate.min_charge,
        )


# ============== Agent Dependencies ==============


@dataclass
class ExcelExplorerDeps:
    """Dependencies injected into the agent."""

    sandbox: Sandbox


# ============== System Prompt ==============


SYSTEM_PROMPT = """You are an expert at analyzing Excel rate sheets for freight shipping.

Your task is to explore an xlsx file and extract all rate information into structured data.

The xlsx file is at `/home/user/rates.xlsx` in your sandbox.

## Exploration Strategy

1. First, list all sheets in the workbook
2. For each sheet, read the headers and sample rows to understand the structure
3. Identify which sheets contain sea freight rates vs air freight rates
4. Handle common patterns:
   - Ditto marks ('', ", -, etc.) meaning "same as row above"
   - Port codes that need mapping to full names
   - Prices with formatting (commas, currency symbols)
   - Transit times with units (e.g., "28d" or "28 days")
   - Section headers mixed with data rows
5. Build location aliases from any port code tables or notes

## Data Requirements

- Use canonical/clean location names (e.g., "Ho Chi Minh City" not "HO CHI MINH*")
- Prices should be plain numbers (e.g., 1800 not "$1,800")
- Transit days should be integers
- Include ALL routes found, don't skip any

When you have fully explored the file and understand the structure, return the complete RateSheet with all extracted data.
"""


def _make_execute_python_tool(sandbox: Sandbox):
    """Create the execute_python tool function bound to a sandbox."""

    async def execute_python(ctx: RunContext[ExcelExplorerDeps], code: str) -> str:
        """
        Execute Python code in the E2B sandbox.

        The xlsx file is at /home/user/rates.xlsx.
        openpyxl is available for reading Excel files.

        Args:
            code: Python code to execute

        Returns:
            The output from executing the code (stdout, stderr, results)
        """
        try:
            execution = sandbox.run_code(code)

            output_parts = []
            if execution.logs.stdout:
                output_parts.append(f"stdout:\n{execution.logs.stdout}")
            if execution.logs.stderr:
                output_parts.append(f"stderr:\n{execution.logs.stderr}")
            if execution.error:
                output_parts.append(
                    f"error:\n{execution.error.name}: {execution.error.value}"
                )
            if execution.results:
                for result in execution.results:
                    if hasattr(result, "text"):
                        output_parts.append(f"result:\n{result.text}")

            return "\n".join(output_parts) if output_parts else "(no output)"
        except Exception as e:
            return f"Execution error: {str(e)}"

    return execute_python


# ============== Main Entry Point ==============


async def parse_xlsx_async(
    xlsx_path: str | Path,
    model: str = "openai:gpt-5.2",
) -> PriceCalculator:
    """
    Parse an xlsx rate sheet using an LLM agent and return a price calculator.

    The agent explores the Excel file structure in an E2B sandbox,
    reasons about the data format, and extracts all rate information.

    Args:
        xlsx_path: Path to the xlsx file
        model: Pydantic AI model identifier (e.g., "openai:gpt-4o", "anthropic:claude-sonnet-4-20250514")

    Returns:
        PriceCalculator callable with attached rate_sheet

    Note:
        Requires E2B_API_KEY and OPENAI_API_KEY (or ANTHROPIC_API_KEY) env vars.
    """
    xlsx_path = Path(xlsx_path)

    # E2B reads API key from E2B_API_KEY env var automatically
    sandbox = Sandbox.create()
    try:
        # Upload the xlsx file
        with open(xlsx_path, "rb") as f:
            sandbox.files.write("/home/user/rates.xlsx", f.read())

        # Install openpyxl
        sandbox.commands.run("pip install openpyxl")

        # Create agent with specified model
        agent = Agent(
            model,
            deps_type=ExcelExplorerDeps,
            output_type=RateSheet,
            system_prompt=SYSTEM_PROMPT,
        )

        # Register tool with access to sandbox
        agent.tool(_make_execute_python_tool(sandbox))

        # Create dependencies
        deps = ExcelExplorerDeps(sandbox=sandbox)

        # Run the agent
        result = await agent.run(
            "Please explore the Excel file at /home/user/rates.xlsx and extract all rate information.",
            deps=deps,
        )

        rate_sheet = result.output
    finally:
        sandbox.kill()

    return PriceCalculator(rate_sheet)


def parse_xlsx(
    xlsx_path: str | Path,
    model: str = "openai:gpt-5.2",
) -> PriceCalculator:
    """
    Synchronous wrapper for parse_xlsx_async.

    Parse an xlsx rate sheet using an LLM agent and return a price calculator.

    Args:
        xlsx_path: Path to the xlsx file
        model: Pydantic AI model identifier

    Returns:
        PriceCalculator callable with attached rate_sheet
    """
    import asyncio

    return asyncio.run(parse_xlsx_async(xlsx_path, model))
