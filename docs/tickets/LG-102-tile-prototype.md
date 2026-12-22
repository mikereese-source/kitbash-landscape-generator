# LG-102 Architecture review and two-tile prototype
Type: spike | Milestone: Model realism | Phase: B2 | Size: M | Priority: P1
Status: todo | Lane: main | Needs Blender: yes | Mike review: yes
Depends on: LG-097, LG-098 | Blocks: LG-071

## Why
An artist extending a shot needs to know whether a placed building or familiar ridge will move. Investigate this before resuming the LG-093 shape pass.

## Done when
- Map the current recipe, object identity, erosion queue, masks and export path. Recommend how to track tiles across renames and which work an edit should invalidate.
- Run the [two-tile comparison](../TEST_PLAN.md#two-tile-prototype-lg-102) for Mountains and Rolling Hills. Show the seam, cross-boundary flow and landmark displacement with matched views.
- Compare build time and peak memory for one and two tiles. Record the trade-off between preserving placement and running shared erosion. Take the findings and unresolved decisions to Mike before resuming LG-093.

## Files
- docs/realism/LG-102_scratch/ for probes, docs/DECISIONS.md and LG-071 for agreed findings.

## Agent brief
Read LG-097, LG-071 through LG-074 and PACKAGE.md. Keep the prototype isolated. Production gestures, grid layouts and integration remain in M7b.

## Log
- 2026-12-22 D215. Mike approved this checkpoint after both defects and before the rest of the shape pass.
