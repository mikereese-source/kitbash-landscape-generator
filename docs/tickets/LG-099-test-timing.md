# LG-099 Show progress and elapsed time for each headless test
Type: test | Milestone: Model realism | Phase: B2 | Size: S | Priority: P2
Status: in progress | Lane: main | Needs Blender: tests only | Mike review: yes
Depends on: none | Blocks: none

## Why
The 51-test run took 71 minutes without showing which test was running. Measure the costs before changing any setup.

## Done when
- Show the name and ID at start, then outcome and elapsed seconds on completion, flushed immediately.
- Preserve filtering, assertions, tracebacks, final report and exit status. Verify both outcomes per TEST_PLAN.md.

## Files
- tests/run_tests.py, docs/TEST_PLAN.md

## Agent brief
Keep the shared Blender lock. Preserve mixed line endings and test order. Leave optimization experiments in scratch.

## Log
- 2026-12-21 Mike approved timing after the LG-097 suite on 60910eb.
- 2026-12-21 4853a3e. Filtered run 4/4 and Full 51/51 in 67m 54s. Verified a simulated failure prints the traceback and elapsed time, continues and exits 1. T32 was slowest at 878.85 s. The split is recorded in D213.
