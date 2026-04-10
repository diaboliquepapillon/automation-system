from __future__ import annotations

from typing import Any

from services.notifier import Notifier


class NotifyTask:
    name = "notify"

    def run(self, context: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
        notifier = Notifier(config=config)
        message = (
            f"Pipeline: {context.get('pipeline')}\n"
            f"Processed count: {context.get('processed_count')}\n"
            f"CSV: {context.get('csv_output_path')}\n"
            f"JSON: {context.get('json_output_path')}"
        )
        notifier.notify_success(
            subject=f"[Automation] Pipeline complete: {context.get('pipeline')}",
            message=message,
        )

        if context.get("threshold_exceeded"):
            notifier.notify_threshold(
                subject=f"[Automation] Threshold exceeded: {context.get('pipeline')}",
                message=f"Processed {context.get('processed_count')} records.",
            )
        return context
