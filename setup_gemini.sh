#!/bin/bash
# Setup script for Gemini API integration

echo "🚀 Setting up Gemini API for Voive Agent"
echo "========================================"

# Activate virtual environment
source .venv/bin/activate

# Install Gemini package
echo "📦 Installing langchain-google-genai..."
pip install langchain-google-genai

# Check if API key is set
if [ -z "$GEMINI_API_KEY" ] && [ -z "$GOOGLE_API_KEY" ]; then
    echo ""
    echo "⚠️  API KEY NOT FOUND"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "Please set your Gemini API key:"
    echo ""
    echo "  export GEMINI_API_KEY='your-api-key-here'"
    echo ""
    echo "Or add to ~/.zshrc or ~/.bashrc:"
    echo ""
    echo "  echo 'export GEMINI_API_KEY=\"your-key\"' >> ~/.zshrc"
    echo "  source ~/.zshrc"
    echo ""
    echo "Get your free API key from:"
    echo "  https://makersuite.google.com/app/apikey"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
else
    echo "✅ API key found!"
    
    # Test the installation
    echo ""
    echo "🧪 Testing Gemini API..."
    python3 << 'PYTHON'
from core.llm import get_llm

try:
    llm = get_llm("gemini")
    response = llm.invoke("Say hello in Hindi")
    print(f"✅ Gemini API working!")
    print(f"📝 Response: {response.content}")
except Exception as e:
    print(f"❌ Error: {e}")
PYTHON
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Set your API key if you haven't already"
echo "  2. Test with: python test_gemini.py"
echo "  3. Run eval with: python run_eval.py"
