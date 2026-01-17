"""
Test script for the Excel Agent

Tests the LLM-driven parser against all 3 rate sheet formats.
"""

import asyncio
from decimal import Decimal
from pathlib import Path

from excel_agent import parse_xlsx_async, RateSheet
from models import Route, Location, Cargo, FreightMode, ContainerSize


RATE_SHEETS_DIR = Path("hackathon_data/rate_sheets")


async def test_parse_xlsx(xlsx_path: Path) -> RateSheet:
    """Parse an xlsx file and return the rate sheet."""
    print(f"\n{'='*60}")
    print(f"Testing: {xlsx_path.name}")
    print("="*60)

    calculator = await parse_xlsx_async(xlsx_path)

    rate_sheet = calculator.rate_sheet

    print(f"\nParsed Results:")
    print(f"  Sea freight rates: {len(rate_sheet.sea_rates)}")
    print(f"  Air freight rates: {len(rate_sheet.air_rates)}")
    print(f"  Location aliases: {len(rate_sheet.aliases)}")

    print(f"\nSea Freight Rates:")
    for rate in rate_sheet.sea_rates[:5]:  # Show first 5
        print(f"  {rate.origin} → {rate.destination}: 20ft=${rate.price_20ft}, 40ft=${rate.price_40ft}, {rate.transit_days}d")
    if len(rate_sheet.sea_rates) > 5:
        print(f"  ... and {len(rate_sheet.sea_rates) - 5} more")

    print(f"\nAir Freight Rates:")
    for rate in rate_sheet.air_rates[:5]:  # Show first 5
        print(f"  {rate.origin} → {rate.destination}: ${rate.rate_per_kg}/kg, min ${rate.min_charge}, {rate.transit_days}d")
    if len(rate_sheet.air_rates) > 5:
        print(f"  ... and {len(rate_sheet.air_rates) - 5} more")

    if rate_sheet.aliases:
        print(f"\nAliases:")
        for alias, canonical in list(rate_sheet.aliases.items())[:5]:
            print(f"  {alias} → {canonical}")
        if len(rate_sheet.aliases) > 5:
            print(f"  ... and {len(rate_sheet.aliases) - 5} more")

    return calculator


async def test_quote_calculation(calculator, name: str):
    """Test quote calculation with the parsed rate sheet."""
    print(f"\n{'='*60}")
    print(f"Testing Quote Calculation: {name}")
    print("="*60)

    # Test sea freight quote
    if calculator.rate_sheet.sea_rates:
        rate = calculator.rate_sheet.sea_rates[0]
        route = Route(
            origin=Location(raw=rate.origin),
            destination=Location(raw=rate.destination),
            mode=FreightMode.SEA,
            cargo=Cargo(
                container_size=ContainerSize.FORTY_FT,
                container_quantity=2,
            ),
        )

        quote = calculator(route)
        print(f"\nSea Freight Quote:")
        print(f"  Route: {rate.origin} → {rate.destination}")
        print(f"  Containers: 2 x 40ft")
        print(f"  Base rate: ${quote.base_rate}")
        print(f"  Total (with 15% margin): ${quote.total}")
        print(f"  Transit: {quote.transit_days} days")

    # Test air freight quote
    if calculator.rate_sheet.air_rates:
        rate = calculator.rate_sheet.air_rates[0]
        route = Route(
            origin=Location(raw=rate.origin),
            destination=Location(raw=rate.destination),
            mode=FreightMode.AIR,
            cargo=Cargo(
                weight_kg=Decimal("500"),
                volume_cbm=Decimal("2"),
            ),
        )

        quote = calculator(route)
        print(f"\nAir Freight Quote:")
        print(f"  Route: {rate.origin} → {rate.destination}")
        print(f"  Weight: 500kg, Volume: 2 CBM")
        print(f"  Chargeable weight: {quote.chargeable_weight_kg}kg")
        print(f"  Base rate: ${quote.base_rate}")
        print(f"  Total (with 15% margin): ${quote.total}")
        print(f"  Transit: {quote.transit_days} days")


async def main():
    """Run tests on all 3 rate sheet formats."""
    xlsx_files = sorted(RATE_SHEETS_DIR.glob("*.xlsx"))

    print("Testing Excel Agent with all rate sheet formats")
    print(f"Found {len(xlsx_files)} files: {[f.name for f in xlsx_files]}")

    calculators = {}

    for xlsx_path in xlsx_files:
        try:
            calculator = await test_parse_xlsx(xlsx_path)
            calculators[xlsx_path.name] = calculator
        except Exception as e:
            print(f"\nERROR parsing {xlsx_path.name}: {e}")
            import traceback
            traceback.print_exc()

    # Test quote calculations
    for name, calculator in calculators.items():
        try:
            await test_quote_calculation(calculator, name)
        except Exception as e:
            print(f"\nERROR calculating quote for {name}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*60)
    print("Testing Complete!")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
