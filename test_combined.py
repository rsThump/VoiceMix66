#!/usr/bin/env python3
"""
Test both libraries together to check for conflicts.
"""
import sys
import faulthandler

# Enable Python fault handler for better crash reporting
faulthandler.enable()

print(f"[test_combined] Python version: {sys.version}")
print("[test_combined] Fault handler enabled")
print("[test_combined] Starting combined library test...")

try:
    print("[test_combined] Phase 1: Import sounddevice...")
    import sounddevice as sd
    print("[test_combined] Successfully imported sounddevice")
    
    print("[test_combined] Phase 2: Import dearpygui...")
    import dearpygui.dearpygui as dpg
    print("[test_combined] Successfully imported dearpygui")
    
    print("[test_combined] Phase 3: Initialize sounddevice...")
    devices = sd.query_devices()
    print(f"[test_combined] Found {len(devices)} audio devices")
    
    print("[test_combined] Phase 4: Initialize dearpygui...")
    dpg.create_context()
    print("[test_combined] DPG context created")
    
    print("[test_combined] Phase 5: Setup audio stream...")
    def audio_callback(indata, outdata, frames, time, status):
        pass
    
    # Use device 1 if available, otherwise default
    input_device = 1 if len(devices) > 1 else None
    stream = sd.InputStream(
        callback=audio_callback, 
        channels=1, 
        samplerate=44100,
        device=input_device
    )
    print(f"[test_combined] Audio stream created with device {input_device}")
    
    print("[test_combined] Phase 6: Setup DPG viewport...")
    dpg.create_viewport(title="Combined Test", width=400, height=300)
    dpg.setup_dearpygui()
    print("[test_combined] DPG setup complete")
    
    print("[test_combined] Phase 7: Start audio stream...")
    stream.start()
    print("[test_combined] Audio stream started")
    
    print("[test_combined] Phase 8: Show DPG viewport...")
    with dpg.window(label="Test Window", tag="test_window"):
        dpg.add_text("Both libraries active!")
    
    dpg.show_viewport()
    print("[test_combined] DPG viewport shown")
    
    print("[test_combined] Phase 9: Run combined loop...")
    for i in range(20):
        if not dpg.is_dearpygui_running():
            break
        dpg.render_dearpygui_frame()
        print(f"[test_combined] Frame {i} rendered")
        
        # Brief pause
        import time
        time.sleep(0.05)
    
    print("[test_combined] Phase 10: Cleanup...")
    stream.stop()
    stream.close()
    print("[test_combined] Audio stream closed")
    
    dpg.destroy_context()
    print("[test_combined] DPG context destroyed")
    
    print("[test_combined] Test completed successfully!")
    
except Exception as e:
    print(f"[test_combined] Exception occurred: {e}")
    import traceback
    traceback.print_exc()

print("[test_combined] Script finished")
