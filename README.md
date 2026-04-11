# Automation System

## Overview

Automation System is a Python orchestration service for **config-driven data pipelines**: it fetches data over HTTP, transforms it with pandas, writes structured outputs, and emits notifications. It addresses the operational gap between one-off scripts and ad-hoc cron jobs by providing a **single runtime** with explicit task sequencing, retries, scheduling, and structured logging. The outcome is a maintainable baseline for recurring integrations and internal tooling that can be extended without rewriting orchestration logic.

## Key Features

- **Declarative pipelines** defined in YAML (`pipelines.*.tasks`, per-task `task_config`, optional pipeline-level retry policy).
- **Sequential task execution** with a shared execution context passed from task to task.
- **HTTP ingestion** with configurable retries at the task layer (`httpx`).
- **Data processing** with pandas: selection, renaming, deduplication, NA handling, and threshold evaluation.
- **Exports** to CSV and JSON under a configurable output directory.
- **Notifications** for success, failure, and threshold events via webhook and optional SMTP.
- **Scheduling** with APScheduler: interval jobs and cron expressions (UTC by default).
- **Structured logging** for pipeline and task lifecycle events (JSON-oriented log records).
- **Static project site** published separately via Netlify (`site/`, `netlify.toml`) for documentation and landing content; the Python runtime is not hosted on Netlify.

## Tech Stack

| Area | Technologies |
| --- | --- |
| Language & runtime | Python 3 |
| HTTP client | `httpx` |
| Data processing | `pandas` |
| Configuration | `PyYAML` |
| Scheduling | `APScheduler` (blocking scheduler, thread pool executor) |
| Notifications | Webhook (`httpx`), SMTP (`smtplib`) |
| Containerization | Docker (optional) |
| Static site / docs host | Netlify (optional) |

## Architecture / Approach

The system separates **orchestration** from **task logic**:

- **`TaskRunner`** (`core/task_runner.py`) maintains a registry of named tasks and executes a pipeline as an ordered list. Each task receives the accumulated `context` dict and returns an updated context, enabling composable steps without global state.
- **`main.py`** wires concrete tasks (`fetch_data`, `process_data`, `save_results`, `notify`) and applies **`with_retry`** around an entire pipeline run when enabled in config, giving coarse-grained fault tolerance in addition to finer-grained HTTP retries inside tasks.
- **`SchedulerService`** (`core/scheduler.py`) wraps APScheduler with interval and cron triggers, listener hooks for executed/failed jobs, and conservative job defaults (`max_instances=1`) to limit overlapping runs.
- **`Notifier`** centralizes outbound alerts so pipeline outcomes and thresholds do not scatter SMTP/webhook code across tasks.

Design emphasis: **explicit registration** of tasks (clear dependencies and startup behavior), **YAML-driven behavior** (operations can change schedules and parameters without code edits), and **observability-friendly logs** for production triage.

## Installation & Setup

```bash
git clone https://github.com/diaboliquepapillon/automation-system.git
cd automation-system

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Optional: run with Docker after adjusting compose/command to match the CLI (see Usage).

## Usage

List configured pipelines (keys under `pipelines` in `config.yaml`):

```bash
python main.py --config config.yaml list-pipelines
```

Run a single pipeline immediately (example name matches sample config):

```bash
python main.py --config config.yaml run-pipeline --name user_posts_pipeline
```

Start the long-running scheduler (blocking process):

```bash
python main.py --config config.yaml schedule
```

**Defining a pipeline:** add an entry under `pipelines` with `tasks` (ordered strings matching registered task names), optional `retry`, and `task_config` blocks per task. Register new task implementations in `build_task_runner()` in `main.py`.

**Netlify (static site only):** connect the repository in Netlify; publish directory `site` (see `netlify.toml`). The automation runtime should run on a server, container platform, or VM—not on Netlify.

## Results / Output

- **Artifacts:** processed datasets written as CSV/JSON under the directory configured for `save_results` (sample: `outputs/`).
- **Logs:** structured log events for pipeline start/finish, per-task start/finish, scheduler lifecycle, and job execution outcomes (default log configuration is set up via `configure_logging()` in `main.py`).
- **Notifications:** webhook POST (and optional email) on successful completion, failures, and threshold conditions when enabled in configuration.
- **Performance:** wall-clock duration per pipeline run is recorded in `TaskExecutionResult.duration_seconds` and included in success log metadata; throughput depends on API latency, dataset size, and retry settings—not benchmarked as a fixed SLA in this repository.

## Key Learnings

- **Registry + explicit wiring** trades a small amount of boilerplate for predictable dependency injection and easier code review compared to fully implicit plugin discovery.
- **Context passing between tasks** keeps pipelines linear and testable while avoiding hidden global state.
- **Layered retries** (HTTP vs whole-pipeline) require clear documentation so operators know which failures will re-run automatically.
- **Scheduler defaults** (`max_instances`, coalescing policy) materially affect production safety under slow jobs or clock skew.
- **Separating static documentation hosting from compute** avoids platform constraints (Netlify is appropriate for the site, not for scheduled Python workers).

## Future Improvements

- Deduplicate and validate `config.yaml` (single schema, reject ambiguous duplicate keys) and add a small config validation step at startup.
- Add automated tests (`pytest`) for `TaskRunner`, retry helper, and representative pipeline runs with HTTP mocking.
- Normalize Docker and compose entrypoints to a single Python version and CLI command surface.
- Optional plugin discovery via entry points to register tasks without editing `main.py`.
- Persist run history (SQLite/Postgres) and expose a minimal status API or CLI report for auditing.
