# Installation Steps for SMTP Email Update

## Quick Start

### 1. Install New Dependencies

Choose one of the following methods:

**Using pip:**
```bash
cd backend
pip install -r requirements.txt
```

**Using uv (recommended):**
```bash
uv sync
```

### 2. Set Environment Variables

Add these to your `.env` file or environment:

```bash
# SMTP Configuration
SMTP_SERVER=your-smtp-server.com
SMTP_PORT=465
SMTP_USER=your-email@example.com
SMTP_PASSWORD=your-smtp-password
SMTP_FROM_EMAIL=your-email@example.com
SMTP_FROM_NAME=BullShip Quotes
```

### 3. Remove Old Environment Variables (Optional)

You can now safely remove:
```bash
RESEND_API_KEY  # No longer needed
```

### 4. Restart Your Application

```bash
# If running locally
cd backend
uvicorn app.main:app --reload

# If using Docker
docker-compose down
docker-compose up --build
```

## Verification

### Test Email Sending

1. Process a quote request through the system
2. Check that the email is sent successfully
3. Verify the email contains:
   - ✅ HTML formatted body
   - ✅ PDF attachment named `bullship-quote-{id}.pdf`
   - ✅ Correct quote details
   - ✅ Professional formatting

### Check Logs

Look for these success messages in your logs:
```
Email sent successfully to {email} with PDF attachment
```

### Common Issues

**Issue: "SMTP_PASSWORD not configured"**
- Solution: Ensure SMTP_PASSWORD environment variable is set

**Issue: "Connection refused"**
- Solution: Check SMTP_SERVER and SMTP_PORT are correct
- Verify firewall allows outbound connections on port 465

**Issue: "Authentication failed"**
- Solution: Verify SMTP_USER and SMTP_PASSWORD are correct

## Production Deployment

### Railway / Cloud Platform

1. Go to your project settings
2. Add the new environment variables:
   - `SMTP_SERVER`
   - `SMTP_PORT`
   - `SMTP_USER`
   - `SMTP_PASSWORD`
   - `SMTP_FROM_EMAIL`
   - `SMTP_FROM_NAME`
3. Redeploy your application

### Docker

Update your `docker-compose.yml` or pass environment variables:

```yaml
environment:
  - SMTP_SERVER=your-smtp-server.com
  - SMTP_PORT=465
  - SMTP_USER=your-email@example.com
  - SMTP_PASSWORD=your-smtp-password
  - SMTP_FROM_EMAIL=your-email@example.com
  - SMTP_FROM_NAME=BullShip Quotes
```

## What Changed?

- ❌ **Removed**: Resend API dependency
- ✅ **Added**: ReportLab for PDF generation
- ✅ **Added**: Native Python SMTP email sending
- ✅ **Added**: Automatic PDF attachment to emails
- ✅ **Improved**: Professional email formatting

## Support

If you encounter any issues:
1. Check the logs for error messages
2. Verify all environment variables are set correctly
3. Test SMTP connection manually if needed
4. Review `SMTP_MIGRATION.md` for detailed technical information
