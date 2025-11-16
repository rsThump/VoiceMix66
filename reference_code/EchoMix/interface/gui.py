import gradio as gr

# Global state
track_fx = ["None"] * 4
master_fx = "None"
last_command = ""

# External trigger to refresh UI
def update_track_display(track_id, fx_type):
    global track_fx
    track_fx[track_id - 1] = fx_type
    if gui_refresh:
        gui_refresh()

def update_master_display(fx_type):
    global master_fx
    master_fx = fx_type
    if gui_refresh:
        gui_refresh()

def update_vu_meter(track_id, level):
    print(f"[GUI] Track {track_id} level: {level} (not shown in GUI yet)")

def show_last_command(cmd):
    global last_command
    last_command = cmd
    if gui_refresh:
        gui_refresh()

# GUI builder
def launch_gui():
    with gr.Blocks() as demo:
        gr.Markdown("""# EchoMix GUI (Dev Mode)""")

        track_boxes = []
        for i in range(4):
            track_box = gr.Textbox(label=f"Track {i+1} FX", value=track_fx[i], interactive=False)
            track_boxes.append(track_box)

        master_box = gr.Textbox(label="Master FX", value=master_fx, interactive=False)
        last_cmd_box = gr.Textbox(label="Last Command", value=last_command, interactive=False)

        def refresh_ui():
            for i in range(4):
                track_boxes[i].value = track_fx[i]
            master_box.value = master_fx
            last_cmd_box.value = last_command

        # Make it accessible to external functions
        global gui_refresh
        gui_refresh = refresh_ui

    demo.launch()

# Initialize the global callback to a no-op
gui_refresh = lambda: None
