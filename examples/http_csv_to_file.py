from pipelines.pipeline import Pipeline
from sources.http.http_config import HTTPSourceConfig
from sources.http.http_source import HTTPSource
from steps.bytes_to_csv import BytesToCSV
from sinks.file.file_config import FileSinkConfig
from sinks.file.file_sink import FileSink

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
