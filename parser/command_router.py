"""
command_router.py

Command router for VoiceMIX 66.
- Receives parsed intents from IntentParser.
- Maps intents to controller/audio engine actions.
- Handles logging and error reporting.

All state is driven by AppState from core.app_controller.
"""

from core.app_controller import AppController
from core.logging_utils import log_info, log_error

class CommandRouter:
    """
    Routes parsed intents to the appropriate controller/audio engine actions.
    """
    def __init__(self, controller: AppController):
        self.controller = controller
        self.audio_engine = controller.audio_engine
        self.gui = controller.gui

    def route(self, intent: dict):
        """
        Route a parsed intent to the correct action.
        """
        # Add to command/processing/response history for live GUI
        if hasattr(self.controller.state, 'command_history'):
            self.controller.state.command_history.append(str(intent.get('raw_command', '[unknown]')))
        if hasattr(self.controller.state, 'processing_history'):
            self.controller.state.processing_history.append(f"Parsed: {intent}")
        if not intent or 'error' in intent:
            log_error(f"Invalid or error intent: {intent}")
            if self.gui:
                import dearpygui.dearpygui as dpg
                dpg.set_value("llm_status", f"Error: {intent.get('error', 'Unknown error')}")
            return
        action = intent.get("action")
        track = intent.get("track")
        value = intent.get("value")
        file_path = intent.get("file_path")
        log_info(f"CommandRouter: Routing action '{action}' (track={track}, value={value}, file_path={file_path})")
        # Mute/unmute/solo/unsolo
        if action == "mute":
            if track:
                self.controller.state.mute[track] = True
                if self.audio_engine:
                    self.audio_engine.set_mute(track, True)
                self.controller.on_state_update()
        elif action == "unmute":
            if track:
                self.controller.state.mute[track] = False
                if self.audio_engine:
                    self.audio_engine.set_mute(track, False)
                self.controller.on_state_update()
        elif action == "solo":
            if track:
                self.controller.state.solo[track] = True
                if self.audio_engine:
                    self.audio_engine.set_solo(track, True)
                self.controller.on_state_update()
        elif action == "unsolo":
            if track:
                self.controller.state.solo[track] = False
                if self.audio_engine:
                    self.audio_engine.set_solo(track, False)
                self.controller.on_state_update()
        # Gain/volume (absolute or relative)
        elif action == "set_gain":
            if track and value is not None:
                try:
                    if value.startswith('+') or value.startswith('-'):
                        # Relative change
                        cur = float(self.controller.state.volume.get(track, 0.0))
                        new_val = cur + float(value)
                    else:
                        new_val = float(value)
                    self.controller.state.volume[track] = new_val
                    if self.audio_engine:
                        self.audio_engine.set_gain(track, new_val)
                    self.controller.on_state_update()
                except Exception as e:
                    log_error(f"Failed to set gain: {e}")
        # Pan
        elif action == "pan":
            if track and value is not None:
                try:
                    if value in ("left", "-1.0"):
                        pan_val = -1.0
                    elif value in ("right", "1.0"):
                        pan_val = 1.0
                    elif value in ("center", "0.0"):
                        pan_val = 0.0
                    else:
                        pan_val = float(value)
                    self.controller.state.pan[track] = pan_val
                    if self.audio_engine:
                        self.audio_engine.set_pan(track, pan_val)
                    self.controller.on_state_update()
                except Exception as e:
                    log_error(f"Failed to set pan: {e}")
        # Play/stop
        elif action == "play":
            if self.audio_engine:
                self.audio_engine.play()
        elif action == "stop":
            if self.audio_engine:
                self.audio_engine.stop()
        # Load track
        elif action == "load_track":
            if track and file_path:
                if self.audio_engine:
                    success = self.audio_engine.load_track(track, file_path)
                    if success:
                        self.controller.state.track_files[track] = file_path
                        self.controller.on_state_update()
                    else:
                        log_error(f"Failed to load file: {file_path}")
                        if self.gui:
                            import dearpygui.dearpygui as dpg
                            dpg.set_value("llm_status", f"Error: Could not load file {file_path}")
        # Device selection
        elif action == "set_device":
            device_type = intent.get("device_type")
            device_name = intent.get("device_name")
            if self.audio_engine and device_type and device_name:
                if device_type == "input":
                    self.audio_engine.set_input_device(device_name)
                    self.controller.state.input_device = device_name
                elif device_type == "output":
                    self.audio_engine.set_output_device(device_name)
                    self.controller.state.output_device = device_name
                self.controller.on_state_update()
        else:
            log_error(f"CommandRouter: Unknown action '{action}'")
            if self.gui:
                import dearpygui.dearpygui as dpg
                dpg.set_value("llm_status", f"Unknown action: {action}")

        # Real-time metering: update GUI with latest levels if available
        if self.audio_engine and hasattr(self.audio_engine, 'get_levels') and self.gui:
            levels = self.audio_engine.get_levels()
            for tid, level in levels.items():
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value(f"track_{tid}_level", level)
                except Exception:
                    pass
        # After routing, add to response history
        if hasattr(self.controller.state, 'response_history'):
            self.controller.state.response_history.append(str(intent))
        self.controller.on_state_update()

# End of parser/command_router.py
