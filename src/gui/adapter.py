"""GUI Adapter - Bridges GUI and BulkMailer."""

import logging
import threading
from typing import Optional, Callable
import queue
import tempfile
import os
from datetime import datetime

from ..bulk_mailer import BulkMailer, BulkMailResult
from ..config_loader import ConfigLoader
from ..email_sender import EmailSender
from ..email_renderer import EmailRenderer
from ..docx_pdf_generator import DocxPDFGenerator
from ..validator import DataValidator
from ..utils.url_loader import download_google_sheet, download_google_doc
from ..utils.state_manager import StateManager

logger = logging.getLogger(__name__)


class GuiLogHandler(logging.Handler):
    """Logging handler that emits records to a callback."""
    
    def __init__(self, callback: Callable[[str], None]):
        super().__init__()
        self.callback = callback
        
    def emit(self, record):
        msg = self.format(record)
        self.callback(msg + '\n')


class BulkMailerAdapter:
    """Adapter to run BulkMailer in a background thread."""
    
    def __init__(self):
        self.is_running = False
        self._stop_event = threading.Event()
        
    def run_bulk_mail(
        self,
        config: dict,
        input_file: str,
        template_path: str,
        email_creds: dict,
        dry_run: bool,
        progress_callback: Callable[[float, str], None],
        log_callback: Callable[[str], None],
        completion_callback: Callable[[BulkMailResult], None]
    ):
        """
        Run bulk mail process in background thread.
        
        Args:
            config: Configuration dictionary
            input_file: Path to recipient file
            template_path: Path to Word template
            email_creds: Dict with username and password
            dry_run: Whether to run in dry-run mode
            progress_callback: Callback(percentage, status_text)
            log_callback: Callback(log_text)
            completion_callback: Callback(result)
        """
        if self.is_running:
            return

        self.is_running = True
        self._stop_event.clear()

        # Setup logging redirection
        log_handler = GuiLogHandler(log_callback)
        formatter = logging.Formatter('%(asctime)s | %(levelname)-8s | %(message)s', '%H:%M:%S')
        log_handler.setFormatter(formatter)
        
        root_logger = logging.getLogger()
        root_logger.addHandler(log_handler)
        root_logger.setLevel(logging.INFO)

        def _worker():
            try:
                # Initialize components with provided credentials and paths
                # Extract configs
                smtp_config = {
                    'smtp_host': config['email']['smtp']['host'],
                    'smtp_port': config['email']['smtp']['port'],
                    'username': email_creds['username'],
                    'password': email_creds['password'],
                    'use_tls': config['email']['smtp']['use_tls'],
                    'sender_name': config['email']['sender']['name'],
                    'sender_email': email_creds['username']
                }
                
                # Override PDF config with UI selection
                pdf_config = config['pdf']
                pdf_config['template_path'] = template_path
                
                # Initialize EmailSender
                email_sender = EmailSender(
                    **smtp_config,
                    retry_attempts=config['retry']['max_attempts'],
                    retry_delay=config['retry']['delay_seconds']
                )

                # Handle Google Doc URL for template
                actual_template = template_path
                if template_path.startswith(('http://', 'https://')):
                    if 'docs.google.com/document' in template_path:
                        logger.info("Downloading Google Doc template...")
                        try:
                            actual_template = download_google_doc(template_path)
                            logger.info(f"Template downloaded: {actual_template}")
                        except Exception as e:
                            logger.error(f"Failed to download template: {e}")
                            completion_callback(None)
                            return

                # Initialize Generator (output_dir will use path utility default)
                pdf_generator = DocxPDFGenerator(
                    template_path=actual_template
                )

                email_renderer = EmailRenderer(
                    template_name="email_template.html"
                )

                validator = DataValidator(
                    required_fields=config['input']['required_fields']
                )

                throttling = config['throttling']

                # Create Mailer
                mailer = BulkMailer(
                    email_sender=email_sender,
                    pdf_generator=pdf_generator,
                    email_renderer=email_renderer,
                    validator=validator,
                    max_emails_per_minute=throttling['max_emails_per_minute'],
                    batch_size=throttling['batch_size'],
                    delay_between_batches=throttling['delay_between_batches_seconds'],
                    delete_pdfs_after_send=pdf_config['delete_after_send'] and not dry_run,
                    subject_template=config['email']['subject']
                )
                
                # Progress wrapper
                def on_progress(current, total):
                    percentage = (current / total)
                    progress_callback(percentage, f"Processing {current}/{total}")

                # Handle Google Sheet URL
                actual_input = input_file
                if input_file.startswith(('http://', 'https://')):
                    logger.info("Downloading Google Sheet...")
                    try:
                        actual_input = download_google_sheet(input_file)
                        logger.info("Download complete.")
                    except Exception as e:
                        logger.error(f"Failed to download sheet: {e}")
                        completion_callback(None)
                        return

                if dry_run:
                    logger.info("DRY RUN MODE - Validation Only")
                    from ..data_parser import DataParser
                    parser = DataParser(actual_input) # Use downloaded file
                    records = parser.parse()
                    validation = validator.validate_batch(records)
                    
                    logger.info(f"Analysis Complete: {validation.valid_count} valid, {validation.invalid_count} invalid")
                    
                    # Create a dummy result for dry run
                    result = BulkMailResult(
                        total_records=len(records),
                        valid_records=validation.valid_count,
                        sent_successfully=0,
                        failed=0,
                        skipped=validation.invalid_count,
                        start_time=datetime.now(),
                        end_time=datetime.now()
                    )
                    
                else:
                    logger.info("Starting Bulk Email Send...")
                    
                    # Use state manager to filter duplicates if needed
                    # NOTE: For manual send, we might want to force send or check state
                    # Current requirement implies "once downloaded again make sure that it send only to the participants who it has not sent previously"
                    # This implies state checking should be active always? Or just for monitoring?
                    # Let's activate it always for safety, but maybe warn?
                    # For now, let's implement the standard send. 
                    # The Monitoring Service will use specific logic.
                    # But wait, user said "can we make it work with an excel sheet link... proceed... also remember once downloaded again..."
                    # So even for manual runs, if they use a link, they might expect state tracking.
                    
                    # Let's integrate StateManager here for "Smart Send"
                    state_manager = StateManager()
                    
                    # We need to filter records BEFORE passing to mailer? 
                    # Or modify mailer? modifying send_from_file is hard without parsing first.
                    # We can parse here, filter, then use mailer.send_batch (which doesn't exist yet but we can add or use private method)
                    # OR we pass filter callback to mailer?
                    
                    # Simplest: Parse here, filter, write to temp CSV, pass to mailer.
                    from ..data_parser import DataParser
                    import pandas as pd
                    
                    parser = DataParser(actual_input)
                    records = parser.parse()
                    
                    # Filter processed
                    new_records = [r for r in records if not state_manager.is_processed(r.get('email', ''))]
                    skipped_count = len(records) - len(new_records)
                    
                    if skipped_count > 0:
                        logger.info(f"Skipping {skipped_count} already processed emails.")
                    
                    if not new_records:
                        logger.info("No new emails to send.")
                        result = BulkMailResult(
                            total_records=len(records),
                            valid_records=0,
                            sent_successfully=0,
                            failed=0,
                            skipped=skipped_count,
                            start_time=datetime.now(),
                            end_time=datetime.now()
                        )
                    else:
                        # Pass context to mailer
                        # Since mailer expects a file, and we have a list of dicts, 
                        # we can't easily use send_from_file without writing to disk.
                        # Let's write to temp dict
                        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as tf:
                            import csv
                            if new_records:
                                writer = csv.DictWriter(tf, fieldnames=new_records[0].keys())
                                writer.writeheader()
                                writer.writerows(new_records)
                            temp_filtered_path = tf.name
                            
                        try:
                            result = mailer.send_from_file(
                                temp_filtered_path,
                                progress_callback=on_progress
                            )
                            # Update state for successful sends
                            if result.successful_emails:
                                state_manager.mark_batch_processed(result.successful_emails)
                                
                        finally:
                            os.unlink(temp_filtered_path)

                completion_callback(result)

            except Exception as e:
                logger.error(f"Error: {e}")
                # Create detailed error result
                completion_callback(None) # usage error or crash
                
            finally:
                root_logger.removeHandler(log_handler)
                self.is_running = False

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()
