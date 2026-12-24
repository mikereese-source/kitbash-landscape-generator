# LG-074 M7b multi-tile gate
Type: gate | Milestone: M7b | Phase: F2 Multi-tile | Size: S-M | Priority: P1
Status: todo | Lane: main | Needs Blender: yes | Mike review: yes
Depends on: LG-073 | Blocks: LG-105, internal artist trial

## Why
Close the multi-tile milestone.

## Done when
- Pass the [multi-tile walkthrough](../TEST_PLAN.md#multi-tile-walkthrough-lg-074) before the internal artist trial.
- All tests pass; checker; rollback zip; Mike signs off
- Code review: `ponytail:ponytail-review` on the M7b diff; findings fixed or made tickets; logged in TICKETS.md Code reviews (D202)

## Files
- `tests/run_tests.py`

## Agent brief
Follow BUILD_RULES gates.
Also read docs/tickets/README.md (rules every ticket follows).

## Log
- 2026-11-09 created (D203)
- 2026-12-21 D214. Mike moved the multi-tile gate ahead of the artist trial so artists can evaluate the complete workflow.
- 2026-12-22 D215. Basic local edits follow the tile gate and precede the trial.
