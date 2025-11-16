"""
stt.py

Speech-to-text engine integration for VoiceMIX 66.
- Uses OpenAI Whisper for local STT.
- Provides a blocking and streaming API for voice command recognition.
- Designed to be triggered by PTT (Push-To-Talk) or spacebar events.
"""

import whisper
import sounddevice as sd
import numpy as np
import queue
import threading

class STTEngine:
    def __init__(self, model_name="base", input_device=None):
        self.model = None
        self.model_name = model_name
        self.model_loading = False
        self.model_loaded = False
        self.model_error = None
        self.samplerate = 16000
        self.channels = 1
        self._audio_q = queue.Queue()
        self._recording = False
        self._thread = None
        self._transcribe_thread = None
        self._result = None
        self._stream = None
        self._lock = threading.Lock()
        self.input_device = input_device  # Can be device name or index
        self._input_device_id = None  # Resolved device ID
        
        # Load model in background thread to avoid blocking startup
        self._load_model_async()
    
    def _load_model_async(self):
        """Load Whisper model in background thread."""
        def load_model():
            try:
                self.model_loading = True
                from core.logging_utils import log_info, log_error
                log_info(f"Loading Whisper model '{self.model_name}'...")
                self.model = whisper.load_model(self.model_name)
                self.model_loaded = True
                self.model_loading = False
                log_info(f"Whisper model '{self.model_name}' loaded successfully.")
            except Exception as e:
                self.model_error = str(e)
                self.model_loading = False
                from core.logging_utils import log_error
                log_error(f"Failed to load Whisper model '{self.model_name}': {e}")
                log_error("STT features will be disabled. Install Whisper: pip install openai-whisper")
        
        threading.Thread(target=load_model, daemon=True).start()
    
    def _ensure_model_loaded(self):
        """Ensure model is loaded before use. Returns True if ready, False otherwise."""
        if self.model_loaded and self.model:
            return True
        if self.model_error:
            return False
        # Wait a bit for model to load (non-blocking check)
        import time
        for _ in range(50):  # Wait up to 5 seconds
            if self.model_loaded:
                return True
            if self.model_error:
                return False
            time.sleep(0.1)
        return self.model_loaded
    
    def set_input_device(self, device_name_or_id):
        """Set input device by name or ID. Returns True if successful."""
        self.input_device = device_name_or_id
        self._input_device_id = None  # Will be resolved when starting stream
        return True
    
    def _resolve_input_device(self):
        """Resolve input device name to device ID."""
        if self._input_device_id is not None:
            return self._input_device_id
        
        if self.input_device is None:
            return None  # Use default device
        
        try:
            devices = sd.query_devices()
            # Try to find by name
            for i, d in enumerate(devices):
                if isinstance(d, dict) and d.get('name') == self.input_device:
                    self._input_device_id = i
                    return i
            # Try to find by partial name match
            for i, d in enumerate(devices):
                if isinstance(d, dict) and self.input_device.lower() in d.get('name', '').lower():
                    self._input_device_id = i
                    return i
        except Exception:
            pass
        
        return None  # Use default device

    def _callback(self, indata, frames, time, status):
        if self._recording:
            try:
                self._audio_q.put(indata.copy(), block=False)
            except queue.Full:
                # Drop oldest chunk if queue is full
                try:
                    self._audio_q.get_nowait()
                    self._audio_q.put(indata.copy(), block=False)
                except queue.Empty:
                    pass

    def start_recording(self):
        """Start recording audio. Non-blocking."""
        with self._lock:
            if self._recording:
                return  # Already recording
            
            # Check if model is ready
            if not self._ensure_model_loaded():
                if self.model_error:
                    raise RuntimeError(f"Whisper model not available: {self.model_error}")
                else:
                    raise RuntimeError("Whisper model still loading. Please wait a moment.")
            
            # Check if input device is available
            device_id = self._resolve_input_device()
            
            self._audio_q.queue.clear()
            self._recording = True
            self._result = None
            
            # Start input stream
            try:
                stream_kwargs = {
                    "samplerate": self.samplerate,
                    "channels": self.channels,
                    "callback": self._callback,
                    "blocksize": 1024
                }
                # Only specify device if one is set
                if device_id is not None:
                    stream_kwargs["device"] = device_id
                
                self._stream = sd.InputStream(**stream_kwargs)
                self._stream.start()
            except sd.PortAudioError as e:
                self._recording = False
                raise RuntimeError(f"Failed to start recording: {e}. Please check input device selection.")
            except Exception as e:
                self._recording = False
                raise RuntimeError(f"Failed to start recording: {e}")

    def stop_recording(self):
        """Stop recording and return immediately. Transcription happens in background."""
        with self._lock:
            if not self._recording:
                return None
            
            self._recording = False
            
            # Stop input stream
            if self._stream:
                try:
                    self._stream.stop()
                    self._stream.close()
                except Exception:
                    pass
                finally:
                    self._stream = None
            
            # Collect recorded audio
            audio = []
            while not self._audio_q.empty():
                try:
                    chunk = self._audio_q.get_nowait()
                    audio.append(chunk)
                except queue.Empty:
                    break
            
            # Start transcription in background thread (non-blocking)
            if audio:
                audio_np = np.concatenate(audio, axis=0)
                audio_np = audio_np.flatten()
                
                # Start transcription thread
                self._transcribe_thread = threading.Thread(
                    target=self._transcribe_audio,
                    args=(audio_np,),
                    daemon=True
                )
                self._transcribe_thread.start()
            
            return None  # Return immediately, result available via get_result()

    def _transcribe_audio(self, audio_np):
        """Transcribe audio in background thread."""
        try:
            if not self._ensure_model_loaded():
                from core.logging_utils import log_error
                log_error("Cannot transcribe: Whisper model not loaded")
                self._result = None
                return
            
            if len(audio_np) > 0:
                self._result = self.model.transcribe(audio_np, language="en", fp16=False)["text"]
            else:
                self._result = ""
        except Exception as e:
            from core.logging_utils import log_error
            log_error(f"Transcription error: {e}")
            self._result = None

    def get_result(self, timeout=None):
        """Get transcription result. Returns None if not ready yet."""
        if self._transcribe_thread:
            self._transcribe_thread.join(timeout=timeout)
        return self._result

    def is_recording(self):
        """Check if currently recording."""
        return self._recording

    def has_result(self):
        """Check if transcription result is available."""
        if self._transcribe_thread:
            return not self._transcribe_thread.is_alive()
        return False

    def transcribe(self, max_seconds=10):
        """Blocking: record from mic and return recognized text."""
        self.start_recording()
        threading.Timer(max_seconds, self.stop_recording).start()
        # Wait for transcription to complete
        return self.get_result(timeout=max_seconds + 5)  # Extra timeout for transcription

