"""
Data Cleaner
Normalises, deduplicates, and type-coerces raw API DataFrames.
"""

import logging
import re

import pandas as pd

logger = logging.getLogger("pipeline.cleaner")


class DataCleaner:
    """Applies a configurable cleaning pipeline to a single DataFrame."""

    def __init__(self, config: dict):
        self.config = config
        self.drop_na_threshold = config.get("drop_na_threshold", 0.8)  # drop col if > 80% null
        self.dedup_subset = config.get("dedup_subset", None)  # columns for dedup

    def clean(self, df: pd.DataFrame, source: str = "unknown") -> pd.DataFrame:
        """Full cleaning pipeline for one source DataFrame."""
        original_rows = len(df)
        logger.debug(f"    [{source}] raw shape: {df.shape}")

        df = self._normalise_columns(df)
        df = self._drop_sparse_columns(df, source)
        df = self._deduplicate(df, source)
        df = self._coerce_types(df, source)
        df = self._strip_strings(df)
        df = self._add_metadata(df, source)

        logger.info(
            f"    [{source}] cleaned: {original_rows} → {len(df)} rows, "
            f"{len(df.columns)} cols"
        )
        return df

    # ── Cleaning steps ───────────────────────────────────────────────────

    def _normalise_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """snake_case column names, remove special characters."""
        df = df.copy()
        df.columns = [
            re.sub(r"[^a-z0-9_]", "", col.lower().replace(" ", "_").replace("-", "_"))
            for col in df.columns
        ]
        # Drop fully unnamed columns
        df = df.loc[:, ~df.columns.str.match(r"^unnamed")]
        return df

    def _drop_sparse_columns(self, df: pd.DataFrame, source: str) -> pd.DataFrame:
        """Drop columns where null ratio exceeds threshold."""
        null_ratio = df.isnull().mean()
        sparse = null_ratio[null_ratio > self.drop_na_threshold].index.tolist()
        if sparse:
            logger.debug(f"    [{source}] dropping sparse columns: {sparse}")
            df = df.drop(columns=sparse)
        return df

    def _deduplicate(self, df: pd.DataFrame, source: str) -> pd.DataFrame:
        """Remove duplicate rows."""
        before = len(df)
        subset = self.dedup_subset if self.dedup_subset else None
        df = df.drop_duplicates(subset=subset)
        removed = before - len(df)
        if removed:
            logger.debug(f"    [{source}] removed {removed} duplicate rows")
        return df

    def _coerce_types(self, df: pd.DataFrame, source: str) -> pd.DataFrame:
        """Auto-coerce numeric and datetime columns."""
        df = df.copy()
        for col in df.columns:
            if df[col].dtype == object:
                # Try numeric
                converted = pd.to_numeric(df[col], errors="coerce")
                if converted.notna().sum() / max(len(df), 1) > 0.9:
                    df[col] = converted
                    continue
                # Try datetime
                try:
                    dt = pd.to_datetime(df[col], errors="coerce", infer_datetime_format=True)
                    if dt.notna().sum() / max(len(df), 1) > 0.9:
                        df[col] = dt
                except Exception:
                    pass
        return df

    def _strip_strings(self, df: pd.DataFrame) -> pd.DataFrame:
        """Strip leading/trailing whitespace from all string columns."""
        str_cols = df.select_dtypes(include="object").columns
        df[str_cols] = df[str_cols].apply(lambda s: s.str.strip())
        return df

    def _add_metadata(self, df: pd.DataFrame, source: str) -> pd.DataFrame:
        """Attach provenance columns."""
        df = df.copy()
        df["_source"] = source
        df["_ingested_at"] = pd.Timestamp.utcnow().isoformat()
        return df
