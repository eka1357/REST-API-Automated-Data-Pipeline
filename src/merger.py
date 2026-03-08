"""
Data Merger
Joins / unions cleaned DataFrames from multiple sources into one unified dataset.
"""

import logging

import pandas as pd

logger = logging.getLogger("pipeline.merger")


class DataMerger:
    """
    Merges multiple cleaned DataFrames.

    Strategy options (set config['merge_strategy']):
      - 'union'  : vertical concat (default for heterogeneous sources)
      - 'join'   : left/inner/outer join on a common key
    """

    def __init__(self, config: dict):
        self.config = config
        self.strategy = config.get("merge_strategy", "join")
        self.join_config = config.get("join_config", {})

    def merge(self, datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
        if not datasets:
            raise ValueError("No datasets to merge.")

        if self.strategy == "union":
            return self._union(datasets)
        elif self.strategy == "join":
            return self._join(datasets)
        else:
            raise ValueError(f"Unknown merge strategy: {self.strategy!r}")

    # ── Strategies ───────────────────────────────────────────────────────

    def _union(self, datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Vertical stack of all datasets (adds _source tag)."""
        frames = list(datasets.values())
        unified = pd.concat(frames, ignore_index=True, sort=False)
        logger.info(f"    Union merge: {len(frames)} sources → {len(unified)} rows")
        return unified

    def _join(self, datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        Sequentially join datasets using configured keys.

        join_config example:
          {
            "base": "users",
            "steps": [
              {"source": "posts",  "left_on": "id",      "right_on": "userid",  "how": "left"},
              {"source": "todos",  "left_on": "id",      "right_on": "userid",  "how": "left"},
            ]
          }
        """
        base_name = self.join_config.get("base") or list(datasets.keys())[0]
        steps = self.join_config.get("steps", [])

        if not steps:
            # Auto-detect: try to union if no join steps defined
            logger.warning("No join steps configured; falling back to union merge.")
            return self._union(datasets)

        result = datasets[base_name].copy()
        logger.info(f"    Join base: '{base_name}' ({len(result)} rows)")

        for step in steps:
            src = step["source"]
            if src not in datasets:
                logger.warning(f"    Join step source '{src}' not found — skipping")
                continue

            right = datasets[src].copy()
            left_on = step.get("left_on", "id")
            right_on = step.get("right_on", left_on)
            how = step.get("how", "left")
            suffix = step.get("suffix", f"_{src}")

            # Prefix right columns to avoid collisions (except join key)
            rename_map = {
                col: f"{col}{suffix}"
                for col in right.columns
                if col != right_on and col in result.columns
            }
            right = right.rename(columns=rename_map)

            before = len(result)
            result = result.merge(right, left_on=left_on, right_on=right_on, how=how)
            logger.info(
                f"    + Joined '{src}' on {left_on}={right_on} ({how}): "
                f"{before} → {len(result)} rows"
            )

        # Tidy up duplicate join-key columns
        result = result.loc[:, ~result.columns.duplicated()]
        logger.info(f"    Final unified shape: {result.shape}")
        return result
