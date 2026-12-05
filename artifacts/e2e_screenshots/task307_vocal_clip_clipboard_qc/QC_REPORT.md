# Task307 whole vocal clip clipboard QC

## Defects first

No confirmed implementation defects found.

Expected network noise: the two intentional collision probes produced backend `422` responses and matching Chrome network-console entries. The UI showed the rejection loudly and state was atomic; these are not counted as application runtime defects.

## Semantic caveat observed

When the second paste destination `2520+600` covered the pre-existing orphan track dynamic point at tick `3000`, the established task306 migration rule moved that orphan into the pasted clip. The pasted clipboard payload itself was exact (`2760/2880/3000` with copied values), but the destination clip also contained the pre-existing orphan at the same tick with its original different value. This is consistent with clip-local migration semantics, but it can produce two same-tick dynamic values when pasting over orphan automation. I did not count it as a task307 clipboard defect because it is pre-existing content migration rather than copied payload duplication.

## Passed assertions

- Copy payload was zero-based/self-contained: relative automation ticks `240/360/480`, relative note start `240`, volume/pan excluded.
- Paste at tick `1920` created fresh shell `1920+600`, fresh note `2160+240`, fresh breath `2280+120`, and clip-owned pitch/dynamic points `2160/2280/2400` for both lanes. IDs were fresh.
- Paste undo removed the pasted shell; redo restored it.
- Copy → delete source → paste still worked completely. Second paste at `2520` created fresh note `2760+240`, breath `2880+120`, and copied pitch/dynamic points `2760/2880/3000`.
- Delete source removed only source shell/note/in-shell breath and in-shell legacy performance point `720`; outside breath/content and blocker clip remained.
- Delete undo restored exact pre-delete state; redo reapplied deletion.
- Collision paste at `600` after source deletion overlapped blocker and visibly failed with `vocal clip paste destination overlaps an existing vocal clip`; backend state exactly unchanged.
- Collision duplicate of first paste into occupied `2520` visibly failed with same error; backend state exactly unchanged.
- Reload persisted final state exactly.
- Editor opening/lane switching worked; copied pitch/dynamic lanes visibly rendered.
- Wrong target type handling passed in supplemental visible probe: on a BGM/accompaniment track, `Paste copied part at cursor` was disabled with title `vocal clip paste target must be a vocal track`.
- 1100px layout had zero document overflow; context menu bounding box at 1100px was within viewport (`450,210,204x112`, scrollable menu).
- No page errors. Console/network contained only the two intentional 422 collision rejections.

## Artifacts

- Recording: `/home/ubuntu/screencasts/task307-vocal-clipboard-qc/task307-vocal-clipboard-qc-edited.mp4`
- Results: `results.json`, `wrong_target_results.json`, `menu1100.json`
- Key screenshots: `03_paste1.png`, `07_source_deleted.png`, `09_paste_after_source_delete.png`, `10_collision_paste_rejected.png`, `12_collision_duplicate_rejected.png`, `14_editor_paste1.png`, `15_editor_pitch.png`, `16_layout_1100.png`, `17_wrong_target_menu.png`, `18_menu_1100.png`
