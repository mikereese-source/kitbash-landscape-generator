# LG-103 Basic local edits for Kit placement
Type: feature | Milestone: Internal artist trial | Phase: Pre-trial | Size: L | Priority: P1
Status: todo | Lane: main | Needs Blender: yes | Mike review: yes
Depends on: LG-105 | Blocks: internal artist trial

## Why
An artist should be able to prepare ground for a Kit building without baking the landscape or losing the surrounding composition. Include this work in the 15-minute trial.

## Done when
- Artists can flatten to a chosen height, smooth, raise and lower a selected area and adjust falloff.
- Local edits survive procedural changes and save/reopen. Show how to adjust or remove them independently.
- Pass the [local editing checks](../TEST_PLAN.md#local-edits-lg-103), including a boundary case. Record responsiveness and review a Kit placement with Mike.

## Files
- Confirm implementation paths during design. Review kitbash_landscape_generator/__init__.py, nodes.py, presets.py, export.py and tests/run_tests.py.

## Agent brief
Review the original sculpt brush entry in PARKING.md and the findings from LG-102. Define edit coordinates, persistence and interaction with erosion before implementation. Keep local erosion, roads, paths, river tools and stamps outside this ticket.

## Log
- 2026-12-22 D215. Mike moved basic local editing ahead of the internal artist trial.
- 2026-12-24 D220. Apply local edits after geological refinement. Verify that changing refinement strength preserves the prepared building footprint.
