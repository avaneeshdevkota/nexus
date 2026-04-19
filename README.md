# Nexus

A Python library for code-first data ingestion, transformation, and loading.

```python
Pipeline(source, steps, sink).run()
```

## Installation

Nexus requires Python 3.12+. Clone the repo and install dependencies with [uv](https://github.com/astral-sh/uv):

```bash
git clone https://github.com/avaneeshdevkota/nexus
cd nexus
uv sync
```

> **Note:** Nexus uses a flat layout. Set `PYTHONPATH=.` when running scripts outside of `pytest`:
> ```bash
> PYTHONPATH=. uv run python examples/google_sheets_to_sqlite.py
> ```
> Tests set this automatically via `pyproject.toml`.

## Quick start

Fetch a CSV over HTTP and load it into SQLite:

```python
from pipeline import Pipeline
from sources.http.http_config import HTTPSourceConfig
from sources.http.http_source import HTTPSource
from steps.bytes_to_csv import BytesToCSV
from sinks.sqlite.sqlite_config import SQLiteSinkConfig
from sinks.sqlite.sqlite_sink import SQLiteSink

Pipeline(
    source=HTTPSource(HTTPSourceConfig(url="https://example.com/data.csv")),
    steps=[BytesToCSV()],
    sink=SQLiteSink(SQLiteSinkConfig(
        db_path="output.db",
        table_name="data",
        schema={"name": "TEXT", "age": "TEXT"},
    )),
).run()
```

## Sources

| Source | Description |
|---|---|
| `HTTPSource` | Fetch from any HTTP endpoint, with optional pagination |
| `FileSource` | Read a single local file |
| `GlobSource` | Read multiple local files matching a glob pattern |
| `S3Source` | Fetch a single object from S3 (authenticated or anonymous) |
| `S3GlobSource` | Fetch multiple S3 objects matching a prefix and pattern |
| `GoogleSheetsSource` | Read a Google Sheet (service account or public/unauthenticated) |

### HTTPSource with pagination

```python
from sources.http.http_config import HTTPSourceConfig, PaginationConfig

HTTPSource(HTTPSourceConfig(
    url="https://api.example.com/items",
    pagination=PaginationConfig(
        get_params=lambda resp: {"page": resp.json()["next_page"]} if resp else {"page": 1},
        has_more=lambda resp: resp.json()["next_page"] is not None,
    ),
))
```

### S3Source (anonymous public bucket)

```python
from sources.s3.s3_config import S3SourceConfig
from sources.s3.s3_source import S3Source

S3Source(S3SourceConfig(
    bucket="noaa-ghcn-pds",
    key="csv/by_station/ACW00011604.csv",
    region_name="us-east-1",
    # no credentials = anonymous access
))
```

### GoogleSheetsSource (public sheet)

```python
from sources.google_sheets.google_sheets_config import GoogleSheetsSourceConfig
from sources.google_sheets.google_sheets_source import GoogleSheetsSource

GoogleSheetsSource(GoogleSheetsSourceConfig(
    spreadsheet_id="1k94ZVVl6sdj0AXfK9MQOuQ4rOhd1PULqpAu2_kr9MAU",
    # no credentials_path = unauthenticated CSV export
))
```

### GoogleSheetsSource (private sheet via service account)

```python
GoogleSheetsSource(GoogleSheetsSourceConfig(
    spreadsheet_id="your-spreadsheet-id",
    credentials_path="service_account.json",
    worksheet="Sheet1",
))
```

## Steps

| Step | Description |
|---|---|
| `BytesToCSV` | Parse raw bytes into `list[dict[str, str]]` |
| `BytesToJSON` | Parse raw bytes into a JSON value |
| `JSONToRows` | Store a JSON payload as a single row under a named column |
| `CastTypes` | Coerce column values to Python types (`int`, `float`, `str`, …) |
| `FilterRows` | Drop rows that don't match a predicate |
| `SelectColumns` | Keep only specified columns |

### Example: filter + select + cast

```python
steps = [
    BytesToCSV(),
    FilterRows(lambda row: row["ELEMENT"] == "TMAX"),
    SelectColumns(["ID", "DATE", "DATA_VALUE"]),
    CastTypes({"DATA_VALUE": int}),
]
```

## Sinks

| Sink | Description |
|---|---|
| `SQLiteSink` | Write rows into a SQLite table |
| `FileSink` | Write rows to a local CSV or JSON file |

## Running tests

```bash
# Unit tests only
uv run pytest

# Include integration tests (hits real external endpoints)
uv run pytest -m integration
```

## Examples

See the [`examples/`](examples/) directory for end-to-end pipelines:

- `http_csv_to_file.py` — HTTP → CSV → local file
- `file_csv_to_sqlite.py` — local file → SQLite
- `glob_csv_to_sqlite.py` — multiple local files → SQLite
- `s3_csv_to_sqlite.py` — S3 object → SQLite
- `s3_glob_csv_to_sqlite.py` — multiple S3 objects → SQLite
- `s3_filter_select_to_sqlite.py` — S3 → filter → select columns → SQLite
- `google_sheets_to_sqlite.py` — public Google Sheet → SQLite
- `github_paginated.py` — paginated GitHub API → SQLite
- `iris_to_sqlite.py` — iris dataset → SQLite
