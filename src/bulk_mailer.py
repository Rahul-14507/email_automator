"""Bulk Mailer Module - Orchestrates bulk email sending with throttling."""

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Optional

from .data_parser import DataParser
from .email_renderer import EmailRenderer
from .email_sender import EmailResult, EmailSender
from .pdf_generator import PDFGenerator
from .validator import DataValidator

logger = logging.getLogger(__name__)


@dataclass
class BulkMailResult:
    """Result of bulk mailing operation."""
    total_records: int
    valid_records: int
    sent_successfully: int
    failed: int
    skipped: int
    start_time: datetime
    end_time: Optional[datetime] = None
    failed_emails: list[dict] = field(default_factory=list)
    successful_emails: list[str] = field(default_factory=list)

    @property
    def duration_seconds(self) -> float:
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0

    @property
    def success_rate(self) -> float:
        if self.valid_records == 0:
            return 0
        return (self.sent_successfully / self.valid_records) * 100


class BulkMailer:
    """Orchestrates bulk email sending with personalized PDFs."""

    def __init__(
        self,
        email_sender: EmailSender,
        pdf_generator: PDFGenerator,
        email_renderer: EmailRenderer,
        validator: DataValidator,
        max_emails_per_minute: int = 30,
        batch_size: int = 10,
        delay_between_batches: float = 5.0,
        delete_pdfs_after_send: bool = True,
        subject_template: str = "Your Document, {{name}}"
    ):
        """
        Initialize the bulk mailer.

        Args:
            email_sender: Configured EmailSender instance
            pdf_generator: Configured PDFGenerator instance
            email_renderer: Configured EmailRenderer instance
            validator: Configured DataValidator instance
            max_emails_per_minute: Rate limit for sending
            batch_size: Number of emails per batch
            delay_between_batches: Seconds to wait between batches
            delete_pdfs_after_send: Whether to delete PDFs after sending
            subject_template: Email subject with optional placeholders
        """
        self.email_sender = email_sender
        self.pdf_generator = pdf_generator
        self.email_renderer = email_renderer
        self.validator = validator

        self.max_emails_per_minute = max_emails_per_minute
        self.batch_size = batch_size
        self.delay_between_batches = delay_between_batches
        self.delete_pdfs_after_send = delete_pdfs_after_send
        self.subject_template = subject_template

        # Calculate minimum delay between emails
        self._min_delay = 60.0 / max_emails_per_minute if max_emails_per_minute > 0 else 0

    def send_from_file(
        self,
        input_file: str,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        extra_context: Optional[dict[str, Any]] = None
    ) -> BulkMailResult:
        """
        Send bulk emails from an input file.

        Args:
            input_file: Path to CSV/Excel/JSON file
            progress_callback: Optional callback(current, total) for progress updates
            extra_context: Extra context variables for email template

        Returns:
            BulkMailResult with sending statistics
        """
        result = BulkMailResult(
            total_records=0,
            valid_records=0,
            sent_successfully=0,
            failed=0,
            skipped=0,
            start_time=datetime.now()
        )

        try:
            # Parse input file
            logger.info(f"Parsing input file: {input_file}")
            parser = DataParser(input_file)
            records = parser.parse()
            result.total_records = len(records)

            # Validate records
            logger.info("Validating records...")
            validation = self.validator.validate_batch(records)
            result.valid_records = validation.valid_count
            result.skipped = validation.invalid_count

            if validation.invalid_count > 0:
                logger.warning(
                    f"Skipping {validation.invalid_count} invalid records"
                )

            if validation.valid_count == 0:
                logger.error("No valid records to process")
                result.end_time = datetime.now()
                return result

            # Process valid records
            logger.info(f"Processing {validation.valid_count} valid records...")
            self._process_recipients(
                validation.valid_records,
                result,
                progress_callback,
                extra_context
            )

        except Exception as e:
            logger.error(f"Bulk mail operation failed: {e}")
            raise

        finally:
            result.end_time = datetime.now()

        return result

    def _process_recipients(
        self,
        recipients: list[dict[str, Any]],
        result: BulkMailResult,
        progress_callback: Optional[Callable[[int, int], None]],
        extra_context: Optional[dict[str, Any]]
    ) -> None:
        """Process and send emails to recipients."""
        total = len(recipients)
        batch_count = 0
        emails_in_batch = 0

        with self.email_sender:
            for idx, recipient in enumerate(recipients, 1):
                email = recipient.get('email', 'unknown')

                try:
                    # Generate PDF
                    pdf_path = self.pdf_generator.generate(recipient)

                    # Render email HTML
                    html_body = self.email_renderer.render(recipient, extra_context)

                    # Render subject
                    subject = self.email_renderer.render_subject(
                        self.subject_template, recipient
                    )

                    # Send email
                    send_result = self.email_sender.send(
                        to_email=email,
                        subject=subject,
                        html_body=html_body,
                        attachment_path=pdf_path
                    )

                    # Handle result
                    if send_result.success:
                        result.sent_successfully += 1
                        result.successful_emails.append(email)
                        logger.info(f"[{idx}/{total}] Sent to {email}")
                    else:
                        result.failed += 1
                        result.failed_emails.append({
                            'email': email,
                            'error': send_result.error_message
                        })
                        logger.error(f"[{idx}/{total}] Failed: {email} - {send_result.error_message}")

                    # Cleanup PDF
                    if self.delete_pdfs_after_send:
                        self.pdf_generator.cleanup(pdf_path)

                except Exception as e:
                    result.failed += 1
                    result.failed_emails.append({
                        'email': email,
                        'error': str(e)
                    })
                    logger.error(f"[{idx}/{total}] Error processing {email}: {e}")

                # Progress callback
                if progress_callback:
                    progress_callback(idx, total)

                # Rate limiting
                emails_in_batch += 1

                if emails_in_batch >= self.batch_size:
                    batch_count += 1
                    logger.info(
                        f"Batch {batch_count} complete. "
                        f"Waiting {self.delay_between_batches}s before next batch..."
                    )
                    time.sleep(self.delay_between_batches)
                    emails_in_batch = 0
                elif idx < total:
                    # Throttle between individual emails
                    time.sleep(self._min_delay)

    def send_single(
        self,
        recipient_data: dict[str, Any],
        extra_context: Optional[dict[str, Any]] = None
    ) -> EmailResult:
        """
        Send a single personalized email.

        Args:
            recipient_data: Dictionary with recipient info
            extra_context: Extra context for email template

        Returns:
            EmailResult with send status
        """
        email = recipient_data.get('email', 'unknown')

        try:
            # Validate
            validation = self.validator.validate_record(recipient_data)
            if not validation.is_valid:
                return EmailResult(
                    success=False,
                    recipient_email=email,
                    error_message=f"Validation failed: {', '.join(validation.errors)}"
                )

            # Generate PDF
            pdf_path = self.pdf_generator.generate(recipient_data)

            # Render email
            html_body = self.email_renderer.render(recipient_data, extra_context)
            subject = self.email_renderer.render_subject(
                self.subject_template, recipient_data
            )

            # Send
            with self.email_sender:
                result = self.email_sender.send(
                    to_email=email,
                    subject=subject,
                    html_body=html_body,
                    attachment_path=pdf_path
                )

            # Cleanup
            if self.delete_pdfs_after_send:
                self.pdf_generator.cleanup(pdf_path)

            return result

        except Exception as e:
            return EmailResult(
                success=False,
                recipient_email=email,
                error_message=str(e)
            )
