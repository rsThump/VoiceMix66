"""
Unit tests for audio module (AudioEngine interface).
"""
from audio.audio_engine import AudioEngine
from core.app_controller import AppState

def test_audioengine_init():
    state = AppState()
    engine = AudioEngine(state)
    assert hasattr(engine, 'load_track')
    assert hasattr(engine, 'play')
    assert hasattr(engine, 'stop')
    assert hasattr(engine, 'set_gain')
    assert hasattr(engine, 'set_pan')
    assert hasattr(engine, 'set_mute')
    assert hasattr(engine, 'set_solo')
    assert hasattr(engine, 'get_levels')

def test_audioengine_invalid_device():
    state = AppState()
    engine = AudioEngine(state)
    # Try setting an invalid device name
    result_in = engine.set_input_device("nonexistent_device")
    result_out = engine.set_output_device("nonexistent_device")
    assert result_in is False
    assert result_out is False
