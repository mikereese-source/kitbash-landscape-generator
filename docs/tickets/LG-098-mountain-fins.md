# LG-098 Thin wall geometry on Mountains
Type: bug | Milestone: Model realism | Phase: B2 | Size: M | Priority: P1
Status: done | Lane: main | Needs Blender: yes | Mike review: yes
Depends on: none | Blocks: LG-102, internal artist trial

## Why
Three fins reported on November 30 may compromise a production mesh.

## Done when
- Match the reference with the settings in TEST_PLAN.md and isolate the cause.
- Compare wireframe and solid views at Preview and High, plus an export and second seed. Record the effect on silhouette and obtain Mike's review.

## Files
- kitbash_landscape_generator/nodes.py, node_groups.blend (GROUP_VERSION 164), tests/run_tests.py (T56), docs/TEST_PLAN.md and diagnostic boards. Preserve the reports in docs/PARKING.md.

## Agent brief
Start with the November 30 reference under docs/realism/notes. Keep the initial capture unchanged.

## Log
- 2026-12-21 D212. Ready for the next geometry investigation after LG-097.
- 2026-12-22 D215. Resolve the Mountains investigation before prototyping the join.
- 2026-12-22 Starting at e3ec0e4. November 30 screenshot shows 265,217 vertices and 266,238 faces. Seed is out of frame. Start with seed 0 and preserve the original capture.
- 2026-12-22 Blender 5.3.0 headless, e3ec0e4, 200 m Preview seed 0. Reproduced the ridge layout, left sliver and foreground sharp edge. Check the right wall up close before assigning a cause. Height 40 m, spacing 80 m, roughness 55%, sharpness 59.46%, ridge width 0.60 and wall depth 0.50. Exact counts 265,217 vertices and 266,238 faces. Approximate camera. Worktree evidence in docs/realism/LG-098_scratch/baseline.png and baseline.log. Next compare breakup off, High, wireframe, export and seed 7.
- 2026-12-22 Preview seed 0 diagnostic. Of 524,288 top triangles (base excluded), 4,804 have negative signed XY area. Disabling Breakup alone removes all such reversals. Crest off 4,572, Rock off 4,807, Wall Depth zero 6,319. This measures projected folds, not distinct fins or self-intersections. Check signed area against the visible slivers, High and export before choosing a change. Scratch probe measure_folds.py.
- 2026-12-22 Review requested on e3ec0e4 after baseline 2416107 and isolation 96a7b63. No production change. Preserve the original November screenshot. Use [c191 granite](../realism/c191_lg077_refs_granite.png) and [c198 blocks](../realism/c198_lg089_blocks.png) for the intended rock character.

## Geometry review
[Solid comparison](../realism/c217_lg098_solid.png) | [Wireframe](../realism/c218_lg098_wire.png) | [2 km check](../realism/c219_lg098_2km.png)

Matched projections of evaluated triangle meshes, Blender 5.3.0. A, B and C approximate the marked left, foreground and right regions. Orange marks visible downward-facing triangles. Counts below measure reversed top triangles across the tile, not individual fins.

| Seed | Preview | High | Preview with only sideways breakup off | High with only sideways breakup off | Prototype at both levels |
|---|---:|---:|---:|---:|---:|
| 0 | 4804 | 194831 | 0 | 0 | 0 |
| 7 | 4495 | 182738 | 0 | 5 | 0 |
| 21 | 2631 | 108754 | 0 | 0 | 0 |

The sideways component of bedrock breakup drives most folds. With all breakup off, the narrow left ridge remains, so its underlying shape is a separate question. The temporary graph limited combined horizontal motion to 0.33 times the grid spacing before the second Set Position. Heights were untouched. A square cell triangle has minimum width 0.707 cells, so displacements below half that width cannot flatten it. Use actual axis spacing on rectangular grids and verify both aspect directions before shipping.

- Blender BVH overlap pairs excluding triangles sharing vertices, seed 0. In 120 by 80 pixel windows around (450,648), (650,1035) and (1190,536) of the 1600 by 1250 diagnostic camera, Preview had 5/95/0 and High 119/660/212. The prototype had zero in each window. This is a local intersection check.
- Blender triangulated PLY round trip at Preview, seed 0. Current mesh had 5285 reversed triangles and 4/86/0 overlap pairs in the three windows after import. Prototype had zero of both. The exporter triangulates quads differently. No claim about other formats.
- Skyline measured across the image columns in that view at 200 m. Across all six cases the 95th percentile shift was at most 0.656 pixels rounded, maximum 12.366 pixels at seed 21 High. A sharper left ridge still shows. At 2048 m High seed 0 the reversal count fell from 186611 to zero. Blender 5.2.3 T43, T45, T46 passed against the temporary graph. T45 flat share reached 5.6% compared with 3.2% in the earlier baseline. Review the visual change before implementation.
- Proposed T56 limit for Mike to approve: zero top triangles with signed XY area less than or equal to zero for 200 m square Mountains on seeds 0, 7 and 21 at Preview and High, plus the seed 0 Preview triangulated PLY round trip. Exclude base and water. Keep existing terrain quality checks unchanged. No test number or group version claimed yet.
- 2026-12-22 Mike approved the Mountains-only 0.33-cell fix and T56 on the evidence in 6cfcf7c. Check both rectangular orientations and run Full before merge.
- 2026-12-22 D216. T56 reproduced 4,804 reversed or collapsed triangles on version 162, seed 0 Preview. Rebuilt version 163 via tests/build_library.py. Blender 5.2.3 T24 and T56 passed (0.26 s and 65.36 s). Zero failures across the six meshes and Preview PLY. No quality thresholds changed.
- Blender 5.3.0 verify163.py in scratch compared the rebuilt library to the c217–c219 prototype at 200 m. Maximum absolute XYZ difference was zero for all six square meshes. Seed 0 at 200 by 117 m and 117 by 200 m had zero nonpositive projected triangles at Preview (307,200 each) and High (4,907,008 each). The remaining narrow ridge is unchanged from the approved prototype.

## Full gate and revised prototype (2026-12-22)

Hold b1030d5. Blender 5.2.3 Full, LG_ONLY unset, 50/52 in 63m 37s. Landscape tests accounted for 37m 34s. T56 passed in 65.50 s. T49 and T51 both measured upper-third crest 529 against a floor above 1095. T49 counted 13 horns against 16 required. Vertex heights stayed identical, but at 2048 m High the 99th percentile of horizontal change was 5.92 m. The surface sampled from above changed. Keep all limits.

[200 m Preview](../realism/c220_lg098_preview.png) | [200 m High](../realism/c221_lg098_high.png) | [2048 m High](../realism/c222_lg098_large.png)

Matched triangle projections, Blender 5.3.0 seed 0. Top row is the original, middle is D216, bottom is the scratch alternative. Cast down onto the original displaced surface and store the first hit height on a regular XY grid. Where the ray misses, use the original vertex height. This preserves the upper surface while removing folds from the output. The narrow left ridge persists.

- Blender 5.2.3 scratch rayCheck.py passed T45, T46, T49, T51 and T56 with unchanged tests. Crest 1106, 16 horns, 33 teeth, 17.0% above 60 degrees. T56 took 83.10 s. Zero folds including the PLY check.
- Blender 5.3.0 rayDump.py verified both rectangular orientations at Preview and High. At 200 m seed 0, skyline change across 1600 columns at Preview was 0.178 px at p95 and 3.922 px maximum. High was 0.112 and 0.560 px.
- Blender 5.2.3 rayBench.py, 200 m seed 0, cached erosion, median of three forced mesh updates after warmup. Cap to scratch projection took 0.599 to 0.857 s Preview and 9.132 to 14.316 s High. These are headless update timings. Ultra and peak memory remain unmeasured.
- Review with Mike before replacing D216. Investigate reducing projection work on unchanged ground. Use scale-aware ray origins and distances in any implementation (scratch uses 800 m origin and 1600 m length). Recheck height, edges, masks, memory, performance and all relevant shape checks before Full. No merge or push. Logs and probes in docs/realism/LG-098_scratch/.
- Mike approved exploring projection optimization in scratch. Keep version 163 on hold.

## Optimized projection probe (2026-12-22)

The scratch graph captures the combined height before normalization and both horizontal offsets together on the original grid. Both height statistics, the displaced ray target and the fallback share the captured values for one evaluation. No persistent cache or new invalidation rules. The projection still examines the full surface so an overhanging neighbor can contribute even where the local vertex did not move.

- Blender 5.2.3 sharedCheck.py passed T43, T45, T46, T49, T51 and T56 unchanged. Upper-third crest 1106, 33 teeth, 16 horns, 17.0% above 60 degrees. No nonpositive triangles across the six T56 cases or Preview PLY.
- Blender 5.3.0 compareShared.py found identical vertex coordinates and triangle indices to the earlier projection for seed 0 at 200 m Preview and High and 2048 m High. The bottom rows in c220–c222 still apply. The two rectangular orientations passed at both resolutions.
- Blender 5.2.3 paired memPlain.py and memShared.py, separate factory sessions, 200 m seed 0 with erosion cached, median of three forced updates after warmup. Preview 0.872 to 0.488 s (44% less time), High 14.273 to 8.837 s (38% less). Peak process working set through High 2601 to 2609 MiB. First optimized run sharedBench.py measured 0.497 and 8.529 s. T56 took 62.25 s. These timings exclude interactive latency and fresh erosion.
- Recommend the shared projection for Mountains instead of D216. Pending Mike's approval for implementation. Preserve the test limits, use scale-aware ray bounds and check small and large terrain, masks, edges, relief and Ultra memory. Rebuild at the next free GROUP_VERSION, repeat focused tests and run Full before merge. Scratch probes remain in docs/realism/LG-098_scratch/. No change to production nodes or the saved library in this probe.
- 2026-12-22 Mike approved implementing the optimized Mountains projection, Ultra check and Full. Claim GROUP_VERSION 164. Keep T56 and all existing thresholds.

## Version 164 review (2026-12-22)

[Preview](../realism/c223_lg098_preview.png) | [High](../realism/c224_lg098_high.png) | [2048 m High](../realism/c225_lg098_large.png)

- 032864e, Blender 5.2.3, Full unfiltered 52/52 in 65m 43s. Landscape accounted for 39m 03s. T56 took 64.44 s. T49 and T51 passed with crest 1106, 16 horns, tall50 31.3% and face90 84.3 m. No thresholds changed.
- Mountains share detail calculations, project from one cell above requested height, preserve original height on a miss and restore relief before masks and cave cuts. The padded erosion grid bypasses projection.
- 200 m seed 0, median forced updates with cached erosion at Preview 0.503 s and High 9.094 s. Peak through High 2581 MiB. Ultra evaluated in 35.69 s, 16785409 points, 33554432 positive triangles. Peak working set during Ultra check 8373 MiB.
- bounds164.py checked 200 by 117 m both directions at Preview and High, plus 10 m, 5000 m with 1000 m relief and zero-height 200 m at Preview. All passed bounds, relief, seven mask checks and winding. Ultra passed the same checks at 200 m and 40 m relief.
- Blender 5.3.0 delta164.py compared with the prototype. At 200 m seed 0 Preview and High, maximum vertex change below 0.22 mm. At 2048 m High, 5805 heights differed by more than 1 m. surface164.py independently intersected vertical lines with the original version 162 triangles in double precision. All 5797 hits matched version 164 within 0.14 mm. Eight misses on the border matched the original fallback heights within 0.1 mm. At (55, -463) m the original was 98.90032 m, version 164 was 98.90039 m and the prototype was 67.08215 m.
- Review bright vertical facets along steep walls and the remaining left ridge with Mike. Orange in the original wireframes marks downward-facing triangles. All nine projected crops have zero visible downward-facing triangles. Keep scratch out of the merge.

## Closeout

- 2026-12-22 Mike approved merge and push. Squashed as a9c36d8 on main. The add-on and tests match 032864e. Scratch stays in the ticket worktree.
- Lesson for future shape changes. Run summit and wall checks alongside mesh integrity early. The first cap passed winding checks but softened summits. Sharing displacement calculations made projection viable. Independent surface sampling resolved the 2 km discrepancy.
