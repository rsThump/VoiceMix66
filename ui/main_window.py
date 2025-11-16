"""
main_window.py

Dear PyGUI-based GUI for VoiceMIX 66.
- Visual feedback only: no interactive controls for mixing.
- Displays per-track state, transport, command/response history, and level meters.
- PTT (Push-To-Talk) button and spacebar trigger voice input (visual feedback only).
- File upload area for each track (drag-and-drop or file dialog).
- Device selection dropdowns (input/output) for audio engine.
- All GUI state is driven by AppState from core.state.

See VoiceMIX66_INSTRUCTIONS.txt for full requirements.
"""

import dearpygui.dearpygui as dpg
from core.state import AppState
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
        self._current_position = 0.0  # Current playback position in seconds
        self._total_duration = 0.0  # Total duration of longest track
        log_info("VoiceMixGUI initialized.")

    def set_controller(self, controller):
        self._controller = controller
        # Update device dropdowns after controller is set
        self._update_device_menus()

    def setup(self):
        print("[main_window.py] VoiceMixGUI.setup: start")
        try:
            dpg.create_context()
            print("[main_window.py] dpg.create_context() called")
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
                """Mouse-actionable: User selects input device from dropdown."""
                if hasattr(self, '_controller') and self._controller.audio_engine:
                    device_name = app_data
                    success = self._controller.audio_engine.set_input_device(device_name)
                    if success:
                        self.state.input_device = device_name
                        # Update STT engine to use selected device
                        if hasattr(self._controller, 'stt_engine') and self._controller.stt_engine:
                            self._controller.stt_engine.set_input_device(device_name)
                            log_info(f"STT input device updated to: {device_name}")
                        if hasattr(self._controller, 'on_state_update'):
                            self._controller.on_state_update()
                        # Update GUI feedback
                        try:
                            import dearpygui.dearpygui as dpg
                            dpg.set_value("llm_status", f"Input device: {device_name}")
                        except Exception:
                            pass
            def on_output_device(sender, app_data, user_data):
                """Mouse-actionable: User selects output device from dropdown."""
                if hasattr(self, '_controller') and self._controller.audio_engine:
                    device_name = app_data
                    success = self._controller.audio_engine.set_output_device(device_name)
                    if success:
                        self.state.output_device = device_name
                        if hasattr(self._controller, 'on_state_update'):
                            self._controller.on_state_update()
                        # Update GUI feedback
                        try:
                            import dearpygui.dearpygui as dpg
                            dpg.set_value("llm_status", f"Output device: {device_name}")
                        except Exception:
                            pass
            def on_model_select(sender, app_data, user_data):
                if hasattr(self, '_controller'):
                    self.state.selected_model = app_data
                    if hasattr(self._controller, 'on_state_update'):
                        self._controller.on_state_update()
            def on_ptt_mouse_down():
                """Called when PTT button is pressed (mouse down)."""
                if hasattr(self, '_controller') and hasattr(self._controller, 'start_ptt'):
                    self._controller.start_ptt()
            
            def on_ptt_mouse_up():
                """Called when PTT button is released (mouse up)."""
                if hasattr(self, '_controller') and hasattr(self._controller, 'stop_ptt'):
                    self._controller.stop_ptt()
            
            # Transport button callbacks (voice control is primary, but buttons provide quick access)
            def on_play_button():
                """Play button clicked - route through voice command system for consistency."""
                if hasattr(self, '_controller') and self._controller.router:
                    # Create intent and route it (same as voice command)
                    intent = {"action": "play"}
                    self._controller.state.command_history.append("Play (button)")
                    self._controller.router.route(intent)
            
            def on_pause_button():
                """Pause button clicked - route through voice command system."""
                if hasattr(self, '_controller') and self._controller.router:
                    intent = {"action": "pause"}
                    self._controller.state.command_history.append("Pause (button)")
                    self._controller.router.route(intent)
            
            def on_stop_button():
                """Stop button clicked - route through voice command system."""
                if hasattr(self, '_controller') and self._controller.router:
                    intent = {"action": "stop"}
                    self._controller.state.command_history.append("Stop (button)")
                    self._controller.router.route(intent)
            
            # Main window: now fills the screen
            with dpg.window(label="VoiceMIX 66 Mixer", tag="VoiceMIX 66 Mixer", no_resize=True, no_move=True, no_collapse=True, width=-1, height=-1):
                # Top bar: Transport buttons (left), time counter (center), logo (right)
                with dpg.group(horizontal=True):
                    # Left: Transport buttons (wired up for quick access, but voice is primary)
                    with dpg.group(horizontal=True):
                        dpg.add_button(label="Play", width=120, height=48, tag="play_btn", callback=on_play_button)
                        dpg.add_button(label="Pause", width=120, height=48, tag="pause_btn", callback=on_pause_button)
                        dpg.add_button(label="Stop", width=120, height=48, tag="stop_btn", callback=on_stop_button)
                        dpg.add_spacer(width=40)
                    # Center: Large time counter (now with Orbitron font)
                    dpg.add_text("00:00:00", tag="main_time_counter", color=(180,220,255,255), wrap=0, bullet=False)
                    dpg.bind_item_font("main_time_counter", "orbitron_large")
                    # Below: Longest runtime counter (smaller, 33% height)
                    dpg.add_text("Longest: 00:00:00", tag="max_runtime_counter", color=(120,180,255,255), wrap=0, bullet=False)
                    dpg.bind_item_font("max_runtime_counter", "orbitron_small")
                dpg.add_spacer(height=8)
                # Scrub slider (read-only, visual feedback only)
                with dpg.group(horizontal=True):
                    dpg.add_text("00:00", tag="scrub_time_start", color=(150,150,150,255))
                    dpg.add_slider_float(
                        default_value=0.0,
                        min_value=0.0,
                        max_value=100.0,
                        width=-1,
                        tag="scrub_slider",
                        enabled=False,  # Read-only
                        format="%.1f%%"
                    )
                    dpg.add_text("00:00", tag="scrub_time_end", color=(150,150,150,255))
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
                        print(f"[main_window.py] Logo panel creation failed: {e}")
                dpg.add_spacer(height=12)
                # Device/model dropdowns (stretch horizontally)
                with dpg.group(horizontal=True):
                    dpg.add_text("Input Device:")
                    # Device list will be populated in _update_device_menus()
                    dpg.add_combo(items=[], default_value="", width=220, tag="input_device_combo", callback=on_input_device)
                    dpg.add_spacer(width=20)
                    dpg.add_text("Output Device:")
                    dpg.add_combo(items=[], default_value="", width=220, tag="output_device_combo", callback=on_output_device)
                    dpg.add_spacer(width=20)
                    dpg.add_text("Model:")
                    dpg.add_combo(items=["qwen3:8b", "llama3:8b"], default_value=self.state.selected_model, width=220, tag="model_combo", callback=on_model_select)
                dpg.add_spacer(height=12)
                # Create file dialogs first (before buttons that reference them)
                import os
                for track_id in range(1, 5):
                    # Create callback that properly captures track_id
                    def make_file_callback(tid):
                        def file_callback(sender, app_data, user_data):
                            self._on_file_loaded(tid, app_data)
                        return file_callback
                    
                    # Create file dialog with proper configuration
                    with dpg.file_dialog(
                        directory_selector=False,
                        show=False,
                        callback=make_file_callback(track_id),
                        tag=f"file_dialog_{track_id}",
                        file_count=1,
                        default_path=os.getcwd(),  # Start in current working directory
                        default_filename="",
                        width=700,
                        height=400,
                        modal=True  # Make it modal so it blocks interaction until closed
                    ):
                        # Add file type filters - REQUIRED for files to show!
                        dpg.add_file_extension("Audio files (*.wav *.flac){.wav,.flac}")
                        dpg.add_file_extension("WAV files (*.wav){.wav}")
                        dpg.add_file_extension("FLAC files (*.flac){.flac}")
                        dpg.add_file_extension("All files (*.*){.*}")  # Allow all files as fallback
                # Track controls (stretch horizontally)
                for track_id in range(1, 5):
                    with dpg.group(horizontal=True):
                        # Move file upload area to the left and activate it (Browse only, no drag/drop)
                        with dpg.child_window(width=180, height=36, border=True, tag=f"file_drop_{track_id}"):
                            dpg.add_text("[Load File]", color=(180,220,255,255))
                            # Create callback that properly captures track_id
                            def make_browse_callback(tid):
                                def browse_callback():
                                    try:
                                        import dearpygui.dearpygui as dpg
                                        import os
                                        from core.logging_utils import log_info
                                        if dpg.does_item_exist(f"file_dialog_{tid}"):
                                            # Try to set a better default path
                                            # Check if we can navigate to a common audio directory
                                            current_dir = os.getcwd()
                                            log_info(f"Opening file dialog {tid} from {current_dir}")
                                            # Use show_item() instead of configure_item() - this is the correct way
                                            dpg.show_item(f"file_dialog_{tid}")
                                        else:
                                            log_info(f"File dialog {tid} not found")
                                    except Exception as e:
                                        from core.logging_utils import log_error
                                        import traceback
                                        log_error(f"Error opening file dialog: {e}")
                                        traceback.print_exc()
                                return browse_callback
                            dpg.add_button(label="Browse", width=60, callback=make_browse_callback(track_id))
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Track {track_id}", color=(220,220,220,255))
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"File: {self.state.track_files.get(track_id) or 'No file loaded'}", tag=f"track_{track_id}_file")
                        dpg.add_spacer(width=10)
                        dpg.add_progress_bar(default_value=0.0, tag=f"track_{track_id}_level", width=300)
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Vol: {self.state.volume.get(track_id, 0.0):.1f} dB", tag=f"track_{track_id}_volume")
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Pan: {self.state.pan.get(track_id, 0.0):.2f}", tag=f"track_{track_id}_pan")
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Mute: {self.state.mute.get(track_id, False)}", tag=f"track_{track_id}_mute")
                        dpg.add_spacer(width=10)
                        dpg.add_text(f"Solo: {self.state.solo.get(track_id, False)}", tag=f"track_{track_id}_solo")
                    
                    # Second row: FX chain display (2x height track)
                    dpg.add_spacer(height=4)
                    with dpg.group(horizontal=True):
                        dpg.add_spacer(width=70)  # Align with Browse button above
                        dpg.add_text("FX:", color=(180,180,200,255))
                        dpg.add_spacer(width=10)
                        # Display active effects for this track
                        fx_display_text = self._format_fx_chain(track_id)
                        dpg.add_text(fx_display_text, tag=f"track_{track_id}_fx", color=(150,200,150,255), wrap=0)
                    dpg.add_spacer(height=8)
                dpg.add_spacer(height=12)
                # PTT and LLM status (stretch)
                with dpg.group(horizontal=True):
                    with dpg.child_window(width=320, height=60, border=False):
                        # PTT button - use fast polling for hold-to-speak functionality
                        self._ptt_recording = False  # Track if we're currently recording
                        
                        dpg.add_button(
                            label="\u25A0 Hold to Speak",
                            width=300,
                            height=48,
                            tag="ptt_btn"
                        )
                        
                        # Fast polling thread for button active state (for hold-to-speak)
                        import threading
                        def monitor_ptt_button_fast():
                            """Fast polling for button active state (for hold-to-speak)."""
                            import time
                            import dearpygui.dearpygui as dpg
                            last_active = False
                            while dpg.is_dearpygui_running():
                                try:
                                    if dpg.does_item_exist("ptt_btn"):
                                        is_active = dpg.is_item_active("ptt_btn")
                                        if is_active and not last_active:
                                            # Button just pressed - start recording
                                            if not self._ptt_recording:
                                                on_ptt_mouse_down()
                                                self._ptt_recording = True
                                        elif not is_active and last_active:
                                            # Button just released - stop recording
                                            if self._ptt_recording:
                                                on_ptt_mouse_up()
                                                self._ptt_recording = False
                                        last_active = is_active
                                except Exception:
                                    pass
                                time.sleep(0.01)  # Check every 10ms for faster response (was 50ms)
                        
                        # Start fast monitoring thread
                        ptt_monitor_thread = threading.Thread(target=monitor_ptt_button_fast, daemon=True)
                        ptt_monitor_thread.start()
                    # Status text for system messages (not parsed intents - those go in boxes below)
                    dpg.add_text("Ready", color=(180,220,255,255), tag="llm_status")
                dpg.add_spacer(height=12)
                # Command/Processing/Response/Advisor history boxes (4 boxes side by side)
                with dpg.group(horizontal=True):
                    with dpg.child_window(width=340, height=220, border=False, tag="user_commands_box"):
                        dpg.add_text("User Commands", color=(220,220,220,255), bullet=False)
                        # History items will be added dynamically
                    with dpg.child_window(width=340, height=220, border=False, tag="processing_box"):
                        dpg.add_text("Processing", color=(180,220,255,255), bullet=False)
                        # History items will be added dynamically
                    with dpg.child_window(width=340, height=220, border=False, tag="llm_responses_box"):
                        dpg.add_text("LLM Responses", color=(220,220,220,255), bullet=False)
                        # History items will be added dynamically
                    with dpg.child_window(width=340, height=220, border=True, tag="chat_response_window"):
                        dpg.add_text("LLM Advisor", color=(150,255,150,255), bullet=False)
                        # Chat messages will be added dynamically
                        dpg.add_text("Ask me anything about mixing, effects, or your session...", color=(150,150,150,255), tag="chat_placeholder")
                
                # Chat input bar below LLM Advisor box (same width)
                dpg.add_spacer(height=4)
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=1020)  # Offset to align with LLM Advisor box (340*3 = 1020)
                    with dpg.group(horizontal=True):
                        dpg.add_input_text(
                            width=220,
                            height=30,
                            tag="chat_input",
                            hint="Type your question here or use voice when focused...",
                            callback=self._on_chat_input_enter,
                            on_enter=True  # Only trigger callback on Enter key
                        )
                        dpg.add_button(
                            label="Send",
                            width=40,
                            height=30,
                            tag="chat_send_btn",
                            callback=self._on_chat_send
                        )
                        dpg.add_button(
                            label="Clear",
                            width=40,
                            height=30,
                            tag="chat_clear_btn",
                            callback=self._on_chat_clear
                        )
                        dpg.add_button(
                            label="Clear History",
                            width=80,
                            height=30,
                            tag="chat_clear_history_btn",
                            callback=self._on_chat_clear_history
                        )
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
                print(f"[main_window.py] Could not center window: {e}")
            print("[main_window.py] dpg.show_viewport() called")
            
            # Add timer callback to update GUI periodically
            def gui_update_timer():
                """Periodic GUI update callback."""
                if self._gui_initialized:
                    try:
                        self.update()
                    except Exception:
                        pass  # Silently fail if GUI not ready
            
            # Register timer callback (updates every 100ms)
            dpg.set_frame_callback(1, gui_update_timer)
            # Note: item_activated_handler removed - not needed, using frame callback instead
            
            self._gui_initialized = True  # Mark GUI as fully initialized
            # Populate history boxes with initial state
            self.update_history_boxes()
            log_info("GUI setup complete.")
        except Exception as e:
            print(f"[main_window.py] VoiceMixGUI.setup: Exception occurred: {e}")
            import traceback
            traceback.print_exc()

    def _draw_tracks(self):
        """Draw per-track state, file name, and level meters."""
        for track_id in range(1, 5):
            dpg.add_text(f"Track {track_id}")
            dpg.add_text(f"File: {self.state.track_files[track_id] or 'No file loaded'}", tag=f"track_{track_id}_file")
            dpg.add_text(f"Volume: {self.state.volume[track_id]} dB", tag=f"track_{track_id}_volume")
            dpg.add_text(f"Pan: {self.state.pan[track_id]}", tag=f"track_{track_id}_pan")
            dpg.add_text(f"Mute: {self.state.mute[track_id]}", tag=f"track_{track_id}_mute")
            dpg.add_text(f"Solo: {self.state.solo[track_id]}", tag=f"track_{track_id}_solo")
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
        # Update individual widgets instead of rebuilding entire window
        if not dpg.does_item_exist("VoiceMIX 66 Mixer"):
            return
        
        # Update track file displays
        for track_id in range(1, 5):
            file_tag = f"track_{track_id}_file"
            if dpg.does_item_exist(file_tag):
                file_path = self.state.track_files.get(track_id) or 'No file loaded'
                dpg.set_value(file_tag, f"File: {file_path}")
            
            # Update volume, pan, mute, solo displays
            volume_tag = f"track_{track_id}_volume"
            if dpg.does_item_exist(volume_tag):
                volume = self.state.volume.get(track_id, 0.0)
                dpg.set_value(volume_tag, f"Vol: {volume:.1f} dB")
            
            pan_tag = f"track_{track_id}_pan"
            if dpg.does_item_exist(pan_tag):
                pan = self.state.pan.get(track_id, 0.0)
                dpg.set_value(pan_tag, f"Pan: {pan:.2f}")
            
            mute_tag = f"track_{track_id}_mute"
            if dpg.does_item_exist(mute_tag):
                mute = self.state.mute.get(track_id, False)
                dpg.set_value(mute_tag, f"Mute: {mute}")
            
            solo_tag = f"track_{track_id}_solo"
            if dpg.does_item_exist(solo_tag):
                solo = self.state.solo.get(track_id, False)
                dpg.set_value(solo_tag, f"Solo: {solo}")
            
            # Update FX chain display
            fx_tag = f"track_{track_id}_fx"
            if dpg.does_item_exist(fx_tag):
                fx_display_text = self._format_fx_chain(track_id)
                dpg.set_value(fx_tag, fx_display_text)
        
        # Update history boxes
        self.update_history_boxes()
        
        # Update scrub slider if audio engine is available
        if hasattr(self, '_controller') and self._controller.audio_engine:
            try:
                positions = self._controller.audio_engine.get_position()
                if positions:
                    # Get longest position (for scrub slider)
                    max_pos = max(positions.values()) if positions else 0.0
                    self._current_position = max_pos
                    
                    # Update total duration from longest track
                    longest_track = None
                    longest_duration = 0.0
                    for tid in range(1, 5):
                        track = self._controller.audio_engine.tracks.get(tid)
                        if track:
                            duration = track['data'].shape[0] / track['samplerate']
                            if duration > longest_duration:
                                longest_duration = duration
                                longest_track = tid
                    
                    if longest_track:
                        self._total_duration = longest_duration
                        # Update scrub slider
                        if dpg.does_item_exist("scrub_slider"):
                            if self._total_duration > 0:
                                percent = (self._current_position / self._total_duration) * 100.0
                                dpg.set_value("scrub_slider", percent)
                                dpg.configure_item("scrub_slider", max_value=100.0)
                            else:
                                dpg.set_value("scrub_slider", 0.0)
                        
                        # Update time displays
                        if dpg.does_item_exist("main_time_counter"):
                            time_str = self._format_time(self._current_position)
                            dpg.set_value("main_time_counter", time_str)
                        
                        if dpg.does_item_exist("scrub_time_start"):
                            dpg.set_value("scrub_time_start", self._format_time(self._current_position))
                        
                        if dpg.does_item_exist("scrub_time_end"):
                            dpg.set_value("scrub_time_end", self._format_time(self._total_duration))
                        
                        if dpg.does_item_exist("max_runtime_counter"):
                            dpg.set_value("max_runtime_counter", f"Longest: {self._format_time(self._total_duration)}")
            except Exception as e:
                pass  # Silently fail if audio engine not ready
    
    def _format_time(self, seconds: float) -> str:
        """Format seconds as MM:SS or HH:MM:SS."""
        if seconds < 0:
            seconds = 0
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"
    
    def _update_device_menus(self):
        """Update device dropdown menus with actual available devices."""
        try:
            import dearpygui.dearpygui as dpg
            if hasattr(self, '_controller') and self._controller.audio_engine:
                audio_engine = self._controller.audio_engine
                
                # Update input device dropdown
                if dpg.does_item_exist("input_device_combo"):
                    input_names = [d.get('name', 'Unknown') for d in audio_engine.input_devices]
                    if not input_names:
                        input_names = ["No input devices found"]
                        # Show guidance in status
                        if dpg.does_item_exist("llm_status"):
                            dpg.set_value("llm_status", "No input devices found. Please connect a microphone.")
                    dpg.configure_item("input_device_combo", items=input_names)
                    if audio_engine.input_device:
                        dpg.set_value("input_device_combo", audio_engine.input_device)
                
                # Update output device dropdown
                if dpg.does_item_exist("output_device_combo"):
                    output_names = [d.get('name', 'Unknown') for d in audio_engine.output_devices]
                    if not output_names:
                        output_names = ["No output devices found"]
                        # Show guidance in status
                        if dpg.does_item_exist("llm_status"):
                            dpg.set_value("llm_status", "No output devices found. Please connect speakers/headphones.")
                    dpg.configure_item("output_device_combo", items=output_names)
                    if audio_engine.output_device:
                        dpg.set_value("output_device_combo", audio_engine.output_device)
        except Exception as e:
            log_info(f"Could not update device menus: {e}")
    
    def _show_first_time_guidance(self):
        """Show helpful guidance for first-time users."""
        try:
            import dearpygui.dearpygui as dpg
            # Check if this is first launch (no tracks loaded, no device selected)
            has_tracks = any(self.state.track_files.values())
            has_input_device = hasattr(self, '_controller') and self._controller.audio_engine and self._controller.audio_engine.input_device
            
            if not has_tracks and not has_input_device:
                # First-time user - show comprehensive guidance
                if dpg.does_item_exist("llm_status"):
                    dpg.set_value("llm_status", "Welcome! First: Select microphone, then load tracks. Say 'load track 1' or use file dialogs.")
            elif not has_input_device:
                # No microphone selected yet
                if dpg.does_item_exist("llm_status"):
                    dpg.set_value("llm_status", "Select microphone first, then you can use voice commands. Say 'set input device to [name]'")
            elif not has_tracks:
                # No tracks loaded yet
                if dpg.does_item_exist("llm_status"):
                    dpg.set_value("llm_status", "Load tracks to start mixing. Say 'load track 1' or use file dialogs.")
        except Exception as e:
            log_info(f"Could not show first-time guidance: {e}")

    def run(self):
        print("[main_window.py] VoiceMixGUI.run: start")
        try:
            self.setup()  # Ensure GUI is built before starting event loop
            print("[main_window.py] About to call dpg.start_dearpygui()")
            
            # Update device menus after setup (devices are now available)
            import threading
            import time
            def delayed_device_update():
                time.sleep(0.5)  # Wait for GUI to be fully initialized
                self._update_device_menus()
                # Show first-time guidance
                self._show_first_time_guidance()
            
            threading.Thread(target=delayed_device_update, daemon=True).start()
            
            # Start update loop in background thread
            def update_loop():
                import time
                while dpg.is_dearpygui_running():
                    try:
                        self.update()
                        time.sleep(0.1)  # Update every 100ms
                    except Exception:
                        break
            
            update_thread = threading.Thread(target=update_loop, daemon=True)
            update_thread.start()
            
            dpg.start_dearpygui()
            print("[main_window.py] dpg.start_dearpygui() returned")
            dpg.destroy_context()
            print("[main_window.py] dpg.destroy_context() called")
            log_info("GUI closed.")
        except Exception as e:
            print(f"[main_window.py] VoiceMixGUI.run: Exception occurred: {e}")
            import traceback
            traceback.print_exc()

    def _on_file_loaded(self, track_id, app_data):
        """Callback for file dialog: update state with selected file."""
        try:
            from core.logging_utils import log_info, log_error
            import os
            
            # Dear PyGUI file dialog returns app_data as a dict with 'file_path_name' or 'file_path_name' key
            file_path = None
            if app_data:
                # Try different possible keys
                if 'file_path_name' in app_data:
                    file_path = app_data['file_path_name']
                elif 'file_path' in app_data:
                    file_path = app_data['file_path']
                elif isinstance(app_data, dict) and 'file_path_name' in app_data:
                    file_path = app_data['file_path_name']
                elif isinstance(app_data, str):
                    file_path = app_data
            
            if file_path and os.path.exists(file_path):
                # Load the track via audio engine
                if hasattr(self, '_controller') and self._controller.audio_engine:
                    success = self._controller.audio_engine.load_track(track_id, file_path)
                    if success:
                        self.state.track_files[track_id] = file_path
                        if hasattr(self._controller, 'on_state_update'):
                            self._controller.on_state_update()
                        log_info(f"Loaded track {track_id}: {os.path.basename(file_path)}")
                        # Update GUI status
                        try:
                            import dearpygui.dearpygui as dpg
                            if dpg.does_item_exist("llm_status"):
                                dpg.set_value("llm_status", f"Loaded track {track_id}: {os.path.basename(file_path)}")
                        except Exception:
                            pass
                    else:
                        log_error(f"Failed to load track {track_id} from {file_path}")
                        try:
                            import dearpygui.dearpygui as dpg
                            if dpg.does_item_exist("llm_status"):
                                dpg.set_value("llm_status", f"Error: Failed to load {os.path.basename(file_path)}")
                        except Exception:
                            pass
                else:
                    log_error("Audio engine not available")
            else:
                log_error(f"Invalid file path: {file_path}")
                if app_data:
                    log_error(f"app_data contents: {app_data}")
        except Exception as e:
            from core.logging_utils import log_error
            import traceback
            log_error(f"Error in _on_file_loaded: {e}")
            traceback.print_exc()

    def update_history_boxes(self):
        """Update the User Commands, Processing, and LLM Responses boxes with current history."""
        try:
            import dearpygui.dearpygui as dpg
            
            # Update User Commands box (blue)
            if dpg.does_item_exist("user_commands_box"):
                # Delete all children except the header (first child)
                children = dpg.get_item_children("user_commands_box", slot=1)
                if len(children) > 1:
                    # Delete all but the first (header)
                    for child in children[1:]:
                        dpg.delete_item(child)
                # Add latest commands
                for cmd in getattr(self.state, 'command_history', [])[-12:]:
                    dpg.add_text(f"- {cmd}", parent="user_commands_box")
            
            # Update Processing box (yellow)
            if dpg.does_item_exist("processing_box"):
                # Delete all children except the header (first child)
                children = dpg.get_item_children("processing_box", slot=1)
                if len(children) > 1:
                    # Delete all but the first (header)
                    for child in children[1:]:
                        dpg.delete_item(child)
                # Add latest processing steps
                for proc in getattr(self.state, 'processing_history', [])[-12:]:
                    dpg.add_text(f"- {proc}", parent="processing_box")
            
            # Update LLM Responses box (green)
            if dpg.does_item_exist("llm_responses_box"):
                # Delete all children except the header (first child)
                children = dpg.get_item_children("llm_responses_box", slot=1)
                if len(children) > 1:
                    # Delete all but the first (header)
                    for child in children[1:]:
                        dpg.delete_item(child)
                # Add latest responses
                for resp in getattr(self.state, 'response_history', [])[-12:]:
                    dpg.add_text(f"- {resp}", parent="llm_responses_box")
        except Exception as e:
            from core.logging_utils import log_info
            log_info(f"Error updating history boxes: {e}")

    def _format_fx_chain(self, track_id: int) -> str:
        """Format FX chain for display."""
        fx_chain = getattr(self.state, 'fx_chains', {}).get(track_id, [])
        if not fx_chain:
            return "None"
        
        fx_strings = []
        for fx_config in fx_chain:
            if isinstance(fx_config, dict):
                fx_name = fx_config.get("name", "unknown")
                # Format effect name and parameters
                param_strs = []
                if fx_name == "reverb":
                    room_size = fx_config.get("room_size", 0.5)
                    param_strs.append(f"room={room_size:.2f}")
                elif fx_name == "compressor":
                    threshold = fx_config.get("threshold_db", -20.0)
                    ratio = fx_config.get("ratio", 4.0)
                    param_strs.append(f"thresh={threshold:.1f}dB")
                    param_strs.append(f"ratio={ratio:.1f}")
                elif fx_name == "gain":
                    gain = fx_config.get("gain_db", 0.0)
                    param_strs.append(f"{gain:.1f}dB")
                elif fx_name == "distortion":
                    drive = fx_config.get("drive_db", 20.0)
                    param_strs.append(f"drive={drive:.1f}dB")
                elif fx_name == "highpass":
                    cutoff = fx_config.get("cutoff_frequency_hz", 80.0)
                    param_strs.append(f"{cutoff:.0f}Hz")
                elif fx_name == "lowpass":
                    cutoff = fx_config.get("cutoff_frequency_hz", 8000.0)
                    param_strs.append(f"{cutoff:.0f}Hz")
                
                fx_display = fx_name.capitalize()
                if param_strs:
                    fx_display += f"({', '.join(param_strs)})"
                fx_strings.append(fx_display)
            elif isinstance(fx_config, str):
                fx_strings.append(fx_config.capitalize())
        
        return " → ".join(fx_strings) if fx_strings else "None"
    
    def _on_chat_input_enter(self, sender, app_data, user_data):
        """Handle Enter key in chat input."""
        import dearpygui.dearpygui as dpg
        # app_data contains the text value when Enter is pressed
        text = app_data if app_data else dpg.get_value("chat_input")
        if text and isinstance(text, str) and text.strip():
            self._send_chat_message(text.strip())
            dpg.set_value("chat_input", "")  # Clear input
    
    def _on_chat_send(self, sender, app_data, user_data):
        """Handle Send button click."""
        import dearpygui.dearpygui as dpg
        text = dpg.get_value("chat_input")
        if text and text.strip():
            self._send_chat_message(text.strip())
            dpg.set_value("chat_input", "")  # Clear input
    
    def _on_chat_clear(self, sender, app_data, user_data):
        """Handle Clear button click - clears the chat display."""
        import dearpygui.dearpygui as dpg
        if not dpg.does_item_exist("chat_response_window"):
            return
        
        # Clear all messages from the display
        children = dpg.get_item_children("chat_response_window", slot=1)
        for child in children:
            try:
                dpg.delete_item(child)
            except Exception:
                pass
        
        # Show placeholder again
        dpg.add_text("Ask me anything about mixing, effects, or your session...", 
                   parent="chat_response_window", 
                   color=(150,150,150,255), 
                   tag="chat_placeholder")
        
        # Note: This only clears the display, not the history
    
    def _on_chat_clear_history(self, sender, app_data, user_data):
        """Handle Clear History button click - clears both display and chat history."""
        import dearpygui.dearpygui as dpg
        
        # Clear chat history from state
        if hasattr(self.state, 'chat_history'):
            self.state.chat_history = []
        
        # Clear the display (same as Clear button)
        if dpg.does_item_exist("chat_response_window"):
            children = dpg.get_item_children("chat_response_window", slot=1)
            for child in children:
                try:
                    dpg.delete_item(child)
                except Exception:
                    pass
            
            # Show placeholder again
            dpg.add_text("Ask me anything about mixing, effects, or your session...", 
                       parent="chat_response_window", 
                       color=(150,150,150,255), 
                       tag="chat_placeholder")
    
    def _send_chat_message(self, message: str):
        """Send a chat message to the LLM and display response."""
        if not hasattr(self, '_controller') or not self._controller:
            return
        
        # Add user message to chat history
        if hasattr(self.state, 'chat_history'):
            self.state.chat_history.append({"role": "user", "content": message})
            if len(self.state.chat_history) > 100:  # Limit history size
                self.state.chat_history = self.state.chat_history[-100:]
        
        # Display user message in chat window
        self._update_chat_display()
        
        # Send to LLM (will be handled by controller)
        if hasattr(self._controller, 'process_chat_message'):
            self._controller.process_chat_message(message)
        else:
            # Fallback: just show a placeholder response
            self._add_chat_message("assistant", "LLM integration coming soon...")
    
    def _add_chat_message(self, role: str, content: str):
        """Add a message to the chat display."""
        import dearpygui.dearpygui as dpg
        if not dpg.does_item_exist("chat_response_window"):
            return
        
        # Remove placeholder if it exists
        if dpg.does_item_exist("chat_placeholder"):
            dpg.delete_item("chat_placeholder")
        
        # Add message
        color = (200, 200, 255, 255) if role == "user" else (150, 255, 150, 255)
        prefix = "You: " if role == "user" else "Assistant: "
        dpg.add_text(f"{prefix}{content}", parent="chat_response_window", color=color, wrap=0)
        
        # Auto-scroll to bottom
        # Note: Dear PyGUI doesn't have built-in scrolling, but we can manage this with child window height
    
    def _update_chat_display(self):
        """Update the chat display with current chat history."""
        import dearpygui.dearpygui as dpg
        if not dpg.does_item_exist("chat_response_window"):
            return
        
        # Clear existing messages (including placeholder)
        children = dpg.get_item_children("chat_response_window", slot=1)
        for child in children:
            # Delete all children (we'll recreate what we need)
            try:
                dpg.delete_item(child)
            except Exception:
                pass
        
        # Add all messages from chat history
        chat_history = getattr(self.state, 'chat_history', [])
        if not chat_history:
            # Show placeholder if no messages
            dpg.add_text("Ask me anything about mixing, effects, or your session...", 
                       parent="chat_response_window", 
                       color=(150,150,150,255), 
                       tag="chat_placeholder")
        else:
            # Show last 20 messages
            for msg in chat_history[-20:]:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                self._add_chat_message(role, content)

