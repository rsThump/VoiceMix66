"""
Unit tests for core module (AppState, AppController).
"""
from core.app_controller import AppState, AppController
import tempfile
import os

def test_appstate_init():
    state = AppState()
    assert isinstance(state.track_files, dict)
    assert isinstance(state.volume, dict)
    assert isinstance(state.pan, dict)
    assert isinstance(state.mute, dict)
    assert isinstance(state.solo, dict)
    assert state.selected_model is not None

def test_appstate_session(tmp_path):
    session_file = tmp_path / "session.json"
    state = AppState()
    state.track_files[1] = "test.wav"
    state.save(str(session_file))
    loaded = AppState.load(str(session_file))
    assert loaded.track_files[1] == "test.wav"

def test_appcontroller_init():
    controller = AppController()
    assert hasattr(controller, 'state')
    assert isinstance(controller.state, AppState)
