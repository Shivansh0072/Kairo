# Kairo

A modern, hands-free AI desktop assistant for Windows — inspired by JARVIS.

Kairo combines voice interaction, an LLM reasoning brain (tool calling), and native Windows automation so you can control apps, tabs, windows, settings, typing, and clicking effortlessly with natural speech responses.

---

## Architecture

```text
[Mic] → Wake Word → Speech-to-Text → Brain (LLM + Tools) → Windows Hands → Voice Reply (TTS)
```

```text
Kairo/
├── src/
│   ├── main.py                  # Entry point & interactive loop
│   ├── config.py                # Settings, app aliases, ms-settings URIs
│   ├── voice/
│   │   └── speaker.py           # Neural TTS (edge-tts) + offline fallback (pyttsx3)
│   ├── actions/
│   │   ├── system_control.py    # OS control: apps, windows, tabs, volume, settings, mouse/keys
│   │   └── router.py            # Phase 1 command router
│   └── brain/                   # Phase 2: LLM + function calling
├── .env.example                 # Template for local settings & API keys
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Roadmap

- [x] **Phase 1 — Foundation & Remote Control**
  - Project structure, `.gitignore`, voice output (`edge-tts` + `pyttsx3` fallback)
  - Open/close apps, minimize/maximize/focus/close windows
  - Browser tabs & quick search, Windows Settings shortcuts
  - Volume, brightness, typing, hotkeys, screenshots, lock screen
- [ ] **Phase 2 — Smart AI Brain**
  - Connect an LLM with function calling so Kairo understands natural sentences and multi-step requests
- [ ] **Phase 3 — Hands-Free Voice & HUD**
  - Speech-to-text (`faster-whisper`) + wake word (`openWakeWord`: *"Hey Kairo"*)
  - Floating always-on-top status orb (Listening / Thinking / Acting / Speaking)
- [ ] **Phase 4 — Vision & Deep Automation**
  - Screen capture + vision model clicking for unfamiliar apps
  - `pywinauto` UI Automation & `playwright` browser control

---

## Setup (Windows)

1. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.)*

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure settings (optional):**
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` to change your greeting name or voice (`en-GB-RyanNeural` is a crisp JARVIS-style default).

4. **Run Kairo:**
   ```powershell
   python -m src.main
   ```

---

## Phase 1 Example Commands

| Command | Action |
| :--- | :--- |
| `open chrome` / `open vscode` / `open notepad` | Launches the app |
| `close notepad` | Closes running app processes |
| `minimize` / `maximize` / `restore` | Controls active window |
| `minimize chrome` / `focus code` / `close tab` | Targets a window or browser tab |
| `new tab` / `new tab youtube.com` / `search python decorators` | Opens tabs or web searches |
| `settings bluetooth` / `settings wifi` / `settings display` | Opens Windows Settings directly |
| `volume 40` / `volume up` / `volume down` / `mute` | Controls system audio |
| `brightness 70` | Adjusts screen brightness |
| `type hello world` | Types text into the active cursor |
| `press ctrl+c` / `hotkey win+d` | Sends keyboard shortcuts |
| `screenshot` | Saves a screenshot to `screenshots/` |
| `desktop` / `lock` | Shows desktop or locks Windows |
| `help` / `exit` | Shows commands / quits Kairo |

---

## Safety Built In

- **Kill switch:** `pyautogui.FAILSAFE` is enabled — slam the mouse cursor to the **top-left corner** of your screen to immediately abort any GUI action.
- **Protected processes:** Core Windows system processes cannot be terminated via `close <app>`.
- **Secrets protection:** `.env`, API keys, screenshots, and temporary audio files are git-ignored by default.
