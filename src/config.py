"""Configuration and Windows command mappings for Kairo."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
SCREENSHOTS_DIR = BASE_DIR / "screenshots"

load_dotenv(BASE_DIR / ".env")

USER_NAME: str = os.getenv("KAIRO_USER_NAME", "Boss").strip() or "Boss"
SPEAK_ENABLED: bool = os.getenv("KAIRO_SPEAK_ENABLED", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
VOICE_NAME: str = os.getenv("KAIRO_VOICE", "en-GB-RyanNeural").strip()
VOICE_RATE: str = os.getenv("KAIRO_VOICE_RATE", "-12%").strip()
VOICE_PITCH: str = os.getenv("KAIRO_VOICE_PITCH", "-6Hz").strip()

# Phase 2: Gemini AI Brain settings
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen").strip() or "gemini-4-hydrogen"

# Phase 3: Hands-free voice input settings
STT_LANGUAGE: str = os.getenv("KAIRO_STT_LANGUAGE", "en-IN").strip() or "en-IN"
MIC_DEVICE: str = os.getenv("KAIRO_MIC_DEVICE", "").strip()
try:
    MIC_THRESHOLD: float = float(os.getenv("KAIRO_MIC_THRESHOLD", "0").strip() or "0")
except ValueError:
    MIC_THRESHOLD = 0.0

# Friendly app name -> launch command / executable
APP_ALIASES: dict[str, str] = {
    "chrome": "chrome",
    "google chrome": "chrome",
    "browser": "chrome",
    "edge": "msedge",
    "microsoft edge": "msedge",
    "firefox": "firefox",
    "brave": "brave",
    "notepad": "notepad",
    "calculator": "calc",
    "calc": "calc",
    "explorer": "explorer",
    "file explorer": "explorer",
    "files": "explorer",
    "terminal": "wt",
    "windows terminal": "wt",
    "cmd": "cmd",
    "command prompt": "cmd",
    "powershell": "powershell",
    "vscode": "code",
    "vs code": "code",
    "code": "code",
    "paint": "mspaint",
    "task manager": "taskmgr",
    "taskmgr": "taskmgr",
    "settings": "ms-settings:",
    "control panel": "control",
    "spotify": "spotify:",
    "whatsapp": "whatsapp:",
    "discord": "discord:",
    "camera": "microsoft.windows.camera:",
    "clock": "ms-clock:",
    "snipping tool": "ms-screenclip:",
}

# Friendly app name -> process executable name(s) for closing apps
PROCESS_ALIASES: dict[str, tuple[str, ...]] = {
    "chrome": ("chrome.exe",),
    "google chrome": ("chrome.exe",),
    "edge": ("msedge.exe",),
    "firefox": ("firefox.exe",),
    "brave": ("brave.exe",),
    "notepad": ("notepad.exe",),
    "calculator": ("CalculatorApp.exe", "calc.exe"),
    "calc": ("CalculatorApp.exe", "calc.exe"),
    "vscode": ("Code.exe",),
    "vs code": ("Code.exe",),
    "code": ("Code.exe",),
    "paint": ("mspaint.exe",),
    "spotify": ("Spotify.exe",),
    "discord": ("Discord.exe",),
    "whatsapp": ("WhatsApp.exe",),
    "terminal": ("WindowsTerminal.exe",),
}

# Processes Kairo must never force-close
PROTECTED_PROCESSES: frozenset[str] = frozenset(
    {
        "system",
        "system idle process",
        "explorer.exe",
        "csrss.exe",
        "wininit.exe",
        "winlogon.exe",
        "services.exe",
        "lsass.exe",
        "svchost.exe",
        "dwm.exe",
        "smss.exe",
        "python.exe",
        "pythonw.exe",
    }
)

# Friendly section name -> Windows ms-settings URI
SETTINGS_URIS: dict[str, str] = {
    "home": "ms-settings:",
    "settings": "ms-settings:",
    "bluetooth": "ms-settings:bluetooth",
    "wifi": "ms-settings:network-wifi",
    "wi-fi": "ms-settings:network-wifi",
    "network": "ms-settings:network-status",
    "internet": "ms-settings:network-status",
    "display": "ms-settings:display",
    "screen": "ms-settings:display",
    "sound": "ms-settings:sound",
    "audio": "ms-settings:sound",
    "battery": "ms-settings:batterysaver",
    "power": "ms-settings:powersleep",
    "apps": "ms-settings:appsfeatures",
    "storage": "ms-settings:storagesense",
    "privacy": "ms-settings:privacy",
    "camera": "ms-settings:privacy-webcam",
    "mic": "ms-settings:privacy-microphone",
    "microphone": "ms-settings:privacy-microphone",
    "update": "ms-settings:windowsupdate",
    "updates": "ms-settings:windowsupdate",
    "personalization": "ms-settings:personalization",
    "wallpaper": "ms-settings:personalization-background",
    "date": "ms-settings:dateandtime",
    "time": "ms-settings:dateandtime",
    "about": "ms-settings:about",
    "system": "ms-settings:about",
    "taskbar": "ms-settings:taskbar",
    "keyboard": "ms-settings:keyboard",
    "mouse": "ms-settings:mousetouchpad",
    "notifications": "ms-settings:notifications",
}
