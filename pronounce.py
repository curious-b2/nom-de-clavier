"""Speak a username with Piper.

IPA names are spoken from their letter sounds. Other styles are a best approximation.
"""

import shutil
import subprocess
import tempfile
import threading
import wave
from pathlib import Path

# Same letters as VOWELS, ONSET, and CODA in ipa-based-generator.py.
IPA_LETTERS = set("aeioupbtdkgmnszlr")
IPA_VOWELS = set("aeiou")

IPA_NOTE = "IPA spelling."
APPROX_NOTE = "Best approximation."

# Piper has one model per speaker. The label is the accent shown in the window.
VOICES = (
    ("en_US-lessac-medium", "US (Lessac)"),
    ("en_US-ryan-medium", "US (Ryan)"),
    ("en_GB-alan-medium", "British (Alan)"),
    ("en_GB-cori-medium", "British (Cori)"),
    ("en_GB-northern_english_male-medium", "Northern English"),
    ("en_GB-alba-medium", "Scottish (Alba)"),
)
LABEL_TO_VOICE = {label: voice_id for voice_id, label in VOICES}
DEFAULT_VOICE = VOICES[0][0]
CACHE_DIR = Path.home() / ".cache" / "nom-de-clavier"

_LOCK = threading.RLock()
_ENGINE: dict = {}


def speech_for(name: str, style: str) -> tuple[str, str, bool]:
    """Return (text to speak, note, whether text is phonemes)."""
    if style == "ipa" and name and all(character in IPA_LETTERS for character in name):
        return _ipa_phonemes(name), IPA_NOTE, True
    return name, APPROX_NOTE, False


def _ipa_phonemes(name: str) -> str:
    """One phoneme per letter, with stress on the first vowel.

    Piper reads characters inside [[ ]] as phonemes, so adjacent vowels stay separate.
    """
    parts = []
    stressed = False
    for character in name:
        if character in IPA_VOWELS and not stressed:
            parts.append("ˈ" + character)
            stressed = True
        else:
            parts.append(character)
    return "[[" + "".join(parts) + "]]"


def voice_is_ready(voice: str = DEFAULT_VOICE) -> bool:
    model = CACHE_DIR / f"{voice}.onnx"
    config = CACHE_DIR / f"{voice}.onnx.json"
    return model.is_file() and model.stat().st_size > 0 and config.is_file()


def speak(name: str, style: str, voice: str = DEFAULT_VOICE) -> str:
    """Play `name` and return the note that describes how it was spoken."""
    text, note, phonemic = speech_for(name, style)
    with _LOCK:
        pcm, sample_rate = synthesize(text, phonemic, voice)
        _play(pcm, sample_rate)
    return note


def synthesize(text: str, phonemic: bool, voice: str = DEFAULT_VOICE) -> tuple[bytes, int]:
    """Return 16-bit mono PCM and its sample rate."""
    del phonemic  # Piper treats [[phonemes]] itself; plain text is an approximation.
    with _LOCK:
        loaded = _voice(voice)
        chunks = []
        sample_rate = 0
        for audio in loaded.synthesize(text):
            chunks.append(audio.audio_int16_bytes)
            sample_rate = audio.sample_rate
        pcm = b"".join(chunks)
    if not pcm or sample_rate <= 0:
        raise RuntimeError("Could not speak.")
    return pcm, sample_rate


def _voice(voice: str):
    if _ENGINE.get("name") == voice:
        return _ENGINE["voice"]
    from piper import PiperVoice
    from piper.download_voices import download_voice

    if voice not in LABEL_TO_VOICE.values():
        raise RuntimeError(f"Unknown accent '{voice}'.")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        download_voice(voice, CACHE_DIR)
    except OSError as exc:
        raise RuntimeError("Could not download the voice.") from exc
    model = CACHE_DIR / f"{voice}.onnx"
    loaded = PiperVoice.load(model)
    _ENGINE["name"] = voice
    _ENGINE["voice"] = loaded
    return loaded


def _play(pcm: bytes, sample_rate: int) -> None:
    player = shutil.which("pw-play") or shutil.which("paplay") or shutil.which("aplay")
    if player is None:
        raise RuntimeError("Could not play audio.")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
        path = Path(handle.name)
    try:
        with wave.open(str(path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm)
        subprocess.run(
            [player, str(path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise RuntimeError("Could not play audio.") from exc
    finally:
        path.unlink(missing_ok=True)
