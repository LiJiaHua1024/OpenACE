"""Durable local editable sample-clip library.

This is deliberately local-only and does not emulate ACE's proprietary community
sample catalog, collection, download, or cloud distribution behavior.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from openace.core.midi_clips import clone_midi_clip_for_insert, find_midi_clip, require_midi_track
from openace.core.models import MidiClip, Project, TrackType, new_id
from openace.core.partial_clips import copy_vocal_clip, paste_vocal_clip
from openace.core.project_store import normalize_project_tags

SAMPLE_SCHEMA_VERSION = 1
MAX_SAMPLE_PAYLOAD_BYTES = 1024 * 1024


def _clean_text(value: str, label: str, maximum: int) -> str:
    text = " ".join(str(value or "").split())
    if len(text) > maximum:
        raise ValueError(f"sample {label} must be at most {maximum} characters")
    return text


class LocalSampleLibrary:
    """Save and insert user-defined local editable MIDI/vocal sample clips."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _sample_dir(self, sample_id: str) -> Path:
        safe = "".join(ch for ch in sample_id if ch.isalnum() or ch in {"_", "-"})
        if safe != sample_id or not safe:
            raise KeyError(f"sample not found: {sample_id}")
        return self.root / safe

    def _sample_path(self, sample_id: str) -> Path:
        return self._sample_dir(sample_id) / "sample.json"

    def _read(self, sample_id: str) -> Dict[str, Any]:
        path = self._sample_path(sample_id)
        if not path.exists():
            raise KeyError(f"sample not found: {sample_id}")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"sample payload is unreadable: {sample_id}") from exc
        if payload.get("schema_version") != SAMPLE_SCHEMA_VERSION:
            raise ValueError(f"unsupported sample schema version: {payload.get('schema_version')}")
        if payload.get("kind") not in {"midi", "vocal"} or not isinstance(payload.get("payload"), dict):
            raise ValueError("sample payload is malformed")
        return payload

    def list_samples(self, query: str = "") -> List[Dict[str, Any]]:
        samples: List[Dict[str, Any]] = []
        for directory in sorted(self.root.iterdir(), key=lambda item: item.name):
            if not directory.is_dir() or directory.name.startswith("."):
                continue
            try:
                payload = self._read(directory.name)
            except Exception:
                continue
            item = {key: value for key, value in payload.items() if key != "payload"}
            item["id"] = directory.name
            samples.append(item)
        needle = " ".join((query or "").lower().split())
        if needle:
            samples = [
                item for item in samples
                if needle in str(item.get("name", "")).lower()
                or needle in str(item.get("description", "")).lower()
                or any(needle in str(tag).lower() for tag in item.get("tags", []))
            ]
        samples.sort(key=lambda item: (-(float(item.get("updated_at") or 0)), str(item.get("name", "")).lower()))
        return samples

    def _write(self, kind: str, clip_payload: Dict[str, Any], project: Project, source_clip_id: str, name: str, description: str, tags: Optional[List[str]], extra: Dict[str, Any]) -> Dict[str, Any]:
        sample_name = _clean_text(name, "name", 80)
        if not sample_name:
            raise ValueError("sample name must be non-empty")
        sample_description = _clean_text(description, "description", 500)
        sample_tags = normalize_project_tags(tags or [])
        sample_id = new_id("sample")
        directory = self.root / sample_id
        temporary = self.root / f".tmp-{sample_id}"
        temporary.mkdir(parents=True, exist_ok=False)
        try:
            now = time.time()
            payload = {
                "schema_version": SAMPLE_SCHEMA_VERSION,
                "id": sample_id,
                "kind": kind,
                "name": sample_name,
                "description": sample_description,
                "tags": sample_tags,
                "source_project_id": project.id,
                "source_project_title": project.title,
                "source_clip_id": source_clip_id,
                "created_at": now,
                "updated_at": now,
                "local_only": True,
                **extra,
                "payload": clip_payload,
            }
            raw = json.dumps(payload, ensure_ascii=False, indent=2)
            if len(raw.encode("utf-8")) > MAX_SAMPLE_PAYLOAD_BYTES:
                raise ValueError("sample clip payload exceeds the 1 MiB local-library bound")
            (temporary / "sample.json").write_text(raw, encoding="utf-8")
            temporary.rename(directory)
            return {key: value for key, value in payload.items() if key != "payload"}
        except Exception:
            shutil.rmtree(temporary, ignore_errors=True)
            raise

    def save_midi_sample(self, project: Project, clip_id: str, name: str, description: str = "", tags: Optional[List[str]] = None) -> Dict[str, Any]:
        source_track, clip = find_midi_clip(project, clip_id)
        payload = clip.model_dump(mode="json")
        payload.pop("id", None)
        payload.pop("start_ticks", None)
        return self._write("midi", payload, project, clip_id, name or clip.name, description, tags, {
            "duration_ticks": int(clip.duration_ticks),
            "note_count": len(clip.notes),
            "controller_lane_count": len(clip.controller_curves or {}),
            "source_track_type": str(source_track.type),
        })

    def save_vocal_sample(self, project: Project, track_id: str, clip_id: str, name: str, description: str = "", tags: Optional[List[str]] = None) -> Dict[str, Any]:
        payload = copy_vocal_clip(project, track_id, clip_id)
        duration = int(payload["clip"]["duration_ticks"])
        return self._write("vocal", payload, project, clip_id, name or str(payload["clip"].get("name") or "Vocal sample"), description, tags, {
            "duration_ticks": duration,
            "note_count": len(payload.get("notes") or []),
            "breath_count": len(payload.get("breaths") or []),
            "source_track_type": str(TrackType.VOCAL),
        })

    def insert_sample(self, project: Project, sample_id: str, target_track_id: str, start_ticks: int) -> Dict[str, Any]:
        sample = self._read(sample_id)
        start_ticks = int(start_ticks)
        if start_ticks < 0:
            raise ValueError("sample insertion start must be non-negative")
        if sample["kind"] == "midi":
            target = require_midi_track(project, target_track_id)
            clip_payload = dict(sample["payload"])
            clip_payload["start_ticks"] = 0
            clip = MidiClip.model_validate(clip_payload)
            inserted = clone_midi_clip_for_insert(clip, start_ticks)
            type_conversion = str(sample.get("source_track_type")) != str(target.type)
            if type_conversion and target.type == TrackType.MIDI:
                from openace.core.midi_clips import strip_ai_instrument_expression_data
                strip_ai_instrument_expression_data(inserted)
            target.midi_clips.append(inserted)
            target.midi_clips.sort(key=lambda item: (item.start_ticks, item.id))
            project.touch()
            return {"kind": "midi", "clip": inserted, "type_conversion": type_conversion, "project": project}
        if sample["kind"] == "vocal":
            result = paste_vocal_clip(project, target_track_id, sample["payload"], start_ticks)
            return {"kind": "vocal", **result, "project": project}
        raise ValueError("unsupported sample kind")

    def delete_sample(self, sample_id: str) -> bool:
        directory = self._sample_dir(sample_id)
        if not directory.exists():
            return False
        # Delete remains the remediation path even if the payload is corrupt.
        shutil.rmtree(directory)
        return True
