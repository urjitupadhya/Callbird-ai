#!/bin/bash
set -e

echo "🚀 Phase 1: AWS Infrastructure Setup"
echo "===================================="
echo ""

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI is not installed."
    echo "Install with: brew install awscli"
    exit 1
fi

# Check if AWS is configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS CLI is not configured."
    echo "Run: aws configure"
    echo "Enter your AWS Access Key ID, Secret Access Key, and region (us-east-1)"
    exit 1
fi

# Get AWS Account ID
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "✓ AWS Account ID: $AWS_ACCOUNT_ID"
echo ""

# Create .agents directory if it doesn't exist
mkdir -p .agents

# Step 1: Create IAM User
echo "📝 Step 1: Creating IAM user 'github-actions-voive'..."
if aws iam create-user --user-name github-actions-voive 2>/dev/null; then
    echo "✓ IAM user created successfully"
else
    echo "⚠ IAM user already exists (skipping)"
fi
echo ""

# Step 2: Create Access Keys
echo "🔑 Step 2: Creating access keys..."
if aws iam create-access-key --user-name github-actions-voive > .agents/aws-credentials.json 2>/dev/null; then
    echo "✓ Access keys created and saved to .agents/aws-credentials.json"
    chmod 600 .agents/aws-credentials.json
else
    echo "⚠ Access key already exists for this user"
    echo "⚠ If you need new keys, delete existing ones first:"
    echo "   aws iam list-access-keys --user-name github-actions-voive"
    echo "   aws iam delete-access-key --user-name github-actions-voive --access-key-id AKIA..."
fi
echo ""

# Step 3: Create and Attach Policy
echo "🔒 Step 3: Creating IAM policy 'GitHubActionsVoivePolicy'..."
if aws iam create-policy \
    --policy-name GitHubActionsVoivePolicy \
    --policy-document file://.agents/github-actions-policy.json \
    --description "Policy for GitHub Actions to manage Voive Agent infrastructure" 2>/dev/null; then
    echo "✓ IAM policy created successfully"
else
    echo "⚠ IAM policy already exists (skipping)"
fi

echo "🔗 Attaching policy to user..."
if aws iam attach-user-policy \
    --user-name github-actions-voive \
    --policy-arn "arn:aws:iam::${AWS_ACCOUNT_ID}:policy/GitHubActionsVoivePolicy" 2>/dev/null; then
    echo "✓ Policy attached successfully"
else
    echo "✓ Policy already attached"
fi
echo ""

# Step 4: Create S3 Bucket for Terraform State
echo "🪣 Step 4: Creating S3 bucket 'voive-terraform-state'..."
if aws s3api create-bucket --bucket voive-terraform-state --region us-east-1 2>/dev/null; then
    echo "✓ S3 bucket created"
else
    echo "⚠ S3 bucket already exists"
fi

echo "  Enabling versioning..."
aws s3api put-bucket-versioning --bucket voive-terraform-state --versioning-configuration Status=Enabled
echo "✓ Versioning enabled"

echo "  Enabling encryption..."
aws s3api put-bucket-encryption --bucket voive-terraform-state \
    --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
echo "✓ Encryption enabled"

echo "  Blocking public access..."
aws s3api put-public-access-block \
    --bucket voive-terraform-state \
    --public-access-block-configuration "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
echo "✓ Public access blocked"
echo ""

# Step 5: Create DynamoDB Table
echo "🔐 Step 5: Creating DynamoDB table 'voive-terraform-locks'..."
if aws dynamodb create-table \
    --table-name voive-terraform-locks \
    --attribute-definitions AttributeName=LockID,AttributeType=S \
    --key-schema AttributeName=LockID,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST \
    --region us-east-1 \
    --tags Key=Project,Value=VoiveAgent Key=Environment,Value=Production 2>/dev/null; then
    echo "✓ DynamoDB table created"
    echo "⏳ Waiting for table to become active..."
    aws dynamodb wait table-exists --table-name voive-terraform-locks
    echo "✓ Table is active"
else
    echo "⚠ DynamoDB table already exists"
fi
echo ""

# Step 6: Create ECR Repository
echo "🐳 Step 6: Creating ECR repository 'voive-agent'..."
if aws ecr create-repository \
    --repository-name voive-agent \
    --region us-east-1 \
    --image-scanning-configuration scanOnPush=true \
    --tags Key=Project,Value=VoiveAgent Key=Environment,Value=Production 2>/dev/null; then
    echo "✓ ECR repository created"
else
    echo "⚠ ECR repository already exists"
fi

echo "  Setting lifecycle policy..."
aws ecr put-lifecycle-policy \
    --repository-name voive-agent \
    --lifecycle-policy-text file://.agents/ecr-lifecycle-policy.json
echo "✓ Lifecycle policy applied (keeps last 10 images)"
echo ""

# Step 7: Create S3 Bucket for Backups
echo "🪣 Step 7: Creating S3 bucket 'voive-backups-prod'..."
if aws s3api create-bucket --bucket voive-backups-prod --region us-east-1 2>/dev/null; then
    echo "✓ S3 bucket created"
else
    echo "⚠ S3 bucket already exists"
fi

echo "  Enabling encryption..."
aws s3api put-bucket-encryption --bucket voive-backups-prod \
    --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
echo "✓ Encryption enabled"

echo "  Enabling versioning..."
aws s3api put-bucket-versioning --bucket voive-backups-prod --versioning-configuration Status=Enabled
echo "✓ Versioning enabled"
echo ""

# Verification
echo "========================================"
echo "✅ Phase 1 Setup Complete!"
echo "========================================"
echo ""
echo "📊 Created Resources:"
echo "  • IAM User: github-actions-voive"
echo "  • IAM Policy: GitHubActionsVoivePolicy"
echo "  • S3 Bucket: voive-terraform-state (versioned, encrypted)"
echo "  • S3 Bucket: voive-backups-prod (versioned, encrypted)"
echo "  • DynamoDB Table: voive-terraform-locks"
echo "  • ECR Repository: voive-agent (with lifecycle policy)"
echo ""

# Get ECR repository URI
ECR_URI=$(aws ecr describe-repositories --repository-names voive-agent --query 'repositories[0].repositoryUri' --output text)
echo "🐳 ECR Repository URI: $ECR_URI"
echo ""

echo "🔐 Credentials saved to: .agents/aws-credentials.json"
echo "   (This file is in .gitignore - DO NOT commit it)"
echo ""

# Display saved credentials info
if [ -f .agents/aws-credentials.json ]; then
    ACCESS_KEY_ID=$(jq -r '.AccessKey.AccessKeyId // .AccessKeyId' .agents/aws-credentials.json 2>/dev/null)
    if [ -n "$ACCESS_KEY_ID" ] && [ "$ACCESS_KEY_ID" != "null" ]; then
        echo "🔑 Access Key ID: $ACCESS_KEY_ID"
    fi
fi
echo ""

echo "📝 Next Steps:"
echo ""
echo "1. Configure GitHub Secrets"
echo "   Run these commands (requires GitHub CLI):"
echo ""
echo "   AWS_ACCESS_KEY_ID=\$(jq -r '.AccessKey.AccessKeyId // .AccessKeyId' .agents/aws-credentials.json)"
echo "   AWS_SECRET_ACCESS_KEY=\$(jq -r '.AccessKey.SecretAccessKey // .SecretAccessKey' .agents/aws-credentials.json)"
echo ""
echo "   gh secret set AWS_ACCESS_KEY_ID --body \"\$AWS_ACCESS_KEY_ID\""
echo "   gh secret set AWS_SECRET_ACCESS_KEY --body \"\$AWS_SECRET_ACCESS_KEY\""
echo "   gh secret set AWS_REGION --body \"us-east-1\""
echo "   gh secret set AWS_ACCOUNT_ID --body \"$AWS_ACCOUNT_ID\""
echo "   gh secret set ECR_REPOSITORY --body \"voive-agent\""
echo "   gh secret set S3_BACKUP_BUCKET --body \"voive-backups-prod\""
echo ""
echo "2. Initialize Terraform Backend"
echo "   cd terraform"
echo "   terraform init \\"
echo "     -backend-config=\"bucket=voive-terraform-state\" \\"
echo "     -backend-config=\"key=prod/terraform.tfstate\" \\"
echo "     -backend-config=\"region=us-east-1\" \\"
echo "     -backend-config=\"dynamodb_table=voive-terraform-locks\" \\"
echo "     -backend-config=\"encrypt=true\""
echo ""
echo "3. Apply Terraform Configuration"
echo "   terraform plan"
echo "   terraform apply"
echo ""
echo "📖 For detailed instructions, see:"
echo "   .agents/phase1-aws-setup.md"
echo "   .agents/QUICK_START.md"
echo ""
