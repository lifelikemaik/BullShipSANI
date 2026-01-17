# Automatic Call Summary Retrieval

## Overview
The bot now automatically retrieves call summaries from ElevenLabs API 60 seconds after initiating a call and intelligently determines the outcome based on the conversation.

## How It Works

### 1. Call Initiation
When a user shares their phone number:
```
User shares contact → Bot initiates call via ElevenLabs
                    ↓
        Extracts conversation_id from response
                    ↓
        Schedules automatic check in 60 seconds
```

### 2. Automatic Summary Retrieval (After 60 seconds)
```python
GET https://api.elevenlabs.io/v1/convai/conversations/{conversation_id}
```

The API returns conversation details including:
- `summary`: AI-generated summary of the call
- `transcript`: Full conversation transcript
- `status`: Call completion status
- `analysis`: Additional call analysis

### 3. Intelligent Outcome Detection

The bot analyzes the summary for keywords:

**Approval Keywords:**
- approved, approve, confirm, confirmed
- yes, agreed, accept, accepted

**Decline Keywords:**
- declined, decline, rejected, reject
- no, not interested, cancel

**Example Summary:**
```
"Harper Barbara from BullShip contacted the user to confirm a 5k shipment. 
The user approved the shipment. The agent confirmed an email with further 
information would be sent and then ended the call."
```

Detection: `"approved"` found → **Outcome: APPROVED** ✅

### 4. Automatic Response

**If APPROVED:**
```
🎉 Sends bullship-5k.pdf invoice via Telegram
   Or falls back to happy container image with link
```

**If DECLINED:**
```
😊 Sends polite follow-up message:
   "Thank you for your time! We're always happy to connect 
   whenever you need shipping services..."
```

**If UNKNOWN:**
```
📞 Sends generic follow-up:
   "Thank you for speaking with us! We'll follow up with 
   more details shortly."
```

## Complete Flow Example

```
1. User: "I want to ship something"
   Bot: 🚢 Please share your phone number...

2. User: [Shares contact +4915153334646]
   Bot: ✅ Call initiated! You should receive a call shortly.
        📞 Please answer and discuss your shipment with our AI agent.
        We'll send you a summary after the call!

3. [ElevenLabs calls user]
   Response: {
     "conversation_id": "conv_6201kf4ryg1kefbv6j31w6xmyqz7",
     "success": true
   }

4. [User talks to AI agent for 2 minutes]
   [Call ends at 14:30:00]

5. [Bot waits 60 seconds]
   ⏳ Scheduled check at 14:31:00

6. [14:31:00 - Bot retrieves summary]
   GET /v1/convai/conversations/conv_6201kf4ryg1kefbv6j31w6xmyqz7
   
   Response: {
     "summary": "Harper Barbara from BullShip contacted the user 
                 to confirm a 5k shipment. The user approved the 
                 shipment. The agent confirmed an email..."
   }

7. [Bot analyzes summary]
   📊 Found keyword: "approved"
   Outcome: APPROVED ✅

8. [Bot sends invoice]
   Bot: 🎉 Great news! Here's your shipping invoice.
        [Sends bullship-5k.pdf]
        📄 Please review the details...
        Thank you for choosing BullShip Logistics! 🚢
```

## API Endpoint Used

### Get Conversation Details
```bash
curl -X GET "https://api.elevenlabs.io/v1/convai/conversations/conv_6201kf4ryg1kefbv6j31w6xmyqz7" \
  -H "xi-api-key: sk_bfc9..."
```

**Response Structure:**
```json
{
  "conversation_id": "conv_6201kf4ryg1kefbv6j31w6xmyqz7",
  "agent_id": "agent_4101kf43ysw8e3rbywj332dwqzmg",
  "status": "completed",
  "transcript": "Full conversation text...",
  "analysis": {
    "summary": "Harper Barbara from BullShip contacted...",
    "duration": 120,
    "outcome": "successful"
  }
}
```

## Configuration

### Timing & Retry Logic
```python
# First check: After 60 seconds
# If call still in progress: Retry after another 60 seconds
# If still in progress: Retry one more time after 60 seconds
# Total: Up to 3 attempts (60s, 120s, 180s)

# Initial call:
asyncio.create_task(check_call_outcome_delayed(conversation_id, user_id, delay_seconds=60, retry_count=0))

# The function automatically retries if status == "in-progress"
# After 3 attempts (3 minutes), sends generic follow-up message
```

### Keyword Detection
Edit in `telebot.py`:
```python
# Keywords indicating approval
approval_keywords = ['approved', 'approve', 'confirm', 'confirmed', 
                    'yes', 'agreed', 'accept', 'accepted']

# Keywords indicating decline
decline_keywords = ['declined', 'decline', 'rejected', 'reject', 
                   'no', 'not interested', 'cancel']
```

## Backup: Webhook Method

If ElevenLabs is configured to send webhooks, the bot also supports immediate webhook-based outcome detection. The webhook will:
1. Cancel the scheduled 60-second check
2. Process the outcome immediately
3. Send appropriate response

**Webhook URL:** `https://your-server.com/webhook/elevenlabs/call-status`

## Logging

The bot logs every step for debugging (cleaned up for readability):

```
=== OUTBOUND CALL INITIATED ===
To: +4915153334646
Response: {"conversation_id":"conv_6201kf4ryg1k...","success":true}
Status Code: 200
Stored mapping: conversation_id=conv_6201kf4ryg1k... -> user_id=123456
===============================

⏳ Scheduled call outcome check in 60 seconds for conversation conv_6201kf4ryg1k... (attempt 1)

[After 60 seconds...]

🔍 Checking call outcome for conversation conv_6201kf4ryg1k...

=== RETRIEVING CALL SUMMARY ===
Conversation ID: conv_6201kf4ryg1k...
Status Code: 200
Call Status: done
===============================

📊 Call outcome determined: approved
📝 Summary: Harper Barbara from BullShip contacted the user to confirm...

Invoice PDF sent to user 123456: bullship-5k.pdf
```

**Note:** Detailed JSON response logging is commented out by default. To enable it for debugging, uncomment this line in `telebot.py`:
```python
# print(f"Response: {json.dumps(data, indent=2)}", flush=True)
```

### Retry Logic Logs

If call is still in progress:
```
🔍 Checking call outcome for conversation conv_xxx...
=== RETRIEVING CALL SUMMARY ===
Call Status: in-progress
===============================
📞 Call still in progress, will retry in 60 seconds...

⏳ Scheduled call outcome check in 60 seconds for conversation conv_xxx (attempt 2)
```

## Advantages of This Approach

1. **No Webhook Configuration Required** - Works out of the box
2. **Intelligent Analysis** - Uses AI summary instead of simple status
3. **Reliable** - 60-second delay ensures call has completed
4. **Accurate** - Analyzes actual conversation content
5. **Fallback Support** - Still works with webhooks if configured

## Troubleshooting

### Summary Not Retrieved
Check logs for:
```
⚠️ Could not retrieve call summary for conversation conv_xxx
```

**Solutions:**
- Verify API key is correct
- Check conversation_id is valid
- Wait longer (call might still be in progress)
- Check ElevenLabs API status

### Wrong Outcome Detected
If the bot incorrectly classifies approval/decline:

1. Check the actual summary in logs
2. Add/modify keywords in `approval_keywords` or `decline_keywords`
3. Consider using the full transcript instead of summary

### No Response After 60 Seconds
Check that:
- Bot is still running
- `asyncio.create_task()` was called successfully
- No errors in async task execution

## Testing

### Test with Real Call
1. Start the bot: `python telebot.py`
2. Message: "I want to ship something"
3. Share contact
4. Answer the AI call
5. Say "yes, I approve the shipment"
6. Wait 60 seconds
7. Should receive invoice PDF

### Test API Directly
```bash
# After a real call, test the API
curl -X GET "https://api.elevenlabs.io/v1/convai/conversations/conv_YOUR_CONVERSATION_ID" \
  -H "xi-api-key: your-elevenlabs-api-key"
```

## Production Considerations

1. **Error Handling**: Bot handles API failures gracefully
2. **Rate Limiting**: Single API call per conversation (60s after initiation)
3. **Timeout**: If API times out, user gets generic follow-up message
4. **Memory**: Conversation mappings cleaned up after processing
5. **Persistence**: Consider storing mappings in Redis for server restarts

## Future Enhancements

- [ ] Configurable delay time (30s, 60s, 90s options)
- [ ] Retry logic if API call fails
- [ ] Store full transcripts in database
- [ ] Email summary to admin
- [ ] Analytics dashboard for call outcomes
- [ ] Support for partial approvals (e.g., "approved 3k out of 5k")
