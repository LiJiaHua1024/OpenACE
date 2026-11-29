"""Truthful built-in mixer effect processing shared by exports and validation."""
from __future__ import annotations

import math
from typing import Iterable, Tuple

import numpy as np
from scipy.signal import lfilter
from numba import njit

from openace.core.models import CompressorSettings, EQ3Band, EffectInstance


def effect_is_processing(effect: EffectInstance) -> bool:
    return bool(effect.active and not effect.bypassed)


def _rbj_peaking(sample_rate: int, band: EQ3Band) -> Tuple[np.ndarray, np.ndarray]:
    frequency = min(float(band.frequency_hz), sample_rate * 0.45)
    gain = float(band.gain_db)
    q = float(band.q)
    amplitude = 10.0 ** (gain / 40.0)
    omega = 2.0 * math.pi * frequency / sample_rate
    sine = math.sin(omega)
    cosine = math.cos(omega)
    alpha = sine / (2.0 * q)
    b0 = 1.0 + alpha * amplitude
    b1 = -2.0 * cosine
    b2 = 1.0 - alpha * amplitude
    a0 = 1.0 + alpha / amplitude
    a1 = -2.0 * cosine
    a2 = 1.0 - alpha / amplitude
    return np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64), np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)


def _rbj_shelf(sample_rate: int, band: EQ3Band, high: bool) -> Tuple[np.ndarray, np.ndarray]:
    frequency = min(float(band.frequency_hz), sample_rate * 0.45)
    gain = float(band.gain_db)
    amplitude = 10.0 ** (gain / 40.0)
    omega = 2.0 * math.pi * frequency / sample_rate
    sine = math.sin(omega)
    cosine = math.cos(omega)
    # WebAudio shelf filters expose a fixed slope rather than a user Q. Match that
    # real playback behavior with the standard S=1 RBJ shelf instead of pretending
    # the ACE shelf-Q control is implemented.
    alpha = sine / math.sqrt(2.0)
    beta = 2.0 * math.sqrt(amplitude) * alpha
    if high:
        b0 = amplitude * ((amplitude + 1.0) + (amplitude - 1.0) * cosine + beta)
        b1 = -2.0 * amplitude * ((amplitude - 1.0) + (amplitude + 1.0) * cosine)
        b2 = amplitude * ((amplitude + 1.0) + (amplitude - 1.0) * cosine - beta)
        a0 = (amplitude + 1.0) - (amplitude - 1.0) * cosine + beta
        a1 = 2.0 * ((amplitude - 1.0) - (amplitude + 1.0) * cosine)
        a2 = (amplitude + 1.0) - (amplitude - 1.0) * cosine - beta
    else:
        b0 = amplitude * ((amplitude + 1.0) - (amplitude - 1.0) * cosine + beta)
        b1 = 2.0 * amplitude * ((amplitude - 1.0) - (amplitude + 1.0) * cosine)
        b2 = amplitude * ((amplitude + 1.0) - (amplitude - 1.0) * cosine - beta)
        a0 = (amplitude + 1.0) + (amplitude - 1.0) * cosine + beta
        a1 = -2.0 * ((amplitude - 1.0) + (amplitude + 1.0) * cosine)
        a2 = (amplitude + 1.0) + (amplitude - 1.0) * cosine - beta
    return np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64), np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)


def apply_eq3(data: np.ndarray, sample_rate: int, effect: EffectInstance) -> np.ndarray:
    if data.ndim == 1:
        data = data[:, None]
    if not len(data):
        return data.astype(np.float32, copy=False)
    assert effect.eq3 is not None
    settings = effect.eq3
    processed = data.astype(np.float64, copy=False)
    for band, kind in ((settings.low, "low"), (settings.mid, "mid"), (settings.high, "high")):
        if abs(float(band.gain_db)) < 1e-12:
            continue
        b, a = _rbj_peaking(sample_rate, band) if kind == "mid" else _rbj_shelf(sample_rate, band, kind == "high")
        processed = lfilter(b, a, processed, axis=0)
    return np.asarray(processed, dtype=np.float32)




def _compressor_gain_reduction_db(level_db: np.ndarray, settings: CompressorSettings) -> np.ndarray:
    over = level_db - float(settings.threshold_db)
    ratio_scale = 1.0 - 1.0 / float(settings.ratio)
    knee = float(settings.knee_db)
    if knee <= 1e-9:
        return np.maximum(0.0, over) * ratio_scale
    reduction = np.zeros_like(over, dtype=np.float64)
    hard = over >= knee / 2.0
    soft = (over > -knee / 2.0) & ~hard
    reduction[hard] = over[hard] * ratio_scale
    reduction[soft] = ((over[soft] + knee / 2.0) ** 2) / (2.0 * knee) * ratio_scale
    return reduction


@njit(cache=True)
def _smooth_compressor_reduction(target: np.ndarray, attack_coeff: float, release_coeff: float) -> np.ndarray:
    smoothed = np.empty_like(target)
    current = 0.0
    for index in range(len(target)):
        value = target[index]
        coeff = attack_coeff if value > current else release_coeff
        current = coeff * current + (1.0 - coeff) * value
        smoothed[index] = current
    return smoothed


def apply_little_compressor(data: np.ndarray, sample_rate: int, effect: EffectInstance) -> np.ndarray:
    if data.ndim == 1:
        data = data[:, None]
    if not len(data):
        return data.astype(np.float32, copy=False)
    assert effect.little_compressor is not None
    settings = effect.little_compressor
    source = data.astype(np.float64, copy=False)
    peak = np.max(np.abs(source), axis=1)
    level_db = 20.0 * np.log10(np.maximum(peak, 1e-7))
    target = _compressor_gain_reduction_db(level_db, settings)
    attack_coeff = math.exp(-1.0 / max(1.0, sample_rate * float(settings.attack_ms) / 1000.0))
    release_coeff = math.exp(-1.0 / max(1.0, sample_rate * float(settings.release_ms) / 1000.0))

    smoothed = _smooth_compressor_reduction(target, attack_coeff, release_coeff)
    gain = 10.0 ** ((float(settings.makeup_db) - smoothed) / 20.0)
    return np.asarray(source * gain[:, None], dtype=np.float32)


def apply_effect_chain(data: np.ndarray, sample_rate: int, effects: Iterable[EffectInstance]) -> np.ndarray:
    processed = data
    for effect in effects:
        if not effect_is_processing(effect):
            continue
        if effect.type == "eq3":
            processed = apply_eq3(processed, sample_rate, effect)
        elif effect.type == "little_compressor":
            processed = apply_little_compressor(processed, sample_rate, effect)
        else:
            raise ValueError(f"unsupported built-in effect type: {effect.type}")
    return processed
