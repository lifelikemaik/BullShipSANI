#!/bin/bash

# Test script for ElevenLabs webhook endpoint
# This simulates what ElevenLabs sends when a call completes
# NOTE: The bot now uses automatic API-based summary retrieval after 60 seconds
#       This webhook is a backup method only

SERVER_URL="${1:-http://localhost:8000}"

echo "Testing ElevenLabs webhook endpoint (backup method)..."
echo "Server: $SERVER_URL"
echo ""
echo "⚠️  Note: The bot now automatically retrieves call summaries via API after 60 seconds."
echo "    This webhook endpoint is a backup method if ElevenLabs sends webhooks."
echo ""

# Test 1: Accepted call
echo "=== Test 1: Simulating ACCEPTED call ==="
curl -X POST "$SERVER_URL/webhook/elevenlabs/call-status" \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "test_conv_accepted_123",
    "status": "completed",
    "outcome": "accepted",
    "duration": 120,
    "phone_number": "+4915153334646"
  }'
echo -e "\n"

sleep 2

# Test 2: Declined call
echo "=== Test 2: Simulating DECLINED call ==="
curl -X POST "$SERVER_URL/webhook/elevenlabs/call-status" \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "test_conv_declined_456",
    "status": "failed",
    "outcome": "declined",
    "duration": 30,
    "phone_number": "+4915153334646"
  }'
echo -e "\n"

sleep 2

# Test 3: No answer
echo "=== Test 3: Simulating NO ANSWER ==="
curl -X POST "$SERVER_URL/webhook/elevenlabs/call-status" \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "test_conv_noanswer_789",
    "status": "no-answer",
    "duration": 0,
    "phone_number": "+4915153334646"
  }'
echo -e "\n"

echo "Tests complete! Check your server logs for webhook processing."
echo ""
echo "Note: These will only send messages if the conversation_id matches"
echo "      a real call initiated by the bot."
echo ""
echo "💡 To test the automatic API-based summary retrieval:"
echo "   1. Start the bot: python telebot.py"
echo "   2. Message the bot: 'I want to ship something'"
echo "   3. Share your contact"
echo "   4. Answer the call and approve/decline"
echo "   5. Wait 60 seconds"
echo "   6. Bot will automatically fetch summary and respond"
