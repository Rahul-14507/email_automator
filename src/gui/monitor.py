"""Monitor Service - Periodic background polling."""

import threading
import time
import logging
from typing import Callable

logger = logging.getLogger(__name__)

class MonitorService:
    """Manages periodic execution of the mailer."""
    
    def __init__(self, callback: Callable[[], None], interval_minutes: int = 15):
        self.callback = callback
        self.interval_seconds = interval_minutes * 60
        self.is_running = False
        self._stop_event = threading.Event()
        self._thread = None
        
    def start(self, interval_minutes: int = None):
        """Start the monitoring loop."""
        if self.is_running:
            return
            
        if interval_minutes:
            self.interval_seconds = interval_minutes * 60
            
        self.is_running = True
        self._stop_event.clear()
        
        # Start immediately or wait? Usually wait first, or run once then wait.
        # Let's run once immediately then loop.
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info(f"Monitoring started. Interval: {self.interval_seconds/60:.1f} minutes")
        
    def stop(self):
        """Stop the monitoring loop."""
        self.is_running = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.0)
        logger.info("Monitoring stopped.")
        
    def _loop(self):
        while not self._stop_event.is_set():
            try:
                # Execute task
                logger.info("Monitor: Triggering scheduled check...")
                self.callback()
                
                # Wait for interval
                self._stop_event.wait(self.interval_seconds)
                
            except Exception as e:
                logger.error(f"Monitor loop error: {e}")
                time.sleep(60) # Prevent tight loop on error
