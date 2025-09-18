#!/usr/bin/env python3
"""
Test exact initialization sequence from VoiceMIX to isolate the crash.
"""
import sys
import faulthandler

# Enable Python fault handler for better crash reporting
faulthandler.enable()

print(f"[test_exact_sequence] Python version: {sys.version}")
print("[test_exact_sequence] Fault handler enabled")
print("[test_exact_sequence] Starting exact initialization sequence test...")

try:
    print("[test_exact_sequence] Phase 1: Importing modules (like main.py)...")
    from core.app_controller import AppController
    print("[test_exact_sequence] AppController imported")
    from dpy_gui.gui_main import VoiceMixGUI
    print("[test_exact_sequence] VoiceMixGUI imported")
    from audio.audio_engine import AudioEngine
    print("[test_exact_sequence] AudioEngine imported")
    from parser.intent_parser import IntentParser
    print("[test_exact_sequence] IntentParser imported")
    from parser.command_router import CommandRouter
    print("[test_exact_sequence] CommandRouter imported")
    from audio.stt_engine import STTEngine
    print("[test_exact_sequence] STTEngine imported")
    
    print("[test_exact_sequence] Phase 2: Creating instances (like main.py)...")
    controller = AppController()
    print("[test_exact_sequence] AppController initialized.")
    
    gui = VoiceMixGUI(controller.state)
    print("[test_exact_sequence] VoiceMixGUI created.")
    
    gui.set_controller(controller)
    print("[test_exact_sequence] Controller set in GUI.")
    
    audio_engine = AudioEngine(controller.state)
    print("[test_exact_sequence] AudioEngine created.")
    
    parser = IntentParser()
    print("[test_exact_sequence] IntentParser created.")
    
    router = CommandRouter(controller)
    print("[test_exact_sequence] CommandRouter created.")
    
    stt_engine = STTEngine()
    print("[test_exact_sequence] STTEngine created.")
    
    print("[test_exact_sequence] Phase 3: Setting up modules (like main.py)...")
    controller.set_modules(gui, audio_engine, parser)
    print("[test_exact_sequence] Modules set in controller.")
    
    controller.stt_engine = stt_engine
    controller.parser = parser
    controller.router = router
    print("[test_exact_sequence] All modules assigned to controller.")
    
    print("[test_exact_sequence] Phase 4: About to call gui.run()...")
    # This is the critical part - this is where it crashes
    print("[test_exact_sequence] *** Critical Point: Calling gui.run() ***")
    
    # Instead of running the full GUI, let's just do setup to see if that's where it crashes
    gui.setup()
    print("[test_exact_sequence] gui.setup() completed successfully!")
    
    print("[test_exact_sequence] Phase 5: Test basic DPG rendering...")
    import dearpygui.dearpygui as dpg
    
    # Try a few render frames
    for i in range(5):
        if dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
            print(f"[test_exact_sequence] Frame {i} rendered")
        else:
            print("[test_exact_sequence] DPG not running, breaking")
            break
    
    print("[test_exact_sequence] Phase 6: Cleanup...")
    dpg.destroy_context()
    print("[test_exact_sequence] Test completed successfully!")
    
except Exception as e:
    print(f"[test_exact_sequence] Exception occurred: {e}")
    import traceback
    traceback.print_exc()

print("[test_exact_sequence] Script finished")
