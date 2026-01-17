# BullShip

## Email Configuration

The application uses Resend for sending quote emails with PDF attachments. Configure the following environment variables:

### Required Environment Variables

```bash
# Resend Email Configuration
RESEND_API_KEY=your-resend-api-key
RESEND_FROM_EMAIL="BullShip Quotes <quotes@yourdomain.com>"
```

**To get a Resend API key:**
1. Sign up at https://resend.com
2. Verify your domain or use their test domain
3. Create an API key in the dashboard
4. Add it to your environment variables

### Email Features

- **HTML Email Body**: Beautiful, responsive email template with quote details
- **PDF Attachment**: Automatically generated PDF quote document attached to every email
- **Professional Formatting**: Branded emails with BullShip styling
- **HTTP API**: Uses Resend's HTTP API (works with Railway and other cloud platforms)

### Email Subject Format

Emails are sent with the subject: `RE: {original_subject} - Your Freight Quote`

### PDF Attachment

Each email includes a PDF attachment named `bullship-quote-{quote_id}.pdf` containing:
- Company header and branding
- Quote reference number
- Detailed line items table
- Grand total
- Terms and conditions