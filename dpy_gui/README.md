# dpy_gui/

This module contains all GUI code for VoiceMIX 66, built with Dear PyGUI.

- Visual feedback only: no interactive controls for mixing.
- Displays per-track state, transport, command/response history, and level meters.
- PTT (Push-To-Talk) button and spacebar trigger voice input (visual feedback only).
- File upload area for each track (drag-and-drop or file dialog).
- Device selection dropdowns (input/output) for audio engine.
- All GUI state is driven by AppState from core/.

See VoiceMIX66_INSTRUCTIONS.txt for full requirements.
