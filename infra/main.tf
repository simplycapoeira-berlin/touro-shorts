# The cloud side of touro-shorts: three private layer buckets (src/touro_shorts/layers.py) and the
# download function that lets friends reach gold, and nothing else (decisions/sharing.md).

locals {
  layers = toset(["bronze", "silver", "gold"])
  apis = toset([
    "artifactregistry.googleapis.com", "cloudbuild.googleapis.com", "cloudfunctions.googleapis.com",
    "iamcredentials.googleapis.com", "run.googleapis.com", "storage.googleapis.com",
  ])
}

resource "google_project_service" "api" {
  for_each           = local.apis
  service            = each.key
  disable_on_destroy = false
}

resource "google_storage_bucket" "layer" {
  for_each                    = local.layers
  name                        = "${var.prefix}-${each.key}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  lifecycle {
    prevent_destroy = true # footage and renders: removing a bucket is a decision, never a plan side effect
  }
  depends_on = [google_project_service.api]
}

# The function reads gold and signs links as itself, through IAM: no key file exists anywhere.
resource "google_service_account" "downloads" {
  account_id   = "touro-downloads"
  display_name = "Touro Shorts downloads (reads gold only)"
}

resource "google_storage_bucket_iam_member" "gold_reader" {
  bucket = google_storage_bucket.layer["gold"].name
  role   = "roles/storage.objectViewer"
  member = google_service_account.downloads.member
}

resource "google_service_account_iam_member" "signs_as_itself" {
  service_account_id = google_service_account.downloads.name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = google_service_account.downloads.member
}

resource "random_password" "access_key" {
  length  = 32
  special = false # it travels in a URL
}

# Builds run as their own account: new projects no longer give the default one these rights.
resource "google_service_account" "build" {
  account_id   = "touro-downloads-build"
  display_name = "Touro Shorts downloads (builds the function)"
}

resource "google_project_iam_member" "build" {
  project = var.project
  role    = "roles/cloudbuild.builds.builder"
  member  = google_service_account.build.member
}

resource "google_storage_bucket" "source" {
  name                        = "${var.prefix}-functions"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  depends_on                  = [google_project_service.api]
}

data "archive_file" "downloads" {
  type        = "zip"
  source_dir  = "${path.module}/../cloud/downloads"
  output_path = "${path.module}/.terraform/downloads.zip"
  excludes    = ["README.md", "__pycache__"]
}

resource "google_storage_bucket_object" "downloads" {
  name   = "downloads-${data.archive_file.downloads.output_md5}.zip" # new code, new object, new deploy
  bucket = google_storage_bucket.source.name
  source = data.archive_file.downloads.output_path
}

resource "google_cloudfunctions2_function" "downloads" {
  name     = "touro-downloads"
  location = var.region
  build_config {
    runtime         = "python313"
    entry_point     = "downloads"
    service_account = google_service_account.build.id
    source {
      storage_source {
        bucket = google_storage_bucket.source.name
        object = google_storage_bucket_object.downloads.name
      }
    }
  }
  service_config {
    service_account_email = google_service_account.downloads.email
    available_memory      = "256M"
    max_instance_count    = 3
    environment_variables = {
      BUCKET     = google_storage_bucket.layer["gold"].name
      ACCESS_KEY = random_password.access_key.result
    }
  }
  depends_on = [google_project_iam_member.build, google_storage_bucket_iam_member.gold_reader]
}

# Anyone may load the page; the function itself turns away requests without the access key.
resource "google_cloud_run_v2_service_iam_member" "public" {
  name     = google_cloudfunctions2_function.downloads.service_config[0].service
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}
