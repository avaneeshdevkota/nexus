from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.file.glob_config import GlobSourceConfig
from nexus.sources.file.glob_source import GlobSource
from nexus.steps.bytes_to_csv import BytesToCSV
from nexus.steps.cast_types import CastTypes
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

source = GlobSource(GlobSourceConfig(
    directory = "examples/data",
    pattern = "*.csv",
))

steps = [
    BytesToCSV(),
    CastTypes({"age": int}),
]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = "people.db",
    table_name = "people",
    schema = {
        "name": "TEXT",
        "age": "INTEGER",
        "city": "TEXT",
    },
))

Pipeline(source = source, steps = steps, sink = sink).run()
