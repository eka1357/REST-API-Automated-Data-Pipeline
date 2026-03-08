"""
Data Extractor
Fetches data from multiple REST API sources with retry, pagination, and caching.
"""

import json
import logging
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger("pipeline.extractor")


def _build_session(retries: int = 3, backoff: float = 0.5) -> requests.Session:
    """Create a requests Session with automatic retries."""
    session = requests.Session()
    retry = Retry(
        total=retries,
        backoff_factor=backoff,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


class DataExtractor:
    """Extracts data from configured REST API endpoints."""

    # Public demo APIs — no auth required
    DEFAULT_SOURCES = {
        "users": {
            "url": "https://jsonplaceholder.typicode.com/users",
            "paginated": False,
        },
        "posts": {
            "url": "https://jsonplaceholder.typicode.com/posts",
            "paginated": False,
        },
        "todos": {
            "url": "https://jsonplaceholder.typicode.com/todos",
            "paginated": False,
        },
    }

    def __init__(self, config: dict):
        self.config = config
        self.sources = config.get("sources", self.DEFAULT_SOURCES)
        self.timeout = config.get("timeout", 15)
        self.raw_dir = Path(config.get("raw_dir", "data/raw"))
        self.cache = config.get("cache_raw", True)
        self.session = _build_session(
            retries=config.get("max_retries", 3),
            backoff=config.get("backoff_factor", 0.5),
        )

    # ── Public ──────────────────────────────────────────────────────────

    def extract_all(self) -> dict[str, pd.DataFrame]:
        """Extract every configured source and return a name→DataFrame map."""
        results = {}
        for name, cfg in self.sources.items():
            try:
                logger.info(f"    Fetching source: {name} …")
                df = self._fetch_source(name, cfg)
                results[name] = df
                if self.cache:
                    self._save_raw(name, df)
            except Exception as exc:
                logger.error(f"    Failed to fetch '{name}': {exc}")
        return results

    # ── Private ─────────────────────────────────────────────────────────

    def _fetch_source(self, name: str, cfg: dict) -> pd.DataFrame:
        """Fetch one source, handling pagination if needed."""
        url = cfg["url"]
        headers = {**self.config.get("default_headers", {}), **cfg.get("headers", {})}
        params = dict(cfg.get("params", {}))
        auth = cfg.get("auth")

        if cfg.get("paginated", False):
            records = self._paginate(url, headers, params, auth, cfg)
        else:
            records = self._get_json(url, headers, params, auth)

        if isinstance(records, list):
            return pd.DataFrame(records)
        if isinstance(records, dict):
            # Try common wrapper keys
            for key in ("data", "results", "items", "records"):
                if key in records:
                    return pd.DataFrame(records[key])
            return pd.DataFrame([records])
        raise ValueError(f"Unexpected JSON shape for source '{name}'")

    def _paginate(
        self,
        url: str,
        headers: dict,
        params: dict,
        auth: Any,
        cfg: dict,
    ) -> list:
        """Generic cursor/page-number paginator."""
        page_param = cfg.get("page_param", "page")
        per_page_param = cfg.get("per_page_param", "per_page")
        per_page = cfg.get("per_page", 100)
        max_pages = cfg.get("max_pages", 20)

        all_records: list = []
        page = 1
        while page <= max_pages:
            params[page_param] = page
            params[per_page_param] = per_page
            batch = self._get_json(url, headers, params, auth)
            if not batch:
                break
            rows = batch if isinstance(batch, list) else batch.get("data", [])
            if not rows:
                break
            all_records.extend(rows)
            if len(rows) < per_page:
                break
            page += 1
            time.sleep(cfg.get("page_delay", 0.1))

        return all_records

    def _get_json(self, url: str, headers: dict, params: dict, auth: Any) -> Any:
        """Perform a GET request and parse JSON."""
        resp = self.session.get(
            url, headers=headers, params=params, auth=auth, timeout=self.timeout
        )
        resp.raise_for_status()
        return resp.json()

    def _save_raw(self, name: str, df: pd.DataFrame) -> None:
        """Persist raw data as JSON for audit/replay."""
        path = self.raw_dir / f"{name}_raw.json"
        df.to_json(path, orient="records", indent=2)
        logger.debug(f"    Raw cache saved → {path}")
