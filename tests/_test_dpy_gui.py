"""
Unit tests for dpy_gui module (VoiceMixGUI minimal smoke test).
"""
from dpy_gui.gui_main import VoiceMixGUI
from core.app_controller import AppState

def test_voicemixgui_init():
    state = AppState()
    gui = VoiceMixGUI(state)
    assert gui is not None
    assert hasattr(gui, 'update')
