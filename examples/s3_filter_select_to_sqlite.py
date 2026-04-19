from pipelines.pipeline import Pipeline
from sources.s3.s3_config import S3SourceConfig
from sources.s3.s3_source import S3Source
from steps.bytes_to_csv import BytesToCSV
from steps.filter_rows import FilterRows
from steps.select_columns import SelectColumns
from sinks.sqlite.sqlite_config import SQLiteSinkConfig
from sinks.sqlite.sqlite_sink import SQLiteSink

source = S3Source(S3SourceConfig(
    bucket = "noaa-ghcn-pds",
    key = "csv/by_station/ACW00011604.csv",
    region_name = "us-east-1",
))

steps = [
    BytesToCSV(),
    FilterRows(lambda row: row["ELEMENT"] == "TMAX"),
    SelectColumns(["ID", "DATE", "DATA_VALUE"]),
]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path = "noaa_tmax_slim.db",
    table_name = "observations",
    schema = {
        "ID": "TEXT",
        "DATE": "TEXT",
        "DATA_VALUE": "TEXT",
    },
))

Pipeline(source = source, steps = steps, sink = sink).run()
