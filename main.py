# main.py
"""
Main entrypoint for VoiceMIX 66.

- Initializes all core modules: GUI, parser, audio engine, app controller.
- Loads last session state if available.
- Starts the command listener loop.
- Handles errors gracefully and logs as needed.

See VoiceMIX66_INSTRUCTIONS.txt and module READMEs for architecture and requirements.
"""

from core.app_controller import AppController
from dpy_gui.gui_main import VoiceMixGUI
from audio.audio_engine import AudioEngine
from parser.intent_parser import IntentParser
from parser.command_router import CommandRouter
from audio.stt_engine import STTEngine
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
            print("[main.py] PTT listener active. Hold SPACEBAR to speak.")
            while True:
                keyboard.wait('space')
                print("[PTT] Spacebar pressed. Recording...")
                gui_ptt_feedback(True)
                stt_engine.start_recording()
                keyboard.wait('space', suppress=False, trigger_on_release=True)
                print("[PTT] Spacebar released. Transcribing...")
                gui_ptt_feedback(False)
                text = stt_engine.stop_recording()
                print(f"[PTT] Recognized: {text}")
                if text and isinstance(text, str) and text.strip():
                    intent = parser.parse(text.strip())
                    router.route(intent)

        def gui_ptt_feedback(active):
            import dearpygui.dearpygui as dpg
            if dpg.does_item_exist("ptt_btn"):
                dpg.configure_item("ptt_btn", enabled=not active)
                dpg.set_item_label("ptt_btn", ("■ Listening..." if active else "■ Hold to Speak"))

        print("[main.py] About to call gui.run()...")
        gui.run()
        print("[main.py] gui.run() has returned (GUI closed or crashed)")
        # Start command loop and PTT listener in background threads AFTER GUI closes (for test)
        print("[main.py] Starting background threads after GUI run (test)")
        threading.Thread(target=command_loop, daemon=True).start()
        threading.Thread(target=ptt_listener, daemon=True).start()
        print("[main.py] Background threads started.")
    except Exception as e:
        print(f"[main.py] Exception occurred: {e}")
        import traceback
        traceback.print_exc()
