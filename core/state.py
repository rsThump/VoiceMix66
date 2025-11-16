"""
state.py

AppState class for VoiceMIX 66.
- Holds all persistent and runtime state (track files, mix state, device/model selection).
- Session persistence (save/load on exit/startup).
"""

import json
import os
from typing import Dict, Optional
from .config import MODEL_CONFIG, DEFAULT_INPUT_DEVICE, DEFAULT_OUTPUT_DEVICE, SESSION_FILE
from .logging_utils import log_info, log_warning, log_error

class AppState:
    """
    Central state object for VoiceMIX 66. All modules read from and update this object.
    """
    def __init__(self):
        # Track assignments: track_id (int) -> file path (str or None)
        self.track_files: Dict[int, Optional[str]] = {i: None for i in range(1, 5)}
        # Per-track mix state
        self.volume: Dict[int, float] = {i: 0.0 for i in range(1, 5)}  # dB
        self.pan: Dict[int, float] = {i: 0.0 for i in range(1, 5)}     # -1.0 (L) to 1.0 (R)
        self.mute: Dict[int, bool] = {i: False for i in range(1, 5)}
        self.solo: Dict[int, bool] = {i: False for i in range(1, 5)}
        # Master bus
        self.master_volume: float = 0.0  # dB
        # FX chains per track: track_id -> list of effect configs
        # Each effect config: {"name": "reverb", "room_size": 0.5, ...}
        self.fx_chains: Dict[int, list] = {i: [] for i in range(1, 5)}
        # Device/model selection
        self.input_device: Optional[int] = DEFAULT_INPUT_DEVICE
        self.output_device: Optional[int] = DEFAULT_OUTPUT_DEVICE
        self.selected_model: str = MODEL_CONFIG["default"]

        # Command and response history for GUI
        self.command_history = []  # List of user commands (strings)
        self.processing_history = []  # List of processing/NLP steps (strings)
        self.response_history = []  # List of LLM/intent responses (strings)
        
        # Chat history for LLM advisor (separate from command responses)
        self.chat_history = []  # List of chat messages: [{"role": "user"/"assistant", "content": "..."}, ...]

    def to_dict(self):
        return {
            "track_files": self.track_files,
            "volume": self.volume,
            "pan": self.pan,
            "mute": self.mute,
            "solo": self.solo,
            "master_volume": self.master_volume,
            "fx_chains": self.fx_chains,
            "input_device": self.input_device,
            "output_device": self.output_device,
            "selected_model": self.selected_model,
            "chat_history": self.chat_history,
        }

    @classmethod
    def from_dict(cls, data):
        state = cls()
        state.track_files = {int(k): v for k, v in data.get("track_files", {}).items()}
        state.volume = {int(k): v for k, v in data.get("volume", {}).items()}
        state.pan = {int(k): v for k, v in data.get("pan", {}).items()}
        state.mute = {int(k): v for k, v in data.get("mute", {}).items()}
        state.solo = {int(k): v for k, v in data.get("solo", {}).items()}
        state.master_volume = data.get("master_volume", 0.0)
        state.fx_chains = {int(k): v for k, v in data.get("fx_chains", {}).items()}
        state.input_device = data.get("input_device")
        state.output_device = data.get("output_device")
        state.selected_model = data.get("selected_model", "qwen3:8b")
        state.chat_history = data.get("chat_history", [])
        return state

    def save(self, path=SESSION_FILE):
        try:
            with open(path, "w") as f:
                json.dump(self.to_dict(), f, indent=2)
            log_info(f"Session saved to {path}")
        except Exception as e:
            log_error(f"Failed to save session: {e}")

    @classmethod
    def load(cls, path=SESSION_FILE):
        if not os.path.exists(path):
            log_warning(f"Session file {path} not found. Using defaults.")
            return cls()
        try:
            with open(path, "r") as f:
                data = json.load(f)
            log_info(f"Session loaded from {path}")
            return cls.from_dict(data)
        except Exception as e:
            log_error(f"Failed to load session: {e}. Using defaults.")
            return cls()


