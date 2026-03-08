"""
REST API Automated Data Pipeline
Orchestrates extraction, cleaning, and merging of multi-source API data.
"""

import logging
import time
from datetime import datetime
from pathlib import Path

from extractor import DataExtractor
from cleaner import DataCleaner
from merger import DataMerger
from reporter import ReportGenerator

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/pipeline.log", mode="a"),
    ],
)
logger = logging.getLogger("pipeline")


class DataPipeline:
    """End-to-end pipeline: Extract → Clean → Merge → Report."""

    def __init__(self, config: dict):
        self.config = config
        self.raw_dir = Path(config.get("raw_dir", "data/raw"))
        self.processed_dir = Path(config.get("processed_dir", "data/processed"))
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

        self.extractor = DataExtractor(config)
        self.cleaner = DataCleaner(config)
        self.merger = DataMerger(config)
        self.reporter = ReportGenerator(config)

    def run(self) -> dict:
        """Execute the full pipeline and return a run summary."""
        start = time.time()
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        logger.info(f"▶  Pipeline run {run_id} started")

        summary = {"run_id": run_id, "stages": {}, "status": "success"}

        try:
            # ── Stage 1: Extract ─────────────────────────────────────────
            logger.info("Stage 1/4 — Extracting data from APIs …")
            raw_datasets = self.extractor.extract_all()
            summary["stages"]["extract"] = {
                "sources": list(raw_datasets.keys()),
                "records": {k: len(v) for k, v in raw_datasets.items()},
            }
            logger.info(
                f"  ✓ Extracted from {len(raw_datasets)} sources: "
                + ", ".join(f"{k}={len(v)}" for k, v in raw_datasets.items())
            )

            # ── Stage 2: Clean ───────────────────────────────────────────
            logger.info("Stage 2/4 — Cleaning & normalising datasets …")
            cleaned_datasets = {
                name: self.cleaner.clean(df, source=name)
                for name, df in raw_datasets.items()
            }
            summary["stages"]["clean"] = {
                "records_after_clean": {k: len(v) for k, v in cleaned_datasets.items()}
            }
            logger.info("  ✓ Cleaning complete")

            # ── Stage 3: Merge ───────────────────────────────────────────
            logger.info("Stage 3/4 — Merging into unified dataset …")
            unified_df = self.merger.merge(cleaned_datasets)
            out_path = self.processed_dir / f"unified_{run_id}.csv"
            unified_df.to_csv(out_path, index=False)
            summary["stages"]["merge"] = {
                "output_rows": len(unified_df),
                "output_columns": list(unified_df.columns),
                "output_path": str(out_path),
            }
            logger.info(f"  ✓ Merged dataset saved → {out_path}")

            # ── Stage 4: Report ──────────────────────────────────────────
            logger.info("Stage 4/4 — Generating summary report …")
            report = self.reporter.generate(unified_df, run_id=run_id)
            summary["stages"]["report"] = report
            logger.info("  ✓ Report generated")

        except Exception as exc:
            summary["status"] = "failed"
            summary["error"] = str(exc)
            logger.exception(f"Pipeline run {run_id} FAILED: {exc}")

        elapsed = round(time.time() - start, 2)
        summary["elapsed_seconds"] = elapsed
        logger.info(
            f"{'✅' if summary['status'] == 'success' else '❌'}  "
            f"Pipeline run {run_id} finished in {elapsed}s — {summary['status'].upper()}"
        )
        return summary
