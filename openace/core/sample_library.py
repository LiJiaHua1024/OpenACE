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
from openace.core.editing import validate_project
from openace.core.models import MidiClip, Project, TrackType, new_id
from openace.core.partial_clips import copy_vocal_clip, midi_clip_piece, paste_vocal_clip, split_vocal_clip_at
from openace.core.platform_utils import atomic_replace, read_text_shared
from openace.core.project_store import normalize_project_tags

SAMPLE_SCHEMA_VERSION = 1
MAX_SAMPLE_PAYLOAD_BYTES = 1024 * 1024


def _clean_text(value: str, label: str, maximum: int) -> str:
    text = " ".join(str(value or "").split())
    if len(text) > maximum:
        raise ValueError(f"sample {label} must be at most {maximum} characters")
    return text


def _strict_int(value: Any, label: str) -> int:
    """Return one real JSON/Python integer, rejecting boolean and lossy coercion."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    return int(value)


def _arrangement_entries(payload: Dict[str, Any], kind: str) -> List[Dict[str, Any]]:
    """Validate strict local arrangement-sample payload structure before insertion."""
    try:
        range_ticks = _strict_int(payload.get("range_ticks"), f"{kind} sample range")
    except Exception as exc:
        raise ValueError(f"{kind} sample range is malformed") from exc
    entries = payload.get("clips")
    if range_ticks <= 0 or not isinstance(entries, list) or not entries:
        raise ValueError(f"{kind} sample payload is empty or malformed")
    validated: List[Dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(f"{kind} sample clip entries are malformed")
        try:
            relative_start = _strict_int(entry.get("relative_start"), f"{kind} sample relative start")
        except Exception as exc:
            raise ValueError(f"{kind} sample relative starts are malformed") from exc
        if relative_start < 0 or relative_start >= range_ticks:
            raise ValueError(f"{kind} sample relative starts must remain inside the captured range")
        if kind == "midi_arrangement":
            clip_payload = entry.get("clip")
            if not isinstance(clip_payload, dict):
                raise ValueError("MIDI arrangement sample clip payload is malformed")
            try:
                duration = _strict_int(clip_payload.get("duration_ticks"), "MIDI arrangement sample clip duration")
            except Exception as exc:
                raise ValueError("MIDI arrangement sample clip duration is malformed") from exc
        else:
            clip_payload = entry.get("payload")
            if not isinstance(clip_payload, dict) or not isinstance(clip_payload.get("clip"), dict):
                raise ValueError("vocal arrangement sample clip payload is malformed")
            try:
                duration = _strict_int(clip_payload["clip"].get("duration_ticks"), "vocal arrangement sample clip duration")
            except Exception as exc:
                raise ValueError("vocal arrangement sample clip duration is malformed") from exc
        if duration <= 0 or relative_start + duration > range_ticks:
            raise ValueError(f"{kind} sample clips must remain inside the captured range")
        validated.append(entry)
    return validated


def _rehome_vocal_notes_inside_existing_shells(track) -> None:
    """Repair missing membership only when a note already fits one durable shell."""
    clips = list(track.vocal_clips or [])
    clip_ids = {clip.id for clip in clips}
    for note in track.notes:
        if note.clip_id in clip_ids:
            continue
        containing = [
            clip for clip in clips
            if int(clip.start_ticks) <= int(note.start_ticks)
            and int(note.start_ticks) + int(note.duration_ticks) <= int(clip.start_ticks) + int(clip.duration_ticks)
        ]
        if containing:
            note.clip_id = containing[-1].id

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
            payload = json.loads(read_text_shared(path, encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"sample payload is unreadable: {sample_id}") from exc
        if not isinstance(payload, dict):
            raise ValueError("sample payload is malformed")
        if payload.get("schema_version") != SAMPLE_SCHEMA_VERSION:
            raise ValueError(f"unsupported sample schema version: {payload.get('schema_version')}")
        if payload.get("kind") not in {"midi", "vocal", "midi_arrangement", "vocal_arrangement"} or not isinstance(payload.get("payload"), dict):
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
            atomic_replace(temporary, directory)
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

    def save_arrangement_sample(self, project: Project, track_id: str, start_ticks: int, end_ticks: int, name: str, description: str = "", tags: Optional[List[str]] = None) -> Dict[str, Any]:
        """Save one editable score lane's half-open arrangement range as a local sample.

        This bounded operation intentionally handles exactly one MIDI/AI-instrument or
        vocal lane. Multi-lane arrangement capture and audio/video content are rejected
        by callers rather than silently flattened.
        """
        start = _strict_int(start_ticks, "arrangement sample start")
        end = _strict_int(end_ticks, "arrangement sample end")
        if end <= start or start < 0:
            raise ValueError("arrangement sample range must be a positive non-negative half-open range")
        track = project.track(track_id)
        if track.type in {TrackType.MIDI, TrackType.AI_INSTRUMENT}:
            entries = []
            for clip in sorted(track.midi_clips or [], key=lambda item: (item.start_ticks, item.id)):
                clip_end = int(clip.start_ticks) + int(clip.duration_ticks)
                if clip_end <= start or int(clip.start_ticks) >= end:
                    continue
                piece = midi_clip_piece(clip, start, end, fresh=True)
                relative_start = int(piece.start_ticks) - start
                piece.start_ticks = 0
                clip_payload = piece.model_dump(mode="json")
                clip_payload.pop("id", None)
                entries.append({"relative_start": relative_start, "clip": clip_payload})
            note_count = sum(len(entry["clip"].get("notes") or []) for entry in entries)
            if not entries or not note_count:
                raise ValueError("arrangement sample range contains no editable MIDI score notes")
            payload = {"range_ticks": end - start, "clips": entries}
            return self._write("midi_arrangement", payload, project, f"arrangement:{track_id}:{start}:{end}", name, description, tags, {
                "duration_ticks": end - start,
                "note_count": note_count,
                "controller_lane_count": max((len(entry["clip"].get("controller_curves") or {}) for entry in entries), default=0),
                "arrangement_clip_count": len(entries),
                "source_track_type": str(track.type),
            })
        if track.type != TrackType.VOCAL:
            raise ValueError("arrangement samples support only vocal, General MIDI, or AI-instrument score tracks; audio/video content is unsupported")

        working = project.model_copy(deep=True)
        _rehome_vocal_notes_inside_existing_shells(working.track(track_id))
        source_clips = [
            clip for clip in list(working.track(track_id).vocal_clips or [])
            if int(clip.start_ticks) < end and int(clip.start_ticks) + int(clip.duration_ticks) > start
        ]
        if not source_clips:
            raise ValueError("arrangement sample range contains no durable vocal clips")
        selected_ids: List[str] = []
        for source in source_clips:
            current_id = source.id
            current = next(item for item in working.track(track_id).vocal_clips or [] if item.id == current_id)
            clip_end = int(current.start_ticks) + int(current.duration_ticks)
            if start > int(current.start_ticks) and start < clip_end:
                split = split_vocal_clip_at(working, track_id, current_id, start)
                current_id = str(split["second_clip_id"])
                current = next(item for item in working.track(track_id).vocal_clips or [] if item.id == current_id)
                clip_end = int(current.start_ticks) + int(current.duration_ticks)
            if end > int(current.start_ticks) and end < clip_end:
                split = split_vocal_clip_at(working, track_id, current_id, end)
                current_id = str(split["first_clip_id"])
            selected_ids.append(current_id)

        work_track = working.track(track_id)
        selected_clips = [clip for clip in work_track.vocal_clips or [] if clip.id in selected_ids]
        selected_clips.sort(key=lambda item: (item.start_ticks, item.id))
        shells = [(int(clip.start_ticks), int(clip.start_ticks) + int(clip.duration_ticks)) for clip in selected_clips]
        for note in work_track.notes:
            note_start = int(note.start_ticks)
            note_end = note_start + int(note.duration_ticks)
            if note_start < end and note_end > start and not any(shell_start <= note_start and note_end <= shell_end for shell_start, shell_end in shells):
                raise ValueError("arrangement vocal range contains notes outside durable vocal clip shells")
        for breath in work_track.breaths:
            breath_start = int(breath.start_ticks)
            if start <= breath_start < end and not any(shell_start <= breath_start < shell_end for shell_start, shell_end in shells):
                raise ValueError("arrangement vocal range contains breaths outside durable vocal clip shells")

        entries = []
        note_count = 0
        breath_count = 0
        for clip in selected_clips:
            clip_payload = copy_vocal_clip(working, track_id, clip.id)
            entries.append({"relative_start": int(clip.start_ticks) - start, "payload": clip_payload})
            note_count += len(clip_payload.get("notes") or [])
            breath_count += len(clip_payload.get("breaths") or [])
        if not entries or not note_count:
            raise ValueError("arrangement sample range contains no editable vocal score notes")
        payload = {"range_ticks": end - start, "clips": entries}
        return self._write("vocal_arrangement", payload, project, f"arrangement:{track_id}:{start}:{end}", name, description, tags, {
            "duration_ticks": end - start,
            "note_count": note_count,
            "breath_count": breath_count,
            "arrangement_clip_count": len(entries),
            "source_track_type": str(TrackType.VOCAL),
        })

    def insert_sample(self, project: Project, sample_id: str, target_track_id: str, start_ticks: int) -> Dict[str, Any]:
        sample = self._read(sample_id)
        start_ticks = _strict_int(start_ticks, "sample insertion start")
        if start_ticks < 0:
            raise ValueError("sample insertion start must be non-negative")
        if sample["kind"] == "midi":
            target = require_midi_track(project, target_track_id)
            clip_payload = dict(sample["payload"])
            clip_payload["start_ticks"] = 0
            try:
                clip = MidiClip.model_validate(clip_payload)
            except TypeError as exc:
                raise ValueError("MIDI sample payload is malformed") from exc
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
            try:
                result = paste_vocal_clip(project, target_track_id, sample["payload"], start_ticks)
            except TypeError as exc:
                raise ValueError("vocal sample payload is malformed") from exc
            return {"kind": "vocal", **result, "project": project}
        if sample["kind"] == "midi_arrangement":
            working = project.model_copy(deep=True)
            target = require_midi_track(working, target_track_id)
            entries = _arrangement_entries(sample["payload"], "midi_arrangement")
            inserted_clips = []
            type_conversion = str(sample.get("source_track_type")) != str(target.type)
            for entry in entries:
                relative_start = int(entry.get("relative_start", -1))
                if relative_start < 0:
                    raise ValueError("MIDI arrangement sample relative starts must be non-negative")
                clip_payload = dict(entry.get("clip") or {})
                clip_payload["start_ticks"] = 0
                try:
                    clip = MidiClip.model_validate(clip_payload)
                except TypeError as exc:
                    raise ValueError("MIDI arrangement sample payload is malformed") from exc
                inserted = clone_midi_clip_for_insert(clip, start_ticks + relative_start)
                if type_conversion and target.type == TrackType.MIDI:
                    from openace.core.midi_clips import strip_ai_instrument_expression_data
                    strip_ai_instrument_expression_data(inserted)
                target.midi_clips.append(inserted)
                inserted_clips.append(inserted)
            target.midi_clips.sort(key=lambda item: (item.start_ticks, item.id))
            working.touch()
            validate_project(working)
            source_target = project.track(target_track_id)
            target_after = working.track(target_track_id)
            source_target.midi_clips = target_after.midi_clips
            project.updated_at = working.updated_at
            validate_project(project)
            return {"kind": "midi_arrangement", "clips": [clip.model_dump(mode="json") for clip in inserted_clips], "midi_clips_inserted": len(inserted_clips), "type_conversion": type_conversion, "project": project}
        if sample["kind"] == "vocal_arrangement":
            working = project.model_copy(deep=True)
            entries = _arrangement_entries(sample["payload"], "vocal_arrangement")
            results = []
            for entry in sorted(entries, key=lambda item: int(item.get("relative_start", 0))):
                relative_start = int(entry.get("relative_start", -1))
                if relative_start < 0 or not isinstance(entry.get("payload"), dict):
                    raise ValueError("vocal arrangement sample payload is malformed")
                try:
                    results.append(paste_vocal_clip(working, target_track_id, entry["payload"], start_ticks + relative_start))
                except TypeError as exc:
                    raise ValueError("vocal arrangement sample payload is malformed") from exc
            working.touch()
            validate_project(working)
            source_target = project.track(target_track_id)
            target_after = working.track(target_track_id)
            source_target.notes = target_after.notes
            source_target.vocal_clips = target_after.vocal_clips
            source_target.breaths = target_after.breaths
            project.updated_at = working.updated_at
            validate_project(project)
            return {
                "kind": "vocal_arrangement",
                "vocal_clips_inserted": len(results),
                "vocal_notes_pasted": sum(int(item.get("vocal_notes_pasted") or 0) for item in results),
                "breaths_pasted": sum(int(item.get("breaths_pasted") or 0) for item in results),
                "clip_ids": [item["clip_id"] for item in results],
                "project": project,
            }
        raise ValueError("unsupported sample kind")

    def delete_sample(self, sample_id: str) -> bool:
        directory = self._sample_dir(sample_id)
        if not directory.exists():
            return False
        # Delete remains the remediation path even if the payload is corrupt.
        shutil.rmtree(directory)
        return True
