"""
transport.py

Transport controller for VoiceMIX 66.
- Manages play/pause/stop/seek operations
- Tracks playback position per track
- Provides clean API for transport controls
"""

from typing import Dict, Optional
from threading import Lock
from core.logging_utils import log_info, log_warning, log_error


class TransportController:
    """
    Transport controller for playback operations.
    Manages play/pause/stop/seek state and position tracking.
    """
    
    def __init__(self):
        self.playing = False
        self.paused = False
        # Position tracking: track_id -> current sample position
        self._positions: Dict[int, int] = {i: 0 for i in range(1, 5)}
        self._position_lock = Lock()  # Thread-safe position access
    
    def play(self):
        """Start playback."""
        if self.paused:
            # Resume from current position
            self.paused = False
            self.playing = True
            log_info("Transport: Playback resumed.")
        else:
            # Start from beginning (or current position if already playing)
            self.playing = True
            log_info("Transport: Playback started.")
    
    def pause(self):
        """Pause playback (keeps position)."""
        self.paused = True
        self.playing = False
        log_info("Transport: Playback paused.")
    
    def stop(self):
        """Stop playback and reset positions."""
        self.playing = False
        self.paused = False
        # Reset positions
        with self._position_lock:
            for track_id in range(1, 5):
                self._positions[track_id] = 0
        log_info("Transport: Playback stopped.")
    
    def get_position(self, track_id: Optional[int] = None) -> Dict[int, float]:
        """
        Get current playback position(s) in seconds.
        If track_id is None, returns all track positions.
        """
        with self._position_lock:
            if track_id is not None:
                return {track_id: self._positions.get(track_id, 0)}
            return {tid: self._positions.get(tid, 0) for tid in range(1, 5)}
    
    def set_position(self, track_id: int, position_samples: int):
        """Set playback position for a track (in samples)."""
        with self._position_lock:
            if 1 <= track_id <= 4:
                self._positions[track_id] = position_samples
            else:
                log_warning(f"Transport: Invalid track_id {track_id}")
    
    def seek(self, track_id: int, position_seconds: float, samplerate: int = 44100):
        """
        Seek to a position in seconds for a track.
        Converts seconds to samples and updates position.
        """
        position_samples = int(position_seconds * samplerate)
        self.set_position(track_id, position_samples)
        log_info(f"Transport: Seeked track {track_id} to {position_seconds:.2f}s ({position_samples} samples)")
    
    def reset_positions(self):
        """Reset all track positions to 0."""
        with self._position_lock:
            for track_id in range(1, 5):
                self._positions[track_id] = 0
        log_info("Transport: All positions reset.")
    
    def is_playing(self) -> bool:
        """Check if currently playing."""
        return self.playing and not self.paused
    
    def is_paused(self) -> bool:
        """Check if currently paused."""
        return self.paused
    
    def is_stopped(self) -> bool:
        """Check if stopped."""
        return not self.playing and not self.paused

