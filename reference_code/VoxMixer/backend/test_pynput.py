from pynput import keyboard
from pystray import Icon as icon, Menu as menu, MenuItem as item
from PIL import Image, ImageDraw

# Dummy pystray setup (doesn't need to do anything)
width = 200
height = 200
color1 = (0, 255, 0)  # Green
color2 = (0, 0, 255)  # Blue
image = Image.new('RGB', (width, height), color1)
dc = ImageDraw.Draw(image)
dc.rectangle((width // 2, 0, width, height // 2), fill=color2)
dc.rectangle((0, height // 2, width // 2, height), fill=color2)

def on_clicked(icon, item):
  icon.stop()

#This line is the key to getting pynput to work
icon('test', image, menu=menu(item('Quit', on_clicked))).run()


def on_press(key):
    print(f"Key pressed: {key}")

def on_release(key):
    print(f"Key released: {key}")

with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
    listener.join()