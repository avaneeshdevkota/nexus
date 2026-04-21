from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.google_sheets.google_sheets_config import GoogleSheetsSourceConfig
from nexus.sources.google_sheets.google_sheets_source import GoogleSheetsSource
from nexus.steps.cast_types import CastTypes
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

source = GoogleSheetsSource(GoogleSheetsSourceConfig(
    spreadsheet_id = "1k94ZVVl6sdj0AXfK9MQOuQ4rOhd1PULqpAu2_kr9MAU",
))

steps = [
    CastTypes({"year": int, "lifeExp": float, "pop": int, "gdpPercap": float}),
]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = "gapminder.db",
    table_name = "gapminder",
    schema = {
        "country": "TEXT",
        "continent": "TEXT",
        "year": "INTEGER",
        "lifeExp": "REAL",
        "pop": "INTEGER",
        "gdpPercap": "REAL",
    },
))

Pipeline(source = source, steps = steps, sink = sink).run()
