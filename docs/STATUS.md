# Status and resume point (updated 2026-12-21)

Where the Landscape Generator work stands. Detail lives in `TICKETS.md`, the ticket files in `tickets/`, `PARKING.md` and `CODING.md`.

## Where we are
- Pre-Alpha. [Current plan](PLAN.md) governs sequencing. Mike resumed work on December 21 with LG-097.
- Paused at Mike's request after squash merge d8c61a6 on main. GROUP_VERSION 162, add-on 0.1.0. Blender 5.2.3 at 7404eec passed Quick 4/4 in 44s and Full 51/51 in 67m 51s. The 43 Landscape checks accounted for 40m 51s inside Full. See [mode commands](TEST_PLAN.md#test-modes-lg-100).
- LG-097 passed headless Blender 5.3 at 200 m Preview on seeds 0 and 7. Live panel timing and Mike's visual review remain open. No node edits.

## Done recently
- LG-090 trough walls, LG-092 rills.
- LG-093 Glacial walls (T53), Canyon benches (T54, GROUP_VERSION 161).
- LG-093 Mesa (squash a7d38ae, 2026-12-13): gully spacing varies (`channel_vary` 2.0), caprock tops carry relief (tops C), scree foot eases out (`scree_toe`, ring fix), GROUP_VERSION 162, T55, T50 Mesa talus band 28.8-33.8 deg. Boards c214-c216 signed off.
- CODING lessons after Mesa: 5fa73d9.

## Next session

When Mike resumes, start [LG-101](tickets/LG-101-test-costs.md). Profile T1, T50 and T22 before adopting any shortcuts. The scratch resize experiment failed exact equivalence. Retain test thresholds and compare failure sensitivity. Then return to the artist baseline.
1. Verify [LG-097](tickets/LG-097-erosion-picker.md) in the interactive panel on a temporary scene with the revised add-on loaded. Then investigate [LG-098](tickets/LG-098-mountain-fins.md). Follow [the test plan](TEST_PLAN.md) and preserve the original reports in [PARKING.md](PARKING.md).
2. Resume LG-093 Badlands flats. Run T1 immediately, then review Hero Butte and Mounds. T56 and group version 163 were next available at handoff. Check again before assigning.
3. Continue LG-094 through LG-096, LG-091, the LG-083 single-tile prototype, then LG-071 through LG-074 for drag-to-expand, blending and shared erosion. Run the artist trial after LG-074. Cross-tile materials follow the trial (D214).

## Deferred
- Steep-dome rings on Canyon.
- Finer, shallower Mesa gullies.

## Housekeeping
- Worktrees kept (lg-079-*, lg-080-talus, lg-090-walls, lg-092-rills, lg-093-walls, lg-093-canyon, lg-093-mesa and older). Ask Mike before deleting.
- Review nits left on Mesa (unexplained constants in the tops and scree_toe blocks, t55_blur near-copy): logged in TICKETS.md review row.
