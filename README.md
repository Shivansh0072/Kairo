# Jarvis

A modern, hands-free AI desktop assistant for Windows — inspired by Iron Man's JARVIS.

Jarvis combines voice interaction, an LLM reasoning brain (tool calling), and native Windows automation so you can control apps, tabs, windows, settings, typing, and clicking effortlessly with natural speech responses.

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
│   │   ├── listener.py          # Phase 3: Mic VAD + wake word ('Jarvis') + STT
│   │   └── speaker.py           # Neural TTS (edge-tts) + offline fallback (pyttsx3)
│   ├── actions/
│   │   ├── system_control.py    # OS control: apps, windows, tabs, volume, settings, mouse/keys
│   │   └── router.py            # Phase 1 command router
│   └── brain/
│       ├── assistant.py         # Phase 2: Gemini Interactions API brain + memory
│       └── tools.py             # Tool declarations mapping OS actions for Gemini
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
- [x] **Phase 2 — Smart AI Brain**
  - Gemini API (`google-genai` Interactions API) with stateful memory and function calling
  - Multi-step natural language commands + system status (`battery`, `CPU`, `RAM`, open windows)
  - Automatic fallback to Phase 1 router if `GEMINI_API_KEY` is not set
- [x] **Phase 3 — Hands-Free Voice Input**
  - Auto-calibrated microphone listener (`sounddevice` + `SpeechRecognition`)
  - Continuous wake-word mode (*"Jarvis ..."*), Push-to-Talk (`--ptt`), and Text mode (`--text`)
- [ ] **Phase 4 — HUD, Vision & Deep Automation**
  - Floating always-on-top status orb (Idle / Listening / Thinking / Speaking)
  - Screen capture + Gemini vision clicking for unfamiliar apps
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

3. **Configure settings & AI Brain:**
   ```powershell
   Copy-Item .env.example .env
   ```
   - Add your free key from [Google AI Studio](https://aistudio.google.com/) as `GEMINI_API_KEY=...` inside `.env` to unlock the Phase 2 AI Brain.
   - Optional: customize your greeting name (`KAIRO_USER_NAME`), voice (`en-GB-RyanNeural` or `en-GB-ThomasNeural`), rate (`-12%`), and pitch (`-6Hz`).

4. **Run Jarvis:**
   ```powershell
   python -m src.main         # Continuous hands-free mode (say 'go to sleep' to pause, 'Jarvis' to wake)
   python -m src.main --wake  # Always require saying 'Jarvis' before commands
   python -m src.main --ptt   # Push-to-talk (press Enter to speak)
   python -m src.main --text  # Typed text mode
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
