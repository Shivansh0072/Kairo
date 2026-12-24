"""Phase 1 command router.

Maps simple typed commands to OS actions in system_control.py.
In Phase 2, an LLM brain with tool calling will replace/wrap this router
without changing any of the OS action functions.
"""

from __future__ import annotations

import re

from src import config
from src.actions import system_control as sysctl

_MULTI_STEP_MARKERS = (" and ", " then ", " also ", ",", "?")
_POLITE_PREFIX_RE = re.compile(
    r"^(?:(?:please|just|quickly|kindly|go ahead and|can you|could you|would you|will you)\s+)+",
    re.IGNORECASE,
)
_QUICK_SITES: dict[str, str] = {
    "youtube": "youtube.com",
    "google": "google.com",
    "github": "github.com",
    "gmail": "mail.google.com",
    "mail": "mail.google.com",
    "chatgpt": "chatgpt.com",
    "reddit": "reddit.com",
    "instagram": "instagram.com",
    "twitter": "x.com",
    "x": "x.com",
    "linkedin": "linkedin.com",
    "netflix": "netflix.com",
    "amazon": "amazon.in",
    "spotify web": "open.spotify.com",
}


def try_fast_command(raw_input: str) -> str | None:
    """Execute unambiguous single-step commands locally in <0.1s (bypassing LLM).

    Returns the spoken response string if matched, or None to fall through to Gemini.
    """
    text = raw_input.strip()
    if not text:
        return None

    lower = text.lower().strip(".! ")
    lower = _POLITE_PREFIX_RE.sub("", lower).strip()
    if lower.endswith(" please"):
        lower = lower[:-7].strip()

    # Compound YouTube fast-path BEFORE multi-step filter so 1 tab opens directly!
    yt_match = re.match(
        r"^(?:open youtube and search(?: for)?|search(?: on)? youtube(?: for)?|find on youtube|play .+ on youtube)\s*(.*)$",
        lower,
    )
    if yt_match:
        play_match = re.match(r"^play\s+(.+?)\s+on youtube$", lower)
        if play_match:
            return sysctl.search_youtube(play_match.group(1).strip())
        query = yt_match.group(1).removeprefix("for ").strip()
        if query:
            return sysctl.search_youtube(query)
        return sysctl.open_url("youtube.com")

    yt_alt = re.match(r"^search\s+(.+?)\s+on youtube$", lower)
    if yt_alt:
        return sysctl.search_youtube(yt_alt.group(1).strip())

    # Compound Google search fast-path
    google_match = re.match(
        r"^(?:open google and search(?: for)?|search(?: on)? google(?: for)?)\s+(.+)$",
        lower,
    )
    if google_match:
        return sysctl.search_web(google_match.group(1).strip())

    if any(marker in lower for marker in _MULTI_STEP_MARKERS):
        return None

    # Scrolling & navigation
    if lower in {"scroll down", "down"}:
        return sysctl.scroll_page("down", 6)
    if lower in {"scroll up", "up"}:
        return sysctl.scroll_page("up", 6)
    if lower in {"scroll to top", "go to top", "top of page"}:
        return sysctl.scroll_page("top")
    if lower in {"scroll to bottom", "go to bottom", "bottom of page"}:
        return sysctl.scroll_page("bottom")

    # Media playback
    if lower in {"pause", "play", "resume", "play pause", "pause music", "play music", "pause video", "resume video"}:
        return sysctl.media_control("playpause")
    if lower in {"next song", "next track", "skip", "skip song", "skip track"}:
        return sysctl.media_control("next")
    if lower in {"previous song", "previous track", "last song"}:
        return sysctl.media_control("previous")

    # Daily keyboard shortcuts
    quick_hotkeys: dict[str, str] = {
        "copy": "ctrl+c",
        "copy this": "ctrl+c",
        "paste": "ctrl+v",
        "cut": "ctrl+x",
        "select all": "ctrl+a",
        "undo": "ctrl+z",
        "redo": "ctrl+y",
        "save": "ctrl+s",
        "save file": "ctrl+s",
        "refresh": "f5",
        "reload": "f5",
        "go back": "alt+left",
        "back": "alt+left",
        "go forward": "alt+right",
        "press enter": "enter",
        "enter": "enter",
        "escape": "esc",
        "zoom in": "ctrl+=",
        "zoom out": "ctrl+-",
        "switch window": "alt+tab",
        "previous tab": "ctrl+shift+tab",
        "reopen tab": "ctrl+shift+t",
        "full screen": "f11",
        "fullscreen": "f11",
    }
    if lower in quick_hotkeys:
        return sysctl.press_hotkey(quick_hotkeys[lower])

    # Browser tabs
    if lower in {"new tab", "open tab", "open a new tab", "open new tab"}:
        return sysctl.open_url("")
    if lower in {"close tab", "close this tab", "close the tab"}:
        return sysctl.close_tab()
    if lower in {"next tab", "switch tab", "change tab"}:
        return sysctl.switch_tab()

    # Audio & system
    if lower in {"mute", "mute audio", "mute sound", "unmute", "toggle mute"}:
        return sysctl.toggle_mute()
    if lower in {"volume up", "louder", "increase volume", "turn up volume", "turn it up"}:
        return sysctl.change_volume(10)
    if lower in {"volume down", "quieter", "decrease volume", "turn down volume", "turn it down"}:
        return sysctl.change_volume(-10)
    if lower in {"desktop", "show desktop", "minimize all"}:
        return sysctl.show_desktop()
    if lower in {"screenshot", "take a screenshot", "take screenshot"}:
        return sysctl.take_screenshot()
    if lower in {"lock", "lock screen", "lock laptop", "lock my laptop"}:
        return sysctl.lock_screen()
    if lower in {"minimize", "minimize window", "minimize this", "minimize this window"}:
        return sysctl.window_action("minimize")
    if lower in {"maximize", "maximize window", "maximize this", "maximize this window"}:
        return sysctl.window_action("maximize")
    if lower in {"restore", "restore window"}:
        return sysctl.window_action("restore")
    if lower in {"close window", "close this window", "close this"}:
        return sysctl.window_action("close")

    # Instant local time & system status
    if lower in {"time", "what time is it", "whats the time", "what's the time", "tell me the time"}:
        from datetime import datetime

        return f"It's {datetime.now().strftime('%I:%M %p').lstrip('0')}."
    if lower in {"battery", "battery level", "check battery", "check my battery", "status", "system status"}:
        return sysctl.get_system_status()

    vol_match = re.match(r"^(?:set )?(?:the )?volume(?: to)?\s+(\d{1,3})%?$", lower)
    if vol_match:
        return sysctl.set_volume(int(vol_match.group(1)))

    bri_match = re.match(r"^(?:set )?(?:the )?brightness(?: to)?\s+(\d{1,3})%?$", lower)
    if bri_match:
        return sysctl.set_brightness(int(bri_match.group(1)))

    if lower in {"settings", "open settings"}:
        return sysctl.open_settings("home")
    if lower.startswith(("open settings ", "settings ")):
        section = lower.removeprefix("open settings ").removeprefix("settings ").strip()
        if section in config.SETTINGS_URIS:
            return sysctl.open_settings(section)
    if lower.startswith("open ") and lower.endswith(" settings"):
        section = lower.removeprefix("open ").removesuffix(" settings").strip()
        if section in config.SETTINGS_URIS:
            return sysctl.open_settings(section)

    if lower.startswith(("search for ", "search ", "google ")):
        query = lower.split(" ", 1)[1].removeprefix("for ").strip()
        if query:
            return sysctl.search_web(query)

    if lower.startswith(("open ", "launch ", "start ")):
        target = lower.split(" ", 1)[1].removeprefix("the ").strip()
        if target in config.APP_ALIASES:
            return sysctl.open_app(target)
        if target in _QUICK_SITES:
            return sysctl.open_url(_QUICK_SITES[target])
        if "." in target and " " not in target:
            return sysctl.open_url(target)

    if lower.startswith("close "):
        target = lower.removeprefix("close ").removeprefix("the ").strip()
        if target in config.PROCESS_ALIASES:
            return sysctl.close_app(target)

    return None

HELP_TEXT = """Available Phase 1 commands:
  open <app>                Open an app (chrome, vscode, notepad, spotify, etc.)
  close <app>               Close an app
  minimize [window]         Minimize active window or matching window
  maximize [window]         Maximize active window or matching window
  restore [window]          Restore a minimized/maximized window
  focus <window>            Switch to a window by title
  new tab [site]            Open a new browser tab or website
  close tab / next tab      Close or cycle the active browser tab
  search <query>            Search Google in a new tab
  settings [section]        Open Windows Settings (bluetooth, wifi, display, sound, ...)
  volume <0-100|up|down>    Adjust master volume
  mute                      Toggle audio mute
  brightness <0-100>        Set screen brightness
  type <text>               Type text at the active cursor
  press <keys>              Send a key or shortcut (e.g., press ctrl+c, press win+d)
  click <x> <y>             Click screen coordinates
  screenshot                Save a screenshot to screenshots/
  desktop                   Show the desktop
  lock                      Lock Windows
  help                      Show this command list
  exit / quit               Close Jarvis"""


def handle_command(raw_input: str) -> tuple[bool, str]:
    """Execute a command and return (should_continue, response_text)."""
    text = raw_input.strip()
    if not text:
        return True, ""

    lower = text.lower()

    if lower in {"exit", "quit", "bye", "goodbye", "shutdown jarvis", "shutdown kairo"}:
        return False, "Standing by. Call me whenever you need me."

    if lower in {"help", "commands", "?"}:
        print(HELP_TEXT)
        return True, "I've listed my available commands on screen."

    # Browser tab shortcuts before generic "open" / "close"
    if lower in {"new tab", "open tab"}:
        return True, sysctl.open_url("")
    if lower.startswith("new tab "):
        target = text[8:].strip()
        if "." in target and " " not in target:
            return True, sysctl.open_url(target)
        return True, sysctl.search_web(target)
    if lower == "close tab":
        return True, sysctl.close_tab()
    if lower in {"next tab", "switch tab"}:
        return True, sysctl.switch_tab()

    # Web search
    if lower.startswith(("search ", "google ")):
        query = text.split(" ", 1)[1].strip()
        return True, sysctl.search_web(query)

    # Windows Settings
    if lower == "settings" or lower == "open settings":
        return True, sysctl.open_settings("home")
    if lower.startswith("open settings "):
        return True, sysctl.open_settings(lower.removeprefix("open settings ").strip())
    if lower.startswith("settings "):
        return True, sysctl.open_settings(lower.removeprefix("settings ").strip())

    # Apps
    if lower.startswith("open "):
        target = text[5:].strip()
        if target.lower().startswith(("http://", "https://")) or (
            "." in target and " " not in target
        ):
            return True, sysctl.open_url(target)
        return True, sysctl.open_app(target)
    if lower.startswith("close "):
        target = text[6:].strip()
        if target.lower() == "window":
            return True, sysctl.window_action("close")
        return True, sysctl.close_app(target)

    # Window actions
    for action in ("minimize", "maximize", "restore", "focus"):
        if lower == action:
            return True, sysctl.window_action(action)
        if lower.startswith(f"{action} "):
            return True, sysctl.window_action(action, text[len(action) + 1 :].strip())

    # Volume & mute
    if lower in {"mute", "unmute", "toggle mute"}:
        return True, sysctl.toggle_mute()
    if lower in {"volume up", "louder", "increase volume"}:
        return True, sysctl.change_volume(10)
    if lower in {"volume down", "quieter", "decrease volume"}:
        return True, sysctl.change_volume(-10)
    vol_match = re.match(r"^(?:set )?volume(?: to)?\s+(\d{1,3})%?$", lower)
    if vol_match:
        return True, sysctl.set_volume(int(vol_match.group(1)))

    # Brightness
    bri_match = re.match(r"^(?:set )?brightness(?: to)?\s+(\d{1,3})%?$", lower)
    if bri_match:
        return True, sysctl.set_brightness(int(bri_match.group(1)))

    # Keyboard & mouse
    if lower.startswith("type "):
        return True, sysctl.type_text(text[5:])
    if lower.startswith(("press ", "hotkey ")):
        combo = text.split(" ", 1)[1].strip()
        return True, sysctl.press_hotkey(combo)
    click_match = re.match(r"^click\s+(\d+)\s*[, ]+\s*(\d+)$", lower)
    if click_match:
        return True, sysctl.click_at(int(click_match.group(1)), int(click_match.group(2)))

    # System utilities
    if "screenshot" in lower:
        return True, sysctl.take_screenshot()
    if lower in {"desktop", "show desktop"}:
        return True, sysctl.show_desktop()
    if lower in {"lock", "lock screen", "lock laptop"}:
        return True, sysctl.lock_screen()

    return True, "I didn't recognize that yet. Type 'help' to see Phase 1 commands."
