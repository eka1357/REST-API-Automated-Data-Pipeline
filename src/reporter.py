"""
Report Generator
Produces summary statistics and a lightweight HTML report.
"""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger("pipeline.reporter")


class ReportGenerator:
    """Generates a text summary + HTML report for the unified dataset."""

    def __init__(self, config: dict):
        self.config = config
        self.out_dir = Path(config.get("processed_dir", "data/processed"))

    def generate(self, df: pd.DataFrame, run_id: str = "latest") -> dict:
        summary = self._compute_summary(df)
        html_path = self.out_dir / f"report_{run_id}.html"
        self._write_html(df, summary, html_path)
        logger.info(f"    Report saved → {html_path}")
        return summary

    # ── Internals ────────────────────────────────────────────────────────

    def _compute_summary(self, df: pd.DataFrame) -> dict:
        null_counts = df.isnull().sum()
        return {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "columns": list(df.columns),
            "null_counts": null_counts[null_counts > 0].to_dict(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "sources": (
                df["_source"].value_counts().to_dict() if "_source" in df.columns else {}
            ),
        }

    def _write_html(self, df: pd.DataFrame, summary: dict, path: Path) -> None:
        preview = df.head(50).to_html(
            classes="data-table", index=False, border=0, na_rep="—"
        )
        sources_rows = "".join(
            f"<tr><td>{s}</td><td>{c}</td></tr>"
            for s, c in summary["sources"].items()
        )
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<title>Pipeline Report</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #1e293b; background:#f8fafc; }}
  h1 {{ color: #0f172a; }} h2 {{ color: #334155; border-bottom: 2px solid #e2e8f0; padding-bottom:.4rem; }}
  .cards {{ display:flex; gap:1.5rem; flex-wrap:wrap; margin:1rem 0; }}
  .card {{ background:#fff; border:1px solid #e2e8f0; border-radius:8px; padding:1rem 1.5rem; min-width:160px; }}
  .card .val {{ font-size:2rem; font-weight:700; color:#2563eb; }}
  .card .lbl {{ font-size:.85rem; color:#64748b; margin-top:.25rem; }}
  table.summary {{ border-collapse:collapse; margin:.5rem 0; }}
  table.summary td, table.summary th {{ border:1px solid #e2e8f0; padding:.4rem .8rem; font-size:.85rem; }}
  table.summary th {{ background:#f1f5f9; }}
  .data-table {{ border-collapse:collapse; font-size:.78rem; width:100%; }}
  .data-table th {{ background:#1e293b; color:#fff; padding:.5rem .7rem; text-align:left; }}
  .data-table td {{ padding:.4rem .7rem; border-bottom:1px solid #f1f5f9; }}
  .data-table tr:hover td {{ background:#f0f9ff; }}
  .scroll {{ overflow-x:auto; }}
  code {{ background:#f1f5f9; padding:.1rem .35rem; border-radius:4px; font-size:.82rem; }}
</style>
</head>
<body>
<h1>🔗 REST API Pipeline Report</h1>

<div class="cards">
  <div class="card"><div class="val">{summary['total_rows']:,}</div><div class="lbl">Total Rows</div></div>
  <div class="card"><div class="val">{summary['total_columns']}</div><div class="lbl">Columns</div></div>
  <div class="card"><div class="val">{len(summary['sources'])}</div><div class="lbl">Sources</div></div>
  <div class="card"><div class="val">{len(summary['null_counts'])}</div><div class="lbl">Cols w/ Nulls</div></div>
</div>

<h2>Source Breakdown</h2>
<table class="summary">
  <tr><th>Source</th><th>Records</th></tr>
  {sources_rows}
</table>

<h2>Column Types</h2>
<table class="summary">
  <tr><th>Column</th><th>Type</th></tr>
  {''.join(f"<tr><td><code>{c}</code></td><td>{t}</td></tr>" for c, t in summary['dtypes'].items())}
</table>

<h2>Data Preview (first 50 rows)</h2>
<div class="scroll">{preview}</div>
</body>
</html>"""
        path.write_text(html, encoding="utf-8")
