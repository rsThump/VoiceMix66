"""
gui_main.py

Dear PyGUI-based GUI for VoiceMIX 66.
- Visual feedback only: no interactive controls for mixing.
- Displays per-track state, transport, command/response history, and level meters.
- PTT (Push-To-Talk) button and spacebar trigger voice input (visual feedback only).
- File upload area for each track (drag-and-drop or file dialog).
- Device selection dropdowns (input/output) for audio engine.
- All GUI state is driven by AppState from core.app_controller.

See VoiceMIX66_INSTRUCTIONS.txt for full requirements.
"""

import dearpygui.dearpygui as dpg
from core.app_controller import AppState
from core.logging_utils import log_info
import wave
import os

class VoiceMixGUI:
    """
    Main GUI class for VoiceMIX 66.
    - Mirrors all state from AppState (no direct control of mix).
    - Arranges windows: Command | Thinking | Response (left to right).
    - Displays track state, transport, level meters, and device/model info.
    """
    def __init__(self, app_state: AppState):
        self.state = app_state
        self.window_ids = {}
        self._gui_initialized = False  # Flag to track if GUI is fully set up
        # Timer state
        self._start_time = None
        self._max_file_runtime = 0.0  # seconds
        log_info("VoiceMixGUI initialized.")

    def set_controller(self, controller):
        self._controller = controller

    def setup(self):
        print("[gui_main.py] VoiceMixGUI.setup: start")
        try:
            dpg.create_context()
            print("[gui_main.py] dpg.create_context() called")
            # Set dark theme and custom font for 1960s hardware look
            with dpg.theme() as dark_theme:
                with dpg.theme_component(dpg.mvAll):
                    dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (32, 36, 40, 255))
                    dpg.add_theme_color(dpg.mvThemeCol_Text, (220, 220, 220, 255))
                    dpg.add_theme_color(dpg.mvThemeCol_Button, (60, 70, 90, 255))
                    dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (80, 110, 160, 255))
                    dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, (100, 140, 200, 255))
                    dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (44, 48, 54, 255))
                    dpg.add_theme_color(dpg.mvThemeCol_FrameBgHovered, (60, 70, 90, 255))
                    dpg.add_theme_color(dpg.mvThemeCol_FrameBgActive, (80, 110, 160, 255))
                    dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 8)
                    dpg.add_theme_style(dpg.mvStyleVar_WindowRounding, 8)
                    dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 8)
                    dpg.add_theme_style(dpg.mvStyleVar_GrabRounding, 8)
                    dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 8, 4)
            def on_input_device(sender, app_data, user_data):
                if hasattr(self, '_controller') and self._controller.audio_engine:
                    self._controller.audio_engine.set_input_device(app_data)
                    self.state.input_device = app_data
                    if hasattr(self._controller, 'on_state_update'):
                        self._controller.on_state_update()
            def on_output_device(sender, app_data, user_data):
                if hasattr(self, '_controller') and self._controller.audio_engine:
                    self._controller.audio_engine.set_output_device(app_data)
                    self.state.output_device = app_data
                    if hasattr(self._controller, 'on_state_update'):
                        self._controller.on_state_update()
            def on_model_select(sender, app_data, user_data):
                if hasattr(self, '_controller'):
                    self.state.selected_model = app_data
                    if hasattr(self._controller, 'on_state_update'):
                        self._controller.on_state_update()
            def on_ptt_press():
                if hasattr(self, '_controller') and hasattr(self._controller, 'trigger_ptt'):
                    self._controller.trigger_ptt()
            # Main window: now fills the screen
            with dpg.window(label="VoiceMIX 66 Mixer", tag="VoiceMIX 66 Mixer", no_resize=True, no_move=True, no_collapse=True, width=-1, height=-1):
                # Top bar: Transport buttons (left), time counter (center), logo (right)
                with dpg.group(horizontal=True):
                    # Left: Transport buttons
                    with dpg.group(horizontal=True):
                        for label in ["Play", "Pause", "Stop"]:
                            dpg.add_button(label=label, width=120, height=48)
                        dpg.add_spacer(width=40)
                    # Center: Large time counter (now with Orbitron font)
                    dpg.add_text("00:00:00", tag="main_time_counter", color=(180,220,255,255), wrap=0, bullet=False)
                    dpg.bind_item_font("main_time_counter", "orbitron_large")
                    # Below: Longest runtime counter (smaller, 33% height)
                    dpg.add_text("Longest: 00:00:00", tag="max_runtime_counter", color=(120,180,255,255), wrap=0, bullet=False)
                    dpg.bind_item_font("max_runtime_counter", "orbitron_small")
                    # Spacer to push logo to the right
                    dpg.add_spacer(width=200)
                    # Right: Logo area (128x128)
                    try:
                        with dpg.child_window(width=140, height=140, border=False):
                            try:
                                width, height, channels, data = dpg.load_image("logo.png")
                                with dpg.texture_registry():
                                    dpg.add_static_texture(width, height, data, tag="logo_tex")
                                dpg.add_image("logo_tex", width=128, height=128)
                            except Exception as e:
                                dpg.add_text("VoiceMIX", color=(220,220,220,255), bullet=False)
                                dpg.add_text("66", color=(180,220,255,255), bullet=False)
                    except Exception as e:
                        print(f"[gui_main.py] Logo panel creation failed: {e}")
                dpg.add_spacer(height=12)
                # Device/model dropdowns (stretch horizontally)
                with dpg.group(horizontal=True):
                    dpg.add_text("Input Device:")
                    dpg.add_combo(items=["Device 1", "Device 2"], default_value=str(self.state.input_device), width=220, tag="input_device_combo", callback=on_input_device)
                    dpg.add_spacer(width=20)
                    dpg.add_text("Output Device:")
                    dpg.add_combo(items=["Device 1", "Device 2"], default_value=str(self.state.output_device), width=220, tag="output_device_combo", callback=on_output_device)
                    dpg.add_spacer(width=20)
                    dpg.add_text("Model:")
                    dpg.add_combo(items=["qwen3:8b", "llama3:8b"], default_value=self.state.selected_model, width=220, tag="model_combo", callback=on_model_select)
                dpg.add_spacer(height=12)
                # Track controls (stretch horizontally)
                for track_id in range(1, 5):
                    with dpg.group(horizontal=True):
                        # Move file upload area to the left and activate it (Browse only, no drag/drop)
                        with dpg.child_window(width=180, height=36, border=True, tag=f"file_drop_{track_id}"):
                            dpg.add_text("[Load File]", color=(180,220,255,255))
                            dpg.add_button(label="Browse", width=60, callback=lambda s, u=track_id: dpg.configure_item(f"file_dialog_{u}", show=True))
                        dpg.add_file_dialog(directory_selector=False, show=False, callback=lambda s, a, u=track_id: self._on_file_loaded(u, a), tag=f"file_dialog_{track_id}")
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Track {track_id}", color=(220,220,220,255))
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"File: {self.state.track_files.get(track_id) or 'No file loaded'}", tag=f"track_{track_id}_file")
                        dpg.add_spacer(width=10)
                        dpg.add_progress_bar(default_value=0.0, tag=f"track_{track_id}_level", width=300)
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Vol: {self.state.volume.get(track_id, 0.0):.1f} dB")
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Pan: {self.state.pan.get(track_id, 0.0):.2f}")
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Mute: {self.state.mute.get(track_id, False)}")
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Solo: {self.state.solo.get(track_id, False)}")
                    dpg.add_spacer(height=4)
                dpg.add_spacer(height=12)
                # PTT and LLM status (stretch)
                with dpg.group(horizontal=True):
                    with dpg.child_window(width=320, height=60, border=False):
                        dpg.add_button(label="\u25A0 Hold to Speak", width=300, height=48, tag="ptt_btn", callback=lambda: on_ptt_press())
                    dpg.add_text("LLM Parsed: ('action':'stop')", color=(180,220,255,255), tag="llm_status")
                dpg.add_spacer(height=12)
                # Command/Processing/Response history (stretch)
                with dpg.group(horizontal=True):
                    with dpg.child_window(width=420, height=220, border=False):
                        dpg.add_text("User Commands", color=(220,220,220,255), bullet=False)
                        for cmd in getattr(self.state, 'command_history', [])[-12:]:
                            dpg.add_text(f"- {cmd}")
                    with dpg.child_window(width=420, height=220, border=False):
                        dpg.add_text("Processing", color=(180,220,255,255), bullet=False)
                        for proc in getattr(self.state, 'processing_history', [])[-12:]:
                            dpg.add_text(f"- {proc}")
                    with dpg.child_window(width=520, height=220, border=False):
                        dpg.add_text("LLM Responses", color=(220,220,220,255), bullet=False)
                        for resp in getattr(self.state, 'response_history', [])[-12:]:
                            dpg.add_text(f"- {resp}")
                dpg.add_spacer(height=12)
            dpg.bind_theme(dark_theme)
            # Register and use a custom font for the time counter
            with dpg.font_registry():
                orbitron_font = dpg.add_font("assets/fonts/Orbitron/Orbitron-VariableFont_wght.ttf", 56, tag="orbitron_large")
                orbitron_font_small = dpg.add_font("assets/fonts/Orbitron/Orbitron-VariableFont_wght.ttf", 18, tag="orbitron_small")
            # Maximize and center the viewport
            dpg.create_viewport(title="VoiceMIX 66", width=1920, height=1080, x_pos=0, y_pos=0)
            dpg.setup_dearpygui()
            dpg.show_viewport(maximized=True)
            # Ensure the main window fills the viewport initially
            viewport_width, viewport_height = dpg.get_viewport_client_width(), dpg.get_viewport_client_height()
            dpg.set_item_width("VoiceMIX 66 Mixer", viewport_width)
            dpg.set_item_height("VoiceMIX 66 Mixer", viewport_height)
            dpg.set_item_pos("VoiceMIX 66 Mixer", [0, 0])
            dpg.set_primary_window("VoiceMIX 66 Mixer", True)

            # Dynamically resize the main window with the viewport
            def resize_main_window():
                w = dpg.get_viewport_client_width()
                h = dpg.get_viewport_client_height()
                dpg.set_item_width("VoiceMIX 66 Mixer", w)
                dpg.set_item_height("VoiceMIX 66 Mixer", h)
                dpg.set_item_pos("VoiceMIX 66 Mixer", [0, 0])
            dpg.set_viewport_resize_callback(resize_main_window)

            # Center the window on the primary monitor (already handled above)
            try:
                import ctypes
                user32 = ctypes.windll.user32
                user32.SetProcessDPIAware()
                screen_w = user32.GetSystemMetrics(0)
                screen_h = user32.GetSystemMetrics(1)
                win_w, win_h = 1920, 1080
                x = int((screen_w - win_w) / 2)
                y = int((screen_h - win_h) / 2)
                dpg.set_viewport_pos([x, y])
            except Exception as e:
                print(f"[gui_main.py] Could not center window: {e}")
            print("[gui_main.py] dpg.show_viewport() called")
            self._gui_initialized = True  # Mark GUI as fully initialized
            log_info("GUI setup complete.")
        except Exception as e:
            print(f"[gui_main.py] VoiceMixGUI.setup: Exception occurred: {e}")
            import traceback
            traceback.print_exc()

    def _draw_tracks(self):
        """Draw per-track state, file name, and level meters."""
        for track_id in range(1, 5):
            dpg.add_text(f"Track {track_id}")
            dpg.add_text(f"File: {self.state.track_files[track_id] or 'No file loaded'}", tag=f"track_{track_id}_file")
            dpg.add_text(f"Volume: {self.state.volume[track_id]} dB")
            dpg.add_text(f"Pan: {self.state.pan[track_id]}")
            dpg.add_text(f"Mute: {self.state.mute[track_id]}")
            dpg.add_text(f"Solo: {self.state.solo[track_id]}")
            dpg.add_progress_bar(default_value=0.0, tag=f"track_{track_id}_level", width=200)
            dpg.add_separator()

    def _draw_transport(self):
        """Draw transport status (play/stop/scrub position)."""
        dpg.add_text("Transport: [status here]")

    def _draw_command_windows(self):
        """Draw Command, Thinking, and Response windows (left to right)."""
        with dpg.group(horizontal=True):
            dpg.add_text("Command Window: [user input history]")
            dpg.add_text("Thinking Window: [parsing progress]")
            dpg.add_text("Response Window: [parsed/LLM output]")

    def _draw_device_model_info(self):
        """Draw device selection/model info (visual only)."""
        dpg.add_text(f"Input Device: {self.state.input_device}")
        dpg.add_text(f"Output Device: {self.state.output_device}")
        dpg.add_text(f"Model: {self.state.selected_model}")

    def set_state_update_callback(self, callback):
        self._state_update_callback = callback

    def _update_max_file_runtime(self):
        """Update self._max_file_runtime to the longest TRT of loaded .wav files."""
        max_runtime = 0.0
        for path in self.state.track_files.values():
            if path and os.path.isfile(path) and path.lower().endswith('.wav'):
                try:
                    with wave.open(path, 'rb') as wf:
                        frames = wf.getnframes()
                        rate = wf.getframerate()
                        if rate > 0:
                            duration = frames / float(rate)
                            if duration > max_runtime:
                                max_runtime = duration
                except Exception as e:
                    pass  # Ignore unreadable files
        self._max_file_runtime = max_runtime

    def update(self):
        """Update GUI to reflect current AppState."""
        # Redraw or update all widgets to reflect new state
        # (For now, just rebuild the window for simplicity)
        if dpg.does_item_exist("VoiceMIX 66 Mixer"):
            dpg.delete_item("VoiceMIX 66 Mixer", children_only=True)
            self._draw_tracks()
            self._draw_transport()
            self._draw_command_windows()
            self._draw_device_model_info()
            dpg.render_dearpygui_frame()
        else:
            # Window not created yet; skip update
            pass

    def run(self):
        print("[gui_main.py] VoiceMixGUI.run: start")
        try:
            self.setup()  # Ensure GUI is built before starting event loop
            print("[gui_main.py] About to call dpg.start_dearpygui()")
            dpg.start_dearpygui()
            print("[gui_main.py] dpg.start_dearpygui() returned")
            dpg.destroy_context()
            print("[gui_main.py] dpg.destroy_context() called")
            log_info("GUI closed.")
        except Exception as e:
            print(f"[gui_main.py] VoiceMixGUI.run: Exception occurred: {e}")
            import traceback
            traceback.print_exc()

    def _on_file_loaded(self, track_id, app_data):
        """Callback for file dialog: update state with selected file."""
        if app_data and 'file_path_name' in app_data:
            self.state.track_files[track_id] = app_data['file_path_name']
            if hasattr(self._controller, 'on_state_update'):
                self._controller.on_state_update()

# End of dpy_gui/gui_main.py
