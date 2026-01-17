#!/usr/bin/env python3
"""
CLI entry point for running BullShip evaluations.

Usage:
    python -m eval.run --excel path/to/rates.xlsx --emails path/to/emails --solutions path/to/solutions
    
    # Or use defaults for hackathon data:
    python -m eval.run
    
    # Filter specific emails:
    python -m eval.run --filter email_01,email_02,email_03
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from eval.harness import run_evaluation


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run BullShip freight quoting evaluation harness",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Run with default hackathon data (easy rate sheet)
    python -m eval.run
    
    # Run with specific rate sheet
    python -m eval.run --excel hackathon_data/rate_sheets/02_rates_medium.xlsx
    
    # Run only specific emails
    python -m eval.run --filter email_01,email_02,email_06
    
    # Use a different model
    python -m eval.run --model anthropic:claude-sonnet-4-20250514
    
    # Save results to JSON
    python -m eval.run --output results.json
        """,
    )
    
    parser.add_argument(
        "--excel",
        type=Path,
        default=Path("hackathon_data/rate_sheets/01_rates_easy.xlsx"),
        help="Path to Excel rate sheet (default: hackathon_data/rate_sheets/01_rates_easy.xlsx)",
    )
    
    parser.add_argument(
        "--emails",
        type=Path,
        default=Path("hackathon_data/emails"),
        help="Directory containing email JSON files (default: hackathon_data/emails)",
    )
    
    parser.add_argument(
        "--solutions",
        type=Path,
        default=Path("hackathon_data/solutions"),
        help="Directory containing solution markdown files (default: hackathon_data/solutions)",
    )
    
    parser.add_argument(
        "--model",
        type=str,
        default="openai:gpt-4o",
        help="LLM model identifier (default: openai:gpt-4o)",
    )
    
    parser.add_argument(
        "--filter",
        type=str,
        default=None,
        help="Comma-separated list of email IDs to evaluate (e.g., email_01,email_02)",
    )
    
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Output file path for JSON results (optional)",
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Print detailed results for each email",
    )
    
    return parser.parse_args()


async def main():
    args = parse_args()
    
    # Validate paths
    if not args.excel.exists():
        print(f"Error: Excel file not found: {args.excel}")
        sys.exit(1)
    
    if not args.emails.exists():
        print(f"Error: Emails directory not found: {args.emails}")
        sys.exit(1)
    
    if not args.solutions.exists():
        print(f"Error: Solutions directory not found: {args.solutions}")
        sys.exit(1)
    
    # Parse filter
    email_filter = None
    if args.filter:
        email_filter = [e.strip() for e in args.filter.split(",")]
    
    # Run evaluation
    summary = await run_evaluation(
        excel_path=args.excel,
        emails_dir=args.emails,
        solutions_dir=args.solutions,
        model=args.model,
        email_filter=email_filter,
    )
    
    # Verbose output
    if args.verbose:
        print("\n" + "=" * 60)
        print("DETAILED RESULTS")
        print("=" * 60)
        
        for result in summary.results:
            print(f"\n{result.email_id}:")
            print(f"  Success: {result.success}")
            print(f"  Overall Score: {result.overall_score:.1%}")
            print(f"  Extraction: {result.extraction_accuracy:.1%}")
            print(f"  Fuzzy Matching: {result.fuzzy_matching_score:.1%}")
            print(f"  Rate Lookup: {result.rate_lookup_score:.1%}")
            
            if result.expected_incomplete:
                print(f"  Incomplete Detection: {'✓' if result.incomplete_detection_correct else '✗'}")
            
            if result.total_expected and result.total_calculated:
                print(f"  Expected Total: ${result.total_expected}")
                print(f"  Calculated Total: ${result.total_calculated}")
                print(f"  Error: {result.total_error_pct:.1f}%")
            
            if result.error:
                print(f"  Error: {result.error}")
            
            for i, route in enumerate(result.route_results):
                print(f"  Route {i+1}:")
                print(f"    Origin: {route.origin_extracted} vs {route.origin_expected} {'✓' if route.origin_match else '✗'}")
                print(f"    Dest: {route.destination_extracted} vs {route.destination_expected} {'✓' if route.destination_match else '✗'}")
                if route.quote_expected:
                    print(f"    Quote: ${route.quote_calculated} vs ${route.quote_expected} {'✓' if route.quote_match else '✗'}")
    
    # Save to JSON if requested
    if args.output:
        results_dict = summary.to_dict()
        # Convert Decimal to float for JSON serialization
        results_json = json.dumps(results_dict, indent=2, default=str)
        args.output.write_text(results_json)
        print(f"\nResults saved to: {args.output}")
    
    # Return exit code based on success rate
    success_rate = summary.successful_emails / summary.total_emails if summary.total_emails > 0 else 0
    sys.exit(0 if success_rate >= 0.7 else 1)


if __name__ == "__main__":
    asyncio.run(main())
