#!/bin/bash

# ============================================
# Google OAuth Setup Script for Voive Agent
# ============================================

set -e

echo "🔐 Google OAuth Setup for Voive Agent"
echo "========================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${RED}❌ Error: .env file not found${NC}"
    echo "Please run this script from the project root directory"
    exit 1
fi

echo -e "${BLUE}📋 Current Status Check${NC}"
echo "------------------------"

# Check if GOOGLE_CLIENT_ID is already set
if grep -q "^GOOGLE_CLIENT_ID=..*" .env; then
    CURRENT_CLIENT_ID=$(grep "^GOOGLE_CLIENT_ID=" .env | cut -d'=' -f2)
    echo -e "${GREEN}✓ GOOGLE_CLIENT_ID is already configured${NC}"
    echo "  Current value: ${CURRENT_CLIENT_ID:0:30}..."
    echo ""
    read -p "Do you want to update it? (y/N): " UPDATE_CHOICE
    if [[ ! $UPDATE_CHOICE =~ ^[Yy]$ ]]; then
        echo -e "${BLUE}Keeping existing configuration${NC}"
        exit 0
    fi
else
    echo -e "${YELLOW}⚠ GOOGLE_CLIENT_ID is not configured${NC}"
fi

echo ""
echo -e "${BLUE}🌐 Google Cloud Console Setup${NC}"
echo "-------------------------------"
echo ""
echo "Before proceeding, you need to:"
echo "1. Go to: https://console.cloud.google.com/"
echo "2. Create a project or select existing one"
echo "3. Enable 'Google Sign-In API'"
echo "4. Go to: APIs & Services → Credentials"
echo "5. Click '+ CREATE CREDENTIALS' → OAuth client ID"
echo "6. Application type: Web application"
echo "7. Add Authorized JavaScript origins:"
echo "   - http://localhost:3000"
echo "   - http://localhost:8000"
echo "8. Add Authorized redirect URIs:"
echo "   - http://localhost:3000"
echo "   - http://localhost:3000/login"
echo "9. Click 'Create' and copy the Client ID"
echo ""
echo -e "${YELLOW}Press Enter when you're ready to continue...${NC}"
read

echo ""
echo -e "${BLUE}📝 Enter Configuration${NC}"
echo "----------------------"
echo ""

# Get Google Client ID
read -p "Paste your Google Client ID: " GOOGLE_CLIENT_ID

if [ -z "$GOOGLE_CLIENT_ID" ]; then
    echo -e "${RED}❌ Error: Client ID cannot be empty${NC}"
    exit 1
fi

# Validate format (should end with .apps.googleusercontent.com)
if [[ ! $GOOGLE_CLIENT_ID =~ \.apps\.googleusercontent\.com$ ]]; then
    echo -e "${YELLOW}⚠ Warning: Client ID doesn't match expected format${NC}"
    echo "Expected format: XXXXXXXXXX-XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX.apps.googleusercontent.com"
    read -p "Continue anyway? (y/N): " CONTINUE
    if [[ ! $CONTINUE =~ ^[Yy]$ ]]; then
        echo "Cancelled"
        exit 1
    fi
fi

# Ask for environment
echo ""
echo "Select environment:"
echo "1) development (allows fallback auth for testing)"
echo "2) production (requires real Google tokens)"
read -p "Choice (1-2): " ENV_CHOICE

case $ENV_CHOICE in
    1)
        ENVIRONMENT="development"
        ;;
    2)
        ENVIRONMENT="production"
        ;;
    *)
        echo -e "${YELLOW}Invalid choice, defaulting to development${NC}"
        ENVIRONMENT="development"
        ;;
esac

echo ""
echo -e "${BLUE}💾 Updating Configuration${NC}"
echo "------------------------"

# Backup .env
cp .env .env.backup.$(date +%Y%m%d_%H%M%S)
echo -e "${GREEN}✓ Created backup of .env${NC}"

# Check if GOOGLE_CLIENT_ID line exists
if grep -q "^GOOGLE_CLIENT_ID=" .env; then
    # Update existing line
    sed -i.tmp "s|^GOOGLE_CLIENT_ID=.*|GOOGLE_CLIENT_ID=$GOOGLE_CLIENT_ID|" .env
    rm -f .env.tmp
    echo -e "${GREEN}✓ Updated GOOGLE_CLIENT_ID${NC}"
else
    # Add new line after GOOGLE OAUTH section
    if grep -q "# GOOGLE OAUTH CONFIGURATION" .env; then
        sed -i.tmp "/^GOOGLE_CLIENT_ID=/s|.*|GOOGLE_CLIENT_ID=$GOOGLE_CLIENT_ID|" .env
        rm -f .env.tmp
    else
        echo "" >> .env
        echo "GOOGLE_CLIENT_ID=$GOOGLE_CLIENT_ID" >> .env
    fi
    echo -e "${GREEN}✓ Added GOOGLE_CLIENT_ID${NC}"
fi

# Update or add ENVIRONMENT
if grep -q "^ENVIRONMENT=" .env; then
    sed -i.tmp "s|^ENVIRONMENT=.*|ENVIRONMENT=$ENVIRONMENT|" .env
    rm -f .env.tmp
    echo -e "${GREEN}✓ Updated ENVIRONMENT to $ENVIRONMENT${NC}"
else
    echo "ENVIRONMENT=$ENVIRONMENT" >> .env
    echo -e "${GREEN}✓ Added ENVIRONMENT=$ENVIRONMENT${NC}"
fi

# Update frontend .env.local if it exists
if [ -d "frontend" ]; then
    echo ""
    echo -e "${BLUE}🎨 Updating Frontend Configuration${NC}"
    echo "-----------------------------------"
    
    if [ -f "frontend/.env.local" ]; then
        if grep -q "^NEXT_PUBLIC_GOOGLE_CLIENT_ID=" frontend/.env.local; then
            sed -i.tmp "s|^NEXT_PUBLIC_GOOGLE_CLIENT_ID=.*|NEXT_PUBLIC_GOOGLE_CLIENT_ID=$GOOGLE_CLIENT_ID|" frontend/.env.local
            rm -f frontend/.env.local.tmp
            echo -e "${GREEN}✓ Updated frontend/.env.local${NC}"
        else
            echo "NEXT_PUBLIC_GOOGLE_CLIENT_ID=$GOOGLE_CLIENT_ID" >> frontend/.env.local
            echo -e "${GREEN}✓ Added to frontend/.env.local${NC}"
        fi
    else
        echo "NEXT_PUBLIC_GOOGLE_CLIENT_ID=$GOOGLE_CLIENT_ID" > frontend/.env.local
        echo -e "${GREEN}✓ Created frontend/.env.local${NC}"
    fi
fi

echo ""
echo -e "${GREEN}✅ Configuration Complete!${NC}"
echo "=========================="
echo ""
echo "Next steps:"
echo ""
echo "1. Restart your backend server:"
echo "   ${BLUE}source .venv/bin/activate${NC}"
echo "   ${BLUE}python -m uvicorn api.app:app --reload --port 8000${NC}"
echo ""
echo "2. If running frontend, restart it:"
echo "   ${BLUE}cd frontend && npm run dev${NC}"
echo ""
echo "3. Test Google Sign-In:"
echo "   ${BLUE}Open: http://localhost:3000/login${NC}"
echo "   ${BLUE}Click 'Sign in with Google'${NC}"
echo ""
echo "4. Check backend logs for:"
echo "   ${GREEN}✓ POST /api/v1/auth/google HTTP/1.1 200 OK${NC}"
echo ""
echo -e "${YELLOW}📚 For detailed setup instructions, see:${NC}"
echo "   docs/GOOGLE_OAUTH_SETUP.md"
echo ""
echo -e "${BLUE}🔒 Security Notes:${NC}"
echo "   - Your .env backup is saved in: .env.backup.*"
echo "   - Never commit .env to git (already in .gitignore)"
echo "   - Use different Client IDs for dev/staging/prod"
echo ""
