"""Data Parser Module - Handles CSV, Excel, and JSON input files."""

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


class DataParserError(Exception):
    """Custom exception for data parsing errors."""
    pass


class DataParser:
    """Parses input data from CSV, Excel, or JSON files."""

    SUPPORTED_FORMATS = {'.csv', '.xlsx', '.xls', '.json'}

    def __init__(self, file_path: str):
        """
        Initialize the data parser.

        Args:
            file_path: Path to the input file (CSV, Excel, or JSON)
        """
        self.file_path = Path(file_path)
        self._validate_file()

    def _validate_file(self) -> None:
        """Validate that the file exists and has a supported format."""
        if not self.file_path.exists():
            raise DataParserError(f"File not found: {self.file_path}")

        if self.file_path.suffix.lower() not in self.SUPPORTED_FORMATS:
            raise DataParserError(
                f"Unsupported file format: {self.file_path.suffix}. "
                f"Supported formats: {', '.join(self.SUPPORTED_FORMATS)}"
            )

    def parse(self) -> list[dict[str, Any]]:
        """
        Parse the input file and return a list of recipient dictionaries.

        Returns:
            List of dictionaries, each containing recipient data
        """
        suffix = self.file_path.suffix.lower()

        try:
            if suffix == '.csv':
                return self._parse_csv()
            elif suffix in {'.xlsx', '.xls'}:
                return self._parse_excel()
            elif suffix == '.json':
                return self._parse_json()
        except Exception as e:
            raise DataParserError(f"Error parsing file: {e}") from e

    def _parse_csv(self) -> list[dict[str, Any]]:
        """Parse CSV file with automatic encoding detection."""
        logger.info(f"Parsing CSV file: {self.file_path}")

        # Try different encodings (Windows often uses utf-16 or cp1252)
        encodings = ['utf-8', 'utf-8-sig', 'utf-16', 'cp1252', 'latin-1']

        for encoding in encodings:
            try:
                df = pd.read_csv(self.file_path, encoding=encoding)
                logger.debug(f"Successfully parsed with encoding: {encoding}")
                return self._dataframe_to_records(df)
            except (UnicodeDecodeError, UnicodeError):
                continue

        # Fallback: let pandas guess
        df = pd.read_csv(self.file_path)
        return self._dataframe_to_records(df)

    def _parse_excel(self) -> list[dict[str, Any]]:
        """Parse Excel file."""
        logger.info(f"Parsing Excel file: {self.file_path}")
        df = pd.read_excel(self.file_path)
        return self._dataframe_to_records(df)

    def _parse_json(self) -> list[dict[str, Any]]:
        """Parse JSON file."""
        logger.info(f"Parsing JSON file: {self.file_path}")

        # Try utf-8-sig first to handle BOM
        for encoding in ['utf-8-sig', 'utf-8', 'utf-16']:
            try:
                with open(self.file_path, 'r', encoding=encoding) as f:
                    data = json.load(f)
                break
            except (UnicodeDecodeError, UnicodeError):
                continue
        else:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

        if isinstance(data, list):
            return data
        elif isinstance(data, dict) and 'recipients' in data:
            return data['recipients']
        else:
            raise DataParserError(
                "JSON must be a list of recipients or an object with 'recipients' key"
            )

    def _dataframe_to_records(self, df: pd.DataFrame) -> list[dict[str, Any]]:
        """Convert DataFrame to list of dictionaries."""
        # Normalize column names to lowercase
        df.columns = df.columns.str.lower().str.strip()

        # Replace NaN with None
        df = df.where(pd.notnull(df), None)

        records = df.to_dict(orient='records')
        logger.info(f"Parsed {len(records)} records from file")
        return records
