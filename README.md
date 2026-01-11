# BadApple MIDI for Single Buzzer

A conversion toolset for creating Bad Apple video and audio data optimized for single buzzer playback. The original MIDI version comes from this [repo](https://github.com/cnlohr/badderapple). This project has been edited to play well on a single buzzer.

## Overview

This project provides two conversion scripts:
- **Video Converter**: Converts video files to binary bitmap format (64x48 @ 10fps)
- **Audio Converter**: Converts MIDI files to binary audio format optimized for single buzzer playback

The edited MIDI file (`input.mid`) is included in this repository and is in the public domain - feel free to use it for any purpose. It has been optimized for single buzzer playback from the original Bad Apple MIDI.

## Requirements

- Python 3.8 or higher
- Dependencies (managed by `uv`):
  - `opencv-python>=4.8.0`
  - `numpy>=1.24.0`
  - `mido>=1.3.0`

## Installation

This project uses `uv` for dependency management. Install dependencies with:

```bash
uv sync
```

## Usage

### Video Conversion

Convert a video file to binary bitmap format:

```bash
uv run convert_video.py
```

**Input**: `input.mp4`  
**Outputs**:
- `processed.mp4` - Processed video (64x48, 10fps, binary)
- `video.bin` - Binary data file with LVGL header format

**Format**: Each frame is 64×48 pixels, converted to binary (black/white), packed into 384 bytes per frame, with an 8-byte LVGL image header prepended.

### Audio Conversion

Convert a MIDI file to binary audio format:

```bash
uv run convert_audio.py
```

**Input**: `input.mid`  
**Output**: `audio.bin` - Binary audio data for single buzzer

**Format**: Each entry contains:
- `uint8_t velocity` (0-100, mapped from MIDI 0-127)
- `uint16_t frequency` (in Hz, converted from MIDI note)
- `uint16_t delay` (in milliseconds)

Idle periods are represented as `velocity = 0`. The converter handles tempo changes and converts MIDI note numbers to frequencies using the standard formula: `frequency = 440 * 2^((note - 69) / 12)`.

## Output Files

- `video.bin` - Binary video data (LVGL format, 64×48 @ 10fps)
- `audio.bin` - Binary audio data (velocity, frequency, delay format)
- `processed.mp4` - Processed video output (for preview)

## Credits

Original Bad Apple MIDI from [cnlohr/badderapple](https://github.com/cnlohr/badderapple)
