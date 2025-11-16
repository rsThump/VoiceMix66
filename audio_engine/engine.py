"""
engine.py

Audio engine for VoiceMIX 66.
- Uses sounddevice (ASIO backend) for low-latency audio I/O.
- Supports device selection/configuration, mono/stereo WAV/FLAC playback, and real-time level metering.
- Handles gain, pan, mute, solo per track (voice-controlled only).
- Integrates error handling, device validation, and session persistence.
- Placeholder for future effects integration.

All state is driven by AppState from core.state.
"""

import sounddevice as sd
import soundfile as sf
import numpy as np
from threading import Thread, Event, Lock
from typing import Dict, Optional
from core.state import AppState
from core.logging_utils import log_info, log_warning, log_error
from .fx_processor import FXProcessor
from transport.transport import TransportController

class AudioEngine:
    """
    Audio engine for VoiceMIX 66.
    Handles device selection, track loading, playback, and metering.
    """
    def __init__(self, app_state: AppState, on_meter_update=None):
        self.state = app_state
        self.on_meter_update = on_meter_update  # Callback for metering
        self.input_device = None
        self.output_device = None
        self.tracks: Dict[int, Optional[dict]] = {i: None for i in range(1, 5)}  # Holds loaded audio data per track
        self.stream = None
        self._stop_event = Event()
        self._meter_thread = None
        self._last_levels = {}
        self._recent_output_levels = {}  # Track actual output levels for accurate metering
        self._samplerate = 44100  # Default, will be updated from tracks
        self.fx_processor = FXProcessor(samplerate=self._samplerate)
        # Transport controller for play/pause/stop/seek
        self.transport = TransportController()
        log_info("AudioEngine initialized.")
        self._load_devices()

    def _load_devices(self):
        """Enumerate and store available input/output devices, prefer ASIO if available, and select Device 1 by default (skipping Sound Mapper)."""
        try:
            # Find ASIO hostapi index if available (for info/logging only)
            hostapis = sd.query_hostapis()
            asio_found = False
            for api in hostapis:
                if isinstance(api, dict) and 'asio' in str(api.get('name', '')).lower():
                    asio_found = True
                    log_info(f"ASIO hostapi found: {api.get('name')}")
                    break
            if not asio_found:
                log_warning("ASIO hostapi not found; using system default audio backend.")
            devices = sd.query_devices()
            # Filter input/output devices, skip Microsoft Sound Mapper (usually index 0)
            self.input_devices = [d for d in devices if isinstance(d, dict) and d.get('max_input_channels', 0) > 0]
            self.output_devices = [d for d in devices if isinstance(d, dict) and d.get('max_output_channels', 0) > 0]
            # Always select Device 1 (index 1 in device list, skipping Sound Mapper) if available
            if len(self.input_devices) > 1:
                self.input_device = self.input_devices[1]['name']
                log_info(f"Default input device set to: {self.input_device}")
            elif len(self.input_devices) > 0:
                self.input_device = self.input_devices[0]['name']
                log_info(f"Default input device set to: {self.input_device}")
            else:
                self.input_device = None
                log_warning("No input devices found.")
            if len(self.output_devices) > 1:
                self.output_device = self.output_devices[1]['name']
                log_info(f"Default output device set to: {self.output_device}")
            elif len(self.output_devices) > 0:
                self.output_device = self.output_devices[0]['name']
                log_info(f"Default output device set to: {self.output_device}")
            else:
                self.output_device = None
                log_warning("No output devices found.")
        except Exception as e:
            log_error(f"Device enumeration failed: {e}")

    def select_devices(self, input_device: int, output_device: int):
        """Set input/output device by index. Updates AppState and restarts stream if needed."""
        self.input_device = input_device
        self.output_device = output_device
        self.state.input_device = input_device
        self.state.output_device = output_device
        log_info(f"Audio devices set: input={input_device}, output={output_device}")
        # TODO: Restart stream if running

    def set_output_device(self, device_name):
        """Set output device by name."""
        for d in self.output_devices:
            if d['name'] == device_name:
                self.output_device = device_name
                return True
        return False

    def set_input_device(self, device_name):
        """Set input device by name."""
        for d in self.input_devices:
            if d['name'] == device_name:
                self.input_device = device_name
                return True
        return False

    def load_track(self, track_id: int, file_path: str):
        """Load audio file for a track. Supports WAV/FLAC, mono/stereo."""
        try:
            data, samplerate = sf.read(file_path, always_2d=True)
            # Ensure stereo (2 channels)
            if data.shape[1] == 1:
                data = np.tile(data, (1, 2))
            elif data.shape[1] > 2:
                data = data[:, :2]  # Take first 2 channels
            
            self.tracks[track_id] = {
                "data": data,
                "samplerate": samplerate,
                "file_path": file_path
            }
            # Update samplerate (use highest if multiple tracks)
            if samplerate > self._samplerate:
                self._samplerate = samplerate
                self.fx_processor.samplerate = samplerate
            
            # Reset position for this track
            self.transport.set_position(track_id, 0)
            
            self.state.track_files[track_id] = file_path
            log_info(f"Loaded track {track_id} from {file_path} (shape: {data.shape}, samplerate: {samplerate})")
            return True
        except Exception as e:
            log_error(f"Failed to load track {track_id} from {file_path}: {e}")
            self.tracks[track_id] = None
            return False

    def play(self):
        """Start or resume playback for all loaded tracks."""
        loaded_tracks = [tid for tid in range(1, 5) if self.tracks[tid] is not None]
        print(f"[AudioEngine] play() called. Loaded tracks: {loaded_tracks}")
        log_info(f"AudioEngine.play() called. Tracks: {loaded_tracks}")
        
        if not any(self.tracks.values()):
            print("[AudioEngine] No tracks loaded - returning early")
            log_warning("No tracks loaded.")
            # Provide user feedback via GUI if available
            if hasattr(self, 'on_meter_update') and self.on_meter_update:
                try:
                    # Try to update GUI status (if callback supports it)
                    import dearpygui.dearpygui as dpg
                    if dpg.does_item_exist("llm_status"):
                        dpg.set_value("llm_status", "No tracks loaded. Load a track first.")
                except Exception:
                    pass
            return
        
        # Stop existing stream if running
        if self.stream is not None:
            print("[AudioEngine] Stopping existing stream...")
            try:
                log_info("Stopping existing stream before starting new playback")
                self.stream.stop()
                self.stream.close()
            except Exception as e:
                print(f"[AudioEngine] Error stopping stream: {e}")
                log_error(f"Error stopping existing stream: {e}")
            finally:
                self.stream = None
        
        if self.transport.is_paused():
            # Resume from current position
            print("[AudioEngine] Resuming paused playback")
            log_info("Resuming paused playback")
            self.transport.play()
            self._stop_event.clear()
            # Restart stream if not running
            if self.stream is None:
                print("[AudioEngine] Stream is None, starting stream...")
                self._start_stream()
                self._start_metering()
            log_info("Playback resumed.")
        else:
            # Start from beginning (or current position if already playing)
            print("[AudioEngine] Starting new playback")
            log_info("Starting new playback")
            self.transport.play()
            self._stop_event.clear()
            print("[AudioEngine] Calling _start_stream()...")
            self._start_stream()
            print("[AudioEngine] Calling _start_metering()...")
            self._start_metering()
            print("[AudioEngine] Playback started.")
            log_info("Playback started.")

    def pause(self):
        """Pause playback (keeps position)."""
        self.transport.pause()
        log_info("Playback paused.")
    
    def stop(self):
        """Stop playback and reset positions."""
        self.transport.stop()
        self._stop_event.set()
        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except (sd.PortAudioError, AttributeError) as e:
                log_warning(f"Error stopping stream (may be disconnected): {e}")
            finally:
                self.stream = None
        if self._meter_thread:
            self._meter_thread.join(timeout=1.0)  # Don't wait forever
            self._meter_thread = None
        # Clear recent output levels
        self._recent_output_levels.clear()
        log_info("Playback stopped.")

    def _start_stream(self):
        """Start the output stream for playback with streaming callback."""
        valid_tracks = [tid for tid in range(1, 5) if self.tracks[tid] is not None]
        if not valid_tracks:
            log_warning("No valid tracks loaded for playback.")
            return
        
        # Get samplerate (use first track's rate, or default)
        samplerate = self._samplerate
        if valid_tracks:
            samplerate = self.tracks[valid_tracks[0]]['samplerate']
        
        def audio_callback(outdata, frames, time, status):
            """Streaming audio callback that applies gain/pan/mute/solo."""
            # Handle device errors/disconnection
            if status:
                log_error(f"Audio callback status: {status}")
                if status.input_underflow or status.output_underflow:
                    log_warning("Audio buffer underflow detected - device may be disconnected")
                if status.input_overflow or status.output_overflow:
                    log_warning("Audio buffer overflow detected")
            
            if self._stop_event.is_set() or not self.transport.is_playing():
                outdata.fill(0)
                raise sd.CallbackStop()
            
            if self.transport.is_paused():
                # Return silence when paused
                outdata.fill(0)
                return
            
            try:
                # Initialize mix buffer
                mix = np.zeros((frames, 2), dtype=np.float32)
                
                # Check if any track is soloed
                any_soloed = any(self.state.solo.get(tid, False) for tid in valid_tracks)
                
                # Process each track
                for track_id in valid_tracks:
                    track = self.tracks[track_id]
                    if track is None:
                        continue
                    
                    # Check mute/solo
                    is_muted = self.state.mute.get(track_id, False)
                    is_soloed = self.state.solo.get(track_id, False)
                    
                    # Get current position FIRST (before checking mute/solo)
                    # This ensures position advances even when muted, keeping tracks in sync
                    pos = self.transport.get_position(track_id).get(track_id, 0)
                    track_data = track['data']
                    track_len = track_data.shape[0]
                    
                    if pos >= track_len:
                        # Track finished, skip
                        continue
                    
                    # Calculate end position and advance playback position
                    # This happens even when muted to keep tracks synchronized
                    end_pos = min(pos + frames, track_len)
                    self.transport.set_position(track_id, end_pos)
                    
                    # Now check mute/solo - if muted, skip mixing but position already advanced
                    if is_muted:
                        continue
                    if any_soloed and not is_soloed:
                        continue
                    
                    # Read frames from current position (only if not muted/soloed)
                    chunk = track_data[pos:end_pos].astype(np.float32)
                    
                    # Apply gain (convert dB to linear)
                    gain_db = self.state.volume.get(track_id, 0.0)
                    gain_linear = 10.0 ** (gain_db / 20.0)
                    chunk = chunk * gain_linear
                    
                    # Apply FX chain
                    chunk = self.fx_processor.process(track_id, chunk)
                    
                    # Apply pan (-1.0 = left, 0.0 = center, 1.0 = right)
                    pan = self.state.pan.get(track_id, 0.0)
                    if pan != 0.0:
                        # Pan law: constant power panning
                        # pan = -1.0: full left, pan = 0.0: center, pan = 1.0: full right
                        left_gain = np.sqrt((1.0 - pan) / 2.0)
                        right_gain = np.sqrt((1.0 + pan) / 2.0)
                        chunk[:, 0] *= left_gain
                        chunk[:, 1] *= right_gain
                    
                    # Pad if needed (end of track)
                    if chunk.shape[0] < frames:
                        padding = np.zeros((frames - chunk.shape[0], 2), dtype=np.float32)
                        chunk = np.vstack([chunk, padding])
                    
                    # Mix into output
                    mix += chunk
                
                # Apply master bus gain
                master_gain_db = self.state.master_volume
                master_gain_linear = 10.0 ** (master_gain_db / 20.0)
                mix = mix * master_gain_linear
                
                # Normalize to prevent clipping (simple limiter)
                max_val = np.max(np.abs(mix))
                if max_val > 1.0:
                    mix = mix / max_val
                
                # Track output levels for accurate metering (RMS of actual output)
                for track_id in valid_tracks:
                    if track_id in self.tracks and self.tracks[track_id] is not None:
                        # Calculate RMS from the mixed output (approximate per-track contribution)
                        # This is more accurate than reading from track data
                        if track_id not in self._recent_output_levels:
                            self._recent_output_levels[track_id] = []
                        # Calculate RMS of this frame
                        rms = np.sqrt(np.mean(mix.astype(np.float32) ** 2))
                        self._recent_output_levels[track_id].append(rms)
                        # Keep only last 20 frames (~1 second at 50ms updates)
                        if len(self._recent_output_levels[track_id]) > 20:
                            self._recent_output_levels[track_id].pop(0)
                
                outdata[:] = mix
            except sd.PortAudioError as e:
                log_error(f"PortAudio error in callback: {e}")
                # Try to recover by stopping stream
                outdata.fill(0)
                raise sd.CallbackStop()
            except Exception as e:
                log_error(f"Unexpected error in audio callback: {e}")
                outdata.fill(0)
                # Don't stop on unexpected errors, just output silence
        
        try:
            # Ensure no existing stream
            if self.stream is not None:
                try:
                    self.stream.stop()
                    self.stream.close()
                except Exception:
                    pass
                self.stream = None
            
            # Convert device name to device index if needed
            device_id = None
            if self.output_device:
                # Try to find device by name
                devices = sd.query_devices()
                for i, d in enumerate(devices):
                    if isinstance(d, dict) and d.get('name') == self.output_device:
                        device_id = i
                        break
                if device_id is None:
                    log_warning(f"Output device '{self.output_device}' not found, using default")
                    device_id = None  # Use default
            
            print(f"[AudioEngine] Starting audio stream: samplerate={samplerate}, device={device_id} ({self.output_device})")
            log_info(f"Starting audio stream: samplerate={samplerate}, device={device_id} ({self.output_device})")
            self.stream = sd.OutputStream(
                samplerate=samplerate,
                channels=2,
                device=device_id,  # Use device index, not name
                callback=audio_callback,
                blocksize=512,  # Small blocksize for low latency
                latency='low'  # Request low latency
            )
            print("[AudioEngine] OutputStream created, calling start()...")
            self.stream.start()
            print("[AudioEngine] Stream started successfully!")
            log_info("Audio stream started successfully")
        except sd.PortAudioError as e:
            log_error(f"Failed to start audio stream: {e}")
            log_warning("Device may be disconnected or unavailable. Attempting recovery...")
            # Try to recover by reloading devices and using default
            self._load_devices()
            try:
                if self.stream is not None:
                    try:
                        self.stream.stop()
                        self.stream.close()
                    except Exception:
                        pass
                    self.stream = None
                
                log_info("Attempting recovery with default audio device")
                self.stream = sd.OutputStream(
                    samplerate=samplerate,
                    channels=2,
                    device=None,  # Use default device
                    callback=audio_callback,
                    blocksize=512,
                    latency='low'
                )
                self.stream.start()
                log_info("Recovered using default audio device")
            except Exception as e2:
                log_error(f"Recovery failed: {e2}")
                import traceback
                traceback.print_exc()
                self.transport.stop()
                self.stream = None
        except Exception as e:
            log_error(f"Unexpected error starting stream: {e}")
            import traceback
            traceback.print_exc()
            self.transport.stop()
            self.stream = None

    def _start_metering(self):
        """Start a thread to update level meters in real time using actual output levels."""
        def meter_loop():
            while self.transport.is_playing() and not self._stop_event.is_set():
                levels = {}
                for track_id in range(1, 5):
                    track = self.tracks[track_id]
                    if track is not None and not self.transport.is_paused():
                        # Use actual output levels from audio callback (more accurate)
                        if track_id in self._recent_output_levels and len(self._recent_output_levels[track_id]) > 0:
                            # Average RMS over recent frames for smooth metering
                            recent_rms = self._recent_output_levels[track_id]
                            avg_rms = np.mean(recent_rms)
                            levels[track_id] = float(avg_rms)
                        else:
                            # Fallback: calculate from current position in track
                            pos = self.transport.get_position(track_id).get(track_id, 0)
                            track_data = track['data']
                            # Read last 2048 samples (more accurate than 1000)
                            start_pos = max(0, pos - 2048)
                            chunk = track_data[start_pos:pos]
                            
                            if chunk.size > 0:
                                rms = np.sqrt(np.mean(chunk.astype(np.float32) ** 2))
                                levels[track_id] = float(rms)
                            else:
                                levels[track_id] = 0.0
                    else:
                        levels[track_id] = 0.0
                        # Clear recent levels when paused/stopped
                        if track_id in self._recent_output_levels:
                            self._recent_output_levels[track_id] = []
                
                self._last_levels = levels
                if self.on_meter_update:
                    self.on_meter_update(levels)
                self._stop_event.wait(0.05)
        self._meter_thread = Thread(target=meter_loop, daemon=True)
        self._meter_thread.start()

    def set_gain(self, track_id: int, gain_db: float):
        """Set gain (dB) for a track."""
        self.state.volume[track_id] = gain_db
        log_info(f"Set gain for track {track_id} to {gain_db} dB")

    def set_pan(self, track_id: int, pan: float):
        """Set pan (-1.0 left to 1.0 right) for a track."""
        self.state.pan[track_id] = pan
        log_info(f"Set pan for track {track_id} to {pan}")

    def set_mute(self, track_id: int, mute: bool):
        """Mute or unmute a track."""
        self.state.mute[track_id] = mute
        log_info(f"Set mute for track {track_id} to {mute}")

    def set_solo(self, track_id: int, solo: bool):
        """Solo or unsolo a track."""
        self.state.solo[track_id] = solo
        log_info(f"Set solo for track {track_id} to {solo}")
    
    def set_master_volume(self, gain_db: float):
        """Set master bus volume (dB)."""
        self.state.master_volume = gain_db
        log_info(f"Set master volume to {gain_db} dB")
    
    def add_effect(self, track_id: int, effect_name: str, params: dict = None):
        """Add an effect to a track's FX chain with optional parameters."""
        if track_id not in self.state.fx_chains:
            self.state.fx_chains[track_id] = []
        
        # Check if effect already exists
        existing_idx = None
        for idx, config in enumerate(self.state.fx_chains[track_id]):
            if isinstance(config, dict) and config.get("name") == effect_name:
                existing_idx = idx
                break
            elif isinstance(config, str) and config == effect_name:
                existing_idx = idx
                break
        
        # Create effect config
        effect_config = {"name": effect_name}
        if params:
            effect_config.update(params)
        
        if existing_idx is not None:
            # Update existing effect
            self.state.fx_chains[track_id][existing_idx] = effect_config
            log_info(f"Updated effect '{effect_name}' on track {track_id} with params: {params}")
        else:
            # Add new effect
            self.state.fx_chains[track_id].append(effect_config)
            log_info(f"Added effect '{effect_name}' to track {track_id}")
        
        self.fx_processor.update_fx_chain(track_id, self.state.fx_chains[track_id])
    
    def remove_effect(self, track_id: int, effect_name: str):
        """Remove an effect from a track's FX chain."""
        if track_id in self.state.fx_chains:
            # Find and remove effect (handles both dict and string formats)
            to_remove = []
            for idx, config in enumerate(self.state.fx_chains[track_id]):
                if isinstance(config, dict) and config.get("name") == effect_name:
                    to_remove.append(idx)
                elif isinstance(config, str) and config == effect_name:
                    to_remove.append(idx)
            
            # Remove in reverse order to maintain indices
            for idx in reversed(to_remove):
                self.state.fx_chains[track_id].pop(idx)
            
            if to_remove:
                self.fx_processor.update_fx_chain(track_id, self.state.fx_chains[track_id])
                log_info(f"Removed effect '{effect_name}' from track {track_id}")
    
    def set_effect_param(self, track_id: int, effect_name: str, param_name: str, param_value: float):
        """Set a parameter value for an effect on a track."""
        if track_id not in self.state.fx_chains:
            log_warning(f"No FX chain for track {track_id}")
            return False
        
        # Find the effect
        for config in self.state.fx_chains[track_id]:
            # Handle both dict and string formats
            if isinstance(config, dict):
                if config.get("name") == effect_name:
                    config[param_name] = param_value
                    self.fx_processor.update_fx_chain(track_id, self.state.fx_chains[track_id])
                    log_info(f"Set {effect_name}.{param_name} = {param_value} on track {track_id}")
                    return True
            elif isinstance(config, str) and config == effect_name:
                # Convert string to dict
                idx = self.state.fx_chains[track_id].index(config)
                self.state.fx_chains[track_id][idx] = {"name": effect_name, param_name: param_value}
                self.fx_processor.update_fx_chain(track_id, self.state.fx_chains[track_id])
                log_info(f"Set {effect_name}.{param_name} = {param_value} on track {track_id}")
                return True
        
        log_warning(f"Effect '{effect_name}' not found on track {track_id}")
        return False

    def get_levels(self) -> Dict[int, float]:
        """Return current level meter values for each track."""
        return self._last_levels.copy()
    
    def get_position(self, track_id: Optional[int] = None) -> Dict[int, float]:
        """
        Get current playback position in seconds.
        If track_id is None, returns dict of all track positions.
        """
        if track_id is not None:
            track = self.tracks.get(track_id)
            if track:
                samplerate = track['samplerate']
                pos_samples = self.transport.get_position(track_id).get(track_id, 0)
                return {track_id: pos_samples / samplerate}
            return {track_id: 0.0}
        else:
            positions = {}
            for tid in range(1, 5):
                track = self.tracks.get(tid)
                if track:
                    samplerate = track['samplerate']
                    pos_samples = self.transport.get_position(tid).get(tid, 0)
                    positions[tid] = pos_samples / samplerate
                else:
                    positions[tid] = 0.0
            return positions
    
    def seek(self, track_id: int, position_seconds: float):
        """
        Seek to a specific position in a track (in seconds).
        If track_id is None, seeks all tracks.
        """
        track = self.tracks.get(track_id)
        if track:
            samplerate = track['samplerate']
            position_samples = int(position_seconds * samplerate)
            position_samples = max(0, min(position_samples, track['data'].shape[0]))
            self.transport.seek(track_id, position_seconds, samplerate)
            log_info(f"Seeked track {track_id} to {position_seconds:.2f}s ({position_samples} samples)")
    
    def export_mixdown(self, output_path: str, format: str = "wav") -> bool:
        """
        Export a stereo mixdown of all tracks with current settings.
        
        Args:
            output_path: Path to save the mixdown file
            format: "wav" or "flac"
        
        Returns:
            True if successful, False otherwise
        """
        try:
            valid_tracks = [tid for tid in range(1, 5) if self.tracks[tid] is not None]
            if not valid_tracks:
                log_warning("No tracks loaded for export.")
                return False
            
            # Get samplerate (use highest)
            samplerate = max([self.tracks[tid]['samplerate'] for tid in valid_tracks])
            
            # Find longest track length
            max_length = max([self.tracks[tid]['data'].shape[0] for tid in valid_tracks])
            
            # Initialize mix buffer
            mix = np.zeros((max_length, 2), dtype=np.float32)
            
            # Check if any track is soloed
            any_soloed = any(self.state.solo.get(tid, False) for tid in valid_tracks)
            
            # Process each track
            for track_id in valid_tracks:
                track = self.tracks[track_id]
                if track is None:
                    continue
                
                # Check mute/solo
                is_muted = self.state.mute.get(track_id, False)
                is_soloed = self.state.solo.get(track_id, False)
                
                if is_muted:
                    continue
                if any_soloed and not is_soloed:
                    continue
                
                # Get track data
                track_data = track['data'].astype(np.float32)
                track_len = track_data.shape[0]
                
                # Ensure stereo
                if track_data.shape[1] == 1:
                    track_data = np.tile(track_data, (1, 2))
                elif track_data.shape[1] > 2:
                    track_data = track_data[:, :2]
                
                # Pad to max_length if needed
                if track_len < max_length:
                    padding = np.zeros((max_length - track_len, 2), dtype=np.float32)
                    track_data = np.vstack([track_data, padding])
                elif track_len > max_length:
                    track_data = track_data[:max_length]
                
                # Apply gain
                gain_db = self.state.volume.get(track_id, 0.0)
                gain_linear = 10.0 ** (gain_db / 20.0)
                track_data = track_data * gain_linear
                
                # Apply FX chain
                track_data = self.fx_processor.process(track_id, track_data)
                
                # Apply pan
                pan = self.state.pan.get(track_id, 0.0)
                if pan != 0.0:
                    left_gain = np.sqrt((1.0 - pan) / 2.0)
                    right_gain = np.sqrt((1.0 + pan) / 2.0)
                    track_data[:, 0] *= left_gain
                    track_data[:, 1] *= right_gain
                
                # Mix into buffer
                mix += track_data
            
            # Apply master bus gain
            master_gain_db = self.state.master_volume
            master_gain_linear = 10.0 ** (master_gain_db / 20.0)
            mix = mix * master_gain_linear
            
            # Normalize to prevent clipping
            max_val = np.max(np.abs(mix))
            if max_val > 1.0:
                mix = mix / max_val
            
            # Ensure output path has correct extension
            if not output_path.lower().endswith(('.wav', '.flac')):
                output_path += f".{format}"
            
            # Save file
            sf.write(output_path, mix, samplerate, format=format.upper())
            log_info(f"Mixdown exported to {output_path}")
            return True
            
        except Exception as e:
            log_error(f"Failed to export mixdown: {e}")
            return False

    def validate_devices(self):
        """Check if selected devices are available. Log warnings if not."""
        try:
            devices = sd.query_devices()
            # Only check if device is int
            input_idx = self.input_device if isinstance(self.input_device, int) else None
            output_idx = self.output_device if isinstance(self.output_device, int) else None
            if (input_idx is not None and input_idx >= len(devices)) or (output_idx is not None and output_idx >= len(devices)):
                log_warning("Selected audio device index out of range.")
        except Exception as e:
            log_error(f"Device validation failed: {e}")

    def set_state_update_callback(self, callback):
        """Set a callback function for state updates."""
        print("[engine.py] set_state_update_callback: start")
        try:
            self._state_update_callback = callback
            print("[engine.py] set_state_update_callback: callback set")
        except Exception as e:
            print(f"[engine.py] set_state_update_callback: Exception occurred: {e}")
            import traceback
            traceback.print_exc()
        print("[engine.py] set_state_update_callback: end")

    def update_from_state(self):
        """Update audio engine to reflect current AppState."""
        # Sync mute, solo, pan, gain, and loaded files from AppState
        for track_id in range(1, 5):
            # Update mute/solo/pan/gain
            self.set_mute(track_id, self.state.mute.get(track_id, False))
            self.set_solo(track_id, self.state.solo.get(track_id, False))
            self.set_pan(track_id, self.state.pan.get(track_id, 0.0))
            self.set_gain(track_id, self.state.volume.get(track_id, 0.0))
            # Reload file if changed
            file_path = self.state.track_files.get(track_id)
            track_info = self.tracks[track_id]
            if file_path and (track_info is None or track_info.get('file_path', None) != file_path):
                try:
                    log_info(f"update_from_state: Loading track {track_id} from {file_path}")
                    self.load_track(track_id, file_path)
                except Exception as e:
                    log_error(f"update_from_state: Failed to load track {track_id} from {file_path}: {e}")
                    import traceback
                    traceback.print_exc()
        # Update FX chains
        for track_id in range(1, 5):
            fx_chain = self.state.fx_chains.get(track_id, [])
            self.fx_processor.update_fx_chain(track_id, fx_chain)
        
        # Update meters in GUI if callback is set
        if self.on_meter_update:
            self.on_meter_update(self.get_levels())
        log_info("AudioEngine: update_from_state complete.")

