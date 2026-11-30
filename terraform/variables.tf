#============================================================================
# TERRAFORM VARIABLES
#============================================================================

#------------------------------------------------------------------------------
# General
#------------------------------------------------------------------------------

variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
  default     = "voive-agent"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "owner" {
  description = "Owner email for tagging"
  type        = string
  default     = "devops@yourdomain.com"
}

#------------------------------------------------------------------------------
# VPC
#------------------------------------------------------------------------------

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

#------------------------------------------------------------------------------
# RDS PostgreSQL
#------------------------------------------------------------------------------

variable "rds_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t3.medium"  # 2 vCPU, 4GB RAM
  
  # Options:
  # db.t3.micro   - 2 vCPU, 1GB  (dev/test)
  # db.t3.small   - 2 vCPU, 2GB  (small prod)
  # db.t3.medium  - 2 vCPU, 4GB  (recommended)
  # db.r6g.large  - 2 vCPU, 16GB (high traffic)
  # db.r6g.xlarge - 4 vCPU, 32GB (very high traffic)
}

variable "rds_allocated_storage" {
  description = "Initial storage in GB"
  type        = number
  default     = 100
}

variable "rds_max_allocated_storage" {
  description = "Maximum storage for autoscaling (GB)"
  type        = number
  default     = 500
}

variable "rds_multi_az" {
  description = "Enable Multi-AZ for high availability"
  type        = bool
  default     = true
}

variable "rds_backup_retention_days" {
  description = "Days to retain backups"
  type        = number
  default     = 30
}

variable "rds_master_username" {
  description = "Master username for RDS"
  type        = string
  default     = "voive_admin"
  sensitive   = true
}

variable "rds_master_password" {
  description = "Master password for RDS"
  type        = string
  sensitive   = true
  
  validation {
    condition     = length(var.rds_master_password) >= 16
    error_message = "RDS password must be at least 16 characters"
  }
}

variable "rds_database_name" {
  description = "Initial database name"
  type        = string
  default     = "voive_agent"
}

#------------------------------------------------------------------------------
# ElastiCache Redis
#------------------------------------------------------------------------------

variable "redis_node_type" {
  description = "Redis node type"
  type        = string
  default     = "cache.t3.medium"  # 2 vCPU, 3.09GB
  
  # Options:
  # cache.t3.micro   - 2 vCPU, 0.5GB  (dev/test)
  # cache.t3.small   - 2 vCPU, 1.37GB (small prod)
  # cache.t3.medium  - 2 vCPU, 3.09GB (recommended)
  # cache.r6g.large  - 2 vCPU, 13.07GB (high traffic)
  # cache.r6g.xlarge - 4 vCPU, 26.32GB (very high traffic)
}

variable "redis_num_nodes" {
  description = "Number of Redis nodes (1 primary + replicas)"
  type        = number
  default     = 2  # 1 primary + 1 replica
}

variable "redis_automatic_failover" {
  description = "Enable automatic failover"
  type        = bool
  default     = true
}

variable "redis_auth_token" {
  description = "Redis authentication token"
  type        = string
  sensitive   = true
  
  validation {
    condition     = length(var.redis_auth_token) >= 32
    error_message = "Redis auth token must be at least 32 characters"
  }
}

#------------------------------------------------------------------------------
# ECS
#------------------------------------------------------------------------------

variable "container_image" {
  description = "Docker image for the application"
  type        = string
  default     = "your-account.dkr.ecr.us-east-1.amazonaws.com/voive-agent:latest"
}

variable "container_port" {
  description = "Container port"
  type        = number
  default     = 8000
}

variable "ecs_task_cpu" {
  description = "Task CPU units (1024 = 1 vCPU)"
  type        = number
  default     = 1024  # 1 vCPU
}

variable "ecs_task_memory" {
  description = "Task memory in MB"
  type        = number
  default     = 2048  # 2GB
}

variable "ecs_desired_count" {
  description = "Desired number of tasks"
  type        = number
  default     = 2
}

variable "ecs_min_capacity" {
  description = "Minimum autoscaling capacity"
  type        = number
  default     = 2
}

variable "ecs_max_capacity" {
  description = "Maximum autoscaling capacity"
  type        = number
  default     = 10
}

variable "ecs_secrets" {
  description = "Secrets from AWS Secrets Manager"
  type = list(object({
    name      = string
    valueFrom = string
  }))
  default = []
  
  # Example:
  # [
  #   {
  #     name      = "GEMINI_API_KEY"
  #     valueFrom = "arn:aws:secretsmanager:us-east-1:123456789:secret:voive/gemini-api-key"
  #   }
  # ]
}

#------------------------------------------------------------------------------
# Load Balancer
#------------------------------------------------------------------------------

variable "acm_certificate_arn" {
  description = "ARN of ACM certificate for HTTPS"
  type        = string
  default     = ""
  
  # Get from AWS Certificate Manager:
  # aws acm list-certificates --region us-east-1
}

#------------------------------------------------------------------------------
# Scaling Thresholds
#------------------------------------------------------------------------------

variable "cpu_target_value" {
  description = "Target CPU utilization for autoscaling (%)"
  type        = number
  default     = 70
}

variable "memory_target_value" {
  description = "Target memory utilization for autoscaling (%)"
  type        = number
  default     = 80
}

variable "scale_up_cooldown" {
  description = "Cooldown period for scaling up (seconds)"
  type        = number
  default     = 60
}

variable "scale_down_cooldown" {
  description = "Cooldown period for scaling down (seconds)"
  type        = number
  default     = 300
}
