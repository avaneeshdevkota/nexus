from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.http.http_config import HTTPSourceConfig
from nexus.sources.http.http_source import HTTPSource
from nexus.steps.bytes_to_csv import BytesToCSV
from nexus.sinks.file.file_config import FileSinkConfig
from nexus.sinks.file.file_sink import FileSink

configure_logging()

source = HTTPSource(HTTPSourceConfig(
    url = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/iris.csv",
))

steps = [
    BytesToCSV(),
]

sink = FileSink(
    FileSinkConfig(
        file_path = "iris_out.csv",
        format = "csv",
    )
)

Pipeline(source = source, steps = steps, sink = sink).run()
