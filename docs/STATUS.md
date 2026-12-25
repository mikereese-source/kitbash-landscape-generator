# Status and resume point (updated 2026-12-25)

Where the Landscape Generator work stands. Detail lives in `TICKETS.md`, the ticket files in `tickets/`, `PARKING.md` and `CODING.md`.

## Where we are
- Pre-Alpha. [Current plan](PLAN.md) governs sequencing. Mike resumed work on December 21 with LG-097.
- LG-101 merged in 209c37c with Mike's approval. Blender 5.2.3 Full passed 51/51 in 62m 51s on bc956e3. Landscape accounted for 36m 58s inside Full. The 20-minute goal remains open. No add-on changes. GROUP_VERSION 162, add-on 0.1.0.
- LG-097 passed headless Blender 5.3 at 200 m Preview on seeds 0 and 7. Live seed 0 passed on a808a1f. Mesa took 9.45 s after Mountains and 13.29 s during Mountains. Both matched fresh Mesa and held at 30 s. Mike approved the live results on 2026-12-22. No node edits.

## Done recently
- [LG-094](tickets/LG-094-sand-cinder-slopes.md) closed in 07b057d. Mike approved Crescent, Star and Cinder plus unchanged Linear. Dune landmarks move on regeneration. Cinder fresh Preview fell from 3.92 s to 1.83 s. Group 165 unchanged. Full 54/55 on 8154948. After [review](reviews/LG-094-sand.md) and a rockfall mask fix, T9, T28, T29, T59 and the 5.3 picker passed on d8594cb. Boards c289 through c296.
- [LG-093](tickets/LG-093-rock-walls.md) closed in 05178ba. Mike approved Clustered Mounds and the integrated Wall (c263 to c265). Wall changes on regeneration. GROUP_VERSION 165. Full 54/54 on 60ef6aa, then T52, T57 and T58 passed on 0842ce8 after [review](reviews/LG-093-badlands.md). Wall under 12 degrees measured 34.665942% against a 34.70% maximum.
- Mike approved [LG-098](tickets/LG-098-mountain-fins.md), merged in a9c36d8. Version 164 passed Full 52/52 on 032864e in 65m 43s. Ultra passed separately. Boards c223 to c225 show the remaining narrow ridge and steep wall faceting.
- LG-090 trough walls, LG-092 rills.
- LG-093 Glacial walls (T53), Canyon benches (T54, GROUP_VERSION 161).
- LG-093 Mesa (squash a7d38ae, 2026-12-13): gully spacing varies (`channel_vary` 2.0), caprock tops carry relief (tops C), scree foot eases out (`scree_toe`, ring fix), GROUP_VERSION 162, T55, T50 Mesa talus band 28.8-33.8 deg. Boards c214-c216 signed off.
- CODING lessons after Mesa: 5fa73d9.

## Next session

1. [LG-102](tickets/LG-102-tile-prototype.md) recommendations approved (D219). All twelve edge rows checked against the saved results on codex/lg-102. Mike approved the merge at 513c35b. Preview boards c226 to c235 and the edge table record results. Kit scenes stay local.
2. Protect original heights by default. An explicit placement mask preserved all tested footprint heights with a 5 m overlap, at some drainage cost. No universal width chosen. LG-104 tracks pending renames. The prototype leaves production tile development to M7b.
3. [LG-095](tickets/LG-095-volcanoes.md) is ready. Start with Preview comparisons for volcanic drainage, the Caldera rim and variation in volcanic cones.
4. Continue with LG-096, LG-091, the LG-083 single-tile prototype, then LG-071 through LG-074 for drag-to-expand, blending and shared erosion. After LG-074, complete [LG-105](tickets/LG-105-geological-refinement.md) geological refinement (D220), then [LG-103](tickets/LG-103-local-edits.md) before the artist trial. Cross-tile materials and advanced tools follow the trial (D215).

## Deferred
- Steep-dome rings on Canyon.
- Finer, shallower Mesa gullies.

## Housekeeping
- Worktrees kept (lg-079-*, lg-080-talus, lg-090-walls, lg-092-rills, lg-093-walls, lg-093-canyon, lg-093-mesa and older). Ask Mike before deleting.
- Review nits left on Mesa (unexplained constants in the tops and scree_toe blocks, t55_blur near-copy): logged in TICKETS.md review row.
