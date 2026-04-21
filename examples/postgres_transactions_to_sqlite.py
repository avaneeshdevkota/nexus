import os
from decimal import Decimal

from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.postgres.postgres_config import PostgresSourceConfig
from nexus.sources.postgres.postgres_source import PostgresSource
from nexus.steps.select_columns import SelectColumns
from nexus.steps.cast_types import CastTypes
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

Pipeline(
    source = PostgresSource(PostgresSourceConfig(
        connection_string = os.environ["POSTGRES_CONNECTION_STRING"],
        query = "SELECT * FROM warehouse.transactions LIMIT 5",
    )),
    steps = [
        SelectColumns([
            "transaction_id", 
            "type", 
            "amount", 
            "fees", 
            "status",
            "created_at_date",
            "account_id",
            "payment_scheme"
        ]),
        CastTypes({"amount": float, "fees": float}),
    ],
    sink = SQLiteSink(SQLiteSinkConfig(
        db_path = "transactions.db",
        table_name = "transactions",
        schema = {
            "transaction_id": "TEXT",
            "type": "TEXT",
            "amount": "REAL",
            "fees": "REAL",
            "status": "TEXT",
            "created_at_date": "TEXT",
            "account_id": "TEXT",
            "payment_scheme": "TEXT",
        },
    )),
).run()
