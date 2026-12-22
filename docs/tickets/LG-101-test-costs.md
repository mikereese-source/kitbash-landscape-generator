# LG-101 Profile T1, T50 and T22
Type: perf | Milestone: Model realism | Phase: B2 | Size: M | Priority: P2
Status: done | Lane: main | Needs Blender: tests only | Mike review: yes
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
- 2026-12-22 D213. Mike resumed work on LG-101 from b932ebb. Compare changes in scratch first.
- 2026-12-22 bc956e3. Adopted T1 and T50 changes only. Blender 5.2.3 LTS, factory startup, shared lock, default seeds and detail levels. No production changes.
- 2026-12-22 Review requested for bc956e3. Blender 5.2.3 Full passed 51/51 in 62m 51s. T1 200.96 s, T50 109.05 s, T22 172.80 s. The 43 Landscape tests accounted for 2217.75 s within Full. Mike approved the merge after the gate.

- 2026-12-22 Done. Squash merge 209c37c on main, with scratch excluded. Lesson learned from T22: measure the cost of duplicate reads before adding state. Keep fresh erosion at the sizes tested and compare actual positions and masks before accepting any faster setup.

## Paired measurements

Each pair used one Blender process. Seconds exclude the probe's logging and comparison work. Setup includes scene reset, Add and resize callbacks outside erosion. Erosion counts include early returns before a mesh exists. The last column includes property updates, position matching, metric computation and assertions. Calls to check alone took less than 0.001 s per test.

| Test / variant | Total s | Setup s | Erosion calls | Erosion s | Mesh and masks s | Other s |
|---|---:|---:|---:|---:|---:|---:|
| T1 original | 291.08 | 6.44 | 64 | 268.65 | 15.87 | 0.13 |
| T1 adopted | 197.63 | 5.54 | 32 | 176.27 | 15.69 | 0.14 |
| T50 original | 208.26 | 3.54 | 24 | 108.85 | 49.71 | 46.17 |
| T50 adopted | 104.27 | 3.56 | 12 | 49.44 | 49.61 | 1.66 |
| T22 original | 173.31 | 4.08 | 25 | 156.24 | 12.96 | 0.04 |
| T22 reuse experiment | 172.90 | 4.05 | 25 | 156.00 | 12.81 | 0.04 |

- T1 first experiment ran original, batched and original again (299.03, 258.56, 291.59 s). All three matched. The adopted version also avoids a default 200 m build. It stages X and clears the cached erosion key before the Y callback, preserving a fresh square calculation at each measured size. All 39 position-sorted XYZ arrays, height inputs, 26 scale differences and check messages matched the paired original exactly. Worst deviation remained 2.73% against the 3% limit.
- T50 first experiment took 154.13 s against 208.18 s. A second mesh read accounted for only 1.86 s. Matching quarter-metre XY cells in NumPy preserves the last sample in each cell and avoids millions of Python dictionary entries. Starting at 2048 m saved further setup work. Compared all six High meshes and all returned masks by XYZ-sorted sample, plus all 18 unrounded metrics and check messages. Exact match for Mountains, Mesa and Cliffs, scree on and off.
- T22 retained all 37 independent reads. The eight redundant reads cost about 0.15 s. The 0.41 s total difference did not justify extra state. The probe logged each control and dune style. All tested before/after heights and the three style meshes matched.
- Synthetic failures in both versions caught scale drift, an inert second control, duplicate styles, insufficient talus cover, incorrect rest angle, talus with scree off and mismatched XY coverage. Good fixtures passed, including negative coordinates and shuffled rows. Scratch probes, raw timings and comparison digests stay in docs/realism/LG-101_scratch/ on the worktree only.
