# Email Fetcher Integration Guide

## Overview

This document explains how the email fetching and processing components have been integrated into a production-ready system for Railway deployment.

## What Was Done

### 1. Merged Email Fetching & Processing

**Previous State:**
- `main.py` - POP3 email monitoring, saved to `temp.txt`
- `email_to_shipmentrequest.py` - Standalone script that read from hardcoded JSON test files

**New State:**
- `main.py` - Integrated email monitor that:
  - Fetches emails via POP3
  - Processes them with AI (calls `process_email_to_shipment()`)
  - Sends ShipmentRequest objects to backend API
  - Provides status logging and error handling

- `email_to_shipmentrequest.py` - Modular processing library with:
  - `parse_raw_email()` - Extracts From/To/Subject/Body from raw email
  - `process_email_to_shipment()` - Main entry point that converts raw email to ShipmentRequest
  - `extract_shipment_request_from_email()` - OpenAI API integration
  - No hardcoded test data - production ready

### 2. Added Required Components

- `models.py` - Pydantic data models (copied from root, needed for imports)
- `railway.json` - Railway deployment configuration
- `deploy-railway.sh` - Automated deployment script
- `README.md` - Comprehensive documentation
- Updated `requirements.txt` - Added `httpx`, `openai`, `pydantic[email]`
- Updated `Dockerfile` - Fixed file references, removed obsolete files
- Updated `docker-compose.yml` - Added new environment variables
- Updated `env.template` - Added `OPENAI_API_KEY` and `BACKEND_URL`

### 3. Email Processing Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                     Email Processing Flow                        │
└─────────────────────────────────────────────────────────────────┘

1. POP3 Monitor (main.py:email_monitor)
   └─> Polls email server every 5 seconds
   └─> Detects new messages
   └─> Retrieves raw email content

2. Email Parser (email_to_shipmentrequest.py:parse_raw_email)
   └─> Parses MIME headers
   └─> Extracts: From, To, Subject, Body
   └─> Handles multipart/HTML emails

3. AI Processor (email_to_shipmentrequest.py:extract_shipment_request_from_email)
   └─> Sends to OpenAI GPT-4
   └─> Extracts structured shipping data
   └─> Returns ShipmentRequest object

4. Backend Submission (main.py:send_to_backend)
   └─> POSTs to /api/quote-requests/
   └─> Logs success/failure
   └─> Continues monitoring

5. Message Tracking
   └─> Marks message as processed
   └─> Keeps on server (doesn't delete)
   └─> Continues to next message
```

## System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    Full System Architecture                   │
└──────────────────────────────────────────────────────────────┘

Railway Project: BullShip
├── Frontend Service (React + Vite)
│   ├── Port: 5173 (or Railway-assigned)
│   ├── Connects to Backend API
│   └── UI for viewing quotes, rate sheets, requests
│
├── Backend Service (FastAPI)
│   ├── Port: 8000
│   ├── Database: SQLite (bullship.db)
│   ├── Endpoints:
│   │   ├── /api/quote-requests/ (POST) ← Email Fetcher sends here
│   │   ├── /api/quotes/
│   │   └── /api/rate-sheets/
│   └── Business logic for quotes
│
└── Email Fetcher Service (FastAPI) ← THIS SERVICE
    ├── Port: 8000
    ├── Environment Variables:
    │   ├── EMAIL_USER, EMAIL_PASS, POP3_HOST, POP3_PORT
    │   ├── OPENAI_API_KEY
    │   └── BACKEND_URL (points to Backend Service)
    └── Function:
        ├── Monitors email inbox
        ├── Processes with AI
        └── Submits to Backend
```

## Environment Variables

### Required for Production

```bash
# Email Server Configuration
EMAIL_USER=your-email@example.com
EMAIL_PASS=<actual_password>
POP3_HOST=your-pop3-server.com
POP3_PORT=995

# OpenAI API Configuration
OPENAI_API_KEY=your-openai-api-key

# Backend API URL
# If deployed in same Railway project, use internal URL:
BACKEND_URL=http://backend:8000
# If different project, use public URL:
# BACKEND_URL=https://your-backend.railway.app
```

### Security Notes

- **Never commit** the actual `.env` file to git
- Use Railway dashboard to set production variables
- Use `.env` file only for local development
- Rotate API keys periodically

## Deployment Options

### Option 1: Railway CLI (Recommended)

```bash
cd fetcher/
./deploy-railway.sh
```

This script will:
- Check for Railway CLI
- Login if needed
- Initialize project
- Set environment variables from `.env` (if exists)
- Deploy the service

### Option 2: Railway Dashboard

1. Go to [railway.app](https://railway.app)
2. Create new project or open existing
3. Add new service → "GitHub Repo" or "Empty Service"
4. Connect your repository
5. Set Root Directory: `fetcher`
6. Set environment variables in dashboard
7. Deploy

### Option 3: Manual Docker Build

```bash
cd fetcher/
docker build -t email-fetcher .
docker run -d --env-file .env -p 8000:8000 email-fetcher
```

## Testing the Integration

### Local Testing

1. **Start Backend** (in separate terminal):
```bash
cd backend/
uvicorn app.main:app --reload
```

2. **Start Email Fetcher**:
```bash
cd fetcher/
uvicorn main:app --reload
```

3. **Send Test Email** to configured email address with shipping request

4. **Watch Logs** for processing pipeline:
```
POP3 Connected. Messages: 5
NEW EMAIL DETECTED (POP3 message 5)
Email saved to temp.txt
[1/3] Processing email with AI...
✓ ShipmentRequest created:
  - From: customer@example.com
  - Subject: Shipping Quote Request
  - Routes: 1
  - Status: incomplete
[2/3] Sending to backend...
✓ Sent to backend: 200
[3/3] Pipeline complete!
```

5. **Check Backend API**:
```bash
curl http://localhost:8000/api/quote-requests/
```

### Production Testing

1. **Check Service Status**:
```bash
railway status
```

2. **View Logs**:
```bash
railway logs
```

3. **Send Test Email** to production email address

4. **Monitor Logs** for successful processing

5. **Verify in Frontend** - Check if request appears in UI

## Troubleshooting

### Email Not Being Fetched

**Symptoms**: No new emails detected in logs

**Solutions**:
- Verify POP3 credentials are correct
- Check `POP3_HOST` and `POP3_PORT` settings
- Test email server connection manually
- Check firewall/network restrictions

### AI Processing Fails

**Symptoms**: "Failed to process email" errors

**Solutions**:
- Verify `OPENAI_API_KEY` is valid and has credits
- Check OpenAI API status
- Review `temp.txt` to see raw email content
- Check if email format is unusual (very long, weird encoding, etc.)

### Backend Submission Fails

**Symptoms**: "Failed to send to backend" errors

**Solutions**:
- Verify `BACKEND_URL` is correct
- Check if backend service is running
- Test backend endpoint manually: `curl $BACKEND_URL/api/quote-requests/`
- Check backend logs for API errors
- Verify network connectivity between services
- In Railway: Ensure services are in same project for internal networking

### Service Keeps Restarting

**Symptoms**: Railway shows continuous restarts

**Solutions**:
- Check logs for Python errors
- Verify all dependencies are in `requirements.txt`
- Check Docker build logs
- Ensure environment variables are set
- Try deploying with `railway logs --follow` to see real-time output

## File Structure

```
fetcher/
├── main.py                      # Main FastAPI app with email monitoring
├── email_to_shipmentrequest.py  # Email processing & AI integration
├── models.py                    # Pydantic models (ShipmentRequest, etc.)
├── requirements.txt             # Python dependencies
├── Dockerfile                   # Container definition
├── docker-compose.yml           # Local Docker Compose setup
├── railway.json                 # Railway configuration
├── deploy-railway.sh            # Deployment automation script
├── env.template                 # Environment variable template
├── README.md                    # Main documentation
├── INTEGRATION.md              # This file
├── README-DOCKER.md            # Docker-specific docs (legacy)
└── temp.txt                    # Latest processed email (debug)
```

## Next Steps

1. **Deploy to Railway**: Run `./deploy-railway.sh`
2. **Connect Services**: Set `BACKEND_URL` to your backend service
3. **Test End-to-End**: Send a test email and verify it appears in frontend
4. **Monitor Logs**: Keep an eye on logs for first few emails
5. **Setup Alerts**: Configure Railway to notify you of errors

## Additional Features to Consider

- **Database**: Store processed message IDs in database (currently in-memory)
- **Metrics**: Add Prometheus/Grafana for monitoring
- **Email Replies**: Implement automatic reply functionality
- **Rate Limiting**: Add OpenAI rate limiting and retry logic
- **Webhooks**: Add webhook support for instant processing (vs. polling)
- **IMAP**: Support IMAP in addition to POP3
- **Attachment Handling**: Process email attachments (PDFs, Excel files)

## Support

For issues or questions:
- Check logs first: `railway logs`
- Review this documentation
- Check Railway status page
- Review OpenAI API status

## Summary

The email fetcher is now a production-ready microservice that:
- ✅ Monitors email inbox continuously
- ✅ Processes emails with AI automatically
- ✅ Integrates with backend API
- ✅ Handles errors gracefully
- ✅ Ready for Railway deployment
- ✅ Fully documented and maintainable

The Telegram component has been excluded as requested - it will be a separate parallel process when needed.
