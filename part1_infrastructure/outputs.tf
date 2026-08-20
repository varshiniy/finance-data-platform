output "landing_buckets" {
  description = "Landing bucket names by domain"
  value       = { for d, b in aws_s3_bucket.landing : d => b.bucket }
}

output "curated_buckets" {
  description = "Curated bucket names by domain"
  value       = { for d, b in aws_s3_bucket.curated : d => b.bucket }
}

output "data_engineer_role_arn" {
  description = "ARN of the data_engineer IAM role (full cross-domain access)"
  value       = aws_iam_role.data_engineer.arn
}

output "finance_analyst_role_arn" {
  description = "ARN of the finance_analyst IAM role (read-only, finance-curated only)"
  value       = aws_iam_role.finance_analyst.arn
}