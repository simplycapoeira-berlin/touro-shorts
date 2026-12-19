# Shared downloads

Friends open a project from the Shorts manager artifact and get a page with every video in
`gs://<bucket>/<project>/`, a preview of each and a Download button. Each download is a signed
link that works for 15 minutes; the bucket stays private. Why it is built this way:
[decisions/sharing.md](../../decisions/sharing.md).

## Set up once

On a computer where `gcloud` is signed in to the Google Cloud project:

```bash
cloud/downloads/deploy.sh <gcp-project> <bucket> [region]   # default region europe-west3
```

It creates the bucket (private, if missing), a service account that may only read it and sign
links, and the function, then prints `URL` and `ACCESS_KEY`. Give both to Claude, which saves them
in the artifact (`config/downloads`), never in this repo. Re-run with `ACCESS_KEY=<key>` to update
the code and keep the key; re-run without it to rotate the key.

## Add videos

One folder per project, named like the project in `data/projects/` and in the artifact's
"Repo project" field, for example the kept version and its alternatives of `armada`:

```bash
gcloud storage cp data/projects/<p>/out/*.mp4 gs://<bucket>/<project>/
```

Or drag the files into the folder in the Cloud Console. Anything else (covers, captions) can go
there too: every file gets a Download button, videos also get a preview.
