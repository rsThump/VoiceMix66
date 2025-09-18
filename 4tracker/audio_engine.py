"""
4Tracker - Optimized Audio Engine Module
Handles audio playback, mixing, and stream management with improved performance
"""
import time
import threading
import collections
import numpy as np
import pyaudio
from pydub import AudioSegment

class CircularBuffer:
    """A fixed-size buffer that overwrites oldest data when full"""
    def __init__(self, size):
        self.size = size
        self.buffer = collections.deque(maxlen=size)
        self.lock = threading.Lock()
    
    def push(self, item):
        """Add an item to the buffer"""
        with self.lock:
            self.buffer.append(item)
    
    def pop(self):
        """Remove and return an item from the buffer"""
        with self.lock:
            if len(self.buffer) > 0:
                return self.buffer.popleft()
            return None
    
    def clear(self):
        """Clear all items from the buffer"""
        with self.lock:
            self.buffer.clear()
    
    def is_full(self):
        """Check if the buffer is full"""
        with self.lock:
            return len(self.buffer) == self.size
    
    def __len__(self):
        """Get the current number of items in the buffer"""
        with self.lock:
            return len(self.buffer)


class AudioEngine:
    def __init__(self, player):
        """Initialize the audio engine with reference to the main player"""
        self.player = player
        
        # Initialize PyAudio
        self.p = pyaudio.PyAudio()
        self.stream = None
        self.chunk_size = 8192  # Size of each audio chunk
        self.sample_rate = 44100  # Sample rate in Hz
        
        # Buffer settings
        self.buffer_count = 24  # Number of buffers to prepare ahead
        self.audio_buffer = CircularBuffer(self.buffer_count)
        
        # Playback state
        self.stop_flag = threading.Event()
        self.buffer_ready = threading.Event()
        self.playing = False
        self.paused = False
        self.play_thread = None
        self.buffer_thread = None
        self.position = 0  # Current position in milliseconds
        self.position_lock = threading.Lock()
        self.longest_track_length = 0
        self.loop_enabled = False
        self.global_volume = 0.8
        self.any_track_soloed = False
        
        # For debugging
        self.buffer_underruns = 0
        self.last_playback_time = 0
        self.last_callback_duration = 0

    def get_input_devices(self):
        """Get a list of available input devices with their supported sample rates"""
        input_devices = []

        for i in range(self.p.get_device_count()):
            device_info = self.p.get_device_info_by_index(i)
            # Only include devices with input channels
            if device_info.get('maxInputChannels') > 0:
                device_name = device_info.get('name')
                # Get default sample rate for this device
                default_sample_rate = int(device_info.get('defaultSampleRate', self.sample_rate))
                input_devices.append({
                    'index': i,
                    'name': device_name,
                    'channels': device_info.get('maxInputChannels'),
                    'default_sample_rate': default_sample_rate
                })

        return input_devices

    def play(self, tracks, position):
        """Start audio playback from the specified position"""
        if not any(track['loaded'] for track in tracks):
            return False
        
        print(f"Starting playback at position {position}ms")
        
        # Set current position
        with self.position_lock:
            self.position = position
        
        # Clear existing buffers
        self.audio_buffer.clear()
        
        # Reset flags
        self.stop_flag.clear()
        self.buffer_ready.clear()
        
        # Start the buffer preparation thread
        self.buffer_thread = threading.Thread(target=self.buffer_preparation_thread, daemon=True)
        self.buffer_thread.start()
        
        # Wait for buffer to be ready - but time out if it takes too long
        buffer_wait_success = self.buffer_ready.wait(2.0)
        
        # Additional check for buffer preparation
        if len(self.audio_buffer) == 0:
            print("ERROR: Buffer is empty after preparation")
            if not buffer_wait_success:
                print("WARNING: Timed out waiting for buffer to be ready")
            # Try one more time to fill the buffer
            print("Attempting to fill buffer again")
            # Directly prepare one buffer
            chunk_duration = (self.chunk_size / self.sample_rate) * 1000
            buffer_data = self.prepare_audio_chunk(position, chunk_duration)
            if buffer_data is not None:
                self.audio_buffer.push(buffer_data)
                print(f"Added initial buffer, current size: {len(self.audio_buffer)}")
            
        # Start the playback thread
        self.play_thread = threading.Thread(target=self.playback_thread, daemon=True)
        self.play_thread.start()
        
        self.playing = True
        self.paused = False
        return True

    def playback_thread(self):
        """Thread function to handle audio playback"""
        try:
            # Open a stream if needed
            if self.stream is None or not self.stream.is_active():
                print("Opening new audio output stream")
                
                # Try with a smaller buffer size if we're having issues
                try:
                    self.stream = self.p.open(
                        format=pyaudio.paInt16,
                        channels=2,
                        rate=self.sample_rate,
                        output=True,
                        frames_per_buffer=self.chunk_size,
                        stream_callback=self.audio_callback
                    )
                except Exception as e:
                    print(f"Error opening stream with standard settings: {e}")
                    print("Trying with smaller buffer size...")
                    # Try a smaller buffer size as fallback
                    self.chunk_size = 1024
                    self.stream = self.p.open(
                        format=pyaudio.paInt16,
                        channels=2,
                        rate=self.sample_rate,
                        output=True,
                        frames_per_buffer=self.chunk_size,
                        stream_callback=self.audio_callback
                    )

            # Start the stream
            print("Starting audio stream")
            self.stream.start_stream()
            self.last_playback_time = time.time()

            # Keep thread alive while playing - with more robust state checking
            start_time = time.time()
            keep_alive_counter = 0
            
            while self.playing and not self.stop_flag.is_set():
                time.sleep(0.1)
                keep_alive_counter += 1
                
                # Every second, print a heartbeat message
                if keep_alive_counter % 10 == 0:
                    print(f"Playback active: {time.time() - start_time:.1f}s, "
                          f"buffer: {len(self.audio_buffer)}/{self.buffer_count}")
                
                # Check if stream is still active
                if self.stream and not self.stream.is_active() and self.playing:
                    print("WARNING: Stream stopped unexpectedly, restarting")
                    try:
                        self.stream.close()
                    except:
                        pass
                    
                    # Reopen stream
                    self.stream = self.p.open(
                        format=pyaudio.paInt16,
                        channels=2,
                        rate=self.sample_rate,
                        output=True,
                        frames_per_buffer=self.chunk_size,
                        stream_callback=self.audio_callback
                    )
                    self.stream.start_stream()
                
                # Check if we need more buffers
                if len(self.audio_buffer) < 3:
                    print(f"Buffer running low: {len(self.audio_buffer)}/{self.buffer_count}")
                    if not self.buffer_thread or not self.buffer_thread.is_alive():
                        print("Restarting buffer thread")
                        self.buffer_thread = threading.Thread(target=self.buffer_preparation_thread, daemon=True)
                        self.buffer_thread.start()

            # Print status when loop exits
            print(f"Playback thread loop exited: playing={self.playing}, stop_flag={self.stop_flag.is_set()}")

            # Clean up - safely stop the stream if it exists and is active
            if hasattr(self, 'stream') and self.stream:
                try:
                    print("Stopping audio stream")
                    if self.stream.is_active():
                        self.stream.stop_stream()
                    if not self.paused:
                        self.stream.close()
                        self.stream = None
                except Exception as e:
                    print(f"Error closing playback stream: {e}")
                    self.stream = None

        except Exception as e:
            print(f"Error in playback thread: {e}")
            import traceback
            traceback.print_exc()
            # Make sure we clean up properly even on error
            self.playing = False
            if hasattr(self, 'stream') and self.stream:
                try:
                    if self.stream.is_active():
                        self.stream.stop_stream()
                    self.stream.close()
                except:
                    pass
                self.stream = None

    def buffer_preparation_thread(self):
        """Thread to prepare audio buffers ahead of playback"""
        try:
            print("Starting buffer preparation thread")
            # Keep filling the buffer until stopped or buffer is full
            while not self.stop_flag.is_set() and not self.audio_buffer.is_full():
                # Get current position - safely
                current_pos = 0
                with self.position_lock:
                    current_pos = self.position
                
                # Check if we've reached the end
                if current_pos >= self.longest_track_length:
                    if self.loop_enabled:
                        # Loop back to beginning
                        print(f"Looping back from {current_pos}ms to 0ms")
                        with self.position_lock:
                            self.position = 0
                            current_pos = 0
                    else:
                        # End of playback
                        print(f"End of playback reached at {current_pos}ms")
                        break
                
                # Calculate how many milliseconds of audio to generate for this buffer
                chunk_duration = (self.chunk_size / self.sample_rate) * 1000
                
                # Prepare a buffer for this chunk
                buffer_data = self.prepare_audio_chunk(current_pos, chunk_duration)
                
                # Add to the circular buffer
                if buffer_data is not None:
                    self.audio_buffer.push(buffer_data)
                    
                    # Signal that at least one buffer is ready
                    if not self.buffer_ready.is_set():
                        print(f"Buffer ready signal set, buffer size = {len(self.audio_buffer)}")
                        self.buffer_ready.set()
                else:
                    print(f"Warning: Failed to generate audio data at position {current_pos}ms")
                
                # Update position for next buffer
                with self.position_lock:
                    self.position += chunk_duration
                
            print(f"Buffer preparation complete or stopped. Buffer size: {len(self.audio_buffer)}")
            
        except Exception as e:
            print(f"Error in buffer preparation thread: {e}")
            import traceback
            traceback.print_exc()
            # Let the playback thread know we had an error
            self.stop_flag.set()

    def prepare_audio_chunk(self, start_position, chunk_duration):
        """
        Prepare a mixed audio chunk for a specific position
        
        Args:
            start_position (float): Starting position in milliseconds
            chunk_duration (float): Duration of chunk in milliseconds
            
        Returns:
            bytes: Mixed audio data ready for playback
        """
        try:
            # Create a silent mix buffer
            frame_count = self.chunk_size
            mix_buffer = np.zeros(frame_count * 2, dtype=np.int16)  # *2 for stereo
            
            # Check if any track is soloed
            self.any_track_soloed = any(track['soloed'] for track in self.player.tracks)
            
            # Mix in audio from each active track
            any_track_mixed = False
            
            # Print diagnostic info about the mixing request
            print(f"Preparing audio at {start_position}ms for {chunk_duration}ms " +
                  f"(loaded tracks: {sum(1 for t in self.player.tracks if t['loaded'])})")
            
            for i, track in enumerate(self.player.tracks):
                if not track['loaded']:
                    continue
                
                if not self.should_play_track(i):
                    print(f"Track {i+1} is muted or not soloed - skipping")
                    continue
                
                # Get the track's audio data
                audio_data = track['audio_data']
                if audio_data is None:
                    print(f"Track {i+1} has no audio data")
                    continue
                
                # Check if the track has data at the current position
                if start_position >= track['length']:
                    print(f"Track {i+1} position {start_position}ms is beyond track length {track['length']}ms")
                    continue
                
                print(f"Mixing track {i+1} from {start_position}ms for {chunk_duration}ms")
                
                # Extract audio segment for this chunk
                try:
                    # Extract the portion of audio we need
                    chunk_ms_start = start_position
                    chunk_ms_end = min(start_position + chunk_duration, track['length'])
                    
                    if chunk_ms_start >= track['length']:
                        continue
                    
                    # Calculate volume and pan factors
                    volume_factor = track['volume'] * self.global_volume
                    pan = track['pan']  # 0=left, 0.5=center, 1=right
                    
                    # Extract chunk directly from AudioSegment
                    chunk = audio_data[chunk_ms_start:chunk_ms_end]
                    
                    # Get raw audio data as samples
                    chunk_array = np.array(chunk.get_array_of_samples())
                    
                    # If the chunk is mono, convert to stereo
                    if chunk.channels == 1:
                        # Duplicate each sample for left and right channels
                        chunk_array = np.repeat(chunk_array, 2)
                    
                    # Ensure the buffer is the right size
                    if len(chunk_array) > frame_count * 2:
                        chunk_array = chunk_array[:frame_count * 2]
                    elif len(chunk_array) < frame_count * 2:
                        # Pad with zeros if shorter than needed
                        padding = np.zeros(frame_count * 2 - len(chunk_array), dtype=np.int16)
                        chunk_array = np.concatenate([chunk_array, padding])
                    
                    # Apply volume
                    if volume_factor > 0:
                        # Apply volume (with clipping prevention)
                        chunk_array = (chunk_array.astype(np.float32) * volume_factor).astype(np.int16)
                        
                        # Apply pan - separate left and right channels
                        if pan != 0.5:  # Only apply pan if not centered
                            # Left channel factor (1.0 at pan=0, decreasing as pan increases)
                            left_factor = 1.0 - pan
                            # Right channel factor (1.0 at pan=1, decreasing as pan decreases)
                            right_factor = pan
                            
                            # Apply to left and right channels
                            left_channel = chunk_array[0::2] * left_factor
                            right_channel = chunk_array[1::2] * right_factor
                            
                            # Recombine channels
                            chunk_array[0::2] = left_channel.astype(np.int16)
                            chunk_array[1::2] = right_channel.astype(np.int16)
                        
                        # Add a small amount of dither to prevent digital silence
                        # Add noise at -90dB (very quiet but prevents audio driver issues)
                        if np.max(np.abs(chunk_array)) > 0:  # Only if there's actual audio
                            noise_level = 8  # About -90dB for 16-bit audio
                            dither = np.random.randint(-noise_level, noise_level+1, chunk_array.shape).astype(np.int16)
                            chunk_array = np.add(chunk_array, dither, dtype=np.int32)
                            chunk_array = np.clip(chunk_array, -32768, 32767).astype(np.int16)
                        
                        # Mix into the buffer (using 32-bit integers to prevent overflow)
                        mix_buffer = np.add(mix_buffer, chunk_array, dtype=np.int32)
                        any_track_mixed = True
                    
                except Exception as e:
                    print(f"Error mixing track {i+1}: {e}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            # If no tracks were mixed, return silence
            if not any_track_mixed:
                print("No tracks were mixed - returning silence")
                return np.zeros(frame_count * 2, dtype=np.int16).tobytes()
            
            # Prevent clipping by scaling if necessary
            max_val = np.max(np.abs(mix_buffer))
            if max_val > 32767:  # Max value for 16-bit audio
                # Scale to prevent clipping
                scale = 32767.0 / max_val
                mix_buffer = (mix_buffer * scale).astype(np.int16)
            else:
                # Convert back to 16-bit
                mix_buffer = mix_buffer.astype(np.int16)
            
            # Ensure there's at least some non-zero audio data
            if np.max(np.abs(mix_buffer)) == 0:
                print("WARNING: Audio buffer is completely silent!")
                # Add a very quiet test tone to verify audio path
                freq = 440  # 440 Hz (A4)
                t = np.arange(0, self.chunk_size) / self.sample_rate
                tone = np.sin(2 * np.pi * freq * t) * 1000  # Very quiet
                tone = np.repeat(tone, 2).astype(np.int16)  # Convert to stereo
                mix_buffer = tone
            
            # Convert to bytes in the correct format for PyAudio
            output_data = mix_buffer.tobytes()
            
            # Verify the buffer size
            expected_size = frame_count * 2 * 2  # frames * channels * bytes per sample
            if len(output_data) != expected_size:
                print(f"WARNING: Buffer size mismatch: got {len(output_data)}, expected {expected_size}")
                # Ensure correct buffer size by padding or truncating
                if len(output_data) < expected_size:
                    padding = b'\x00' * (expected_size - len(output_data))
                    output_data += padding
                else:
                    output_data = output_data[:expected_size]
            
            print(f"Successfully prepared audio buffer with {len(mix_buffer)} samples")
            return output_data
        except Exception as e:
            print(f"Error in prepare_audio_chunk: {e}")
            import traceback
            traceback.print_exc()
            # Return silence on error
            return np.zeros(self.chunk_size * 2, dtype=np.int16).tobytes()

    def audio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for streaming audio data"""
        callback_start = time.time()
        
        # Check stop/pause flags - make sure to always return paContinue unless explicitly stopping
        if not self.playing or self.paused or self.stop_flag.is_set():
            print("Callback returning silence (stopped or paused)")
            silent_data = np.zeros(frame_count * 2, dtype=np.int16).tobytes()
            if self.stop_flag.is_set():
                return (silent_data, pyaudio.paComplete)  # Signal completion only when explicitly stopping
            else:
                return (silent_data, pyaudio.paContinue)  # Otherwise continue
        
        # Get next buffer from the queue
        buffer_data = self.audio_buffer.pop()
        
        # Check if we have data
        if buffer_data is None:
            # Buffer underrun - return silence and try to recover
            self.buffer_underruns += 1
            print(f"Buffer underrun #{self.buffer_underruns}")
            
            # Restart buffer thread if needed
            if not self.buffer_thread or not self.buffer_thread.is_alive():
                print("Restarting buffer thread due to underrun")
                self.buffer_thread = threading.Thread(target=self.buffer_preparation_thread, daemon=True)
                self.buffer_thread.start()
            
            # Return silence for this chunk but continue stream
            silent_data = np.zeros(frame_count * 2, dtype=np.int16).tobytes()
            return (silent_data, pyaudio.paContinue)
        
        # Record timing info
        self.last_callback_duration = time.time() - callback_start
        self.last_playback_time = time.time()
        
        # Print size of returned buffer (debug)
        print(f"Returning audio buffer of size {len(buffer_data)} bytes")
        
        # Return audio data and continue
        return (buffer_data, pyaudio.paContinue)

    def should_play_track(self, track_index):
        """Determine if a track should be played based on mute/solo settings"""
        track = self.player.tracks[track_index]

        # If the track is muted, don't play it
        if track['muted']:
            return False

        # If any track is soloed, only play soloed tracks
        if self.any_track_soloed and not track['soloed']:
            return False

        return True

    def pause(self):
        """Pause audio playback"""
        self.paused = True
        # Keep the stream open but prevent buffer processing

    def stop(self):
        """Stop audio playback and reset position"""
        # Set flags to stop playback
        self.stop_flag.set()
        self.playing = False
        self.paused = False
        
        with self.position_lock:
            self.position = 0
        
        # Clear buffers
        self.audio_buffer.clear()

        # Safely close the stream if it exists and is active
        if hasattr(self, 'stream') and self.stream:
            try:
                if self.stream.is_active():
                    self.stream.stop_stream()
                self.stream.close()
                self.stream = None
            except Exception as e:
                print(f"Error closing stream during stop: {e}")
                self.stream = None

    def seek(self, position_ms):
        """Seek to a specific position in the audio"""
        # Update position with thread safety
        with self.position_lock:
            self.position = position_ms
        
        # Clear existing buffers to force new generation
        self.audio_buffer.clear()
        
        # If we're playing, restart buffer preparation
        if self.playing and not self.paused:
            # Signal current threads to stop
            self.stop_flag.set()
            
            # Wait briefly for threads to finish
            if self.buffer_thread and self.buffer_thread.is_alive():
                self.buffer_thread.join(0.1)
            if self.play_thread and self.play_thread.is_alive():
                self.play_thread.join(0.1)
            
            # Reset flags and restart
            self.stop_flag.clear()
            self.buffer_ready.clear()
            
            # Start new buffer thread
            self.buffer_thread = threading.Thread(target=self.buffer_preparation_thread, daemon=True)
            self.buffer_thread.start()
            
            # Wait for buffer to be ready (with timeout)
            if self.buffer_ready.wait(0.5):
                # Start new playback thread
                self.play_thread = threading.Thread(target=self.playback_thread, daemon=True)
                self.play_thread.start()
            else:
                print("Failed to prepare buffers after seek - continuing anyway")
                self.play_thread = threading.Thread(target=self.playback_thread, daemon=True)
                self.play_thread.start()

    def update_longest_track_length(self):
        """Calculate and store the length of the longest track"""
        max_length = 0
        for track in self.player.tracks:
            if track['loaded'] and track['length'] > max_length:
                max_length = track['length']
        
        self.longest_track_length = max_length
        print(f"Longest track length updated to {max_length}ms")
        return max_length

    def get_longest_track_length(self):
        """Get the length of the longest track in milliseconds"""
        return self.longest_track_length

    def get_position(self):
        """Get the current playback position in milliseconds"""
        with self.position_lock:
            return self.position

    def set_global_volume(self, volume):
        """Set the global/master volume level"""
        self.global_volume = volume

    def set_loop(self, enabled):
        """Enable or disable looping playback"""
        self.loop_enabled = enabled

    def update_track_states(self):
        """Update internal track states for playback"""
        # Recalculate soloed state
        self.any_track_soloed = any(track['soloed'] for track in self.player.tracks)

    def cleanup(self):
        """Clean up resources"""
        # Stop playback
        if self.playing:
            self.stop()
            
        # Clean up audio resources
        try:
            if hasattr(self, 'stream') and self.stream:
                try:
                    if self.stream.is_active():
                        self.stream.stop_stream()
                    self.stream.close()
                except Exception as e:
                    print(f"Warning during cleanup: {e}")
                finally:
                    self.stream = None

            if hasattr(self, 'p') and self.p:
                self.p.terminate()
        except Exception as e:
            print(f"Error during audio cleanup: {e}")