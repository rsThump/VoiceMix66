"""
4Tracker - Optimized Entry Point
A simple 4-track audio recorder and player with improved performance
Entry point for the application
"""
import tkinter as tk
import sys
import os
import traceback

# Add parent directory to path to allow module imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import tkinterdnd2 for drag-and-drop support
try:
    from tkinterdnd2 import TkinterDnD
except ImportError:
    print("tkinterdnd2 not found. Please install it with 'pip install tkinterdnd2'")
    sys.exit(1)

# Import the player class
from player import FourTrackPlayer

def check_dependencies():
    """Check for required dependencies and provide helpful error messages"""
    missing_deps = []
    
    try:
        import pyaudio
    except ImportError:
        missing_deps.append("pyaudio")
    
    try:
        import numpy
    except ImportError:
        missing_deps.append("numpy")
    
    try:
        import pydub
    except ImportError:
        missing_deps.append("pydub")
    
    try:
        import tkinterdnd2
    except ImportError:
        missing_deps.append("tkinterdnd2")
    
    if missing_deps:
        print("Missing required dependencies:")
        for dep in missing_deps:
            print(f"  - {dep}")
        
        print("\nPlease install the missing dependencies with:")
        print(f"pip install {' '.join(missing_deps)}")
        
        # Additional help for PyAudio which can be tricky to install
        if "pyaudio" in missing_deps:
            print("\nNOTE: PyAudio can sometimes be difficult to install.")
            if sys.platform == "win32":
                print("For Windows, you may want to download a pre-built wheel from:")
                print("https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio")
            elif sys.platform == "darwin":
                print("For macOS, you may need to install portaudio first with:")
                print("brew install portaudio")
        
        return False
    
    return True

def handle_exception(exc_type, exc_value, exc_traceback):
    """Handle uncaught exceptions gracefully"""
    # Print the error and traceback to console
    print("An unhandled exception occurred:")
    traceback.print_exception(exc_type, exc_value, exc_traceback)
    
    # If we have a root window, show an error dialog
    try:
        if 'root' in globals() and root and root.winfo_exists():
            from tkinter import messagebox
            error_msg = f"{exc_type.__name__}: {exc_value}"
            messagebox.showerror("Application Error", 
                              f"An unexpected error occurred:\n\n{error_msg}\n\nPlease check the console for details.")
    except:
        pass  # If we can't show the dialog, at least we tried
    
    # Call the original exception handler
    sys.__excepthook__(exc_type, exc_value, exc_traceback)

def setup_error_handling():
    """Set up global error handling to catch and display exceptions"""
    sys.excepthook = handle_exception

def main():
    """Initialize and run the 4Tracker application"""
    global root  # Make root accessible to the exception handler
    
    # Set up error handling
    setup_error_handling()
    
    # Create the root window with drag-and-drop support
    root = TkinterDnD.Tk()
    
    # Set window title and icon (if available)
    root.title("4-Track Audio Player")
    
    # Try to set icon if it exists
    try:
        if os.path.exists("resources/icon.ico"):
            root.iconbitmap("resources/icon.ico")
    except Exception as e:
        print(f"Could not load icon: {e}")
    
    # Create the application instance
    app = FourTrackPlayer(root)
    
    # Start the main event loop
    root.mainloop()

if __name__ == "__main__":
    # Check for required dependencies
    if check_dependencies():
        # Start the application
        main()
    else:
        sys.exit(1)