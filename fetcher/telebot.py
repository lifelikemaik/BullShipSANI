import asyncio
import os
import requests
import json
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.client.default import DefaultBotProperties
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, FSInputFile

TOKEN = os.getenv('TELEGRAM_TOKEN', '')
CHAT_ID = int(os.getenv('TELEGRAM_CHAT_ID', '0'))

# ElevenLabs API Configuration (from environment variables)
ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY', '')
ELEVENLABS_AGENT_ID = os.getenv('ELEVENLABS_AGENT_ID', '')
ELEVENLABS_PHONE_ID = os.getenv('ELEVENLABS_PHONE_ID', '')

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode='HTML'))
dp = Dispatcher()

# Track user states and conversations
user_states = {}  # {user_id: {"welcomed": bool, "wants_shipping": bool, "phone": str}}

# Track conversation IDs to user IDs mapping (ElevenLabs uses conversation_id)
conversation_to_user = {}  # {conversation_id: user_id}

# Shipping-related keywords
SHIPPING_KEYWORDS = ['ship', 'shipment', 'shipping', 'freight', 'cargo', 'transport', 'delivery', 'send', 'package']

# Function to retrieve call summary from ElevenLabs
async def get_call_summary(conversation_id: str):
    """Retrieve call summary from ElevenLabs API"""
    url = f"https://api.elevenlabs.io/v1/convai/conversations/{conversation_id}"
    
    headers = {
        'xi-api-key': ELEVENLABS_API_KEY
    }
    
    try:
        response = requests.get(url, headers=headers)
        print(f"=== RETRIEVING CALL SUMMARY ===", flush=True)
        print(f"Conversation ID: {conversation_id}", flush=True)
        print(f"Status Code: {response.status_code}", flush=True)
        
        if response.status_code == 200:
            data = response.json()
            
            # Uncomment below for detailed JSON response logging (useful for debugging)
            # print(f"Response: {json.dumps(data, indent=2)}", flush=True)
            
            print(f"Call Status: {data.get('status')}", flush=True)
            print("===============================", flush=True)
            
            # Extract summary from the response
            # The summary is in analysis.transcript_summary (only available after call completes)
            analysis = data.get('analysis')
            if analysis:
                summary = (analysis.get('transcript_summary') or 
                          analysis.get('summary'))
            else:
                summary = None
            
            return summary, data
        else:
            print(f"Error response: {response.text}", flush=True)
            print("===============================", flush=True)
            return None, None
    except Exception as e:
        print(f"Error retrieving call summary: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return None, None

# Function to analyze call summary and determine outcome
def analyze_call_outcome(summary: str, call_data: dict = None):
    """Analyze call summary to determine if user approved or declined"""
    if not summary or not isinstance(summary, str):
        # Check analysis.call_successful field as fallback
        if call_data:
            call_successful = call_data.get('analysis', {}).get('call_successful')
            if call_successful == 'success':
                return "approved"
            elif call_successful == 'failure':
                return "declined"
        return "unknown"
    
    summary_lower = summary.lower()
    
    # Keywords indicating approval/decline
    approval_keywords = ['user approved', 'user accepted', 'approved the shipment', 'accepted the shipment']
    decline_keywords = ['user declined', 'declined the shipment', 'user rejected', 'rejected the shipment', 'not interested']
    
    # Check for DECLINE first (more important!)
    if any(keyword in summary_lower for keyword in decline_keywords):
        return "declined"
    
    # Check for approval
    if any(keyword in summary_lower for keyword in approval_keywords):
        return "approved"
    
    # Check analysis.call_successful field as additional indicator
    if call_data:
        call_successful = call_data.get('analysis', {}).get('call_successful')
        if call_successful == 'success':
            return "approved"
        elif call_successful == 'failure':
            return "declined"
    
    # If call was completed but no clear indication, check status
    if call_data and call_data.get('status') == 'done':
        # If status is done and we got a summary, assume approved
        return "approved"
    
    return "unknown"

# Function to check call outcome after delay
async def check_call_outcome_delayed(conversation_id: str, user_id: int, delay_seconds: int = 60, retry_count: int = 0):
    """Wait for delay, then check call outcome and respond to user"""
    try:
        print(f"⏳ Scheduled call outcome check in {delay_seconds} seconds for conversation {conversation_id} (attempt {retry_count + 1})", flush=True)
        await asyncio.sleep(delay_seconds)
        
        print(f"🔍 Checking call outcome for conversation {conversation_id}...", flush=True)
        summary, call_data = await get_call_summary(conversation_id)
        
        # Check if call is still in progress
        if call_data and call_data.get('status') == 'in-progress':
            if retry_count < 2:  # Retry up to 2 more times (total 3 attempts: 60s, 120s, 180s)
                print(f"📞 Call still in progress, will retry in 60 seconds...", flush=True)
                # Schedule another check without cleaning up the mapping
                asyncio.create_task(check_call_outcome_delayed(conversation_id, user_id, delay_seconds=60, retry_count=retry_count + 1))
                return
            else:
                print(f"⏰ Call taking too long (3+ minutes), sending generic message", flush=True)
                await bot.send_message(
                    chat_id=user_id,
                    text="Thank you for the conversation! 📞\n\n"
                         "We'll review the call and follow up with you shortly."
                )
                # Clean up mapping
                if conversation_id in conversation_to_user:
                    del conversation_to_user[conversation_id]
                return
        
        if summary:
            outcome = analyze_call_outcome(summary, call_data)
            print(f"📊 Call outcome determined: {outcome}", flush=True)
            print(f"📝 Summary: {summary}", flush=True)
            
            if outcome == "approved":
                # User approved - send invoice
                await send_invoice_pdf(user_id)
            elif outcome == "declined":
                # User declined - send polite message
                await send_decline_message(user_id)
            else:
                # Unknown outcome - send generic follow-up
                await bot.send_message(
                    chat_id=user_id,
                    text="Thank you for speaking with us! 📞\n\n"
                         "We'll follow up with more details shortly.\n\n"
                         "If you have any questions, feel free to reach out anytime!"
                )
        else:
            print(f"⚠️ Could not retrieve call summary for conversation {conversation_id}", flush=True)
            # Send generic message if we can't get summary
            await bot.send_message(
                chat_id=user_id,
                text="Thank you for speaking with us! 📞\n\n"
                     "We'll follow up with more details shortly."
            )
        
        # Clean up mapping
        if conversation_id in conversation_to_user:
            del conversation_to_user[conversation_id]
            
    except Exception as e:
        print(f"Error in delayed call outcome check: {e}", flush=True)
        import traceback
        traceback.print_exc()

# Function to make outbound call via ElevenLabs
def make_outbound_call(phone_number: str, user_id: int):
    """Make an outbound call using ElevenLabs API"""
    # Ensure phone number has + prefix
    if not phone_number.startswith('+'):
        phone_number = '+' + phone_number
    
    url = "https://api.elevenlabs.io/v1/convai/twilio/outbound-call"
    
    payload = json.dumps({
        "agent_id": ELEVENLABS_AGENT_ID,
        "agent_phone_number_id": ELEVENLABS_PHONE_ID,
        "to_number": phone_number
    })
    
    headers = {
        'Content-Type': 'application/json',
        'xi-api-key': ELEVENLABS_API_KEY
    }
    
    try:
        response = requests.post(url, headers=headers, data=payload)
        print(f"=== OUTBOUND CALL INITIATED ===", flush=True)
        print(f"To: {phone_number}", flush=True)
        print(f"Response: {response.text}", flush=True)
        print(f"Status Code: {response.status_code}", flush=True)
        print("===============================", flush=True)
        
        if response.status_code == 200:
            # Extract conversation_id from response and store mapping
            response_data = response.json()
            conversation_id = response_data.get('conversation_id')
            
            if conversation_id:
                conversation_to_user[conversation_id] = user_id
                print(f"Stored mapping: conversation_id={conversation_id} -> user_id={user_id}", flush=True)
                
                # Schedule call outcome check after 60 seconds
                asyncio.create_task(check_call_outcome_delayed(conversation_id, user_id, delay_seconds=60, retry_count=0))
                
            return True, conversation_id
        return False, None
    except Exception as e:
        print(f"Error making call: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return False, None

# Create keyboard with contact request button
def get_contact_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Share My Phone Number", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return keyboard

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    user_id = message.from_user.id
    
    # Track this new chat
    if user_id not in user_states:
        user_states[user_id] = {"welcomed": True, "wants_shipping": False, "phone": None}
        
        # Welcome message
        await message.answer(
            f"👋 Welcome {message.from_user.first_name}!\n\n"
            "I'm your shipping assistant. How can I help you today?\n\n"
            "💬 Do you want to ship something?"
        )
    else:
        user_states[user_id]["welcomed"] = True
        await message.answer(
            "👋 Welcome back!\n\n"
            "Do you want to ship something?"
        )

@dp.message(Command("phone"))
async def phone_handler(message: types.Message):
    if message.chat.id == CHAT_ID:
        # Check if phone number is available (it usually isn't)
        phone_number = getattr(message.from_user, 'phone_number', None)
        if phone_number:
            await message.answer(f"Your phone number: {phone_number}")
            print(f"Phone number requested: {phone_number}", flush=True)
        else:
            keyboard = get_contact_keyboard()
            await message.answer(
                "Phone number not available.\n\n"
                "Please tap the button below to share your contact:",
                reply_markup=keyboard
            )

@dp.message(lambda message: message.contact is not None)
async def contact_handler(message: types.Message):
    user_id = message.from_user.id
    contact = message.contact
    phone_number = contact.phone_number
    
    print("=== CONTACT SHARED ===", flush=True)
    print(f"Phone Number: {phone_number}", flush=True)
    print(f"First Name: {contact.first_name}", flush=True)
    if contact.last_name:
        print(f"Last Name: {contact.last_name}", flush=True)
    print("======================", flush=True)
    
    # Store phone number in user state
    if user_id not in user_states:
        user_states[user_id] = {"welcomed": False, "wants_shipping": False, "phone": None}
    user_states[user_id]["phone"] = phone_number
    
    # If user wants shipping, initiate the call
    if user_states[user_id].get("wants_shipping", False):
        await message.answer(f"✅ Thank you! Phone number received: {phone_number}\n\n📞 Initiating call...")
        
        # Make the outbound call
        success, conversation_id = make_outbound_call(phone_number, user_id)
        
        if success:
            await message.answer(
                "✅ Call initiated! You should receive a call shortly.\n\n"
                "📞 Please answer the call and discuss your shipment with our AI agent."
            )
        else:
            await message.answer("❌ Sorry, there was an error initiating the call. Please try again later.")
    else:
        await message.answer(f"Thank you! Phone number received: {phone_number}")

@dp.message()
async def message_handler(message: types.Message):
    user_id = message.from_user.id
    
    print("=== NEW TELEGRAM ===", flush=True)
    print(f"From: {message.from_user.username or message.from_user.first_name}", flush=True)
    print(f"User ID: {user_id}", flush=True)
    
    # Initialize user state if not exists
    if user_id not in user_states:
        user_states[user_id] = {"welcomed": False, "wants_shipping": False, "phone": None}
        # Welcome new user
        await message.answer(
            f"👋 Hello {message.from_user.first_name}!\n\n"
            "I'm your shipping assistant. How can I help you today?"
        )
        user_states[user_id]["welcomed"] = True
    
    # Get message text
    message_text = message.text or ""
    print(f"Text: {message_text}", flush=True)
    
    # Check for shipping-related keywords
    message_lower = message_text.lower()
    contains_shipping_keyword = any(keyword in message_lower for keyword in SHIPPING_KEYWORDS)
    
    if contains_shipping_keyword and not user_states[user_id]["wants_shipping"]:
        # User wants shipping!
        user_states[user_id]["wants_shipping"] = True
        print(f"🚢 Shipping keyword detected!", flush=True)
        
        # Request phone number
        keyboard = get_contact_keyboard()
        await message.answer(
            "🚢 Great! I can help you with that.\n\n"
            "To get started, please share your phone number so we can call you to discuss the details.",
            reply_markup=keyboard
        )
    elif not contains_shipping_keyword and user_states[user_id]["welcomed"]:
        # Respond to general messages
        await message.answer(
            "I can help you ship packages, freight, and cargo!\n\n"
            "Just let me know if you want to ship something. 📦"
        )
    
    print("===================", flush=True)

async def send_invoice_pdf(user_id: int, invoice_path: str = None):
    """Send invoice PDF to user on Telegram"""
    try:
        # Use the bullship-5k.pdf file if not specified
        if not invoice_path:
            invoice_path = "bullship-5k.pdf"
        
        # Check if PDF file exists
        if os.path.exists(invoice_path):
            # Send PDF file directly
            document = FSInputFile(invoice_path)
            await bot.send_document(
                chat_id=user_id,
                document=document,
                caption="🎉 Great news! Here's your shipping invoice.\n\n"
                        "📄 Please review the details and let us know if you have any questions.\n\n"
                        "Thank you for choosing BullShip Logistics! 🚢"
            )
            print(f"Invoice PDF sent to user {user_id}: {invoice_path}", flush=True)
        else:
            # Fallback: Send link with happy container image
            await bot.send_photo(
                chat_id=user_id,
                photo="https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQABf9hqF7rVkeeatob6d_IcUra6d7eRfL3wg&s",
                caption="🎉 Great news! Your shipment has been confirmed!\n\n"
                        "📄 View your invoice here:\n"
                        "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQABf9hqF7rVkeeatob6d_IcUra6d7eRfL3wg&s\n\n"
                        "Thank you for choosing BullShip Logistics! 🚢"
            )
            print(f"Invoice link sent to user {user_id} (PDF not found: {invoice_path})", flush=True)
        
    except Exception as e:
        print(f"Error sending invoice to user {user_id}: {e}", flush=True)
        import traceback
        traceback.print_exc()
        
        # Final fallback: text message only
        try:
            await bot.send_message(
                chat_id=user_id,
                text="🎉 Great news! Your shipment has been confirmed!\n\n"
                     "📄 View your invoice here:\n"
                     "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQABf9hqF7rVkeeatob6d_IcUra6d7eRfL3wg&s\n\n"
                     "Thank you for choosing BullShip Logistics! 🚢"
            )
        except:
            pass

async def send_decline_message(user_id: int):
    """Send polite message when user declines shipping"""
    try:
        await bot.send_message(
            chat_id=user_id,
            text="Thank you for your time! 😊\n\n"
                 "We're always happy to connect whenever you need shipping services.\n\n"
                 "Feel free to reach out anytime - we're here to help! 📦"
        )
        print(f"Decline message sent to user {user_id}", flush=True)
    except Exception as e:
        print(f"Error sending decline message to user {user_id}: {e}", flush=True)

async def handle_call_outcome(conversation_id: str, outcome: str, call_data: dict = None):
    """Handle call outcome from ElevenLabs webhook (backup method)"""
    print(f"=== CALL OUTCOME WEBHOOK RECEIVED ===", flush=True)
    print(f"Conversation ID: {conversation_id}", flush=True)
    print(f"Outcome: {outcome}", flush=True)
    print(f"Data: {call_data}", flush=True)
    print("=====================================", flush=True)
    
    # Get user_id from conversation_id mapping
    user_id = conversation_to_user.get(conversation_id)
    if not user_id:
        print(f"Warning: No user_id found for conversation_id {conversation_id}", flush=True)
        print("This might be handled by the delayed check instead.", flush=True)
        return
    
    # If we receive a webhook, cancel the delayed check by removing the mapping
    # and handle it immediately
    if conversation_id in conversation_to_user:
        del conversation_to_user[conversation_id]
    
    # Get the full conversation data including summary
    summary, full_data = await get_call_summary(conversation_id)
    
    if summary:
        outcome = analyze_call_outcome(summary, full_data or call_data)
        print(f"📊 Call outcome determined from webhook: {outcome}", flush=True)
        
        if outcome == "approved":
            await send_invoice_pdf(user_id)
        elif outcome == "declined":
            await send_decline_message(user_id)
        else:
            await bot.send_message(
                chat_id=user_id,
                text="Thank you for speaking with us! 📞\n\n"
                     "We'll follow up with more details shortly."
            )
    else:
        # Fallback to webhook outcome if summary not available
        outcome_lower = outcome.lower() if outcome else ""
        if outcome_lower in ['completed', 'accepted', 'success']:
            await send_invoice_pdf(user_id)
        else:
            await send_decline_message(user_id)

async def main():
    print("Telegram bot started...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
