variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-west-2"
}

variable "environment" {
  description = "Deployment environment tag"
  type        = string
  default     = "dev"
}

# Auto-detected by tooling (git email / 8-char hash) — do NOT set in tfvars.
# Every resource carries Owner = developer_email and developer_prefix in its
# name; policy/tofu gates enforce both.
variable "developer_email" {
  description = "Owner tag for developer isolation (auto-detected)"
  type        = string
}

variable "developer_prefix" {
  description = "Per-developer resource-name prefix (auto-detected)"
  type        = string
}
