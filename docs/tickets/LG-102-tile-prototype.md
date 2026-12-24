# LG-102 Architecture review and two-tile prototype
Type: spike | Milestone: Model realism | Phase: B2 | Size: M | Priority: P1
Status: done | Lane: main | Needs Blender: yes | Mike review: yes
Depends on: LG-097, LG-098 | Blocks: LG-071

## Why
An artist extending a shot needs to know whether a placed building or familiar ridge will move. Investigate this before resuming the LG-093 shape pass.

## Done when
- Map the current recipe, object identity, erosion queue, masks and export path. Recommend how to track tiles across renames and which work an edit should invalidate.
- Run the [two-tile comparison](../TEST_PLAN.md#two-tile-prototype-lg-102) for Mountains and Rolling Hills. Show the seam, cross-boundary flow and landmark displacement with matched views.
- Compare build time and peak memory for one and two tiles. Record the trade-off between preserving placement and running shared erosion. Take the findings and unresolved decisions to Mike before resuming LG-093.

## Files
- docs/realism/LG-102_scratch/ for probes, docs/DECISIONS.md and LG-071 for agreed findings.

## Agent brief
Read LG-097, LG-071 through LG-074 and PACKAGE.md. Keep the prototype isolated. Production gestures, grid layouts and integration remain in M7b.

## Log
- 2026-12-22 D215. Mike approved this checkpoint after both defects and before the rest of the shape pass.
- 2026-12-24 Mike requested Preview-first development to avoid excessive geometry on multiple tiles. First checkpoint measures the unjoined Preview costs, then tests the seam. Keep the current branch isolated from production.

## Preview checkpoint 1, 2026-12-24

Base be63388, Blender 5.2.3 headless, add-on 0.1.0, Ryzen 9 7950X3D. Only scratch scripts and documentation. No production multi-tile control yet.

### Geometry budget

Surface triangles only, two per grid cell. Counts exclude base, water, cuts, helper geometry and extra copies during evaluation. Only the first two Preview cases were built at native settings. The other numbers are arithmetic.

| Tiles | Preview 512 | High 2048 | Ultra 4096 | Editing proxy 256 |
|---|---:|---:|---:|---:|
| 1 | 524,288 | 8,388,608 | 33,554,432 | 131,072 |
| 2 | 1,048,576 | 16,777,216 | 67,108,864 | 262,144 |
| 3 | 1,572,864 | 25,165,824 | 100,663,296 | 393,216 |
| 4 | 2,097,152 | 33,554,432 | 134,217,728 | 524,288 |

Proposed editing target for LG-091 review is the geometry of one Preview tile across the visible landscape during drag. Four equal proxies at 256 cells per side fit. Cache the Preview samples, reduce the display mesh while dragging, restore full Preview after release and snap objects against authoritative heights. For higher detail, test a single region at a time with shared borders. Decimation after a dense multi-tile build cannot reduce the peak cost of that build.

### Baseline

Three fresh factory sessions through tests/blender.sh, 200 m square seed 0, no water or base, adding Rolling Hills east of Mountains. Typical is median. Timings are headless completion time, not viewport latency.

| Operation | Typical | Worst |
|---|---:|---:|
| Add Mountains with erosion | 11.646 s | 11.768 s |
| Add Rolling Hills with erosion | 4.103 s | 4.129 s |
| Cached Mountains update | 483 ms | 485 ms |
| Cached both | 633 ms | 694 ms |
| Cached Hills only | 192 ms | 192 ms |
| Peak process working set through one tile | 757 MiB | 768 MiB |
| Peak through both independent tiles | 849 MiB | 852 MiB |

All original Mountains vertices were unchanged after adding Hills. Memory includes Blender and the reference coordinates, excludes the separate joined display probe. Do not extrapolate memory linearly.

### Seam and proxy

The first probe underestimated the edge gap by using a nearest point from zero elevation on a ray miss. Regenerated all boards with exact Mountains vertices and vertical samples for Hills, moving missed border samples just inside. Median gap 22.43 m, max 38.69 m. Joined grid has one shared column, 525,825 vertices and 524,288 quads. These are post-erosion height blends, with no shared drainage yet.

- Centered transition at [12.5 m](../realism/c226_lg102_preview.png), [25 m](../realism/c227_lg102_preview.png) and [50 m](../realism/c228_lg102_preview.png). Source heights move up to 19.35 m at the join. Exact match outside the strip.
- Extend the source edge into the neighbor, fading narrow features ahead of broad forms. [50 m](../realism/c229_lg102_preview.png), [75 m](../realism/c230_lg102_preview.png), [100 m](../realism/c231_lg102_preview.png) maximum reach. Zero source height drift. Rock detail ends abruptly and some gullies stretch sideways. At 75 m the transition can use 37.5% of the new tile.
- Repeated blend-width edits from cached arrays with Blender mesh write and dependency graph update, 12 changes per session. Across three runs median of session medians 31.64 ms, worst 33.68 ms. [Reduced 75 m view](../realism/c232_lg102_preview.png) took 9.17 ms median, 10.67 ms worst across 12 changes. Bilinear reconstruction error from the reduced grid versus full Preview samples was 0.118 m RMS and 0.186 m at p95, but 4.43 m maximum on Mountains. Use only for motion. This probe starts from cached Preview data, so it does not reduce cold generation cost.

### Architecture and remaining work

- Current add operator in __init__.py copies size and detail, places an independent object at the cursor and uses the chosen types.json recipe. Recommend a saved landscape ID plus tile ID independent of grid location or name. Assign fresh IDs to independent duplicates.
- _erosion_update, _pending, _jobs and _erosion_timer use object names. Headless runs synchronously. Test a queued rename separately. Resolve work by stable identity and check request generation plus settings key before applying a result.
- Keep per-tile heights and masks. Blend-width edits can reuse source samples. Recompute seam normals and derived masks, then invalidate connected drainage when shared erosion changes flow. Avoid invalidating all tile recipes for a display-only edit.
- export.py write_package currently writes one tile at [0,0] and zero blend width. Preserve the PACKAGE.md tiles list and use common world heights for seams, masks and export. Keep display proxies out of export.
- Next compare actual Kit placement, channel continuity and landmark drift with shared erosion. Measure peak memory with all stages resident. Confirm rename behavior. Scratch probes baseline.py, correct.py, blend.py, soft.py and proxy.py remain local. No production code, live UI or High/Ultra runs in this checkpoint.

## Preview checkpoint 2, 2026-12-24

Mike approved continuing from a5141af under D218. Ready for review. No production files changed.

[Blend alone](../realism/c233_lg102_flow.png) | [Full shared erosion](../realism/c234_lg102_flow.png) | [Protect beyond 5 m](../realism/c235_lg102_flow.png)

The orange square marks the placement and blue traces the same downhill starting cell. One seed, 200 m per tile, 75 m maximum blend into Hills. Run six shared passes on the already eroded heights using erosion.erode with height divided by 400 m, seed 0, incision 1, uplift 0, soften 0.1 and two softening rounds. This is a second pass on cached Preview surfaces. It does not replace the future joint solve on raw recipes with padding and hardness.

| Variant | Max height change under Kit | Max change anywhere on Mountains | Eastward reach from seam | Reaches outside edge |
|---|---:|---:|---:|---|
| Blend alone | 0 m | 0 m | 0.39 m | No |
| Full shared pass | 1.269 m | 11.429 m | 87.50 m | Yes |
| Fade in on Hills only, taper back by 100 m | 0 m | 0 m | 0.39 m | No |
| Fade in over last 5 m of Mountains, full pass on Hills | 0 m | 3.312 m | 87.50 m | Yes |

- Strict descent to one of eight neighbors, stop at pits, flats or perimeter. Selected row 114 column 499 near the strongest shared crossing after inspecting the flow. 213 entry cells reached at least 25 m east in the 5 m case versus 218 for full and 152 before erosion. These are not independent rivers. Early experiments tapering back to unchanged Hills stalled short of the outlet. More seeds, flow directions and nearby placements are needed before setting defaults.
- The 5 m result uses smoothstep from zero to full erosion weight across the original edge strip. All source samples farther inland stayed exact. At crest (32,395) and valley (255,32) the full pass changed height by 0.056 and 0.197 m. Both stayed exact with the strip. The transition still shows a rock cutoff and some parallel grooves.
- Local Oasis Embassy 004 scaled from about 600 m to 16 m across on a simple raised base. Placement centered on grid row 132 column 415, 41 by 41 samples. The 36 imported objects and anchor kept their transforms after reopening the two scratch scenes. This tests drift, not a natural foundation or full-scale fit. Scratch ridge.blend, outlet.blend and placement renders remain local only. Committed views substitute the footprint marker.
- Three fresh Blender 5.2.3 runs with both generator objects, imported Kit, arrays and joined mesh. Shared pass median 6.62 s, worst 6.81 s. Peak process working set median 1035.2 MiB, worst 1036.2 MiB. Source heights came from checkpoint 1 and Mountains were checked against the live evaluation. Keep erosion off the drag path. No live latency measurement.
- rename.py called the actual timer on simulated pending entries with dispatch intercepted. A rename lost the entry. Reusing the old name dispatched to a different object. Scratch ID lookup applied the newest result on a renamed tile, rejected an older generation and left the other tile alone. See LG-104 for live verification. This was not a live UI test.
- Recommendation for review: protect placed ground by default, preview any affected strip and require explicit choice for a wider rebuild. Explore a connected drainage solve on release. Keep full Preview for final placement. Review the trade-off before resuming LG-093.
- 2026-12-24 Mike approved the recommendations from 9af7119 (D219). Check how the 5 m example generalizes before recommending any width.

## Edge sensitivity, D219

Use the original 75 m blend into Hills. Change only how far the shared erosion result can reach back into Mountains. This is distinct from the visible blend width. Rotate each pair of cached Preview grids to try all four directions. The two tiles use the same seed within each pair. The shared erosion pass uses the same settings and seed 0 as checkpoint 2. The footprints here are sample masks, not new building imports.

| Shared erosion option | Cases with outlet | Starts reaching 25 m | Starts reaching outlet after 25 m | Maximum near-site change |
|---|---:|---:|---:|---:|
| Blend only | 0/12 | 58 | 0 | 0 m |
| Hills only, fade in over 5 m | 4/12 | 195 | 195 | 0 m |
| 5 m into Mountains | 9/12 | 642 | 618 | 3.386 m |
| 5 m with placement lock | 9/12 | 583 | 559 | 0 m |
| 12.5 m into Mountains | 9/12 | 845 | 803 | 3.583 m |
| Unrestricted | 11/12 | 2285 | 2285 | 6.868 m |

511 interior starts per case, 6132 total. Trace strict downhill paths from 13 cells inside Mountains, past 64 cells into Hills, then to any outer boundary. Counts below are starts reaching an outlet after 25 m. Many starts can share a channel. The absence of a downhill connection can be natural. These samples do not establish a success rate for all landscapes.

| Seed | Edge | Hills only | 5 m | Locked 5 m | 12.5 m | Unrestricted | Near-site max change at 5 m (m) |
|---|---|---:|---:|---:|---:|---:|---:|
| 0 | East | 0 | 67 | 17 | 70 | 96 | 1.766 |
| 0 | North | 0 | 0 | 0 | 0 | 0 | 1.506 |
| 0 | West | 12 | 78 | 69 | 172 | 477 | 2.917 |
| 0 | South | 0 | 19 | 19 | 77 | 375 | 2.243 |
| 7 | East | 0 | 20 | 20 | 26 | 170 | 3.386 |
| 7 | North | 0 | 0 | 0 | 0 | 65 | 0.157 |
| 7 | West | 0 | 5 | 5 | 11 | 152 | 1.215 |
| 7 | South | 27 | 132 | 132 | 135 | 271 | 0.793 |
| 21 | East | 0 | 3 | 3 | 1 | 66 | 0.14 |
| 21 | North | 19 | 74 | 74 | 75 | 92 | 0.048 |
| 21 | West | 137 | 220 | 220 | 236 | 511 | 2.242 |
| 21 | South | 0 | 0 | 0 | 0 | 10 | 0.68 |

The inland Kit area was unchanged for all bounded options. The second footprint covered rows 112 to 152 and columns 470 to 510 after rotation, ending 0.78125 m from the seam. Without a lock every 5 m case changed that footprint. To protect it, multiply the erosion change by smoothstep of the distance from its rectangle divided by 5 m, clamped to 0 through 1. All 1681 heights stayed exact in every locked case. All tested bounded options preserved every Mountains sample outside their strip. Even with the lock, other points inside the strip moved up to 8.15 m.

Recommendation for LG-071: begin with original terrain protected. Show the extent and magnitude of proposed changes before allowing overlap. Honor protected footprints, warn about interrupted drainage and never silently widen the strip. The lock is a scratch experiment. Before final design, check the same rule on raw recipes, additional placements, corners, slopes and masks. No fixed width chosen. Probes seeds.py, edges.py and locks.py stay in scratch. No production changes or Full run.
- 2026-12-24 Mike approved a Preview exploration of irregular volcano placement, smaller landforms, transition relief and shared drainage after the four-tile comparison. Apply layout changes to a new composition only. Preserve the earlier renders.

## Four-volcano Preview comparison

[Original](../realism/c236_volcano_original.png) | [Offset peaks](../realism/c237_volcano_offset.png) | [Foothills and vents](../realism/c238_volcano_foothills.png)

New compositions, not edits to a protected placement. The same camera, temporary material, lights and grid in all three. Two stratovolcanoes, a caldera and a cinder cone, sampled from the add-on at Preview. The World Creator screenshot was unavailable. These renders use the project description only.

- Vary position, rotation and scale. Add warped foothills, low relief between cones and four small vents sampled from the same recipes. Keep the 821 by 821 grid, 1,344,800 top triangles, approximately 320 m square. The slab sides and bottom are separate. This checks rendered geometry, not drag performance.
- Shared erosion followed by mixing back some input relief left depressions. In the central 205 by 205 window, strict downhill paths stopped before the perimeter. Applying erosion.fill after mixing with 0.0005 m minimum drop per step raised heights by 0.097 m at p99, 0.547 m maximum. All 42,025 central samples then had a strict descending path to an outer edge. This is a diagnostic on a new landscape. Applying a global fill to an existing layout could alter protected ground or intended closed basins.
- Visual review remains open. Compare c237 against c238 for the amount of detail in the center. Scratch scripts offset.py, drainage.py and linked.py, Blender 5.2.3. No production edits.
- 2026-12-24 Mike requested more natural channels at Preview and supplied the two-volcano reference after c238. Compare channel branching, varying widths, rough banks and the valley between vents. Keep the image out of Git.

### Channel study c239 through c242, Preview only

- Compare [c238](../realism/c238_volcano_foothills.png), [c239](../realism/c239_volcano_channels.png) and [c240](../realism/c240_volcano_channels.png) at identical camera, lighting and 821 by 821 sampling. Same 1,344,800 surface triangles. c239 varies the onset of cutting (channel 0.00016, 10 passes, incision 1.03). c240 adds patchy resistance and small-scale relief (channel 0.000085, vary 1.15, 13 passes, incision 1.19, seed 0). Both mix 78% eroded height with input relief and fill after mixing at 0.0005 m per step.
- On float32 heights, count cells receiving at least two strictly downhill branches each draining at least 20 / 50 / 100 square metres. c238 gave 1196 / 473 / 221, c239 gave 1087 / 457 / 226 and c240 gave 1118 / 479 / 268. Zero internal sinks on all three. c240 has more large junctions, fewer small ones than c238. Rim maxima relative to the lowest point rose 0.90 to 1.17 m. Check protected terrain separately before applying any global fill.
- [c241 clay](../realism/c241_volcano_pair.png) uses the c240 treatment on a new pair with a shared low valley, 821 by 513 samples, 839,680 surface triangles, 510 / 226 / 123 junctions and zero internal sinks. [c242 emissive study](../realism/c242_volcano_flow.png) uses the same mesh with summit-weighted drainage, slope-dependent spread, perturbed edges and illustrative crater pools. No fluid simulation. Some upper gullies still look evenly spaced. Try fewer dominant cuts and more interrupted side spurs next. Compare in clay first.
- Blender 5.2.3 headless scratch runs rills.py, metrics.py and ember.py. Visual review open. No changes to the add-on or production presets.

### Four-vent refinement after c240

- Mike requested broken rims, more varied gullies, crater detail and wider lower channels. Keep c240 lighting, camera, material and 821 by 821 Preview grid. Same 1,344,800 terrain triangles. Headless Blender 5.2.3, local scratch breach.py. Visual prototype only.
- First trial left clutter and flat patches. [c243](../realism/c243_volcano_rims.png) reduces displacement, cuts tapered gaps at different angles, adds off-center mounds and re-erodes the whole surface for seven passes (seed 7, 75% mix). [c244](../realism/c244_volcano_valleys.png) recomputes contributing area and broadens low channels using 4 and 9 sample blur radii before the final fill. Compare the right edge and front outlet. Central saddle still relatively smooth.
- Zero interior sinks on strict float32 downhill check for baseline and both candidates. Inner vent height spread (p90 minus p10 in metres, back left, back right, front left, front right, radii 13, 6, 24, 19 m) changed from 0.77 / 1.51 / 0.67 / 0.10 to 5.52 / 1.33 / 5.20 / 3.74 in c244. This measures relief, not geological accuracy. No performance or placement-lock claim. Mike approved the c244 visual direction on 2026-12-24. Next study the central valley and fractured slopes in Preview.

### Central valley and rock exposure, Preview

- Added staggered spurs between vents and reduced rock displacement along drainage paths. [c245](../realism/c245_volcano_fractures.png) repeats fracture shapes too widely. Prefer [c246](../realism/c246_volcano_outcrops.png) for the more selective treatment and clearer gullies. Compare with approved c244. Await visual review.
- Headless Blender 5.2.3, local scratch facets.py and outcrop.py. Matched camera, light, material and 1,344,800 terrain triangles. Center 205 by 205 RMS height deviation from radius 4 blur was 0.43 m in c244, 0.74 in c245 and 0.58 in c246. All three had zero interior sinks after float32 conversion. c246 inner vent spreads 5.54 / 1.47 / 5.33 / 3.71 m. No production changes or full suite.

### Review handoff, 2026-12-24

- Recomputed all six summaries from 12 edge and 12 lock probe records and checked each row against the edge table. All matched. The lock held 1,681 samples per case exactly. Outside the lock, ground inside the allowed strip changed by up to 8.1493 m. At 5 m overlap, 559 starts reached an outlet after crossing 25 m with the lock versus 618 without. Both had outlets in nine cases. Starts can share a channel.
- Carry D219 into LG-071 and LG-073. Keep original terrain protected by default. Show where changes reach and how large they are, then let the artist opt into overlap. Leave width open. Validate with raw recipes, protected sites on slopes and corners, and connected masks in M7b. LG-104 owns the pending rename issue.
- This branch contains documentation and rendered studies. No add-on changes. The c246 study informed LG-105 and remains a visual candidate. Await Mike's spike sign-off and merge approval before LG-093.
- 2026-12-24 Mike approved the LG-102 squash merge and push after 513c35b. Keep footprint drift and surrounding movement separate in future reviews. The 5 m test is not a default. Evidence and docs only, no production changes.
