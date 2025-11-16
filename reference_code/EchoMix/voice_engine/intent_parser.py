def parse_intent(transcribed_text):
    print(f"[Parser] Interpreting: {transcribed_text}")
    text = transcribed_text.lower()

    if "play" in text:
        return {"action": "play"}

    elif "stop" in text:
        return {"action": "stop"}

    elif "gain" in text:
        # Example: Set gain on track 2 to -3 dB
        return {
            "action": "set_gain",
            "track_id": 2,
            "gain_db": -3.0
        }

    elif "reverb" in text:
        return {
            "action": "apply_fx",
            "track_id": 1,
            "fx_type": "reverb",
            "params": {"room_size": 0.6}
        }

    elif "echo" in text:
        return {
            "action": "apply_master_fx",
            "fx_type": "echo",
            "params": {"delay_time": 180}
        }

    else:
        return {"action": "unknown"}
