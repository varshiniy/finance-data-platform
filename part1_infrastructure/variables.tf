variable "aws_region" {
  description = "AWS region to provision into"
  type        = string
  default     = "us-east-1"
}

variable "localstack_endpoint" {
  description = "LocalStack endpoint URL"
  type        = string
  default     = "http://localhost:4566"
}

variable "domains" {
  description = "List of business domains."
  type        = list(string)
  default     = ["finance", "hr", "marketing"]
}

variable "landing_expiration_days" {
  description = "Days before raw landing objects expire"
  type        = number
  default     = 90
}

variable "curated_transition_days" {
  description = "Days before curated objects transition to cheaper storage"
  type        = number
  default     = 60
}


