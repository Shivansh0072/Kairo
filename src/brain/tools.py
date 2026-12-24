"""Gemini tool declarations and execution map for Kairo's Windows controls."""

from __future__ import annotations

from typing import Any, Callable

from src.actions import system_control as sysctl

TOOL_DECLARATIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "name": "open_app",
        "description": "Launch a desktop application on Windows by friendly name or executable (e.g., chrome, vscode, notepad, spotify, calculator, explorer, terminal, discord, whatsapp, paint).",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "App name to open."}
            },
            "required": ["name"],
        },
    },
    {
        "type": "function",
        "name": "close_app",
        "description": "Close running processes for an application (e.g., notepad, chrome, spotify, vscode). Protected Windows system processes cannot be closed.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "App name to close."}
            },
            "required": ["name"],
        },
    },
    {
        "type": "function",
        "name": "window_action",
        "description": "Control a window: minimize, maximize, restore, focus, or close. Omit title to target the currently active window.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["minimize", "maximize", "restore", "focus", "close"],
                    "description": "Window action to perform.",
                },
                "title": {
                    "type": "string",
                    "description": "Optional partial window title to match (e.g., 'Chrome', 'Code').",
                },
            },
            "required": ["action"],
        },
    },
    {
        "type": "function",
        "name": "list_open_windows",
        "description": "List titles of currently open windows on the laptop.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "open_settings",
        "description": "Open a Windows Settings page (e.g., home, bluetooth, wifi, network, display, sound, battery, power, apps, storage, privacy, camera, mic, updates, personalization, about, taskbar, keyboard, mouse, notifications).",
        "parameters": {
            "type": "object",
            "properties": {
                "section": {
                    "type": "string",
                    "description": "Settings section name.",
                }
            },
            "required": ["section"],
        },
    },
    {
        "type": "function",
        "name": "set_volume",
        "description": "Set master system volume to a specific percentage (0 to 100).",
        "parameters": {
            "type": "object",
            "properties": {
                "percent": {
                    "type": "integer",
                    "description": "Target volume level between 0 and 100.",
                }
            },
            "required": ["percent"],
        },
    },
    {
        "type": "function",
        "name": "change_volume",
        "description": "Increase or decrease master volume by a relative amount (e.g., +15 or -20).",
        "parameters": {
            "type": "object",
            "properties": {
                "delta": {
                    "type": "integer",
                    "description": "Percentage change (positive to raise, negative to lower).",
                }
            },
            "required": ["delta"],
        },
    },
    {
        "type": "function",
        "name": "toggle_mute",
        "description": "Toggle system audio mute on or off.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "set_brightness",
        "description": "Set screen brightness to a specific percentage (0 to 100).",
        "parameters": {
            "type": "object",
            "properties": {
                "percent": {
                    "type": "integer",
                    "description": "Target brightness level between 0 and 100.",
                }
            },
            "required": ["percent"],
        },
    },
    {
        "type": "function",
        "name": "open_url",
        "description": "Open a website URL or domain in a new browser tab (e.g., 'youtube.com', 'github.com'). Pass an empty string to open a blank new tab.",
        "parameters": {
            "type": "object",
            "properties": {
                "url_or_domain": {
                    "type": "string",
                    "description": "Website domain or full URL, or empty string for a blank tab.",
                }
            },
            "required": ["url_or_domain"],
        },
    },
    {
        "type": "function",
        "name": "search_web",
        "description": "Search Google in a new browser tab. Do NOT use this when the user asks to search inside YouTube — use search_youtube instead.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query."}
            },
            "required": ["query"],
        },
    },
    {
        "type": "function",
        "name": "search_youtube",
        "description": "Search YouTube directly in a single new tab. Always use this when the user asks to search YouTube, find a channel/video, or open YouTube and search for something.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "YouTube search query or channel name."}
            },
            "required": ["query"],
        },
    },
    {
        "type": "function",
        "name": "scroll_page",
        "description": "Scroll the currently active window up, down, to the top, or to the bottom.",
        "parameters": {
            "type": "object",
            "properties": {
                "direction": {
                    "type": "string",
                    "enum": ["up", "down", "top", "bottom"],
                    "description": "Scroll direction.",
                },
                "clicks": {
                    "type": "integer",
                    "description": "Scroll amount (default 5).",
                },
            },
            "required": ["direction"],
        },
    },
    {
        "type": "function",
        "name": "media_control",
        "description": "Control media playback (play/pause, next track, previous track).",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["playpause", "next", "previous"],
                    "description": "Playback control action.",
                }
            },
            "required": ["action"],
        },
    },
    {
        "type": "function",
        "name": "close_tab",
        "description": "Close the currently active browser tab (Ctrl+W).",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "switch_tab",
        "description": "Switch to the next browser tab (Ctrl+Tab).",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "type_text",
        "description": "Type text at the currently active cursor position.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Exact text to type."}
            },
            "required": ["text"],
        },
    },
    {
        "type": "function",
        "name": "press_hotkey",
        "description": "Press a key or keyboard shortcut like 'enter', 'esc', 'ctrl+c', 'ctrl+v', 'alt+tab', 'win+d'.",
        "parameters": {
            "type": "object",
            "properties": {
                "combo": {
                    "type": "string",
                    "description": "Key or '+'-separated key combo.",
                }
            },
            "required": ["combo"],
        },
    },
    {
        "type": "function",
        "name": "click_at",
        "description": "Click the mouse at exact screen coordinates (x, y).",
        "parameters": {
            "type": "object",
            "properties": {
                "x": {"type": "integer", "description": "Horizontal pixel coordinate."},
                "y": {"type": "integer", "description": "Vertical pixel coordinate."},
            },
            "required": ["x", "y"],
        },
    },
    {
        "type": "function",
        "name": "take_screenshot",
        "description": "Take a screenshot of the laptop screen and save it to screenshots/.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "show_desktop",
        "description": "Minimize all windows and show the Windows desktop.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "lock_screen",
        "description": "Lock the Windows laptop screen immediately. Confirm with the user if their intent is ambiguous.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "type": "function",
        "name": "get_system_status",
        "description": "Get the current date, time, battery percentage, charging state, CPU usage, and RAM usage.",
        "parameters": {"type": "object", "properties": {}},
    },
]

AVAILABLE_FUNCTIONS: dict[str, Callable[..., str]] = {
    "open_app": sysctl.open_app,
    "close_app": sysctl.close_app,
    "window_action": sysctl.window_action,
    "list_open_windows": sysctl.list_open_windows,
    "open_settings": sysctl.open_settings,
    "set_volume": sysctl.set_volume,
    "change_volume": sysctl.change_volume,
    "toggle_mute": sysctl.toggle_mute,
    "set_brightness": sysctl.set_brightness,
    "open_url": sysctl.open_url,
    "search_web": sysctl.search_web,
    "search_youtube": sysctl.search_youtube,
    "scroll_page": sysctl.scroll_page,
    "media_control": sysctl.media_control,
    "close_tab": sysctl.close_tab,
    "switch_tab": sysctl.switch_tab,
    "type_text": sysctl.type_text,
    "press_hotkey": sysctl.press_hotkey,
    "click_at": sysctl.click_at,
    "take_screenshot": sysctl.take_screenshot,
    "show_desktop": sysctl.show_desktop,
    "lock_screen": sysctl.lock_screen,
    "get_system_status": sysctl.get_system_status,
}


def execute_tool(name: str, arguments: dict[str, Any] | None) -> str:
    """Safely invoke a registered Kairo tool and return its string result."""
    func = AVAILABLE_FUNCTIONS.get(name)
    if func is None:
        return f"Unknown tool '{name}'."

    try:
        return str(func(**(arguments or {})))
    except TypeError as exc:
        return f"Invalid arguments for '{name}': {exc}"
    except Exception as exc:
        return f"Tool '{name}' failed: {exc}"
