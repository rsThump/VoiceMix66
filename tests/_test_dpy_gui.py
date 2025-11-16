"""
Unit tests for dpy_gui module (VoiceMixGUI minimal smoke test).
"""
from ui.main_window import VoiceMixGUI
from core.state import AppState

def test_voicemixgui_init():
    state = AppState()
    gui = VoiceMixGUI(state)
    assert gui is not None
    assert hasattr(gui, 'update')
