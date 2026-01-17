# Environment Setup Guide

## Quick Start

### 1. Create Your Environment File

Create a `.env` file in the root directory with your actual credentials:

```bash
# Backend Configuration
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your-secure-password-here
RECEIVE_QUOTE_API_KEY=your-backend-api-key-here
RESEND_API_KEY=your-resend-api-key-here
RESEND_FROM_EMAIL="BullShip Quotes <your-email@yourdomain.com>"

# Email Fetcher Configuration (in fetcher/.env)
EMAIL_USER=your-email@example.com
EMAIL_PASS=your-email-password
POP3_HOST=your-pop3-server.com
POP3_PORT=995
OPENAI_API_KEY=your-openai-api-key-here
BACKEND_URL=http://localhost:8000
BACKEND_API_KEY=your-backend-api-key-here

# Optional: Telegram Bot
TELEGRAM_TOKEN=your-telegram-bot-token
TELEGRAM_CHAT_ID=your-chat-id

# Optional: ElevenLabs
ELEVENLABS_API_KEY=your-elevenlabs-api-key
ELEVENLABS_AGENT_ID=your-agent-id
ELEVENLABS_PHONE_ID=your-phone-id
```

### 2. Make Sure .env is in .gitignore

Your `.gitignore` should include:
```
.env
.env.*
!.env.example
*.env
```

### 3. Get Your API Keys

- **OpenAI**: https://platform.openai.com/api-keys
- **Resend**: https://resend.com/api-keys  
- **ElevenLabs**: https://elevenlabs.io/app/conversational-ai
- **Telegram Bot**: https://t.me/BotFather

### 4. Test Locally

```bash
# Backend
cd backend
uvicorn app.main:app --reload

# Fetcher
cd fetcher
uvicorn main:app --reload
```

### 5. Deploy to Production

Set environment variables in your deployment platform (Railway, Heroku, etc.)

**NEVER commit .env files to git!**
