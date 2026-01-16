"""PDF Generator Module - Creates personalized certificate PDFs for each recipient."""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER, landscape
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

logger = logging.getLogger(__name__)


class PDFGeneratorError(Exception):
    """Custom exception for PDF generation errors."""
    pass


class PDFGenerator:
    """Generates personalized certificate PDFs for recipients."""

    def __init__(
        self,
        output_dir: str = "./output/pdfs",
        company_name: str = "Company XYZ",
        primary_color: str = "#0A2540",
        logo_path: Optional[str] = None,
        course_name: str = "Hack With India Hackathon",
        given_by: str = "Hack With India Team"
    ):
        """
        Initialize the PDF generator.

        Args:
            output_dir: Directory to save generated PDFs
            company_name: Company name for branding
            primary_color: Primary color (hex) for accents
            logo_path: Optional path to company logo
            course_name: Name of the course/program for the certificate
            given_by: Name of the person/organization giving the certificate
        """
        self.output_dir = Path(output_dir)
        self.company_name = company_name
        self.primary_color = self._hex_to_rgb(primary_color)
        self.logo_path = logo_path
        self.course_name = course_name
        self.given_by = given_by

        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _hex_to_rgb(self, hex_color: str) -> tuple:
        """Convert hex color to RGB tuple (0-1 range)."""
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255
        g = int(hex_color[2:4], 16) / 255
        b = int(hex_color[4:6], 16) / 255
        return (r, g, b)

    def generate(self, recipient_data: dict[str, Any]) -> str:
        """
        Generate a personalized certificate PDF for a recipient.

        Args:
            recipient_data: Dictionary containing recipient information

        Returns:
            Path to the generated PDF file
        """
        name = recipient_data.get('name', 'Unknown')

        # Generate safe filename
        safe_name = self._sanitize_filename(name)
        filename = f"{safe_name}.pdf"
        filepath = self.output_dir / filename

        try:
            # Create landscape letter size certificate
            page_width, page_height = landscape(LETTER)
            c = canvas.Canvas(str(filepath), pagesize=landscape(LETTER))

            # Draw the certificate
            self._draw_border(c, page_width, page_height)
            self._draw_certificate_content(c, page_width, page_height, recipient_data)

            c.save()
            logger.info(f"Generated certificate: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Failed to generate certificate for {name}: {e}")
            raise PDFGeneratorError(f"Certificate generation failed: {e}") from e

    def _draw_border(self, c: canvas.Canvas, width: float, height: float) -> None:
        """Draw decorative border around the certificate."""
        margin = 30
        border_width = 3

        # Outer border
        c.setStrokeColorRGB(0.4, 0.4, 0.4)
        c.setLineWidth(border_width)
        c.rect(margin, margin, width - 2 * margin, height - 2 * margin)

        # Inner decorative border
        inner_margin = 45
        c.setLineWidth(1)
        c.setStrokeColorRGB(0.6, 0.6, 0.6)
        c.rect(inner_margin, inner_margin, width - 2 * inner_margin, height - 2 * inner_margin)

        # Draw corner decorations
        self._draw_corner_decorations(c, width, height, margin)

        # Draw guilloche pattern (decorative wavy border)
        self._draw_guilloche_border(c, width, height)

    def _draw_corner_decorations(self, c: canvas.Canvas, width: float, height: float, margin: float) -> None:
        """Draw decorative corners."""
        corner_size = 20
        c.setStrokeColorRGB(0.5, 0.5, 0.5)
        c.setLineWidth(2)

        # Top-left corner
        c.line(margin, height - margin - corner_size, margin, height - margin)
        c.line(margin, height - margin, margin + corner_size, height - margin)

        # Top-right corner
        c.line(width - margin - corner_size, height - margin, width - margin, height - margin)
        c.line(width - margin, height - margin, width - margin, height - margin - corner_size)

        # Bottom-left corner
        c.line(margin, margin, margin, margin + corner_size)
        c.line(margin, margin, margin + corner_size, margin)

        # Bottom-right corner
        c.line(width - margin - corner_size, margin, width - margin, margin)
        c.line(width - margin, margin, width - margin, margin + corner_size)

    def _draw_guilloche_border(self, c: canvas.Canvas, width: float, height: float) -> None:
        """Draw a subtle guilloche-style pattern inside the border."""
        import math

        c.setStrokeColorRGB(0.85, 0.85, 0.85)
        c.setLineWidth(0.5)

        margin = 50
        inner_margin = 60

        # Draw wavy lines along borders
        amplitude = 3
        frequency = 0.05

        # Top border pattern
        path = c.beginPath()
        for x in range(int(inner_margin), int(width - inner_margin), 2):
            y = height - margin - 5 + amplitude * math.sin(x * frequency)
            if x == int(inner_margin):
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        c.drawPath(path)

        # Bottom border pattern
        path = c.beginPath()
        for x in range(int(inner_margin), int(width - inner_margin), 2):
            y = margin + 5 + amplitude * math.sin(x * frequency)
            if x == int(inner_margin):
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        c.drawPath(path)

    def _draw_certificate_content(
        self,
        c: canvas.Canvas,
        width: float,
        height: float,
        data: dict[str, Any]
    ) -> None:
        """Draw the certificate text content."""
        center_x = width / 2
        name = data.get('name', 'Unknown')
        course = data.get('course_name', self.course_name)
        given_by = data.get('given_by', self.given_by)

        # Get current date
        now = datetime.now()
        day = now.day
        month = now.strftime("%B")
        year = now.year

        # Title: "Certificate of Completion"
        c.setFillColorRGB(0.1, 0.1, 0.1)
        c.setFont("Times-Bold", 42)
        c.drawCentredString(center_x, height - 120, "Certificate of Completion")

        # Decorative line under title
        c.setStrokeColorRGB(0.3, 0.3, 0.3)
        c.setLineWidth(1)
        c.line(center_x - 180, height - 135, center_x + 180, height - 135)

        # "This Certifies That"
        c.setFont("Times-Italic", 20)
        c.setFillColorRGB(0.2, 0.2, 0.2)
        c.drawCentredString(center_x, height - 175, "This Certifies That")

        # Participant Name (larger, prominent)
        c.setFont("Times-Bold", 32)
        c.setFillColorRGB(0, 0, 0)
        c.drawCentredString(center_x, height - 230, name)

        # Line under name
        name_width = c.stringWidth(name, "Times-Bold", 32)
        line_width = max(name_width + 40, 300)
        c.setStrokeColorRGB(0.3, 0.3, 0.3)
        c.setLineWidth(1)
        c.line(center_x - line_width / 2, height - 245, center_x + line_width / 2, height - 245)

        # "has completed the requirements of"
        c.setFont("Times-Roman", 16)
        c.setFillColorRGB(0.2, 0.2, 0.2)
        c.drawCentredString(center_x, height - 280, "has completed the requirements of")

        # Course/Program Name
        c.setFont("Times-Bold", 24)
        c.setFillColorRGB(0, 0, 0)
        c.drawCentredString(center_x, height - 320, course)

        # Line under course name
        course_width = c.stringWidth(course, "Times-Bold", 24)
        line_width = max(course_width + 40, 300)
        c.line(center_x - line_width / 2, height - 335, center_x + line_width / 2, height - 335)

        # "and is awarded this certificate."
        c.setFont("Times-Roman", 16)
        c.setFillColorRGB(0.2, 0.2, 0.2)
        c.drawCentredString(center_x, height - 370, "and is awarded this certificate.")

        # Given by section
        c.setFont("Times-Roman", 14)
        c.drawString(100, 120, "Given by:")
        c.setFont("Times-Bold", 14)
        c.drawString(170, 120, given_by)

        # Line for signature
        c.setLineWidth(0.5)
        c.line(170, 115, 350, 115)

        # Date section
        c.setFont("Times-Roman", 14)
        date_y = 80

        c.drawString(100, date_y, "This")
        c.setFont("Times-Bold", 14)
        c.drawString(130, date_y, str(day))
        c.setFont("Times-Roman", 14)
        c.drawString(155, date_y, "Day of")
        c.setFont("Times-Bold", 14)
        c.drawString(205, date_y, month)
        c.setFont("Times-Roman", 14)
        c.drawString(280, date_y, "Year of")
        c.setFont("Times-Bold", 14)
        c.drawString(335, date_y, str(year))

        # Lines under date fields
        c.setLineWidth(0.5)
        c.line(125, date_y - 5, 150, date_y - 5)  # Day
        c.line(200, date_y - 5, 275, date_y - 5)  # Month
        c.line(330, date_y - 5, 380, date_y - 5)  # Year

        # Add logo if available (top right corner)
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                from reportlab.lib.utils import ImageReader
                img = ImageReader(self.logo_path)
                c.drawImage(self.logo_path, width - 150, height - 100, width=80, height=60, preserveAspectRatio=True)
            except Exception as e:
                logger.warning(f"Could not load logo: {e}")

    def _sanitize_filename(self, name: str) -> str:
        """Create a safe filename from recipient name."""
        safe = name.lower().strip()
        safe = safe.replace(' ', '_')
        safe = ''.join(c for c in safe if c.isalnum() or c == '_')

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{safe}_{timestamp}"

    def cleanup(self, filepath: str) -> bool:
        """
        Delete a generated PDF file.

        Args:
            filepath: Path to the PDF file to delete

        Returns:
            True if deleted, False otherwise
        """
        try:
            path = Path(filepath)
            if path.exists():
                path.unlink()
                logger.debug(f"Deleted PDF: {filepath}")
                return True
        except Exception as e:
            logger.warning(f"Failed to delete PDF {filepath}: {e}")
        return False
