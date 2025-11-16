# main.py
"""
Main entrypoint for VoiceMIX 66.

- Initializes all core modules: GUI, parser, audio engine, app controller.
- Loads last session state if available.
- Starts the command listener loop.
- Handles errors gracefully and logs as needed.

See VoiceMIX66_INSTRUCTIONS.txt and module READMEs for architecture and requirements.
"""

from core.controller import AppController
from ui.main_window import VoiceMixGUI
from audio_engine.engine import AudioEngine
from voice_intent.parser import IntentParser
from voice_intent.router import CommandRouter
from voice_intent.stt import STTEngine
import threading
import keyboard

if __name__ == "__main__":
    print("[main.py] Starting VoiceMIX 66...")
    try:
        controller = AppController()
        print("[main.py] AppController initialized.")
        gui = VoiceMixGUI(controller.state)
        print("[main.py] VoiceMixGUI created.")
        gui.set_controller(controller)
        print("[main.py] Controller set in GUI.")
        
        audio_engine = AudioEngine(controller.state)
        print("[main.py] AudioEngine created.")
        parser = IntentParser()
        print("[main.py] IntentParser created.")
        router = CommandRouter(controller)
        print("[main.py] CommandRouter created.")
        stt_engine = STTEngine()
        print("[main.py] STTEngine created.")
        controller.set_modules(gui, audio_engine, parser)
        print("[main.py] Modules set in controller.")
        controller.stt_engine = stt_engine
        controller.parser = parser
        controller.router = router
        # Sync STT input device with audio engine's input device
        if audio_engine.input_device:
            stt_engine.set_input_device(audio_engine.input_device)
            print(f"[main.py] STT input device set to: {audio_engine.input_device}")
        print("[main.py] Modules created. Running GUI...")

        def command_loop():
            while True:
                user_input = input("\n🎙️ Voice Command (type to simulate): ")
                if user_input.lower() in ("exit", "quit"):
                    break
                intent = parser.parse(user_input)
                router.route(intent)
                print(f"[main.py] Parsed intent: {intent}")

        def ptt_listener():
            """Spacebar PTT listener - runs in background thread."""
            print("[main.py] Spacebar PTT listener active. Hold SPACEBAR to speak.")
            import time
            space_pressed = False
            
            def on_space_press(event):
                """Handle spacebar press."""
                nonlocal space_pressed
                # Check if any text input is focused - if so, don't trigger PTT
                try:
                    import dearpygui.dearpygui as dpg
                    # Check if chat input or any other input field is focused
                    if dpg.does_item_exist("chat_input") and dpg.is_item_focused("chat_input"):
                        # User is typing in chat - don't trigger PTT
                        return
                    # Could add more input field checks here if needed
                except Exception:
                    pass  # If GUI not ready, continue with PTT
                
                if event.event_type == keyboard.KEY_DOWN and event.name == 'space' and not space_pressed:
                    space_pressed = True
                    print("[PTT] Spacebar pressed. Recording...")
                    gui_ptt_feedback(True)
                    if controller.stt_engine:
                        try:
                            controller.start_ptt()
                        except Exception as e:
                            print(f"[PTT] Error starting: {e}")
            
            def on_space_release(event):
                """Handle spacebar release."""
                nonlocal space_pressed
                # Check if any text input is focused - if so, don't trigger PTT
                try:
                    import dearpygui.dearpygui as dpg
                    # Check if chat input or any other input field is focused
                    if dpg.does_item_exist("chat_input") and dpg.is_item_focused("chat_input"):
                        # User is typing in chat - don't trigger PTT
                        if space_pressed:
                            space_pressed = False  # Reset state
                        return
                except Exception:
                    pass  # If GUI not ready, continue with PTT
                
                if event.event_type == keyboard.KEY_UP and event.name == 'space' and space_pressed:
                    space_pressed = False
                    print("[PTT] Spacebar released. Transcribing...")
                    gui_ptt_feedback(False)
                    if controller.stt_engine:
                        try:
                            controller.stop_ptt()
                        except Exception as e:
                            print(f"[PTT] Error stopping: {e}")
            
            # Hook spacebar press and release
            keyboard.on_press_key('space', on_space_press)
            keyboard.on_release_key('space', on_space_release)
            
            # Keep thread alive
            try:
                while True:
                    time.sleep(0.1)
            except KeyboardInterrupt:
                pass
            except Exception as e:
                print(f"[PTT] Listener error: {e}")
                import traceback
                traceback.print_exc()

        def gui_ptt_feedback(active):
            import dearpygui.dearpygui as dpg
            if dpg.does_item_exist("ptt_btn"):
                dpg.configure_item("ptt_btn", enabled=not active)
                dpg.set_item_label("ptt_btn", ("■ Listening..." if active else "■ Hold to Speak"))

        # Start spacebar PTT listener BEFORE GUI runs (so it works while GUI is active)
        print("[main.py] Starting spacebar PTT listener...")
        ptt_thread = threading.Thread(target=ptt_listener, daemon=True)
        ptt_thread.start()
        print("[main.py] Spacebar PTT listener started.")
        
        print("[main.py] About to call gui.run()...")
        gui.run()
        print("[main.py] gui.run() has returned (GUI closed or crashed)")
        
        # Command loop for testing (optional)
        # threading.Thread(target=command_loop, daemon=True).start()
    except Exception as e:
        print(f"[main.py] Exception occurred: {e}")
        import traceback
        traceback.print_exc()
