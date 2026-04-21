import pytest
from unittest.mock import MagicMock, patch

from nexus.artifact import Artifact
from nexus.sources.stripe.stripe_config import StripeSourceConfig
from nexus.sources.stripe.stripe_source import StripeSource

API_KEY = "sk_test_fake"


def make_config(resource: str = "Customer", params: dict | None = None) -> StripeSourceConfig:
    return StripeSourceConfig(
        api_key=API_KEY,
        resource=resource,
        params=params or {},
    )


def make_stripe_object(data: dict) -> MagicMock:
    obj = MagicMock()
    obj.to_dict.return_value = data
    return obj


def make_mock_client(objects: list[dict], resource_attr: str = "customers") -> MagicMock:
    stripe_objects = [make_stripe_object(o) for o in objects]

    list_result = MagicMock()
    list_result.auto_paging_iter.return_value = iter(stripe_objects)

    resource = MagicMock()
    resource.list.return_value = list_result

    v1 = MagicMock()
    setattr(v1, resource_attr, resource)

    client = MagicMock()
    client.v1 = v1
    return client


@patch("nexus.sources.stripe.stripe_source.stripe.StripeClient")
class TestStripeSourceProduces:

    def test_yields_one_artifact(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifacts = list(StripeSource(make_config()).produce())
        assert len(artifacts) == 1

    def test_artifact_content_is_list_of_dicts(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}, {"id": "cus_2"}])
        artifact = next(StripeSource(make_config()).produce())
        assert artifact.content == [{"id": "cus_1"}, {"id": "cus_2"}]

    def test_artifact_is_artifact_instance(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifact = next(StripeSource(make_config()).produce())
        assert isinstance(artifact, Artifact)

    def test_metadata_source_is_stripe(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifact = next(StripeSource(make_config()).produce())
        assert artifact.metadata["source"] == "stripe"

    def test_metadata_contains_resource(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([{"id": "cus_1"}])
        artifact = next(StripeSource(make_config(resource="Customer")).produce())
        assert artifact.metadata["resource"] == "Customer"

    def test_empty_resource_yields_empty_content(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([])
        artifact = next(StripeSource(make_config()).produce())
        assert artifact.content == []

    def test_api_key_passed_to_client(self, mock_client_cls):
        mock_client_cls.return_value = make_mock_client([])
        list(StripeSource(make_config()).produce())
        mock_client_cls.assert_called_once_with(API_KEY)

    def test_params_passed_to_list(self, mock_client_cls):
        client = make_mock_client([])
        mock_client_cls.return_value = client
        params = {"limit": 10}
        list(StripeSource(make_config(params=params)).produce())
        client.v1.customers.list.assert_called_once_with(params)

    def test_multiple_objects_all_included(self, mock_client_cls):
        objects = [{"id": f"cus_{i}"} for i in range(5)]
        mock_client_cls.return_value = make_mock_client(objects)
        artifact = next(StripeSource(make_config()).produce())
        assert len(artifact.content) == 5

    def test_to_dict_called_on_each_object(self, mock_client_cls):
        stripe_obj = make_stripe_object({"id": "cus_1"})
        list_result = MagicMock()
        list_result.auto_paging_iter.return_value = iter([stripe_obj])
        resource = MagicMock()
        resource.list.return_value = list_result
        v1 = MagicMock()
        v1.customers = resource
        client = MagicMock()
        client.v1 = v1
        mock_client_cls.return_value = client

        list(StripeSource(make_config()).produce())
        stripe_obj.to_dict.assert_called_once()

    def test_charge_resource(self, mock_client_cls):
        client = make_mock_client([{"id": "ch_1"}], resource_attr="charges")
        mock_client_cls.return_value = client
        artifact = next(StripeSource(make_config(resource="Charge")).produce())
        assert artifact.content == [{"id": "ch_1"}]
        assert artifact.metadata["resource"] == "Charge"


@patch("nexus.sources.stripe.stripe_source.stripe.StripeClient")
class TestStripeSourceErrors:

    def test_authentication_error_propagates(self, mock_client_cls):
        import stripe
        client = MagicMock()
        client.v1.customers.list.side_effect = stripe.AuthenticationError("Invalid API key")
        mock_client_cls.return_value = client
        with pytest.raises(stripe.AuthenticationError):
            list(StripeSource(make_config()).produce())

    def test_rate_limit_error_propagates(self, mock_client_cls):
        import stripe
        client = MagicMock()
        client.v1.customers.list.side_effect = stripe.RateLimitError("Too many requests")
        mock_client_cls.return_value = client
        with pytest.raises(stripe.RateLimitError):
            list(StripeSource(make_config()).produce())
