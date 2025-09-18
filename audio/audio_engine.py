"""
audio_engine.py

Audio engine for VoiceMIX 66.
- Uses sounddevice (ASIO backend) for low-latency audio I/O.
- Supports device selection/configuration, mono/stereo WAV/FLAC playback, and real-time level metering.
- Handles gain, pan, mute, solo per track (voice-controlled only).
- Integrates error handling, device validation, and session persistence.
- Placeholder for future effects integration.

All state is driven by AppState from core.app_controller.
"""

import sounddevice as sd
import soundfile as sf
import numpy as np
from threading import Thread, Event
from typing import Dict, Optional
from core.app_controller import AppState
from core.logging_utils import log_info, log_warning, log_error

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
        self.playing = False
        self.stream = None
        self._stop_event = Event()
        self._meter_thread = None
        self._last_levels = {}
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
            self.tracks[track_id] = {
                "data": data,
                "samplerate": samplerate,
                "position": 0,
                "file_path": file_path
            }
            self.state.track_files[track_id] = file_path
            log_info(f"Loaded track {track_id} from {file_path}")
            return True
        except Exception as e:
            log_error(f"Failed to load track {track_id} from {file_path}: {e}")
            self.tracks[track_id] = None
            return False

    def play(self):
        """Start playback for all loaded tracks."""
        if not any(self.tracks.values()):
            log_warning("No tracks loaded.")
            return
        self.playing = True
        self._stop_event.clear()
        self._start_stream()
        self._start_metering()
        log_info("Playback started.")

    def stop(self):
        """Stop playback."""
        self.playing = False
        self._stop_event.set()
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        if self._meter_thread:
            self._meter_thread.join()
            self._meter_thread = None
        log_info("Playback stopped.")

    def _start_stream(self):
        """Start the output stream for playback."""
        valid_tracks = [t for t in self.tracks.values() if t is not None]
        if not valid_tracks:
            log_warning("No valid tracks loaded for playback.")
            return
        min_len = min([t['data'].shape[0] for t in valid_tracks])
        mix = np.zeros((min_len, 2), dtype=np.float32)
        for t in valid_tracks:
            d = t['data'][:min_len, :2] if t['data'].shape[1] >= 2 else np.tile(t['data'][:min_len, 0:1], (1,2))
            mix += d / max(len(valid_tracks), 1)
        def callback(outdata, frames, time, status):
            if self._stop_event.is_set():
                raise sd.CallbackStop()
            outdata[:] = mix[:frames]
        self.stream = sd.OutputStream(
            samplerate=valid_tracks[0]['samplerate'],
            channels=2,
            device=self.output_device,
            callback=callback
        )
        self.stream.start()

    def _start_metering(self):
        """Start a thread to update level meters in real time."""
        def meter_loop():
            while self.playing and not self._stop_event.is_set():
                levels = {}
                for tid, t in self.tracks.items():
                    if t is not None:
                        data = t['data']
                        rms = np.sqrt(np.mean(data[:1000]**2)) if data.size else 0
                        levels[tid] = float(rms)
                    else:
                        levels[tid] = 0.0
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

    def get_levels(self) -> Dict[int, float]:
        """Return current level meter values for each track."""
        return self._last_levels.copy()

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
        print("[audio_engine.py] set_state_update_callback: start")
        try:
            self._state_update_callback = callback
            print("[audio_engine.py] set_state_update_callback: callback set")
        except Exception as e:
            print(f"[audio_engine.py] set_state_update_callback: Exception occurred: {e}")
            import traceback
            traceback.print_exc()
        print("[audio_engine.py] set_state_update_callback: end")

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
                    self.load_track(track_id, file_path)
                except Exception:
                    pass
        # Update meters in GUI if callback is set
        if self.on_meter_update:
            self.on_meter_update(self.get_levels())
        log_info("AudioEngine: update_from_state complete.")

    # Placeholder for future effects integration
    def add_effect(self, effect_name: str):
        log_info(f"Effect {effect_name} added (placeholder)")

# End of audio/audio_engine.py
