"""
audio_engine/

Audio engine module for VoiceMIX 66.
- Handles audio I/O, device management, track loading, playback, and metering.
- All state is driven by AppState from core.state.
"""

from .engine import AudioEngine

__all__ = ['AudioEngine']


