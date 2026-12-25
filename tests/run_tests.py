"""Headless tests for the KitBash Landscape Generator.

Run:  LG_SUITE=full bash tests/blender.sh -b --factory-startup --python-exit-code 1 -P tests/run_tests.py
Exits 1 if any test fails. Tests drive the panel's own properties (ob.lg.*), never the
node inputs directly, so they catch the Blender 5.2 "value set but not rebuilt" trap (D19).
"""

import math
import os
import sys
import time
import traceback

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kitbash_landscape_generator as lg  # noqa: E402

RESULTS = []
SUITE = os.environ.get("LG_SUITE", "full").strip().lower()
QUICK = {"T18", "T19", "T7a", "T24"}
# T30 and T41 also check the landscape mesh, so keep both in Landscape (D213).
CAVES = {"T14", "T15", "T31", "T32", "T33", "T35", "T36", "T37"}
ONLY = {tid.strip() for tid in os.environ.get("LG_ONLY", "").split(",") if tid.strip()}
if SUITE not in {"quick", "landscape", "caves", "full"}:
    sys.exit(f"Unknown LG_SUITE {SUITE!r}. Choose quick, landscape, caves or full.")
print(f"Running {SUITE} suite" + (f" filtered to {sorted(ONLY)}" if ONLY else ""), flush=True)


def selected(tid):
    if ONLY and tid not in ONLY:
        return False
    if SUITE == "quick":
        return tid in QUICK
    if SUITE == "caves":
        return tid in CAVES
    return SUITE == "full" or tid not in CAVES


def test(tid, name):
    def wrap(fn):
        if not selected(tid):
            return fn
        print(f"START {tid:4} {name}", flush=True)
        started = time.perf_counter()
        try:
            detail = fn()
            RESULTS.append((tid, name, True, detail or ""))
        except Exception as e:  # report and keep going
            RESULTS.append((tid, name, False, f"{type(e).__name__}: {e}"))
            traceback.print_exc()
        elapsed = time.perf_counter() - started
        outcome = "PASS" if RESULTS[-1][2] else "FAIL"
        print(f"END   {tid:4} {outcome} {elapsed:.2f}s", flush=True)
        return fn
    return wrap


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def fresh_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    bpy.context.scene.cursor.location = (0, 0, 0)


def add(kind="mountains", at=(0, 0, 0), keep_water=False, *, square=None):
    scene = bpy.context.scene
    scene.cursor.location = at
    scene.lg_type = kind
    check(bpy.ops.landscape.add() == {'FINISHED'}, "Add Landscape did not finish")
    ob = bpy.context.view_layer.objects.active
    if square is not None:  # Avoid eroding the default size when the next settings sync (LG-101).
        set_test_square(ob, square)
    if not keep_water:
        ob.lg.water = False  # terrain tests read the mesh as a grid; the water sheet's 4 points aren't on it
    ob.lg.base = False  # same for the base (on by default since 2026-11-11): its side and bottom points aren't on the grid
    return ob


def evaluated_points(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    points = mesh_points(me)
    ev.to_mesh_clear()
    return points


def mesh_points(me):
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def set_size(ob, x, y=None):
    ob.lg.size_x = x
    ob.lg.size_y = x if y is None else y


lg.register()
lg._refresh_all()


def set_test_square(ob, size):
    # Stage both dimensions for one update, forcing fresh erosion even at the same aspect (LG-101).
    ob.lg["size_x"] = size
    ob.pop("lg_erosion_key", None)
    ob.lg.size_y = size


@test("T1", "Scale keeps the big shapes")
def _t1():
    out, worst = [], 0.0

    def broad(z):
        n = int(round(math.sqrt(z.size)))
        k = max(n // 24, 1)
        c = np.pad(np.cumsum(np.cumsum(np.pad(z.reshape(n, n), k, mode="edge"), 0), 1), ((1, 0), (1, 0)))
        m = 2 * k + 1
        return (c[m:, m:] - c[:-m, m:] - c[m:, :-m] + c[:-m, :-m]) / (m * m)

    for kind in lg.TYPES:
        fresh_scene()
        ref = None
        for size in (10.0, 100.0, 1000.0):
            if ref is None:
                ob = add(kind, square=size)
            else:
                set_test_square(ob, size)
            z = evaluated_points(ob)[:, 2] / size
            check(np.isfinite(z).all(), f"{kind} at {size} m has broken heights")
            if ref is None:
                ref, span = z, z.max() - z.min()
                check(span > 0, f"{kind} is flat")
                continue
            # Big shapes must match; fine grain is real-size on purpose (R2: shape layers stop at ~2 m,
            # rock grain is in meters), so compare after removing detail under 1/12 of the width.
            diff = np.abs(broad(z) - broad(ref)).max() / span * 100
            check(diff < 3.0, f"{kind} at {size} m: big shapes differ {diff:.2f}% from 10 m")
            worst = max(worst, diff)
        out.append(kind)
    return f"big shapes within {worst:.2f}% at 10 m / 100 m / 1 km for " + ", ".join(out)


@test("T2", "Detail spacing = size / resolution")
def _t2():
    fresh_scene()
    ob = add()
    for final, res in ((False, 512), (True, 2048)):
        ob.lg.final = final
        for size in (10.0, 200.0, 1000.0):
            set_size(ob, size)
            # Points per side from the count: rock grain pushes points sideways, so x values aren't a grid.
            spacing = size / (math.sqrt(len(evaluated_points(ob))) - 1)
            want = size / res
            check(abs(spacing - want) / want < 0.05, f"spacing {spacing:.4f} m, want {want:.4f} m")
    return "within 5% for Preview 512 and Final 2048 at 10 m, 200 m, 1 km"


@test("T3", "Fit to selection covers the objects")
def _t3():
    fresh_scene()
    ob = add(at=(5, -5, 0))
    cubes = []
    for loc in ((150, 20, 5), (-40, -90, 5)):
        bpy.ops.mesh.primitive_cube_add(size=10, location=loc)
        cubes.append(bpy.context.view_layer.objects.active)
    for c in cubes:
        c.select_set(True)
    check(bpy.ops.landscape.fit_selection() == {'FINISHED'}, "Fit did not finish")
    pts = evaluated_points(ob)[:, :2] + np.array(ob.location[:2])
    lo, hi = pts.min(0), pts.max(0)
    for c in cubes:
        for corner in c.bound_box:
            x, y, _ = c.matrix_world @ lg.Vector(corner)
            check(lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1], f"corner ({x:.0f}, {y:.0f}) not covered")
    check(tuple(ob.location) == (5, -5, 0), "Fit moved the landscape")
    # 10% margin: half-size = 1.1 x the farthest corner from the landscape's centre.
    reach = np.zeros(2)
    for c in cubes:
        for corner in c.bound_box:
            w = c.matrix_world @ lg.Vector(corner)
            reach = np.maximum(reach, np.abs(np.array(w[:2]) - np.array(ob.location[:2])))
    want = 2 * reach * 1.1
    got = np.array((ob.lg.size_x, ob.lg.size_y))
    check(np.allclose(got, want, rtol=0.01), f"size {got.round(1)}, want {want.round(1)} (10% margin)")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    check(not bpy.ops.landscape.fit_selection.poll(), "Fit should be greyed out with nothing selected")
    return f"covers both cubes; landscape stayed at the cursor; size {ob.lg.size_x:.0f} x {ob.lg.size_y:.0f} m"


@test("T4", "Preview vs Final point counts")
def _t4():
    fresh_scene()
    ob = add()
    set_size(ob, 200.0)
    n_prev = len(evaluated_points(ob))
    ob.lg.final = True
    n_final = len(evaluated_points(ob))
    check(n_prev == 513 * 513, f"Preview has {n_prev} points, want {513 * 513}")
    check(n_final == 2049 * 2049, f"Final has {n_final} points, want {2049 * 2049}")
    ob.lg.ultra = True
    n_ultra = len(evaluated_points(ob))
    check(n_ultra == 4097 * 4097, f"Ultra has {n_ultra} points, want {4097 * 4097}")
    ob.lg.ultra = False
    return f"Preview {n_prev:,} / Final {n_final:,} / Ultra {n_ultra:,} points"


@test("T18", "Landscape tab and Add Landscape")
def _t18():
    fresh_scene()
    panel = bpy.types.LG_PT_main
    check(panel.bl_space_type == 'VIEW_3D' and panel.bl_region_type == 'UI', "panel is not in the sidebar")
    check(panel.bl_category == "Landscape", f"tab is '{panel.bl_category}'")
    check(panel.bl_label == "KitBash Landscape Generator", f"header is '{panel.bl_label}'")
    ob = add(at=(12, 34, 0))
    check(tuple(ob.location) == (12, 34, 0), "not placed at the 3D cursor")
    check(ob.lg.is_landscape and lg.landscape_modifier(ob), "not a live landscape")
    return "sidebar tab 'Landscape'; Add places a live landscape at the 3D cursor (button position: manual check)"


@test("T19", "Landscape list")
def _t19():
    fresh_scene()
    a = add("hills", (0, 0, 0))
    b = add("dunes", (300, 0, 0))
    bpy.ops.mesh.primitive_cube_add()
    scene = bpy.context.scene
    # UILists can't be built outside a UI draw, so call the filter with a stand-in self.
    stand_in = type("UL", (), {"bitflag_filter_item": 1 << 30})()
    flags, _ = lg.LG_UL_landscapes.filter_items(stand_in, bpy.context, scene, "objects")
    listed = {ob.name for ob, f in zip(scene.objects, flags) if f}
    check(listed == {a.name, b.name}, f"list shows {sorted(listed)}")
    scene.lg_index = list(scene.objects).index(a)
    check(bpy.context.view_layer.objects.active == a, "picking a row did not make it active")
    return f"lists only the 2 landscapes; picking a row makes it active"


@test("T7a", "Type is saved by key")
def _t7a():
    fresh_scene()
    ob = add("dunes")
    check(ob.lg.type_key == "dunes", f"type_key is '{ob.lg.type_key}'")
    # A user-typed name survives a type change; a generated one follows the type.
    ob.name = "MyBackdrop"
    bpy.context.scene.lg_type = "hills"
    check(ob.name == "MyBackdrop", f"user name was replaced with {ob.name}")
    check(ob.lg.type_key == "hills", "type did not change")
    other = add("mountains")
    bpy.context.scene.lg_type = "dunes"
    check(other.name.startswith("Landscape_SandDunes"), f"generated name is {other.name}")
    # An M1 file stored the type as a list position; it must still load as the right type.
    other.lg.type_key = ""
    other.lg["land_type"] = 2
    check(lg._object_type_key(other.lg) == "dunes", "M1 type position not migrated")
    return "saved by key; user names kept; M1 files migrate"


@test("T20", "Shape controls, Randomize, Reset")
def _t20():
    fresh_scene()
    ob = add("mountains")
    props = ob.lg
    look = lg.TYPES["mountains"]
    check(abs(props.height_m - look["height"] * 200) < 1e-3, f"starts at {props.height_m} m, not the type's look")
    relief = lambda: np.ptp(evaluated_points(ob)[:, 2])
    check(abs(relief() - props.height_m) < 0.01, "Height (m) is not the real relief")
    props.height_m = 25.0
    check(abs(relief() - 25.0) < 0.01, f"relief {relief():.2f} m after setting 25 m")
    set_size(ob, 400.0)
    check(abs(props.height_m - 50.0) < 0.01, "Height did not grow with the size")
    before = evaluated_points(ob)[:, 2].copy()
    for prop, value in (("feature_m", 80.0), ("roughness_pct", 90.0), ("sharpness_pct", 10.0)):
        setattr(props, prop, value)
        check(abs(getattr(props, prop) - value) < 0.01, f"{prop} reads {getattr(props, prop)}")
        after = evaluated_points(ob)[:, 2]
        check(not np.allclose(after, before), f"{prop} did not change the landscape")
        before = after.copy()
    seed = props.seed
    bpy.ops.landscape.randomize()
    check(props.seed != seed, "Randomize kept the seed")
    check(not np.allclose(evaluated_points(ob)[:, 2], before), "new seed, same landscape")
    bpy.ops.landscape.reset_look()
    check(abs(props.height - look["height"]) < 1e-6 and abs(props.sharpness - look["sharpness"]) < 1e-6,
          "Reset did not restore the type's look")
    return "each control changes the landscape; Height = real relief and grows with size; Randomize; Reset"


@test("T21", "Volcano styles and controls")
def _t21():
    fresh_scene()
    ob = add("volcano")
    props = ob.lg
    check(props.style == "strato", f"starts as {props.style}")
    shapes = {}
    for st in lg.TYPES["volcano"]["styles"]:
        props.style = st["key"]
        check(abs(props.height - st["look"]["height"]) < 1e-6, f"{st['key']} did not load its height")
        shapes[st["key"]] = evaluated_points(ob)[:, 2] / props.height_m
    keys = list(shapes)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            check(not np.allclose(shapes[keys[i]], shapes[keys[j]], atol=1e-3), f"{keys[i]} looks like {keys[j]}")
    props.style = "strato"
    before = evaluated_points(ob)[:, 2].copy()
    for prop, value in (("crater_size", 0.9), ("steepness", 0.1), ("gullies", 1.0), ("breach", 0.8),
                        ("crater_depth", 1.0), ("rim_thickness", 1.0)):
        setattr(props, prop, value)
        after = evaluated_points(ob)[:, 2]
        check(not np.allclose(after, before), f"{prop} did not change the volcano")
        before = after.copy()
    bpy.ops.landscape.reset_look()
    check(props.breach == 0.0 and props.style == "strato", "Reset did not restore the volcano defaults")
    return "4 distinct styles; all 6 volcano sliders change it; Reset restores"


@test("T22", "Per-type sliders and dune styles")
def _t22():
    done = []
    for key, rec in lg.TYPES.items():
        if key == "volcano" or not rec.get("controls"):
            continue
        fresh_scene()
        ob = add(key)
        for ctl in rec["controls"]:
            if "styles" in ctl:  # a style-only control (Mesa Floor: Hero Butte)
                ob.lg.style = ctl["styles"][0]
            before = evaluated_points(ob)[:, 2].copy()
            if isinstance(ctl["default"], bool):  # a toggle (Mesa Floor)
                value = not ctl["default"]
            else:
                value = 1.2 if ctl["prop"] == "wind_direction" else (0.1 if ctl["default"] > 0.5 else 0.9)
            setattr(ob.lg, ctl["prop"], value)
            after = evaluated_points(ob)[:, 2]
            check(after.shape != before.shape or not np.allclose(after, before), f"{key}: {ctl['prop']} did nothing")
            done.append(f"{key}.{ctl['prop']}")
    fresh_scene()
    ob = add("dunes")
    shapes = []
    for st in lg.TYPES["dunes"]["styles"]:
        ob.lg.style = st["key"]
        shapes.append(evaluated_points(ob)[:, 2].copy())
    check(not np.allclose(shapes[0], shapes[1]) and not np.allclose(shapes[1], shapes[2]), "dune styles look alike")
    return f"{len(done)} sliders each change their type; 3 distinct dune styles"


@test("T24", "Prebuilt node groups are current (fast type switching)")
def _t24():
    from kitbash_landscape_generator import nodes
    check(os.path.exists(nodes.LIBRARY), "node_groups.blend missing: run tests/build_library.py")
    with bpy.data.libraries.load(nodes.LIBRARY, link=False) as (src, dst):
        names = list(src.node_groups)
        dst.node_groups = list(names)  # a copy: Blender swaps the names for the loaded groups in place
    stale = [ng.name for ng in dst.node_groups if ng.name.startswith(nodes.GROUP_NAME) and ng.get("kb_version") != nodes.GROUP_VERSION]  # sub-groups (KB Landscape Cut) have their own version
    for ng in dst.node_groups:
        bpy.data.node_groups.remove(ng)
    want = {f"{nodes.GROUP_NAME} {t['recipe']:02d}" for t in lg.TYPES.values()}
    check(want <= set(names), f"node_groups.blend lacks {sorted(want - set(names))}: run tests/build_library.py")
    check(not stale, f"node_groups.blend is out of date ({len(stale)} groups): run tests/build_library.py")
    return f"{len(names)} groups at version {nodes.GROUP_VERSION}"


@test("T25", "Presets save, load, rename, delete")
def _t25():
    import tempfile
    from kitbash_landscape_generator import presets
    tmp = os.path.join(tempfile.mkdtemp(), "presets.json")
    real = presets.path
    presets.path = lambda: tmp  # never touch the artist's own presets
    try:
        fresh_scene()
        ob = add("volcano")
        ob.lg.style = "caldera"
        ob.lg.seed, ob.lg.roughness_pct, ob.lg.crater_size = 4242, 80.0, 0.7
        bpy.ops.landscape.preset_save(name="Test Volcano")
        check("Test Volcano" in presets.load_all(), "preset was not saved")
        fresh_scene()
        other = add("hills")
        bpy.context.scene.lg_preset = "Test Volcano"
        bpy.ops.landscape.preset_load()
        check(other.lg.type_key == "volcano" and other.lg.style_key == "caldera", "type/style not restored")
        check(other.lg.seed == 4242 and abs(other.lg.crater_size - 0.7) < 1e-6, "sliders not restored")
        presets.rename("Test Volcano", "Renamed")
        check("Renamed" in presets.load_all(), "rename failed")
        presets.delete("Renamed")
        check(not presets.load_all(), "delete failed")
        # A folder picked per .blend holds the presets; the list shows the 5 most recently saved (Mike, LG-007).
        import time
        folder = tempfile.mkdtemp()
        presets.path = real
        bpy.context.scene.lg_preset_dir = folder
        for i in range(6):
            bpy.ops.landscape.preset_save(name=f"P{i}")
            time.sleep(0.02)
        check(os.path.exists(os.path.join(folder, "kitbash_landscape_presets.json")), "presets were not saved in the picked folder")
        shown = [it[0] for it in lg._preset_enum(None, bpy.context)]
        check(shown == ["P5", "P4", "P3", "P2", "P1"], f"the list should show the 5 most recent, newest first: {shown}")
        bpy.context.scene.lg_preset_all = True
        shown = [it[0] for it in lg._preset_enum(None, bpy.context)]
        bpy.context.scene.lg_preset_all = False
        check(len(shown) == 6 and shown[-1] == "P0", f"Show All should list all 6: {shown}")
    finally:
        presets.path = real
        bpy.context.scene.lg_preset_dir = ""
    return "volcano caldera look saved, loaded onto a Hills landscape, renamed, deleted; saved in a picked folder, 5 most recent listed"


MASKS = ("lg_height", "lg_slope", "lg_curvature", "lg_flow", "lg_wear", "lg_deposit", "lg_talus", "lg_depth")


def masks_of(ob, *, with_points=False):
    lg.sync_object(ob)  # Add's first sync runs before the mesh exists; erosion runs on the next one
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    out = {}
    for name in MASKS:
        if name in me.attributes:
            a = np.empty(len(me.vertices))
            me.attributes[name].data.foreach_get("value", a)
            out[name] = a
    result = (out, mesh_points(me)) if with_points else out
    ev.to_mesh_clear()
    return result


@test("T9", "Masks exist and are 0-1; wear and deposit vary")
def _t9():
    eroded = 0
    for key, rec in lg.TYPES.items():
        fresh_scene()
        ob = add(key)
        m = masks_of(ob)
        missing = [n for n in MASKS if n not in m]
        check(not missing, f"{key}: missing {missing}")
        for n, a in m.items():
            check(np.isfinite(a).all() and a.min() >= -1e-6 and a.max() <= 1 + 1e-6, f"{key}: {n} outside 0-1 ({a.min():.3f}..{a.max():.3f})")
        check(np.ptp(m["lg_height"]) > 0.99 and np.ptp(m["lg_slope"]) > 0.05, f"{key}: height/slope masks flat")
        if rec.get("erosion") and ob.lg.erosion_amount > 0:
            eroded += 1
            check(m["lg_flow"].max() > 0.5, f"{key}: no channels in the flow mask")
            check(m["lg_wear"].max() > 0.05 or m["lg_deposit"].max() > 0.05, f"{key}: erosion left no wear or deposit")
            mid = np.zeros(len(m["lg_wear"]), bool)
            for n in ("lg_wear", "lg_deposit"):  # the masks measured the uplift: deposit 1 on 89% of Mountains (LG-075)
                full = float((m[n] > 0.99).mean())
                check(full < 0.2, f"{key}: {n} at 1 on {full:.0%} of the surface, want under 20%")
                mid |= (m[n] > 0.1) & (m[n] < 0.9)
            check(mid.mean() > 0.1, f"{key}: wear or deposit in 0.1-0.9 on {mid.mean():.0%} of the surface, want over 10%")
            check(m["lg_talus"].min() >= 0.0, f"{key}: lg_talus under 0 ({m['lg_talus'].min():.4f}): the cubic read undershoots unless clamped")
            if rec["erosion"].get("scree"):  # rockfall debris marked where it came to rest (LG-080)
                check(m["lg_talus"].max() > 0.99, f"{key}: lg_talus never reaches 1 ({m['lg_talus'].max():.2f}): no talus")
        if not (rec.get("erosion") or {}).get("scree"):
            check(m["lg_talus"].max() == 0.0, f"{key}: lg_talus should be 0 without rockfall, up to {m['lg_talus'].max():.2f}")
    fresh_scene()
    ob = add("mountains")
    m = masks_of(ob)
    wet = m["lg_flow"] > 0.6
    check(m["lg_curvature"][wet].mean() > m["lg_curvature"].mean(), "flow should run in hollows (high curvature)")
    fresh_scene()
    ob = add("mesa")
    check((masks_of(ob)["lg_slope"] > 0.6).mean() > 0.01, "Mesa cliffs should be steep in the slope mask")
    return f"{len(MASKS)} masks on all {len(lg.TYPES)} types, in 0-1; flow in hollows; {eroded} eroded types have flow and wear/deposit"


@test("T28", "Mask viewer colours the landscape by the picked mask")
def _t28():
    fresh_scene()
    ob = add("mountains")
    lg.sync_object(ob)

    def view_colors():
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        check("lg_view" in me.attributes, "no lg_view colour attribute")
        c = np.empty(len(me.vertices) * 4)
        me.attributes["lg_view"].data.foreach_get("color", c)
        ev.to_mesh_clear()
        return c.reshape(-1, 4)
    seen = {}
    for key in ("HEIGHT", "SLOPE", "FLOW"):
        ob.lg.show_mask = key
        c = view_colors()
        check(np.ptp(c[:, 0]) > 0.3, f"{key}: viewer colours don't vary")
        seen[key] = c[:, 0].copy()
    check(not np.allclose(seen["HEIGHT"], seen["SLOPE"]), "Height and Slope show the same colours")
    check(ob.data.color_attributes.active_color_name == "lg_view", "lg_view is not the shown colour attribute")
    ob.lg.show_mask = 'HEIGHT'
    g = view_colors()
    check(np.allclose(g[:, 0], g[:, 1]) and np.allclose(g[:, 1], g[:, 2]), "Grayscale should be gray (R = G = B)")
    ob.lg.mask_colors = 'HEAT'
    h = view_colors()
    check(not np.allclose(h[:, 0], h[:, 2]), "Heatmap should be coloured")
    ob.lg.mask_colors = 'GRAY'
    ob.lg.show_mask = 'NONE'
    check(np.allclose(view_colors()[:, :3], 0.0), "None should leave no mask colours")
    return "Height, Slope, Flow differ; Grayscale is gray, Heatmap coloured; None clears it"


@test("T10", "Terraces")
def _t10():
    done = []
    for key in ("mesa", "canyon", "badlands", "cliffs", "mountains"):
        fresh_scene()
        ob = add(key)
        ob.lg.erosion_amount = 0.0  # the plain shape, so the steps aren't eroded away
        plain = evaluated_points(ob)[:, 2].copy()
        ob.lg.terrace_strength = 0.0
        check(np.allclose(evaluated_points(ob)[:, 2], plain), f"{key}: Strength 0 changed the shape")
        ob.lg.terraces, ob.lg.terrace_strength, ob.lg.terrace_tilt = 6, 1.0, 0.0
        z = evaluated_points(ob)[:, 2]
        check(not np.allclose(z, plain), f"{key}: terraces did nothing")
        if key == "mountains":  # steady relief: count the benches in the height histogram
            zn = (z - z.min()) / np.ptp(z)
            hist = np.histogram(zn, bins=120)[0].astype(float)
            peaks = [i for i in range(1, 119) if hist[i] > hist[i - 1] and hist[i] >= hist[i + 1] and hist[i] > 1.8 * np.median(hist)]
            merged = [p for j, p in enumerate(peaks) if j == 0 or p - peaks[j - 1] > 4]
            check(4 <= len(merged) <= 8, f"mountains: {len(merged)} benches for 6 terraces")
            done.append(f"mountains {len(merged)} benches for 6")
        done.append(key)
    return "Strength 0 leaves the shape; terraces change " + ", ".join(done)


@test("T27", "Water level")
def _t27():
    fresh_scene()
    ob = add("mountains")

    def water_z():
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        wet = np.zeros(len(me.vertices), bool)
        if "lg_water" in me.attributes:
            me.attributes["lg_water"].data.foreach_get("value", wet)
        ev.to_mesh_clear()
        return co[wet], co[~wet]
    check(not ob.lg.water, "Mountains should start without water")
    w, land = water_z()
    check(len(w) == 0, "water off should add no water")
    lg.sync_object(ob)
    key = ob.get("lg_erosion_key")
    ob.lg.water, ob.lg.water_level = True, 0.4
    w, land = water_z()
    check(ob.get("lg_erosion_key") == key, "turning water on re-ran erosion")
    lo, hi = land[:, 2].min(), land[:, 2].max()
    check(len(w) == 4 and np.ptp(w[:, 2]) < 1e-4, "water should be one flat sheet")
    check(abs(w[0, 2] - (lo + 0.4 * (hi - lo))) < 0.01 * (hi - lo), "water not at 40% of the relief")
    check(abs(np.abs(w[:, 0]).max() - ob.lg.size_x / 2) < 1e-3, "water should cover the landscape exactly")
    below = np.mean(land[:, 2] < w[0, 2])
    check(0.05 < below < 0.95, f"{below:.0%} of the ground under water: should be partly flooded")
    d = masks_of(ob)["lg_depth"]
    check(d.max() > 0.3 and (d > 0).mean() < 0.95 and (d == 0).mean() > 0.05, "water depth mask should be 0 on land, growing under water")
    z_before = w[0, 2]
    ob.lg.height_m = ob.lg.height_m * 2
    w, land = water_z()
    check(abs(w[0, 2] / z_before - 2.0) < 0.05, "water should follow Height")
    fresh_scene()
    ob = add("cliffs", keep_water=True)
    check(ob.lg.water, "Coastal Cliffs should start with the sea on")
    return f"off: none; on: flat sheet at 40% covering the landscape, {below:.0%} flooded; follows Height; Cliffs sea on"


@test("T29", "Bake to mesh keeps the shape and masks; Restore rebuilds it")
def _t29():
    fresh_scene()
    ob = add("mountains")
    ob.lg.water, ob.lg.water_level = True, 0.3
    lg.sync_object(ob)
    before = evaluated_points(ob)
    arr = ob.modifiers.new("Artist array", 'ARRAY')  # the artist's own modifier must not be baked in twice
    arr.count = 2
    with bpy.context.temp_override(active_object=ob, object=ob):
        check(bpy.ops.landscape.bake(save_preset=False) == {'FINISHED'}, "Bake did not finish")
    check(list(ob.modifiers) == [arr] and not ob.lg.is_landscape, "baked object should keep only the artist's modifiers")
    check(not any(m is not None and m.name.startswith(lg.nodes.WATER_MATERIAL) for m in ob.data.materials), "water material left on the ground")
    me = ob.data
    for name in ("lg_height", "lg_slope", "lg_flow", "lg_depth"):
        check(name in me.attributes, f"bake lost the {name} mask")
    check(len(me.vertices) == len(before) - 4, "water should leave the landscape mesh")
    water = bpy.data.objects.get(f"{ob.name}_Water")
    check(water is not None and len(water.data.vertices) == 4, "water should be its own 4-point object")
    check(water.data.materials and water.data.materials[0].name.startswith(lg.nodes.WATER_MATERIAL), "water lost its material")
    zb = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", zb)
    check(lg.RECIPE_KEY in ob.keys(), "settings not kept on the baked mesh")
    with bpy.context.temp_override(active_object=ob, object=ob):
        check(bpy.ops.landscape.restore() == {'FINISHED'}, "Restore did not finish")
    live = bpy.context.view_layer.objects.active
    check(water.hide_get(), "Restore should hide the baked water with the baked mesh")
    check(live is not ob and lg.landscape_modifier(live) and live.lg.water, "Restore should add a live landscape with the same settings")
    lg.sync_object(live)
    after = evaluated_points(live)
    land = after[:-4] if live.lg.water else after
    check(np.allclose(np.sort(land[:, 2]), np.sort(zb.reshape(-1, 3)[:, 2]), atol=1e-3 * np.ptp(zb)), "restored landscape doesn't match the baked mesh")
    ob[lg.RECIPE_KEY] = '{"type": "no_such_type"}'
    with bpy.context.temp_override(active_object=ob, object=ob):
        check(bpy.ops.landscape.restore() == {'CANCELLED'}, "Restore should refuse an unknown type")
    return "plain mesh with masks, water its own object, artist modifiers untouched; Restore rebuilds the same heights, refuses unknown types"


def mesh_report(ob):
    """Evaluated mesh: points, open (boundary) edges, non-manifold edges, cave faces and their bounds."""
    import bmesh
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    open_edges = sum(1 for e in bm.edges if e.is_boundary)
    bad = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    cave = me.attributes.get("lg_cave")
    cave_pts = np.zeros((0, 3))
    if cave is not None:
        flags = [d.value for d in cave.data]
        idx = sorted({i for f, flag in zip(me.polygons, flags) if flag for i in f.vertices})
        cave_pts = co.reshape(-1, 3)[idx]
    slope = me.attributes.get("lg_slope")
    slope_ok = slope is not None and all(math.isfinite(d.value) for d in slope.data)
    bm.free()
    ev.to_mesh_clear()
    return co.reshape(-1, 3), open_edges, bad, cave_pts, slope_ok


@test("T30", "Cave patch: watertight, local, real size")
def _t30():
    fresh_scene()
    ob = add("mountains")
    base, base_open, _bad, _c, _s = mesh_report(ob)
    ob.lg.cave_layout = 'ENTRANCE'
    check(abs(ob.lg.cave_size - 12.0) < 1e-6, f"a 200 m landscape's first cave should start 12 m wide, got {ob.lg.cave_size}")
    t0 = time.time()
    pts, open_edges, bad, cave, slope_ok = mesh_report(ob)
    dt = time.time() - t0
    check(len(cave) > 50, "no cave carved")
    check(open_edges == base_open and bad == 0, f"seam not watertight: {open_edges} open edges (landscape border {base_open}), {bad} non-manifold")
    check(slope_ok, "cave walls are missing the masks")
    c = cave.mean(axis=0)
    reach = ob.lg.cave_size * 3 + 1.5 * max(ob.lg.cave_size, 2 * ob.lg.cave_height) + 4.0  # the cave plus the face raised over its mouth
    far = lambda p: p[np.hypot(p[:, 0] - c[0], p[:, 1] - c[1]) > reach]
    a, b = far(base), far(pts)
    check(len(a) == len(b) and np.allclose(np.sort(a[:, 2]), np.sort(b[:, 2])), "the cave changed the landscape away from it")
    w1 = float(np.linalg.norm(np.ptp(cave, axis=0)))  # its 3D extent: the mouth may face another way at a new size
    set_size(ob, 400.0)
    _p, open2, bad2, cave2, _s = mesh_report(ob)
    check(open2 > 0 and bad2 == 0 and len(cave2) > 50, f"cave lost on a bigger landscape: {len(cave2)} cave points (want over 50), {bad2} non-manifold edges (want 0), {open2} open edges")
    w2 = float(np.linalg.norm(np.ptp(cave2, axis=0)))
    check(abs(w2 / w1 - 1.0) < 0.2, f"cave should keep its real size when the landscape doubles: {w1:.1f} m -> {w2:.1f} m")
    return f"12 m entrance, {len(cave)} cave points, only the border open, rest untouched, {dt:.2f} s; {w1:.1f} m -> {w2:.1f} m at 2x size"


def cave_mesh(ob):
    """The cave object's evaluated mesh: (points, closed, floor-face centres, faces)."""
    import bmesh
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    lw = bm.verts.layers.bool.get("lg_water")  # puddle water is its own open sheet, split off at bake like the landscapes' (D180)
    if lw is not None:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[lw]], context='VERTS')
    closed = all(e.is_manifold for e in bm.edges) and len(bm.edges) > 0
    # One piece: loose bits floating off the cave (Mike) count as a second island.
    seen, islands = set(), 0
    for v0 in bm.verts:
        if v0.index in seen:
            continue
        islands += 1
        todo = [v0]
        seen.add(v0.index)
        while todo:
            v = todo.pop()
            for e in v.link_edges:
                o = e.other_vert(v)
                if o.index not in seen:
                    seen.add(o.index)
                    todo.append(o)
    closed = closed and islands == 1
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    # The inside only (D196): the cave is a hollow rock body now, and its outside (lg_outer) is not the cave's
    # shape (the hull's top faces down into the rock like a floor).
    outer = np.zeros(len(me.vertices), bool)
    if me.attributes.get("lg_outer") is not None:
        me.attributes["lg_outer"].data.foreach_get("value", outer)
    floor = np.array([f.center[:] for f in me.polygons if f.normal.z < -0.95 and not any(outer[i] for i in f.vertices)])
    n = len(me.polygons)
    bm.free()
    ev.to_mesh_clear()
    return co.reshape(-1, 3)[~outer], closed, floor, n


def cave_hits(ob, origin, direction, most=4):
    """Distances along a ray to each surface of the cave's evaluated mesh it crosses, nearest first."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    ev.to_mesh_clear()
    o, d, out, gone = Vector(origin), Vector(direction).normalized(), [], 0.0
    for _ in range(most):
        hit = tree.ray_cast(o, d)
        if hit[0] is None:
            break
        gone += hit[3]
        out.append(gone)
        o = hit[0] + d * 1e-3
        gone += 1e-3
    return out


@test("T14", "Cave object: closed rock body, open mouth, Lip, walk-in floor, real-size mouth")
def _t14():
    fresh_scene()
    check(bpy.ops.landscape.add_cave() == {'FINISHED'}, "Add Cave did not finish")
    ob = bpy.context.view_layer.objects.active
    c = ob.lg_cave
    check(c.is_cave and lg.caves.cave_modifier(ob), "Add Cave should make a cave object")
    c.wiggle = 0.0  # straight, so the walkway is the middle strip (talus rises at the sides)
    t0 = time.time()
    pts, closed, floor, n = cave_mesh(ob)
    dt = time.time() - t0
    check(closed, "the cave mesh should be one closed solid (the rock body round the cave, D196)")
    near = floor[(floor[:, 1] > 0.0) & (floor[:, 1] < c.depth * 0.5) & (np.abs(floor[:, 0]) < c.width * 0.2)]  # the walkway behind the mouth (the rounded front pokes out of the face and is cut away); talus rises at the sides
    check(len(near) > 0 and np.abs(near[:, 2]).max() < 0.12 * c.height, f"the floor by the mouth should be flat at 0 (off by {np.abs(near[:, 2]).max():.2f} m)")
    sec = pts[np.abs(pts[:, 1] - c.width * 0.5) < c.width * 0.08]
    w, h = np.ptp(sec[:, 0]), sec[:, 2].max()
    check(abs(w / c.width - 1) < 0.3 and abs(h / c.height - 1) < 0.3, f"mouth {w:.1f} x {h:.1f} m, set {c.width:.0f} x {c.height:.0f} m")
    check(c.depth < pts[:, 1].max() < c.depth + c.width, f"cave should run back about {c.depth:.0f} m, reaches {pts[:, 1].max():.1f} m")
    check(pts[:, 1].min() < 0, "the front should poke out in front of the mouth, through the face")
    # The open mouth (5.3a, D196): from mid-passage, looking out at head height, nothing in the way; the floor
    # runs out in front. Sideways through the mouth's wall: the inside, then the rock's outside, a wall the Lip
    # slider sets apart (at least 1.5 Preview voxels, the narrower of the half width and the height over 6).
    out_hits = cave_hits(ob, (0.0, c.depth * 0.3, c.height * 0.5), (0.0, -1.0, 0.0))
    check(not out_hits, f"the mouth should be open: looking out from inside hit rock {out_hits[0]:.1f} m away" if out_hits else "")
    check(cave_hits(ob, (0.0, -c.width * 0.1, 2.0), (0.0, 0.0, -1.0)), "the floor should run out of the mouth")

    def wall(lip):
        c.lip = lip
        # Sideways through the wall just behind the face cut, under the roof's ledges: the mouth's rock, the only
        # wall Lip thins (behind the mouth it stays at least 3 Preview voxels, D197).
        up = cave_hits(ob, (0.0, c.width * 0.4, c.height * 0.3), (1.0, 0.0, 0.0))
        return (up[1] - up[0]) if len(up) >= 2 else 0.0, max(c.width * lg.caves.lip_thickness(lip), 1.5 * min(c.width * 0.5, c.height) / 6.0)
    thin, want_thin = wall(0.1)
    mid, want_mid = wall(0.55)
    thick, want_thick = wall(1.0)
    # Every step of the slider counts, the default included (first-pass review: under 0.25 it did nothing).
    check(all(0.6 < a / b < 1.6 for a, b in ((thin, want_thin), (mid, want_mid), (thick, want_thick))) and thin < mid < thick,
          f"the rock over the mouth should be as thick as Lip sets: {thin:.1f} / {mid:.1f} / {thick:.1f} m at Lip 0.1 / 0.55 / 1 (want {want_thin:.1f} / {want_mid:.1f} / {want_thick:.1f})")
    c.lip = 0.1
    c.chamber, c.ceiling = 30.0, 15.0
    pc, closed2, _f, _n = cave_mesh(ob)
    back = pc[pc[:, 1] > c.depth * 0.8]
    check(closed2 and np.ptp(back[:, 0]) > 20 and back[:, 2].max() > 11, f"chamber should be about 30 m wide, 15 m tall: {np.ptp(back[:, 0]):.1f} x {back[:, 2].max():.1f} m")
    c.chamber, c.drop = 0.0, 5.0
    pd, closed3, _f, _n = cave_mesh(ob)
    low = pd[pd[:, 1] > c.depth * 0.85, 2].min()
    check(closed3 and -6.0 < low < -4.0, f"Drop 5 m: the floor at the back should be about 5 m down, got {low:.1f} m")
    c.drop = 0.0
    c.chamber, c.chamber_drop = 30.0, 8.0
    pk, closed4, _f, _n = cave_mesh(ob)
    sunk = pk[pk[:, 1] > c.depth * 0.85, 2].min()
    check(closed4 and sunk < -6.0, f"Chamber Drop 8 m: the chamber floor should sink about 8 m, got {sunk:.1f} m")
    c.ramp, c.wiggle = True, 0.0  # Ramp into Chamber: a walkable slope down the middle, not a drop
    pr, closed_r, _f, _n = cave_mesh(ob)
    mid = pr[(np.abs(pr[:, 0]) < c.width * 0.15) & (pr[:, 1] > c.depth * 0.45) & (pr[:, 1] < c.depth + c.chamber * 0.4)]
    bins = {}
    for x, y, z in mid:
        bins.setdefault(int(y), []).append(z)
    walk = [min(v) for _k, v in sorted(bins.items())]
    worst = max(abs(a - b) for a, b in zip(walk, walk[1:]))
    check(closed_r and worst < 1.0 and walk[0] - walk[-1] > 5.0, f"ramp should walk down about 8 m at a walkable slope: drops {walk[0] - walk[-1]:.1f} m, worst step {worst:.2f} m")
    c.rubble, c.roughness = 1.0, 1.0  # the worst case for loose pieces and holes: lots of rock, ramp on
    _p, one_piece, _f, _n = cave_mesh(ob)
    check(one_piece, "with Rubble and the ramp on the cave should still be one closed piece (no holes or loose bits)")
    c.rubble, c.roughness, c.ramp = 0.5, 0.5, False
    c.chamber, c.chamber_drop, c.wiggle, c.depth = 0.0, 0.0, 1.0, 60.0  # room for a swing each way
    pw, _c, _f, _n = cave_mesh(ob)
    mid = pw[(pw[:, 1] > c.width) & (pw[:, 2] > c.height * 0.3)]
    check(mid[:, 0].min() < -c.width * 0.3 and mid[:, 0].max() > c.width * 0.3, "Wiggle should swing both left and right")
    c.wiggle, c.depth = 0.3, 30.0
    c.detail = 'HIGH'
    _p, closed5, _f, n_high = cave_mesh(ob)
    check(closed5 and n_high > n * 2, f"High detail should build a finer cave: {n:,} -> {n_high:,} faces")
    c.detail = 'PREVIEW'
    # Rubble is separate rock pieces over the shell (D107): none at Rubble 0, many at 1; never cut into the shell.
    def rocks_in(o):
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        return sum(1 for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == o and "KB Rock" in i.object.name)
    c.rubble = 0.0
    p0, _c0, _f0, n0 = cave_mesh(ob)
    r0 = rocks_in(ob)
    c.rubble = 1.0
    p1, _c1, _f1, n1 = cave_mesh(ob)
    r1 = rocks_in(ob)
    check(r0 == 0 and r1 > 10, f"Rubble 0 should have no rocks and Rubble 1 many: {r0} vs {r1}")
    check(n0 == n1, f"rocks should never change the cave shell: {n0:,} vs {n1:,} faces")
    c.chamber, c.chamber_drop, c.ramp = 30.0, 8.0, True
    with_ramp = rocks_in(ob)
    c.ramp = False
    no_ramp = rocks_in(ob)
    # The ramp carries no rocks while the walls are dialled in (Mike, D116), so it may only cover floor rocks.
    check(with_ramp <= no_ramp, f"the ramp should add no rocks of its own: {with_ramp} vs {no_ramp}")
    c.chamber, c.chamber_drop = 0.0, 0.0
    c.rubble, c.seed = 0.5, 7
    p7, _c, _f, _n = cave_mesh(ob)
    check(len(p7) != len(pts) or not np.allclose(p7, pts), "a new seed should change the cave")
    seed = c.seed
    check(bpy.ops.landscape.randomize_cave() == {'FINISHED'} and c.seed != seed, "Randomize should pick a new seed")
    # Reset puts the shape back, keeping the seed (as on the landscapes).
    c.width, c.depth, c.rubble = 30.0, 90.0, 0.9
    seed = c.seed
    check(bpy.ops.landscape.reset_cave() == {'FINISHED'} and c.width == 12.0 and c.depth == 30.0 and c.rubble == 0.5 and c.seed == seed,
          "Reset should put the cave's sizes back and keep its seed")
    # Presets: a cave saves to the same list as the landscapes and loads back onto a cave.
    import tempfile
    from kitbash_landscape_generator import presets
    tmp = os.path.join(tempfile.mkdtemp(), "presets.json")
    real = presets.path
    presets.path = lambda: tmp  # never touch the artist's own presets
    try:
        c.width, c.chamber = 21.0, 40.0
        check(bpy.ops.landscape.preset_save(name="Test Cave") == {'FINISHED'}, "Save Preset should save a cave")
        check(presets.load_all()["Test Cave"].get("kind") == "cave", "a cave preset should be marked as a cave")
        bpy.ops.landscape.reset_cave()
        bpy.context.scene.lg_preset = "Test Cave"
        check(bpy.ops.landscape.preset_load() == {'FINISHED'} and c.width == 21.0 and c.chamber == 40.0, "loading a cave preset should restore the cave")
    finally:
        presets.path = real
    return f"closed, {n:,} faces in {dt:.2f} s; mouth {w:.1f} x {h:.1f} m (set 12 x 6), flat floor, {pts[:, 1].max():.0f} m deep; chamber, drop, ramp, rubble, seed, Reset, presets work"


@test("T11", "Erosion carves Mountains steeper as it rises")
def _t11():
    fresh_scene()
    ob = add("mountains")
    out = []
    for amount in (0.0, 0.5, 1.0):
        ob.lg.erosion_amount = amount
        lg.sync_object(ob)
        p = evaluated_points(ob)
        check(np.isfinite(p).all(), f"Erosion {amount}: NaN in the landscape")
        n = int(round(np.sqrt(len(p))))
        z = p[:n * n, 2].reshape(n, n)
        gy, gx = np.gradient(z, ob.lg.size_x / (n - 1))
        out.append(float(np.percentile(np.degrees(np.arctan(np.hypot(gx, gy))), 99)))
    # D211 (Mike, LG-076): incision 1.8 cuts V valleys and steep walls, so the steepest slopes rise with erosion (they fell at 0.5).
    check(out[0] < out[1] <= out[2] + 0.5, f"steepest slopes should rise as erosion carves: {[round(v, 1) for v in out]}")
    return "99th-percentile slope " + " -> ".join(f"{v:.1f}" for v in out) + " deg at Erosion 0 / 0.5 / 1"


@test("T12", "Final build time")
def _t12():
    fresh_scene()
    t0 = time.time()
    ob = add("mountains")
    ob.lg.size_x = ob.lg.size_y = 1000.0
    ob.lg.final = True
    lg.sync_object(ob)
    evaluated_points(ob)
    dt = time.time() - t0
    check(dt <= 60.0, f"1 km at High took {dt:.0f} s (limit 60 s)")
    return f"1 km Mountains at High with erosion: {dt:.1f} s (limit 60 s)"


@test("T26", "Proportional Feature Scaling: any size change keeps feature size")
def _t26():
    fresh_scene()
    ob = add("hills")
    set_size(ob, 400.0)
    fs, h_m = ob.lg.feature_scale, ob.lg.height_m
    ob.lg.proportional = True
    bpy.ops.landscape.scale_size(factor=2.0)
    check(abs(ob.lg.feature_scale - fs * 2) < 1e-3, f"features across {ob.lg.feature_scale} != {fs * 2}")
    check(abs(ob.lg.height_m - h_m) < 0.01 * h_m, "height in meters changed")
    ob.lg.size_x = ob.lg.size_y = 1600.0  # a typed size follows the toggle too, not just 2X/4X
    check(abs(ob.lg.feature_scale - fs * 4) < 1e-3, f"typed size: features across {ob.lg.feature_scale} != {fs * 4}")
    ob.lg.proportional = False
    fs2 = ob.lg.feature_scale
    bpy.ops.landscape.scale_size(factor=2.0)
    check(abs(ob.lg.feature_scale - fs2) < 1e-6, "off: shapes should just grow")
    return f"on: {fs:.1f} -> {fs * 2:.1f} (2X) -> {fs * 4:.1f} (typed size) features across, height kept; off: unchanged"


@test("T23", "Big seeds stay smooth; Add keeps size")
def _t23():
    fresh_scene()
    ob = add("craters")
    ob.lg.size_x = ob.lg.size_y = 800.0
    for seed in (0, 71830, 99999):
        ob.lg.seed = seed
        z = evaluated_points(ob)[:, 2]
        flat = np.mean(np.abs(np.diff(z)) < 1e-6)
        check(flat < 0.05, f"seed {seed}: {flat:.0%} of steps are flat (blocky)")
        # A crater field is bowls in rolling ground: what's left after removing the broad shapes
        # skews low (pits). Plain noise with no craters (the old big-seed bug) has no skew.
        n = int(round(math.sqrt(z.size)))
        g = z.reshape(n, n)
        k = 4
        c = np.pad(np.cumsum(np.cumsum(np.pad(g, k, mode="edge"), 0), 1), ((1, 0), (1, 0)))
        m = 2 * k + 1
        fine = g - (c[m:, m:] - c[:-m, m:] - c[m:, :-m] + c[:-m, :-m]) / (m * m)
        skew = float((fine ** 3).mean() / max(fine.std(), 1e-12) ** 3)
        check(skew < -0.5, f"seed {seed}: no crater field (pit skew {skew:.2f})")
    ob.lg.detail = 'FINAL'
    b = add("cliffs")
    check((b.lg.size_x, b.lg.size_y, b.lg.detail) == (800.0, 800.0, 'FINAL'), "Add did not keep size/detail")
    return "seeds 0 / 71830 / 99999 smooth; new landscape keeps 800 m and Final"


@test("T5", "All types build")
def _t5():
    built = 0
    for kind in lg.TYPES:
        styles = [st["key"] for st in lg.TYPES[kind].get("styles", ())] or [None]
        for st in styles:
            fresh_scene()
            ob = add(kind)
            if st:
                ob.lg.style = st
            z = evaluated_points(ob)[:, 2]
            check(z.size > 1000 and np.isfinite(z).all(), f"{kind}/{st}: broken mesh")
            # The stretch makes relief = Height by construction, so check the surface really varies:
            # not one spike or step with everything else flat.
            spread = np.percentile(z, 95) - np.percentile(z, 5)
            check(spread > 0.05 * np.ptp(z), f"{kind}/{st}: flat apart from a few points")
            built += 1
    return f"{len(lg.TYPES)} types, {built} type/style combinations build, finite and not flat"


@test("T7", "Same seed, same result")
def _t7():
    for kind in ("mountains", "dunes", "craters", "volcano"):
        fresh_scene()
        a = add(kind)
        a.lg.seed = 7
        first = evaluated_points(a)[:, 2].copy()
        b = add(kind)
        b.lg.seed = 7
        check(np.array_equal(first, evaluated_points(b)[:, 2]), f"{kind}: two builds with seed 7 differ")
        b.lg.seed = 8
        check(not np.allclose(first, evaluated_points(b)[:, 2]), f"{kind}: seeds 7 and 8 match")
        b.lg.seed = 7
        check(np.array_equal(first, evaluated_points(b)[:, 2]), f"{kind}: seed 7 changed after a round trip")
    return "mountains, dunes, craters, volcano: same seed matches exactly, a new seed differs"


@test("T8", "Controls are plain (auto part)")
def _t8():
    # Not drawn in the panel: bookkeeping, or the raw values behind the meter/percent sliders.
    internal = {"rna_type", "name", "is_landscape", "type_key", "look_set", "style_key", "final", "ultra",
                "height", "feature_scale", "roughness", "sharpness", "cave_size_set"}
    props = [p for p in bpy.types.Object.bl_rna.properties["lg"].fixed_type.properties if p.identifier not in internal]
    missing = [p.identifier for p in props if len((p.description or "").strip()) < 10]
    check(not missing, f"controls without a tooltip: {missing}")
    ops = [c for c in vars(lg).values() if isinstance(c, type) and issubclass(c, bpy.types.Operator) and c is not bpy.types.Operator]
    no_desc = [o.bl_idname for o in ops if len((getattr(o, "bl_description", "") or "").strip()) < 10]
    check(ops and not no_desc, f"buttons without a tooltip: {no_desc}")
    return f"{len(props)} controls and {len(ops)} buttons all have tooltips (plain-language review: manual)"


@test("T31", "Cave UVs: a few natural islands, square, even")
def _t31():
    # Mike (D149): the UV map splits only where the cave does (floor, walls, chamber), never into lots of small
    # islands; squares stay square and the texel density even.
    fresh_scene()
    bpy.ops.landscape.add_cave()
    ob = bpy.context.view_layer.objects.active
    c = ob.lg_cave
    c.rock, c.chamber, c.ceiling = 'LAVA', 30.0, 16.0
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    check(me.uv_layers.get("UVMap") is not None, "the cave should have a UVMap")
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    li = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', li); li = li.reshape(-1, 3)
    vi = np.zeros(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', vi); vi = vi.reshape(-1, 3)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    uv = np.zeros(len(me.loops) * 2); me.uv_layers["UVMap"].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    e1, e2 = co[vi[:, 1]] - co[vi[:, 0]], co[vi[:, 2]] - co[vi[:, 0]]
    f1, f2 = uv[li[:, 1]] - uv[li[:, 0]], uv[li[:, 2]] - uv[li[:, 0]]
    a3 = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
    a2 = np.abs(f1[:, 0] * f2[:, 1] - f1[:, 1] * f2[:, 0]) / 2
    ok = a3 > 1e-9
    r = (a2[ok] / a3[ok]) / (a2[ok].sum() / a3[ok].sum())
    even = float(((r > 0.5) & (r < 2.0)) @ (a3[ok] / a3[ok].sum()))
    # How square: the longest over the shortest stretch of each triangle's UVs.
    nrm = np.cross(e1, e2); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-12
    ax = e1 / (np.linalg.norm(e1, axis=1)[:, None] + 1e-12); ay = np.cross(nrm, ax)
    pm = np.stack([np.stack([(e1 * ax).sum(1), (e1 * ay).sum(1)], 1), np.stack([(e2 * ax).sum(1), (e2 * ay).sum(1)], 1)], 2)
    good = ok & (np.abs(np.linalg.det(pm)) > 1e-12)
    sv = np.linalg.svd(np.stack([f1, f2], 2)[good] @ np.linalg.inv(pm[good]), compute_uv=False)
    square = float((sv[:, 0] / np.maximum(sv[:, 1], 1e-12) < 1.5) @ (a3[good] / a3[good].sum()))
    # Islands: faces joined across edges whose corners share UVs.
    lv = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    parent = list(range(len(me.polygons)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    seen = {}
    for poly in me.polygons:
        ls = list(poly.loop_indices)
        for j in range(len(ls)):
            la, lb = ls[j], ls[(j + 1) % len(ls)]
            va, vb = lv[la], lv[lb]
            ua, ub = tuple(np.round(uv[la], 5)), tuple(np.round(uv[lb], 5))
            key, sig = (min(va, vb), max(va, vb)), ((ua, ub) if va < vb else (ub, ua))
            if key in seen:
                if seen[key][1] == sig:
                    parent[find(seen[key][0])] = find(poly.index)
            else:
                seen[key] = (poly.index, sig)
    sizes = {}
    for i in range(len(me.polygons)):
        sizes[find(i)] = sizes.get(find(i), 0) + 1
    # The inside's islands (D196): the rock body's outside (lg_outer) gets its own few, which are not counted.
    outer = np.zeros(len(me.vertices), bool)
    if me.attributes.get("lg_outer") is not None:
        me.attributes["lg_outer"].data.foreach_get("value", outer)
    # Puddle water is its own sheet, split off at bake (D180), and now on every rock (LG-062): not the rock's UVs.
    wet_any = np.zeros(len(me.vertices), bool)
    if me.attributes.get("lg_water") is not None:
        me.attributes["lg_water"].data.foreach_get("value", wet_any); outer |= wet_any
    inside = {find(p.index) for p in me.polygons if not outer[list(p.vertices)].any()}
    # Square and even measured on the inside too; the outside is reported (its UVs come with M7, D196).
    t_in = ~outer[vi].any(1)

    w_good = a3[good] * t_in[good]
    square_out = square
    square = float((sv[:, 0] / np.maximum(sv[:, 1], 1e-12) < 1.5) @ (w_good / w_good.sum()))
    w_ok = a3[ok] * t_in[ok]
    even = float(((r > 0.5) & (r < 2.0)) @ (w_ok / w_ok.sum()))
    wet_isl = {find(p.index) for p in me.polygons if wet_any[list(p.vertices)].all()}
    ev.to_mesh_clear()
    small = sum(1 for k, v in sizes.items() if v < 50 and k not in wet_isl)  # puddle sheets are small by nature
    check(len(inside) <= 12 and small == 0, f"{len(inside)} UV islands inside ({len(sizes)} in all), {small} under 50 faces (want at most 12 inside, none small)")
    check(square > 0.9, f"{square:.0%} of the area has square UVs (under 1.5 to 1); want over 90%")
    check(even > 0.9, f"{even:.0%} of the area is within 0.5x to 2x of the average texel density; want over 90%")
    return f"{len(inside)} islands inside, {len(sizes)} in all, {square:.0%} square, {even:.0%} even inside ({square_out:.0%} square with the outside)"


@test("T15", "Stalactites hang, stalagmites stand")
def _t15():
    # 5.4 (D168-D173): formations only in limestone; stalactites hang plumb from the roof with their pivot on it,
    # stalagmites stand on the floor sunk a little, none floats, none under 2 ft (Mike); none in jointed or lava.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    fresh_scene()
    bpy.ops.landscape.add_cave()
    ob = bpy.context.view_layer.objects.active
    c = ob.lg_cave
    c.chamber, c.ceiling, c.formations = 30.0, 16.0, 1.0

    def pieces():
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(f.vertices) for f in me.polygons])
        ev.to_mesh_clear()
        out = [(i.object.name, i.matrix_world.copy(), np.ptp([v.co.z for v in i.object.data.vertices])) for i in dg.object_instances
               if i.is_instance and i.parent and i.parent.original == ob and "KB Formation" in i.object.name]
        return out, bvh
    found, bvh = pieces()
    hang = [f for f in found if "Stalactite" in f[0]]
    stand = [f for f in found if "Stalagmite" in f[0]]
    # More than 3 (was 5): since D189 the keep tests read the Preview-grid roof; this tiny cave went 6 -> 4, a big one 571 -> 599.
    check(len(hang) > 3 and len(stand) > 2, f"limestone should grow stalactites and stalagmites: {len(hang)} and {len(stand)}")
    for name, m, tall in found:
        up = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
        check(up.z > 0.999, f"{name} is tipped ({up.z:.3f}); formations grow plumb")
        check(tall * m.to_scale().z > 0.6, f"{name} is {tall * m.to_scale().z:.2f} m; none under 2 ft")
    for name, m, _tall in hang:
        p = m.translation
        hit = bvh.ray_cast(p - Vector((0, 0, 1.0)), Vector((0, 0, 1)), 3.0)
        check(hit[0] is not None and abs(hit[3] - 1.0) < 0.05, f"{name} pivot is off the roof by {None if hit[0] is None else round(hit[3] - 1.0, 3)} m")
    for name, m, _tall in stand:
        p = m.translation
        hit = bvh.ray_cast(p + Vector((0, 0, 1.0)), Vector((0, 0, -1)), 3.0)
        sunk = None if hit[0] is None else hit[3] - 1.0
        check(sunk is not None and -0.02 < -sunk < 0.2, f"{name} should sit sunk 0-0.2 m into the floor: {sunk}")
    n_lime = len(found)
    rest = {}
    for rock in ('JOINTED', 'LAVA'):
        c.rock = rock
        rest[rock] = len(pieces()[0])
    check(not any(rest.values()), f"jointed and lava grow no formations: {rest}")
    c.rock, c.formations = 'LIMESTONE', 0.0
    check(not pieces()[0], "Formations 0 should grow none")
    return f"{len(hang)} stalactites on the roof, {len(stand)} stalagmites set in the floor, all plumb and over 2 ft; none in jointed or lava, none at 0 ({n_lime} at 1)"


@test("T32", "Same formations at every Detail Level")
def _t32():
    # D189 (Mike): Preview, High and Ultra grow exactly the same formations, same count, same spots, so the
    # level is predictable; at every level each stalactite's pivot sits on the finished roof (none floats).
    # Also: an old cave catches up to this add-on, and the formation pickers show the library kits.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from kitbash_landscape_generator import caves, features
    fresh_scene()
    bpy.ops.landscape.add_cave()
    ob = bpy.context.view_layer.objects.active
    c = ob.lg_cave
    check(all(getattr(c, p) is not None for p in caves.FORMATION_KITS.values()), "a new cave's formation pickers should show the library kits")
    c.chamber, c.ceiling, c.formations = 30.0, 16.0, 1.0
    seen, floating = {}, {}
    for level in ('PREVIEW', 'HIGH', 'ULTRA'):
        c.detail = level
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(f.vertices) for f in me.polygons])
        ev.to_mesh_clear()
        found = [(i.object.name.rsplit(" ", 1)[0], i.matrix_world.copy())
                 for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == ob and "KB Formation" in i.object.name]
        seen[level] = sorted((round(m.translation.x, 1), round(m.translation.y, 1)) for _n, m in found)
        off = 0
        for n, m in found:
            if "Stalactite" in n:
                hit = bvh.ray_cast(m.translation - Vector((0, 0, 1.0)), Vector((0, 0, 1)), 3.0)
                off += hit[0] is None or abs(hit[3] - 1.0) > 0.05
        floating[level] = off
    counts = {k: len(v) for k, v in seen.items()}
    check(len(set(counts.values())) == 1, f"formation counts differ by level: {counts}")
    check(seen['PREVIEW'] == seen['HIGH'] == seen['ULTRA'], "the same formations should stand in the same spots at every level")
    check(not any(floating.values()), f"stalactites off the roof by level: {floating}")
    # Each amount slider thins only its own family (Mike, D189).
    def fams():
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        names = [i.object.name for i in dg.object_instances if i.is_instance and i.parent and i.parent.original == ob and "KB Formation" in i.object.name]
        return {f: sum(f in n for n in names) for f in ("Stalactite", "Stalagmite", "Column")}
    c.detail = 'PREVIEW'
    full = fams()
    c.stalactite_amount = 0.0
    no_tite = fams()
    check(no_tite["Stalactite"] == 0 and no_tite["Stalagmite"] == full["Stalagmite"] and no_tite["Column"] == full["Column"], f"Stalactites 0 should take only the stalactites: {full} -> {no_tite}")
    c.stalactite_amount, c.stalagmite_amount = 1.0, 0.0
    no_mite = fams()
    check(no_mite["Stalagmite"] == 0 and no_mite["Stalactite"] == full["Stalactite"], f"Stalagmites 0 should take only the stalagmites: {full} -> {no_mite}")
    c.stalagmite_amount, c.column_amount = 1.0, 0.0
    no_col = fams()
    check(no_col["Column"] == 0 and no_col["Stalactite"] == full["Stalactite"] and no_col["Stalagmite"] == full["Stalagmite"], f"Columns 0 should take only the columns: {full} -> {no_col}")
    c.column_amount = 1.0
    mod = caves.cave_modifier(ob)
    mod.node_group["kb_version"] = -1
    c.formations = 0.9
    check(mod.node_group.get("kb_version") == features.CAVE_VERSION, "an old cave should catch up to this add-on on its next change")
    return f"{counts['PREVIEW']} formations at Preview, High and Ultra, same spots, none off the roof; amount sliders each take only their own family; old caves upgrade; pickers filled"


@test("T36", "Face counts per Detail Level shown before switching")
def _t36():
    # Mike (LG-055): High gave 15M faces with no warning. The panel estimates every level from the current one.
    fresh_scene()
    bpy.ops.landscape.add_cave()
    ob = bpy.context.view_layer.objects.active
    c = ob.lg_cave
    got = {}
    for lvl in ("PREVIEW", "HIGH"):
        c.detail = lvl
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        got[lvl] = (lg.caves.face_estimates(ob, bpy.context, lg.caves.DETAIL_INDEX[lvl]), len(ob.evaluated_get(dg).data.polygons))
    (est_p, real_p), (est_h, real_h) = got["PREVIEW"], got["HIGH"]
    check(est_p is not None and est_h is not None, "the cave should carry lg_basis so the panel can estimate")
    check(est_p is not None and abs(est_p[1] / real_h - 1) < 0.2 and abs(est_h[0] / real_p - 1) < 0.2,
          f"estimates should be within 20%: High from Preview {est_p[1]:,.0f} vs {real_h:,}; Preview from High {est_h[0]:,.0f} vs {real_p:,}")
    return f"High from Preview {est_p[1] / 1e6:.2f}M (real {real_h / 1e6:.2f}M), Preview from High {est_h[0] / 1e6:.2f}M (real {real_p / 1e6:.2f}M), Ultra about {est_p[2] / 1e6:.1f}M"


@test("T38", "List keeps its landscape; Fit to Selection on a turned landscape; quick scale keeps the ratio")
def _t38():
    # Old checker notes (LG-043).
    import math as _m
    fresh_scene()
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    spare = bpy.context.active_object
    a = add("hills")
    scene.lg_index = list(scene.objects).index(a)
    bpy.data.objects.remove(spare)  # every list position after it shifts
    bpy.context.view_layer.objects.active = None
    check(lg.current_landscape(bpy.context) == a, "the picked landscape should stay picked when another object is removed")
    bpy.context.view_layer.objects.active = a
    a.lg.size_x, a.lg.size_y = 10.0, 5.0
    bpy.ops.landscape.scale_size(factor=0.05)
    check(abs(a.lg.size_x / a.lg.size_y - 2.0) < 1e-6 and a.lg.size_y >= 1.0, f"quick scale should keep 2:1 at the 1 m limit: {a.lg.size_x:.2f} x {a.lg.size_y:.2f}")
    scaled = (a.lg.size_x, a.lg.size_y)
    a.rotation_euler.z = _m.radians(45)
    a.scale = (2.0, 2.0, 1.0)  # sizes are in the landscape's own units: half the world reach
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(30.0, 0.0, 0.0))
    cube = bpy.context.active_object
    for o in bpy.context.view_layer.objects:
        o.select_set(o == cube)
    bpy.context.view_layer.objects.active = a
    bpy.context.view_layer.update()
    check(bpy.ops.landscape.fit_selection() == {"FINISHED"}, "Fit to Selection did not run")
    check(abs(a.lg.size_x - (31.0 * _m.cos(_m.radians(45)) + 1.0 * _m.sin(_m.radians(45))) * lg.FIT_MARGIN) < 0.5, f"Fit on a turned, 2x-scaled landscape: width {a.lg.size_x:.1f}")
    return f"picked landscape kept by reference; 0.05x gives {scaled[0]:.0f} x {scaled[1]:.0f} m (2:1 kept); fit on a 45 degree, 2x landscape {a.lg.size_x:.1f} x {a.lg.size_y:.1f} m"


@test("T39", "Export package: recipe, 16-bit heightmap, masks, Unity RAW; base left out")
def _t39():
    # LG-023 / docs/PACKAGE.md: the files every other app reads.
    import json, tempfile
    from kitbash_landscape_generator import export
    fresh_scene()
    ob = add("hills")
    ob.lg.base, ob.lg.base_depth = True, 15.0  # the base must not reach the heightmap
    folder = tempfile.mkdtemp()
    out = export.write_package(ob, folder, lg.presets.capture(ob.lg, lg.CONTROL_PROPS), 1009, raw16=True)
    check(os.path.basename(out) == f"{ob.name}.kblandscape", f"folder should be named after the landscape: {out}")
    with open(os.path.join(out, "recipe.json"), encoding="utf-8") as fh:
        rec = json.load(fh)
    check(rec["format"] == "kblandscape" and len(rec["tiles"]) == 1 and rec["tiles"][0]["type"] == "hills" and "controls" in rec["tiles"][0] and rec["base"]["on"], "recipe.json should hold one hills tile with its controls, and the base")
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    h, masks = export.top_grid(me, ob.lg.size_x, ob.lg.size_y)
    ob.evaluated_get(dg).to_mesh_clear()
    lo, hi = rec["height_range"]
    bottom = min(v.co.z for v in ob.evaluated_get(dg).data.vertices)
    check(lo > bottom + 10.0, f"the base should be left out: heightmap starts at {lo:.2f} m, the base bottom is {bottom:.2f} m")
    img = bpy.data.images.load(os.path.join(out, "height.png"))
    img.colorspace_settings.is_data = True
    px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], -1)[:, :, 0]
    check(img.size[0] == 1009 and img.size[1] == 1009, f"heightmap should be 1009 px: {tuple(img.size)}")
    # Every pixel, so a flip or a mid-range shift shows, not only the corners.
    want = export.resample(np.where(np.isnan(h), lo, h), 1009)
    err = np.abs(lo + px * (hi - lo) - want).max()
    check(err < (hi - lo) / 65535 * 2 + 1e-3, f"heightmap off by up to {err:.4f} m")
    with open(os.path.join(out, "height.png"), "rb") as fh:
        ihdr = fh.read(26)
    check(ihdr[24] == 16 and ihdr[25] == 0, f"height.png should be 16-bit grayscale: depth {ihdr[24]}, colour type {ihdr[25]}")
    raw = np.fromfile(os.path.join(out, "height.r16"), "<u2")
    check(raw.size == 1009 * 1009, f"height.r16 should be 1009 x 1009: {raw.size}")
    missing = [n for n in export.MASKS if n in masks and not os.path.exists(os.path.join(out, f"mask_{n[3:]}.png"))]
    check(masks and not missing, f"mask images missing: {missing}")
    return f"{os.path.basename(out)}: recipe, height.png 1009 px, height.r16, {len(masks)} masks; every pixel within two 16-bit steps; base left out"


@test("T33", "Flooded chamber: flat water wall to wall, formations clear of it")
def _t33():
    # D193 (Mike): Water = Flooded Chamber fills the chamber with one flat sheet at Water Level, its shore on the
    # walls (no gap, nothing past the shell); no stalactite tip in the water, no stalagmite wholly under it; the same
    # at every Detail Level; None and Puddles grow no flood sheet.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    fresh_scene()
    bpy.ops.landscape.add_cave()
    ob = bpy.context.view_layer.objects.active
    c = ob.lg_cave
    c.chamber, c.ceiling, c.chamber_drop, c.formations = 30.0, 16.0, 8.0, 1.0

    def look():
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        ev = ob.evaluated_get(dg); me = ev.to_mesh()
        wet = me.attributes.get("lg_water")
        wv = [v.co.copy() for v in me.vertices if wet and wet.data[v.index].value]
        dry = [i for i, v in enumerate(me.vertices) if not (wet and wet.data[v.index].value)]
        dset = set(dry)
        bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(f.vertices) for f in me.polygons if all(x in dset for x in f.vertices)])
        ev.to_mesh_clear()
        pcs = [(i.object.name, i.matrix_world.copy(), i.object) for i in dg.object_instances
               if i.is_instance and i.parent and i.parent.original == ob and "KB Formation" in i.object.name]
        return wv, bvh, pcs
    c.water = 'PUDDLES'
    wv, _b, _p = look()
    c.water = 'FLOOD'
    seen = {}
    for level in ('PREVIEW', 'HIGH'):
        c.detail = level
        wv, bvh, pcs = look()
        zs = {round(v.z, 3) for v in wv}
        check(len(wv) > 100 and len(zs) == 1, f"{level}: the flood should be one flat sheet: {len(wv)} points at {len(zs)} heights")
        wz = wv[0].z
        # shore on the wall: every sheet point is in the cave (roof straight above) or on the shell itself
        off = 0
        for v in wv[::7]:
            up = bvh.ray_cast(v + Vector((0, 0, 0.01)), Vector((0, 0, 1)), 500.0)
            near = bvh.find_nearest(v)
            off += not ((up[0] is not None and up[1].z > 0) or (near[0] is not None and near[3] < 0.5))
        check(off == 0, f"{level}: {off} water points sit inside the rock, away from the wall")
        wet_tip, drowned = 0, 0
        for n, m, o in pcs:
            zz = [(m @ Vector(b)).z for b in o.bound_box]
            if "Stalactite" in n and min(zz) < wz:
                wet_tip += 1
            if "Stalagmite" in n and max(zz) < wz:
                drowned += 1
        check(not wet_tip and not drowned, f"{level}: {wet_tip} stalactite tips in the water, {drowned} stalagmites under it")
        seen[level] = sorted((round(m.translation.x, 1), round(m.translation.y, 1)) for _n, m, _o in pcs)
    check(seen['PREVIEW'] == seen['HIGH'], "the same formations should stand at every level when flooded")
    c.water = 'NONE'
    check(not look()[0], "Water None should grow no water")
    return f"one flat sheet at {wz:.1f} m, shore on the walls, {len(seen['HIGH'])} formations clear of it at Preview and High; None dry"


@test("T34", "Base: solid sides to a flat bottom, watertight, top untouched; bakes; water inside it")
def _t34():
    # LG-070 (D203): Base off leaves the landscape as it was; on, the border goes straight down to a flat bottom
    # Base Depth below the lowest ground and the bottom is closed. Only sides and bottom carry lg_base. Top and
    # base are told apart by lg_base and position, never by point or face order.
    import bmesh
    fresh_scene()
    ob = add("mountains")
    lg.sync_object(ob)

    def read(me):
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        flag = np.zeros(len(me.polygons), bool)
        if "lg_base" in me.attributes:
            me.attributes["lg_base"].data.foreach_get("value", flag)
        wet = np.zeros(len(me.vertices), bool)
        if "lg_water" in me.attributes:
            me.attributes["lg_water"].data.foreach_get("value", wet)
        h = np.zeros(len(me.vertices))
        if "lg_height" in me.attributes:
            me.attributes["lg_height"].data.foreach_get("value", h)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        edge_faces = [len(e.link_faces) for e in bm.edges if not wet[e.verts[0].index]]
        faces = [(np.array([v.index for v in f.verts]), np.array(f.normal), np.array(f.calc_center_median()))
                 for f in bm.faces]
        bm.free()
        return co, flag, wet, h, edge_faces, faces

    def look():
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        out = read(ev.to_mesh())
        ev.to_mesh_clear()
        return out

    def key(p):
        return (round(float(p[0]), 3), round(float(p[1]), 3))
    check(ob.lg.bl_rna.properties["base"].default, "Base should be on by default (Mike, 2026-11-11)")
    co0, flag0, _w, h0, ef0, faces0 = look()
    check(not flag0.any() and min(ef0) == 1, "Base off should leave the open landscape sheet")
    top0 = {}
    for p, hh in zip(co0, h0):  # a list per position: the breakup can stack two points within 1 mm on a sheer wall (LG-079 Log)
        top0.setdefault(key(p), []).append((p[2], hh))
    ob.lg.base, ob.lg.base_depth = True, 15.0
    co, flag, _w, h, ef, faces = look()
    bottom = co0[:, 2].min() - 15.0
    check(min(ef) == 2 and max(ef) == 2, f"not watertight: edges with {sorted(set(ef))} faces")
    check((~flag).sum() == len(faces0), f"{(~flag).sum()} unmarked faces, the top has {len(faces0)}")
    top = np.zeros(len(co), bool)
    for (vs, _n, _m), on in zip(faces, flag):
        if not on:
            top[vs] = True
    check(top.sum() == len(co0), f"{top.sum()} top points, Base off had {len(co0)}")
    moved = 0
    for p, hh in zip(co[top], h[top]):
        cand = top0.get(key(p), [])
        hit = next((i for i, (z0, h_0) in enumerate(cand) if abs(p[2] - z0) <= 1e-4 and abs(hh - h_0) <= 1e-5), None)
        moved += hit is None
        if hit is not None:
            cand.pop(hit)  # each stacked point matches once, so one moving onto its neighbour still counts (LG-079 code review)
    check(moved == 0, f"the base moved or re-masked {moved} top points")
    low = np.abs(co[:, 2] - bottom) < 1e-3
    check(np.array_equal(low, ~top), f"base points should all sit flat at lowest - depth ({bottom:.2f} m)")
    half = np.abs(co[top, :2]).max(0) + 1e-3  # the top's own footprint (it can sit a hair past Size / 2)
    check((np.abs(co[:, :2]) <= half).all(), "the base reaches past the landscape edge")
    side = cap = 0
    for (vs, nrm, mid), on in zip(faces, flag):
        check(on == bool(low[vs].any()), "lg_base should be on the sides and bottom only")
        if not on:
            continue
        if low[vs].all():
            cap += 1
            check(nrm[2] < -0.99, "the bottom should face down")
        else:
            side += 1
            check(abs(nrm[2]) < 1e-3 and nrm[0] * mid[0] + nrm[1] * mid[1] > 0, "sides should be vertical and face out")
    check(side > 0 and cap > 0, "no sides or no bottom")
    # Water + Base: the sheet stays inside the slab's footprint.
    ob.lg.water, ob.lg.water_level = True, 0.4
    cw, _f, wet, _h, ef_w, _fc = look()
    check(wet.sum() == 4 and min(ef_w) == 2, "water on should add its sheet and keep the slab watertight")
    land = cw[~wet]
    check((np.abs(cw[wet][:, :2]).max(axis=0) <= np.abs(land[:, :2]).max(axis=0) + 1e-3).all(), "water hangs past the slab edge")
    # Bake to Mesh keeps the base: lg_base and watertight once the water is split off.
    with bpy.context.temp_override(active_object=ob, object=ob):
        check(bpy.ops.landscape.bake(save_preset=False) == {'FINISHED'}, "Bake did not finish")
    check("lg_base" in ob.data.attributes, "bake lost lg_base")
    _c, bflag, _w, _h, ef_b, _fb = read(ob.data)
    check(bflag.any() and min(ef_b) == 2 and max(ef_b) == 2, "baked slab is not watertight")
    fresh_scene()
    ob = add("mountains")
    lg.sync_object(ob)
    check(len(look()[5]) == len(faces0), "a new landscape with Base off should have the same faces as before")
    return f"off: {len(faces0)} faces, open border; on: {side} side + {cap} bottom faces, watertight, flat at {bottom:.2f} m, top and masks untouched; water inside; bake keeps it"


def heap_rocks(ob):
    """The cave's loose rocks, each measured against the shell and the other rocks (LG-061): its kit size, its
    width, how upright it stands, the gap under its middle (straight down from its underside to whatever is
    below; under 0 it sits in it), how much of it is inside a bigger rock (share of its points) and how far its
    middle is over the cave's floor."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    verts = [v.co.copy() for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    owner = [-1] * len(faces)  # which rock each face of the one big tree belongs to (-1 the shell)
    shell = BVHTree.FromPolygons(verts, faces)
    found = [(i.object.name, i.matrix_world.copy()) for i in dg.object_instances
             if i.is_instance and i.parent and i.parent.original == ob and "KB Rock" in i.object.name]
    local, rocks = {}, []
    for k, (name, m) in enumerate(found):
        if name not in local:
            src = bpy.data.objects[name].data
            lv = [v.co.copy() for v in src.vertices]
            local[name] = (lv, [tuple(p.vertices) for p in src.polygons],
                           Vector([min(v[a] for v in lv) for a in range(3)]), Vector([max(v[a] for v in lv) for a in range(3)]))
        lv, lf, lo, hi = local[name]
        wv = [m @ v for v in lv]
        scale = m.to_scale()
        base = len(verts)
        verts.extend(wv)
        faces.extend(tuple(base + i for i in f) for f in lf)
        owner.extend([k] * len(lf))
        rocks.append(dict(name=name, size=next(s for s in ("Big", "Medium", "Small") if f" {s} " in name), at=m.translation.copy(),
                          mid=m @ ((lo + hi) * 0.5), across=max(hi.x - lo.x, hi.y - lo.y) * scale.x, tall=(hi.z - lo.z) * scale.z,
                          up=(m.to_3x3() @ Vector((0, 0, 1))).normalized().z, verts=wv, tree=BVHTree.FromPolygons(wv, lf)))
    tree = BVHTree.FromPolygons(verts, faces)
    down = Vector((0, 0, -1))
    def beyond(k, start, way):
        """The first face that is not rock k's own, from `start` along `way`: (distance, its rock or -1, its normal)."""
        o, gone = start.copy(), 0.0
        for _ in range(12):
            hit = tree.ray_cast(o, way)
            if hit[0] is None:
                return None
            gone += hit[3]
            if owner[hit[2]] != k:
                return gone, owner[hit[2]], hit[1]
            o = hit[0] + way * 1e-4
            gone += 1e-4
        return None
    for k, r in enumerate(rocks):
        under = r["tree"].ray_cast(r["mid"], down)  # its own underside, straight below its middle
        r["over"] = shell.ray_cast(r["mid"], down)[3] or 0.0
        below, above = beyond(k, r["mid"], down), beyond(k, r["mid"], -down)
        # Its middle under the floor (the floor seen from below looks down) or inside another rock (leaving it by
        # its top): set in, not floating.
        if above is not None and ((above[1] == -1 and above[2].z < 0.0) or (above[1] >= 0 and above[2].z > 0.0)):
            r["gap"] = -above[0]
        else:
            r["gap"] = None if below is None or under[0] is None else below[0] - under[3]
    kd = KDTree(max(len(rocks), 1))
    for k, r in enumerate(rocks):
        kd.insert(r["mid"], k)
    kd.balance()
    widest = max((r["across"] for r in rocks), default=0.0)
    for k, r in enumerate(rocks):
        r["inside"] = 0.0
        for _co, j, dist in kd.find_range(r["mid"], (r["across"] + widest) * 0.75):
            o = rocks[j]
            if j == k or o["across"] < r["across"] or dist > (r["across"] + o["across"]) * 0.75:
                continue  # the smaller rock of a pair carries the overlap
            n_in = 0
            for v in r["verts"]:
                loc, nor, _i, _d = o["tree"].find_nearest(v)
                n_in += (v - loc).dot(nor) < 0.0
            r["inside"] = max(r["inside"], n_in / len(r["verts"]))
    return rocks


@test("T35", "Jointed heaps: a layered drop, no rock floats or sits deep in another, Spread sets the footprint")
def _t35():
    # LG-061 (D204, docs/RESEARCH-rubble.md): the jointed heaps are dropped in layers, big then medium then small,
    # each rock onto the floor or the rocks below. No rock floats (a gap under its middle), none sits deep inside
    # a bigger one (over half its points), none leans steeply; sizes run about 10x across, very many small and
    # few big, all three kit sizes used; Spread sets the piles' footprint; the same rocks at Preview and High.
    # A pile is wider than tall, not a cairn: no rock lands higher than a 22 degree cone over the pile's footprint
    # (0.4 of its radius, which is at most 0.8 x 1.35 of the entrance's half width), and the big blocks lie on the
    # floor. Spread moves the rocks together or apart and keeps their number (low Spread used to lose rocks).
    fresh_scene()
    bpy.ops.landscape.add_cave()
    ob = bpy.context.view_layer.objects.active
    c = ob.lg_cave
    c.rock, c.rubble = 'JOINTED', 1.0
    c.width, c.height, c.depth, c.chamber, c.ceiling, c.chamber_drop = 24.0, 14.0, 60.0, 50.0, 24.0, 10.0

    def look(level):
        rocks = heap_rocks(ob)
        check(len(rocks) > 60, f"{level}: a jointed cave at Rubble 1 should have rock piles: {len(rocks)} rocks")
        floats = [r for r in rocks if r["gap"] is None or r["gap"] > 0.02 + 0.05 * r["tall"]]
        check(not floats, f"{level}: {len(floats)} of {len(rocks)} rocks float, the worst {max((r['gap'] or 99.0) for r in floats) if floats else 0:.2f} m over what is under it")
        deep = [r for r in rocks if r["inside"] > 0.5]
        check(not deep, f"{level}: {len(deep)} of {len(rocks)} rocks sit deep inside a bigger rock (the worst {max(r['inside'] for r in deep) if deep else 0:.0%} of it)")
        tipped = [r for r in rocks if r["up"] < 0.65]  # 40 degrees of slope at most, and the Tilt slider's own tip
        check(not tipped, f"{level}: {len(tipped)} rocks lean over 50 degrees")
        cap = 0.4 * 0.8 * 1.35 * c.width * 0.5
        high_up = [r for r in rocks if r["over"] - 0.5 * r["tall"] > cap + 0.5]
        check(not high_up, f"{level}: piles should be wider than tall, no rock more than {cap:.1f} m up: {len(high_up)} are, the highest {max((r['over'] - 0.5 * r['tall'] for r in high_up), default=0):.1f} m")
        stacked = [r for r in rocks if r["size"] == "Big" and r["over"] > r["tall"]]
        check(not stacked, f"{level}: the big blocks should lie on the floor: {len(stacked)} sit on other rocks")
        return rocks

    def area(rocks, cell=3.0):  # floor covered: grid cells with a rock in them
        return len({(int(r["at"].x // cell), int(r["at"].y // cell)) for r in rocks}) * cell * cell
    rocks = look("Preview")
    count = {s: sum(r["size"] == s for r in rocks) for s in ("Big", "Medium", "Small")}
    check(count["Big"] >= 1 and count["Small"] > count["Medium"] > count["Big"], f"very many small, few big, every kit size used: {count}")
    wide = sorted(r["across"] for r in rocks)
    check(wide[-1] / wide[0] > 8.0, f"sizes should run about 10x across: {wide[0]:.2f} to {wide[-1]:.2f} m")
    big = np.mean([r["across"] for r in rocks if r["size"] == "Big"])
    check(big > 2.5 * np.median(wide), f"the big blocks should be really big: {big:.1f} m against a median {np.median(wide):.1f} m")
    spots = sorted((round(r["at"].x, 1), round(r["at"].y, 1)) for r in rocks)
    c.spread = 0.0
    n_tight = look("Spread 0")
    c.spread = 1.0
    n_strewn = look("Spread 1")
    tight, strewn = area(n_tight), area(n_strewn)
    check(strewn > tight * 1.4, f"Spread should set the piles' footprint: {tight:.0f} m2 at 0, {strewn:.0f} m2 at 1")
    check(all(abs(len(n) - len(rocks)) < 0.25 * len(rocks) for n in (n_tight, n_strewn)),
          f"Spread should keep the number of rocks: {len(n_tight)} at 0, {len(rocks)} at 0.5, {len(n_strewn)} at 1")
    c.spread = 0.5
    c.detail = 'HIGH'
    high = look("High")
    check(sorted((round(r["at"].x, 1), round(r["at"].y, 1)) for r in high) == spots, f"the same rocks in the same spots at every level: {len(rocks)} at Preview, {len(high)} at High")
    return (f"{len(rocks)} rocks ({count['Big']} big, {count['Medium']} medium, {count['Small']} small), {wide[0]:.2f} to {wide[-1]:.2f} m across; none floats, "
            f"none deep in another, none leaning, none over a low cone; footprint {tight:.0f} m2 at Spread 0, {strewn:.0f} m2 at 1 ({len(n_tight)} and {len(n_strewn)} rocks); the same at Preview and High")


def piece_chunks(ob):
    """The jointed pieces as they show (LG-064): each connected patch of piece faces standing in the open, as
    (its area, the air under its foot down to the cave's rock, its lowest point, how near the mouth it comes). A piece's buried faces (behind
    the shell, whose normals point into the rock) don't count. The foot is its lowest quarter
    (a piece standing at the brink of a drop has its lowest point over the drop), and the air under each is
    measured 3 m out from the rock nearest it: straight under a piece that runs into the wall there is only wall."""
    import bmesh
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg)
    bm = bmesh.new()
    bm.from_mesh(ev.to_mesh())
    ev.to_mesh_clear()
    lp = bm.verts.layers.bool.get("lg_piece")
    check(lp is not None, "the cave should mark its jointed pieces (lg_piece)")
    bm.faces.ensure_lookup_table()
    tree = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces if not f.verts[0][lp]])

    def in_open(v):
        loc, nrm, _i, _d = tree.find_nearest(v.co)
        return (v.co - loc).dot(nrm) <= 0.0

    free = {v.index: in_open(v) for v in bm.verts if v[lp]}
    shown = {f.index for f in bm.faces if f.verts[0][lp] and any(free[v.index] for v in f.verts)}
    seen, chunks = set(), []
    for start in shown:
        if start in seen:
            continue
        seen.add(start)
        todo, group = [start], []
        while todo:
            f = bm.faces[todo.pop()]
            group.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index in shown and g.index not in seen:
                        seen.add(g.index)
                        todo.append(g.index)
        pts = [v.co for v in {v for f in group for v in f.verts} if free[v.index]]
        low = min(pts, key=lambda p: p.z)
        air = float("inf")
        top = max(q.z for q in pts)
        for q in [q for q in pts if q.z <= low.z + 0.25 * (top - low.z)]:  # every foot point: a capped sample hung on vertex order
            hit = tree.ray_cast(q - tree.find_nearest(q)[1] * 3.0, (0.0, 0.0, -1.0))
            if hit[0] is not None:
                air = min(air, max(q.z - hit[0].z, 0.0))
        chunks.append((sum(f.calc_area() for f in group), air, low.copy(), min(q.y for q in pts)))
    bm.free()
    return chunks


@test("T37", "Jointed pieces: every one stands on rock, none hangs; the passage has its pieces")
def _t37():
    fresh_scene()
    check(bpy.ops.landscape.add_cave() == {'FINISHED'}, "Add Cave did not finish")
    ob = bpy.context.view_layer.objects.active
    c = ob.lg_cave
    c.rock = 'JOINTED'
    # Mike's review cave (D205): a short passage into a big sunk chamber. Its pieces showed as masses hanging on the
    # chamber's walls and over the opening, and none came nearer the mouth than 42 m.
    for k, v in dict(width=60.0, height=40.0, depth=100.0, chamber=120.0, ceiling=60.0, chamber_drop=60.0, roughness=1.0, wall_shape=0.8).items():
        setattr(c, k, v)
    chunks = piece_chunks(ob)
    check(len(chunks) > 0, "jointed rock should show its pieces")
    # Standing: no more air under its foot than 15% of the entrance height (a Preview voxel is 12%). Specks smaller
    # than 2% of the entrance's face (a boulder) are not masses.
    gap, speck = 0.15 * c.height, 0.02 * c.width * c.height
    hung = sorted((ch for ch in chunks if ch[0] > speck and ch[1] > gap), key=lambda ch: -ch[0])
    check(not hung, f"no jointed piece should hang: {len(hung)} of {len(chunks)} stop short of the floor, {sum(ch[0] for ch in hung):.0f} m2; the biggest "
                    f"{hung[0][0]:.0f} m2 with {hung[0][1]:.0f} m of air under it at {tuple(round(x) for x in hung[0][2])}" if hung else "")
    front = min(ch[3] for ch in chunks if ch[0] > speck)
    check(front < 0.5 * c.width, f"the passage should have its pieces: the nearest stands {front:.0f} m in from the mouth, want under {0.5 * c.width:.0f} m")
    specks = [ch for ch in chunks if ch[0] <= speck and ch[1] > gap]
    # The same rule on the default Jointed cave, on a bent one (pieces placed by distance along the path, not by Y),
    # and on the review cave at High (code review of LG-064).
    others = []
    for label, sets, detail in (("default", {}, "PREVIEW"), ("bent", dict(wiggle=1.0, turn=0.6, depth=120.0), "PREVIEW"), ("review cave at High", {}, "HIGH")):
        if label != "review cave at High":
            fresh_scene()
            check(bpy.ops.landscape.add_cave() == {'FINISHED'}, "Add Cave did not finish")
            ob = bpy.context.view_layer.objects.active
            c = ob.lg_cave
            c.rock = 'JOINTED'
            for k, v in sets.items():
                setattr(c, k, v)
        c.detail = detail
        ch2 = piece_chunks(ob)
        g2, s2 = 0.15 * c.height, 0.02 * c.width * c.height
        h2 = [ch for ch in ch2 if ch[0] > s2 and ch[1] > g2]
        check(not h2, f"{label}: no jointed piece should hang, {len(h2)} of {len(ch2)} stop short of the floor, the biggest {max((ch[0] for ch in h2), default=0):.0f} m2")
        others.append(f"{label} {len(ch2)} pieces")
    return (f"{len(chunks) - len(specks)} pieces show, {sum(ch[0] for ch in chunks):.0f} m2, each standing on rock (at most {gap:.0f} m of air under a foot); "
            f"the nearest {front:.0f} m in from the mouth; {len(specks)} specks under {speck:.0f} m2 ({sum(ch[0] for ch in specks):.0f} m2) stop short; none hang on: {', '.join(others)}")


@test("T41", "Landscape face counts per Detail Level match the built mesh")
def _t41():
    # LG-085 (Mike): the panel shows each level's faces before switching, as caves do (LG-055). Within 2% of the mesh.
    # Ultra (17M points) is the same formula and too heavy to build here; a cave cut in adds about 0.4% (code review).
    fresh_scene()
    ob = add("hills")
    out = []
    for base, water, final, wide, cave in ((False, False, False, False, False), (True, True, False, True, False), (True, False, False, False, True), (True, False, True, False, False)):
        ob.lg.base, ob.lg.water, ob.lg.final = base, water, final
        ob.lg.size_x, ob.lg.size_y = (300.0, 150.0) if wide else (200.0, 200.0)
        ob.lg.cave_layout = 'ENTRANCE' if cave else 'NONE'
        lg.sync_object(ob)
        counts = lg.landscape_counts(ob.lg, lg.landscape_modifier(ob))
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        real = len(me.polygons)
        ev.to_mesh_clear()
        est = counts[1 if final else 0][2]
        check(abs(est - real) <= 0.02 * real, f"base {base}, water {water}, 300x150 {wide}, cave {cave}, {'High' if final else 'Preview'}: panel says {est:,} faces, the mesh has {real:,}; want within 2%")
        out.append(f"{est:,} vs {real:,}")
    return "; ".join(out)

@test("T42", "Preview and High erode alike")
def _t42():
    # LG-078 (Mike: match exactly): both levels erode on the 512 grid; Preview on its own 256 had 14.6% against 17.5%.
    fresh_scene()
    ob = add("mountains")
    ob.lg.size_x = ob.lg.size_y = 2000.0
    share, cells = [], 1
    kept = lg.TYPES["mountains"]["breakup"]
    lg.TYPES["mountains"]["breakup"] = 0.0  # erosion only: the breakup shows fewer block sizes at Preview on purpose (LG-077)
    kept_crest = lg.TYPES["mountains"]["crest"]
    lg.TYPES["mountains"]["crest"] = 0.0  # nor the crest lift: it comes after erosion too (LG-086)
    try:
        for final in (False, True):
            ob.lg.final = final
            lg.sync_object(ob)
            p = evaluated_points(ob)
            n = int(round(np.sqrt(len(p))))
            ix, iy = (np.rint((p[:, k] - p[:, k].min()) / np.ptp(p[:, k]) * (n - 1)).astype(int) for k in (0, 1))
            z = np.zeros((n, n))
            z[iy, ix] = p[:, 2]  # binned by position, not point order
            if final:
                k = (n - 1) // cells  # High read on Preview's spacing
                z = z[::k, ::k]
            cells = n - 1
            gy, gx = np.gradient(z, 2000.0 / (z.shape[0] - 1))
            share.append(100.0 * float((np.degrees(np.arctan(np.hypot(gx, gy))) > 60).mean()))
    finally:
        lg.TYPES["mountains"]["breakup"] = kept
        lg.TYPES["mountains"]["crest"] = kept_crest
    check(abs(share[0] - share[1]) <= 1.0, f"over 60 deg: Preview {share[0]:.1f}%, High {share[1]:.1f}%; want within 1 point")
    return f"over 60 deg: Preview {share[0]:.1f}%, High {share[1]:.1f}%"

@test("T43", "Bedrock breakup: steep rock breaks into blocks, scree-angle ground stays smooth")
def _t43():
    # LG-077 (review S4): blocks and ledges on Mountains steeper than 40 to 52 deg; gentler ground left alone, no points added.
    fresh_scene()
    ob = add("mountains")
    set_size(ob, 2000.0)
    kept = lg.TYPES["mountains"]["breakup"]
    check(kept > 0, "Mountains should ship with Breakup on")
    try:
        on = evaluated_points(ob)
        lg.TYPES["mountains"]["breakup"] = 0.0
        lg.sync_object(ob)
        off = evaluated_points(ob)
    finally:
        lg.TYPES["mountains"]["breakup"] = kept
    check(len(on) == len(off), f"breakup must not add points: {len(off):,} without, {len(on):,} with")
    # Slope from the unbroken grid, binned by position; on and off are one mesh before and after a per-point push (no join or merge), so index i is the same point.
    n = int(round(math.sqrt(len(off))))
    ix, iy = (np.rint((off[:, k] - off[:, k].min()) / np.ptp(off[:, k]) * (n - 1)).astype(int) for k in (0, 1))
    check(len(set(zip(ix.tolist(), iy.tolist()))) == len(off), "Mountains without breakup should be one point per grid cell")
    grid = np.zeros((n, n))
    grid[iy, ix] = off[:, 2]
    gy, gx = np.gradient(grid, 2000.0 / (n - 1))
    deg = np.degrees(np.arctan(np.hypot(gx, gy)))[iy, ix]
    gentle, steep = deg < 30.0, deg > 50.0
    check(gentle.mean() > 0.05 and steep.mean() > 0.02, f"need both kinds of ground: {gentle.mean():.0%} under 30 deg, {steep.mean():.0%} over 50 deg")
    # Height is stretched back to the exact relief after the breakup, so take that stretch out before comparing.
    a, c = np.polyfit(off[gentle, 2], on[gentle, 2], 1)
    moved = np.linalg.norm(on - np.c_[off[:, :2], a * off[:, 2] + c], axis=1)
    calm, broken = float(np.percentile(moved[gentle], 95)), float(np.sqrt((moved[steep] ** 2).mean()))
    check(calm < 0.5, f"ground under 30 deg should stay as it was: 95% of it moved up to {calm:.2f} m (limit 0.5 m)")
    check(broken > 1.5, f"rock over 50 deg should break into blocks meters deep: it moved {broken:.2f} m rms (want over 1.5 m)")
    return f"2 km Mountains, Preview: rock over 50 deg moved {broken:.1f} m rms, ground under 30 deg {calm:.2f} m; {len(on):,} points both ways"

@test("T44", "Crest sharpen: round tops rise to points with no teeth, other ground stays, Preview and High alike")
def _t44():
    # LG-086 (Mike: sharp mountain tops, no small spikes along ridges): the lift alone, breakup off (a later stage).
    fresh_scene()
    ob = add("mountains")
    set_size(ob, 2000.0)
    kept = {k: lg.TYPES["mountains"][k] for k in ("breakup", "rock", "crest")}
    check(kept["crest"] > 0, "Mountains should ship with Crest on")
    lift, counts = [], []
    try:
        lg.TYPES["mountains"].update(breakup=0.0, rock=0.0)  # grain and breakup come after the lift
        for final in (False, True):
            ob.lg.final = final
            grids = []
            for crest in (0.0, kept["crest"]):
                lg.TYPES["mountains"]["crest"] = crest
                lg.sync_object(ob)
                p = evaluated_points(ob)
                counts.append(len(p))
                n = int(round(math.sqrt(len(p))))
                ix, iy = (np.rint((p[:, k] - p[:, k].min()) / np.ptp(p[:, k]) * (n - 1)).astype(int) for k in (0, 1))
                z = np.zeros((n, n))
                z[iy, ix] = p[:, 2]  # binned by position, not point order
                grids.append(z)
            off, on = grids
            # The lifted tops take their room above the lift's height ramp, so no line fit: one hid a 3% squeeze (LG-086 cp2).
            low = off < off.min() + np.ptp(off) * (lg.nodes.CR_HIGH[0] - 0.05)
            lift.append((on - off, low, 2000.0 / (n - 1), off > off.min() + np.ptp(off) * lg.nodes.CR_HIGH[0]))
    finally:
        lg.TYPES["mountains"].update(kept)
    check(counts[0] == counts[1] and counts[2] == counts[3], f"the lift must not add points: {counts}")
    (pv, low, step, above), (hi, _, _, _) = lift
    k = (hi.shape[0] - 1) // (pv.shape[0] - 1)
    calm, top, share = float(np.percentile(np.abs(pv[low]), 99)), float(pv.max()), float((pv > 1.0).mean())
    check(calm < 0.3, f"the ground below the lift's height ramp should stay exactly as it was, unsqueezed: 99% of it moved up to {calm:.2f} m (limit 0.3 m)")
    check(top > 15.0 and 0.03 < share < 0.3, f"round tops should rise by tens of meters on a small share of the ground: highest lift {top:.1f} m, {share:.0%} lifted over 1 m")
    # The lift never digs; the restretch eases only the ground above the lift's height ramp down to make room (LG-086 cp2a).
    dug = pv < -0.5
    check(not (dug & ~above).any(), f"only ground above the lift's height ramp may come down: {int((dug & ~above).sum())} points below it dropped over 0.5 m")
    check(-float(pv.min()) <= top, f"the top should come down no further than the highest lift goes up: lowest {pv.min():.2f} m, highest lift {top:.1f} m")
    # Teeth and walls come from a lift that falls away much faster than its 50 deg tent, tan 1.2 (LG-086 Log: the old scratch reached 6.7).
    gy, gx = np.gradient(pv, step)
    fall = float(np.hypot(gx, gy).max())
    check(fall < 4.5, f"the lift should fall away little faster than its tent sides (1.2): steepest {fall:.2f} m per m (limit 4.5)")
    gap = float(np.percentile(np.abs(hi[::k, ::k] - pv), 99))
    check(gap < 1.0, f"Preview and High should lift alike: 99% within {gap:.2f} m (limit 1.0 m)")
    return f"2 km Mountains: highest lift {top:.1f} m, {share:.0%} of the ground over 1 m, lift slope {fall:.2f}, lower 40% moved {calm:.2f} m, top eased down up to {-pv.min():.1f} m, Preview against High {gap:.2f} m"

def face_share(z, step, D=5.0, k=3, deg=5.0, margin=5.0, steep=45.0, edge=40):
    """LG-089: share of ground over 45 deg on flat faces: normals within 5 deg rms over D, and a face, not a pillow
    (the window k times as wide spreads more than k times as much plus 5 deg; a soft surface spreads in proportion)."""
    gy, gx = np.gradient(z, step)
    ln = np.sqrt(gx * gx + gy * gy + 1.0)
    nrm = (-gx / ln, -gy / ln, 1.0 / ln)
    def spread(w):
        cs = [np.pad(a, ((w // 2 + 1, w // 2), (w // 2 + 1, w // 2))).cumsum(0).cumsum(1) for a in nrm]
        mean = [(c[w:, w:] - c[:-w, w:] - c[w:, :-w] + c[:-w, :-w]) / (w * w) for c in cs]
        return np.degrees(np.sqrt(np.maximum(2.0 * (1.0 - np.sqrt(mean[0] ** 2 + mean[1] ** 2 + mean[2] ** 2)), 0.0)))
    w = max(3, int(round(D / step)) | 1)
    sp, wide = spread(w), spread((w * k) | 1)
    on = nrm[2] < math.cos(math.radians(steep))
    on[:edge] = on[-edge:] = False
    on[:, :edge] = on[:, -edge:] = False
    return 100.0 * float(((sp < deg) & (wide > k * sp + margin))[on].mean())


def t45_facets(n=400, cell=15.0, seed=0):
    """A 55 deg slope cut into planar facets: the upper envelope of tilted planes, each kept near its own site."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    h = np.full(x.shape, -1e9)
    for j in range(-1, int(n / cell) + 2):
        for i in range(-1, int(n / cell) + 2):
            cx, cy = (i + rng.random()) * cell, (j + rng.random()) * cell
            a, b = rng.uniform(-0.35, 0.35, 2)
            h = np.maximum(h, np.where((x - cx) ** 2 + (y - cy) ** 2 > (1.2 * cell) ** 2, -1e9, a * (x - cx) + b * (y - cy)))
    return h + 1.43 * x


def top_grid(ob, step=1.0):
    """The top surface on a grid of `step` m (1 m by default) by rays from above, as the board's measure (LG-087 prep.py): the breakup pushes points sideways."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    bvh = BVHTree.FromObject(ob, dg)
    half = ob.lg.size_x / 2.0
    n = int(ob.lg.size_x / step) + 1
    z, down = np.empty((n, n)), Vector((0.0, 0.0, -1.0))
    for j in range(n):
        y = min(max(j * step - half, 0.01 - half), half - 0.01)
        for i in range(n):
            x = min(max(i * step - half, 0.01 - half), half - 0.01)
            hit = bvh.ray_cast(Vector((x, y, 5000.0)), down)[0] or bvh.find_nearest(Vector((x, y, 0.0)))[0]
            z[j, i] = hit.z
    return z, step

@test("T45", "Flat faces: steep rock blocks take their own plane; a soft surface does not count as flat")
def _t45():
    # LG-089 (c197: the granite scan is flat planes meeting at hard steps): the Done-when measure itself, the two-window face share.
    y, x = np.mgrid[0:400, 0:400].astype(np.float64)
    plane, dome, facets = (face_share(h, 1.0) for h in (1.5 * x + 0.2 * y, 1.5 * x - ((x - 200) ** 2 + (y - 200) ** 2) / 2000.0, t45_facets()))
    check(plane == 0.0 and dome < 2.0 and facets > 15.0, f"the measure: a lone plane {plane:.1f}% and a soft dome {dome:.1f}% should not count (0, under 2%), planar facets {facets:.1f}% should (over 15%)")
    fresh_scene()
    ob = add("mountains")
    set_size(ob, 2048.0)
    ob.lg.final = True
    kept = lg.TYPES["mountains"]["breakup"]
    check(kept > 0, "Mountains should ship with Breakup on")
    share = []
    try:
        for b in (0.0, kept):
            lg.TYPES["mountains"]["breakup"] = b
            lg.sync_object(ob)
            share.append(face_share(*top_grid(ob)))
    finally:
        lg.TYPES["mountains"]["breakup"] = kept
    check(share[0] < 4.0, f"the soft surface (breakup off) should not count as flat faces: {share[0]:.1f}% (limit 4%)")
    check(share[1] > max(2.5, share[0]), f"steep rock should carry flat faces bounded by creases, more than the soft surface: {share[1]:.1f}% of ground over 45 deg (want over 2.5% and over {share[0]:.1f}%; main before LG-089 0.8%, granite scan 8.6%)")
    return f"2 km Mountains, High: flat faces {share[1]:.1f}% with the breakup, {share[0]:.1f}% without; measure self-check plane {plane:.1f}%, dome {dome:.1f}%, facets {facets:.1f}%"

def t46_teeth(h, edge=40):
    """LG-086's counter (lib86.py): a spike stands 3 m or more above every 24 m line through it (8 directions), one per 24 m;
    a tooth ends on its ridge (under twice that height above 80 m lines), a horn keeps widening downward (a summit)."""
    def shift(a, dy, dx, fill):
        out = np.full_like(a, fill)
        H, W = a.shape
        ys, yd = (slice(dy, H), slice(0, H - dy)) if dy >= 0 else (slice(0, H + dy), slice(-dy, H))
        xs, xd = (slice(dx, W), slice(0, W - dx)) if dx >= 0 else (slice(0, W + dx), slice(-dx, W))
        out[yd, xd] = a[ys, xs]
        return out

    def line_open(half):  # ridges survive (long one way), spikes don't
        best = np.full_like(h, -1e9)
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1), (2, 1), (1, 2), (2, -1), (1, -2)):
            k = max(1, int(round(half / math.hypot(dx, dy))))
            ero = h.copy()
            for i in range(1, k + 1):
                ero = np.minimum(ero, np.minimum(shift(h, dy * i, dx * i, 1e9), shift(h, -dy * i, -dx * i, 1e9)))
            dil = ero.copy()
            for i in range(1, k + 1):
                dil = np.maximum(dil, np.maximum(shift(ero, dy * i, dx * i, -1e9), shift(ero, -dy * i, -dx * i, -1e9)))
            best = np.maximum(best, dil)
        return best
    th = h - line_open(12.0)
    th[:edge] = th[-edge:] = 0
    th[:, :edge] = th[:, -edge:] = 0
    mx = th.copy()
    for ax in (0, 1):
        m2 = mx.copy()
        for i in range(1, 13):
            m2 = np.maximum(m2, np.maximum(np.roll(mx, i, ax), np.roll(mx, -i, ax)))
        mx = m2
    ys, xs = np.nonzero((th >= mx) & (th >= 3.0))
    keep, seen = [], np.zeros(h.shape, bool)
    for y, x in sorted(zip(ys, xs), key=lambda q: -th[q]):
        if not seen[y, x]:
            keep.append((y, x))
            seen[max(0, y - 12):y + 13, max(0, x - 12):x + 13] = True
    big = h - line_open(40.0)
    teeth = [(y, x) for y, x in keep if big[y, x] < 2.0 * th[y, x]]
    return len(teeth), len(keep) - len(teeth), teeth

def crest_grids(kind):
    """T46, T48: the finished 2 km High top grid, breakup on, with Crest off and at the type's own (LG-086 Done when)."""
    fresh_scene()
    ob = add(kind)
    set_size(ob, 2048.0)
    ob.lg.final = True
    t = lg.TYPES[kind]
    kept = t.get("crest", 0.0)
    check(kept > 0 and t.get("breakup", 0.0) > 0 and t["recipe"] in lg.nodes.CR_RECIPES, f"{kind} should ship with Crest and Breakup on and its recipe in nodes.CR_RECIPES")
    grids = []
    try:
        for c in (0.0, kept):
            t["crest"] = c
            lg.sync_object(ob)
            grids.append(top_grid(ob)[0])
    finally:
        t["crest"] = kept
    return grids

@test("T46", "Crest sharpen with the breakup on: summits become horns, no more added ridge teeth than accepted")
def _t46():
    # LG-086 (Done when: no small spikes along ridges), the Done-when measure on the finished High mesh, not a stand-in (LG-086 cp2 Log).
    (t0, h0, _), (t1, h1, _) = (t46_teeth(g) for g in crest_grids("mountains"))
    check(t1 - t0 <= 11, f"the crest sharpen should add no more ridge teeth than Mike accepted (24 -> 35, +11; checkpoint 1 added 23, LG-086 Log): {t0} without it, {t1} with")
    check(h1 >= h0 + 9, f"round summits should become horns, as Mike accepted at Crest 0.5 on the hard-rock map (8 -> 17, +9; LG-079 Log): {h0} without the crest sharpen, {h1} with (want 9 more)")
    return f"2 km Mountains, High, breakup on: teeth / horns {t0} / {h0} without the crest sharpen, {t1} / {h1} with"

@test("T47", "Bedrock breakup on Glacial, Canyon, Mesa and Cliffs: steep rock breaks up, scree-angle ground stays")
def _t47():
    # LG-077 cp2 (Done when: the other rocky types), T43's measure on each type by position: rays on the Preview's 4 m grid, breakup on and off.
    out = []
    for kind in ("glacial", "canyon", "mesa", "cliffs"):
        t = lg.TYPES[kind]
        kept = t.get("breakup", 0.0)
        check(kept > 0 and t["recipe"] in lg.nodes.BK_RECIPES, f"{kind} should ship with Breakup on and its recipe in nodes.BK_RECIPES")
        fresh_scene()
        ob = add(kind)
        set_size(ob, 2048.0)
        try:
            on = top_grid(ob, 4.0)[0]
            t["breakup"] = 0.0
            lg.sync_object(ob)
            off = top_grid(ob, 4.0)[0]
        finally:
            t["breakup"] = kept
        gy, gx = np.gradient(off, 4.0)
        deg = np.degrees(np.arctan(np.hypot(gx, gy)))
        inner = np.zeros(off.shape, bool)
        inner[10:-10, 10:-10] = True  # 40 m in: within a block of the border the breakup only moves up and down
        scree, rock = inner & (deg < 35.0), inner & (deg > 50.0)
        check(scree.mean() > 0.05 and rock.mean() > 0.005, f"{kind}: need both kinds of ground: {scree.mean():.0%} under 35 deg, {rock.mean():.1%} over 50 deg")
        a, c = np.polyfit(off[scree], on[scree], 1)  # Height is stretched back to the exact relief after the breakup
        e = np.abs(on - (a * off + c))
        calm, broken, want = float(np.percentile(e[scree], 95)), float(np.sqrt((e[rock] ** 2).mean())), 0.025 * t["block_size"]
        check(calm < 0.5, f"{kind}: ground under 35 deg (scree and flats) should stay as it was: 95% of it moved up to {calm:.2f} m (limit 0.5 m)")
        check(broken > want, f"{kind}: rock over 50 deg should break into blocks: it moved {broken:.2f} m rms (want over {want:.2f} m, T43's 1.5 m at a 60 m block)")
        out.append(f"{kind} {broken:.1f} / {calm:.2f} m")
    return "2 km, Preview, rock over 50 deg moved (rms) / ground under 35 deg (95%): " + ", ".join(out)

@test("T48", "Crest sharpen on Glacial: summits sharpen, no more ridge teeth added than accepted (by position); Crest and CR_RECIPES agree")
def _t48():
    # LG-086 cp2b (Done when: the other peaked types), T46's measure on Glacial; Volcano left off, it has no erosion map to read (LG-086 Log).
    crest = {t["recipe"] for t in lg.TYPES.values() if t.get("crest", 0.0) > 0}
    check(crest == set(lg.nodes.CR_RECIPES), f"types.json Crest and nodes.CR_RECIPES should agree: recipes {sorted(crest)} against {lg.nodes.CR_RECIPES}")
    off, on = crest_grids("glacial")
    (t0, h0, p0), (t1, h1, p1) = t46_teeth(off), t46_teeth(on)
    added = sum(1 for y, x in p1 if not any(abs(y - v) <= 12 and abs(x - u) <= 12 for v, u in p0))  # matched within 12 m, as T46's teeth window (LG-086 cp2b Log)

    def tops(h):  # upper-third crest sharpness: 1st percentile of the 1 m curvature x relief, on the top third (LG-087 measure.py)
        gy, gx = np.gradient(h)
        lap = np.gradient(gy, axis=0) + np.gradient(gx, axis=1)
        lo, hi = np.percentile(h, [1, 99])
        return float(-np.percentile(lap[h > lo + 0.67 * (hi - lo)], 1)) * (hi - lo)
    k0, k1 = tops(off), tops(on)
    check(added <= 2, f"the crest sharpen should add no more ridge teeth than Mike accepted on Glacial (+2 on LG-093's c209, Mike 2026-11-28; cp2b +1): {added} new by position ({t0} without it, {t1} with)")
    check(k1 > 4.0 * k0 and h1 >= h0 + 4, f"Glacial summits should sharpen as Mike accepted at cp2b (67 -> 293, 4.3 times; horns 0 -> 4): upper-third crest {k0:.0f} -> {k1:.0f} (want over 4 times), horns {h0} -> {h1} (want 4 more)")
    return f"2 km Glacial, High, breakup on: teeth / horns {t0} / {h0} -> {t1} / {h1}, {added} new by position, upper-third crest {k0:.0f} -> {k1:.0f}"

@test("T49", "Hard-rock map on Mountains: rock on steep high ground with soft beds and joints; summits sharpen, steep share not raised")
def _t49():
    # LG-079 (review S2; Done when: horns and aretes, crest sharpness measured): the Done-when measure on the finished 2 km High mesh, at the values on board c202.
    fresh_scene()
    ob = add("mountains")
    set_size(ob, 2048.0)
    ob.lg.final = True
    check(lg.TYPES["mountains"]["recipe"] in lg.nodes.HR_RECIPES, "Mountains should be in nodes.HR_RECIPES")
    lg.sync_object(ob)
    er = lg.nodes.input_socket(lg.landscape_modifier(ob), "Erosion")
    kept_er = er.value
    h, hard, _s, pad = lg._sample_shape(ob, 512)  # the engine's input, as erosion reads it
    er.value = kept_er  # _sample_shape leaves Erosion at 0 for the engine to set: put the eroded map back before measuring
    ob.update_tag()
    h, hard = h[pad:-pad, pad:-pad], hard[pad:-pad, pad:-pad]
    u = (h - h.min()) / np.ptp(h)
    gy, gx = np.gradient(h * 2048.0, 2048.0 / (h.shape[0] - 1))
    steep_high = (u > 0.55) & (np.degrees(np.arctan(np.hypot(gx, gy))) > 30.0)
    rock, low = hard[steep_high], hard[u < 0.2]
    soft = float((rock[rock > 0.05] < 0.45).mean())  # soft beds (0.25) and joints (0.35) inside the rock, by attribute
    check(0.07 < (hard > 0.5).mean() < 0.10, f"hard rock (over 0.5) should cover 8.6% of the shape as on c202 (limits 7-10%): {(hard > 0.5).mean():.1%}")
    check(rock.mean() > 0.45 and low.max() < 0.01, f"hard rock should sit on steep high ground, none on the low third: mean {rock.mean():.2f} there (c202 0.47, want over 0.45), low ground up to {low.max():.2f}")
    check(0.4 < soft < 0.6, f"soft beds and joints should break the rock up (beds about one in three, plus joints; c202 49%, limits 40-60%): {soft:.0%} of the rock under 0.45")
    z = top_grid(ob)[0]
    teeth, horns, _p = t46_teeth(z)
    gy, gx = np.gradient(z)
    lap = np.gradient(gy, axis=0) + np.gradient(gx, axis=1)
    lo, hi = np.percentile(z, [1, 99])
    tops = float(-np.percentile(lap[z > lo + 0.67 * (hi - lo)], 1)) * (hi - lo)  # upper-third crest sharpness (LG-087 measure.py)
    over60 = 100.0 * float((np.degrees(np.arctan(np.hypot(gx, gy))) > 60.0).mean())
    check(tops > 1095 and horns >= 16, f"summits should sharpen as on c202 at Crest 0.5 (upper-third crest on this full grid 1019 -> 1123 with the hard map, 1098 with the talus, LG-080, Mike approved c203; horns 17, then 16 with the LG-090 cirques, Mike accepted 2026-11-26): {tops:.0f}, horns {horns} (want over 1095 and 16)")
    check(teeth <= 38, f"ridge teeth should stay at c202's 38 (main 35; the Sierra squeezed to our relief has 49; at Crest 1.0 the lift on the new crests made 74, LG-079 Log): {teeth}")
    check(over60 <= 19.8, f"steep ground should stay at c202's 19.8% over 60 deg (main 21.2%, real Sierra 11.7%): {over60:.1f}%")
    return f"2 km Mountains, High: hard over 0.5 on {(hard > 0.5).mean():.1%}, {soft:.0%} of rock soft; upper-third crest {tops:.0f}, teeth / horns {teeth} / {horns}, over 60 deg {over60:.1f}%"

T50_LIMITS = {  # LG-080 tests_t50b.log (breakup, crest and rock grain off): talus cover %, its median slope range, 30-38 deg points added,
    # over 60 deg points dropped. Measured 7.3% / 33.0 deg / +0.6 / -0.7, 3.6% / 30.3 / +0.6 / -0.4, 2.5% / 30.5 / +0.7 / -0.2; limits 0.1 point
    # under for the cover, slope +-1.5 deg (debris rests at 34 deg, scree_deg; the concave toe pulls the median down); the gain and drop
    # floors are guard floors, 0.1 point under the measured values (Cliffs' drop 0.1 against 0.2 measured).
    "mountains": (7.2, 31.5, 34.5, 0.5, 0.6),
    # Mesa's upper limit: 33.8 since LG-093 c216 (Mike, 2026-12-13: "Accept"). Relief on the caprock sheds more rockfall, so more of the talus lies at rest:
    # main 30.3, vary 2.0 31.5, built 32.8 deg (tests_t50_*.log); old limit + 2.0, inside real talus (32-38 deg). Other types keep c203's band.
    "mesa": (3.5, 28.8, 33.8, 0.5, 0.3),
    "cliffs": (2.4, 29.0, 32.0, 0.6, 0.1),
}


@test("T50", "Talus: rockfall debris rests at the scree angle under walls on Mountains, Mesa and Cliffs, marked by lg_talus")
def _t50():
    # LG-080 (review S6; Done when: shed stops at 33-36 deg, scree share against real): the talus stage at 2 km High, breakup, crest and
    # rock grain off (later stages; the grain moves points sideways), against the same landscape with the rockfall off, by position.
    # Mask fix B (review section 5): the rockfall runs after every fill is counted, so the talus never enters deposit's fill,
    # and in the one channel the stronger of wear and deposit takes the cell.
    er = lg.erosion
    yy, xx = np.mgrid[0:96, 0:96] / 95.0
    ramp = 0.3 * xx + 0.25 * (xx > 0.6) + 0.004 * np.sin(40 * yy)
    hard = (xx > 0.6).astype(float)
    _z0, (_f0, cut0, fill0, land0) = er.erode(ramp, {"scree": 0.0, "passes": 4}, hard, masks=True)
    _z1, (_f1, cut1, fill1, land1) = er.erode(ramp, {"scree": 0.02, "passes": 4}, hard, masks=True)
    check(land0.max() == 0.0 and land1.max() > 0.0, f"fix B: talus should land only with the rockfall on ({land0.max():.2g} off, {land1.max():.2g} on)")
    check(np.array_equal(fill0, fill1) and (cut1 >= cut0).all(), "fix B: the rockfall should add to wear (its walls) and never to deposit's fill")
    c = er.change_mask(np.array([1.0, 0.2, 0.0]), np.array([0.2, 1.0, 0.0]), 1.0)
    check(c[0] < 0.5 < c[1] and c[2] == 0.5, f"fix B: the stronger of wear and deposit should take the cell, untouched 0.5: {c}")
    out = []
    for kind, (cover_min, lo, hi, gain_min, drop_min) in T50_LIMITS.items():
        rec = lg.TYPES[kind]
        kept = {k: rec[k] for k in ("breakup", "crest", "rock") if k in rec}
        scree = rec["erosion"]["scree"]
        check(scree > 0, f"{kind} should ship with rockfall on (types.json scree)")
        res = {}
        try:
            rec.update(breakup=0.0, crest=0.0, rock=0.0)
            for on in (True, False):
                rec["erosion"]["scree"] = scree if on else 0.0
                fresh_scene()
                ob = add(kind, square=2048.0)
                ob.lg.final = True
                m, p = masks_of(ob, with_points=True)
                # Same quarter-metre XY keys and last sample per cell as the original dict (LG-101).
                xy = np.rint(p[:, :2] * 4.0).astype(np.int32)
                keys = xy[:, 0].astype(np.int64) << 32 | xy[:, 1].astype(np.uint32)
                cells, last = np.unique(keys[::-1], return_index=True)
                idx = len(keys) - 1 - last
                res[on] = cells, m["lg_slope"][idx] * 90.0, m["lg_talus"][idx]
        finally:
            rec["erosion"]["scree"] = scree
            for k in ("breakup", "crest", "rock"):
                rec.pop(k, None)
            rec.update(kept)
        cells_on, slopes_on, talus_on = res[True]
        cells_off, slopes_off, talus_off = res[False]
        keys, i, j = np.intersect1d(cells_on, cells_off, assume_unique=True, return_indices=True)
        check(len(keys) > 0.99 * len(cells_on), f"{kind}: with and without rockfall should be the same points by position ({len(keys):,} of {len(cells_on):,})")
        s_on, t_on = slopes_on[i], talus_on[i]
        s_off, t_off = slopes_off[j], talus_off[j]
        cover, rest = 100.0 * float((t_on > 0.5).mean()), float(np.median(s_on[t_on > 0.5]))
        scree_on, scree_off = (100.0 * float(((s >= 30.0) & (s < 38.0)).mean()) for s in (s_on, s_off))
        o60_on, o60_off = (100.0 * float((s > 60.0).mean()) for s in (s_on, s_off))
        check(t_off.max() == 0.0, f"{kind}: lg_talus should be 0 with the rockfall off, up to {t_off.max():.2f}")
        check(cover >= cover_min, f"{kind}: talus (lg_talus over 0.5) should cover {cover_min}% as on c203: {cover:.1f}%")
        check(lo <= rest <= hi, f"{kind}: talus should rest at the scree angle (c203 median, Mesa's upper limit c216: {lo}-{hi} deg): {rest:.1f} deg")
        check(scree_on - scree_off >= gain_min, f"{kind}: ground at 30-38 deg should grow by {gain_min} points as on c203: {scree_off:.1f} -> {scree_on:.1f}%")
        check(o60_off - o60_on >= drop_min, f"{kind}: ground over 60 deg should drop by {drop_min} points as on c203: {o60_off:.1f} -> {o60_on:.1f}%")
        out.append(f"{kind} talus {cover:.1f}% at {rest:.1f} deg, 30-38 deg {scree_off:.1f} -> {scree_on:.1f}%, over 60 {o60_off:.1f} -> {o60_on:.1f}%")
    return "; ".join(out)

def t51_faces(z, steep, edge=40):
    """LG-090 measure (c204, measure90.py): each over-60-deg cell gets the height of the unbroken steep run through it down its fall
    line (the nearest of 4 scan directions, so runs along a crest don't count); returns those heights, 40 m in from the border."""
    H, W = z.shape
    yy, xx = np.mgrid[0:H, 0:W]
    gy, gx = np.gradient(z)
    pick = np.round(np.degrees(np.arctan2(gy, gx)) % 180.0 / 45.0).astype(int) % 4  # x, diagonal, y, antidiagonal
    best = np.zeros(z.shape)
    for k, (line, along) in enumerate(((yy, xx), (xx - yy, yy), (xx, yy), (xx + yy, yy))):
        order = np.lexsort((along.ravel(), line.ravel()))
        m, zz, ln = steep.ravel()[order], z.ravel()[order], line.ravel()[order]
        start = m & (np.r_[True, ln[1:] != ln[:-1]] | ~np.r_[False, m[:-1]])
        rid = np.cumsum(start) - 1
        hi, lo = np.full(int(start.sum()), -1e9), np.full(int(start.sum()), 1e9)
        np.maximum.at(hi, rid[m], zz[m])
        np.minimum.at(lo, rid[m], zz[m])
        hgt = np.zeros(m.size)
        hgt[m] = (hi - lo)[rid[m]]
        out = np.empty(m.size)
        out[order] = hgt
        best = np.where(pick == k, out.reshape(H, W), best)
    inner = np.zeros(z.shape, bool)
    inner[edge:-edge, edge:-edge] = True
    return best[steep & inner]


T51_LIMITS = {  # LG-090 board c205 (2 km High, measure90.py on the same 1 m ray grid; deterministic): tall50 31.3% and p90 face 84.3 m measured,
    # limits 0.1 under; teeth and over 60 at main's 34 and 19.2% (Done when: not above main; branch 33, 17.1%); crest at T49's floor (branch 1217).
    "tall50": 31.2, "face90": 84.2, "teeth": 34, "over60": 19.2, "tops": 1095, "relief": 333.7,  # relief: the accepted +9% over main's 305.8 m (branch 329.9)
}


@test("T51", "Glacial troughs on Mountains: Glacial's wall formula, carved along the main valleys; tall continuous walls, no more teeth or steep ground")
def _t51():
    # LG-090 (Mike, 2026-11-25/26): the Done-when measures on the finished 2 km High mesh, at the values on board c205.
    er = lg.erosion
    on = sorted(k for k, t in lg.TYPES.items() if t.get("erosion", {}).get("trough", 0.0) > 0)
    check(on == ["mountains"], f"only Mountains should carve troughs (types.json erosion trough): {on}")
    # The same formula in both places: the node tree's math evaluated on a line of points against numpy (Done when, Mike 2026-11-26).
    ng = bpy.data.node_groups.new("T51 wall", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')

    def node_math(op, a, b):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                L.new(v, sock)
        return n.outputs[0]
    pos = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('GeometryNodeInputPosition').outputs[0], pos.inputs[0])
    st = N.new('GeometryNodeStoreNamedAttribute')
    st.data_type = 'FLOAT'
    st.inputs["Name"].default_value = "t51"
    L.new(gi.outputs[0], st.inputs["Geometry"])
    L.new(er.wall_shape(node_math, pos.outputs["X"], 0.7), st.inputs["Value"])
    L.new(st.outputs[0], go.inputs[0])
    xs = np.linspace(0.0, 2.0, 81)
    me = bpy.data.meshes.new("T51 line")
    me.from_pydata([(float(v), 0.0, 0.0) for v in xs], [], [])
    ob = bpy.data.objects.new("T51 line", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("w", 'NODES').node_group = ng
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = ob.evaluated_get(dg).to_mesh()
    got = np.empty(len(ev.vertices))
    ev.attributes["t51"].data.foreach_get("value", got)
    ob.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.node_groups.remove(ng)
    want = er.wall_shape(er.np_math, xs, 0.7)
    check(np.abs(got - want).max() < 1e-5 and want[0] == 0.0 and abs(want[-1] - 0.7) < 1e-9,
          f"the wall formula should agree in nodes and numpy: largest gap {np.abs(got - want).max():.2g}")
    # Wall depth follows Erosion Amount and the Wall Depth slider (Done when, Mike 2026-11-26): the settings the engine gets, then the carve itself.
    from types import SimpleNamespace
    rec = lg.TYPES["mountains"]
    ctl = next(c for c in rec["controls"] if c["prop"] == "wall_depth")

    def depth(amount, slider):
        pr = SimpleNamespace(style_key="", seed=0, erosion_amount=amount, ridge_width=0.6, wall_depth=slider)
        return lg._erosion_settings(rec, pr, 512)["trough"]
    base = rec["erosion"]["trough"]
    check(abs(depth(rec["erosion"]["amount"], ctl["default"]) - base) < 1e-9, f"the default slider at the type's Amount should give c205's walls ({base}): {depth(rec['erosion']['amount'], ctl['default'])}")
    check(depth(0.8, 0.0) == 0.0 and abs(depth(0.8, 1.0) - 2.0 * base) < 1e-9, f"Wall Depth 0 should carve nothing and 1 twice the default: {depth(0.8, 0.0)}, {depth(0.8, 1.0)}")
    check(abs(depth(0.4, 0.5) - 0.5 * base) < 1e-9, f"half the Amount should give half the depth: {depth(0.4, 0.5)}")
    # The finished landscape, as T49 (top grid, Crest and Breakup at the type's own).
    fresh_scene()
    ob = add("mountains")
    set_size(ob, 2048.0)
    ob.lg.final = True
    lg.sync_object(ob)
    z = top_grid(ob)[0]
    teeth, horns, _p = t46_teeth(z)
    gy, gx = np.gradient(z)
    lap = np.gradient(gy, axis=0) + np.gradient(gx, axis=1)
    lo, hi = np.percentile(z, [1, 99])
    tops = float(-np.percentile(lap[z > lo + 0.67 * (hi - lo)], 1)) * (hi - lo)
    steep = np.degrees(np.arctan(np.hypot(gx, gy))) > 60.0
    over60 = 100.0 * float(steep.mean())
    fh = t51_faces(z, steep)
    tall50, face90 = 100.0 * float((fh >= 50.0).mean()), float(np.percentile(fh, 90))
    L5 = T51_LIMITS
    check(tall50 >= L5["tall50"], f"over-60 ground in unbroken faces 50 m+ should rise toward the Sierra's 33.6% as on c205 (main 25.9%): {tall50:.1f}% (want {L5['tall50']}%+)")
    check(face90 >= L5["face90"], f"the tallest unbroken over-60 faces (90th percentile) should stand as on c205 (main 78.6 m): {face90:.1f} m (want {L5['face90']} m+)")
    check(teeth <= L5["teeth"], f"no more ridge teeth than main (34, T46 counter): {teeth}")
    check(over60 <= L5["over60"], f"no more ground over 60 deg than main (19.2%; real Sierra 11.7%): {over60:.1f}%")
    check(tops > L5["tops"], f"upper-third crest should stay above T49's floor {L5['tops']}: {tops:.0f}")
    check(hi - lo <= L5["relief"], f"relief (1-99%) may rise up to the accepted +9% over main's 305.8 m: {hi - lo:.1f} m (limit {L5['relief']} m)")
    # The carve itself: this landscape eroded without troughs, then carved at half (Amount 0.4), the default and the slider's top;
    # the tallest unbroken faces on the wall band grow with the depth (51.6 / 122.7 / 215.0 m at the 90th percentile when added).
    h, hard, s0, _pad = lg._sample_shape(ob, 512)
    lg.nodes.input_socket(lg.landscape_modifier(ob), "Erosion").value = 1.0  # _sample_shape leaves it at 0 for the engine (as T49)
    z0 = er.erode(h, dict(s0, trough=0.0), hard)
    s_all, span, walls = dict(er.DEFAULTS, **s0), float(np.ptp(z0)), []
    for dv in (depth(0.4, 0.5), depth(rec["erosion"]["amount"], ctl["default"]), depth(rec["erosion"]["amount"], 1.0)):
        out, band = er.trough(z0, dict(s_all, trough=dv), span)
        zz = out * ob.lg.size_x
        wy, wx = np.gradient(zz, ob.lg.size_x / 511.0)
        st = np.degrees(np.arctan(np.hypot(wx, wy))) > 55.0  # the 4 m engine grid reads a few degrees flatter than 1 m
        f = t51_faces(zz, st, edge=1)[(band > 0.5)[st & np.pad(np.ones((st.shape[0] - 2, st.shape[1] - 2), bool), 1)]]
        walls.append(float(np.percentile(f, 90)) if f.size else 0.0)
    check(walls[0] < walls[1] < walls[2], f"trough walls should stand taller with depth (half / default / twice): 90th percentile faces {walls[0]:.0f} / {walls[1]:.0f} / {walls[2]:.0f} m")
    return f"2 km Mountains, High: walls {walls[0]:.0f} / {walls[1]:.0f} / {walls[2]:.0f} m at half / default / twice depth, tall50 {tall50:.1f}%, p90 face {face90:.1f} m, teeth / horns {teeth} / {horns}, over 60 {over60:.1f}%, upper-third crest {tops:.0f}, relief {hi - lo:.1f} m"

T52_LIMITS = {  # LG-092 board c207 (2 km High, the 1 m ray grid; deterministic). Done when: creases and teeth / horns rise toward the SD lidar
    # (53.0%, 615 / 197), over 60 and flat faces not above main, relief within 2% of main; Mounds over 60 up to real 4.7% (Mike, 2026-11-26).
    # Measured (t52_draft3.log): Wall creases 38.2%, teeth + horns 71 + 65, over 60 7.9%, faces 1.8%, pediment 0.016 m; Mounds 24.1%, 0 + 2, 3.9%,
    # 2.1%, 0.034 m. Floors 0.1 under (creases) and 1 under (Wall spikes; Mounds' 2 is main's and stays); ceilings measured plus a margin
    # (code review), Mounds over 60 at real 4.7% (amended Done when); relief within 2% of main 5dc9370's 154.9 / 126.6 m (m92.py).
    "wall": {"crease": 38.1, "spikes": 135, "over60": 8.5, "faces": 2.5, "relief": 154.9, "pedi": 0.05, "main_crease": 3.1, "main_spikes": 79},
    "mounds": {"crease": 24.0, "spikes": 2, "over60": 4.7, "faces": 3.0, "relief": 126.6, "pedi": 0.05, "main_crease": 0.1, "main_spikes": 2}
}


def t52_crease(z, L=2.0, deg=20.0, steep=45.0, edge=40):
    """LG-088 crease share: of the ground over 45 deg, the share where the normal turns more than 20 deg across 2 m (as m77, crease_probe)."""
    gy, gx = np.gradient(z)
    ln = np.sqrt(gx * gx + gy * gy + 1.0)
    nrm = (-gx / ln, -gy / ln, 1.0 / ln)
    k = max(1, int(round(L / 2)))
    turn = np.zeros(z.shape)
    for ax in (0, 1):
        dot = sum(np.roll(c, k, ax) * np.roll(c, -k, ax) for c in nrm)
        turn = np.maximum(turn, np.degrees(np.arccos(np.clip(dot, -1.0, 1.0))))
    on = nrm[2] < math.cos(math.radians(steep))
    on[:edge] = on[-edge:] = False
    on[:, :edge] = on[:, -edge:] = False
    return 100.0 * float((turn[on] > deg).mean())


def t52_wall_flats(points):
    # Match c263 on seed 0 despite lateral rock displacement and vertex reordering (Mike, LG-093).
    n = 2049
    check(points.shape == (n * n, 3), f"Wall expected {n*n} XYZ points, got {points.shape}")
    xy = np.rint(points[:, :2]).astype(np.int32) + n // 2
    check(xy.min() >= 0 and xy.max() < n, f"Wall grid expected 0..2048, got {xy.min()}..{xy.max()}")
    heights = np.full((n, n), np.nan)
    heights[xy[:, 1], xy[:, 0]] = points[:, 2]
    missing = np.count_nonzero(~np.isfinite(heights))
    check(missing == 0, f"Wall expected one finite height per metre, {missing} grid sites missing")
    # c263 counts interior flats against the full 2048-square sample, allowing 0.03406 percentage points (LG-093).
    slope = np.hypot(*np.gradient(heights[:-1, :-1]))
    share = 100.0 * np.count_nonzero(slope[40:-40, 40:-40] < np.tan(np.deg2rad(12))) / slope.size
    check(share <= 34.70, f"Wall ground under 12 degrees: {share:.6f}% exceeds 34.70% (c263)")
    return share


@test("T52", "Badlands rills: fall-line flutes with knife ridges on steep ground after erosion, each style at its own strength")
def _t52():
    # LG-092 (Mike chose B + D on c206, 2026-11-26): the Done-when measures on the finished 2 km High mesh, at the values on board c207.
    on = sorted(k for k, t in lg.TYPES.items() if t.get("rills", 0.0) > 0 or any(s.get("rills", 0.0) > 0 for s in t.get("styles", ())))
    check(on == ["badlands"], f"only Badlands should flute (types.json rills): {on}")
    out = []
    for style in ("wall", "mounds"):
        fresh_scene()
        ob = add("badlands")
        set_size(ob, 2048.0)
        ob.lg.style = style
        ob.lg.final = True
        lg.sync_object(ob)
        # Rills is an erosion step: the socket is the type's (or style's) strength times Erosion Amount (CODING; Done when).
        rills = lg.nodes.input_socket(lg.landscape_modifier(ob), "Rills").value
        want = lg.TYPES["badlands"]["rills"] if style == "wall" else lg.TYPES["badlands"]["styles"][1]["rills"]
        check(abs(rills - want * ob.lg.erosion_amount) < 1e-6, f"{style}: Rills should be {want} x Erosion Amount {ob.lg.erosion_amount}: {rills}")
        z = top_grid(ob)[0]
        L5 = T52_LIMITS[style]
        teeth, horns, _p = t46_teeth(z)
        gy, gx = np.gradient(z)
        over60 = 100.0 * float((np.degrees(np.arctan(np.hypot(gx, gy))) > 60.0).mean())
        faces, crease = face_share(z, 1.0), t52_crease(z)
        lo, hi = np.percentile(z, [1, 99])
        check(crease >= L5["crease"], f"{style}: creases should rise toward the SD lidar's 53.0% as on c207 (main {L5['main_crease']}%): {crease:.1f}% (want {L5['crease']}%+)")
        check(teeth + horns >= L5["spikes"], f"{style}: teeth + horns should rise toward the SD lidar's 615 + 197 as on c207 (main {L5['main_spikes']}): {teeth} + {horns} (want {L5['spikes']}+)")
        check(over60 <= L5["over60"], f"{style}: ground over 60 deg should stay under {L5['over60']}% (Done when): {over60:.1f}%")
        check(faces <= L5["faces"], f"{style}: flat faces should not rise above main's {L5['faces']}%: {faces:.1f}%")
        check(abs((hi - lo) - L5["relief"]) <= 0.02 * L5["relief"], f"{style}: relief (1-99%) within 2% of main's {L5['relief']} m: {hi - lo:.1f} m")
        # The pediment stays smooth: the rills' change on ground under 15 deg, by switching the socket off on this mesh (the same points).
        mod = lg.landscape_modifier(ob)
        points = evaluated_points(ob)
        if style == "wall":
            check(ob.lg.seed == 0, f"c263 requires Wall seed 0, got {ob.lg.seed}")
            out.append(f"Wall under 12 degrees {t52_wall_flats(points):.6f}%")
        z1 = points[:, 2]
        lg.nodes.input_socket(mod, "Rills").value = 0.0
        ob.update_tag()
        z0 = evaluated_points(ob)[:, 2]
        n = int(round(math.sqrt(z0.size)))
        g0 = z0.reshape(n, n)
        sy, sx = np.gradient(g0, ob.lg.size_x / (n - 1))
        flat = (np.degrees(np.arctan(np.hypot(sx, sy))) < 15.0).ravel()
        fit = np.polyfit(z0[flat], z1[flat], 1)  # take out the restretch to the exact relief (as T43, T47): the rills move hi and lo
        pedi = float((z1 - np.polyval(fit, z0))[flat].std())
        check(pedi <= L5["pedi"], f"{style}: the pediment (ground under 15 deg) should stay smooth: the rills move it {pedi:.3f} m rms (limit {L5['pedi']} m)")
        out.append(f"{style} creases {crease:.1f}%, teeth / horns {teeth} / {horns}, over 60 {over60:.1f}%, faces {faces:.1f}%, relief {hi - lo:.1f} m, pediment {pedi:.3f} m")
        # Amount 0: the socket is 0, and the node tree multiplies the whole flute term by it (the pediment check above shows a 0 socket draws none).
        ob.lg.erosion_amount = 0.0
        lg.sync_object(ob)
        check(lg.nodes.input_socket(lg.landscape_modifier(ob), "Rills").value == 0.0, f"{style}: Erosion Amount 0 should draw no rills")
    return "2 km Badlands, High: " + "; ".join(out)

T53_LIMITS = {  # LG-093 Glacial (Mike approved c208's v_w2s, 2026-11-28), 2 km High on the 1 m ray grid; deterministic. Measured on c209's built
    # Glacial (t53_draft2.log): over 60 6.6%, tall50 56.9%, p90 face 124.8 m, teeth / horns 2 / 8, under 5 deg 22.2%, relief 321.8 m, breakup on talus 0.23 m,
    # on steep rock 1.30 m. Floors 0.1 under, teeth / horns at the measured values, talus 0.02 m over, rock 0.1 m under, relief within 2%.
    "over60": 6.5, "tall50": 56.8, "face90": 124.7, "teeth": 2, "horns": 8, "flat5": 22.1, "relief": 321.8, "on_talus": 0.25, "on_rock": 1.2,
    # Code review (t53_draft3.log): rim cv 0.120 / 0.149 along the wall (rim93.py; main 0.08-0.09), floor at 0.01 under; over-60 ground in the hard
    # band 68.1% (main's band already spanned foot to rim, so this guards it, 0.1 under); creases 34.3% floor 0.1 under; faces 3.8% ceiling 0.1 over.
    "rim_cv": 0.11, "hard_steep": 68.0, "crease": 34.2, "faces": 3.9,
}


@test("T53", "Glacial walls: sheer trough walls with a rising and falling rim, U floor kept, breakup off the scree")
def _t53():
    # LG-093 (Done when: walls steepen toward Yosemite, the U profile survives, scree from LG-080; over 60 near 7% accepted at Height 0.19).
    er, rec = lg.erosion, lg.TYPES["glacial"]
    e = rec["erosion"]
    check((e["incision"], e["soften"], e["uplift"], e["scree"]) == (1.0, 0.2, 0.0, 0.02),
          f"Glacial erosion should be c208's v_w2s (incision 1.0, soften 0.2, uplift 0, scree 0.02): {e}")
    from types import SimpleNamespace
    s = lg._erosion_settings(rec, SimpleNamespace(style_key="", seed=0, erosion_amount=0.4), 512)
    check(s["uplift"] == 0.0 and abs(s["scree"] - 0.008) < 1e-9, f"uplift stays 0 and scree scales with Erosion Amount (0.4 -> 0.008): {s['uplift']}, {s['scree']}")
    xs = np.linspace(0.0, 2.0, 201)
    w = er.wall_shape(er.np_math, xs, 1.0, 0.2)
    check(w[xs <= 1.0].max() == 0.0 and abs(w[np.argmin(np.abs(xs - 1.2))] - 1.0) < 1e-9 and (np.diff(w) >= 0).all(),
          "the Glacial wall should be flat to across 1 and reach its rim at 1.2 (span 0.2)")
    fresh_scene()
    ob = add("glacial")
    set_size(ob, 2048.0)
    ob.lg.final = True
    lg.sync_object(ob)
    z = top_grid(ob)[0]
    L5 = T53_LIMITS
    teeth, horns, _p = t46_teeth(z)
    gy, gx = np.gradient(z)
    deg = np.degrees(np.arctan(np.hypot(gx, gy)))
    over60, flat5 = 100.0 * float((deg > 60.0).mean()), 100.0 * float((deg < 5.0).mean())
    fh = t51_faces(z, deg > 60.0)
    tall50, face90 = 100.0 * float((fh >= 50.0).mean()), float(np.percentile(fh, 90))
    lo, hi = np.percentile(z, [1, 99])
    check(over60 >= L5["over60"], f"ground over 60 deg should rise toward Yosemite's 12.0% as on the board (main 3.7%): {over60:.1f}% (want {L5['over60']}%+)")
    check(tall50 >= L5["tall50"], f"steep ground in unbroken faces 50 m+ should stand as on the board (main 9.0%, Yosemite 38.5%): {tall50:.1f}% (want {L5['tall50']}%+)")
    check(face90 >= L5["face90"], f"the tallest unbroken over-60 faces (90th percentile) as on the board (main 47.6 m): {face90:.1f} m (want {L5['face90']} m+)")
    check(teeth <= L5["teeth"] and horns <= L5["horns"], f"teeth / horns no more than on the board ({L5['teeth']} / {L5['horns']}; rim x2.5 gave 39 teeth): {teeth} / {horns}")
    check(flat5 >= L5["flat5"], f"the U profile keeps its flat floor: ground under 5 deg {flat5:.1f}% (want {L5['flat5']}%+)")
    check(abs((hi - lo) - L5["relief"]) <= 0.02 * L5["relief"], f"relief (1-99%) within 2% of the board's {L5['relief']} m: {hi - lo:.1f} m")
    crease, faces = t52_crease(z), face_share(z, 1.0)
    check(crease >= L5["crease"], f"creases should stay as on c209 (Yosemite 38.1%, main 46.7%): {crease:.1f}% (want {L5['crease']}%+)")
    check(faces <= L5["faces"], f"flat faces should not rise above c209's (main 3.5%, Yosemite 1.4%): {faces:.1f}% (limit {L5['faces']}%)")
    # The hard map on the mesh's points (lg_hard), gridded by position (never point order, CODING), at the engine's 4 m.
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    check("lg_hard" in me.attributes, "the Glacial mesh should carry lg_hard")
    hv = np.empty(len(me.vertices))
    me.attributes["lg_hard"].data.foreach_get("value", hv)
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    P = evaluated_points(ob)
    n1 = z.shape[0]
    hg = np.zeros((n1, n1))
    ix = np.clip(np.round(P[:, 0] + ob.lg.size_x / 2.0).astype(int), 0, n1 - 1)
    iy = np.clip(np.round(P[:, 1] + ob.lg.size_y / 2.0).astype(int), 0, n1 - 1)
    hg[iy, ix] = hv
    hard_steep = 100.0 * float((hg[deg > 60.0] > 0.5).mean())  # the hard band reaches down the wall: over-60 ground lies in it
    z4, h4 = z[::4, ::4], hg[::4, ::4]
    cvs = []
    for side in (0, 1):  # rim = highest hard-band point above the column's floor, each side of the trough (rim93.py)
        r = []
        for c in range(20, z4.shape[1] - 20):
            fl = int(np.argmin(z4[:, c]))
            sl = slice(0, fl) if side == 0 else slice(fl, z4.shape[0])
            b = h4[sl, c] > 0.5
            if b.any():
                r.append(float(z4[sl, c][b].max() - z4[fl, c]))
        r = np.array(r)
        cvs.append(float(r.std() / r.mean()))
    check(min(cvs) >= L5["rim_cv"], f"the rim should rise and fall along the wall as on c209 (main cv 0.08-0.09): cv {cvs[0]:.3f} / {cvs[1]:.3f} (want {L5['rim_cv']}+)")
    check(hard_steep >= L5["hard_steep"], f"the hard band should reach down the wall: over-60 ground in it {hard_steep:.1f}% (want {L5['hard_steep']}%+)")
    # Breakup off the scree: switch the socket off on this mesh (the same points) and compare on talus and on steep rock.
    m = masks_of(ob)
    mod = lg.landscape_modifier(ob)
    z1 = evaluated_points(ob)[:, 2]
    keep = lg.nodes.input_socket(mod, "Breakup").value
    lg.nodes.input_socket(mod, "Breakup").value = 0.0
    ob.update_tag()
    z0 = evaluated_points(ob)[:, 2]
    lg.nodes.input_socket(mod, "Breakup").value = keep
    tal = m["lg_talus"] > 0.5
    rock = (m["lg_slope"] > 0.6) & ~tal
    fit = np.polyfit(z0[~rock], z1[~rock], 1)  # take out the restretch to the exact relief (as T43, T47, T52): the breakup moves hi and lo
    d = z1 - np.polyval(fit, z0)
    on_talus = float(np.sqrt((d[tal] ** 2).mean()))
    on_rock = float(np.sqrt((d[rock] ** 2).mean()))
    check(tal.mean() > 0.01, f"Glacial should carry talus (lg_talus over 0.5 on {100 * tal.mean():.1f}% of points)")
    check(on_talus <= L5["on_talus"], f"the breakup should leave the scree alone (bed ledges on c208's cones): it moves talus {on_talus:.2f} m rms (limit {L5['on_talus']} m)")
    check(on_rock >= L5["on_rock"], f"the breakup should still break the walls: it moves steep rock {on_rock:.2f} m rms (want {L5['on_rock']} m+)")
    return (f"2 km Glacial, High: over 60 {over60:.1f}%, tall50 {tall50:.1f}%, p90 face {face90:.1f} m, teeth / horns {teeth} / {horns}, under 5 deg {flat5:.1f}%, "
            f"relief {hi - lo:.1f} m, creases {crease:.1f}%, faces {faces:.1f}%, rim cv {cvs[0]:.3f} / {cvs[1]:.3f}, hard on over-60 {hard_steep:.1f}%; "
            f"breakup moves talus {on_talus:.2f} m, steep rock {on_rock:.2f} m rms")

T54_LIMITS = {  # LG-093 Canyon, signed-off c213 (Mike, 2026-11-29); 2 km High, 1 m ray grid; measured values (t54_draft*.log), slack per check message.
    "over60": 2.65, "over60_min": 2.5, "hard_steep": 59.4, "tread": 23.8, "under12": 35.2, "teeth": 1, "horns": 0, "crease": 43.1,
    "faces": 0.7, "relief": 286.1, "gentle": 1.3, "on_talus": 0.11, "on_rock": 1.2, "over60_s21": 2.33, "tread_s21": 26.1,
}


def t54_grow(m, r):
    """True within r cells (a square) of a True cell."""
    out = m.copy()
    for ax in (0, 1):
        o2 = out.copy()
        for i in range(1, r + 1):
            o2 |= np.roll(out, i, ax) | np.roll(out, -i, ax)
        out = o2
    return out


def t54_box(z, k):
    """Mean over a k x k window (k odd), edges padded by their values."""
    r = k // 2
    c = np.pad(np.pad(z, r, mode="edge"), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


@test("T54", "Canyon benches: flat treads under hard-capped cliffs, fading on gentle walls, over 60 deg at real, breakup off the scree")
def _t54():
    # LG-093 (Done when: benches with flat treads and sheer risers, flat plateau, over 60 deg not further above real 2.6%, scree from LG-080).
    e = lg.TYPES["canyon"]["erosion"]
    check((e["channel"], e["scree"], e["finish_blur"]) == (0.001, 0.02, 8),
          f"Canyon erosion should be c210's v_bcs (channel 0.001, scree 0.02, finish_blur 8): {e}")
    fresh_scene()
    ob = add("canyon")
    set_size(ob, 2048.0)
    ob.lg.final = True
    lg.sync_object(ob)
    z = top_grid(ob)[0]
    L = T54_LIMITS
    gy, gx = np.gradient(z)
    deg = np.degrees(np.arctan(np.hypot(gx, gy)))
    inner = np.zeros(z.shape, bool)
    inner[40:-40, 40:-40] = True
    over60, under12 = 100.0 * float((deg > 60.0).mean()), 100.0 * float((deg[inner] < 12.0).mean())
    over45 = 100.0 * float((deg > 45.0).mean())
    riser = deg > 45.0
    near = t54_grow(riser, 40) & ~riser & inner  # within 40 m of a riser (bench93.py)
    tread = 100.0 * float((deg[near] < 15.0).mean())
    # Risers on gentle ground: of all risers, the share where the height blurred over 151 m is under 10 deg (ring93.py; 160 had 5.4%, real 16.2%).
    by, bx = np.gradient(t54_box(z, 151))
    broad = np.degrees(np.arctan(np.hypot(bx, by)))
    rin = riser & np.pad(np.ones((z.shape[0] - 240, z.shape[1] - 240), bool), 120)
    gentle = 100.0 * float((rin & (broad < 10.0)).sum() / max(int(rin.sum()), 1))
    teeth, horns, _p = t46_teeth(z)
    lo, hi = np.percentile(z, [1, 99])
    crease, faces = t52_crease(z), face_share(z, 1.0)
    check(over60 <= L["over60"], f"ground over 60 deg should not stand above the Grand Canyon's 2.6% (main 4.7%; measured 2.63, c213's 2.6 rounded; 0.02 over): {over60:.2f}% (limit {L['over60']}%)")
    check(over60 >= L["over60_min"], f"the sheer cliffs should stand: without them over 60 falls to 2.04% (nocliff161; over 45 barely moves, 7.46 -> 7.41%): {over60:.2f}% (want {L['over60_min']}%+, 0.13 under the measured)")
    check(tread >= L["tread"], f"flat treads beside the risers as on c213 (main 14.3%, real 28.6%): {tread:.1f}% (want {L['tread']}%+, 0.1 under the board)")
    check(under12 >= L["under12"], f"flat ground (plateau, treads, floor) as on c213 (main 25.5%, real 34.3%): {under12:.1f}% (want {L['under12']}%+, 0.1 under)")
    check(gentle <= L["gentle"], f"benches fade on gentle walls (c212 rings): risers on broad slopes under 10 deg {gentle:.1f}% of risers (160 5.4%; limit {L['gentle']}%, 0.1 over)")
    check(teeth <= L["teeth"] and horns <= L["horns"], f"teeth / horns no more than on c213 ({L['teeth']} / {L['horns']}): {teeth} / {horns}")
    check(crease >= L["crease"], f"creases as on c213 (main 45.6%, real 58.0%): {crease:.1f}% (want {L['crease']}%+, 0.1 under)")
    check(faces <= L["faces"], f"flat faces no more than c213's (main 1.0%, real 0.1%): {faces:.1f}% (limit {L['faces']}%, 0.1 over)")
    check(abs((hi - lo) - L["relief"]) <= 0.02 * L["relief"], f"relief (1-99%) within 2% of the board's {L['relief']} m: {hi - lo:.1f} m")
    # The cliffs are hard: over-60 ground inside lg_hard > 0.5, gridded by position (never point order, CODING), as T53.
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    hv = np.empty(len(me.vertices))
    me.attributes["lg_hard"].data.foreach_get("value", hv)
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    P = evaluated_points(ob)
    hg = np.zeros(z.shape)
    hg[np.clip(np.round(P[:, 1] + ob.lg.size_y / 2.0).astype(int), 0, z.shape[0] - 1), np.clip(np.round(P[:, 0] + ob.lg.size_x / 2.0).astype(int), 0, z.shape[1] - 1)] = hv
    hard_steep = 100.0 * float((hg[deg > 60.0] > 0.5).mean())
    check(hard_steep >= L["hard_steep"], f"the sheer cliffs should be the hard bands: over-60 ground in them {hard_steep:.1f}% (main about 42% on the 4 m map; want {L['hard_steep']}%+, 0.1 under the measured 59.5)")
    # Breakup off the scree: switch the socket off on this mesh (the same points) and compare on talus and on steep rock (as T53).
    m = masks_of(ob)
    mod = lg.landscape_modifier(ob)
    z1 = evaluated_points(ob)[:, 2]
    keep = lg.nodes.input_socket(mod, "Breakup").value
    lg.nodes.input_socket(mod, "Breakup").value = 0.0
    ob.update_tag()
    z0 = evaluated_points(ob)[:, 2]
    lg.nodes.input_socket(mod, "Breakup").value = keep
    tal = m["lg_talus"] > 0.5
    rock = (m["lg_slope"] > 0.6) & ~tal
    fit = np.polyfit(z0[~rock], z1[~rock], 1)  # take out the restretch to the exact relief (as T43, T47, T52, T53)
    d = z1 - np.polyval(fit, z0)
    on_talus = float(np.sqrt((d[tal] ** 2).mean()))
    on_rock = float(np.sqrt((d[rock] ** 2).mean()))
    check(tal.mean() > 0.005, f"Canyon should carry talus (lg_talus over 0.5 on {100 * tal.mean():.2f}% of points)")
    check(on_talus <= L["on_talus"], f"the breakup should leave the scree alone: it moves talus {on_talus:.2f} m rms (limit {L['on_talus']} m)")
    check(on_rock >= L["on_rock"], f"the breakup should still break the walls: it moves steep rock {on_rock:.2f} m rms (want {L['on_rock']} m+)")
    # Seed 21: main already stood at the Grand Canyon's 2.6% and the first build rose to 3.1% (c212); the fade and cliff 0.35 brought it to 2.3% (c213).
    ob.lg.seed = 21
    lg.sync_object(ob)
    z21 = top_grid(ob)[0]
    gy, gx = np.gradient(z21)
    d21 = np.degrees(np.arctan(np.hypot(gx, gy)))
    over60_21 = 100.0 * float((d21 > 60.0).mean())
    near21 = t54_grow(d21 > 45.0, 40) & ~(d21 > 45.0) & inner
    tread21 = 100.0 * float((d21[near21] < 15.0).mean())
    check(over60_21 <= L["over60_s21"], f"seed 21 over 60 deg at or under real (main 2.6%, 160 3.1%): {over60_21:.2f}% (limit {L['over60_s21']}%)")
    check(tread21 >= L["tread_s21"], f"seed 21 keeps its treads (main 17.4%, c213 26.2%): {tread21:.1f}% (want {L['tread_s21']}%+)")
    return (f"2 km Canyon, High: over 60 {over60:.2f}%, tread {tread:.1f}%, under 12 deg {under12:.1f}%, risers on gentle ground {gentle:.1f}%, "
            f"over 45 {over45:.2f}%, hard on over-60 {hard_steep:.1f}%, teeth / horns {teeth} / {horns}, creases {crease:.1f}%, faces {faces:.1f}%, relief {hi - lo:.1f} m; "
            f"breakup moves talus {on_talus:.2f} m, steep rock {on_rock:.2f} m rms (talus on {100 * tal.mean():.1f}%); seed 21 over 60 {over60_21:.2f}%, tread {tread21:.1f}%")


T55_LIMITS = {  # LG-093 Mesa, signed-off c216 (Mike, 2026-12-13); measured (tests_t55_draft.log): cv 0.7138, top 0.7816 m, foot 12.1501 deg, off 18.0348.
    # cv 0.014 under (channel_vary 0 reads 0.60); top 0.08 under, and no rougher than Monument Valley's 0.98 m; foot 0.85 over; gain 0.88 under.
    "cv": 0.70, "top": 0.70, "top_max": 0.98, "foot": 13.0, "foot_gain": 5.0,
}


def t55_blur(a, k):
    """Three box blurs of radius k cells (about a Gaussian)."""
    for _ in range(3):
        a = t54_box(a, 2 * k + 1)
    return a


def t55_dist(mask, rounds):
    """Distance in cells to the nearest True cell, up to `rounds` (8-neighbour steps of 1 and 1.414)."""
    d = np.where(mask, 0.0, 1e9)
    for _ in range(rounds):
        p = np.pad(d, 1, mode="constant", constant_values=1e9)
        d = np.minimum.reduce([d, p[:-2, 1:-1] + 1, p[2:, 1:-1] + 1, p[1:-1, :-2] + 1, p[1:-1, 2:] + 1,
                               p[:-2, :-2] + 1.414, p[:-2, 2:] + 1.414, p[2:, :-2] + 1.414, p[2:, 2:] + 1.414])
    return d


def t55_spacing_cv(z):
    """Spread (std / mean) of gully spacing on a 4 m grid (gully93.py): gullies = contour curvature over 0.008 / m on ground under 30 deg off the
    caprock; spacing = twice the distance to the nearest gully, read mid-way between gullies. One channel threshold everywhere reads low."""
    zy, zx = np.gradient(t55_blur(z, 1), 4.0)
    zyy, zyx = np.gradient(zy, 4.0)
    zxx = np.gradient(zx, 4.0)[1]
    p = zx * zx + zy * zy
    kt = (zxx * zy * zy - 2 * zyx * zx * zy + zyy * zx * zx) / ((p + 1e-6) * np.sqrt(1 + p))
    slope = np.degrees(np.arctan(np.sqrt(p)))
    lo, hi = np.percentile(z, [1, 99])
    broad = np.degrees(np.arctan(np.hypot(*np.gradient(t55_blur(z, 6), 4.0))))
    cliff = t55_blur((slope > 45).astype(float), 2) > 0.2
    dom = (slope < 30) & ~((broad < 6) & (z > lo + 0.5 * (hi - lo)) & (t55_dist(cliff, 75) < 75))
    dom[:10] = dom[-10:] = False
    dom[:, :10] = dom[:, -10:] = False
    d = t55_dist((kt > 0.008) & dom, 80)
    pd, pm = np.pad(d, 1, mode="edge"), np.pad(dom, 1, mode="constant")
    nb = np.maximum.reduce([pd[:-2, 1:-1], pd[2:, 1:-1], pd[1:-1, :-2], pd[1:-1, 2:]])
    inside = pm[:-2, 1:-1] & pm[2:, 1:-1] & pm[1:-1, :-2] & pm[1:-1, 2:] & dom
    sp = d[inside & (d >= nb - 0.3) & (d >= 1.5) & (d < 79)]
    return float(sp.std() / sp.mean())


def t55_top_relief(z1, z4):
    """Median relief (p5-p95, m) of the caprock tops in 50 m windows, each top's own plane removed (top93.py). Tops: level (under 6 deg over
    about 30 m, under 15 deg at 4 m), in the upper half of the relief, within 300 m of a cliff band, 12 m in from their edge."""
    slope = np.degrees(np.arctan(np.hypot(*np.gradient(z4, 4.0))))
    lo, hi = np.percentile(z4, [1, 99])
    broad = np.degrees(np.arctan(np.hypot(*np.gradient(t55_blur(z4, 2), 4.0))))
    cliff = t55_blur((slope > 45).astype(float), 2) > 0.2
    top = (broad < 6) & (z4 > lo + 0.5 * (hi - lo)) & (t55_dist(cliff, 75) < 75) & (slope < 15)
    top &= t55_dist(~top, 4) > 3
    top = np.repeat(np.repeat(top, 4, 0), 4, 1)
    yy, xx = np.mgrid[0:50, 0:50].astype(np.float64)
    rel = []
    for j in range(0, z1.shape[0] - 49, 25):
        for i in range(0, z1.shape[1] - 49, 25):
            m = top[j:j + 50, i:i + 50]
            if m.mean() >= 0.3:
                A, v = np.c_[xx[m], yy[m], np.ones(int(m.sum()))], z1[j:j + 50, i:i + 50][m]
                r = v - A @ np.linalg.lstsq(A, v, rcond=None)[0]
                rel.append(np.percentile(r, 95) - np.percentile(r, 5))
    return float(np.median(rel)), len(rel)


def t55_foot(z):
    """How sharply the scree under seed 7's long mesa meets the ground (ring93.py): on nine north-south transects (x 160-280 m, y -180 to -520 m,
    4 m grid) the largest fall in slope over 8 m starting from talus angle (24-40 deg), median (deg). A straight scree slope ending on a line reads high."""
    drops = []
    for x in range(160, 281, 15):
        deg = np.degrees(np.arctan(-np.diff(z[126:212, (x + 1024) // 4][::-1]) / 4.0))
        d = [deg[i] - deg[i + 2] for i in range(len(deg) - 2) if 24 <= deg[i] < 40]
        drops.append(max(d) if d else 0.0)
    return float(np.median(drops))


@test("T55", "Mesa: gully spacing varies, caprock tops carry relief, the scree foot eases out")
def _t55():
    # LG-093 Mesa, c214-c216 (Mike, 2026-12-13: "Build vary 2.0", "C", "Fix ring"; Done when: gully spacing varies, tops get minor height variation).
    e = lg.TYPES["mesa"]["erosion"]
    check((e.get("channel_vary"), e.get("scree_toe")) == (2.0, 7), f"Mesa should ship c216's erosion (channel_vary 2.0, scree_toe 7): {e}")
    L = T55_LIMITS
    fresh_scene()
    ob = add("mesa")
    set_size(ob, 2048.0)
    ob.lg.final = True
    lg.sync_object(ob)
    z1 = top_grid(ob)[0][:2048, :2048]
    z4 = z1.reshape(512, 4, 512, 4).mean((1, 3))
    cv = t55_spacing_cv(z4)
    top, n_top = t55_top_relief(z1, z4)
    check(cv >= L["cv"], f"gully spacing should vary as on c216 (spacing cv: main 0.605, real 0.714): {cv:.4f} (want {L['cv']}+)")
    check(n_top >= 100, f"the tops should be found (c216: 215 windows of 50 m): {n_top}")
    check(L["top"] <= top <= L["top_max"], f"caprock tops should carry minor relief, not be plates (main 0.24 m, real 0.98 m over 50 m): {top:.4f} m (want {L['top']}-{L['top_max']} m)")
    # The scree foot, on the engine's own grid at the seed 7 site where Mike saw the ring, against the same erosion with the easing off.
    ob.lg.final = False
    ob.lg.seed = 7
    lg.sync_object(ob)
    h, hard, st, pad = lg._sample_shape(ob, 512)
    crop = lambda a: a[pad:pad + 513, pad:pad + 513] * 2048.0
    foot = t55_foot(crop(lg.erosion.erode(h, st, hard)))
    foot_off = t55_foot(crop(lg.erosion.erode(h, dict(st, scree_toe=0), hard)))
    check(foot <= L["foot"], f"seed 7: the scree should ease into the ground (c215's ring): slope falls {foot:.4f} deg over 8 m at its foot (limit {L['foot']} deg)")
    check(foot_off - foot >= L["foot_gain"], f"seed 7: with scree_toe off the foot should be sharper by {L['foot_gain']} deg+: {foot_off:.4f} against {foot:.4f} deg")
    return (f"2 km Mesa, High: gully spacing cv {cv:.4f}, top relief over 50 m {top:.4f} m in {n_top} windows; "
            f"seed 7 scree foot {foot:.4f} deg (scree_toe off {foot_off:.4f})")


def check_mountain_surface(mesh, expected, label):
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    check(count == expected, f"{label}: {count} triangles, expected {expected}")
    xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz)
    xy = xyz.reshape(-1, 3)[:, :2]
    indices = np.empty(count * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", indices)
    triangles = indices.reshape(-1, 3)
    # Bound temporary storage at High. Positive projected area excludes folds and vertical fins.
    bad = 0
    for start in range(0, count, 250000):
        a, b, c = xy[triangles[start:start + 250000]].transpose(1, 0, 2)
        ab, ac = b - a, c - a
        area2 = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
        bad += np.count_nonzero(~(area2 > 0))
    check(bad == 0, f"{label}: {bad} reversed or collapsed triangles")


@test("T56", "Mountains: no folded top triangles at Preview, High or after Preview PLY export")
def mountain_fins():
    import tempfile

    fresh_scene()
    ob = add("mountains", square=200.0)
    ob.lg.ultra = False
    for seed in (0, 7, 21):
        ob.lg.seed = seed
        for high, cells in ((False, 512), (True, 2048)):
            ob.lg.final = high
            lg.sync_object(ob)
            dg = bpy.context.evaluated_depsgraph_get()
            dg.update()
            expected = 2 * cells * cells
            check_mountain_surface(ob.evaluated_get(dg).data, expected, f"seed {seed}, {cells} cells")
            if seed == 0 and not high:
                # Export can split the same quads along the other diagonal (LG-098).
                with tempfile.TemporaryDirectory() as tmp:
                    path = os.path.join(tmp, "mountains.ply")
                    bpy.ops.object.select_all(action='DESELECT')
                    ob.select_set(True)
                    result = bpy.ops.wm.ply_export(filepath=path, export_selected_objects=True,
                                                   apply_modifiers=True, export_triangulated_mesh=True,
                                                   export_normals=False)
                    check(result == {'FINISHED'}, "PLY export failed")
                    check(bpy.ops.wm.ply_import(filepath=path, merge_verts=False) == {'FINISHED'}, "PLY import failed")
                    imported = bpy.context.object
                    check(imported != ob, "Expected a new PLY object")
                    check_mountain_surface(imported.data, expected, "seed 0 Preview PLY")
                    bpy.data.objects.remove(imported, do_unlink=True)
                    bpy.context.view_layer.objects.active = ob
    return "zero folds, seeds 0/7/21 at both resolutions and seed 0 Preview PLY"


@test("T57", "Badlands: opt-in Clustered Mounds and legacy layout round trip")
def clustered_mounds():
    from kitbash_landscape_generator import presets

    fresh_scene()
    ob = add("badlands", square=200.0)
    styles = lg.TYPES["badlands"]["styles"]
    order = [(s["key"], s["index"]) for s in styles[:3]]
    expected = [("wall", 0), ("mounds", 1), ("clustered_mounds", 2)]
    check(order == expected, f"Expected styles {expected}, got {order}")
    check(ob.lg.style_key == "wall", f"Expected default wall, got {ob.lg.style_key}")

    def surface():
        points = evaluated_points(ob)
        check(len(points) > 1000, f"Expected over 1000 points, got {len(points)}")
        invalid = np.count_nonzero(~np.isfinite(points))
        check(invalid == 0, f"Expected finite geometry, got {invalid} invalid coordinates")
        check(np.ptp(points[:, 2]) > 0, f"Expected positive relief, got {np.ptp(points[:, 2])}")
        return points[np.lexsort((points[:, 2], points[:, 1], points[:, 0]))]

    ob.lg.style = "mounds"
    original = surface()
    old_key = ob.get("lg_erosion_key")
    ob.lg.style = "clustered_mounds"
    clustered = surface()
    key = ob.get("lg_erosion_key")
    check(key and key != old_key, f"Expected distinct erosion keys, got {old_key} and {key}")
    check(not np.allclose(original[:, 2], clustered[:, 2]), "Layouts look identical")
    saved = presets.capture(ob.lg, lg.CONTROL_PROPS)
    check(saved["style"] == "clustered_mounds", f"Expected clustered_mounds preset, got {saved['style']}")
    ob.lg.seed += 1
    check(not np.allclose(clustered[:, 2], surface()[:, 2]), "Clustered Mounds ignores seed")
    ob.lg.seed = saved["seed"]
    ob.lg.style = "mounds"
    check(np.array_equal(original, surface()), "Original Mounds changed after switching back")
    presets.apply(ob.lg, saved, lg.TYPES)
    lg.sync_object(ob)
    check(ob.lg.style == "clustered_mounds" and ob.get("lg_erosion_key") == key, "Wrong preset layout or erosion")
    check(np.array_equal(clustered, surface()), "Restored layout changed")
    return "distinct layouts, seed response, exact original and preset round trips"


@test("T58", "Badlands: Wall gullies follow erosion amount and leave Mounds alone")
def wall_gullies():
    from types import SimpleNamespace

    er = lg.erosion
    for style in ("wall", "mounds", "clustered_mounds"):
        for amount in (0.0, 0.35, 0.7):
            props = SimpleNamespace(style_key=style, seed=7, erosion_amount=amount)
            settings = lg._erosion_settings(lg.TYPES["badlands"], props, 512)
            strength = settings.get("wall_gullies", 0.0)
            want = amount if style == "wall" else 0.0
            check(strength == want, f"{style} at {amount}: expected strength {want}, got {strength}")

    # Isolate bank shaping on an incised plain and a high table (LG-093).
    y, x = np.mgrid[0:129, 0:193] / 192.0
    h = 0.012 * y + 0.084 * (x > 0.55) - 0.026 * (abs(x - 0.25) < 0.018)
    opts = dict(seed=7, scale=0.375, passes=1, incision=0.0, uplift=0.0, soften=0.0,
                floor_width=0, floor_carve=0, finish_blur=0, final_slump=0, slump_every_pass=0)
    base = er.erode(h, opts)
    opts["wall_gullies"] = 0.7
    shaped, masks = er.erode(h, opts, masks=True)
    check(np.array_equal(shaped, er.erode(h, opts)), "Wall erosion is not repeatable")
    check(np.array_equal(masks[0], er.erosion_masks(shaped)), "Stale flow after bank shaping")
    check(np.isfinite(shaped).all() and np.all(shaped <= base), "Wall cuts raised terrain or made invalid heights")
    check(np.any(shaped[:, :80] < base[:, :80]), "Low banks did not retreat")
    # Require half the step removed, 10.4 percentage points below the observed 60.4% (LG-093).
    def bank_step(z):
        return np.max(np.abs(np.diff(z[:, :80], axis=1)))
    limit = 0.5 * bank_step(base)
    check(bank_step(shaped) < limit, f"Wall bank step {bank_step(shaped)} must be below {limit}")
    check(np.any(shaped[:, 120:] < base[:, 120:]), "High gullies missing")
    check(shaped.max() == base.max(), f"Expected summit {base.max()}, got {shaped.max()}")
    return "Wall only, repeatable bank and plateau cuts with updated flow"


@test("T59", "Loose slopes at 1 m and Linear bypass (LG-094)")
def _t59():
    # An accelerated guide must preserve every spill height, including ties and flat floors (Mike, LG-094).
    from kitbash_landscape_generator import erosion as er
    rng = np.random.default_rng(94)
    y, x = np.indices((47, 69))
    bowl = np.maximum(abs(y-23), abs(x-34)).astype(float)
    for case, z in (("bowl", bowl), ("plateau", np.minimum(bowl, 12)),
                    ("terraces", rng.integers(0, 9, bowl.shape).astype(float)),
                    ("ramp", x + 0.25*y), ("flat", np.zeros_like(bowl))):
        guide = er._cinder_fill(z, 0.0001)
        reference = er.fill(z, 0.0001)
        check(np.array_equal(guide, reference),
              f"{case}: {np.count_nonzero(guide != reference)} drainage heights differ from priority flood")

    # Match the measurement boards. Seed 0, 2048 m High, no water/base, last edge excluded (Mike, LG-094).
    results = []
    for style, lo, hi in (("crescent", 28, 30), ("star", 31, 33), ("cinder", 32, 34)):
        fresh_scene()
        ob = add("volcano" if style == "cinder" else "dunes")
        ob.lg["size_x"] = ob.lg["size_y"] = 2048.0
        ob.lg["final"] = True
        ob.lg.style = style
        lg.sync_object(ob)
        points = evaluated_points(ob)
        # T9 checks default styles only. Guard Star and Cinder against false rockfall too (LG-094).
        image = bpy.data.images[ob["lg_erosion_img"]]
        rgba = np.empty(len(image.pixels), dtype=np.float32)
        image.pixels.foreach_get(rgba)
        talus = rgba[3::4]
        check(np.all(talus == 0), f"{style}: expected no rockfall, got {np.count_nonzero(talus)} talus samples")
        check(np.any(rgba[2::4] > 0.5), f"{style}: expected settling deposits, max change {rgba[2::4].max()}")
        x, y = np.rint(points[:, :2] + 1024).astype(int).T
        z = np.full((2049, 2049), np.nan, dtype=np.float32)
        z[y, x] = points[:, 2]
        check(np.isfinite(z).all(), f"{style}: missing or nonfinite samples on the 1 m grid")
        height = ob.lg.height * 2048
        check(abs(np.ptp(z) - height) < 0.01, f"{style}: expected {height} m relief, got {np.ptp(z)}")
        z = z[:-1, :-1]
        slope = np.degrees(np.arctan(np.hypot(*np.gradient(z))))
        p99 = np.percentile(slope, 99)
        check(lo <= p99 <= hi, f"{style}: slope p99 {p99:.2f} outside {lo} to {hi} degrees")
        results.append(f"{style} {p99:.2f}")
        if style == "crescent":
            flat = 100 * np.mean(slope < 2)
            check(43 < flat < 47, f"Expected 43 to 47% open sand below 2 degrees, got {flat:.2f}%")
            ob.lg["final"] = False
            ob.lg.style = "linear"
            strength = lg.nodes.input_socket(lg.landscape_modifier(ob), "Erosion").value
            check(strength == 0 and not ob.get("lg_erosion_want"), f"Linear retained map weight {strength} or a pending key")
        elif style == "star":
            check(slope.max() < 45, f"Star still exceeds 45 degrees, max {slope.max():.2f}")
        else:
            # Annulus 20 to 36 m on the 200 m board, centered on the upper tenth of relief (Mike, LG-094).
            j, i = np.nonzero(z > z.min() + 0.9*np.ptp(z))
            row, col = np.ogrid[:2048, :2048]
            radius = np.hypot(row-j.mean(), col-i.mean()) * (200/2048)
            rim = np.percentile(slope[(radius >= 20) & (radius <= 36)], 99)
            check(32 <= rim <= 35, f"Cinder rim p99 {rim:.2f} outside 32 to 35 degrees")
            results.append(f"rim {rim:.2f}")
    return "slope p99 degrees " + ", ".join(results)


print("\n=== KitBash Landscape Generator tests ===")
for tid, name, ok, detail in RESULTS:
    print(f"{'PASS' if ok else 'FAIL'}  {tid:4} {name}: {detail}")
missing = ONLY - {r[0] for r in RESULTS}
if missing or not RESULTS:
    sys.exit(f"No matching tests in {SUITE} for {sorted(missing)}")
failed = [r for r in RESULTS if not r[2]]
print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
sys.exit(1 if failed else 0)
