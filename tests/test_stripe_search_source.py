import pytest
from unittest.mock import MagicMock, patch

from nexus.artifact import Artifact
from nexus.sources.stripe.stripe_search_config import StripeSearchSourceConfig
from nexus.sources.stripe.stripe_search_source import StripeSearchSource

API_KEY = "sk_test_fake"
QUERY = 'email:"alice@example.com"'


def make_config(
    resource: str = "Customer",
    query: str | list[str] = QUERY,
    operator: str = "AND",
    params: dict | None = None,
) -> StripeSearchSourceConfig:
    return StripeSearchSourceConfig(
        api_key=API_KEY,
        resource=resource,
        query=query,
        operator=operator,
        params=params or {},
    )


def make_stripe_object(data: dict) -> MagicMock:
    obj = MagicMock()
    obj.to_dict.return_value = data
    return obj


def make_mock_client(objects: list[dict], resource_attr: str = "customers") -> MagicMock:
    stripe_objects = [make_stripe_object(o) for o in objects]

    search_result = MagicMock()
    search_result.auto_paging_iter.return_value = iter(stripe_objects)

    resource = MagicMock()
    resource.search.return_value = search_result

    v1 = MagicMock()
    setattr(v1, resource_attr, resource)

    client = MagicMock()
    client.v1 = v1
    return client


@patch("nexus.sources.stripe.stripe_search_source.stripe.StripeClient")
class TestStripeSearchSourceProduces:

    def test_yields_one_artifact(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifacts = list(StripeSearchSource(make_config()).produce())
        assert len(artifacts) == 1

    def test_artifact_content_is_list_of_dicts(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}, {"id": "cus_2"}])
        artifact = next(StripeSearchSource(make_config()).produce())
        assert artifact.content == [{"id": "cus_1"}, {"id": "cus_2"}]

    def test_artifact_is_artifact_instance(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifact = next(StripeSearchSource(make_config()).produce())
        assert isinstance(artifact, Artifact)

    def test_metadata_source_is_stripe(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifact = next(StripeSearchSource(make_config()).produce())
        assert artifact.metadata["source"] == "stripe"

    def test_metadata_contains_resource(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifact = next(StripeSearchSource(make_config(resource="Customer")).produce())
        assert artifact.metadata["resource"] == "Customer"

    def test_metadata_contains_query(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifact = next(StripeSearchSource(make_config(query=QUERY)).produce())
        assert artifact.metadata["query"] == QUERY

    def test_query_passed_to_search(self, mock_client_cls):
        client = make_mock_client([])
        mock_client_cls.return_value = client
        list(StripeSearchSource(make_config(query=QUERY)).produce())
        call_args = client.v1.customers.search.call_args[0][0]
        assert call_args["query"] == QUERY

    def test_extra_params_merged_into_search(self, mock_client_cls):
        client = make_mock_client([])
        mock_client_cls.return_value = client
        list(StripeSearchSource(make_config(params={"limit": 10})).produce())
        call_args = client.v1.customers.search.call_args[0][0]
        assert call_args["limit"] == 10
        assert call_args["query"] == QUERY

    def test_empty_results_yields_empty_content(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([])
        artifact = next(StripeSearchSource(make_config()).produce())
        assert artifact.content == []

    def test_api_key_passed_to_client(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([])
        list(StripeSearchSource(make_config()).produce())
        mock_client_cls.assert_called_once_with(API_KEY)

    def test_charge_resource_uses_charges(self, mock_client_cls):
        client = make_mock_client([{"id": "ch_1"}], resource_attr="charges")
        mock_client_cls.return_value = client
        artifact = next(StripeSearchSource(make_config(resource="Charge", query='amount>1000')).produce())
        assert artifact.content == [{"id": "ch_1"}]
        assert artifact.metadata["resource"] == "Charge"

    def test_multiple_results_all_included(self, mock_client_cls):
        objects = [{"id": f"cus_{i}"} for i in range(5)]
        mock_client_cls.return_value = make_mock_client(objects)
        artifact = next(StripeSearchSource(make_config()).produce())
        assert len(artifact.content) == 5

    def test_list_query_joined_with_and(self, mock_client_cls):
        client = make_mock_client([])
        mock_client_cls.return_value = client
        queries = ['email:"foo@bar.com"', 'name:"Alice"']
        list(StripeSearchSource(make_config(query=queries, operator="AND")).produce())
        call_args = client.v1.customers.search.call_args[0][0]
        assert call_args["query"] == 'email:"foo@bar.com" AND name:"Alice"'

    def test_list_query_joined_with_or(self, mock_client_cls):
        client = make_mock_client([])
        mock_client_cls.return_value = client
        queries = ['email:"foo@bar.com"', 'email:"bar@baz.com"']
        list(StripeSearchSource(make_config(query=queries, operator="OR")).produce())
        call_args = client.v1.customers.search.call_args[0][0]
        assert call_args["query"] == 'email:"foo@bar.com" OR email:"bar@baz.com"'

    def test_string_query_used_as_is(self, mock_client_cls):
        client = make_mock_client([])
        mock_client_cls.return_value = client
        list(StripeSearchSource(make_config(query='email:"foo@bar.com"')).produce())
        call_args = client.v1.customers.search.call_args[0][0]
        assert call_args["query"] == 'email:"foo@bar.com"'

    def test_list_query_reflected_in_metadata(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        queries = ['email:"foo@bar.com"', 'name:"Alice"']
        artifact = next(StripeSearchSource(make_config(query=queries)).produce())
        assert artifact.metadata["query"] == 'email:"foo@bar.com" AND name:"Alice"'

    def test_single_item_list_query(self, mock_client_cls):
        client = make_mock_client([])
        mock_client_cls.return_value = client
        list(StripeSearchSource(make_config(query=['email:"foo@bar.com"'])).produce())
        call_args = client.v1.customers.search.call_args[0][0]
        assert call_args["query"] == 'email:"foo@bar.com"'


@patch("nexus.sources.stripe.stripe_search_source.stripe.StripeClient")
class TestStripeSearchSourceErrors:

    def test_authentication_error_propagates(self, mock_client_cls):
        import stripe
        client = MagicMock()
        client.v1.customers.search.side_effect = stripe.AuthenticationError("Invalid API key")
        mock_client_cls.return_value = client
        with pytest.raises(stripe.AuthenticationError):
            list(StripeSearchSource(make_config()).produce())

    def test_invalid_request_error_propagates(self, mock_client_cls):
        import stripe
        client = MagicMock()
        client.v1.customers.search.side_effect = stripe.InvalidRequestError("Invalid query", param="query")
        mock_client_cls.return_value = client
        with pytest.raises(stripe.InvalidRequestError):
            list(StripeSearchSource(make_config()).produce())
