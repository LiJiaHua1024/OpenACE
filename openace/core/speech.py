"""Bounded local speech-script parsing for OpenACE Speech Generator."""

import re
from dataclasses import dataclass
from typing import Dict, List


CURATED_PIPER_VOICES: Dict[str, Dict[str, str]] = {
    "en_US-lessac-medium": {"language": "en", "label": "Lessac (US English)"},
    "en_US-ryan-medium": {"language": "en", "label": "Ryan (US English)"},
    "en_US-amy-medium": {"language": "en", "label": "Amy (US English)"},
    "zh_CN-huayan-medium": {"language": "zh", "label": "Huayan (Mandarin)"},
    "zh_CN-xiao_ya-medium": {"language": "zh", "label": "Xiao Ya (Mandarin)"},
    "zh_CN-chaowen-medium": {"language": "zh", "label": "Chaowen (Mandarin)"},
}

_MENTION_PATTERN = re.compile(r"@([A-Za-z0-9_]+(?:-[A-Za-z0-9_]+){2})")
_AT_TOKEN_PATTERN = re.compile(r"@([A-Za-z0-9_-]+)")


@dataclass(frozen=True)
class SpeechSegment:
    """One contiguous speaker turn in a parsed speech script."""

    voice: str
    text: str


def normalize_speech_voice(voice: str) -> str:
    """Validate one curated Piper voice id without silently substituting another."""
    normalized = str(voice or "").strip()
    if normalized not in CURATED_PIPER_VOICES:
        choices = ", ".join(sorted(CURATED_PIPER_VOICES))
        raise ValueError(f"unsupported Piper speech voice '{normalized}'; choose one of: {choices}")
    return normalized


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_speech_script(script: str, default_voice: str, max_characters: int = 3000, max_speakers: int = 4) -> List[SpeechSegment]:
    """Parse explicit @piper-voice turns into validated contiguous speech segments.

    This syntax is an OpenACE interpretation of ACE's @speaker workflow, not a
    claim about proprietary SeedAudio or ElevenLabs parsing internals.
    """
    default_voice = normalize_speech_voice(default_voice)
    raw = str(script or "")
    if not raw.strip():
        raise ValueError("speech generation requires a non-empty script")
    if len(raw) > max_characters:
        raise ValueError(f"speech generation script must be at most {max_characters} characters")

    segments: List[SpeechSegment] = []
    current_voice = default_voice
    position = 0
    saw_mention = False
    for match in _MENTION_PATTERN.finditer(raw):
        voice = match.group(1)
        if voice not in CURATED_PIPER_VOICES:
            raise ValueError(f"unknown speech speaker mention '@{voice}'")
        prefix = _clean_text(raw[position:match.start()])
        if prefix:
            segments.append(SpeechSegment(current_voice, prefix))
        current_voice = voice
        position = match.end()
        saw_mention = True

    tail = _clean_text(raw[position:])
    if tail:
        segments.append(SpeechSegment(current_voice, tail))
    if not segments:
        raise ValueError("speech generation script has no spoken text outside speaker mentions")
    if saw_mention:
        for at_match in _AT_TOKEN_PATTERN.finditer(raw):
            token = at_match.group(1)
            if token not in CURATED_PIPER_VOICES and not any(token == segment.voice for segment in segments):
                if "-" in token:
                    raise ValueError(f"unknown speech speaker mention '@{token}'")

    voices: List[str] = []
    for segment in segments:
        if segment.voice not in voices:
            voices.append(segment.voice)
    if len(voices) > max_speakers:
        raise ValueError(f"speech generation supports at most {max_speakers} distinct speakers in one bounded script")
    return segments
