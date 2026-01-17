import resend
import os

# Configure Resend API key from environment variable
resend.api_key = os.getenv("RESEND_API_KEY", "")

def send_email():
    params = {
        "from": os.getenv("FROM_EMAIL", "noreply@example.com"),
        "to": [os.getenv("TO_EMAIL", "recipient@example.com")],
        "subject": "Test Email from BullShip",
        "html": "<strong>Hello!</strong> This is a test email sent via Resend API.",
    }
    
    try:
        email = resend.Emails.send(params)
        print(f"Email sent successfully! ID: {email['id']}")
        return email
    except Exception as e:
        print(f"Error sending email: {e}")
        return None

if __name__ == "__main__":
    send_email()
