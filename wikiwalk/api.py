from __future__ import annotations

import random
import string
import time
from dataclasses import dataclass
from typing import Any

import requests
from requests import HTTPError

from .cache import SQLiteCache
from .extractor import get_first_valid_link_from_html, normalize_title


@dataclass
class WikipediaClient:
    language: str = "en"
    cache_path: str = ".wikiwalk_cache.sqlite"
    throttle_seconds: float = 0.5
    seed: int | None = None
    user_agent: str = "wiki-first-link-walker/0.1 (educational graph analysis)"
    max_retries: int = 6

    def __post_init__(self) -> None:
        self.api_url = f"https://{self.language}.wikipedia.org/w/api.php"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent})
        self.cache = SQLiteCache(self.cache_path)
        self.random = random.Random(self.seed)
        self._last_request = 0.0

    def _request(self, params: dict[str, Any], cache_key: str | None = None) -> dict[str, Any]:
        if cache_key:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached

        for attempt in range(self.max_retries + 1):
            elapsed = time.monotonic() - self._last_request
            if elapsed < self.throttle_seconds:
                time.sleep(self.throttle_seconds - elapsed)

            response = self.session.get(self.api_url, params=params, timeout=30)
            self._last_request = time.monotonic()

            if response.status_code in {429, 503} and attempt < self.max_retries:
                retry_after = response.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    delay = float(retry_after)
                else:
                    delay = min(60.0, max(self.throttle_seconds, 1.0) * (2**attempt))
                time.sleep(delay)
                continue

            try:
                response.raise_for_status()
            except HTTPError as exc:
                if response.status_code == 429:
                    raise RuntimeError(
                        "Wikipedia rate-limited the run after several retries. "
                        "Try again with a slower throttle, for example: "
                        "wikiwalk --throttle 2 run-walks --start 50 --steps 20 --seed 42"
                    ) from exc
                raise
            payload = response.json()
            break
        if cache_key:
            self.cache.set(cache_key, payload)
        return payload

    def get_random_page(self) -> str:
        if self.seed is not None:
            return self._get_seeded_page()
        # Not cached: each call should draw a fresh random article from Wikipedia.
        payload = self._request(
            {
                "action": "query",
                "format": "json",
                "list": "random",
                "rnnamespace": 0,
                "rnlimit": 1,
            }
        )
        return normalize_title(payload["query"]["random"][0]["title"])

    def get_random_pages(self, count: int) -> list[str]:
        if self.seed is not None:
            pages: list[str] = []
            seen: set[str] = set()
            while len(pages) < count:
                title = self._get_seeded_page()
                if title not in seen:
                    seen.add(title)
                    pages.append(title)
            return pages

        pages: list[str] = []
        while len(pages) < count:
            batch_size = min(500, count - len(pages))
            payload = self._request(
                {
                    "action": "query",
                    "format": "json",
                    "list": "random",
                    "rnnamespace": 0,
                    "rnlimit": batch_size,
                }
            )
            pages.extend(normalize_title(page["title"]) for page in payload["query"]["random"])
        return pages

    def _get_seeded_page(self) -> str:
        # Wikipedia cannot accept a random seed directly. A seeded allpages
        # probe gives deterministic pseudo-random starts for a given wiki state.
        alphabet = string.ascii_letters + string.digits
        for _ in range(20):
            probe = "".join(self.random.choice(alphabet) for _ in range(self.random.randint(1, 8)))
            payload = self._request(
                {
                    "action": "query",
                    "format": "json",
                    "list": "allpages",
                    "apnamespace": 0,
                    "apfrom": probe,
                    "aplimit": 1,
                },
                cache_key=f"allpages:{self.language}:{probe}",
            )
            pages = payload.get("query", {}).get("allpages", [])
            if pages:
                return normalize_title(pages[0]["title"])
        payload = self._request(
            {
                "action": "query",
                "format": "json",
                "list": "random",
                "rnnamespace": 0,
                "rnlimit": 1,
            }
        )
        return normalize_title(payload["query"]["random"][0]["title"])

    def get_page_content(self, title: str) -> str | None:
        payload = self._request(
            {
                "action": "parse",
                "format": "json",
                "page": title,
                "prop": "text",
                "redirects": 1,
                "disableeditsection": 1,
            },
            cache_key=f"parse:{self.language}:{normalize_title(title)}",
        )
        if "error" in payload:
            return None
        return payload.get("parse", {}).get("text", {}).get("*")

    def get_categories(self, title: str) -> list[str]:
        payload = self._request(
            {
                "action": "query",
                "format": "json",
                "prop": "categories",
                "titles": title,
                "cllimit": "max",
                "redirects": 1,
            },
            cache_key=f"categories:{self.language}:{normalize_title(title)}",
        )
        pages = payload.get("query", {}).get("pages", {})
        categories: list[str] = []
        for page in pages.values():
            categories.extend(cat["title"].removeprefix("Category:") for cat in page.get("categories", []))
        return categories

    def get_first_valid_link(self, title: str) -> str | None:
        html = self.get_page_content(title)
        if html is None:
            return None
        return get_first_valid_link_from_html(html)
