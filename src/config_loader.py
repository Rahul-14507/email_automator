"""Configuration Loader Module - Loads and validates configuration."""

import os
import re
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

# Import path utilities for PyInstaller compatibility
try:
    from .utils.paths import get_config_path
except ImportError:
    from src.utils.paths import get_config_path


class ConfigError(Exception):
    """Custom exception for configuration errors."""
    pass


class ConfigLoader:
    """Loads configuration from YAML file with environment variable support."""

    def __init__(self, config_path: str = None):
        """
        Initialize the configuration loader.

        Args:
            config_path: Path to the YAML configuration file
        """
        if config_path is None:
            config_path = get_config_path()
        self.config_path = Path(config_path)

        # Load environment variables from .env file
        load_dotenv()

    def load(self) -> dict[str, Any]:
        """
        Load and process configuration.

        Returns:
            Configuration dictionary with resolved environment variables
        """
        if not self.config_path.exists():
            raise ConfigError(f"Configuration file not found: {self.config_path}")

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            # Resolve environment variables
            config = self._resolve_env_vars(config)

            # Validate required fields
            self._validate_config(config)

            return config

        except yaml.YAMLError as e:
            raise ConfigError(f"Invalid YAML in configuration: {e}")

    def _resolve_env_vars(self, obj: Any) -> Any:
        """Recursively resolve ${VAR} patterns in configuration."""
        if isinstance(obj, dict):
            return {k: self._resolve_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._resolve_env_vars(item) for item in obj]
        elif isinstance(obj, str):
            # Pattern to match ${VAR_NAME}
            pattern = r'\$\{([^}]+)\}'

            def replace_env(match):
                var_name = match.group(1)
                value = os.environ.get(var_name)
                if value is None:
                    return match.group(0)  # Keep original if not found
                return value

            return re.sub(pattern, replace_env, obj)
        return obj

    def _validate_config(self, config: dict) -> None:
        """Validate required configuration fields."""
        required_paths = [
            ('email', 'smtp', 'host'),
            ('email', 'smtp', 'port'),
        ]

        for path in required_paths:
            value = config
            for key in path:
                if not isinstance(value, dict) or key not in value:
                    raise ConfigError(
                        f"Missing required configuration: {'.'.join(path)}"
                    )
                value = value[key]

    def get_smtp_config(self, config: dict) -> dict:
        """Extract SMTP configuration."""
        smtp = config.get('email', {}).get('smtp', {})
        return {
            'smtp_host': smtp.get('host', 'smtp.gmail.com'),
            'smtp_port': smtp.get('port', 587),
            'username': os.environ.get('SMTP_USERNAME', ''),
            'password': os.environ.get('SMTP_PASSWORD', ''),
            'use_tls': smtp.get('use_tls', True),
            'sender_email': os.environ.get('SMTP_USERNAME', ''),
            'sender_name': config.get('email', {}).get('sender', {}).get('name', ''),
        }

    def get_throttling_config(self, config: dict) -> dict:
        """Extract throttling configuration."""
        throttling = config.get('throttling', {})
        return {
            'max_emails_per_minute': throttling.get('max_emails_per_minute', 30),
            'batch_size': throttling.get('batch_size', 10),
            'delay_between_batches': throttling.get('delay_between_batches_seconds', 5),
        }

    def get_pdf_config(self, config: dict) -> dict:
        """Extract PDF/certificate generation configuration."""
        pdf = config.get('pdf', {})
        branding = pdf.get('branding', {})
        certificate = pdf.get('certificate', {})
        return {
            'output_dir': pdf.get('output_dir', './output/pdfs'),
            'delete_after_send': pdf.get('delete_after_send', True),
            'template_path': pdf.get('template_path', './certificate_template.docx'),
            'company_name': branding.get('company_name', 'Hack With India'),
            'primary_color': branding.get('primary_color', '#0A2540'),
            'logo_path': branding.get('logo_path'),
            'course_name': certificate.get('course_name', 'Hack With India Hackathon'),
            'given_by': certificate.get('given_by', 'Hack With India Team'),
        }

    def get_retry_config(self, config: dict) -> dict:
        """Extract retry configuration."""
        retry = config.get('retry', {})
        return {
            'retry_attempts': retry.get('max_attempts', 3),
            'retry_delay': retry.get('delay_seconds', 5),
        }
