from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class TaskContext:
    """Shared context passed between tasks in one workflow run."""

    config: dict[str, Any]
    run_id: str
    data: dict[str, Any] = field(default_factory=dict)
    started_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class BaseTask(ABC):
    """Every task plugin must implement `run`."""

    task_name = "base"

    @abstractmethod
    def run(self, context: TaskContext, **kwargs: Any) -> dict[str, Any]:
        raise NotImplementedError
