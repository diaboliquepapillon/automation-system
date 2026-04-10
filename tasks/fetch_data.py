from __future__ import annotations

from typing import Any

from services.scraper import ApiScraper


class FetchDataTask:
    name = "fetch_data"

    def __init__(self) -> None:
        self.scraper = ApiScraper()

    def run(self, context: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
        endpoint = config["endpoint"]
        use_pagination = config.get("pagination", {}).get("enabled", False)

        if use_pagination:
            pagination = config["pagination"]
            context["raw_items"] = self.scraper.fetch_paginated_json(
                base_url=endpoint,
                page_param=pagination.get("page_param", "_page"),
                per_page_param=pagination.get("per_page_param", "_limit"),
                start_page=pagination.get("start_page", 1),
                per_page=pagination.get("per_page", 50),
                max_pages=pagination.get("max_pages", 5),
                retries=config.get("retries", 3),
            )
            return context

        data = self.scraper.fetch_json(
            url=endpoint,
            method=config.get("method", "GET"),
            params=config.get("params"),
            headers=config.get("headers"),
            retries=config.get("retries", 3),
        )
        context["raw_items"] = data if isinstance(data, list) else [data]
        return context
