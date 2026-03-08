"""
Unit tests for the REST API Data Pipeline.
Run with: pytest tests/
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cleaner import DataCleaner
from merger import DataMerger
from reporter import ReportGenerator


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def base_config(tmp_path):
    return {
        "raw_dir": str(tmp_path / "raw"),
        "processed_dir": str(tmp_path / "processed"),
        "drop_na_threshold": 0.8,
        "merge_strategy": "join",
        "join_config": {
            "base": "users",
            "steps": [
                {"source": "posts", "left_on": "id", "right_on": "user_id", "how": "left", "suffix": "_post"},
            ],
        },
    }


@pytest.fixture
def sample_users():
    return pd.DataFrame({
        "id": [1, 2, 3],
        "Name": ["  Alice", "Bob  ", "Charlie"],
        "Email": ["alice@example.com", "bob@example.com", "charlie@example.com"],
        "Sparse Col": [None, None, None],
    })


@pytest.fixture
def sample_posts():
    return pd.DataFrame({
        "id": [10, 11, 12, 13],
        "user_id": [1, 1, 2, 3],
        "title": ["Post A", "Post B", "Post C", "Post D"],
    })


# ── Cleaner tests ─────────────────────────────────────────────────────────────

class TestDataCleaner:

    def test_normalise_column_names(self, base_config, sample_users):
        cleaner = DataCleaner(base_config)
        result = cleaner.clean(sample_users.copy(), source="users")
        for col in result.columns:
            assert col == col.lower(), f"Column not lowercase: {col}"
            assert " " not in col, f"Column has spaces: {col}"

    def test_drops_sparse_columns(self, base_config, sample_users):
        cleaner = DataCleaner(base_config)
        result = cleaner.clean(sample_users.copy(), source="users")
        # "Sparse Col" is 100% null — should be dropped
        assert "sparse_col" not in result.columns

    def test_strips_whitespace(self, base_config, sample_users):
        cleaner = DataCleaner(base_config)
        result = cleaner.clean(sample_users.copy(), source="users")
        assert result["name"].iloc[0] == "Alice"
        assert result["name"].iloc[1] == "Bob"

    def test_adds_metadata_columns(self, base_config, sample_users):
        cleaner = DataCleaner(base_config)
        result = cleaner.clean(sample_users.copy(), source="users")
        assert "_source" in result.columns
        assert "_ingested_at" in result.columns
        assert (result["_source"] == "users").all()

    def test_deduplication(self, base_config):
        cleaner = DataCleaner(base_config)
        df = pd.DataFrame({"id": [1, 1, 2], "val": ["a", "a", "b"]})
        result = cleaner.clean(df, source="test")
        assert len(result) == 2

    def test_numeric_coercion(self, base_config):
        cleaner = DataCleaner(base_config)
        df = pd.DataFrame({"id": ["1", "2", "3"], "score": ["10.5", "20.0", "30.1"]})
        result = cleaner.clean(df, source="test")
        assert pd.api.types.is_numeric_dtype(result["id"])
        assert pd.api.types.is_numeric_dtype(result["score"])


# ── Merger tests ──────────────────────────────────────────────────────────────

class TestDataMerger:

    def _cleaned(self, df, source):
        """Minimal cleaning simulation (adds _source)."""
        df = df.copy()
        df.columns = [c.lower() for c in df.columns]
        df["_source"] = source
        df["_ingested_at"] = "2024-01-01"
        return df

    def test_join_merge(self, base_config, sample_users, sample_posts):
        merger = DataMerger(base_config)
        datasets = {
            "users": self._cleaned(sample_users.drop(columns=["Sparse Col"]), "users"),
            "posts": self._cleaned(sample_posts, "posts"),
        }
        result = merger.merge(datasets)
        # Each user has 1-2 posts; left join on id/user_id
        assert len(result) >= len(sample_users)
        assert "title" in result.columns or "title_post" in result.columns

    def test_union_merge(self, base_config):
        cfg = {**base_config, "merge_strategy": "union"}
        merger = DataMerger(cfg)
        df1 = pd.DataFrame({"id": [1, 2], "val": ["a", "b"], "_source": "s1", "_ingested_at": "x"})
        df2 = pd.DataFrame({"id": [3, 4], "val": ["c", "d"], "_source": "s2", "_ingested_at": "x"})
        result = merger.merge({"s1": df1, "s2": df2})
        assert len(result) == 4
        assert set(result["_source"]) == {"s1", "s2"}

    def test_empty_datasets_raises(self, base_config):
        merger = DataMerger(base_config)
        with pytest.raises(ValueError):
            merger.merge({})


# ── Reporter tests ────────────────────────────────────────────────────────────

class TestReportGenerator:

    def test_report_creates_html(self, base_config, tmp_path):
        base_config["processed_dir"] = str(tmp_path)
        reporter = ReportGenerator(base_config)
        df = pd.DataFrame({"id": [1, 2], "name": ["Alice", "Bob"], "_source": ["a", "b"]})
        reporter.generate(df, run_id="test123")
        assert (tmp_path / "report_test123.html").exists()

    def test_summary_keys(self, base_config, tmp_path):
        base_config["processed_dir"] = str(tmp_path)
        reporter = ReportGenerator(base_config)
        df = pd.DataFrame({"id": [1], "name": ["Alice"], "_source": ["a"]})
        summary = reporter.generate(df, run_id="test")
        assert "total_rows" in summary
        assert "total_columns" in summary
        assert "sources" in summary
