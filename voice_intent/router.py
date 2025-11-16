"""
router.py

Command router for VoiceMIX 66.
- Receives parsed intents from IntentParser.
- Maps intents to controller/audio engine actions.
- Handles logging and error reporting.

All state is driven by AppState from core.state.
"""

from core.controller import AppController
from core.logging_utils import log_info, log_error
from typing import Optional
import os

# Map track names to numeric IDs
TRACK_NAME_TO_ID = {
    "vocals": 1,
    "drums": 2,
    "bass": 3,
    "guitar": 4,
    "track1": 1,
    "track2": 2,
    "track3": 3,
    "track4": 4,
    "track 1": 1,
    "track 2": 2,
    "track 3": 3,
    "track 4": 4,
}

def _parse_time_value(value_str: str) -> Optional[float]:
    """
    Parse time value from string.
    Supports: seconds (e.g., "30"), MM:SS (e.g., "1:30"), HH:MM:SS (e.g., "1:30:45")
    """
    if not value_str:
        return None
    try:
        # Try direct float (seconds)
        return float(value_str)
    except ValueError:
        pass
    # Try MM:SS or HH:MM:SS format
    parts = value_str.split(':')
    if len(parts) == 2:  # MM:SS
        try:
            minutes = int(parts[0])
            seconds = int(parts[1])
            return minutes * 60 + seconds
        except ValueError:
            pass
    elif len(parts) == 3:  # HH:MM:SS
        try:
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = int(parts[2])
            return hours * 3600 + minutes * 60 + seconds
        except ValueError:
            pass
    return None

def _resolve_track_id(track):
    """
    Convert track name or ID to numeric track ID (1-4).
    Returns None if track cannot be resolved.
    """
    if track is None:
        return None
    # If already a number, return it
    if isinstance(track, int):
        if 1 <= track <= 4:
            return track
        return None
    # If string, try to convert
    if isinstance(track, str):
        track_lower = track.lower().strip()
        # Check mapping
        if track_lower in TRACK_NAME_TO_ID:
            return TRACK_NAME_TO_ID[track_lower]
        # Try parsing "track 1", "track1", etc.
        if track_lower.startswith("track"):
            try:
                num = int(track_lower.replace("track", "").strip())
                if 1 <= num <= 4:
                    return num
            except ValueError:
                pass
        # Try direct number
        try:
            num = int(track_lower)
            if 1 <= num <= 4:
                return num
        except ValueError:
            pass
    return None

class CommandRouter:
    """
    Routes parsed intents to the appropriate controller/audio engine actions.
    """
    def __init__(self, controller: AppController):
        self.controller = controller
        # Don't cache audio_engine/gui - get them dynamically from controller
        # (they may not be set yet when router is created)
    
    @property
    def audio_engine(self):
        """Get audio engine dynamically from controller."""
        return self.controller.audio_engine if self.controller else None
    
    @property
    def gui(self):
        """Get GUI dynamically from controller."""
        return self.controller.gui if self.controller else None
    
    def _on_file_selected(self, track_id: int, app_data: dict):
        """Callback for file dialog selection."""
        try:
            if app_data and 'file_path_name' in app_data:
                file_path = app_data['file_path_name']
                if self.audio_engine:
                    success = self.audio_engine.load_track(track_id, file_path)
                    if success:
                        self.controller.state.track_files[track_id] = file_path
                        self.controller.on_state_update()
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", f"Loaded track {track_id}: {os.path.basename(file_path)}")
                            except Exception:
                                pass
                    else:
                        log_error(f"Failed to load file: {file_path}")
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", f"Error loading file")
                            except Exception:
                                pass
        except Exception as e:
            log_error(f"Error in file selection callback: {e}")

    def route(self, intent: dict):
        """
        Route a parsed intent to the correct action.
        """
        import sys
        print(f"[Router] route() called with intent: {intent}", flush=True)
        sys.stdout.flush()
        # Note: command_history and processing_history are now handled in controller.process_result()
        # to ensure proper ordering and avoid duplicates
        if not intent or 'error' in intent:
            print(f"[Router] Invalid or error intent: {intent}")
            log_error(f"Invalid or error intent: {intent}")
            if self.gui:
                import dearpygui.dearpygui as dpg
                dpg.set_value("llm_status", f"Error: {intent.get('error', 'Unknown error')}")
            return
        action = intent.get("action")
        track_raw = intent.get("track")
        track = _resolve_track_id(track_raw)  # Convert to numeric ID
        value = intent.get("value")
        file_path = intent.get("file_path")
        import sys
        print(f"[Router] Routing action '{action}' (track={track_raw}->{track}, value={value}, file_path={file_path})", flush=True)
        sys.stdout.flush()
        log_info(f"CommandRouter: Routing action '{action}' (track={track_raw}->{track}, value={value}, file_path={file_path})")
        # Mute/unmute/solo/unsolo
        if action == "mute":
            if track is None:
                log_error(f"Mute command requires a track, but got track={track_raw}")
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Mute command needs a track (e.g., 'mute track 1')")
                return
            log_info(f"Muting track {track}")
            self.controller.state.mute[track] = True
            if self.audio_engine:
                self.audio_engine.set_mute(track, True)
            self.controller.on_state_update()
            if self.gui:
                import dearpygui.dearpygui as dpg
                dpg.set_value("llm_status", f"Track {track} muted")
        elif action == "unmute":
            if track is None:
                log_error(f"Unmute command requires a track, but got track={track_raw}")
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Unmute command needs a track (e.g., 'unmute track 1')")
                return
            log_info(f"Unmuting track {track}")
            self.controller.state.mute[track] = False
            if self.audio_engine:
                self.audio_engine.set_mute(track, False)
            self.controller.on_state_update()
            if self.gui:
                import dearpygui.dearpygui as dpg
                dpg.set_value("llm_status", f"Track {track} unmuted")
        elif action == "solo":
            if track is None:
                log_error(f"Solo command requires a track, but got track={track_raw}")
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Solo command needs a track (e.g., 'solo track 1')")
                return
            log_info(f"Soloing track {track}")
            self.controller.state.solo[track] = True
            if self.audio_engine:
                self.audio_engine.set_solo(track, True)
            self.controller.on_state_update()
            if self.gui:
                import dearpygui.dearpygui as dpg
                dpg.set_value("llm_status", f"Track {track} soloed")
        elif action == "unsolo":
            if track is None:
                log_error(f"Unsolo command requires a track, but got track={track_raw}")
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Unsolo command needs a track (e.g., 'unsolo track 1')")
                return
            log_info(f"Unsoloing track {track}")
            self.controller.state.solo[track] = False
            if self.audio_engine:
                self.audio_engine.set_solo(track, False)
            self.controller.on_state_update()
            if self.gui:
                import dearpygui.dearpygui as dpg
                dpg.set_value("llm_status", f"Track {track} unsoloed")
        # Gain/volume (absolute or relative)
        elif action == "set_gain":
            if track is None:
                log_error(f"Volume command requires a track, but got track={track_raw}")
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Volume command needs a track (e.g., 'set track 1 volume to +6dB')")
                return
            if value is None:
                log_error(f"Volume command requires a value, but got value=None")
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Volume command needs a value (e.g., '+6dB' or '0dB')")
                return
            try:
                value_str = str(value)
                if value_str.startswith('+') or value_str.startswith('-'):
                    # Relative change
                    cur = float(self.controller.state.volume.get(track, 0.0))
                    new_val = cur + float(value_str)
                else:
                    new_val = float(value_str)
                log_info(f"Setting volume for track {track} to {new_val} dB")
                self.controller.state.volume[track] = new_val
                if self.audio_engine:
                    self.audio_engine.set_gain(track, new_val)
                self.controller.on_state_update()
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Track {track} volume set to {new_val:.1f} dB")
            except Exception as e:
                log_error(f"Failed to set gain: {e}")
                import traceback
                traceback.print_exc()
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error setting volume: {e}")
        # Pan
        elif action == "pan":
            if track is None:
                log_error(f"Pan command requires a track, but got track={track_raw}")
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Pan command needs a track (e.g., 'pan track 1 left')")
                return
            if value is None:
                log_error(f"Pan command requires a value, but got value=None")
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Pan command needs a direction (left/right/center) or percent")
                return
            try:
                # Handle string values
                if isinstance(value, str):
                    if value.lower() in ("left", "-1.0"):
                        pan_val = -1.0
                    elif value.lower() in ("right", "1.0"):
                        pan_val = 1.0
                    elif value.lower() in ("center", "0.0"):
                        pan_val = 0.0
                    else:
                        pan_val = float(value)
                else:
                    pan_val = float(value)
                
                log_info(f"Setting pan for track {track} to {pan_val}")
                self.controller.state.pan[track] = pan_val
                if self.audio_engine:
                    self.audio_engine.set_pan(track, pan_val)
                self.controller.on_state_update()
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Pan track {track} set to {pan_val:.2f}")
            except Exception as e:
                log_error(f"Failed to set pan: {e}")
                import traceback
                traceback.print_exc()
                if self.gui:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error setting pan: {e}")
        # Play/pause/stop
        elif action == "play":
            import sys
            print(f"[Router] Play action matched! audio_engine={self.audio_engine}", flush=True)
            sys.stdout.flush()
            log_info(f"Router: Play command received. audio_engine={self.audio_engine}")
            if self.audio_engine:
                print("[Router] Audio engine available, calling play()...", flush=True)
                sys.stdout.flush()
                log_info("Router: Executing play command - calling audio_engine.play()")
                try:
                    self.audio_engine.play()
                    print("[Router] play() call completed successfully", flush=True)
                    sys.stdout.flush()
                    log_info("Router: audio_engine.play() completed")
                except Exception as e:
                    print(f"[Router] ERROR calling play(): {e}")
                    log_error(f"Router: Error calling play(): {e}")
                    import traceback
                    traceback.print_exc()
                if self.gui:
                    try:
                        import dearpygui.dearpygui as dpg
                        dpg.set_value("llm_status", "Playing...")
                    except Exception:
                        pass
            else:
                print("[Router] ERROR: Audio engine not available!")
                log_error("Router: Cannot play - audio engine not available")
                if self.gui:
                    try:
                        import dearpygui.dearpygui as dpg
                        dpg.set_value("llm_status", "Error: Audio engine not available")
                    except Exception:
                        pass
        elif action == "pause":
            if self.audio_engine:
                log_info("Router: Executing pause command")
                self.audio_engine.pause()
                if self.gui:
                    try:
                        import dearpygui.dearpygui as dpg
                        dpg.set_value("llm_status", "Paused")
                    except Exception:
                        pass
            else:
                log_error("Router: Cannot pause - audio engine not available")
        elif action == "stop":
            if self.audio_engine:
                log_info("Router: Executing stop command")
                self.audio_engine.stop()
                if self.gui:
                    try:
                        import dearpygui.dearpygui as dpg
                        dpg.set_value("llm_status", "Stopped")
                    except Exception:
                        pass
            else:
                log_error("Router: Cannot stop - audio engine not available")
        # Seek/scrub
        elif action == "seek":
            if self.audio_engine and value is not None:
                try:
                    # Parse time value (could be seconds, MM:SS, or HH:MM:SS)
                    position_seconds = self._parse_time_value(value)
                    if position_seconds is not None:
                        # Seek all tracks to same position
                        for track_id in range(1, 5):
                            if self.controller.state.track_files.get(track_id):
                                self.audio_engine.seek(track_id, position_seconds)
                        self.controller.on_state_update()
                except Exception as e:
                    log_error(f"Failed to seek: {e}")
        # Load track
        elif action == "load_track":
            if track:
                if file_path:
                    # Load from specified file path
                    if self.audio_engine:
                        success = self.audio_engine.load_track(track, file_path)
                        if success:
                            self.controller.state.track_files[track] = file_path
                            self.controller.on_state_update()
                            if self.gui:
                                try:
                                    import dearpygui.dearpygui as dpg
                                    dpg.set_value("llm_status", f"Loaded track {track}: {os.path.basename(file_path)}")
                                except Exception:
                                    pass
                        else:
                            log_error(f"Failed to load file: {file_path}")
                            if self.gui:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", f"Error: Could not load file {file_path}")
                else:
                    # No file path specified - open file dialog
                    if self.gui:
                        try:
                            import dearpygui.dearpygui as dpg
                            # Open file dialog for audio files
                            file_dialog_tag = f"load_track_{track}_dialog"
                            with dpg.file_dialog(
                                directory_selector=False,
                                width=700,
                                height=400,
                                tag=file_dialog_tag,
                                callback=lambda s, a, u: self._on_file_selected(track, a),
                                file_count=1,
                                default_path=os.getcwd(),
                                default_filename="",
                                modal=True
                            ):
                                dpg.add_file_extension("Audio files (*.wav *.flac){.wav,.flac}")
                                dpg.add_file_extension("WAV files (*.wav){.wav}")
                                dpg.add_file_extension("FLAC files (*.flac){.flac}")
                            
                            dpg.show_item(file_dialog_tag)
                            if self.gui:
                                dpg.set_value("llm_status", f"Select file for track {track}")
                        except Exception as e:
                            log_error(f"Failed to open file dialog: {e}")
                            if self.gui:
                                try:
                                    import dearpygui.dearpygui as dpg
                                    dpg.set_value("llm_status", f"Error opening file dialog: {e}")
                                except Exception:
                                    pass
            elif not track:
                log_error(f"CommandRouter: load_track requires valid track ID, got '{track_raw}'")
        # FX effects
        elif action == "add_effect":
            if track and intent.get("effect_name"):
                effect_name = intent.get("effect_name")
                if self.audio_engine:
                    self.audio_engine.add_effect(track, effect_name)
                    self.controller.on_state_update()
        elif action == "remove_effect":
            if track and intent.get("effect_name"):
                effect_name = intent.get("effect_name")
                if self.audio_engine:
                    self.audio_engine.remove_effect(track, effect_name)
                    self.controller.on_state_update()
        elif action == "list_effects":
            if self.audio_engine:
                # Get list of available effects from FX processor
                effects = self.audio_engine.fx_processor.get_available_effects()
                
                if effects:
                    # Format effect list for display
                    lines = ["Available Effects:"]
                    
                    # Group by decade (for future extensibility)
                    decades = {}
                    for effect_key, effect_info in effects.items():
                        decade = effect_info.get("decade", "Unknown")
                        if decade not in decades:
                            decades[decade] = []
                        decades[decade].append((effect_key, effect_info))
                    
                    # Display effects grouped by decade
                    for decade in sorted(decades.keys()):
                        lines.append(f"\n{decade}:")
                        for effect_key, effect_info in sorted(decades[decade], key=lambda x: x[1].get("name", "")):
                            effect_name = effect_info.get("name", effect_key.capitalize())
                            description = effect_info.get("description", "No description")
                            lines.append(f"  • {effect_name}: {description}")
                    
                    # Join all lines and add to response_history
                    response_text = "\n".join(lines)
                    
                    # Add to response_history (will appear in green box)
                    if hasattr(self.controller.state, 'response_history'):
                        self.controller.state.response_history.append(response_text)
                        if len(self.controller.state.response_history) > 50:
                            self.controller.state.response_history = self.controller.state.response_history[-50:]
                    
                    # Update GUI to refresh history boxes
                    if self.gui:
                        try:
                            self.gui.update_history_boxes()
                        except Exception:
                            pass
                    
                    log_info("Displayed list of available effects")
                else:
                    error_msg = "No effects available"
                    log_error(error_msg)
                    if hasattr(self.controller.state, 'response_history'):
                        self.controller.state.response_history.append(error_msg)
                        if len(self.controller.state.response_history) > 50:
                            self.controller.state.response_history = self.controller.state.response_history[-50:]
                    if self.gui:
                        try:
                            self.gui.update_history_boxes()
                        except Exception:
                            pass
            else:
                error_msg = "Audio engine not available"
                log_error(error_msg)
                if hasattr(self.controller.state, 'response_history'):
                    self.controller.state.response_history.append(error_msg)
                    if len(self.controller.state.response_history) > 50:
                        self.controller.state.response_history = self.controller.state.response_history[-50:]
                if self.gui:
                    try:
                        self.gui.update_history_boxes()
                    except Exception:
                        pass
        elif action == "show_effect_params":
            effect_name = intent.get("effect_name")
            if effect_name and self.audio_engine:
                # Get parameter information from FX processor
                param_info = self.audio_engine.fx_processor.get_effect_param_info(effect_name)
                
                if param_info:
                    # Format parameter information for display
                    lines = [f"{effect_name.capitalize()} Parameters:"]
                    for param_name, info in param_info.items():
                        default_val = info.get("default", "N/A")
                        param_type = info.get("type", "unknown")
                        param_range = info.get("range", "N/A")
                        description = info.get("description", "No description")
                        
                        # Format parameter line
                        param_line = f"  • {param_name}:"
                        param_line += f" Default={default_val}"
                        if param_type != "unknown":
                            param_line += f", Type={param_type}"
                        if param_range != "N/A":
                            param_line += f", Range={param_range}"
                        param_line += f" - {description}"
                        lines.append(param_line)
                    
                    # Join all lines and add to response_history
                    response_text = "\n".join(lines)
                    
                    # Add to response_history (will appear in green box)
                    if hasattr(self.controller.state, 'response_history'):
                        self.controller.state.response_history.append(response_text)
                        if len(self.controller.state.response_history) > 50:
                            self.controller.state.response_history = self.controller.state.response_history[-50:]
                    
                    # Update GUI to refresh history boxes
                    if self.gui:
                        try:
                            self.gui.update_history_boxes()
                        except Exception:
                            pass
                    
                    log_info(f"Displayed parameters for {effect_name}")
                else:
                    error_msg = f"Effect '{effect_name}' not found or has no parameters"
                    log_error(error_msg)
                    if hasattr(self.controller.state, 'response_history'):
                        self.controller.state.response_history.append(error_msg)
                        if len(self.controller.state.response_history) > 50:
                            self.controller.state.response_history = self.controller.state.response_history[-50:]
                    if self.gui:
                        try:
                            self.gui.update_history_boxes()
                        except Exception:
                            pass
            else:
                error_msg = "Please specify an effect name (e.g., 'Show reverb parameters')"
                log_error(error_msg)
                if hasattr(self.controller.state, 'response_history'):
                    self.controller.state.response_history.append(error_msg)
                    if len(self.controller.state.response_history) > 50:
                        self.controller.state.response_history = self.controller.state.response_history[-50:]
                if self.gui:
                    try:
                        self.gui.update_history_boxes()
                    except Exception:
                        pass
        elif action == "set_effect_param":
            if track and intent.get("effect_name") and intent.get("param_name"):
                effect_name = intent.get("effect_name")
                param_name = intent.get("param_name")
                param_value = intent.get("param_value")
                
                if self.audio_engine:
                    # Handle relative changes (increase/decrease)
                    if param_value == "increase" or param_value == "decrease":
                        # Get current parameter value from FX chain
                        current_value = None
                        fx_chain = self.controller.state.fx_chains.get(track, [])
                        for config in fx_chain:
                            if isinstance(config, dict) and config.get("name") == effect_name:
                                current_value = config.get(param_name)
                                break
                        
                        if current_value is None:
                            # Use default value for this parameter
                            defaults = {
                                "reverb": {"room_size": 0.5},
                                "compressor": {"threshold_db": -20.0, "ratio": 4.0},
                                "gain": {"gain_db": 0.0},
                                "distortion": {"drive_db": 20.0},
                                "highpass": {"cutoff_frequency_hz": 80.0},
                                "lowpass": {"cutoff_frequency_hz": 8000.0},
                            }
                            effect_defaults = defaults.get(effect_name, {})
                            current_value = effect_defaults.get(param_name, 0.0)
                        
                        # Calculate relative change (10% increase/decrease)
                        if param_value == "increase":
                            if param_name.endswith("_db"):
                                param_value = current_value + 3.0  # +3dB
                            elif param_name == "ratio":
                                param_value = current_value * 1.5  # 50% increase
                            elif param_name == "room_size":
                                param_value = min(1.0, current_value + 0.1)  # +0.1, cap at 1.0
                            elif param_name.endswith("_hz"):
                                param_value = current_value * 1.2  # 20% increase
                            else:
                                param_value = current_value * 1.1  # 10% increase
                        else:  # decrease
                            if param_name.endswith("_db"):
                                param_value = current_value - 3.0  # -3dB
                            elif param_name == "ratio":
                                param_value = max(1.0, current_value / 1.5)  # 50% decrease, min 1.0
                            elif param_name == "room_size":
                                param_value = max(0.0, current_value - 0.1)  # -0.1, min 0.0
                            elif param_name.endswith("_hz"):
                                param_value = max(20.0, current_value / 1.2)  # 20% decrease, min 20Hz
                            else:
                                param_value = current_value * 0.9  # 10% decrease
                    
                    # Ensure effect exists, add with default params if not
                    fx_chain = self.controller.state.fx_chains.get(track, [])
                    effect_exists = any(
                        (isinstance(c, dict) and c.get("name") == effect_name) or
                        (isinstance(c, str) and c == effect_name)
                        for c in fx_chain
                    )
                    
                    if not effect_exists:
                        # Add effect first with default params
                        self.audio_engine.add_effect(track, effect_name)
                    
                    # Set the parameter
                    try:
                        param_value_float = float(param_value)
                        success = self.audio_engine.set_effect_param(track, effect_name, param_name, param_value_float)
                        if success:
                            self.controller.on_state_update()
                            if self.gui:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", f"Set {effect_name} {param_name} to {param_value_float}")
                        else:
                            log_error(f"Failed to set {effect_name}.{param_name}")
                            if self.gui:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", f"Effect {effect_name} not found on track {track}")
                    except (ValueError, TypeError) as e:
                        log_error(f"Invalid parameter value '{param_value}': {e}")
                        if self.gui:
                            import dearpygui.dearpygui as dpg
                            dpg.set_value("llm_status", f"Invalid parameter value: {param_value}")
        # Export/mixdown
        elif action == "export":
            if self.audio_engine:
                # Extract file path from intent or use default
                export_path = intent.get("file_path") or file_path or "mixdown.wav"
                format_type = "wav"
                if export_path.lower().endswith('.flac'):
                    format_type = "flac"
                success = self.audio_engine.export_mixdown(export_path, format_type)
                if success:
                    log_info(f"Mixdown exported to {export_path}")
                    if self.gui:
                        import dearpygui.dearpygui as dpg
                        dpg.set_value("llm_status", f"Exported to {export_path}")
                else:
                    log_error("Export failed")
                    if self.gui:
                        import dearpygui.dearpygui as dpg
                        dpg.set_value("llm_status", "Export failed")
        # Master bus
        elif action == "set_master_volume":
            if value is not None:
                try:
                    if isinstance(value, str) and (value.startswith('+') or value.startswith('-')):
                        # Relative change
                        cur = float(self.controller.state.master_volume)
                        new_val = cur + float(value)
                    else:
                        new_val = float(value)
                    self.controller.state.master_volume = new_val
                    if self.audio_engine:
                        self.audio_engine.set_master_volume(new_val)
                    self.controller.on_state_update()
                except Exception as e:
                    log_error(f"Failed to set master volume: {e}")
        # Device selection
        elif action == "set_input_device":
            device_name = intent.get("device_name")
            if self.audio_engine:
                if device_name:
                    # Try to find device by name (fuzzy match)
                    success = False
                    # Exact match first
                    for d in self.audio_engine.input_devices:
                        if d.get('name', '').lower() == device_name.lower():
                            device_name = d.get('name')
                            success = self.audio_engine.set_input_device(device_name)
                            break
                    # Partial match if exact fails
                    if not success:
                        for d in self.audio_engine.input_devices:
                            if device_name.lower() in d.get('name', '').lower():
                                device_name = d.get('name')
                                success = self.audio_engine.set_input_device(device_name)
                                break
                    if success:
                        self.controller.state.input_device = device_name
                        # Update STT engine to use selected device
                        if hasattr(self.controller, 'stt_engine') and self.controller.stt_engine:
                            self.controller.stt_engine.set_input_device(device_name)
                            log_info(f"STT input device updated to: {device_name}")
                        self.controller.on_state_update()
                        # Update GUI dropdown
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                if dpg.does_item_exist("input_device_combo"):
                                    dpg.set_value("input_device_combo", device_name)
                                dpg.set_value("llm_status", f"Input device set to: {device_name}")
                            except Exception:
                                pass
                    else:
                        log_error(f"Input device '{device_name}' not found")
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", f"Input device '{device_name}' not found")
                            except Exception:
                                pass
                else:
                    # List available input devices
                    device_list = [d.get('name', 'Unknown') for d in self.audio_engine.input_devices]
                    log_info(f"Available input devices: {device_list}")
                    if self.gui:
                        try:
                            import dearpygui.dearpygui as dpg
                            dpg.set_value("llm_status", f"Input devices: {', '.join(device_list[:5])}")
                        except Exception:
                            pass
        elif action == "set_output_device":
            device_name = intent.get("device_name")
            if self.audio_engine:
                if device_name:
                    # Try to find device by name (fuzzy match)
                    success = False
                    # Exact match first
                    for d in self.audio_engine.output_devices:
                        if d.get('name', '').lower() == device_name.lower():
                            device_name = d.get('name')
                            success = self.audio_engine.set_output_device(device_name)
                            break
                    # Partial match if exact fails
                    if not success:
                        for d in self.audio_engine.output_devices:
                            if device_name.lower() in d.get('name', '').lower():
                                device_name = d.get('name')
                                success = self.audio_engine.set_output_device(device_name)
                                break
                    if success:
                        self.controller.state.output_device = device_name
                        self.controller.on_state_update()
                        # Update GUI dropdown
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                if dpg.does_item_exist("output_device_combo"):
                                    dpg.set_value("output_device_combo", device_name)
                                dpg.set_value("llm_status", f"Output device set to: {device_name}")
                            except Exception:
                                pass
                    else:
                        log_error(f"Output device '{device_name}' not found")
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", f"Output device '{device_name}' not found")
                            except Exception:
                                pass
                else:
                    # List available output devices
                    device_list = [d.get('name', 'Unknown') for d in self.audio_engine.output_devices]
                    log_info(f"Available output devices: {device_list}")
                    if self.gui:
                        try:
                            import dearpygui.dearpygui as dpg
                            dpg.set_value("llm_status", f"Output devices: {', '.join(device_list[:5])}")
                        except Exception:
                            pass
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

