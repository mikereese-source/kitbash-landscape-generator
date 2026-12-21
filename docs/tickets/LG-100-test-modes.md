# LG-100 Separate landscape and cave runs
Type: test | Milestone: Model realism | Phase: B2 | Size: S | Priority: P1
Status: done | Lane: main | Needs Blender: tests only | Mike review: yes
Depends on: LG-099 | Blocks: none

## Why
Cave-only tests used 26m 33s of the 67m 54s baseline at 4853a3e. Mike approved four modes and merging after validation.

## Done when
- Verify the four selections and failure cases in TEST_PLAN.md. Keep every existing test body and threshold.
- Run Quick and Full through the shared lock. Document the split and merge evidence.

## Files
- tests/run_tests.py, docs/TEST_PLAN.md, docs/CODING.md

## Agent brief
Keep the unfiltered command as the full gate. Keep T30 and T41 with landscape.

## Log
- 2026-12-21 D213. Mike requested the split and a pause after merge and documentation.
- 2026-12-21 7404eec. Verified the selection partition, default, filters, errors and unchanged test bodies. Blender 5.2.3 Quick passed 4/4 in 44s. Full passed 51/51 in 67m 51s with the same IDs in the same order as 4853a3e. Landscape and Caves accounted for 2450.50 s and 1618.32 s within Full. No standalone timing claimed for those modes.
- 2026-12-21 Done in d8c61a6 with merge approval from Mike. Keep the test ID alongside the timing so mode membership and cost can be checked against the same run.
