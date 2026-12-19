# Infrastructure (Terraform)

Everything touro-shorts has in Google Cloud: the private bronze, silver and gold buckets, the
download function for gold, and the accounts and rights between them. What each layer is for:
[cloud/downloads/README.md](../cloud/downloads/README.md); why: [decisions/sharing.md](../decisions/sharing.md).

## First time

On a computer with `terraform` and a signed-in `gcloud` (`gcloud auth application-default login`):

```bash
gcloud storage buckets create gs://<prefix>-tfstate --project=<gcp-project> --location=europe-west3 \
  --uniform-bucket-level-access --public-access-prevention   # holds the state, which holds the key
cd infra
terraform init -backend-config="bucket=<prefix>-tfstate"
terraform apply -var project=<gcp-project> -var prefix=<prefix>
```

Then give Claude `terraform output url` and `terraform output -raw access_key`; it saves them in
the Shorts manager (`config/downloads`), never in this repo. Export `TOURO_BUCKETS=<prefix>` where
the studio runs. Put the two variables in a `terraform.tfvars` (ignored by git) to skip the flags.

## Changing things

- New download code: `terraform apply` zips `cloud/downloads/` and redeploys when it changed.
- New access key (locks everyone out until the artifact has it):
  `terraform apply -replace=random_password.access_key`.
- The layer buckets have `prevent_destroy`: removing one is a decision, never a side effect.
