"""
Email Parser Agent using Pydantic AI.

Extracts shipping request details from email JSON.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic_ai import Agent

from models import (
    Cargo,
    ContainerSize,
    FreightMode,
    Location,
    RequestStatus,
    Route,
    ShipmentRequest,
)

load_dotenv()


SYSTEM_PROMPT = """You are an expert at parsing freight shipping quote requests from emails.

Your task is to extract all relevant shipping details from an email and structure them properly.

## Key Information to Extract

### For Sea Freight:
- Origin city/port
- Destination city/port  
- Container size (20ft or 40ft)
- Number of containers
- Commodity (what's being shipped)

### For Air Freight:
- Origin city/airport
- Destination city/airport
- Weight in kg
- Volume in CBM (cubic meters)
- Commodity

## Port Name Normalization

Use canonical port names:
- "HCMC", "Saigon" → "Ho Chi Minh City"
- "LA", "Long Beach" → "Los Angeles"
- "Tokyo", "Narita", "Yokohama" → Keep as specified but note variations

## Handling Incomplete Requests

If critical information is missing, mark the request as INCOMPLETE and note what's missing:
- Missing specific origin city (e.g., just "China" without city)
- Missing destination
- Missing cargo details (no container size, weight, or volume)
- Missing freight mode (sea vs air)

## Multi-Route Requests

Some emails request quotes for multiple routes (e.g., "rates from Busan to Hamburg AND Rotterdam").
Create a separate Route for each origin-destination pair.

## Container Size Inference

When only volume is given (CBM):
- Under 33 CBM → suggest 20ft container
- 33-67 CBM → suggest 40ft container  
- Over 67 CBM → suggest multiple containers

Return the complete ShipmentRequest with all extracted routes.
"""


email_parser_agent = Agent(
    "openai:gpt-4o",
    output_type=ShipmentRequest,
    system_prompt=SYSTEM_PROMPT,
)


async def parse_email_async(
    email_path: Path | str,
    model: str = "openai:gpt-4o",
) -> ShipmentRequest:
    """
    Parse an email JSON file and extract the shipping request.

    Args:
        email_path: Path to the email JSON file
        model: Pydantic AI model identifier

    Returns:
        ShipmentRequest with extracted shipping details
    """
    email_path = Path(email_path)

    with open(email_path) as f:
        email_data = json.load(f)

    # Create agent with specified model
    agent = Agent(
        model,
        output_type=ShipmentRequest,
        system_prompt=SYSTEM_PROMPT,
    )

    # Build the prompt
    prompt = f"""Parse this freight quote request email and extract all shipping details.

Email From: {email_data.get('from', '')}
Email To: {email_data.get('to', '')}
Subject: {email_data.get('subject', '')}

Body:
{email_data.get('body', '')}

Extract all routes, cargo details, and identify if any critical information is missing.
"""

    result = await agent.run(prompt)

    return result.output


def parse_email(
    email_path: Path | str,
    model: str = "openai:gpt-4o",
) -> ShipmentRequest:
    """
    Synchronous wrapper for parse_email_async.

    Args:
        email_path: Path to the email JSON file
        model: Pydantic AI model identifier

    Returns:
        ShipmentRequest with extracted shipping details
    """
    return asyncio.run(parse_email_async(email_path, model))


async def parse_emails_batch_async(
    email_paths: list[Path],
    model: str = "openai:gpt-4o",
) -> dict[str, ShipmentRequest]:
    """
    Parse multiple emails concurrently.

    Args:
        email_paths: List of paths to email JSON files
        model: Pydantic AI model identifier

    Returns:
        Dict mapping email filename (without extension) to ShipmentRequest
    """
    tasks = [parse_email_async(path, model) for path in email_paths]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    parsed = {}
    for path, result in zip(email_paths, results):
        email_id = path.stem
        if isinstance(result, Exception):
            print(f"Error parsing {email_id}: {result}")
        else:
            parsed[email_id] = result

    return parsed
