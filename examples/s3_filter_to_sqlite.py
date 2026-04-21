from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.s3.s3_config import S3SourceConfig
from nexus.sources.s3.s3_source import S3Source
from nexus.steps.bytes_to_csv import BytesToCSV
from nexus.steps.filter_rows import FilterRows
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

source = S3Source(S3SourceConfig(
    bucket = "noaa-ghcn-pds",
    key = "csv/by_station/ACW00011604.csv",
    region_name = "us-east-1",
))

steps = [
    BytesToCSV(),
    FilterRows(lambda row: row["ELEMENT"] == "TMAX"),
]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = "noaa_tmax.db",
    table_name = "observations",
    schema = {
        "ID": "TEXT",
        "DATE": "TEXT",
        "ELEMENT": "TEXT",
        "DATA_VALUE": "TEXT",
        "M_FLAG": "TEXT",
        "Q_FLAG": "TEXT",
        "S_FLAG": "TEXT",
        "OBS_TIME": "TEXT",
    },
))

Pipeline(source = source, steps = steps, sink = sink).run()
