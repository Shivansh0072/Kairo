"""Entry point for Kairo (Phase 1 interactive CLI + voice output)."""

from __future__ import annotations

from src import config
from src.actions.router import handle_command
from src.voice.speaker import speak


BANNER = r"""
  _  __     _
 | |/ /__ _(_)_ __ ___
 | ' // _` | | '__/ _ \
 | . \ (_| | | | | (_) |
 |_|\_\__,_|_|_|  \___/   Phase 1
"""


def main() -> None:
    print(BANNER)
    print("Safety tip: move your mouse to the top-left corner to abort GUI actions.")
    print("Type 'help' to see commands, or 'exit' to quit.\n")

    speak(f"Online and ready, {config.USER_NAME}.")

    while True:
        try:
            user_input = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print()
            speak("Shutting down. See you soon.")
            break

        keep_running, response = handle_command(user_input)
        if response:
            speak(response)
        if not keep_running:
            break


if __name__ == "__main__":
    main()
