#============================================================================
# TERRAFORM OUTPUTS
#============================================================================

output "summary" {
  description = "Deployment summary"
  value = <<-EOT
    
    ═══════════════════════════════════════════════════════════════
    ✅ VOIVE AGENT INFRASTRUCTURE DEPLOYED SUCCESSFULLY
    ═══════════════════════════════════════════════════════════════
    
    🌐 Access Points:
       Load Balancer: http://${module.alb.dns_name}
       
    🗄️  Database:
       RDS Endpoint: ${module.rds.endpoint}
       Database: ${var.rds_database_name}
       
    🔴 Cache:
       Redis: ${module.redis.primary_endpoint}
       
    📦 Storage:
       Recordings: s3://${aws_s3_bucket.recordings.id}
       Backups: s3://${aws_s3_bucket.backups.id}
       
    🚀 Container Platform:
       ECS Cluster: ${module.ecs.cluster_name}
       Service: ${module.ecs.service_name}
       
    ═══════════════════════════════════════════════════════════════
    📋 NEXT STEPS:
    ═══════════════════════════════════════════════════════════════
    
    1. Update DNS:
       Create CNAME: app.yourdomain.com → ${module.alb.dns_name}
    
    2. Deploy Application:
       docker push ${var.container_image}
       aws ecs update-service --cluster ${module.ecs.cluster_name} \
         --service ${module.ecs.service_name} --force-new-deployment
    
    3. Initialize Database:
       Update .env with DATABASE_URL and run:
       python3 database/init_database.py
    
    4. Verify:
       curl http://${module.alb.dns_name}/health
    
    ═══════════════════════════════════════════════════════════════
    💰 ESTIMATED MONTHLY COST: $400-500
    ═══════════════════════════════════════════════════════════════
    
  EOT
}
