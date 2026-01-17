# Telegram Bot - Call Tracking & Outcome Handling

## ✨ New Features

### 1. User Chat Tracking
- Every new user is automatically tracked in memory
- Maintains conversation state across multiple messages
- Tracks: welcome status, shipping interest, phone number

### 2. Personalized Welcome Messages
- Greets new users by first name
- Asks if they want to ship something
- Different message for returning users

### 3. Smart Shipping Detection
- Automatically detects shipping-related keywords:
  - `ship`, `shipment`, `shipping`
  - `freight`, `cargo`, `transport`
  - `delivery`, `send`, `package`
- Triggers phone number request flow

### 4. ElevenLabs Call Integration
- Initiates AI-powered phone calls via ElevenLabs
- Automatically formats phone numbers (adds + if missing)
- Tracks call IDs for outcome handling
- Hardcoded credentials (safe for laptop use)

### 5. Call Outcome Tracking via Webhooks
- Receives webhook from ElevenLabs when call completes
- Automatically responds based on outcome:
  
  **✅ Call Accepted:**
  - Generates professional invoice PDF
  - Sends via Telegram with confirmation message
  - Invoice includes: company details, customer info, shipping quote
  
  **❌ Call Declined:**
  - Sends polite follow-up message
  - Keeps door open for future business
  - Professional and friendly tone

### 6. Professional Invoice Generation
- Auto-generates PDF invoices using ReportLab
- Includes:
  - Company branding
  - Invoice number with timestamp
  - Customer details and phone number
  - Shipping route details
  - Itemized pricing
  - Professional styling with colors
- Stored in `invoices/` directory

## 🔄 User Flow Example

```
1. User: /start
   Bot: 👋 Welcome [Name]! I'm your shipping assistant. Do you want to ship something?

2. User: I need to ship a package to Shanghai
   Bot: 🚢 Great! To get started, please share your phone number...
   [Shows "Share My Phone Number" button]

3. User: [Shares contact]
   Bot: ✅ Thank you! Phone number received
        📞 Initiating call...
        ✅ Call initiated! You should receive a call shortly.

4. [ElevenLabs calls user]
   [User accepts and completes call]

5. [ElevenLabs sends webhook to server]
   Bot: 🎉 Great news! Here's your shipping invoice.
        [Sends PDF: invoice_123456_20260117.pdf]
        📄 Please review the details...
        Thank you for choosing BullShip Logistics! 🚢

-- OR if user declines --

5. [User declines call]
   Bot: Thank you for your time! 😊
        We're always happy to connect whenever you need shipping services.
        Feel free to reach out anytime - we're here to help! 📦
```

## 📁 Files Changed/Created

### Modified Files:
1. **`telebot.py`** (190 lines)
   - Added user state tracking
   - Added shipping keyword detection
   - Added ElevenLabs call integration
   - Added call outcome handling
   - Added invoice sending functionality

2. **`main.py`** (145 lines)
   - Added webhook endpoint: `/webhook/elevenlabs/call-status`
   - Integrated with telebot outcome handler

3. **`requirements.txt`**
   - Added `requests` for API calls
   - Added `reportlab` for PDF generation

### New Files:
4. **`invoice_generator.py`** (210 lines)
   - Professional PDF invoice generator
   - Customizable fields and styling
   - Company branding and details

5. **`ELEVENLABS_WEBHOOK_SETUP.md`**
   - Complete setup guide
   - Webhook configuration instructions
   - Troubleshooting tips

6. **`test_call_webhook.sh`**
   - Test script for webhook endpoint
   - Simulates different call outcomes

7. **`TELEGRAM_BOT_FEATURES.md`** (this file)
   - Feature documentation
   - User flow examples

## 🚀 Quick Start

### 1. Install Dependencies
```bash
cd fetcher
pip install -r requirements.txt
```

### 2. Run the Bot
```bash
# Make sure you have aiogram installed for Telegram
pip install aiogram

# Run the bot
python telebot.py
```

### 3. Run the FastAPI Server (for webhooks)
```bash
# In a separate terminal
cd fetcher
uvicorn main:app --reload
```

### 4. Test the Bot
1. Open Telegram
2. Find your bot
3. Send `/start`
4. Message: "I want to ship something"
5. Share your contact
6. Accept the call

## 🔧 Configuration

### Current Hardcoded Values (in `telebot.py`):
```python
# Telegram
TOKEN = 'your-telegram-bot-token'
CHAT_ID = your-chat-id

# ElevenLabs
ELEVENLABS_API_KEY = 'your-elevenlabs-api-key'
ELEVENLABS_AGENT_ID = 'your-agent-id'
ELEVENLABS_PHONE_ID = 'your-phone-id'
```

### To Customize Invoice:
Edit `invoice_generator.py` function parameters:
- Company name and contact
- Invoice styling and colors
- Additional fields
- Terms and conditions

## 📝 Technical Details

### State Management
```python
user_states = {
    user_id: {
        "welcomed": bool,      # Has user been welcomed?
        "wants_shipping": bool, # Did user express shipping interest?
        "phone": str           # User's phone number
    }
}

call_to_user = {
    call_id: user_id  # Maps ElevenLabs call IDs to Telegram users
}
```

### Webhook Payload Handling
The webhook endpoint accepts various payload formats:
```python
# Looks for these fields:
call_id = payload.get('call_id') or payload.get('id')
status = payload.get('status') or payload.get('outcome')

# Determines outcome based on status:
# - Accepted: 'completed', 'accepted', 'success'
# - Declined: anything else
```

### Invoice Generation
```python
generate_invoice_pdf(
    output_path="invoices/invoice_123_20260117.pdf",
    invoice_number="INV-20260117-143000",
    customer_name="User 123456",
    phone_number="+49 151 5333 4646",
    origin="Hamburg, Germany",
    destination="Shanghai, China",
    container_type="40' HC Container",
    rate=2500.00
)
```

## 🧪 Testing

### Test Invoice Generation
```bash
cd fetcher
python invoice_generator.py
# Creates: test_invoice.pdf
```

### Test Webhook Endpoint
```bash
# Make sure server is running first
cd fetcher
./test_call_webhook.sh http://localhost:8000
```

### Test Full Flow
1. Start both services:
   ```bash
   # Terminal 1: Telegram bot
   python telebot.py
   
   # Terminal 2: FastAPI server
   uvicorn main:app --reload
   ```

2. Use Telegram to trigger the flow
3. Check console logs for debugging

## 🐛 Debugging

### Enable Verbose Logging
All key events are already logged to console:
- New user chats
- Shipping keyword detection
- Phone number sharing
- Call initiation
- Webhook receipt
- Invoice sending

### Check Logs For:
```
=== NEW TELEGRAM ===
User ID: 123456
Text: I want to ship something
🚢 Shipping keyword detected!

=== CONTACT SHARED ===
Phone Number: +4915153334646

=== OUTBOUND CALL INITIATED ===
To: +4915153334646
Status Code: 200

=== ELEVENLABS WEBHOOK RECEIVED ===
Call ID: call_xyz
Outcome: completed

Invoice sent to user 123456
```

## 🎯 Next Steps

1. **Test end-to-end** with real phone calls
2. **Configure ElevenLabs webhook** URL (see ELEVENLABS_WEBHOOK_SETUP.md)
3. **Customize invoice** design and branding
4. **Add real quote data** from backend when available
5. **Consider persistence** - use Redis/DB for call_to_user mapping
6. **Add more outcome types** - busy, voicemail, etc.
7. **Track call transcripts** for better understanding of outcomes

## 📚 Additional Resources

- ElevenLabs API: https://elevenlabs.io/docs/api-reference/conversational-ai
- Aiogram Docs: https://docs.aiogram.dev/
- ReportLab Guide: https://www.reportlab.com/docs/reportlab-userguide.pdf

## 💡 Tips

1. **Phone Number Format**: Bot automatically adds `+` if missing
2. **Call Timing**: ElevenLabs usually calls within 5-10 seconds
3. **Webhook Delay**: Webhook arrives 1-2 seconds after call ends
4. **Invoice Customization**: Easy to modify in `invoice_generator.py`
5. **Multi-user**: Bot handles multiple concurrent users automatically

## ✅ What's Working

- ✅ User tracking and welcome messages
- ✅ Shipping keyword detection
- ✅ Phone number collection via Telegram
- ✅ ElevenLabs call initiation
- ✅ Call ID to user mapping
- ✅ Webhook endpoint ready
- ✅ Invoice PDF generation
- ✅ Automatic response based on outcome
- ✅ Professional messaging
- ✅ Error handling and fallbacks

## 🔒 Security Note

**For Production:**
- Move secrets to environment variables
- Use `.env` file with python-dotenv
- Don't commit credentials to git
- Use HTTPS for webhook endpoint
- Consider rate limiting on webhook endpoint
- Add webhook signature verification if ElevenLabs provides it
