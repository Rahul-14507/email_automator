"""DOCX PDF Generator Module - Creates personalized certificate PDFs from Word templates."""

import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from docx import Document
from docx2pdf import convert
import pythoncom  # For COM initialization in packaged exe

# Import path utilities for PyInstaller compatibility
try:
    from .utils.paths import get_output_path
except ImportError:
    from src.utils.paths import get_output_path

logger = logging.getLogger(__name__)


class DummyFile:
    """Dummy file object to catch stdout/stderr writes in windowed mode."""
    def write(self, x): pass
    def flush(self): pass


class DocxPDFGeneratorError(Exception):
    """Custom exception for DOCX PDF generation errors."""
    pass


class DocxPDFGenerator:
    """Generates personalized certificate PDFs from Word document templates."""

    def __init__(
        self,
        template_path: str = "./certificate_template.docx",
        output_dir: str = None
    ):
        """
        Initialize the DOCX PDF generator.

        Args:
            template_path: Path to the Word document template
            output_dir: Directory to save generated PDFs
        """
        self.template_path = Path(template_path)
        
        # Use path utility if output_dir not specified
        if output_dir is None:
            self.output_dir = get_output_path()
        else:
            self.output_dir = Path(output_dir)

        # Validate template exists
        if not self.template_path.exists():
            raise DocxPDFGeneratorError(f"Template not found: {template_path}")

        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"PDF Generator initialized. Output: {self.output_dir.absolute()}")

    def generate(self, recipient_data: dict[str, Any]) -> str:
        """
        Generate a personalized certificate PDF for a recipient.

        Args:
            recipient_data: Dictionary containing recipient information.
                           Must include 'name' key.

        Returns:
            Path to the generated PDF file
        """
        name = recipient_data.get('name', 'Unknown')

        # Generate safe filename
        safe_name = self._sanitize_filename(name)
        pdf_filename = f"{safe_name}.pdf"
        pdf_path = self.output_dir / pdf_filename

        try:
            # Load the template document
            doc = Document(self.template_path)

            # Replace ALL {{Key}} placeholders with matching data
            for key, value in recipient_data.items():
                placeholder = '{{' + key.capitalize() + '}}'  # e.g., {{Name}}, {{Email}}
                self._replace_placeholder(doc, placeholder, str(value))
                
                # Also try lowercase and original case variants
                placeholder_lower = '{{' + key.lower() + '}}'
                self._replace_placeholder(doc, placeholder_lower, str(value))
                
                placeholder_orig = '{{' + key + '}}'
                self._replace_placeholder(doc, placeholder_orig, str(value))

            # Save modified document to temp file in output directory
            temp_docx_path = str(self.output_dir / f"temp_{safe_name}.docx")
            doc.save(temp_docx_path)
            
            logger.debug(f"Saved temp DOCX: {temp_docx_path}")

            # Convert to PDF using absolute paths
            pdf_path_abs = str(pdf_path.absolute())
            logger.debug(f"Converting to PDF: {pdf_path_abs}")
            
            # Initialize COM for thread (required for packaged exe)
            pythoncom.CoInitialize()
            
            # Save original stdout/stderr
            original_stdout = sys.stdout
            original_stderr = sys.stderr
            
            try:
                # Redirect stdout/stderr to prevent NoneType errors in windowed mode
                if sys.stdout is None:
                    sys.stdout = DummyFile()
                if sys.stderr is None:
                    sys.stderr = DummyFile()
                    
                convert(temp_docx_path, pdf_path_abs)
            finally:
                # Restore stdout/stderr
                sys.stdout = original_stdout
                sys.stderr = original_stderr
                pythoncom.CoUninitialize()

            # Clean up temp file
            os.unlink(temp_docx_path)

            logger.info(f"Generated certificate: {pdf_path}")
            return str(pdf_path)

        except Exception as e:
            logger.error(f"Failed to generate certificate for {name}: {e}")
            raise DocxPDFGeneratorError(f"Certificate generation failed: {e}") from e

    def _replace_placeholder(
        self,
        doc: Document,
        placeholder: str,
        replacement: str
    ) -> None:
        """
        Replace a placeholder in all paragraphs and tables of the document.
        
        Handles the case where Word splits the placeholder across multiple runs.

        Args:
            doc: The Word document object
            placeholder: The placeholder text to find (e.g., '{{Name}}')
            replacement: The text to replace it with
        """
        # Replace in paragraphs
        for paragraph in doc.paragraphs:
            self._replace_in_paragraph(paragraph, placeholder, replacement)

        # Replace in tables (in case placeholder is in a table)
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._replace_in_paragraph(paragraph, placeholder, replacement)

    def _replace_in_paragraph(
        self,
        paragraph,
        placeholder: str,
        replacement: str
    ) -> None:
        """
        Replace placeholder in a paragraph, handling text split across runs.
        """
        # Get full paragraph text
        full_text = paragraph.text
        
        if placeholder not in full_text:
            return
        
        # If placeholder is entirely within a single run, do simple replacement
        for run in paragraph.runs:
            if placeholder in run.text:
                run.text = run.text.replace(placeholder, replacement)
                return
        
        # Placeholder is split across runs - need to reconstruct
        # Strategy: Clear all runs and set text on first run
        new_text = full_text.replace(placeholder, replacement)
        
        if paragraph.runs:
            # Preserve formatting from first run
            first_run = paragraph.runs[0]
            
            # Clear all run texts
            for run in paragraph.runs:
                run.text = ""
            
            # Set new text on first run
            first_run.text = new_text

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
