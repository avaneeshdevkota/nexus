# Nexus

Nexus is a Python-first data pipeline library. Define your pipelines in code — clean, modular, and maintainable.

```python
Pipeline(source, steps, sink).run()
```

Data flows through an `Artifact` — a simple wrapper around your content and its metadata. Sources produce them, steps transform them, sinks consume them.

## Installation

```bash
pip install nexus-core
```

Requires Python 3.12+.

## Example

Pull Stripe customers into SQLite, incrementally:

```python
import os
from nexus.pipelines.pipeline import Pipeline
from nexus.pipelines.stateful_pipeline import StatefulPipeline
from nexus.sources.stripe.stripe_source import StripeSource
from nexus.sources.stripe.stripe_config import StripeSourceConfig
from nexus.steps.select_columns import SelectColumns
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig

sink = SQLiteSink(SQLiteSinkConfig(
    db_path="customers.db",
    table_name="customers",
    schema={"id": "TEXT", "email": "TEXT", "name": "TEXT", "created": "INTEGER"},
))

StatefulPipeline(
    build_pipeline=lambda since: Pipeline(
        source=StripeSource(StripeSourceConfig(
            api_key=os.environ["STRIPE_API_KEY"],
            resource="Customer",
            params={"created[gt]": since} if since else {},
        )),
        steps=[SelectColumns(["id", "email", "name", "created"])],
        sink=sink,
    ),
    get_state=lambda: store.get("stripe_customers"),
    save_state=lambda v: store.set("stripe_customers", v),
    advance_state=lambda: ...,
).run()
```

Run it on a schedule and it only fetches what's new.

## What's included

**Sources** — HTTP (with pagination), local files, S3, Google Sheets, Stripe, Postgres, MySQL

**Steps** — parse bytes, filter rows, select/rename/add columns, cast types

**Sinks** — SQLite, local file (CSV or JSON)

**Pipelines** — `Pipeline` for one-shot runs, `StatefulPipeline` for incremental loads

See the [`examples/`](examples/) directory for end-to-end pipelines.

## Contributing

```bash
git clone https://github.com/avaneeshdevkota/nexus
cd nexus
uv sync
uv run pytest
```

All development happens on the `dev` branch. PRs welcome.
