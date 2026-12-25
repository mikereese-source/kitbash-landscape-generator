"""Erosion engine (R6, D53/D54): water carves, sediment settles, slopes soften, loose rock slumps.

Plain numpy, no Blender: the three.js version ports this file as-is (same steps, same settings
from types.json). Works in landscape-relative units (heights and spacing divided by the landscape's
size), so a 10 m and a 1 km landscape erode the same way and keep their big shapes (D3).

One call, erode(h, settings), returns the eroded heights. Steps per pass:
  1. flow routing: each cell drains to its steepest downhill neighbor (pits filled first)
  2. stream-power incision, solved implicitly so big steps stay stable (Braun & Willett 2013)
  3. sediment: carried downstream, dropped where the flow can't hold it (fans, valley fill)
  4. hillslope softening (diffusion)
  5. talus: rock steeper than its resting angle slides down
"""

import heapq
import math

import numpy as np

D8 = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
DIST = np.array([math.hypot(a, b) for a, b in D8])

DEFAULTS = {
    "passes": 30,        # rise + incision/sediment/softening rounds
    "incision": 3.0,     # how hard water cuts against the land rising (about 1-4; implicit, so stable)
    "m": 0.5,            # drainage-area exponent (concavity m/n, real rivers ~0.5)
    "deposit": 0.1,      # how readily carried sediment settles where slopes flatten
    "soften": 0.2,       # hillslope diffusion
    "soften_rounds": 4,  # diffusion steps per pass: more = wider valley spacing
    "talus_deg": 35.0,   # resting angle of loose rock (scree spreads down to it)
    "cliff_deg": 70.0,   # steepest bedrock stands (walls cut steeper fall back to it)
    "start": 1.0,        # share of the shape present before it starts rising and eroding
    "rise_blur": 0.03,   # the land rises by the shape blurred over this share of its width
    "uplift": 0.2,       # even rise against the fixed edges, as a share of the relief
    "edge_lift": False,
    "keep_detail": 1.0,  # how much of the shape's fine detail returns on slopes and ridges after smoothing
    "edge_blend": 0.03,  # the result fades back to the plain shape over this share of the width at the border
    "edge_fade": 0.0,    # the rise fades out over this share of the width at the border
    "exit_slope": 0.02,  # breached exits fall this much per cell (~1 deg) so trunks aren't flat
    "floor_slope": 0.0,  # filled basins slope toward their outlet (0: flat; above 0 the fill makes geometric ramps)
    "channel": 0.0005,   # share of the landscape that must drain through a cell before water cuts it;
                         # above it channels incise, below it hillslopes stay smooth and rounded
    "channel_vary": 0.0, # how much that share varies over patches about 140 and 600 m across at 2 km (0 = one threshold everywhere; Mesa 2.0, LG-093 c214)
    "final_slump": 20,   # talus rounds after the last pass
    "scree": 0.0,        # rockfall at the end: steep hard rock sheds up to this share of the width as loose debris (0 = none; LG-080)...
    "scree_deg": 34.0,   # ...which slides until the ground is under this angle: cones and aprons (real talus 32-38 deg, review S6)
    "scree_rounds": 96,  # ...over this many cell-to-cell steps (cells at 512)
    "scree_toe": 0,      # ...and its foot eases into the ground over this many cells at 512 (0 = it ends on a line; scales with Erosion Amount; Mesa 7, LG-093 c215)
    "protect": 4.0,      # channels this many times the cutting threshold shed hillslope debris (rills below fill in)
    "floor_width": 16,   # rounds of channel-floor widening at the end (cells)
    "finish_blur": 16,   # rounds of smoothing at the very end (rounds off one-cell stair steps; dams are cut after)
    "floor_carve": 2,    # channels are at least this many cells either side of their bed...
    "wall_gullies": 0.0,  # Badlands Wall only, after the last floor carve (LG-093)
    "bank_deg": 25.0,    # ...with banks no steeper than this
    "floor_from": 1e-5,  # share of the landscape draining through a channel before its floor widens
    "slump_every_pass": 4,  # talus rounds per pass, so incised trenches widen into V valleys
    "target_pits": "fill",  # the shape's own basins: fill (lakes) or breach (cut a flat exit; trunks came out flat)
    "pit_mode": "fill",  # pits that form while it grows: breach (cut an exit) or fill (flat lake)
    "sea_level": 0.0,    # share of the relief below which ground is sea (0 = no sea)
    "lean": 0.0,         # hilltops lean downwind by this share of the width at full height: one steep
                         # side, one long gentle side, like wind-built Palouse loess hills (0 = even)...
    "lean_axis": 1,      # ...along X (1) or Y (0)
    "apron": 0.0,        # talus aprons below hard caprock reach this share of the width out (0 = none)...
    "apron_rise": 0.5,   # ...and climb this share of the cliff height up its foot
    "min_cap": 0.0,      # caprock narrower than this share of the width breaks off into talus (thin fins; 0 = keep)...
    "fin_tol": 0.06,     # ...and spurs that narrow standing more than this share of the relief proud are cut down
    "pediment": 0.0,     # beyond the apron the floor still falls away from the caprock, this share of the cliff
                         # height over four apron reaches, so the floor drains to washes between the blocks
    "hardness": 0.4,     # how much rock hardness varies from place to place (0 = even); harder patches
                         # cut slower, so channels wander, branch and bunch instead of running in rows
    "meander": 0.6,      # fixed, smooth bias on which downhill neighbor water picks (0 = none, ~1 strong):
                         # rills curve and merge instead of following the grid in straight rows
    "jitter": 0.5,       # random nudge to water routing, so channels branch instead of running parallel
    "seed": 0,
    "scale": 1.0,        # this grid against the 512 grid the cell counts above are tuned on (LG-078: the same in meters at every Detail Level)
    "fill_every": 1000,  # full pit passes are slow; pits pass their water on every pass anyway
    "trough": 0.0,       # glacial troughs carved along the main valleys before the rockfall, rim this share of the relief (0 = none; LG-090)...
    "trough_area": 0.022,  # ...along cells draining over this share of the grid...
    "trough_width": 0.044,  # ...half as wide as this share of the width at a valley head, wider downstream...
    "trough_shoulder": 50.0,  # ...rising above the rim at this angle (deg)...
    "trough_round": 0.059,  # ...with the rim rounded over this share of the relief
}


def fill(z, slope=0.0):
    """Priority-flood: every cell drains to the edge. Filled ground rises by `slope` per cell away
    from the spill point (0 = a flat lake; a little = a valley floor sloping to its outlet)."""
    n, m = z.shape
    out = z.copy()
    done = np.zeros(z.shape, bool)
    done[0, :] = done[-1, :] = done[:, 0] = done[:, -1] = True
    edge = np.argwhere(done)
    heap = [(z[i, j], i, j) for i, j in edge]
    heapq.heapify(heap)
    eps = max(1e-7, slope)
    while heap:
        h, i, j = heapq.heappop(heap)
        for di, dj in D8:
            a, b = i + di, j + dj
            if 0 <= a < n and 0 <= b < m and not done[a, b]:
                done[a, b] = True
                v = z[a, b] if z[a, b] > h + eps else h + eps
                out[a, b] = v
                heapq.heappush(heap, (v, a, b))
    return out


def breach(z, slope=0.0):
    """Drain every pit by carving the cheapest way out, the way a river cuts through a basin's rim,
    instead of filling it into a flat lake. Priority-flood from the edges; a cell lower than the
    cell that reached it keeps its height, and the path back to the outlet is lowered to run downhill,
    falling `slope` per cell (0 = flat trench; a little = an exit channel with a real gradient)."""
    n, m = z.shape
    out = z.ravel().copy()
    parent = np.full(n * m, -1, dtype=np.int64)
    done = np.zeros(n * m, bool)
    heap = []
    for i in range(n):
        for j in range(m):
            if i in (0, n - 1) or j in (0, m - 1):
                k = i * m + j
                done[k] = True
                heap.append((out[k], k))
    heapq.heapify(heap)
    eps = max(1e-7, slope)
    while heap:
        h, k = heapq.heappop(heap)
        i, j = divmod(k, m)
        for di, dj in D8:
            a, b = i + di, j + dj
            if 0 <= a < n and 0 <= b < m:
                q = a * m + b
                if done[q]:
                    continue
                done[q] = True
                parent[q] = k
                if out[q] <= out[k]:  # q sits in a pit: carve the path out instead of filling q
                    c, p = q, k
                    while p >= 0 and out[p] >= out[c] - eps:
                        out[p] = out[c] - eps
                        c, p = p, parent[p]
                heapq.heappush(heap, (out[q], q))
    return out.reshape(n, m)


def routing(z, dx, rng=None, jitter=0.0, bias=None, outlet=None):
    """Steepest-descent receiver (flat index, -1 = drains off the edge) and the distance to it.
    jitter scales each downhill slope by a random factor before picking, so among near-equal
    neighbors the choice varies (branching, not parallel rills); it never turns uphill into downhill."""
    n, m = z.shape
    idx = np.arange(n * m).reshape(n, m)
    pad = np.pad(z, 1, mode="edge")
    pidx = np.pad(idx, 1, mode="constant", constant_values=-1)
    best = np.zeros(z.shape)
    rcv = np.full(z.shape, -1, dtype=np.int64)
    dist = np.full(z.shape, dx)
    for k, (di, dj) in enumerate(D8):
        s = (z - pad[1 + di:1 + di + n, 1 + dj:1 + dj + m]) / (dx * DIST[k])
        if jitter > 0:
            s = s * (1.0 + jitter * rng.random(s.shape))
        if bias is not None:
            s = s * bias[k]
        better = s > best
        best = np.where(better, s, best)
        rcv = np.where(better, pidx[1 + di:1 + di + n, 1 + dj:1 + dj + m], rcv)
        dist = np.where(better, dx * DIST[k], dist)
    # A pit (no lower neighbor) passes its water to its lowest neighbor instead of keeping it;
    # incision then raises it to that neighbor's height, so lakes fill and spill every pass
    # (water stranded in pits left trunk valleys uncut and the final fill flooded them flat).
    low = np.full(z.shape, np.inf)
    low_idx = np.full(z.shape, -1, dtype=np.int64)
    low_dist = np.full(z.shape, dx)
    for k, (di, dj) in enumerate(D8):
        nb = pad[1 + di:1 + di + n, 1 + dj:1 + dj + m]
        lower = nb < low
        low = np.where(lower, nb, low)
        low_idx = np.where(lower, pidx[1 + di:1 + di + n, 1 + dj:1 + dj + m], low_idx)
        low_dist = np.where(lower, dx * DIST[k], low_dist)
    pit = (rcv < 0) & (low_idx >= 0)
    rcv = np.where(pit, low_idx, rcv)
    dist = np.where(pit, low_dist, dist)
    rcv[0, :] = rcv[-1, :] = rcv[:, 0] = rcv[:, -1] = -1
    if outlet is not None:  # the sea: water reaching it leaves the landscape
        rcv[outlet] = -1
    return rcv.ravel(), dist.ravel()


def blur(a, k):
    """Three box blurs of radius k (about a Gaussian)."""
    for _ in range(3):
        c = np.pad(np.cumsum(np.cumsum(np.pad(a, k, mode="edge"), 0), 1), ((1, 0), (1, 0)))
        w = 2 * k + 1
        a = (c[w:, w:] - c[:-w, w:] - c[w:, :-w] + c[:-w, :-w]) / (w * w)
    return a


def hardness_field(shape, rng, amount, shares=(0.02, 0.06, 0.25)):
    """Erodibility multiplier, 1 on average: smooth random patches from ~2% to ~25% of the width (`shares`)."""
    if amount <= 0:
        return np.ones(shape)
    f = np.zeros(shape)
    for share in shares:
        g = blur(rng.standard_normal(shape), max(int(share * max(shape) / 2), 1))
        f += g / max(g.std(), 1e-12)
    return np.exp(amount * f / f.std())


def levels(rcv):
    """Cells grouped from ridge tops (no donors) down to outlets: every cell comes after all its donors."""
    n = rcv.size
    has = rcv >= 0
    donors = np.bincount(rcv[has], minlength=n)
    front = np.flatnonzero(donors == 0)
    out = []
    while front.size:
        out.append(front)
        r = rcv[front]
        r = r[r >= 0]
        if not r.size:
            break
        np.subtract.at(donors, r, 1)
        r = np.unique(r)
        front = r[donors[r] == 0]
    return out


def slump(z, talus, dx, rounds, cliff=None):
    """Talus: rock steeper than its resting angle slides to lower neighbors; nothing stands steeper
    than `cliff` (bedrock) above its lowest neighbor."""
    # Each round a cell sheds half its largest excess, split between its over-steep neighbors by how
    # much each is over (thermal erosion). A fixed 1/16 per neighbor took hundreds of rounds to bring
    # a cliff down to its resting angle, so slopes stayed 10-30 deg too steep (Pass 2).
    n, m = z.shape
    thr = [talus * dx * d for d in DIST]  # per direction, computed once (speed, Pass 4)
    ex = np.empty((8, n, m))
    for _ in range(rounds):
        p = np.pad(z, 1, mode="edge")
        for k, (di, dj) in enumerate(D8):
            np.subtract(z, p[1 + di:1 + di + n, 1 + dj:1 + dj + m], out=ex[k])
            ex[k] -= thr[k]
        np.maximum(ex, 0.0, out=ex)
        total = ex.sum(axis=0)
        share = 0.5 * ex.max(axis=0) / np.maximum(total, 1e-30)
        recv = np.zeros((n + 2, m + 2))  # what each cell receives; outward at the border is lost (gives 0 there)
        for k, (di, dj) in enumerate(D8):
            recv[1 + di:1 + di + n, 1 + dj:1 + dj + m] += ex[k] * share
        z = z - total * share + recv[1:-1, 1:-1]
    # Then cap at the bedrock angle: spreading alone moves debris one cell per many rounds, so walls
    # carved faster stood far too steep; past the cap it is carried off by the rivers below.
    for _ in range(rounds if cliff is not None else 0):
        p = np.pad(z, 1, mode="edge")
        z = np.minimum(z, np.min([p[1 + di:1 + di + n, 1 + dj:1 + dj + m] + cliff * dx * d
                                  for (di, dj), d in zip(D8, DIST)], axis=0))
    return z


def rockfall(z, shed, dx, rounds, rest, sink):
    """Rockfall (review S6, Musgrave et al. 1989): `shed` (a height per cell) comes off the rock as loose debris, which
    slides to lower neighbours while the ground is steeper than `rest` and settles where it is not: cones under gullies,
    aprons under walls. Debris reaching `sink` (rivers, the border) is carried off. Only loose debris moves, so bedrock
    keeps its shape. Returns the new heights and the debris left on each cell."""
    n, m = z.shape
    bed = z
    loose = shed.copy()
    thr = [rest * dx * d for d in DIST]
    pb = np.pad(bed, 1, mode="edge")
    # Debris on bedrock steeper than scree can lie slides on by up to half its largest drop, but never more than its total
    # excess, so a pile at rest stays put; elsewhere it builds its pile by slump()'s rule (half the largest excess). With
    # that rule alone chutes choked; moving the whole load stacked towers (Cliffs relief 102 -> 128 m), and half the drop
    # alone rippled the cones (LG-080 Log).
    chute = np.max([bed - pb[1 + di:1 + di + n, 1 + dj:1 + dj + m] - t for (di, dj), t in zip(D8, thr)], axis=0) > 0.0
    ex = np.empty((8, n, m))
    for i in range(rounds):
        s = bed + loose
        p = np.pad(s, 1, mode="edge")
        for k, (di, dj) in enumerate(D8):
            np.subtract(s, p[1 + di:1 + di + n, 1 + dj:1 + dj + m], out=ex[k])
            ex[k] -= thr[k]
        np.maximum(ex, 0.0, out=ex)
        total = ex.sum(axis=0)
        drop = np.max([ex[k] + thr[k] for k in range(8)], axis=0)  # max over neighbours of max(drop, threshold): at least the diagonal threshold
        fast = chute if i < rounds * 3 // 4 else False  # the last quarter settles by slump()'s rule: fast moves left hatching (LG-080 Log)
        move = np.minimum(loose, np.where(fast, np.minimum(0.5 * drop, total), 0.5 * ex.max(axis=0)))
        share = move / np.maximum(total, 1e-30)
        recv = np.zeros((n + 2, m + 2))
        for k, (di, dj) in enumerate(D8):
            recv[1 + di:1 + di + n, 1 + dj:1 + dj + m] += ex[k] * share
        loose = np.where(sink, 0.0, loose - move + recv[1:-1, 1:-1])
    return bed + loose, loose


def widen_floors(z, dx, rounds, low=1e-4):
    """Channels come out one cell wide; real valley floors are several. Smooth along the bigger
    channels, more where more water flows, so floors widen (and survive resampling)."""
    if rounds <= 0:
        return z
    n, m = z.shape
    rcv, dist = routing(z, dx)
    area = np.full(z.size, dx * dx)
    for lv in levels(rcv):
        r = rcv[lv]
        ok = r >= 0
        np.add.at(area, r[ok], area[lv][ok])
    a_rel = (area / (n * m * dx * dx)).reshape(n, m)
    w = np.clip(np.log10(np.maximum(a_rel, 1e-9) / low) / 2.0, 0.0, 1.0) * 0.24  # low -> 100x low of the landscape
    for _ in range(int(rounds)):
        p = np.pad(z, 1, mode="edge")
        # Lower only: banks come down to the floor, the bed never rises, so no channel gets blocked.
        z = np.minimum(z, z + w * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * z))
        # spread the weight one cell sideways each round, so the floor widens
        q = np.pad(w, 1, mode="edge")
        w = np.maximum(w, 0.8 * np.maximum.reduce([q[:-2, 1:-1], q[2:, 1:-1], q[1:-1, :-2], q[1:-1, 2:]]))
    return z


def wetness(z, channel):
    """0..1: 1 on channels and their floors a few cells either side, 0 on hillslopes."""
    n, m = z.shape
    dx = 1.0 / (max(n, m) - 1)
    rcv, _ = routing(z, dx)
    area = np.full(z.size, dx * dx)
    for lv in levels(rcv):
        r = rcv[lv]
        ok = r >= 0
        np.add.at(area, r[ok], area[lv][ok])
    wet = np.clip(np.log10(np.maximum(area / (n * m * dx * dx), 1e-12) / channel), 0.0, 1.0).reshape(n, m)
    return np.clip(blur(wet, 2) * 3.0, 0.0, 1.0)


def carve_floors(z, dx, rounds, bank_deg, low):
    """Lower the ground beside every channel to at most the channel plus a bank of `bank_deg`, out to
    `rounds` cells: channels come out several cells wide. One-cell channels broke into dams when the
    map was resampled to the mesh, and the trunks came out as flat lakes again (Pass 2)."""
    if rounds <= 0:
        return z
    n, m = z.shape
    rcv, _ = routing(z, dx)
    area = np.full(z.size, dx * dx)
    for lv in levels(rcv):
        r = rcv[lv]
        ok = r >= 0
        np.add.at(area, r[ok], area[lv][ok])
    chan = (area / (n * m * dx * dx)).reshape(n, m) > low
    f = np.where(chan, z, np.inf)
    rise = math.tan(math.radians(bank_deg)) * dx
    for _ in range(int(rounds)):  # all 8 neighbors at their true distance (4 left dashed, beaded lines)
        p = np.pad(f, 1, mode="constant", constant_values=np.inf)
        f = np.minimum(f, np.min([p[1 + di:1 + di + n, 1 + dj:1 + dj + m] + rise * d for (di, dj), d in zip(D8, DIST)], axis=0))
    return np.minimum(z, f)


def lean(z, share):
    """Shift each row downwind (+X) by `share` of the width times the height (0 at the lowest point, 1 at
    the highest): tops lean over, so downwind faces steepen and upwind slopes stretch out."""
    if share <= 0:
        return z
    n, m = z.shape
    hn = (z - z.min()) / max(float(np.ptp(z)), 1e-12)
    cols = np.arange(m, dtype=np.float64)
    src = cols[None, :] - share * m * hn
    return np.array([np.interp(src[r], cols, z[r]) for r in range(n)])


def _grow(m, r, shrink):
    """Binary erode (shrink) or dilate a mask by r cells, 8 neighbours per step."""
    n, k = m.shape
    for _ in range(int(r)):
        p = np.pad(m, 1, mode="edge")
        nb = [p[1 + di:1 + di + n, 1 + dj:1 + dj + k] for di, dj in D8]
        m = np.logical_and.reduce([m] + nb) if shrink else np.logical_or.reduce([m] + nb)
    return m


def _minmax(z, r, fn):
    n, k = z.shape
    for _ in range(int(r)):
        p = np.pad(z, 1, mode="edge")
        z = fn([z] + [p[1 + di:1 + di + n, 1 + dj:1 + dj + k] for di, dj in D8], axis=0)
    return z


def cut_fins(z, r, tol):
    """Lower ground that stands more than `tol` of the relief above a morphological opening of radius r:
    spurs and fins narrower than ~2r cells come down to rubble height (tol above their surroundings);
    anything wider, and every slope and valley, is untouched."""
    opened = _minmax(_minmax(z, r, np.min), r, np.max)
    cap = opened + tol * max(float(np.ptp(z)), 1e-12)
    return np.minimum(z, cap)


def break_thin_caps(z, hard, r):
    """Caprock narrower than 2r cells can't stand as a cliff: it breaks off and slumps (Mike: thin fins and
    strips along Mesa blocks). Those cells drop to the floor and lose their hardness, so the apron and erosion
    turn them into talus spurs; wide blocks are untouched (a morphological opening of the cap mask)."""
    cap = hard > 0.8
    thin = cap & ~_grow(_grow(cap, r, True), r, False)
    if not thin.any():
        return z, hard
    z = np.where(thin, float(z.min()) + 0.15 * (z - float(z.min())), z)  # a stub of rubble, not a hole
    return z, np.where(thin, 0.0, hard)


def apron(z, cap, reach, rise, pediment=0.0):
    """Concave talus aprons around caprock (`cap` True): ground within `reach` cells rises to `rise` of
    the caps' height at the cliff foot, falling to the floor at the edge of the reach, and a gentle
    `pediment` falls away over four reaches. Built from the distance to the nearest cap, so it hugs
    every block and has no creases (Mesa, Pass 6)."""
    if reach < 1 or not cap.any():
        return z
    n, m = z.shape
    base = float(z.min())
    top = float(np.percentile(z[cap], 90))
    d = np.where(cap, 0.0, np.inf)
    far = reach * (4 if pediment > 0 else 1)
    for _ in range(int(far)):  # chamfer distance, all 8 neighbors at their true distance
        p = np.pad(d, 1, mode="constant", constant_values=np.inf)
        d = np.minimum(d, np.min([p[1 + di:1 + di + n, 1 + dj:1 + dj + m] + dd for (di, dj), dd in zip(D8, DIST)], axis=0))
    t = np.clip(1.0 - d / reach, 0.0, 1.0)
    ped = pediment * np.clip(1.0 - d / far, 0.0, 1.0) ** 1.5
    return np.where(cap, z, np.maximum(z, base + (top - base) * rise * t ** 2) + (top - base) * ped)


def edge_lift(diff, edge):
    """A smooth field equal to `diff` on the edges and easing to nothing inside (Laplace relaxation
    on a coarse grid, then scaled up): a gentle tilt that leaves the valley network intact."""
    n, m = diff.shape
    k = 8
    cn, cm = (n - 1) // k + 1, (m - 1) // k + 1
    rows = np.linspace(0, n - 1, cn).round().astype(int)
    cols = np.linspace(0, m - 1, cm).round().astype(int)
    fixed = np.zeros((cn, cm), bool)
    fixed[0, :] = fixed[-1, :] = fixed[:, 0] = fixed[:, -1] = True
    val = np.where(fixed, diff[np.ix_(rows, cols)], 0.0)
    for _ in range(400):
        p = np.pad(val, 1, mode="edge")
        val = np.where(fixed, val, 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]))
    out = np.array([np.interp(np.arange(m), cols, r) for r in val])
    return np.array([np.interp(np.arange(n), rows, c) for c in out.T]).T


NP_OPS = {"ADD": np.add, "SUBTRACT": np.subtract, "MULTIPLY": np.multiply, "DIVIDE": np.divide, "POWER": np.power,
          "MINIMUM": np.minimum, "MAXIMUM": np.maximum}


def np_math(op, a, b):
    """The node tree's math(op, a, b) in numpy, so a formula written once runs in both (wall_shape)."""
    return NP_OPS[op](a, b)


def wall_shape(m, across, rim, span=0.35):
    """Glacial's trough wall (nodes.py recipe 9, Yosemite): flat floor under across 1, then a wall steepest at its foot that rounds
    over at the rim (1 - (1 - s)^2 over `span` of the half-width) to `rim`. Shared: m is nodes.py's node math, or np_math in trough() (LG-090).
    Glacial draws it over 0.2 (LG-093, Mike); Mountains' troughs keep 0.35."""
    ws = m('MINIMUM', m('MAXIMUM', m('DIVIDE', m('SUBTRACT', across, 1.0), span), 0.0), 1.0)
    return m('MULTIPLY', m('SUBTRACT', 1.0, m('POWER', m('SUBTRACT', 1.0, ws), 2.0)), rim)


def smoothstep(x, a, b):
    """0 below a, 1 above b, a smooth S between (as the node tree's smooth())."""
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def sweep(shape, vy, vx, cost):
    """The lowest cost(seed index, distance in cells) over seeds (vy, vx) at every cell, by jump flooding (Rong and Tan 2006): about
    12 x 8 shifted evaluations instead of every cell against every seed (27 s brute force in the LG-090 prototype).
    Returns (cost, seed index)."""
    n, m = shape
    yy, xx = np.mgrid[0:n, 0:m]
    idx = np.full(shape, -1, np.int64)
    idx[vy, vx] = np.arange(vy.size)
    best = np.full(shape, np.inf)
    best[vy, vx] = cost(np.arange(vy.size), np.zeros(vy.size))
    k, steps = 1, []
    while k < max(n, m):
        steps.insert(0, k)
        k *= 2
    for k in steps + [2, 1]:  # JFA+2: two extra short rounds mend the few cells the long jumps got wrong
        for dy in (-k, 0, k):
            for dx in (-k, 0, k):
                if (dy == 0 and dx == 0) or abs(dy) >= n or abs(dx) >= m:  # a jump past the edge of a non-square grid
                    continue
                cand = np.full(shape, -1, np.int64)
                cand[max(0, -dy):n - max(0, dy), max(0, -dx):m - max(0, dx)] = idx[max(0, dy):n - max(0, -dy), max(0, dx):m - max(0, -dx)]
                ok = cand >= 0
                c = np.full(shape, np.inf)
                s = cand[ok]
                c[ok] = cost(s, np.hypot(yy[ok] - vy[s], xx[ok] - vx[s]))
                better = c < best
                best = np.where(better, c, best)
                idx = np.where(better, cand, idx)
    assert (idx >= 0).all(), "jump flooding left cells without a seed"  # every cell is within the first jump of some seed's chain
    return best, idx


def trough(z, s, span):
    """Glacial troughs (LG-090, Mike: Glacial's cliffs on Mountains): Glacial's wall (wall_shape) swept along every cell draining
    over `trough_area`, the lowest profile winning, so the trough is continuous where valleys meet; round bowls at the valley heads
    are the cirque headwalls. Carved (never raised) into the eroded ground, glaciers overprinting a river-cut range, with the rim
    rounded by a smooth minimum (sharp, the spurs cut off at the rim stood as teeth: 38 against main's 34, LG-090 Log).
    Returns the ground and the wall band (0..1), which sheds as hard rock in the rockfall."""
    # Valleys from the ground blurred 8 cells and filled, so lines run down the middle of wide floors (the passes' own drainage
    # spreads over filled floors and missed the trunks: 900 cells against the prototype's thousands, LG-090 Log).
    n, m = z.shape
    dx = 1.0 / (max(n, m) - 1)
    zb = fill(blur(z, max(int(round(8 * float(s["scale"]))), 1)), 1e-3 * dx)
    rcv = routing(zb, dx)[0]
    area = np.ones(z.size)
    for lv in levels(rcv):
        r = rcv[lv]
        ok = r >= 0
        np.add.at(area, r[ok], area[lv][ok])
    a_rel = (area / z.size).reshape(n, m)
    valley = a_rel > s["trough_area"]
    if not valley.any():
        return z, np.zeros(z.shape)
    vy, vx = np.nonzero(valley)
    cell = 1.0 / (512.0 * float(s["scale"]) - 1.0)  # one cell in landscape widths (z's units), as the 512 grid the settings are tuned on
    w = s["trough_width"] / cell * np.minimum((a_rel[vy, vx] / s["trough_area"]) ** 0.3, 2.0)  # half-width in cells: wider downstream
    zf, rim = np.minimum(zb, z)[vy, vx], s["trough"] * span  # the blur lifts a V's bottom; the floor never sits above the ground
    up = math.tan(math.radians(s["trough_shoulder"])) * cell

    def profile(i, d):
        a = d / w[i]
        return (zf[i] + wall_shape(np_math, a, rim) + 0.04 * rim * np.minimum(a, 1.0) ** 2  # a slightly dished floor, as a U
                + np.maximum(a - 1.35, 0.0) * w[i] * up)  # the shoulder above the rim

    t, idx = sweep(z.shape, vy, vx, profile)
    t = blur(t, max(int(round(2 * float(s["scale"]))), 1))  # the valley lines step cell to cell: unblurred, their ripples stood as ribs on the walls (LG-090 Log)
    k = s["trough_round"] * span
    q = np.maximum(k - np.abs(z - t), 0.0) / max(k, 1e-12)
    out = np.minimum(z, t) - q * q * k * 0.25  # smooth minimum: the rim rounds over
    yy, xx = np.mgrid[0:z.shape[0], 0:z.shape[1]]
    across = np.hypot(yy - vy[idx], xx - vx[idx]) / w[idx]
    # recipe 9's hard_glacial wall band, where a wall was cut
    band = smoothstep(across, 0.98, 1.05) * (1.0 - smoothstep(across, 1.3, 1.5)) * smoothstep(z - out, 0.001 * span, 0.005 * span)
    return out, band


def badlands_wall(z, dx, scale, seed):
    """Extend gullies into the table and soften abrupt banks on the low plain (LG-093)."""
    # Preserve the approved drainage across tile edges on the full simulation grid (LG-093, c263).
    span = float(np.ptp(z))
    if span <= 1e-12:
        return z
    height = (z - z.min()) / span
    cells = lambda k: max(1, int(round(k * scale)))
    slope = np.hypot(*np.gradient(z, dx))
    gentle = blur((slope < 0.22).astype(float), cells(13))
    # Vary bank width without changing the erosion random sequence (LG-093).
    patches = hardness_field(z.shape, np.random.default_rng(seed + 93), 0.32, (0.04, 0.13))
    rise = dx * np.clip(0.39 * patches, 0.20, 0.65)
    # Limit depth gradually to avoid a ledge where the bed reaches uphill (LG-093).
    n, m = z.shape
    bed = z.copy()
    for _ in range(cells(20)):
        p = np.pad(bed, 1, mode="edge")
        for (di, dj), distance in zip(D8, DIST):
            np.minimum(bed, p[1 + di:1 + di + n, 1 + dj:1 + dj + m] + rise * distance, out=bed)
    cut = 0.13 * span * np.tanh((z - bed) / (0.13 * span))
    # Limit bank retreat to gentle surroundings to protect pinnacles (LG-093).
    plain = (1.0 - smoothstep(height, 0.46, 0.65)) * smoothstep(gentle, 0.27, 0.60)
    # Smooth the bed because blurring the cut preserves steep bank steps (LG-093, c264).
    shoulder = blur(bed, cells(1))
    retreat = np.maximum(z - shoulder, 0.0)
    bank = plain * np.minimum(1.34 * retreat, 0.19 * span)
    # Follow existing tributaries while protecting peaks and steep faces (LG-093).
    table = smoothstep(height, 0.48, 0.83) * (1.0 - smoothstep(height, 0.975, 1.0))
    table *= smoothstep(gentle, 0.20, 0.62)
    channels = blur(smoothstep(erosion_masks(z), 0.09, 0.41), cells(1))
    tributaries = np.clip(0.9 + 0.65 * (patches - 1.0), 0.5, 1.5) * channels
    gully = table * (blur(cut, cells(2)) + 0.105 * span * tributaries)
    # Clamp negative blur residue to prevent raising untouched flats (LG-093).
    return z - np.clip(bank + gully, 0.0, 0.21 * span)


def _sample(a, x, y):
    """Bilinear sampling with edge extension, in grid coordinates."""
    x, y = np.clip(x, 0, a.shape[1] - 1), np.clip(y, 0, a.shape[0] - 1)
    i, j = x.astype(int), y.astype(int)
    u, v = x - i, y - j
    right, down = np.minimum(i + 1, a.shape[1] - 1), np.minimum(j + 1, a.shape[0] - 1)
    return (a[j, i]*(1-u) + a[j, right]*u)*(1-v) + (a[down, i]*(1-u) + a[down, right]*u)*v


def _settle(z, dx, crescent=False):
    """Slide broad slopes first. Interpolate the displacement so fine crests survive."""
    angle = np.tan(np.deg2rad(31))
    ny, nx = z.shape
    for k, rounds in ((8, 35), (4, 24), (2, 18)):
        padded = np.pad(z, ((0, -ny % k), (0, -nx % k)), mode="edge")
        coarse = padded.reshape(padded.shape[0] // k, k, -1, k).mean((1, 3))
        shift = slump(coarse, angle, dx*k, rounds) - coarse
        x = (np.arange(nx) + 0.5) / k - 0.5
        y = (np.arange(ny) + 0.5) / k - 0.5
        z = z + _sample(shift, x, y[:, None])
    return slump(z, angle, dx, 17 if crescent else 10)


def _dunes(z, x, y, rng, noise, settings):
    """Work in wind coordinates. Limit each dune to a local patch as spacing shrinks."""
    scale = settings["spacing"]
    c, s = np.cos(settings["wind"]), np.sin(settings["wind"])
    u, v = scale*(x*c + y*s), scale*(y*c - x*s)
    ny, nx = z.shape
    cell = scale * 200 / (max(z.shape) - 1)

    def patch(cx, cy, radius):
        i = (nx-1)/2 + (cx*c - cy*s)/cell
        j = (ny-1)/2 + (cx*s + cy*c)/cell
        r = radius / cell
        return (slice(max(0, int(j-r)), max(0, int(j+r)+1)),
                slice(max(0, int(i-r)), max(0, int(i+r)+1)))

    h = np.zeros_like(z)
    extent = max(scale, 1)*100
    if settings["repose"] == "crescent":
        wind, sand = noise(32), noise(22)
        u += 1.25*noise(16) + 0.36*noise(6)
        v += 1.4*noise(21)
        # Short chains share a local bearing and break up where sand is scarce (Mike, LG-094).
        for i in range(round(85*(extent/100)**2)):
            # Keep the chain origins fixed as the artist turns the wind (Mike, LG-094).
            wx, wy = rng.uniform(-extent-5, extent+5, 2)
            cx, cy = wx*c+wy*s, wy*c-wx*s
            ix = int(np.clip(round((nx-1)/2 + (cx*c - cy*s)/cell), 0, nx-1))
            iy = int(np.clip(round((ny-1)/2 + (cx*s + cy*c)/cell), 0, ny-1))
            if sand[iy, ix] < -0.94:
                continue
            yaw = np.clip(wind[iy, ix]*0.21, -0.4, 0.4)
            size = rng.uniform(0.58, 1.15)
            for j in range(rng.choice([1, 2, 3, 4], p=[0.35, 0.28, 0.22, 0.15])):
                length = size*rng.uniform(0.65, 1.05)
                width = rng.uniform(7, 15)*length
                if j:
                    cy += width*rng.uniform(0.85, 1.6)
                    cx += yaw*width + rng.uniform(-8, 8)
                m = patch(cx, cy, 62)
                across = (v[m]-cy)/width
                along = (u[m]-cx-yaw*(v[m]-cy))/length
                across *= 1 + rng.uniform(-0.42, 0.42)*np.clip(across, -1, 1)
                rim = rng.uniform(3.5, 9)*across**2 + 1.1*np.sin(across*3+rng.uniform(0, 6.28))
                crest = np.maximum(0, 1-across**2)**rng.uniform(0.51, 1.2)
                crest *= np.clip(1+0.27*sand[m]+0.24*across, 0.28, 1.12)
                body = crest + np.minimum((along-rim)/rng.uniform(10, 17), (rim-along)/1.28)
                h[m] = np.maximum(h[m], length*body)
                if j:
                    yaw += 0.24*np.sin(i+j)
        ground = z*(0.055+0.945*smoothstep(blur(z, 5), 0.092, 0.35))
        ground *= 0.12+0.72*smoothstep(sand, -1, 1)
        return np.maximum(h, ground) + 0.16*np.minimum(h, ground) + 0.012*noise(9)

    # Star dunes have three or four curved arms and a shorter spur off each arm (Mike, LG-094).
    u += 2.4*noise(34) + 0.55*noise(10)
    v += 2.4*noise(34) + 0.55*noise(10)
    extra = int(np.ceil((extent-100)/50))
    for row in range(-2-extra, 3+extra):
        for col in range(-2-extra, 3+extra):
            cx = 10 + 54*col + rng.uniform(-17, 17)
            cy = 5 + 50*row + rng.uniform(-15, 15)
            height = rng.uniform(4, 9) if col or row else 10
            cx, cy = cx*c+cy*s, cy*c-cx*s
            m = patch(cx, cy, 92)
            r = np.hypot(u[m]-cx, v[m]-cy)
            theta = np.arctan2(v[m]-cy, u[m]-cx)
            arms = rng.integers(3, 5)
            phi = rng.uniform(0, 6.28)
            peak = height-r*0.55
            for j in range(arms):
                angle = theta-phi-j*2*np.pi/arms+rng.uniform(-0.36, 0.36)+rng.uniform(-0.016, 0.016)*r
                along, cross = r*np.cos(angle), r*np.sin(angle)
                slope = rng.uniform(0.13, 0.26)
                back = np.maximum(0, -along)
                peak = np.maximum(peak, height-abs(along)*slope-abs(cross)*0.51-back)
                spur = np.maximum(0, along-height*1.35)
                peak = np.maximum(peak, height-along*slope-abs(cross+spur*0.45)*0.52-spur*0.21-back)
            h[m] = np.maximum(h[m], peak)
    return h + 0.30*blur(z, 2) + 0.15*noise(9)


def _cinder_fill(z, slope):
    """Priority flood from the edge of ground already known to drain."""
    n, m = z.shape
    eps = max(1e-7, slope)
    width = m + 2
    offsets = [di*width + dj for di, dj in D8]
    a = np.pad(z, 1, constant_values=-np.inf).ravel()
    done = np.ones((n+2, m+2), dtype=bool)
    done[2:-2, 2:-2] = False
    done = done.ravel()
    edge = np.flatnonzero(done & np.isfinite(a))
    # Any uphill path from the edge with at least eps rise per step is already at its lowest possible height. Grow all such paths in parallel (Mike, LG-094).
    steps = np.array(offsets)
    # Bound the number of batches on winding channels. Any unfinished paths are handled by the same heap as the basins (Mike, LG-094).
    for _ in range(max(n, m)):
        if not edge.size:
            break
        neighbors = edge[:, None] + steps
        edge = neighbors[(~done[neighbors]) & (a[neighbors] >= a[edge, None] + eps)]
        done[edge] = True
        edge = np.unique(edge)
    # Only the unresolved basins and their immediate outlets need the heap (Mike, LG-094).
    remaining = np.flatnonzero(~done)
    border = np.zeros_like(done)
    for delta in offsets:
        border[remaining + delta] = True
    indices = np.flatnonzero(border & done)
    heap = list(zip(a[indices].tolist(), indices.tolist()))
    heapq.heapify(heap)
    # Flat Python containers keep NumPy scalar indexing out of the heap loop (Mike, LG-094).
    seen = bytearray(done)
    heights = a.tolist()
    while heap:
        h, i = heapq.heappop(heap)
        for delta in offsets:
            j = i + delta
            if not seen[j]:
                seen[j] = 1
                v = max(heights[j], h + eps)
                heights[j] = v
                heapq.heappush(heap, (v, j))
    return np.asarray(heights, dtype=z.dtype).reshape(n+2, m+2)[1:-1, 1:-1]


def _cinder(z, x, y, dx, rng, noise, settings):
    """Break the crater lip, then re-route runoff as the large gullies deepen."""
    summit = z > 0.9*z.max()
    u, v = x-x[summit].mean(), y-y[summit].mean()
    # Follow the node recipe's cone radius, including its short-side cap (Mike, LG-094).
    radius = min(84/settings["spacing"], 1.1*max(10, min(np.ptp(x), np.ptp(y))/2-9.2))
    r = np.hypot(u, v)*84/radius
    rim = 28 + 50.4*(settings["crater"]-0.5)
    theta = np.arctan2(v, u)
    angle = theta + rng.uniform(-2, 2)
    lip = np.exp(-((r-rim)/8)**2)
    breach = np.exp((np.cos(angle)-1)/0.21**2) + 0.48*np.exp((np.cos(angle-2.1)-1)/0.24**2)
    offset = (1.8*np.sin(3*angle)+1.3*np.cos(5*angle)+3.2*breach)*np.exp(-((r-rim+2)/17)**2)
    offset *= radius/84
    a = _sample(blur(z, 3), (x-x.min()+offset*np.cos(theta))/dx, (y-y.min()+offset*np.sin(theta))/dx)
    a += lip*(1.6*np.sin(angle)-3.2*breach+0.55*np.cos(7*angle))
    flank = smoothstep(r, rim-2, rim+12)*(1-smoothstep(r, 62, 87))
    a += 0.18*noise(4)*flank + 0.18*noise(11) + 0.42*noise(16)*flank
    if settings["gullies"] == 0:
        return a
    strength = 0.55 + 0.83*smoothstep(noise(21), -1, 1)
    for _ in range(3):
        guide = _cinder_fill(blur(a, 2), 0.0001)
        rcv = routing(guide, dx, rng, jitter=0.16)[0]
        area = np.ones(rcv.size)
        for group in levels(rcv):
            ix = group[rcv[group] >= 0]
            np.add.at(area, rcv[ix], area[ix])
        q = area.reshape(a.shape)
        main = blur(np.clip(np.log(np.maximum(q/150, 1))/3.5, 0, 1), 4)
        side = blur(np.clip(np.log(np.maximum(q/22, 1))/3, 0, 1), 1)
        a -= (main*6.8+side*0.33)*flank*strength*(2*settings['gullies'])
    toe = blur(main*smoothstep(r, 56, 71), 6)
    return a + toe*4.4*settings['gullies']*(1-smoothstep(r, 73, 91)) + 0.055*noise(2)*flank


def repose(h, settings):
    """Loose material in a 200-unit reference square, independent of scene units and mesh detail."""
    style = settings["repose"]
    target = settings["height"]*200
    if target <= 0 or np.ptp(h) <= 1e-12:
        return np.zeros_like(h), np.zeros_like(h), np.full_like(h, 0.5), np.zeros_like(h)
    rng = np.random.default_rng(94 + settings["seed"])
    ny, nx = h.shape
    grid = max(h.shape)-1
    dx = 200/grid
    y, x = np.indices(h.shape, dtype=float)
    x, y = (x-(nx-1)/2)*dx, (y-(ny-1)/2)*dx

    def noise(radius):
        # Crop a common random field to the tile aspect, extending the last cell to its endpoint (Mike, LG-094).
        field = blur(rng.standard_normal((grid, grid)), radius)
        field = (field-field.mean())/max(field.std(), 1e-12)
        i, j = (grid+1-nx)//2, (grid+1-ny)//2
        return np.pad(field, ((0, 1), (0, 1)), mode="edge")[j:j+ny, i:i+nx]

    reference = {"crescent": 1, "star": 9, "cinder": 26}[style]
    z = (h-h.min()) * (reference/np.ptp(h))
    if style == "cinder":
        surface = _cinder(z, x, y, dx, rng, noise, settings)
    else:
        surface = _dunes(z, x, y, rng, noise, settings)
    # Compensate once for summit loss. Height remains the artist's choice even above repose (Mike, LG-094).
    gain = target/max(np.ptp(surface), 1e-12)
    for attempt in range(2):
        before = surface*gain
        settled = _settle(before, dx, style == "crescent")
        ratio = target/max(np.ptp(settled), 1e-12)
        if abs(ratio-1) < 0.003 or target > reference*1.5:
            break
        gain *= ratio**1.2
    z = (settled-settled.min())*(ratio/200)
    if style == "crescent":
        # A slip face spans only a few cells. Precompensate for the node image's cubic B-spline (1, 4, 1)/6 at texel centers, with clamped edges (Mike, LG-094).
        source = z
        for _ in range(2):
            filtered = z
            for axis in (0, 1):
                a = np.swapaxes(filtered, axis, 0)
                p = np.pad(a, ((1, 1), (0, 0)), mode="edge")
                filtered = np.swapaxes((p[:-2]+4*a+p[2:])/6, axis, 0)
            z = z + (source-filtered)
    change = (settled-before)/200
    deposit = np.maximum(change, 0)
    # Settled sand and cinder are deposits. Reserve talus for rockfall (LG-080, T9).
    return (z, erosion_masks(z), change_mask(np.maximum(-change, 0), deposit, target/200),
            np.zeros_like(z))


def erode(h, settings=None, hard=None, masks=False):
    """h: 2D heights, landscape-relative (height / size). hard: optional 0..1 hard rock from the recipe
    (cliff bands, caprock, crests): cuts slower, rests steeper, isn't softened. Returns eroded heights."""
    s = dict(DEFAULTS)
    s.update(settings or {})
    # Basins in the shape get an exit cut through their rim before it rises (filling made dead-flat
    # floors channels couldn't reach): real ranges don't start with closed pits, and growing into
    # one would rebuild it every pass. Slumping then widens each cut into a valley.
    h = np.asarray(h, dtype=np.float64)
    h = lean(h, s["lean"]) if s["lean_axis"] == 1 else lean(h.T, s["lean"]).T  # first, so fine detail matches
    target = h
    n0 = max(target.shape)
    if s["min_cap"] > 0 and hard is not None:
        target, hard = break_thin_caps(target, np.asarray(hard, dtype=np.float64), max(int(round(s["min_cap"] * n0 / 2)), 1))
    if s["apron"] > 0 and hard is not None:
        target = apron(target, np.asarray(hard) > 0.8, s["apron"] * n0, s["apron_rise"], s["pediment"])
    target = (fill(target, s["floor_slope"] / (n0 - 1)) if s["target_pits"] == "fill"
              else breach(target, s["exit_slope"] / (n0 - 1)))
    # The shape is grown, not filled: it rises a little each pass while water cuts it, the way real
    # ranges form, so basins drain as they grow instead of becoming flat lakes.
    base = target.min()
    z = base + (target - base) * s["start"]
    # The land rises broadly (the shape, blurred over `rise_blur` of its width) and rivers cut the
    # valleys: rising by the detailed shape gave valley floors no uplift, so they came out dead flat.
    broad = blur(target, max(int(s["rise_blur"] * max(target.shape)), 1))
    rise = np.maximum(broad - base, 0.0) * (1.0 - s["start"]) / max(int(s["passes"]), 1)
    # Plus an even rise of `uplift` (share of the relief over the run) against the fixed edges:
    # this is what keeps channels sloping (steady state S ~ U / (K A^m)).
    rise = rise + s["uplift"] * max(float(np.ptp(target)), 1e-9) / max(int(s["passes"]), 1)
    # The edges are where rivers leave the landscape: held fixed (base level), so the inside rises
    # against them and channels get the slope they need. With the edges rising too, nothing ever
    # had a reason to cut and valleys came out dead flat.
    edge = np.zeros(target.shape, bool)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    rise[edge] = 0.0  # edges stay put: they're where rivers leave
    # Below `sea_level` (share of the relief) is sea: base level like the edges, so runoff ends at the
    # shore instead of cutting trenches across a wave-cut platform (Cliffs, Pass 2).
    sea = (target <= base + s["sea_level"] * np.ptp(target)) if s["sea_level"] > 0 else None
    if sea is not None:
        rise[sea] = 0.0
    # Fade the rise out over the outer `edge_fade` of the width, so the border doesn't step.
    yy, xx = np.mgrid[0:target.shape[0], 0:target.shape[1]]
    d_edge = np.minimum(np.minimum(yy, target.shape[0] - 1 - yy), np.minimum(xx, target.shape[1] - 1 - xx)) / float(n0)
    rise *= np.clip(d_edge / max(s["edge_fade"], 1e-6), 0.0, 1.0)
    n, m = z.shape
    dx = 1.0 / (max(n, m) - 1)
    cell = dx * dx
    rng = np.random.default_rng(int(s["seed"]))
    r = np.zeros(h.shape) if hard is None else np.clip(np.asarray(hard, dtype=np.float64), 0.0, 1.0)
    # Hard rock rests at the cliff angle and stands up to near vertical (Pass 3: erosion kept melting
    # caprock, cliff bands and crests into soft slopes).
    talus = np.tan(np.radians(s["talus_deg"] + (s["cliff_deg"] - s["talus_deg"]) * r))
    cliff = np.tan(np.radians(s["cliff_deg"] + (86.0 - s["cliff_deg"]) * r))
    soft_w = 1.0 - r
    # Cell counts read "at 512": blur rounds scale with the grid squared, one-cell-a-round steps with it (LG-078, S5).
    f = float(s["scale"])
    sq = lambda k: max(int(round(k * f * f)), 1) if k > 0 else 0
    ln = lambda k: max(int(round(k * f)), 1) if k > 0 else 0
    # Incision: knickpoints on the main channel move about k_inc of the landscape per pass, so the
    # result doesn't depend on grid size. F = k_inc * A^m / distance, solved implicitly.
    k_inc = s["incision"] * 0.06
    # Sediment settles where a channel's slope falls under this (landscape-relative) gradient.
    settle = s["deposit"] * 0.08
    soften = s["soften"] * 0.2  # diffusion number per pass (stable below 0.25)
    k_cell = (hardness_field(z.shape, np.random.default_rng(int(s["seed"]) + 7), s["hardness"]) * (1.0 - 0.9 * r)).ravel()
    # The channel threshold as a field, median `channel`: gullies start nearer the divide in some patches and farther in others (Mike, LG-093 c214)
    ch = s["channel"] * hardness_field(z.shape, np.random.default_rng(int(s["seed"]) + 13), s["channel_vary"], (0.06, 0.25))
    chf = ch.ravel()
    bias = None
    if s["meander"] > 0:  # one smooth random field per direction, the same every pass
        mrng = np.random.default_rng(int(s["seed"]) + 11)
        bias = [np.exp(s["meander"] * (g := blur(mrng.standard_normal(z.shape), 3)) / max(g.std(), 1e-12)) for _ in D8]
    # Mask fix B (review section 5): wear and deposit are what the engine cut and filled, added up over the passes.
    cut_acc, fill_acc = np.zeros(z.shape), np.zeros(z.shape)
    for step in range(int(s["passes"])):
        z = z + rise
        z_in = z
        if step % s["fill_every"] == 0 and (step > 0 or s["start"] < 1.0):  # the target is already filled
            z = fill(z) if s["pit_mode"] == "fill" else breach(z)
        # Route on slightly jittered heights: on even slopes the steepest neighbor is then a coin
        # toss among near-equals, so rills join into branching channels (single-direction routing
        # on a clean grid makes parallel straight stripes).
        rcv, dist = routing(z, dx, rng, s["jitter"], bias, sea)  # a pit left between fills drains nowhere this pass
        order = levels(rcv)
        flat = z.ravel().copy()
        area = np.full(flat.size, cell)
        for lv in order:  # drainage area, ridge tops first
            r = rcv[lv]
            ok = r >= 0
            np.add.at(area, r[ok], area[lv][ok])
        a_rel = area / (n * m * cell)
        a_m = a_rel ** s["m"] * np.clip((a_rel - chf) / chf, 0.0, 1.0)
        F = k_inc * k_cell * a_m / dist
        before = flat.copy()
        for lv in reversed(order):  # outlets first: each receiver already has its new height
            r = rcv[lv]
            ok = r >= 0
            cells = lv[ok]
            hr = flat[r[ok]]
            flat[cells] = np.maximum((flat[cells] + F[cells] * hr) / (1.0 + F[cells]), hr)
        # Sediment: what was cut travels downstream and settles where the channel flattens,
        # raising a cell at most until its slope to the next cell reaches `settle` (fans, fill).
        if settle > 0:
            load = np.maximum(before - flat, 0.0)
            for lv in order:
                r = rcv[lv]
                ok = r >= 0
                cells, rr = lv[ok], r[ok]
                room = np.maximum(flat[rr] + settle * dist[cells] - flat[cells], 0.0)
                drop = np.minimum(load[cells], room) * s["deposit"]
                flat[cells] += drop
                load[cells] -= drop
                np.add.at(load, rr, load[cells])
        cut = flat.reshape(n, m)
        z = slump(cut, talus, dx, ln(s["slump_every_pass"]), cliff)  # valley walls fall back to their resting angle
        if soften > 0:  # hillslope softening
            for _ in range(sq(s["soften_rounds"])):
                p = np.pad(z, 1, mode="edge")
                z = z + soften * soft_w * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * z)
        # Rivers carry away what slides and creeps into them: hillslope debris never raises a channel.
        # (Left in, it dammed every trunk into a chain of flat lakes: trunk slopes came out ~10x too
        # gentle, concavity 1.3 against 0.44 real; Pass 2.)
        chan = (a_rel > chf * s["protect"]).reshape(n, m)
        z = np.where(chan, np.minimum(z, cut), z)
        cut_acc += np.maximum(z_in - z, 0.0)
        fill_acc += np.maximum(z - z_in, 0.0)
    sea_z = z.copy()  # the sea floor as the passes left it (the finishing steps below don't know the sea)
    if s["edge_lift"]:
        z = z + edge_lift(target - z, edge)  # bring the edges back up to the shape, smoothly
    # Open any last pits, then widen channel floors (breach cuts 1-cell trenches), then only fill
    # what's left: a final breach would re-cut trenches that any resampling breaks into deep pits.
    if s["pit_mode"] == "breach":  # (a fill here was redundant: the last step fills anyway; speed, Pass 4)
        z = breach(z)
    z = widen_floors(z, dx, ln(s["floor_width"]), s["floor_from"])
    # The landscape is stretched back to its Height afterwards (D3), which steepens whatever the
    # slumping laid back. Stretch, then slump, until the relief holds, so slopes still sit at their
    # resting angle at the final relief.
    lo, span = float(target.min()), max(float(np.ptp(target)), 1e-12)
    for _ in range(6):
        z = lo + (z - z.min()) / max(float(np.ptp(z)), 1e-12) * span
        before = z
        z = slump(z, talus, dx, ln(s["final_slump"]), cliff)
        z = np.where(chan, np.minimum(z, before), z)
        cut_acc += np.maximum(before - z, 0.0)
        fill_acc += np.maximum(z - before, 0.0)
        if np.ptp(z) > 0.98 * span:
            break
    z = carve_floors(z, dx, ln(s["floor_carve"]), s["bank_deg"], ch)
    # Round off the grid: D8 channels, the cliff cap and the carve leave one-cell stair steps that
    # showed as staircase edges and moire on the mesh (Pass 2). Floors are wide enough now not to dam.
    gy, gx = np.gradient(z, dx)
    finish_w = soft_w * (np.hypot(gx, gy) <= talus)  # walls steeper than scree keep their edge (LG-078)
    def smooth_rounds(z, k, w=soft_w):
        for _ in range(sq(k)):
            p = np.pad(z, 1, mode="edge")
            z = z + 0.2 * w * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * z)
        return z
    z = smooth_rounds(z, s["finish_blur"], finish_w)
    band, carved = None, 0.0
    if s["trough"] > 0:  # after the smoothing, so the walls keep their edge; before the rockfall, so talus lands at their feet (LG-090)
        z_pre = z
        z, band = trough(z, s, span)
        carved = np.clip((z_pre - z) / (0.005 * span), 0.0, 1.0)
    landed = np.zeros(z.shape)
    if s["scree"] > 0:
        # Rockfall (S6): rock steeper than 45 deg sheds, more the harder and steeper it is (the hard map where the type has
        # one, else every steep cell), after the smoothing so the talus is never blurred, and before the breach below, which
        # cuts exits through the dams it builds (the ponds behind them filled flat). The debris goes on top: the walls'
        # retreat already happened in slump(), and lowering them again roughened every rim (LG-080 Log).
        gy, gx = np.gradient(z, dx)
        steep = np.clip((np.degrees(np.arctan(np.hypot(gx, gy))) - 45.0) / 20.0, 0.0, 1.0)
        shed = s["scree"] * steep * (1.0 - soft_w if soft_w.min() < 1.0 else 1.0)
        if band is not None:  # the trough walls shed as hard rock (LG-090, Mike)
            shed = np.maximum(shed, s["scree"] * steep * band)
        # Rivers carry it off, as in the passes: with only the trunks as sinks it filled valleys 80 m deep and stood up as teeth;
        # rills under 0.1% of the landscape do not, or they cut Mesa's cones into strips (LG-080 Log).
        sink = chan & (a_rel > 1e-3).reshape(n, m)  # a_rel and chan from the last pass; _erosion_settings keeps passes >= 1
        sink[0, :] = sink[-1, :] = sink[:, 0] = sink[:, -1] = True
        z, loose = rockfall(z, shed, dx, ln(s["scree_rounds"]), math.tan(math.radians(s["scree_deg"])), sink)
        landed = np.maximum(loose - shed, 0.0)  # shed and received totals, net per cell
        if s["scree_toe"] > 0:  # a straight scree slope met the floor on a line: a ring round every mesa once gullies stopped cutting it (Mike, LG-093 c215)
            k = ln(s["scree_toe"])
            edge = blur((landed > 0).astype(float), k)
            foot = blur((np.hypot(*np.gradient(z, dx)) >= 1.0).astype(float), k) < 0.01  # no wall within reach: its height would smear onto the ground
            z = z + 4.0 * edge * (1.0 - edge) * foot * (blur(z, k) - z)
        # The walls it came off count as wear; the talus keeps its own mask: in the fill it set deposit's scale and left
        # deposit over 0.5 on 1.2% of Mountains (LG-080 Log).
        cut_acc += np.maximum(shed - loose, 0.0)
    if s["finish_blur"] > 3:
        # Heavy smoothing dams channels into chains of flat pools: cut each dam back to a downhill
        # exit, widen the cut, and smooth lightly once more.
        z = breach(z, s["exit_slope"] / (max(n, m) - 1))
        z = carve_floors(z, dx, ln(s["floor_carve"]), s["bank_deg"], ch)
        z = smooth_rounds(z, 4, soft_w * (1.0 - talus_mask(landed)))  # not the talus (review S6)
    if sea is not None:
        z = np.where(sea, np.maximum(z, sea_z), z)
        z = smooth_rounds(z, 2, soft_w * (1.0 - talus_mask(landed)))  # soften the step along the shore, not the talus
    # Give back the shape's own fine detail (finer than ~3 cells) on slopes and ridges, never in channels
    # or on valley floors: the smoothing above washed every texture away (Mike, Pass 3).
    if s["keep_detail"] > 0:
        fine = np.asarray(h, dtype=np.float64) - blur(np.asarray(h, dtype=np.float64), ln(1))  # 3 cells at 512 (LG-078)
        # At a sheer step (caprock rim, cliff top) height minus its blur is a large spike on the top cells, an
        # unsharp-mask halo that stood up as a serrated lip along every Mesa rim (Mike, Pass 8). Clip it to a
        # few times the typical texture: rough ground keeps its detail, step edges lose the halo.
        lim = 4.0 * float(np.median(np.abs(fine))) + 1e-12
        fine = np.clip(fine, -lim, lim)
        # Not on talus either: scree is smooth at 10 m (review section 4).
        # Not on the trough walls either: the uncut ground's grain came back as notches along every rim (LG-090 Log).
        z = z + fine * (1.0 - wetness(z, chf)) * (1.0 - talus_mask(landed)) * (1.0 - carved) * s["keep_detail"]
    # Fade back to the plain shape over the outer `edge_blend` of the width: the fixed edges left
    # notches and drips along every border (the "edge frame", Pass 1-3).
    w = np.clip(1.0 - d_edge / max(s["edge_blend"], 1e-6), 0.0, 1.0) if s["edge_blend"] > 0 else 0.0
    z = z * (1.0 - w) + target * w
    if s["min_cap"] > 0:  # knife-edge spurs left between alcoves cut into hard cliffs break off too (Mike)
        z = cut_fins(z, max(int(round(s["min_cap"] * max(n, m) / 2)), 1), s["fin_tol"])
    if s["wall_gullies"] > 0:
        shaped = badlands_wall(z, dx, f, s["seed"])
        removed = s["wall_gullies"] * (z - shaped)
        z -= removed
        cut_acc += removed
    z = fill(z)
    return (z, (erosion_masks(z), cut_acc, fill_acc, landed)) if masks else z


def erosion_masks(after):
    """Flow, 0..1, for materials and scatter (M3): how much water drains through each cell (log of drainage
    area, 1 on the trunks)."""
    n, m = after.shape
    dx = 1.0 / (max(n, m) - 1)
    rcv, _ = routing(after, dx)
    area = np.full(after.size, dx * dx)
    for lv in levels(rcv):
        r = rcv[lv]
        ok = r >= 0
        np.add.at(area, r[ok], area[lv][ok])
    a_rel = (area / (n * m * dx * dx)).reshape(n, m)
    flow = np.clip(np.log10(np.maximum(a_rel, 1e-12) * n * m) / np.log10(n * m), 0.0, 1.0)  # one cell 0, all 1
    return flow


def change_mask(cut, filled, relief):
    """0.5 untouched, toward 0 where erosion cut (wear), toward 1 where it filled (deposit): the cut and fill added up
    over the passes (fix B, review section 5), each at 1 for its strongest 3%; the stronger of the two takes the cell
    (net of each other, cells cut and filled on alternate passes read as neither; LG-080 Log)."""
    k = lambda a: max(float(np.percentile(a, 97)), 0.002 * relief, 1e-12)  # floor: no noise blown up to full range
    wear, dep = np.clip(cut / k(cut), 0.0, 1.0), np.clip(filled / k(filled), 0.0, 1.0)
    return np.where(dep >= wear, 0.5 + 0.5 * dep, 0.5 - 0.5 * wear)


def talus_mask(loose):
    """0..1 debris left by the rockfall: 1 from a meter-scale cover at 2 km (1/2000 of the width) up, fading to 0 at the toe."""
    return np.clip(loose / 5e-4, 0.0, 1.0)


if __name__ == "__main__":  # self-check: a noisy ramp erodes, stays finite, loses its pits
    rng = np.random.default_rng(1)
    y, x = np.mgrid[0:128, 0:128] / 127.0
    h = 0.2 * (1 - y) + 0.03 * rng.standard_normal((128, 128))
    out = erode(h)
    assert np.isfinite(out).all(), "erosion produced NaN"
    assert (fill(out) - out).max() < 1e-5, "pits left"
    assert np.abs(out - h).max() > 1e-3, "nothing eroded"
    ridged = 0.2 * (1 - y) + 0.02 * np.sin(x * 20) + 0.003 * rng.standard_normal((128, 128))
    base = fill(ridged)
    soft, stiff = erode(ridged), erode(ridged, hard=np.ones_like(ridged))
    assert np.abs(stiff - base).mean() < 0.5 * np.abs(soft - base).mean(), "hard rock eroded as much as soft"
    flat = np.zeros((64, 64))
    flat[28:36, 28:36] = 1.0
    ap = apron(flat, flat > 0.5, 10, 0.5)
    assert abs(ap[32, 27] - 0.5 * 0.9 ** 2) < 1e-6 and ap[32, 10] == 0.0 and ap[32, 32] == 1.0, "apron shape wrong"
    bump = np.exp(-((np.arange(64) - 32.0) / 6.0) ** 2)[None, :].repeat(4, 0)
    lb = lean(bump, 0.05)[0]
    up, down = np.diff(lb)[:int(np.argmax(lb))], np.diff(lb)[int(np.argmax(lb)):]
    assert -down.min() > 1.3 * up.max(), "lean didn't steepen the downwind side"
    step = np.zeros((64, 64))
    step[:, 32:] = 1.0
    step += 0.002 * np.random.default_rng(2).standard_normal(step.shape)
    out_step = erode(step, {"passes": 2, "keep_detail": 1.0, "edge_blend": 0.0})
    assert out_step[:, 34:].max() < 1.0 + 0.05, "rim halo: detail stood up along the step edge"
    z2, (fl, cut_t, fill_t, loose_t) = erode(h, masks=True)
    ch = change_mask(cut_t, fill_t, float(np.ptp(z2)))
    assert fl.shape == h.shape and 0.0 <= fl.min() and fl.max() <= 1.0 and 0.0 <= ch.min() and ch.max() <= 1.0, "masks out of range"
    assert fl[-2, :].mean() > fl[1, :].mean(), "flow should gather downhill"
    assert ((ch < 0.01) | (ch > 0.99)).mean() < 0.6, "change mask saturated (LG-075)"
    cap_t = np.zeros((64, 64))
    cap_t[10:40, 10:40] = 1.0  # a wide block
    cap_t[45:47, 5:60] = 1.0   # a 2-cell fin
    zt, ht = break_thin_caps(cap_t.copy(), cap_t.copy(), 3)
    assert zt[25, 25] == 1.0 and zt[46, 30] < 0.2 and ht[46, 30] == 0.0, "thin caprock should break, wide stay"
    sy, sx = np.array([5, 40, 70, 71, 72]), np.array([9, 33, 60, 61, 62])  # jump flooding against brute force
    wt = np.array([3.0, 8.0, 5.0, 5.0, 5.0])
    cf = lambda i, dd: 0.01 * i + wall_shape(np_math, dd / wt[i], 1.0) + np.maximum(dd / wt[i] - 1.35, 0.0)
    jf, _i = sweep((80, 90), sy, sx, cf)
    gy, gx = np.mgrid[0:80, 0:90]
    bf = np.min([cf(np.full(gy.shape, i), np.hypot(gy - sy[i], gx - sx[i])) for i in range(sy.size)], axis=0)
    assert np.abs(jf - bf).max() < 1e-9, "sweep missed the lowest profile"
    rs = np.random.default_rng(5)  # a realistic coarse case: 20 seeds along a wandering line, varied widths and floor heights
    sy = np.clip(np.round(32 + 12 * np.sin(np.arange(20) / 3.0)).astype(int), 0, 63)
    sx = np.round(np.linspace(3, 60, 20)).astype(int)
    wt, fz = rs.uniform(2.0, 9.0, 20), rs.uniform(0.0, 0.3, 20)
    cf = lambda i, dd: fz[i] + wall_shape(np_math, dd / wt[i], 1.0) + 0.04 * np.minimum(dd / wt[i], 1.0) ** 2 + np.maximum(dd / wt[i] - 1.35, 0.0) * wt[i] * 0.05
    jf, _i = sweep((64, 64), sy, sx, cf)
    gy, gx = np.mgrid[0:64, 0:64]
    bf = np.min([cf(np.full(gy.shape, i), np.hypot(gy - sy[i], gx - sx[i])) for i in range(sy.size)], axis=0)
    assert np.abs(jf - bf).max() < 1e-9, "sweep missed the lowest profile on the 64 x 64 case (exact when added, LG-090 review)"
    assert abs(wall_shape(np_math, 1.175, 2.0) - 1.5) < 1e-12 and wall_shape(np_math, 0.5, 2.0) == 0.0, "wall profile changed"
    rv = 1.0 * (np.abs(x - 0.5) * 2) + 0.2 * (1 - y)  # a steep V valley
    tz, tb = trough(rv, dict(DEFAULTS, trough=0.37, scale=0.25), 0.5)
    assert (tz <= rv + 1e-12).all() and tz[64, 67] < rv[64, 67] - 0.01 and tb.max() > 0.5, "trough should carve a U with a wall band"
    ridge = np.zeros((64, 64))
    ridge[:, 20:44] = 1.0       # a wide plateau
    ridge[30:32, 0:20] = 1.0    # a 2-cell fin off its side
    cf = cut_fins(ridge, 3, 0.06)
    assert cf[10, 30] == 1.0 and cf[31, 5] <= 0.07, "fins should drop, the plateau stay"
    wall = np.zeros((96, 96))
    wall[:, 48:] = 0.3  # a sheer wall with a 52 deg chute cut into its face
    wall[44:52, 48:70] = np.linspace(0.0, 0.3, 22)
    zt, lt = rockfall(wall, 0.004 * (wall > 0.0), 1.0 / 95, 60, math.tan(math.radians(34.0)), np.zeros(wall.shape, bool))
    gy_t, gx_t = np.gradient(zt[:, :47], 1.0 / 95)
    assert 0.95 < lt.sum() / (0.004 * (wall > 0.0).sum()) <= 1.0 + 1e-9, "rockfall lost or made debris (only the border may take some)"
    assert np.degrees(np.arctan(np.hypot(gx_t, gy_t)[2:-2, 2:-1])).max() < 36.0, "talus steeper than its angle"
    assert lt[44:52, 56:69].max() < 1e-6, "debris stuck in the chute (its foot may fill)"
    assert lt[44:52, :48].sum() > 5.0 * lt[16:24, :48].sum(), "no cone under the chute"
    print("erosion self-check OK")
