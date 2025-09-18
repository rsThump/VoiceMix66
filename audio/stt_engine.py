"""
stt_engine.py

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
    def __init__(self, model_name="base"):
        self.model = whisper.load_model(model_name)
        self.samplerate = 16000
        self.channels = 1
        self._audio_q = queue.Queue()
        self._recording = False
        self._thread = None
        self._result = None

    def _callback(self, indata, frames, time, status):
        if self._recording:
            self._audio_q.put(indata.copy())

    def start_recording(self):
        self._audio_q.queue.clear()
        self._recording = True
        self._result = None
        self._thread = threading.Thread(target=self._record_and_transcribe, daemon=True)
        self._thread.start()

    def stop_recording(self):
        self._recording = False
        if self._thread:
            self._thread.join()
        return self._result

    def _record_and_transcribe(self):
        duration = 10  # Max seconds to record
        with sd.InputStream(samplerate=self.samplerate, channels=self.channels, callback=self._callback):
            audio = []
            for _ in range(int(self.samplerate * duration / 1024)):
                if not self._recording:
                    break
                try:
                    chunk = self._audio_q.get(timeout=0.5)
                    audio.append(chunk)
                except queue.Empty:
                    continue
            audio_np = np.concatenate(audio, axis=0) if audio else np.zeros((1, self.channels), dtype=np.float32)
            audio_np = audio_np.flatten()
            self._result = self.model.transcribe(audio_np, language="en", fp16=False)["text"]

    def transcribe(self, max_seconds=10):
        """Blocking: record from mic and return recognized text."""
        self.start_recording()
        threading.Timer(max_seconds, self.stop_recording).start()
        if self._thread:
            self._thread.join()
        return self._result
