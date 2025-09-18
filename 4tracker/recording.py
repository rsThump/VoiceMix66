"""
4Tracker - Recording Module
Handles audio recording functionality
"""
import os
import time
import wave
import threading
import tempfile
import datetime
import pyaudio
import numpy as np
from pydub import AudioSegment
from tkinter import filedialog, messagebox
from utils.file_utils import create_temp_recording_file, save_audio_file
from ui.track_ui import add_normalize_button

class RecordingManager:
    def __init__(self, player):
        """Initialize the recording manager"""
        self.player = player
        
        # Recording state
        self.recording = False
        self.recording_tracks = []
        self.record_thread = None
        self.record_buffers = {}
        self.record_start_time = 0
        self.record_temp_files = {}
        self.input_streams = {}
    
    def start_recording(self, track_indices):
        """Start recording on specified tracks"""
        try:
            # Update UI
            self.player.transport_controls.record_button.config(text="Stop", bg="#ff0000")
            
            # Set recording state
            self.recording = True
            self.recording_tracks = track_indices
            self.record_buffers = {i: [] for i in track_indices}
            self.record_temp_files = {}
            
            # Create timestamp for file naming
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Set up recording for each enabled track
            self.input_streams = {}
            
            for track_index in track_indices:
                # Create a temporary file for saving the recording
                self.record_temp_files[track_index] = create_temp_recording_file(track_index)
                
                # Update track status
                self.player.tracks[track_index]['file_label'].config(text="Recording in progress...")
                
                # Get the selected input device index and sample rate
                input_device_index = self.player.tracks[track_index].get('input_device_index', None)
                input_sample_rate = self.player.tracks[track_index].get('input_sample_rate', 
                                                                      self.player.audio_engine.sample_rate)
                
                # Store the sample rate used for this recording
                self.player.tracks[track_index]['recording_sample_rate'] = input_sample_rate
                
                print(f"Starting recording on track {track_index+1} with device index {input_device_index}, " +
                      f"sample rate: {input_sample_rate} Hz")
                
                # Open a stream for recording
                self.input_streams[track_index] = self.player.audio_engine.p.open(
                    format=pyaudio.paInt16,
                    channels=2,
                    rate=input_sample_rate,
                    input=True,
                    input_device_index=input_device_index,
                    frames_per_buffer=self.player.audio_engine.chunk_size,
                    stream_callback=lambda in_data, frame_count, time_info, status, t=track_index:
                                    self.record_callback(in_data, frame_count, time_info, status, t)
                )
            
            # Start recording thread
            self.record_thread = threading.Thread(target=self.recording_thread, daemon=True)
            self.record_thread.start()
            
            # Store the start time of the recording
            self.record_start_time = time.time()
            
        except Exception as e:
            tracks_str = ", ".join([str(t+1) for t in track_indices])
            messagebox.showerror("Recording Error",
                               f"Failed to start recording on track(s) {tracks_str}: {str(e)}\n\n" +
                               "Try selecting different input devices.")
            
            # Reset UI and recording state
            self.player.transport_controls.record_button.config(text="Rec Arm", bg="#ff8080")
            
            for track_index in track_indices:
                self.player.tracks[track_index]['file_label'].config(text="Recording failed to start")
            
            self.recording = False
            self.recording_tracks = []
            self.record_buffers = {}
            
            # Close any streams that were opened
            for track_index, stream in self.input_streams.items():
                try:
                    stream.close()
                except:
                    pass
            self.input_streams = {}
    
    def stop_recording(self):
        """Stop the current recording process"""
        if not self.recording:
            return
        
        # Update UI
        self.player.transport_controls.record_button.config(text="Rec Arm", bg="#ff8080")
        
        # Stop recording
        self.recording = False
        
        # Wait for recording thread to finish processing
        if self.record_thread:
            self.record_thread.join(0.5)
    
    def record_callback(self, in_data, frame_count, time_info, status, track_index):
        """PyAudio callback for recording audio data"""
        if self.recording and track_index in self.recording_tracks:
            # Store the audio data in the buffer for this track
            self.record_buffers[track_index].append(in_data)
            return (in_data, pyaudio.paContinue)
        else:
            return (in_data, pyaudio.paComplete)
    
    def recording_thread(self):
        """Thread function to manage recording"""
        try:
            # Start all input streams
            for track_index, stream in self.input_streams.items():
                stream.start_stream()
            
            # Keep thread alive while recording
            while self.recording and any(stream.is_active() for stream in self.input_streams.values()):
                time.sleep(0.1)
                
                # Update the file labels with recording duration
                current_time = time.time()
                duration = current_time - self.record_start_time
                minutes = int(duration / 60)
                seconds = int(duration % 60)
                
                # Update UI for each recording track
                for track_index in self.recording_tracks:
                    if track_index < len(self.player.tracks):
                        self.player.tracks[track_index]['file_label'].config(
                            text=f"Recording: {minutes:02d}:{seconds:02d}"
                        )
            
            # Clean up streams
            for track_index, stream in self.input_streams.items():
                try:
                    if stream.is_active():
                        stream.stop_stream()
                    stream.close()
                except Exception as e:
                    print(f"Error closing input stream for track {track_index+1}: {e}")
            
            # Process recordings if we have data
            for track_index in self.recording_tracks:
                if track_index in self.record_buffers and self.record_buffers[track_index]:
                    self.process_recording(track_index)
            
            # Reset recording state
            self.input_streams = {}
            
        except Exception as e:
            print(f"Error in recording thread: {e}")
            # Update UI with error
            for track_index in self.recording_tracks:
                if track_index < len(self.player.tracks):
                    self.player.tracks[track_index]['file_label'].config(
                        text=f"Recording error: {str(e)}"
                    )
            
            # Cleanup on error
            for track_index, stream in self.input_streams.items():
                try:
                    stream.close()
                except:
                    pass
            self.input_streams = {}
            
            self.recording = False
    
    def process_recording(self, track_index):
        """Process and save the recorded audio data for a track"""
        try:
            # Get the temp file path for this track
            record_temp_file = self.record_temp_files.get(track_index)
            if not record_temp_file:
                raise ValueError(f"No temporary file found for track {track_index+1}")
            
            # Get the buffer for this track
            record_buffer = self.record_buffers.get(track_index, [])
            if not record_buffer:
                raise ValueError(f"No recording data found for track {track_index+1}")
            
            # Get the sample rate used for this recording
            recording_sample_rate = self.player.tracks[track_index].get(
                'recording_sample_rate', self.player.audio_engine.sample_rate)
            
            # Write raw PCM data to a WAV file
            with wave.open(record_temp_file, 'wb') as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)  # 16-bit, 2 bytes
                wf.setframerate(recording_sample_rate)  # Use the same sample rate that was used for recording
                wf.writeframes(b''.join(record_buffer))
            
            # Load the recorded audio using pydub
            audio = AudioSegment.from_file(record_temp_file)
            
            # Resample if necessary to match the project sample rate
            if recording_sample_rate != self.player.audio_engine.sample_rate:
                print(f"Resampling audio from {recording_sample_rate}Hz to {self.player.audio_engine.sample_rate}Hz")
                audio = audio.set_frame_rate(self.player.audio_engine.sample_rate)
            
            # Store the audio data
            self.player.tracks[track_index]['audio_data'] = audio
            self.player.tracks[track_index]['loaded'] = True
            self.player.tracks[track_index]['length'] = len(audio)  # Length in milliseconds
            self.player.tracks[track_index]['file_path'] = record_temp_file
            
            # Update the file label with recording info
            filename = os.path.basename(record_temp_file)
            self.player.tracks[track_index]['file_label'].config(text=f"Recorded: {filename}")
            
            # Add normalize button
            add_normalize_button(self.player, track_index)
            
            # Update longest track length if needed
            self.player.audio_engine.update_longest_track_length()
            
            print(f"Recording for track {track_index+1} saved to {record_temp_file}")
            
            # Offer to save the recording to a permanent file
            self.save_recording_dialog(track_index)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to process recording for track {track_index+1}: {str(e)}")
            
            if track_index < len(self.player.tracks):
                self.player.tracks[track_index]['file_label'].config(text="Recording failed")
    
    def save_recording_dialog(self, track_index):
        """Ask the user if they want to save the recording to a permanent file"""
        if track_index is None or track_index >= len(self.player.tracks):
            messagebox.showerror("Error", "Invalid track index for saving recording")
            return
            
        response = messagebox.askyesno("Save Recording",
                                     f"Do you want to save your recording for Track {track_index+1} to a permanent file?")
        
        if response:
            file_path = filedialog.asksaveasfilename(
                defaultextension=".wav",
                filetypes=[
                    ("WAV Files", "*.wav"),
                    ("All Files", "*.*")
                ]
            )
            
            if file_path:
                try:
                    # Copy the temporary file to the chosen location
                    success, error = save_audio_file(self.player.tracks[track_index]['audio_data'], file_path)
                    
                    if not success:
                        raise Exception(error)
                    
                    # Update track file path
                    self.player.tracks[track_index]['file_path'] = file_path
                    
                    # Update UI
                    filename = os.path.basename(file_path)
                    self.player.tracks[track_index]['file_label'].config(text=filename)
                    
                    messagebox.showinfo("Success", "Recording saved successfully!")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to save recording: {str(e)}")