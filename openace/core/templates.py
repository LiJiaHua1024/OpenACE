"""Durable local user-defined song-template library.

This is deliberately local-only: it does not emulate ACE's proprietary community
catalog, collection, download, or cloud-distribution behavior.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from openace.core.models import Project, new_id
from openace.core.platform_utils import (
    atomic_replace,
    is_absolute_filesystem_path,
    read_text_shared,
    sanitize_filename_component,
)
from openace.core.project_store import ProjectStore, normalize_project_tags

TEMPLATE_SCHEMA_VERSION = 1


def _clean_text(value: str, label: str, maximum: int) -> str:
    text = " ".join(str(value or "").split())
    if len(text) > maximum:
        raise ValueError(f"template {label} must be at most {maximum} characters")
    return text


def _safe_filename(value: str) -> str:
    return sanitize_filename_component(value, fallback="asset.bin", max_length=96)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _walk_strings(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _walk_strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _walk_strings(item)


def _rewrite_strings(value: Any, mapping: Dict[str, str]) -> Any:
    if isinstance(value, str):
        return mapping.get(value, value)
    if isinstance(value, list):
        return [_rewrite_strings(item, mapping) for item in value]
    if isinstance(value, dict):
        return {key: _rewrite_strings(item, mapping) for key, item in value.items()}
    return value


def _required_project_media_paths(project: Project) -> List[str]:
    paths: List[str] = []
    if project.video_track.clip is not None:
        paths.append(project.video_track.clip.path)
    for track in project.tracks:
        if track.reference_voice_path:
            paths.append(track.reference_voice_path)
        if track.render_path:
            paths.append(track.render_path)
        for voice in track.unison_voices:
            if voice.reference_voice_path:
                paths.append(voice.reference_voice_path)
        for clip in track.clips:
            paths.append(clip.path)
            snapshot = clip.warp_source or {}
            source_path = snapshot.get("path") if isinstance(snapshot, dict) else None
            if source_path:
                paths.append(str(source_path))
        for clip in track.vocal_clips:
            if clip.render_path:
                paths.append(clip.render_path)
    return [path for path in dict.fromkeys(paths) if path]


class LocalTemplateLibrary:
    """Save and instantiate independent local project templates."""

    def __init__(self, root: Path, instances_root: Path):
        self.root = Path(root)
        self.instances_root = Path(instances_root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.instances_root.mkdir(parents=True, exist_ok=True)

    def _template_dir(self, template_id: str) -> Path:
        safe = "".join(ch for ch in template_id if ch.isalnum() or ch in {"_", "-"})
        if safe != template_id or not safe:
            raise KeyError(f"template not found: {template_id}")
        return self.root / safe

    def _metadata_path(self, template_id: str) -> Path:
        return self._template_dir(template_id) / "template.json"

    def _project_path(self, template_id: str) -> Path:
        return self._template_dir(template_id) / "project.openace.json"

    def _metadata(self, template_id: str) -> Dict[str, Any]:
        path = self._metadata_path(template_id)
        if not path.exists():
            raise KeyError(f"template not found: {template_id}")
        try:
            metadata = json.loads(read_text_shared(path, encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"template metadata is unreadable: {template_id}") from exc
        if metadata.get("schema_version") != TEMPLATE_SCHEMA_VERSION:
            raise ValueError(f"unsupported template schema version: {metadata.get('schema_version')}")
        return metadata

    def list_templates(self, query: str = "") -> List[Dict[str, Any]]:
        templates: List[Dict[str, Any]] = []
        for directory in sorted(self.root.iterdir(), key=lambda item: item.name):
            if not directory.is_dir() or directory.name.startswith("."):
                continue
            try:
                metadata = self._metadata(directory.name)
            except Exception:
                continue
            metadata = dict(metadata)
            metadata.pop("assets", None)
            metadata["id"] = directory.name
            templates.append(metadata)
        needle = " ".join((query or "").lower().split())
        if needle:
            templates = [
                item for item in templates
                if needle in str(item.get("name", "")).lower()
                or needle in str(item.get("description", "")).lower()
                or any(needle in str(tag).lower() for tag in item.get("tags", []))
            ]
        templates.sort(key=lambda item: (-(float(item.get("updated_at") or 0)), str(item.get("name", "")).lower()))
        return templates

    def save_template(self, project: Project, name: str, description: str = "", tags: Optional[List[str]] = None) -> Dict[str, Any]:
        template_name = _clean_text(name, "name", 80)
        if not template_name:
            raise ValueError("template name must be non-empty")
        template_description = _clean_text(description, "description", 500)
        template_tags = normalize_project_tags(tags or [])
        required = _required_project_media_paths(project)
        relative = [path for path in required if not Path(path).is_absolute()]
        if relative:
            raise ValueError("template media references must be absolute durable file paths: " + ", ".join(relative[:4]))
        missing = [path for path in required if not Path(path).is_file()]
        if missing:
            raise ValueError("template cannot be saved because required project media is missing: " + ", ".join(missing[:4]))

        template_id = new_id("template")
        temporary = self.root / f".tmp-{template_id}"
        final = self.root / template_id
        assets_dir = temporary / "assets"
        assets_dir.mkdir(parents=True, exist_ok=False)
        try:
            payload = project.model_dump(mode="json")
            source_paths: List[str] = []
            for raw in _walk_strings(payload):
                if not is_absolute_filesystem_path(raw):
                    continue
                path = Path(raw)
                try:
                    if path.is_file():
                        source_paths.append(str(path.resolve()))
                except OSError:
                    continue
            source_paths = list(dict.fromkeys(source_paths))
            entries: List[Dict[str, Any]] = []
            mapping: Dict[str, str] = {}
            for index, source_text in enumerate(source_paths):
                source = Path(source_text)
                asset_name = f"{index:03d}-{_sha256(source)[:12]}-{_safe_filename(source.name)}"
                destination = assets_dir / asset_name
                shutil.copy2(source, destination)
                entries.append({
                    "asset": asset_name,
                    "source_path": source_text,
                    "sha256": _sha256(destination),
                    "bytes": destination.stat().st_size,
                })
            # Map both resolved and exact serialized spellings after copying. Exact
            # serialized strings are the ones that matter for project references.
            for entry in entries:
                asset_path = final / "assets" / entry["asset"]
                mapping[entry["source_path"]] = str(asset_path)
            for raw in _walk_strings(payload):
                if is_absolute_filesystem_path(raw):
                    try:
                        resolved = str(Path(raw).resolve())
                    except OSError:
                        continue
                    if resolved in mapping:
                        mapping[raw] = mapping[resolved]
            payload = _rewrite_strings(payload, mapping)
            template_project = Project.model_validate(payload)
            template_project.save(temporary / "project.openace.json")
            now = time.time()
            metadata = {
                "schema_version": TEMPLATE_SCHEMA_VERSION,
                "id": template_id,
                "name": template_name,
                "description": template_description,
                "tags": template_tags,
                "source_project_id": project.id,
                "source_project_title": project.title,
                "track_count": len(project.tracks),
                "asset_count": len(entries),
                "asset_bytes": sum(int(item["bytes"]) for item in entries),
                "assets": entries,
                "created_at": now,
                "updated_at": now,
                "local_only": True,
            }
            (temporary / "template.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
            atomic_replace(temporary, final)
            return dict(metadata)
        except Exception:
            shutil.rmtree(temporary, ignore_errors=True)
            raise

    def _verified_assets(self, template_id: str) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        metadata = self._metadata(template_id)
        assets = list(metadata.get("assets") or [])
        directory = self._template_dir(template_id)
        for item in assets:
            asset_name = str(item.get("asset", ""))
            if not asset_name or "/" in asset_name or "\\" in asset_name or Path(asset_name).name != asset_name:
                raise ValueError("template metadata contains an unsafe asset path")
            asset = directory / "assets" / asset_name
            if not asset.is_file():
                raise ValueError(f"template asset is missing: {item.get('asset')}")
            if _sha256(asset) != item.get("sha256"):
                raise ValueError(f"template asset failed integrity validation: {item.get('asset')}")
        return metadata, assets

    def instantiate(self, template_id: str, store: ProjectStore, title: Optional[str] = None) -> Project:
        metadata, assets = self._verified_assets(template_id)
        template_project_path = self._project_path(template_id)
        if not template_project_path.exists():
            raise ValueError("template project payload is missing")
        template_project = Project.load(template_project_path)
        project = Project.model_validate(template_project.model_dump(mode="json"))
        project.id = new_id("project")
        project.title = _clean_text(title or str(metadata.get("name") or "Template project"), "project title", 120) or "Template project"
        project.metadata = dict(project.metadata or {})
        project.metadata["pinned"] = False
        project.metadata["template_instance_of"] = template_id
        project.metadata["template_name"] = metadata.get("name", "")
        project.created_at = time.time()
        project.render_job_awareness = {}

        instance_assets = self.instances_root / project.id / "assets"
        instance_assets.mkdir(parents=True, exist_ok=False)
        try:
            mapping: Dict[str, str] = {}
            payload = project.model_dump(mode="json")
            for item in assets:
                source = self._template_dir(template_id) / "assets" / item["asset"]
                destination = instance_assets / item["asset"]
                shutil.copy2(source, destination)
                if _sha256(destination) != item["sha256"]:
                    raise ValueError(f"instantiated template asset failed integrity validation: {item['asset']}")
                mapping[str(source)] = str(destination)
                mapping[str(source.resolve())] = str(destination)
            payload = _rewrite_strings(payload, mapping)
            project = Project.model_validate(payload)
            project.id = project.id
            project.touch()
            store.save(project)
            return project
        except Exception:
            shutil.rmtree(self.instances_root / project.id, ignore_errors=True)
            raise

    def cleanup_instance_assets(self, project_id: str) -> None:
        safe = "".join(ch for ch in project_id if ch.isalnum() or ch in {"_", "-"})
        if safe and safe == project_id:
            shutil.rmtree(self.instances_root / safe, ignore_errors=True)

    def delete_template(self, template_id: str) -> bool:
        directory = self._template_dir(template_id)
        if not directory.exists():
            return False
        # Deletion is the remediation path for corrupt local template directories;
        # instantiation/listing validate metadata strictly, but delete must not.
        shutil.rmtree(directory)
        return True
