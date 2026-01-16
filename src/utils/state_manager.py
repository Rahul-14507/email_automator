"""State Manager - Tracks processed emails to avoid duplicates."""

import json
import os
from pathlib import Path
import logging

try:
    from .paths import get_state_file_path
except ImportError:
    from src.utils.paths import get_state_file_path

logger = logging.getLogger(__name__)

class StateManager:
    """Manages the state of processed emails."""
    
    def __init__(self, state_file: str = None):
        if state_file is None:
            state_file = get_state_file_path()
        self.state_file = Path(state_file)
        self.processed_emails = set()
        self.load_state()
        
    def load_state(self):
        """Load processed emails from JSON file."""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
                    self.processed_emails = set(data.get('emails', []))
            except Exception as e:
                logger.error(f"Failed to load state file: {e}")
                self.processed_emails = set()
        else:
            self.processed_emails = set()
            
    def save_state(self):
        """Save processed emails to JSON file."""
        try:
            with open(self.state_file, 'w') as f:
                json.dump({
                    'emails': list(self.processed_emails),
                    'last_updated': str(os.path.getmtime(self.state_file) if self.state_file.exists() else None)
                }, f)
        except Exception as e:
            logger.error(f"Failed to save state file: {e}")
            
    def is_processed(self, email: str) -> bool:
        """Check if an email has already been processed."""
        return email in self.processed_emails
        
    def mark_processed(self, email: str):
        """Mark an email as processed and save state."""
        self.processed_emails.add(email)
        self.save_state()
        
    def mark_batch_processed(self, emails: list[str]):
        """Mark a batch of emails as processed and save state."""
        self.processed_emails.update(emails)
        self.save_state()

    def clear_state(self):
        """Clear all history (use with caution)."""
        self.processed_emails = set()
        self.save_state()
