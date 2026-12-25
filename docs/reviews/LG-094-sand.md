# LG-094 branch review

2026-12-25, mattpocock-skills:code-review. Separate standards and spec reviews of 2f5f1e4...8154948. See the [ticket](../tickets/LG-094-sand-cinder-slopes.md) for measurements and acceptance.

## Standards

1. T59 and the ticket showed rounded results without explaining the limits (CODING, measured limits and stated slack). Record the unrounded seed 0 values and present the exact limits before approval.
2. The ticket reported single headless timings. Repeat fresh and cached measurements with the hardware and versions recorded (TEST_PLAN D215).
3. Comments on priority flood, cubic sampling, the worker and T59 need one-line reasons and attribution (CODING). Updated in 081a0a9.
4. Possible duplicate map eligibility conditions in sync_object and _erosion_update. Left in place. Extracting a shared gate would touch every type during a style-specific fix.
5. The name a in repose held both the generated surface and a swapped filter axis. Renamed the surface in 081a0a9.

## Spec

1. The slope comparison missed LG-077 flat faces, creases, teeth, horns and relief. See the ticket for the seed 0 measures. No corresponding Linear or Star window is available.
2. Final clay and reference comparisons were missing. The earlier boards used trial surfaces or temporary materials.
3. The integrated shapes require artist sign-off, Full and regression evidence for unchanged types. No scope expansion identified.
4. A cached Crescent map could briefly appear on Star during rapid reselection while a Star worker was alive. An isolated probe reproduced map weight 1 and returned 0 after 081a0a9. Clear the stale map only for styles with repose. Keep the coarse preview for existing erosion types. The separate picker regression now simulates a worker deterministically, then lets a real Star job finish. Linear covers the original no-map case.

Five standards findings, led by unexplained test margins. Four spec findings, led by the stale cached map.

## Follow-up

Mike approved the integrated shapes and exact limits. The ticket records measurements and margins. Boards c294 through c296 supply final clay and reference comparisons. Full caught an unrelated mask defect in the new repose path. T9, T28, T29 and T59 passed after d8594cb reserved the rockfall channel for actual rockfall. See the ticket for the repeated performance results and picker verification.
