"""
4Tracker - Optimized File Utilities Module
Handles file operations for audio files with improved performance
"""
import os
import tempfile
import datetime
import threading
from pydub import AudioSegment

# Cache for audio files to prevent reloading the same file
_audio_file_cache = {}
_cache_lock = threading.Lock()
_cache_size_limit = 10  # Maximum number of files to cache
import os
import tempfile
import datetime
import threading
from pydub import AudioSegment

# Cache for audio files to prevent reloading the same file
_audio_file_cache = {}
_cache_lock = threading.Lock()
_cache_size_limit = 10  # Maximum number of files to cache

def get_supported_formats():
    """
    Get a list of supported audio file formats
    
    Returns:
        tuple: (list of extensions, list of file type descriptions)
    """
    extensions = [".wav", ".mp3", ".ogg", ".flac", ".aiff"]
    descriptions = [
        ("WAV Files", "*.wav"),
        ("MP3 Files", "*.mp3"),
        ("OGG Files", "*.ogg"),
        ("FLAC Files", "*.flac"),
        ("AIFF Files", "*.aiff"),
        ("All Audio Files", "*.wav;*.mp3;*.ogg;*.flac;*.aiff"),
        ("All Files", "*.*")
    ]
    
    return extensions, descriptions

def create_temp_recording_file(track_index):
    """
    Create a temporary file path for recording
    
    Args:
        track_index (int): Index of the track
        
    Returns:
        str: Path to temporary file
    """
    # Create timestamp for file naming
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Create a temporary file for saving the recording
    temp_dir = os.path.join(tempfile.gettempdir(), "4tracker")
    
    # Create the directory if it doesn't exist
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)
    
    # Create the file path
    temp_file = os.path.join(
        temp_dir, f"track_{track_index+1}_recording_{timestamp}.wav"
    )
    
    return temp_file

def get_cache_key_for_file(file_path, sample_rate):
    """
    Generate a cache key for an audio file
    
    Args:
        file_path (str): Path to the audio file
        sample_rate (int): Target sample rate
        
    Returns:
        str: Cache key
    """
    # Use the file path, modification time, and sample rate as the cache key
    try:
        mod_time = os.path.getmtime(file_path)
        return f"{file_path}_{mod_time}_{sample_rate}"
    except:
        return f"{file_path}_{sample_rate}"

def load_audio_file(file_path, sample_rate=44100):
    """
    Load an audio file with caching and proper error handling
    
    Args:
        file_path (str): Path to the audio file
        sample_rate (int): Target sample rate
        
    Returns:
        tuple: (AudioSegment, error_message)
    """
    if not file_path or not os.path.exists(file_path):
        return None, "File not found"
    
    try:
        # Check if the file is a supported audio format
        _, ext = os.path.splitext(file_path)
        extensions, _ = get_supported_formats()
        if ext.lower() not in extensions:
            return None, f"Unsupported file format: {ext}"
        
        # Generate cache key
        cache_key = get_cache_key_for_file(file_path, sample_rate)
        
        # Check cache first
        with _cache_lock:
            if cache_key in _audio_file_cache:
                print(f"Using cached audio for {file_path}")
                return _audio_file_cache[cache_key], None
        
        # If not in cache, load the file
        print(f"Loading audio file: {file_path}")
        audio = AudioSegment.from_file(file_path)
        
        # Make sure audio is stereo and at our sample rate
        if audio.channels == 1:
            audio = audio.set_channels(2)
        
        if audio.frame_rate != sample_rate:
            audio = audio.set_frame_rate(sample_rate)
        
        # Cache the loaded audio
        with _cache_lock:
            # Manage cache size - remove oldest entries if needed
            if len(_audio_file_cache) >= _cache_size_limit:
                # Remove the first (oldest) item
                _audio_file_cache.pop(next(iter(_audio_file_cache)))
            
            # Add new item to cache
            _audio_file_cache[cache_key] = audio
        
        return audio, None
        
    except Exception as e:
        return None, str(e)

def scan_for_audio_files(directory):
    """
    Scan a directory for audio files
    
    Args:
        directory (str): Directory to scan
        
    Returns:
        list: List of audio file paths
    """
    if not directory or not os.path.exists(directory):
        return []
    
    extensions, _ = get_supported_formats()
    audio_files = []
    
    try:
        for root, _, files in os.walk(directory):
            for file in files:
                _, ext = os.path.splitext(file)
                if ext.lower() in extensions:
                    audio_files.append(os.path.join(root, file))
    except Exception as e:
        print(f"Error scanning directory: {e}")
    
    return audio_files

def clear_audio_cache():
    """Clear the audio file cache"""
    with _cache_lock:
        _audio_file_cache.clear()
        print("Audio file cache cleared")

def get_temp_directory():
    """Get the application's temporary directory, creating it if needed"""
    temp_dir = os.path.join(tempfile.gettempdir(), "4tracker")
    
    # Create the directory if it doesn't exist
    if not os.path.exists(temp_dir):
        os.makedirs(temp_dir)
    
    return temp_dir

def cleanup_temp_files(max_age_days=7):
    """
    Clean up old temporary files
    
    Args:
        max_age_days (int): Maximum age of files to keep in days
    
    Returns:
        int: Number of files deleted
    """
    temp_dir = get_temp_directory()
    if not os.path.exists(temp_dir):
        return 0
    
    # Calculate cutoff time
    cutoff_time = datetime.datetime.now() - datetime.timedelta(days=max_age_days)
    cutoff_timestamp = cutoff_time.timestamp()
    
    # Track count of deleted files
    deleted_count = 0
    
    try:
        for filename in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, filename)
            
            # Skip directories
            if os.path.isdir(file_path):
                continue
            
            # Check if file is old enough to delete
            try:
                file_timestamp = os.path.getmtime(file_path)
                if file_timestamp < cutoff_timestamp:
                    os.remove(file_path)
                    deleted_count += 1
            except:
                # Skip files we can't access or delete
                continue
    except Exception as e:
        print(f"Error cleaning up temp files: {e}")
    
    return deleted_count

def save_audio_file(audio_segment, file_path):
    """
    Save an audio segment to a file with optimized handling
    
    Args:
        audio_segment (AudioSegment): Audio to save
        file_path (str): Path to save the file
        
    Returns:
        tuple: (success, error_message)
    """
    if not audio_segment:
        return False, "No audio data to save"
    
    try:
        # Make sure the directory exists
        directory = os.path.dirname(file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
        
        # Get the file extension
        _, ext = os.path.splitext(file_path)
        format_name = ext.lower().lstrip('.')
        
        # Map some extensions to the correct format name
        format_map = {
            'aiff': 'aiff',
            'aif': 'aiff',
            'wav': 'wav',
            'wave': 'wav',
            'mp3': 'mp3',
            'ogg': 'ogg',
            'oga': 'ogg',
            'flac': 'flac'
        }
        
        # Use mapped format or default to wav
        export_format = format_map.get(format_name, 'wav')
        
        # Export the audio
        audio_segment.export(file_path, format=export_format)
        
        # Update the cache with the new file
        cache_key = get_cache_key_for_file(file_path, audio_segment.frame_rate)
        with _cache_lock:
            _audio_file_cache[cache_key] = audio_segment
        
        return True, None
        
    except Exception as e:
        return False, str(e)