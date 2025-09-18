#!/usr/bin/env python3
"""
Minimal Dear PyGUI test to isolate GUI crashes.
"""
import sys
print(f"[test_minimal_dpg] Python version: {sys.version}")
print("[test_minimal_dpg] Starting minimal DearPyGUI test...")

try:
    import dearpygui.dearpygui as dpg
    print("[test_minimal_dpg] Successfully imported dearpygui")
    
    print("[test_minimal_dpg] Creating context...")
    dpg.create_context()
    print("[test_minimal_dpg] Context created successfully")
    
    print("[test_minimal_dpg] Creating viewport...")
    dpg.create_viewport(title="Minimal Test", width=400, height=300)
    print("[test_minimal_dpg] Viewport created successfully")
    
    print("[test_minimal_dpg] Setting up dearpygui...")
    dpg.setup_dearpygui()
    print("[test_minimal_dpg] Setup complete")
    
    print("[test_minimal_dpg] Creating window...")
    with dpg.window(label="Test Window", tag="test_window"):
        dpg.add_text("Hello, World!")
        dpg.add_button(label="Test Button")
    print("[test_minimal_dpg] Window created")
    
    print("[test_minimal_dpg] Showing viewport...")
    dpg.show_viewport()
    print("[test_minimal_dpg] Viewport shown - starting render loop...")
    
    # Run for just a few frames to test
    for i in range(10):
        dpg.render_dearpygui_frame()
        print(f"[test_minimal_dpg] Frame {i} rendered")
        if not dpg.is_dearpygui_running():
            break
    
    print("[test_minimal_dpg] Destroying context...")
    dpg.destroy_context()
    print("[test_minimal_dpg] Test completed successfully!")
    
except Exception as e:
    print(f"[test_minimal_dpg] Exception occurred: {e}")
    import traceback
    traceback.print_exc()

print("[test_minimal_dpg] Script finished")
