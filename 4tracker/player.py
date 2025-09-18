"""
4Tracker - Optimized Player Module
Contains the main FourTrackPlayer class that coordinates all application components
"""
import os
import tkinter as tk
from tkinter import messagebox, filedialog
import threading
import time

# Import our custom modules
from audio_engine import AudioEngine
from recording import RecordingManager
from utils.session import SessionManager
from utils.file_utils import load_audio_file
from utils.audio_utils import clear_caches
from ui.components import create_transport_controls, create_position_slider, create_master_controls
from ui.track_ui import create_track_ui
from ui.dialogs import show_about_dialog

class FourTrackPlayer:
    def __init__(self, root):
        # Store root window reference
        self.root = root
        self.window_width = 1000
        self.window_height = 900
        
        # Set up window geometry
        self.root.geometry(f"{self.window_width}x{self.window_height}")
        self.root.title("4-Track Audio Player by Recluse Studios\t\tTake It | Break It | Make It Yours\t\tRWS Radio Edition")
        
        # Center the window on the screen
        self.center_window()
        
        # Initialize component states
        self.tracks = []
        self.position = 0
        self.playing = False
        self.paused = False
        self.global_volume = 0.8
        self.loop_enabled = False
        self.stop_flag = threading.Event()
        
        # Performance monitoring
        self.last_ui_update = 0
        self.ui_update_interval = 1.0 / 30  # Max 30 fps for UI updates
        
        # Initialize tracks
        self.setup_tracks()
        
        # Initialize components
        self.audio_engine = AudioEngine(self)
        self.recording_manager = RecordingManager(self)
        self.session_manager = SessionManager(self)
        
        # Create UI elements
        self.create_widgets()
        
        # Start position update thread
        self.update_thread = threading.Thread(target=self.update_position, daemon=True)
        self.update_thread.start()
        
        # Start meter update thread
        self.meter_thread = threading.Thread(target=self.update_meters, daemon=True)
        self.meter_thread.start()
        
        # Create performance monitor (hidden by default)
        from utils.performance_monitor import PerformanceMonitor
        self.performance_monitor = PerformanceMonitor(self.root, self.audio_engine)
        
        # Try to load the last session
        self.session_manager.load_session(auto_restore=True)
        
        # Clean up temporary files older than 7 days
        from utils.file_utils import cleanup_temp_files
        num_deleted = cleanup_temp_files(7)
        if num_deleted > 0:
            print(f"Cleaned up {num_deleted} old temporary files")
        
        # Set up clean exit handling
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Set up keyboard shortcuts
        self.setup_shortcuts()
    
    def center_window(self):
        """Center the window on the screen and adjust size to fit"""
        # Get screen dimensions
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Adjust window size to 80% of screen size
        self.window_width = min(self.window_width, int(screen_width * 0.8))
        self.window_height = min(self.window_height, int(screen_height * 0.8))
        
        # Calculate position coordinates
        x = (screen_width - self.window_width) // 2
        y = (screen_height - self.window_height) // 2
        
        # Set the position and size
        self.root.geometry(f"{self.window_width}x{self.window_height}+{x}+{y}")
        
        # Make window resizable
        self.root.resizable(True, True)

    def setup_tracks(self):
        """Initialize track data structures"""
        self.tracks = []
        for i in range(4):
            self.tracks.append({
                'file_path': None,
                'loaded': False,
                'audio_data': None,
                'volume': 0.7,
                'pan': 0.5,
                'muted': False,
                'soloed': False,
                'length': 0,
                'format': None,
                'drop_target': None,
                'rec_enable': False
            })
        return self.tracks
        
    def create_widgets(self):
        """Create and initialize all UI components with a compact layout"""
        # Make sure we have a reasonable minimum size that fits all tracks
        self.root.minsize(800, 650)  # Minimum width and height
        
        # Main frames with proper weights
        self.control_frame = tk.Frame(self.root, bg="#e0e0e0", padx=5, pady=5)
        self.control_frame.pack(fill=tk.X)
        
        # Create transport controls
        self.transport_frame = create_transport_controls(self.control_frame, self)
        
        # Create master volume controls
        create_master_controls(self.control_frame, self)
        
        # Create position slider (thinner)
        self.position_slider = create_position_slider(self.root, self)
        
        # Create tracks frame (no scrolling, but compact)
        self.tracks_frame = tk.Frame(self.root, bg="#f0f0f0", padx=5, pady=5)
        self.tracks_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create track UI for each track
        for i in range(4):
            create_track_ui(self.tracks_frame, self, i)
    
    def play(self):
        """Start or resume playback"""
        if not any(track['loaded'] for track in self.tracks):
            messagebox.showinfo("No Tracks", "Please load at least one audio track")
            return
        
        if self.paused:
            # Resume playback
            self.paused = False
            self.audio_engine.paused = False
        else:
            # Start playback from current position
            result = self.audio_engine.play(self.tracks, self.position)
            if not result:
                messagebox.showerror("Playback Error", "Failed to start playback. Check audio tracks.")
                return
        
        self.playing = True
    
    def pause(self):
        """Pause playback"""
        if self.playing and not self.paused:
            self.paused = True
            self.audio_engine.pause()
    
    def stop(self):
        """Stop playback"""
        # If recording is in progress, stop it
        if self.recording_manager.recording:
            self.recording_manager.stop_recording()
        
        # Stop playback
        self.audio_engine.stop()
        
        # Reset state
        self.playing = False
        self.paused = False
        self.position = 0
        
        # Update UI
        self.position_slider.set(0)
    
    def rewind(self):
        """Rewind by 5 seconds"""
        if self.position <= 5000:  # 5000ms = 5s
            new_position = 0
        else:
            new_position = self.position - 5000
        
        self.seek_to_position(new_position)
    
    def fast_forward(self):
        """Fast forward by 5 seconds"""
        longest_track = self.audio_engine.get_longest_track_length()
        
        if longest_track - self.position <= 5000:
            new_position = longest_track
        else:
            new_position = self.position + 5000
        
        self.seek_to_position(new_position)
    
    def seek_to_position(self, position_ms):
        """Seek to a specific position in milliseconds"""
        # Update internal position
        self.position = position_ms
        
        # Update UI
        longest_track = self.audio_engine.get_longest_track_length()
        if longest_track > 0:
            position_percent = (position_ms / longest_track) * 100
            self.position_slider.set(position_percent)
        
        # Update audio engine
        if self.playing and not self.paused:
            self.audio_engine.seek(position_ms)
    
    def toggle_loop(self, enabled):
        """Toggle looping mode"""
        self.loop_enabled = enabled
        self.audio_engine.set_loop(enabled)
    
    def set_global_volume(self, volume):
        """Set the master volume level"""
        self.global_volume = volume
        self.audio_engine.set_global_volume(volume)
        
        # Clear audio processing caches when volume changes
        clear_caches()
    
    def set_track_volume(self, track_index, volume):
        """Set the volume for a specific track"""
        if track_index < len(self.tracks):
            self.tracks[track_index]['volume'] = volume
            self.audio_engine.update_track_states()
            
            # Clear audio processing caches when volume changes
            clear_caches()
    
    def set_track_pan(self, track_index, pan):
        """Set the pan for a specific track"""
        if track_index < len(self.tracks):
            self.tracks[track_index]['pan'] = pan
            self.audio_engine.update_track_states()
            
            # Clear audio processing caches when pan changes
            clear_caches()
    
    def toggle_mute(self, track_index, muted):
        """Toggle mute for a track"""
        if track_index < len(self.tracks):
            self.tracks[track_index]['muted'] = bool(muted)
            self.audio_engine.update_track_states()
    
    def toggle_solo(self, track_index, soloed):
        """Toggle solo for a track"""
        if track_index < len(self.tracks):
            self.tracks[track_index]['soloed'] = bool(soloed)
            self.audio_engine.update_track_states()
    
    def toggle_master_recording(self):
        """Start or stop recording on all enabled tracks"""
        if self.recording_manager.recording:
            # Stop recording
            self.recording_manager.stop_recording()
        else:
            # Get enabled tracks
            enabled_tracks = [i for i, track in enumerate(self.tracks) if track.get('rec_enable', False)]
            
            if not enabled_tracks:
                messagebox.showinfo("No Tracks Armed",
                                   "Please arm at least one track for recording by checking its 'Rec' checkbox.")
                return
            
            # Check if any enabled tracks have content
            tracks_with_content = []
            for i in enabled_tracks:
                if self.tracks[i]['loaded']:
                    tracks_with_content.append(i + 1)  # Convert to 1-based index for display
            
            # Prompt to confirm overwrite if needed
            if tracks_with_content:
                tracks_str = ", ".join([str(t) for t in tracks_with_content])
                confirm = messagebox.askyesno("Confirm Overwrite",
                                            f"Track(s) {tracks_str} already have audio. Overwrite?")
                if not confirm:
                    return
            
            # Start recording
            self.recording_manager.start_recording(enabled_tracks)
    
    def load_file(self, track_index, file_path=None):
        """Load an audio file into a track"""
        if file_path is None:
            file_path = filedialog.askopenfilename(
                filetypes=[
                    ("Audio Files", "*.wav *.mp3 *.ogg *.flac *.aiff"),
                    ("All Files", "*.*")
                ]
            )
        
        if file_path and os.path.exists(file_path):
            filename = os.path.basename(file_path)
            self.tracks[track_index]['file_path'] = file_path
            self.tracks[track_index]['file_label'].config(text=filename)
            
            try:
                # Load the audio file
                audio, error = load_audio_file(file_path, self.audio_engine.sample_rate)
                
                if error:
                    messagebox.showerror("Error", f"Failed to load audio file: {error}")
                    self.tracks[track_index]['file_label'].config(text="Loading failed")
                    self.tracks[track_index]['loaded'] = False
                    return
                
                # Store the audio data
                self.tracks[track_index]['audio_data'] = audio
                self.tracks[track_index]['loaded'] = True
                self.tracks[track_index]['length'] = len(audio)  # Length in milliseconds
                
                # Update longest track length if needed
                self.audio_engine.update_longest_track_length()
                
                # Clear audio processing caches when loading a new file
                clear_caches()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load audio file: {str(e)}")
                self.tracks[track_index]['file_label'].config(text="Loading failed")
                self.tracks[track_index]['loaded'] = False
        elif file_path:
            messagebox.showerror("Error", f"File not found: {file_path}")
    
    def update_position(self):
        """Thread function to update the position slider during playback"""
        while True:
            current_time = time.time()
            
            if self.playing and not self.paused:
                # Get position from audio engine
                self.position = self.audio_engine.get_position()
                
                # Update slider with rate limiting to prevent GUI overhead
                if current_time - self.last_ui_update >= self.ui_update_interval:
                    self.last_ui_update = current_time
                    
                    # Update slider
                    longest_track = self.audio_engine.get_longest_track_length()
                    if longest_track > 0:
                        position_percent = (self.position / longest_track) * 100
                        self.position_slider.set(position_percent)
            
            # Sleep to prevent excessive CPU usage
            time.sleep(0.05)  # 50ms update interval
    
    def update_meters(self):
        """Thread function to update level meters for each track"""
        # Temporarily disable meter updates to test performance
        return

        from ui.components import update_level_meter
        from utils.audio_utils import get_peak_level
        
        while True:
            if self.playing and not self.paused:
                # Only update meters when playing and not too frequently
                current_time = time.time()
                if current_time - self.last_ui_update >= self.ui_update_interval:
                    # Update level meters for each track if they exist
                    for i, track in enumerate(self.tracks):
                        if 'level_meter' in track and track['loaded'] and not track['muted']:
                            # Only calculate levels if track is playing
                            if not self.audio_engine.any_track_soloed or track['soloed']:
                                # Get audio level for this track based on current position
                                # Use a cache key to avoid recalculating when position hasn't changed much
                                cache_key = f"track_{i}_{int(self.position/50)}"  # Cache for each 50ms window
                                level = get_peak_level(track['audio_data'], cache_key)
                                
                                # Apply volume to the level
                                effective_level = level * track['volume'] * self.global_volume
                                
                                # Update the meter
                                update_level_meter(track['level_meter'], effective_level)
                            else:
                                # Track is muted or not soloed, show zero level
                                update_level_meter(track['level_meter'], 0)
            
            # Sleep to prevent excessive CPU usage
            time.sleep(0.05)  # 50ms update interval
    
    def setup_shortcuts(self):
        """Set up keyboard shortcuts for common actions"""
        # Play/Pause/Stop
        self.root.bind('<space>', lambda e: self.play() if not self.playing or self.paused else self.pause())
        self.root.bind('<Escape>', lambda e: self.stop())
        
        # Transport controls
        self.root.bind('<Left>', lambda e: self.rewind())
        self.root.bind('<Right>', lambda e: self.fast_forward())
        
        # Function keys
        self.root.bind('<F1>', lambda e: self.show_help())
        self.root.bind('<F9>', lambda e: self.performance_monitor.show())  # Performance monitor
        
        # Debug key - directly access performance monitor
        self.root.bind('<Control-F9>', lambda e: self.toggle_performance_monitor())
    
    def toggle_performance_monitor(self):
        """Toggle the performance monitor window"""
        if hasattr(self, 'performance_monitor'):
            if self.performance_monitor.window.winfo_viewable():
                self.performance_monitor.hide()
            else:
                self.performance_monitor.show()
    
    def show_help(self):
        """Show help dialog with keyboard shortcuts"""
        help_text = """
        Keyboard Shortcuts:
        
        Space - Play/Pause
        Esc - Stop
        Left Arrow - Rewind 5 seconds
        Right Arrow - Forward 5 seconds
        F1 - Show this help
        F9 - Show performance monitor
        
        Record controls:
        - Select tracks to record using the "Rec" checkbox
        - Click "Rec Arm" to start recording
        - Click "Stop" to stop recording
        """
        
        from tkinter import messagebox
        messagebox.showinfo("Keyboard Shortcuts", help_text)

    def on_closing(self):
        """Handle application cleanup before closing"""
        # Auto-save the session
        self.session_manager.save_session(auto_save=True)
        
        # Stop recording if active
        if self.recording_manager.recording:
            self.recording_manager.stop_recording()
        
        # Stop playback
        if self.playing:
            self.audio_engine.stop()
        
        # Clean up audio resources
        self.audio_engine.cleanup()
        
        # Clean up performance monitor
        if hasattr(self, 'performance_monitor'):
            self.performance_monitor.cleanup()
        
        # Destroy the window
        self.root.destroy()