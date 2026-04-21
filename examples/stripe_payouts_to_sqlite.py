import os

from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.stripe.stripe_config import StripeSourceConfig
from nexus.sources.stripe.stripe_source import StripeSource
from nexus.steps.select_columns import SelectColumns
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

source = StripeSource(StripeSourceConfig(
    api_key = os.environ["STRIPE_API_KEY"],
    resource = "Payout",
))

steps = [
    SelectColumns(["id", "amount", "currency", "status", "created"]),
]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = "stripe_payouts.db",
    table_name = "payouts",
    schema = {
        "id": "TEXT",
        "amount": "INTEGER",
        "currency": "TEXT",
        "status": "TEXT",
        "created": "INTEGER",
    },
))

Pipeline(source = source, steps = steps, sink = sink).run()
