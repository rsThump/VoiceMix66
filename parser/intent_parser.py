"""
intent_parser.py

Intent parser for VoiceMIX 66.
- Uses spaCy for NLP and intent recognition.
- Integrates logic from reference_code/EchoMix/voice_engine/intent_parser.py.
- Detects natural language commands for mixing (mute, pan, volume, etc.).
- Supports synonyms, dB/relative changes, and robust value extraction.
- All voice input and parsed intents are logged for display in the GUI.

All state is driven by AppState from core.app_controller.
"""

import re
import spacy
from typing import Dict, Any
from core.logging_utils import log_info, log_error

class IntentParser:
    """
    Advanced intent parser for VoiceMIX 66.
    - Handles synonyms, flexible phrasing, dB/relative changes, and more.
    - Uses spaCy for NLP and regex for robust value extraction.
    """
    def __init__(self):
        try:
            self.nlp = spacy.load("en_core_web_sm")
            log_info("IntentParser: spaCy model loaded.")
        except Exception as e:
            log_error(f"IntentParser: Failed to load spaCy model: {e}")
            self.nlp = None
        # Synonym map for tracks and actions
        self.track_synonyms = {
            "vocals": ["vocals", "voice", "vox", "singer"],
            "drums": ["drums", "drum", "kit"],
            "bass": ["bass", "bals", "base"],
            "guitar": ["guitar", "git", "axe"],
        }
        self.action_synonyms = {
            "mute": ["mute", "silence", "turn off"],
            "unmute": ["unmute", "enable", "turn on"],
            "solo": ["solo", "isolate", "only"],
            "unsolo": ["unsolo", "un-isolate", "all"],
            "play": ["play", "start", "resume"],
            "stop": ["stop", "halt", "pause"],
            "set_gain": ["volume", "gain", "level", "louder", "quieter", "increase", "decrease", "raise", "lower"],
            "pan": ["pan", "left", "right", "center", "balance"],
            "load_track": ["load", "import", "open", "add"],
        }
        # Reverse lookup for synonyms
        self.track_lookup = {syn: k for k, v in self.track_synonyms.items() for syn in v}
        self.action_lookup = {syn: k for k, v in self.action_synonyms.items() for syn in v}

    def parse(self, text: str) -> Dict[str, Any]:
        """Parse a natural language command and return an intent dict."""
        if not self.nlp:
            log_error("IntentParser: spaCy model not loaded.")
            return {"action": "error", "reason": "NLP model not loaded"}
        doc = self.nlp(text.lower())
        tokens = [t.text for t in doc]
        # Try to match action
        action = None
        for t in tokens:
            if t in self.action_lookup:
                action = self.action_lookup[t]
                break
        # Try to match track
        track = None
        for t in tokens:
            if t in self.track_lookup:
                track = self.track_lookup[t]
                break
        # Value extraction (dB, percent, left/right, etc.)
        value = None
        # dB or percent
        db_match = re.search(r"([-+]?\d+\.?\d*)\s*(db|dB|percent|%)", text)
        if db_match:
            val = float(db_match.group(1))
            if "percent" in db_match.group(2) or "%" in db_match.group(2):
                value = val / 100.0  # Normalize percent
            else:
                value = val
        # Relative changes (increase/decrease)
        elif any(w in tokens for w in ["increase", "raise", "louder"]):
            value = "+6"  # Default +6dB
        elif any(w in tokens for w in ["decrease", "lower", "quieter"]):
            value = "-6"  # Default -6dB
        # Pan left/right
        elif "left" in tokens:
            value = -1.0
        elif "right" in tokens:
            value = 1.0
        elif "center" in tokens:
            value = 0.0
        # File path (for load)
        file_path = None
        if action == "load_track":
            # Look for quoted file path
            m = re.search(r'"([^"]+\.(wav|flac))"', text)
            if m:
                file_path = m.group(1)
        # Fallback: try to infer action from phrasing
        if not action:
            if "mute" in text:
                action = "mute"
            elif "solo" in text:
                action = "solo"
            elif "play" in text:
                action = "play"
            elif "stop" in text:
                action = "stop"
        # Fallback: try to infer track from phrasing
        if not track:
            for k, v in self.track_synonyms.items():
                if any(word in text for word in v):
                    track = k
                    break
        # Compose intent
        intent = {"action": action}
        if track:
            intent["track"] = track
        if value is not None:
            intent["value"] = str(value)
        if file_path:
            intent["file_path"] = file_path
        # Error handling
        if not action:
            intent["error"] = "Could not determine action."
        return intent

# End of parser/intent_parser.py
