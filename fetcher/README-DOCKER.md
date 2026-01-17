# Docker Deployment Guide

## Quick Start

1. **Create `.env` file** (copy from `.env.example`):
```bash
cp .env.example .env
# Edit .env with your credentials
```

2. **Build and run with Docker Compose**:
```bash
docker-compose up -d
```

3. **View logs**:
```bash
docker-compose logs -f
```

4. **Stop services**:
```bash
docker-compose down
```

## Manual Docker Build

1. **Build the image**:
```bash
docker build -t agentoly .
```

2. **Run the container**:
```bash
docker run -d \
  --name agentoly \
  -p 8000:8000 \
  -v $(pwd)/temp.txt:/app/temp.txt \
  -v $(pwd)/data:/app/data \
  --env-file .env \
  agentoly
```

3. **View logs**:
```bash
docker logs -f agentoly
```

## Environment Variables

Create a `.env` file with:
- `EMAIL_USER` - Email username
- `EMAIL_PASS` - Email password
- `POP3_HOST` - POP3 server host
- `POP3_PORT` - POP3 server port (default: 995)
- `TELEGRAM_TOKEN` - Telegram bot token
- `TELEGRAM_CHAT_ID` - Telegram chat ID

## Services

- **FastAPI Email Monitor**: http://localhost:8000
- **Telegram Bot**: Running in background, polling for messages

## Volumes

- `./temp.txt` - Latest email content
- `./data` - Persistent data directory
