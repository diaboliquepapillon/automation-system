from __future__ import annotations

from typing import Any, Callable

from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED, JobExecutionEvent
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from utils.logging import get_logger

JobFn = Callable[[], None]


class SchedulerService:
    def __init__(self, timezone: str = "UTC") -> None:
        self.logger = get_logger("scheduler")
        self.scheduler = BlockingScheduler(
            timezone=timezone,
            executors={"default": ThreadPoolExecutor(10)},
            job_defaults={"coalesce": False, "max_instances": 1},
        )
        self.scheduler.add_listener(
            self._job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR
        )

    def add_interval_job(
        self,
        job_id: str,
        job_fn: JobFn,
        seconds: int,
        kwargs: dict[str, Any] | None = None,
    ) -> None:
        self.scheduler.add_job(
            func=job_fn,
            trigger=IntervalTrigger(seconds=seconds),
            id=job_id,
            replace_existing=True,
            kwargs=kwargs or {},
        )

    def add_cron_job(
        self,
        job_id: str,
        job_fn: JobFn,
        cron_expression: str,
        kwargs: dict[str, Any] | None = None,
    ) -> None:
        trigger = CronTrigger.from_crontab(cron_expression)
        self.scheduler.add_job(
            func=job_fn,
            trigger=trigger,
            id=job_id,
            replace_existing=True,
            kwargs=kwargs or {},
        )

    def start(self) -> None:
        self.logger.info("scheduler_starting")
        self.scheduler.start()

    def _job_listener(self, event: JobExecutionEvent) -> None:
        if event.exception:
            self.logger.error(
                "job_failed",
                extra={"job_id": event.job_id, "exception": str(event.exception)},
            )
        else:
            self.logger.info("job_succeeded", extra={"job_id": event.job_id})
