import pytest
import respx
import httpx
from httpx import Response

from nexus.sources.http.http_config import HTTPSourceConfig
from nexus.sources.http.http_source import HTTPSource
from nexus.artifact import Artifact

CSV_BYTES = b"name,age\nAlice,30\nBob,25\n"
TEST_URL = "https://example.com/data.csv"

class TestHTTPSourceConfig:

    def test_stores_url(self):
        config = HTTPSourceConfig(url=TEST_URL)
        assert config.url == TEST_URL

class TestHTTPSourceProduce:

    @respx.mock
    def test_yields_one_artifact(self):
        respx.get(TEST_URL).mock(return_value=Response(200, content=CSV_BYTES))
        source = HTTPSource(HTTPSourceConfig(url=TEST_URL))
        artifacts = list(source.produce())
        assert len(artifacts) == 1

    @respx.mock
    def test_artifact_content_is_response_bytes(self):
        respx.get(TEST_URL).mock(return_value=Response(200, content=CSV_BYTES))
        source = HTTPSource(HTTPSourceConfig(url=TEST_URL))
        artifact = next(iter(source.produce()))
        assert artifact.content == CSV_BYTES

    @respx.mock
    def test_artifact_metadata_contains_url(self):
        respx.get(TEST_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(iter(HTTPSource(HTTPSourceConfig(url=TEST_URL)).produce()))
        assert artifact.metadata["url"] == TEST_URL

    @respx.mock
    def test_artifact_metadata_contains_status_code(self):
        respx.get(TEST_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(iter(HTTPSource(HTTPSourceConfig(url=TEST_URL)).produce()))
        assert artifact.metadata["status_code"] == 200

    @respx.mock
    def test_artifact_metadata_contains_source(self):
        respx.get(TEST_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(iter(HTTPSource(HTTPSourceConfig(url=TEST_URL)).produce()))
        assert artifact.metadata["source"] == "http"

    @respx.mock
    def test_artifact_is_artifact_instance(self):
        respx.get(TEST_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(iter(HTTPSource(HTTPSourceConfig(url=TEST_URL)).produce()))
        assert isinstance(artifact, Artifact)

    @respx.mock
    def test_empty_response_body_yields_artifact_with_empty_bytes(self):
        respx.get(TEST_URL).mock(return_value=Response(200, content=b""))
        artifact = next(iter(HTTPSource(HTTPSourceConfig(url=TEST_URL)).produce()))
        assert artifact.content == b""

    @respx.mock
    def test_raises_on_404(self):
        respx.get(TEST_URL).mock(return_value=Response(404))
        with pytest.raises(httpx.HTTPStatusError):
            list(HTTPSource(HTTPSourceConfig(url=TEST_URL)).produce())

    @respx.mock
    def test_raises_on_500(self):
        respx.get(TEST_URL).mock(return_value=Response(500))
        with pytest.raises(httpx.HTTPStatusError):
            list(HTTPSource(HTTPSourceConfig(url=TEST_URL)).produce())

    @respx.mock
    def test_raises_on_network_error(self):
        respx.get(TEST_URL).mock(side_effect=httpx.ConnectError("unreachable"))
        with pytest.raises(httpx.ConnectError):
            list(HTTPSource(HTTPSourceConfig(url=TEST_URL)).produce())

class TestHTTPSourceConfigHeadersAndParams:

    def test_stores_headers(self):
        config = HTTPSourceConfig(url=TEST_URL, headers={"Authorization": "Bearer token"})
        assert config.headers == {"Authorization": "Bearer token"}

    def test_headers_default_to_none(self):
        config = HTTPSourceConfig(url=TEST_URL)
        assert config.headers is None

    def test_stores_params(self):
        config = HTTPSourceConfig(url=TEST_URL, params={"limit": "10"})
        assert config.params == {"limit": "10"}

    def test_params_default_to_none(self):
        config = HTTPSourceConfig(url=TEST_URL)
        assert config.params is None

    @respx.mock
    def test_headers_are_sent_with_request(self):
        sent_headers = {}

        def mock_handler(request):
            sent_headers.update(dict(request.headers))
            return Response(200, content=b"data")

        respx.get(TEST_URL).mock(side_effect=mock_handler)
        list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            headers={"Authorization": "Bearer secret"},
        )).produce())

        assert sent_headers["authorization"] == "Bearer secret"

    @respx.mock
    def test_params_are_sent_with_request(self):
        sent_params = {}

        def mock_handler(request):
            sent_params.update(dict(request.url.params))
            return Response(200, content=b"data")

        respx.get(TEST_URL).mock(side_effect=mock_handler)
        list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            params={"format": "json", "limit": "10"},
        )).produce())

        assert sent_params["format"] == "json"
        assert sent_params["limit"] == "10"

    @respx.mock
    def test_base_params_and_pagination_params_are_merged(self):
        sent_params = {}

        def mock_handler(request):
            sent_params.update(dict(request.url.params))
            return Response(200, content=b"data")

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        from nexus.sources.http.http_config import PaginationConfig
        list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            params={"format": "json"},
            pagination=PaginationConfig(
                get_params=lambda r: {"page": 1},
                has_more=lambda r: False,
            ),
        )).produce())

        assert sent_params["format"] == "json"
        assert sent_params["page"] == "1"

    @respx.mock
    def test_pagination_params_take_precedence_over_base_params(self):
        sent_params = {}

        def mock_handler(request):
            sent_params.update(dict(request.url.params))
            return Response(200, content=b"data")

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        from nexus.sources.http.http_config import PaginationConfig
        list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            params={"page": "0"},
            pagination=PaginationConfig(
                get_params=lambda r: {"page": "99"},
                has_more=lambda r: False,
            ),
        )).produce())

        assert sent_params["page"] == "99"

class TestHTTPSourceConfigPagination:

    def test_stores_pagination_config(self):
        from nexus.sources.http.http_config import PaginationConfig
        pagination = PaginationConfig(
            get_params=lambda r: {},
            has_more=lambda r: False,
        )
        config = HTTPSourceConfig(url=TEST_URL, pagination=pagination)
        assert config.pagination is pagination

    def test_pagination_defaults_to_none(self):
        config = HTTPSourceConfig(url=TEST_URL)
        assert config.pagination is None

class TestHTTPSourcePagination:

    @respx.mock
    def test_yields_one_artifact_when_has_more_returns_false(self):
        from nexus.sources.http.http_config import PaginationConfig
        respx.get(TEST_URL).mock(return_value=Response(200, content=b"page1"))
        source = HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            pagination=PaginationConfig(
                get_params=lambda r: {},
                has_more=lambda r: False,
            ),
        ))
        artifacts = list(source.produce())
        assert len(artifacts) == 1
        assert artifacts[0].content == b"page1"

    @respx.mock
    def test_yields_multiple_artifacts_across_pages(self):
        from nexus.sources.http.http_config import PaginationConfig
        pages = [b"page1", b"page2", b"page3"]
        call_count = 0

        def mock_handler(request):
            nonlocal call_count
            content = pages[call_count]
            call_count += 1
            return Response(200, content=content)

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        page_count = 0
        def has_more(response):
            nonlocal page_count
            page_count += 1
            return page_count < 3

        source = HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            pagination=PaginationConfig(
                get_params=lambda r: {},
                has_more=has_more,
            ),
        ))
        artifacts = list(source.produce())
        assert len(artifacts) == 3
        assert [a.content for a in artifacts] == pages

    @respx.mock
    def test_get_params_receives_none_on_first_call(self):
        from nexus.sources.http.http_config import PaginationConfig
        received = []

        def get_params(response):
            received.append(response)
            return {}

        respx.get(TEST_URL).mock(return_value=Response(200, content=b"data"))
        list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            pagination=PaginationConfig(
                get_params=get_params,
                has_more=lambda r: False,
            ),
        )).produce())

        assert received[0] is None

    @respx.mock
    def test_get_params_receives_previous_response_on_subsequent_calls(self):
        from nexus.sources.http.http_config import PaginationConfig
        pages = [b"page1", b"page2"]
        call_count = 0
        received_responses = []

        def mock_handler(request):
            nonlocal call_count
            content = pages[call_count]
            call_count += 1
            return Response(200, content=content)

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        page_count = 0
        def has_more(response):
            nonlocal page_count
            page_count += 1
            return page_count < 2

        def get_params(response):
            received_responses.append(response)
            return {}

        list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            pagination=PaginationConfig(
                get_params=get_params,
                has_more=has_more,
            ),
        )).produce())

        assert received_responses[0] is None
        assert isinstance(received_responses[1], httpx.Response)

    @respx.mock
    def test_get_params_are_sent_with_request(self):
        from nexus.sources.http.http_config import PaginationConfig
        sent_params = []

        def mock_handler(request):
            sent_params.append(dict(request.url.params))
            return Response(200, content=b"data")

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            pagination=PaginationConfig(
                get_params=lambda r: {"page": 1, "limit": 10},
                has_more=lambda r: False,
            ),
        )).produce())

        assert sent_params[0] == {"page": "1", "limit": "10"}

    @respx.mock
    def test_raises_on_error_during_pagination(self):
        from nexus.sources.http.http_config import PaginationConfig
        call_count = 0

        def mock_handler(request):
            nonlocal call_count
            call_count += 1
            return Response(200, content=b"data") if call_count == 1 else Response(500)

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        with pytest.raises(httpx.HTTPStatusError):
            list(HTTPSource(HTTPSourceConfig(
                url=TEST_URL,
                pagination=PaginationConfig(
                    get_params=lambda r: {},
                    has_more=lambda r: True,
                ),
            )).produce())

    @respx.mock
    def test_is_empty_skips_artifact(self):
        from nexus.sources.http.http_config import PaginationConfig
        pages = [b"data", b""]
        call_count = 0

        def mock_handler(request):
            nonlocal call_count
            content = pages[call_count]
            call_count += 1
            return Response(200, content=content)

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        page_count = 0
        def has_more(response):
            nonlocal page_count
            page_count += 1
            return page_count < 2

        artifacts = list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            pagination=PaginationConfig(
                get_params=lambda r: {},
                has_more=has_more,
                is_empty=lambda r: not r.content,
            ),
        )).produce())

        assert len(artifacts) == 1
        assert artifacts[0].content == b"data"

    @respx.mock
    def test_is_empty_none_yields_all_artifacts(self):
        from nexus.sources.http.http_config import PaginationConfig
        pages = [b"data", b""]
        call_count = 0

        def mock_handler(request):
            nonlocal call_count
            content = pages[call_count]
            call_count += 1
            return Response(200, content=content)

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        page_count = 0
        def has_more(response):
            nonlocal page_count
            page_count += 1
            return page_count < 2

        artifacts = list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            pagination=PaginationConfig(
                get_params=lambda r: {},
                has_more=has_more,
            ),
        )).produce())

        assert len(artifacts) == 2

    @respx.mock
    def test_is_empty_works_with_json_empty_array(self):
        import json
        from nexus.sources.http.http_config import PaginationConfig
        pages = [b'[{"id":1}]', b"[]"]
        call_count = 0

        def mock_handler(request):
            nonlocal call_count
            content = pages[call_count]
            call_count += 1
            return Response(200, content=content)

        respx.get(TEST_URL).mock(side_effect=mock_handler)

        page_count = 0
        def has_more(response):
            nonlocal page_count
            page_count += 1
            return page_count < 2

        artifacts = list(HTTPSource(HTTPSourceConfig(
            url=TEST_URL,
            pagination=PaginationConfig(
                get_params=lambda r: {},
                has_more=has_more,
                is_empty=lambda r: len(json.loads(r.content)) == 0,
            ),
        )).produce())

        assert len(artifacts) == 1
        assert artifacts[0].content == b'[{"id":1}]'

@pytest.mark.integration
class TestHTTPSourceIntegration:

    def test_fetches_real_csv(self):
        url = "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/iris.csv"
        source = HTTPSource(HTTPSourceConfig(url=url))
        artifacts = list(source.produce())
        assert len(artifacts) == 1
        artifact = artifacts[0]
        assert isinstance(artifact.content, bytes)
        assert len(artifact.content) > 0
        assert b"sepal_length" in artifact.content
        assert artifact.metadata["url"] == url
        assert artifact.metadata["status_code"] == 200
        assert artifact.metadata["source"] == "http"

    def test_jsonplaceholder_offset_pagination(self):
        import json
        from nexus.sources.http.http_config import PaginationConfig

        page = 0

        def get_params(response):
            nonlocal page
            if response is not None:
                page += 1
            return {"_page": page + 1, "_limit": 10}

        def has_more(response):
            return len(json.loads(response.content)) == 10

        source = HTTPSource(HTTPSourceConfig(
            url="https://jsonplaceholder.typicode.com/posts",
            pagination=PaginationConfig(
                get_params=get_params,
                has_more=has_more,
                is_empty=lambda r: len(json.loads(r.content)) == 0,
            ),
        ))
        artifacts = list(source.produce())

        assert len(artifacts) == 10
        for artifact in artifacts:
            rows = json.loads(artifact.content)
            assert len(rows) == 10
            assert all("id" in row for row in rows)

    def test_github_link_header_pagination(self):
        import json
        from nexus.sources.http.http_config import PaginationConfig

        page = 0
        max_pages = 3

        def get_params(response):
            nonlocal page
            if response is not None:
                page += 1
            return {"per_page": 10, "page": page + 1}

        def has_more(response):
            link = response.headers.get("link", "")
            return 'rel="next"' in link and page < max_pages - 1

        source = HTTPSource(HTTPSourceConfig(
            url="https://api.github.com/repos/python/cpython/commits",
            pagination=PaginationConfig(get_params=get_params, has_more=has_more),
        ))
        artifacts = list(source.produce())

        assert len(artifacts) == max_pages
        for artifact in artifacts:
            commits = json.loads(artifact.content)
            assert isinstance(commits, list)
            assert len(commits) == 10
            assert all("sha" in commit for commit in commits)
