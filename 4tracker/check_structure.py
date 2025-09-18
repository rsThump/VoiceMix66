"""
Check the project structure and ensure directories exist
"""
import os
import sys

def check_structure():
    """Check if all required directories and files exist"""
    # Base directory is the directory containing this script
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Ensure directories exist
    directories = [
        os.path.join(base_dir, 'utils'),
        os.path.join(base_dir, 'ui')
    ]
    
    for directory in directories:
        if not os.path.exists(directory):
            print(f"Creating directory: {directory}")
            os.makedirs(directory)
    
    # Check for required files
    required_files = [
        # Base files
        os.path.join(base_dir, 'main.py'),
        os.path.join(base_dir, 'player.py'),
        os.path.join(base_dir, 'recording.py'),
        os.path.join(base_dir, 'audio_engine.py'),
        
        # Utils files
        os.path.join(base_dir, 'utils', '__init__.py'),
        os.path.join(base_dir, 'utils', 'audio_utils.py'),
        os.path.join(base_dir, 'utils', 'file_utils.py'),
        os.path.join(base_dir, 'utils', 'session.py'),
        os.path.join(base_dir, 'utils', 'voice_utils.py'),
        
        # UI files
        os.path.join(base_dir, 'ui', '__init__.py'),
        os.path.join(base_dir, 'ui', 'components.py'),
        os.path.join(base_dir, 'ui', 'dialogs.py'),
        os.path.join(base_dir, 'ui', 'track_ui.py')
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print("Missing files:")
        for file_path in missing_files:
            print(f"  - {os.path.relpath(file_path, base_dir)}")
        return False
    else:
        print("All required files exist!")
        return True

if __name__ == "__main__":
    check_structure()