from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.http.http_config import HTTPSourceConfig
from nexus.sources.http.http_source import HTTPSource
from nexus.steps.bytes_to_csv import BytesToCSV
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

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
