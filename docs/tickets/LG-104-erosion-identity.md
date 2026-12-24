# LG-104 Keep pending erosion tied to the correct object
Type: bug | Milestone: Model realism | Phase: B2 | Size: M | Priority: P1
Status: todo | Lane: main | Needs Blender: yes | Mike review: yes
Depends on: LG-097 | Blocks: none

## Why
A pending job keyed by object name can disappear or be dispatched to an unrelated object after a rename. LG-102 reproduced the dispatch problem with a controlled timer probe.

## Done when
- Reproduce in an isolated live session with Preview Mountains and Hills. Test a pending rename, a rename during work, old-name reuse, deletion, duplication and a superseding settings change.
- Only the originating object can receive its newest result. Compare with a fresh build, preserve artist labels and check save and reopen.
- Add a focused regression and rerun the picker checks and Full before merge.

## Files
- kitbash_landscape_generator/__init__.py, tests/run_tests.py, docs/TEST_PLAN.md

## Agent brief
Review LG-102 and LG-097. Distinguish session identity for active work from persistent tile identity for exports. The headless timer probe simulated pending requests and intercepted dispatch.

## Log
- 2026-12-24 Logged during LG-102 after a5141af. Production behavior unchanged.
