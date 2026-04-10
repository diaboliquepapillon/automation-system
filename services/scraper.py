from __future__ import annotations

from typing import Any

import httpx

from utils.retry import with_retry


class ApiScraper:
    def __init__(self, timeout_seconds: int = 30) -> None:
        self.timeout_seconds = timeout_seconds

    def fetch_json(
        self,
        url: str,
        method: str = "GET",
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        payload: dict[str, Any] | None = None,
        retries: int = 3,
    ) -> Any:
        requester = with_retry(self._request_json, retries=retries, delay_seconds=1)
        return requester(url, method, params, headers, payload)

    def fetch_paginated_json(
        self,
        base_url: str,
        page_param: str = "_page",
        per_page_param: str = "_limit",
        start_page: int = 1,
        per_page: int = 50,
        max_pages: int = 5,
        retries: int = 3,
    ) -> list[dict[str, Any]]:
        all_items: list[dict[str, Any]] = []
        for page in range(start_page, start_page + max_pages):
            data = self.fetch_json(
                url=base_url,
                params={page_param: page, per_page_param: per_page},
                retries=retries,
            )
            items = data if isinstance(data, list) else data.get("items", [])
            if not items:
                break
            all_items.extend(items)
        return all_items

    def _request_json(
        self,
        url: str,
        method: str,
        params: dict[str, Any] | None,
        headers: dict[str, str] | None,
        payload: dict[str, Any] | None,
    ) -> Any:
        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.request(
                method=method.upper(),
                url=url,
                params=params,
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return response.json()
