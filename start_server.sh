#!/bin/bash
# Voive Agent - Production Server Startup Script

set -e  # Exit on error

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 Starting Voive Agent Enterprise Edition"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "   Please create it first: python3 -m venv .venv"
    exit 1
fi

# Activate virtual environment
echo "📦 Activating virtual environment..."
source .venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "   Creating template .env file..."
    cat > .env << EOF
# Voive Agent Environment Variables

# Gemini API (Required)
GEMINI_API_KEY=AIzaSy...

# Sarvam AI (Required for Hindi)
SARVAM_API_KEY=...

# Optional Fallbacks
DEEPGRAM_API_KEY=...
ELEVENLABS_API_KEY=...

# Server Configuration
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=info
EOF
    echo "   ✅ Template .env created. Please add your API keys!"
    echo ""
fi

# Install/update dependencies
echo "📥 Checking dependencies..."
pip install -q -r requirements_production.txt

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Environment Ready"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📊 Features:"
echo "   ✅ Voice AI (Real-time WebSocket streaming)"
echo "   ✅ Multilingual (Hindi, Hinglish, English, German)"
echo "   ✅ Dashboard (http://localhost:8000/dashboard)"
echo "   ✅ API Documentation (http://localhost:8000/docs)"
echo ""
echo "🌐 Server will start on: http://localhost:8000"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Start the server
python api/app.py
