# Automation System

A production-style Python automation framework for API/web workflows, scheduling, notifications, and observability.

## What This System Does

- Executes modular pipelines made of reusable tasks.
- Pulls data from APIs (including paginated endpoints).
- Cleans/transforms data with pandas.
- Exports results to CSV and JSON.
- Runs jobs on interval and cron schedules.
- Sends success/failure/threshold notifications (webhook and optional SMTP email).
- Produces structured JSON logs for easier monitoring and incident debugging.

## Project Structure

```text
automation-system/
├── core/
│   ├── scheduler.py
│   └── task_runner.py
├── services/
│   ├── notifier.py
│   └── scraper.py
├── tasks/
│   ├── fetch_data.py
│   ├── notify.py
│   └── process_data.py
├── utils/
│   ├── config.py
│   ├── logging.py
│   └── retry.py
├── logs/
├── outputs/
├── config.yaml
├── main.py
├── requirements.txt
└── Dockerfile
```

## Why Modular Design Matters

- Each task has one responsibility (fetch/process/save/notify).
- Pipelines are assembled by configuration, not hardcoded flow.
- New tasks can be added without rewriting the orchestration engine.
- Services (scraper/notifier) are reusable across many pipelines.
- This reduces coupling and improves testability and maintainability.

## How Scheduling Works

- APScheduler is used as the scheduler runtime.
- `interval` trigger runs jobs every N seconds.
- `cron` trigger runs jobs at specific calendar times.
- Each scheduled job maps to a named pipeline in `config.yaml`.
- Job execution events are logged through scheduler listeners.

## How Retries and Fault Tolerance Work

- Pipeline-level retries are configured under `pipelines.<name>.retry`.
- Network/API requests use retry with exponential backoff.
- Failures produce:
  - structured error logs
  - failure notification events
- Success and threshold events also generate notifications.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## CLI Usage

List pipelines:

```bash
python main.py --config config.yaml list-pipelines
```

Run one pipeline now:

```bash
python main.py --config config.yaml run-pipeline --name user_posts_pipeline
```

Run scheduler loop:

```bash
python main.py --config config.yaml schedule
```

## How to Define Tasks

1. Create a task class in `tasks/` with:
   - `name`
   - `run(context, config) -> context`
2. Register the task in `build_task_runner()` inside `main.py`.
3. Add it to a pipeline task list in `config.yaml`.
4. Add task-specific configuration under `task_config`.

Example pipeline fragment:

```yaml
pipelines:
  user_posts_pipeline:
    tasks:
      - fetch_data
      - process_data
      - save_results
      - notify
```

## Real-World Use Cases

- Daily sales sync from partner API into internal reports.
- Hourly incident data pull, normalization, and Slack alerting.
- Website inventory scrape + threshold alert for stockouts.
- Compliance workflow: periodic data extraction + archival export.

## Docker

Build:

```bash
docker build -t automation-system .
```

Run:

```bash
docker run --rm automation-system
```

## Scaling Guidance

- Move task registration to dynamic plugin discovery (entry points).
- Add persistent job run store (Postgres/Redis) for run history.
- Use queue workers (Celery/RQ) for heavy asynchronous workloads.
- Add tracing + metrics (OpenTelemetry/Prometheus) for full observability.
- Add secret management (Vault/SSM) for secure credential handling.
# Automation System (Production-Style Python Platform)

This project is a modular automation platform for API/web workflows, scheduled pipelines, data transformation, and notification-driven operations.

It is designed to look and behave like an internal company tool, not a one-off script.

## What This System Does

- Executes reusable task plugins in workflow pipelines.
- Fetches paginated API data with retry and timeout handling.
- Processes and enriches data with pandas.
- Exports outputs to CSV/JSON.
- Sends notifications on job completion/failure/threshold events.
- Runs jobs on interval or cron schedules using APScheduler.
- Emits structured JSON logs for operations and monitoring.

## Project Structure

- `core/scheduler.py`: Scheduling service and job lifecycle hooks.
- `core/task_runner.py`: Plugin discovery + workflow execution engine.
- `tasks/base.py`: Task contract (`BaseTask`) and shared `TaskContext`.
- `tasks/fetch_data.py`: API ingestion task.
- `tasks/process_data.py`: pandas transform and export tasks.
- `tasks/threshold_alert.py`: Conditional alert task.
- `services/scraper.py`: HTTP client wrapper with retries.
- `services/notifier.py`: Webhook + SMTP notification adapter.
- `services/browser_automation.py`: Optional Playwright scaffold.
- `utils/config.py`: YAML configuration loader.
- `utils/logging.py`: Structured JSON logger setup.
- `config.yaml`: Config-driven workflows, schedules, data source and notifications.
- `main.py`: CLI entrypoint.

## Why Modular Design Matters

- **Extensibility**: New automation behavior is a new task class, not a rewrite.
- **Reusability**: Tasks can be recombined across multiple workflows.
- **Testability**: Each task and service can be unit tested in isolation.
- **Operational safety**: Shared concerns (logging, notifications, retries) are centralized.

## How Scheduling Works

The scheduler reads `schedule.jobs` from `config.yaml` and registers each job with APScheduler:

- `trigger: interval` for every N seconds.
- `trigger: cron` for specific times and weekdays.

Scheduler emits job success/failure events into logs. You can run as a long-lived process or container service.

## How Retries and Fault Tolerance Work

- API calls retry with exponential backoff in `ApiScraper`.
- Workflow failures are caught, logged, and notification events are emitted.
- Scheduler uses `coalesce=True`, `misfire_grace_time`, and `max_instances=1` to reduce overlapping runs and stale bursts.

## Run Locally

1. Create environment and install deps:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. List discovered tasks:

   ```bash
   python main.py list-tasks
   ```

3. Run one workflow now:

   ```bash
   python main.py run-workflow daily_posts_pipeline
   ```

4. Start scheduler service:

   ```bash
   python main.py start-scheduler
   ```

## Docker

Build and run:

```bash
docker compose up --build
```

## Netlify (static project site)

This repo includes a small static site under `site/` and `netlify.toml`. Netlify is used as a **documentation and landing page** host only. Long-running Python jobs (scheduler, workers) must run elsewhere (Docker, a VM, Railway, Render, and so on).

1. Push the repository to GitHub (or GitLab/Bitbucket).
2. In [Netlify](https://app.netlify.com/), choose **Add new site** → **Import an existing project**.
3. Connect the repo and use these settings (also defined in `netlify.toml`):
   - **Build command**: leave empty (no static site generator).
   - **Publish directory**: `site`.
4. Deploy. Update the GitHub URL in `site/index.html` if you still see the `YOUR_ORG` placeholder.

Local preview with Netlify CLI (optional):

```bash
npx netlify-cli dev
```

## Define Tasks and Workflows

### 1) Add a task plugin

Create a class in `tasks/` that extends `BaseTask` and provides a unique `task_name`.

### 2) Add it to workflow config

Register in `config.yaml`:

```yaml
workflows:
  my_pipeline:
    - task: "fetch_api_data"
      params: { pages: 2, per_page: 50 }
    - task: "process_data"
      params: { long_post_threshold: 150 }
```

### 3) Schedule it

```yaml
schedule:
  jobs:
    - id: "my_pipeline_hourly"
      workflow: "my_pipeline"
      trigger: "interval"
      seconds: 3600
```

## Real-World Use Cases

- **Sales Ops**: Pull CRM leads hourly, score/enrich, alert Slack for high-value leads.
- **Ecommerce**: Scrape competitor pricing, normalize, trigger undercut alerts.
- **Data Quality**: Daily API checks, produce anomaly reports, notify on thresholds.
- **Finance Ops**: Reconcile transactions from multiple APIs and export audit files.

## Scale-Up Path

- Move from local files to object storage / database persistence.
- Add queue-based execution (Redis/Celery) for high job volume.
- Add OpenTelemetry metrics/tracing and alert dashboards.
- Package tasks into internal plugins and enforce schema validation.
- Add integration tests and canary workflows before production rollout.
