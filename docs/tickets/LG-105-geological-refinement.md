# LG-105 Geological refinement across all landscape types
Type: feature | Milestone: Geological refinement | Phase: Pre-trial | Size: L | Priority: P1
Status: todo | Lane: main | Needs Blender: yes | Mike review: yes
Depends on: LG-074 | Blocks: LG-103, internal artist trial

## Why
The [LG-102 studies](LG-102-tile-prototype.md) varied rock exposure and connected the valleys without increasing Preview triangle count. D220 extends that approach to every landscape type. Artists should recognize the geology at Preview quality and adjust its strength without tuning an erosion model.

## Visual targets

| Type | Look for in Preview |
|---|---|
| Rolling Hills | Soft swales and weathered shoulders with rounded skylines |
| Mountains | Broken ridges, exposed faces, branching gullies and talus aprons |
| Sand Dunes | Wind-shaped crests, clear slip faces and quieter sand between dunes |
| Seabed | Sediment ripples and isolated outcrops on broad plains |
| Coastal Cliffs | Banded faces, coves and wave-cut platforms |
| Canyon | Stepped walls, tributaries and sediment benches |
| Mesa | Resistant caprock, broken ledges and scree at the foot |
| Badlands | Fine branching rills, narrow divides and smoother depositional flats |
| Volcanic | Irregular cooled flows, fractured crust and low channels |
| Volcano | Breached rims, distinct crater floors and radial gullies joining valleys |
| Glacial Valley | Broad U-shaped troughs, scoured rock and moraine ridges |
| Riverbed | Winding channels, eroded banks and deposited bars |
| Cratered Surface | Varied rims, ejecta and preserved closed depressions |

## Done when
- Refine connected terrain after blending and shared erosion, before local edits. Blend type responses through transitions. Respect D219 during drag and on release, including original heights outside authorized changes.
- Provide one artist-facing strength control with per-type defaults, a reversible zero and saved settings. Keep existing scenes stable.
- Pass the [refinement checks](../TEST_PLAN.md#geological-refinement-lg-105) within the LG-091 budget at unchanged Preview sampling. Review all types with Mike against real references before the trial.
- Record which masks could support materials, asset scattering and vegetation, including storage and rebuild costs. Leave downstream tools and cross-tile materials for later.

## Files
Review kitbash_landscape_generator/types.json, erosion.py, nodes.py and tests/run_tests.py with the M7b implementation. Use [TYPE_SHEET.md](../TYPE_SHEET.md) to start reference selection.

## Agent brief
Audit existing breakup, grain, rills, erosion and deposition first. Reuse suitable signals such as elevation, slope, contributing area, hardness and sediment. Avoid double carving. Start with contrasting gentle and rocky terrain, then review all rows. The [c246 study](../realism/c246_volcano_outcrops.png) illustrates selective fracture placement. Its settings and global fill are specific to that experiment.

## Log
- 2026-12-24 D220. Mike approved adding this milestone to the plan. Implementation and visual sign-off remain open.
