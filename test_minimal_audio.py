#!/usr/bin/env python3
"""
Minimal sounddevice test to isolate audio crashes.
"""
import sys
print(f"[test_minimal_audio] Python version: {sys.version}")
print("[test_minimal_audio] Starting minimal sounddevice test...")

try:
    import sounddevice as sd
    print("[test_minimal_audio] Successfully imported sounddevice")
    
    print("[test_minimal_audio] Querying devices...")
    devices = sd.query_devices()
    print(f"[test_minimal_audio] Found {len(devices)} devices")
    
    for i, device in enumerate(devices):
        print(f"[test_minimal_audio] Device {i}: {device.get('name', 'Unknown')} - "
              f"In: {device.get('max_input_channels', 0)}, Out: {device.get('max_output_channels', 0)}")
    
    print("[test_minimal_audio] Getting default devices...")
    try:
        default_input = sd.default.device[0]
        default_output = sd.default.device[1]
        print(f"[test_minimal_audio] Default input: {default_input}")
        print(f"[test_minimal_audio] Default output: {default_output}")
    except Exception as e:
        print(f"[test_minimal_audio] Error getting defaults: {e}")
    
    print("[test_minimal_audio] Testing basic audio properties...")
    try:
        print(f"[test_minimal_audio] Sample rate: {sd.default.samplerate}")
        print(f"[test_minimal_audio] Channels: {sd.default.channels}")
    except Exception as e:
        print(f"[test_minimal_audio] Error getting audio properties: {e}")
    
    # Test creating a stream without starting it
    print("[test_minimal_audio] Creating test stream...")
    try:
        def audio_callback(indata, outdata, frames, time, status):
            pass  # Do nothing
        
        stream = sd.InputStream(callback=audio_callback, channels=1, samplerate=44100)
        print("[test_minimal_audio] Stream created successfully")
        
        print("[test_minimal_audio] Starting stream briefly...")
        stream.start()
        print("[test_minimal_audio] Stream started")
        
        # Let it run briefly
        import time
        time.sleep(0.1)
        
        print("[test_minimal_audio] Stopping stream...")
        stream.stop()
        stream.close()
        print("[test_minimal_audio] Stream closed")
        
    except Exception as e:
        print(f"[test_minimal_audio] Stream test failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("[test_minimal_audio] Test completed successfully!")
    
except Exception as e:
    print(f"[test_minimal_audio] Exception occurred: {e}")
    import traceback
    traceback.print_exc()

print("[test_minimal_audio] Script finished")
