# SPDX-License-Identifier: GPL-3.0-or-later
"""Builds the shared Geometry Nodes group that every landscape uses."""

import os

import bpy

from . import erosion, features

GROUP_NAME = "KB Landscape Core"
GROUP_VERSION = 165  # bump when the tree changes so old files rebuild it
# Bedrock breakup (LG-077), as shares of a block's width: face step, tilt and joint bevel.
BK_STEP, BK_TILT, BK_EDGE = 0.06, 0.5, 0.15
MESA_TOPS = (0.048, 0.0018, 0.0043)  # Mesa caprock relief as shares of the height: swell, joint depth, knob height (LG-093 c215, Mike: "C")
BK_FOLD = 0.6  # the steepest change along a face the three block sizes add up to; steeper walls get less (no fold-overs)
BK_BEDS = 0.45  # share of a bed's thickness cut into its ledge
BK_RECIPES = (1, 4, 5, 6, 9)  # rocky types with a breakup in types.json; Badlands' soft beds left off (LG-077 cp2 Log)
# Badlands rills (LG-092, c206 variant D): two sizes of flutes down the fall line, (noise scale 1/m, depth m, reads each side, read step m,
# crest spacing m, std of the sum); 16.5 and 7 m between knife crests (noiseprobe.py). Twice c206's depths: Perlin is smoother than the
# prototype's blurred white noise (creases 14.6% at its depths, 38.7% at twice; LG-092 Log).
FL_SIZES = ((0.055, 4.8, 8, 2.5, 16.5, 1.1), (0.125, 1.6, 6, 1.5, 7.0, 0.85))
FL_STEEP = (0.404, 0.727)  # tan 22 and 36 deg: steep ground only, the pediment and gully floors stay smooth
FL_RING = 8.0  # m: the fall line from the erosion map's slope across a ring this far out (two points, 2 x FL_RING apart, per axis)
FL_CLIP = 2.0  # |r| held under 2 sigma: unclamped, the rare 3-4 sigma sums cut rills 10 m deep (code review)
# Crest sharpen: tent tan 50 deg, slope rings (block shares; one 4-read ring passed 1 m lumps as teeth), height ramp, tent gap for no 60 m tilt (LG-086 cp2 Log).
CR_TENT, CR_RINGS, CR_HIGH, CR_TOP = 1.2, (0.5, 0.75, 1.0), (0.45, 0.7), (0.45, 1.0)
# Hard-rock map (LG-079): noise stretch, ridged share of the relief, beds over the relief, strata blend, soft bed and joint (REVIEW-realism-2026-11 S2).
HR_STRETCH, HR_RUGGED, HR_BEDS, HR_STRATA, HR_SOFT = 2.5, 0.11, 14.0, 0.55, (0.25, 0.35)
HR_RECIPES = (1,)  # types with the hard-rock map and bedrock structure before erosion (LG-079)
CR_RECIPES = (1, 9)  # types with a Crest in types.json, one gate for the lift, its capture, 60 m tilt-off and restretch; Volcano has no erosion map (LG-086 cp2b)

# (name, socket type, default, min, max, description)
INPUTS = (
    ("Size X", 'NodeSocketFloat', 200.0, 1.0, 100000.0, "Width of the landscape in meters"),
    ("Size Y", 'NodeSocketFloat', 200.0, 1.0, 100000.0, "Depth of the landscape in meters"),
    ("Final", 'NodeSocketBool', False, None, None, "Use the Final detail level instead of Preview"),
    ("Preview Resolution", 'NodeSocketInt', 512, 8, 8192, "Points along the longer side while editing"),
    ("Final Resolution", 'NodeSocketInt', 2048, 8, 8192, "Points along the longer side for the finished landscape"),
    ("Ultra", 'NodeSocketBool', False, None, None, "Hero detail: Ultra Resolution instead of Final"),
    ("Ultra Resolution", 'NodeSocketInt', 4096, 8, 16384, "Points along the longer side for hero shots"),
    ("Recipe", 'NodeSocketInt', 1, 0, 12, "Base shape: see types.json notes"),
    ("Height", 'NodeSocketFloat', 0.15, 0.0, 2.0, "Height range as a fraction of the landscape's size"),
    ("Feature Scale", 'NodeSocketFloat', 3.0, 0.1, 50.0, "How many main shapes fit across the landscape"),
    ("Detail", 'NodeSocketFloat', 6.0, 0.0, 15.0, "Layers of smaller detail on top of the main shapes"),
    ("Rock", 'NodeSocketFloat', 0.5, 0.0, 2.0, "How much real-size rock grain steep and high ground gets (per type)"),
    ("Erosion", 'NodeSocketFloat', 0.0, 0.0, 1.0, "How much of the erosion map is applied (set by the add-on)"),
    ("Erosion Map", 'NodeSocketImage', None, None, None, "Eroded heights from the erosion engine, in units of Height (set by the add-on)"),
    ("Primary", 'NodeSocketFloat', 0.0, 0.0, 1.0, "Use the drained primary shape that erosion builds on (set by the add-on)"),
    ("Pad Cells", 'NodeSocketFloat', 0.0, 0.0, 4096.0, "Extra rings of points around the edge, for the erosion engine (set by the add-on)"),
    ("Detail Floor", 'NodeSocketFloat', 0.25, 0.01, 1000.0, "Smallest shape wavelength in meters; with erosion on, the erosion grid's (set by the add-on)"),
    ("Grain Roughness", 'NodeSocketFloat', 0.5, 0.3, 0.8, "How fast rock grain fades with size: higher = rubblier at 1 m (per type, from lidar)"),
    ("Breakup", 'NodeSocketFloat', 0.0, 0.0, 2.0, "How much steep bedrock breaks into jointed blocks and ledges: 0 none (per type)"),
    ("Block Size", 'NodeSocketFloat', 60.0, 1.0, 500.0, "Width of the biggest rock blocks in meters; two smaller sizes follow it (per type)"),
    ("Bed Thickness", 'NodeSocketFloat', 14.0, 0.5, 200.0, "Height of one rock layer in meters: each layer makes a ledge and a riser (per type)"),
    ("Bed Dip", 'NodeSocketFloat', 4.0, 0.0, 45.0, "How many degrees the rock layers tilt from level (per type)"),
    ("Crest", 'NodeSocketFloat', 0.0, 0.0, 2.0, "How much round summits and ridge tops are drawn up to points and edges: 0 none (per type)"),
    ("Rills", 'NodeSocketFloat', 0.0, 0.0, 2.0, "How deep rills and knife ridges flute steep slopes, times Erosion Amount: 0 none (per type and style; set by the add-on)"),
    ("Roughness", 'NodeSocketFloat', 0.5, 0.0, 1.0, "Smooth and soft, or bumpy with small detail"),
    ("Warp", 'NodeSocketFloat', 0.2, 0.0, 2.0, "Bends shapes so they look less regular"),
    ("Sharpness", 'NodeSocketFloat', 1.0, 0.2, 4.0, "Above 1: pointier tops and flatter lows"),
    ("Seed", 'NodeSocketInt', 0, -100000, 100000, "Same seed, same landscape"),
    # Per-type style and controls; what each means is set per type in types.json.
    ("Style", 'NodeSocketInt', 0, 0, 15, "Per-type style (e.g. volcano: strato, shield, cinder, caldera)"),
    ("P1", 'NodeSocketFloat', 0.5, -100.0, 100.0, "Per-type control 1"),
    ("P2", 'NodeSocketFloat', 0.5, -100.0, 100.0, "Per-type control 2"),
    ("P3", 'NodeSocketFloat', 0.5, -100.0, 100.0, "Per-type control 3"),
    ("P4", 'NodeSocketFloat', 0.0, -100.0, 100.0, "Per-type control 4"),
    ("P5", 'NodeSocketFloat', 0.5, -100.0, 100.0, "Per-type control 5"),
    ("P6", 'NodeSocketFloat', 0.5, -100.0, 100.0, "Per-type control 6"),
    ("P7", 'NodeSocketFloat', 0.0, -100.0, 100.0, "Per-type control 7"),
    ("Show Mask", 'NodeSocketInt', 0, 0, 7, "Which mask colours the viewport: 0 none, 1-7 height, slope, curvature, flow, wear, deposit, water depth (set by the add-on)"),
    ("Terraces", 'NodeSocketFloat', 8.0, 1.0, 60.0, "How many terrace steps from lowest to highest ground (rock types)"),
    ("Terrace Strength", 'NodeSocketFloat', 0.0, 0.0, 1.0, "0 none, 1 flat benches between steep steps"),
    ("Terrace Tilt", 'NodeSocketFloat', 0.0, 0.0, 1.0, "How much the rock layers dip to one side, so steps aren't level"),
    ("Water", 'NodeSocketBool', False, None, None, "Show a water surface at the water level"),
    ("Water Level", 'NodeSocketFloat', 0.3, 0.0, 1.0, "Water height as a share of the relief: 0 the lowest ground, 1 the highest"),
    ("Mask Heatmap", 'NodeSocketBool', False, None, None, "Mask viewer colours: off grayscale (as engines show the maps), on blue-teal-yellow (set by the add-on)"),
    ("Cave", 'NodeSocketInt', 0, 0, 3, "Cave layout: 0 none, 1 entrance, 2 entrance + tunnel, 3 entrance + cavern"),
    ("Cave X", 'NodeSocketFloat', 0.5, 0.0, 1.0, "Where the cave sits across the landscape: 0 the left edge, 1 the right"),
    ("Cave Y", 'NodeSocketFloat', 0.5, 0.0, 1.0, "Where the cave sits front to back: 0 the front edge, 1 the back"),
    ("Cave Size", 'NodeSocketFloat', 12.0, 0.5, 1000.0, "Entrance width in meters (real size: it doesn't grow with the landscape, D91)"),
    ("Cave Height", 'NodeSocketFloat', 6.0, 0.5, 500.0, "Entrance height in meters, floor to roof"),
    ("Cave Depth", 'NodeSocketFloat', 18.0, 1.0, 5000.0, "How far the entrance runs into the rock, in meters (set by the add-on per layout)"),
    ("Base", 'NodeSocketBool', False, None, None, "Solid sides down to a flat, closed bottom (LG-070)"),
    ("Base Depth", 'NodeSocketFloat', 20.0, 0.01, 100000.0, "How far the flat bottom sits below the lowest ground, in meters"),
)


def _build(ng, recipe):
    ng.interface.clear()
    ng.nodes.clear()
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    for name, stype, default, lo, hi, desc in INPUTS:
        s = ng.interface.new_socket(name, in_out='INPUT', socket_type=stype)
        if default is not None:
            s.default_value = default
        s.description = desc
        if lo is not None:
            s.min_value, s.max_value = lo, hi

    N, L = ng.nodes, ng.links
    gin = N.new('NodeGroupInput')
    gout = N.new('NodeGroupOutput')
    inp = gin.outputs

    def math(op, a, b=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for sock, v in zip(n.inputs, (a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                L.new(v, sock)
        return n.outputs[0]

    def noise(vector, kind, scale, detail, roughness, distortion=None):
        n = N.new('ShaderNodeTexNoise')
        n.noise_dimensions = '3D'
        n.noise_type = kind
        for sock, v in (("Vector", vector), ("Scale", scale), ("Detail", detail),
                        ("Roughness", roughness), ("Distortion", distortion)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[sock].default_value = v
            else:
                L.new(v, n.inputs[sock])
        return n

    def smooth(x, edge0, edge1):
        """0 below edge0, 1 above edge1, smooth in between."""
        n = N.new('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        for sock, v in (("Value", x), ("From Min", edge0), ("From Max", edge1)):
            if isinstance(v, (int, float)):
                n.inputs[sock].default_value = v
            else:
                L.new(v, n.inputs[sock])
        return n.outputs["Result"]

    def vec(x, y, z):
        n = N.new('ShaderNodeCombineXYZ')
        for sock, v in zip(n.inputs, (x, y, z)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                L.new(v, sock)
        return n.outputs[0]

    def soft_ridge(n, width):
        """1 - |2n - 1| with a rounded crest: `width` 0 = knife edge, 1 = broad and round."""
        d = math('SUBTRACT', math('MULTIPLY', n, 2.0), 1.0)
        k = math('ADD', 0.02, math('MULTIPLY', width, 0.45))
        soft = math('SUBTRACT', math('SQRT', math('ADD', math('MULTIPLY', d, d), math('MULTIPLY', k, k))), k)
        span = math('SUBTRACT', math('SQRT', math('ADD', 1.0, math('MULTIPLY', k, k))), k)
        return math('SUBTRACT', 1.0, math('DIVIDE', soft, span))

    size_x, size_y = inp["Size X"], inp["Size Y"]
    # Reference size: shapes are sampled on position / ref, so they keep their form at any size.
    ref = math('MAXIMUM', size_x, size_y)

    res = N.new('GeometryNodeSwitch')
    res.input_type = 'INT'
    L.new(inp["Final"], res.inputs["Switch"])
    L.new(inp["Preview Resolution"], res.inputs["False"])
    L.new(inp["Final Resolution"], res.inputs["True"])
    ultra = N.new('GeometryNodeSwitch')
    ultra.input_type = 'INT'
    L.new(inp["Ultra"], ultra.inputs["Switch"])
    L.new(res.outputs[0], ultra.inputs["False"])
    L.new(inp["Ultra Resolution"], ultra.inputs["True"])
    res = ultra
    spacing = math('DIVIDE', ref, res.outputs[0])
    # Shape layers stop at a real size (~0.25 m wavelength); below that the rock grain takes over (R2).
    # With erosion on, the floor is the erosion grid, so every shape layer gets eroded (D54).
    detail = math('MINIMUM', inp["Detail"], math('MAXIMUM', math('LOGARITHM', math('DIVIDE', ref,
                  math('MULTIPLY', inp["Feature Scale"], inp["Detail Floor"])), 2.0), 0.0))

    # Erosion runs on a padded grid (Pad Cells extra rings on the same spacing) and crops back, so the
    # edges don't act as river mouths (Pass 3). Pad 0 is the landscape itself.
    pad = math('MULTIPLY', inp["Pad Cells"], spacing)
    grid = N.new('GeometryNodeMeshGrid')
    L.new(math('ADD', size_x, math('MULTIPLY', pad, 2.0)), grid.inputs["Size X"])
    L.new(math('ADD', size_y, math('MULTIPLY', pad, 2.0)), grid.inputs["Size Y"])
    for axis, size in (("X", size_x), ("Y", size_y)):
        to_int = N.new('FunctionNodeFloatToInt')
        to_int.rounding_mode = 'ROUND'
        L.new(math('ADD', math('ADD', math('DIVIDE', size, spacing), 1.0), math('MULTIPLY', inp["Pad Cells"], 2.0)), to_int.inputs[0])
        L.new(to_int.outputs[0], grid.inputs["Vertices " + axis])
    inner_at = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('GeometryNodeInputPosition').outputs[0], inner_at.inputs[0])
    inner = math('MULTIPLY',
                 math('LESS_THAN', math('ABSOLUTE', inner_at.outputs["X"]), math('ADD', math('MULTIPLY', size_x, 0.5), math('MULTIPLY', spacing, 0.01))),
                 math('LESS_THAN', math('ABSOLUTE', inner_at.outputs["Y"]), math('ADD', math('MULTIPLY', size_y, 0.5), math('MULTIPLY', spacing, 0.01))))

    # Normalized position, shifted by the seed so each seed is a different slice of the noise.
    pos = N.new('GeometryNodeInputPosition')
    ref_vec = N.new('ShaderNodeCombineXYZ')
    for i in range(3):
        L.new(ref, ref_vec.inputs[i])
    norm = N.new('ShaderNodeVectorMath')
    norm.operation = 'DIVIDE'
    L.new(pos.outputs[0], norm.inputs[0])
    L.new(ref_vec.outputs[0], norm.inputs[1])
    # Seed offsets stay small (wrapped): an offset in the hundreds of thousands leaves 32-bit floats
    # only ~0.03-0.06 units of precision, which snapped noise and Voronoi into blocks and rings.
    seed_val = math('FLOORED_MODULO', math('MULTIPLY', inp["Seed"], 7.31), 89.7)
    seed_z = N.new('ShaderNodeCombineXYZ')
    L.new(seed_val, seed_z.inputs["Z"])
    p = N.new('ShaderNodeVectorMath')
    p.operation = 'ADD'
    L.new(norm.outputs[0], p.inputs[0])
    L.new(seed_z.outputs[0], p.inputs[1])
    p_unbent = p.outputs[0]
    p = p.outputs[0]
    bend_n = N.new('ShaderNodeTexNoise')
    bend_n.noise_dimensions = '3D'
    L.new(p, bend_n.inputs["Vector"])
    bend_n.inputs["Scale"].default_value = 1.3
    bend_n.inputs["Detail"].default_value = 1.0
    centred = N.new('ShaderNodeVectorMath')
    centred.operation = 'SUBTRACT'
    L.new(bend_n.outputs["Color"], centred.inputs[0])
    centred.inputs[1].default_value = (0.5, 0.5, 0.5)
    push = N.new('ShaderNodeVectorMath')
    push.operation = 'SCALE'
    L.new(centred.outputs[0], push.inputs[0])
    L.new(math('MULTIPLY', inp["Warp"], 0.35), push.inputs["Scale"])
    flat = N.new('ShaderNodeVectorMath')  # keep the warp in the ground plane
    flat.operation = 'MULTIPLY'
    L.new(push.outputs[0], flat.inputs[0])
    flat.inputs[1].default_value = (1.0, 1.0, 0.0)
    warped = N.new('ShaderNodeVectorMath')
    warped.operation = 'ADD'
    L.new(p, warped.inputs[0])
    L.new(flat.outputs[0], warped.inputs[1])
    p = warped.outputs[0]
    warp_amount = 0.0  # no noise Distortion anywhere (it streaks)
    # Voronoi patterns are 2D: a flat slice through 3D cells mostly misses their sites, which made
    # craters, rocks and cones sparse. The seed shifts them sideways instead.
    seed_xy = N.new('ShaderNodeVectorMath')
    seed_xy.operation = 'ADD'
    L.new(p_unbent, seed_xy.inputs[0])
    seed_shift = N.new('ShaderNodeCombineXYZ')
    L.new(math('FLOORED_MODULO', math('MULTIPLY', inp["Seed"], 3.17), 61.3), seed_shift.inputs["X"])
    L.new(math('FLOORED_MODULO', math('MULTIPLY', inp["Seed"], 5.29), 73.1), seed_shift.inputs["Y"])
    L.new(seed_shift.outputs[0], seed_xy.inputs[1])
    p2 = seed_xy.outputs[0]

    # Recipe 0, hills: soft fBM.
    hills = noise(p, 'FBM', inp["Feature Scale"], detail, inp["Roughness"], warp_amount).outputs["Fac"]

    # Recipe 1, mountains: fold fBM into ridges (1 - |2n - 1|), square it for knife edges,
    # and let a broad noise decide which ridges grow into peaks. (Blender's own ridged
    # multifractal mostly reads as one soft blob once stretched to 0..1.)
    # Only the big shapes are folded; folding every detail layer turns it into spiky noise.
    ridge_n = noise(p, 'FBM', inp["Feature Scale"], 1.5, 0.5, warp_amount).outputs["Fac"]
    # P1 ridge width: rounds the crest (thickness) and eases the falloff.
    rd = math('SUBTRACT', math('MULTIPLY', ridge_n, 2.0), 1.0)
    rk = math('ADD', 0.02, math('MULTIPLY', inp["P1"], 0.45))
    rsoft = math('SUBTRACT', math('SQRT', math('ADD', math('MULTIPLY', rd, rd), math('MULTIPLY', rk, rk))), rk)
    rspan = math('SUBTRACT', math('SQRT', math('ADD', 1.0, math('MULTIPLY', rk, rk))), rk)
    ridge = math('SUBTRACT', 1.0, math('DIVIDE', rsoft, rspan))
    ridge = math('POWER', ridge, math('SUBTRACT', 2.5, math('MULTIPLY', inp["P1"], 1.5)))
    peaks = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 0.5), 2.0, 0.5).outputs["Fac"]
    rock = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 4.0), detail, inp["Roughness"]).outputs["Fac"]
    mountains = math('ADD', math('MULTIPLY', ridge, math('ADD', 0.15, peaks)),
                     math('MULTIPLY', math('SUBTRACT', rock, 0.5), 0.12))
    # Primary shape for erosion (D55): long ridge spines with valleys between that tilt to one end,
    # so every valley drains out (a fold of noise makes closed bowls erosion can't fix). Spacing and
    # path wander, each spine rises and falls along its length; erosion then carves the secondary
    # forms (tributaries, spurs, scree) and the rock grain the tertiary.
    pm = N.new('ShaderNodeSeparateXYZ')
    L.new(p, pm.inputs[0])
    wander = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', 1.1, 3.0, 0.55).outputs["Fac"], 0.5), 1.8)
    # Spines turn (a slow direction field, up to about +-85 deg) and their spacing varies, so they curve,
    # fan and pinch instead of running as parallel rows (Pass 2: Sierra lidar has ridges at all angles).
    turn = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', 0.7, 1.0, 0.5).outputs["Fac"], 0.5), 3.0)
    across_m = math('ADD', math('MULTIPLY', pm.outputs["Y"], math('COSINE', turn)), math('MULTIPLY', pm.outputs["X"], math('SINE', turn)))
    spread_m = math('ADD', 0.7, math('MULTIPLY', noise(p, 'FBM', 0.9, 1.0, 0.5).outputs["Fac"], 0.6))
    phase = math('ADD', math('MULTIPLY', across_m, math('MULTIPLY', inp["Feature Scale"], spread_m)), wander)
    spine_i = math('FLOOR', phase)
    crest = soft_ridge(math('FRACT', phase), inp["P1"])  # P1 ridge width
    along = noise(vec(math('MULTIPLY', pm.outputs["X"], math('MULTIPLY', inp["Feature Scale"], 1.3)),
                      math('MULTIPLY', spine_i, 7.13), seed_val), 'FBM', 1.0, 2.0, 0.5).outputs["Fac"]
    spine_h = math('ADD', 0.35, math('MULTIPLY', along, 1.1))  # peaks and saddles along each spine
    # Each spine its own strength and profile: some fade to low hills, some stand as main ridges,
    # broad or knife-edged. Identical spines read as parallel bands (Pass 2 sheet).
    spine_k = noise(vec(math('MULTIPLY', spine_i, 3.71), seed_val, 9.1), 'FBM', 1.0, 0.0, 0.5).outputs["Fac"]
    spine_k = math('MINIMUM', math('MAXIMUM', math('MULTIPLY', math('SUBTRACT', spine_k, 0.3), 2.5), 0.0), 1.0)
    spine_h = math('MULTIPLY', spine_h, math('ADD', 0.3, math('MULTIPLY', spine_k, 1.1)))
    tilt = math('MULTIPLY', math('ADD', pm.outputs["X"], 0.5), 0.12)  # valley floors fall to one end
    # Side spurs: bumps on the flanks that fade out toward the valley floor, so tributaries branch
    # around them instead of running down the flank in parallel (valley floors stay drained).
    # Two sizes of spur, so flanks are lumpy at more than one scale and gullies join (one size made a comb).
    spur_big = math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 1.7), 2.0, 0.5).outputs["Fac"], 0.5)
    spur_small = math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 4.5), 3.0, 0.55).outputs["Fac"], 0.5)
    spurs = math('MULTIPLY', math('ADD', math('MULTIPLY', spur_big, 0.9), math('MULTIPLY', spur_small, 0.5)),
                 math('MULTIPLY', crest, 0.8))
    primary = math('ADD', math('ADD', math('MULTIPLY', math('POWER', crest, math('ADD', 0.8, math('MULTIPLY', spine_k, 1.2))), spine_h), spurs), tilt)
    # Blend in the folded-noise ridges: spines alone read as parallel bands at 2 km (Pass 2 sheet);
    # the engine drains the noise's basins now (D58).
    mix_r = 0.4  # 0.7 left one big basin the engine filled flat
    primary = math('ADD', math('MULTIPLY', primary, 1.0 - mix_r), math('MULTIPLY', math('ADD', math('MULTIPLY', mountains, 1.2), tilt), mix_r))
    mountains = math('ADD', mountains, math('MULTIPLY', math('SUBTRACT', primary, mountains), inp["Primary"]))
    # Primary shapes for the other eroded types (D55, Pass 1): each keeps its own forms but every
    # low drains: floors tilt to one end (the same tilt as the Mountains valleys).
    hills_p = math('ADD', math('ADD', math('MULTIPLY', math('POWER', crest, 1.6), math('ADD', 0.35, math('MULTIPLY', along, 0.6))),
                                   math('MULTIPLY', tilt, 0.6)), math('MULTIPLY', math('SUBTRACT', hills, 0.5), 0.2))
    hills = math('ADD', hills, math('MULTIPLY', math('SUBTRACT', hills_p, hills), inp["Primary"]))

    # Recipe 2, dunes: an asymmetric sawtooth across the wind (+X), bent into crescents by low noise.
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(p, sep.inputs[0])
    bend = noise(p, 'FBM', 1.5, 2.0, 0.5).outputs["Fac"]

    spacing_jitter = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 0.7), 1.0, 0.5)
                                             .outputs["Fac"], 0.5), 0.9)

    def dune_field(angle, windward_share, bend_amount):
        """Sawtooth crests across the wind at `angle` (radians): a long gentle windward rise,
        then a steep slip face. Returns (crest 0..1, phase along the wind)."""
        along = math('ADD', math('MULTIPLY', sep.outputs["X"], math('COSINE', angle)),
                     math('MULTIPLY', sep.outputs["Y"], math('SINE', angle)))
        phase = math('MULTIPLY', math('ADD', along, math('MULTIPLY', math('SUBTRACT', bend, 0.5),
                                                         math('MULTIPLY', inp["Warp"], bend_amount))),
                     inp["Feature Scale"])
        phase = math('ADD', phase, spacing_jitter)  # real dune spacing is uneven (R3 lidar)
        f = math('FRACT', phase)
        rise = math('DIVIDE', f, windward_share)
        slip = math('DIVIDE', math('SUBTRACT', 1.0, f), 1.0 - windward_share)
        return math('MINIMUM', rise, slip), phase

    def pick_field(index, fields):
        n = N.new('GeometryNodeIndexSwitch')
        n.data_type = 'FLOAT'
        while len(n.index_switch_items) < len(fields):
            n.index_switch_items.new()
        L.new(index, n.inputs["Index"])
        for i, fld in enumerate(fields):
            L.new(fld, n.inputs[i + 1])
        return n.outputs[0]

    wind = inp["P1"]
    envelope = math('ADD', 0.4, noise(p, 'FBM', 1.2, 2.0, 0.5).outputs["Fac"])
    crescent, wind_phase = dune_field(wind, 0.78, 1.0)
    # Break crests into separate dunes of about one spacing across, with open sand between
    # (White Sands lidar, docs/REALISM.md R3).
    # One smooth octave, wide ramp: crests taper out along their length instead of being cut off.
    pieces = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 1.3), 0.0, 0.5).outputs["Fac"]
    crescent = math('MULTIPLY', crescent, smooth(pieces, 0.3, 0.62))
    # Linear (seif) dunes run along the wind: symmetric ridges, barely bent.
    linear, _ = dune_field(math('ADD', wind, 1.5708), 0.5, 0.3)
    star_a, _ = dune_field(math('ADD', wind, 1.0472), 0.6, 0.6)
    star_b, _ = dune_field(math('ADD', wind, 2.0944), 0.6, 0.6)
    # Star dunes are tall peaks over low sand (Erg Chebbi), so the meeting points are raised to a power.
    star = math('POWER', math('MAXIMUM', math('MAXIMUM', crescent, star_a), star_b), 2.2)
    # Wind ripples at real size (~0.3 m apart, ~1.5 cm high), only where the mesh can draw them.
    ripple_m = 0.3
    ripples = math('SINE', math('MULTIPLY', math('DIVIDE', wind_phase, inp["Feature Scale"]),
                                math('DIVIDE', math('MULTIPLY', ref, 6.2832), ripple_m)))
    # 1.5 cm high, but never more than 2% of the dunes (a 10 m landscape has 20 cm dunes).
    ripples = math('MULTIPLY', ripples, math('MINIMUM', math('DIVIDE', 0.015, math('MAXIMUM', math('MULTIPLY', inp["Height"], ref), 1e-3)), 0.02))
    ripples = math('MULTIPLY', ripples, smooth(math('DIVIDE', ripple_m, spacing), 2.5, 4.0))
    dune_shape = pick_field(inp["Style"], (math('MULTIPLY', crescent, envelope),
                                           math('MULTIPLY', linear, math('ADD', 0.6, math('MULTIPLY', envelope, 0.4))),
                                           math('MULTIPLY', star, envelope)))
    # Roughness: small secondary dunes and wind-scoured lumps on the big ones (sand had no use for it;
    # Mike). Crossing the main crests at an angle, a fraction of the spacing, kept off the slip faces' tops.
    sec_ph = math('MULTIPLY', math('ADD', math('MULTIPLY', sep.outputs["X"], math('COSINE', math('ADD', wind, 0.5))),
                                   math('MULTIPLY', sep.outputs["Y"], math('SINE', math('ADD', wind, 0.5)))),
                  math('MULTIPLY', inp["Feature Scale"], 2.2))
    sec_ph = math('ADD', sec_ph, math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 2.0), 1.0, 0.5).outputs["Fac"], 0.5), 2.0))
    sec_f = math('FRACT', sec_ph)
    secondary = math('MINIMUM', math('DIVIDE', sec_f, 0.75), math('DIVIDE', math('SUBTRACT', 1.0, sec_f), 0.25))
    lumps = math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 3.5), 3.0, 0.55).outputs["Fac"], 0.5)
    rough_d = math('MULTIPLY', math('ADD', math('MULTIPLY', secondary, 0.22), math('MULTIPLY', lumps, 0.3)),
                   math('MULTIPLY', inp["Roughness"], math('ADD', 0.3, math('MULTIPLY', envelope, 0.7))))
    dunes = math('ADD', math('ADD', dune_shape, ripples), rough_d)

    base = noise(p, 'FBM', inp["Feature Scale"], detail, inp["Roughness"], warp_amount).outputs["Fac"]

    # Recipe 3, seabed: a gently rolling shelf of smooth sand with patches of fractured rocky reef
    # (NOAA 3 m seafloor off Point Lobos, docs/REALISM.md). Reefs stand a few meters proud with
    # crisp edges and lined, broken tops; sand fills between. Ripples are real-size (~0.6 m).
    # The shelf tilts gently offshore and rolls; reefs are only a few percent of its relief.
    shelf = math('ADD', math('MULTIPLY', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 0.5), 2.0, 0.5).outputs["Fac"], 0.5),
                 math('MULTIPLY', sep.outputs["Y"], 0.3))
    reef_n = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 1.2), 3.0, 0.55).outputs["Fac"]
    reef = smooth(reef_n, 0.46, 0.54)  # about half the floor, ledgy edges a few meters tall
    bedding = N.new('ShaderNodeVectorMath')  # rock layers make lined, ledgy reef tops
    bedding.operation = 'MULTIPLY'
    L.new(p, bedding.inputs[0])
    bedding.inputs[1].default_value = (1.0, 0.3, 1.0)
    ledges = soft_ridge(noise(bedding.outputs[0], 'FBM', math('MULTIPLY', inp["Feature Scale"], 10.0), detail, 0.6)
                        .outputs["Fac"], 0.15)
    # Roughness: how ledgy and broken the reefs are (it did nothing on Seabed before; Mike, Pass 4 review).
    broken = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 5.0), detail, math('ADD', 0.35, math('MULTIPLY', inp["Roughness"], 0.5))).outputs["Fac"]
    rough_s = math('ADD', 0.2, math('MULTIPLY', inp["Roughness"], 1.6))
    reef_h = math('MULTIPLY', reef, math('ADD', 0.012, math('MULTIPLY', math('ADD', math('MULTIPLY', ledges, 0.012), math('MULTIPLY', broken, 0.02)), rough_s)))
    sea_ripple_m = 0.6
    s_rip = math('SINE', math('MULTIPLY', math('ADD', sep.outputs["X"], math('MULTIPLY', bend, inp["Warp"])),
                               math('DIVIDE', math('MULTIPLY', ref, 6.2832), sea_ripple_m)))
    s_rip = math('MULTIPLY', math('MULTIPLY', s_rip, math('MINIMUM', math('DIVIDE', 0.03, math('MAXIMUM', math('MULTIPLY', inp["Height"], ref), 1e-3)), 0.01)),
                 math('MULTIPLY', smooth(math('DIVIDE', sea_ripple_m, spacing), 2.5, 4.0), math('SUBTRACT', 1.0, reef)))
    seabed = math('ADD', math('ADD', shelf, reef_h), math('MULTIPLY', s_rip, math('ADD', 0.4, math('MULTIPLY', inp["Roughness"], 1.2))))

    # Recipe 4, coastal cliffs: rolling land cut by gullies that deepen toward the edge, a steep
    # bluff band and a low wave-cut platform (Torrey Pines 1 m lidar, docs/REALISM.md).
    shore = noise(p, 'FBM', inp["Feature Scale"], 2.0, 0.5).outputs["Fac"]  # headlands and coves
    # Stretched across the coast, so ravine lines run inland from the edge instead of closing into loops.
    run_inland = N.new('ShaderNodeVectorMath')
    run_inland.operation = 'MULTIPLY'
    L.new(p, run_inland.inputs[0])
    run_inland.inputs[1].default_value = (1.0, 0.18, 1.0)
    gully_n = noise(run_inland.outputs[0], 'FBM', math('MULTIPLY', inp["Feature Scale"], 6.0), 1.5, 0.5).outputs["Fac"]  # few layers: folding the top one made a 25 m repeat
    ravine = math('POWER', soft_ridge(gully_n, 0.2), 2.5)  # V ravines of varied width: 1 along each line, 0 between
    coast = math('ADD', sep.outputs["Y"], math('MULTIPLY', math('SUBTRACT', shore, 0.5), math('MULTIPLY', inp["Warp"], 0.8)))
    coast = math('SUBTRACT', coast, math('MULTIPLY', ravine, 0.03))  # ravines notch the edge
    land = smooth(coast, -0.012, math('ADD', 0.012, math('MULTIPLY', inp["Primary"], 0.018)))  # eroded: a wider bluff zone to dissect (0.045 laid it back: 1 m slope90 12 vs 27 real)
    near_edge = smooth(coast, 0.35, 0.0)  # gullies are deepest at the edge, gone well inland
    plateau = math('ADD', math('ADD', 0.7, math('MULTIPLY', bend, 0.2)), math('MULTIPLY', math('SUBTRACT', base, 0.5), 0.5))
    # With erosion on (Primary) the stretched-noise ravines are shallow and erosion carves its own,
    # branching ones: at full depth they read as a comb along the bluff (Pass 2 sheet).
    plateau = math('SUBTRACT', plateau, math('MULTIPLY', math('MULTIPLY', ravine, near_edge), math('SUBTRACT', 0.85, math('MULTIPLY', inp["Primary"], 0.85))))
    platform = math('MULTIPLY', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 3.0), 3.0, 0.5).outputs["Fac"], 0.04)
    # A sand beach at the foot (photo review, Torrey Pines): a smooth ramp from the waterline up to the bluff.
    beach = math('MULTIPLY', smooth(coast, -0.07, -0.012), 0.07)
    cliffs = math('ADD', math('ADD', platform, math('MULTIPLY', beach, math('SUBTRACT', 1.0, land))), math('MULTIPLY', land, math('MAXIMUM', plateau, 0.08)))
    # Primary: the land rises gently inland, so it drains to the sea
    cliffs = math('ADD', cliffs, math('MULTIPLY', math('SUBTRACT', math('ADD', cliffs, math('MULTIPLY', land, math('MULTIPLY', math('MINIMUM', math('MAXIMUM', coast, 0.0), 0.5), 0.3))), cliffs), inp["Primary"]))
    # The bluff's caprock in patches: hard headlands hold, soft stretches gather the ravines into a few big
    # ones (an even caprock let erosion cut an even comb; Pass 3 sheet).
    cap_patch = smooth(noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 2.5), 2.0, 0.5).outputs["Fac"], 0.42, 0.58)
    hard_cliffs = math('MULTIPLY', land, math('MULTIPLY', cap_patch, 0.9))

    # Recipe 5, canyon: a flat plateau cut by a branching network of channels (where the noise
    # crosses 0.5), stepped into rock layers down the walls.
    # Channels follow a low-detail noise so they stay long and continuous; detail only roughens the rim.
    course = noise(p, 'FBM', inp["Feature Scale"], 1.5, 0.5, warp_amount).outputs["Fac"]
    channel = math('ABSOLUTE', math('SUBTRACT', math('MULTIPLY', course, 2.0), 1.0))
    rim = math('MULTIPLY', math('SUBTRACT', base, 0.5), 0.08)
    width = math('ADD', 0.04, math('MULTIPLY', inp["P1"], 0.3))  # P1 channel width
    # Walls spread wide: real canyon walls are long talus slopes between cliff bands (lidar, 30 m and 1 m).
    cut = smooth(math('ADD', channel, rim), 0.0, math('MULTIPLY', width, 1.8))
    cut = math('POWER', cut, math('SUBTRACT', 2.0, math('MULTIPLY', inp["P2"], 1.7)))  # P2 plateau
    wobble = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 3.0), 2.0,
                                                     0.5).outputs["Fac"], 0.5), 0.9)
    layers = 5.0
    # Uneven strata: a slow 1D noise over height stretches some layers and squeezes others.
    strata = math('MULTIPLY', math('SUBTRACT', noise(vec(math('MULTIPLY', cut, 2.3), seed_val, 0.0), 'FBM', 1.0, 2.0, 0.5)
                                   .outputs["Fac"], 0.5), 2.4)
    lu = math('ADD', math('ADD', math('MULTIPLY', cut, layers), wobble), strata)
    # Each layer's hardness: hard rock makes a short cliff over a long slope, soft rock an even ramp.
    hard = noise(vec(math('MULTIPLY', math('FLOOR', lu), 3.7), seed_val, 5.0), 'FBM', 1.0, 0.0, 0.5).outputs["Fac"]
    bench = math('DIVIDE', math('ADD', math('FLOOR', lu), math('POWER', math('FRACT', lu),
                                                                 math('ADD', 1.2, math('MULTIPLY', hard, 1.3)))), layers)
    bench = math('SUBTRACT', bench, math('DIVIDE', math('ADD', wobble, strata), layers))  # keep plateau and floor level
    wall = math('MULTIPLY', smooth(cut, 0.02, 0.12), smooth(cut, 0.98, 0.88))
    canyon = math('ADD', math('MULTIPLY', bench, wall), math('MULTIPLY', cut, math('SUBTRACT', 1.0, wall)))
    # Side gullies and ledges break up the walls at 20-200 m (Grand Canyon 1 m lidar: walls were too smooth).
    side = math('SUBTRACT', soft_ridge(noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 9.0), 2.0, 0.5).outputs["Fac"], 0.3), 0.5)
    # Roughness (Mike, Pass 8: "doesn't seem to be doing anything"; it only wobbled the rim): how cut up the
    # walls are, plus broken ground on the plateau and floor.
    canyon = math('ADD', canyon, math('MULTIPLY', side, math('MULTIPLY', wall, math('ADD', 0.03, math('MULTIPLY', inp["Roughness"], 0.2)))))
    c_brk = math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 16.0), 4.0, 0.6).outputs["Fac"], 0.5)
    canyon = math('ADD', canyon, math('MULTIPLY', c_brk, math('MULTIPLY', inp["Roughness"], 0.05)))
    # Primary: plateau and channel floors tilt to one end, so the channel network drains
    canyon = math('ADD', canyon, math('MULTIPLY', math('SUBTRACT', math('ADD', canyon, math('MULTIPLY', tilt, 0.8)), canyon), inp["Primary"]))
    hard_canyon = math('MAXIMUM', math('MULTIPLY', wall, smooth(hard, 0.35, 0.65)), math('MULTIPLY', smooth(cut, 0.9, 0.98), 0.9))  # cliff bands, rim caprock
    if recipe == 5:
        # The drawn wall's slope per point in meters, so benches fade on gentle walls instead of ringing rounded hills (Mike, LG-093 c212).
        cb_g = []
        for cb_d in ((0.002, 0.0, 0.0), (0.0, 0.002, 0.0)):
            cb_po = N.new('ShaderNodeVectorMath')
            cb_po.operation = 'ADD'
            L.new(p, cb_po.inputs[0])
            cb_po.inputs[1].default_value = cb_d
            cb_g.append(math('DIVIDE', math('SUBTRACT', noise(cb_po.outputs[0], 'FBM', inp["Feature Scale"], 1.5, 0.5, warp_amount).outputs["Fac"], course), 0.002))
        cb_cw = math('MULTIPLY', width, 1.8)
        cb_ct = math('MINIMUM', math('MAXIMUM', math('DIVIDE', math('ADD', channel, rim), cb_cw), 0.0), 1.0)
        cb_grad = math('SQRT', math('ADD', math('MULTIPLY', cb_g[0], cb_g[0]), math('MULTIPLY', cb_g[1], cb_g[1])))
        # shortcut: fade slope ignores the P2 power, strata and Roughness; revisit if P2 moves far from default
        cb_slope = math('MULTIPLY', math('MULTIPLY', math('DIVIDE', math('MULTIPLY', math('MULTIPLY', cb_ct, math('SUBTRACT', 1.0, cb_ct)), 6.0), cb_cw), math('MULTIPLY', cb_grad, 2.0)), inp["Height"])

    # Recipe 6, mesa (Pass 5, from Monument Valley / Lake Powell photos, Mike's review): blocky outlines
    # where rock breaks along two joint directions, every top at one caprock level, a vertical cliff
    # with fluted faces (a crenulated outline reads as vertical grooves from the side), a stepped talus
    # apron of ledge bands below, the odd second tier, then a rough desert floor. P1 coverage runs from
    # wide plateau to scattered buttes; Style 1 (Hero) is one butte in the middle.
    mx, my = sep.outputs["X"], sep.outputs["Y"]
    j_ang = math('MULTIPLY', seed_val, 0.37)
    jx = math('SUBTRACT', math('MULTIPLY', mx, math('COSINE', j_ang)), math('MULTIPLY', my, math('SINE', j_ang)))
    jy = math('ADD', math('MULTIPLY', mx, math('SINE', j_ang)), math('MULTIPLY', my, math('COSINE', j_ang)))
    pj = vec(jx, jy, seed_val)
    # Fluted cliffs: the joint pattern is read at a slightly jiggled position, so block edges crinkle
    # (vertical grooves from the side) without breaking blocks into speckle. Roughness sets how deep.
    fl = N.new('ShaderNodeTexNoise')
    fl.noise_dimensions = '3D'
    L.new(pj, fl.inputs["Vector"])
    L.new(math('MULTIPLY', inp["Feature Scale"], 12.0), fl.inputs["Scale"])  # 25: notches closer than their depth left thin blades (Mike)
    fl.inputs["Detail"].default_value = 2.0
    fl_c = N.new('ShaderNodeVectorMath')
    fl_c.operation = 'SUBTRACT'
    L.new(fl.outputs["Color"], fl_c.inputs[0])
    fl_c.inputs[1].default_value = (0.5, 0.5, 0.5)
    fl_s = N.new('ShaderNodeVectorMath')
    fl_s.operation = 'SCALE'
    L.new(fl_c.outputs[0], fl_s.inputs[0])
    L.new(math('DIVIDE', math('ADD', 0.01, math('MULTIPLY', inp["Roughness"], 0.03)), inp["Feature Scale"]), fl_s.inputs["Scale"])  # flutes shallower than they are wide
    pj_f = N.new('ShaderNodeVectorMath')
    pj_f.operation = 'ADD'
    L.new(pj, pj_f.inputs[0])
    L.new(fl_s.outputs[0], pj_f.inputs[1])
    def joint_cells(feature):
        n = N.new('ShaderNodeTexVoronoi')  # straight-sided blocks on a rotated grid (0.35 randomness read as tiles)
        n.voronoi_dimensions = '2D'
        n.feature = feature
        n.inputs["Randomness"].default_value = 0.8  # 0.6 left a regular block spacing (9 dB spectrum spike, Pass 5)
        L.new(pj_f.outputs[0], n.inputs["Vector"])
        L.new(math('MULTIPLY', inp["Feature Scale"], 3.5), n.inputs["Scale"])
        return n
    blob = noise(pj, 'FBM', inp["Feature Scale"], 2.0, 0.45).outputs["Fac"]
    edge = math('SUBTRACT', 0.7, math('MULTIPLY', inp["P1"], 0.2))  # P1 plateau coverage (0.62 covered most of the tile)

    def block_value(site):
        """The broad field at a block's centre decides whether the whole block stands (straight edges,
        corners). Hero: one butte in the middle, still built from whole blocks."""
        sv = N.new('ShaderNodeSeparateXYZ')
        L.new(site, sv.inputs[0])
        field = noise(vec(sv.outputs["X"], sv.outputs["Y"], seed_val), 'FBM', inp["Feature Scale"], 2.0, 0.45).outputs["Fac"]
        r = math('SQRT', math('ADD', math('MULTIPLY', sv.outputs["X"], sv.outputs["X"]), math('MULTIPLY', sv.outputs["Y"], sv.outputs["Y"])))
        hero = math('ADD', math('SUBTRACT', 0.95, math('MULTIPLY', r, 1.6)), math('MULTIPLY', math('SUBTRACT', field, 0.5), 0.4))
        return pick_field(inp["Style"], (field, hero))
    j1, j2 = joint_cells('F1'), joint_cells('F2')
    v = block_value(j1.outputs["Position"])
    v2 = block_value(j2.outputs["Position"])  # the neighbouring block across the nearest edge
    # How wide the block is toward that neighbour: half the distance between the two sites (in blocks).
    # Sliver blocks (sites close together) can't stand as cliffs; real ones that thin break off (Mike: thin strips).
    j_d = N.new('ShaderNodeVectorMath')
    j_d.operation = 'DISTANCE'
    L.new(j1.outputs["Position"], j_d.inputs[0])
    L.new(j2.outputs["Position"], j_d.inputs[1])
    j_half = math('MULTIPLY', math('MULTIPLY', j_d.outputs["Value"], inp["Feature Scale"]), 1.75)  # scale 3.5 * FS, halved
    d_edge = joint_cells('DISTANCE_TO_EDGE').outputs["Distance"]  # in blocks (~1 across)
    top = smooth(v, edge, math('ADD', edge, 0.002))  # sheer caprock edge
    nb_top = smooth(v2, edge, math('ADD', edge, 0.002))
    top = math('MULTIPLY', top, math('ADD', nb_top, math('MULTIPLY', math('SUBTRACT', 1.0, nb_top), smooth(j_half, 0.22, 0.3))))  # no slivers
    # Caprock rims are broken back a little, not machined: a short rounded bevel where a block meets open ground.
    rim = math('MULTIPLY', math('SUBTRACT', 1.0, nb_top), math('POWER', math('MAXIMUM', math('SUBTRACT', 1.0, math('DIVIDE', d_edge, 0.05)), 0.0), 2.0))
    top = math('MULTIPLY', top, math('SUBTRACT', 1.0, math('MULTIPLY', rim, 0.08)))
    # Terraces on Mesa (Mike, M3): its tops and floor are flat and the cliff sheer, so stepping the height
    # alone did nothing. Instead the block edges break into ledges stepping down from the caprock, where a
    # block meets open ground: Strength sets how far in the steps reach (up to ~0.25 block), Terraces how many.
    top_block = top  # the caprock before stepping: every ledge stays hard rock (stepped height made low ledges soft, and erosion notched their edges into lumps; Mike)
    t_w = math('MAXIMUM', math('MULTIPLY', inp["Terrace Strength"], 0.25), 1e-3)
    t_n = math('MAXIMUM', math('MULTIPLY', inp["Terraces"], 0.5), 1.0)
    t_in = math('MINIMUM', math('DIVIDE', d_edge, t_w), 1.0)
    # Each step a flat ledge, then a short steep riser over its last 15% (frac^6 curved every ledge up into
    # the next like a scoop; Mike).
    # Ledges fall gently outward (12% of a step across each) so they shed water off the edge: dead-flat ledges
    # ponded in the erosion engine, which filled and smoothed them into raised, lumpy lips (Mike).
    t_fr = math('FRACT', math('MULTIPLY', t_in, t_n))
    t_stair = math('DIVIDE', math('ADD', math('FLOOR', math('MULTIPLY', t_in, t_n)),
                                  math('ADD', math('MULTIPLY', t_fr, 0.12), math('MULTIPLY', smooth(t_fr, 0.85, 1.0), 0.88))), t_n)
    t_stair = math('ADD', 0.25, math('MULTIPLY', math('MINIMUM', t_stair, 1.0), 0.75))  # the lowest ledge stands a quarter up
    t_on = math('MULTIPLY', math('SUBTRACT', 1.0, nb_top), smooth(inp["Terrace Strength"], 0.0, 0.05))
    top = math('MULTIPLY', top, math('SUBTRACT', 1.0, math('MULTIPLY', t_on, math('SUBTRACT', 1.0, t_stair))))
    # Talus apron (Monument Valley 1 m lidar, Pass 6): the cliff stands on a wide concave slope of shale
    # and rubble that reaches about half the cliff height and runs ~0.6 block out, stepped by ledges.
    # Built from the distance to the block's edge, so it always hugs the blocks (Pass 5 used a separate
    # noise field and left orphan lumps on the floor and bare cliff feet).
    # P2 Talus Spread: 0.2 to 1 block out (the erosion apron's reach scales with it too, types.json);
    # 1.6x with Floor off, so the cut-out piece keeps its full apron down to the ground.
    t = math('MULTIPLY', math('MAXIMUM', math('SUBTRACT', 1.0, math('DIVIDE', d_edge, math('MULTIPLY', math('ADD', 0.2, math('MULTIPLY', inp["P2"], 0.8)),
                                                                                  math('SUBTRACT', 1.6, math('MULTIPLY', inp["P4"], 0.6))))), 0.0),
             math('MULTIPLY', nb_top, math('SUBTRACT', 1.0, top)))
    # Floor off keeps a short ring of flat floor past the apron's toe (Mike: a little floor, so the piece
    # blends into the ground it is placed on): beyond this the floor is cut away (lg_cut, below).
    # Measured on the smooth field the blocks are picked from (read here, not at block centres): the
    # distance to a block edge stops at the middle of each open block, too short for apron and ring.
    keep_floor = math('GREATER_THAN', block_value(pj), math('SUBTRACT', edge, 0.2))  # Hero only (types.json): the Field's broad field doesn't follow its blocks
    lu = math('MULTIPLY', t, 3.0)
    ledge = math('DIVIDE', math('ADD', math('FLOOR', lu), math('POWER', math('FRACT', lu), 2.5)), 3.0)
    talus = math('MULTIPLY', math('POWER', math('ADD', math('MULTIPLY', ledge, 0.6), math('MULTIPLY', t, 0.4)), 1.6), 0.5)
    tier = math('MULTIPLY', smooth(v, math('ADD', edge, 0.07), math('ADD', edge, 0.074)), math('MULTIPLY', inp["P3"], 0.44))  # P3 Caprock Tiers
    # The floor between the blocks is rough, dissected ground (real slope50 ~10 deg at 1 m, ours was 1 deg
    # on flat desert): rolling swells plus folded ridgelets that erosion turns into dense gullies.
    swell = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 3.0), detail, 0.6).outputs["Fac"]
    ridgelets = soft_ridge(noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 6.0), 3.0, 0.55).outputs["Fac"], 0.3)
    # P4 Floor off (Mike, 2026-10-26): no floor relief or tilt, and the flat floor is cut away at the end,
    # leaving the mesas and their aprons as a standalone piece to place on other ground.
    desert = math('MULTIPLY', math('MULTIPLY', math('ADD', math('MULTIPLY', swell, 0.06), math('MULTIPLY', ridgelets, math('MULTIPLY', inp["Roughness"], 0.14))),
                  math('SUBTRACT', 1.0, top)), inp["P4"])
    mesa = math('ADD', math('ADD', math('MAXIMUM', talus, top), tier), desert)  # all caps at one level (flat strata)
    # The caprock is not a plate (Mike, LG-093 c215): a broad swell, shallow joint grooves and low knobs, drawn before erosion (the hard
    # cap keeps them) and fading to nothing over about 16 m at the rim, so the outline and the cliff stay where they are.
    tp = vec(mx, my, math('ADD', seed_val, 61.0))
    fs = inp["Feature Scale"]
    t_swell = math('SUBTRACT', noise(tp, 'FBM', math('MULTIPLY', fs, 3.2), 1.0, 0.45).outputs["Fac"], 0.5)
    t_joint = math('SUBTRACT', 1.0, smooth(math('ABSOLUTE', math('SUBTRACT', noise(tp, 'FBM', math('MULTIPLY', fs, 17.0), 0.0, 0.5).outputs["Fac"], 0.5)), 0.0, 0.035))
    t_knob = math('POWER', math('MINIMUM', math('MAXIMUM', math('DIVIDE', math('SUBTRACT', noise(tp, 'FBM', math('MULTIPLY', fs, 25.6), 0.0, 0.5).outputs["Fac"], 0.5), 0.15), 0.0), 1.0), 2.0)
    t_fade = math('MULTIPLY', top_block, math('SUBTRACT', 1.0, math('MULTIPLY', math('SUBTRACT', 1.0, nb_top), math('SUBTRACT', 1.0, smooth(d_edge, 0.0, 0.07)))))
    mesa = math('ADD', mesa, math('MULTIPLY', t_fade, math('ADD', math('SUBTRACT', math('MULTIPLY', t_swell, MESA_TOPS[0]), math('MULTIPLY', t_joint, MESA_TOPS[1])),
                                                         math('MULTIPLY', t_knob, MESA_TOPS[2]))))
    # Primary: the desert floor between the blocks drains to one end
    mesa = math('ADD', mesa, math('MULTIPLY', math('SUBTRACT', math('ADD', mesa, math('MULTIPLY', math('MULTIPLY', tilt, 0.6), inp["P4"])), mesa), inp["Primary"]))
    hard_mesa = math('MULTIPLY', math('MAXIMUM', smooth(top_block, 0.2, 0.25), smooth(t, 0.92, 1.0)), 0.95)  # caprock and cliff band; talus soft

    def pick_float(index, values):
        n = N.new('GeometryNodeIndexSwitch')
        n.data_type = 'FLOAT'
        while len(n.index_switch_items) < len(values):
            n.index_switch_items.new()
        L.new(index, n.inputs["Index"])
        for i, v in enumerate(values):
            n.inputs[i + 1].default_value = v
        return n.outputs[0]

    x, y = sep.outputs["X"], sep.outputs["Y"]

    # Recipe 7, badlands: dense small knife-edged spurs over a soft base, with many thin soft
    # bands (the colored strata).
    density = math('ADD', 0.5, math('MULTIPLY', inp["P1"], 1.5))  # P1 gully density
    # Only the big spurs are folded; folding the finest layer made an 18 m repeating texture (R3 lidar).
    spur_n = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], density), math('MINIMUM', detail, 2.0), inp["Roughness"],
                   warp_amount).outputs["Fac"]
    spur = soft_ridge(spur_n, inp["P2"])  # P2 ridge width
    spur = math('POWER', spur, math('SUBTRACT', 3.0, math('MULTIPLY', inp["P2"], 1.8)))
    spur_fine = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], math('MULTIPLY', density, 4.0)), detail,
                      inp["Roughness"]).outputs["Fac"]
    # Broad benches carry more of the relief than the spurs (Badlands NP 1 m lidar).
    bad = math('ADD', math('ADD', math('MULTIPLY', bend, 0.9), math('MULTIPLY', spur, 0.35)),
               math('MULTIPLY', math('SUBTRACT', spur_fine, 0.5), math('MULTIPLY', spur, 0.12)))
    badlands = bad
    # Primary (Pass 5, from Badlands NP and Petrified Forest photos, Mike's review). Style 0, Wall: a
    # meandering escarpment between a flat grass table and the lower floor, with remnant buttes out on
    # the floor and a gentle concave apron at the foot; erosion cuts the dense fluted gullies into the
    # face, and thin hard caps and beds (hard map) leave a sawtooth of pinnacles and small ledges.
    # Style 1, Mounds: rounded banded haystacks (Yellow Mounds, Petrified Forest). P1 how dissected the
    # wall line is, P2 how sharp the spurs erosion starts from.
    bx, by = sep.outputs["X"], sep.outputs["Y"]
    meander = math('MULTIPLY', math('SUBTRACT', noise(vec(math('MULTIPLY', bx, 1.6), seed_val, 3.3), 'FBM', 1.0, 2.0, 0.5).outputs["Fac"], 0.5), 0.7)
    scallop = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], math('MULTIPLY', density, 0.35)), 2.0, 0.5)
                                    .outputs["Fac"], 0.5), 0.25)
    wall_line = math('ADD', math('ADD', math('ADD', by, meander), scallop), math('MULTIPLY', math('SUBTRACT', spur, 0.5), 0.05))
    table = smooth(wall_line, -0.02, 0.02)
    remnant = smooth(noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 0.45), 2.0, 0.5).outputs["Fac"], 0.66, 0.68)
    remnant = math('MULTIPLY', remnant, smooth(wall_line, -0.12, -0.2))  # out on the floor, not crowding the wall
    # The table rises gently away from the wall, so it drains to the rim: a dead-flat table let tiny
    # differences decide where water ran, and the gullies came out different at each size (T1).
    table = math('MULTIPLY', table, math('ADD', 1.0, math('MULTIPLY', math('MINIMUM', math('MAXIMUM', wall_line, 0.0), 0.6), 0.12)))
    upper = math('MAXIMUM', table, remnant)
    apron = math('MULTIPLY', math('POWER', smooth(wall_line, -0.3, -0.01), 2.0), 0.12)  # concave rise to the wall foot
    wall_style = math('ADD', math('ADD', math('MAXIMUM', upper, apron), math('MULTIPLY', tilt, 0.15)),
                      math('MULTIPLY', math('SUBTRACT', bend, 0.5), 0.05))
    # Mounds: separate haystacks (Mike, Pass 5: they read as lumpy hills). Each is a bell, round-topped
    # with a flaring foot, about the spacing across, so neighbours meet only in low saddles and narrow
    # flats; heights vary. The two nearest mounds are both drawn (max), so cells meet without seams.
    def haystack(feature, sites):
        vn = N.new('ShaderNodeTexVoronoi')
        vn.voronoi_dimensions = '2D'
        vn.feature = feature
        vn.inputs["Randomness"].default_value = 0.9
        L.new(sites, vn.inputs["Vector"])
        L.new(math('MULTIPLY', inp["Feature Scale"], 1.2), vn.inputs["Scale"])  # 0.7: wide low swells, ~1:3 (real haystacks ~1:1.5)
        rnd = N.new('FunctionNodeSeparateColor')
        L.new(vn.outputs["Color"], rnd.inputs[0])
        size = math('ADD', 0.42, math('MULTIPLY', rnd.outputs[1], 0.13))  # foot radius in spacings: 0.42-0.55 (bigger let a third mound cut seams)
        # Bell profile: round top, steepest part of the flank about halfway out, flaring concave foot
        # (a sheer-sided dome cut a moat around every base once eroded).
        bell = math('POWER', smooth(math('DIVIDE', vn.outputs["Distance"], size), 1.0, 0.0), 0.55)  # fuller, rounder shoulders
        return math('MULTIPLY', bell, math('ADD', 0.7, math('MULTIPLY', rnd.outputs[0], 0.6)))
    dome = math('MAXIMUM', haystack('F1', p2), haystack('F2', p2))
    mound_style = math('ADD', dome, math('ADD', math('MULTIPLY', tilt, 0.15), math('MULTIPLY', math('SUBTRACT', spur, 0.5), 0.03)))
    # Bend both sites together in units of mound spacing to avoid stretching small hills (D221).
    mound_scale = inp["Feature Scale"]
    mound_bend = noise(p, 'FBM', math('MULTIPLY', mound_scale, 0.72), 1.5, 0.48)
    mound_delta = N.new('ShaderNodeVectorMath')
    mound_delta.operation = 'SUBTRACT'
    L.new(mound_bend.outputs["Color"], mound_delta.inputs[0])
    mound_delta.inputs[1].default_value = (0.5, 0.5, 0.5)
    mound_shift = N.new('ShaderNodeVectorMath')
    mound_shift.operation = 'SCALE'
    L.new(mound_delta.outputs[0], mound_shift.inputs[0])
    L.new(math('DIVIDE', 0.94, math('MAXIMUM', mound_scale, 1.0)), mound_shift.inputs["Scale"])
    mound_sites = N.new('ShaderNodeVectorMath')
    mound_sites.operation = 'ADD'
    L.new(p2, mound_sites.inputs[0])
    L.new(mound_shift.outputs[0], mound_sites.inputs[1])
    clustered = math('MAXIMUM', haystack('F1', mound_sites.outputs[0]), haystack('F2', mound_sites.outputs[0]))
    # Vary prominence over several neighbors to leave low saddles between groups (D221).
    mound_region = noise(p, 'FBM', math('MULTIPLY', mound_scale, 0.52), 2.0, 0.5).outputs["Fac"]
    mound_weight = math('ADD', 0.38, math('MULTIPLY', smooth(mound_region, 0.32, 0.64), 0.84))
    clustered = math('ADD', math('MULTIPLY', clustered, mound_weight),
                     math('ADD', math('MULTIPLY', tilt, 0.15), math('MULTIPLY', math('SUBTRACT', spur, 0.5), 0.03)))
    bad_p = pick_field(inp["Style"], (wall_style, mound_style, clustered))
    badlands = math('ADD', badlands, math('MULTIPLY', math('SUBTRACT', bad_p, badlands), inp["Primary"]))
    # Hard: thin beds every so often up the wall (ledges) and a thin cap at the top (pinnacle tips).
    beds = smooth(math('ADD', math('MULTIPLY', math('SINE', math('MULTIPLY', bad_p, 44.0)), 0.5), 0.5), 0.86, 0.95)
    hard_bad = math('MAXIMUM', math('MULTIPLY', beds, 0.6), math('MULTIPLY', smooth(bad_p, 0.85, 0.95), 0.5))

    # Recipe 8, volcanic: overlapping lava-flow lobes on a broad gently sloping plain, a few cinder
    # cones (Craters of the Moon 1 m lidar, Pass 2: real relief is broad, ours was dotted cones on flat).
    # Each lobe is a tongue stretched down the plain's slope (+X): a low dome with a steep front a few
    # meters high and pressure ridges across its top; younger lobes lie over older ones.
    flow_v = N.new('ShaderNodeVectorMath')
    flow_v.operation = 'MULTIPLY'
    L.new(p, flow_v.inputs[0])
    flow_v.inputs[1].default_value = (0.6, 1.0, 1.0)  # 0.35 streaked the whole field one way (lidar streaks 5 vs 1.1)
    plain = math('ADD', math('MULTIPLY', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 0.3), 4.0, 0.6).outputs["Fac"], 2.2),  # 1.4, 2 octaves: too little broad relief (s64 2x real)
                 math('MULTIPLY', sep.outputs["X"], -0.3))  # a gentle regional slope; lobes and cones carry the relief (Mike: "I don't see anything")
    lobes = plain
    for sc, cut_at, tall in ((0.8, 0.52, 0.2), (1.3, 0.55, 0.14), (2.1, 0.57, 0.1), (3.4, 0.6, 0.07)):  # lower fronts: 64 m relief was 2x real
        ln = noise(flow_v.outputs[0], 'FBM', math('MULTIPLY', inp["Feature Scale"], sc), 3.0, 0.5).outputs["Fac"]
        front = smooth(ln, cut_at, cut_at + 0.03)  # flow front (0.012 stood too sharp: 1 m slope90 40 vs 25 real)
        dome = smooth(ln, cut_at, cut_at + 0.12)     # low rounded top behind it
        lobes = math('ADD', lobes, math('MULTIPLY', math('ADD', math('MULTIPLY', front, 0.6), math('MULTIPLY', dome, 0.4)), tall))
        # each lobe gets its own slice of the noise
        flow_shift = N.new('ShaderNodeVectorMath')
        flow_shift.operation = 'ADD'
        L.new(flow_v.outputs[0], flow_shift.inputs[0])
        flow_shift.inputs[1].default_value = (3.1, 7.7, 1.9)
        flow_v = flow_shift
    ridge_v = N.new('ShaderNodeVectorMath')  # pressure ridges run across the flow
    ridge_v.operation = 'MULTIPLY'
    L.new(p, ridge_v.inputs[0])
    ridge_v.inputs[1].default_value = (1.0, 0.3, 1.0)
    pressure = math('MULTIPLY', soft_ridge(noise(ridge_v.outputs[0], 'FBM', math('MULTIPLY', inp["Feature Scale"], 14.0), 2.0, 0.5)
                                           .outputs["Fac"], 0.2), 0.012)
    cells = N.new('ShaderNodeTexVoronoi')
    cells.voronoi_dimensions = '2D'
    cells.inputs["Randomness"].default_value = 0.6  # 1.0 put sites near cell edges and sliced cones into flat faces
    L.new(p2, cells.inputs["Vector"])
    L.new(math('MULTIPLY', inp["Feature Scale"], 2.5), cells.inputs["Scale"])
    cell_rand = N.new('FunctionNodeSeparateColor')
    L.new(cells.outputs["Color"], cell_rand.inputs[0])
    cone_here = smooth(cell_rand.outputs[0], 0.9, 0.92)  # a few cones, not a field of dots
    cone_r = math('ADD', 0.16, math('MULTIPLY', cell_rand.outputs[1], 0.12))  # each cone its own size; stays inside its cell (0.45 hit the edges)
    # Cinder cone (Mike, Pass 8: a smooth flat-topped stump): straight scoria flanks at the angle of repose,
    # a wide summit crater with a sharp rim, and radial rills and gullies down every flank (SP Crater,
    # Sunset Crater).
    u_c = math('DIVIDE', cells.outputs["Distance"], cone_r)  # 0 at the centre, 1 at the foot
    flank = math('MINIMUM', math('MULTIPLY', math('MAXIMUM', math('SUBTRACT', 1.0, u_c), 0.0), 1.55), 1.0)  # straight sides
    flank = math('MULTIPLY', flank, smooth(u_c, 1.0, 0.85))  # a short concave foot, no hard crease at the base
    cone = math('MULTIPLY', flank, math('DIVIDE', cone_r, 0.4))  # small cones are low; ~1:5 tall to wide
    cone_crater = math('MULTIPLY', smooth(u_c, 0.4, 0.15), math('MULTIPLY', math('DIVIDE', cone_r, 0.4), 0.45))  # wide, deep bowl
    site = N.new('ShaderNodeSeparateXYZ')
    L.new(cells.outputs["Position"], site.inputs[0])
    here2 = N.new('ShaderNodeSeparateXYZ')
    L.new(p2, here2.inputs[0])
    c_ang = math('ARCTAN2', math('SUBTRACT', here2.outputs["Y"], site.outputs["Y"]), math('SUBTRACT', here2.outputs["X"], site.outputs["X"]))
    rill_n = noise(vec(math('MULTIPLY', math('COSINE', c_ang), 3.0), math('MULTIPLY', math('SINE', c_ang), 3.0),
                       math('ADD', math('MULTIPLY', u_c, 0.8), math('MULTIPLY', cell_rand.outputs[2], 40.0))), 'FBM', 4.0, 3.0, 0.55).outputs["Fac"]
    rills = math('MULTIPLY', math('SUBTRACT', soft_ridge(rill_n, 0.25), 0.6),
                 math('MULTIPLY', math('MULTIPLY', smooth(u_c, 0.4, 0.55), smooth(u_c, 1.0, 0.8)), math('MULTIPLY', math('DIVIDE', cone_r, 0.4), 0.2)))
    cinder = math('MULTIPLY', math('ADD', math('SUBTRACT', cone, cone_crater), rills), cone_here)
    volcanic = math('ADD', math('ADD', lobes, pressure),
                    math('ADD', math('MULTIPLY', cinder, 0.45), math('MULTIPLY', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 30.0), 4.0, 0.6).outputs["Fac"], 0.012)))  # rough lava surface
    # Broken aa rubble on every flow (photo review, Craters of the Moon 1 m lidar: slope50 10 deg, ours 3.6 on
    # smooth flow tops): folded noise reads as jagged blocks and ridges down to a meter or two. Rock grain
    # can't do it here: it only starts below the shape's own detail, and this type isn't eroded.
    rubble = math('MULTIPLY', math('ADD', soft_ridge(noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 40.0), 8.0, 0.72).outputs["Fac"], 0.1),
                                       soft_ridge(noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 97.0), 7.0, 0.72).outputs["Fac"], 0.1)), 0.5)  # two scales: one made a spectrum spike
    volcanic = math('ADD', volcanic, math('MULTIPLY', math('SUBTRACT', rubble, 0.5), math('ADD', 0.03, math('MULTIPLY', inp["Roughness"], 0.12))))

    # Recipe 9, glacial valley (Pass 7, from Yosemite photos): a flat floor between sheer granite walls
    # that stand straight up from it and round over at an even rim (El Capitan, Half Dome); above the rim,
    # mountains with ridges every way; side valleys run down to the trough but stop at the rim, so they
    # hang high on the wall (Bridalveil, Yosemite Falls). Pass 4's walls borrowed the Mountains spines,
    # which ran parallel to the trough and pinched a second valley in beside it.
    axis = math('MULTIPLY', math('SUBTRACT', noise(vec(x, 0.0, seed_val), 'FBM', 2.2, 1.0, 0.5).outputs["Fac"], 0.5),
                math('ADD', math('MULTIPLY', inp["Warp"], 2.0), 0.9))  # the trough bends; Warp at its default ran it straight across (Pass 3 sheet)
    across = math('DIVIDE', math('ABSOLUTE', math('SUBTRACT', y, axis)),
                  math('ADD', 0.08, math('MULTIPLY', inp["P1"], 0.3)))  # P1 valley width; floor is across < 1
    # Wall: steepest at its foot, rounding over at the rim (1 - (1 - s)^2 over 0.35 of the half-width; Glacial 0.2).
    # A taller rim rising and falling, and a foot stepping out and in: sheer walls with buttresses, not a machined curtain (LG-093 c208, Mike).
    rim_h = math('MULTIPLY', math('ADD', 0.62, math('MULTIPLY', math('SUBTRACT', noise(vec(math('MULTIPLY', x, 3.0), seed_val, 5.1), 'FBM', 1.0, 1.0, 0.5).outputs["Fac"], 0.5), 1.0)), 2.0)
    w_side = math('SIGN', math('SUBTRACT', y, axis))
    w_push = math('MULTIPLY', math('SUBTRACT', noise(vec(math('MULTIPLY', x, 11.0), math('ADD', seed_val, math('MULTIPLY', w_side, 3.7)), 9.3), 'FBM', 1.0, 2.0, 0.5).outputs["Fac"], 0.5), 0.75)
    across_w = math('SUBTRACT', across, w_push)
    wall = erosion.wall_shape(math, across_w, rim_h, 0.2)  # the same formula carves Mountains' troughs in the erosion engine (LG-090); sheer over 0.2 here (LG-093)
    # Uplands: drained mountains beyond the rim, rising away from it.
    up = smooth(across, 1.35, 2.6)
    upland = math('MULTIPLY', math('MULTIPLY', mountains, up), 1.5)
    # Hanging valleys: side valleys at intervals along the trough, cut into the uplands but never below
    # the rim, so their floors end high on the wall.
    t_phase = math('ADD', math('MULTIPLY', x, math('MULTIPLY', inp["Feature Scale"], 1.6)),
                   math('MULTIPLY', math('SUBTRACT', noise(vec(x, y, seed_val), 'FBM', 3.0, 2.0, 0.5).outputs["Fac"], 0.5), 2.0))
    trib = math('POWER', math('SUBTRACT', 1.0, math('ABSOLUTE', math('SUBTRACT', math('MULTIPLY', math('FRACT', t_phase), 2.0), 1.0))), 3.0)
    upland = math('MULTIPLY', upland, math('SUBTRACT', 1.0, math('MULTIPLY', trib, math('MULTIPLY', smooth(across, 4.0, 1.4), 0.6))))
    glacial = math('ADD', math('ADD', wall, upland), math('MULTIPLY', base, 0.03))
    # Primary: the trough floor falls along the valley
    glacial = math('ADD', glacial, math('MULTIPLY', math('SUBTRACT', math('ADD', glacial, math('MULTIPLY', tilt, 0.8)), glacial), inp["Primary"]))
    hard_glacial = math('MAXIMUM', math('MULTIPLY', math('MULTIPLY', smooth(across_w, 0.98, 1.05), smooth(across_w, 1.5, 1.3)), 0.95),
                        math('MULTIPLY', smooth(across, 1.3, 1.6), 0.35))  # sheer granite walls; domes and uplands firm

    # Recipe 10, riverbed: a wide nearly flat gravel floor with braided channels running along X
    # (noise stretched along the flow), and banks rising at the sides.
    flow = N.new('ShaderNodeVectorMath')
    flow.operation = 'MULTIPLY'
    L.new(p, flow.inputs[0])
    flow.inputs[1].default_value = (0.25, 1.0, 1.0)
    braids = math('ADD', 0.8, math('MULTIPLY', inp["P1"], 3.2))  # P1 channel count
    braid_n = noise(flow.outputs[0], 'FBM', math('MULTIPLY', inp["Feature Scale"], braids), 3.0, 0.5,
                    warp_amount).outputs["Fac"]
    braid = smooth(math('ABSOLUTE', math('SUBTRACT', math('MULTIPLY', braid_n, 2.0), 1.0)), 0.0, 0.1)
    # Braids split and rejoin (photo review): a second, offset channel field; the bed is the lower of the
    # two, so channels cross, part around bars and merge again.
    flow2 = N.new('ShaderNodeVectorMath')
    flow2.operation = 'ADD'
    L.new(flow.outputs[0], flow2.inputs[0])
    flow2.inputs[1].default_value = (5.3, 2.1, 7.7)
    braid_n2 = noise(flow2.outputs[0], 'FBM', math('MULTIPLY', inp["Feature Scale"], math('MULTIPLY', braids, 1.4)), 3.0, 0.5).outputs["Fac"]
    braid2 = smooth(math('ABSOLUTE', math('SUBTRACT', math('MULTIPLY', braid_n2, 2.0), 1.0)), 0.0, 0.08)
    braid = math('MINIMUM', braid, math('ADD', braid2, 0.15))
    bank = smooth(math('ABSOLUTE', y), 0.32, 0.48)
    # Roughness: cobble and gravel texture on the bars and how ragged the channel edges are (it did little).
    gravel = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 12.0), detail, 0.6).outputs["Fac"], 0.5),
                  math('ADD', 0.01, math('MULTIPLY', inp["Roughness"], 0.35)))
    ragged = math('MULTIPLY', math('SUBTRACT', noise(flow.outputs[0], 'FBM', math('MULTIPLY', inp["Feature Scale"], math('MULTIPLY', braids, 6.0)), 2.0, 0.5)
                                   .outputs["Fac"], 0.5), math('MULTIPLY', inp["Roughness"], 0.5))
    riverbed = math('ADD', math('ADD', math('MULTIPLY', math('ADD', braid, ragged), 0.25), math('MULTIPLY', bank, 0.7)), gravel)
    # Primary: the whole bed falls down-valley
    riverbed = math('ADD', riverbed, math('MULTIPLY', math('SUBTRACT', math('ADD', riverbed, math('MULTIPLY', tilt, 0.4)), riverbed), inp["Primary"]))

    # Recipe 11, volcano: one hero volcano at the centre. Style picks the profile
    # (0 stratovolcano, 1 shield, 2 cinder cone, 3 caldera, 4 collapsed). P1 crater size, P2 steepness,
    # P3 gullies, P4 breach, P5 crater depth, P6 rim thickness. r runs 0 (centre) .. 1 (foot).
    style = inp["Style"]
    radius = math('DIVIDE', pick_float(style, (0.48, 0.5, 0.42, 0.5, 0.5)),
                  math('DIVIDE', inp["Feature Scale"], 1.5))
    # No real volcano is round (Mike, Pass 3): the summit sits off centre and the outline is lopsided,
    # both set by the seed, so flanks differ in length and steepness.
    lop_amt = pick_float(style, (0.6, 0.5, 0.12, 0.45, 0.6))  # cinder cones are nearly round
    # Always inside the landscape (Mike, Pass 8): past the size that fits, Volcano Size stops growing the
    # volcano, keeping its shape. Clipping the foot to the border instead squared the outline (Mike: "cube-like").
    margin = math('ADD', 0.03, math('MULTIPLY', inp["Warp"], 0.08))
    half_x = math('SUBTRACT', math('DIVIDE', size_x, math('MULTIPLY', ref, 2.0)), margin)
    half_y = math('SUBTRACT', math('DIVIDE', size_y, math('MULTIPLY', ref, 2.0)), margin)
    # Cap at 1.1x the half-width: every style's default size (radius 0.42-0.5) is under it, so defaults
    # are unchanged (a tighter cap shrank them and broke their realism checks); the lopsided bits past the
    # border fade out below (room).
    radius = math('MINIMUM', radius, math('MULTIPLY', math('MAXIMUM', math('MINIMUM', half_x, half_y), 0.05), 1.1))
    off_x = math('MULTIPLY', math('SUBTRACT', noise(vec(seed_val, 1.3, 0.0), 'FBM', 1.0, 0.0, 0.5).outputs["Fac"], 0.5), math('MULTIPLY', radius, math('MULTIPLY', lop_amt, 0.7)))
    off_y = math('MULTIPLY', math('SUBTRACT', noise(vec(seed_val, 4.7, 0.0), 'FBM', 1.0, 0.0, 0.5).outputs["Fac"], 0.5), math('MULTIPLY', radius, math('MULTIPLY', lop_amt, 0.7)))
    xo, yo = math('SUBTRACT', x, off_x), math('SUBTRACT', y, off_y)
    theta = math('ARCTAN2', yo, xo)
    lop = noise(vec(math('MULTIPLY', math('COSINE', theta), 1.1), math('MULTIPLY', math('SINE', theta), 1.1), math('ADD', seed_val, 2.2)),
                'FBM', 1.0, 0.0, 0.5).outputs["Fac"]  # one smooth octave: more made a scalloped flower outline
    d_round = math('DIVIDE', math('SQRT', math('ADD', math('MULTIPLY', xo, xo), math('MULTIPLY', yo, yo))), radius)
    # Lopsided at the foot, round at the summit (a wobbling crater rim looked scalloped).
    radius_t = math('MULTIPLY', radius, math('ADD', 1.0, math('MULTIPLY', math('MULTIPLY', math('SUBTRACT', lop, 0.5), lop_amt),
                                                                     smooth(d_round, 0.25, 0.85))))
    r = math('DIVIDE', math('SQRT', math('ADD', math('MULTIPLY', xo, xo), math('MULTIPLY', yo, yo))), radius_t)
    collapsed = pick_float(style, (0.0, 0.0, 0.0, 0.0, 1.0))
    exponent = math('ADD', pick_float(style, (0.6, 0.3, 0.7, 1.1, 0.6)),
                    math('MULTIPLY', inp["P2"], pick_float(style, (2.0, 0.6, 0.6, 1.0, 2.0))))
    crater_r = math('MULTIPLY', inp["P1"], pick_float(style, (0.4, 0.22, 0.6, 0.85, 0.9)))
    # No perfect circles (Mike): the crater edge wanders in and out, the rim rises and dips around it.
    rim_n = noise(vec(math('MULTIPLY', math('COSINE', theta), 1.6), math('MULTIPLY', math('SINE', theta), 1.6), math('ADD', seed_val, 7.7)),
                  'FBM', 1.0, 2.0, 0.55).outputs["Fac"]
    rim_h = noise(vec(math('MULTIPLY', math('COSINE', theta), 2.6), math('MULTIPLY', math('SINE', theta), 2.6), math('ADD', seed_val, 4.1)),
                  'FBM', 1.0, 2.0, 0.55).outputs["Fac"]
    crater_r = math('MULTIPLY', crater_r, math('ADD', 1.0, math('MULTIPLY', math('SUBTRACT', rim_n, 0.5), 0.4)))
    rim_w = math('ADD', 0.015, math('MULTIPLY', inp["P6"], 0.2))   # flat band of rim that always stays
    rim_out = math('MINIMUM', math('ADD', crater_r, rim_w), 0.95)
    # Flank starts at the outer edge of the rim, so the summit keeps its thickness.
    t = math('DIVIDE', math('MAXIMUM', math('SUBTRACT', r, rim_out), 0.0),
             math('MAXIMUM', math('SUBTRACT', 1.0, rim_out), 1e-3))
    flank = math('POWER', math('MAXIMUM', math('SUBTRACT', 1.0, t), 0.0), exponent)
    flank = math('MULTIPLY', flank, smooth(r, 1.05, 0.9))
    # Gullies: broad channels down the flank, fading out before the rim and at the foot.
    ring = noise(vec(math('MULTIPLY', math('COSINE', theta), 2.0), math('MULTIPLY', math('SINE', theta), 2.0),
                     math('ADD', math('MULTIPLY', r, 1.2), seed_val)), 'FBM', 2.0, 1.0, 0.5).outputs["Fac"]
    channel = math('SUBTRACT', 1.0, soft_ridge(ring, 0.15))
    on_flank = math('MULTIPLY', smooth(t, 0.0, 0.25), smooth(t, 1.0, 0.75))
    gully = math('MULTIPLY', math('MULTIPLY', channel, inp["P3"]),
                 math('MULTIPLY', on_flank, math('MULTIPLY', 0.18, pick_float(style, (1.0, 1.0, 0.3, 1.0, 1.0)))))
    cone_h = math('SUBTRACT', flank, gully)
    # Crater: steep walls down to a rough floor; P5 sets how deep.
    depth = math('MULTIPLY', inp["P5"], pick_float(style, (0.6, 0.35, 0.8, 0.85, 0.9)))
    u = math('DIVIDE', r, math('MAXIMUM', crater_r, 1e-3))
    bowl = math('SUBTRACT', 1.0, math('POWER', math('MINIMUM', u, 1.0), 4.0))
    floor_rough = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 12.0),
                                                          4.0, 0.6).outputs["Fac"], 0.5), 0.08)
    inside = math('SUBTRACT', 1.0, math('MULTIPLY', depth, math('ADD', bowl, math('MULTIPLY', floor_rough, bowl))))
    # Chutes and ribs down the inner walls, so the wall doesn't read as smooth concentric bands.
    chute = noise(vec(math('MULTIPLY', math('COSINE', theta), 9.0), math('MULTIPLY', math('SINE', theta), 9.0),
                      math('ADD', math('MULTIPLY', u, 1.5), seed_val)), 'FBM', 1.0, 3.0, 0.6).outputs["Fac"]
    in_wall = math('MULTIPLY', smooth(u, 0.45, 0.8), smooth(u, 1.02, 0.95))
    inside = math('SUBTRACT', inside, math('MULTIPLY', math('SUBTRACT', chute, 0.5), math('MULTIPLY', in_wall, math('MULTIPLY', depth, 0.35))))
    in_crater = smooth(r, crater_r, math('MULTIPLY', crater_r, 0.9))
    lip_c = math('ADD', crater_r, math('MULTIPLY', rim_w, 0.45))
    lip_w = math('ADD', math('MULTIPLY', rim_w, 0.6), 0.01)
    lip = math('MULTIPLY', math('EXPONENT', math('MULTIPLY', math('POWER', math('DIVIDE', math('SUBTRACT', r, lip_c), lip_w),
                                                                      2.0), -1.0)), math('MULTIPLY', 0.06, math('ADD', 0.2, math('MULTIPLY', rim_h, 1.6))))
    cone_h = math('ADD', cone_h, lip)
    shaped_cone = math('ADD', math('MULTIPLY', cone_h, math('SUBTRACT', 1.0, in_crater)),
                       math('MULTIPLY', inside, in_crater))
    # P7 Inner Cone (photo review): Caldera gets an island cinder cone off to one side of the floor, with
    # its own small summit crater (Wizard Island, Crater Lake); Strato a rounded, rubbly lava dome near the
    # middle (Mount St Helens). Other styles have none.
    in_off = pick_float(style, (0.12, 0.0, 0.0, 0.42, 0.0))
    in_size = pick_float(style, (0.38, 0.0, 0.0, 0.3, 0.0))
    in_tall = pick_float(style, (0.85, 0.0, 0.0, 1.0, 0.0))  # at P7 0.6: Wizard Island stands ~0.4-0.6 of the caldera depth
    in_ang = math('MULTIPLY', seed_val, 2.39)
    ix = math('SUBTRACT', math('DIVIDE', xo, radius_t), math('MULTIPLY', math('COSINE', in_ang), math('MULTIPLY', crater_r, in_off)))
    iy = math('SUBTRACT', math('DIVIDE', yo, radius_t), math('MULTIPLY', math('SINE', in_ang), math('MULTIPLY', crater_r, in_off)))
    ri = math('DIVIDE', math('SQRT', math('ADD', math('MULTIPLY', ix, ix), math('MULTIPLY', iy, iy))),
              math('MAXIMUM', math('MULTIPLY', crater_r, in_size), 1e-3))
    is_cal = pick_float(style, (0.0, 0.0, 0.0, 1.0, 0.0))
    cone_in = math('SUBTRACT', smooth(ri, 1.0, 0.0), math('MULTIPLY', smooth(ri, 0.3, 0.05), 0.3))  # cinder cone, small crater
    dome_in = math('POWER', math('MAXIMUM', math('SUBTRACT', 1.0, math('MULTIPLY', ri, ri)), 0.0), 0.6)  # round-shouldered dome
    in_shape = math('ADD', math('MULTIPLY', cone_in, is_cal), math('MULTIPLY', dome_in, math('SUBTRACT', 1.0, is_cal)))
    in_shape = math('ADD', in_shape, math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 30.0), 4.0, 0.6).outputs["Fac"], 0.5),
                                    math('MULTIPLY', smooth(ri, 1.0, 0.6), 0.25)))  # rubble
    inner_top = math('ADD', math('SUBTRACT', 1.0, depth), math('MULTIPLY', math('MULTIPLY', in_shape, math('MULTIPLY', depth, in_tall)), inp["P7"]))
    shaped_cone = math('ADD', shaped_cone, math('MULTIPLY', in_crater, math('MAXIMUM', math('SUBTRACT', inner_top, shaped_cone), 0.0)))
    # Breach (+X): a lava outflow. Inside a smooth-edged sector the volcano is capped by a ramp
    # that runs from the crater floor down to the foot, so the rim opens and the slope below drops.
    facing = math('DIVIDE', xo, math('MAXIMUM', math('MULTIPLY', r, radius_t), 1e-5))
    # Collapsed: the breach is a wide horseshoe amphitheater (St Helens 1980) whatever the Breach slider.
    breach_amt = math('MAXIMUM', inp["P4"], math('MULTIPLY', collapsed, 0.9))
    open_at = math('SUBTRACT', 1.0, math('MULTIPLY', breach_amt, 0.6))
    # The breach walls wander as they run downhill instead of two straight wedge edges (Mike).
    edge_w = math('MULTIPLY', math('SUBTRACT', noise(vec(math('MULTIPLY', r, 3.5), math('MULTIPLY', yo, 4.0), math('ADD', seed_val, 2.9)),
                                                     'FBM', 1.0, 2.0, 0.55).outputs["Fac"], 0.5), 0.45)
    open_at = math('ADD', open_at, edge_w)
    sector = math('MULTIPLY', smooth(facing, open_at, math('ADD', open_at, 0.13)), smooth(breach_amt, 0.0, 0.05))  # 0.18: a smooth sloping plane; 0.1 a sheer sheet
    floor_top = math('SUBTRACT', 1.0, depth)
    ramp = math('MULTIPLY', floor_top, math('POWER', math('MAXIMUM', math('SUBTRACT', 1.0,
                                       math('DIVIDE', math('MAXIMUM', math('SUBTRACT', r, crater_r), 0.0),
                                            math('MAXIMUM', math('SUBTRACT', 1.0, crater_r), 1e-3))), 0.0), 1.3))
    # Meandering lava/debris channels down the breach floor, plus rubble, so it isn't a clean ramp.
    wander_b = math('MULTIPLY', math('SUBTRACT', noise(vec(math('MULTIPLY', r, 4.0), seed_val, 1.3), 'FBM', 1.0, 2.0, 0.5).outputs["Fac"], 0.5), 0.5)
    b_chan = noise(vec(math('MULTIPLY', math('ADD', math('DIVIDE', yo, math('MAXIMUM', radius, 1e-3)), wander_b), 5.0),
                       math('MULTIPLY', r, 1.5), math('ADD', seed_val, 6.1)), 'FBM', 1.0, 1.0, 0.5).outputs["Fac"]
    b_cut = math('MULTIPLY', smooth(soft_ridge(b_chan, 0.15), 0.75, 1.0), math('MULTIPLY', floor_top, 0.07))
    b_rub = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 10.0), 4.0, 0.6).outputs["Fac"], 0.5),
                 math('MULTIPLY', floor_top, 0.08))
    ramp = math('ADD', math('SUBTRACT', ramp, math('MULTIPLY', b_cut, smooth(r, crater_r, math('ADD', crater_r, 0.1)))), b_rub)
    # Talus: rockfall from the walls banks up along the breach floor's edges.
    ramp = math('ADD', ramp, math('MULTIPLY', math('MULTIPLY', smooth(facing, math('ADD', open_at, 0.35), math('ADD', open_at, 0.08)), smooth(facing, open_at, math('ADD', open_at, 0.1))),
                                  math('MULTIPLY', floor_top, 0.12)))
    capped = math('MINIMUM', shaped_cone, ramp)
    breached = math('ADD', math('MULTIPLY', shaped_cone, math('SUBTRACT', 1.0, sector)), math('MULTIPLY', capped, sector))
    # Breach walls (Mike, Pass 8: smooth planes down each side): steep rock cut by gullies that run
    # straight down the wall, deepest where the wall is tallest, with crags breaking the edge.
    wall_band = math('MULTIPLY', math('MULTIPLY', sector, math('SUBTRACT', 1.0, sector)), 4.0)
    wall_h = math('MAXIMUM', math('SUBTRACT', shaped_cone, capped), 0.0)
    # The wall runs out along r, so gullies down its face are stripes along r (a fixed facing would run them along the wall).
    w_groove = soft_ridge(noise(vec(math('MULTIPLY', r, 14.0), math('MULTIPLY', facing, 3.0), math('ADD', seed_val, 8.3)), 'FBM', 1.0, 3.0, 0.55).outputs["Fac"], 0.2)
    w_crag = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 14.0), 4.0, 0.62).outputs["Fac"]
    w_tex = math('ADD', math('MULTIPLY', math('SUBTRACT', w_groove, 0.6), 0.5), math('MULTIPLY', math('SUBTRACT', w_crag, 0.5), 0.35))
    breached = math('ADD', breached, math('MULTIPLY', w_tex, math('MULTIPLY', math('MULTIPLY', wall_band, wall_h), math('ADD', 0.6, math('MULTIPLY', inp["Roughness"], 1.0)))))
    crag = soft_ridge(noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 9.0), 5.0, 0.6).outputs["Fac"], 0.3)
    near_top = math('MULTIPLY', smooth(t, 0.45, 0.0), smooth(r, math('MULTIPLY', crater_r, 0.85), crater_r))
    rocky = math('MULTIPLY', math('SUBTRACT', crag, 0.5), math('MULTIPLY', near_top, 0.07))
    # Collapsed: hummocky avalanche debris spreads out below the breach.
    hummocks = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 7.0), 2.0, 0.5).outputs["Fac"]
    debris = math('MULTIPLY', math('MULTIPLY', smooth(facing, 0.3, 0.7), math('MULTIPLY', smooth(r, 0.55, 0.85), smooth(r, 1.6, 1.15))),
                  math('MULTIPLY', math('ADD', 0.04, math('MULTIPLY', smooth(hummocks, 0.45, 0.7), 0.08)), collapsed))
    # Roughness: crags near the summit and rubbly flanks (it only moved a faint 4% noise before; Mike).
    v_rough = math('ADD', 0.2, math('MULTIPLY', inp["Roughness"], 2.2))
    rubble = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 4.0), 5.0, 0.62).outputs["Fac"], 0.5),
                  math('MULTIPLY', math('MULTIPLY', smooth(r, 1.15, 0.9), smooth(r, 0.0, 0.2)), 0.13))
    ground = math('MULTIPLY', base, math('MULTIPLY', 0.04, v_rough))
    above = math('ADD', math('ADD', breached, math('MULTIPLY', math('ADD', rocky, rubble), v_rough)), debris)
    # Never below the surrounding ground (Mike, Pass 8: deep gullies and rubble at the foot dug under the
    # plain, and a low Peak Sharpness stretched those dips into long needles hanging under the base).
    above = math('MAXIMUM', above, 0.0)
    # And always inside the landscape: whatever reaches past the foot (collapse debris) fades out before
    # the border, as the foot itself does (radius cap above).
    room = math('MINIMUM', math('SUBTRACT', half_x, math('ABSOLUTE', x)), math('SUBTRACT', half_y, math('ABSOLUTE', y)))
    above = math('MULTIPLY', above, smooth(room, 0.0, margin))
    volcano = math('ADD', above, ground)

    # Recipe 12, craters: an impact-cratered surface, tuned against LROC 2 m elevation of the Moon
    # (Linne, Apollo 14 and 16; docs/REALISM.md). P1 count, P2 size, P3 surface age, P4 variety.
    # Heights are built in true proportion (normalised-position units), so depth/diameter holds:
    # fresh craters 0.2 deep, rim 0.035 D, worn ones 0.03. Each crater has its own age; Age shifts the
    # mix, so an old surface is mostly soft "ghost" craters with a few fresh ones, as on the Moon.
    # Each point sees its two nearest crater sites (Voronoi F1, F2); the nearest cuts into the other.
    density = math('ADD', 0.03, math('MULTIPLY', inp["P1"], 0.97))  # share of sites that get a crater
    # Wear spread: fresh-crater share ~70% at Age 0, ~5% at 0.6 (the Apollo fields), ~1% at 1.
    age_k = math('MULTIPLY', 0.36, math('EXPONENT', math('MULTIPLY', inp["P3"], 4.9)))
    regolith = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 12.0), detail,
                     math('ADD', 0.4, math('MULTIPLY', inp["Roughness"], 0.25))).outputs["Fac"]
    rolling = noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 0.6), 3.0, 0.5).outputs["Fac"]
    rolling = math('MULTIPLY', math('SUBTRACT', rolling, 0.5), 0.08)
    # Crater relief builds up on its own and the rolling ground is added last: erasing toward zero
    # then only removes older crater relief, never cuts a step into the slope.
    surface = math('MULTIPLY', math('SUBTRACT', regolith, 0.5), math('ADD', 0.0005, math('MULTIPLY', inp["Roughness"], 0.002)))

    def crater_layer(h, scale, old_bias, detailed):
        prev = None  # the second-nearest crater's relief, which the nearest one cuts into
        for feature in ('F2', 'F1'):  # nearest site last, so it sits on top
            cells = N.new('ShaderNodeTexVoronoi')
            cells.voronoi_dimensions = '2D'
            cells.feature = feature
            cells.inputs["Randomness"].default_value = 0.8
            L.new(p2, cells.inputs["Vector"])
            L.new(scale, cells.inputs["Scale"])
            rnd = N.new('FunctionNodeSeparateColor')
            L.new(cells.outputs["Color"], rnd.inputs[0])
            r_size, r_keep, r_shape = rnd.outputs[0], rnd.outputs[1], rnd.outputs[2]
            exists = smooth(r_keep, math('ADD', density, 0.02), density)
            # This crater's wear: 0 fresh .. 1 a ghost. Older layers (bigger craters) lean old.
            u = math('FRACT', math('MULTIPLY', math('ADD', r_size, r_shape), 31.7))
            wear = math('SUBTRACT', 1.0, math('POWER', math('SUBTRACT', 1.0, u), age_k))
            bias = math('MULTIPLY', old_bias, math('ADD', 0.3, math('MULTIPLY', inp["P3"], 0.7)))
            wear = math('ADD', bias, math('MULTIPLY', wear, math('SUBTRACT', 1.0, bias)))
            fresh = math('SUBTRACT', 1.0, wear)
            # Vector from the crater centre. Voronoi "Position" is in input space, so measure there.
            rel = N.new('ShaderNodeVectorMath')
            rel.operation = 'SUBTRACT'
            L.new(p2, rel.inputs[0])
            L.new(cells.outputs["Position"], rel.inputs[1])
            here = N.new('ShaderNodeVectorMath')
            here.operation = 'SCALE'
            L.new(rel.outputs[0], here.inputs[0])
            L.new(scale, here.inputs["Scale"])
            rs = N.new('ShaderNodeSeparateXYZ')
            L.new(here.outputs[0], rs.inputs[0])
            ang = math('MULTIPLY', r_shape, 6.2832)
            ca, sa = math('COSINE', ang), math('SINE', ang)
            lx = math('ADD', math('MULTIPLY', rs.outputs[0], ca), math('MULTIPLY', rs.outputs[1], sa))
            ly = math('SUBTRACT', math('MULTIPLY', rs.outputs[1], ca), math('MULTIPLY', rs.outputs[0], sa))
            # Nearly all craters are round; a rare low-angle impact makes a clear oval.
            f1 = math('FRACT', math('MULTIPLY', r_shape, 3.7))
            ly = math('MULTIPLY', ly, math('ADD', math('ADD', 1.0, math('MULTIPLY', f1, 0.06)),
                                          math('MULTIPLY', smooth(f1, 0.94, 0.98), 0.5)))
            dist = math('SQRT', math('ADD', math('MULTIPLY', lx, lx), math('MULTIPLY', ly, ly)))
            size = math('MULTIPLY', math('ADD', 0.14, math('MULTIPLY', inp["P2"], 0.14)),
                        math('ADD', 0.45, math('MULTIPLY', r_size, 0.55)))
            d = math('DIVIDE', dist, size)
            radius = math('DIVIDE', size, scale)  # crater radius in normalised units
            # Real-size diameter decides simple bowl vs complex crater (Moon: over ~15 km).
            complex_ = smooth(math('MULTIPLY', math('MULTIPLY', radius, ref), 2.0), 12000.0, 20000.0)
            # depth/diameter: 0.2 fresh (Linne 0.205), complex craters shallower, worn ones ~0.03.
            dd = math('MULTIPLY', math('SUBTRACT', 0.2, math('MULTIPLY', complex_, 0.11)),
                      math('SUBTRACT', 1.0, math('MULTIPLY', wear, 0.85)))
            dd = math('MULTIPLY', dd, math('ADD', 0.85, math('MULTIPLY', math('FRACT', math('MULTIPLY', r_size, 7.3)), 0.3)))
            rim_h = math('MULTIPLY', 0.035, math('POWER', fresh, 1.5))
            # Fresh: small flat floor, straight ~32 deg walls, rounded crest, ejecta falling off as d^-4.
            fresh_in = math('SUBTRACT', rim_h, math('MULTIPLY', math('ADD', dd, rim_h),
                                                    math('SUBTRACT', 1.0, smooth(d, 0.12, 1.0))))
            # Complex: flat floor out to half the radius and a central peak.
            floor_cut = math('ADD', math('MULTIPLY', dd, -1.0), math('MULTIPLY', smooth(d, 0.45, 1.0), math('ADD', dd, rim_h)))
            peak = math('MULTIPLY', math('EXPONENT', math('MULTIPLY', math('POWER', math('DIVIDE', d, 0.15), 2.0), -1.0)),
                        math('MULTIPLY', dd, 0.45))
            complex_in = math('ADD', floor_cut, peak)
            fresh_in = math('ADD', fresh_in, math('MULTIPLY', complex_, math('SUBTRACT', complex_in, fresh_in)))
            apron = math('MULTIPLY', math('MULTIPLY', rim_h, math('POWER', math('MAXIMUM', d, 1.0), -4.0)), smooth(d, 2.2, 1.6))
            if detailed:
                theta = math('ARCTAN2', ly, lx)
                # Hummocky ejecta and a slightly uneven rim on fresh craters; faint talus streaks on walls.
                ring_v = vec(math('MULTIPLY', math('COSINE', theta), 2.5), math('MULTIPLY', math('SINE', theta), 2.5),
                             math('ADD', math('MULTIPLY', d, 2.0), math('MULTIPLY', r_size, 53.0)))
                lumps = math('SUBTRACT', noise(ring_v, 'FBM', 1.0, 3.0, 0.55).outputs["Fac"], 0.5)
                apron = math('MULTIPLY', apron, math('ADD', 1.0, math('MULTIPLY', lumps, 1.2)))
                streak_v = vec(math('MULTIPLY', math('COSINE', theta), 7.0), math('MULTIPLY', math('SINE', theta), 7.0),
                               math('MULTIPLY', r_size, 41.0))
                streaks = math('SUBTRACT', noise(streak_v, 'FBM', 1.0, 2.0, 0.5).outputs["Fac"], 0.5)
                wall = math('MULTIPLY', smooth(d, 0.3, 0.6), smooth(d, 1.0, 0.85))
                fresh_in = math('ADD', fresh_in, math('MULTIPLY', math('MULTIPLY', streaks, wall), math('MULTIPLY', dd, math('MULTIPLY', fresh, 0.12))))
            fresh_prof = math('ADD', fresh_in, math('MULTIPLY', math('SUBTRACT', apron, fresh_in), smooth(d, 0.98, 1.02)))
            # Worn: diffusion leaves a wide, soft dish with no rim.
            worn_prof = math('MULTIPLY', math('MULTIPLY', dd, -1.0), math('SUBTRACT', 1.0, smooth(d, 0.0, 1.35)))
            prof = math('ADD', fresh_prof, math('MULTIPLY', wear, math('SUBTRACT', worn_prof, fresh_prof)))
            profile = math('MULTIPLY', math('MULTIPLY', prof, math('MULTIPLY', radius, 2.0)), exists)
            if prev is None:
                prev = profile
                continue
            # Overprint within the layer only: a smaller crater landing on a bigger one is carved into
            # its floor or wall (added), it doesn't flatten a disc into it.
            erase = math('MULTIPLY', smooth(d, 1.05, 0.75), math('MULTIPLY', exists, math('SUBTRACT', 0.9, math('MULTIPLY', wear, 0.6))))
            h = math('ADD', h, math('ADD', math('MULTIPLY', prev, math('SUBTRACT', 1.0, erase)), profile))
        return h

    # Variety spreads the layers apart in size: 0 = all similar, 1 = basins down to pinpricks.
    # Equal site density per layer gives the Moon's size spread, N(>D) ~ D^-2.
    spread = math('ADD', 0.15, math('MULTIPLY', inp["P4"], 0.85))
    count = math('MULTIPLY', inp["Feature Scale"], 1.25)
    craters = surface
    for mult, old_bias, detailed in ((0.35, 0.35, True), (1.0, 0.15, True), (3.0, 0.0, False), (9.0, 0.0, False),
                                     (27.0, 0.0, False), (81.0, 0.0, False)):
        craters = crater_layer(craters, math('MULTIPLY', count, math('POWER', mult, spread)), old_bias, detailed)
    craters = math('ADD', craters, rolling)

    recipes = (hills, mountains, dunes, seabed, cliffs, canyon, mesa, badlands, volcanic, glacial, riverbed, volcano,
               craters)
    # One group per recipe: only the chosen recipe is wired to the output, so Blender never
    # evaluates the other twelve (an Index Switch over fields evaluated them all, ~35% slower).
    chosen = recipes[min(max(recipe, 0), len(recipes) - 1)]
    # Universal anti-alias: blur the heights over 2 neighbouring points before stretching to Height,
    # so no feature is sharper than the mesh can draw and Height stays the exact relief.
    aa = N.new('GeometryNodeBlurAttribute')
    aa.data_type = 'FLOAT'
    L.new(chosen, aa.inputs["Value"])
    # Edge rounding is a real width, the same at every detail level: Preview's 2-point bevel
    # (2 x size / 512), capped at 2 m, never under 2 points. A fixed 2 points shrank the bevel 4x
    # at Final, so steep canyon benches folded into pinched creases (Mike, 2026-10-23).
    bevel_m = math('MINIMUM', math('DIVIDE', math('MULTIPLY', ref, 2.0), 512.0), 2.0)
    aa_iter = N.new('FunctionNodeFloatToInt')
    aa_iter.rounding_mode = 'ROUND'
    L.new(math('MINIMUM', math('MAXIMUM', math('DIVIDE', bevel_m, spacing), 2.0), 16.0), aa_iter.inputs[0])
    L.new(aa_iter.outputs[0], aa.inputs["Iterations"])
    raw = aa.outputs[0]

    # Stretch to 0..1 across this landscape, so Height is the true relief whatever the recipe.
    stats = N.new('GeometryNodeAttributeStatistic')
    stats.data_type = 'FLOAT'
    stats.domain = 'POINT'
    L.new(grid.outputs["Mesh"], stats.inputs["Geometry"])
    L.new(raw, stats.inputs["Attribute"])
    L.new(inner, stats.inputs["Selection"])  # Height is the relief of the landscape, not of its padding
    lo, hi = stats.outputs["Min"], stats.outputs["Max"]
    unit = math('DIVIDE', math('SUBTRACT', raw, lo), math('MAXIMUM', math('SUBTRACT', hi, lo), 1e-6))
    if recipe in (1, 4, 5, 6, 7):  # Terraces (M3 step 3.3, D74): Mountains, Cliffs, Canyon, Mesa, Badlands
        # Rock layers: each step is a flat-ish bench, then a short steep rise (frac^p), the layers dip with
        # Tilt and wander a little so the benches aren't machined; Strength blends from the plain shape.
        # Applied to the shape before erosion, so erosion breaks the steps up.
        t_wob = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 2.0), 2.0, 0.5).outputs["Fac"], 0.5), 0.35)
        t_dip = math('MULTIPLY', math('ADD', x, math('MULTIPLY', y, 0.4)), math('MULTIPLY', inp["Terrace Tilt"], 3.0))
        t_lv = math('ADD', math('ADD', math('MULTIPLY', unit, inp["Terraces"]), t_dip), t_wob)
        t_step = math('ADD', math('FLOOR', t_lv), math('POWER', math('FRACT', t_lv), math('ADD', 1.0, math('MULTIPLY', inp["Terrace Strength"], 7.0))))
        t_unit = math('DIVIDE', math('SUBTRACT', t_step, math('ADD', t_dip, t_wob)), math('MAXIMUM', inp["Terraces"], 1.0))
        unit = math('ADD', unit, math('MULTIPLY', math('SUBTRACT', t_unit, unit), inp["Terrace Strength"]))  # across the whole slider (0.15 saturated it)
        unit = math('MINIMUM', math('MAXIMUM', unit, 0.0), 1.0)
    if recipe == 5:
        # Flat tread, talus slope, hard-capped sheer cliff per layer: the recipe's ramps had no benches (Mike, LG-093 c210, c212).
        cb_w = math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', math('MULTIPLY', inp["Feature Scale"], 2.6), 2.0, 0.5).outputs["Fac"], 0.5), 0.6)
        cb_lv = math('ADD', math('MULTIPLY', unit, layers), cb_w)
        cb_f = math('FRACT', cb_lv)
        cb_ts = math('MINIMUM', math('MAXIMUM', math('DIVIDE', math('SUBTRACT', cb_f, 0.35), 0.59), 0.0), 1.0)
        cb_step = math('ADD', math('FLOOR', cb_lv), math('ADD', math('MULTIPLY', cb_ts, 0.65), math('MULTIPLY', smooth(cb_f, 0.94, 1.0), 0.35)))
        cb_k = smooth(cb_slope, 0.2, 0.45)  # full benches on walls over about 24 deg, none under 11 (c212)
        unit = math('ADD', unit, math('MULTIPLY', math('SUBTRACT', math('MINIMUM', math('MAXIMUM', math('DIVIDE', math('SUBTRACT', cb_step, cb_w), layers), 0.0), 1.0), unit), cb_k))
        hard_canyon = math('MAXIMUM', hard_canyon, math('MULTIPLY', math('MAXIMUM', math('GREATER_THAN', cb_f, 0.94), math('LESS_THAN', cb_f, 0.03)), cb_k))
    # Peak Sharpness: above 1, unit^s (pointy tops, flatter lows). Below 1, 1 - (1 - unit)^(1/s) (rounded tops,
    # full lows): unit^s has an infinite slope at 0, so at s 0.25 a 1% dip in the ground became ~30% of
    # the Height and hung under the landscape as needles (Mike, Pass 8). Both are plain unit at s = 1.
    sharp_hi = math('POWER', unit, inp["Sharpness"])
    sharp_lo = math('SUBTRACT', 1.0, math('POWER', math('MAXIMUM', math('SUBTRACT', 1.0, unit), 0.0), math('DIVIDE', 1.0, math('MAXIMUM', inp["Sharpness"], 0.05))))
    lo_side = math('LESS_THAN', inp["Sharpness"], 1.0)
    shaped = math('ADD', math('MULTIPLY', sharp_lo, lo_side), math('MULTIPLY', sharp_hi, math('SUBTRACT', 1.0, lo_side)))
    base_geo = grid.outputs["Mesh"]
    if recipe in HR_RECIPES:
        # Hard-rock map and bedrock structure, only while erosion samples or is off: a lazy switch skips the slope pass on the eroded mesh (LG-079 Log).
        hr_need = N.new('GeometryNodeSwitch')
        hr_need.input_type = 'GEOMETRY'
        L.new(math('MAXIMUM', math('GREATER_THAN', inp["Pad Cells"], 0.5), math('LESS_THAN', inp["Erosion"], 0.999)), hr_need.inputs["Switch"])
        L.new(base_geo, hr_need.inputs["False"])
        # Slope of the big shape, not its texture: 3 blur rounds, then the normal (REVIEW-realism-2026-11 appendix, hard_mountains).
        hr_blur = N.new('GeometryNodeBlurAttribute')
        hr_blur.data_type = 'FLOAT'
        hr_blur.inputs["Iterations"].default_value = 3
        L.new(math('MULTIPLY', shaped, math('MULTIPLY', inp["Height"], ref)), hr_blur.inputs["Value"])
        hr_up = N.new('GeometryNodeSetPosition')
        L.new(base_geo, hr_up.inputs["Geometry"])
        L.new(vec(0.0, 0.0, hr_blur.outputs["Value"]), hr_up.inputs["Offset"])
        hr_cap = N.new('GeometryNodeCaptureAttribute')
        hr_cap.domain = 'POINT'
        hr_cap.capture_items.new('FLOAT', "Steep")
        L.new(hr_up.outputs[0], hr_cap.inputs["Geometry"])
        hr_nrm = N.new('ShaderNodeSeparateXYZ')
        L.new(N.new('GeometryNodeInputNormal').outputs[0], hr_nrm.inputs[0])
        L.new(smooth(hr_nrm.outputs["Z"], 0.9135, 0.788), hr_cap.inputs["Steep"])  # 24 to 38 deg
        hr_flat = N.new('GeometryNodeSetPosition')  # back to the flat grid: the shape goes on as an offset below
        L.new(hr_cap.outputs["Geometry"], hr_flat.inputs["Geometry"])
        hr_at = N.new('ShaderNodeSeparateXYZ')
        L.new(N.new('GeometryNodeInputPosition').outputs[0], hr_at.inputs[0])
        L.new(vec(hr_at.outputs["X"], hr_at.outputs["Y"], 0.0), hr_flat.inputs["Position"])
        L.new(hr_flat.outputs[0], hr_need.inputs["True"])
        base_geo = hr_need.outputs[0]

        def hr_noise(scale):
            """One octave of Perlin, stretched to about the spread of the prototype's value noise (0..1)."""
            return math('MINIMUM', math('MAXIMUM', math('ADD', math('MULTIPLY', math('SUBTRACT', noise(p, 'FBM', scale, 0.0, 0.5).outputs["Fac"], 0.5), HR_STRETCH), 0.5), 0.0), 1.0)

        def hr_ridged(scale, octaves, gain):
            """Ridged multifractal, each octave weighted by the one above (Musgrave; review appendix)."""
            out, amp, w, tot = 0.0, 1.0, 1.0, 0.0
            for o in range(octaves):
                r = math('SUBTRACT', 1.0, math('ABSOLUTE', math('SUBTRACT', math('MULTIPLY', hr_noise(scale * 2 ** o), 2.0), 1.0)))
                r = math('MULTIPLY', math('MULTIPLY', r, r), w)
                out, tot = math('ADD', out, math('MULTIPLY', r, amp)), tot + amp
                w, amp = math('MINIMUM', math('MULTIPLY', r, 2.0), 1.0), amp * gain
            return math('DIVIDE', out, tot)

        hr_lith = math('ADD', 0.55, math('MULTIPLY', smooth(hr_noise(5.0), 0.3, 0.7), 0.45))  # rock type patches, 1/5 of the width
        hr_rock = math('MULTIPLY', math('MULTIPLY', math('MAXIMUM', hr_cap.outputs["Steep"], math('MULTIPLY', smooth(shaped, 0.55, 0.85), 0.6)),
                                              smooth(shaped, 0.25, 0.55)), hr_lith)
        hr_dip = math('ADD', math('ADD', math('MULTIPLY', pm.outputs["X"], 2.5), math('MULTIPLY', pm.outputs["Y"], 1.2)), math('MULTIPLY', math('SUBTRACT', hr_noise(6.0), 0.5), 1.2))
        # Ridged blocks at 1/12, 1/24 and 1/48 of the width, then dipping strata steps (Gaea Rugged and Stratify; REVIEW-realism-2026-11 S2).
        hr_z = math('ADD', shaped, math('MULTIPLY', hr_rock, math('MULTIPLY', math('SUBTRACT', hr_ridged(12.0, 3, 0.55), 0.45), HR_RUGGED)))
        hr_lv = math('ADD', math('MULTIPLY', hr_z, HR_BEDS), hr_dip)
        hr_zs = math('DIVIDE', math('SUBTRACT', math('ADD', math('FLOOR', hr_lv), math('POWER', math('FRACT', hr_lv), 5.0)), hr_dip), HR_BEDS)
        hr_shaped = math('ADD', hr_z, math('MULTIPLY', math('SUBTRACT', hr_zs, hr_z), math('MULTIPLY', hr_rock, HR_STRATA)))
        # Soft beds about one in three, soft joints in the valleys of a ridged noise at 1/23 of the width (Voronoi borders drew a polygon net).
        hr_band = N.new('ShaderNodeTexWhiteNoise')
        hr_band.noise_dimensions = '1D'
        L.new(math('ADD', math('FLOOR', hr_lv), math('MULTIPLY', seed_val, 13.7)), hr_band.inputs["W"])
        hr_bed = math('ADD', HR_SOFT[0], math('MULTIPLY', math('GREATER_THAN', hr_band.outputs["Value"], 0.33), 1.0 - HR_SOFT[0]))
        hr_joint = math('ADD', HR_SOFT[1], math('MULTIPLY', smooth(hr_ridged(23.3, 2, 0.5), 0.06, 0.22), 1.0 - HR_SOFT[1]))
        hr_sw = []
        for off, on in ((shaped, hr_shaped), (0.0, math('MINIMUM', math('MULTIPLY', math('MULTIPLY', hr_rock, hr_bed), hr_joint), 1.0))):
            sw = N.new('GeometryNodeSwitch')  # the same lazy switch: no noise evaluated on the finished mesh
            sw.input_type = 'FLOAT'
            L.new(hr_need.inputs["Switch"].links[0].from_socket, sw.inputs["Switch"])
            if isinstance(off, float):
                sw.inputs["False"].default_value = off
            else:
                L.new(off, sw.inputs["False"])
            L.new(on, sw.inputs["True"])
            hr_sw.append(sw.outputs[0])
        shaped, hard_rock = hr_sw
    z = math('MULTIPLY', shaped, math('MULTIPLY', inp["Height"], ref))
    # Erosion (R6): the engine's eroded heights, stored per landscape as an image across the
    # landscape (in units of Height), blended in here so rock grain stays live on top (D54).
    # Absolute, not a change: adding a change to a separately sampled shape left pits.
    at = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('GeometryNodeInputPosition').outputs[0], at.inputs[0])
    # Vertex i of n lands on texel centre (i + 0.5) / n, so the map is read exactly where it was
    # computed (resampling it in Python broke 1-cell diagonal channels into chains of pits).
    info = N.new('GeometryNodeImageInfo')
    L.new(inp["Erosion Map"], info.inputs["Image"])
    tex_w = math('MAXIMUM', info.outputs["Width"], 2.0)
    tex_h = math('MAXIMUM', info.outputs["Height"], 2.0)

    def texel(coord, size, count):
        frac = math('ADD', math('DIVIDE', coord, size), 0.5)
        return math('DIVIDE', math('ADD', math('MULTIPLY', frac, math('SUBTRACT', count, 1.0)), 0.5), count)

    def er_read(x, y):
        """The erosion map's channels at (x, y) in meters."""
        er_tex = N.new('GeometryNodeImageTexture')
        er_tex.interpolation = 'Cubic'  # no crease at every texel (5.7 m spectral spike, Pass 2); floors are wide enough now not to fill into pits
        er_tex.extension = 'EXTEND'
        L.new(inp["Erosion Map"], er_tex.inputs["Image"])
        L.new(vec(texel(x, size_x, tex_w), texel(y, size_y, tex_h), 0.0), er_tex.inputs["Vector"])
        er_c = N.new('FunctionNodeSeparateColor')
        L.new(er_tex.outputs["Color"], er_c.inputs[0])
        return er_c

    er_m = math('MULTIPLY', inp["Height"], ref)  # the map is in units of Height

    def er_ring(x, y, r, dirs):
        """Eroded heights (m) at r times each direction (dx, dy) from (x, y)."""
        return [math('MULTIPLY', er_read(math('ADD', x, math('MULTIPLY', r, dx)), math('ADD', y, math('MULTIPLY', r, dy))).outputs[0], er_m)
                for dx, dy in dirs]

    AXES = ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0))
    DIAGS = ((0.7071, 0.7071), (-0.7071, -0.7071), (0.7071, -0.7071), (-0.7071, 0.7071))
    er_r = er_read(at.outputs["X"], at.outputs["Y"])
    eroded_z = math('MULTIPLY', er_r.outputs[0], er_m)
    z = math('ADD', z, math('MULTIPLY', math('SUBTRACT', eroded_z, z), inp["Erosion"]))
    cr_type = recipe in CR_RECIPES
    if cr_type:
        # Crest sharpen (LG-086): round tops of radius Rc become 50 deg tents, before the normals so the breakup covers them.
        cr_big = math('MINIMUM', inp["Block Size"], math('DIVIDE', ref, 32.0))  # shrinks with the breakup on small landscapes
        cr_s = 0.0
        for cr_rel in CR_RINGS:
            cr_r = math('MULTIPLY', cr_big, cr_rel)
            cr_h = er_ring(at.outputs["X"], at.outputs["Y"], cr_r, AXES + DIAGS)
            # Mean of the axis pairs and the diagonal pairs (a diagonal pair spans r x sqrt 2 along each axis; LG-086 cp2 Log).
            cr_gx = math('DIVIDE', math('ADD', math('SUBTRACT', cr_h[0], cr_h[1]), math('MULTIPLY', math('ADD', math('SUBTRACT', cr_h[4], cr_h[5]), math('SUBTRACT', cr_h[6], cr_h[7])), 0.7071)),
                         math('MULTIPLY', cr_r, 4.0))
            cr_gy = math('DIVIDE', math('ADD', math('SUBTRACT', cr_h[2], cr_h[3]), math('MULTIPLY', math('SUBTRACT', math('SUBTRACT', cr_h[4], cr_h[5]), math('SUBTRACT', cr_h[6], cr_h[7])), 0.7071)),
                         math('MULTIPLY', cr_r, 4.0))
            cr_s = math('ADD', cr_s, math('DIVIDE', math('SQRT', math('ADD', math('MULTIPLY', cr_gx, cr_gx), math('MULTIPLY', cr_gy, cr_gy))), len(CR_RINGS)))
            if cr_rel == CR_RINGS[1]:
                # Curvature from the 45 m ring only: the normal or a 30 m ring turned 1 m lumps into 29-124 teeth (LG-086 Log).
                cr_sum = math('ADD', math('ADD', math('ADD', cr_h[0], cr_h[1]), math('ADD', cr_h[2], cr_h[3])), math('ADD', math('ADD', cr_h[4], cr_h[5]), math('ADD', cr_h[6], cr_h[7])))
                cr_k = math('DIVIDE', math('SUBTRACT', math('MULTIPLY', eroded_z, 8.0), cr_sum), math('MULTIPLY', math('MULTIPLY', cr_r, cr_r), 3.0))
        cr_rc = math('MINIMUM', math('DIVIDE', 1.0, math('MAXIMUM', cr_k, 1e-4)), cr_big)  # radius capped at 60 m: lifts up to 43 m
        # Convex upper half only (frost, review section 4); ramp full at Rc 60 m, a short one made 11 m walls (LG-086 Log).
        cr_on = math('MULTIPLY', smooth(math('MULTIPLY', cr_k, cr_big), 0.0, 1.0), smooth(er_r.outputs[0], *CR_HIGH))
        cr_gap = math('MAXIMUM', math('SUBTRACT', CR_TENT, cr_s), 0.0)
        cr_lift = math('MULTIPLY', math('MULTIPLY', cr_on, math('MULTIPLY', cr_rc, 0.5)), math('MULTIPLY', cr_gap, cr_gap))
        # Never while the erosion engine samples the padded grid: the map is the old one then (LG-086, as the breakup).
        cr_amt = math('MULTIPLY', math('MULTIPLY', inp["Crest"], inp["Erosion"]), math('LESS_THAN', inp["Pad Cells"], 0.5))
        # Captured once on the flat grid: the restretch reads it again, and 24 map reads per point are not free (cp2).
        cr_cap = N.new('GeometryNodeCaptureAttribute')
        cr_cap.domain = 'POINT'
        cr_cap.capture_items.new('FLOAT', "Lift")
        L.new(base_geo, cr_cap.inputs["Geometry"])
        L.new(math('MULTIPLY', cr_lift, cr_amt), cr_cap.inputs["Lift"])
        # The tent's upper part, gated as the lift (LG-086 cp2 Log, f14): the breakup drops its 60 m tilt there.
        cr_cap.capture_items.new('FLOAT', "Tent")
        L.new(math('MULTIPLY', math('MULTIPLY', cr_on, smooth(cr_gap, *CR_TOP)), math('MINIMUM', cr_amt, 1.0)), cr_cap.inputs["Tent"])
        z = math('ADD', z, cr_cap.outputs["Lift"])

    offset = N.new('ShaderNodeCombineXYZ')
    L.new(z, offset.inputs["Z"])
    # Hard rock (0..1) for the erosion engine, stored on the flat grid so it samples the same points as
    # the shape: cliff bands, caprock and crests erode slower and stand steeper (Pass 3).
    hard_by_recipe = {4: hard_cliffs, 5: hard_canyon, 6: hard_mesa, 7: hard_bad, 9: hard_glacial}
    if recipe in HR_RECIPES:
        hard_by_recipe[recipe] = hard_rock
    store = N.new('GeometryNodeStoreNamedAttribute')
    store.data_type = 'FLOAT'
    store.domain = 'POINT'
    store.inputs["Name"].default_value = "lg_hard"
    L.new(cr_cap.outputs["Geometry"] if cr_type else base_geo, store.inputs["Geometry"])
    if recipe in hard_by_recipe:
        L.new(hard_by_recipe[recipe], store.inputs["Value"])
    else:
        store.inputs["Value"].default_value = 0.0
    setpos = N.new('GeometryNodeSetPosition')
    L.new(store.outputs[0], setpos.inputs["Geometry"])
    if recipe == 6:
        # Mesa Floor off: the floor is exactly 0 in the shape, so mark it here, before erosion (which digs
        # small channels below it) moves anything; never while the erosion engine samples the full grid.
        cut = N.new('GeometryNodeStoreNamedAttribute')
        cut.data_type = 'BOOLEAN'
        cut.domain = 'POINT'
        cut.inputs["Name"].default_value = "lg_cut"
        L.new(store.outputs[0], cut.inputs["Geometry"])
        low = math('MULTIPLY', math('LESS_THAN', unit, 0.004), math('SUBTRACT', 1.0, keep_floor))
        floor_off = math('MULTIPLY', math('LESS_THAN', inp["P4"], 0.5), math('LESS_THAN', inp["Pad Cells"], 0.5))
        L.new(math('MULTIPLY', low, floor_off), cut.inputs["Value"])
        L.new(cut.outputs[0], setpos.inputs["Geometry"])
    L.new(offset.outputs[0], setpos.inputs["Offset"])
    shape = setpos.outputs[0]

    # R2, rock grain in real meters: rough where real land is bare rock (steep or high), nearly
    # smooth on flats and valley floors. Wavelengths from min(30 m, size/16) down to 0.5 m or 2.5 points.
    normal = N.new('GeometryNodeInputNormal').outputs[0]
    nrm = N.new('ShaderNodeSeparateXYZ')
    L.new(normal, nrm.inputs[0])
    # Rough from ~22 deg up, some texture everywhere, smooth only on flats. Starting at 35 deg (above
    # scree) lost the texture once erosion laid slopes back to their ~38 deg rest (Mike, Pass 3).
    steep = smooth(nrm.outputs["Z"], 0.93, 0.77)  # 22 to 40 degrees
    high = smooth(shaped, 0.35, 0.85)
    # Lava fields are bare rock everywhere: rough aa flows, flat or not (Craters of the Moon lidar, Pass 2).
    floor = 1.0 if recipe == 8 else 0.2
    bare = math('ADD', floor, math('MULTIPLY', math('MAXIMUM', steep, math('MULTIPLY', high, 0.35)), 1.0 - floor))
    # Grain starts where the shape's own detail stops (Detail Floor): starting at 30 m over a shape that
    # stops at 16 m made a lone bump at ~30 m, a stripe on smooth types (Hills, Riverbed; Pass 4).
    l_max = math('MINIMUM', math('MINIMUM', 30.0, math('DIVIDE', ref, 16.0)), math('MAXIMUM', inp["Detail Floor"], 1.0))
    l_min = math('MAXIMUM', 0.5, math('MULTIPLY', spacing, 2.5))
    octaves = math('MAXIMUM', math('LOGARITHM', math('DIVIDE', l_max, l_min), 2.0), 0.0)
    here = N.new('GeometryNodeInputPosition')
    rock_p = N.new('ShaderNodeVectorMath')
    rock_p.operation = 'ADD'
    L.new(here.outputs[0], rock_p.inputs[0])
    L.new(vec(math('MULTIPLY', seed_val, 13.0), math('MULTIPLY', seed_val, 7.9), 0.0), rock_p.inputs[1])
    grain = noise(rock_p.outputs[0], 'FBM', math('DIVIDE', 1.0, l_max), octaves, inp["Grain Roughness"]).outputs["Fac"]
    amount = math('MULTIPLY', math('MULTIPLY', inp["Rock"], bare),
                  math('MULTIPLY', math('ADD', 0.4, math('MULTIPLY', inp["Roughness"], 1.2)), math('MULTIPLY', l_max, 0.06)))  # top layer weak: stronger made a 20-35 m bump (lidar)
    amount = math('MULTIPLY', amount, smooth(math('DIVIDE', l_max, l_min), 1.0, 1.5))  # none if the mesh can't draw it
    hz = N.new('ShaderNodeSeparateXYZ')
    L.new(here.outputs[0], hz.inputs[0])
    # Push along the surface normal, so steep walls get rough sideways, not just up and down.
    push = math('MULTIPLY', math('SUBTRACT', grain, 0.5), math('MULTIPLY', amount, 2.0))
    side, bk_drop = push, 0.0
    if recipe in BK_RECIPES:
        # Bedrock breakup (LG-077, review S4): blocks and ledges on steep rock, per-point only so it ports to three.js.
        # Real meters, shrunk together on small landscapes: the biggest block stays under 1/32 of the width.
        bk_fit = math('MINIMUM', 1.0, math('DIVIDE', ref, math('MULTIPLY', inp["Block Size"], 32.0)))
        bk_big = math('MULTIPLY', inp["Block Size"], bk_fit)
        bk_patch = noise(rock_p.outputs[0], 'FBM', math('DIVIDE', 0.25, bk_big), 1.0, 0.5).outputs["Fac"]
        # Rock from 40 to 52 deg in patches, not the review's 34-46 (64% of D211 Mountains; Sierra 22% over 46, LG-077).
        bk_rock = math('MULTIPLY', smooth(nrm.outputs["Z"], 0.766, 0.616), math('ADD', 0.6, math('MULTIPLY', smooth(bk_patch, 0.3, 0.7), 0.4)))
        bk_rock = math('MULTIPLY', bk_rock, math('MULTIPLY', inp["Breakup"], math('LESS_THAN', inp["Pad Cells"], 0.5)))
        if recipe in (5, 9):  # Not on Glacial's or Canyon's talus, where the breakup drew bed ledges on the scree cones (LG-093 c208); clamped both ends (CODING).
            bk_rock = math('MULTIPLY', bk_rock, math('SUBTRACT', 1.0, math('MINIMUM', math('MAXIMUM', math('MULTIPLY', er_r.outputs[3], math('MULTIPLY', inp["Erosion"], 4.0)), 0.0), 1.0)))
        if recipe == 9:
            # Nor over the rim's shoulder, where pushed blocks stood up as a comb of teeth (LG-093).
            bk_rock = math('MULTIPLY', bk_rock, math('SUBTRACT', 1.0, math('MULTIPLY', smooth(across_w, 1.14, 1.2), smooth(across_w, 1.45, 1.3))))
        bk_sum, bk_rep = 0.0, 0.0
        for bk_rel in (1.0, 0.37, 0.15):  # 60, 22 and 9 m at the default Block Size
            bk_size = math('MULTIPLY', bk_big, bk_rel)
            # 3D cells twice as tall as wide: blocks keep their size on any slope (2D cells made combs, LG-077 draft).
            bk_q = N.new('ShaderNodeVectorMath')
            bk_q.operation = 'MULTIPLY'
            L.new(rock_p.outputs[0], bk_q.inputs[0])
            L.new(vec(math('DIVIDE', 1.0, bk_size), math('DIVIDE', 1.0, bk_size), math('DIVIDE', 0.5, bk_size)), bk_q.inputs[1])
            # Smooth cells blend at a bevel: hard jumps left 470 combs over 15 m and a crack net from above (LG-077).
            bk_cell = N.new('ShaderNodeTexVoronoi')
            bk_cell.voronoi_dimensions = '3D'
            bk_cell.feature = 'SMOOTH_F1'
            bk_cell.inputs["Scale"].default_value = 1.0
            bk_cell.inputs["Smoothness"].default_value = BK_EDGE
            L.new(bk_q.outputs[0], bk_cell.inputs["Vector"])
            bk_rand = N.new('ShaderNodeVectorMath')  # the block's own random numbers, -0.5..0.5
            bk_rand.operation = 'SUBTRACT'
            L.new(bk_cell.outputs["Color"], bk_rand.inputs[0])
            bk_rand.inputs[1].default_value = (0.5, 0.5, 0.5)
            bk_from = N.new('ShaderNodeVectorMath')
            bk_from.operation = 'SUBTRACT'
            L.new(bk_q.outputs[0], bk_from.inputs[0])
            L.new(bk_cell.outputs["Position"], bk_from.inputs[1])
            bk_tilt = N.new('ShaderNodeVectorMath')
            bk_tilt.operation = 'DOT_PRODUCT'
            L.new(bk_rand.outputs[0], bk_tilt.inputs[0])
            L.new(bk_from.outputs[0], bk_tilt.inputs[1])
            bk_set = N.new('ShaderNodeSeparateXYZ')
            L.new(bk_rand.outputs[0], bk_set.inputs[0])
            # A size the mesh can't draw (under 2.5 to 3 points) is left out: Preview shows the two bigger sizes.
            bk_draw = smooth(math('DIVIDE', bk_size, spacing), 2.5, 3.0)
            if bk_rel == 0.37:
                # 22 m blocks replace the soft surface with their own plane: added planes left pillows, flat faces 0.8% (LG-089 Log).
                bk_site = N.new('ShaderNodeSeparateXYZ')
                L.new(bk_cell.outputs["Position"], bk_site.inputs[0])
                bk_sx = math('SUBTRACT', math('MULTIPLY', bk_site.outputs["X"], bk_size), math('MULTIPLY', seed_val, 13.0))
                bk_sy = math('SUBTRACT', math('MULTIPLY', bk_site.outputs["Y"], bk_size), math('MULTIPLY', seed_val, 7.9))
                bk_r = math('MULTIPLY', bk_size, 0.3)
                bk_h = er_ring(bk_sx, bk_sy, bk_r, AXES)
                # The block's plane: mean height and slope of a ring at its site, plus its own tilt and step (as the added faces).
                bk_gx = math('DIVIDE', math('SUBTRACT', bk_h[0], bk_h[1]), math('MULTIPLY', bk_r, 2.0))
                bk_gy = math('DIVIDE', math('SUBTRACT', bk_h[2], bk_h[3]), math('MULTIPLY', bk_r, 2.0))
                bk_pl = math('ADD', math('MULTIPLY', math('ADD', math('ADD', bk_h[0], bk_h[1]), math('ADD', bk_h[2], bk_h[3])), 0.25),
                             math('MULTIPLY', bk_set.outputs["Z"], math('MULTIPLY', bk_size, BK_STEP)))
                bk_pl = math('ADD', bk_pl, math('MULTIPLY', math('ADD', bk_gx, math('MULTIPLY', bk_set.outputs["X"], BK_TILT)), math('SUBTRACT', hz.outputs["X"], bk_sx)))
                bk_pl = math('ADD', bk_pl, math('MULTIPLY', math('ADD', bk_gy, math('MULTIPLY', bk_set.outputs["Y"], BK_TILT)), math('SUBTRACT', hz.outputs["Y"], bk_sy)))
                bk_miss = math('SUBTRACT', bk_pl, eroded_z)
                # Faced whole by the site's slope (40-52 deg, LG-077); out where the plane cuts 2-4 m or raises 0.7-1.3 m: raised corners were teeth (LG-089 Log).
                bk_on = smooth(math('DIVIDE', 1.0, math('SQRT', math('ADD', 1.0, math('ADD', math('MULTIPLY', bk_gx, bk_gx), math('MULTIPLY', bk_gy, bk_gy))))), 0.766, 0.616)
                bk_hold = math('MULTIPLY', bk_on, math('SUBTRACT', 1.0, smooth(math('MAXIMUM', math('MULTIPLY', bk_miss, 3.0), math('MULTIPLY', bk_miss, -1.0)), math('MULTIPLY', bk_size, 0.09), math('MULTIPLY', bk_size, 0.18))))
                # Gated as the plane is, so the 9 m tilt and beds only go where a plane replaces them (LG-089 code review).
                bk_hold = math('MULTIPLY', math('MULTIPLY', bk_hold, bk_draw), math('MULTIPLY', math('MINIMUM', inp["Breakup"], 1.0), math('MULTIPLY', inp["Erosion"], math('LESS_THAN', inp["Pad Cells"], 0.5))))
                bk_rep = math('MULTIPLY', bk_hold, bk_miss)
            # Each block face is a plane: set proud or back, and tilted its own way (flat plates read as cracked paving).
            bk_face = math('MULTIPLY', bk_set.outputs["X"], BK_STEP)
            bk_tl = math('MULTIPLY', bk_tilt.outputs["Value"], BK_TILT)
            if bk_rel == 0.15:  # off the 22 m faces only: on them the 9 m tilt cut every face into 9 m pieces, off them it keeps the creases (LG-089 Log)
                bk_tl = math('MULTIPLY', bk_tl, math('SUBTRACT', 1.0, bk_hold))
            if bk_rel == 1.0 and cr_type:  # 60 m tilts (up to 7 m) stood as teeth on the tent crests; the step stays for the block edges (LG-086 cp2 Log, f14)
                bk_tl = math('MULTIPLY', bk_tl, math('SUBTRACT', 1.0, cr_cap.outputs["Tent"]))
            bk_face = math('ADD', bk_face, bk_tl)
            if bk_rel == 0.37:  # added as before where its plane leaves the ground: dropping it there cost creases 48.7 -> 34.7% (LG-089 Log)
                bk_face = math('MULTIPLY', bk_face, math('SUBTRACT', 1.0, bk_hold))
            bk_sum = math('ADD', bk_sum, math('MULTIPLY', math('MULTIPLY', bk_face, bk_size), bk_draw))
        # A normal push past cot(slope) folds the surface over: full to about 59 deg, 30% at 80 (LG-077).
        bk_lean = math('DIVIDE', nrm.outputs["Z"], math('SQRT', math('MAXIMUM', math('SUBTRACT', 1.0, math('MULTIPLY', nrm.outputs["Z"], nrm.outputs["Z"])), 1e-4)))
        bk_push = math('MULTIPLY', math('MULTIPLY', bk_rock, bk_sum), math('MINIMUM', math('DIVIDE', bk_lean, BK_FOLD), 1.0))
        # Only up and down within a block of the border: sideways pushes broke the Size X by Size Y outline (LG-077).
        bk_in = smooth(math('MINIMUM', math('SUBTRACT', math('MULTIPLY', size_x, 0.5), math('ABSOLUTE', inner_at.outputs["X"])),
                            math('SUBTRACT', math('MULTIPLY', size_y, 0.5), math('ABSOLUTE', inner_at.outputs["Y"]))), 0.0, bk_big)
        side = math('ADD', push, math('MULTIPLY', bk_push, bk_in))
        push = math('ADD', push, bk_push)
        # Beds: a ledge then a riser per layer of height (the Terraces formula), layers dipping and uneven in thickness.
        bk_bed = math('MULTIPLY', inp["Bed Thickness"], bk_fit)
        bk_at = N.new('ShaderNodeSeparateXYZ')
        L.new(rock_p.outputs[0], bk_at.inputs[0])
        bk_dip = math('MULTIPLY', math('ADD', math('MULTIPLY', bk_at.outputs["X"], 0.87), math('MULTIPLY', bk_at.outputs["Y"], 0.5)),
                      math('TANGENT', math('RADIANS', inp["Bed Dip"])))
        bk_lv = math('ADD', math('DIVIDE', math('ADD', bk_at.outputs["Z"], bk_dip), bk_bed), math('MULTIPLY', bk_patch, 3.0))
        bk_lv = math('ADD', bk_lv, math('MULTIPLY', noise(vec(math('MULTIPLY', bk_lv, 0.6), seed_val, 0.0), 'FBM', 1.0, 0.0, 0.5).outputs["Fac"], 0.5))
        bk_ledge = math('ADD', math('FLOOR', bk_lv), math('POWER', math('FRACT', bk_lv), 4.0))
        bk_drop = math('MULTIPLY', math('MULTIPLY', math('SUBTRACT', bk_ledge, bk_lv), math('MULTIPLY', bk_bed, BK_BEDS)),
                       math('MULTIPLY', bk_rock, smooth(math('DIVIDE', bk_bed, spacing), 2.5, 3.0)))
        bk_drop = math('ADD', math('MULTIPLY', bk_drop, math('SUBTRACT', 1.0, bk_hold)), bk_rep)  # no beds across a face; the plane is a height, it never folds over
    total = math('ADD', math('ADD', hz.outputs["Z"], math('MULTIPLY', nrm.outputs["Z"], push)), bk_drop)
    if recipe == 7:
        # Rills (LG-092, REALISM Badlands): noise read along the fall line of the eroded ground (as line integral convolution), ridged into
        # knife crests with rills between, on steep ground only; after the erosion map, so erosion never cuts them into combs (CODING).
        fl_g = er_ring(hz.outputs["X"], hz.outputs["Y"], FL_RING, AXES)
        fl_gx = math('DIVIDE', math('SUBTRACT', fl_g[0], fl_g[1]), 2.0 * FL_RING)
        fl_gy = math('DIVIDE', math('SUBTRACT', fl_g[2], fl_g[3]), 2.0 * FL_RING)
        fl_len = math('SQRT', math('ADD', math('ADD', math('MULTIPLY', fl_gx, fl_gx), math('MULTIPLY', fl_gy, fl_gy)), 1e-8))
        fl_dx, fl_dy = math('DIVIDE', fl_gx, fl_len), math('DIVIDE', fl_gy, fl_len)
        # Rills already carries Erosion Amount (set by the add-on); Erosion is only the map's on / off (0 while it is computed or the type
        # has none), as the crest uses it; never while the erosion engine samples the padded grid (as the breakup).
        fl_on = math('MULTIPLY', math('MULTIPLY', smooth(fl_len, *FL_STEEP), inp["Rills"]), math('MULTIPLY', inp["Erosion"], math('LESS_THAN', inp["Pad Cells"], 0.5)))
        fl_sum = 0.0
        for fl_i, (fl_scale, fl_depth, fl_n, fl_step, fl_size, fl_std) in enumerate(FL_SIZES):
            fl_acc = 0.0
            for k in range(-fl_n, fl_n + 1):
                fl_p = vec(math('ADD', math('ADD', hz.outputs["X"], math('MULTIPLY', fl_dx, k * fl_step)), math('MULTIPLY', seed_val, 13.0)),
                           math('ADD', math('ADD', hz.outputs["Y"], math('MULTIPLY', fl_dy, k * fl_step)), math('MULTIPLY', seed_val, 7.9)), 31.0 * fl_i)
                fl_acc = math('ADD', fl_acc, math('SUBTRACT', noise(fl_p, 'FBM', fl_scale, 0.0, 0.5).outputs["Fac"], 0.5))
            # 0.8 - |r|: knife crests where the smeared noise crosses zero, no net lift (E|r| = 0.8 for a normal r)
            fl_r = math('SUBTRACT', 0.8, math('MINIMUM', math('ABSOLUTE', math('DIVIDE', fl_acc, fl_std)), FL_CLIP))
            fl_draw = smooth(math('DIVIDE', fl_size, spacing), 2.5, 3.0)  # a size the mesh can't draw is left out: Preview keeps the 16 m rills
            fl_sum = math('ADD', fl_sum, math('MULTIPLY', fl_r, math('MULTIPLY', fl_draw, fl_depth)))
        total = math('ADD', total, math('MULTIPLY', fl_sum, fl_on))
    side_x = math('MULTIPLY', nrm.outputs["X"], side)
    side_y = math('MULTIPLY', nrm.outputs["Y"], side)
    detail_geo, detail_height = shape, total
    if recipe == 1:
        # LG-098: share the expensive bedrock fields across both statistics, ray target and fallback.
        mountain_detail = N.new('GeometryNodeCaptureAttribute')
        mountain_detail.domain = 'POINT'
        L.new(shape, mountain_detail.inputs["Geometry"])
        for field_name, field_value in (("Height", total), ("DX", side_x), ("DY", side_y)):
            mountain_detail.capture_items.new('FLOAT', field_name)
            L.new(field_value, mountain_detail.inputs[field_name])
        detail_geo = mountain_detail.outputs["Geometry"]
        detail_height = mountain_detail.outputs["Height"]
        side_x, side_y = mountain_detail.outputs["DX"], mountain_detail.outputs["DY"]

    # Stretch again so Height stays the exact relief.
    stats2 = N.new('GeometryNodeAttributeStatistic')
    stats2.data_type = 'FLOAT'
    stats2.domain = 'POINT'
    L.new(detail_geo, stats2.inputs["Geometry"])
    L.new(detail_height, stats2.inputs["Attribute"])
    L.new(inner, stats2.inputs["Selection"])
    lo2, hi2 = stats2.outputs["Min"], stats2.outputs["Max"]
    final_z = math('MULTIPLY', math('DIVIDE', math('SUBTRACT', detail_height, lo2), math('MAXIMUM', math('SUBTRACT', hi2, lo2), 1e-6)),
                   math('MULTIPLY', inp["Height"], ref))
    if cr_type:
        # Stretch as without the lift, then ease only the ground above its height ramp back to Height: stretching it all squeezed the rest 3% (LG-086 cp2 Log).
        stats3 = N.new('GeometryNodeAttributeStatistic')
        stats3.data_type = 'FLOAT'
        stats3.domain = 'POINT'
        L.new(detail_geo, stats3.inputs["Geometry"])
        L.new(math('SUBTRACT', detail_height, cr_cap.outputs["Lift"]), stats3.inputs["Attribute"])
        L.new(inner, stats3.inputs["Selection"])
        hi3 = math('MAXIMUM', stats3.outputs["Max"], math('ADD', lo2, 1e-6))
        z_free = math('MULTIPLY', math('DIVIDE', math('SUBTRACT', detail_height, lo2), math('SUBTRACT', hi3, lo2)), er_m)
        z_over = math('MULTIPLY', math('DIVIDE', math('SUBTRACT', hi2, lo2), math('SUBTRACT', hi3, lo2)), er_m)
        cr_knee = math('MULTIPLY', er_m, CR_HIGH[0])
        cr_u = math('MINIMUM', math('MAXIMUM', math('DIVIDE', math('SUBTRACT', z_free, cr_knee), math('MAXIMUM', math('SUBTRACT', z_over, cr_knee), 1e-6)), 0.0), 1.0)
        final_z = math('SUBTRACT', z_free, math('MULTIPLY', math('SUBTRACT', z_over, er_m), math('MULTIPLY', cr_u, cr_u)))
    offset2 = N.new('ShaderNodeCombineXYZ')
    L.new(side_x, offset2.inputs["X"])
    L.new(side_y, offset2.inputs["Y"])
    L.new(math('SUBTRACT', final_z, hz.outputs["Z"]), offset2.inputs["Z"])
    setpos2 = N.new('GeometryNodeSetPosition')
    L.new(detail_geo, setpos2.inputs["Geometry"])
    L.new(offset2.outputs[0], setpos2.inputs["Offset"])
    out_geo = setpos2.outputs[0]
    if recipe == 1:
        # LG-098: keep the top of displaced rock on the original XY grid. Limiting the sideways
        # push instead softened the summits (T49/T51). A ray missing an edge keeps its vertex height.
        summit_ray = N.new('GeometryNodeRaycast')
        summit_ray.data_type = 'FLOAT'
        L.new(setpos2.outputs[0], summit_ray.inputs["Target Geometry"])
        ray_top = math('ADD', er_m, spacing)
        grid_x, grid_y = inner_at.outputs["X"], inner_at.outputs["Y"]
        L.new(vec(grid_x, grid_y, ray_top), summit_ray.inputs["Source Position"])
        summit_ray.inputs["Ray Direction"].default_value = (0.0, 0.0, -1.0)
        L.new(math('ADD', ray_top, spacing), summit_ray.inputs["Ray Length"])
        summit_hit = N.new('ShaderNodeSeparateXYZ')
        L.new(summit_ray.outputs["Hit Position"], summit_hit.inputs[0])
        summit_z = N.new('GeometryNodeSwitch')
        summit_z.input_type = 'FLOAT'
        L.new(summit_ray.outputs["Is Hit"], summit_z.inputs["Switch"])
        L.new(summit_hit.outputs["Z"], summit_z.inputs["True"])
        L.new(final_z, summit_z.inputs["False"])
        projected = N.new('GeometryNodeSetPosition')
        L.new(detail_geo, projected.inputs["Geometry"])
        L.new(vec(grid_x, grid_y, summit_z.outputs[0]), projected.inputs["Position"])

        # A peak can land between samples. Restore the requested relief before masks and cave cuts.
        summit_range = N.new('GeometryNodeAttributeStatistic')
        summit_range.data_type = 'FLOAT'
        summit_range.domain = 'POINT'
        L.new(projected.outputs[0], summit_range.inputs["Geometry"])
        L.new(hz.outputs["Z"], summit_range.inputs["Attribute"])
        summit_low = summit_range.outputs["Min"]
        summit_span = math('SUBTRACT', summit_range.outputs["Max"], summit_low)
        summit_unit = math('DIVIDE', math('SUBTRACT', hz.outputs["Z"], summit_low), math('MAXIMUM', summit_span, 1e-6))
        restored = N.new('GeometryNodeSetPosition')
        L.new(projected.outputs[0], restored.inputs["Geometry"])
        L.new(vec(grid_x, grid_y, math('MULTIPLY', summit_unit, er_m)), restored.inputs["Position"])

        # The padded erosion sample is already a plain grid. Keep it independent of projection.
        mountain_surface = N.new('GeometryNodeSwitch')
        mountain_surface.input_type = 'GEOMETRY'
        L.new(math('GREATER_THAN', inp["Pad Cells"], 0.0), mountain_surface.inputs["Switch"])
        L.new(setpos2.outputs[0], mountain_surface.inputs["True"])
        L.new(restored.outputs[0], mountain_surface.inputs["False"])
        out_geo = mountain_surface.outputs[0]
    if recipe == 6:  # Mesa with Floor off: drop the floor, marked on the flat grid from the shape (lg_cut)
        cut_at = N.new('GeometryNodeInputNamedAttribute')
        cut_at.data_type = 'BOOLEAN'
        cut_at.inputs["Name"].default_value = "lg_cut"
        drop = N.new('GeometryNodeDeleteGeometry')
        drop.domain = 'POINT'
        L.new(setpos2.outputs[0], drop.inputs["Geometry"])
        L.new(cut_at.outputs["Attribute"], drop.inputs["Selection"])
        out_geo = drop.outputs[0]
    # Caves (M5, D91): a closed cutter mesh carved out of the grid by the local patch (features.py), before
    # the masks so cave walls get them too. Never while the erosion engine samples the full grid.
    # Step 5.2: a walk-in entrance at the foot of the face nearest Cave X/Y (RESEARCH-caves.md).
    c_ent = N.new('GeometryNodeGroup')
    c_ent.node_tree = features.entrance_group()
    L.new(out_geo, c_ent.inputs["Terrain"])
    L.new(vec(math('MULTIPLY', math('SUBTRACT', inp["Cave X"], 0.5), size_x),
              math('MULTIPLY', math('SUBTRACT', inp["Cave Y"], 0.5), size_y), 0.0), c_ent.inputs["Target"])
    L.new(inp["Cave Size"], c_ent.inputs["Width"])
    L.new(inp["Cave Height"], c_ent.inputs["Height"])
    L.new(inp["Cave Depth"], c_ent.inputs["Depth"])
    # Layered rock (Cliffs, Canyon, Mesa, Badlands) roofs follow a bed and are nearly flat; lava tubes round.
    c_ent.inputs["Flat Roof"].default_value = {4: 1.0, 5: 1.0, 6: 1.0, 7: 1.0, 8: 0.0}.get(recipe, 0.4)
    L.new(math('MAXIMUM', math('MULTIPLY', ref, 0.12), math('MULTIPLY', inp["Cave Size"], 3.0)), c_ent.inputs["Search"])
    L.new(spacing, c_ent.inputs["Spacing"])
    L.new(math('MAXIMUM', inp["Final"], inp["Ultra"]), c_ent.inputs["Fine"])
    c_on = N.new('GeometryNodeSwitch')
    c_on.input_type = 'GEOMETRY'
    L.new(math('MULTIPLY', math('GREATER_THAN', inp["Cave"], 0.5), math('LESS_THAN', inp["Pad Cells"], 0.5)), c_on.inputs["Switch"])
    L.new(c_ent.outputs["Cutter"], c_on.inputs["True"])
    c_cut = N.new('GeometryNodeGroup')
    c_cut.node_tree = features.cut_group()
    c_land = N.new('GeometryNodeSwitch')  # the ground with the face over the mouth raised
    c_land.input_type = 'GEOMETRY'
    L.new(c_on.inputs["Switch"].links[0].from_socket, c_land.inputs["Switch"])
    L.new(out_geo, c_land.inputs["False"])
    L.new(c_ent.outputs["Terrain"], c_land.inputs["True"])
    L.new(c_land.outputs[0], c_cut.inputs["Geometry"])
    L.new(c_on.outputs[0], c_cut.inputs["Cutter"])
    L.new(math('MAXIMUM', math('MULTIPLY', spacing, 2.0), 1.0), c_cut.inputs["Margin"])
    out_geo = c_cut.outputs[0]
    # Data masks (M3, D74), 0..1 named attributes on the final mesh for materials and scatter (M5):
    # lg_height (0 lowest, 1 highest), lg_slope (0 flat, 1 vertical), lg_curvature (0.5 even, toward 1 in
    # hollows and valleys, toward 0 on ridges), lg_flow (water draining through, from the erosion engine),
    # lg_wear and lg_deposit (where erosion cut and where it filled), lg_talus (where rockfall debris came to rest:
    # cones and aprons, for scree; LG-080). Engine masks are 0 when not eroded.
    m_pos = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('GeometryNodeInputPosition').outputs[0], m_pos.inputs[0])
    m_stats = N.new('GeometryNodeAttributeStatistic')
    m_stats.data_type = 'FLOAT'
    m_stats.domain = 'POINT'
    L.new(out_geo, m_stats.inputs["Geometry"])
    L.new(m_pos.outputs["Z"], m_stats.inputs["Attribute"])
    m_height = math('DIVIDE', math('SUBTRACT', m_pos.outputs["Z"], m_stats.outputs["Min"]),
                    math('MAXIMUM', math('SUBTRACT', m_stats.outputs["Max"], m_stats.outputs["Min"]), 1e-6))
    m_nrm = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('GeometryNodeInputNormal').outputs[0], m_nrm.inputs[0])
    m_slope = math('DIVIDE', math('ARCCOSINE', math('MINIMUM', math('ABSOLUTE', m_nrm.outputs["Z"]), 1.0)), 1.5707963)
    m_blur = N.new('GeometryNodeBlurAttribute')
    m_blur.data_type = 'FLOAT'
    m_blur.inputs["Iterations"].default_value = 3
    L.new(m_pos.outputs["Z"], m_blur.inputs["Value"])
    m_curv = math('ADD', 0.5, math('MULTIPLY', math('DIVIDE', math('SUBTRACT', m_blur.outputs["Value"], m_pos.outputs["Z"]),
                                                            math('MAXIMUM', spacing, 1e-6)), 0.5))
    m_curv = math('MINIMUM', math('MAXIMUM', m_curv, 0.0), 1.0)
    m_flow = math('MULTIPLY', er_r.outputs[1], inp["Erosion"])
    m_change = math('MULTIPLY', math('SUBTRACT', er_r.outputs[2], 0.5), math('MULTIPLY', inp["Erosion"], 2.0))  # -1 cut .. 1 filled
    m_wear = math('MINIMUM', math('MAXIMUM', math('MULTIPLY', m_change, -1.0), 0.0), 1.0)
    m_dep = math('MINIMUM', math('MAXIMUM', m_change, 0.0), 1.0)
    m_talus = math('MINIMUM', math('MAXIMUM', math('MULTIPLY', er_r.outputs[3], inp["Erosion"]), 0.0), 1.0)  # the map's alpha; the cubic read undershoots (LG-080)
    # lg_depth: water depth under the water level, 0 on land and at the shoreline, 1 at a quarter of the relief
    # deep; 0 everywhere with Water off. For shore foam, ripples, shallow/deep colour in the M5 water shaders.
    m_wz = math('MULTIPLY', inp["Water Level"], math('SUBTRACT', m_stats.outputs["Max"], m_stats.outputs["Min"]))
    m_depth = math('DIVIDE', math('SUBTRACT', math('ADD', m_stats.outputs["Min"], m_wz), m_pos.outputs["Z"]),
                   math('MAXIMUM', math('MULTIPLY', math('SUBTRACT', m_stats.outputs["Max"], m_stats.outputs["Min"]), 0.25), 1e-6))
    m_depth = math('MULTIPLY', math('MINIMUM', math('MAXIMUM', m_depth, 0.0), 1.0), inp["Water"])
    for m_name, m_val in (("lg_height", m_height), ("lg_slope", m_slope), ("lg_curvature", m_curv),
                          ("lg_flow", m_flow), ("lg_wear", m_wear), ("lg_deposit", m_dep), ("lg_talus", m_talus), ("lg_depth", m_depth)):
        st = N.new('GeometryNodeStoreNamedAttribute')
        st.data_type = 'FLOAT'
        st.domain = 'POINT'
        st.inputs["Name"].default_value = m_name
        L.new(out_geo, st.inputs["Geometry"])
        L.new(m_val, st.inputs["Value"])
        out_geo = st.outputs[0]
    # Mask viewer (M3 step 3.2): the picked mask as a colour attribute the viewport shows in Solid mode, in
    # grayscale or as a heatmap: dark blue (0) through teal to yellow (1), easier for small differences.
    m_pick = N.new('GeometryNodeIndexSwitch')
    m_pick.data_type = 'FLOAT'
    while len(m_pick.index_switch_items) < 8:
        m_pick.index_switch_items.new()
    L.new(inp["Show Mask"], m_pick.inputs["Index"])
    m_pick.inputs[1].default_value = 0.0
    for i, m_val in enumerate((m_height, m_slope, m_curv, m_flow, m_wear, m_dep, m_depth)):
        L.new(m_val, m_pick.inputs[i + 2])
    ramp = N.new('ShaderNodeValToRGB')
    els = ramp.color_ramp.elements
    els[0].color, els[1].color = (0.05, 0.03, 0.25, 1.0), (0.99, 0.91, 0.14, 1.0)
    mid = els.new(0.5)
    mid.color = (0.13, 0.57, 0.55, 1.0)
    L.new(m_pick.outputs[0], ramp.inputs["Fac"])
    view = N.new('GeometryNodeStoreNamedAttribute')
    view.data_type = 'FLOAT_COLOR'
    view.domain = 'POINT'
    view.inputs["Name"].default_value = "lg_view"
    L.new(out_geo, view.inputs["Geometry"])
    # Grayscale (default, Mike): black 0, white 1, as game engines and material editors show these maps. Stored
    # as v^2.2 so the viewport's display transform shows the mask's own value, like a non-colour texture.
    gray_v = math('POWER', math('MAXIMUM', m_pick.outputs[0], 0.0), 2.2)
    gray = N.new('FunctionNodeCombineColor')
    for ch in ("Red", "Green", "Blue"):
        L.new(gray_v, gray.inputs[ch])
    m_col = N.new('GeometryNodeSwitch')
    m_col.input_type = 'RGBA'
    L.new(inp["Mask Heatmap"], m_col.inputs["Switch"])
    L.new(gray.outputs[0], m_col.inputs["False"])
    L.new(ramp.outputs["Color"], m_col.inputs["True"])
    L.new(m_col.outputs[0], view.inputs["Value"])
    L.new(math('GREATER_THAN', inp["Show Mask"], 0.5), view.inputs["Selection"])
    out_geo = view.outputs[0]
    shade = N.new('GeometryNodeSetShadeSmooth')
    L.new(out_geo, shade.inputs["Geometry"])
    # Water level (M3 step 3.4, D74): a flat sheet over the whole landscape at Water Level of the relief;
    # ground above it pokes through, so lakes, sea and flooded valleys come from the shape itself. One plain
    # material for now (full lake/sea/river shaders in M5). Marked lg_water for tests, bake and materials.
    w_grid = N.new('GeometryNodeMeshGrid')
    L.new(size_x, w_grid.inputs["Size X"])
    L.new(size_y, w_grid.inputs["Size Y"])
    w_grid.inputs["Vertices X"].default_value = 2
    w_grid.inputs["Vertices Y"].default_value = 2
    w_z = math('ADD', m_stats.outputs["Min"], math('MULTIPLY', inp["Water Level"], math('SUBTRACT', m_stats.outputs["Max"], m_stats.outputs["Min"])))
    w_move = N.new('GeometryNodeTransform')
    L.new(w_grid.outputs["Mesh"], w_move.inputs["Geometry"])
    L.new(vec(0.0, 0.0, w_z), w_move.inputs["Translation"])
    w_mark = N.new('GeometryNodeStoreNamedAttribute')
    w_mark.data_type = 'BOOLEAN'
    w_mark.domain = 'POINT'
    w_mark.inputs["Name"].default_value = "lg_water"
    w_mark.inputs["Value"].default_value = True
    L.new(w_move.outputs["Geometry"], w_mark.inputs["Geometry"])
    w_mat = N.new('GeometryNodeSetMaterial')
    w_mat.inputs["Material"].default_value = water_material()
    L.new(w_mark.outputs[0], w_mat.inputs["Geometry"])
    w_on = N.new('GeometryNodeSwitch')
    w_on.input_type = 'GEOMETRY'
    L.new(math('MULTIPLY', inp["Water"], math('LESS_THAN', inp["Pad Cells"], 0.5)), w_on.inputs["Switch"])  # never while erosion samples the grid
    L.new(w_mat.outputs[0], w_on.inputs["True"])
    # Base (LG-070, D203): the open border edges pushed straight down to a flat bottom Base Depth below the
    # lowest ground, the bottom filled, so the landscape is a closed slab. Sides and bottom are marked lg_base
    # (face) and flat shaded so materials and exports can skip them; the top and its masks stay as they are.
    # The water sheet already covers exactly Size X by Size Y, so it ends at the sides. Off while erosion samples.
    b_bottom = math('SUBTRACT', m_stats.outputs["Min"], inp["Base Depth"])
    # Any edge with one face (< 1.5: counts are whole numbers) is the border: the landscape is closed everywhere
    # else (cave cuts are stitched shut, T30), and this also follows a Mesa floor-off outline, not just the rectangle.
    b_open = N.new('GeometryNodeInputMeshEdgeNeighbors')
    b_ext = N.new('GeometryNodeExtrudeMesh')
    b_ext.mode = 'EDGES'
    L.new(shade.outputs[0], b_ext.inputs["Mesh"])
    L.new(math('LESS_THAN', b_open.outputs["Face Count"], 1.5), b_ext.inputs["Selection"])
    L.new(vec(0.0, 0.0, math('SUBTRACT', b_bottom, m_pos.outputs["Z"])), b_ext.inputs["Offset"])
    # Extrude's offset is averaged along each edge, so the new points land a little off level: set them exactly.
    b_flat = N.new('GeometryNodeSetPosition')
    L.new(b_ext.outputs["Mesh"], b_flat.inputs["Geometry"])
    L.new(b_ext.outputs["Top"], b_flat.inputs["Selection"])
    L.new(vec(m_pos.outputs["X"], m_pos.outputs["Y"], b_bottom), b_flat.inputs["Position"])
    b_side = N.new('GeometryNodeStoreNamedAttribute')
    b_side.data_type = 'BOOLEAN'
    b_side.domain = 'FACE'
    b_side.inputs["Name"].default_value = "lg_base"  # side points copy the border's masks; lg_base is how materials and exports skip them
    L.new(b_flat.outputs[0], b_side.inputs["Geometry"])
    L.new(b_ext.outputs["Side"], b_side.inputs["Value"])
    b_loop = N.new('GeometryNodeMeshToCurve')
    L.new(b_flat.outputs[0], b_loop.inputs["Mesh"])
    L.new(b_ext.outputs["Top"], b_loop.inputs["Selection"])
    b_fill = N.new('GeometryNodeFillCurve')  # fills in the XY plane: put it back at the bottom
    L.new(b_loop.outputs[0], b_fill.inputs["Curve"])
    b_drop = N.new('GeometryNodeSetPosition')
    L.new(b_fill.outputs[0], b_drop.inputs["Geometry"])
    L.new(vec(m_pos.outputs["X"], m_pos.outputs["Y"], b_bottom), b_drop.inputs["Position"])
    b_nrm = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('GeometryNodeInputNormal').outputs[0], b_nrm.inputs[0])
    b_flip = N.new('GeometryNodeFlipFaces')  # the bottom faces down, whichever way the loop ran
    L.new(b_drop.outputs[0], b_flip.inputs["Mesh"])
    L.new(math('GREATER_THAN', b_nrm.outputs["Z"], 0.0), b_flip.inputs["Selection"])
    b_cap = N.new('GeometryNodeStoreNamedAttribute')
    b_cap.data_type = 'BOOLEAN'
    b_cap.domain = 'FACE'
    b_cap.inputs["Name"].default_value = "lg_base"
    b_cap.inputs["Value"].default_value = True
    L.new(b_flip.outputs[0], b_cap.inputs["Geometry"])
    b_join = N.new('GeometryNodeJoinGeometry')
    L.new(b_cap.outputs[0], b_join.inputs["Geometry"])
    L.new(b_side.outputs[0], b_join.inputs["Geometry"])
    b_weld = N.new('GeometryNodeMergeByDistance')  # stitch the bottom to the sides; only bottom points take part
    L.new(b_join.outputs[0], b_weld.inputs["Geometry"])
    L.new(math('MULTIPLY', spacing, 0.01), b_weld.inputs["Distance"])  # well under a grid step at any size
    # Bottom points only: the top never comes lower than Base Depth above the bottom, so half-way splits them safely.
    L.new(math('LESS_THAN', m_pos.outputs["Z"], math('ADD', b_bottom, math('MULTIPLY', inp["Base Depth"], 0.5))), b_weld.inputs["Selection"])
    b_is = N.new('GeometryNodeInputNamedAttribute')
    b_is.data_type = 'BOOLEAN'
    b_is.inputs["Name"].default_value = "lg_base"
    b_flat = N.new('GeometryNodeSetShadeSmooth')
    L.new(b_weld.outputs[0], b_flat.inputs["Geometry"])
    L.new(b_is.outputs["Attribute"], b_flat.inputs["Selection"])
    b_flat.inputs["Shade Smooth"].default_value = False
    b_on = N.new('GeometryNodeSwitch')
    b_on.input_type = 'GEOMETRY'
    L.new(math('MULTIPLY', inp["Base"], math('LESS_THAN', inp["Pad Cells"], 0.5)), b_on.inputs["Switch"])
    L.new(shade.outputs[0], b_on.inputs["False"])
    L.new(b_flat.outputs[0], b_on.inputs["True"])
    join = N.new('GeometryNodeJoinGeometry')
    L.new(w_on.outputs[0], join.inputs["Geometry"])
    L.new(b_on.outputs[0], join.inputs["Geometry"])
    L.new(join.outputs[0], gout.inputs["Geometry"])
    _prune(ng, gout)
    ng["kb_version"] = GROUP_VERSION


WATER_MATERIAL = "KB Water"


def water_material():
    """One plain water material (M3): clear blue-green, glossy, see-through. M5 replaces it with real shaders."""
    mat = bpy.data.materials.get(WATER_MATERIAL)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(WATER_MATERIAL)
    mat.diffuse_color = (0.08, 0.28, 0.35, 0.75)  # Solid view
    if not mat.use_nodes:
        mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is not None:
        for name, val in (("Base Color", (0.03, 0.18, 0.22, 1.0)), ("Roughness", 0.04), ("IOR", 1.33),
                          ("Transmission Weight", 0.85), ("Alpha", 0.85)):
            if name in bsdf.inputs:
                bsdf.inputs[name].default_value = val
    return mat


def _prune(ng, out):
    """Drop nodes that don't feed the output: every group is built with all thirteen recipes' nodes,
    but only one is wired (a smaller tree saves and loads faster)."""
    feeds = {}
    for link in ng.links:
        feeds.setdefault(link.to_node.name, []).append(link.from_node)
    keep, todo = set(), [out]
    while todo:
        n = todo.pop()
        if n.name in keep:
            continue
        keep.add(n.name)
        todo.extend(feeds.get(n.name, ()))
    for n in [n for n in ng.nodes if n.name not in keep and n.bl_idname != 'NodeGroupInput']:
        ng.nodes.remove(n)


LIBRARY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "node_groups.blend")


def ensure_group(recipe=1):
    """Return the node group for one recipe. Missing or outdated: append the prebuilt one shipped with
    the add-on (well under a second), or build it from Python if that file is missing or older (~40 s;
    switching types took that long; Mike, Pass 5). Rebuild the file with tests/build_library.py."""
    name = f"{GROUP_NAME} {recipe:02d}"
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("kb_version") == GROUP_VERSION:
        return ng
    lib = _append_prebuilt(name)
    if lib is not None:
        if ng is not None:  # outdated copy in this file: point its users at the new one
            ng.user_remap(lib)
            bpy.data.node_groups.remove(ng)
        lib.name = name
        return lib
    if ng is None:
        ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    _build(ng, recipe)
    return ng


def _append_prebuilt(name):
    if not os.path.exists(LIBRARY):
        return None
    try:
        with bpy.data.libraries.load(LIBRARY, link=False) as (src, dst):
            if name not in src.node_groups:
                return None
            dst.node_groups = [name]
    except (OSError, RuntimeError):
        return None
    ng = dst.node_groups[0] if dst.node_groups else None
    if ng is None or ng.get("kb_version") != GROUP_VERSION:
        if ng is not None:
            bpy.data.node_groups.remove(ng)
        return None
    ng.use_fake_user = False
    return ng


def input_socket(mod, name):
    """The modifier's value holder for a group input, by its display name (Blender 5.2 API)."""
    for item in mod.node_group.interface.items_tree:
        if item.item_type == 'SOCKET' and item.in_out == 'INPUT' and item.name == name:
            return getattr(mod.properties.inputs, item.identifier)
    raise KeyError(name)
