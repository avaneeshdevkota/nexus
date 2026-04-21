import csv
import io
from collections.abc import Iterator

import gspread
import httpx

from nexus.artifact import Artifact
from nexus.sources.base import Source
from nexus.sources.google_sheets.google_sheets_config import GoogleSheetsSourceConfig

class GoogleSheetsSource(Source):

    def __init__(self, config: GoogleSheetsSourceConfig) -> None:

        self.config = config

    def _fetch_authenticated(self) -> tuple[list[dict], str]:

        assert self.config.credentials_path is not None
        client = gspread.service_account(filename = self.config.credentials_path)
        spreadsheet = client.open_by_key(self.config.spreadsheet_id)

        ws = (
            spreadsheet.worksheet(self.config.worksheet)
            if self.config.worksheet
            else spreadsheet.get_worksheet(0)
        )

        return ws.get_all_records(), ws.title

    def _fetch_unauthenticated(self) -> tuple[list[dict], str]:

        params: dict = {"format": "csv"}

        if self.config.worksheet:
            params["sheet"] = self.config.worksheet

        url = f"https://docs.google.com/spreadsheets/d/{self.config.spreadsheet_id}/export"
        response = httpx.get(url, params=params, follow_redirects=True)
        response.raise_for_status()

        rows = list(csv.DictReader(io.StringIO(response.text)))
        worksheet_title = self.config.worksheet or "Sheet1"
        return rows, worksheet_title

    def produce(self) -> Iterator[Artifact]:

        if self.config.credentials_path:
            rows, worksheet_title = self._fetch_authenticated()

        else:
            rows, worksheet_title = self._fetch_unauthenticated()

        yield Artifact(
            content = rows,
            metadata = {
                "source": "google_sheets",
                "spreadsheet_id": self.config.spreadsheet_id,
                "worksheet": worksheet_title,
            },
        )
