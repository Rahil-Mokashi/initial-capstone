terraform {
  required_version = ">= 1.10"
  # Partial config: bucket/key/region are passed by the workflow (-backend-config). State is never committed.
  backend "s3" {
    use_lockfile = true
    encrypt      = true
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}
