output "url" {
  description = "Download page base URL, for the Shorts manager"
  value       = google_cloudfunctions2_function.downloads.service_config[0].uri
}

output "access_key" {
  description = "Shared key for the Shorts manager: terraform output -raw access_key"
  value       = random_password.access_key.result
  sensitive   = true
}

output "touro_buckets" {
  description = "Export as TOURO_BUCKETS where the studio runs push, pull and promote"
  value       = var.prefix
}
