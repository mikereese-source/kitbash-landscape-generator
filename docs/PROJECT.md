# KitBash Landscape Generator — Project Context

> Read this at the start of every session. Update it at the end. Rules: [BUILD_RULES.md](../../../BUILD_RULES.md)

**Track:** full
**Stage:** Build (pre-Alpha)
**Current focus:** LG-098 Mountains version 164 passed Full 52/52 and the separate Ultra check. Mike approved the merge in a9c36d8. Mike approved the LG-102 direction (D219). The twelve edge results on codex/lg-102 are verified. Mike approved LG-102 at 513c35b. LG-093 Badlands merged in 05178ba. Next is LG-094, sand and cinder slopes. Mike approved Clustered Mounds (opt-in, D221) and the c261 Wall direction. Mike approved the integrated Wall on c263 through c265. Existing Wall terrain changes on regeneration. Preview study c246 informs LG-105. LG-104 records a pending rename issue. Keep multi-tile builds in Preview and review the whole-scene budget in LG-091. LG-097 passed live review. Start with [STATUS.md](STATUS.md) and follow [PLAN.md](PLAN.md). The original milestone sequence below is historical.
**Last updated:** 2026-12-24

**Roadmap (D214, D215, D220):** Prototype a two-tile join after LG-097 and LG-098. Review clay and reference materials together during the shape pass. After mesh budgeting and single-tile material validation, finish M7b, [LG-105](tickets/LG-105-geological-refinement.md) geological refinement and basic local edits before the internal artist trial. Measure responsiveness throughout. Cross-tile materials follow the trial.

### Earlier milestone record
**Current milestone:** M5 — Cliffs, caves, stalactites (step 5.1 done; re-planned 2026-10-28, D93; 5.2 cave object next). M4 PASSED 2026-10-28 (D90, tag m4; rollback snapshots/kitbash_landscape_generator-m4-gate-2026-10-28.zip). M3 PASSED 2026-10-28 (D86, tag m3; rollback snapshots/kitbash_landscape_generator-m3-gate-2026-10-27.zip). M2 passed 2026-10-26 (D73, tag m2).
**Recorded:** 2026-11-08

## Pre-build checklist
- [x] Design doc approved (2026-10-22) → `DESIGN.md`
- [x] Boundaries approved (2026-10-22) → `DESIGN.md`
- [x] Clickable prototype approved (2026-10-22, v9) → https://claude.ai/artifact/3q2sd89zXBpTX2LemT8Bd1 (source in docs/prototype/)
- [x] Test plan approved (2026-10-22) → `TEST_PLAN.md`
- [x] Milestone plan approved (below) (2026-10-22)
- [x] Decision log started → `DECISIONS.md`

## One-line summary
A Blender add-on that replaces A.N.T. Landscape: pick a real landscape type, scale it to your scene without losing its shapes, then shape it with a few plain-language controls.

## Architecture
Blender 5.2 add-on. Geometry Nodes node groups do the terrain (live, non-destructive); a thin Python layer adds the menu entry, panel and presets. Details to be settled in DESIGN.md.

## Where things live
- Tickets: [TICKETS.md](TICKETS.md) board, one file per ticket in `docs/tickets/` (D201); PARKING.md stays for raw ideas
- Code: `apps/landscape-generator/kitbash_landscape_generator/` (Blender extension, junction-linked into Blender 5.2 `extensions/user_default/`, D13)
- Prototype: https://claude.ai/artifact/3q2sd89zXBpTX2LemT8Bd1
- Real app / build: <artifact link or path>

## Original milestone plan
Every plan includes an errors & edge cases milestone and a final check.

**Pre-build (no add-on code until all approved)**
| # | Step | Done when |
|---|------|-----------|
| P1 | Design doc | Mike approves DESIGN.md (scope, 12 types, 6 controls) |
| P2 | Cave spike (throwaway test) | A 200 m landscape gets one cave and stalactites through the SDF stage in Blender 5.2; we record voxel size, memory and bake time. Decides if caves stay in v1 |
| P3 | Clickable prototype | HTML mock of the Landscape sidebar tab (simple first view + Advanced) approved by Mike |
| P4 | Test plan | Mike approves TEST_PLAN.md |
| P5 | Type recipes | One reference image + target look per type in a type sheet Mike approves |

**M1 steps (checkpoint after each; Mike OKs before the next)**
| Step | What | Size |
|---|---|---|
| 1.1 | Add-on skeleton: Blender extension folder `kitbash_landscape_generator/` (manifest, `__init__`), Landscape sidebar tab, Add Landscape at the top, scene landscape list | S — done 2026-10-22 |
| 1.2 | Core node group, built from Python: grid at Size X/Y, detail in meters per point, Preview/Final cap, height sampled on position ÷ size | M — done 2026-10-22 |
| 1.3 | Type JSON + first 3 recipes (Rolling Hills, Mountains, Sand Dunes), type gallery in the tab | M — done 2026-10-22 |
| 1.4 | Fit to selection (quick scale buttons and detail readout already done; presets dropped, D21) | S — done 2026-10-22 |
| 1.5 | Headless tests T1–T4, T18, T19; then the gate: checker, rollback zip, Mike sign-off | M |

**M2 steps (approved 2026-10-22; checkpoint after each)**
| Step | What | Size |
|---|---|---|
| 2.1 | Fix-first from the M1 gate: store each landscape's type by key, not list position; only rename names we generated; T3 checks the 10% margin | S — done 2026-10-22 |
| 2.2 | Shape controls in the tab: Height (m), Feature Size (m), Roughness, Sharpness, Seed + Randomize, Reset to type defaults; plain tooltips | M — done 2026-10-22 |
| 2.3 | Recipes batch A: Seabed, Coastal Cliffs, Canyon, Mesa (+ thumbnails) | L — done 2026-10-22 (starter looks; tuned in 2.5) |
| 2.4 | Recipes batch B: Badlands, Volcanic, Glacial Valley, Riverbed, and Volcano with a style picker (Stratovolcano, Shield, Cinder Cone, Caldera) and Crater Size, Steepness, Gullies, Breach (+ thumbnails) | XL — done 2026-10-22 (starter looks; tuned in 2.5) |
| 2.5 | Realism check: real elevation tiles per reference place, measure slope spread / relief ratio / height distribution / roughness, tune recipes to match, automate in T6 | L — done 2026-10-22 (T6 10/10; 8 per-type sliders + dune styles added) |
| 2.5b | Mike review fixes: thicker rounded ridges (Mountains, Badlands Ridge Width); Volcano Rim Thickness, Crater Depth, rough crater floor, gullies fade before the rim, breach as a lava-outflow ramp, Height up to 2x size; new Cratered Surface type; realism pass 2 (T6 14/14) | L — done 2026-10-22 |
| R1 | Artifact fixes: Voronoi patterns 2D with sites kept off cell edges and F1+F2 blending (no crater seams, dense overlapping craters); smooth domain warp replaces noise Distortion (no streaks); Canyon rebuilt as plateau + wobbling rock benches only on walls; Badlands stripe bands removed; rocky volcano rim; Height capped at 1x size | M — done 2026-10-22 (T6 14/14) |
| R1.5 | Quality pass: detail tiers Preview 512 / Final 2048 / Ultra 4096 (0.07 s / ~1.2 s / ~5 s); universal 2-point anti-alias blur before the Height stretch; round unbent craters; rounded volcano rim lip; scattered lumpy seabed boulders; flat-topped cinder cones | M — done 2026-10-22 (10/10 tests, T6 14/14) |
| R2 | Slope/height-aware fine detail with a real-world size floor: rock grain in meters on steep and high ground, along the surface normal; shape layers stop at 0.25 m (D47) | M — done 2026-10-23 |
| R3 | 1 m lidar realism check + roughness-vs-size measure: tests/lidar_check.py on 6 USGS 1 m tiles; tuning in D48 | M — done 2026-10-23 |
| R4 | First erosion pass (moved into M3) | L |
| R5 | Structure checks: closed pits, drainage density, slope–area, flow lines, rough/smooth split, streaks (D53) | S |
| R6 | Erosion engine: flow, incision, diffusion, talus, deposition; cached height change; prove on Mountains (D53) | L |
| R7 | Per-type erosion recipes tuned on lidar; remove Canyon h_mid waiver (D53) | M–L |
| R8 | Seabed grain/ledges, Cliffs beach/talus, crescent dunes, lopsided volcano (D53) | M |
| 2.6 | Tests T5–T8, then the gate: checker, rollback zip, Mike sign-off | M |

**M3 steps (approved 2026-10-26, D74; checkpoint after each)**
| Step | What | Size |
|---|---|---|
| 3.1 | Data masks: height, slope, curvature (node tree) and flow, wear, deposits (erosion engine, stored per landscape) as named attributes in 0–1, kept for M5 materials and scatter (T9) | M — done 2026-10-26 (T9 PASS, 18/18) |
| 3.2 | Mask viewer: a "Show mask" choice in the panel that colours the viewport by any mask | S — done 2026-10-26 (T28; viewport checked by Mike 2026-10-26) |
| 3.3 | Terraces / strata control (count, strength, tilt) on Mesa, Canyon, Badlands, Coastal Cliffs and Mountains (T10) | M — done 2026-10-27 (T10 PASS, 20/20) |
| 3.4 | Water level: on/off water plane at a set height for any landscape (lakes, sea, rivers) with one plain water material; full water shaders come in M5 (T27) | S–M — done 2026-10-27 (T27 PASS, 21/21; lg_depth mask added) |
| 3.5 | Tests, then the gate: checker, rollback zip, Mike sign-off | M — done 2026-10-28 (checker: 1 must-fix, fixed; Mike signed off) |

**M4 steps (approved 2026-10-28, D87; checkpoint after each)**
| Step | What | Size |
|---|---|---|
| 4.1 | Bake to Mesh: a plain editable mesh keeping the masks; water its own object; settings kept on the mesh and saved as a preset; Restore Landscape rebuilds it (T29) | S–M — done 2026-10-28 |
| 4.2 | T11 erosion lowers steep slopes, T12 1 km at High in 60 s or less | S — done 2026-10-28 (T12 17.3 s) |
| 4.3 | Gate: checker, rollback zip, Mike sign-off | S — done 2026-10-28 (D90) |

**M5 steps (approved 2026-10-28, D91; split 2026-11-02, D165: M5 is the cave creator, the landscape side moved to M6; reordered 2026-11-02, D167: after 5.2c the order is 5.4, 5.4b, 5.3, 5.2b, then the 5.5 gate; checkpoint after each)**
| Step | What | Size |
|---|---|---|
| 5.1 | Volume patch core (settles D9): only a box around each feature goes through the SDF stage; the grid cells under it are cut out and the patch is stitched back watertight. Coarse voxels at Preview, fine at High; a voxel budget falls back to coarser voxels with a warning (E5). Masks carried onto the patch | L — done 2026-10-28 (T30 PASS, 25/25; D92) |
| 5.2 | Cave object (D93): a standalone cave you place like the butte. A noisy rock hull outside, the cave inside; Entrance Width, Height, Depth, Wiggle; shows its hull until carved. Built from the 5.1 SDF pieces (T14 reworked for it) | L — done 2026-10-28 (Mike: "Yes, move on"; D96–D102, T14 PASS, 26/26) |
| 5.2c | Cave detail reset (D105): shell density per Detail Level (about 150k / 4M / 16M faces), rocks and scree as swappable instances (not cut into the shell), wall detail rebuilt from interior photo references. Parts 1 (density) and 2 (rock library) done, D108; walls by rock type done (Lava D146–D157, Limestone D158–D163, Jointed D164); tube coordinates and UVs (D148–D150, T31). Wall-foot ledges and fine bed layering moved to M7 materials (D157, D163). Last: Jointed polish (pillow-like masses, a few zipper bits) | M–L — nearly done |
| 5.4 | Stalactites and stalagmites inside the cave object as swappable instances (D105), sharp tips (D11), ceilings and floors only (T15). A library like the rocks, so the pieces can be made into Kits (Mike). Only what the rock type really grows (D168): Limestone the full set, Lava small lava drips and drip mounds (High and Ultra only, D169), Jointed none | M � done 2026-11-04 (D168-D174, T15 PASS; lava drip patches parked) |
| 5.4b | Next. Cave detail pass 3: floor detail (puddle hollows, flat breakdown slabs, sediment patches) (Mike, D103) | M |
| 5.3 | Front opening and cutter (reworked, D167). 5.3a mouth done 2026-11-08 (D196): a hollow rock body cut open in the SDF stage with a stepped lip; the cutter (5.3b) is built last before the 5.5 gate (D189). The cave object gets a real opening: the shell is cut at the front and the cut edge welds shut into a natural rock lip, so the mouth is open, not a closed hull. A much simpler cutter mesh is made from the shell (the shell itself gets very dense) and used with a Boolean modifier on any mesh, Kits included. Pick a cave in a landscape's panel and it's carved in watertight with masks (the 5.1 cut) | M–L |
| 5.2b | Cave path you draw (D96, Mike): the cave can follow an editable curve. Drag its points to shape the passage, add strands to branch it; every strand keeps the cave's size, drop and chamber settings. Built-in Blender handles, so no gizmo needed for the path. Plan drafted 2026-11-02 (sub-steps: path curve, strands, single-path fixes and tests T32/T33; L, not M) | L |
| 5.5 | Tests, then the gate for the cave creator: checker, rollback zip, Mike sign-off | S–M |

**M6 steps (from the old 5.5–5.9, D165; checkpoint after each)**
| Step | What | Size |
|---|---|---|
| 6.1 | Cave landscape type (shown in the gallery, D31): styles Wide Walk-in, Rock Shelter, Sea Cave, Lava Tube (RESEARCH-caves.md), each a landscape shaped for its cave with the cave object carved in | L |
| 6.2 | Cliff features: Side Cliffs, Overhangs, Arches, with the same cut | M–L |
| 6.3 | Bake and Restore with caves; the cave as its own mesh for Unreal (D89) | M |
| 6.3b | Heightmap and mask export (D198): the baked landscape writes a 16-bit PNG or EXR heightmap at Unreal sizes (1009 / 2017 / 4033) or Unity RAW, plus the masks as splat images, plus the recipe JSON (the PLAN-unreal data package); caves stay their own mesh (D89). The package layout is written once so the three.js version writes the same files | S |
| 6.4 | Drag handles for everything (gizmos, D94, D95): every landscape type's Width and Depth (Python GizmoGroup; the grabbed edge moves, the opposite edge stays put, Mike 2026-10-23), Height and the per-type shape controls where a handle reads naturally (crater size, butte footprint), and the cave's Entrance Width, Entrance Height, Depth and Chamber Size. The last build step before M7 materials (Mike) | M–L |
| 6.4b | Carve strokes (D198): draw a curve to cut a ridge, valley or dry river channel into any landscape (same curve pattern as Drape Lines and the 5.2b cave path); no river water here (that waits for the M7 water shaders) | M |
| 6.5 | Tests, then the gate: checker, rollback zip, Mike sign-off | M |
**Build**
| # | Milestone | Definition of done | Status |
|---|-----------|--------------------|--------|
| M1 | Scale-correct core | The Landscape sidebar tab is in place, and Add Landscape creates a live GN landscape at the 3D cursor. Size X/Y, Fit to selection, meters-per-vertex detail, Preview/Final work. 3 types (Rolling Hills, Mountains, Sand Dunes). Shapes match at 10 m, 100 m and 1 km (T1) | Done — gate passed, Mike signed off 2026-10-22 |
| M2 | All types + simple controls | All 13 surface types (D30, D37) plus the main controls, the erosion engine (moved into M2 by the realism push, D53/D54; Erosion Amount slider D63) and Randomize. Every control has a plain tooltip. Recipes load from the JSON type file. Realism check: each type's slope spread, relief ratio, height distribution and roughness match measured real elevation data for its reference place (T6 30 m, T6b 1 m, T6m Moon; D52) | PASSED 2026-10-26 (D73) |
| M3 | Terraces, masks, water level | Terraces/strata control on the rock types (Mesa, Canyon, Badlands, Cliffs, Mountains). Height, slope, curvature, flow, wear and deposits stored as named attributes and viewable in the viewport. A water level with a plain material (D74) | PASSED 2026-10-28 (D86) |
| M4 | Erosion finish + bake | Small milestone (Mike, D74): erosion itself shipped in M2 (D53/D54). Bake the landscape to a plain editable mesh that keeps its masks (warns the sliders stop); T11 (erosion lowers steep slopes) and T12 (1 km at High in 60 s or less) | PASSED 2026-10-28 (D90) |
| M5 | Cave creator | The standalone cave object: shape, rock types with references-checked wall detail, UVs, a drawn and branching path, carved into landscapes and usable as a cutter on any mesh, stalactites and stalagmites, floor detail (5.1–5.5) | In progress (5.1, 5.2, 5.2c, 5.4 done; next 5.4b, then 5.3, 5.2b, D167) |
| M6 | Cave landscapes, cliffs, bake, handles | The Cave landscape type and its styles, cliff features (side cliffs, overhangs, arches), bake and restore with caves (the cave as its own mesh for Unreal), drag handles for every type and the cave (6.1–6.5; split from M5, D165) | Not started |
| M7 | Auto-material | Rock/ground/sand/snow material driven by masks, box-mapped, works in Cycles and Eevee; full water shaders (lake, sea, river) on the M3 water level: surface ripples and wind as a bump/normal pattern, shore foam, small shallow-water ripples and shallow-to-deep colour driven by the lg_depth mask (Mike, 2026-10-27). Material controls that remap the masks so artists dial in where each layer goes, like the Shape controls (Mike, 2026-10-26): e.g. Snow Line and Snow on Slopes, Rock Angle, Grass Amount, Wetness in channels, Sediment in deposits; each with a blend softness. Masks stay raw 0–1 data; the controls live in the material | Not started |
| M7b | Multi-tile landscapes | One landscape built from a grid of tiles (1x2, 2x2, 3x3), each with its own type, preset, controls and seed; soft noisy seams; erosion once over the whole landscape so it reads as one place (two volcanoes with flows between them, mountains beside a plain). After the single tile looks right (Mike, 2026-11-09, D203). Tickets LG-071 to LG-074 | Not started |
| M8 | Errors & edge cases | Bad input, tiny/huge sizes, too many vertices, missing JSON, undo, save/reopen, old files all handled and tested. Also (D198): heightmap import as a base or stamp, which also reads real-world elevation tiles (Copernicus .tif, the reader the realism tests use; D82 un-parked), and a headless batch script that builds a preset to a mesh plus maps (S each) | Not started |
| Final | Final check + Alpha | Full test run, checker review of whole build vs design doc, prototype vs real add-on walkthrough. Packaged as a Blender extension zip | Not started |

**After v1 (parking list):** stamps and curves, tiling and heightmap export, scattering.

**Project 2 (separate build, after Project 1 Gold):** rewrite the whole tool in three.js for Cargo, reading the same type JSON (D7).

**Demo path (Mike, 2026-11-08, D199):** finish the cave and landscape geometry, then the M7 material spike on Mountains until it looks good, then a **three.js spike** (throwaway test, like P2) on the same Mountains as the material spike (Mike, D200): Mountains run end to end in WebGPU (shape, erosion, the material-spike look), plus one small cave check, measured for look and speed against the Blender Mountains, to find early which Blender features need a web-friendly design (caves use OpenVDB SDF grids, which have no browser match; erosion is the other port risk, RESEARCH-engines.md). The spike is planned in detail after the material spike, and Orbit's stack is checked before it. Result: a full Blender demo plus a workable three.js demo; the build continues from there.

**Project 3 (separate build, after Project 2):** an Unreal 5.8 plugin that rebuilds the same recipe natively at 4K–16K, with World Partition landing, paint layers from the masks, water bodies, PCG and agents. Plan: [PLAN-unreal.md](PLAN-unreal.md) (proposed 2026-10-27, D78).

## Gate log
| Milestone | Tests | Checker | Mike sign-off | Rollback point | Docs updated | Date |
|-----------|-------|---------|---------------|----------------|--------------|------|
| M1 | 6/6 PASS (T1–T4, T18, T19) | PASS, 0 must-fix, 7 notes → PARKING | Signed off 2026-10-22 | snapshots/kitbash_landscape_generator-M1-2026-10-22.zip | Yes | 2026-10-22 |

## Kickoff history
2026-10-22: Kickoff. Read the A.N.T. Landscape source; scale bug traced to noise sampled in world units with a fixed height and clamp. Market research done (RESEARCH.md). Mike picked research features 1–5 for v1. DESIGN.md and milestone plan drafted; awaiting approval. 2026-10-22: P2 cave spike PASSED (SPIKE_P2_CAVES.md, D9). P5 type sheet APPROVED. P3 prototype v6 published with Add button at top and cave layouts; awaiting approval, then M1 starts.

## Outside testing (Beta)
- [ ] Installation guide
- [ ] How-to guide
- [ ] Onboarding guide
- [ ] Bug report channel: <where>
- [ ] Reports triaged before next stage
