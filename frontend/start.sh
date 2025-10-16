#!/bin/bash

# Start script for frontend

echo "Starting 补打卡 Frontend..."

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "Dependencies not found. Installing..."
    npm install
fi

# Start the development server
echo "Starting Vite development server..."
npm run dev

