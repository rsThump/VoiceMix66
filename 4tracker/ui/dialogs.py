"""
4Tracker - Dialog Windows Module
Various dialog windows used in the application
"""
import os
import tkinter as tk
from tkinter import messagebox

def center_dialog(dialog, parent):
    """
    Center a dialog window on its parent
    
    Args:
        dialog (tk.Toplevel): Dialog window to center
        parent (tk.Widget): Parent window
    """
    dialog.update_idletasks()
    width = dialog.winfo_width()
    height = dialog.winfo_height()
    
    parent_x = parent.winfo_rootx()
    parent_y = parent.winfo_rooty()
    parent_width = parent.winfo_width()
    parent_height = parent.winfo_height()
    
    x = parent_x + (parent_width - width) // 2
    y = parent_y + (parent_height - height) // 2
    
    dialog.geometry(f"+{x}+{y}")

def show_normalize_dialog(player, track_index):
    """
    Show a dialog with normalization level options
    
    Args:
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track to normalize
    """
    if not player.tracks[track_index]['loaded'] or not player.tracks[track_index]['audio_data']:
        messagebox.showinfo("No Audio", "No audio data to normalize")
        return
    
    # Create a dialog window
    dialog = tk.Toplevel(player.root)
    dialog.title("Normalize Audio")
    dialog.geometry("300x200")
    dialog.resizable(False, False)
    dialog.transient(player.root)  # Make dialog modal
    dialog.grab_set()
    
    # Add info label
    info_label = tk.Label(
        dialog,
        text="Select normalization level:",
        font=("Arial", 12)
    )
    info_label.pack(pady=10)
    
    # Add description
    description = tk.Label(
        dialog,
        text="High: Maximum loudness (-1.5 dBFS)\nMedium: Balanced (-3 dBFS)\nLow: Conservative (-6 dBFS)",
        justify=tk.LEFT
    )
    description.pack(pady=5)
    
    # Create a variable to store the selected option
    selected_level = tk.StringVar(value="medium")  # Default to medium
    
    # Create frame for radio buttons
    radio_frame = tk.Frame(dialog)
    radio_frame.pack(pady=10)
    
    # Create radio buttons for each normalization level
    tk.Radiobutton(radio_frame, text="High", variable=selected_level,
                   value="high").pack(anchor=tk.W)
    tk.Radiobutton(radio_frame, text="Medium", variable=selected_level,
                   value="medium").pack(anchor=tk.W)
    tk.Radiobutton(radio_frame, text="Low", variable=selected_level,
                   value="low").pack(anchor=tk.W)
    
    # Create button frame
    button_frame = tk.Frame(dialog)
    button_frame.pack(pady=10)
    
    # Add buttons
    tk.Button(
        button_frame,
        text="Cancel",
        command=dialog.destroy,
        width=10
    ).pack(side=tk.LEFT, padx=5)
    
    tk.Button(
        button_frame,
        text="Apply",
        command=lambda: apply_normalization(player, track_index, selected_level.get(), dialog),
        bg="#b0e0e6",
        width=10
    ).pack(side=tk.LEFT, padx=5)
    
    # Center the dialog
    center_dialog(dialog, player.root)

def apply_normalization(player, track_index, level, dialog):
    """
    Apply normalization at the specified level
    
    Args:
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
        level (str): Normalization level (high, medium, low)
        dialog (tk.Toplevel): Dialog window to close
    """
    # Map level names to dBFS values
    level_map = {
        "high": -1.5,    # Maximum loudness while avoiding clipping
        "medium": -3.0,  # Good balance between loudness and headroom
        "low": -6.0      # Conservative normalization with plenty of headroom
    }
    
    # Get the target dBFS level
    target_dbfs = level_map.get(level, -3.0)  # Default to medium if level not found
    
    # Close the dialog
    dialog.destroy()
    
    try:
        # Import audio utilities
        from utils.audio_utils import normalize_audio
        
        # Get the current audio data
        audio = player.tracks[track_index]['audio_data']
        
        # Normalize the audio
        normalized_audio, level_name = normalize_audio(audio, target_dbfs)
        
        # Store the normalized audio
        player.tracks[track_index]['audio_data'] = normalized_audio
        
        # Update the UI to show it's been normalized
        filename = os.path.basename(player.tracks[track_index]['file_path'])
        player.tracks[track_index]['file_label'].config(text=f"Normalized ({level_name}): {filename}")
        
        messagebox.showinfo("Success", f"Track {track_index+1} normalized to {target_dbfs} dBFS ({level_name})")
        
    except Exception as e:
        messagebox.showerror("Error", f"Failed to normalize track: {str(e)}")

def show_input_device_dialog(player, track_index):
    """
    Open a dialog to select an input device for the track
    
    Args:
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
    """
    # Check if recording is in progress
    if hasattr(player, 'recording_manager') and player.recording_manager.recording:
        if track_index in player.recording_manager.recording_tracks:
            messagebox.showinfo("Recording in Progress",
                                "Cannot change input device while recording is in progress")
            return
    
    # Get available input devices
    input_devices = player.audio_engine.get_input_devices()
    if not input_devices:
        messagebox.showinfo("No Input Devices", "No audio input devices found")
        return
    
    # Create a popup dialog
    dialog = tk.Toplevel(player.root)
    dialog.title(f"Select Input Device for Track {track_index+1}")
    dialog.geometry("500x350")
    dialog.transient(player.root)  # Set dialog to be on top of the main window
    dialog.grab_set()  # Make the dialog modal
    
    # Add instructions
    tk.Label(dialog, text="Select an input device:", pady=10).pack()
    
    # Create a frame with scrollable list of devices
    list_frame = tk.Frame(dialog)
    list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # Add a scrollbar
    scrollbar = tk.Scrollbar(list_frame)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    # Add listbox with devices
    device_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, font=("Courier", 10))
    device_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.config(command=device_listbox.yview)
    
    # Populate the listbox with device names and sample rates
    for i, device in enumerate(input_devices):
        sample_rate = device.get('default_sample_rate', player.audio_engine.sample_rate)
        device_listbox.insert(tk.END, f"{device['name']} ({device['channels']} ch, {sample_rate} Hz)")
    
    # Select the current device if possible
    if 'input_device_index' in player.tracks[track_index]:
        for i, device in enumerate(input_devices):
            if device['index'] == player.tracks[track_index].get('input_device_index'):
                device_listbox.selection_set(i)
                device_listbox.see(i)
                break
    
    # Add buttons
    button_frame = tk.Frame(dialog)
    button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
    
    # Function to handle device selection
    def on_select():
        selection = device_listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(input_devices):
                device = input_devices[index]
                player.tracks[track_index]['input_device_index'] = device['index']
                player.tracks[track_index]['input_sample_rate'] = device.get('default_sample_rate', 
                                                                          player.audio_engine.sample_rate)
                player.tracks[track_index]['input_device_label'].set(
                    device['name'][:18] + "..." if len(device['name']) > 20 else device['name']
                )
                print(f"Selected input device for Track {track_index+1}: {device['name']} " +
                      f"(Sample rate: {device.get('default_sample_rate', player.audio_engine.sample_rate)} Hz)")
        dialog.destroy()
    
    # Function to cancel selection
    def on_cancel():
        dialog.destroy()
    
    # Add Select and Cancel buttons
    select_button = tk.Button(button_frame, text="Select", command=on_select)
    select_button.pack(side=tk.RIGHT, padx=5)
    
    cancel_button = tk.Button(button_frame, text="Cancel", command=on_cancel)
    cancel_button.pack(side=tk.RIGHT, padx=5)
    
    # Center the dialog on the parent window
    center_dialog(dialog, player.root)

def show_about_dialog(parent):
    """
    Show the About dialog with application information
    
    Args:
        parent (tk.Widget): Parent window
    """
    dialog = tk.Toplevel(parent)
    dialog.title("About 4Tracker")
    dialog.geometry("400x300")
    dialog.transient(parent)  # Set dialog to be on top of the main window
    dialog.grab_set()  # Make the dialog modal
    
    # App name and version
    tk.Label(dialog, text="4-Track Audio Player", font=("Arial", 14, "bold")).pack(pady=(20, 5))
    tk.Label(dialog, text="Version 1.0").pack(pady=(0, 20))
    
    # Description
    desc_text = """A simple 4-track audio recorder and player.
    Load audio files, record new tracks, and mix them together.
    Adjust volume, pan, and more for each track."""
    
    tk.Label(dialog, text=desc_text, wraplength=350, justify=tk.CENTER).pack(pady=10)
    
    # Credits
    tk.Label(dialog, text="Created by Recluse Studios", font=("Arial", 10, "italic")).pack(pady=(20, 5))
    tk.Label(dialog, text="Take It | Break It | Make It Yours", font=("Arial", 8)).pack()
    
    # Close button
    tk.Button(dialog, text="Close", command=dialog.destroy, width=10).pack(pady=20)
    
    # Center the dialog
    center_dialog(dialog, parent)