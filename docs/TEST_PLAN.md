# KitBash Landscape Generator — Test Plan

**Status:** Approved (2026-10-22). T18–T19 added at M1 kickoff (2026-10-22).

## What "working" means
An artist can add any of the 12 landscape types, fit it to their scene at any size from 10 m to 2 km, and get the same shapes at every size, already textured, with cliffs and caves when asked, without opening Advanced. Run headless through the [shared launcher](#test-modes-lg-100).

## Tests
| ID | Milestone | Test | How | Pass when | Result |
|----|-----------|------|-----|-----------|--------|
| T1 | M1 | Scale keeps shape | auto | Big shapes (detail under 1/12 of the width removed) at 10 m, 100 m, 1 km differ by < 3% of height range; fine grain is real-size on purpose (D47) || PASS 2026-10-23 (13 types, max 1.46%) |
| T2 | M1 | Detail spacing | auto | Vertex spacing = size ÷ resolution (Preview 512, Final 2048) within 5% at every size (D18, D40) || PASS 2026-10-22 |
| T3 | M1 | Fit to selection | auto | Landscape bounds cover the selected objects' bounds plus margin || PASS 2026-10-22 |
| T4 | M1 | Preview vs Final vs Ultra | auto | Preview 513², Final 2049², Ultra 4097² points (D40) || PASS 2026-10-22 (66,049 / 1,050,625) |
| T5 | M2 | All types build | auto | Each of the 13 types and every style builds with finite, varied (not flat) output | PASS 2026-10-26 (21 type/style combinations) |
| T6 | M2 | Types look right | auto + manual | Auto: slope spread, relief ratio, height distribution and roughness within agreed bands of real elevation data (DEM) for each type's reference place. Manual: Mike reviews side-by-side renders against P5 references | Auto 2026-10-26: T6 30 m 11/13 (Mesa, Volcanic miss), T6b 1 m 12/14 (Riverbed, Caldera miss), T6m Moon PASS; T6c report only. Waived by Mike at the M2 gate (D73). Manual: signed off by Mike 2026-10-26 |
| T7 | M2 | Same seed, same result | auto | Two builds with one seed match exactly; different seeds differ | PASS 2026-10-26 |
| T7a | M2 | Type saved by key | auto | Type stored by key; user-typed names survive a type change; M1 files (position-stored type) load as the right type | PASS 2026-10-22 |
| T20 | M2 | Shape controls | auto | Each control changes the landscape; Height (m) equals the real relief and grows with size; Randomize picks a new seed; Reset restores the type look | PASS 2026-10-26 |
| T21 | M2 | Volcano styles and controls | auto | 4 styles give distinct shapes and load their own height; Crater Size, Steepness, Gullies and Breach each change it; Reset restores defaults | PASS 2026-10-26 (5 styles now; Collapsed not yet in the distinct-shape check) |
| T22 | M2 | Per-type sliders | auto | Each per-type slider changes its type; the 3 dune styles differ | PASS 2026-10-26 (16 sliders) |
| T8 | M2 | Controls are plain | auto + manual | Auto: every panel control and button has a tooltip. Manual: a non-specialist explains each one correctly | Auto PASS 2026-10-26 (35 controls, 10 buttons); manual: signed off by Mike 2026-10-26 |
| T9 | M3 | Masks exist and are 0–1 | auto | height, slope, curvature, flow, wear, deposits attributes present on every type, in 0–1, and flow is high in channels, slope high on cliffs | PASS 2026-10-27 (7 masks incl. lg_depth; 13 types) |
| T10 | M3 | Terraces | auto | On Mesa, Canyon, Badlands, Cliffs and Mountains, terrace count N gives N flat bands on a test slope; strength 0 leaves the shape unchanged | PASS 2026-10-27 (5 rock types; Mountains 5 benches for 6 terraces) |
| T11 | M4 | Erosion lowers steep slopes | auto | Max slope angle drops as Erosion rises; nothing goes NaN | PASS 2026-10-28 (slope p99 62.2 -> 61.9 -> 60.2 deg) |
| T12 | M4 | Final build time | auto | 1 km landscape at Final finishes in ≤ 60 s on the team machine (D14) | PASS 2026-10-28 (17.3 s) |
| T27 | M3 | Water level | auto | Water on: a flat water surface at the set height covers exactly the ground below it; off: no water geometry; Height changes move it with the landscape | PASS 2026-10-27 |
| T28 | M3 | Mask viewer | auto + manual | Auto: Show Mask writes the picked mask as the lg_view colour attribute, different per mask, cleared by None. Manual: the 3D view switches to Solid / Attribute colour and back | PASS 2026-10-26 (auto; viewport checked by Mike) |
| T29 | M4 | Bake to mesh | auto | Bake leaves a plain mesh with the masks, water as its own object with its material, settings kept on the mesh; Restore rebuilds a live landscape with the same heights | PASS 2026-10-28 (auto; tried in Blender by Mike) |
| T13 | M7 | Auto-material | manual | Steep = rock, flat = ground, low pockets = sediment, high = snow in Cycles and Eevee | |
| T14 | M5 | Cave is hollow | auto | Ray from inside the cave hits terrain in all directions; mesh is manifold | |
| T30 | M5 | Cave patch watertight, local, real size | auto | Only the landscape border is open, no non-manifold edges, points away from the cave unchanged, cave keeps its width when the landscape doubles | PASS 2026-10-28 |
| T15 | M5 | Stalactites hang, stalagmites stand | auto | Spikes point down from ceilings and up from floors only: limestone grows them, pivots on the roof and sunk 0-0.2 m into the floor, all plumb, none under 2 ft; none in jointed or lava, none at Formations 0 | PASS 2026-11-04 |
| T16 | M7 | Caves texture without UVs | manual | No stretching on cave walls | |
| T17 | M8 | Save, reopen, rescale | manual | A saved file reopens identical and still rescales correctly | |
| T18 | M1 | Landscape tab | auto | A "Landscape" tab exists in the 3D Viewport sidebar; Add Landscape sits at the top and creates a landscape at the 3D cursor || PASS 2026-10-22 (auto part; button-at-top is a manual check) |
| T19 | M1 | Landscape list | auto | The list shows every landscape in the scene; picking a row makes it the active object || PASS 2026-10-22 |

## Errors & edge cases
| ID | Case | Expected behavior | Result |
|----|------|-------------------|--------|
| E1 | Bad input: size 0 or negative | Clamped to a minimum; no crash | |
| E2 | Too many vertices requested | Warning in panel, Final capped to budget | |
| E3 | Fit to selection with nothing selected | Button disabled with a hint | |
| E4 | Missing or broken type JSON | Falls back to built-in defaults, shows a warning | |
| E5 | Cave voxel budget exceeded | Coarser voxels used, warning shown | |
| E6 | Undo / redo during edits | Landscape returns to the previous state | |
| E7 | Add-on disabled and re-enabled | Existing landscapes still work | |

## Final check
- [ ] Full test run passes
- [ ] Checker review of whole build vs DESIGN.md passes
- [ ] Prototype vs real add-on walkthrough done with Mike

## Test modes (LG-100)

Run from the project root in Git Bash with the shared Windows TEMP. Clear LG_ONLY before a complete mode run.

```bash
unset LG_ONLY
LG_SUITE=quick bash tests/blender.sh -b --factory-startup --python-exit-code 1 -P tests/run_tests.py
LG_SUITE=landscape bash tests/blender.sh -b --factory-startup --python-exit-code 1 -P tests/run_tests.py
LG_SUITE=caves bash tests/blender.sh -b --factory-startup --python-exit-code 1 -P tests/run_tests.py
LG_SUITE=full bash tests/blender.sh -b --factory-startup --python-exit-code 1 -P tests/run_tests.py
```

| Mode | Current scope | Use |
|---|---|---|
| Quick | T18, T19, T7a, T24 | Add, list, type keys and prebuilt groups. Target under two minutes. |
| Landscape | 47 tests including T30, T41 and T56 through T59 | Landscape changes, including cave cuts and face counts. Target under 20 minutes. |
| Caves | T14, T15, T31, T32, T33, T35, T36, T37 | Standalone caves. Also run T30 and T41 when the integration changes. |
| Full (default) | All 55 registered tests | Required before merging to main and at integration and release gates. |

LG_ONLY=T1,T50,T22 narrows the selected mode. For a gate leave LG_ONLY unset. New tests enter Full and Landscape automatically unless listed as cave-only. The separate Blender 5.3 picker check and interactive review remain required for LG-097.

Verify Quick is a subset of Landscape and that Landscape and Caves are disjoint and cover Full. Check the default matches Full, a targeted selection runs only its IDs, and invalid modes, missing IDs and empty intersections fail. Compare test bodies with 4853a3e and confirm a successful unfiltered run.

## LG-099 runner output

Run T18, T19, T7a and T24 with LG_ONLY. Each selected test must print its ID and name before running, followed by its outcome and elapsed seconds. Check that skipped tests stay silent. Exercise a deliberate failure in isolation and verify the traceback, continuation, summary and exit status.

## Performance checks (D215)

Record hardware, Blender and add-on versions, revision, terrain, size, seed, detail and cache state. Start with 200 m Preview. Repeat each measurement and report typical and worst observations. Recheck at the prototype, mesh, material, tile and local editing milestones. Record peak memory and build time when comparing mesh or tile counts.

| Proposed target | Measure in the live viewport |
|---|---|
| Under 100 ms | Slider input to first visible response |
| Under 1 second | Add Landscape to first visible terrain |
| Under 3 seconds | Release to the first updated erosion preview for that selection |

Validate these targets on representative artist hardware. Record full erosion completion separately. Headless timings do not measure viewport latency.

## Two-tile prototype (LG-102)

Use Preview only for LG-102 (D218). Start with three fresh headless sessions adding Mountains then Rolling Hills at 200 m each, seed 0. Measure cold and cached updates, process peak memory, counts and drift before joining. Exclude water and base. Calculate counts for 1 to 4 tiles at each resolution without allocating High or Ultra meshes. Compare a fixed editing budget with a per-tile budget.

Save Mountains alone with a Kit building on a marked ridge. Extend into Rolling Hills with the source seed and world transform held fixed. Compare heights at the building footprint, crest and valley outside the transition. Inspect the join at different blend widths, trace a channel across it and compare before and after shared erosion. Log displacement in metres. Rename a tile during a pending update and verify the intended tile receives the latest result. Record any behavior the prototype cannot demonstrate.

## Geological refinement (LG-105)

- **Coverage and visual review.** Compare the [LG-105](tickets/LG-105-geological-refinement.md) table with the current types.json registry. For each type, save matched Preview renders at zero and default strength with fixed seed, framing, lighting and scale. Include a wide and eye-level clay view, a real-world reference with source and a matched material where available. Record what improved, what must stay quiet and Mike's decision per type.
- **Repeatability and control.** Compare zero with the original surface. Test default and maximum strength, return to zero, regenerate and reopen. Check for deterministic heights, intact landmarks, finite geometry and no new folded or collapsed faces. Recheck an existing scene.
- **Connected terrain.** Test a single tile, Mountains into Rolling Hills and a four-vent square. Inspect seams and the four-way join for interrupted drainage, abrupt changes in detail or repeated patterns. Compare protected heights exactly. Preserve intentional enclosed basins. Repeat the footprint check with local edits in LG-103.
- **Cost.** Compare off and on at identical Preview sampling. Record whole-scene triangles, peak memory, edit latency and build time against LG-091, including intermediates. Check drag responsiveness and the release update separately. Follow the existing headless launcher, test modes and merge gate.

## Local edits (LG-103)

Flatten a building footprint to a picked elevation, smooth a transition and raise and lower terrain with two falloff settings. Compare against an unedited version at identical procedural settings. Check the affected area, untouched surroundings and a tile boundary. Change a procedural control, save, reopen and verify that the edits persist and remain adjustable.

## Multi-tile walkthrough (LG-074)

Start with Mountains. Drag an exposed edge to continue Mountains, then expand from a different edge into Rolling Hills. Change Blend Width in the viewport. Check that the source settings stay intact, the seam blends naturally and erosion channels cross the boundary. Save and reopen the layout, then edit one tile independently. Record the settings and matched views for review.

## Interactive checks for the internal trial (2026-12-21)

Record Blender and add-on versions, revision, seed, size, detail, controls and elapsed time. Keep viewport, panel and console captures with the result.

- **Switching erosion.** In a fresh Blender 5.3 session add Mountains at 200 m, Preview. Switch to Mesa and capture at 30 seconds and on completion. Compare with a fresh Mesa at identical settings. Repeat while Mountains is processing and after it finishes. Check Canyon, Badlands and Glacial. Distinguish delayed completion from a lost request. The last selected type must receive its own result.
- **Thin walls.** Recreate Mountains at 200 m Preview, height 40 m, spacing 80 m, roughness 55%, sharpness 59.46%, ridge width 0.60 and wall depth 0.50. Match the November 30 screenshot in PARKING.md. Inspect solid and wireframe views at Preview and High. Record whether fins survive export.
- **Visual comparisons.** Lock camera and lighting for aerial, establishing, mid-range, eye-level and close-up views. Start with seeds 0, 7 and 21. Compare 10 m, 200 m and 1 km for landmark retention. Compare matched clay and simple reference-material views beside a real-world reference. Include a familiar Kit asset for scale when appropriate. Use Megascans only for look development.
- **Artist trial.** After LG-074, LG-105 and LG-103, ask artists to extend and blend two terrain types, prepare ground for a Kit building and place it without coaching. Record whether they discover the edge handle, how they adjust the transition and where they need help. Time from Add Landscape to a believable terrain at the requested size, then to integration with a Kit. Targets are under one minute and within 15 minutes total. Save, reopen and edit the result. Log assistance and repairs separately from elapsed time.

## LG-098 Mountains mesh integrity (T56)

At 200 m square, exclude base and water and test seeds 0, 7 and 21 at Preview and High. Require the full grid triangle count and zero triangles with nonpositive signed XY area. Repeat after triangulated PLY export and import for seed 0 Preview. Also check both orientations of a 200 by 117 m rectangle during implementation. Keep terrain quality thresholds unchanged.

### LG-098 projection performance probe

Compare the scratch projection with and without shared displacement calculations. Measure cached mesh updates at 200 m seed 0, Preview and High, excluding warmup. Check mesh coordinates against the original projection. Run T43, T45, T46, T49, T51 and T56 on the candidate. Verify both rectangular orientations. Record speed and memory trade-offs before deciding on production changes.

For D217 check Ultra at 200 m seed 0 including memory, masks, grid bounds and winding. Exercise small and large scenes, height above the prototype ray origin, both aspect directions and the previous T49/T51 failures. Verify T24 and run unfiltered Full before merge.

### LG-102 edge sensitivity (D219)

Use 200 m Preview tiles, matching seeds 0, 7 and 21, each cardinal edge. Compare no overlap with 5 m and 12.5 m overlap and unrestricted erosion. Check all original heights outside the strip, the fixed footprint and a near-edge footprint. Trace strict downhill paths from all interior rows 5.08 m inland. Count those reaching 25 m into the neighbor and reaching an external outlet after that. Count starts, not unique rivers. Keep all probes isolated.
- Also compare the 5 m overlap with a locked 41 by 41 sample footprint ending two cells inside the original tile. Fade the lock out over 5 m. Check every sample underneath and compare outlet reach with the unlocked variant.

### LG-102 volcano composition study

Compare the four-volcano square with an offset layout and a second pass adding connected foothills and smaller cones. Match the camera, material, lighting and 821 by 821 sample grid. Measure center relief, trace downhill paths across the middle, verify triangles and retain the original. Keep High and Ultra off.

### LG-102 channel comparison

Keep c238 composition, lighting, material, camera and grid. Compare variable cutting thresholds and rock resistance. Check downhill outlets after float conversion, rim relief and branch junctions with a fixed contributing area. Render a separate Preview pair with the supplied reference in mind. Keep any emissive flow visualization separate from the clay check.

### LG-102 four-vent refinement

Match c240 camera, light, material and Preview grid. Check broken rims, relief inside each vent, irregular spurs and broad lower channels. Compare interior downhill sinks on float32 geometry, crater floor p90 minus p10, and surface triangle count.

### LG-102 valley and rock study

Match c244 Preview settings. Check the center 80 m square for local height variation (RMS deviation from radius 4 blur), inspect slope breaks, compare crater relief, grid and downhill outlets.

### LG-093 Badlands flats

Reproduce LG-092 Wall, Mounds and South Dakota lidar metrics with m92.py. Keep its 40-cell exclusion and full grid denominator. Split the under-12-degree share by relative elevation to locate excess flats. Compare a Wall-only upper relief study at fixed scale and lighting. Track smooth lower ground, steep faces and retained relief. Run T1 immediately on any erosion change, then measure multiple seeds and review clay and shaded views before sign-off.

### LG-093 Wall and Mounds follow-up

Compare 0, 7 and 21 to their own baselines. Measure flat and steep shares, low-slope roughness, maximum Wall cut, summit drift and spacing of prominent Mounds. Check for shape distortion, abrupt banks and repetitive silhouettes in matched clay and material views. Keep scratch treatments out of production pending visual review.

### LG-093 Clustered Mounds style (T57)

Keep Wall and Mounds keys and indices. Check a distinct, finite, reproducible clustered surface, style restoration from preset, switching back to original Mounds, seed response and the erosion cache. Verify old style heights against pre-change samples, check library version with T24 and run T1 plus T52. Compare actual builds at seeds 0, 7 and 21. Keep Wall erosion work isolated for visual review.

### LG-093 integrated Wall (T58)

Full passed 54/54 on 60ef6aa, 2026-12-24. T52 reuses the finished seed-0 Wall mesh at 2048 m High. Require one finite height per 1 m site. Following c263, count samples under 12 degrees excluding the 40-cell border and divide by the full 2048 squared area. Mike approved a maximum of 34.70%, allowing 0.03406 percentage points over 34.665942%.

Check the Wall-only setting across erosion amounts, a fixed synthetic channel and elevated plateau, deterministic results, unchanged other styles and the existing T1 and T52 limits. Inspect the three real 2048 m builds and compare bank steepness to main on a fixed mask.

### LG-094 loose slopes (T59)

Use seed 0 at 2048 m High. Bin evaluated heights by position at 1 m, check full coverage and relief, then exclude the last row and column as on the boards. Check p99 slope on Crescent (28 to 30 degrees), Star (31 to 33) and Cinder (32 to 34). Check open sand below 2 degrees, Star over 45 degrees and the Cinder rim separately. Switching Crescent to Linear must clear the pending request and disable the map.

For the Cinder drainage optimization, compare the accelerated guide to the original priority flood on a bowl, plateau, terraces, ramp and flat grid. Require exact equality. For timing, run the original and optimized fills on the same inputs within one Blender session, timing all three passes. Compare every evaluated height by position including boundaries, the packed map channels and mesh counts at both detail levels.

Also compare seeds 7 and 21, measure Preview against High, verify Linear against main and check the new shapes on rectangular tiles. Record cold and cached timings separately. Keep Full for the merge gate.

## Three-view landscape review (D222)

Start with Preview. Compare aerial views for repetition, spacing and empty ground. Use a 45 degree view to judge ridge definition, silhouettes and transitions. Inspect ground-level perspective to check perceived scale and whether an artist can frame a shot. Record camera height and any unusual lens or framing choices.

Keep seed, size, lighting and camera matched between revisions within each comparison. Label the revision, layout and material. Show clay and temporary reference materials as appropriate alongside the real reference. Record what changes between views and any unresolved issues before adding geometry. These views complement the ticket's measurements and headless tests.
