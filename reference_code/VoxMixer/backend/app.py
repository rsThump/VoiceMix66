from flask import Flask, send_from_directory, request
from flask_socketio import SocketIO
from pynput import keyboard
import ollama  # Re-enable Ollama
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
socketio = SocketIO(app, cors_allowed_origins="*")

# --- PTT Logic (Toggle) ---
ptt_active = False
ctrl_pressed = False
space_pressed = False

def on_press(key):
    print(f"on_press called with key: {key}")
    global ptt_active, ctrl_pressed, space_pressed
    if key == keyboard.Key.ctrl_l:
        ctrl_pressed = True
    elif key == keyboard.Key.space:
        space_pressed = True

    if ctrl_pressed and space_pressed:  # Toggle only when BOTH are pressed
        ptt_active = not ptt_active  # Toggle the state
        if ptt_active:
            print('PTT Activated')
            socketio.emit('ptt_activated')
        else:
            print('PTT Deactivated')
            socketio.emit('ptt_deactivated')

def on_release(key):
    print(f"on_release called with key: {key}")
    global ctrl_pressed, space_pressed
    if key == keyboard.Key.ctrl_l:
      ctrl_pressed = False
    if key == keyboard.Key.space:
      space_pressed = False

# --- Ollama Integration ---
def interact_with_ollama(user_input, model_name='mistral'):
    client = ollama.Client()
    try:
        stream = client.chat(model=model_name, messages=[{'role': 'user', 'content': user_input}], stream=True)
        for chunk in stream:
            if 'message' in chunk and 'content' in chunk['message']:
                response_piece = chunk['message']['content']
                socketio.emit('chat_response', {'message': response_piece})
    except Exception as e:
        print(f"Error interacting with Ollama: {e}")
        socketio.emit('chat_response', {'message': f"Error: {e}"})

# --- Flask Routes ---
@app.route('/')
def index():
    return send_from_directory('../frontend', 'index.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory('../frontend', filename)

@socketio.on('connect')
def handle_connect():
    print('Client connected')
    socketio.emit('chat_response', {'message': "Welcome! I'm ready to help you mix."})

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

@socketio.on('chat_message')
def handle_chat_message(data):
    user_message = data['message']
    print(f"Received message: {user_message}")
    interact_with_ollama(user_message)

if __name__ == '__main__':
    # Use pynput's Listener (no hotkey needed for toggle)
    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        listener.join()
    socketio.run(app, debug=True, port=5000, use_reloader=False)  # Disable the reloader