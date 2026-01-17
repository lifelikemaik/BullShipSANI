# Email Troubleshooting Guide

## Quick Diagnostic Steps

### 1. Run the SMTP Test Script

First, test your SMTP connection independently:

```bash
cd backend
python test_smtp_connection.py
```

This will:
- ✅ Validate your SMTP configuration
- ✅ Test connection to the mail server
- ✅ Test authentication
- ✅ Optionally send a test email

### 2. Check Application Logs

With the improved logging, you should now see detailed output like:

```
================================================================================
SMTP EMAIL SERVICE CONFIGURATION
================================================================================
SMTP_SERVER: your-smtp-server.com
SMTP_PORT: 465
SMTP_USER: your-email@example.com
SMTP_PASSWORD: **********
SMTP_FROM_EMAIL: your-email@example.com
SMTP_FROM_NAME: BullShip Quotes
================================================================================
```

### 3. Look for Specific Error Messages

The new logging will show exactly where the process fails:

#### Configuration Errors
```
⚠️  CRITICAL: SMTP_PASSWORD is not set! Email sending will fail.
```
**Solution**: Set the `SMTP_PASSWORD` environment variable

#### Connection Errors
```
❌ SMTP CONNECTION FAILED
Server: your-smtp-server.com:465
Check that the server address and port are correct
```
**Solution**: Verify server address and port, check firewall settings

#### Authentication Errors
```
❌ SMTP AUTHENTICATION FAILED
User: your-email@example.com
Check that your username and password are correct
```
**Solution**: Verify credentials are correct

## Common Issues and Solutions

### Issue 1: "SMTP_PASSWORD not configured"

**Symptoms:**
```
❌ SMTP_PASSWORD not set, email cannot be sent
```

**Solution:**
```bash
export SMTP_PASSWORD="your-smtp-password"
```

Or add to your `.env` file:
```
SMTP_PASSWORD=your-smtp-password
```

### Issue 2: Connection Timeout

**Symptoms:**
```
❌ SMTP CONNECTION FAILED
timeout: timed out
```

**Possible Causes:**
1. Firewall blocking outbound connections on port 465
2. Incorrect server address
3. Server is down

**Solutions:**
1. Check firewall rules: `telnet your-smtp-server.com 465`
2. Verify server address in configuration
3. Contact your email provider

### Issue 3: Authentication Failed

**Symptoms:**
```
❌ SMTP AUTHENTICATION FAILED
(535, b'5.7.8 Error: authentication failed')
```

**Solutions:**
1. Verify username and password are correct
2. Check if the account requires app-specific passwords
3. Ensure the account is not locked or suspended
4. Try logging in via webmail to verify credentials

### Issue 4: SSL/TLS Issues

**Symptoms:**
```
[SSL: CERTIFICATE_VERIFY_FAILED]
```

**Solutions:**
1. Ensure you're using the correct port (465 for SSL, 587 for TLS)
2. Update Python's SSL certificates
3. Check if server requires specific SSL/TLS version

### Issue 5: Email Sent but Not Received

**Symptoms:**
- Logs show "✅ Email sent successfully"
- Recipient doesn't receive the email

**Solutions:**
1. **Check spam/junk folders** - Most common issue!
2. Verify recipient email address is correct
3. Check email server logs for delivery status
4. Ensure sender domain has proper SPF/DKIM records
5. Check if recipient's server is blocking your domain

### Issue 6: PDF Generation Fails

**Symptoms:**
```
❌ Failed to generate PDF: [error message]
```

**Solutions:**
1. Ensure `reportlab` is installed: `pip install reportlab`
2. Check that quote has line items
3. Verify all required fields are present in the quote

## Environment Variables Checklist

Ensure all these are set:

```bash
# Required
✅ SMTP_SERVER=your-smtp-server.com
✅ SMTP_PORT=465
✅ SMTP_USER=your-email@example.com
✅ SMTP_PASSWORD=your-smtp-password
✅ SMTP_FROM_EMAIL=your-email@example.com

# Optional (has defaults)
⭕ SMTP_FROM_NAME=BullShip Quotes
```

## Detailed Log Analysis

### Successful Email Send

You should see this sequence:

```
📧 STARTING EMAIL SEND PROCESS
✅ Configuration validation passed
📝 Generating HTML email content...
✅ HTML content generated: 5432 bytes (5.30 KB)
📄 Generating PDF attachment...
✅ PDF generated successfully: 12456 bytes (12.16 KB)
📦 Building MIME multipart message...
✅ HTML body attached
✅ PDF attached: 12456 bytes
📊 Total message size: 18234 bytes (17.81 KB)
🔌 Connecting to SMTP server: your-smtp-server.com:465
✅ Connected to SMTP server
🔑 Authenticating as: your-email@example.com
✅ Authentication successful
📤 Sending email from your-email@example.com to customer@example.com...
✅ Email sent successfully!
✅ EMAIL SEND COMPLETE - Quote #123
```

### Failed Email Send

Look for the ❌ symbols to identify where it failed:

```
📧 STARTING EMAIL SEND PROCESS
✅ Configuration validation passed
📝 Generating HTML email content...
✅ HTML content generated
📄 Generating PDF attachment...
✅ PDF generated
🔌 Connecting to SMTP server: your-smtp-server.com:465
❌ SMTP AUTHENTICATION FAILED
Error: (535, b'5.7.8 Error: authentication failed')
```

## Testing Email Functionality

### Manual Test via Python

```python
import os
os.environ['SMTP_SERVER'] = 'your-smtp-server.com'
os.environ['SMTP_PORT'] = '465'
os.environ['SMTP_USER'] = 'your-email@example.com'
os.environ['SMTP_PASSWORD'] = 'your-smtp-password'
os.environ['SMTP_FROM_EMAIL'] = 'your-email@example.com'

from app.services.email_service import send_quote_email

# You'll need to create mock objects for quote_request and sent_quote
# Or use the test_smtp_connection.py script instead
```

### Test via API

Process a quote request through your API and monitor the logs.

## Advanced Debugging

### Enable SMTP Debug Mode

The code already enables `server.set_debuglevel(1)`, which shows:
- SMTP commands sent to server
- Server responses
- Connection details

Look for these in your logs to see the exact SMTP conversation.

### Check Email Server Logs

If you have access to the mail server logs, check:
- `/var/log/mail.log` (Linux)
- Mail server admin panel
- Email provider's dashboard

### Network Debugging

Test connectivity:
```bash
# Test if port is open
telnet your-smtp-server.com 465

# Test SSL connection
openssl s_client -connect your-smtp-server.com:465

# Check DNS resolution
nslookup your-smtp-server.com
```

## Getting Help

If you're still having issues:

1. **Collect this information:**
   - Full error message from logs
   - SMTP configuration (mask password!)
   - Output from `test_smtp_connection.py`
   - Network connectivity test results

2. **Check these resources:**
   - Email provider's documentation
   - Server firewall settings
   - Application deployment logs

3. **Common Questions:**
   - Can you send email from this server using other tools?
   - Are there any firewall rules blocking outbound SMTP?
   - Is the email account active and not locked?
   - Do you need to enable "less secure apps" or create an app password?

## Success Indicators

You know it's working when you see:

1. ✅ Configuration validation passed
2. ✅ PDF generated successfully
3. ✅ Connected to SMTP server
4. ✅ Authentication successful
5. ✅ Email sent successfully!
6. ✅ EMAIL SEND COMPLETE

And the recipient receives an email with:
- Professional HTML formatting
- PDF attachment named `bullship-quote-{id}.pdf`
- Correct quote details
