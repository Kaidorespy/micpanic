"""MicPanic - One hotkey to kill your mic. That's it."""

import json
import sys
import threading
import time
from ctypes import cast, POINTER
from pathlib import Path
from comtypes import CLSCTX_ALL, CoInitialize, CoUninitialize
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import pystray
from PIL import Image, ImageDraw
import keyboard

# Config
CONFIG_FILE = Path(__file__).parent / "config.json"
DEFAULT_HOTKEY = "f10"
HOLD_THRESHOLD = 1.0  # seconds to trigger push-to-talk mode


def load_config():
    """Load config from file."""
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except:
            pass
    return {"hotkey": DEFAULT_HOTKEY, "overlay_x": None, "overlay_y": None}


def save_config(config):
    """Save config to file."""
    CONFIG_FILE.write_text(json.dumps(config, indent=2))


class MicPanic:
    def __init__(self):
        self.config = load_config()
        self.hotkey = self.config.get("hotkey", DEFAULT_HOTKEY)
        self.overlay_x = self.config.get("overlay_x")
        self.overlay_y = self.config.get("overlay_y")
        self.muted = False
        self.running = True
        self.tray = None
        self.endpoint = None
        self.mute_overlay = None
        self.overlay_thread = None
        # Push-to-talk state
        self.key_press_time = None
        self.ptt_mode = False
        self._init_audio()
        self._create_tray()

    def _init_audio(self):
        """Initialize audio endpoint for microphone."""
        CoInitialize()
        devices = AudioUtilities.GetMicrophone()
        if devices is None:
            print("No microphone found!")
            sys.exit(1)

        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        self.endpoint = cast(interface, POINTER(IAudioEndpointVolume))
        self.muted = bool(self.endpoint.GetMute())

    def _set_mute(self, muted):
        """Set microphone mute state."""
        try:
            self.muted = muted
            self.endpoint.SetMute(self.muted, None)
            self._update_tray()
            self._update_overlay()
        except Exception as e:
            print(f"Error setting mute: {e}")

    def _toggle_mute(self):
        """Toggle microphone mute state."""
        self._set_mute(not self.muted)

    def _update_overlay(self):
        """Show persistent overlay when muted, hide when unmuted."""
        if self.muted:
            if self.overlay_thread is None or not self.overlay_thread.is_alive():
                self.overlay_thread = threading.Thread(target=self._show_mute_overlay, daemon=True)
                self.overlay_thread.start()
        else:
            self._hide_overlay()
            threading.Thread(target=self._show_live_flash, daemon=True).start()

    def _show_mute_overlay(self):
        """Show persistent, draggable mute overlay."""
        import tkinter as tk

        self.mute_overlay = tk.Tk()
        root = self.mute_overlay
        root.overrideredirect(True)
        root.attributes('-topmost', True)
        root.attributes('-alpha', 0.85)

        w, h = 180, 60
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()

        # Use saved position or center
        if self.overlay_x is not None and self.overlay_y is not None:
            x, y = self.overlay_x, self.overlay_y
        else:
            x = (screen_w - w) // 2
            y = (screen_h - h) // 2

        root.geometry(f"{w}x{h}+{x}+{y}")

        bg = "#dc2626"
        root.configure(bg=bg)
        label = tk.Label(
            root,
            text="MIC MUTED",
            font=("Segoe UI", 18, "bold"),
            fg="white",
            bg=bg,
            cursor="fleur"  # Move cursor
        )
        label.pack(expand=True, fill='both')

        # Drag functionality
        def start_drag(event):
            root._drag_x = event.x
            root._drag_y = event.y

        def do_drag(event):
            x = root.winfo_x() + event.x - root._drag_x
            y = root.winfo_y() + event.y - root._drag_y
            root.geometry(f"+{x}+{y}")

        def end_drag(event):
            # Save position
            self.overlay_x = root.winfo_x()
            self.overlay_y = root.winfo_y()
            self.config["overlay_x"] = self.overlay_x
            self.config["overlay_y"] = self.overlay_y
            save_config(self.config)

        label.bind('<Button-1>', start_drag)
        label.bind('<B1-Motion>', do_drag)
        label.bind('<ButtonRelease-1>', end_drag)

        root.mainloop()

    def _hide_overlay(self):
        """Hide the mute overlay."""
        if self.mute_overlay:
            try:
                self.mute_overlay.after(0, self.mute_overlay.destroy)
            except:
                pass
            self.mute_overlay = None

    def _show_live_flash(self):
        """Show brief flash when unmuted."""
        import tkinter as tk

        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes('-topmost', True)
        root.attributes('-alpha', 0.85)

        w, h = 180, 60
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()

        # Use saved position or center
        if self.overlay_x is not None and self.overlay_y is not None:
            x, y = self.overlay_x, self.overlay_y
        else:
            x = (screen_w - w) // 2
            y = (screen_h - h) // 2

        root.geometry(f"{w}x{h}+{x}+{y}")

        bg = "#22c55e"
        root.configure(bg=bg)
        label = tk.Label(
            root,
            text="MIC LIVE",
            font=("Segoe UI", 18, "bold"),
            fg="white",
            bg=bg
        )
        label.pack(expand=True)
        root.after(600, root.destroy)
        root.mainloop()

    def _show_hotkey_dialog(self):
        """Show dialog to capture new hotkey."""
        threading.Thread(target=self._hotkey_dialog_thread, daemon=True).start()

    def _hotkey_dialog_thread(self):
        """Hotkey capture dialog in separate thread."""
        import tkinter as tk

        root = tk.Tk()
        root.title("Set Hotkey")
        root.geometry("280x120")
        root.resizable(False, False)
        root.attributes('-topmost', True)
        root.configure(bg="#1f1f1f")

        root.update_idletasks()
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        x = (screen_w - 280) // 2
        y = (screen_h - 120) // 2
        root.geometry(f"280x120+{x}+{y}")

        label = tk.Label(
            root,
            text=f"Current: {self.hotkey.upper()}\n\nPress any key...",
            font=("Segoe UI", 12),
            fg="white",
            bg="#1f1f1f"
        )
        label.pack(expand=True)

        def on_key(event):
            new_key = event.keysym.lower()
            if new_key in ('escape',):
                root.destroy()
                return

            self.hotkey = new_key
            self.config["hotkey"] = new_key
            save_config(self.config)

            keyboard.unhook_all()
            self._register_hotkey()
            self._rebuild_tray()

            label.config(text=f"Set to: {new_key.upper()}\n\nClosing...")
            root.after(800, root.destroy)

        root.bind('<Key>', on_key)
        root.focus_force()
        root.mainloop()

    def _create_icon(self, muted: bool) -> Image.Image:
        """Create tray icon."""
        size = 64
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        color = "#dc2626" if muted else "#22c55e"
        outline = "#ffffff"

        draw.rounded_rectangle([20, 8, 44, 38], radius=8, fill=color, outline=outline, width=2)
        draw.arc([16, 28, 48, 52], 0, 180, fill=outline, width=2)
        draw.line([32, 52, 32, 58], fill=outline, width=2)
        draw.line([24, 58, 40, 58], fill=outline, width=2)

        if muted:
            draw.line([12, 12, 52, 52], fill="#ffffff", width=4)
            draw.line([12, 12, 52, 52], fill="#dc2626", width=2)

        return img

    def _create_menu(self):
        """Create tray menu."""
        return pystray.Menu(
            pystray.MenuItem("MicPanic", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                lambda item: "Muted" if self.muted else "Live",
                self._on_toggle,
                default=True
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(f"Hotkey: {self.hotkey.upper()}", None, enabled=False),
            pystray.MenuItem("Set Hotkey...", self._show_hotkey_dialog),
            pystray.MenuItem("Hold = Push-to-Talk", None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit", self._quit)
        )

    def _create_tray(self):
        """Create system tray icon."""
        icon = self._create_icon(self.muted)
        status = "Muted" if self.muted else "Live"
        self.tray = pystray.Icon("MicPanic", icon, f"MicPanic - {status}", self._create_menu())

    def _rebuild_tray(self):
        """Rebuild tray menu after hotkey change."""
        if self.tray:
            self.tray.menu = self._create_menu()

    def _update_tray(self):
        """Update tray icon and tooltip."""
        if self.tray:
            self.tray.icon = self._create_icon(self.muted)
            status = "Muted" if self.muted else "Live"
            self.tray.title = f"MicPanic - {status}"

    def _on_toggle(self):
        """Menu click handler."""
        self._toggle_mute()

    def _on_hotkey_down(self, event):
        """Handle hotkey press down."""
        if self.key_press_time is None:
            self.key_press_time = time.time()
            # Start a thread to check for hold
            threading.Thread(target=self._check_hold, daemon=True).start()

    def _check_hold(self):
        """Check if key is being held for push-to-talk."""
        time.sleep(HOLD_THRESHOLD)
        if self.key_press_time is not None:
            # Key still held after threshold - enter PTT mode
            self.ptt_mode = True
            # Unmute for push-to-talk
            if self.muted:
                self._set_mute(False)

    def _on_hotkey_up(self, event):
        """Handle hotkey release."""
        if self.key_press_time is None:
            return

        held_duration = time.time() - self.key_press_time
        self.key_press_time = None

        if self.ptt_mode:
            # Was in PTT mode - mute on release
            self.ptt_mode = False
            self._set_mute(True)
        elif held_duration < HOLD_THRESHOLD:
            # Quick press - toggle
            self._toggle_mute()

    def _register_hotkey(self):
        """Register the hotkey handlers."""
        keyboard.on_press_key(self.hotkey, self._on_hotkey_down)
        keyboard.on_release_key(self.hotkey, self._on_hotkey_up)

    def _quit(self):
        """Clean exit."""
        self.running = False
        self._hide_overlay()
        keyboard.unhook_all()
        CoUninitialize()
        if self.tray:
            self.tray.stop()
        sys.exit(0)

    def run(self):
        """Run the app."""
        self._register_hotkey()
        print(f"MicPanic running. Press {self.hotkey.upper()} to toggle mic.")
        print(f"Hold {self.hotkey.upper()} for {HOLD_THRESHOLD}s = push-to-talk")
        print(f"Current state: {'Muted' if self.muted else 'Live'}")

        if self.muted:
            self.overlay_thread = threading.Thread(target=self._show_mute_overlay, daemon=True)
            self.overlay_thread.start()

        self.tray.run()


if __name__ == "__main__":
    app = MicPanic()
    app.run()
