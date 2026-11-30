#!/bin/bash
#============================================================================
# DOCKER BUILD SCRIPT - PRODUCTION
# Builds and tags Docker image for deployment
#============================================================================

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
IMAGE_NAME="${IMAGE_NAME:-voive-agent}"
IMAGE_TAG="${IMAGE_TAG:-latest}"
BUILD_DATE=$(date -u +'%Y-%m-%dT%H:%M:%SZ')
GIT_COMMIT=$(git rev-parse --short HEAD 2>/dev/null || echo "unknown")

echo -e "${GREEN}════════════════════════════════════════${NC}"
echo -e "${GREEN}  VOIVE AGENT - DOCKER BUILD${NC}"
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo ""
echo "Image: $IMAGE_NAME:$IMAGE_TAG"
echo "Date: $BUILD_DATE"
echo "Commit: $GIT_COMMIT"
echo ""

# Build image
echo -e "${YELLOW}→ Building Docker image...${NC}"
docker build \
  --build-arg BUILD_DATE="$BUILD_DATE" \
  --build-arg GIT_COMMIT="$GIT_COMMIT" \
  --tag "$IMAGE_NAME:$IMAGE_TAG" \
  --tag "$IMAGE_NAME:$GIT_COMMIT" \
  .

echo -e "${GREEN}✓ Build complete!${NC}"
echo ""

# Show image info
echo -e "${YELLOW}→ Image details:${NC}"
docker images "$IMAGE_NAME" | head -2

echo ""
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo -e "${GREEN}  BUILD SUCCESSFUL${NC}"
echo -e "${GREEN}══════════════════════════════���═════════${NC}"
echo ""
echo "Next steps:"
echo "  1. Test: docker run -p 8000:8000 $IMAGE_NAME:$IMAGE_TAG"
echo "  2. Push: docker push $IMAGE_NAME:$IMAGE_TAG"
echo ""
