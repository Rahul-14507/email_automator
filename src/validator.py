"""Data Validator Module - Validates recipient data."""

import logging
import re
from dataclasses import dataclass, field
from typing import Any

from email_validator import EmailNotValidError, validate_email

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of validation for a single record."""
    is_valid: bool
    record: dict[str, Any]
    errors: list[str] = field(default_factory=list)


@dataclass
class BatchValidationResult:
    """Result of validation for a batch of records."""
    valid_records: list[dict[str, Any]]
    invalid_records: list[ValidationResult]
    duplicate_emails: set[str]
    total_records: int

    @property
    def valid_count(self) -> int:
        return len(self.valid_records)

    @property
    def invalid_count(self) -> int:
        return len(self.invalid_records)


class DataValidator:
    """Validates recipient data for email sending."""

    def __init__(self, required_fields: list[str] = None):
        """
        Initialize the validator.

        Args:
            required_fields: List of required field names (default: ['name', 'email'])
        """
        self.required_fields = required_fields or ['name', 'email']

    def validate_batch(self, records: list[dict[str, Any]]) -> BatchValidationResult:
        """
        Validate a batch of records.

        Args:
            records: List of recipient dictionaries

        Returns:
            BatchValidationResult with valid/invalid records and duplicates
        """
        valid_records = []
        invalid_records = []
        seen_emails = set()
        duplicate_emails = set()

        for idx, record in enumerate(records):
            result = self.validate_record(record, idx + 1)

            if result.is_valid:
                email = record.get('email', '').lower().strip()

                # Check for duplicates
                if email in seen_emails:
                    duplicate_emails.add(email)
                    result.is_valid = False
                    result.errors.append(f"Duplicate email: {email}")
                    invalid_records.append(result)
                    logger.warning(f"Row {idx + 1}: Duplicate email '{email}'")
                else:
                    seen_emails.add(email)
                    valid_records.append(record)
            else:
                invalid_records.append(result)
                for error in result.errors:
                    logger.warning(f"Row {idx + 1}: {error}")

        logger.info(
            f"Validation complete: {len(valid_records)} valid, "
            f"{len(invalid_records)} invalid, {len(duplicate_emails)} duplicates"
        )

        return BatchValidationResult(
            valid_records=valid_records,
            invalid_records=invalid_records,
            duplicate_emails=duplicate_emails,
            total_records=len(records)
        )

    def validate_record(self, record: dict[str, Any], row_num: int = 0) -> ValidationResult:
        """
        Validate a single record.

        Args:
            record: Recipient dictionary
            row_num: Row number for error messages

        Returns:
            ValidationResult with validation status and errors
        """
        errors = []

        # Check required fields
        for field_name in self.required_fields:
            value = record.get(field_name)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(f"Missing required field: {field_name}")

        # Validate email format
        email = record.get('email')
        if email:
            email_errors = self._validate_email(email)
            errors.extend(email_errors)

        # Validate name
        name = record.get('name')
        if name:
            name_errors = self._validate_name(name)
            errors.extend(name_errors)

        return ValidationResult(
            is_valid=len(errors) == 0,
            record=record,
            errors=errors
        )

    def _validate_email(self, email: str) -> list[str]:
        """Validate email format using RFC-compliant validation."""
        errors = []
        try:
            # Normalize and validate email
            validated = validate_email(email.strip(), check_deliverability=False)
            # Update the record with normalized email
        except EmailNotValidError as e:
            errors.append(f"Invalid email '{email}': {str(e)}")
        return errors

    def _validate_name(self, name: str) -> list[str]:
        """Validate name field."""
        errors = []
        name = str(name).strip()

        if len(name) < 2:
            errors.append(f"Name too short: '{name}'")

        # Check for suspicious patterns (optional)
        if re.match(r'^[\d\W]+$', name):
            errors.append(f"Name contains only numbers or special characters: '{name}'")

        return errors
