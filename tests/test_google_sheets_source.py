import pytest
import respx
from httpx import Response
from unittest.mock import MagicMock, patch

from nexus.artifact import Artifact
from nexus.sources.google_sheets.google_sheets_config import GoogleSheetsSourceConfig
from nexus.sources.google_sheets.google_sheets_source import GoogleSheetsSource

SPREADSHEET_ID = "abc123"
CREDENTIALS_PATH = "service_account.json"
ROWS = [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]
CSV_BYTES = b"name,age\nAlice,30\nBob,25\n"
EXPORT_URL = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export"


def make_config(worksheet: str | None = None, credentials_path: str | None = None) -> GoogleSheetsSourceConfig:
    return GoogleSheetsSourceConfig(
        spreadsheet_id=SPREADSHEET_ID,
        credentials_path=credentials_path,
        worksheet=worksheet,
    )


def make_mock_gspread_client(rows: list[dict], worksheet_title: str = "Sheet1") -> MagicMock:
    ws = MagicMock()
    ws.get_all_records.return_value = rows
    ws.title = worksheet_title

    spreadsheet = MagicMock()
    spreadsheet.worksheet.return_value = ws
    spreadsheet.get_worksheet.return_value = ws

    client = MagicMock()
    client.open_by_key.return_value = spreadsheet
    return client


@patch("nexus.sources.google_sheets.google_sheets_source.gspread.service_account")
class TestGoogleSheetsSourceAuthenticatedFetch:

    def test_yields_one_artifact(self, mock_sa):
        mock_sa.return_value = make_mock_gspread_client(ROWS)
        artifacts = list(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())
        assert len(artifacts) == 1

    def test_artifact_content_is_rows(self, mock_sa):
        mock_sa.return_value = make_mock_gspread_client(ROWS)
        artifact = next(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())
        assert artifact.content == ROWS

    def test_metadata_source_is_google_sheets(self, mock_sa):
        mock_sa.return_value = make_mock_gspread_client(ROWS)
        artifact = next(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())
        assert artifact.metadata["source"] == "google_sheets"

    def test_metadata_contains_spreadsheet_id(self, mock_sa):
        mock_sa.return_value = make_mock_gspread_client(ROWS)
        artifact = next(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())
        assert artifact.metadata["spreadsheet_id"] == SPREADSHEET_ID

    def test_metadata_contains_worksheet_title(self, mock_sa):
        mock_sa.return_value = make_mock_gspread_client(ROWS, worksheet_title="Data")
        artifact = next(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())
        assert artifact.metadata["worksheet"] == "Data"

    def test_uses_named_worksheet_when_specified(self, mock_sa):
        client = make_mock_gspread_client(ROWS)
        mock_sa.return_value = client
        list(GoogleSheetsSource(make_config(worksheet="MyTab", credentials_path=CREDENTIALS_PATH)).produce())
        client.open_by_key.return_value.worksheet.assert_called_once_with("MyTab")

    def test_uses_first_worksheet_when_none(self, mock_sa):
        client = make_mock_gspread_client(ROWS)
        mock_sa.return_value = client
        list(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())
        client.open_by_key.return_value.get_worksheet.assert_called_once_with(0)

    def test_credentials_path_passed_to_service_account(self, mock_sa):
        mock_sa.return_value = make_mock_gspread_client(ROWS)
        list(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())
        mock_sa.assert_called_once_with(filename=CREDENTIALS_PATH)

    def test_empty_sheet_yields_empty_content(self, mock_sa):
        mock_sa.return_value = make_mock_gspread_client([])
        artifact = next(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())
        assert artifact.content == []


class TestGoogleSheetsSourceUnauthenticatedFetch:

    @respx.mock
    def test_yields_one_artifact(self):
        respx.get(EXPORT_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifacts = list(GoogleSheetsSource(make_config()).produce())
        assert len(artifacts) == 1

    @respx.mock
    def test_artifact_content_is_rows(self):
        respx.get(EXPORT_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(GoogleSheetsSource(make_config()).produce())
        assert artifact.content == ROWS

    @respx.mock
    def test_metadata_source_is_google_sheets(self):
        respx.get(EXPORT_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(GoogleSheetsSource(make_config()).produce())
        assert artifact.metadata["source"] == "google_sheets"

    @respx.mock
    def test_metadata_contains_spreadsheet_id(self):
        respx.get(EXPORT_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(GoogleSheetsSource(make_config()).produce())
        assert artifact.metadata["spreadsheet_id"] == SPREADSHEET_ID

    @respx.mock
    def test_worksheet_title_defaults_to_sheet1(self):
        respx.get(EXPORT_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(GoogleSheetsSource(make_config()).produce())
        assert artifact.metadata["worksheet"] == "Sheet1"

    @respx.mock
    def test_worksheet_name_used_in_metadata(self):
        respx.get(EXPORT_URL).mock(return_value=Response(200, content=CSV_BYTES))
        artifact = next(GoogleSheetsSource(make_config(worksheet="Data")).produce())
        assert artifact.metadata["worksheet"] == "Data"

    @respx.mock
    def test_worksheet_name_sent_as_param(self):
        route = respx.get(EXPORT_URL).mock(return_value=Response(200, content=CSV_BYTES))
        list(GoogleSheetsSource(make_config(worksheet="Data")).produce())
        assert route.calls[0].request.url.params["sheet"] == "Data"

    @respx.mock
    def test_empty_sheet_yields_empty_content(self):
        respx.get(EXPORT_URL).mock(return_value=Response(200, content=b"name,age\n"))
        artifact = next(GoogleSheetsSource(make_config()).produce())
        assert artifact.content == []

    @respx.mock
    def test_forbidden_raises_http_error(self):
        import httpx
        respx.get(EXPORT_URL).mock(return_value=Response(403))
        with pytest.raises(httpx.HTTPStatusError):
            list(GoogleSheetsSource(make_config()).produce())

    @respx.mock
    def test_not_found_raises_http_error(self):
        import httpx
        respx.get(EXPORT_URL).mock(return_value=Response(404))
        with pytest.raises(httpx.HTTPStatusError):
            list(GoogleSheetsSource(make_config()).produce())


@patch("nexus.sources.google_sheets.google_sheets_source.gspread.service_account")
class TestGoogleSheetsSourceErrors:

    def test_spreadsheet_not_found_raises(self, mock_sa):
        import gspread
        client = MagicMock()
        client.open_by_key.side_effect = gspread.exceptions.SpreadsheetNotFound
        mock_sa.return_value = client
        with pytest.raises(gspread.exceptions.SpreadsheetNotFound):
            list(GoogleSheetsSource(make_config(credentials_path=CREDENTIALS_PATH)).produce())

    def test_worksheet_not_found_raises(self, mock_sa):
        import gspread
        spreadsheet = MagicMock()
        spreadsheet.worksheet.side_effect = gspread.exceptions.WorksheetNotFound
        client = MagicMock()
        client.open_by_key.return_value = spreadsheet
        mock_sa.return_value = client
        with pytest.raises(gspread.exceptions.WorksheetNotFound):
            list(GoogleSheetsSource(make_config(worksheet="Missing", credentials_path=CREDENTIALS_PATH)).produce())
