variable "region" {
  type        = string
  description = "AWS region for the demo."
  default     = "ap-south-1"
}

variable "budget_email" {
  type        = string
  description = "Email that receives the monthly budget alerts (required)."
}

variable "budget_limit_usd" {
  type        = number
  description = "Monthly cost limit for the AWS Budget alarm."
  default     = 5
}

variable "repo_url" {
  type        = string
  description = "Public git URL the instance clones to build the container."
  default     = "https://github.com/Rahil-Mokashi/initial-capstone"
}

variable "repo_ref" {
  type        = string
  description = "Branch or tag to build. Use a tag or the branch holding deploy/Dockerfile."
  default     = "feat/cloud-demo"
}

variable "domain" {
  type        = string
  description = "Optional DNS name pointing at the instance IP. If set, Caddy serves HTTPS (443) with an automatic certificate; if empty the demo is plain HTTP on port 80."
  default     = ""
}

variable "allowed_cidrs" {
  type        = list(string)
  description = "Who can reach ports 80/443. Default is the whole internet (public demo)."
  default     = ["0.0.0.0/0"]
}

variable "reset_hours" {
  type        = number
  description = "The demo process exits and re-seeds from scratch every N hours (0 = never)."
  default     = 24
}
