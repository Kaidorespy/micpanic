# MicPanic

One hotkey to kill your mic. F10 and you're muted.

![Status](https://img.shields.io/badge/status-complete-green)
![Platform](https://img.shields.io/badge/platform-Windows-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## What It Does

Press **F10** to instantly mute/unmute your microphone system-wide.

**Features:**
- System tray icon shows mute status
- On-screen overlay appears when muted
- Push-to-talk mode: hold F10 to temporarily unmute
- Works with any app (Zoom, Discord, Teams, etc.)
- Configurable hotkey

## Installation

```bash
pip install -r requirements.txt
python main.py
```

## Usage

1. Run the app (sits in system tray)
2. Press **F10** to toggle mute
3. Hold **F10** for 1+ second to enter push-to-talk mode (unmutes while held)
4. Red overlay appears when muted so you know your status

## Configuration

Edit `config.json` in the app folder:

```json
{
  "hotkey": "f10",
  "overlay_x": null,
  "overlay_y": null
}
```

- `hotkey` - Change to any key (e.g., "f9", "ctrl+m")
- `overlay_x/y` - Position of the mute indicator (null = auto)

## Status

**Complete** - Tested and working.

## Why

Because alt-tabbing to find the mute button during a meeting panic is not acceptable. F10 and done.

## Requirements

- Windows
- Python 3.8+
- `pycaw` (Windows audio control)
- `pystray`
- `pillow`
- `keyboard`
- `comtypes`

## License

MIT
