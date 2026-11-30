# 🏗️ Terraform Infrastructure as Code

## Step 3: Terraform Configuration - IN PROGRESS

### What This Creates

**Complete AWS infrastructure with one command:**

1. **VPC** - Multi-AZ network with public/private subnets
2. **RDS PostgreSQL** - Multi-AZ database with auto-scaling storage
3. **ElastiCache Redis** - High-availability cache cluster
4. **ECS Fargate** - Serverless container orchestration
5. **Application Load Balancer** - HTTPS with auto-scaling
6. **S3 Buckets** - Recordings and backups
7. **CloudWatch** - Logs and monitoring
8. **Security Groups** - Proper network segmentation

**Cost estimate:** ~$300-500/month for production setup

---

## Prerequisites

### 1. Install Terraform

```bash
# macOS
brew tap hashicorp/tap
brew install hashicorp/tap/terraform

# Verify
terraform --version  # Should be >= 1.6.0
```

### 2. Install AWS CLI

```bash
# macOS
brew install awscli

# Configure
aws configure
# Enter: Access Key ID, Secret Access Key, Region (us-east-1), Format (json)
```

### 3. Create AWS Account

If you don't have one: https://aws.amazon.com/free

---

## Quick Start

### Step 1: Configure Variables

```bash
cd terraform

# Copy example config
cp terraform.tfvars.example terraform.tfvars

# Edit with your values
nano terraform.tfvars
```

**Required changes in terraform.tfvars:**
- `rds_master_password` - Strong password (16+ chars)
- `redis_auth_token` - Secure token (32+ chars)
- `container_image` - Your ECR image URL
- `acm_certificate_arn` - SSL certificate ARN

### Step 2: Initialize Terraform

```bash
terraform init
```

This downloads AWS provider and modules.

### Step 3: Plan Infrastructure

```bash
terraform plan
```

Review what will be created. Should show ~50-60 resources.

### Step 4: Deploy

```bash
terraform apply
```

Type `yes` to confirm. Takes ~15-20 minutes.

**What happens:**
1. Creates VPC with 3 AZs (network foundation)
2. Launches RDS PostgreSQL (Multi-AZ, 100GB)
3. Creates Redis cluster (2 nodes with failover)
4. Sets up Load Balancer (HTTPS ready)
5. Deploys ECS cluster (serverless containers)
6. Creates S3 buckets (recordings, backups)
7. Configures security groups & monitoring

### Step 5: Get Outputs

```bash
terraform output
```

Shows:
- Load balancer DNS
- RDS endpoint
- Redis endpoint
- S3 bucket names
- Next steps

---

## Module Structure

```
terraform/
├── main.tf                    # Main configuration
├── variables.tf               # Input variables
├── terraform.tfvars.example   # Example values
├── terraform.tfvars           # Your values (gitignored)
├── outputs.tf                 # Output values
└── modules/
    ├── vpc/                   # Network module
    ├── rds/                   # PostgreSQL module
    ├── redis/                 # Redis module
    ├── ecs/                   # Container orchestration
    ├── alb/                   # Load balancer
    └── security/              # Security groups
```

---

## Cost Breakdown

### Production Setup (~$400/month)

| Service | Instance | Monthly Cost |
|---------|----------|--------------|
| RDS PostgreSQL | db.t3.medium Multi-AZ | ~$120 |
| ElastiCache Redis | cache.t3.medium × 2 | ~$90 |
| ECS Fargate | 2 tasks (1 vCPU, 2GB) | ~$60 |
| Application Load Balancer | Standard | ~$25 |
| NAT Gateways | 3 AZs | ~$100 |
| S3 Storage | 100GB | ~$5 |
| Data Transfer | Moderate | ~$20 |
| **Total** | | **~$420/month** |

### Development Setup (~$100/month)

Change in `terraform.tfvars`:
```hcl
rds_instance_class = "db.t3.micro"      # $30/month
redis_node_type    = "cache.t3.micro"   # $15/month
rds_multi_az       = false              # Save 50%
redis_num_nodes    = 1                  # Single node
```

---

## Scaling Configuration

### For 10-100 users (Current defaults)

```hcl
rds_instance_class = "db.t3.medium"
redis_node_type    = "cache.t3.medium"
ecs_desired_count  = 2
ecs_max_capacity   = 10
```

### For 100-1,000 users

```hcl
rds_instance_class = "db.r6g.large"     # 16GB RAM
redis_node_type    = "cache.r6g.large"  # 13GB cache
ecs_desired_count  = 4
ecs_max_capacity   = 20
```

### For 1,000-10,000 users

```hcl
rds_instance_class = "db.r6g.xlarge"    # 32GB RAM
redis_node_type    = "cache.r6g.xlarge" # 26GB cache
ecs_desired_count  = 10
ecs_max_capacity   = 50
rds_allocated_storage = 500             # 500GB storage
```

---

## High Availability Features

### Multi-AZ Deployment

✅ **RDS:** Automatic failover to standby instance  
✅ **Redis:** Automatic failover to replica  
✅ **ECS:** Tasks spread across 3 AZs  
✅ **ALB:** Health checks with auto-replacement  

### Auto-Scaling

**ECS Tasks:**
- Scale up at 70% CPU
- Scale down at < 30% CPU
- Min 2, Max 10 tasks

**RDS Storage:**
- Auto-scales from 100GB to 500GB
- No downtime

### Backup & Recovery

**RDS:**
- Automated daily backups
- 30-day retention
- Point-in-time recovery

**Redis:**
- Automatic snapshots
- Multi-node replication

---

## Security

### Network Security

```
Internet
    ↓
Application Load Balancer (Public)
    ↓
ECS Tasks (Private subnet)
    ↓
RDS + Redis (Private subnet)
```

- No direct internet access to databases
- All traffic through NAT gateways
- Security groups with least privilege

### Encryption

✅ **RDS:** Encryption at rest (AES-256)  
✅ **Redis:** Encryption in transit (TLS)  
✅ **S3:** Server-side encryption  
✅ **ALB:** HTTPS with ACM certificate  

### Secrets Management

Store sensitive data in AWS Secrets Manager:

```bash
# Store Gemini API key
aws secretsmanager create-secret \
  --name voive/gemini-api-key \
  --secret-string "AIzaSy..."

# Get ARN and add to terraform.tfvars
aws secretsmanager describe-secret --secret-id voive/gemini-api-key
```

---

## Monitoring

### CloudWatch Dashboards

Automatic dashboards for:
- ECS task metrics (CPU, memory)
- RDS performance (connections, latency)
- Redis hits/misses
- ALB request count

### Alarms

Set up alerts:

```bash
# High CPU alarm
aws cloudwatch put-metric-alarm \
  --alarm-name voive-high-cpu \
  --metric-name CPUUtilization \
  --threshold 80
```

---

## Maintenance

### Update Infrastructure

```bash
# 1. Edit terraform.tfvars
nano terraform.tfvars

# 2. Preview changes
terraform plan

# 3. Apply
terraform apply
```

### Scale Up/Down

```bash
# In terraform.tfvars, change:
ecs_desired_count = 5  # Increase from 2 to 5

terraform apply
```

### Backup Database

```bash
# Manual backup
aws rds create-db-snapshot \
  --db-instance-identifier voive-agent-prod \
  --db-snapshot-identifier manual-backup-2024-12-27
```

### Destroy Infrastructure

```bash
# ⚠️  WARNING: This deletes everything!
terraform destroy
```

---

## Troubleshooting

### "Error creating RDS instance"

**Check:** VPC and subnets created?
```bash
terraform state list | grep aws_vpc
```

### "Error: InvalidParameterValue"

**Fix:** RDS password must be 16+ characters
```bash
# Generate secure password
openssl rand -base64 24
```

### "Error: UnauthorizedOperation"

**Fix:** AWS credentials not configured
```bash
aws configure
aws sts get-caller-identity
```

### Stuck on "Still creating..."

**Normal:** RDS takes 10-15 minutes to create. Be patient.

---

## CI/CD Integration

### GitHub Actions

```yaml
# .github/workflows/terraform.yml
name: Terraform

on:
  push:
    branches: [main]
    paths: ['terraform/**']

jobs:
  terraform:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - uses: hashicorp/setup-terraform@v2
      
      - name: Terraform Init
        run: terraform init
        working-directory: ./terraform
      
      - name: Terraform Plan
        run: terraform plan
        working-directory: ./terraform
        env:
          AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
          AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
```

---

## Remote State (Recommended)

For team collaboration, store state in S3:

```bash
# 1. Create S3 bucket
aws s3 mb s3://voive-terraform-state

# 2. Enable versioning
aws s3api put-bucket-versioning \
  --bucket voive-terraform-state \
  --versioning-configuration Status=Enabled

# 3. Create DynamoDB table for locking
aws dynamodb create-table \
  --table-name voive-terraform-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST

# 4. Uncomment backend in main.tf
# 5. Run: terraform init -migrate-state
```

---

## Next Steps After Deployment

1. **Update DNS:**
   ```bash
   # Get ALB DNS from terraform output
   terraform output alb_dns_name
   
   # Create CNAME: app.yourdomain.com -> <alb-dns-name>
   ```

2. **Deploy Application:**
   ```bash
   # Build and push Docker image
   docker build -t voive-agent .
   docker tag voive-agent:latest <ecr-url>/voive-agent:latest
   docker push <ecr-url>/voive-agent:latest
   
   # Update ECS service
   aws ecs update-service \
     --cluster voive-agent-prod \
     --service voive-app \
     --force-new-deployment
   ```

3. **Verify Deployment:**
   ```bash
   curl https://app.yourdomain.com/health
   ```

---

## Status

✅ **Step 1:** PostgreSQL - Complete  
✅ **Step 2:** Redis - Complete  
🏗️  **Step 3:** Terraform - In Progress

**After completing Step 3, move to:**
- Step 4: Docker production build
- Step 5: CI/CD pipeline
- Step 6: Monitoring stack

---

## Support

**Documentation:**
- [Terraform AWS Provider](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [AWS ECS](https://docs.aws.amazon.com/ecs/)
- [AWS RDS](https://docs.aws.amazon.com/rds/)

**Cost Calculator:**
- https://calculator.aws/

---

**Status:** 🏗️  Step 3 In Progress - Terraform modules being created
