# Media Smart Collections QA

Tested in visible Chrome against the restarted local backend with cache-busting. Added three fixture inputs: `smartqa_short.wav` (valid 2s), `smartqa_long.wav` (valid 61s), and `smartqa_invalid.wav` (invalid). Counts were compared against independent `/api/media` plus current-project clip-path truth.

## Results

- **PASS — truthful counts:** initial DOM counts exactly matched API-derived truth: all `326`, valid `324`, invalid `2`, in use `0`, unused `326`, long `3`, short `321`, tagged `1`, untagged `325`.
- **PASS — valid/invalid/long/short filtering:** with search `smartqa_`, Invalid isolated only `smartqa_invalid.wav`; Long isolated only `smartqa_long.wav`; Short isolated only `smartqa_short.wav`; Valid showed exactly the long and short valid fixtures.
- **PASS — tag edit updates counts live:** editing `smartqa_short.wav` to tag `smarttag` and folder `smartfolder` updated Tagged `1→2` and Untagged `325→324` without reload; row displayed `▸smartfolder` and `#smarttag`.
- **PASS — folder/search/collection composition:** Tagged + folder `smartfolder` + search `smartqa_` showed only `smartqa_short.wav`; switching to Untagged with the same folder/search produced the empty state.
- **PASS — in-use live update:** clicking **Add at playhead** updated counts through SSE/project state without reload: In use `0→1`, Unused `326→325`; the In use collection showed `smartqa_short.wav`.
- **PASS — reload persistence:** after cache-busted reload, backend and row still showed `smarttag`/`smartfolder`; counts remained correct.
- **PASS — layout:** chip container `scrollWidth=clientWidth=245`, zero chips outside the panel, and no row horizontal overflow.
- **PASS — console/network:** zero console errors and zero failed network responses.

No defect found.
