# Landscape Generator | Internal artist Alpha
Updated 2026-12-24 | Pre-Alpha | [Session handoff](STATUS.md) | [Tickets](TICKETS.md)

## What an artist should be able to do

Start with a blank Blender scene, pick a landscape and fit it to the shot in under one minute using ordinary controls. Resizing from 10 m to 1 km should preserve recognizable landmarks. The next test is whether an artist can integrate the terrain with an existing Kit within 15 minutes. This internal trial comes before the packaged Alpha in LG-048.

## Testing and performance (D213)

Use [the four modes](TEST_PLAN.md#test-modes-lg-100) for this roadmap. Quick covers everyday smoke checks. Use Landscape during terrain development and Caves on the separate cave track. Run Full before merging to main. Keep the Blender 5.3 picker check separate.

The first timed full run took 67m 54s. Landscape including both mixed checks accounted for 41m 19s. Quick targets under two minutes and Landscape targets under 20 minutes. The latter remains a goal. [LG-101](tickets/LG-101-test-costs.md) saved 197.44 seconds across T1 and T50 in paired measurements. T22 retains its existing checks. The 43 Landscape checks accounted for 36m 58s in the full run at bc956e3. LG-101 merged in 209c37c. LG-097 passed live review. [LG-098](tickets/LG-098-mountain-fins.md) passed 52/52 on 032864e in 65m 43s. The 44 Landscape tests accounted for 39m 03s. Mike approved LG-098, merged in a9c36d8. Mike approved LG-102. LG-093 merged in 05178ba. LG-094 merged in 07b057d. Next is LG-095.

At each relevant milestone, follow the [performance checks](TEST_PLAN.md#performance-checks-d215). Validate the proposed interaction targets on representative hardware before treating them as release limits.

## Work in order

1. **Capture the baseline and investigate both defects.** Use the [interactive checks](TEST_PLAN.md) on the unchanged build. Save matched views and settings before editing. Record a ticket for each reproduced defect. Confirm a fix against the same scene and a second seed. If intermittent, report what was tried and keep it open.
2. **Review the architecture and prototype two tiles.** [LG-102](tickets/LG-102-tile-prototype.md) joins Mountains to Rolling Hills in a Preview-only scratch scene (D218). Count geometry across the entire landscape and measure peak memory before scaling up. Measure landmark drift, drainage across the seam, timing and peak memory. D219 keeps existing terrain protected by default, shows the change area, uses lighter geometry during drag and runs shared erosion after release. Review object identity and which data can be reused. Record the trade-offs before resuming LG-093. Keep the production implementation in M7b.
3. **Finish the shape pass.** LG-093 reduced Badlands Wall ground under 12 degrees from 40.28% to 34.67% against 25.8% in the reference. Mike approved the integrated result and optional Clustered Mounds. For LG-093 through LG-096, pair clay and simple reference-material renders with a real-world reference and a Kit asset for scale where appropriate. Use the three-view review in TEST_PLAN.md for landscape shape work (D222). Identify whether a problem comes from form, shading or lighting before changing the mesh. LG-083 remains the production material checkpoint. Continue LG-095 volcanoes and LG-096 gentle terrain. Keep steep Canyon rings and finer Mesa gullies deferred.
4. **Set the mesh budget.** Review LG-091 criteria with Mike before changing controls. Include a whole-landscape editing budget and peak build cost before decimation. Compare the 8.4M-triangle High reference with 1M and 500k candidates. Record build time, peak memory, silhouette, masks and close-up damage. The earlier 1M result covers wide and mid shots only. Select a default after checking eye level and export.
5. **Test materials on one tile.** Use LG-083 to compare the existing Mountains shader on the new geometry with the original views. After checkpoint review, test rock, scree and snow on Mountains, layered rock and sediment on Mesa, and exposed rock and snow on Glacial Valley. Compare clay and shaded views under identical lighting. Assign visible failures to shape, mask or shader before adding detail. Megascans are for look development only.
6. **Expand and blend the landscape (M7b, D214).** After LG-083, design [drag-to-expand](tickets/LG-071-tiles-design.md). Drag an exposed edge in the viewport to add a neighboring tile. Continue the same terrain or choose another type and adjust Blend Width. Build the tiles and seams in LG-072, run erosion across the combined terrain in LG-073 and pass [LG-074](tickets/LG-074-m7b-gate.md) before the trial.
7. **Geological refinement (D220).** After LG-074, [LG-105](tickets/LG-105-geological-refinement.md) refines the connected terrain in Preview using a shared pass with distinct defaults for all 13 landscape types. Blend the effects across transitions and preserve protected terrain. Give artists one strength control. Require matched real-world reference reviews and the LG-091 whole-scene budget before local edits. Evaluate reusable masks for future materials, scattering and vegetation.
8. **Prepare ground for Kit assets.** [LG-103](tickets/LG-103-local-edits.md) adds local flatten, smooth and raise/lower with adjustable falloff. Edits must survive procedural changes and save/reopen.
9. **Run an internal artist trial.** Ask artists to extend a landscape into a different terrain type and blend the transition, then prepare a site for a building and place it. Give environment artists the same brief and an existing Kit. Observe without coaching. Record timings, manual repairs, confusing controls and whether they would keep the result. Review failures with Mike and prioritize the changes that prevent a usable shot.

## After the trial

Use the results to refine placement and prioritize advanced tools such as roads, rivers, paths and stamps. Expand materials across tiles using the trial findings. Keep caves independent. Use the three.js spike to test Cargo feasibility before committing to a port. Retain the formal review and packaging requirements in LG-048.

## Session close

Update STATUS.md with the tested revision, settings, evidence, open risks and next action. Keep implementation detail in the ticket log and record changes of direction in DECISIONS.md.
