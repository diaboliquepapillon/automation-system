from __future__ import annotations

import argparse
from functools import partial
from typing import Any

from core.scheduler import SchedulerService
from core.task_runner import TaskRunner
from services.notifier import Notifier
from tasks.fetch_data import FetchDataTask
from tasks.notify import NotifyTask
from tasks.process_data import ProcessDataTask, SaveResultsTask
from utils.config import load_config
from utils.logging import configure_logging, get_logger
from utils.retry import with_retry


def build_task_runner() -> TaskRunner:
    runner = TaskRunner()
    runner.register_task("fetch_data", FetchDataTask)
    runner.register_task("process_data", ProcessDataTask)
    runner.register_task("save_results", SaveResultsTask)
    runner.register_task("notify", NotifyTask)
    return runner


def execute_pipeline(config: dict[str, Any], pipeline_name: str) -> None:
    logger = get_logger("main")
    runner = build_task_runner()
    pipelines = config.get("pipelines", {})
    if pipeline_name not in pipelines:
        raise ValueError(f"Pipeline '{pipeline_name}' not found in config")

    pipeline_cfg = pipelines[pipeline_name]
    tasks = pipeline_cfg.get("tasks", [])
    task_config = pipeline_cfg.get("task_config", {})
    retry_cfg = pipeline_cfg.get("retry", {"enabled": False})
    notifier = Notifier(config=config.get("notifications", {}))

    run_fn = lambda: runner.run_pipeline(
        pipeline_name=pipeline_name, task_names=tasks, pipeline_config=task_config
    )
    if retry_cfg.get("enabled", False):
        run_fn = with_retry(
            run_fn,
            retries=retry_cfg.get("max_attempts", 3),
            delay_seconds=retry_cfg.get("delay_seconds", 2),
            backoff_multiplier=retry_cfg.get("backoff_multiplier", 2),
        )

    result = run_fn()
    if result.status == "success":
        logger.info(
            "pipeline_completed",
            extra={"pipeline": pipeline_name, "duration_seconds": round(result.duration_seconds, 4)},
        )
        notifier.notify_success(
            subject=f"[Automation] Success: {pipeline_name}",
            message=f"Pipeline succeeded in {result.duration_seconds:.2f}s",
        )
        if result.context.get("threshold_exceeded"):
            notifier.notify_threshold(
                subject=f"[Automation] Threshold reached: {pipeline_name}",
                message=f"Processed count: {result.context.get('processed_count')}",
            )
        return

    notifier.notify_failure(
        subject=f"[Automation] Failed: {pipeline_name}",
        message=(
            f"Pipeline failed in {result.duration_seconds:.2f}s\n"
            f"Executed tasks: {result.executed_tasks}\n"
            f"Error: {result.error}"
        ),
    )
    raise RuntimeError(result.error or "Pipeline failed")


def run_scheduler(config: dict[str, Any]) -> None:
    scheduler_cfg = config.get("scheduler", {})
    scheduler = SchedulerService(timezone=scheduler_cfg.get("timezone", "UTC"))
    for job in scheduler_cfg.get("jobs", []):
        job_fn = partial(execute_pipeline, config, job["pipeline"])
        trigger = job.get("trigger", {})
        if trigger.get("type") == "interval":
            scheduler.add_interval_job(
                job_id=job["id"], job_fn=job_fn, seconds=int(trigger["seconds"])
            )
        elif trigger.get("type") == "cron":
            scheduler.add_cron_job(
                job_id=job["id"], job_fn=job_fn, cron_expression=str(trigger["expression"])
            )
        else:
            raise ValueError(f"Unsupported trigger type for job {job['id']}")
    scheduler.start()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Production Automation System")
    parser.add_argument("--config", default="config.yaml", help="Path to YAML config")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run-pipeline", help="Run one pipeline now")
    run_parser.add_argument("--name", required=True, help="Pipeline name")
    subparsers.add_parser("schedule", help="Start scheduler")
    subparsers.add_parser("list-pipelines", help="List configured pipelines")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configure_logging()
    config = load_config(args.config)
    logger = get_logger("main")

    if args.command == "run-pipeline":
        execute_pipeline(config=config, pipeline_name=args.name)
    elif args.command == "schedule":
        run_scheduler(config=config)
    elif args.command == "list-pipelines":
        for pipeline in config.get("pipelines", {}).keys():
            logger.info("pipeline_available", extra={"pipeline": pipeline})


if __name__ == "__main__":
    main()
