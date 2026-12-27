"""The sculpture: every dimension (mm) and how the forms combine.

Axes: x is forward (the way the cat faces), y is the cat's left, z is up.
"""

from dataclasses import dataclass

import numpy as np

from feeder.sdf import Field, smin, spline, unit

# --- Torso: a leaning ovoid ---
LEAN = np.radians(68)
AXIS = np.array([np.cos(LEAN), 0, np.sin(LEAN)])  # hips to chest
BELLY = np.array([np.sin(LEAN), 0, -np.cos(LEAN)])
SIDE = np.array([0.0, 1.0, 0.0])
TORSO = np.array([0.0, 0.0, 196.0])

# --- Feed space: a hollow through the torso, with a bowl sunk below its lip ---
HOLLOW = TORSO + 10 * AXIS
HOLLOW_X, HOLLOW_Z = HOLLOW[0], HOLLOW[2]
HOLLOW_RADII = (48, 38)  # along AXIS, along BELLY
LIP_Z = HOLLOW_Z - 47  # lowest point of the tilted hollow
BOWL_RADII = (36, 41, 28)
DRAIN_R = 2.25
DRAINS = [(HOLLOW_X + dx, 0.0) for dx in (-11, 0, 11)]

# --- Perch: one level oval ring passing through the body ---
PERCH_Y, PERCH_R = 101.0, 5.5
PERCH_Z = LIP_Z - 4

HEAD = (58.0, 0.0, 303.0)
CAT_TOP = 360.0

# --- Eyelet ---
TOP = 500.0
EYELET_HOLE_R, EYELET_R = 4.5, 4.5

GROOVE = 1.9  # stripe depth


@dataclass
class Bird:
    """A sparrow: where it is, where it is going and how its wings are held."""

    centre: np.ndarray
    heading: np.ndarray
    lift: float  # wing angle above horizontal, degrees
    bank: float = 0.0  # roll, degrees


def birds():
    """Returns the three sparrows. The last is the highest and carries the eyelet."""
    return [
        Bird(np.array([-88.0, -44, 408]), np.array([-0.75, -0.6, 0.3]), 35, 12),
        Bird(np.array([34.0, 46, 424]), np.array([0.65, 0.7, 0.35]), 30, -10),
        Bird(np.array([LEAD_X, LEAD_Y, 462]), np.array([0.85, -0.35, 0.35]), 14, 0),
    ]


LEAD_X, LEAD_Y = -3.0, 1.0


def eyelet_centre():
    """Returns the centre of the string hole."""
    return (LEAD_X, LEAD_Y, TOP - EYELET_HOLE_R - 2 * EYELET_R)


TAIL = spline(
    [
        (-34, 0, 128, 19), (-80, 4, 146, 16), (-103, 12, 205, 14.5), (-103, 14, 285, 13.5),
        (-88, 8, 360, 13), (-56, 2, 418, 12), (LEAD_X, LEAD_Y, 455, 10),
    ],
    90,
)


def smoothstep(x, lo, hi):
    """Eases from 0 to 1 as `x` goes from `lo` to `hi`."""
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def ringed(pts, period, start, end, on):
    """Resamples a tube finely and carves tabby rings into its radius.

    Args:
        pts: Rows of (x, y, z, radius).
        period: Ring spacing in mm.
        start: Distance along the tube where rings begin.
        end: Distance along the tube where rings stop.
        on: Whether to carve at all.
    """
    p = np.asarray(pts, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))]
    if not on:
        return p
    t = np.linspace(0, s[-1], int(s[-1] / 1.2))
    out = np.c_[[np.interp(t, s, p[:, i]) for i in range(4)]].T
    band = smoothstep(np.cos(2 * np.pi * (t - start) / period), 0.0, 0.8)
    out[:, 3] -= GROOVE * band * (t > start - period / 4) * (t < end)
    return out


def _cat(new, on):
    """Builds the cat (without tail) as a field. `on` enables the carved stripes."""
    f = new()
    frame = [AXIS, SIDE, BELLY]
    f.ellipsoid(TORSO, (105, 61, 62), frame)
    f.ellipsoid(TORSO + 60 * AXIS + 2 * BELLY, (48, 54, 50), frame, k=20)
    f.ellipsoid(TORSO - 58 * AXIS - 4 * BELLY, (46, 54, 52), frame, k=20)
    if on:
        _stripe_torso(f)

    head = np.array(HEAD)
    gaze = unit([0.80, 0, 0.60])
    crown = np.array([-gaze[2], 0, gaze[0]])
    f.tube([(*(TORSO + 82 * AXIS), 38), (*(head - 6 * gaze), 27)], k=16)

    # Hind legs: thigh, shank and foot trail behind the leap, one stretched further.
    for y, dx, dz in ((1, 0, 0), (-1, -24, 14)):
        leg = spline(
            [
                (-22, 30 * y, 144, 32), (-10 + dx * 0.3, 41 * y, 92, 22),
                (-40 + dx, 41 * y, 50 + dz, 13), (-54 + dx, 40 * y, 24 + dz, 10.5), (-60 + dx, 40 * y, 10 + dz, 11),
            ],
            40,
        )
        f.tube(ringed(leg, 18, 30, 112, on), k=12)

    # Forelegs reach for the birds, one paw higher.
    for y, tip in ((1, (100, 44, 344)), (-1, (109, -50, 318))):
        arm = spline([(24, 34 * y, 258, 27), (68, 50 * y, 270, 18), (*tip, 11)], 40)
        f.tube(ringed(arm, 17, 36, 90, on), k=12)
        reach = unit(arm[-1, :3] - arm[-6, :3])
        flat = unit(np.cross(reach, SIDE))
        across = np.cross(flat, reach)
        paw = np.array(tip) + 3 * reach
        f.ellipsoid(paw, (12, 13.5, 10.5), [reach, across, flat], k=5)
        for side in (-4.5, 4.5):  # gaps between the toes
            a = np.linspace(-0.4, 1.2, 14)
            rim = paw + side * across + np.outer(12.5 * np.cos(a), reach) + np.outer(-10.5 * np.sin(a), flat)
            rim2 = paw + side * across + np.outer(12.5 * np.cos(a), reach) + np.outer(10.5 * np.sin(a), flat)
            for r in (rim, rim2):
                f.tube(np.c_[r, np.full(14, 1.7)], cut=True)

    h = new()
    h.ellipsoid(head, (33, 32, 30), [gaze, SIDE, crown])
    h.ellipsoid(head + 25 * gaze - 9 * crown, (15, 17, 12), [gaze, SIDE, crown], k=10)
    for y in (1, -1):
        base = head - 3 * gaze + 18 * crown + 17 * y * SIDE
        tip = base + 27 * crown + 6 * y * SIDE - 3 * gaze
        h.tube([(*base, 13), (*tip, 3)], k=5)
        h.tube([(*(base + 11 * gaze + 8 * crown), 7), (*(tip + 5 * gaze - 5 * crown), 2)], k=2, cut=True)
    if on:
        _face(h, head, gaze, crown)
    f.union(h, 8)
    return f


def _stripe_torso(f):
    """Carves tapering bands from the spine towards the belly, plus a line along the spine."""
    x, y, z = np.meshgrid(*[a.astype(np.float32) for a in f.axes], indexing="ij", sparse=True)
    rx, rz = x - TORSO[0], z - TORSO[2]
    s = rx * AXIS[0] + rz * AXIS[2]
    b = rx * BELLY[0] + rz * BELLY[2]
    around = np.arctan2(np.abs(y), -b) / np.pi  # 0 at the spine, 1 at the belly
    wave = np.cos(2 * np.pi * (s + 15 * np.sin(np.pi * around * 1.3) + 3 * np.sin(around * 17)) / 25)
    edge = 0.05 + 1.05 * around
    bands = smoothstep(wave, edge, edge + 0.3) * smoothstep(around, 0.05, 0.10)
    spine = 1 - smoothstep(np.abs(y), 2.0, 4.0) + 0 * around
    # Leave the rim of the feed hollow smooth.
    away = np.sqrt(((s - 10) / HOLLOW_RADII[0]) ** 2 + (b / HOLLOW_RADII[1]) ** 2)
    bands = bands * smoothstep(away, 1.14, 1.24)
    mask = np.maximum(bands, spine * (b < 0)) * smoothstep(s, -98, -88) * (1 - smoothstep(s, 74, 84))
    f.d += (GROOVE * mask).astype(np.float32)


def _face(h, head, gaze, crown):
    """Incises the forehead M, closed eyes, nose and cheek stripes."""
    from scipy.ndimage import map_coordinates

    def line(angles, r=1.9):
        # Casts rays from inside the head at (side, up) degrees and cuts where they surface.
        pts = []
        t = np.arange(15, 60, 0.1)
        for side, up in np.radians(angles):
            ray = np.cos(up) * (np.cos(side) * gaze + np.sin(side) * SIDE) + np.sin(up) * crown
            p = head + t[:, None] * ray
            d = map_coordinates(h.d, ((p - h.lo) / h.h).T, order=1)
            pts.append((*p[np.nonzero(d < 0)[0][-1]], r))
        return np.array(pts)

    def path(uvs, n=16):
        u = np.asarray(uvs, float)
        t = np.linspace(0, len(u) - 1, n)
        return np.c_[np.interp(t, range(len(u)), u[:, 0]), np.interp(t, range(len(u)), u[:, 1])]

    strokes = [line(path([(-27, 27), (-17, 58), (0, 36), (17, 58), (27, 27)], 48))]
    for y in (1, -1):
        a = np.linspace(0.1, np.pi - 0.1, 16)
        strokes.append(line(np.c_[y * 31 + 13 * np.cos(a), 14 - 9 * np.sin(a)], 1.8))
        strokes.append(line(path([(y * 58, 4), (y * 88, 14)]), 1.8))
        strokes.append(line(path([(y * 54, -10), (y * 84, -6)]), 1.8))
    strokes.append(line(path([(-7, -5), (0, -11), (7, -5)]), 1.8))
    strokes.append(line(path([(0, -11), (0, -22)]), 1.6))
    for s in strokes:
        h.tube(s, cut=True)


def _sparrow(f, bird):
    """Adds one sparrow: plump body, conical beak, short notched tail and swept wings."""
    fwd = unit(bird.heading)
    left = unit(np.cross([0, 0, 1], fwd))
    up = np.cross(fwd, left)
    a = np.radians(bird.bank)
    left, up = np.cos(a) * left + np.sin(a) * up, np.cos(a) * up - np.sin(a) * left
    c = np.asarray(bird.centre, float)
    b = f.__class__.__new__(f.__class__)
    b.lo, b.h, b.axes, b.d = f.lo, f.h, f.axes, np.full_like(f.d, 60.0)
    b.ellipsoid(c, (31, 15, 14.5), [fwd, left, up])
    b.ellipsoid(c + 26 * fwd + 7 * up, (13, 11.5, 11.5), [fwd, left, up], k=8)
    b.tube([(*(c + 35 * fwd + 6 * up), 6), (*(c + 47 * fwd + 4 * up), 1.8)], k=2)
    for s in (1, -1):
        splay = unit(fwd - 0.16 * s * left)
        b.plate(c - 44 * fwd + 4.5 * s * left + up, (24, 7), 4.0, [splay, np.cross(up, splay), up], k=5)
        ang = np.radians(bird.lift)
        out = np.cos(ang) * left * s + np.sin(ang) * up
        span = unit(out - 0.35 * fwd)
        flat = unit(np.cross(span, fwd))
        chord = np.cross(flat, span)
        b.plate(c + 4 * fwd + 5 * up + 27 * span, (33, 14), 4.2, [span, chord, flat], k=6)
        b.plate(c - 4 * fwd + 5 * up + 42 * span, (22, 8.5), 4.2, [unit(span - 0.55 * chord * np.sign(chord @ fwd)), unit(chord + 0.55 * span * np.sign(chord @ fwd)), flat], k=6)
    f.union(b, 5)


def field(voxel=1.0, stripes=True):
    """Builds the whole sculpture.

    Args:
        voxel: Grid spacing in mm. Smaller is finer and slower.
        stripes: Whether to carve the tabby markings.

    Returns:
        The finished `Field`.
    """

    def new():
        return Field((-168, -118, -6), (134, 118, 508), voxel)

    f = _cat(new, stripes)
    tail = new()
    tail.tube(ringed(TAIL, 24, 62, 285, stripes))
    f.union(tail, 14)

    # Branches from the tail to the two lower sparrows.
    first, second, lead = birds()
    f.tube(spline([(-99, 10, 345, 9), (-104, -12, 378, 8), (*first.centre, 7)], 20), k=8)
    f.tube(spline([(-66, 3, 407, 9), (-18, 24, 415, 8), (*second.centre, 7)], 20), k=8)
    for b in (first, second, lead):
        _sparrow(f, b)

    angle = np.linspace(0, 2 * np.pi, 49)
    eye, r = np.array(eyelet_centre()), EYELET_HOLE_R + EYELET_R
    f.tube(np.c_[eye[0] + r * np.cos(angle), 0 * angle + eye[1], eye[2] + r * np.sin(angle), 0 * angle + EYELET_R], k=3)

    f.tube(np.c_[HOLLOW_X + 40 * np.cos(angle), PERCH_Y * np.sin(angle), 0 * angle + PERCH_Z, 0 * angle + PERCH_R], k=4)

    # Pierce last, so nothing intrudes on the feed space.
    along, across = HOLLOW_RADII
    cut = new()
    x, y, z = np.meshgrid(*[a.astype(np.float32) for a in cut.axes], indexing="ij", sparse=True)
    s = (x - HOLLOW[0]) * AXIS[0] + (z - HOLLOW[2]) * AXIS[2]
    b = (x - HOLLOW[0]) * BELLY[0] + (z - HOLLOW[2]) * BELLY[2]
    tunnel = (np.sqrt((s / along) ** 2 + (b / across) ** 2) - 1) * across
    limit = np.abs(y) - 68  # stop short of the perches
    cut.d = np.maximum(tunnel, limit).astype(np.float32)
    cut.ellipsoid((HOLLOW_X, 0, LIP_Z), BOWL_RADII, k=5)
    f.d = -smin(-f.d, cut.d, 5)
    for dx, dy in DRAINS:
        f.tube([(dx, dy, -5, DRAIN_R), (dx, dy, LIP_Z - 15, DRAIN_R)], cut=True)
    return f


def mesh(voxel=1.0, stripes=True):
    """Returns the sculpture as a trimesh."""
    from feeder.build import to_trimesh

    return to_trimesh(field(voxel, stripes).mesh())
