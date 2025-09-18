"""
4Tracker - Optimized Audio Utilities Module
Audio processing utilities that can be used across the application
Provides optimized versions of audio processing functions
"""
import numpy as np
from pydub import AudioSegment
import threading

# Cache for audio processing results
_volume_gain_cache = {}
_level_cache = {}
_cache_lock = threading.Lock()

def normalize_audio(audio, target_dbfs=-3.0):
    """
    Normalize audio to a target dBFS level with improved performance
    
    Args:
        audio (AudioSegment): The audio to normalize
        target_dbfs (float): Target dBFS level
        
    Returns:
        tuple: (normalized_audio, level_name)
    """
    if not audio:
        return None, "None"
    
    # Find the peak amplitude
    peak_amplitude = float(audio.max)
    
    # Current dBFS
    current_dbfs = 20 * np.log10(peak_amplitude / 32767.0) if peak_amplitude > 0 else -float('inf')
    
    # Calculate the gain needed
    gain_db = target_dbfs - current_dbfs
    
    # Apply the gain
    normalized_audio = audio.apply_gain(gain_db)
    
    # Determine level name based on target
    if target_dbfs >= -2.0:
        level_name = "High"
    elif target_dbfs >= -4.0:
        level_name = "Med"
    else:
        level_name = "Low"
    
    return normalized_audio, level_name

def calculate_volume_gain(volume, global_volume=1.0):
    """
    Calculate volume gain factor with caching
    
    Args:
        volume (float): Track volume (0.0 to 1.0)
        global_volume (float): Master volume (0.0 to 1.0)
        
    Returns:
        float: Volume gain factor
    """
    # Check cache first
    cache_key = f"{volume:.3f}_{global_volume:.3f}"
    
    with _cache_lock:
        if cache_key in _volume_gain_cache:
            return _volume_gain_cache[cache_key]
    
    # Calculate volume factor
    effective_volume = volume * global_volume
    if effective_volume <= 0.001:  # Avoid log(0)
        volume_factor = 0.0
    else:
        volume_db = 20 * np.log10(effective_volume)
        volume_factor = 10 ** (volume_db / 20)
    
    # Cache the result
    with _cache_lock:
        _volume_gain_cache[cache_key] = volume_factor
    
    return volume_factor

def calculate_pan_factors(pan):
    """
    Calculate left and right channel factors for panning
    
    Args:
        pan (float): Pan setting (0.0 = left, 0.5 = center, 1.0 = right)
        
    Returns:
        tuple: (left_factor, right_factor)
    """
    # Left channel factor (full volume at pan=0, decreasing to pan=0.5, then decreasing faster)
    left_factor = min(2.0 - pan * 2.0, 1.0) if pan >= 0.5 else 1.0
    
    # Right channel factor (full volume at pan=1, decreasing to pan=0.5, then decreasing faster)
    right_factor = min(pan * 2.0, 1.0) if pan <= 0.5 else 1.0
    
    return left_factor, right_factor

def apply_track_settings_fast(samples, volume, pan, global_volume=1.0):
    """
    Apply volume and pan settings to audio samples directly
    This is faster than applying to AudioSegment
    
    Args:
        samples (numpy.ndarray): Audio samples array
        volume (float): Track volume (0.0 to 1.0)
        pan (float): Pan setting (0.0 = left, 0.5 = center, 1.0 = right)
        global_volume (float): Master volume (0.0 to 1.0)
        
    Returns:
        numpy.ndarray: Processed audio samples
    """
    # Calculate volume factor
    volume_factor = calculate_volume_gain(volume, global_volume)
    
    # If volume is effectively 0, return silent samples
    if volume_factor <= 0.001:
        return np.zeros_like(samples)
    
    # Calculate pan factors
    left_factor, right_factor = calculate_pan_factors(pan)
    
    # Apply volume (with proper typing to avoid overflow)
    samples = samples.astype(np.float32)
    samples = samples * volume_factor
    
    # If stereo, apply pan (assumes interleaved stereo samples: LRLRLR...)
    if len(samples.shape) == 1 and samples.size > 1:  # Interleaved stereo
        # Apply panning to left channel (even indices)
        samples[0::2] = samples[0::2] * left_factor
        
        # Apply panning to right channel (odd indices)
        samples[1::2] = samples[1::2] * right_factor
    
    # Convert back to int16 with clipping prevention
    samples = np.clip(samples, -32768, 32767).astype(np.int16)
    
    return samples

def mix_samples_fast(sample_arrays, prevent_clipping=True):
    """
    Mix multiple sample arrays together efficiently
    
    Args:
        sample_arrays (list): List of numpy arrays containing audio samples
        prevent_clipping (bool): Whether to prevent clipping by scaling
        
    Returns:
        numpy.ndarray: Mixed audio samples
    """
    if not sample_arrays:
        return None
    
    if len(sample_arrays) == 1:
        return sample_arrays[0]
    
    # Get shape/size of first non-None array to initialize mix_buffer
    mix_shape = None
    dtype = np.int16
    
    for arr in sample_arrays:
        if arr is not None and arr.size > 0:
            mix_shape = arr.shape
            dtype = arr.dtype
            break
    
    if mix_shape is None:
        return None
    
    # Create mix buffer with enough headroom
    mix_buffer = np.zeros(mix_shape, dtype=np.int32)
    
    # Add each array to the mix buffer
    for arr in sample_arrays:
        if arr is not None and arr.size > 0:
            # Make sure array is compatible size
            if arr.shape == mix_shape:
                # Add to mix buffer
                mix_buffer = np.add(mix_buffer, arr.astype(np.int32), dtype=np.int32)
    
    # Prevent clipping if requested
    if prevent_clipping:
        max_val = np.max(np.abs(mix_buffer))
        if max_val > 32767:  # Max value for 16-bit audio
            # Calculate scaling factor
            scale = 32767.0 / max_val
            # Apply scaling
            mix_buffer = (mix_buffer * scale).astype(np.int16)
        else:
            # Just convert back to int16
            mix_buffer = mix_buffer.astype(np.int16)
    else:
        # Clip values that exceed 16-bit range
        mix_buffer = np.clip(mix_buffer, -32768, 32767).astype(np.int16)
    
    return mix_buffer

def resample_audio(audio, target_sample_rate=44100):
    """
    Resample audio to a target sample rate efficiently
    
    Args:
        audio (AudioSegment): The audio to resample
        target_sample_rate (int): Target sample rate in Hz
        
    Returns:
        AudioSegment: Resampled audio
    """
    if audio is None:
        return None
        
    if audio.frame_rate == target_sample_rate:
        return audio
    
    return audio.set_frame_rate(target_sample_rate)

def ensure_stereo(audio):
    """
    Ensure audio is stereo (2 channels)
    
    Args:
        audio (AudioSegment): The audio to process
        
    Returns:
        AudioSegment: Stereo audio
    """
    if audio is None:
        return None
        
    if audio.channels == 2:
        return audio
    
    return audio.set_channels(2)

def get_audio_levels(audio, num_segments=10, cache_key=None):
    """
    Get level information from an audio segment for visualization with caching
    
    Args:
        audio (AudioSegment): The audio to analyze
        num_segments (int): Number of level segments to return
        cache_key (str): Optional key for caching results
        
    Returns:
        list: List of audio level values (0.0 to 1.0)
    """
    # Try to get from cache if we have a key
    if cache_key is not None:
        with _cache_lock:
            if cache_key in _level_cache:
                return _level_cache[cache_key]
    
    if audio is None or len(audio) == 0:
        return [0] * num_segments
    
    # Split audio into chunks
    chunk_length = len(audio) // num_segments
    if chunk_length == 0:
        return [0] * num_segments
    
    # Get samples
    samples = np.array(audio.get_array_of_samples())
    if audio.channels == 2:
        # For stereo, reshape and take the average of left/right
        samples = samples.reshape(-1, 2)
        samples = np.mean(samples, axis=1)
    
    # Calculate RMS levels for each chunk
    levels = []
    for i in range(num_segments):
        start = i * chunk_length
        end = start + chunk_length
        if end > len(samples):
            end = len(samples)
        
        if start >= len(samples):
            levels.append(0)
            continue
            
        chunk_samples = samples[start:end]
        if len(chunk_samples) == 0:
            levels.append(0)
            continue
            
        # Calculate RMS (root mean square) - standard way to measure audio levels
        rms = np.sqrt(np.mean(np.square(chunk_samples)))
        
        # Normalize to 0.0-1.0 range (assuming 16-bit audio with max value of 32767)
        normalized_level = min(1.0, rms / 32767.0)
        levels.append(normalized_level)
    
    # Cache the result if we have a key
    if cache_key is not None:
        with _cache_lock:
            _level_cache[cache_key] = levels
    
    return levels

def get_peak_level(audio, cache_key=None):
    """
    Get the peak level of an audio segment with caching
    
    Args:
        audio (AudioSegment): The audio to analyze
        cache_key (str): Optional key for caching results
        
    Returns:
        float: Peak level (0.0 to 1.0)
    """
    # Try to get from cache if we have a key
    if cache_key is not None:
        with _cache_lock:
            # Use a different section in the cache dictionary
            cache_dict = _level_cache.setdefault('peak', {})
            if cache_key in cache_dict:
                return cache_dict[cache_key]
    
    if audio is None or len(audio) == 0:
        return 0.0
    
    # Get samples
    samples = np.array(audio.get_array_of_samples())
    
    # Find the peak value
    peak = np.max(np.abs(samples))
    
    # Normalize to 0.0-1.0 range
    result = min(1.0, peak / 32767.0)
    
    # Cache the result if we have a key
    if cache_key is not None:
        with _cache_lock:
            cache_dict = _level_cache.setdefault('peak', {})
            cache_dict[cache_key] = result
    
    return result

def extract_audio_chunk(audio, start_ms, duration_ms, apply_crossfade=False, crossfade_ms=10):
    """
    Extract a chunk of audio with optional crossfading for smoother transitions
    
    Args:
        audio (AudioSegment): The audio to extract from
        start_ms (float): Start position in milliseconds
        duration_ms (float): Duration to extract in milliseconds
        apply_crossfade (bool): Whether to apply crossfading to chunk boundaries
        crossfade_ms (int): Crossfade duration in milliseconds
        
    Returns:
        AudioSegment: The extracted audio chunk
    """
    if audio is None or len(audio) == 0:
        return None
    
    # Ensure we don't go past the end of the audio
    if start_ms >= len(audio):
        return None
    
    # Calculate actual duration (might be shorter at the end)
    actual_duration = min(duration_ms, len(audio) - start_ms)
    
    # Extract the chunk
    chunk = audio[start_ms:start_ms + actual_duration]
    
    # Apply crossfading if requested and possible
    if apply_crossfade and crossfade_ms > 0 and crossfade_ms * 2 < actual_duration:
        # Create fade in effect at the start
        chunk = chunk.fade_in(crossfade_ms)
        
        # Create fade out effect at the end
        chunk = chunk.fade_out(crossfade_ms)
    
    return chunk

def clear_caches():
    """
    Clear all caches used by the audio utilities
    Should be called when track settings change significantly
    """
    with _cache_lock:
        _volume_gain_cache.clear()
        _level_cache.clear()