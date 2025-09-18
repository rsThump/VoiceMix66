"""
4Tracker - Session Management Module
Handles saving and loading of session data
"""
import os
import json
from tkinter import filedialog, messagebox

class SessionManager:
    def __init__(self, player):
        """Initialize the session manager with reference to the main player"""
        self.player = player
        
        # Session file paths
        self.session_file = "four_track_session.json"
        self.auto_save_file = "four_track_autosave.json"
    
    def save_session(self, file_path=None, auto_save=False):
        """
        Save the current session to a JSON file
        
        Args:
            file_path (str, optional): Path to save the session file
            auto_save (bool): Whether this is an auto-save operation
        
        Returns:
            bool: True if save was successful
        """
        # Determine file path to use
        if auto_save:
            save_path = self.auto_save_file
        elif file_path:
            save_path = file_path
        elif not auto_save:
            save_path = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[
                    ("JSON Files", "*.json"),
                    ("All Files", "*.*")
                ]
            )
            if not save_path:
                return False  # User cancelled
        else:
            save_path = self.session_file
        
        # Collect session data
        session_data = {
            'global_volume': self.player.global_volume,
            'loop_enabled': self.player.loop_enabled,
            'position': self.player.position,
            'tracks': []
        }
        
        # Collect track data
        for i, track in enumerate(self.player.tracks):
            track_data = {
                'file_path': track['file_path'],
                'volume': track['volume'],
                'pan': track['pan'],
                'muted': track['muted'],
                'soloed': track['soloed'],
                'rec_enable': track.get('rec_enable', False)
            }
            
            # Save input device data if it exists
            if 'input_device_index' in track:
                track_data['input_device_index'] = track['input_device_index']
            if 'input_sample_rate' in track:
                track_data['input_sample_rate'] = track['input_sample_rate']
            
            session_data['tracks'].append(track_data)
        
        try:
            # Create the directory if it doesn't exist
            directory = os.path.dirname(save_path)
            if directory and not os.path.exists(directory):
                os.makedirs(directory)
            
            # Write the file
            with open(save_path, 'w') as f:
                json.dump(session_data, f, indent=2)
            
            if not auto_save:
                messagebox.showinfo("Success", "Session saved successfully!")
            
            return True
        
        except Exception as e:
            if not auto_save:
                messagebox.showerror("Error", f"Failed to save session: {str(e)}")
            else:
                print(f"Error auto-saving session: {str(e)}")
            
            return False
    
    def load_session(self, file_path=None, auto_restore=False):
        """
        Load a previously saved session
        
        Args:
            file_path (str, optional): Path to the session file to load
            auto_restore (bool): Whether to try auto-restoring from the last session
        
        Returns:
            bool: True if load was successful
        """
        # Determine file path to use
        load_path = None
        
        if auto_restore and os.path.exists(self.auto_save_file):
            # Ask the user if they want to restore from the auto-save
            response = messagebox.askyesno(
                "Restore Session",
                "An auto-saved session was found from your previous session. Would you like to restore it?"
            )
            
            if response:
                load_path = self.auto_save_file
            else:
                # If user says no, try to load the regular save file instead
                if os.path.exists(self.session_file):
                    load_path = self.session_file
        elif file_path and os.path.exists(file_path):
            load_path = file_path
        elif not auto_restore:
            # Ask the user to select a file
            load_path = filedialog.askopenfilename(
                defaultextension=".json",
                filetypes=[
                    ("JSON Files", "*.json"),
                    ("All Files", "*.*")
                ]
            )
            
            if not load_path:
                return False  # User cancelled
        elif os.path.exists(self.session_file):
            load_path = self.session_file
        
        if not load_path or not os.path.exists(load_path):
            if not auto_restore:
                messagebox.showinfo("No Session Found", "No saved session file was found.")
            return False
        
        try:
            # Read the session file
            with open(load_path, 'r') as f:
                session_data = json.load(f)
            
            # If we successfully loaded the auto-save, let the user know
            if load_path == self.auto_save_file:
                print("Successfully restored from auto-saved session")
            
            # Load global settings
            self.player.global_volume = session_data.get('global_volume', 0.8)
            if hasattr(self.player, 'master_vol'):
                self.player.master_vol.set(self.player.global_volume * 100)
            
            self.player.loop_enabled = session_data.get('loop_enabled', False)
            if hasattr(self.player, 'loop_var'):
                self.player.loop_var.set(1 if self.player.loop_enabled else 0)
            
            # Load track settings
            for i, track_data in enumerate(session_data.get('tracks', [])):
                if i < len(self.player.tracks):
                    # Load file if path exists
                    file_path = track_data.get('file_path')
                    if file_path and os.path.exists(file_path):
                        # Use the load_file method from the player
                        self.player.load_file(i, file_path)
                    
                    # Set volume
                    volume = track_data.get('volume', 0.7)
                    self.player.tracks[i]['volume'] = volume
                    if 'volume_scale' in self.player.tracks[i]:
                        self.player.tracks[i]['volume_scale'].set(volume * 100)
                    
                    # Set pan
                    pan = track_data.get('pan', 0.5)
                    self.player.tracks[i]['pan'] = pan
                    if 'pan_scale' in self.player.tracks[i]:
                        self.player.tracks[i]['pan_scale'].set(pan * 100)
                    
                    # Set mute/solo
                    muted = track_data.get('muted', False)
                    soloed = track_data.get('soloed', False)
                    
                    if 'mute_var' in self.player.tracks[i]:
                        self.player.tracks[i]['mute_var'].set(1 if muted else 0)
                        self.player.toggle_mute(i, muted)
                    else:
                        self.player.tracks[i]['muted'] = muted
                    
                    if 'solo_var' in self.player.tracks[i]:
                        self.player.tracks[i]['solo_var'].set(1 if soloed else 0)
                        self.player.toggle_solo(i, soloed)
                    else:
                        self.player.tracks[i]['soloed'] = soloed
                    
                    # Set record enable state
                    rec_enable = track_data.get('rec_enable', False)
                    self.player.tracks[i]['rec_enable'] = rec_enable
                    if 'rec_enable_var' in self.player.tracks[i]:
                        self.player.tracks[i]['rec_enable_var'].set(1 if rec_enable else 0)
                    
                    # Set input device if saved
                    if 'input_device_index' in track_data:
                        self.player.tracks[i]['input_device_index'] = track_data.get('input_device_index')
                        self.player.tracks[i]['input_sample_rate'] = track_data.get('input_sample_rate', 
                                                                                 self.player.audio_engine.sample_rate)
                        
                        # Update device label if it exists
                        if 'input_device_label' in self.player.tracks[i]:
                            device_name = "Default Input"
                            input_index = track_data.get('input_device_index')
                            
                            # Find device name by index
                            for device in self.player.audio_engine.get_input_devices():
                                if device['index'] == input_index:
                                    device_name = device['name']
                                    break
                            
                            # Truncate long device names
                            if len(device_name) > 20:
                                device_name = device_name[:18] + "..."
                            
                            self.player.tracks[i]['input_device_label'].set(device_name)
            
            # Restore position if saved
            saved_position = session_data.get('position', 0)
            
            # Update the longest track length
            longest_track = self.player.audio_engine.update_longest_track_length()
            
            # Set position after tracks are loaded
            if longest_track > 0 and saved_position > 0:
                # Schedule position update after a short delay to ensure everything is loaded
                self.player.root.after(500, lambda: self.set_delayed_position(saved_position, longest_track))
            
            return True
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load session: {str(e)}")
            return False
    
    def set_delayed_position(self, position, longest_track):
        """
        Set the playback position after a delay
        Used when restoring session position
        
        Args:
            position (float): Position in milliseconds
            longest_track (float): Length of longest track in milliseconds
        """
        # Make sure position doesn't exceed track length
        if position > longest_track:
            position = 0
        
        # Set the position
        self.player.position = position
        
        # Update the position slider if it exists
        if hasattr(self.player, 'position_slider'):
            pos_percent = (position / longest_track) * 100
            self.player.position_slider.set(pos_percent)