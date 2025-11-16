from audio_engine import fx_engine, mixer, output
from interface import gui

def route_command(intent):
    action = intent.get("action")

    if action == "apply_fx":
        fx_engine.apply_fx(intent["track_id"], intent["fx_type"], intent["params"])
        gui.update_track_display(intent["track_id"], intent["fx_type"])

    elif action == "apply_master_fx":
        fx_engine.apply_master_fx(intent["fx_type"], intent["params"])
        gui.update_master_display(intent["fx_type"])

    elif action == "set_gain":
        mixer.set_track_level(intent["track_id"], intent["gain_db"])

    elif action == "play":
        output.play()

    elif action == "stop":
        output.stop()

    elif action == "set_gain":
        mixer.set_track_level(intent["track_id"], intent["gain_db"])
        gui.update_vu_meter(intent["track_id"], intent["gain_db"])

    elif action == "apply_master_fx":
        fx_engine.apply_master_fx(intent["fx_type"], intent["params"])
        gui.update_master_display(intent["fx_type"])

    else:
        print(f"[Router] Unknown action: {action}")
