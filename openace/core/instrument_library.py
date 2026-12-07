"""Local persistent AI-instrument Unison presets.

ACE documents cloud/account-linked Unison presets. OpenACE intentionally stores
user presets locally; no ACE cloud sync or proprietary premade preset content is
claimed.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from openace.core.instruments import validate_instrument_name
from openace.core.models import new_id
from openace.core.platform_utils import atomic_write_text, read_text_shared

MAX_LAYERS = 8


class InstrumentUnisonPresetLayer(BaseModel):
    instrument_name: str
    gain: float = Field(default=1.0, ge=0.0, le=2.0)


class InstrumentUnisonPreset(BaseModel):
    id: str = Field(default_factory=lambda: new_id("instrumentunisonpreset"))
    name: str
    tags: List[str] = Field(default_factory=list)
    offset_ms: float = Field(default=12.0, ge=0.0, le=50.0)
    spread: float = Field(default=0.5, ge=0.0, le=1.0)
    layers: List[InstrumentUnisonPresetLayer]
    created_at: float = Field(default_factory=time.time)
    updated_at: float = Field(default_factory=time.time)
    storage_scope: str = "local-openace"


def validate_instrument_preset_fields(name: str, tags: Optional[List[str]], offset_ms: float, spread: float, layers: List[Dict]) -> Dict:
    name = str(name).strip()
    if not name:
        raise ValueError("instrument unison preset name must not be empty")
    if len(name) > 80:
        raise ValueError("instrument unison preset name must be at most 80 characters")
    clean_tags = []
    for tag in tags or []:
        tag = str(tag).strip()
        if tag and len(tag) <= 32 and tag not in clean_tags:
            clean_tags.append(tag)
    if len(clean_tags) > 12:
        raise ValueError("at most 12 instrument unison preset tags are supported")
    offset_ms = float(offset_ms)
    spread = float(spread)
    if not 0.0 <= offset_ms <= 50.0:
        raise ValueError("instrument unison preset offset must be within 0-50 ms")
    if not 0.0 <= spread <= 1.0:
        raise ValueError("instrument unison preset spread must be normalized in [0, 1]")
    if not 1 <= len(layers) <= MAX_LAYERS:
        raise ValueError(f"instrument unison preset requires 1-{MAX_LAYERS} layers")
    clean_layers = []
    for layer in layers:
        item = InstrumentUnisonPresetLayer.model_validate(layer)
        item.instrument_name = validate_instrument_name(item.instrument_name)
        clean_layers.append(item)
    return {"name": name, "tags": clean_tags, "offset_ms": offset_ms, "spread": spread, "layers": clean_layers}


class InstrumentLibrary:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.presets_path = self.root / "instrument_unison_presets.json"

    def _load(self) -> List[InstrumentUnisonPreset]:
        if not self.presets_path.exists():
            return []
        try:
            return [InstrumentUnisonPreset.model_validate(item) for item in json.loads(read_text_shared(self.presets_path, encoding="utf-8"))]
        except Exception:
            return []

    def _save(self, presets: List[InstrumentUnisonPreset]) -> None:
        atomic_write_text(
            self.presets_path,
            json.dumps([preset.model_dump(mode="json") for preset in presets], ensure_ascii=False, indent=2),
        )

    def list_presets(self) -> List[InstrumentUnisonPreset]:
        return sorted(self._load(), key=lambda preset: preset.updated_at, reverse=True)

    def get_preset(self, preset_id: str) -> InstrumentUnisonPreset:
        for preset in self._load():
            if preset.id == preset_id:
                return preset
        raise KeyError(f"instrument unison preset not found: {preset_id}")

    def save_preset(self, name: str, tags: Optional[List[str]], offset_ms: float, spread: float, layers: List[Dict]) -> InstrumentUnisonPreset:
        fields = validate_instrument_preset_fields(name, tags, offset_ms, spread, layers)
        now = time.time()
        preset = InstrumentUnisonPreset(id=new_id("instrumentunisonpreset"), created_at=now, updated_at=now, **fields)
        presets = self._load()
        presets.append(preset)
        self._save(presets)
        return preset

    def update_preset(self, preset_id: str, name: Optional[str] = None, tags: Optional[List[str]] = None) -> InstrumentUnisonPreset:
        presets = self._load()
        for index, preset in enumerate(presets):
            if preset.id != preset_id:
                continue
            candidate = preset.model_copy(update={"name": preset.name if name is None else name, "tags": preset.tags if tags is None else tags, "updated_at": time.time()})
            fields = validate_instrument_preset_fields(candidate.name, candidate.tags, candidate.offset_ms, candidate.spread, [layer.model_dump(mode="json") for layer in candidate.layers])
            candidate = candidate.model_copy(update=fields)
            presets[index] = candidate
            self._save(presets)
            return candidate
        raise KeyError(f"instrument unison preset not found: {preset_id}")

    def delete_preset(self, preset_id: str) -> InstrumentUnisonPreset:
        presets = self._load()
        for index, preset in enumerate(presets):
            if preset.id == preset_id:
                presets.pop(index)
                self._save(presets)
                return preset
        raise KeyError(f"instrument unison preset not found: {preset_id}")
