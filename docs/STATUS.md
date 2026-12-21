# Status and resume point (updated 2026-12-21)

Where the Landscape Generator work stands. Detail lives in `TICKETS.md`, the ticket files in `tickets/`, `PARKING.md` and `CODING.md`.

## Where we are
- main = origin/main = 5fa73d9 (pushed). GROUP_VERSION 162, 51 tests (T1-T55), suite 51/51.
- Paused by Mike on 2026-12-14 ("hold off").

## Done recently
- LG-090 trough walls, LG-092 rills.
- LG-093 Glacial walls (T53), Canyon benches (T54, GROUP_VERSION 161).
- LG-093 Mesa (squash a7d38ae, 2026-12-13): gully spacing varies (`channel_vary` 2.0), caprock tops carry relief (tops C), scree foot eases out (`scree_toe`, ring fix), GROUP_VERSION 162, T55, T50 Mesa talus band 28.8-33.8 deg. Boards c214-c216 signed off.
- CODING lessons after Mesa: 5fa73d9.

## Next, in Mike's order
1. LG-093 Badlands flats (run T1 straight after; next free test T56, GROUP_VERSION 163).
2. Clay renders of Hero Butte + Mounds.
3. LG-094, LG-095, LG-096 (rest of the LG-082 split).
4. LG-091 one detail level + decimation (refresh its draft Done-when with Mike first).
5. Multi-tile LG-071 to LG-074.
6. LG-083 materials and M7 (Megascans are look-dev only; never ship).
7. M8 tools, then the three.js spike, then Final.
8. Caves: a separate track after the look pass.

## Parked (see PARKING.md)
- Erosion not starting after a type switch: not reproduced headless; needs a repro in Mike's Blender (Toggle System Console, add Mountains 200 m Preview, switch to Mesa, wait 30 s, screenshot viewport, panel and console).
- Thin geometry fins on Mountains.
- Steep-dome rings on Canyon.
- Finer, shallower Mesa gullies.

## Housekeeping
- Worktrees kept (lg-079-*, lg-080-talus, lg-090-walls, lg-092-rills, lg-093-walls, lg-093-canyon, lg-093-mesa and older). Ask Mike before deleting.
- Review nits left on Mesa (unexplained constants in the tops and scree_toe blocks, t55_blur near-copy): logged in TICKETS.md review row.
