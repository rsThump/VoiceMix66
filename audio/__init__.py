# __init__.py
# This file marks audio as a Python package for the VoiceMIX 66 audio engine module.

# See README.md for module overview.

# This module will provide:
# - ASIO audio engine using sounddevice
# - Device selection/configuration
# - Mono/stereo WAV/FLAC playback (4+ tracks)
# - Gain/pan/mute/solo per track
# - Real-time level metering
# - Error handling and device validation
# - Session persistence for device settings
#
# All state is driven by AppState from core/app_controller.py
