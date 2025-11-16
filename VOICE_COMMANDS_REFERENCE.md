# VoiceMIX 66 - Complete Voice Command Reference

All functionality in VoiceMIX 66 is voice-operable. This document lists all supported voice commands.

## 🎙️ Device Selection

### Input Device (Microphone)
- **"set input device to [device name]"**
- **"change input to [device name]"**
- **"select microphone [device name]"**
- **"set input device"** (lists available devices)

**Examples:**
- "set input device to USB Microphone"
- "change input to device 1"
- "select microphone"

### Output Device (Speakers/Headphones)
- **"set output device to [device name]"**
- **"change output to [device name]"**
- **"select speakers [device name]"**
- **"set output device"** (lists available devices)

**Examples:**
- "set output device to Speakers"
- "change output to headphones"
- "select output device"

## 📁 File I/O

### Load Track
- **"load [track name] [file path]"** (with file path)
- **"load [track name]"** (opens file dialog)
- **"import [track name] [file path]"**
- **"open [track name] [file path]"**

**Examples:**
- "load vocals test_assets/HC-Vox_A168.wav"
- "load track 1" (opens file browser)
- "import drums test_assets/HC-Drums_168.wav"
- "open guitar"

### Export/Mixdown
- **"export mixdown"**
- **"export to [file path]"**
- **"render mixdown"**
- **"save mix to [file path]"**
- **"bounce mixdown"**

**Examples:**
- "export mixdown"
- "export to mymix.wav"
- "render mixdown"
- "save mix to output.flac"

## 🎛️ Transport Controls

### Playback
- **"play"**
- **"start"**
- **"resume"**

### Pause
- **"pause"**

### Stop
- **"stop"**
- **"halt"**

### Seek/Scrub
- **"seek to [time]"**
- **"go to [time]"**
- **"jump to [time]"**
- **"scrub to [time]"**

**Time Formats:**
- Seconds: "seek to 30" or "seek to 30 seconds"
- MM:SS: "go to 1:30"
- HH:MM:SS: "jump to 1:30:45"

**Examples:**
- "seek to 30 seconds"
- "go to 1:30"
- "jump to 0:45"

## 🔊 Track Controls

### Volume/Gain
- **"set [track] volume to [value]dB"**
- **"set [track] gain to [value]dB"**
- **"increase [track] volume"**
- **"decrease [track] volume"**
- **"raise [track] level"**
- **"lower [track] level"**

**Examples:**
- "set vocals volume to -3dB"
- "increase drums volume"
- "set track 1 gain to 6dB"
- "lower bass volume"

### Pan
- **"pan [track] left"**
- **"pan [track] right"**
- **"pan [track] center"**
- **"set [track] pan to [value]"**

**Examples:**
- "pan vocals left"
- "pan drums right"
- "pan track 1 center"
- "set guitar pan to -0.5"

### Mute/Unmute
- **"mute [track]"**
- **"unmute [track]"**
- **"silence [track]"**
- **"turn off [track]"**
- **"enable [track]"**

**Examples:**
- "mute vocals"
- "unmute drums"
- "silence track 1"
- "turn on bass"

### Solo/Unsolo
- **"solo [track]"**
- **"unsolo [track]"**
- **"isolate [track]"**
- **"only [track]"**
- **"all tracks"** (unsolo all)

**Examples:**
- "solo vocals"
- "unsolo drums"
- "isolate track 1"
- "all tracks"

## 🎚️ Master Bus

### Master Volume
- **"set master volume to [value]dB"**
- **"master volume [value]dB"**
- **"increase master volume"**
- **"decrease master volume"**
- **"raise master volume"**
- **"lower master volume"**

**Examples:**
- "set master volume to -3dB"
- "master volume +6dB"
- "increase master volume"
- "decrease master volume by 3dB"

## 🎛️ Effects (1960s-Authentic)

### Add Effect
- **"add [effect] to [track]"**
- **"apply [effect] to [track]"**
- **"insert [effect] on [track]"**

**Available Effects:**
- Reverb
- Compressor
- Gain
- Distortion (Saturation)
- Highpass
- Lowpass

**Examples:**
- "add reverb to vocals"
- "apply compressor to track 1"
- "insert distortion on guitar"

### Remove Effect
- **"remove [effect] from [track]"**
- **"delete [effect] from [track]"**
- **"take off [effect] from [track]"**

**Examples:**
- "remove reverb from vocals"
- "delete compressor from track 1"
- "take off distortion from guitar"

### Set Effect Parameters
- **"set [effect] [parameter] to [value] on [track]"**
- **"adjust [effect] [parameter] to [value] on [track]"**
- **"increase [effect] [parameter] on [track]"**
- **"decrease [effect] [parameter] on [track]"**

**Parameters:**

**Reverb:**
- Room size (0.0 - 1.0)
- Examples: "set reverb room size to 0.7 on vocals"

**Compressor:**
- Threshold (dB, typically -40 to 0)
- Ratio (typically 1.0 - 20.0)
- Examples: "set compressor threshold to -15dB on vocals", "set compressor ratio to 8 on track 1"

**Gain:**
- Gain (dB, typically -60 to +60)
- Examples: "set gain to 3dB on vocals"

**Distortion:**
- Drive (dB, typically 0 - 40)
- Examples: "set distortion drive to 15dB on guitar", "increase saturation on guitar"

**Filters (Highpass/Lowpass):**
- Cutoff frequency (Hz, typically 20 - 20000)
- Examples: "set highpass cutoff to 100Hz on bass", "set lowpass frequency to 8000Hz"

**Examples:**
- "set reverb room size to 0.8 on vocals"
- "increase compressor ratio on track 1"
- "decrease distortion drive on guitar"
- "set highpass cutoff to 100Hz on bass"

## 📝 Track Names

Tracks can be referenced by name or number:
- **Track 1**: "vocals", "voice", "vox", "singer", "track1", "track 1"
- **Track 2**: "drums", "drum", "kit", "track2", "track 2"
- **Track 3**: "bass", "bals", "base", "track3", "track 3"
- **Track 4**: "guitar", "git", "axe", "track4", "track 4"

## 💡 Tips

1. **Natural Language**: Speak naturally - the parser understands various phrasings
2. **Device Names**: Use partial device names - fuzzy matching will find the closest match
3. **File Loading**: Say "load [track]" without a file path to open a file browser
4. **Relative Changes**: Use "increase"/"decrease" for relative parameter changes
5. **Time Formats**: Supports seconds, MM:SS, and HH:MM:SS formats

## 🎯 Complete Voice Control

**All functionality is voice-operable:**
- ✅ Device selection (input/output)
- ✅ File loading (with file browser)
- ✅ Transport controls (play/pause/stop/seek)
- ✅ Track controls (volume/pan/mute/solo)
- ✅ Master bus
- ✅ Effects (add/remove/parameter adjustment)
- ✅ Export/mixdown

No mouse or keyboard required for mixing operations!

