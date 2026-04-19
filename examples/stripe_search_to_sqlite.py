import os
from pipelines.pipeline import Pipeline
from sources.stripe.stripe_search_config import StripeSearchSourceConfig
from sources.stripe.stripe_search_source import StripeSearchSource
from steps.select_columns import SelectColumns
from sinks.sqlite.sqlite_config import SQLiteSinkConfig
from sinks.sqlite.sqlite_sink import SQLiteSink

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
