"""Entry point for Kairo (Phase 3: hands-free voice, PTT, or text mode)."""

from __future__ import annotations

import argparse
import sys

from src import config
from src.actions.router import handle_command, try_fast_command
from src.voice.speaker import speak


BANNER = r"""
     _   _    ____ __     _____ ____
    | | / \  |  _ \\ \   / /_ _/ ___|
 _  | |/ _ \ | |_) |\ \ / / | |\___ \
| |_| / ___ \|  _ <  \ V /  | | ___) |
 \___/_/   \_\_| \_\  \_/  |___|____/   Phase 3
"""

EXIT_PHRASES = {
    "exit",
    "quit",
    "bye",
    "goodbye",
    "exit jarvis",
    "quit jarvis",
    "shutdown jarvis",
    "shut down jarvis",
    "goodbye jarvis",
}
SLEEP_PHRASES = {
    "go to sleep",
    "sleep",
    "stand by",
    "standby",
    "stop listening",
    "mute mic",
    "pause listening",
}
CANCEL_PHRASES = {"cancel", "never mind", "nevermind", "nothing"}
RESET_PHRASES = {"reset", "new chat", "clear memory"}


def _init_brain():
    """Initialize Gemini AI brain if GEMINI_API_KEY is configured."""
    if not config.GEMINI_API_KEY:
        return None
    try:
        from src.brain import KairoBrain

        return KairoBrain()
    except Exception as exc:
        print(f"[warn] Could not start Gemini brain ({exc}). Falling back to Phase 1 router.", flush=True)
        return None


def _init_listener():
    """Initialize microphone listener if audio packages and mic are available."""
    try:
        from src.voice.listener import VoiceListener

        listener = VoiceListener()
        print(f"Microphone: {listener.device_name}", flush=True)
        if not listener._calibrated:
            print("Calibrating microphone (stay quiet for 1 second)...", flush=True)
            threshold = listener.calibrate()
            print(f"Mic ready (auto-threshold: {threshold:.0f}).", flush=True)
        else:
            print(f"Mic ready (manual threshold: {listener.threshold:.0f}).", flush=True)
        return listener
    except ImportError:
        print("[warn] Mic packages not installed. Run: pip install -r requirements.txt", flush=True)
        return None
    except Exception as exc:
        print(f"[warn] Could not access microphone ({exc}). Falling back to text mode.", flush=True)
        return None


def _dispatch(user_text: str, brain) -> bool:
    """Process one user command. Returns False if Kairo should shut down."""
    cleaned = user_text.strip()
    if not cleaned:
        return True

    lower = cleaned.lower().strip(".,!? ")

    if lower in EXIT_PHRASES:
        speak("Standing by. Call me whenever you need me.")
        return False

    if lower in RESET_PHRASES and brain is not None:
        brain.reset()
        speak("Memory cleared. Fresh slate.")
        return True

    if lower in {"help", "commands", "?"}:
        if brain is not None:
            print(
                "Talk naturally! Examples:\n"
                "  'Jarvis, how is my battery and CPU right now?'\n"
                "  'Jarvis, lower the volume to 25 and open VS Code'\n"
                "  'Jarvis, search YouTube for lo-fi coding music'\n"
                "  'Jarvis, open Bluetooth settings'\n"
                "Say 'shutdown jarvis' (or press Ctrl+C) to quit."
            )
            speak("Just say Jarvis followed by what you need.")
        else:
            _, response = handle_command(cleaned)
            if response:
                speak(response)
        return True

    if brain is not None:
        fast_reply = try_fast_command(cleaned)
        if fast_reply is not None:
            print("  [fast-path]", flush=True)
            speak(fast_reply)
            return True

        reply = brain.think(cleaned)
        if reply:
            speak(reply)
        return True

    keep_running, response = handle_command(cleaned)
    if response:
        speak(response)
    return keep_running


def _run_handsfree(brain, listener, require_wake: bool = False) -> None:
    """Hands-free voice loop.

    By default starts in active listening mode so Jarvis reacts to every command
    immediately without repeating the wake word. Say 'go to sleep' / 'stand by'
    to pause, and 'Jarvis' to wake back up. Pass --wake to always require 'Jarvis'.
    """
    from src.voice.listener import extract_wake_command

    active = not require_wake
    if active:
        print(
            "Mode: Continuous Voice  |  Speak directly (say 'go to sleep' to pause, 'shutdown jarvis' to quit)\n",
            flush=True,
        )
    else:
        print("Mode: Wake-Word Voice  |  Say 'Jarvis ...'  |  Press Ctrl+C to quit\n", flush=True)

    speak(f"Online and listening, {config.USER_NAME}.")

    while True:
        try:
            prompt_label = "  [listening...]" if active else "  [sleeping — say 'Jarvis' to wake]"
            print(prompt_label, flush=True)
            heard = listener.listen_once()
            if not heard:
                continue

            detected, stripped = extract_wake_command(heard)

            if not active:
                if not detected:
                    print(f"  [heard] {heard}  (sleeping — say 'Jarvis' to wake)", flush=True)
                    continue
                active = True
                command = stripped
                if not command:
                    speak(f"Yes, {config.USER_NAME}?")
                    continue
            else:
                command = stripped if detected else heard
                if not command:
                    speak(f"Yes, {config.USER_NAME}?")
                    continue

            lower_cmd = command.lower().strip(".,!? ")
            print(f"\nYou: {command}", flush=True)

            if lower_cmd in SLEEP_PHRASES:
                active = False
                speak("Standing by. Say Jarvis when you need me.")
                continue

            if lower_cmd in CANCEL_PHRASES:
                speak("Very well.")
                continue

            if not _dispatch(command, brain):
                break
        except KeyboardInterrupt:
            print()
            speak("Standing by. Call me whenever you need me.")
            break


def _run_ptt(brain, listener) -> None:
    """Push-to-talk mode: press Enter, speak a command directly."""
    print("Mode: Push-to-Talk  |  Press Enter to speak, or type 'q' to quit\n", flush=True)
    speak(f"Online and ready, {config.USER_NAME}.")

    while True:
        try:
            key = input("\nPress Enter to speak (or type a command / 'exit'): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            speak("Standing by. Call me whenever you need me.")
            break

        if key:
            if not _dispatch(key, brain):
                break
            continue

        print("  [listening...]", flush=True)
        command = listener.listen_once(max_wait_seconds=8.0, timeout_hint=True)
        if not command:
            print("  [didn't catch anything]", flush=True)
            continue

        print(f"You: {command}", flush=True)
        if not _dispatch(command, brain):
            break


def _run_text(brain) -> None:
    """Interactive typed CLI mode."""
    print("Mode: Text  |  Commands: 'reset', 'help', 'exit'\n", flush=True)
    speak(f"Online and at your service, {config.USER_NAME}.")

    while True:
        try:
            user_input = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print()
            speak("Standing by. Call me whenever you need me.")
            break

        if not _dispatch(user_input, brain):
            break


def main() -> None:
    parser = argparse.ArgumentParser(description="Jarvis — Windows AI desktop assistant")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--text",
        action="store_true",
        help="Run in typed text mode instead of microphone mode.",
    )
    mode_group.add_argument(
        "--ptt",
        action="store_true",
        help="Run in push-to-talk mode (press Enter to speak).",
    )
    mode_group.add_argument(
        "--wake",
        action="store_true",
        help="Require saying 'Jarvis' before every command.",
    )
    parser.add_argument(
        "--list-mics",
        action="store_true",
        help="List available input microphones and exit.",
    )
    args = parser.parse_args()

    if args.list_mics:
        from src.voice.listener import list_input_devices

        print("Available microphones:")
        for idx, name in list_input_devices():
            print(f"  [{idx}] {name}")
        return

    print(BANNER, flush=True)
    print("Initializing Jarvis...", flush=True)
    brain = _init_brain()

    if brain is not None:
        print(f"Brain: Gemini AI ({brain.model})", flush=True)
    else:
        print("Brain: Phase 1 router (add GEMINI_API_KEY to .env to enable AI Brain)", flush=True)
    print("Safety tip: move your mouse to the top-left corner to abort GUI actions.", flush=True)

    if args.text:
        _run_text(brain)
        return

    listener = _init_listener()
    if listener is None:
        _run_text(brain)
        return

    if args.ptt:
        _run_ptt(brain, listener)
    else:
        _run_handsfree(brain, listener, require_wake=args.wake)


if __name__ == "__main__":
    sys.exit(main())
