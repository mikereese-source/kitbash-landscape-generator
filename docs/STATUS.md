# Status and resume point (updated 2026-12-22)

Where the Landscape Generator work stands. Detail lives in `TICKETS.md`, the ticket files in `tickets/`, `PARKING.md` and `CODING.md`.

## Where we are
- Pre-Alpha. [Current plan](PLAN.md) governs sequencing. Mike resumed work on December 21 with LG-097.
- LG-101 is in review on codex/lg-101. Blender 5.2.3 Full passed 51/51 in 62m 51s on bc956e3. Landscape accounted for 36m 58s inside Full. The 20-minute goal remains open. No add-on changes. GROUP_VERSION 162, add-on 0.1.0.
- LG-097 passed headless Blender 5.3 at 200 m Preview on seeds 0 and 7. Live panel timing and Mike's visual review remain open. No node edits.

## Done recently
- LG-090 trough walls, LG-092 rills.
- LG-093 Glacial walls (T53), Canyon benches (T54, GROUP_VERSION 161).
- LG-093 Mesa (squash a7d38ae, 2026-12-13): gully spacing varies (`channel_vary` 2.0), caprock tops carry relief (tops C), scree foot eases out (`scree_toe`, ring fix), GROUP_VERSION 162, T55, T50 Mesa talus band 28.8-33.8 deg. Boards c214-c216 signed off.
- CODING lessons after Mesa: 5fa73d9.

## Next session

Review [LG-101](tickets/LG-101-test-costs.md) with Mike. Squash after approval, leaving scratch files out. Then resume the artist baseline.
1. Verify [LG-097](tickets/LG-097-erosion-picker.md) in the interactive panel on a temporary scene with the revised add-on loaded. Then investigate [LG-098](tickets/LG-098-mountain-fins.md). Follow [the test plan](TEST_PLAN.md) and preserve the original reports in [PARKING.md](PARKING.md).
2. Resume LG-093 Badlands flats. Run T1 immediately, then review Hero Butte and Mounds. T56 and group version 163 were next available at handoff. Check again before assigning.
3. Continue LG-094 through LG-096, LG-091, the LG-083 single-tile prototype, then LG-071 through LG-074 for drag-to-expand, blending and shared erosion. Run the artist trial after LG-074. Cross-tile materials follow the trial (D214).

## Deferred
- Steep-dome rings on Canyon.
- Finer, shallower Mesa gullies.

## Housekeeping
- Worktrees kept (lg-079-*, lg-080-talus, lg-090-walls, lg-092-rills, lg-093-walls, lg-093-canyon, lg-093-mesa and older). Ask Mike before deleting.
- Review nits left on Mesa (unexplained constants in the tops and scree_toe blocks, t55_blur near-copy): logged in TICKETS.md review row.
