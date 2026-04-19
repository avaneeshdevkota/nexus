import pytest
import respx
import httpx
from httpx import Response

from sources.http.http_config import HTTPSourceConfig
from sources.http.http_source import HTTPSource
from artifact import Artifact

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
