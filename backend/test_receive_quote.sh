#!/bin/bash

# Test script for the /api/quote-requests/receive endpoint
# Updated to use the ShipmentRequest format from FATRES fetcher

BASE_URL="${BASE_URL:-http://localhost:8000}"
API_KEY="${API_KEY:-your-api-key-here}"

echo "=== Testing Quote Request Receive Endpoint ==="
echo "Base URL: $BASE_URL"
echo ""

# Send dummy quote requests in ShipmentRequest format
echo "Sending dummy quote requests (ShipmentRequest format)..."
echo ""

# Quote 1: Sea freight from Shanghai to LA
echo "1. Sending quote request (Sea freight Shanghai -> LA)..."
curl -s -X POST "$BASE_URL/api/quote-requests/receive" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "sender": "john.smith@acmeimports.com",
    "recipient": "quotes@bullship.com",
    "subject": "Quote Request: Shanghai to Los Angeles - 2x40ft containers",
    "body": "Hi,\n\nWe need a quote for shipping 2x40ft containers from Shanghai to Los Angeles.\n\nCargo: Electronics\nWeight: 18,000 kg per container\nReady date: Next Monday\n\nPlease provide rates and transit time.\n\nThanks,\nJohn Smith\nAcme Imports",
    "routes": [
      {
        "origin": {
          "raw": "Shanghai",
          "country": "China"
        },
        "destination": {
          "raw": "Los Angeles",
          "country": "USA"
        },
        "mode": "sea",
        "cargo": {
          "container_size": "40ft",
          "container_quantity": 2,
          "weight_kg": 36000,
          "commodity": "Electronics"
        }
      }
    ],
    "status": "complete",
    "notes": []
  }'
echo ""
echo ""

# Quote 2: Air freight from Hong Kong to NYC
echo "2. Sending quote request (Air freight Hong Kong -> NYC)..."
curl -s -X POST "$BASE_URL/api/quote-requests/receive" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "sender": "sarah.chen@medicalsolutions.com",
    "recipient": "quotes@bullship.com",
    "subject": "URGENT: Air freight quote needed HKG-JFK",
    "body": "Hello,\n\nI need an urgent air freight quote:\n\nOrigin: Hong Kong (HKG)\nDestination: New York JFK\nWeight: 500 kg\nDimensions: 4 pallets, 120x100x150cm each\nCommodity: Medical supplies\n\nNeed delivery within 3 days.\n\nRegards,\nSarah Chen\nMedical Solutions Inc",
    "routes": [
      {
        "origin": {
          "raw": "Hong Kong",
          "code": "HKG",
          "country": "Hong Kong"
        },
        "destination": {
          "raw": "New York JFK",
          "code": "JFK",
          "country": "USA"
        },
        "mode": "air",
        "cargo": {
          "weight_kg": 500,
          "volume_cbm": 7.2,
          "commodity": "Medical supplies"
        }
      }
    ],
    "status": "complete",
    "notes": ["Urgent - 3 day delivery required"]
  }'
echo ""
echo ""

# Quote 3: Multi-leg shipment (two routes)
echo "3. Sending quote request (Multi-leg Europe -> Asia -> Australia)..."
curl -s -X POST "$BASE_URL/api/quote-requests/receive" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "sender": "m.weber@europacific.de",
    "recipient": "quotes@bullship.com",
    "subject": "Quote for Hamburg to Singapore + Singapore to Sydney",
    "body": "Dear Team,\n\nWe require a quote for a two-leg shipment:\n\nLeg 1: Hamburg, Germany to Singapore\n- 1x20ft container\n- Machinery parts\n\nLeg 2: Singapore to Sydney, Australia\n- Same container, transshipment\n\nPlease quote both legs separately and combined.\n\nBest regards,\nMichael Weber\nEuro-Pacific Trading",
    "routes": [
      {
        "origin": {
          "raw": "Hamburg",
          "country": "Germany"
        },
        "destination": {
          "raw": "Singapore",
          "country": "Singapore"
        },
        "mode": "sea",
        "cargo": {
          "container_size": "20ft",
          "container_quantity": 1,
          "commodity": "Machinery parts"
        }
      },
      {
        "origin": {
          "raw": "Singapore",
          "country": "Singapore"
        },
        "destination": {
          "raw": "Sydney",
          "country": "Australia"
        },
        "mode": "sea",
        "cargo": {
          "container_size": "20ft",
          "container_quantity": 1,
          "commodity": "Machinery parts"
        }
      }
    ],
    "status": "complete",
    "notes": ["Transshipment at Singapore"]
  }'
echo ""
echo ""

# Quote 4: Incomplete request (missing mode)
echo "4. Sending quote request (Incomplete - unknown mode)..."
curl -s -X POST "$BASE_URL/api/quote-requests/receive" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{
    "sender": "buyer@example.com",
    "recipient": "quotes@bullship.com",
    "subject": "Need shipping quote",
    "body": "Hi, I need to ship some goods from Tokyo to London. About 500kg of textiles. What are my options?",
    "routes": [
      {
        "origin": {
          "raw": "Tokyo",
          "country": "Japan"
        },
        "destination": {
          "raw": "London",
          "country": "UK"
        },
        "mode": "unknown",
        "cargo": {
          "weight_kg": 500,
          "commodity": "Textiles"
        }
      }
    ],
    "status": "incomplete",
    "notes": ["Mode not specified - customer asking for options"]
  }'
echo ""
echo ""

echo "=== Done ==="
