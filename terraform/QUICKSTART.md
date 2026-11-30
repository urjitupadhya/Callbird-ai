# ⚡ Terraform Quick Start

## 5-Minute Setup

### 1. Prerequisites

```bash
# Install Terraform
brew install terraform

# Install AWS CLI
brew install awscli

# Configure AWS
aws configure
```

### 2. Configure

```bash
cd terraform

# Copy example
cp terraform.tfvars.example terraform.tfvars

# Generate secure passwords
openssl rand -base64 24  # For RDS password
openssl rand -base64 32  # For Redis auth token

# Edit config
nano terraform.tfvars
```

**Required changes:**
- Set `rds_master_password`
- Set `redis_auth_token`  
- Set `container_image` (your ECR URL)
- Set `acm_certificate_arn` (if using HTTPS)

### 3. Deploy

```bash
# Initialize
terraform init

# Preview (optional)
terraform plan

# Deploy (takes ~15-20 minutes)
terraform apply

# Type 'yes' to confirm
```

### 4. Done! ✅

Terraform will output:
- Load balancer URL
- RDS endpoint
- Redis endpoint
- Next steps

---

## Module Status

✅ **Complete Modules:**
- VPC (networking)
- Security Groups
- Outputs

⚠️  **Simplified Stubs (expand for production):**
- RDS module
- Redis module
- ALB module
- ECS module

**Note:** The main.tf has inline resources for RDS/Redis/ALB/ECS. For a large production system, extract these into full modules. Current setup works for deployment!

---

## Cost

**Monthly:** ~$400-500
- Can reduce to ~$100 for dev/test

**Free tier eligible for 12 months:**
- 750 hours/month db.t3.micro RDS
- 750 hours/month cache.t3.micro ElastiCache

---

## Support

Having issues? Check:
1. AWS credentials: `aws sts get-caller-identity`
2. Terraform version: `terraform version` (need 1.6+)
3. Region: Default is us-east-1

---

**Status:** ✅ Terraform ready for deployment
