"""URL Loader - Downloads Google Sheets as Excel files."""

import re
import requests
import os
from pathlib import Path
from datetime import datetime

try:
    from .paths import get_downloads_path
except ImportError:
    from src.utils.paths import get_downloads_path

class URLLoaderError(Exception):
    """Custom exception for URL loading errors."""
    pass

def download_google_sheet(url: str) -> str:
    """
    Download a Google Sheet as an Excel file.
    
    Args:
        url: The Google Sheet URL
        
    Returns:
        Path to the downloaded Excel file in ./downloads folder
    """
    # Get downloads directory (created automatically by path utility)
    downloads_dir = get_downloads_path()
    
    # Extract Spreadsheet ID
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", url)
    if not match:
        raise URLLoaderError("Invalid Google Sheet URL. Could not find Spreadsheet ID.")
        
    spreadsheet_id = match.group(1)
    
    # Construct export URL
    export_url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=xlsx"
    
    try:
        response = requests.get(export_url, timeout=30)
        response.raise_for_status()
        
        # Save to downloads folder with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"sheet_{spreadsheet_id[:8]}_{timestamp}.xlsx"
        filepath = downloads_dir / filename
        
        with open(filepath, 'wb') as f:
            f.write(response.content)
            
        return str(filepath.absolute())
        
    except requests.RequestException as e:
        raise URLLoaderError(f"Failed to download Google Sheet: {e}")


def download_google_doc(url: str) -> str:
    """
    Download a Google Doc as a Word document.
    
    Args:
        url: The Google Doc URL
        
    Returns:
        Path to the downloaded DOCX file in ./downloads folder
    """
    # Get downloads directory (created automatically by path utility)
    downloads_dir = get_downloads_path()
    
    # Extract Document ID
    # Pattern: /document/d/([a-zA-Z0-9-_]+)
    match = re.search(r"/document/d/([a-zA-Z0-9-_]+)", url)
    if not match:
        raise URLLoaderError("Invalid Google Doc URL. Could not find Document ID.")
        
    doc_id = match.group(1)
    
    # Construct export URL for DOCX format
    export_url = f"https://docs.google.com/document/d/{doc_id}/export?format=docx"
    
    try:
        response = requests.get(export_url, timeout=30)
        response.raise_for_status()
        
        # Save to downloads folder with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"template_{doc_id[:8]}_{timestamp}.docx"
        filepath = downloads_dir / filename
        
        with open(filepath, 'wb') as f:
            f.write(response.content)
            
        return str(filepath.absolute())
        
    except requests.RequestException as e:
        raise URLLoaderError(f"Failed to download Google Doc: {e}")
