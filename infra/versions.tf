terraform {
  required_version = ">= 1.9"
  required_providers {
    google  = { source = "hashicorp/google", version = "~> 8.12" }
    random  = { source = "hashicorp/random", version = "~> 3.9" }
    archive = { source = "hashicorp/archive", version = "~> 2.8" }
  }
  # State (which holds the access key) lives in a private bucket of its own: see README.md.
  backend "gcs" {
    prefix = "touro-shorts"
  }
}

provider "google" {
  project = var.project
  region  = var.region
}
