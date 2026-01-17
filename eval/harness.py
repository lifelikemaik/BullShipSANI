"""
Evaluation harness for BullShip freight quoting agents.

Orchestrates:
1. Parsing Excel rate sheets
2. Parsing email requests
3. Calculating quotes
4. Comparing against ground truth
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from excel_agent import PriceCalculator, parse_xlsx_async
from models import (
    Cargo,
    ContainerSize,
    FreightMode,
    Location,
    Quote,
    Route,
    ShipmentRequest,
)

from .email_agent import parse_email_async
from .ground_truth import GroundTruth, RouteGroundTruth, load_all_solutions


class RouteResult(BaseModel):
    """Result for a single route evaluation."""

    # Extraction results
    origin_extracted: str = ""
    origin_expected: str = ""
    origin_match: bool = False

    destination_extracted: str = ""
    destination_expected: str = ""
    destination_match: bool = False

    mode_extracted: Optional[FreightMode] = None
    mode_expected: Optional[FreightMode] = None
    mode_match: bool = False

    container_size_extracted: Optional[ContainerSize] = None
    container_size_expected: Optional[ContainerSize] = None
    container_size_match: bool = False

    quantity_extracted: Optional[int] = None
    quantity_expected: Optional[int] = None
    quantity_match: bool = False

    # Quote calculation results
    quote_calculated: Optional[Decimal] = None
    quote_expected: Optional[Decimal] = None
    quote_match: bool = False
    quote_error_pct: Optional[float] = None

    # Overall
    extraction_score: float = 0.0
    calculation_score: float = 0.0


class EvaluationResult(BaseModel):
    """Complete evaluation result for a single email."""

    email_id: str
    success: bool = False

    # Status detection
    detected_incomplete: bool = False
    expected_incomplete: bool = False
    incomplete_detection_correct: bool = False

    # Route results
    route_results: list[RouteResult] = []

    # Aggregate scores
    total_expected: Optional[Decimal] = None
    total_calculated: Optional[Decimal] = None
    total_match: bool = False
    total_error_pct: Optional[float] = None

    # Per-category scores (0-1)
    extraction_accuracy: float = 0.0
    fuzzy_matching_score: float = 0.0
    rate_lookup_score: float = 0.0
    edge_case_score: float = 0.0
    overall_score: float = 0.0

    # Errors
    error: Optional[str] = None


@dataclass
class EvaluationSummary:
    """Summary of all evaluation results."""

    results: list[EvaluationResult] = field(default_factory=list)

    @property
    def total_emails(self) -> int:
        return len(self.results)

    @property
    def successful_emails(self) -> int:
        return sum(1 for r in self.results if r.success)

    @property
    def avg_extraction_accuracy(self) -> float:
        scores = [r.extraction_accuracy for r in self.results if not r.error]
        return sum(scores) / len(scores) if scores else 0.0

    @property
    def avg_calculation_accuracy(self) -> float:
        scores = [r.rate_lookup_score for r in self.results if not r.error]
        return sum(scores) / len(scores) if scores else 0.0

    @property
    def avg_overall_score(self) -> float:
        scores = [r.overall_score for r in self.results if not r.error]
        return sum(scores) / len(scores) if scores else 0.0

    def to_dict(self) -> dict:
        return {
            "total_emails": self.total_emails,
            "successful_emails": self.successful_emails,
            "avg_extraction_accuracy": self.avg_extraction_accuracy,
            "avg_calculation_accuracy": self.avg_calculation_accuracy,
            "avg_overall_score": self.avg_overall_score,
            "results": [r.model_dump() for r in self.results],
        }


def normalize_location(name: str) -> str:
    """Normalize location name for comparison."""
    # Common normalizations
    aliases = {
        "hcmc": "ho chi minh city",
        "saigon": "ho chi minh city",
        "sgn": "ho chi minh city",
        "la": "los angeles",
        "lax": "los angeles",
        "long beach": "los angeles",
        "nrt": "tokyo",
        "narita": "tokyo",
        "yokohama": "tokyo",
        "fra": "frankfurt",
        "sfo": "san francisco",
        "bom": "mumbai",
        "ord": "chicago",
    }

    cleaned = name.lower().strip()
    # Remove codes in parentheses
    import re

    cleaned = re.sub(r"\s*\([^)]+\)", "", cleaned)
    cleaned = cleaned.strip()

    return aliases.get(cleaned, cleaned)


def locations_match(extracted: str, expected: str) -> bool:
    """Check if two location names match (with fuzzy matching)."""
    norm_extracted = normalize_location(extracted)
    norm_expected = normalize_location(expected)

    # Exact match after normalization
    if norm_extracted == norm_expected:
        return True

    # One contains the other
    if norm_extracted in norm_expected or norm_expected in norm_extracted:
        return True

    return False


def evaluate_route(
    extracted_route: Route,
    expected: RouteGroundTruth,
    quote: Optional[Quote],
) -> RouteResult:
    """Evaluate a single route against ground truth."""
    result = RouteResult()

    # Origin
    result.origin_extracted = (
        extracted_route.origin.normalized or extracted_route.origin.raw
    )
    result.origin_expected = expected.origin
    result.origin_match = locations_match(
        result.origin_extracted, result.origin_expected
    )

    # Destination
    result.destination_extracted = (
        extracted_route.destination.normalized or extracted_route.destination.raw
    )
    result.destination_expected = expected.destination
    result.destination_match = locations_match(
        result.destination_extracted, result.destination_expected
    )

    # Mode
    result.mode_extracted = extracted_route.mode
    result.mode_expected = expected.mode
    result.mode_match = extracted_route.mode == expected.mode

    # Container size (sea freight)
    if expected.container_size:
        result.container_size_expected = expected.container_size
        result.container_size_extracted = extracted_route.cargo.container_size
        result.container_size_match = (
            extracted_route.cargo.container_size == expected.container_size
        )

    # Quantity
    if expected.container_quantity:
        result.quantity_expected = expected.container_quantity
        result.quantity_extracted = extracted_route.cargo.container_quantity
        result.quantity_match = (
            extracted_route.cargo.container_quantity == expected.container_quantity
        )

    # Quote calculation
    if quote and expected.expected_total:
        result.quote_calculated = quote.total
        result.quote_expected = expected.expected_total

        error = abs(quote.total - expected.expected_total)
        result.quote_error_pct = float(error / expected.expected_total * 100)

        # Allow 1% tolerance for rounding
        result.quote_match = result.quote_error_pct < 1.0

    # Calculate extraction score
    checks = [
        result.origin_match,
        result.destination_match,
        result.mode_match,
    ]
    if expected.container_size:
        checks.append(result.container_size_match)
    if expected.container_quantity:
        checks.append(result.quantity_match)

    result.extraction_score = sum(checks) / len(checks) if checks else 0.0

    # Calculation score
    if result.quote_expected:
        result.calculation_score = (
            1.0 if result.quote_match else max(0, 1 - result.quote_error_pct / 100)
        )

    return result


async def evaluate_single_email(
    email_path: Path,
    ground_truth: GroundTruth,
    calculator: PriceCalculator,
    model: str = "openai:gpt-4o",
) -> EvaluationResult:
    """
    Evaluate a single email against ground truth.

    Args:
        email_path: Path to email JSON file
        ground_truth: Expected values
        calculator: Price calculator from rate sheet
        model: LLM model identifier

    Returns:
        EvaluationResult with scores and details
    """
    result = EvaluationResult(
        email_id=ground_truth.email_id,
        expected_incomplete=ground_truth.is_incomplete,
        total_expected=ground_truth.grand_total,
    )

    try:
        # Parse the email
        request = await parse_email_async(email_path, model)

        # Check incomplete detection
        result.detected_incomplete = request.status.value == "incomplete"
        result.incomplete_detection_correct = (
            result.detected_incomplete == result.expected_incomplete
        )

        # If email is incomplete, evaluate just the detection
        if ground_truth.is_incomplete:
            result.edge_case_score = 1.0 if result.incomplete_detection_correct else 0.0
            result.overall_score = result.edge_case_score
            result.success = result.incomplete_detection_correct
            return result

        # Match extracted routes to expected routes
        total_calculated = Decimal("0")

        for i, expected_route in enumerate(ground_truth.routes):
            # Find matching extracted route
            matched_route = None
            for route in request.routes:
                extracted_dest = route.destination.normalized or route.destination.raw
                if locations_match(extracted_dest, expected_route.destination):
                    matched_route = route
                    break

            if not matched_route and request.routes:
                # Fall back to positional matching
                if i < len(request.routes):
                    matched_route = request.routes[i]

            if matched_route:
                # Calculate quote
                quote = None
                try:
                    quote = calculator(matched_route)
                    total_calculated += quote.total
                except Exception as e:
                    print(
                        f"Quote calculation error for {ground_truth.email_id} route {i}: {e}"
                    )

                route_result = evaluate_route(matched_route, expected_route, quote)
                result.route_results.append(route_result)
            else:
                # No matching route found
                result.route_results.append(
                    RouteResult(
                        origin_expected=expected_route.origin,
                        destination_expected=expected_route.destination,
                        mode_expected=expected_route.mode,
                    )
                )

        # Calculate aggregate scores
        if result.route_results:
            result.extraction_accuracy = sum(
                r.extraction_score for r in result.route_results
            ) / len(result.route_results)
            result.rate_lookup_score = sum(
                r.calculation_score for r in result.route_results
            ) / len(result.route_results)
            result.fuzzy_matching_score = sum(
                1
                for r in result.route_results
                if r.origin_match and r.destination_match
            ) / len(result.route_results)

        # Total comparison
        if ground_truth.grand_total and total_calculated > 0:
            result.total_calculated = total_calculated
            error = abs(total_calculated - ground_truth.grand_total)
            result.total_error_pct = float(error / ground_truth.grand_total * 100)
            result.total_match = result.total_error_pct < 1.0

        # Overall score (weighted)
        result.overall_score = (
            result.extraction_accuracy * 0.30
            + result.fuzzy_matching_score * 0.25
            + result.rate_lookup_score * 0.25
            + (1.0 if result.incomplete_detection_correct else 0.0) * 0.20
        )

        result.success = result.overall_score >= 0.8

    except Exception as e:
        result.error = str(e)
        import traceback

        traceback.print_exc()

    return result


async def run_evaluation(
    excel_path: Path | str,
    emails_dir: Path | str,
    solutions_dir: Path | str,
    model: str = "openai:gpt-4o",
    email_filter: Optional[list[str]] = None,
) -> EvaluationSummary:
    """
    Run the full evaluation harness.

    Args:
        excel_path: Path to the Excel rate sheet
        emails_dir: Directory containing email JSON files
        solutions_dir: Directory containing solution markdown files
        model: LLM model identifier
        email_filter: Optional list of email IDs to evaluate (e.g., ["email_01", "email_02"])

    Returns:
        EvaluationSummary with all results
    """
    excel_path = Path(excel_path)
    emails_dir = Path(emails_dir)
    solutions_dir = Path(solutions_dir)

    print(f"=" * 60)
    print("BullShip Evaluation Harness")
    print(f"=" * 60)
    print(f"Rate Sheet: {excel_path}")
    print(f"Emails: {emails_dir}")
    print(f"Solutions: {solutions_dir}")
    print(f"Model: {model}")
    print()

    # Step 1: Parse the rate sheet
    print("Step 1: Parsing rate sheet...")
    calculator = await parse_xlsx_async(excel_path, model)
    print(
        f"  ✓ Loaded {len(calculator.rate_sheet.sea_rates)} sea rates, {len(calculator.rate_sheet.air_rates)} air rates"
    )
    print()

    # Step 2: Load ground truth
    print("Step 2: Loading ground truth...")
    solutions = load_all_solutions(solutions_dir)
    print(f"  ✓ Loaded {len(solutions)} solutions")
    print()

    # Step 3: Find email files
    email_files = sorted(emails_dir.glob("*.json"))
    if email_filter:
        email_files = [f for f in email_files if f.stem in email_filter]
    print(f"Step 3: Found {len(email_files)} emails to evaluate")
    print()

    # Step 4: Evaluate each email
    print("Step 4: Running evaluations...")
    summary = EvaluationSummary()

    for email_path in email_files:
        email_id = email_path.stem

        if email_id not in solutions:
            print(f"  ⚠ No solution found for {email_id}, skipping")
            continue

        print(f"  Evaluating {email_id}...", end=" ", flush=True)

        ground_truth = solutions[email_id]
        result = await evaluate_single_email(
            email_path, ground_truth, calculator, model
        )
        summary.results.append(result)

        status = "✓" if result.success else "✗"
        score = f"{result.overall_score:.0%}"
        print(f"{status} Score: {score}")

        if result.error:
            print(f"    Error: {result.error}")

    # Step 5: Print summary
    print()
    print("=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"Total Emails: {summary.total_emails}")
    print(
        f"Successful: {summary.successful_emails} ({summary.successful_emails/summary.total_emails*100:.0f}%)"
    )
    print(f"Avg Extraction Accuracy: {summary.avg_extraction_accuracy:.1%}")
    print(f"Avg Calculation Accuracy: {summary.avg_calculation_accuracy:.1%}")
    print(f"Avg Overall Score: {summary.avg_overall_score:.1%}")
    print("=" * 60)

    return summary
