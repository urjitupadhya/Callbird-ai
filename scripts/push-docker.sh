#!/bin/bash
#============================================================================
# DOCKER PUSH SCRIPT - AWS ECR
# Pushes image to Amazon Elastic Container Registry
#============================================================================

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Configuration
AWS_REGION="${AWS_REGION:-us-east-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID}"
IMAGE_NAME="${IMAGE_NAME:-voive-agent}"
IMAGE_TAG="${IMAGE_TAG:-latest}"

if [ -z "$AWS_ACCOUNT_ID" ]; then
  echo "Error: AWS_ACCOUNT_ID not set"
  echo "Export it: export AWS_ACCOUNT_ID=123456789012"
  exit 1
fi

ECR_REPO="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$IMAGE_NAME"

echo -e "${GREEN}════════════════════════════════════════${NC}"
echo -e "${GREEN}  PUSH TO AWS ECR${NC}"
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo ""
echo "Repository: $ECR_REPO"
echo "Tag: $IMAGE_TAG"
echo ""

# Login to ECR
echo -e "${YELLOW}→ Logging into AWS ECR...${NC}"
aws ecr get-login-password --region "$AWS_REGION" | \
  docker login --username AWS --password-stdin "$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"

# Create repository if it doesn't exist
echo -e "${YELLOW}→ Creating ECR repository (if needed)...${NC}"
aws ecr create-repository --repository-name "$IMAGE_NAME" --region "$AWS_REGION" 2>/dev/null || true

# Tag image
echo -e "${YELLOW}→ Tagging image...${NC}"
docker tag "$IMAGE_NAME:$IMAGE_TAG" "$ECR_REPO:$IMAGE_TAG"
docker tag "$IMAGE_NAME:$IMAGE_TAG" "$ECR_REPO:latest"

# Push image
echo -e "${YELLOW}→ Pushing image...${NC}"
docker push "$ECR_REPO:$IMAGE_TAG"
docker push "$ECR_REPO:latest"

echo ""
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo -e "${GREEN}  PUSH SUCCESSFUL${NC}"
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo ""
echo "Image URI: $ECR_REPO:$IMAGE_TAG"
echo ""
echo "Update terraform.tfvars with:"
echo "  container_image = \"$ECR_REPO:$IMAGE_TAG\""
echo ""
