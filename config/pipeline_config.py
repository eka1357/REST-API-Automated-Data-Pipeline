"""
Default pipeline configuration.
Override any key via a JSON config file passed to main.py --config.
"""

DEFAULT_CONFIG = {
    # ── Directories ───────────────────────────────────────────────────
    "raw_dir": "data/raw",
    "processed_dir": "data/processed",

    # ── HTTP settings ─────────────────────────────────────────────────
    "timeout": 15,           # seconds per request
    "max_retries": 3,
    "backoff_factor": 0.5,
    "default_headers": {
        "Accept": "application/json",
        "User-Agent": "rest-api-pipeline/1.0",
    },

    # ── Caching ───────────────────────────────────────────────────────
    "cache_raw": True,       # save raw JSON to data/raw/

    # ── Cleaning ──────────────────────────────────────────────────────
    "drop_na_threshold": 0.8,  # drop columns where > 80% values are null

    # ── Merge ─────────────────────────────────────────────────────────
    "merge_strategy": "join",
    "join_config": {
        "base": "users",
        "steps": [
            {
                "source": "posts",
                "left_on": "id",
                "right_on": "userid",
                "how": "left",
                "suffix": "_post",
            },
            {
                "source": "todos",
                "left_on": "id",
                "right_on": "userid",
                "how": "left",
                "suffix": "_todo",
            },
        ],
    },

    # ── API sources ───────────────────────────────────────────────────
    # Defaults use JSONPlaceholder (public, no auth).
    # Replace / extend with real endpoints as needed.
    "sources": {
        "users": {
            "url": "https://jsonplaceholder.typicode.com/users",
            "paginated": False,
            # "headers": {"Authorization": "Bearer <TOKEN>"},
        },
        "posts": {
            "url": "https://jsonplaceholder.typicode.com/posts",
            "paginated": False,
        },
        "todos": {
            "url": "https://jsonplaceholder.typicode.com/todos",
            "paginated": False,
        },
    },
}
