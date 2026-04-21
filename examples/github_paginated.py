from nexus.observability import configure_logging
from nexus.pipelines.pipeline import Pipeline
from nexus.sources.http.http_config import HTTPSourceConfig, PaginationConfig
from nexus.sources.http.http_source import HTTPSource
from nexus.steps.bytes_to_json import BytesToJSON
from nexus.steps.json_to_rows import JSONToRows
from nexus.sinks.sqlite.sqlite_config import SQLiteSinkConfig
from nexus.sinks.sqlite.sqlite_sink import SQLiteSink

configure_logging()

page = 0
max_pages = 3

def get_params(response):

    global page

    if response is not None:
        page += 1

    return {"per_page": 10, "page": page + 1}

def has_more(response):

    link = response.headers.get("link", "")
    return 'rel="next"' in link and page < max_pages - 1

source = HTTPSource(HTTPSourceConfig(
    url = "https://api.github.com/repos/python/cpython/commits",
    pagination = PaginationConfig(get_params = get_params, has_more = has_more),
))

steps = [BytesToJSON(), JSONToRows(column = "commits")]

sink = SQLiteSink(SQLiteSinkConfig(
    db_path="github.db",
    table_name="commits",
    schema={"commits": "TEXT"},
))

Pipeline(source = source, steps = steps, sink = sink).run()
