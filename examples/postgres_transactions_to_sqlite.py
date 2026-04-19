import os
from decimal import Decimal

from pipelines.pipeline import Pipeline
from sources.postgres.postgres_config import PostgresSourceConfig
from sources.postgres.postgres_source import PostgresSource
from steps.select_columns import SelectColumns
from steps.cast_types import CastTypes
from sinks.sqlite.sqlite_config import SQLiteSinkConfig
from sinks.sqlite.sqlite_sink import SQLiteSink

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
