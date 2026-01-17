#!/bin/bash

# Railway Deployment Script for Email Fetcher

echo "=========================================="
echo "Email Fetcher - Railway Deployment"
echo "=========================================="
echo ""

# Check if railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "❌ Railway CLI is not installed."
    echo "Install it with: npm install -g @railway/cli"
    exit 1
fi

echo "✓ Railway CLI found"
echo ""

# Check if user is logged in
if ! railway whoami &> /dev/null; then
    echo "🔐 Please login to Railway..."
    railway login
fi

echo "✓ Logged in to Railway"
echo ""

# Check if project is initialized
if ! railway status &> /dev/null; then
    echo "🚀 Initializing Railway project..."
    railway init
else
    echo "✓ Railway project already initialized"
fi

echo ""
echo "=========================================="
echo "Setting Environment Variables"
echo "=========================================="
echo ""

# Prompt for environment variables if .env exists
if [ -f .env ]; then
    echo "📋 Found .env file. Setting variables from it..."
    
    # Read and set variables from .env
    while IFS='=' read -r key value; do
        # Skip comments and empty lines
        if [[ ! "$key" =~ ^#.* ]] && [[ -n "$key" ]]; then
            # Remove any quotes from value
            value=$(echo "$value" | sed -e 's/^"//' -e 's/"$//')
            echo "Setting $key..."
            railway variables set "$key=$value"
        fi
    done < .env
else
    echo "⚠️  No .env file found."
    echo "Please set the following environment variables manually in Railway dashboard:"
    echo "  - EMAIL_USER"
    echo "  - EMAIL_PASS"
    echo "  - POP3_HOST"
    echo "  - POP3_PORT"
    echo "  - OPENAI_API_KEY"
    echo "  - BACKEND_URL"
    echo ""
    read -p "Press enter to continue..."
fi

echo ""
echo "=========================================="
echo "Deploying to Railway"
echo "=========================================="
echo ""

railway up

echo ""
echo "=========================================="
echo "✅ Deployment Complete!"
echo "=========================================="
echo ""
echo "View your deployment:"
echo "  railway open"
echo ""
echo "View logs:"
echo "  railway logs"
echo ""
