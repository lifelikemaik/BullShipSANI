# ElevenLabs Call Outcome Tracking Setup

## Overview
The Telegram bot now tracks call outcomes from ElevenLabs and automatically responds to users based on whether they accepted or declined the shipping service.

## How It Works

1. **User Flow:**
   - User messages the bot with shipping-related keywords
   - Bot requests phone number via Telegram's contact sharing feature
   - User shares contact
   - Bot initiates call via ElevenLabs API
   - ElevenLabs makes call to user's phone
   - After call completes, ElevenLabs sends webhook to our server
   - Bot responds based on call outcome:
     - **Accepted:** Sends invoice PDF
     - **Declined:** Sends polite follow-up message

2. **Technical Flow:**
   ```
   User → Telegram Bot → ElevenLabs API (initiate call)
                              ↓
                         Call User
                              ↓
                     Call Completes
                              ↓
   Telegram Bot ← Webhook ← ElevenLabs
   ```

## Webhook Configuration

### 1. Expose Your Server
Your FastAPI server needs to be accessible from the internet. If running locally:

- **Option A: Use ngrok**
  ```bash
  ngrok http 8000
  ```
  This will give you a URL like: `https://abc123.ngrok.io`

- **Option B: Deploy to Railway/Render**
  Your server will have a public URL like: `https://your-app.railway.app`

### 2. Configure ElevenLabs Webhook

1. Go to your ElevenLabs dashboard: https://elevenlabs.io/app/conversational-ai
2. Select your agent: `agent_4101kf43ysw8e3rbywj332dwqzmg`
3. Go to **Settings** → **Webhooks** (or **Integrations**)
4. Add a new webhook with:
   - **Webhook URL:** `https://your-server-url.com/webhook/elevenlabs/call-status`
   - **Events:** Select "Call Completed" or "Call Status Changed"
   - **Method:** POST
   - **Headers:** (usually none required, but check ElevenLabs docs)

### 3. Webhook Payload Structure

The webhook endpoint expects this structure from ElevenLabs:

```json
{
  "call_id": "call_xyz123...",
  "status": "completed",
  "outcome": "accepted",
  "duration": 120,
  "phone_number": "+4915153334646",
  "transcript": "...",
  ...
}
```

**Note:** The actual field names may vary. Common variations:
- Call ID: `call_id`, `id`, `conversation_id`
- Status: `status`, `outcome`, `call_status`, `call_outcome`

### 4. Testing the Webhook

#### Test Locally:
```bash
# In one terminal, run the server
cd fetcher
python main.py

# In another terminal, test the webhook
curl -X POST http://localhost:8000/webhook/elevenlabs/call-status \
  -H "Content-Type: application/json" \
  -d '{
    "call_id": "test_call_123",
    "status": "completed",
    "outcome": "accepted"
  }'
```

#### Test with Real Call:
1. Start the Telegram bot
2. Send `/start` to the bot
3. Message with "I want to ship something"
4. Share your contact
5. Accept the incoming call
6. Check the server logs for webhook receipt

## Call Outcome Handling

### Accepted Call (status: "completed", "accepted", "success")
Bot sends:
- ✅ Confirmation message
- 📄 Invoice PDF with shipping details
- Message: "Great news! Here's your shipping invoice..."

### Declined Call (any other status)
Bot sends:
- 😊 Polite message
- Message: "Thank you for your time! We're always happy to connect whenever you need shipping services..."

## Customizing Invoice

Edit `invoice_generator.py` to customize:
- Company branding
- Invoice fields
- Pricing structure
- Additional terms

Example:
```python
generate_invoice_pdf(
    output_path="invoice.pdf",
    customer_name="John Doe",
    phone_number="+49 151 5333 4646",
    origin="Hamburg, Germany",
    destination="Shanghai, China",
    container_type="40' HC Container",
    rate=2500.00,
    additional_notes="Custom terms here..."
)
```

## Troubleshooting

### Webhook Not Receiving Calls
1. **Check URL accessibility:**
   ```bash
   curl https://your-server-url.com/
   # Should return: {"status": "Email monitoring active"}
   ```

2. **Check ElevenLabs webhook logs:**
   - Go to ElevenLabs dashboard → Webhooks → View Logs
   - Look for failed delivery attempts

3. **Check server logs:**
   ```bash
   # Server logs will show:
   === ELEVENLABS WEBHOOK RECEIVED ===
   Payload: {...}
   ===================================
   ```

### Invoice Not Sending
1. **Check PDF generation:**
   ```bash
   cd fetcher
   python invoice_generator.py
   # Should create test_invoice.pdf
   ```

2. **Check Telegram permissions:**
   - Bot needs permission to send documents
   - User must have started conversation with bot

3. **Check logs:**
   ```bash
   # Look for:
   Invoice sent to user {user_id}: invoices/invoice_xxx.pdf
   # Or error:
   Error sending invoice to user {user_id}: ...
   ```

### Call ID Mapping Lost
- Call mappings are stored in memory: `call_to_user = {}`
- If server restarts, mappings are lost
- For production, consider using Redis or database for persistence

## Environment Variables

All secrets should be configured via environment variables:
```python
ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY', '')
ELEVENLABS_AGENT_ID = os.getenv('ELEVENLABS_AGENT_ID', '')
ELEVENLABS_PHONE_ID = os.getenv('ELEVENLABS_PHONE_ID', '')
```

For production deployment, set these environment variables:
```bash
export ELEVENLABS_API_KEY="your-api-key"
export ELEVENLABS_AGENT_ID="your-agent-id"
export ELEVENLABS_PHONE_ID="your-phone-id"
```

## Files Modified

1. **`telebot.py`** - Main bot logic with call tracking
2. **`main.py`** - Added webhook endpoint
3. **`invoice_generator.py`** - PDF generation (NEW)
4. **`requirements.txt`** - Added `requests` and `reportlab`

## Next Steps

1. Test the full flow end-to-end
2. Customize invoice design and branding
3. Add invoice data from actual quote details
4. Consider persisting call mappings to database
5. Add more sophisticated outcome detection based on call transcript
