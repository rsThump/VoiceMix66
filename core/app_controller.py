"""
AppState and controller logic for VoiceMIX 66.

- AppState: Holds all persistent and runtime state (track files, mix state, device/model selection).
- Controller: Orchestrates updates between parser, audio engine, and GUI.
- All state changes are driven by parsed voice commands.
- Session is saved on exit and loaded on startup.

See VoiceMIX66_INSTRUCTIONS.txt for requirements.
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
        # Device/model selection
        self.input_device: Optional[int] = DEFAULT_INPUT_DEVICE
        self.output_device: Optional[int] = DEFAULT_OUTPUT_DEVICE
        self.selected_model: str = MODEL_CONFIG["default"]

        # Command and response history for GUI
        self.command_history = []  # List of user commands (strings)
        self.processing_history = []  # List of processing/NLP steps (strings)
        self.response_history = []  # List of LLM/intent responses (strings)

    def to_dict(self):
        return {
            "track_files": self.track_files,
            "volume": self.volume,
            "pan": self.pan,
            "mute": self.mute,
            "solo": self.solo,
            "input_device": self.input_device,
            "output_device": self.output_device,
            "selected_model": self.selected_model,
        }

    @classmethod
    def from_dict(cls, data):
        state = cls()
        state.track_files = {int(k): v for k, v in data.get("track_files", {}).items()}
        state.volume = {int(k): v for k, v in data.get("volume", {}).items()}
        state.pan = {int(k): v for k, v in data.get("pan", {}).items()}
        state.mute = {int(k): v for k, v in data.get("mute", {}).items()}
        state.solo = {int(k): v for k, v in data.get("solo", {}).items()}
        state.input_device = data.get("input_device")
        state.output_device = data.get("output_device")
        state.selected_model = data.get("selected_model", "qwen3:8b")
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

class AppController:
    """
    Main application controller for VoiceMIX 66.
    - Holds AppState
    - Updates state in response to parsed commands
    - Notifies GUI and audio engine of changes
    - Handles session persistence
    """
    def __init__(self):
        self.state = AppState.load()
        # Placeholders for module references
        self.gui = None
        self.audio_engine = None
        self.parser = None
        self.router = None
        self.stt_engine = None
        self._session_loaded = False

    def set_modules(self, gui, audio_engine, parser):
        print("[app_controller.py] set_modules: start")
        self.gui = gui
        print("[app_controller.py] set_modules: gui set")
        self.audio_engine = audio_engine
        print("[app_controller.py] set_modules: audio_engine set")
        self.parser = parser
        print("[app_controller.py] set_modules: parser set")
        # Register callback for state updates
        try:
            if hasattr(self.gui, "set_state_update_callback"):
                print("[app_controller.py] set_modules: setting gui state update callback")
                self.gui.set_state_update_callback(self.on_state_update)
            if hasattr(self.audio_engine, "set_state_update_callback"):
                print("[app_controller.py] set_modules: setting audio_engine state update callback")
                self.audio_engine.set_state_update_callback(self.on_state_update)            # Show session loaded feedback (only after GUI is fully initialized)
            if not self._session_loaded:
                self._session_loaded = True
                # Don't try to set GUI values during initialization - will be shown later
                print("[app_controller.py] set_modules: Session loaded (GUI feedback deferred until ready)")
        except Exception as e:
            print(f"[app_controller.py] set_modules: Exception occurred: {e}")
            import traceback
            traceback.print_exc()
        print("[app_controller.py] set_modules: end")

    def on_state_update(self):
        """Called when AppState changes; triggers GUI and audio updates, and auto-saves session."""
        try:
            if self.gui:
                self.gui.update()
            if self.audio_engine:
                self.audio_engine.update_from_state()
            self.save_session()
            # Show save feedback
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", "Session auto-saved.")
                except Exception:
                    pass
        except Exception as e:
            log_error(f"on_state_update error: {e}")
            print(f"[ERROR] on_state_update: {e}")
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error: {e}")
                except Exception:
                    pass

    def handle_command(self, command: str):
        """Process a parsed voice command and update state accordingly."""
        try:
            self.state.command_history.append(command)
            self.state.processing_history.append(f"Processing: {command}")
            response = f"Intent: {command}"
            self.state.response_history.append(response)
            self.on_state_update()
        except Exception as e:
            log_error(f"handle_command error: {e}")
            print(f"[ERROR] handle_command: {e}")
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error: {e}")
                except Exception:
                    pass

    def save_session(self):
        self.state.save()
        log_info("Session state saved.")

    def load_session(self):
        self.state = AppState.load()
        log_info("Session state loaded.")

    def trigger_ptt(self):
        """Trigger PTT voice input from GUI (same as spacebar)."""
        try:
            if self.stt_engine:
                self.stt_engine.start_recording()
                text = self.stt_engine.stop_recording()
                if text and self.parser and self.router:
                    intent = self.parser.parse(text)
                    self.router.route(intent)
        except Exception as e:
            log_error(f"trigger_ptt error: {e}")
            print(f"[ERROR] trigger_ptt: {e}")
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error: {e}")
                except Exception:
                    pass

# End of core/app_controller.py
