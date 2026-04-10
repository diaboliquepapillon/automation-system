from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol

from utils.logging import get_logger


class Task(Protocol):
    name: str

    def run(self, context: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
        ...


TaskFactory = Callable[[], Task]


@dataclass
class TaskExecutionResult:
    pipeline_name: str
    status: str
    duration_seconds: float
    executed_tasks: list[str] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


class TaskRunner:
    def __init__(self) -> None:
        self.logger = get_logger("task_runner")
        self._registry: dict[str, TaskFactory] = {}

    def register_task(self, task_name: str, task_factory: TaskFactory) -> None:
        self._registry[task_name] = task_factory
        self.logger.info("task_registered", extra={"task": task_name})

    def run_pipeline(
        self,
        pipeline_name: str,
        task_names: list[str],
        pipeline_config: dict[str, Any],
    ) -> TaskExecutionResult:
        started = time.perf_counter()
        context: dict[str, Any] = {"pipeline": pipeline_name}
        executed: list[str] = []
        self.logger.info(
            "pipeline_started", extra={"pipeline": pipeline_name, "tasks": task_names}
        )
        try:
            for task_name in task_names:
                task = self._build_task(task_name)
                task_config = pipeline_config.get(task_name, {})
                self.logger.info(
                    "task_started", extra={"pipeline": pipeline_name, "task": task_name}
                )
                context = task.run(context=context, config=task_config)
                executed.append(task_name)
                self.logger.info(
                    "task_finished", extra={"pipeline": pipeline_name, "task": task_name}
                )

            duration = time.perf_counter() - started
            self.logger.info(
                "pipeline_finished",
                extra={
                    "pipeline": pipeline_name,
                    "duration_seconds": round(duration, 4),
                    "executed_tasks": executed,
                },
            )
            return TaskExecutionResult(
                pipeline_name=pipeline_name,
                status="success",
                duration_seconds=duration,
                executed_tasks=executed,
                context=context,
            )
        except Exception as exc:
            duration = time.perf_counter() - started
            self.logger.exception(
                "pipeline_failed",
                extra={
                    "pipeline": pipeline_name,
                    "duration_seconds": round(duration, 4),
                    "executed_tasks": executed,
                },
            )
            return TaskExecutionResult(
                pipeline_name=pipeline_name,
                status="failed",
                duration_seconds=duration,
                executed_tasks=executed,
                context=context,
                error=str(exc),
            )

    def _build_task(self, task_name: str) -> Task:
        if task_name not in self._registry:
            raise ValueError(f"Task '{task_name}' is not registered")
        return self._registry[task_name]()
