"""
M1 · Rule-based sentiment / energy (Unit 1).
Extended with stronger keyword coverage for hard/colloquial sentences.
"""
from __future__ import annotations
import re

# ── Sentiment keyword tables (ordered: most specific first) ──────────────────
SENTIMENT_KEYWORDS: dict[str, list[str]] = {
    "tired": [
        "tired", "exhausted", "sleepy", "drained", "fatigued", "drowsy",
        "worn out", "worn-out", "dead tired", "super tired", "really tired",
        "full tired", "so tired", "very tired", "kinda tired", "bit tired",
        "can't focus", "cant focus", "low energy", "no energy", "out of energy",
        "burnout", "burnt out", "burned out", "eyes heavy", "need sleep",
    ],
    "stressed": [
        "stressed", "anxious", "worried", "nervous", "overwhelmed",
        "pressure", "under pressure", "panicking", "panic", "freaking out",
        "freak out", "too much", "so much work", "way too much", "loaded",
        "overloaded", "behind", "falling behind", "can't handle", "cant handle",
        "suffocating", "drowning in work", "swamped", "buried",
        "tight deadline", "back to back", "back-to-back",
    ],
    "motivated": [
        "motivated", "energetic", "ready", "pumped", "focused", "great",
        "awesome", "feeling good", "good mood", "super productive", "productive",
        "hyped", "excited", "let's go", "lets go", "on fire", "in the zone",
        "crushing it", "beast mode", "game on", "all set", "bring it",
        "feeling strong", "feeling confident", "feeling amazing",
    ],
    "happy": [
        "happy", "joyful", "cheerful", "content", "pleased", "elated",
        "thrilled", "delighted", "in a good mood", "positive vibes",
    ],
    "sad": [
        "sad", "depressed", "down", "low", "gloomy", "miserable",
        "unhappy", "feeling low", "not okay", "not great",
    ],
    "neutral": [],
}

# Energy level per mood (0=no energy, 1=peak energy)
MOOD_ENERGY: dict[str, float] = {
    "tired":     0.15,
    "stressed":  0.35,
    "sad":       0.30,
    "neutral":   0.60,
    "happy":     0.75,
    "motivated": 0.92,
}

# Modifier keywords that scale energy up or down
_AMPLIFIERS = re.compile(
    r"\b(very|super|really|so|extremely|incredibly|absolutely|completely|totally|full)\b", re.I
)
_DIMINISHERS = re.compile(
    r"\b(a bit|kinda|kind of|somewhat|slightly|a little|not too|pretty much)\b", re.I
)


def _normalize(text: str) -> str:
    return text.lower()


def analyze(text: str) -> dict:
    """Return sentiment label, energy_level [0,1], and keyword hits."""
    low = _normalize(text)
    scores: dict[str, int] = {k: 0 for k in SENTIMENT_KEYWORDS}

    for mood, words in SENTIMENT_KEYWORDS.items():
        for w in words:
            if w in low:
                scores[mood] += low.count(w)

    # Bonus signals
    if "overwhelmed" in low or "overloaded" in low:
        scores["stressed"] += 2
    if "burned out" in low or "burnt out" in low:
        scores["tired"] += 2

    # Pick dominant mood
    best = (
        max(scores, key=lambda k: scores[k])
        if any(scores.values())
        else "neutral"
    )
    if scores[best] == 0:
        best = "neutral"

    energy = MOOD_ENERGY.get(best, MOOD_ENERGY["neutral"])

    # Apply amplifiers / diminishers
    amp_count = len(_AMPLIFIERS.findall(low))
    dim_count = len(_DIMINISHERS.findall(low))
    if amp_count > 0:
        if best in ("tired", "stressed", "sad"):
            energy = max(0.0, energy - 0.05 * amp_count)
        else:
            energy = min(1.0, energy + 0.05 * amp_count)
    if dim_count > 0:
        # Move energy toward neutral
        energy = energy + 0.05 * dim_count * (0.6 - energy) / abs(0.6 - energy + 1e-6)
        energy = max(0.0, min(1.0, energy))

    return {
        "sentiment": best,
        "energy_level": round(float(energy), 3),
        "keyword_hits": {k: v for k, v in scores.items() if v > 0},
    }
