"""Text-to-speech output for Kairo.

Uses edge-tts for natural neural speech with native Windows MCI playback
(no popup window or extra audio libraries required). Automatically falls back
to offline pyttsx3 when internet or edge-tts is unavailable.
"""

from __future__ import annotations

import asyncio
import ctypes
import os
import tempfile
import uuid

from src import config


def _play_mp3_windows(file_path: str) -> None:
    """Play an MP3 file silently on Windows using winmm MCI."""
    winmm = ctypes.windll.winmm
    alias = f"kairo_tts_{uuid.uuid4().hex[:8]}"
    mci = winmm.mciSendStringW

    open_cmd = f'open "{file_path}" type mpegvideo alias {alias}'
    if mci(open_cmd, None, 0, None) != 0:
        raise RuntimeError("Windows MCI failed to open generated audio.")
    try:
        mci(f"play {alias} wait", None, 0, None)
    finally:
        mci(f"close {alias}", None, 0, None)


async def _synthesize_edge_tts(text: str, output_path: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(
        text=text,
        voice=config.VOICE_NAME,
        rate=config.VOICE_RATE,
        pitch=config.VOICE_PITCH,
    )
    await communicate.save(output_path)


def _speak_edge(text: str) -> None:
    temp_path = os.path.join(
        tempfile.gettempdir(), f"kairo_{uuid.uuid4().hex[:8]}.mp3"
    )
    try:
        asyncio.run(asyncio.wait_for(_synthesize_edge_tts(text, temp_path), timeout=15.0))
        _play_mp3_windows(temp_path)
    finally:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


def _speak_offline(text: str) -> None:
    import pyttsx3

    engine = pyttsx3.init()
    engine.setProperty("rate", 155)
    engine.say(text)
    engine.runAndWait()
    engine.stop()


def speak(text: str) -> None:
    """Print and optionally speak a response."""
    print(f"Jarvis: {text}", flush=True)
    if not config.SPEAK_ENABLED or not text.strip():
        return

    try:
        _speak_edge(text)
        return
    except Exception:
        pass

    try:
        _speak_offline(text)
    except Exception:
        # Silently degrade to text-only if no audio backend works.
        pass
