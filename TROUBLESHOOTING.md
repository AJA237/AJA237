# Troubleshooting Cron Jobs in Production (GCP)

## The Issue
The cron jobs implemented using `APScheduler` (`AsyncIOScheduler`) works perfectly in a local environment but fail to run reliably in production on Google Cloud (e.g., Cloud Run, App Engine).

**Root Cause:**
Serverless environments like Google Cloud Run scale to zero when there are no incoming HTTP requests. When the instance scales to zero, the CPU is throttled or suspended. This pauses the background event loop, preventing `APScheduler` from waking up to trigger jobs. Even if the instance is running, if it is not processing a request, background threads are not guaranteed CPU time.

## The Solution
The recommended pattern for serverless environments is to decouple the **scheduling** from the **execution**.

1.  **Execution:** We expose the job logic via HTTP endpoints (Webhooks).
2.  **Scheduling:** We use an external scheduler (Google Cloud Scheduler) to invoke these endpoints at the defined times.

## Changes Made
1.  **New API Endpoints:** Added `app/api/cron_routes.py` which exposes the following endpoints:
    *   `POST /cron/weekly-community-reminder`
    *   `POST /cron/weekly-security-assurance`
    *   `POST /cron/run-campaign`
    *   `POST /cron/rule-based-engine`

2.  **Configuration:**
    *   Added `DISABLE_INTERNAL_SCHEDULER` environment variable.
    *   In `main.py`, if `DISABLE_INTERNAL_SCHEDULER=true`, the in-process `APScheduler` is NOT started.

## Deployment Instructions

### 1. Deploy the Updated Code
Deploy the application to Cloud Run (or your environment) with the new environment variable:
```bash
gcloud run services update SERVICE_NAME --set-env-vars DISABLE_INTERNAL_SCHEDULER=true
```

### 2. Configure Cloud Scheduler
Create a Cloud Scheduler job for each task.

**Example: Weekly Community Reminder**
*   **Name:** `weekly-community-reminder`
*   **Frequency:** `0 9 * * 1` (Every Monday at 9 AM)
*   **Target:** HTTP
*   **URL:** `https://YOUR-SERVICE-URL/cron/weekly-community-reminder`
*   **Method:** POST
*   **Auth:** OIDC Token (Select your service account)

**Example: Rule Based Engine**
*   **Name:** `rule-based-engine`
*   **Frequency:** `*/2 * * * *` (Every 2 minutes)
*   **Target:** HTTP
*   **URL:** `https://YOUR-SERVICE-URL/cron/rule-based-engine`
*   **Method:** POST
*   **Auth:** OIDC Token

Repeat for other jobs as defined in `cron_manager.py`.

## Local Development
For local development, you can omit `DISABLE_INTERNAL_SCHEDULER` (or set it to `false`). The internal `APScheduler` will run as before, allowing you to test without external tools.
