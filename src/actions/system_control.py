"""Windows OS automation primitives ("Kairo's hands").

Every function here is designed to be called both by the Phase 1 command router
and by an LLM via tool/function calling in Phase 2.
"""

from __future__ import annotations

import ctypes
import subprocess
import time
import urllib.parse
import webbrowser
from datetime import datetime

import psutil
import pyautogui
import pygetwindow as gw

from src import config

# Safety kill switch: slam the mouse into the top-left corner to abort GUI actions.
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.08


def open_app(name: str) -> str:
    """Launch an application by friendly alias, URI, or executable name."""
    key = name.strip().lower()
    if not key:
        return "Please tell me which app to open."

    target = config.APP_ALIASES.get(key, key)
    try:
        subprocess.Popen(f'start "" "{target}"', shell=True)
        return f"Opening {name}."
    except Exception as exc:
        return f"I couldn't open {name}: {exc}"


def close_app(name: str) -> str:
    """Close running processes matching an app name or alias."""
    key = name.strip().lower()
    if not key:
        return "Please tell me which app to close."

    target_names = {
        proc.lower() for proc in config.PROCESS_ALIASES.get(key, (f"{key}.exe", key))
    }

    closed = 0
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            proc_name = (proc.info["name"] or "").lower()
            if proc_name in config.PROTECTED_PROCESSES:
                continue
            if proc_name in target_names or (
                len(key) >= 4 and key in proc_name and proc_name not in config.PROTECTED_PROCESSES
            ):
                proc.terminate()
                closed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if closed == 0:
        return f"I couldn't find a running process for {name}."
    return f"Closed {name}."


def _find_window(title_query: str | None):
    """Return the active window or first window whose title matches title_query."""
    if not title_query:
        return gw.getActiveWindow()

    query = title_query.strip().lower()
    matches = [w for w in gw.getAllWindows() if w.title and query in w.title.lower()]
    return matches[0] if matches else None


def window_action(action: str, title: str | None = None) -> str:
    """Minimize, maximize, restore, focus, or close a window."""
    win = _find_window(title)
    if win is None:
        return f"I couldn't find a window matching '{title}'." if title else "No active window found."

    label = win.title[:45] if win.title else "window"
    try:
        if action == "minimize":
            win.minimize()
            return f"Minimized {label}."
        if action == "maximize":
            win.maximize()
            return f"Maximized {label}."
        if action == "restore":
            win.restore()
            return f"Restored {label}."
        if action == "focus":
            if win.isMinimized:
                win.restore()
            win.activate()
            return f"Switched to {label}."
        if action == "close":
            win.close()
            return f"Closed {label}."
        return f"Unknown window action: {action}."
    except Exception as exc:
        return f"Couldn't {action} {label}: {exc}"


def open_settings(section: str = "home") -> str:
    """Open Windows Settings to a specific page."""
    key = section.strip().lower() or "home"
    uri = config.SETTINGS_URIS.get(key)
    if not uri:
        available = ", ".join(sorted({"bluetooth", "wifi", "display", "sound", "battery", "apps", "privacy", "updates"}))
        return f"I don't know the settings page '{section}'. Try: {available}."

    subprocess.Popen(f'start "" "{uri}"', shell=True)
    return "Opening Windows Settings." if key in {"home", "settings"} else f"Opening {key} settings."


def _get_volume_interface():
    """Return Windows endpoint volume COM interface (supports old and new pycaw)."""
    from pycaw.pycaw import AudioUtilities

    devices = AudioUtilities.GetSpeakers()
    if hasattr(devices, "EndpointVolume"):
        return devices.EndpointVolume

    from ctypes import POINTER, cast
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import IAudioEndpointVolume

    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))


def set_volume(percent: int) -> str:
    """Set master system volume (0–100)."""
    level = max(0, min(100, int(percent)))
    try:
        volume = _get_volume_interface()
        volume.SetMasterVolumeLevelScalar(level / 100.0, None)
        return f"Volume set to {level} percent."
    except Exception as exc:
        return f"Couldn't adjust volume: {exc}"


def change_volume(delta: int) -> str:
    """Increase or decrease master volume by delta percent."""
    try:
        volume = _get_volume_interface()
        current = round(volume.GetMasterVolumeLevelScalar() * 100)
        return set_volume(current + delta)
    except Exception as exc:
        return f"Couldn't change volume: {exc}"


def toggle_mute() -> str:
    """Toggle system audio mute state."""
    try:
        volume = _get_volume_interface()
        muted = bool(volume.GetMute())
        volume.SetMute(0 if muted else 1, None)
        return "Unmuted audio." if muted else "Muted audio."
    except Exception as exc:
        return f"Couldn't toggle mute: {exc}"


def set_brightness(percent: int) -> str:
    """Set screen brightness (0–100)."""
    level = max(0, min(100, int(percent)))
    try:
        import screen_brightness_control as sbc

        sbc.set_brightness(level)
        return f"Brightness set to {level} percent."
    except Exception as exc:
        return f"Couldn't set brightness on this display: {exc}"


def open_url(url_or_domain: str) -> str:
    """Open a website in a new browser tab."""
    raw = url_or_domain.strip()
    if not raw:
        pyautogui.hotkey("ctrl", "t")
        return "Opened a new tab."

    if not raw.startswith(("http://", "https://")):
        url = f"https://{raw}"
    else:
        url = raw

    webbrowser.open_new_tab(url)
    return f"Opening {raw}."


def search_web(query: str) -> str:
    """Search Google in a new browser tab."""
    encoded = urllib.parse.quote_plus(query.strip())
    webbrowser.open_new_tab(f"https://www.google.com/search?q={encoded}")
    return f"Searching Google for {query}."


def search_youtube(query: str) -> str:
    """Search YouTube directly in a new browser tab."""
    encoded = urllib.parse.quote_plus(query.strip())
    webbrowser.open_new_tab(f"https://www.youtube.com/results?search_query={encoded}")
    return f"Searching YouTube for {query}."


def scroll_page(direction: str = "down", clicks: int = 5) -> str:
    """Scroll the active window up or down."""
    d = direction.strip().lower()
    amount = abs(int(clicks)) * 120
    if d == "up":
        pyautogui.scroll(amount)
        return "Scrolled up."
    if d == "top":
        pyautogui.hotkey("ctrl", "home")
        return "Scrolled to the top."
    if d == "bottom":
        pyautogui.hotkey("ctrl", "end")
        return "Scrolled to the bottom."
    pyautogui.scroll(-amount)
    return "Scrolled down."


def media_control(action: str) -> str:
    """Send Windows media playback keys (play/pause, next, previous)."""
    a = action.strip().lower()
    if a in {"play", "pause", "toggle", "playpause", "resume"}:
        pyautogui.press("playpause")
        return "Toggled playback."
    if a in {"next", "skip", "next track"}:
        pyautogui.press("nexttrack")
        return "Skipped to the next track."
    if a in {"prev", "previous", "back", "previous track"}:
        pyautogui.press("prevtrack")
        return "Went to the previous track."
    return f"Unknown media action: {action}."


def close_tab() -> str:
    """Close the current browser tab."""
    pyautogui.hotkey("ctrl", "w")
    return "Closed the current tab."


def switch_tab() -> str:
    """Switch to the next browser tab."""
    pyautogui.hotkey("ctrl", "tab")
    return "Switched to the next tab."


def type_text(text: str) -> str:
    """Type text at the current cursor position."""
    if not text:
        return "Please tell me what to type."
    time.sleep(0.2)
    pyautogui.write(text, interval=0.015)
    return "Typed it."


def press_hotkey(combo: str) -> str:
    """Press a key or key combination like 'ctrl+c' or 'win+d'."""
    keys = [k.strip().lower() for k in combo.replace("-", "+").split("+") if k.strip()]
    if not keys:
        return "Please specify keys to press, like ctrl+c."
    if len(keys) == 1:
        pyautogui.press(keys[0])
    else:
        pyautogui.hotkey(*keys)
    return f"Pressed {'+'.join(keys)}."


def click_at(x: int, y: int) -> str:
    """Move mouse and click at screen coordinates."""
    width, height = pyautogui.size()
    if not (0 <= x <= width and 0 <= y <= height):
        return f"Coordinates ({x}, {y}) are outside the screen ({width}x{height})."
    pyautogui.click(x, y)
    return f"Clicked at {x}, {y}."


def take_screenshot() -> str:
    """Save a timestamped screenshot into screenshots/."""
    config.SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"kairo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    path = config.SCREENSHOTS_DIR / filename
    image = pyautogui.screenshot()
    image.save(path)
    return f"Screenshot saved as {filename}."


def show_desktop() -> str:
    """Minimize everything and reveal the desktop."""
    pyautogui.hotkey("win", "d")
    return "Showing desktop."


def lock_screen() -> str:
    """Lock the Windows workstation."""
    ctypes.windll.user32.LockWorkStation()
    return "Locking your laptop."


def list_open_windows() -> str:
    """Return titles of currently visible open windows."""
    titles: list[str] = []
    seen: set[str] = set()
    for win in gw.getAllWindows():
        title = (win.title or "").strip()
        if not title or title in seen:
            continue
        seen.add(title)
        titles.append(title[:60])
    if not titles:
        return "No titled windows are currently open."
    return "Open windows: " + "; ".join(titles[:20])


def get_system_status() -> str:
    """Return current time, battery level, CPU usage, and memory usage."""
    now = datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")
    cpu = psutil.cpu_percent(interval=0.2)
    mem = psutil.virtual_memory().percent
    parts = [f"Time: {now}", f"CPU: {cpu:.0f}%", f"RAM: {mem:.0f}%"]

    battery = psutil.sensors_battery()
    if battery is not None:
        state = "charging" if battery.power_plugged else "on battery"
        parts.append(f"Battery: {battery.percent:.0f}% ({state})")
    return " | ".join(parts)
