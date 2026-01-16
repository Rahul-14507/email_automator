"""Email Sender Module - Sends emails via SMTP with attachments."""

import logging
import smtplib
import ssl
import time
from dataclasses import dataclass
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class EmailSenderError(Exception):
    """Custom exception for email sending errors."""
    pass


@dataclass
class EmailResult:
    """Result of sending a single email."""
    success: bool
    recipient_email: str
    error_message: Optional[str] = None
    attempts: int = 1


class EmailSender:
    """Sends HTML emails with PDF attachments via SMTP."""

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        username: str,
        password: str,
        sender_email: str,
        sender_name: str = "",
        use_tls: bool = True,
        retry_attempts: int = 3,
        retry_delay: int = 5
    ):
        """
        Initialize the email sender.

        Args:
            smtp_host: SMTP server hostname
            smtp_port: SMTP server port
            username: SMTP authentication username
            password: SMTP authentication password
            sender_email: Email address to send from
            sender_name: Display name for sender
            use_tls: Whether to use TLS encryption
            retry_attempts: Number of retry attempts on failure
            retry_delay: Delay in seconds between retries
        """
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.sender_email = sender_email
        self.sender_name = sender_name
        self.use_tls = use_tls
        self.retry_attempts = retry_attempts
        self.retry_delay = retry_delay

        self._connection: Optional[smtplib.SMTP] = None

    def connect(self) -> None:
        """Establish connection to SMTP server."""
        try:
            logger.info(f"Connecting to SMTP server {self.smtp_host}:{self.smtp_port}")

            self._connection = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30)
            self._connection.ehlo()

            if self.use_tls:
                # Create SSL context with relaxed certificate verification for compatibility
                context = ssl.create_default_context()
                # For Python 3.13+ on Windows, we may need to be less strict
                try:
                    self._connection.starttls(context=context)
                except ssl.SSLCertVerificationError:
                    # Fallback: create context without strict verification
                    logger.warning("SSL verification failed, using relaxed SSL context")
                    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                    context.check_hostname = False
                    context.verify_mode = ssl.CERT_NONE
                    # Reconnect with relaxed context
                    self._connection = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30)
                    self._connection.ehlo()
                    self._connection.starttls(context=context)
                self._connection.ehlo()

            self._connection.login(self.username, self.password)
            logger.info("Successfully connected to SMTP server")

        except smtplib.SMTPAuthenticationError as e:
            raise EmailSenderError(f"SMTP authentication failed: {e}")
        except Exception as e:
            raise EmailSenderError(f"Failed to connect to SMTP server: {e}")

    def disconnect(self) -> None:
        """Close SMTP connection."""
        if self._connection:
            try:
                self._connection.quit()
                logger.info("Disconnected from SMTP server")
            except Exception as e:
                logger.warning(f"Error disconnecting from SMTP: {e}")
            finally:
                self._connection = None

    def send(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        attachment_path: Optional[str] = None
    ) -> EmailResult:
        """
        Send an HTML email with optional attachment.

        Args:
            to_email: Recipient email address
            subject: Email subject
            html_body: HTML content of the email
            attachment_path: Optional path to PDF attachment

        Returns:
            EmailResult with success status and any error message
        """
        for attempt in range(1, self.retry_attempts + 1):
            try:
                # Ensure connection
                if not self._connection:
                    self.connect()

                # Build message
                message = self._build_message(to_email, subject, html_body, attachment_path)

                # Send email
                self._connection.sendmail(
                    self.sender_email,
                    to_email,
                    message.as_string()
                )

                logger.info(f"Email sent successfully to {to_email}")
                return EmailResult(
                    success=True,
                    recipient_email=to_email,
                    attempts=attempt
                )

            except smtplib.SMTPRecipientsRefused as e:
                # Don't retry for invalid recipients
                error_msg = f"Recipient refused: {e}"
                logger.error(f"Failed to send to {to_email}: {error_msg}")
                return EmailResult(
                    success=False,
                    recipient_email=to_email,
                    error_message=error_msg,
                    attempts=attempt
                )

            except smtplib.SMTPServerDisconnected:
                # Reconnect and retry
                logger.warning(f"SMTP disconnected, reconnecting (attempt {attempt})")
                self._connection = None
                if attempt < self.retry_attempts:
                    time.sleep(self.retry_delay)

            except Exception as e:
                error_msg = str(e)
                logger.error(f"Attempt {attempt} failed for {to_email}: {error_msg}")

                if attempt < self.retry_attempts:
                    time.sleep(self.retry_delay)
                    # Reset connection for retry
                    self._connection = None
                else:
                    return EmailResult(
                        success=False,
                        recipient_email=to_email,
                        error_message=error_msg,
                        attempts=attempt
                    )

        return EmailResult(
            success=False,
            recipient_email=to_email,
            error_message="Max retry attempts exceeded",
            attempts=self.retry_attempts
        )

    def _build_message(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        attachment_path: Optional[str]
    ) -> MIMEMultipart:
        """Build the MIME message with HTML body and attachment."""
        message = MIMEMultipart('mixed')

        # Headers
        if self.sender_name:
            message['From'] = f"{self.sender_name} <{self.sender_email}>"
        else:
            message['From'] = self.sender_email

        message['To'] = to_email
        message['Subject'] = subject

        # Create alternative part for HTML
        alt_part = MIMEMultipart('alternative')

        # Plain text fallback
        plain_text = "This email requires an HTML-compatible email client to view."
        alt_part.attach(MIMEText(plain_text, 'plain', 'utf-8'))

        # HTML body
        alt_part.attach(MIMEText(html_body, 'html', 'utf-8'))

        message.attach(alt_part)

        # Attachment
        if attachment_path:
            self._attach_file(message, attachment_path)

        return message

    def _attach_file(self, message: MIMEMultipart, file_path: str) -> None:
        """Attach a file to the message."""
        path = Path(file_path)

        if not path.exists():
            logger.warning(f"Attachment not found: {file_path}")
            return

        try:
            with open(path, 'rb') as f:
                part = MIMEBase('application', 'pdf')
                part.set_payload(f.read())

            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename="{path.name}"'
            )
            message.attach(part)
            logger.debug(f"Attached file: {path.name}")

        except Exception as e:
            logger.error(f"Failed to attach file {file_path}: {e}")
            raise

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
        return False
