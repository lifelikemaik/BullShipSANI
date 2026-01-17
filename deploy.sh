#!/bin/bash
set -e

cd "$(dirname "$0")"

echo "Deploying backend..."
cd backend && railway up -s backend . --path-as-root --detach

echo "Deploying frontend..."
cd ../frontend && railway up -s frontend . --path-as-root --no-gitignore --detach

echo "Done! Check status with: railway service status"
