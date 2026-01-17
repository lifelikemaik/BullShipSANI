#!/bin/bash

# Start FastAPI email monitor
echo "Starting FastAPI email monitor..."
uvicorn mainv3:app --host 0.0.0.0 --port 8000 &

# Start Telegram bot
echo "Starting Telegram bot..."
python telebot.py &

# Wait for both processes
wait
