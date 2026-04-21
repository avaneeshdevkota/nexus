from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.s3.s3_glob_config import S3GlobSourceConfig
from nexus.sources.s3.s3_glob_source import S3GlobSource
from nexus.steps.bytes_to_csv import BytesToCSV
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

# NOAA GHCN - all station CSVs with prefix ACW000, no credentials needed
source = S3GlobSource(S3GlobSourceConfig(
    bucket = "noaa-ghcn-pds",
    prefix = "csv/by_station/ACW000",
    pattern = "*.csv",
    region_name = "us-east-1",
))

steps = [
    BytesToCSV(),
]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = "noaa_acw000.db",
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
