# GitHub Actions CI/CD Pipeline

## Overview

This project uses GitHub Actions for automated testing, infrastructure deployment, and production releases. The pipeline is designed for enterprise-grade reliability with comprehensive testing, security scanning, and automated deployments.

## Workflows

### 1. CI Pipeline (`ci.yml`)
**Trigger:** Every push and pull request
**Purpose:** Code quality, testing, and security validation

**What it does:**
- Runs pytest with PostgreSQL and Redis services
- Executes linting (ruff, black, mypy)
- Generates code coverage reports
- Performs security scanning (bandit, safety)
- Validates Docker builds
- Runs on Python 3.11 and 3.12

**Services:**
- PostgreSQL 15 (with pgvector extension)
- Redis 7

### 2. Terraform Pipeline (`terraform.yml`)
**Trigger:** 
- Pull requests modifying `terraform/**`
- Manual dispatch

**Purpose:** Infrastructure change validation and deployment

**What it does:**
- Validates Terraform syntax
- Runs `terraform plan` on PRs (posts plan as comment)
- Applies changes automatically on merges to `main`
- Manages AWS infrastructure (VPC, RDS, ElastiCache, ECS, ALB)

**Required Secrets:**
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`

### 3. Deployment Pipeline (`deploy.yml`)
**Trigger:**
- Push to `main` branch
- Manual dispatch with environment selection

**Purpose:** Automated application deployment to ECS

**What it does:**
- Builds optimized Docker image (multi-stage)
- Pushes to AWS ECR
- Updates ECS task definition
- Deploys to specified environment (dev/staging/prod)
- Automatic rollback on failure

**Required Secrets:**
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_REGION`
- `ECR_REPOSITORY`
- `ECS_CLUSTER`
- `ECS_SERVICE`
- `ECS_TASK_DEFINITION`

### 4. Release Pipeline (`release.yml`)
**Trigger:**
- Push of version tags (`v*.*.*`)
- Manual dispatch

**Purpose:** Create GitHub releases with changelog

**What it does:**
- Builds and tags Docker images with version
- Pushes release images to ECR
- Generates automated changelog
- Creates GitHub release with artifacts
- Notifies team (optional Slack integration)

### 5. Scheduled Maintenance (`scheduled.yml`)
**Trigger:**
- Daily at 2 AM UTC (cron)
- Manual dispatch

**Purpose:** Automated maintenance and monitoring

**What it does:**
- Runs daily security scans
- Cleans up old ECR images (keeps last 10)
- Performs database backups to S3
- Checks system health endpoints
- Monitors for outdated dependencies

**Required Secrets:**
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `S3_BACKUP_BUCKET`
- `HEALTH_CHECK_URL`

## Setup Instructions

### Step 1: Configure GitHub Secrets

Navigate to: **Settings → Secrets and variables → Actions → New repository secret**

#### Required for All Workflows:
```
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
```

#### Required for Deployment:
```
ECR_REPOSITORY=voive-agent
ECS_CLUSTER=voive-production
ECS_SERVICE=voive-agent-service
ECS_TASK_DEFINITION=voive-agent-task
```

#### Required for Maintenance:
```
S3_BACKUP_BUCKET=voive-backups-prod
HEALTH_CHECK_URL=https://api.voive.com/health
```

#### Optional (for notifications):
```
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
```

### Step 2: Configure GitHub Variables

Navigate to: **Settings → Secrets and variables → Actions → Variables**

```
ENVIRONMENT=production
DOCKER_IMAGE_TAG=latest
TERRAFORM_VERSION=1.6.0
```

### Step 3: Set Up AWS IAM User

Create an IAM user with the following policies:

**Terraform Access:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:*",
        "rds:*",
        "elasticache:*",
        "ecs:*",
        "ecr:*",
        "elasticloadbalancing:*",
        "s3:*",
        "logs:*",
        "iam:*"
      ],
      "Resource": "*"
    }
  ]
}
```

**ECR Push/Pull:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage",
        "ecr:PutImage",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload"
      ],
      "Resource": "*"
    }
  ]
}
```

**ECS Deployment:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ecs:UpdateService",
        "ecs:DescribeServices",
        "ecs:DescribeTaskDefinition",
        "ecs:RegisterTaskDefinition",
        "iam:PassRole"
      ],
      "Resource": "*"
    }
  ]
}
```

### Step 4: Initialize Terraform Backend

Before running Terraform workflows, create the S3 backend:

```bash
# Create S3 bucket for Terraform state
aws s3api create-bucket \
  --bucket voive-terraform-state \
  --region us-east-1

# Enable versioning
aws s3api put-bucket-versioning \
  --bucket voive-terraform-state \
  --versioning-configuration Status=Enabled

# Enable encryption
aws s3api put-bucket-encryption \
  --bucket voive-terraform-state \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'

# Create DynamoDB table for state locking
aws dynamodb create-table \
  --table-name voive-terraform-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region us-east-1
```

### Step 5: Create ECR Repository

```bash
# Create repository
aws ecr create-repository \
  --repository-name voive-agent \
  --region us-east-1

# Set lifecycle policy to cleanup old images
aws ecr put-lifecycle-policy \
  --repository-name voive-agent \
  --lifecycle-policy-text '{
    "rules": [{
      "rulePriority": 1,
      "description": "Keep last 10 images",
      "selection": {
        "tagStatus": "any",
        "countType": "imageCountMoreThan",
        "countNumber": 10
      },
      "action": {
        "type": "expire"
      }
    }]
  }'
```

### Step 6: Verify Setup

#### Test CI Pipeline:
```bash
# Push a small change to trigger CI
git add .
git commit -m "test: trigger CI pipeline"
git push origin feature-branch
```

#### Test Terraform Pipeline:
```bash
# Modify Terraform and create PR
git checkout -b terraform-test
echo "# test" >> terraform/main.tf
git add terraform/main.tf
git commit -m "test: terraform pipeline"
git push origin terraform-test
# Create PR on GitHub - check for plan comment
```

#### Test Deployment:
```bash
# Merge to main to trigger deployment
git checkout main
git merge feature-branch
git push origin main
# Monitor Actions tab
```

#### Test Release:
```bash
# Create and push a version tag
git tag v1.0.0
git push origin v1.0.0
# Check Releases page
```

#### Trigger Manual Maintenance:
Navigate to: **Actions → Scheduled Maintenance → Run workflow**

## Workflow Dependencies

```
┌─────────────────────────────────────────────────────┐
│                   Code Push / PR                     │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
           ┌──────────────────────┐
           │   CI Pipeline (ci.yml) │
           │  - Tests              │
           │  - Linting            │
           │  - Security Scans     │
           └──────────┬────────────┘
                      │ (on success)
                      ▼
        ┌─────────────────────────────┐
        │  PR Approved & Merged        │
        └─────────┬───────────────────┘
                  │
         ┌────────┴────────┐
         ▼                 ▼
┌─────────────────┐  ┌──────────────────────┐
│ Terraform Apply │  │ Deploy to ECS         │
│ (terraform.yml) │  │ (deploy.yml)          │
└─────────────────┘  └──────────────────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │ Create Release   │
                     │ (release.yml)    │
                     │ - Tag: v1.0.0    │
                     └─────────────────┘
                              │
                              ▼
                   ┌────────────────────────┐
                   │  Daily Maintenance      │
                   │  (scheduled.yml)        │
                   │  - Security Scans       │
                   │  - Cleanup              │
                   │  - Backups              │
                   └────────────────────────┘
```

## Monitoring Workflow Runs

### GitHub Actions Dashboard
Navigate to: **Actions** tab to see all workflow runs

### Key Metrics to Monitor:
- ✅ CI Pipeline success rate (target: >95%)
- ⏱️ Deployment time (target: <10 minutes)
- 🔄 Rollback frequency (target: <5%)
- 🔒 Security scan findings (target: 0 critical)

### Notifications

**Email Notifications:**
- Automatically sent on workflow failures
- Configure in: **Settings → Notifications**

**Slack Integration (Optional):**
Add webhook URL to secrets and uncomment Slack steps in workflows

**Status Badges:**
Add to README.md:
```markdown
![CI](https://github.com/YOUR_ORG/voive-agent/actions/workflows/ci.yml/badge.svg)
![Deploy](https://github.com/YOUR_ORG/voive-agent/actions/workflows/deploy.yml/badge.svg)
```

## Troubleshooting

### CI Pipeline Fails
**Problem:** Tests fail in GitHub but pass locally
**Solution:** 
- Check PostgreSQL/Redis service logs
- Verify environment variables in workflow
- Ensure database migrations run before tests

### Terraform Pipeline Fails
**Problem:** "Error acquiring state lock"
**Solution:**
```bash
# Release stuck lock
aws dynamodb delete-item \
  --table-name voive-terraform-locks \
  --key '{"LockID":{"S":"voive-terraform-state/terraform.tfstate-md5"}}'
```

### Deployment Fails
**Problem:** ECS service won't stabilize
**Solution:**
- Check ECS task logs: `aws ecs describe-tasks`
- Verify task definition has correct environment variables
- Check ALB target group health checks
- Review CloudWatch logs

### ECR Push Fails
**Problem:** "denied: requested access to the resource is denied"
**Solution:**
```bash
# Re-authenticate with ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com
```

## Security Best Practices

### Secrets Management
- ✅ Never commit secrets to repository
- ✅ Rotate AWS credentials every 90 days
- ✅ Use separate AWS accounts for dev/prod
- ✅ Enable AWS CloudTrail for audit logs
- ✅ Review GitHub Actions logs (secrets are masked)

### Access Control
- ✅ Limit who can approve deployments
- ✅ Require PR reviews before merging
- ✅ Enable branch protection for `main`
- ✅ Use separate IAM roles per environment

### Audit
- ✅ Review workflow run history monthly
- ✅ Monitor failed authentication attempts
- ✅ Check security scan results
- ✅ Audit AWS IAM access logs

## Cost Optimization

**GitHub Actions Minutes:**
- Private repos: 2,000 minutes/month free (Team plan)
- Estimated usage: ~300 minutes/month
- Cost: Included in Team plan ($4/user/month)

**AWS Resources (from workflows):**
- ECR storage: ~$0.10/GB/month (~2GB = $0.20)
- S3 backups: ~$0.023/GB/month (~100GB = $2.30)
- Data transfer: ~$0.09/GB (minimal)
- **Total CI/CD costs: ~$10/month**

## Next Steps

After setup:
1. ✅ Configure all GitHub secrets
2. ✅ Create AWS IAM user with policies
3. ✅ Initialize Terraform backend (S3 + DynamoDB)
4. ✅ Create ECR repository
5. ✅ Test all 5 workflows
6. ⬜ Set up monitoring dashboards
7. ⬜ Configure alerting (Slack/PagerDuty)
8. ⬜ Document runbooks for incidents

## Support

For issues or questions:
1. Check workflow logs in Actions tab
2. Review troubleshooting section above
3. Check AWS CloudWatch logs
4. Contact DevOps team

---

**Last Updated:** 2024-01-18  
**Maintained By:** DevOps Team
