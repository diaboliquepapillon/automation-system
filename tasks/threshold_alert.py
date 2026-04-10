from __future__ import annotations

from typing import Any

from services.notifier import Notifier
from tasks.base import BaseTask, TaskContext


class ThresholdAlertTask(BaseTask):
    task_name = "threshold_alert"

    def run(self, context: TaskContext, **kwargs: Any) -> dict[str, Any]:
        source_task = kwargs.get("source_task", "process_data")
        min_long_posts = int(kwargs.get("min_long_posts", 10))
        summary = context.data.get(source_task, {}).get("summary", {})
        long_posts = int(summary.get("long_posts", 0))

        if long_posts >= min_long_posts:
            notifier = Notifier(config=context.config.get("notifications", {}))
            notifier.send(
                "threshold_met",
                (
                    f"Run {context.run_id}: long post count ({long_posts}) "
                    f"crossed threshold ({min_long_posts})."
                ),
            )
            return {"threshold_met": True, "long_posts": long_posts}
        return {"threshold_met": False, "long_posts": long_posts}
