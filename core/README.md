# core/

This module is the application controller and state manager for VoiceMIX 66.

- Manages AppState (track assignments, mix state, device/model selection).
- Orchestrates communication between GUI, audio engine, and parser.
- Handles session persistence (save/load on exit/startup).
- All state changes are driven by parsed voice commands.

See VoiceMIX66_INSTRUCTIONS.txt for full requirements.
