"""
config.py

Configuration for VoiceMIX 66 core module.
- Defines model options, default device settings, and other constants.
- Used by AppController and other modules for consistent configuration.

Edit this file to add or change supported LLM models or device defaults.
"""

MODEL_CONFIG = {
    "default": "qwen3:8b",
    "options": [
        "qwen3:8b",
        "whisper-base",
        "whisper-small",
        "whisper-medium"
    ]
}

DEFAULT_INPUT_DEVICE = 1  # Use device 1 by default
DEFAULT_OUTPUT_DEVICE = 1

SESSION_FILE = "session.json"
