# Deploy SentinelDesk to Cloud Run

Cloud Run is the recommended Google Cloud target for a short public demo: it runs the
Streamlit container on managed HTTPS and scales to zero. This app keeps session results
in memory, so a session is instance-local and may reset when Cloud Run replaces an instance.

## Build and deploy

Prerequisites: a Google Cloud project with billing enabled, `gcloud` authenticated, and the
Cloud Run and Cloud Build APIs enabled. From the repository root:

```sh
gcloud config set project YOUR_PROJECT_ID
gcloud services enable run.googleapis.com cloudbuild.googleapis.com
gcloud run deploy sentineldesk \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --port 8080 \
  --memory 2Gi \
  --cpu 2 \
  --concurrency 1 \
  --max 3
```

The command prints the service URL. The image intentionally excludes local `data/` and
`artifacts/` directories and credentials. If data is absent, the app may download the canonical
dataset on first use; Cloud Run's writable filesystem is ephemeral. Triage has a development
fallback, but retrieval fails closed through GR7 without its
prepared index and cached weights: no precedents or draft are shown. The supplied Dockerfile
does not yet package RAG dependencies or artifacts. A real RAG deployment needs a Python 3.12+
image with `requirements-rag.txt` installed, the processed split, and an index/model cache
built beforehand using `python -m src.retriever build`. Verify those artifacts in the prepared
environment before treating the hosted demo as representative:

```sh
python -m src.demo_bundle check
```

## Optional live drafting

With retrieval prepared, an absent Gemini key produces model-down for drafting. To enable live
drafting, create a Secret Manager secret and grant the Cloud Run service identity access to it.
Do not pass the key as a literal environment variable or add it to the image:

```sh
printf '%s' 'YOUR_GEMINI_API_KEY' | gcloud secrets create sentineldesk-gemini-api-key \
  --data-file=-
gcloud run deploy sentineldesk \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --port 8080 \
  --memory 2Gi \
  --cpu 2 \
  --concurrency 1 \
  --max 3 \
  --set-secrets GEMINI_API_KEY=sentineldesk-gemini-api-key:latest
```

The deploying identity must have permission to attach the secret, and the Cloud Run runtime
service account must have `roles/secretmanager.secretAccessor` on that secret. Live drafting
can incur Gemini API charges.

## Operational limits

- Requests need outbound internet access when the canonical data or a live Gemini response is
  not already available locally. `SENTINEL_OFFLINE=1` is not suitable for a fresh instance
  unless data and model artifacts are supplied in the image.
- Cloud Run instances can restart or scale out; in-memory ticket history and outage banners are
  not shared across instances or durable.
- Public unauthenticated access is suitable only for a demo. Do not enter real customer tickets
  or sensitive data. Disable unauthenticated access or add an authenticated front end before
  broader use.
- The dataset is CC-BY-NC-4.0. Preserve attribution and confirm the hosted use is permitted;
  never bake the dataset into a publicly distributed image without checking its terms.
