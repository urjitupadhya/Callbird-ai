#!/bin/bash

echo "🎙️ Starting Voive Agent with New Voice Selection System"
echo "=========================================================="
echo ""

# Navigate to project directory
cd "/Users/urjitupadhyay/Desktop/Voive agent"

# Activate virtual environment
echo "📦 Activating virtual environment..."
source .venv/bin/activate

# Test voice configuration
echo ""
echo "🧪 Testing voice configuration..."
python3 test_voices.py

# Start the server
echo ""
echo "🚀 Starting Voive Agent server..."
echo ""
echo "Available pages:"
echo "  • Main page: http://localhost:8000"
echo "  • Voice selector: http://localhost:8000/voice-selector.html"
echo "  • Dashboard: http://localhost:8000/dashboard"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python3 api/app.py
