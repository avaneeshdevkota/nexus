from pipelines.pipeline import Pipeline
from sources.http.http_config import HTTPSourceConfig
from sources.http.http_source import HTTPSource
from steps.bytes_to_csv import BytesToCSV
from sinks.sqlite.sqlite_config import SQLiteSinkConfig
from sinks.sqlite.sqlite_sink import SQLiteSink

source = HTTPSource(
    HTTPSourceConfig(
        url = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/iris.csv",
    )
)

steps = [BytesToCSV()]

sink = SQLiteSink(
    SQLiteSinkConfig(
        db_path = "iris.db",
        table_name = "iris",
        schema = {
            "sepal_length": "TEXT",
            "sepal_width": "TEXT",
            "petal_length": "TEXT",
            "petal_width": "TEXT",
            "species": "TEXT",
        },
    )
)

pipeline = Pipeline(source = source, steps = steps, sink = sink)
pipeline.run()
