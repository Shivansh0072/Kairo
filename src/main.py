"""Entry point for Kairo (Phase 2: Gemini AI brain + Phase 1 fallback)."""

from __future__ import annotations

from src import config
from src.actions.router import handle_command
from src.voice.speaker import speak


BANNER = r"""
  _  __     _
 | |/ /__ _(_)_ __ ___
 | ' // _` | | '__/ _ \
 | . \ (_| | | | | (_) |
 |_|\_\__,_|_|_|  \___/   Phase 2
"""


def _init_brain():
    """Initialize Gemini AI brain if GEMINI_API_KEY is configured."""
    if not config.GEMINI_API_KEY:
        return None
    try:
        from src.brain import KairoBrain

        return KairoBrain()
    except Exception as exc:
        print(f"[warn] Could not start Gemini brain ({exc}). Falling back to Phase 1 router.")
        return None


def main() -> None:
    print(BANNER, flush=True)
    print("Initializing Kairo...", flush=True)
    brain = _init_brain()

    if brain is not None:
        print(f"Brain: Gemini AI ({brain.model})  |  Commands: 'reset', 'help', 'exit'", flush=True)
    else:
        print("Brain: Phase 1 router (add GEMINI_API_KEY to .env to enable AI Brain)", flush=True)
        print("Commands: 'help', 'exit'", flush=True)
    print("Safety tip: move your mouse to the top-left corner to abort GUI actions.\n", flush=True)

    speak(f"Online and at your service, {config.USER_NAME}.")

    while True:
        try:
            user_input = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print()
            speak("Standing by. Call me whenever you need me.")
            break

        cleaned = user_input.strip()
        if not cleaned:
            continue

        lower = cleaned.lower()

        if lower in {"exit", "quit", "bye", "goodbye", "shutdown kairo"}:
            speak("Standing by. Call me whenever you need me.")
            break

        if lower in {"reset", "new chat", "clear memory"} and brain is not None:
            brain.reset()
            speak("Memory cleared. Fresh slate.")
            continue

        if lower in {"help", "commands", "?"}:
            if brain is not None:
                print(
                    "Talk naturally! Examples:\n"
                    "  'How is my battery and CPU right now?'\n"
                    "  'Lower the volume to 25 and open VS Code'\n"
                    "  'What windows do I have open?'\n"
                    "  'Search YouTube for lo-fi coding music'\n"
                    "  'Open Bluetooth settings'\n"
                    "Special commands: 'reset' (clear memory), 'exit' (quit)"
                )
                speak("Just speak naturally and I will handle the rest.")
            else:
                _, response = handle_command(cleaned)
                if response:
                    speak(response)
            continue

        if brain is not None:
            reply = brain.think(cleaned)
            if reply:
                speak(reply)
        else:
            keep_running, response = handle_command(cleaned)
            if response:
                speak(response)
            if not keep_running:
                break


if __name__ == "__main__":
    main()
