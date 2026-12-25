# LG-094 Sand and cinder slopes: Dunes, Cinder
Type: feature | Milestone: Model realism | Phase: B2 Model realism | Size: S | Priority: P2
Status: done | Lane: side | Needs Blender: yes | Mike review: yes
Depends on: LG-080 | Blocks: LG-082

## Why
Second of the four tickets LG-082 was split into (Mike, 2026-11-28). Loose sand and cinder rest at about 32 to 34 deg. Review section 3: dune slip faces are soft (99th percentile 23 deg, real 31), Star dunes have 19% over 45 deg, steeper than sand can stand, and the Cinder crater rim is 51 deg against a real 33.

## Done when
- A repose pass at about 33 deg on Dunes (Crescent, Star) and Cinder, reusing LG-080's talus code where it fits. Keep Linear unchanged (Mike, 2026-12-25, existing slopes near target).
- Crescent still matches its lidar; slip faces sharpen toward 31 deg; Star loses its over-steep ground; Cinder's rim comes down to about 33 deg
- Clay renders of Linear and Star dunes
- Each type measured against main and its real 1 m lidar window on the 1 m grid (LG-077's m77 measures); board per type beside its references; Mike signs off each type; every other type unchanged (its tests equal main); new test (claim the next free T) at the measured board values; build and re-evaluation time measured; suite passes; code review

## Files
- `kitbash_landscape_generator/types.json`, `erosion.py` or `nodes.py`, `node_groups.blend` (if the tree changes), `__init__.py`
- `tests/run_tests.py`

## Agent brief
Read REVIEW-realism-2026-11.md section 3 (Sand Dunes, Volcano) and S6, and LG-080's ticket and talus code.
Also read docs/tickets/README.md (rules every ticket follows) and docs/CODING.md.

## Log
- 2026-11-28 created: LG-082 split into four tickets (Mike: "Yes, as drafted")
- 2026-12-22 D215. Pair clay and reference-material views with a real-world reference and a Kit asset where useful. Follow TEST_PLAN.md for performance checks.
- 2026-12-25 Started on codex/lg-094-sand from 2f5f1e4. Reserve T59 and GROUP_VERSION 166 for implementation. Measure seeds 0, 7 and 21 in Preview and High before review. Scratch experiments only until direction is approved.

### First comparisons, 2026-12-25, ef2b66a

Blender 5.2.3 via the shared launcher. Main 2f5f1e4, groups 165. Scratch studies only. One tile with water and base off, seed order 0 / 7 / 21. Preview 200 m and High 2048 m. Coordinates binned to the nearest sample and checked for missing heights. The table uses the LG-077 metrics.numbers 99th percentile of slope on the first 2048 square samples at 1 m. Reference windows from tests/lidar_check.py real_window and local USGS 3DEP tiles.txt, no missing samples. No matching Linear or Star lidar window in this set.

| Style | Current degrees | Trial degrees | Reference degrees |
|---|---|---|---|
| Crescent | 23.4 / 21.0 / 21.1 | 28.6 / 27.2 / 26.9 | 31.1 White Sands |
| Linear | 29.2 / 29.9 / 30.6 | unchanged | none |
| Star | 63.0 / 62.4 / 64.2 | 33.5 / 33.4 / 33.5 thermal | none |
| Star | same | 36.7 / 35.0 / 37.2 blended | none |
| Cinder | 50.7 / 51.7 / 50.8 | 33.1 / 33.1 / 33.1 | 33.4 Coconino |

Seed 0, clay above temporary warm matte material. No vertical exaggeration.
- [Crescent](../realism/c266_lg094_crescent.png) shows current, steeper slip face and White Sands, central 768 m of High. Scratch node windward share 0.78 to 0.846. Better slip, still too many long connected ridges and too little open ground. Keep the Star input separate before integration.
- [Preview dunes](../realism/c267_lg094_dunes.png) shows current Linear, current Star, thermal Star. [Star alternatives](../realism/c268_lg094_star.png) shows current, thermal and blended. Thermal keeps the original ridge network. High area over 45 degrees falls from 18.87 / 15.05 / 19.99% to zero, but peak-to-base height drops from 92.16 m to 78.99 / 81.90 / 87.05 m. The second trial combines three 0.6 windward fields at 0.28 each plus 0.16 times the maximum. It keeps full height but changes the layout and still leaves 0.036 to 0.074% over 45 degrees.
- [Cinder](../realism/c269_lg094_cinder.png) shows current, thermal and Coconino lidar. High sampled every fourth metre for display. Improved interior slope but rough flanks and a sharper lip than the reference. Peak-to-base height from 266.24 m to 259.01 / 264.12 / 258.34 m. Percentiles cover the whole surface. Check the rim separately before acceptance.
- Thermal prototypes apply erosion.slump to block means, then bilinearly interpolate just the height corrections back to the surface. 31 degree threshold on eight neighbors. Preview strides 8,4,2,1 and rounds 35,24,18,10. High strides 32,16,8,4,2,1 and rounds 35,24,18,24,18,10. No automatic height stretch. Scratch base.py, refs.py, trial.py, slide.py, high.py and compare.py.
- Review before integration. Try preserving height by broadening the steepest forms first. Recheck slope after any height normalization. Keep Linear unchanged unless tests show a reason to adjust it. Repeat build and cached evaluation timings, full shape checks, T59 and review still pending.

### Preview refinements, 2026-12-25

Mike requested more open Crescent flats, settled Star at full height and smoother Cinder. Linear stays unchanged. [Overview](../realism/c270_lg094_preview_all.png) shows main above trial, Crescent, Star and Cinder left to right. Detail boards show main left, trial right, clay above temporary matte colors. Blender 5.2.3 via the shared launcher, seed 0. Same 200 m Preview fields, 512 squared samples excluding last boundary row and column. Uniform display scaling. Scratch postprocessing only. No changes to the shipped generator.

- [Crescent](../realism/c271_lg094_preview_crescent.png) uses the earlier 0.846 windward trial. Taper by neighborhood height with a 5-cell blur and smoothstep from 0.092 to 0.35 m, retaining 5.5% of the low relief. Then settle. Share under 2 degrees rose from 24.88 / 28.14 / 29.08% to 40.67 / 44.53 / 43.83%. Some ridges are still long.
- [Star](../realism/c272_lg094_preview_star.png) keeps the original ridge layout. Blur two cells before settling and one after. Adjust input height iteratively before settling and restore exact range at the end. All three retained 9 m height. No sampled slopes over 45 degrees. Some crests softened.
- [Cinder](../realism/c273_lg094_preview_cinder.png) blends 34% original with 66% three-cell blur and adds smoothing toward the lip. Keep some flank texture. Same height compensation, 26 m on all three seeds. For the 15 to 34 m annulus around the original centroid of samples above 23.4 m, the 99th percentile fell from 68.97 / 69.04 / 68.92 degrees to 33.34 / 33.30 / 33.35 degrees. This includes the inner wall. No equivalent annular reference measured.
- Whole-field slope p99 after final normalization, seeds 0 / 7 / 21. Crescent 24.73 / 23.69 / 23.98, Star 33.70 / 33.37 / 33.40, Cinder 32.81 / 32.67 / 32.87 degrees. Maximum sampled slope across all nine trials 34.43 degrees or less. Local scripts refine3.py and view*.py. Up to six settling attempts per Star or Cinder field. Review before engineering a faster implementation, validating other sizes and checking consistency at High.

### Preview composition studies after f3ea0e7, 2026-12-25

Mike approved another exploratory pass. [45 degrees](../realism/c274_lg094_ang94.png) and [aerial](../realism/c275_lg094_air94.png) compare R3 above R5, left to right Crescent, Star, Cinder. Ground-level perspective at 1.6 m above the local surface for [Crescent](../realism/c276_lg094_eyecrescent.png), [Star](../realism/c277_lg094_eyestar.png) and [Cinder](../realism/c278_lg094_eyecinder.png). Seed 0, temporary matte materials. Same 200 m Preview sampling as c270, no subdivisions. These scratch studies use the previous Preview fields as inputs. No edits to Linear or the add-on.

- R4 repeated similar crescents and too many radial spokes. R5 varies curvature, taper and cluster size, adding smaller downwind dunes and blending in parts of the previous field. Open ground below 2 degrees is 48.57 / 51.59 / 49.89%. Some arcs still repeat.
- R5 Star varies dominant peak positions and bends three to four arms per summit. Secondary ridges blend into a lower background. Both dune layouts move landmarks. Compare the softer ground view with the sharper silhouettes in c270 before committing to a layout.
- R5 Cinder distorts the rim locally and cuts irregular radial grooves. Small fans at the foot suggest loose deposits. These are procedural approximations, not simulated sediment transport or collapse.
- Seeds 0 / 7 / 21 after settling and height normalization. Whole-field slope p99 Crescent 23.30 / 23.51 / 22.12, Star 28.36 / 31.80 / 31.02, Cinder 32.95 / 32.41 / 32.49 degrees. Heights remain 1 / 9 / 26 m respectively. Highest sampled slope 34.29 degrees or less. Scratch geo5.py and five*.py. Visual review pending. Validate other sizes, controls, timing, and High before sign-off.

### Preview shape review after 245af36, 2026-12-25

D222 adds three views to the plan. [45 degrees](../realism/c279_lg094_ang94.png) and [aerial](../realism/c280_lg094_air94.png) show R5 above R7, Crescent, Star and Cinder from left to right. Seed 0 perspective at 1.6 m above local ground for [Crescent](../realism/c281_lg094_eyecrescent.png) (52 mm), [Star](../realism/c282_lg094_eyestar.png) (40 mm) and [Cinder](../realism/c283_lg094_eyecinder.png) (24 mm). Same framing as c274 to c278. Single 200 m tile, temporary materials, Preview only. Linear untouched.

- R7 varies Crescent horn length and width, bends the underlying field and steepens the lee face. Area under 2 degrees 45.91 / 47.98 / 46.03% for seeds 0 / 7 / 21. Some long crescents remain similar.
- Star retains the R5 peak centers. Removing the initial ridge blur and steepening cross slopes restores definition but some junctions look angular.
- Cinder uses downhill flow accumulation on a filled guide for large and small incisions. R6 looked too evenly streaked. R7 varies the cut strength by patch and reduces fan height. The channels are subtler than in R5, especially at eye level. Material at the foot is an approximation.
- Slope p99 degrees for seeds 0 / 7 / 21. Crescent 25.96 / 26.14 / 26.46, Star 31.11 / 32.58 / 31.76, Cinder 32.67 / 32.05 / 32.10. All nine 512 by 512 fields finite with maximum sampled slope under 35 degrees and height ranges 1, 9 and 26 m respectively. Local geo7.py and last*.py. Review before integration. No production edits, High checks or Full run this pass.

### Focused Preview comparison after 9c770b6, 2026-12-25

Mike approved another Crescent and Cinder study. [45 degrees](../realism/c284_lg094_angle.png), [overhead](../realism/c285_lg094_air.png) and [reverse-lit clay](../realism/c286_lg094_clay.png) show R7 above Crescent R9 and Cinder R8. Ground-level [Crescent](../realism/c287_lg094_crescent.png) and [Cinder](../realism/c288_lg094_cinder.png) retain the previous camera positions relative to local ground. Seed 0, single 200 m tile at Preview. No change to Star, Linear or production code.

- Crescent places one to four dunes per chain. Local wind and available sand vary across the tile. R8 sometimes formed long stripes. R9 shortens and offsets adjacent crests with more varied bearings. This changes landmark positions. Ground below 2 degrees covers 45.22 / 46.86 / 46.25% for seeds 0 / 7 / 21. Slope p99 is 25.81 / 26.22 / 25.21 degrees. Crescent still looks low at eye height. Shape repetition remains a visual judgment.
- Cinder reroutes downhill flow three times with wider cuts where drainage accumulates. The p99 depression below a 12-cell-radius three-pass box blur on the 40 to 68 m annulus rose from 0.60 / 0.62 / 0.54 m to 0.82 / 0.98 / 0.84 m. This measures local relief including gullies. Using the same center as c273, rim p99 stayed at 33.11 / 32.93 / 32.72 degrees within 0.03 degrees of R7.
- Six finite fields. Height ranges 1 m and 26 m preserved. All sampled slopes below 35 degrees. Scratch geo8.py, geo9.py, show*.py and nexteyecinder.py. Visual review before integration. Runtime, other sizes, High and regression tests remain open.

### Integrated slope pass after 4318eeb, 2026-12-25

Mike approved integrating Crescent R9, Star R7 and Cinder R8. Linear stays unchanged at his request. The new layouts move landmarks on regeneration. The existing image path stores the settled field. No node edit, library rebuild or extra mesh faces. Group 165 remains current. The live viewport shows the node shape and a settling message while the worker prepares the new field. The hidden erosion amount does not control these styles.

Measured on the evaluated mesh with water and base off, seed order 0 / 7 / 21. Each entry is the 99th percentile slope in degrees. High uses the first 2048 square samples at 1 m. Preview uses 512 square samples across 200 m. Cinder rim uses a 20 to 36 m annulus relative to the 200 m board centered on the top tenth of relief.

| Style | Preview | High |
|---|---|---|
| Crescent | 25.17 / 25.79 / 24.69 | 28.96 / 29.44 / 28.45 |
| Linear | 29.09 / 29.72 / 30.76 | 29.15 / 29.91 / 30.56 |
| Star | 31.47 / 32.78 / 32.13 | 31.52 / 32.84 / 32.21 |
| Cinder | 33.01 / 32.69 / 32.90 | 33.15 / 32.87 / 33.08 |
| Cinder rim | 33.78 / 33.51 / 33.70 | 34.05 / 33.88 / 34.09 |

Linear matched all six saved main grids exactly. No samples above 45 degrees. Crescent remains below White Sands at 31.1 degrees. The cubic map softened seed 0 to 22.32 degrees in Preview and 24.99 at High. Two iterations compensating for its sampling kernel recovered most of the slip face. The maximum High slope across Crescent seeds was 36.91 degrees. A user-specified taller shape can exceed repose. These measures cover default heights only.

T59 uses the same seed 0 High method. Saved main grids fail the new slope bands at 23.42, 62.98 and 50.75 degrees, open sand at 23.30%, Star above 45 degrees at 18.87% and Cinder rim at 71.00 degrees. Integrated open sand measures 44.60%. The switch to Linear also checks for stale maps.

[45 degrees](../realism/c289_lg094_angle.png) and [aerial](../realism/c290_lg094_air.png) show the approved studies above the integrated meshes. Left to right, Crescent, Star and Cinder. Seed 0, 200 m Preview, warm temporary matte surfaces, uniform scene scaling. Ground cameras 1.6 m above local ground with [Crescent 52 mm](../realism/c291_lg094_crescent.png), [Star 40 mm](../realism/c292_lg094_star.png) and [Cinder 24 mm](../realism/c293_lg094_cinder.png). Star junctions can still look angular and Cinder's lip looks rougher in the integrated view. Reference boards c266 to c269 remain the baseline.

Blender 5.2.3, shared headless launcher. Filtered Landscape passed T1 (200.19 s, worst 2.73%), T22 (173.17 s), T24 (0.39 s), T7 (74.73 s) and T59 (21.21 s). Full and code review remain open.

Seed 0 elapsed seconds for sync and evaluated vertex readback. One Blender session with the per-style pass switched off and on. Fresh invalidates the stored key. Cached repeats the sync. These are single headless timings, not live viewport latency.

| Style | Preview off / fresh / cached | High off / fresh / cached |
|---|---|---|
| Crescent | 0.209 / 0.953 / 0.205 | 3.181 / 3.965 / 3.240 |
| Star | 0.209 / 0.819 / 0.208 | 3.229 / 3.884 / 3.304 |
| Cinder | 0.439 / 4.055 / 0.454 | 6.835 / 10.571 / 6.953 |

All three passed a 200 by 100 m Preview check with 131,841 vertices, height changes to 0.6 / 6 / 14 m, wind or Gullies, Feature Size and flat Height 0. The first probe assigned internal feature_scale without syncing. Rerunning through feature_m tested the panel callback. Cinder took 2.98 s inside the Preview worker. Profile drainage before changing its three routing passes. Live timer behavior for these styles remains unmeasured.

### Cinder drainage timing after 089c2fc, 2026-12-25

Mike approved profiling Cinder. Priority flood took 7.156 s over nine calls on three Preview tiles. The Cinder-only path now marks cells already draining to the border along a path with the required minimum drop. A heap resolves the remaining basins from the surrounding outlets. All three routing passes, slope settings and shared fill for other types are unchanged.

Blender 5.2.3, shared launcher. Fresh style selection through vertex readback in one session with the original fill followed by the accelerated one for each seed. Seconds, seeds 0 / 7 / 21, 200 m Preview and 2048 m High.

| Measurement | Original | Accelerated |
|---|---|---|
| Preview fills combined | 2.349 / 2.384 / 2.355 | 0.257 / 0.361 / 0.288 |
| Preview build | 3.938 / 3.919 / 3.891 | 1.797 / 1.886 / 1.816 |
| High build | 10.430 / 10.417 / 10.445 | 8.290 / 8.403 / 8.350 |

Mean fresh build time fell 53% in Preview and 20% in High. Each pair matched exactly for the full grid including edges and all four map channels. The interior also matched the saved integrated grids. Counts remained 512 squared and 2048 squared quads with water and base off. Existing boards still apply.

The nine recorded guides and 100 randomized rectangular grids matched the original flood exactly. T59 added five synthetic comparisons and passed in 19.10 s. Bypassing fill entirely changes 2,115 cells in its bowl. Live UI latency, visual approval, code review and Full remain open.

### D202 review, 2026-12-25

[Standards and spec review](../reviews/LG-094-sand.md) of 8154948. Reproduced a stale-map flash with Crescent cached and a Star worker running. Fixed in 081a0a9 only for styles using repose. The LG-097 picker test now checks both a settling style and Linear. No recipe or node change.

T59 uses the seed 0 High mesh. The proposed bands allow about one degree on either side for sampling and small surface changes. Crescent 28.959688186645508 degrees has 0.960 / 1.040 degrees to the 28 / 30 limits. Its open share 44.59660053253174% has 1.597 / 2.403 percentage points to the exclusive 43 / 47 bounds. This guards the added flats against a return to 23.30% while allowing small shifts across the 2 degree cutoff. Star 31.52260971069336 has 0.523 / 1.477 degrees to 31 / 33. Its maximum 33.4750862121582 must stay below 45 to exclude all previously over-steep terrain. Cinder 33.15039825439453 has 1.150 / 0.850 degrees to 32 / 34. Rim 34.04875946044922 has 2.049 / 0.951 degrees to 32 / 35, allowing a softer rim near 33. Height within 0.01 m, full grid coverage and Linear bypass guard existing behavior.

Seed 0 LG-077 measurements, 2048 square visible samples at 1 m. Slope percentiles in degrees, relief from p1 to p99 in meters. Face and crease percentages only apply above 45 degrees after the 40-cell edge exclusion. A dash means no qualifying ground. Teeth and horns use lib86.

| Surface | p50 / p90 / p99 | Relief | Teeth / horns | Face / crease % |
|---|---|---:|---|---|
| Crescent main | 4.4 / 12.2 / 23.4 | 8.2 | 0 / 0 | — |
| Crescent integrated | 2.6 / 8.0 / 29.0 | 7.4 | 0 / 0 | — |
| White Sands | 4.3 / 12.6 / 31.1 | 8.3 | 0 / 0 | 0.0 / 0.0 |
| Linear both | 18.0 / 24.5 / 29.2 | 54.8 | 0 / 0 | — |
| Star main | 31.2 / 50.3 / 63.0 | 77.3 | 2 / 19 | 30.1 / 3.0 |
| Star integrated | 10.6 / 25.3 / 31.5 | 60.5 | 0 / 0 | — |
| Cinder main | 14.5 / 30.0 / 50.7 | 255.6 | 0 / 0 | 1.8 / 4.8 |
| Cinder integrated | 15.4 / 30.5 / 33.2 | 240.6 | 0 / 0 | — |
| Coconino | 20.8 / 30.2 / 33.4 | 333.7 | 9 / 0 | 0.3 / 52.1 |

Crescent's high-end slope approaches White Sands while the requested open sand lowers the median and p90. Star loses all measured teeth and horns. Cinder comes within 0.2 degrees of the reference p99 with lower relief. No matching Star or Linear lidar in the local set.

### Integration checks, 2026-12-25

Review on d8594cb. Mike approved the integrated shapes c289 through c293, Linear unchanged, the T59 limits above and a squash merge with push once checks pass.

Blender 5.2.3 Full on 8154948 completed 54/55 in 65m 18s. T9 found Crescent reporting a rockfall mask up to 0.73 without rockfall. Corrected in d8594cb. Settled material remains a deposit. Only the repose map alpha changed. The earlier before/after comparison at 8154948 remains valid for the speedup. All other erosion types retain the original solver. Per CODING targeted reruns, T9 passed across all 13 types (95.54 s), T28 passed (14.19 s) and T29 passed (25.74 s) on d8594cb. The full run preceded the fix.

T59 passed in 19.45 s on d8594cb. It now also requires a zero rockfall channel and a nonempty deposit for each style. All 55 tests have passing results across Full and the four targeted reruns. The old mask value failed T9. The height grids are unchanged.

Final boards use the same seed 0 grids, with clay above temporary matte materials. [Crescent and White Sands](../realism/c294_lg094_crescent.png) compares main, integrated and lidar in the central 768 m. [Cinder and Coconino](../realism/c295_lg094_cinder.png) uses the same order, every fourth meter across 2048 m. [Linear and Star](../realism/c296_lg094_dunes.png) shows unchanged Linear left and integrated Star right at 200 m Preview. The earlier three-view boards remain valid.

Blender 5.3.0 headless picker regression passed on d8594cb. Manual timer ticks exercised the actual picker and a deterministic in-flight worker stand-in for rapid reselection. Linear bypassed the map. Real Crescent and Star jobs settled in 1.17 and 1.08 seconds. No new live UI test.

D215 follow-up on d8594cb. AMD Ryzen 9 7950X3D, Blender 5.2.3, add-on 0.1.0, seed 0. Three runs per condition in one headless session with the style pass off and on. Seconds for sync and vertex readback, median / worst. Off uses the original recipe by disabling repose. Fresh clears the map key. Cached repeats sync. Preview 200 m, High 2048 m, square with base and water off. No mesh count change.

| Style | Detail | Off | Fresh | Cached |
|---|---|---|---|---|
| Crescent | Preview | 0.205 / 0.213 | 0.971 / 0.974 | 0.206 / 0.214 |
| Crescent | High | 3.192 / 3.213 | 4.049 / 4.123 | 3.280 / 3.344 |
| Star | Preview | 0.217 / 0.221 | 0.845 / 0.864 | 0.208 / 0.210 |
| Star | High | 3.242 / 3.341 | 3.955 / 3.960 | 3.296 / 3.306 |
| Cinder | Preview | 0.443 / 0.445 | 1.815 / 1.817 | 0.442 / 0.443 |
| Cinder | High | 6.885 / 6.894 | 8.377 / 8.439 | 6.994 / 7.005 |

2026-12-25 Done. Mike approved the shapes, limits and merge. Squashed 52834d4 to main in 07b057d. Review fixes 081a0a9 and d8594cb passed the affected checks. No node edits. Group 165 remains current. LG-095 can begin.

Lesson: Compare the entire field and all mask channels when optimizing. A speed comparison against the branch alone can preserve a pre-existing mask mistake. Check the material meaning against the original contract early. A deterministic pending worker also catches rapid changes that ordinary headless builds miss.
