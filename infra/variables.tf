variable "project" {
  description = "Google Cloud project ID"
  type        = string
}

variable "prefix" {
  description = "Bucket name prefix: buckets are <prefix>-bronze, -silver and -gold (TOURO_BUCKETS for the studio)"
  type        = string
}

variable "region" {
  description = "Where the buckets and the download function live"
  type        = string
  default     = "europe-west3"
}
