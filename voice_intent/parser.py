"""
parser.py

Intent parser for VoiceMIX 66.
- Uses spaCy for NLP and intent recognition.
- Integrates logic from reference_code/EchoMix/voice_engine/intent_parser.py.
- Detects natural language commands for mixing (mute, pan, volume, etc.).
- Supports synonyms, dB/relative changes, and robust value extraction.
- All voice input and parsed intents are logged for display in the GUI.

All state is driven by AppState from core.state.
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
        except OSError as e:
            # Model not found - try to download it
            log_error(f"IntentParser: spaCy model 'en_core_web_sm' not found. Attempting to download...")
            print(f"[Parser] spaCy model 'en_core_web_sm' not found. Downloading...", flush=True)
            try:
                import subprocess
                import sys
                # Download the model using python -m spacy download
                result = subprocess.run(
                    [sys.executable, "-m", "spacy", "download", "en_core_web_sm"],
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minute timeout
                )
                if result.returncode == 0:
                    log_info("IntentParser: spaCy model downloaded successfully. Loading...")
                    print(f"[Parser] Model downloaded successfully. Loading...", flush=True)
                    self.nlp = spacy.load("en_core_web_sm")
                    log_info("IntentParser: spaCy model loaded.")
                else:
                    log_error(f"IntentParser: Failed to download spaCy model. Error: {result.stderr}")
                    print(f"[Parser] ERROR: Failed to download model. Please run: python -m spacy download en_core_web_sm", flush=True)
                    self.nlp = None
            except Exception as download_error:
                log_error(f"IntentParser: Error downloading spaCy model: {download_error}")
                print(f"[Parser] ERROR: Could not download model automatically. Please run: python -m spacy download en_core_web_sm", flush=True)
                self.nlp = None
        except Exception as e:
            log_error(f"IntentParser: Failed to load spaCy model: {e}")
            print(f"[Parser] ERROR: Failed to load spaCy model: {e}", flush=True)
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
            "unsolo": ["unsolo", "un-isolate", "all", "solo off", "turn off solo", "disable solo"],
            "play": ["play", "start", "resume", "begin", "begin playback", "begin play"],
            "pause": ["pause"],
            "stop": ["stop", "halt"],
            "set_gain": ["volume", "gain", "level", "louder", "quieter", "increase", "decrease", "raise", "lower"],
            "set_master_volume": ["master", "master volume", "main volume", "output volume"],
            "pan": ["pan", "left", "right", "center", "balance"],
            "load_track": ["load", "import", "open", "add"],
            "seek": ["seek", "go to", "jump to", "scrub to", "move to"],
            "add_effect": ["add", "apply", "insert"],
            "remove_effect": ["remove", "delete", "take off"],
            "set_effect_param": ["set", "adjust", "change", "increase", "decrease", "raise", "lower"],
            "show_effect_params": ["show", "list", "display", "what are", "tell me"],
            "list_effects": ["what effects", "list effects", "show effects", "available effects", "what effects are"],
            "export": ["export", "render", "mixdown", "save mix", "bounce"],
            "set_input_device": ["set input", "change input", "select input", "input device", "microphone", "mic"],
            "set_output_device": ["set output", "change output", "select output", "output device", "speakers", "headphones"],
        }
        # Reverse lookup for synonyms
        self.track_lookup = {syn: k for k, v in self.track_synonyms.items() for syn in v}
        self.action_lookup = {syn: k for k, v in self.action_synonyms.items() for syn in v}

    def parse(self, text: str) -> Dict[str, Any]:
        """Parse a natural language command and return an intent dict."""
        import sys
        import traceback
        
        try:
            print(f"[Parser] ===== PARSE START: '{text}' =====", flush=True)
            sys.stdout.flush()
            print(f"[Parser] STEP 1: Checking nlp...", flush=True)
            sys.stdout.flush()
            
            if not self.nlp:
                print(f"[Parser] STEP 1.5: nlp is None, using fallback", flush=True)
                sys.stdout.flush()
                log_error("IntentParser: spaCy model not loaded. Using fallback parsing.")
                # Fallback: Use simple keyword matching without spaCy
                return self._parse_fallback(text)
            
            print(f"[Parser] STEP 2: nlp exists, normalizing text...", flush=True)
            sys.stdout.flush()
            # Normalize text: lowercase and remove punctuation for better matching
            text_normalized = text.lower().replace(',', ' ').replace('.', ' ').replace('!', ' ').replace('?', ' ')
            text_normalized = ' '.join(text_normalized.split())  # Normalize whitespace
            print(f"[Parser] STEP 3: Normalized text: '{text}' -> '{text_normalized}'", flush=True)
            sys.stdout.flush()
            
            print(f"[Parser] STEP 4: Calling nlp()...", flush=True)
            sys.stdout.flush()
            try:
                doc = self.nlp(text_normalized)
                print(f"[Parser] STEP 5: nlp() succeeded", flush=True)
                sys.stdout.flush()
            except Exception as e:
                print(f"[Parser] STEP 5 ERROR: Exception in nlp(): {e}", flush=True)
                sys.stdout.flush()
                log_error(f"IntentParser: Error during parsing: {e}. Using fallback.")
                print(f"[Parser] Exception in nlp(): {e}", flush=True)
                traceback.print_exc()
                return self._parse_fallback(text)
            print(f"[Parser] STEP 6: Extracting tokens...", flush=True)
            sys.stdout.flush()
            tokens = [t.text for t in doc]
            text_lower = text_normalized
            print(f"[Parser] STEP 7: Tokens: {tokens}, text_lower: '{text_lower}'", flush=True)
            sys.stdout.flush()
            
            # Initialize track early
            track = None
            
            # Check for master volume first (before track matching)
            is_master = any(w in tokens for w in ["master", "main", "output"])
            print(f"[Parser] is_master={is_master}", flush=True)
            sys.stdout.flush()
            
            # Try to match action - check multi-word phrases FIRST, then single tokens
            action = None
            # IMPORTANT: Check longer/more specific actions first to avoid substring matches
            # (e.g., "unmute" contains "mute", so check "unmute" first)
            action_order = ["unmute", "unsolo", "mute", "solo", "set_master_volume", "set_gain", 
                           "list_effects", "show_effect_params", "add_effect", "remove_effect", "set_effect_param", "load_track", 
                           "seek", "pan", "play", "pause", "stop", "export", 
                           "set_input_device", "set_output_device"]
            
            # Check multi-word action phrases first (e.g., "begin playback", "begin play")
            for action_name in action_order:
                if action_name in self.action_synonyms:
                    synonyms = self.action_synonyms[action_name]
                    for syn in synonyms:
                        if len(syn.split()) > 1:  # Multi-word synonym
                            if syn in text_lower:
                                action = action_name
                                break
                    if action:
                        break
            
            # If no multi-word match, check single tokens AND multi-word phrases in priority order
            if not action:
                for action_name in action_order:
                    if action_name in self.action_synonyms:
                        synonyms = self.action_synonyms[action_name]
                        # Check multi-word synonyms first (e.g., "solo off" before "solo")
                        for syn in synonyms:
                            if len(syn.split()) > 1:  # Multi-word synonym
                                if syn in text_lower:
                                    action = action_name
                                    break
                        if action:
                            break
                        # Then check single tokens
                        for t in tokens:
                            if t in synonyms:
                                action = action_name
                                break
                        if action:
                            break
            
            print(f"[Parser] Action determined: {action}", flush=True)
            sys.stdout.flush()
        
            # Check for effect-related keywords (1960s-authentic effects only)
            effect_keywords = ["effect", "reverb", "compressor", "distortion", "saturation", "highpass", "lowpass", "eq"]
            has_effect_keyword = any(kw in text.lower() for kw in effect_keywords)
            
            # Check for parameter-related keywords (for set_effect_param)
            param_keywords = ["room size", "room", "threshold", "ratio", "drive", "cutoff", "frequency", "hz", "hertz"]
            has_param_keyword = any(kw in text.lower() for kw in param_keywords)
            
            # If master keyword found and volume-related action, set to master volume
            if is_master and action in ["set_gain", None]:
                action = "set_master_volume"
                track = None  # Master doesn't have a track
            elif any(w in tokens for w in ["what", "list", "show"]) and any(w in tokens for w in ["effect", "effects"]) and any(w in tokens for w in ["available", "are"]):
                # Check for "what effects are available" pattern
                if action is None:
                    action = "list_effects"
            elif any(w in tokens for w in ["show", "list", "display", "what", "tell"]) and any(w in tokens for w in ["parameter", "param"]):
                # Check for "show [effect] parameters" pattern
                if action is None:
                    action = "show_effect_params"
            elif has_effect_keyword and has_param_keyword and action in ["set_effect_param", None]:
                # If we have both effect and parameter keywords, it's likely set_effect_param
                if action is None:
                    action = "set_effect_param"
            elif has_effect_keyword and action in ["add_effect", "remove_effect", None]:
                # Determine if adding or removing
                if action is None:
                    if any(w in tokens for w in ["add", "apply", "insert", "put"]):
                        action = "add_effect"
                    elif any(w in tokens for w in ["remove", "delete", "take", "off"]):
                        action = "remove_effect"
                # Don't set track yet - will be set below
            
            # Try to match track (for all commands except master)
            if not is_master:
                # First try to find track name synonyms
                for t in tokens:
                    if t in self.track_lookup:
                        track = self.track_lookup[t]
                        print(f"[Parser] Found track via synonym '{t}' -> {track}", flush=True)
                        sys.stdout.flush()
                        break
                # If no track found, try to find "track" + number pattern (e.g., "track 1", "track1")
                if not track:
                    # Debug: log what we're searching
                    print(f"[Parser] No track found yet, searching text_lower='{text_lower}' for track pattern", flush=True)
                    sys.stdout.flush()
                    # Look for "track" followed by a number (handle commas and punctuation)
                    track_match = re.search(r"track\s*(\d+)", text_lower)
                    if track_match:
                        track_num = int(track_match.group(1))
                        print(f"[Parser] Regex matched track number: {track_num}", flush=True)
                        sys.stdout.flush()
                        if 1 <= track_num <= 4:
                            # Keep as numeric track ID (1, 2, 3, 4) instead of converting to name
                            track = track_num
                            print(f"[Parser] Found track via 'track {track_num}' pattern -> {track}", flush=True)
                            sys.stdout.flush()
                    else:
                        print(f"[Parser] Regex did not match 'track\\s*(\\d+)' in '{text_lower}'", flush=True)
                        sys.stdout.flush()
                    # Also try just a number if "track" keyword wasn't found
                    if not track:
                        print(f"[Parser] Trying to find number in tokens: {tokens}", flush=True)
                        sys.stdout.flush()
                        for t in tokens:
                            try:
                                track_num = int(t)
                                if 1 <= track_num <= 4:
                                    # Keep as numeric track ID (1, 2, 3, 4) instead of converting to name
                                    track = track_num
                                    print(f"[Parser] Found track via number '{track_num}' -> {track}", flush=True)
                                    sys.stdout.flush()
                                    break
                            except ValueError:
                                pass
            # Value extraction (dB, percent, left/right, etc.)
            value = None
            # For pan commands, check left/right FIRST (before percent), as "100% left" should be -1.0, not 1.0
            if action == "pan":
                # Debug: log what we're checking
                print(f"[Parser] Pan command detected. text_lower='{text_lower}', tokens={tokens}", flush=True)
                sys.stdout.flush()
                # Check for left/right/center keywords FIRST (even if percent is present)
                # Use case-insensitive check on text_lower (which is already lowercase)
                print(f"[Parser] Checking for 'left' in '{text_lower}': {'left' in text_lower}", flush=True)
                sys.stdout.flush()
                if "left" in text_lower:
                    value = -1.0
                    print(f"[Parser] Found 'left' in text_lower, setting value to -1.0", flush=True)
                    sys.stdout.flush()
                elif "right" in text_lower:
                    value = 1.0
                    print(f"[Parser] Found 'right' in text_lower, setting value to 1.0", flush=True)
                    sys.stdout.flush()
                elif "center" in text_lower:
                    value = 0.0
                    print(f"[Parser] Found 'center' in text_lower, setting value to 0.0", flush=True)
                    sys.stdout.flush()
                # Check for "minus" or negative values
                elif "minus" in text_lower or "-" in text_lower:
                    # Try to extract the number after "minus"
                    minus_match = re.search(r"minus\s*(\d+)|-\s*(\d+)", text_lower)
                    if minus_match:
                        val = float(minus_match.group(1) or minus_match.group(2))
                        # Clamp to -1.0 to 1.0 range
                        value = max(-1.0, min(1.0, -val))
                    else:
                        value = -1.0  # Default to full left if "minus" is mentioned
                # If no left/right/center/minus, check for percent (e.g., "pan 50%" = 0.0, "pan 100%" = 1.0)
                if value is None:  # Only check percent if left/right/center wasn't found
                    percent_match = re.search(r"(\d+)\s*percent|(\d+)%", text_lower)
                    if percent_match:
                        percent_val = float(percent_match.group(1) or percent_match.group(2))
                        # Convert percent to pan: 0% = -1.0 (left), 50% = 0.0 (center), 100% = 1.0 (right)
                        value = (percent_val / 50.0) - 1.0  # Maps 0->-1, 50->0, 100->1
                        print(f"[Parser] Found percent '{percent_val}%', converted to pan value {value}", flush=True)
                        sys.stdout.flush()
                    # If no percent, try to extract a plain number
                    else:
                        num_match = re.search(r"pan.*?(\d+)", text_lower)
                        if num_match:
                            val = float(num_match.group(1))
                            # If it's 1, assume it means full left (-1.0) or full right (1.0) based on context
                            # For now, default to treating 1 as right (1.0)
                            value = 1.0 if val == 1 else max(-1.0, min(1.0, val / 100.0))
            else:
                # For non-pan commands, use original logic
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
            # Time value extraction (for seek)
            if action == "seek" and value is None:
                # Try to find time patterns: "30 seconds", "1:30", "1:30:45", "30s"
                time_patterns = [
                    r"(\d+)\s*:\s*(\d+)\s*:\s*(\d+)",  # HH:MM:SS
                    r"(\d+)\s*:\s*(\d+)",  # MM:SS
                    r"(\d+)\s*seconds?",  # "30 seconds" or "30s"
                    r"(\d+)\s*minutes?",  # "2 minutes" or "2m"
                ]
                for pattern in time_patterns:
                    match = re.search(pattern, text)
                    if match:
                        if ':' in pattern:
                            if len(match.groups()) == 3:  # HH:MM:SS
                                hours, minutes, seconds = map(int, match.groups())
                                value = str(hours * 3600 + minutes * 60 + seconds)
                            else:  # MM:SS
                                minutes, seconds = map(int, match.groups())
                                value = str(minutes * 60 + seconds)
                        elif 'seconds' in pattern or 's' in pattern:
                            value = match.group(1)
                        elif 'minutes' in pattern or 'm' in pattern:
                            value = str(int(match.group(1)) * 60)
                        break
            # Effect name extraction (for add_effect/remove_effect/set_effect_param/show_effect_params)
            effect_name = None
            if action in ["add_effect", "remove_effect", "set_effect_param", "show_effect_params"]:
                # 1960s-authentic effect names (no delay/chorus)
                effect_names = ["reverb", "compressor", "gain", "distortion", "saturation",
                              "highpass", "lowpass", "high pass", "low pass", "eq"]
                for name in effect_names:
                    if name in text.lower():
                        effect_name = name.replace(" ", "")
                        # Map "saturation" to "distortion" for 1960s authenticity
                        if effect_name == "saturation":
                            effect_name = "distortion"
                        break
            
            # Check for "show [effect] parameters" pattern if action is show_effect_params
            if action == "show_effect_params" and not effect_name:
                # Look for "parameters" or "params" keyword to confirm this is a parameter query
                if "parameter" in text_lower or "param" in text_lower:
                    # Try to extract effect name before "parameters"
                    # Pattern: "show reverb parameters", "show compressor params", etc.
                    effect_names = ["reverb", "compressor", "gain", "distortion", "saturation",
                                  "highpass", "lowpass", "high pass", "low pass", "eq"]
                    for name in effect_names:
                        if name in text_lower:
                            effect_name = name.replace(" ", "")
                            if effect_name == "saturation":
                                effect_name = "distortion"
                            break
            
            # Parameter extraction (for set_effect_param)
            param_name = None
            param_value = None
            if action == "set_effect_param" and effect_name:
                # Map natural language parameter names to actual parameter names
                param_mappings = {
                    # Reverb
                    "room size": "room_size", "room": "room_size", "size": "room_size",
                    # Compressor
                    "threshold": "threshold_db", "threshold db": "threshold_db", "threshold decibels": "threshold_db",
                    "ratio": "ratio", "compression ratio": "ratio",
                    # Gain
                    "gain": "gain_db", "gain db": "gain_db", "gain decibels": "gain_db",
                    # Distortion
                    "drive": "drive_db", "drive db": "drive_db", "drive decibels": "drive_db", "saturation": "drive_db",
                    # Filters
                    "cutoff": "cutoff_frequency_hz", "cutoff frequency": "cutoff_frequency_hz",
                    "frequency": "cutoff_frequency_hz", "hz": "cutoff_frequency_hz", "hertz": "cutoff_frequency_hz",
                }
                
                # Try to find parameter name in text
                text_lower = text.lower()
                for natural_name, actual_name in param_mappings.items():
                    if natural_name in text_lower:
                        param_name = actual_name
                        break
                
                # Extract parameter value
                # Look for numeric values (with optional dB suffix)
                # Patterns: "to 0.7", "to 8", "to 15dB", "to -20dB", "to 100Hz"
                value_patterns = [
                    r'(?:to|at|is|=\s*)([-+]?\d+\.?\d*)\s*(?:db|decibels|hz|hertz)?',
                    r'([-+]?\d+\.?\d*)\s*(?:db|decibels|hz|hertz)',
                ]
                
                for pattern in value_patterns:
                    match = re.search(pattern, text_lower)
                    if match:
                        try:
                            param_value = float(match.group(1))
                            break
                        except ValueError:
                            continue
                
                # If no explicit value found but action is increase/decrease, try relative changes
                if param_value is None:
                    if any(w in text_lower for w in ["increase", "raise", "more", "up"]):
                        # Default relative increase (will need current value in router)
                        param_value = "increase"
                    elif any(w in text_lower for w in ["decrease", "lower", "less", "down"]):
                        # Default relative decrease
                        param_value = "decrease"
                
                # If we have effect but no param name, might be setting effect itself
                if not param_name and effect_name:
                    # Check if it's actually add/remove effect command
                    if any(w in text_lower for w in ["add", "apply", "insert", "put"]):
                        action = "add_effect"
                    elif any(w in text_lower for w in ["remove", "delete", "take", "off"]):
                        action = "remove_effect"
            
            # Device name extraction (for set_input_device/set_output_device)
            device_name = None
            if action in ["set_input_device", "set_output_device"]:
                # Try to extract device name from text
                # Look for quoted device name
                m = re.search(r'"([^"]+)"', text)
                if m:
                    device_name = m.group(1)
                # Look for device name patterns (e.g., "device 1", "speakers", "microphone")
                if not device_name:
                    # Common device name patterns
                    device_patterns = [
                        r'(?:device|dev)\s*(\d+)',
                        r'(?:speaker|headphone|mic|microphone)\s*(\d+)',
                        r'(speakers?|headphones?|mic|microphone)',
                    ]
                    for pattern in device_patterns:
                        m = re.search(pattern, text.lower())
                        if m:
                            device_name = m.group(0)
                            break
            
            # File path (for load or export)
            file_path = None
            if action in ["load_track", "export"]:
                # Look for quoted file path
                m = re.search(r'"([^"]+\.(wav|flac))"', text)
                if m:
                    file_path = m.group(1)
                # Also try unquoted path at end of command
                if not file_path:
                    m = re.search(r'(\S+\.(wav|flac))', text)
                    if m:
                        file_path = m.group(1)
            # Fallback: try to infer action from phrasing
            # IMPORTANT: Check longer/more specific actions first (e.g., "unmute" before "mute", "solo off" before "solo")
            if not action:
                text_lower_fallback = text.lower()
                # Check multi-word phrases first
                if "solo off" in text_lower_fallback or "turn off solo" in text_lower_fallback or "disable solo" in text_lower_fallback:
                    action = "unsolo"
                elif "unmute" in text_lower_fallback:
                    action = "unmute"
                elif "unsolo" in text_lower_fallback or "un-isolate" in text_lower_fallback:
                    action = "unsolo"
                elif "mute" in text_lower_fallback:
                    action = "mute"
                elif "solo" in text_lower_fallback:
                    action = "solo"
                elif "play" in text_lower_fallback:
                    action = "play"
                elif "stop" in text_lower_fallback:
                    action = "stop"
            # Fallback: try to infer track from phrasing (use normalized text)
            if not track:
                for k, v in self.track_synonyms.items():
                    if any(word in text_lower for word in v):
                        track = k
                        log_info(f"Parser: Found track via fallback synonym matching -> {track}")
                        break
                # Also try track number pattern one more time in fallback
                if not track:
                    track_match = re.search(r"track\s*(\d+)", text_lower)
                    if track_match:
                        track_num = int(track_match.group(1))
                        if 1 <= track_num <= 4:
                            # Keep as numeric track ID (1, 2, 3, 4) instead of converting to name
                            track = track_num
                            log_info(f"Parser: Found track via fallback regex 'track {track_num}' -> {track}")
            # Compose intent
            intent = {"action": action}
            if track:
                intent["track"] = track
            if value is not None:
                # Keep numeric values as numbers, strings as strings
                if isinstance(value, (int, float)):
                    intent["value"] = value
                else:
                    intent["value"] = str(value)
            if file_path:
                intent["file_path"] = file_path
            if effect_name:
                intent["effect_name"] = effect_name
            if param_name:
                intent["param_name"] = param_name
            if param_value is not None:
                intent["param_value"] = param_value
            if device_name:
                intent["device_name"] = device_name
            
            # Debug logging
            print(f"[Parser] ===== FINAL RESULT =====", flush=True)
            print(f"[Parser] track={track}, value={value}, value_type={type(value)}, action={action}", flush=True)
            print(f"[Parser] intent: {intent}", flush=True)
            sys.stdout.flush()
            log_info(f"Parser: Parsed '{text}' -> intent: {intent} (track={track}, value={value}, action={action})")
            
            # Error handling
            if not action:
                intent["error"] = "Could not determine action."
            return intent
        except Exception as e:
            print(f"[Parser] EXCEPTION in parse(): {e}", flush=True)
            traceback.print_exc()
            sys.stdout.flush()
            # Return error intent
            return {"action": None, "error": f"Parser exception: {e}"}
    
    def _parse_fallback(self, text: str) -> Dict[str, Any]:
        """Fallback parser when spaCy is not available. Uses simple keyword matching."""
        import sys
        import re
        print(f"[Parser] FALLBACK PARSER CALLED with text: '{text}'", flush=True)
        sys.stdout.flush()
        
        # Normalize text: lowercase and remove punctuation for better matching
        text_normalized = text.lower().replace(',', ' ').replace('.', ' ').replace('!', ' ').replace('?', ' ')
        text_normalized = ' '.join(text_normalized.split())  # Normalize whitespace
        text_lower = text_normalized
        print(f"[Parser] FALLBACK: Normalized text: '{text}' -> '{text_lower}'", flush=True)
        sys.stdout.flush()
        
        intent = {"action": None}
        
        # Action detection (simple keyword matching)
        # IMPORTANT: Check longer/more specific actions first to avoid substring matches
        # (e.g., "unmute" contains "mute", so check "unmute" first)
        action = None
        action_order = ["unmute", "unsolo", "mute", "solo", "set_master_volume", "set_gain", 
                       "list_effects", "show_effect_params", "add_effect", "remove_effect", "set_effect_param", "load_track", 
                       "seek", "pan", "play", "pause", "stop", "export", 
                       "set_input_device", "set_output_device"]
        for action_name in action_order:
            if action_name in self.action_synonyms:
                synonyms = self.action_synonyms[action_name]
                if any(syn in text_lower for syn in synonyms):
                    action = action_name
                    break
        print(f"[Parser] FALLBACK: Action determined: {action}", flush=True)
        sys.stdout.flush()
        
        # Track detection - try multiple methods
        track = None
        # First try track name synonyms
        for track_name, synonyms in self.track_synonyms.items():
            if any(syn in text_lower for syn in synonyms):
                track = track_name
                print(f"[Parser] FALLBACK: Found track via synonym: {track}", flush=True)
                sys.stdout.flush()
                break
        
        # If no track found, try "track" + number pattern (e.g., "track 1", "track1")
        if not track:
            track_match = re.search(r"track\s*(\d+)", text_lower)
            if track_match:
                track_num = int(track_match.group(1))
                print(f"[Parser] FALLBACK: Regex matched track number: {track_num}", flush=True)
                sys.stdout.flush()
                if 1 <= track_num <= 4:
                    # Keep as numeric track ID (1, 2, 3, 4) instead of converting to name
                    track = track_num
                    print(f"[Parser] FALLBACK: Found track via 'track {track_num}' pattern -> {track}", flush=True)
                    sys.stdout.flush()
        
        # Also try just a number if "track" keyword wasn't found
        if not track:
            num_match = re.search(r'\b(\d+)\b', text_lower)
            if num_match:
                track_num = int(num_match.group(1))
                if 1 <= track_num <= 4:
                    # Keep as numeric track ID (1, 2, 3, 4) instead of converting to name
                    track = track_num
                    print(f"[Parser] FALLBACK: Found track via number '{track_num}' -> {track}", flush=True)
                    sys.stdout.flush()
        
        # Effect name extraction (for add_effect/remove_effect/set_effect_param/show_effect_params)
        effect_name = None
        if action in ["add_effect", "remove_effect", "set_effect_param", "show_effect_params"]:
            # 1960s-authentic effect names (no delay/chorus)
            effect_names = ["reverb", "compressor", "gain", "distortion", "saturation",
                          "highpass", "lowpass", "high pass", "low pass", "eq"]
            for name in effect_names:
                if name in text_lower:
                    effect_name = name.replace(" ", "")
                    # Map "saturation" to "distortion" for 1960s authenticity
                    if effect_name == "saturation":
                        effect_name = "distortion"
                    break
        
        # Check for "show [effect] parameters" pattern if action is show_effect_params
        if action == "show_effect_params" and not effect_name:
            # Look for "parameters" or "params" keyword to confirm this is a parameter query
            if "parameter" in text_lower or "param" in text_lower:
                # Try to extract effect name before "parameters"
                effect_names = ["reverb", "compressor", "gain", "distortion", "saturation",
                              "highpass", "lowpass", "high pass", "low pass", "eq"]
                for name in effect_names:
                    if name in text_lower:
                        effect_name = name.replace(" ", "")
                        if effect_name == "saturation":
                            effect_name = "distortion"
                        break
        
        # Value extraction - for pan commands, prioritize left/right/center keywords
        value = None
        if action == "pan":
            print(f"[Parser] FALLBACK: Pan command detected. Checking for left/right/center...", flush=True)
            sys.stdout.flush()
            # Check for left/right/center keywords FIRST (even if percent is present)
            if "left" in text_lower:
                value = -1.0
                print(f"[Parser] FALLBACK: Found 'left', setting value to -1.0", flush=True)
                sys.stdout.flush()
            elif "right" in text_lower:
                value = 1.0
                print(f"[Parser] FALLBACK: Found 'right', setting value to 1.0", flush=True)
                sys.stdout.flush()
            elif "center" in text_lower:
                value = 0.0
                print(f"[Parser] FALLBACK: Found 'center', setting value to 0.0", flush=True)
                sys.stdout.flush()
            # If no left/right/center, check for percent
            if value is None:
                pct_match = re.search(r'(\d+(?:\.\d+)?)\s*%', text_lower)
                if pct_match:
                    percent_val = float(pct_match.group(1))
                    # Convert percent to pan: 0% = -1.0 (left), 50% = 0.0 (center), 100% = 1.0 (right)
                    value = (percent_val / 50.0) - 1.0
                    print(f"[Parser] FALLBACK: Found percent '{percent_val}%', converted to pan value {value}", flush=True)
                    sys.stdout.flush()
        else:
            # For non-pan commands, use original logic
            # Look for dB values
            db_match = re.search(r'([+-]?\d+(?:\.\d+)?)\s*d[bB]', text)
            if db_match:
                value = float(db_match.group(1))
            # Look for percentage
            elif re.search(r'\d+\s*%', text):
                pct_match = re.search(r'(\d+(?:\.\d+)?)\s*%', text)
                if pct_match:
                    value = float(pct_match.group(1)) / 100.0
            # Look for plain numbers
            elif re.search(r'\b\d+\b', text):
                num_match = re.search(r'([+-]?\d+(?:\.\d+)?)', text)
                if num_match:
                    value = float(num_match.group(1))
        
        # File path extraction
        file_path = None
        path_match = re.search(r'["\']([^"\']+)["\']', text)
        if path_match:
            file_path = path_match.group(1)
        
        intent["action"] = action
        if track:
            intent["track"] = track
        if value is not None:
            # Keep numeric values as numbers, strings as strings
            if isinstance(value, (int, float)):
                intent["value"] = value
            else:
                intent["value"] = str(value)
        if file_path:
            intent["file_path"] = file_path
        if effect_name:
            intent["effect_name"] = effect_name
        # For show_effect_params, effect_name is required
        if action == "show_effect_params" and not effect_name:
            intent["error"] = "Could not determine effect name. Please specify (e.g., 'Show reverb parameters')."
        
        print(f"[Parser] FALLBACK: Final intent: {intent}", flush=True)
        sys.stdout.flush()
        
        if not action:
            intent["error"] = "Could not determine action (fallback parser)."
        
        return intent

