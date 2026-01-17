#!/usr/bin/env python3
"""Send a test email to verify the full email sending flow"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.email_service import send_quote_email
from datetime import datetime
from decimal import Decimal

# Mock objects for testing
class MockQuoteRequest:
    def __init__(self):
        self.id = 999
        self.sender_email = "test@example.com"
        self.subject = "Test Quote Request"

class MockLineItem:
    def __init__(self):
        self.origin = "Shanghai, China"
        self.destination = "Los Angeles, USA"
        self.mode = "sea"
        self.transit_days = 21
        self.total = Decimal("2500.00")
        self.base_rate = Decimal("2000.00")

class MockSentQuote:
    def __init__(self):
        self.id = 999
        self.quote_request_id = 999
        self.grand_total = Decimal("2500.00")
        self.currency = "USD"
        self.notes = "This is a test quote. Quote valid for 7 days."
        self.sent_at = datetime.now()
        self.line_items = [MockLineItem()]

if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("SENDING TEST EMAIL")
    print("=" * 80)
    
    # Get test email address from command line or use default
    test_email = sys.argv[1] if len(sys.argv) > 1 else "test@example.com"
    print(f"Test email will be sent to: {test_email}")
    print("=" * 80 + "\n")
    
    # Create mock objects
    quote_request = MockQuoteRequest()
    quote_request.sender_email = test_email
    sent_quote = MockSentQuote()
    
    # Send email
    result = send_quote_email(
        to_email=test_email,
        subject="Test Quote Request",
        quote_request=quote_request,
        sent_quote=sent_quote,
    )
    
    print("\n" + "=" * 80)
    if result["success"]:
        print("✅ TEST EMAIL SENT SUCCESSFULLY!")
        print(f"Check {test_email} for the email (including spam folder)")
    else:
        print("❌ TEST EMAIL FAILED!")
        print(f"Error: {result.get('message')}")
    print("=" * 80 + "\n")
