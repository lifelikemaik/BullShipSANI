# Email Fetcher & Processor

Automated email monitoring service that:
1. Monitors a POP3 email inbox for new shipping quote requests
2. Processes emails using OpenAI to extract structured shipment data
3. Sends parsed ShipmentRequest objects to the backend API

## Architecture

```
Email Server (POP3) 
    ↓
Email Monitor (main.py)
    ↓
AI Processor (email_to_shipmentrequest.py) 
    ↓
Backend API (quote-requests endpoint)
```

## Features

- **POP3 Email Monitoring**: Continuously polls email server for new messages
- **AI-Powered Parsing**: Uses OpenAI GPT-4 to extract shipping details from natural language emails
- **Automatic Processing**: Converts emails to structured `ShipmentRequest` objects
- **Backend Integration**: Automatically submits processed requests to the backend API
- **Non-destructive**: Keeps emails on server (doesn't delete them)
- **Robust Error Handling**: Continues running even if individual emails fail to process

## Environment Variables

Required environment variables (see `env.template`):

```bash
# Email Configuration
EMAIL_USER=shipping@example.com
EMAIL_PASS=your_password
POP3_HOST=mail.example.com
POP3_PORT=995

# OpenAI Configuration
OPENAI_API_KEY=sk-proj-...

# Backend Configuration
BACKEND_URL=http://backend:8000
```

## Local Development

### Prerequisites
- Python 3.12+
- Access to a POP3 email server
- OpenAI API key

### Setup

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Configure environment**:
```bash
cp env.template .env
# Edit .env with your credentials
```

3. **Run the service**:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

The service will start monitoring the email inbox and processing new messages automatically.

## Docker Deployment

### Build the image
```bash
docker build -t email-fetcher .
```

### Run the container
```bash
docker run -d \
  --name email-fetcher \
  -p 8000:8000 \
  --env-file .env \
  email-fetcher
```

### View logs
```bash
docker logs -f email-fetcher
```

## Railway Deployment

### Deploy via Railway CLI

1. **Install Railway CLI**:
```bash
npm install -g @railway/cli
```

2. **Login to Railway**:
```bash
railway login
```

3. **Initialize project** (in the fetcher directory):
```bash
railway init
```

4. **Set environment variables**:
```bash
railway variables set EMAIL_USER=shipping@example.com
railway variables set EMAIL_PASS=your_password
railway variables set POP3_HOST=mail.example.com
railway variables set POP3_PORT=995
railway variables set OPENAI_API_KEY=sk-proj-...
railway variables set BACKEND_URL=https://your-backend.railway.app
```

5. **Deploy**:
```bash
railway up
```

### Deploy via Railway Dashboard

1. Go to [Railway](https://railway.app) and create a new project
2. Choose "Deploy from GitHub repo" or "Empty Project"
3. Connect your repository or use Docker Image deployment
4. Set the environment variables in the Railway dashboard
5. Railway will automatically detect the `Dockerfile` and `railway.json`
6. Deploy!

### Connecting to Backend

Make sure to set `BACKEND_URL` to point to your backend service:
- If deployed in the same Railway project: `http://backend:8000` (internal networking)
- If backend is in a different project: `https://your-backend-domain.railway.app`

## API Endpoints

- `GET /` - Health check endpoint, returns monitoring status

## How It Works

### Email Processing Pipeline

1. **Email Detection**: Service polls POP3 server every 5 seconds
2. **New Email Found**: When a new message is detected:
   - Retrieves raw email content
   - Saves to `temp.txt` for debugging
3. **AI Processing**: 
   - Parses email headers (From, To, Subject)
   - Extracts email body (handles multipart MIME)
   - Sends to OpenAI with structured prompt
   - Receives structured JSON response
4. **Validation**: Converts OpenAI response to `ShipmentRequest` Pydantic model
5. **Backend Submission**: POSTs the ShipmentRequest to backend API
6. **Tracking**: Marks message as processed (keeps on server for replies)

### Email Format Handling

The processor handles various email formats:
- Plain text emails
- HTML emails (extracts text/plain part)
- Multipart MIME messages
- Various character encodings

### AI Extraction

The OpenAI prompt instructs the model to extract:
- Shipping routes (origin → destination)
- Freight mode (sea, air, or unknown)
- Container details (size, quantity)
- Cargo details (weight, volume, commodity)
- Email metadata (sender, recipient, subject)

## Troubleshooting

### Email not being processed
- Check POP3 credentials in environment variables
- Verify POP3 server is accessible
- Check logs for connection errors

### AI processing fails
- Verify `OPENAI_API_KEY` is valid
- Check OpenAI API quota/credits
- Review `temp.txt` to see raw email content

### Backend submission fails
- Verify `BACKEND_URL` is correct
- Check backend is running and accessible
- Review backend logs for API errors
- Ensure ShipmentRequest format matches backend expectations

### Debugging
- Check `temp.txt` for the last processed email
- View container/service logs for detailed error messages
- Test individual components separately

## Files

- `main.py` - FastAPI app with email monitoring loop
- `email_to_shipmentrequest.py` - OpenAI integration and email parsing
- `models.py` - Pydantic data models (ShipmentRequest, Route, etc.)
- `Dockerfile` - Container image definition
- `railway.json` - Railway deployment configuration
- `requirements.txt` - Python dependencies
- `env.template` - Environment variable template

## Development Notes

- Emails are kept on the server (not deleted) to allow for manual replies
- Uses POP3 instead of IMAP for simplicity
- Processes emails sequentially (not in parallel)
- Tracks processed message IDs in memory (resets on restart)
- For production, consider adding persistent storage for processed message IDs

## Future Enhancements

- [ ] Persistent tracking of processed emails (database/redis)
- [ ] Support for IMAP protocol
- [ ] Webhook support (push instead of poll)
- [ ] Email reply functionality
- [ ] Batch processing for multiple emails
- [ ] Metrics and monitoring integration
- [ ] Rate limiting and retry logic
