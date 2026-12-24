"""Hands-free microphone listener with ambient calibration and wake-word detection.

Uses sounddevice (bundled PortAudio wheel on Windows, no PyAudio build headaches)
plus SpeechRecognition for fast speech-to-text transcription.
"""

from __future__ import annotations

import re
from collections import deque

import numpy as np
import sounddevice as sd
import speech_recognition as sr

from src import config

SAMPLE_RATE = 16_000
CHANNELS = 1
CHUNK_SECONDS = 0.05
BLOCK_SIZE = int(SAMPLE_RATE * CHUNK_SECONDS)

# Phonetic spellings Google STT sometimes returns for "Jarvis"
_JARVIS_VARIANTS = r"(?:jarvis|jarves|jarviz|jarvys|jervis|javis|garvis|jarvus)"
WAKE_WORD_PATTERN = re.compile(
    rf"^(?:(?:hey|hi|ok|okay|yo|hello)\s+)?{_JARVIS_VARIANTS}\b[\s,.:!?-]*",
    re.IGNORECASE,
)
WAKE_WORD_ANYWHERE = re.compile(
    rf"\b(?:(?:hey|hi|ok|okay|yo|hello)\s+)?{_JARVIS_VARIANTS}\b[\s,.:!?-]*",
    re.IGNORECASE,
)


def extract_wake_command(transcript: str) -> tuple[bool, str]:
    """Return (wake_word_detected, command) for a transcript mentioning 'Jarvis'."""
    cleaned = transcript.strip()
    if not cleaned:
        return False, ""

    match = WAKE_WORD_PATTERN.match(cleaned)
    if match:
        return True, cleaned[match.end() :].strip()

    # Catch "Jarvis" anywhere in the phrase (e.g., "um jarvis open chrome" or "open chrome jarvis")
    mid_match = WAKE_WORD_ANYWHERE.search(cleaned)
    if mid_match:
        trailing = cleaned[mid_match.end() :].strip()
        if trailing:
            return True, trailing
        leading = cleaned[: mid_match.start()].strip(" ,.:!?-")
        return True, leading

    return False, ""


VIRTUAL_MIC_KEYWORDS = ("voicemod", "vb-audio", "cable output", "virtual", "stereo mix")


def list_input_devices() -> list[tuple[int, str]]:
    """Return (device_index, name) pairs for all available input devices."""
    devices: list[tuple[int, str]] = []
    for idx, dev in enumerate(sd.query_devices()):
        if int(dev.get("max_input_channels", 0)) > 0:
            devices.append((idx, str(dev.get("name", f"Device {idx}"))))
    return devices


def resolve_input_device(preferred: str | None = None) -> tuple[int | None, str]:
    """Resolve the input device index and name, honoring KAIRO_MIC_DEVICE."""
    query = (preferred if preferred is not None else config.MIC_DEVICE).strip()
    inputs = list_input_devices()

    if query:
        if query.isdigit():
            target_idx = int(query)
            for idx, name in inputs:
                if idx == target_idx:
                    return idx, name
        lower_query = query.lower()
        for idx, name in inputs:
            if lower_query in name.lower():
                return idx, name

    try:
        info = sd.query_devices(kind="input")
        default_name = str(info.get("name", "Unknown microphone"))
        default_idx = sd.default.device[0] if isinstance(sd.default.device, (list, tuple)) else None
    except Exception:
        return None, "Unknown microphone"

    # If Windows default is a silent virtual mic, auto-pick a real hardware mic
    if any(kw in default_name.lower() for kw in VIRTUAL_MIC_KEYWORDS):
        for idx, name in inputs:
            lower_name = name.lower()
            if (
                not any(kw in lower_name for kw in VIRTUAL_MIC_KEYWORDS)
                and "sound mapper" not in lower_name
                and "primary sound capture" not in lower_name
            ):
                return idx, name

    return default_idx, default_name


def get_default_mic_name() -> str:
    """Return the name of the selected input microphone."""
    _, name = resolve_input_device()
    return name


class VoiceListener:
    """Listens to the microphone using energy-based VAD + SpeechRecognition."""

    def __init__(self, threshold: float | None = None, device: int | None = None) -> None:
        self.recognizer = sr.Recognizer()
        self.threshold = threshold if threshold is not None else config.MIC_THRESHOLD
        self._calibrated = self.threshold > 0
        if device is None:
            resolved_idx, resolved_name = resolve_input_device()
            self.device = resolved_idx
            self.device_name = resolved_name
        else:
            self.device = device
            self.device_name = f"Device {device}"

    def calibrate(self, duration: float = 0.8) -> float:
        """Measure ambient room noise and set an automatic speech threshold."""
        chunks = max(1, int(duration / CHUNK_SECONDS))
        samples: list[float] = []

        with sd.InputStream(
            device=self.device,
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype="int16",
            blocksize=BLOCK_SIZE,
        ) as stream:
            for _ in range(chunks):
                data, _ = stream.read(BLOCK_SIZE)
                rms = float(np.sqrt(np.mean(data.astype(np.float32) ** 2)))
                samples.append(rms)

        ambient = float(np.median(samples)) if samples else 80.0
        self.threshold = max(150.0, ambient * 2.0)
        self._calibrated = True
        return self.threshold

    def _record_utterance(
        self,
        max_wait_seconds: float | None = None,
        max_record_seconds: float = 12.0,
        silence_seconds: float = 0.40,
    ) -> bytes | None:
        """Block until speech is detected, record until silence, and return PCM bytes."""
        if not self._calibrated:
            self.calibrate()

        pre_roll: deque[np.ndarray] = deque(maxlen=5)  # 0.25s before trigger
        recorded: list[np.ndarray] = []

        speaking = False
        voiced_chunks = 0
        silent_chunks = 0
        waited_chunks = 0

        max_silence = max(1, int(silence_seconds / CHUNK_SECONDS))
        max_record = max(1, int(max_record_seconds / CHUNK_SECONDS))
        max_wait = (
            int(max_wait_seconds / CHUNK_SECONDS)
            if max_wait_seconds is not None
            else None
        )

        with sd.InputStream(
            device=self.device,
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype="int16",
            blocksize=BLOCK_SIZE,
        ) as stream:
            while True:
                data, _ = stream.read(BLOCK_SIZE)
                chunk = data.copy()
                rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))

                if not speaking:
                    pre_roll.append(chunk)
                    waited_chunks += 1
                    if rms >= self.threshold:
                        speaking = True
                        voiced_chunks = 1
                        silent_chunks = 0
                        recorded.extend(pre_roll)
                    elif max_wait is not None and waited_chunks >= max_wait:
                        return None
                else:
                    recorded.append(chunk)
                    if rms >= self.threshold * 0.85:
                        voiced_chunks += 1
                        silent_chunks = 0
                    else:
                        silent_chunks += 1

                    if silent_chunks >= max_silence or len(recorded) >= max_record:
                        break

        # Filter out tiny clicks/coughs
        if voiced_chunks < 3 or not recorded:
            return None

        return np.concatenate(recorded, axis=0).tobytes()

    def listen_once(
        self,
        max_wait_seconds: float | None = None,
        timeout_hint: bool = False,
    ) -> str:
        """Record one spoken phrase and transcribe it to text (empty string on silence/error)."""
        pcm_bytes = self._record_utterance(max_wait_seconds=max_wait_seconds)
        if not pcm_bytes:
            return ""

        print("  [transcribing...]", flush=True)
        audio = sr.AudioData(pcm_bytes, sample_rate=SAMPLE_RATE, sample_width=2)
        try:
            text = self.recognizer.recognize_google(
                audio, language=config.STT_LANGUAGE
            )
            return text.strip()
        except sr.UnknownValueError:
            print("  [mic] Heard sound, couldn't make out words.", flush=True)
            return ""
        except sr.RequestError as exc:
            print(f"  [mic] Speech recognition error: {exc}", flush=True)
            return ""
