#============================================================================
# VOIVE AGENT - TERRAFORM CONFIGURATION
# Production AWS Infrastructure
#============================================================================

terraform {
  required_version = ">= 1.6.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  
  # Remote state storage (uncomment for production)
  # backend "s3" {
  #   bucket         = "voive-terraform-state"
  #   key            = "prod/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "voive-terraform-locks"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "voive-agent"
      Environment = var.environment
      ManagedBy   = "terraform"
      Owner       = var.owner
    }
  }
}

#============================================================================
# LOCALS
#============================================================================

locals {
  name_prefix = "${var.project_name}-${var.environment}"
  
  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

#============================================================================
# DATA SOURCES
#============================================================================

data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_caller_identity" "current" {}

#============================================================================
# VPC MODULE
#============================================================================

module "vpc" {
  source = "./modules/vpc"
  
  name_prefix         = local.name_prefix
  vpc_cidr            = var.vpc_cidr
  availability_zones  = slice(data.aws_availability_zones.available.names, 0, 3)
  
  tags = local.common_tags
}

#============================================================================
# SECURITY GROUPS
#============================================================================

module "security_groups" {
  source = "./modules/security"
  
  name_prefix = local.name_prefix
  vpc_id      = module.vpc.vpc_id
  
  tags = local.common_tags
}

#============================================================================
# RDS POSTGRESQL
#============================================================================

module "rds" {
  source = "./modules/rds"
  
  name_prefix         = local.name_prefix
  vpc_id              = module.vpc.vpc_id
  subnet_ids          = module.vpc.private_subnet_ids
  security_group_ids  = [module.security_groups.rds_sg_id]
  
  # Database configuration
  instance_class      = var.rds_instance_class
  allocated_storage   = var.rds_allocated_storage
  max_allocated_storage = var.rds_max_allocated_storage
  
  # High availability
  multi_az            = var.rds_multi_az
  
  # Backup
  backup_retention_period = var.rds_backup_retention_days
  backup_window      = "03:00-04:00"
  maintenance_window = "mon:04:00-mon:05:00"
  
  # Credentials
  master_username = var.rds_master_username
  master_password = var.rds_master_password
  
  tags = local.common_tags
}

#============================================================================
# ELASTICACHE REDIS
#============================================================================

module "redis" {
  source = "./modules/redis"
  
  name_prefix         = local.name_prefix
  vpc_id              = module.vpc.vpc_id
  subnet_ids          = module.vpc.private_subnet_ids
  security_group_ids  = [module.security_groups.redis_sg_id]
  
  # Redis configuration
  node_type           = var.redis_node_type
  num_cache_nodes     = var.redis_num_nodes
  
  # High availability
  automatic_failover_enabled = var.redis_automatic_failover
  
  # Auth
  auth_token          = var.redis_auth_token
  
  tags = local.common_tags
}

#============================================================================
# APPLICATION LOAD BALANCER
#============================================================================

module "alb" {
  source = "./modules/alb"
  
  name_prefix         = local.name_prefix
  vpc_id              = module.vpc.vpc_id
  public_subnet_ids   = module.vpc.public_subnet_ids
  security_group_ids  = [module.security_groups.alb_sg_id]
  
  # SSL certificate
  certificate_arn     = var.acm_certificate_arn
  
  # Health check
  health_check_path   = "/health"
  health_check_interval = 30
  
  tags = local.common_tags
}

#============================================================================
# ECS CLUSTER
#============================================================================

module "ecs" {
  source = "./modules/ecs"
  
  name_prefix         = local.name_prefix
  vpc_id              = module.vpc.vpc_id
  private_subnet_ids  = module.vpc.private_subnet_ids
  security_group_ids  = [module.security_groups.ecs_sg_id]
  
  # Container configuration
  container_image     = var.container_image
  container_port      = var.container_port
  
  # Task resources
  task_cpu            = var.ecs_task_cpu
  task_memory         = var.ecs_task_memory
  
  # Autoscaling
  desired_count       = var.ecs_desired_count
  min_capacity        = var.ecs_min_capacity
  max_capacity        = var.ecs_max_capacity
  
  # Load balancer
  target_group_arn    = module.alb.target_group_arn
  
  # Environment variables
  environment_variables = {
    DATABASE_URL = "postgresql://${var.rds_master_username}:${var.rds_master_password}@${module.rds.endpoint}/${var.rds_database_name}"
    REDIS_URL    = "redis://${module.redis.primary_endpoint}"
    REDIS_PASSWORD = var.redis_auth_token
    ENVIRONMENT  = var.environment
  }
  
  # Secrets (from AWS Secrets Manager)
  secrets = var.ecs_secrets
  
  tags = local.common_tags
}

#============================================================================
# S3 BUCKETS
#============================================================================

# Recordings bucket
resource "aws_s3_bucket" "recordings" {
  bucket = "${local.name_prefix}-recordings"
  
  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-recordings"
  })
}

resource "aws_s3_bucket_versioning" "recordings" {
  bucket = aws_s3_bucket.recordings.id
  
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "recordings" {
  bucket = aws_s3_bucket.recordings.id
  
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "recordings" {
  bucket = aws_s3_bucket.recordings.id
  
  rule {
    id     = "archive-old-recordings"
    status = "Enabled"
    
    transition {
      days          = 90
      storage_class = "GLACIER"
    }
    
    expiration {
      days = 365  # Delete after 1 year
    }
  }
}

# Backups bucket
resource "aws_s3_bucket" "backups" {
  bucket = "${local.name_prefix}-backups"
  
  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-backups"
  })
}

resource "aws_s3_bucket_versioning" "backups" {
  bucket = aws_s3_bucket.backups.id
  
  versioning_configuration {
    status = "Enabled"
  }
}

#============================================================================
# CLOUDWATCH LOG GROUPS
#============================================================================

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${local.name_prefix}"
  retention_in_days = 30
  
  tags = local.common_tags
}

resource "aws_cloudwatch_log_group" "rds" {
  name              = "/rds/${local.name_prefix}"
  retention_in_days = 30
  
  tags = local.common_tags
}

#============================================================================
# OUTPUTS
#============================================================================

output "vpc_id" {
  description = "VPC ID"
  value       = module.vpc.vpc_id
}

output "rds_endpoint" {
  description = "RDS endpoint"
  value       = module.rds.endpoint
  sensitive   = true
}

output "redis_endpoint" {
  description = "Redis primary endpoint"
  value       = module.redis.primary_endpoint
  sensitive   = true
}

output "alb_dns_name" {
  description = "Load balancer DNS name"
  value       = module.alb.dns_name
}

output "alb_zone_id" {
  description = "Load balancer zone ID"
  value       = module.alb.zone_id
}

output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = module.ecs.cluster_name
}

output "s3_recordings_bucket" {
  description = "S3 recordings bucket name"
  value       = aws_s3_bucket.recordings.id
}

output "s3_backups_bucket" {
  description = "S3 backups bucket name"
  value       = aws_s3_bucket.backups.id
}

output "deployment_instructions" {
  description = "Next steps after Terraform apply"
  value = <<-EOT
    
    ✅ Infrastructure deployed successfully!
    
    Next steps:
    
    1. Update DNS:
       - Create CNAME record: app.yourdomain.com -> ${module.alb.dns_name}
    
    2. Update application .env:
       - DATABASE_URL=${module.rds.endpoint}
       - REDIS_URL=${module.redis.primary_endpoint}
    
    3. Deploy application:
       - docker push your-image:tag
       - Update ECS service: aws ecs update-service --cluster ${module.ecs.cluster_name} --service voive-app --force-new-deployment
    
    4. Verify deployment:
       - https://app.yourdomain.com/health
    
  EOT
}
