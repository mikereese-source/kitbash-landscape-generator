# LG-097 Erosion disappears after type selection
Type: bug | Milestone: Model realism | Phase: B2 | Size: S | Priority: P1
Status: done | Lane: main | Needs Blender: yes | Mike review: yes
Depends on: none | Blocks: LG-102, internal artist trial

## Why
The November 30 report in PARKING.md affects ordinary type changes. The original background check skipped the picker rename.

## Done when
- The picker applies the latest erosion map on a 200 m Preview tile, including a quick return to a cached type and switching while a job runs.
- A type without erosion stays at zero. Preserve custom names.
- Confirm in the live panel, run the standard suite and obtain Mike's review.

## Files
- kitbash_landscape_generator/__init__.py
- tests/test_erosion_picker.py

## Agent brief
Use Blender 5.3 factory startup, background mode. Run tests/test_erosion_picker.py. It uses the real picker and workers with manual timer ticks. Do not substitute set_type for the operator.

## Log
- 2026-12-21 D212, base 89408f7. Direct set_type succeeded on Mountains, Mesa, Canyon, Badlands, Glacial and back. The picker queued Landscape_Mountains, renamed the object Landscape_Mesa and left the Erosion input at 0.0 with no key.
- 2026-12-21 D212. A second reproduction returned to Canyon but applied Mesa key 52b3f951 instead of Canyon key 816fcce2. A cached selection had left a pending request alive.
- Rename before scheduling. Discard obsolete requests on cached and disabled paths and mark the desired key at selection time. No node edits.
- Blender 5.3.0 factory background, 200 m Preview, manually driven timer. Mesa completed in 9.43 s, strength 1.0, matching the direct Mesa key 52b3f951. Mesa to Canyon to Mesa reused the correct map. Dunes stayed at 0 with a custom name. Switching from an active Glacial job to Badlands applied f7d8f704 in 9.00 s. The open Blender scene was not used.
- Before closing, check the actual UI timer, complete the suite and record the reviewed commit. The headless launchers used separate sandbox temp folders, so the initial diagnostics briefly overlapped. Use a shared lock across shells for future runs.
- Blender 5.2.3 targeted suite passed 4/4 (T18, T19, T7a, T24). The unrelated built-in bl_pkg module reported an SSL log permission error at startup.
- 2026-12-21 Reproduced on 89408f7 in Blender 5.3.0, 200 m Preview, seed 0. The old queue used Landscape_Mountains after rename and Mesa stayed at zero. On 60910eb Mesa reached 1 in 9.62 s (52b3f951), cached return was immediate, Dunes stayed at zero, and active Glacial to Badlands took 9.22 s (f7d8f704). Blender 5.2.3 Full passed 51/51.
- 2026-12-21 Seed 7, same tile and settings. Switching during and after Mountains matched all 1,052,676 RGBA values of fresh Mesa (8e8179e1). Canyon, Badlands and Glacial completed. Switching from active Canyon to Dunes preserved a custom name and zero strength. These were manual timer ticks in background Blender. Live UI and Mike review remain open.
- 2026-12-21 Merged in d8c61a6. Remains in progress pending live review. Use the picker operator for regressions because set_type alone skips automatic renaming.
- 2026-12-22 D215. Live verification precedes the early tile prototype.
- 2026-12-22 Review requested on a808a1f (fix d8c61a6). Mike authorized a separate visible 5.3.0 factory session with the shared lock. Add-on 0.1.0, Preview 200 m square, seed 0, default controls. Automated the panel picker operator in a live viewport with native app timers. No manual clicks or manual erosion ticks.
- Mountains completed in 13.27 s. Mesa settled in 9.45 s after Mountains and 13.29 s when picked during its active worker. The quick return through Canyon was immediate. All three matched fresh Mesa (9.97 s, 52b3f951) across all 1,052,676 RGBA channel values. Both switch cases held strength 1 and identical completion/30 s screenshots. Times start after the picker operator returns and measure completion, not first visible response.
- Canyon 9.12 s, Badlands 8.22 s and Glacial Valley 10.37 s each received the requested key. Dunes stayed at zero after queued Canyon and preserved Custom terrain. PASS. Screenshots and live1.log stay in apps/lg-097-live/docs/realism/LG-097_scratch/. Blender wrote Windows Temp/quit.blend on exit. Isolate the recovery path for future live checks.
- 2026-12-22 Done. Mike approved the live results in af4140b for the fix merged in d8c61a6. Test picker renames with the real operator and timer. Direct type changes missed this defect.
