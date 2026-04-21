from dataclasses import dataclass

@dataclass
class GoogleSheetsSourceConfig:

    spreadsheet_id: str
    credentials_path: str | None = None
    worksheet: str | None = None
