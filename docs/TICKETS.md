# Ticket board

Follow [PLAN.md](PLAN.md) for current order and [STATUS.md](STATUS.md) for the next session. Caves are separate from the landscape Alpha. The single-tile LG-083 prototype follows LG-091. LG-071 through LG-074 follow LG-083. Prototype the tile join in LG-102 after LG-097 and LG-098, before resuming LG-093. Complete M7b, LG-105 and LG-103 in that order before the artist trial (D220).

## Active work

| ID | Title | Status | Priority | Lane |
|---|---|---|---|---|
| [LG-097](tickets/LG-097-erosion-picker.md) | Erosion after type selection | done | P1 | main |
| [LG-098](tickets/LG-098-mountain-fins.md) | Inspect thin Mountains walls | done | P1 | main |
| [LG-099](tickets/LG-099-test-timing.md) | Show headless test progress and timing | done | P2 | main |
| [LG-100](tickets/LG-100-test-modes.md) | Separate landscape and cave runs | done | P1 | main |
| [LG-101](tickets/LG-101-test-costs.md) | Profile T1, T50 and T22 | done | P2 | main |
| [LG-102](tickets/LG-102-tile-prototype.md) | Architecture review and two-tile prototype | done | P1 | main |
| [LG-103](tickets/LG-103-local-edits.md) | Basic local edits for Kit placement | todo | P1 | main |
| [LG-104](tickets/LG-104-erosion-identity.md) | Keep pending erosion tied to the correct object | todo | P1 | main |
| [LG-105](tickets/LG-105-geological-refinement.md) | Geological refinement across all landscape types | todo | P1 | main |

## Historical planning notes
Every ticket in plan order (D201). Rules and template: [tickets/README.md](tickets/README.md). Phases follow the demo path
(D199, D200): A cave fixes, B M5 finish, C material spike (week of 2026-11-23), D three.js spike, E M6, F rest of M7, F2 multi-tile (M7b),
G M8, H Final. Phase E (M6) may move before C or D; Mike decides.
**Caves are a separate track (Mike, 2026-11-25):** cave tickets (phases A, B, E, plus LG-031, LG-032, LG-040) no longer block the landscape Alpha (LG-048) or the three.js move (LG-049).

**Can run now in parallel with main-lane LG-001:** LG-022 package spec (research), LG-018 cave realism refs (research),
LG-043 checker-note fixes and LG-044 realism output folder (side, Blender for tests only, so not while main is testing).
LG-007 preset save location (side) also fits. LG-051 CODING.md (research) also fits. **Blocked on Mike:** none.

### Earlier cave review order (Mike's review 2026-11-09, prioritized same day)

Quality first, then speed (D196). Main lane runs top to bottom; the parallel items can run beside it.

1. **Quick fixes that look like errors:** LG-057 lip minimum 0.3 + pinches, LG-058 no puddles at the lip, LG-062 puddles on every rock, LG-063 + LG-066 flooded water (holes, and water outside the cave; same code, one pass), LG-004 floor apron
2. **Look pushes:** LG-065 Limestone Wall Shape stronger and LG-069 Lava Roughness (same kind of remap, one pass), LG-067 lava lip roughness, LG-053 lip roughness into the floor
3. **Confirm, then fix:** LG-059 outside lumps, LG-060 High wall facets (Mike confirms what was circled), LG-002 limestone hollow recheck
4. **Rethinks (options first, Mike picks):** LG-064 Jointed full re-evaluation, LG-061 rubble scatter, LG-068 lip reach (feasibility)
5. **Cost and speed:** LG-054 separate Detail Levels, LG-056 Ultra at render time, LG-052 baseline audit, then LG-016 speed pass
6. Then the rest of phase B as listed below (LG-005, LG-008, LG-009 ...)

**Parallel now (no clash with step 1):** options notes for LG-061 (rockfall references, research lane) and LG-064 (needs Blender renders, so after step 1's tests), LG-055 face-count readout (side lane), LG-051 CODING.md, LG-022 package spec.

| ID | Title | Phase | Milestone | Status | Size | Pri | Lane | Blender | Files | Depends on |
|---|---|---|---|---|---|---|---|---|---|---|
| [LG-001](tickets/LG-001-jointed-lip-folds.md) | Jointed lip folds into pale patches | A Cave fixes | M5 5.3a | folded into LG-064 | S-M | P1 | main | yes | features.py | - |
| [LG-002](tickets/LG-002-limestone-lip.md) | Limestone lip too lumpy, hollow at front-left foot | A Cave fixes | M5 5.3a | ready | S | P1 | main | yes | features.py | - |
| [LG-003](tickets/LG-003-floating-piles.md) | Floating piles in cave renders | A Cave fixes | M5 | todo | S | P1 | main | yes | features.py; rocks.py | - |
| [LG-004](tickets/LG-004-floor-apron.md) | Trim floor apron in front of the mouth | A Cave fixes | M5 5.5 | done | S | P2 | main | yes | features.py | - |
| [LG-005](tickets/LG-005-stalactites-through-ledge.md) | Stalactites hang through rock ledges | A Cave fixes | M5 5.5 | ready | S-M | P2 | main | yes | formations.py; features.py | - |
| [LG-006](tickets/LG-006-jointed-shards.md) | Jointed shards under the passage join (outside) | A Cave fixes | M5 5.5 | folded into LG-064 | S | P3 | main | yes | features.py | - |
| [LG-007](tickets/LG-007-preset-save-location.md) | Preset save location | A Cave fixes | M5 | done | S | P2 | side | tests only | presets.py; __init__.py; caves.py; run_tests.py | - |
| [LG-008](tickets/LG-008-floor-detail.md) | 5.4b Cave floor detail | B M5 finish | M5 5.4b | todo | M | P2 | main | yes | features.py; rocks.py | LG-001, LG-002, LG-004 |
| [LG-009](tickets/LG-009-cutter-and-carve.md) | 5.3b Cutter mesh and carve into landscapes | B M5 finish | M5 5.3b | todo | M-L | P2 | main | yes | features.py; caves.py; run_tests.py | LG-008 |
| [LG-010](tickets/LG-010-rocks-dress-entrance.md) | Rocks dress the cave entrance | B M5 finish | M5 5.3 | todo | M | P3 | main | yes | features.py; rocks.py | LG-009 |
| [LG-011](tickets/LG-011-path-curve.md) | 5.2b Cave path you draw: path curve | B M5 finish | M5 5.2b | todo | M | P2 | main | yes | features.py; caves.py | LG-009 |
| [LG-012](tickets/LG-012-path-strands.md) | 5.2b Cave path: strands and branching | B M5 finish | M5 5.2b | todo | M | P2 | main | yes | features.py; caves.py | LG-011 |
| [LG-013](tickets/LG-013-path-tests.md) | 5.2b Cave path: single-path fixes and tests | B M5 finish | M5 5.2b | todo | S-M | P2 | main | yes | run_tests.py; features.py | LG-012 |
| [LG-014](tickets/LG-014-cave-outside-surface.md) | Cave outside surface | B M5 finish | M5 / M7 | todo | S | P3 | main | yes | features.py | LG-009 |
| [LG-015](tickets/LG-015-drapes-tuning.md) | Drapes tuning | B M5 finish | M5 | todo | M | P3 | main | yes | formations.py; features.py | LG-013 |
| [LG-016](tickets/LG-016-cave-speed-pass.md) | Cave speed pass | B M5 finish | M5 | todo | M | P2 | main | yes | features.py | LG-001, LG-002, LG-003, LG-004, LG-005, LG-008, LG-009, LG-013, LG-052 |
| [LG-017](tickets/LG-017-m5-gate.md) | 5.5 Cave creator gate | B M5 finish | M5 5.5 | todo | S-M | P1 | main | yes | run_tests.py; PROJECT.md | LG-005, LG-006, LG-010, LG-014, LG-015, LG-016, LG-052 |
| [LG-051](tickets/LG-051-coding-standards.md) | CODING.md: written coding standards | B M5 finish | M5 | done | S | P2 | research | no | CODING.md | - |
| [LG-052](tickets/LG-052-baseline-audit.md) | Baseline code audit (ponytail-audit) | B M5 finish | M5 | todo | M | P1 | research | no | reviews/ | LG-051 |
| [LG-018](tickets/LG-018-cave-realism-refs.md) | Cave realism reference research | B M5 finish | M6 prep | done | S | P3 | research | no | RESEARCH-caves.md | - |
| [LG-019](tickets/LG-019-cave-landscape-type.md) | 6.1 Cave landscape type | E M6 | M6 6.1 | todo | L | P2 | main | yes | features.py; types.json; __init__.py | LG-017, LG-018 |
| [LG-020](tickets/LG-020-cliff-features.md) | 6.2 Cliff features | E M6 | M6 6.2 | todo | M-L | P2 | main | yes | features.py | LG-019 |
| [LG-021](tickets/LG-021-bake-with-caves.md) | 6.3 Bake and Restore with caves | E M6 | M6 6.3 | todo | M | P2 | main | yes | __init__.py; run_tests.py | LG-019 |
| [LG-022](tickets/LG-022-package-spec.md) | Export package spec (PACKAGE.md) | E M6 | M6 6.3b | done | S | P2 | research | no | PACKAGE.md | - |
| [LG-023](tickets/LG-023-heightmap-export.md) | 6.3b Heightmap and mask export | E M6 | M6 6.3b | done | S | P2 | side | tests only | export.py; __init__.py; run_tests.py | LG-021, LG-022 |
| [LG-024](tickets/LG-024-drag-handles.md) | 6.4 Drag handles for everything | E M6 | M6 6.4 | todo | M | P2 | side | tests only | gizmos.py; __init__.py | LG-019 |
| [LG-025](tickets/LG-025-carve-strokes.md) | 6.4b Carve strokes | E M6 | M6 6.4b | todo | M | P2 | main | yes | features.py; __init__.py; run_tests.py | LG-019 |
| [LG-070](tickets/LG-070-base-thickness.md) | Base thickness (solid sides) | E M6 | M6 6.4c | done | S | P2 | side | yes | nodes.py; __init__.py; presets.py; run_tests.py | - |
| [LG-085](tickets/LG-085-landscape-face-counts.md) | Face counts per Detail Level for landscapes | E M6 | M6 | done | S | P2 | side | tests only | __init__.py; run_tests.py | - |
| [LG-026](tickets/LG-026-m6-gate.md) | 6.5 M6 gate | E M6 | M6 6.5 | todo | M | P1 | main | yes | run_tests.py | LG-020, LG-023, LG-024, LG-025 |
| [LG-027](tickets/LG-027-m7-mountains-layers.md) | M7 spike: Mountains material layers | C Material spike | M7 | todo | L | P1 | main | yes | materials.py; __init__.py | - |
| [LG-028](tickets/LG-028-m7-material-controls.md) | M7 spike: material controls | C Material spike | M7 | todo | M | P1 | main | yes | materials.py; __init__.py | LG-027 |
| [LG-029](tickets/LG-029-fog-atmosphere.md) | M7 spike: fog and atmosphere | C Material spike | M7 | todo | M | P1 | main | yes | atmosphere.py; __init__.py | LG-027 |
| [LG-030](tickets/LG-030-water-shaders.md) | M7 water shaders and water types | F M7 rest | M7 | todo | M-L | P2 | side | yes | materials.py | LG-027 |
| [LG-031](tickets/LG-031-cave-rock-materials.md) | M7 cave rock materials | F M7 rest | M7 | todo | L | P2 | main | yes | materials.py | LG-027, LG-017 |
| [LG-032](tickets/LG-032-rock-uvs-texel.md) | Rock UVs and texel density | F M7 rest | M7 | todo | M | P3 | side | yes | rocks.py | LG-031 |
| [LG-033](tickets/LG-033-climate-switch.md) | Climate switch | F M7 rest | M7 | todo | M | P2 | main | yes | materials.py; __init__.py | LG-028, LG-029, LG-030 |
| [LG-034](tickets/LG-034-8k-texture-test.md) | 8K texture test | F M7 rest | M7 | todo | S | P3 | research | yes | - | LG-028 |
| [LG-035](tickets/LG-035-m7-gate.md) | M7 gate | F M7 rest | M7 | todo | M | P1 | main | yes | run_tests.py | LG-033 |
| [LG-036](tickets/LG-036-orbit-check.md) | Check Orbit's stack | D three.js spike | Project 2 prep | ready | S | P2 | research | no | RESEARCH-engines.md | - |
| [LG-037](tickets/LG-037-threejs-spike-plan.md) | three.js spike plan | D three.js spike | Project 2 spike | todo | S | P1 | main | no | PLAN-threejs-spike.md | LG-028, LG-036 |
| [LG-038](tickets/LG-038-threejs-mountains-shape.md) | three.js spike: Mountains shape and erosion | D three.js spike | Project 2 spike | todo | M-L | P1 | side | no | landscape-spike-threejs | LG-037 |
| [LG-039](tickets/LG-039-threejs-mountains-look.md) | three.js spike: Mountains materials, side by side | D three.js spike | Project 2 spike | todo | M | P1 | side | no | landscape-spike-threejs | LG-038 |
| [LG-040](tickets/LG-040-threejs-cave-check.md) | three.js spike: small cave check | D three.js spike | Project 2 spike | todo | M | P2 | side | no | landscape-spike-threejs | LG-037 |
| [LG-041](tickets/LG-041-heightmap-import.md) | Heightmap and real-elevation import | G M8 | M8 | todo | S-M | P2 | side | tests only | heightmap_import.py; __init__.py; run_tests.py | LG-022 |
| [LG-042](tickets/LG-042-batch-script.md) | Headless batch build script | G M8 | M8 | todo | S | P3 | side | tests only | batch_build.py | LG-023 |
| [LG-043](tickets/LG-043-checker-notes.md) | Checker-note fixes | G M8 | M8 | done | S | P3 | side | tests only | __init__.py; run_tests.py | - |
| [LG-044](tickets/LG-044-realism-output-folder.md) | Realism reports to an output folder | G M8 | M8 | done | S | P3 | side | tests only | realism.py; lidar_check.py | - |
| [LG-045](tickets/LG-045-m8-edge-cases.md) | M8 edge cases and gate | G M8 | M8 | todo | M | P2 | main | yes | __init__.py; run_tests.py | LG-041, LG-042, LG-043 |
| [LG-046](tickets/LG-046-shipped-presets.md) | Shipped KitBash presets | H Final | Final | todo | S-M | P2 | main | yes | presets | LG-035 |
| [LG-047](tickets/LG-047-thumbnails.md) | Re-render gallery thumbnails | H Final | Final | todo | S | P3 | side | yes | thumbs | LG-035 |
| [LG-048](tickets/LG-048-final-alpha.md) | Final check and Alpha package | H Final | Final | todo | M | P1 | main | yes | PROJECT.md | LG-045, LG-046, LG-047 |
| [LG-049](tickets/LG-049-project2-plan.md) | Project 2 plan | H Final | Project 2 | todo | M | P2 | main | no | PLAN-threejs.md | LG-039, LG-048 |
| [LG-050](tickets/LG-050-blender-writeup.md) | Blender milestone write-up | H Final | Final | todo | S-M | P3 | research | no | - | LG-048 |

## From Mike's review 2026-11-09 (prioritize when the review is done)

| ID | Title | Phase | Milestone | Status | Size | Pri | Lane | Blender | Files | Depends on |
|---|---|---|---|---|---|---|---|---|---|---|
| [LG-053](tickets/LG-053-lip-roughness-into-floor.md) | Carry the lip roughness into the cave floor | A Cave fixes | M5 | done | M | P2 | main | yes | features.py | - |
| [LG-054](tickets/LG-054-separate-detail-levels.md) | Separate Detail Levels for shell, rubble and formations | A Cave fixes | M5 | todo | M | P1 | main | yes | features.py; caves.py; rocks.py; formations.py; run_tests.py | - |
| [LG-055](tickets/LG-055-face-count-readout.md) | Show face counts per Detail Level before switching | A Cave fixes | M5 | done | S | P2 | side | tests only | caves.py | - |
| [LG-056](tickets/LG-056-ultra-at-render-time.md) | Ultra at render time (and camera-based detail) | A Cave fixes | M5 | todo | M-L | P2 | main | yes | features.py; caves.py | - |
| [LG-057](tickets/LG-057-lip-minimum.md) | Lip minimum 0.3, range to 0.5, and fix pinches | A Cave fixes | M5 | done | S-M | P1 | main | yes | features.py; caves.py; run_tests.py | - |
| [LG-058](tickets/LG-058-no-puddles-at-lip.md) | No puddles at the lip | A Cave fixes | M5 | done | S | P1 | main | yes | features.py | - |
| [LG-059](tickets/LG-059-outside-hull-lumps.md) | Lumps and dimples on the outside of the cave | A Cave fixes | M5 | todo | S | P2 | main | yes | features.py | - |
| [LG-060](tickets/LG-060-high-wall-facets.md) | Faceted patches on the inside wall at High | A Cave fixes | M5 | todo | S-M | P2 | main | yes | features.py | - |
| [LG-061](tickets/LG-061-rubble-heaps-rethink.md) | Rethink the rubble heaps and rubble scatter | A Cave fixes | M5 | in progress | M-L | P1 | main | yes | features.py; rocks.py | - |
| [LG-062](tickets/LG-062-puddles-on-jointed.md) | Puddles slider greyed out on Jointed | A Cave fixes | M5 | done | S | P1 | main | yes | features.py; caves.py | - |
| [LG-063](tickets/LG-063-flooded-water-holes.md) | Holes in the flooded chamber water next to pieces | A Cave fixes | M5 | done | S-M | P1 | main | yes | features.py; run_tests.py | - |
| [LG-064](tickets/LG-064-jointed-reevaluation.md) | Jointed: full re-evaluation against the earlier version | A Cave fixes | M5 | done | L | P1 | main | yes | features.py | - |
| [LG-065](tickets/LG-065-limestone-wall-shape-stronger.md) | Limestone Wall Shape: make 1.0 much stronger | A Cave fixes | M5 | done | S | P1 | main | yes | features.py | - |
| [LG-066](tickets/LG-066-flooded-water-outside.md) | Flooded chamber water pokes out of the cave | A Cave fixes | M5 | done | S-M | P1 | main | yes | features.py; run_tests.py | - |
| [LG-067](tickets/LG-067-lava-lip-roughness.md) | More roughness on the lava lip | A Cave fixes | M5 | done | S | P2 | main | yes | features.py | - |
| [LG-068](tickets/LG-068-lip-extension.md) | Extend the lip outward (all three rocks) | A Cave fixes | M5 | todo | M | P3 | main | yes | features.py; caves.py; run_tests.py | - |
| [LG-069](tickets/LG-069-lava-roughness-stronger.md) | Lava Roughness: fix 0 and push 1.0 harder | A Cave fixes | M5 | done | S-M | P1 | main | yes | features.py | - |
| [LG-084](tickets/LG-084-blender-53-rubble.md) | Blender 5.3: jointed rubble missing, cave UV evenness under its limit | A Cave fixes | M5 | todo | M | P2 | main | yes | features.py; run_tests.py | - |

## Model realism (D209, from docs/REVIEW-realism-2026-11.md)

Models before materials (D208). Order is the review's, most lift first: masks, erosion retune, bedrock breakup, then meters, hard rock, talus, finer grid, per-type pass. The material spike (LG-028, LG-029) waits for LG-083.

| ID | Title | Phase | Milestone | Status | Size | Pri | Lane | Blender | Files | Depends on |
|---|---|---|---|---|---|---|---|---|---|---|
| [LG-075](tickets/LG-075-masks-vary.md) | Erosion masks that vary (mask fix A) | B2 Model realism | Realism | done | S | P1 | side | tests only | erosion.py; run_tests.py | - |
| [LG-076](tickets/LG-076-erosion-carves.md) | Retune erosion so it carves (Mountains, Glacial, Canyon) | B2 Model realism | Realism | done | S | P1 | main | yes | types.json; realism.py | LG-075 |
| [LG-077](tickets/LG-077-bedrock-breakup.md) | Bedrock breakup stage on the finished mesh | B2 Model realism | Realism | done | M-L | P1 | side | yes | nodes.py; types.json; __init__.py; node_groups.blend; run_tests.py | LG-076 |
| [LG-078](tickets/LG-078-erosion-in-meters.md) | Erosion in meters, the same at Preview and High | B2 Model realism | Realism | done | M | P2 | side | tests only | erosion.py; __init__.py; features.py; nodes.py; node_groups.blend; run_tests.py | LG-076 |
| [LG-079](tickets/LG-079-hard-rock-map.md) | Hard-rock map and bedrock structure for Mountains | B2 Model realism | Realism | done | M | P2 | side | yes | nodes.py; node_groups.blend; types.json; run_tests.py | LG-076, LG-078 |
| [LG-080](tickets/LG-080-talus.md) | Talus as a landform and the lg_talus mask (plus mask fix B) | B2 Model realism | Realism | done | M | P2 | side | yes | erosion.py; nodes.py; node_groups.blend; __init__.py; types.json; run_tests.py | LG-075, LG-078 |
| [LG-081](tickets/LG-081-finer-erosion-grid.md) | Finer erosion grid at High and Ultra | B2 Model realism | Realism | todo | M | P3 | side | tests only | erosion.py; __init__.py; run_tests.py | LG-077, LG-078, LG-079, LG-080 |
| [LG-082](tickets/LG-082-per-type-realism.md) | Per-type realism pass (all 13 types) | B2 Model realism | Realism | split | L | P2 | main | yes | types.json; nodes.py; run_tests.py | LG-093, LG-094, LG-095, LG-096 |
| [LG-086](tickets/LG-086-crest-sharpen.md) | Crest sharpen: sharp summits and knife-edge crests | B2 Model realism | Realism | done | M | P1 | side | yes | nodes.py; types.json; __init__.py; node_groups.blend; run_tests.py | LG-077 |
| [LG-087](tickets/LG-087-one-sharp-mesh.md) | Spike: one sharp mesh instead of Detail Levels | B2 Model realism | Realism | done | M | P1 | research | yes | docs/realism/ (board, scratch only) | - |
| [LG-088](tickets/LG-088-faceted-fields.md) | Spike 2: faceted shape fields | B2 Model realism | Realism | done | M-L | P1 | side | yes | nodes.py; types.json; node_groups.blend; run_tests.py (branch only) | LG-087 |
| [LG-089](tickets/LG-089-blocks-replace-surface.md) | Breakup blocks replace the surface with their plane | B2 Model realism | Realism | done | M | P1 | side | yes | nodes.py; node_groups.blend; run_tests.py | LG-077, LG-088 |
| [LG-090](tickets/LG-090-mountain-valley-walls.md) | Glacial-style valley walls on Mountains | B2 Model realism | Realism | done | L | P2 | side | yes | erosion.py; nodes.py; node_groups.blend; types.json; __init__.py; run_tests.py; PARKING.md | LG-079, LG-080 |
| [LG-092](tickets/LG-092-badlands-rills.md) | Rills on Badlands | B2 Model realism | Realism | done | L | P1 | side | yes | erosion.py; nodes.py; node_groups.blend; types.json; __init__.py; run_tests.py | LG-090 |
| [LG-093](tickets/LG-093-rock-walls.md) | Rock walls: Glacial, Canyon (plus Mesa gullies, Badlands flats) | B2 Model realism | Realism | done | L | P1 | side | yes | types.json; erosion.py; nodes.py; node_groups.blend; __init__.py; run_tests.py | LG-092 |
| [LG-094](tickets/LG-094-sand-cinder-slopes.md) | Sand and cinder slopes: Dunes, Cinder | B2 Model realism | Realism | review | S | P2 | side | yes | types.json; erosion.py; __init__.py; run_tests.py; test_erosion_picker.py | LG-080 |
| [LG-095](tickets/LG-095-volcanoes.md) | Volcanoes: Volcano erosion, Caldera rim, Volcanic cones | B2 Model realism | Realism | todo | M | P2 | side | yes | types.json; nodes.py; node_groups.blend; erosion.py; __init__.py; run_tests.py | LG-094 |
| [LG-096](tickets/LG-096-gentle-types.md) | Gentle types: Hills, Riverbed, Seabed, Crater, Cliffs headland | B2 Model realism | Realism | todo | M | P2 | side | yes | types.json; nodes.py; node_groups.blend; __init__.py; run_tests.py | - |
| [LG-091](tickets/LG-091-one-level-decimate.md) | One detail level and a decimation pass | B2 Model realism | Realism | todo | L | P1 | main | yes | __init__.py; nodes.py; node_groups.blend; export.py; run_tests.py | LG-090, LG-092, LG-082 |
| [LG-071](tickets/LG-071-tiles-design.md) | Multi-tile landscapes: drag-to-expand and blending design | F2 Multi-tile | M7b | todo | S | P2 | main | no | PLAN-tiles.md | LG-091, LG-083, LG-102 |
| [LG-072](tickets/LG-072-tiles-build.md) | Multi-tile landscapes: drag-to-expand and seams | F2 Multi-tile | M7b | todo | L | P2 | main | yes | nodes.py; __init__.py; types.json; run_tests.py | LG-071 |
| [LG-073](tickets/LG-073-tiles-erosion.md) | Multi-tile landscapes: erosion across tiles | F2 Multi-tile | M7b | todo | M | P2 | main | yes | erosion.py; nodes.py; run_tests.py | LG-072 |
| [LG-074](tickets/LG-074-m7b-gate.md) | M7b multi-tile gate before artist trial | F2 Multi-tile | M7b | todo | S-M | P1 | main | yes | run_tests.py | LG-073 |
| [LG-083](tickets/LG-083-materials-return.md) | Back to materials: re-shoot checkpoint 1, rework checkpoint 2 | B2 Model realism | Realism | todo | S-M | P1 | main | yes | render_m7.py; fable-M7-spike.md | LG-075, LG-076, LG-077, LG-091 |

## Code reviews (D202)

When they run (every one is a Done-when line on its ticket, so a ticket or gate can't close without it):
- **Every side-lane ticket:** `mattpocock-skills:code-review` against the ticket file (spec) and docs/CODING.md (standards), before merge.
- **Every milestone gate (LG-017, 026, 035, 045, 048):** `ponytail:ponytail-review` on the milestone's diff.
- **Whole repo:** `ponytail:ponytail-audit` at LG-052 (before the cave speed pass) and again at Final (LG-048).
- Findings: fix now, make a ticket, or mark won't-fix with a reason. Reports go in docs/reviews/.
- At every session start, check this log against tickets marked done; a done ticket with a missing review is reopened.

| Date | Ticket | Skill | Scope | Findings | Tickets made | Report |
|---|---|---|---|---|---|---|
| 2026-11-09 | LG-070 | mattpocock-skills:code-review | main...a210071 (standards + spec) | Standards: no library rebuild/tests yet, Log lines without refs, presets.py missing from Files, wrong lane, missing why-comments, Base Depth hard max. Spec: T34 relied on point order, no bake/water check, border selection, side points copy masks | None: all fixed in a5273aa before merge; tests then found the bottom not flat (fixed 1db679d) | in chat (reports not saved) |
| 2026-11-10 | LG-055, LG-007 | mattpocock-skills:code-review (Sonnet subagents) | 2796290..31b7303 | Spec: old global presets hidden once a folder is picked; presets past 5 unreachable; unstamped presets sorted arbitrarily; tests skip the dialog and Ultra; Files lists out of date (features.py). Standards: no hard violations; _write never made the folder (traceback); basis.data unguarded; T36 could TypeError; smells: face_estimates repeats the node tree's step math, cave save reaches into presets._write | Fixed in the next commit: presets copied into a newly picked folder, deterministic sort, folder created, OSError reported, basis guard, T36 guard. Open for Mike: the 5-preset cap hides older presets (LG-007 log) | in chat |
| 2026-11-11 | LG-043 | mattpocock-skills:code-review (Sonnet, both axes) | 8d5c659 | Old files lost the lg_index fallback (panels went dead); zero-scale landscape would raise in Fit; scale half of the fit fix untested; timer guard untested; list highlight can still drift after a removal | Fixed: index fallback kept for old files, zero-scale reported, T38 now covers a 2x-scaled turned landscape. Left: timer guard has no test (needs unregister/register mid-suite), list highlight drift is cosmetic | in chat |
| 2026-11-11 | LG-023 | mattpocock-skills:code-review (Sonnet, both axes) | 2a7220a | Grid count could split on float noise; missing points (Mesa Floor off) would read as 0; recipe.json not in PACKAGE.md's shape; Unity sizes missing; Unity RAW row order flipped; float64 memory at 4033; only corners tested; unused param, broad default=str | Fixed: relative grid count, NaN holes, recipe schema (tile controls nested, water/base/material/caves), 1025/2049/4097 added, RAW row 0 = -Y, float32, every pixel tested, base check against the real bottom. Left: Unity RAW order unverified in Unity itself; Mesa Floor-off and 4033 not in the test | in chat |
| 2026-11-11 | LG-061 cp1-2 | mattpocock-skills:code-review (Sonnet, both axes) | main...lg-061-rubble | All of cp1-2 present. Dead h_in_foot; h_layer long with magic numbers; one floor sample per stack anchor (a big rock on uneven floor can perch); T35 checks under the middle only, Preview vs High x,y only, no Ultra; Tilt wired in (unasked); Proxy sockets only for Rubble | Fixed: h_in_foot removed. Carried to cp3/cp4: multi-sample floor under big rocks, T35 edge and Ultra checks, Scree proxies, h_layer tidy | in chat |
| 2026-11-12 | LG-075 | mattpocock-skills:code-review | main...af2ee60 (standards + spec) | Spec: lift measured on the padded grid left a deposit band at the visible edges; Done-when edited without Mike's OK; High and styles unchecked; Mesa apron still counts as deposit. Standards: board row not updated with the ticket, two-line comment, T9 band check summed two shares instead of a union, test message without a want | Padding, T9, comments, board row fixed in 45f07ca; High and every style measured; Done-when change approved by Mike; apron leak left for LG-080 | in chat (reports not saved) |
| 2026-11-12 | LG-064 | mattpocock-skills:code-review | main...ccbcb20 (standards + spec) | Spec: passage placed by raw Y (drifts on bent caves); empty-passage case unguarded; default Jointed cave changed without board or test; T37 skips specks, one cave, Preview only, samples by vertex order; pieces cut no longer lined up with the mouth cut on short caves. Standards: stale comments, duplicated jointed compare, data type set after linking (harmless, existing pattern), long comments | Comments, compare, T37 (every foot point; default, bent, High) fixed in e706155 and the follow-up; path-length placement tried and reverted (hung over the drop / emptied the front), Y kept with a shortcut comment; board c189 for the default and bent caves; specks under 48 m2 and the empty-passage case left for Mike | in chat (reports not saved) |
| 2026-11-13 | LG-085 | mattpocock-skills:code-review (Sonnet subagents) | main...15bebbe (standards + spec) | Standards: two-line docstring, two number formats vs the cave readout, comment citation, no Ultra note. Spec: Ultra not built, non-square and caves untested, Mesa floor-off and caves could miscount | Measured: Mesa exact, 300x150 exact, cave cut 0.2-0.4% off (within 2%); T41 widened to non-square and a cave; docstring, citation and Ultra note fixed; two decimals under 1M kept on purpose | in chat (reports not saved) |
| 2026-11-15 | LG-077 cp1 | mattpocock-skills:code-review (Sonnet subagents) | main...3a742e7 (standards + spec) | Standards: T43 read the grid by point order; multi-line comments without citations; Log lines without commits; smells: _build keeps growing (bk_ locals), recipe == 1 magic number. Spec: Done when says 34-46 deg, code 40-52 (logged reason); rock patches only scale the mask; Preview 9 m drop-out untested; beds skip the fold limiter; over 60 deg further from real; re-evaluation +37% | Fixed: T43 binned by position, comments one line with cites, Log refs. Carried to checkpoint 2: beds fold limiter, Preview test, patches. For Mike: Done-when wording, over-60 and cost | in chat (reports not saved) |
| 2026-11-15 | LG-078 | mattpocock-skills:code-review (Sonnet subagents) | main...0798973 (standards + spec) | Standards: board row and Files lists stale, Log line without commit, two-line comments, T42 read by point order; smells: scale always 1.0, cryptic sq/ln. Spec: keep_detail 3-cell cut not scaled; scaling untested off 512; seam only probed on Mountains; cave n-gons left untriangulated; T42 weak by construction | Fixed in dfdbb64: keep_detail, grid-true scale (the 128 quick pass), T42 by position, comments, board; probing other types found a Glacial seam fault (main too), fixed by triangulating only ground n-gons clear of the cave (0 of 80). Left for LG-081: scaling off 512. Cave and rim n-gons untriangulated, shading unchecked | in chat (reports not saved) |
| 2026-11-16 | LG-086 cp1 | mattpocock-skills:code-review (Sonnet subagents) | main...de7ddd8 (standards + spec) | Standards: multi-line and uncited comments; Log lines without commits; no review row; 12 MB scratch committed; smells: repeated erosion-map read, magic numbers, cryptic cr_ names. Spec: teeth up 12 -> 30, crest sharpness down 528 -> 497, highest peak blunt, T44 counts no teeth, 3% relief squeeze, stale comment, ticket text contradicts the build | Fixed: comments, commit map, Agent brief, row; squash merge leaves the scratch out. Carried to cp2: teeth, crest sharpness, T44 teeth count, squeeze, smells | in chat (reports not saved) |
| 2026-11-18 | LG-089 | mattpocock-skills:code-review (Sonnet subagents) | main...e4510fb (standards + spec) | Standards: Log lines carry commits in one batch; no review row; smells: bk_on rebound, repeated bk_rel switches, magic numbers. Spec: 9 m tilt and beds dropped where no plane replaces them (hold ungated); only 22 m blocks replace; extras not in the ticket; acceptance of crest dip unrecorded; T42 can't see the change; T45 floor thin | Fixed: hold gated (0fab7e5), bk_on rebinding gone, scope, extras and Mike's acceptance logged, row. Left: smells, T45 floor | in chat (reports not saved) |
| 2026-11-22 | LG-086 cp2a | mattpocock-skills:code-review (Sonnet subagents) | main...54985be (standards + spec) | Standards: Log lines without commits; multi-line and CODING.md-cited comments; T44 bare ramp numbers; smells: float-literal branch, 0.7071 and bare numbers, duplicated gradient math, four recipe == 1 sites. Spec: T46 unrun after loosening and too loose to guard 35; no knife edge, lobed summits; restretch lowers the unlifted border peak; T6b vs lib86 | Fixed: comments, CR_RINGS[1], T44 ramp from nodes, T46 to +11, commit map, row. Left: knife edge and lobes, smells (to checkpoint 2b) | in chat (reports not saved) |
| 2026-11-22 | LG-077 cp2 | mattpocock-skills:code-review (Sonnet subagents) | main...36cd6de (standards + spec) | Standards: stale crest comment; Done when still lists Badlands; smells: recipe ids repeated (BK_RECIPES vs types.json), T47 repeats T43 mask code, loose limits. Spec: Mike's sign-off unrecorded; smallest block on new types unchecked; fold-over measure scratch-only in mesh order; Cliffs number stale | Fixed: comment, Done when, sign-off, Cliffs number, smallest-block check logged, row. Left: fold-over and 9 m Preview tests, smells | in chat (reports not saved) |
| 2026-11-25 | LG-086 cp2b | mattpocock-skills:code-review (Sonnet subagents) | main...0ea8840 (standards + spec) | Standards: no hard violations; T48 cites a scratch file; T48 floors not accepted values; smells: cr_type name, CR_RECIPES must stay inside BK_RECIPES, 3-tuple, repeated tops(). Spec: Mike's sign-off unrecorded; horns line not amended for Glacial crowns; no Glacial Detail Level check; relief unasserted; restretch is a global reduction | Fixed: T48 floors to accepted, cite, sign-off, Done when. Left: Glacial Preview vs High, relief, CR-in-BK guard, smells | in chat (reports not saved) |
| 2026-11-25 | LG-079 | mattpocock-skills:code-review (Sonnet subagents) | main...6b45579 (standards + spec) | Standards: Done when not amended; T34 Log line without a commit; two-line comments citing 'review S2'; smells: fourth recipe tuple, bare hr_ numbers, message chain on the gate, T49 slope maths repeated. Spec: horns partly met; beds 1 in 3 untested alone; T34 any-match loosens it; no single clean suite rerun | Fixed: Done when, T34 matches each point once, comments, row. Left: beds-alone test, smells | in chat (reports not saved) |
| 2026-11-25 | LG-080 | mattpocock-skills:code-review (Sonnet subagents) | main...caa1f6b (standards + spec) | lg_talus not clamped low (cubic read undershoots); rockfall drop comment did not match the code; scree block did not say where a_rel/chan come from; T50 floors not labelled; T49 message stale; mask fix B encoding untested; Done when (talus slope on Mesa/Cliffs, kept apron) not accepted | Fixed in 287110a (clamp, GROUP_VERSION 155, comments, T9 lg_talus >= 0, T50 fix B check); Done when amended with Mike's OK | in chat (reports not saved) |
| 2026-11-26 | LG-090 | mattpocock-skills:code-review (Sonnet subagents) | main...653da71 (standards + spec) | trough ignored Erosion Amount; relief cap not asserted; JFA sweep checked only on a toy grid and unreached cells unguarded; unused _d; smoothstep local; wall_shape param shadowed math; brittle source-string check in T51; ticket status/Files stale | Fixed in e472fd3 (Wall Depth slider and Amount scaling per Mike's new Done when, relief cap, sweep assert + 64x64 brute-force check, cleanups); suite 47/47 | in chat (reports not saved) |
| 2026-11-26 | LG-092 | mattpocock-skills:code-review (Sonnet subagents) | main...a869e77 (standards + spec) | T1 Badlands 3.56% over 3.0 (cause: Wall soften); nodes.py and ticket stored CRLF; flute depth unbounded; no pediment check in T52; double Amount scaling unclear; T52 limits loose; other types unchecked | Fixed in 048e909 (Wall soften 0.09, T1 2.73%; LF restored; flute clamp; pediment check; comments; T52 at measured values; other types equal main); suite 48/48 | in chat (reports not saved) |
| 2026-11-28 | LG-093 (Glacial) | mattpocock-skills:code-review (Sonnet subagents) | main...5cb1f12 (standards + spec) | T53 missed rim spread, hard band, wall foot; U profile tested by a stand-in; seed 0 only; creases and faces unguarded; no clean suite on head; long comments; PARKING row missing for the talus gate on other types (10 findings, no bugs) | Fixed in 8d1b875, 292f5aa, a91217a (T53 rim cv, hard band, creases, faces at measured values; wall foot and seeds 7/21 logged, not tested); suite 49/49 on 2ca591b | in chat (reports not saved) |
| 2026-11-29 | LG-093 (Canyon) | mattpocock-skills:code-review (Sonnet subagents) | main...905f92b (standards + spec) | No bugs. T54 passed without the sheer cliffs (no floor) and had no hard-on-cliffs check; seed 7 over 60 2.7% unflagged; plateau measure unnamed; LG-081 rim number from 160; duplicate timing line; two-line comments; hard-coded 5.0 for layers; fade slope shortcut unnoted | Fixed in 9cb58af, e609a1f (tree identical, no bump; T54 cliff floor 2.5%, proven failing without cliffs at 2.04%; hard on cliffs 59.5%; Log fixes); suite 50/50 on 2250f2e | in chat (reports not saved) |
| 2026-12-13 | LG-093 (Mesa) | mattpocock-skills:code-review (Sonnet subagents) | main...526bbf7 (standards + spec) | No bugs, no blockers. Spec: TICKETS row and review row due at merge; T55/162 claims only in the ticket Log; T55 message rounds real/main cv. Standards: T50 Mesa upper 33.8 is 1.0 over measured 32.8 (Mike accepted the new band); unexplained constants in the tops block (nodes.py), the scree_toe block (erosion.py) and t55_blur (near-copy of erosion.blur) | Left as nits (Mike chose squash merge as is, 2026-12-13); suite 51/51 on 582922f | in chat (reports not saved) |
| 2026-12-24 | LG-093 (Badlands) | mattpocock-skills:code-review | main...60ef6aa (standards + spec) | Visible height range, approved flat-share guard, test diagnostics, comments, roughness, repeat timings | Resolved in 0842ce8. Preserve the approved simulation range and check the visible mesh in T52. | [Report](reviews/LG-093-badlands.md) |
| 2026-12-25 | LG-094 | mattpocock-skills:code-review | main...8154948 (standards + spec) | Test margins, repeated timings, comments, map gate, names, lidar measures, reference boards, sign-off and rapid reselection | Picker fix and diagnostics in 081a0a9. See ticket for verification. | [Report](reviews/LG-094-sand.md) |
