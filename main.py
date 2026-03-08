"""
Entry point — run the pipeline from the command line.

Usage:
  python main.py                         # uses config/pipeline_config.py defaults
  python main.py --config config/my.json # override with a JSON config file
"""

import argparse
import json
import logging
import sys
from pathlib import Path

# Allow running from repo root OR from src/
sys.path.insert(0, str(Path(__file__).parent / "src"))

from pipeline import DataPipeline
from config.pipeline_config import DEFAULT_CONFIG

logger = logging.getLogger("pipeline.main")


def load_config(path: str | None) -> dict:
    if path:
        with open(path) as f:
            override = json.load(f)
        cfg = {**DEFAULT_CONFIG, **override}
        logger.info(f"Config loaded from {path}")
    else:
        cfg = DEFAULT_CONFIG
        logger.info("Using default config")
    return cfg


def main():
    parser = argparse.ArgumentParser(description="REST API Automated Data Pipeline")
    parser.add_argument("--config", help="Path to a JSON config file (optional)")
    parser.add_argument(
        "--dry-run", action="store_true", help="Validate config without running pipeline"
    )
    args = parser.parse_args()

    # Ensure logs directory exists
    Path("logs").mkdir(exist_ok=True)

    config = load_config(args.config)

    if args.dry_run:
        print("✅ Config valid. Sources configured:")
        for name, cfg in config.get("sources", {}).items():
            print(f"  • {name}: {cfg['url']}")
        return

    pipeline = DataPipeline(config)
    summary = pipeline.run()

    print("\n── Pipeline Summary ──────────────────────────")
    print(f"Run ID   : {summary['run_id']}")
    print(f"Status   : {summary['status'].upper()}")
    print(f"Elapsed  : {summary['elapsed_seconds']}s")

    if "extract" in summary["stages"]:
        for src, count in summary["stages"]["extract"]["records"].items():
            print(f"  ↳ {src}: {count} rows extracted")

    if "merge" in summary["stages"]:
        m = summary["stages"]["merge"]
        print(f"Unified  : {m['output_rows']} rows × {len(m['output_columns'])} cols")
        print(f"Output   : {m['output_path']}")

    if summary["status"] == "failed":
        print(f"\n❌ Error: {summary.get('error')}")
        sys.exit(1)


if __name__ == "__main__":
    main()
