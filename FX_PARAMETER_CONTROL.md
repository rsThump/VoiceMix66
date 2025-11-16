# FX Parameter Control via Voice Commands

VoiceMIX 66 now supports **full voice control of FX parameters**, demonstrating the power of LLM/STT to remove creative friction when mixing.

## Supported Effects & Parameters

### Reverb
- **Parameter**: `room_size` (0.0 - 1.0)
- **Natural Language**: "room size", "room", "size"

### Compressor
- **Parameters**:
  - `threshold_db` (dB, typically -40 to 0)
  - `ratio` (typically 1.0 - 20.0)
- **Natural Language**: "threshold", "threshold db", "ratio", "compression ratio"

### Gain
- **Parameter**: `gain_db` (dB, typically -60 to +60)
- **Natural Language**: "gain", "gain db", "gain decibels"

### Distortion (Saturation)
- **Parameter**: `drive_db` (dB, typically 0 - 40)
- **Natural Language**: "drive", "drive db", "saturation"

### Highpass Filter
- **Parameter**: `cutoff_frequency_hz` (Hz, typically 20 - 20000)
- **Natural Language**: "cutoff", "cutoff frequency", "frequency", "hz", "hertz"

### Lowpass Filter
- **Parameter**: `cutoff_frequency_hz` (Hz, typically 20 - 20000)
- **Natural Language**: "cutoff", "cutoff frequency", "frequency", "hz", "hertz"

## Voice Command Examples

### Absolute Parameter Setting
```
"set reverb room size to 0.7 on vocals"
"set compressor ratio to 8 on track 1"
"set distortion drive to 15dB on guitar"
"set highpass cutoff to 100Hz on bass"
"adjust reverb room size to 0.5 on vocals"
"change compressor threshold to -15dB on drums"
```

### Relative Parameter Changes
```
"increase reverb room size on vocals"
"decrease compressor ratio on track 1"
"raise distortion drive on guitar"
"lower highpass cutoff on bass"
"more reverb room size on vocals"
"less compressor threshold on drums"
```

### Combined Commands
```
"add reverb to vocals and set room size to 0.8"
"apply compressor to track 1 with ratio 4"
"add distortion to guitar and increase drive"
```

## How It Works

1. **Parser** (`voice_intent/parser.py`):
   - Detects effect names and parameter names from natural language
   - Extracts numeric values or relative change keywords
   - Maps natural language parameter names to actual parameter names

2. **Router** (`voice_intent/router.py`):
   - Handles relative changes (increase/decrease) by calculating from current values
   - Automatically adds effect if it doesn't exist when setting parameters
   - Updates FX chain in real-time

3. **FX Processor** (`audio_engine/fx_processor.py`):
   - Creates Pedalboard effects with custom parameters
   - Updates FX chains dynamically during playback
   - Maintains backward compatibility with string-only effect names

4. **State Management** (`core/state.py`):
   - Stores FX chains as list of config dicts: `[{"name": "reverb", "room_size": 0.7}, ...]`
   - Serializes/deserializes parameters for session persistence

## Technical Details

### Parameter Value Extraction
- Supports numeric values: `"to 0.7"`, `"to 8"`, `"to 15dB"`, `"to -20dB"`, `"to 100Hz"`
- Handles relative changes: `"increase"`, `"decrease"`, `"raise"`, `"lower"`
- Relative changes use intelligent defaults:
  - dB parameters: ±3dB
  - Ratio: ×1.5 or ÷1.5
  - Room size: ±0.1
  - Frequency: ×1.2 or ÷1.2

### Backward Compatibility
- Old sessions with string effect names (`["reverb", "compressor"]`) still work
- Automatically converts to dict format when parameters are set
- Default parameters used when effect added without parameters

## Example Workflow

```
1. "add reverb to vocals"
   → Adds reverb with default room_size=0.5

2. "set reverb room size to 0.8 on vocals"
   → Updates room_size to 0.8

3. "increase reverb room size on vocals"
   → Increases room_size from 0.8 to 0.9 (capped at 1.0)

4. "add compressor to vocals"
   → Adds compressor with default threshold_db=-20, ratio=4.0

5. "set compressor threshold to -15dB on vocals"
   → Updates threshold_db to -15.0

6. "decrease compressor ratio on vocals"
   → Decreases ratio from 4.0 to ~2.67
```

## Benefits

✅ **No mouse/keyboard needed** - Complete voice control of mixing  
✅ **Natural language** - Speak naturally, not command syntax  
✅ **Real-time updates** - Parameters change instantly during playback  
✅ **Session persistence** - All parameter settings saved automatically  
✅ **1960s authentic** - Only effects available in 1960s studios  

This feature demonstrates how LLM/STT can eliminate creative friction, allowing engineers to focus on the mix rather than the interface!

