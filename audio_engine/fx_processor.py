"""
fx_processor.py

Pedalboard FX processing for VoiceMIX 66.
- Applies effects from Spotify Pedalboard library.
- Supports per-track FX chains.
- Only includes 1960s-authentic effects: Reverb, Compressor, Gain, Distortion (saturation), Highpass, Lowpass.
- Note: Delay and Chorus removed for historical authenticity.
"""

import numpy as np
from typing import List
from core.logging_utils import log_info, log_warning, log_error

try:
    from pedalboard import Pedalboard, Reverb, Compressor, Gain, Distortion, HighpassFilter, LowpassFilter
    PEDALBOARD_AVAILABLE = True
except ImportError:
    PEDALBOARD_AVAILABLE = False
    log_warning("Pedalboard not installed. FX features will be disabled. Install with: pip install pedalboard")

class FXProcessor:
    """
    Processes audio through Pedalboard effects.
    """
    def __init__(self, samplerate: int = 44100):
        self.samplerate = samplerate
        self.boards: dict = {}  # track_id -> Pedalboard instance
        
    def _get_default_params(self, effect_name: str) -> dict:
        """Get default parameters for an effect."""
        defaults = {
            "reverb": {"room_size": 0.5},
            "compressor": {"threshold_db": -20.0, "ratio": 4.0},
            "gain": {"gain_db": 0.0},
            "distortion": {"drive_db": 20.0},
            "highpass": {"cutoff_frequency_hz": 80.0},
            "lowpass": {"cutoff_frequency_hz": 8000.0},
        }
        return defaults.get(effect_name.lower(), {})
    
    def get_effect_param_info(self, effect_name: str) -> dict:
        """
        Get parameter information for an effect.
        Returns dict with parameter names, defaults, types, and descriptions.
        This is extensible for future effects from other decades.
        """
        effect_name_lower = effect_name.lower()
        defaults = self._get_default_params(effect_name_lower)
        
        # Parameter descriptions and types (extensible for future effects)
        param_info = {
            "reverb": {
                "room_size": {
                    "default": 0.5,
                    "type": "float",
                    "range": "0.0 to 1.0",
                    "description": "Room size (0.0 = small room, 1.0 = large hall)"
                }
            },
            "compressor": {
                "threshold_db": {
                    "default": -20.0,
                    "type": "float",
                    "range": "-60.0 to 0.0 dB",
                    "description": "Compression threshold in decibels"
                },
                "ratio": {
                    "default": 4.0,
                    "type": "float",
                    "range": "1.0 to 20.0",
                    "description": "Compression ratio (e.g., 4:1 means 4dB in = 1dB out above threshold)"
                }
            },
            "gain": {
                "gain_db": {
                    "default": 0.0,
                    "type": "float",
                    "range": "-60.0 to 60.0 dB",
                    "description": "Gain adjustment in decibels"
                }
            },
            "distortion": {
                "drive_db": {
                    "default": 20.0,
                    "type": "float",
                    "range": "0.0 to 60.0 dB",
                    "description": "Distortion drive amount in decibels"
                }
            },
            "highpass": {
                "cutoff_frequency_hz": {
                    "default": 80.0,
                    "type": "float",
                    "range": "20.0 to 20000.0 Hz",
                    "description": "High-pass filter cutoff frequency in Hz (frequencies below this are reduced)"
                }
            },
            "lowpass": {
                "cutoff_frequency_hz": {
                    "default": 8000.0,
                    "type": "float",
                    "range": "20.0 to 20000.0 Hz",
                    "description": "Low-pass filter cutoff frequency in Hz (frequencies above this are reduced)"
                }
            }
        }
        
        return param_info.get(effect_name_lower, {})
    
    def get_available_effects(self) -> dict:
        """
        Get list of all available effects with descriptions.
        Returns dict mapping effect names to their descriptions.
        This is extensible for future effects from other decades.
        """
        # Effect descriptions (extensible for future decades)
        effects = {
            "reverb": {
                "name": "Reverb",
                "description": "Adds room/hall reverb effect",
                "decade": "1960s"
            },
            "compressor": {
                "name": "Compressor",
                "description": "Dynamic range compression",
                "decade": "1960s"
            },
            "gain": {
                "name": "Gain",
                "description": "Gain adjustment in decibels",
                "decade": "1960s"
            },
            "distortion": {
                "name": "Distortion",
                "description": "Saturation/distortion effect (also accepts 'saturation')",
                "decade": "1960s"
            },
            "highpass": {
                "name": "Highpass Filter",
                "description": "High-pass filter (reduces frequencies below cutoff)",
                "decade": "1960s"
            },
            "lowpass": {
                "name": "Lowpass Filter",
                "description": "Low-pass filter (reduces frequencies above cutoff)",
                "decade": "1960s"
            }
        }
        return effects
    
    def _create_effect(self, effect_config: dict):
        """
        Create a Pedalboard effect from config dict.
        Config format: {"name": "reverb", "room_size": 0.7, ...}
        
        Only 1960s-authentic effects are allowed: Reverb, Compressor, Gain, Distortion, Highpass, Lowpass.
        Chorus and Delay are explicitly rejected for historical authenticity.
        """
        if not PEDALBOARD_AVAILABLE:
            return None
        
        effect_name = effect_config.get("name", "").lower().strip()
        if not effect_name:
            return None
        
        # Explicitly reject non-60s effects (voice control is primary, so we validate strictly)
        forbidden_effects = ["chorus", "delay", "echo", "flanger", "phaser", "tremolo", "vibrato"]
        if effect_name in forbidden_effects:
            log_error(f"Effect '{effect_name}' is not available in VoiceMIX 66. Only 1960s-authentic effects are supported: Reverb, Compressor, Gain, Distortion, Highpass, Lowpass.")
            return None
        
        # Get defaults and merge with provided params
        params = self._get_default_params(effect_name).copy()
        params.update({k: v for k, v in effect_config.items() if k != "name"})
        
        # Create effect with parameters
        try:
            if effect_name == "reverb":
                return Reverb(room_size=params.get("room_size", 0.5))
            elif effect_name == "compressor":
                return Compressor(
                    threshold_db=params.get("threshold_db", -20.0),
                    ratio=params.get("ratio", 4.0)
                )
            elif effect_name == "gain":
                return Gain(gain_db=params.get("gain_db", 0.0))
            elif effect_name == "distortion":
                return Distortion(drive_db=params.get("drive_db", 20.0))
            elif effect_name == "highpass":
                return HighpassFilter(cutoff_frequency_hz=params.get("cutoff_frequency_hz", 80.0))
            elif effect_name == "lowpass":
                return LowpassFilter(cutoff_frequency_hz=params.get("cutoff_frequency_hz", 8000.0))
            else:
                log_warning(f"Unknown effect: {effect_name}")
                return None
        except Exception as e:
            log_error(f"Failed to create effect {effect_name}: {e}")
            return None
    
    def update_fx_chain(self, track_id: int, effect_configs: List[dict]):
        """
        Update FX chain for a track.
        effect_configs: List of effect config dicts, e.g. [{"name": "reverb", "room_size": 0.7}, ...]
        """
        if not PEDALBOARD_AVAILABLE:
            log_warning("Pedalboard not available. FX chain not updated.")
            return
        
        effects = []
        for config in effect_configs:
            if isinstance(config, str):
                # Backward compatibility: if string, convert to config dict
                config = {"name": config}
            effect = self._create_effect(config)
            if effect:
                effects.append(effect)
            else:
                log_warning(f"Failed to create effect from config: {config}")
        
        if effects:
            # Pedalboard constructor: sample_rate is passed during process(), not __init__()
            # Create board without sample_rate parameter
            try:
                self.boards[track_id] = Pedalboard(effects)
                log_info(f"Updated FX chain for track {track_id} with {len(effects)} effects")
            except Exception as e:
                log_error(f"Failed to create Pedalboard: {e}")
                return
        else:
            # Remove chain if no effects
            self.boards.pop(track_id, None)
    
    def process(self, track_id: int, audio: np.ndarray) -> np.ndarray:
        """
        Process audio through track's FX chain.
        Returns processed audio.
        """
        if not PEDALBOARD_AVAILABLE:
            return audio
        
        board = self.boards.get(track_id)
        if board is None:
            return audio
        
        try:
            # Pedalboard expects float32 audio in range [-1.0, 1.0]
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)
            
            # Ensure audio is in valid range
            audio = np.clip(audio, -1.0, 1.0)
            
            # Process through pedalboard
            processed = board(audio, self.samplerate)
            
            return processed
        except Exception as e:
            log_error(f"FX processing error for track {track_id}: {e}")
            return audio

