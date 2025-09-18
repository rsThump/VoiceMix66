"""
4Tracker - UI Components Module
Reusable UI components for the application
"""
import tkinter as tk

def create_transport_controls(parent_frame, player):
    """
    Create compact transport control buttons
    
    Args:
        parent_frame (tk.Frame): Parent frame to place controls in
        player (FourTrackPlayer): Reference to the main player
        
    Returns:
        tk.Frame: The transport controls frame
    """
    transport_frame = tk.Frame(parent_frame, bg="#e0e0e0")
    transport_frame.pack(side=tk.LEFT, padx=5)
    
    # Create smaller buttons
    rewind_button = tk.Button(transport_frame, text="<<", width=3, command=player.rewind)
    rewind_button.grid(row=0, column=0, padx=2)
    
    play_button = tk.Button(transport_frame, text="Play", width=5, command=player.play)
    play_button.grid(row=0, column=1, padx=2)
    
    pause_button = tk.Button(transport_frame, text="Pause", width=5, command=player.pause)
    pause_button.grid(row=0, column=2, padx=2)
    
    stop_button = tk.Button(transport_frame, text="Stop", width=5, command=player.stop)
    stop_button.grid(row=0, column=3, padx=2)
    
    # Record button - make it wider
    record_button = tk.Button(
        transport_frame, 
        text="Rec\nArm",  # Two-line label
        width=7,         # Wider button
        bg="#ff8080",
        command=player.toggle_master_recording
    )
    record_button.grid(row=0, column=4, padx=2)
    
    ffwd_button = tk.Button(transport_frame, text=">>", width=3, command=player.fast_forward)
    ffwd_button.grid(row=0, column=5, padx=2)
    
    # Loop toggle
    loop_var = tk.IntVar(value=1 if player.loop_enabled else 0)
    loop_check = tk.Checkbutton(
        transport_frame, 
        text="Loop", 
        variable=loop_var,
        bg="#e0e0e0", 
        command=lambda: player.toggle_loop(loop_var.get())
    )
    loop_check.grid(row=0, column=6, padx=5)
    
    # Store references
    player.loop_var = loop_var
    transport_frame.record_button = record_button
    player.transport_controls = transport_frame
    
    return transport_frame

def create_session_controls(parent_frame, player):
    """
    Create session management controls (save/load)
    
    Args:
        parent_frame (tk.Frame): Parent frame to place controls in
        player (FourTrackPlayer): Reference to the main player
        
    Returns:
        tk.Frame: The session controls frame
    """
    session_frame = tk.Frame(parent_frame, bg="#e0e0e0")
    session_frame.pack(side=tk.LEFT, padx=20)
    
    save_session_button = tk.Button(
        session_frame, 
        text="Save Session", 
        command=lambda: player.session_manager.save_session()
    )
    save_session_button.grid(row=0, column=0, padx=5)
    
    load_session_button = tk.Button(
        session_frame, 
        text="Load Session", 
        command=lambda: player.session_manager.load_session()
    )
    load_session_button.grid(row=0, column=1, padx=5)
    
    return session_frame

def create_master_controls(parent_frame, player):
    """
    Create master volume controls
    
    Args:
        parent_frame (tk.Frame): Parent frame to place controls in
        player (FourTrackPlayer): Reference to the main player
        
    Returns:
        tk.Frame: The master controls frame
    """
    master_frame = tk.Frame(parent_frame, bg="#e0e0e0")
    master_frame.pack(side=tk.RIGHT, padx=10)
    
    tk.Label(master_frame, text="Master Volume:", bg="#e0e0e0").grid(row=0, column=0, sticky=tk.W)
    
    master_vol = tk.Scale(
        master_frame, 
        from_=0, 
        to=100, 
        orient=tk.HORIZONTAL, 
        length=200,
        command=lambda x: player.set_global_volume(float(x) / 100)
    )
    master_vol.set(player.global_volume * 100)
    master_vol.grid(row=0, column=1, padx=5)
    
    # Store reference in player for later access
    player.master_vol = master_vol
    
    return master_frame

def create_position_slider(parent, player):
    """
    Create a compact position/transport slider
    
    Args:
        parent (tk.Widget): Parent widget to place slider in
        player (FourTrackPlayer): Reference to the main player
        
    Returns:
        tk.Scale: The position slider
    """
    position_frame = tk.Frame(parent, bg="#e0e0e0", padx=5, pady=2)
    position_frame.pack(fill=tk.X)
    
    position_var = tk.DoubleVar()
    position_var.set(0)
    
    position_slider = tk.Scale(
        position_frame, 
        from_=0, 
        to=100, 
        orient=tk.HORIZONTAL,
        variable=position_var,
        # Removed the height parameter
        command=lambda x: player.seek_to_position(
            (float(x) / 100) * player.audio_engine.get_longest_track_length()
        )
    )
    position_slider.pack(fill=tk.X, expand=True)
    
    # Store references
    player.position_var = position_var
    player.position_slider = position_slider
    
    return position_slider

def create_track_volume_pan(parent_frame, player, track_index):
    """
    Create volume and pan controls for a track
    
    Args:
        parent_frame (tk.Frame): Parent frame to place controls in
        player (FourTrackPlayer): Reference to the main player
        track_index (int): Index of the track
        
    Returns:
        tk.Frame: The controls frame
    """
    controls_frame = tk.Frame(parent_frame, bg="#d0d0d0")
    controls_frame.pack(fill=tk.X, pady=5)
    
    # Volume control
    tk.Label(controls_frame, text="Volume:", bg="#d0d0d0").grid(row=0, column=0, sticky=tk.W)
    volume_scale = tk.Scale(
        controls_frame, 
        from_=0, 
        to=100, 
        orient=tk.HORIZONTAL, 
        length=200,
        command=lambda x: player.set_track_volume(track_index, float(x) / 100)
    )
    volume_scale.set(player.tracks[track_index]['volume'] * 100)
    volume_scale.grid(row=0, column=1, padx=5)
    player.tracks[track_index]['volume_scale'] = volume_scale
    
    # Pan control
    tk.Label(controls_frame, text="Pan:", bg="#d0d0d0").grid(row=0, column=2, sticky=tk.W)
    pan_scale = tk.Scale(
        controls_frame, 
        from_=0, 
        to=100, 
        orient=tk.HORIZONTAL, 
        length=200,
        command=lambda x: player.set_track_pan(track_index, float(x) / 100)
    )
    pan_scale.set(player.tracks[track_index]['pan'] * 100)
    pan_scale.grid(row=0, column=3, padx=5)
    player.tracks[track_index]['pan_scale'] = pan_scale
    
    # Mute/Solo buttons
    mute_var = tk.IntVar()
    mute_check = tk.Checkbutton(
        controls_frame, 
        text="Mute", 
        variable=mute_var, 
        bg="#d0d0d0",
        command=lambda: player.toggle_mute(track_index, mute_var.get())
    )
    mute_check.grid(row=0, column=4, padx=10)
    player.tracks[track_index]['mute_var'] = mute_var
    
    solo_var = tk.IntVar()
    solo_check = tk.Checkbutton(
        controls_frame, 
        text="Solo", 
        variable=solo_var, 
        bg="#d0d0d0",
        command=lambda: player.toggle_solo(track_index, solo_var.get())
    )
    solo_check.grid(row=0, column=5, padx=10)
    player.tracks[track_index]['solo_var'] = solo_var
    
    return controls_frame

def create_level_meter(parent_frame, width=20, height=100, bg_color="#d0d0d0"):
    """
    Create a vertical level meter for audio visualization
    
    Args:
        parent_frame (tk.Frame): Parent frame to place meter in
        width (int): Width of the meter
        height (int): Height of the meter
        bg_color (str): Background color
        
    Returns:
        dict: Dictionary with meter components
    """
    meter_frame = tk.Frame(parent_frame, bg=bg_color, width=width, height=height)
    
    # Create canvas for drawing the meter
    meter_canvas = tk.Canvas(meter_frame, width=width, height=height, bg="#222222", 
                            highlightthickness=0)
    meter_canvas.pack(fill=tk.BOTH, expand=True)
    
    # Create segments for the meter (from bottom to top: red, yellow, green)
    segment_height = height // 10
    
    # Green segments (bottom 60%)
    green_segments = []
    for i in range(6):
        seg = meter_canvas.create_rectangle(
            2, height - (i+1)*segment_height, width-2, height - i*segment_height,
            fill="#004400", outline="")
        green_segments.append(seg)
    
    # Yellow segments (next 30%)
    yellow_segments = []
    for i in range(3):
        seg = meter_canvas.create_rectangle(
            2, height - (i+7)*segment_height, width-2, height - (i+6)*segment_height,
            fill="#444400", outline="")
        yellow_segments.append(seg)
    
    # Red segment (top 10%)
    red_segment = meter_canvas.create_rectangle(
        2, 0, width-2, segment_height,
        fill="#440000", outline="")
    
    # Return components
    return {
        'frame': meter_frame,
        'canvas': meter_canvas,
        'green_segments': green_segments,
        'yellow_segments': yellow_segments,
        'red_segment': red_segment,
        'segment_height': segment_height,
        'total_segments': 10
    }

def update_level_meter(meter, level):
    """
    Update a level meter with a new level value
    
    Args:
        meter (dict): Level meter components from create_level_meter
        level (float): Level value (0.0 to 1.0)
    """
    if not meter:
        return
        
    # Clamp level between 0 and 1
    level = max(0.0, min(1.0, level))
    
    # Calculate how many segments to light
    active_segments = int(level * meter['total_segments'])
    
    # Update green segments
    for i, segment in enumerate(meter['green_segments']):
        if i < active_segments and i < len(meter['green_segments']):
            meter['canvas'].itemconfig(segment, fill="#00FF00")
        else:
            meter['canvas'].itemconfig(segment, fill="#004400")
    
    # Update yellow segments
    yellow_start = len(meter['green_segments'])
    for i, segment in enumerate(meter['yellow_segments']):
        if yellow_start + i < active_segments and i < len(meter['yellow_segments']):
            meter['canvas'].itemconfig(segment, fill="#FFFF00")
        else:
            meter['canvas'].itemconfig(segment, fill="#444400")
    
    # Update red segment
    red_start = yellow_start + len(meter['yellow_segments'])
    if red_start < active_segments:
        meter['canvas'].itemconfig(meter['red_segment'], fill="#FF0000")
    else:
        meter['canvas'].itemconfig(meter['red_segment'], fill="#440000")

def create_button(parent, text, command, width=None, height=None, bg="#e0e0e0", fg="black", 
                 padx=5, pady=2, side=tk.LEFT):
    """
    Create a standardized button
    
    Args:
        parent (tk.Widget): Parent widget
        text (str): Button text
        command (callable): Command to execute on click
        width (int, optional): Button width
        height (int, optional): Button height
        bg (str): Background color
        fg (str): Foreground (text) color
        padx, pady (int): Padding
        side (str): Pack side
        
    Returns:
        tk.Button: The created button
    """
    button = tk.Button(parent, text=text, command=command, bg=bg, fg=fg)
    if width:
        button.config(width=width)
    if height:
        button.config(height=height)
    button.pack(side=side, padx=padx, pady=pady)
    return button