# VoiceMIX 66 Project Structure

This is the main project scaffold for VoiceMIX 66, a voice-controlled audio mixing application. All new development should occur in the following top-level modules:

- dpy_gui/         # Dear PyGUI GUI (visual feedback only)
- parser/          # Voice Command Parser (spaCy-based)
- audio/           # Audio Engine (ASIO, device selection, playback, metering)
- core/            # App Controller and AppState (session, glue logic)

Each module should contain a README.md with:
- Purpose and responsibilities
- Key classes/functions
- How it interacts with other modules
- Any special setup or dependencies

The main entrypoint is main.py at the project root.

Reference code from /reference_code/EchoMix and /reference_code/4tracker should be integrated as needed, not rewritten.

All code must be thoroughly documented for both human and AI developers.
