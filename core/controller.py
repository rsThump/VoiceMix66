"""
controller.py

AppController for VoiceMIX 66.
- Orchestrates updates between parser, audio engine, and GUI.
- All state changes are driven by parsed voice commands.
- Handles session persistence.
"""

from .state import AppState
from .logging_utils import log_info, log_error, log_warning

class AppController:
    """
    Main application controller for VoiceMIX 66.
    - Holds AppState
    - Updates state in response to parsed commands
    - Notifies GUI and audio engine of changes
    - Handles session persistence
    """
    def __init__(self):
        self.state = AppState.load()
        # Placeholders for module references
        self.gui = None
        self.audio_engine = None
        self.parser = None
        self.router = None
        self.stt_engine = None
        self._session_loaded = False

    def set_modules(self, gui, audio_engine, parser):
        print("[controller.py] set_modules: start")
        self.gui = gui
        print("[controller.py] set_modules: gui set")
        self.audio_engine = audio_engine
        print("[controller.py] set_modules: audio_engine set")
        self.parser = parser
        print("[controller.py] set_modules: parser set")
        # Register callback for state updates
        try:
            if hasattr(self.gui, "set_state_update_callback"):
                print("[controller.py] set_modules: setting gui state update callback")
                self.gui.set_state_update_callback(self.on_state_update)
            if hasattr(self.audio_engine, "set_state_update_callback"):
                print("[controller.py] set_modules: setting audio_engine state update callback")
                self.audio_engine.set_state_update_callback(self.on_state_update)
            # Show session loaded feedback (only after GUI is fully initialized)
            if not self._session_loaded:
                self._session_loaded = True
                # Don't try to set GUI values during initialization - will be shown later
                print("[controller.py] set_modules: Session loaded (GUI feedback deferred until ready)")
                # Load tracks from session state into audio engine
                if self.audio_engine:
                    print("[controller.py] set_modules: Loading tracks from session state...")
                    self.audio_engine.update_from_state()
                    print("[controller.py] set_modules: Tracks loaded from session state")
        except Exception as e:
            print(f"[controller.py] set_modules: Exception occurred: {e}")
            import traceback
            traceback.print_exc()
        print("[controller.py] set_modules: end")

    def on_state_update(self):
        """Called when AppState changes; triggers GUI and audio updates, and auto-saves session."""
        try:
            if self.gui:
                self.gui.update()
            if self.audio_engine:
                self.audio_engine.update_from_state()
            self.save_session()
            # Show save feedback
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", "Session auto-saved.")
                except Exception:
                    pass
        except Exception as e:
            log_error(f"on_state_update error: {e}")
            print(f"[ERROR] on_state_update: {e}")
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error: {e}")
                except Exception:
                    pass

    def handle_command(self, command: str):
        """Process a parsed voice command and update state accordingly."""
        try:
            self.state.command_history.append(command)
            self.state.processing_history.append(f"Processing: {command}")
            response = f"Intent: {command}"
            self.state.response_history.append(response)
            self.on_state_update()
        except Exception as e:
            log_error(f"handle_command error: {e}")
            print(f"[ERROR] handle_command: {e}")
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error: {e}")
                except Exception:
                    pass

    def save_session(self):
        self.state.save()
        log_info("Session state saved.")

    def load_session(self):
        self.state = AppState.load()
        log_info("Session state loaded.")

    def start_ptt(self):
        """Start PTT recording (called on mouse down or spacebar press)."""
        try:
            # Check if chat input is focused - if so, route to chat instead of command parser
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    if dpg.does_item_exist("chat_input") and dpg.is_item_focused("chat_input"):
                        # Chat input is focused - this will be handled by chat input's callback
                        # Just start recording and let the chat input handle it
                        log_info("PTT triggered while chat input focused - will route to chat")
                        # We'll handle this in stop_ptt by checking focus again
                except Exception:
                    pass
            
            if not self.stt_engine:
                if self.gui:
                    try:
                        import dearpygui.dearpygui as dpg
                        dpg.set_value("llm_status", "STT engine not available")
                    except Exception:
                        pass
                return
            
            # Failsafe: Check if STT model is ready
            if self.stt_engine:
                if self.stt_engine.model_error:
                    # Model failed to load
                    if self.gui:
                        try:
                            import dearpygui.dearpygui as dpg
                            dpg.set_value("llm_status", f"STT unavailable: {self.stt_engine.model_error}")
                            if dpg.does_item_exist("ptt_btn"):
                                dpg.set_item_label("ptt_btn", "■ STT Error")
                        except Exception:
                            pass
                    log_warning(f"PTT attempted but STT model failed: {self.stt_engine.model_error}")
                    return
                elif not self.stt_engine.model_loaded:
                    # Model still loading
                    if self.gui:
                        try:
                            import dearpygui.dearpygui as dpg
                            dpg.set_value("llm_status", "STT model loading... Please wait.")
                            if dpg.does_item_exist("ptt_btn"):
                                dpg.set_item_label("ptt_btn", "■ Loading...")
                        except Exception:
                            pass
                    log_warning("PTT attempted but STT model still loading")
                    return
            
            # Failsafe: Check if input device is set
            if self.audio_engine and self.audio_engine.input_device:
                # Update STT engine to use selected input device
                self.stt_engine.set_input_device(self.audio_engine.input_device)
            elif self.audio_engine and not self.audio_engine.input_device:
                # No input device selected - show warning
                if self.gui:
                    try:
                        import dearpygui.dearpygui as dpg
                        dpg.set_value("llm_status", "No input device selected. Please select microphone first.")
                        if dpg.does_item_exist("ptt_btn"):
                            dpg.set_item_label("ptt_btn", "■ Select Mic First")
                    except Exception:
                        pass
                log_warning("PTT attempted but no input device selected")
                return
            
            # Start recording
            self.stt_engine.start_recording()
            # Update GUI feedback
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    if dpg.does_item_exist("ptt_btn"):
                        dpg.configure_item("ptt_btn", enabled=False)
                        dpg.set_item_label("ptt_btn", "■ Listening...")
                    dpg.set_value("llm_status", "Recording...")
                except Exception:
                    pass
        except RuntimeError as e:
            # Device-related error
            log_error(f"start_ptt error: {e}")
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    error_msg = str(e)
                    if "input device" in error_msg.lower():
                        dpg.set_value("llm_status", "Input device error. Please check device selection.")
                    else:
                        dpg.set_value("llm_status", f"Error: {e}")
                    if dpg.does_item_exist("ptt_btn"):
                        dpg.configure_item("ptt_btn", enabled=True)
                        dpg.set_item_label("ptt_btn", "■ Hold to Speak")
                except Exception:
                    pass
        except Exception as e:
            log_error(f"start_ptt error: {e}")
            print(f"[ERROR] start_ptt: {e}")
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error: {e}")
                    if dpg.does_item_exist("ptt_btn"):
                        dpg.configure_item("ptt_btn", enabled=True)
                        dpg.set_item_label("ptt_btn", "■ Hold to Speak")
                except Exception:
                    pass

    def stop_ptt(self):
        """Stop PTT recording and process command (called on mouse up or spacebar release)."""
        try:
            # Check if chat input is focused - if so, route transcribed text to chat instead of command parser
            chat_input_focused = False
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    if dpg.does_item_exist("chat_input") and dpg.is_item_focused("chat_input"):
                        chat_input_focused = True
                        log_info("PTT released while chat input focused - routing to chat advisor")
                except Exception:
                    pass
            
            if self.stt_engine and self.stt_engine.is_recording():
                self.stt_engine.stop_recording()
                # Update GUI feedback immediately
                if self.gui:
                    try:
                        import dearpygui.dearpygui as dpg
                        if dpg.does_item_exist("ptt_btn"):
                            dpg.configure_item("ptt_btn", enabled=True)
                            dpg.set_item_label("ptt_btn", "■ Hold to Speak")
                        dpg.set_value("llm_status", "Transcribing...")
                    except Exception:
                        pass
                
                # Wait for transcription and process in background
                def process_result():
                    import time
                    from core.logging_utils import log_info, log_error
                    
                    print("[PTT] Background thread: Waiting for transcription...")
                    # Wait for transcription (with timeout)
                    text = None
                    max_wait = 50  # 5 seconds max
                    for i in range(max_wait):
                        if self.stt_engine.has_result():
                            text = self.stt_engine.get_result()
                            print(f"[PTT] Background thread: Got transcription result: '{text}'")
                            break
                        time.sleep(0.1)
                    
                    # Final attempt with timeout
                    if not text:
                        print("[PTT] Background thread: No result yet, trying final timeout...")
                        text = self.stt_engine.get_result(timeout=2.0)
                        print(f"[PTT] Background thread: Final result: '{text}'")
                    
                    # Always clear the "Transcribing..." status, even if we got no result
                    if self.gui:
                        try:
                            import dearpygui.dearpygui as dpg
                            if dpg.does_item_exist("ptt_btn"):
                                dpg.configure_item("ptt_btn", enabled=True)
                                dpg.set_item_label("ptt_btn", "■ Hold to Speak")
                        except Exception:
                            pass
                    
                    # If chat input was focused, route to chat advisor instead of command parser
                    if chat_input_focused and text and isinstance(text, str) and text.strip():
                        log_info(f"Routing transcribed text to chat advisor: {text.strip()}")
                        # Send directly to chat advisor (bypasses command parser)
                        if hasattr(self, 'process_chat_message'):
                            self.process_chat_message(text.strip())
                        # Also update chat input field
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("chat_input", text.strip())
                            except Exception:
                                pass
                        return
                    
                    # Otherwise, process as normal voice command
                    if text and isinstance(text, str) and text.strip() and self.parser and self.router:
                        command_text = text.strip()
                        print(f"[PTT] Background thread: Parsing command: '{command_text}'")
                        
                        # Add user command to command_history (User Commands box - blue)
                        if hasattr(self.state, 'command_history'):
                            self.state.command_history.append(command_text)
                            # Limit history size
                            if len(self.state.command_history) > 50:
                                self.state.command_history = self.state.command_history[-50:]
                        
                        # Parse the command
                        intent = self.parser.parse(command_text)
                        print(f"[PTT] Background thread: Parsed intent: {intent}")
                        log_info(f"PTT: Parsed '{command_text}' -> {intent}")
                        
                        # Add parsing step to processing_history (Processing box - yellow)
                        if hasattr(self.state, 'processing_history'):
                            self.state.processing_history.append(f"Parsed: {intent}")
                            # Limit history size
                            if len(self.state.processing_history) > 50:
                                self.state.processing_history = self.state.processing_history[-50:]
                        
                        print(f"[PTT] Background thread: Routing intent...")
                        print(f"[PTT] Background thread: router={self.router}, router type={type(self.router)}")
                        try:
                            self.router.route(intent)
                            print(f"[PTT] Background thread: Routing completed successfully")
                            
                            # Add response to response_history (LLM Responses box - green)
                            if hasattr(self.state, 'response_history'):
                                action = intent.get("action", "unknown")
                                track = intent.get("track")
                                value = intent.get("value")
                                response_text = f"Action: {action}"
                                if track:
                                    response_text += f", Track: {track}"
                                if value is not None:
                                    response_text += f", Value: {value}"
                                self.state.response_history.append(response_text)
                                # Limit history size
                                if len(self.state.response_history) > 50:
                                    self.state.response_history = self.state.response_history[-50:]
                        except Exception as e:
                            print(f"[PTT] Background thread: ERROR during routing: {e}")
                            import traceback
                            traceback.print_exc()
                            log_error(f"Error routing intent: {e}")
                            # Add error to response_history
                            if hasattr(self.state, 'response_history'):
                                self.state.response_history.append(f"Error: {str(e)}")
                                if len(self.state.response_history) > 50:
                                    self.state.response_history = self.state.response_history[-50:]
                        
                        # Update GUI to refresh history boxes
                        if self.gui:
                            try:
                                self.gui.update_history_boxes()
                            except Exception:
                                pass
                    elif text:
                        # Got text but couldn't parse or route
                        print(f"[PTT] Background thread: Got text but missing parser/router - text='{text}', parser={self.parser}, router={self.router}")
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", f"No command recognized: '{text.strip()}'")
                            except Exception:
                                pass
                    else:
                        # No text received - clear status
                        print(f"[PTT] Background thread: No text received from transcription")
                        if self.gui:
                            try:
                                import dearpygui.dearpygui as dpg
                                dpg.set_value("llm_status", "Ready")
                            except Exception:
                                pass
                
                # Process in background thread
                import threading
                threading.Thread(target=process_result, daemon=True).start()
            else:
                # Not recording, but ensure button is enabled
                if self.gui:
                    try:
                        import dearpygui.dearpygui as dpg
                        if dpg.does_item_exist("ptt_btn"):
                            dpg.configure_item("ptt_btn", enabled=True)
                            dpg.set_item_label("ptt_btn", "■ Hold to Speak")
                        dpg.set_value("llm_status", "Ready")
                    except Exception:
                        pass
        except Exception as e:
            log_error(f"stop_ptt error: {e}")
            print(f"[ERROR] stop_ptt: {e}")
            import traceback
            traceback.print_exc()
            # Always reset button state on error
            if self.gui:
                try:
                    import dearpygui.dearpygui as dpg
                    dpg.set_value("llm_status", f"Error: {e}")
                    if dpg.does_item_exist("ptt_btn"):
                        dpg.configure_item("ptt_btn", enabled=True)
                        dpg.set_item_label("ptt_btn", "■ Hold to Speak")
                except Exception:
                    pass

    def trigger_ptt(self):
        """Legacy method - now calls start_ptt for backward compatibility."""
        self.start_ptt()
    
    def process_chat_message(self, message: str):
        """Process a chat message and get LLM response."""
        import threading
        
        def chat_thread():
            try:
                # Get LLM response
                response = self._get_llm_response(message)
                
                # Add assistant response to chat history
                if hasattr(self.state, 'chat_history'):
                    self.state.chat_history.append({"role": "assistant", "content": response})
                    if len(self.state.chat_history) > 100:
                        self.state.chat_history = self.state.chat_history[-100:]
                
                # Update GUI chat display
                if self.gui and hasattr(self.gui, '_update_chat_display'):
                    self.gui._update_chat_display()
                
                log_info(f"Chat response generated: {response[:50]}...")
            except Exception as e:
                log_error(f"Error processing chat message: {e}")
                error_msg = f"Error: {e}"
                if hasattr(self.state, 'chat_history'):
                    self.state.chat_history.append({"role": "assistant", "content": error_msg})
                if self.gui and hasattr(self.gui, '_update_chat_display'):
                    self.gui._update_chat_display()
        
        # Run in background thread to avoid blocking
        thread = threading.Thread(target=chat_thread, daemon=True)
        thread.start()
    
    def _get_llm_response(self, user_message: str) -> str:
        """Get LLM response using Ollama."""
        try:
            import ollama
            client = ollama.Client()
            
            # Build context from chat history
            messages = []
            
            # Build accurate system prompt with actual app features
            if self.audio_engine and hasattr(self.audio_engine, 'fx_processor'):
                # Get actual available effects and their parameters
                fx_processor = self.audio_engine.fx_processor
                available_effects = fx_processor.get_available_effects()
                
                effects_info = []
                for effect_key, effect_info in available_effects.items():
                    effect_name = effect_info.get("name", effect_key.capitalize())
                    description = effect_info.get("description", "")
                    param_info = fx_processor.get_effect_param_info(effect_key)
                    
                    params_list = []
                    for param_name, param_details in param_info.items():
                        param_desc = param_details.get("description", "")
                        param_range = param_details.get("range", "")
                        param_default = param_details.get("default", "")
                        params_list.append(f"  - {param_name}: {param_desc} (Range: {param_range}, Default: {param_default})")
                    
                    params_str = "\n".join(params_list) if params_list else "  - No parameters"
                    effects_info.append(f"- {effect_name}: {description}\n{params_str}")
                
                effects_section = "\n".join(effects_info)
                
                system_prompt = f"""You are a helpful audio mixing advisor for VoiceMIX 66, a 1960s-authentic mixing console.

IMPORTANT: Only provide information about features that actually exist in this app. Do not mention features that don't exist.

AVAILABLE FEATURES:
- 4 audio tracks (Track 1-4)
- Per-track controls: Volume (dB), Pan (-1.0 to 1.0), Mute, Solo
- Master volume control
- Transport controls: Play, Pause, Stop, Seek
- Voice-controlled mixing (primary control method)
- Session persistence (auto-saves)

AVAILABLE EFFECTS (1960s-authentic only - NO chorus, delay, echo, flanger, phaser, tremolo, or vibrato):
{effects_section}

VOICE COMMANDS:
- Transport: "play", "pause", "stop", "seek to [time]"
- Track control: "mute track 1", "solo track 2", "set track 1 volume to 6dB", "pan track 1 left"
- Effects: "add reverb to track 1", "remove compressor from track 2", "set reverb room size to 0.7 on track 1"
- Master: "set master volume to -3dB"
- Info: "what effects are available", "show reverb parameters"

You can help users with:
- Understanding the available effects and their parameters (use the list above)
- Mixing techniques and best practices
- Troubleshooting audio issues
- Explaining how to use voice commands
- General questions about their session

Be concise, helpful, and technical when appropriate. Only mention features that actually exist in VoiceMIX 66."""
            else:
                # Fallback if FX processor not available
                system_prompt = """You are a helpful audio mixing advisor for VoiceMIX 66, a 1960s-authentic mixing console.
You can help users with:
- Understanding effects and their parameters
- Mixing techniques and best practices
- Troubleshooting audio issues
- Explaining how to use voice commands
- General questions about their session

Be concise, helpful, and technical when appropriate."""
            messages.append({"role": "system", "content": system_prompt})
            
            # Add chat history (last 10 messages for context)
            chat_history = getattr(self.state, 'chat_history', [])
            for msg in chat_history[-10:]:
                messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
            
            # Add current user message
            messages.append({"role": "user", "content": user_message})
            
            # Get model name from state
            model_name = getattr(self.state, 'selected_model', 'qwen3:8b')
            
            # Call Ollama
            response = client.chat(model=model_name, messages=messages)
            
            # Extract response content - Ollama returns an object with message attribute
            if hasattr(response, 'message') and hasattr(response.message, 'content'):
                return response.message.content
            elif isinstance(response, dict):
                # Fallback: try dict access
                if 'message' in response:
                    msg = response['message']
                    if isinstance(msg, dict) and 'content' in msg:
                        return msg['content']
                    elif hasattr(msg, 'content'):
                        return msg.content
            elif isinstance(response, str):
                return response
            
            # If we get here, response format is unexpected
            log_error(f"Unexpected Ollama response format: {type(response)}, {response}")
            return f"I received an unexpected response format. Response type: {type(response)}"
                
        except ImportError:
            return "Ollama not installed. Install with: pip install ollama"
        except Exception as e:
            log_error(f"LLM error: {e}")
            return f"I encountered an error: {e}. Please check your Ollama installation and model availability."


