import os

from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.stripe.stripe_search_config import StripeSearchSourceConfig
from nexus.sources.stripe.stripe_search_source import StripeSearchSource
from nexus.steps.select_columns import SelectColumns
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

source = StripeSearchSource(StripeSearchSourceConfig(
    api_key = os.environ["STRIPE_API_KEY"],
    resource = "Customer",
    query = ['email:"email"', 'name:"name"'],
    operator = "AND",
))

steps = [
    SelectColumns(["id", "email", "name", "created"]),
]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = "stripe_search.db",
    table_name = "customers",
    schema = {
        "id": "TEXT",
        "email": "TEXT",
        "name": "TEXT",
        "created": "INTEGER",
    },
))

Pipeline(source = source, steps = steps, sink = sink).run()
