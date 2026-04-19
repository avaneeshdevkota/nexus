from pipelines.pipeline import Pipeline
from sources.file.file_config import FileSourceConfig
from sources.file.file_source import FileSource
from steps.bytes_to_csv import BytesToCSV
from steps.cast_types import CastTypes
from sinks.sqlite.sqlite_config import SQLiteSinkConfig
from sinks.sqlite.sqlite_sink import SQLiteSink

source = FileSource(FileSourceConfig(
    file_path="examples/data/people.csv",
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
