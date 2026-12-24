# LG-071 Multi-tile landscapes: design
Type: docs | Milestone: M7b | Phase: F2 Multi-tile | Size: S | Priority: P2
Status: todo | Lane: main | Needs Blender: no | Mike review: yes
Depends on: LG-091, LG-083, LG-102 | Blocks: LG-072

## Why
Competitors let artists build one landscape from several parts: two volcanoes side by side, mountains next to a plain (Mike, 2026-11-09, World Creator volcano shot). Start simple, after the single tile looks right.

## Done when
- Specify drag-to-expand in the viewport. Select a tile and drag an exposed edge outward to add a neighboring tile on that side. Show how artists distinguish adding a tile from resizing the existing one (LG-024).
- Show both choices for the new tile. Continue the current terrain or choose another type with independent controls. Let artists adjust Blend Width in the viewport and repeat from any free edge.
- docs/PLAN-tiles.md: grid layouts (1x2, 2x2, 3x3), each cell its own type, preset, controls and seed; soft noisy seams with a Blend Width; erosion once over the whole landscape; build-time cost; UI (a tile list like the landscape list)
- Recipe JSON as a list of tiles, matching docs/PACKAGE.md (LG-022)
- Mike approves

## Files
- `docs/PLAN-tiles.md (new)`

## Agent brief
Read PARKING rows: Landscape blending, Four-quadrant blend, Volcano chain, Surroundings for hero features, Gradient control. Not the same as huge-world tiling past 4K (Project 3).
Also read docs/tickets/README.md (rules every ticket follows).

## Log
- 2026-11-09 created (D203)
- 2026-11-25 Mike: multi-tile (LG-071 to LG-074) moves before materials, after LG-091
- 2026-12-21 D214. Mike requested drag-to-expand. Design after LG-083 and complete M7b before the artist trial.
- 2026-12-22 D215. Use LG-102 measurements to specify how expansion affects existing landmarks and pending tile updates.
- 2026-12-24 LG-102 review input. Consider an explicit strip showing where existing heights can change, stable identity (LG-104) and a shared editing budget. The 5 m result covers one seed and is not a chosen default.
- 2026-12-24 D219. Show a highlighted change area before committing expansion. Existing terrain stays protected unless the artist explicitly allows changes there. Show which placements overlap the strip. Keep preview and production geometry costs visible for the whole landscape.
- LG-102 follow-up. Even 5 m overlap changed the near-edge footprint in all twelve cases. Consider a placement lock and maximum displacement readout. Do not infer a universal width from the spike.
