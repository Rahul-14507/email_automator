"""Email Renderer Module - Renders HTML email templates with Jinja2."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from jinja2 import Environment, FileSystemLoader, TemplateNotFound

# Import path utilities for PyInstaller compatibility
try:
    from .utils.paths import get_templates_path
except ImportError:
    from src.utils.paths import get_templates_path

logger = logging.getLogger(__name__)


class EmailRendererError(Exception):
    """Custom exception for email rendering errors."""
    pass


class EmailRenderer:
    """Renders HTML email templates with personalization."""

    def __init__(
        self,
        template_dir: str = None,
        template_name: str = "email_template.html"
    ):
        """
        Initialize the email renderer.

        Args:
            template_dir: Directory containing email templates
            template_name: Name of the email template file
        """
        if template_dir is None:
            template_dir = get_templates_path()
        self.template_dir = Path(template_dir)
        self.template_name = template_name

        # Setup Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=True
        )

        # Verify template exists
        self._verify_template()

    def _verify_template(self) -> None:
        """Verify that the template file exists."""
        try:
            self.env.get_template(self.template_name)
        except TemplateNotFound:
            raise EmailRendererError(
                f"Template not found: {self.template_dir / self.template_name}"
            )

    def render(
        self,
        recipient_data: dict[str, Any],
        extra_context: Optional[dict[str, Any]] = None
    ) -> str:
        """
        Render the email template with recipient data.

        Args:
            recipient_data: Dictionary containing recipient information
            extra_context: Additional context variables for the template

        Returns:
            Rendered HTML string
        """
        try:
            template = self.env.get_template(self.template_name)

            # Build context
            context = {
                'name': recipient_data.get('name', 'Valued Customer'),
                'email': recipient_data.get('email', ''),
                'year': datetime.now().year,
                **recipient_data,  # Include all recipient data
                **(extra_context or {})
            }

            html = template.render(**context)
            logger.debug(f"Rendered email for {recipient_data.get('email')}")
            return html

        except Exception as e:
            logger.error(f"Failed to render email: {e}")
            raise EmailRendererError(f"Email rendering failed: {e}") from e

    def render_subject(
        self,
        subject_template: str,
        recipient_data: dict[str, Any]
    ) -> str:
        """
        Render the email subject with personalization.

        Args:
            subject_template: Subject line with optional {{placeholders}}
            recipient_data: Dictionary containing recipient information

        Returns:
            Rendered subject string
        """
        try:
            # Simple template rendering for subject
            template = self.env.from_string(subject_template)
            return template.render(**recipient_data)
        except Exception as e:
            logger.warning(f"Failed to render subject, using default: {e}")
            return subject_template
