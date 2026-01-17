from fastapi import FastAPI, Request
import asyncio
import os
import httpx
from email_to_shipmentrequest import process_email_to_shipment

app = FastAPI()

# Email configuration (from environment variables)
EMAIL_USER = os.getenv('EMAIL_USER', 'shipping@example.com')
EMAIL_PASS = os.getenv('EMAIL_PASS', '')
POP3_HOST = os.getenv('POP3_HOST', 'mail.example.com')
POP3_PORT = int(os.getenv('POP3_PORT', '995'))

# OpenAI API configuration (from environment variables)
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')

# Backend integration configuration
BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:8000')
BACKEND_API_KEY = os.getenv('BACKEND_API_KEY', '')

async def send_to_backend(shipment_request):
    """Send processed ShipmentRequest to backend API"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{BACKEND_URL}/api/quote-requests/receive",
                json=shipment_request.model_dump(mode='json'),
                headers={
                    "Content-Type": "application/json",
                    "accept": "application/json",
                    "x-api-key": BACKEND_API_KEY
                }
            )
            response.raise_for_status()
            print(f"✓ Sent to backend: {response.status_code}", flush=True)
            print(f"✓ Backend response: {response.json()}", flush=True)
            return response.json()
    except Exception as e:
        print(f"✗ Failed to send to backend: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return None

async def email_monitor():
    """POP3 email monitor - keeps emails on server for replies"""
    import poplib
    print("Starting POP3 monitor...", flush=True)
    print(f"Backend integration: Enabled ({BACKEND_URL})", flush=True)
    processed_messages = set()  # Track processed message numbers
    
    while True:
        try:
            # Connect to POP3
            mail = poplib.POP3_SSL(POP3_HOST, POP3_PORT)
            mail.user(EMAIL_USER)
            mail.pass_(EMAIL_PASS)
            
            # Get message list
            response, msg_list, octets = mail.list()
            num_messages = len(msg_list)
            print(f"POP3 Connected. Messages: {num_messages}", flush=True)
            
            # Check for new messages (messages we haven't processed)
            for i in range(1, num_messages + 1):
                if i not in processed_messages:
                    print(f"\n{'='*60}", flush=True)
                    print(f"NEW EMAIL DETECTED (POP3 message {i})", flush=True)
                    print(f"{'='*60}", flush=True)
                    
                    # Retrieve the message
                    response, msg_lines, octets = mail.retr(i)
                    raw_email = b'\n'.join(msg_lines)
                    raw_text = raw_email.decode('utf-8', errors='replace')
                    
                    # Save to temp.txt for debugging
                    with open('temp.txt', 'w', encoding='utf-8') as f:
                        f.write(raw_text)
                    print("Email saved to temp.txt", flush=True)
                    
                    # Process email into ShipmentRequest
                    try:
                        print("\n[1/3] Processing email with AI...", flush=True)
                        shipment_request = process_email_to_shipment(
                            raw_email=raw_text,
                            api_key=OPENAI_API_KEY
                        )
                        print(f"✓ ShipmentRequest created:", flush=True)
                        print(f"  - From: {shipment_request.sender}", flush=True)
                        print(f"  - Subject: {shipment_request.subject}", flush=True)
                        print(f"  - Routes: {len(shipment_request.routes)}", flush=True)
                        print(f"  - Status: {shipment_request.status}", flush=True)
                        
                        # Print complete ShipmentRequest to logs
                        print("\n[2/3] Complete ShipmentRequest Output:", flush=True)
                        print("="*60, flush=True)
                        print(shipment_request.model_dump_json(indent=2), flush=True)
                        print("="*60, flush=True)
                        
                        # Send to backend
                        print("\n[3/3] Sending to backend API...", flush=True)
                        backend_response = await send_to_backend(shipment_request)
                        if backend_response:
                            print(f"✓ Successfully sent to backend!", flush=True)
                        else:
                            print(f"⚠️ Backend integration failed (email still processed)", flush=True)
                        
                        print("\n✓ Pipeline complete!", flush=True)
                            
                    except Exception as e:
                        print(f"✗ Failed to process email: {e}", flush=True)
                        import traceback
                        traceback.print_exc()
                    
                    # Mark as processed (but don't delete - keep for replies)
                    processed_messages.add(i)
                    print(f"\n✓ Email {i} marked as processed (kept on server)", flush=True)
                    print(f"{'='*60}\n", flush=True)
            
            mail.quit()
            await asyncio.sleep(5)
            
        except Exception as e:
            print(f"POP3 Error: {e}", flush=True)
            import traceback
            traceback.print_exc()
            await asyncio.sleep(10)

@app.on_event("startup")
async def startup():
    asyncio.create_task(email_monitor())

@app.get("/")
def root():
    return {"status": "Email monitoring active"}

@app.post("/webhook/elevenlabs/call-status")
async def elevenlabs_webhook(request: Request):
    """Webhook endpoint for ElevenLabs call status updates (backup method)"""
    try:
        payload = await request.json()
        print("\n=== ELEVENLABS WEBHOOK RECEIVED ===", flush=True)
        print(f"Payload: {payload}", flush=True)
        print("===================================\n", flush=True)
        
        # Extract call information
        # The exact structure depends on ElevenLabs webhook format
        # Common fields might be: conversation_id, call_id, status, outcome, etc.
        conversation_id = payload.get('conversation_id') or payload.get('call_id') or payload.get('id')
        status = payload.get('status') or payload.get('outcome') or payload.get('call_status')
        
        if conversation_id and status:
            # Import and call the handler from telebot
            from telebot import handle_call_outcome
            await handle_call_outcome(conversation_id, status, payload)
        
        return {"status": "success", "message": "Webhook received"}
    except Exception as e:
        print(f"Error processing webhook: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": str(e)}
