"""
4Tracker - Track UI Module
Handles the creation and management of track-specific UI elements
"""
import os
import tkinter as tk
from tkinter import filedialog, messagebox
from ui.components import create_track_volume_pan, create_level_meter, update_level_meter
from ui.dialogs import show_normalize_dialog, show_input_device_dialog

def create_track_ui(parent_frame, player, track_index):
    """
    Create a compact UI for a single track
    
    Args:
        parent_frame (tk.Frame): Parent frame to place track UI in
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
        
    Returns:
        tk.Frame: The track frame
    """
    # Create main track frame with reduced padding and margins
    track_frame = tk.Frame(parent_frame, bg="#d0d0d0", padx=5, pady=3, relief=tk.RAISED, bd=1)
    track_frame.pack(fill=tk.X, pady=2, expand=True)
    
    # Use grid layout for better control over positioning and compactness
    track_frame.columnconfigure(1, weight=1)  # Make file area expand
    
    # Track number and record checkbox in column 0
    header_frame = tk.Frame(track_frame, bg="#d0d0d0")
    header_frame.grid(row=0, column=0, sticky=tk.NW, padx=2)
    
    tk.Label(header_frame, text=f"Track {track_index+1}", bg="#d0d0d0", 
             font=("Arial", 10, "bold")).pack(side=tk.TOP, anchor=tk.W)
    
    # Record Enable checkbox
    rec_enable_var = tk.IntVar()
    rec_enable_check = tk.Checkbutton(
        header_frame, text="Rec", variable=rec_enable_var,
        bg="#d0d0d0", fg="#ff0000", font=("Arial", 9),
        selectcolor="#ffcccc", activebackground="#ff8080",
        command=lambda: toggle_rec_enable(player, track_index, rec_enable_var.get())
    )
    rec_enable_check.pack(side=tk.TOP, anchor=tk.W, pady=1)
    player.tracks[track_index]['rec_enable_var'] = rec_enable_var
    player.tracks[track_index]['rec_enable'] = False
    
    # File area in column 1 (main area)
    file_frame = tk.Frame(track_frame, bg="#e0e0e0")
    file_frame.grid(row=0, column=1, rowspan=2, sticky=tk.NSEW, padx=2)
    file_frame.columnconfigure(0, weight=1)  # Make drop area expand
    
    # File controls at the top
    controls_frame = tk.Frame(file_frame, bg="#e0e0e0")
    controls_frame.grid(row=0, column=0, sticky=tk.EW)
    
    # Buttons in a row
    load_button = tk.Button(controls_frame, text="Load", width=6,
                           command=lambda: player.load_file(track_index))
    load_button.pack(side=tk.LEFT, padx=2)
    
    clear_button = tk.Button(controls_frame, text="Clear", width=6,
                            command=lambda: clear_track(player, track_index))
    clear_button.pack(side=tk.LEFT, padx=2)
    
    input_select_button = tk.Button(controls_frame, text="Input", width=6,
                                   command=lambda: show_input_device_dialog(player, track_index))
    input_select_button.pack(side=tk.LEFT, padx=2)
    player.tracks[track_index]['input_select_button'] = input_select_button
    
    # Input device label
    player.tracks[track_index]['input_device_label'] = tk.StringVar()
    player.tracks[track_index]['input_device_label'].set("Default")
    input_label = tk.Label(
        controls_frame, 
        textvariable=player.tracks[track_index]['input_device_label'],
        bg="#e0e0e0", width=10, anchor="w"
    )
    input_label.pack(side=tk.LEFT, padx=2)
    
    # Drop area
    drop_frame = tk.Frame(file_frame, bg="#e8e8e8", height=40, relief=tk.SUNKEN, bd=1)
    drop_frame.grid(row=1, column=0, sticky=tk.NSEW, pady=2)
    drop_frame.pack_propagate(False)  # Keep the frame from shrinking
    
    # Store the drop target reference
    player.tracks[track_index]['drop_target'] = drop_frame
    
    # Create file info label inside the drop area
    player.tracks[track_index]['file_label'] = tk.Label(
        drop_frame, 
        text="Drag audio file here or click Load",
        bg="#e8e8e8", 
        font=("Arial", 9),
        wraplength=400
    )
    player.tracks[track_index]['file_label'].pack(fill=tk.BOTH, expand=True, padx=5, pady=2)
    
    # Configure the drop target if TkinterDnD is available
    if hasattr(drop_frame, 'drop_target_register'):
        try:
            from tkinterdnd2 import DND_FILES
            drop_frame.drop_target_register(DND_FILES)
            drop_frame.dnd_bind('<<Drop>>', lambda e, t=track_index: on_drop(e, player, t))
            
            # Add hover effects for better UX
            drop_frame.bind("<Enter>", lambda event, t=track_index: highlight_drop_area(event, player, t, True))
            drop_frame.bind("<Leave>", lambda event, t=track_index: highlight_drop_area(event, player, t, False))
        except ImportError:
            print("TkinterDnD not available, drag and drop disabled")
    
    # Volume/Pan controls in column 2 (tighter layout)
    controls_frame = tk.Frame(track_frame, bg="#d0d0d0")
    controls_frame.grid(row=0, column=2, rowspan=2, sticky=tk.NSEW, padx=2)
    
    # Volume
    tk.Label(controls_frame, text="Vol:", bg="#d0d0d0", font=("Arial", 9)).grid(row=0, column=0, sticky=tk.W)
    volume_scale = tk.Scale(
        controls_frame, 
        from_=0, 
        to=100, 
        orient=tk.HORIZONTAL,
        length=120,  # Shorter scale
        command=lambda x: player.set_track_volume(track_index, float(x) / 100)
    )
    volume_scale.set(player.tracks[track_index]['volume'] * 100)
    volume_scale.grid(row=0, column=1, padx=2)
    player.tracks[track_index]['volume_scale'] = volume_scale
    
    # Pan
    tk.Label(controls_frame, text="Pan:", bg="#d0d0d0", font=("Arial", 9)).grid(row=1, column=0, sticky=tk.W)
    pan_scale = tk.Scale(
        controls_frame, 
        from_=0, 
        to=100, 
        orient=tk.HORIZONTAL,
        length=120,  # Shorter scale
        command=lambda x: player.set_track_pan(track_index, float(x) / 100)
    )
    pan_scale.set(player.tracks[track_index]['pan'] * 100)
    pan_scale.grid(row=1, column=1, padx=2)
    player.tracks[track_index]['pan_scale'] = pan_scale
    
    # Mute/Solo controls in column 3
    ms_frame = tk.Frame(track_frame, bg="#d0d0d0")
    ms_frame.grid(row=0, column=3, rowspan=2, sticky=tk.NS, padx=2)
    
    mute_var = tk.IntVar()
    mute_check = tk.Checkbutton(
        ms_frame, text="Mute", variable=mute_var, bg="#d0d0d0",
        command=lambda: player.toggle_mute(track_index, mute_var.get())
    )
    mute_check.pack(fill=tk.X)
    player.tracks[track_index]['mute_var'] = mute_var
    
    solo_var = tk.IntVar()
    solo_check = tk.Checkbutton(
        ms_frame, text="Solo", variable=solo_var, bg="#d0d0d0",
        command=lambda: player.toggle_solo(track_index, solo_var.get())
    )
    solo_check.pack(fill=tk.X)
    player.tracks[track_index]['solo_var'] = solo_var
    
    # Level meter in column 4 (narrower)
    level_meter = create_level_meter(track_frame, width=15, height=80)
    level_meter['frame'].grid(row=0, column=4, rowspan=2, padx=2, sticky=tk.NS)
    player.tracks[track_index]['level_meter'] = level_meter
    
    return track_frame

def create_track_header(track_frame, player, track_index):
    """
    Create the header section of a track
    
    Args:
        track_frame (tk.Frame): Track's main frame
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
    """
    track_header = tk.Frame(track_frame, bg="#d0d0d0")
    track_header.pack(fill=tk.X)
    
    # Track number/label
    tk.Label(
        track_header, 
        text=f"Track {track_index+1}", 
        bg="#d0d0d0", 
        font=("Arial", 12, "bold")
    ).pack(side=tk.LEFT)
    
    # Record Enable checkbox
    rec_enable_var = tk.IntVar()
    rec_enable_check = tk.Checkbutton(
        track_header, 
        text="Rec", 
        variable=rec_enable_var,
        bg="#d0d0d0", 
        fg="#ff0000", 
        font=("Arial", 10, "bold"),
        selectcolor="#ffcccc", 
        activebackground="#ff8080",
        command=lambda: toggle_rec_enable(player, track_index, rec_enable_var.get())
    )
    rec_enable_check.pack(side=tk.RIGHT, padx=(0, 5))
    
    # Store reference to rec enable variable
    player.tracks[track_index]['rec_enable_var'] = rec_enable_var
    player.tracks[track_index]['rec_enable'] = False
    
    # Input Device Selection button
    input_select_button = tk.Button(
        track_header, 
        text="Input Device",
        command=lambda: show_input_device_dialog(player, track_index)
    )
    input_select_button.pack(side=tk.RIGHT, padx=(0, 5))
    player.tracks[track_index]['input_select_button'] = input_select_button
    
    # Input device label
    player.tracks[track_index]['input_device_label'] = tk.StringVar()
    player.tracks[track_index]['input_device_label'].set("Default Input")
    input_label = tk.Label(
        track_header, 
        textvariable=player.tracks[track_index]['input_device_label'],
        bg="#d0d0d0", 
        width=20, 
        anchor="w"
    )
    input_label.pack(side=tk.RIGHT, padx=(0, 5))
    
    # Clear Track button
    clear_button = tk.Button(
        track_header, 
        text="Clear Track",
        command=lambda: clear_track(player, track_index)
    )
    clear_button.pack(side=tk.RIGHT, padx=(0, 5))
    
    # Load File button
    load_button = tk.Button(
        track_header, 
        text="Load File",
        command=lambda: player.load_file(track_index)
    )
    load_button.pack(side=tk.RIGHT, padx=(0, 5))

def create_file_drop_area(track_frame, player, track_index):
    """
    Create a drop target area for dragging audio files
    
    Args:
        track_frame (tk.Frame): Track's main frame
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
        
    Returns:
        tk.Frame: The file drop frame
    """
    file_frame = tk.Frame(track_frame, bg="#d0d0d0")
    file_frame.pack(fill=tk.X, pady=5)
    
    # Create a drop-target area with visual cues
    drop_frame = tk.Frame(file_frame, bg="#e8e8e8", height=60, relief=tk.SUNKEN, bd=2)
    drop_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
    drop_frame.pack_propagate(False)  # Keep the frame from shrinking
    
    # Store the drop target reference
    player.tracks[track_index]['drop_target'] = drop_frame
    
    # Create file info label inside the drop area
    player.tracks[track_index]['file_label'] = tk.Label(
        drop_frame, 
        text="Drag audio file here or click Load File",
        bg="#e8e8e8", 
        wraplength=400
    )
    player.tracks[track_index]['file_label'].pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # Configure the drop target if TkinterDnD is available
    if hasattr(drop_frame, 'drop_target_register'):
        try:
            from tkinterdnd2 import DND_FILES
            drop_frame.drop_target_register(DND_FILES)
            drop_frame.dnd_bind('<<Drop>>', lambda e, t=track_index: on_drop(e, player, t))
            
            # Add hover effects for better UX
            drop_frame.bind("<Enter>", lambda event, t=track_index: highlight_drop_area(event, player, t, True))
            drop_frame.bind("<Leave>", lambda event, t=track_index: highlight_drop_area(event, player, t, False))
        except ImportError:
            print("TkinterDnD not available, drag and drop disabled")
    
    return file_frame

def on_drop(event, player, track_index):
    """
    Handle file drop events
    
    Args:
        event: The drop event
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
    """
    file_path = event.data
    
    # Handle different file path formats from drag-and-drop
    # Windows often wraps paths in curly braces or quotes
    if file_path.startswith("{") and file_path.endswith("}"):
        file_path = file_path[1:-1]
    
    if file_path.startswith('"') and file_path.endswith('"'):
        file_path = file_path[1:-1]
    
    # Multiple files might be dropped, take only the first one
    if "\\n" in file_path:
        file_path = file_path.split("\\n")[0].strip()
    elif "\n" in file_path:
        file_path = file_path.split("\n")[0].strip()
    
    print(f"File dropped on track {track_index+1}: {file_path}")
    
    # Load the dropped file
    player.load_file(track_index, file_path)
    
    # Reset drop area appearance
    player.tracks[track_index]['drop_target'].config(bg="#e8e8e8")
    player.tracks[track_index]['file_label'].config(bg="#e8e8e8")

def highlight_drop_area(event, player, track_index, entering):
    """
    Change the appearance of the drop area when the mouse enters/leaves
    
    Args:
        event: The mouse event
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
        entering (bool): Whether the mouse is entering or leaving
    """
    if entering:
        # Highlight when mouse enters
        event.widget.config(bg="#d0d0ff")  # Light blue highlight
        player.tracks[track_index]['file_label'].config(bg="#d0d0ff")
    else:
        # Return to normal when mouse leaves
        event.widget.config(bg="#e8e8e8")  # Original color
        player.tracks[track_index]['file_label'].config(bg="#e8e8e8")

def toggle_rec_enable(player, track_index, enabled):
    """
    Toggle record enable for a track
    
    Args:
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
        enabled (bool): Whether to enable recording
    """
    player.tracks[track_index]['rec_enable'] = bool(enabled)
    print(f"Track {track_index+1} record enable: {'ON' if enabled else 'OFF'}")

def clear_track(player, track_index):
    """
    Clear a track's loaded audio and reset its UI
    
    Args:
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
    """
    if player.tracks[track_index]['loaded']:
        # Ask for confirmation if a track is loaded
        if messagebox.askyesno("Confirm Clear", f"Are you sure you want to clear Track {track_index+1}?"):
            # Reset track data
            player.tracks[track_index]['file_path'] = None
            player.tracks[track_index]['loaded'] = False
            player.tracks[track_index]['audio_data'] = None
            player.tracks[track_index]['length'] = 0
            
            # Reset UI elements
            player.tracks[track_index]['file_label'].config(text="Drag audio file here or click Load File")
            
            # Update longest track length if needed
            player.audio_engine.update_longest_track_length()
            
            # Reset position if all tracks are now empty
            if not any(track['loaded'] for track in player.tracks):
                player.position = 0
                player.position_var.set(0)

def add_normalize_button(player, track_index):
    """
    Add a normalize button to a track after recording
    
    Args:
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
    """
    if track_index < 0 or track_index >= len(player.tracks):
        return
    
    # Get the track header
    track_frame = player.tracks[track_index]['drop_target'].master.master
    for child in track_frame.winfo_children():
        if isinstance(child, tk.Frame):
            track_header = child
            break
    else:
        return  # Track header not found
    
    # Check if a normalize button already exists and remove it
    if 'normalize_button' in player.tracks[track_index]:
        if player.tracks[track_index]['normalize_button'].winfo_exists():
            player.tracks[track_index]['normalize_button'].destroy()
    
    # Create and add normalize button
    normalize_button = tk.Button(
        track_header,
        text="Normalize",
        bg="#b0e0e6",  # Light blue
        command=lambda: show_normalize_dialog(player, track_index)
    )
    normalize_button.pack(side=tk.RIGHT, padx=(0, 5))
    
    # Store button reference
    player.tracks[track_index]['normalize_button'] = normalize_button