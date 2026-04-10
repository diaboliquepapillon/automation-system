from __future__ import annotations

import time
from typing import Any, Callable, TypeVar

from utils.logging import get_logger

T = TypeVar("T")


def with_retry(
    func: Callable[..., T],
    retries: int = 3,
    delay_seconds: float = 1.0,
    backoff_multiplier: float = 2.0,
) -> Callable[..., T]:
    logger = get_logger("retry")

    def wrapper(*args: Any, **kwargs: Any) -> T:
        current_delay = delay_seconds
        attempt = 0
        while True:
            attempt += 1
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                if attempt >= retries:
                    logger.error(
                        "retry_exhausted",
                        extra={"attempts": attempt, "error": str(exc)},
                    )
                    raise
                logger.warning(
                    "retrying",
                    extra={
                        "attempt": attempt,
                        "retries": retries,
                        "delay_seconds": current_delay,
                        "error": str(exc),
                    },
                )
                time.sleep(current_delay)
                current_delay *= backoff_multiplier

    return wrapper
