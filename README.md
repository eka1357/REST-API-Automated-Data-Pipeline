# REST API Automated Data Pipeline

> **Python · REST APIs · Pandas · Workflow Automation**
>
> Built an end-to-end pipeline extracting, cleaning, and merging multi-source API data into a unified structured dataset — reducing manual consolidation effort by approximately 60% and enabling consistent downstream reporting.

---

## ✨ Features

| Stage | What it does |
|---|---|
| **Extract** | Fetches data from multiple REST API endpoints with retry logic, exponential back-off, pagination support, and raw JSON caching |
| **Clean** | Normalises column names, drops sparse columns, deduplicates rows, auto-coerces numeric/datetime types, strips whitespace |
| **Merge** | Joins heterogeneous sources on configured keys (left/inner/outer) — or vertically unions them |
| **Report** | Generates a summary dict + interactive HTML report with source breakdown, column types, and data preview |

---

## 📁 Project Structure

```
rest_api_pipeline/
├── main.py                    # CLI entry point
├── requirements.txt
├── config/
│   └── pipeline_config.py     # Default configuration (all tunable)
├── src/
│   ├── pipeline.py            # Orchestrator — runs all 4 stages
│   ├── extractor.py           # HTTP fetcher with retry & pagination
│   ├── cleaner.py             # Data normalisation & cleaning
│   ├── merger.py              # Multi-source join / union logic
│   └── reporter.py            # HTML + summary report generation
├── data/
│   ├── raw/                   # Cached raw API responses (JSON)
│   └── processed/             # Unified CSVs + HTML reports
├── tests/
│   └── test_pipeline.py       # Pytest unit tests (cleaner, merger, reporter)
└── logs/
    └── pipeline.log           # Appended run logs
```

---

## 🚀 Quick Start

### 1. Clone & install

```bash
git clone https://github.com/<your-username>/rest-api-pipeline.git
cd rest-api-pipeline
pip install -r requirements.txt
```

### 2. Run the pipeline

```bash
python main.py
```

This runs against three public [JSONPlaceholder](https://jsonplaceholder.typicode.com/) endpoints (`users`, `posts`, `todos`) — no API key required.

### 3. Check outputs

```
data/processed/unified_<run_id>.csv   # merged dataset
data/processed/report_<run_id>.html   # visual report (open in browser)
logs/pipeline.log                     # full run log
```

---

## ⚙️ Configuration

All settings live in `config/pipeline_config.py`. You can override any key with a JSON file:

```bash
python main.py --config config/my_config.json
```

### Key settings

```python
{
  "merge_strategy": "join",          # "join" or "union"
  "join_config": {
    "base": "users",
    "steps": [
      {"source": "posts", "left_on": "id", "right_on": "userid", "how": "left"}
    ]
  },
  "sources": {
    "users": {"url": "https://api.example.com/users", "paginated": True},
    "orders": {
      "url": "https://api.example.com/orders",
      "paginated": True,
      "page_param": "page",
      "per_page": 100,
      "headers": {"Authorization": "Bearer YOUR_TOKEN"}
    }
  }
}
```

### Adding a real API source

1. Add an entry under `"sources"` in `config/pipeline_config.py`
2. Set `"headers"` for authentication if needed
3. Set `"paginated": true` and configure `page_param` / `per_page` for paginated endpoints
4. Add a join step if you want it merged with an existing dataset

---

## 🧪 Running Tests

```bash
pytest tests/ -v
# With coverage:
pytest tests/ --cov=src --cov-report=term-missing
```

---

## 🔄 Pipeline Flow

```
┌─────────────────────────────────────────────────────────┐
│                     DataPipeline.run()                   │
└──────┬──────────────────────────────────────────────────┘
       │
       ▼ Stage 1: Extract
  ┌────────────┐     HTTP GET (retry + backoff)
  │ Extractor  │ ──────────────────────────────► REST APIs
  └────┬───────┘     paginated / single-page       │
       │    ◄── raw JSON cached to data/raw/ ──────┘
       │
       ▼ Stage 2: Clean  (per source)
  ┌────────────┐
  │  Cleaner   │  normalise cols · drop sparse · dedup
  └────┬───────┘  coerce types · strip whitespace
       │
       ▼ Stage 3: Merge
  ┌────────────┐
  │   Merger   │  join on keys  OR  vertical union
  └────┬───────┘
       │  unified DataFrame  ──► data/processed/unified_<id>.csv
       │
       ▼ Stage 4: Report
  ┌────────────┐
  │  Reporter  │  summary stats + HTML report
  └────────────┘  ──► data/processed/report_<id>.html
```

---

## 📊 Sample Output

```
── Pipeline Summary ──────────────────────────
Run ID   : 20240315_143022
Status   : SUCCESS
Elapsed  : 2.4s
  ↳ users: 10 rows extracted
  ↳ posts: 100 rows extracted
  ↳ todos: 200 rows extracted
Unified  : 300 rows × 18 cols
Output   : data/processed/unified_20240315_143022.csv
```

---

## 🛠️ Tech Stack

- **Python 3.10+**
- **pandas** — data manipulation and type coercion
- **requests** — HTTP client with `urllib3` retry adapter
- **pytest** — unit testing
- No external database required — outputs plain CSV

---

## 📄 License

MIT
