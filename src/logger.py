"""Logging Configuration Module - Sets up structured logging for the application."""

import logging
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


def setup_logging(
    log_file: Optional[str] = None,
    log_level: str = "INFO",
    max_size_mb: int = 10,
    backup_count: int = 5,
    log_to_console: bool = True
) -> logging.Logger:
    """
    Configure logging for the application.

    Args:
        log_file: Path to log file (None for console only)
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        max_size_mb: Maximum log file size before rotation
        backup_count: Number of backup files to keep
        log_to_console: Whether to also log to console

    Returns:
        Configured root logger
    """
    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Clear existing handlers
    root_logger.handlers.clear()

    # Log format
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console handler
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=max_size_mb * 1024 * 1024,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    return root_logger


class EmailLog:
    """Structured logging for email operations."""

    def __init__(self, log_file: str = "./logs/email_results.csv"):
        """
        Initialize the email log.

        Args:
            log_file: Path to CSV log file
        """
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        # Create header if file doesn't exist
        if not self.log_file.exists():
            self._write_header()

    def _write_header(self) -> None:
        """Write CSV header."""
        with open(self.log_file, 'w', encoding='utf-8') as f:
            f.write("timestamp,email,status,error_message\n")

    def log_success(self, email: str) -> None:
        """Log successful email send."""
        self._write_entry(email, "SUCCESS", "")

    def log_failure(self, email: str, error: str) -> None:
        """Log failed email send."""
        # Sanitize error message for CSV
        error = error.replace('"', "'").replace('\n', ' ')
        self._write_entry(email, "FAILED", error)

    def log_skip(self, email: str, reason: str) -> None:
        """Log skipped email."""
        reason = reason.replace('"', "'").replace('\n', ' ')
        self._write_entry(email, "SKIPPED", reason)

    def _write_entry(self, email: str, status: str, message: str) -> None:
        """Write a log entry."""
        timestamp = datetime.now().isoformat()
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(f'{timestamp},"{email}",{status},"{message}"\n')
