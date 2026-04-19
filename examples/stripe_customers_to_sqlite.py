import os
from pipelines.pipeline import Pipeline
from sources.stripe.stripe_config import StripeSourceConfig
from sources.stripe.stripe_source import StripeSource
from steps.select_columns import SelectColumns
from sinks.sqlite.sqlite_config import SQLiteSinkConfig
from sinks.sqlite.sqlite_sink import SQLiteSink

source = StripeSource(StripeSourceConfig(
    api_key = os.environ["STRIPE_API_KEY"],
    resource = "Customer",
))

steps = [
    SelectColumns(["id", "email", "name", "created"]),
]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = "stripe_customers.db",
    table_name = "customers",
    schema = {
        "id": "TEXT",
        "email": "TEXT",
        "name": "TEXT",
        "created": "INTEGER",
    },
))

Pipeline(source = source, steps = steps, sink = sink).run()
