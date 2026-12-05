# Task347 Canonical Naming Delta QC

No defects found.

- MCP exposed schema includes canonical `import_musicxml_into_project` with truthful mixed/instrumental documentation and the exact source-parts vs touched-tracks count distinction. Legacy `import_vocal_musicxml_into_project` is exposed only as a backward-compatible alias description.
- Canonical and legacy MCP direct imports both succeeded with `instrumental_parts_imported=2`, `instrumental_tracks_imported=2`, `instrumental_clips_imported=2` for targetless mixed import.
- Canonical and legacy CLI commands both succeeded rc0 with identical truthful counts.
- Canonical and legacy API routes both succeeded; OpenAPI exposes canonical `/api/projects/{project_id}/import-musicxml` and hides legacy `/import-vocal-musicxml`.
- Canonical merge probe proved the intended distinction: two source instrumental parts produced `instrumental_parts_imported=2`, `instrumental_tracks_imported=1`, `instrumental_clips_imported=2` on one MIDI target.
- Production browser mixed drop posted only to `/import-musicxml` and imported exact mixed content cleanly.
