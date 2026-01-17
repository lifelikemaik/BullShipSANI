"""
Ground truth parser for solution markdown files.

Parses the expected outputs from hackathon_data/solutions/*.md files.
"""

import re
from decimal import Decimal
from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from models import ContainerSize, FreightMode


class RouteGroundTruth(BaseModel):
    """Expected values for a single route."""

    origin: str
    destination: str
    mode: FreightMode
    container_size: Optional[ContainerSize] = None
    container_quantity: Optional[int] = None
    weight_kg: Optional[Decimal] = None
    volume_cbm: Optional[Decimal] = None
    chargeable_weight_kg: Optional[Decimal] = None
    expected_total: Optional[Decimal] = None
    transit_days: Optional[int] = None


class GroundTruth(BaseModel):
    """Complete ground truth for an email."""

    email_id: str
    is_incomplete: bool = False
    missing_fields: list[str] = []
    routes: list[RouteGroundTruth] = []
    grand_total: Optional[Decimal] = None


def parse_solution_file(solution_path: Path) -> GroundTruth:
    """
    Parse a solution markdown file to extract ground truth.

    Args:
        solution_path: Path to a solution_email_XX.md file

    Returns:
        GroundTruth with extracted expected values
    """
    content = solution_path.read_text()

    # Extract email ID from filename
    email_id = solution_path.stem.replace("solution_", "")

    # Check if incomplete request
    is_incomplete = "INCOMPLETE" in content.upper() or "❌ MISSING" in content

    # Extract missing fields if incomplete
    missing_fields = []
    if is_incomplete:
        missing_matches = re.findall(r"\| .+ \| ❌ MISSING \|", content)
        for match in missing_matches:
            field = match.split("|")[1].strip()
            missing_fields.append(field)

    routes = []

    # Check if multi-route
    multi_route_match = re.search(
        r"\| Route \| Origin \| Destination \| Size \| Qty \|", content
    )

    if multi_route_match:
        # Multi-route parsing (e.g., email 06)
        routes = _parse_multi_route(content)
    elif not is_incomplete:
        # Single route parsing
        route = _parse_single_route(content)
        if route:
            routes.append(route)

    # Extract grand total
    grand_total = _extract_grand_total(content)

    return GroundTruth(
        email_id=email_id,
        is_incomplete=is_incomplete,
        missing_fields=missing_fields,
        routes=routes,
        grand_total=grand_total,
    )


def _parse_single_route(content: str) -> Optional[RouteGroundTruth]:
    """Parse a single route from solution content."""

    # Extract from "Extracted Parameters" table
    params = {}

    # Origin
    origin_match = re.search(r"\| Origin \| (.+?) \|", content)
    if origin_match:
        params["origin"] = _clean_location(origin_match.group(1).strip())

    # Destination
    dest_match = re.search(r"\| Destination \| (.+?) \|", content)
    if dest_match:
        params["destination"] = _clean_location(dest_match.group(1).strip())

    # Mode
    mode_match = re.search(r"\| Mode \| (\w+) \|", content)
    if mode_match:
        mode_str = mode_match.group(1).strip().lower()
        params["mode"] = FreightMode.SEA if mode_str == "sea" else FreightMode.AIR

    # Container size (sea freight)
    size_match = re.search(r"\| Container Size \| (\d+)ft \|", content)
    if size_match:
        size = size_match.group(1)
        params["container_size"] = (
            ContainerSize.TWENTY_FT if size == "20" else ContainerSize.FORTY_FT
        )

    # Quantity
    qty_match = re.search(r"\| Quantity \| (\d+) \|", content)
    if qty_match:
        params["container_quantity"] = int(qty_match.group(1))

    # Weight (air freight)
    weight_match = re.search(r"\| Actual Weight \| ([\d,]+) kg \|", content)
    if weight_match:
        params["weight_kg"] = Decimal(weight_match.group(1).replace(",", ""))

    # Volume (air freight)
    volume_match = re.search(r"\| Volume \| ([\d.]+) CBM \|", content)
    if volume_match:
        params["volume_cbm"] = Decimal(volume_match.group(1))

    # Chargeable weight
    chargeable_match = re.search(
        r"Chargeable weight = MAX\(.+?\) = ([\d,]+) kg", content
    )
    if chargeable_match:
        params["chargeable_weight_kg"] = Decimal(
            chargeable_match.group(1).replace(",", "")
        )

    # Total quote - get the last number on the line (handles "= $X" format)
    total_line_match = re.search(r"TOTAL QUOTE:.*\$([\d,]+)\s*$", content, re.MULTILINE)
    if total_line_match:
        params["expected_total"] = Decimal(total_line_match.group(1).replace(",", ""))

    # Transit days
    transit_match = re.search(r"Transit: (\d+) days", content)
    if transit_match:
        params["transit_days"] = int(transit_match.group(1))

    if "origin" not in params or "destination" not in params:
        return None

    return RouteGroundTruth(
        origin=params.get("origin", ""),
        destination=params.get("destination", ""),
        mode=params.get("mode", FreightMode.UNKNOWN),
        container_size=params.get("container_size"),
        container_quantity=params.get("container_quantity"),
        weight_kg=params.get("weight_kg"),
        volume_cbm=params.get("volume_cbm"),
        chargeable_weight_kg=params.get("chargeable_weight_kg"),
        expected_total=params.get("expected_total"),
        transit_days=params.get("transit_days"),
    )


def _parse_multi_route(content: str) -> list[RouteGroundTruth]:
    """Parse multiple routes from solution content (e.g., email 06)."""
    routes = []

    # Parse route table
    route_pattern = r"\| (\d+) \| ([^|]+) \| ([^|]+) \| (\d+)ft \| (\d+) \|"
    route_matches = re.findall(route_pattern, content)

    for match in route_matches:
        route_num, origin, destination, size, qty = match

        container_size = (
            ContainerSize.TWENTY_FT if size == "20" else ContainerSize.FORTY_FT
        )

        # Find the calculation for this route
        route_calc_pattern = rf"Route {route_num}:.*?Subtotal: \$([\d,]+)"
        calc_match = re.search(route_calc_pattern, content, re.DOTALL)
        expected_total = None
        if calc_match:
            expected_total = Decimal(calc_match.group(1).replace(",", ""))

        # Find transit days for this route
        transit_pattern = rf"Route {route_num}:.*?Transit: (\d+) days"
        transit_match = re.search(transit_pattern, content, re.DOTALL)
        transit_days = None
        if transit_match:
            transit_days = int(transit_match.group(1))

        routes.append(
            RouteGroundTruth(
                origin=_clean_location(origin.strip()),
                destination=_clean_location(destination.strip()),
                mode=FreightMode.SEA,
                container_size=container_size,
                container_quantity=int(qty),
                expected_total=expected_total,
                transit_days=transit_days,
            )
        )

    return routes


def _extract_grand_total(content: str) -> Optional[Decimal]:
    """Extract the grand total from solution content."""
    # Try GRAND TOTAL first
    grand_match = re.search(r"GRAND TOTAL: \$([\d,]+)", content)
    if grand_match:
        return Decimal(grand_match.group(1).replace(",", ""))

    # Fall back to TOTAL QUOTE - get the last number on the line (handles "= $X" format)
    # Pattern like: TOTAL QUOTE: $3,680 × 2 = $7,360 -> should capture 7,360
    total_line_match = re.search(r"TOTAL QUOTE:.*\$([\d,]+)\s*$", content, re.MULTILINE)
    if total_line_match:
        return Decimal(total_line_match.group(1).replace(",", ""))

    return None


def _clean_location(location: str) -> str:
    """Clean location string, removing codes in parentheses."""
    # Remove codes like (SFO), (FRA), etc.
    cleaned = re.sub(r"\s*\([A-Z]{3}\)", "", location)
    return cleaned.strip()


def load_all_solutions(solutions_dir: Path) -> dict[str, GroundTruth]:
    """
    Load all solution files from a directory.

    Args:
        solutions_dir: Path to directory containing solution_email_XX.md files

    Returns:
        Dict mapping email_id to GroundTruth
    """
    solutions = {}

    for solution_file in sorted(solutions_dir.glob("solution_*.md")):
        try:
            gt = parse_solution_file(solution_file)
            solutions[gt.email_id] = gt
        except Exception as e:
            print(f"Warning: Failed to parse {solution_file}: {e}")

    return solutions
