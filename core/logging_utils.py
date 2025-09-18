"""
logging_utils.py

Logging utilities for VoiceMIX 66 core module.
- Provides simple logging functions for info, warning, and error messages.
- All modules should use these for consistent logging.
"""

import datetime

LOG_FILE = "voicemix.log"

def log_info(message):
    _log("INFO", message)

def log_warning(message):
    _log("WARNING", message)

def log_error(message):
    _log("ERROR", message)

def _log(level, message):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}\n"
    with open(LOG_FILE, "a") as f:
        f.write(log_entry)
