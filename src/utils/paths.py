"""Path utilities for PyInstaller compatibility."""

import sys
import os
from pathlib import Path


def get_base_path() -> Path:
    """Get the base path for bundled resources (config, templates).
    
    When running from PyInstaller bundle, this returns the temp directory.
    When running from source, this returns the current working directory.
    """
    if getattr(sys, 'frozen', False):
        # Running as compiled exe
        return Path(sys._MEIPASS)
    else:
        # Running from source
        return Path.cwd()


def get_app_path() -> Path:
    """Get the path where the app is running from.
    
    This is where user-generated files should be saved (downloads, pdfs, etc.)
    For exe: next to the .exe file
    For source: current working directory
    """
    if getattr(sys, 'frozen', False):
        # Running as compiled exe - save next to exe
        return Path(sys.executable).parent
    else:
        # Running from source
        return Path.cwd()


def get_config_path() -> str:
    """Get the path to config.yaml."""
    return str(get_base_path() / "config" / "config.yaml")


def get_templates_path() -> str:
    """Get the path to templates directory."""
    return str(get_base_path() / "templates")


def get_downloads_path() -> Path:
    """Get the path for downloaded files."""
    path = get_app_path() / "downloads"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_output_path() -> Path:
    """Get the path for generated PDFs."""
    path = get_app_path() / "output" / "pdfs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_state_file_path() -> str:
    """Get the path for processed_emails.json."""
    return str(get_app_path() / "processed_emails.json")
