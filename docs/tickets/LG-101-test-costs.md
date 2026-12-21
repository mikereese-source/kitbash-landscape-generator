# LG-101 Profile T1, T50 and T22
Type: perf | Milestone: Model realism | Phase: B2 | Size: M | Priority: P2
Status: ready | Lane: main | Needs Blender: tests only | Mike review: yes
Depends on: LG-099 | Blocks: none

## Why
At 4853a3e these three tests used 691.86 seconds of 2479.01 seconds in the landscape selection. Even eliminating all three would leave about 30 minutes. The 20-minute goal needs more evidence.

## Done when
- Compare original and candidate in the same session with the same Blender, inputs, seeds, detail levels, checks and thresholds. Log setup, erosion calls, mesh evaluation and assertions separately.
- Compare geometry by grid position and all measured masks and metrics. Prove the checks still catch deliberately broken behavior. Reject unexplained differences. Re-run the affected tests and the full gate before merging.

## Files
- tests/run_tests.py, docs/realism/LG-101_scratch/

## Agent brief
1. T1 (299.30 s). Count intermediate aspect ratios during set_size across every type. The Mountains scratch trial fell from 41.23 s to 1.77 s by reusing a cached square map, but failed exact comparison. Sorting by height first can mispair points. Establish repeated baseline variation and match by grid location before considering batching. Preserve real recomputation at 10, 100 and 1000 m.
2. T50 (214.42 s). Time masks_of and evaluated_points separately. Determine if the same evaluated mesh can supply both without double extraction. Keep 2 km High, all three terrains, independent scree on/off builds, mask checks and physical limits.
3. T22 (178.14 s). Time each control and style. Compare the previous after-state with the next before-state only when no property, style or object changed. Keep every setter, every style and the before/after response checks.

## Log
- 2026-12-21 D213. Initial analysis only. No shortcuts adopted. Resume after Mike lifts the pause.
- 2026-12-21 Full on 7404eec confirmed T1 295.24 s, T50 215.05 s and T22 174.36 s. No test implementation changed.
