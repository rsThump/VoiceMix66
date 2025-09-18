# parser/

This module implements the voice command parser for VoiceMIX 66.

- Uses spaCy for NLP and intent recognition.
- Integrates logic from reference_code/EchoMix/voice_engine/.
- Detects natural language commands for mixing (mute, pan, volume, etc.).
- Supports synonyms, dB/relative changes, and robust value extraction.
- Logs all user input and parsed intents for display in the GUI.

See VoiceMIX66_INSTRUCTIONS.txt for full requirements.
