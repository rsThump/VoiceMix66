"""
track.py

Track data structure for VoiceMIX 66.
- Represents a single audio track with its state and data.
- Used by audio engine for playback and processing.
"""

from typing import Optional
import numpy as np


class Track:
    """
    Represents a single audio track.
    
    Attributes:
        track_id: Track number (1-4)
        file_path: Path to audio file (or None if not loaded)
        data: Audio data as numpy array (samples, channels)
        samplerate: Sample rate in Hz
        volume: Volume in dB
        pan: Pan position (-1.0 = left, 0.0 = center, 1.0 = right)
        mute: Mute state
        solo: Solo state
    """
    
    def __init__(self, track_id: int):
        self.track_id = track_id
        self.file_path: Optional[str] = None
        self.data: Optional[np.ndarray] = None
        self.samplerate: int = 44100
        self.volume: float = 0.0  # dB
        self.pan: float = 0.0  # -1.0 to 1.0
        self.mute: bool = False
        self.solo: bool = False
    
    def is_loaded(self) -> bool:
        """Check if track has audio data loaded."""
        return self.data is not None
    
    def get_duration(self) -> float:
        """Get track duration in seconds."""
        if self.data is None:
            return 0.0
        return self.data.shape[0] / self.samplerate
    
    def get_length_samples(self) -> int:
        """Get track length in samples."""
        if self.data is None:
            return 0
        return self.data.shape[0]

