provider "aws" {
  region = var.aws_region

  default_tags {
    tags = local.common_tags
  }
}

locals {
  common_tags = {
    Project     = "synth"
    Environment = var.environment
    ManagedBy   = "opentofu"
    Owner       = var.developer_email
  }
}
