"""The sculpture: every dimension (mm) and how the forms combine.

A leaping tabby just catches two sparrows by the tail. Their wings overlap the wings of a
third sparrow above, which carries the string. No post or branch joins them: the animals
hold each other up. The cat's own tail curls round as the perch.

Axes: x is forward (the way the cat faces), y is the cat's left, z is up.
"""

from dataclasses import dataclass

import numpy as np

from feeder.sdf import Field, nearest_on_curve, polygon_distance, smin, spline, unit

SIDE = np.array([0.0, 1.0, 0.0])

# --- Spine: rump, hips, belly, ribs, shoulders, neck. Rows are x, y, z, radius. ---
SPINE = spline(
    [
        (-31, 0, 122, 39), (-22, 0, 150, 53), (-9, 0, 185, 56), (6, 0, 222, 55.5),
        (19, 0, 258, 48), (31, 0, 284, 35), (42, 0, 302, 28),
    ],
    60,
)

# --- Feed space: a hollow through the torso, with a bowl sunk below its lip ---
LEAN = np.radians(68)
AXIS = np.array([np.cos(LEAN), 0, np.sin(LEAN)])
BELLY = np.array([np.sin(LEAN), 0, -np.cos(LEAN)])
HOLLOW = np.array([-1.0, 0.0, 206.0])
HOLLOW_X, HOLLOW_Z = HOLLOW[0], HOLLOW[2]
HOLLOW_RADII = (47, 36)  # along AXIS, along BELLY
LIP_Z = HOLLOW_Z - 46
BOWL_X = HOLLOW_X - 6  # the lowest point of a leaning ellipse sits behind its centre
BOWL_RADII = (34, 38, 28)
DRAIN_R = 2.25
DRAINS = [(BOWL_X, 0.0), (BOWL_X - 7, -7.0), (BOWL_X - 7, 7.0)]  # these exit out of sight, underneath

# --- The cat's tail doubles as the perch ---
PERCH_Y, PERCH_Z = 100.0, LIP_Z - 5
TAIL = spline(
    [
        (-42, 0, 128, 17), (-74, 14, 125, 12), (-88, 54, 134, 10.5), (-55, 89, 148, 9.2),
        (HOLLOW_X, PERCH_Y, PERCH_Z, 8.2), (44, 94, 156, 7.8), (78, 76, 170, 7.6), (88, 54, 196, 7.4), (76, 47, 219, 6.4),
    ],
    110,
)

HEAD = (52.0, 0.0, 310.0)
CAT_TOP = 357.0

# --- Eyelet, directly above the centre of mass ---
TOP = 500.0
EYELET_HOLE_R, EYELET_R = 4.5, 4.2
LEAD_X, LEAD_Y = 3.0, 1.0

GROOVE = 1.9  # stripe depth

# --- Limbs: rows of x, y, z, radius ---
ARM_L = spline([(16, 30, 252, 25), (44, 49, 264, 18), (57, 55, 290, 13.4), (54, 55, 317, 12.4), (49, 53, 340, 11.5)], 44)
ARM_R = spline([(18, -30, 250, 25), (50, -50, 254, 18), (70, -56, 278, 13.4), (75, -56, 303, 12.4), (75, -53, 324, 11.5)], 44)
LEG_L = spline([(-24, 28, 142, 38), (-8, 38, 100, 23), (-22, 39, 75, 14.5), (-45, 38, 53, 10.5), (-51, 38, 32, 10), (-52, 38, 22, 10.5)], 50)
LEG_R = spline([(-26, -28, 142, 38), (-18, -38, 102, 23), (-39, -39, 78, 14.5), (-66, -38, 58, 10.5), (-79, -37, 38, 10), (-83, -37, 28, 10.5)], 50)


@dataclass
class Bird:
    """A sparrow, placed by the points it reaches for.

    Attributes:
        centre: Middle of the body.
        heading: Direction of flight.
        tail: Where the tail ends.
        wings: Where the left and right wingtips end.
        back: Rough direction its back faces.
    """

    centre: np.ndarray
    heading: np.ndarray
    tail: np.ndarray
    wings: tuple
    back: tuple = (0, 0, 1)


def paws():
    """Returns where each paw meets a sparrow's tail."""
    return [np.array([47.0, 53, 353]), np.array([75.5, -52, 338])]


def wing_meetings():
    """Returns where the two lower sparrows' inner wings overlap the lead sparrow's."""
    return [np.array([20.0, 35, 436]), np.array([39.0, -36, 427])]


def birds():
    """Returns the three sparrows. The last is the highest and carries the eyelet."""
    left_paw, right_paw = paws()
    meet_l, meet_r = wing_meetings()
    a, b, c = np.array([32.0, 72, 414]), np.array([88.0, -70, 399]), np.array([LEAD_X + 3, LEAD_Y, 466])

    def past(shoulder, meet, extra=13):
        return meet + extra * unit(meet - shoulder)

    return [
        Bird(a, unit(a - left_paw), left_paw - 5 * unit(a - left_paw), ((-14, 113, 436), past(a, meet_l)), (-0.8, 0.3, 0.5)),
        Bird(b, unit(b - right_paw), right_paw - 5 * unit(b - right_paw), (past(b, meet_r), (116, -109, 428)), (-0.7, -0.2, 0.6)),
        Bird(c, unit([0.80, -0.22, 0.42]), c + (-54, 14, -20), (past(c, meet_l), past(c, meet_r))),
    ]


def eyelet_centre():
    """Returns the centre of the string hole."""
    return (LEAD_X, LEAD_Y, TOP - EYELET_HOLE_R - 2 * EYELET_R)


def smoothstep(x, lo, hi):
    """Eases from 0 to 1 as `x` goes from `lo` to `hi`."""
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def drift(p, wavelength, seed):
    """Smooth, repeatable random variation between about -1 and 1."""
    rng = np.random.default_rng(seed)
    out = np.zeros(len(p), np.float32)
    for _ in range(6):
        k = unit(rng.normal(size=3)) * 2 * np.pi / (wavelength * rng.uniform(0.7, 1.4))
        out += np.sin(p @ k.astype(np.float32) + rng.uniform(0, 6.28))
    return out / 2.6


# --- The cat -----------------------------------------------------------------


def _cat(new, stripes):
    """Sculpts the cat as one continuous skin, then carves its markings."""
    f = new()
    f.tube(SPINE)
    for y, arm, leg in ((1, ARM_L, LEG_L), (-1, ARM_R, LEG_R)):
        # Haunch, thigh and shoulder blade give the limbs muscle to grow from.
        hip = leg[0, :3]
        f.ellipsoid(hip + (4, 5 * y, -10), (34, 21, 40), k=22)
        f.tube(leg, k=16)
        heel = leg[-16, :3]
        f.ellipsoid(heel + (-3, 0, 1), (9, 8, 10), k=8)
        f.ellipsoid(np.array([14, 31 * y, 256]), (27, 19, 32), [unit([0.6, 0, 0.8]), SIDE, unit([0.8, 0, -0.6])], k=20)
        f.tube(arm, k=16)
        f.ellipsoid(arm[14, :3] + (-6, 0, -5), (10, 10, 10), k=12)  # elbow
    f.tube(TAIL, k=16)
    f.soften(2.2)

    for y, arm, leg in ((1, ARM_L, LEG_L), (-1, ARM_R, LEG_R)):
        _paw(f, arm[-1, :3], arm[-1, :3] - arm[-6, :3], (1, 0, 0), 1.0)
        _paw(f, leg[-1, :3], leg[-1, :3] - leg[-6, :3] + (4, 0, 0), (1, 0, 0.2), 1.0)
    h, frame = _head(new)
    if stripes:
        _markings(h, frame)
        f.displace(_tabby)
    f.union(h, 12)
    return f


def _paw(f, wrist, reach, top, size):
    """Adds a paw with four rounded toes.

    Args:
        f: Field to add to.
        wrist: Where the limb ends.
        reach: Direction the toes point.
        top: Rough direction the back of the paw faces.
        size: Scale.
    """
    reach = unit(reach)
    across = unit(np.cross(reach, top))
    top = np.cross(across, reach)
    c = wrist + 3 * size * reach
    f.ellipsoid(c, np.array([13, 13.2, 10.5]) * size, [reach, across, top], k=7)
    for i, t in enumerate((-1.5, -0.5, 0.5, 1.5)):
        out = 11.5 if abs(t) < 1 else 8.5
        toe = c + size * (out * reach + 6.4 * t * across + 1.0 * top)
        f.ellipsoid(toe, np.array([7.6, 4.4, 6.2]) * size, [unit(reach + 0.12 * t * across), across, top], k=1.8)


def _head(new):
    """Sculpts the head, looking up at the birds.

    Returns:
        The head field and its (centre, gaze, side, crown) frame.
    """
    h = new()
    o = np.array(HEAD)
    gaze = unit([0.74, 0, 0.67])
    crown = np.array([-gaze[2], 0, gaze[0]])
    ax = [gaze, SIDE, crown]

    def at(g, s, c):
        return o + g * gaze + s * SIDE + c * crown

    h.ellipsoid(at(0, 0, 0), (29, 28, 26), ax)
    for y in (1, -1):
        h.ellipsoid(at(9, 14 * y, -8), (17, 14, 14), ax, k=12)  # cheeks
        h.ellipsoid(at(20, 10 * y, 12), (8, 9, 5), ax, k=9)  # brow
    h.tube([(*at(19, 0, 11), 7), (*at(33, 0, -2), 5)], k=9)  # bridge of the nose
    for y in (1, -1):
        h.ellipsoid(at(28, 5.6 * y, -9), (9.5, 8, 7), ax, k=5)  # whisker pads
    h.ellipsoid(at(26, 0, -16.5), (7, 7.5, 5), ax, k=5)  # chin
    h.soften(1.2)

    for y in (1, -1):
        _ear(h, at, y)
        look = unit(gaze * 0.88 + SIDE * 0.47 * y)
        across = unit(np.cross(crown, look))
        up = np.cross(look, across)
        slant = unit(across + 0.28 * y * up)
        rise = np.cross(look, slant)
        eye = at(21.5, 12.2 * y, 4)
        h.ellipsoid(eye + 5.5 * look, (6, 9.8, 6.6), [look, slant, rise], k=4.5, cut=True)

        def almond(p, eye=eye, look=look, slant=slant, rise=rise):
            u, v, w = (p - eye) @ slant, (p - eye) @ rise, (p - eye) @ look
            r = 10.4
            lens = np.sqrt(u**2 + (np.abs(v) + r - 5.0) ** 2) - r
            ball = np.sqrt(u**2 + v**2 + (w + 5) ** 2) - 11.3
            return np.maximum(lens, ball)

        h.shape(eye - 14, eye + 14, almond, k=1.3)
        h.ellipsoid(eye + 6.4 * look, (2.6, 1.7, 3.5), [look, slant, rise], k=0.6, cut=True)  # pupil
    h.ellipsoid(at(36.4, 0, -3.6), (3.2, 4.4, 2.8), ax, k=1.2)  # nose
    return h, (o, gaze, SIDE, crown)


def _ear(h, at, y):
    """Adds one cupped, pointed ear."""
    o = at(0, 0, 0)
    gaze, crown = at(1, 0, 0) - o, at(0, 0, 1) - o
    up = unit(crown + 0.42 * y * SIDE - 0.20 * gaze)
    face = unit(gaze + 0.50 * y * SIDE + 0.1 * crown)
    face = unit(face - (face @ up) * up)
    across = np.cross(up, face)
    base = at(-5, 16 * y, 15)
    tall, wide = 31.0, 14.5
    r = (tall**2 + wide**2) / (2 * wide)

    def leaf(p):
        q = p - base
        u, v, w = q @ across, q @ up, q @ face
        outline = np.sqrt((np.abs(u) + r - wide) ** 2 + v**2) - r
        cup = w - u**2 / 17 + 3.5 * (1 - np.clip(v / tall, 0, 1))
        half = 3.2 - 0.9 * np.clip(v / tall, 0, 1)
        return np.hypot(np.maximum(outline + half, 0), cup) - half

    h.shape(base - 38, base + 38, leaf, k=6)


def _tabby(p):
    """Depth of the tabby stripes at each point: broken, tapering bands like a mackerel tabby."""
    warp, breaks = drift(p, 85, 3), drift(p, 36, 8)
    total = np.full(len(p), 1e-6, np.float32)
    depth = np.zeros(len(p), np.float32)
    # Curve, stripe spacing, where stripes run, direction with no stripes, how far they wrap.
    parts = [
        (SPINE, 23, (16, 172), BELLY, 0.62), (TAIL, 19, (34, 292), (0.0, 0.0, -1.0), 0.75),
        (ARM_L, 16, (22, 84), -SIDE, 0.95), (ARM_R, 16, (22, 84), SIDE, 0.95),
        (LEG_L, 17, (16, 104), -SIDE, 0.68), (LEG_R, 17, (16, 104), SIDE, 0.68),
    ]
    for curve, period, (start, end), bare, wrap in parts:
        dist, arc, off = nearest_on_curve(p, curve)
        lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve[:, :3], axis=0), axis=1))]
        weight = np.exp(-np.clip(dist - np.interp(arc, lengths, curve[:, 3]), -20, 60) / 5.0)
        around = (1 + off @ np.asarray(bare, np.float32) / np.maximum(dist, 1)) / 2
        sweep = 9 * around if curve is SPINE else 4 * around
        wave = np.cos(2 * np.pi * ((arc + sweep) / period + 0.34 * warp))
        edge = 0.22 + 0.90 * np.clip(around / wrap, 0, 1.3) ** 1.7 + 0.22 * breaks
        band = smoothstep(wave, edge, edge + 0.28) * smoothstep(arc, start, start + 9) * (1 - smoothstep(arc, end - 9, end))
        if curve is SPINE:  # keep the rim of the feed hollow smooth
            q = p - HOLLOW
            rim = np.sqrt((q @ AXIS / HOLLOW_RADII[0]) ** 2 + (q @ BELLY / HOLLOW_RADII[1]) ** 2)
            band = band * smoothstep(rim, 1.12, 1.30)
        if curve is TAIL:  # shallower cuts, to suit a slim tail and perching feet
            band = band * 0.75
        total += weight
        depth += weight * band
    return GROOVE * depth / total


def _markings(f, frame):
    """Incises the forehead M, cheek stripes and mouth, tapering like chisel strokes."""
    from scipy.ndimage import map_coordinates

    o, gaze, side, crown = frame

    def stroke(points, r):
        u = np.asarray(points, float)
        n = 40
        t = np.linspace(0, len(u) - 1, n)
        t = np.c_[spline(np.c_[u, np.zeros(len(u))], n)[:, :2]] if len(u) > 2 else np.c_[
            np.interp(t, [0, 1], u[:, 0]), np.interp(t, [0, 1], u[:, 1])]
        s = np.arange(12, 60, 0.1)
        out = []
        for i, (a, b) in enumerate(np.radians(t)):
            ray = np.cos(b) * (np.cos(a) * gaze + np.sin(a) * side) + np.sin(b) * crown
            p = o + s[:, None] * ray
            d = map_coordinates(f.d, ((p - f.lo) / f.h).T, order=1)
            leaves = np.nonzero((d[:-1] < 0) & (d[1:] >= 0))[0]
            taper = 0.45 + 0.55 * np.sin(np.pi * (0.12 + 0.76 * i / (n - 1)))
            out.append((*p[leaves[0] if len(leaves) else -1], r * taper))
        return np.array(out)

    cuts = [stroke([(0, 29), (0, 47)], 1.3)]
    for y in (1, -1):
        cuts += [
            stroke([(5 * y, 27), (10 * y, 41), (14 * y, 54)], 1.6), stroke([(27 * y, 31), (21 * y, 42), (20 * y, 55)], 1.6),
            stroke([(52 * y, 9), (70 * y, 12), (88 * y, 22)], 1.8), stroke([(47 * y, -9), (66 * y, -8), (86 * y, 0)], 1.8),
            stroke([(0, -14), (6 * y, -21), (15 * y, -21)], 1.3),
        ]
    cuts.append(stroke([(0, -8.5), (0, -14)], 1.3))
    for c in cuts:
        f.tube(c, k=0.8, cut=True)


# --- The sparrows ------------------------------------------------------------

WING = np.array([
    (-0.06, 0.20), (0.12, 0.25), (0.30, 0.29), (0.46, 0.27), (0.64, 0.19), (0.82, 0.08), (0.95, -0.03), (1.0, -0.10),
    (0.97, -0.145), (0.90, -0.165), (0.885, -0.20), (0.80, -0.225), (0.78, -0.26), (0.68, -0.28), (0.66, -0.31), (0.54, -0.32),
    (0.52, -0.345), (0.38, -0.35), (0.22, -0.36), (0.06, -0.33), (-0.06, -0.26),
])
FAN = np.array([
    (-0.1, 0.13), (0.3, 0.135), (0.65, 0.175), (0.93, 0.225), (1.0, 0.19), (0.95, 0.06), (0.92, 0.0),
    (0.95, -0.06), (1.0, -0.19), (0.93, -0.225), (0.65, -0.175), (0.3, -0.135), (-0.1, -0.13),
])


def _feather(b, root, tip, lead, outline, chord, thick, arch, quills, k):
    """Adds a wing or tail: a feathered outline, arched and tapering, from root to tip.

    Args:
        b: Field to add to.
        root: Where it leaves the body.
        tip: Where it ends.
        lead: Rough direction of the leading edge.
        outline: Unit outline as (along, across) rows.
        chord: Width scale in mm.
        thick: (root, tip) thickness in mm.
        arch: Height of the arch in mm.
        quills: Number of incised feather lines.
        k: Blend radius.
    """
    root, tip = np.asarray(root, float), np.asarray(tip, float)
    length = np.linalg.norm(tip - root)
    along = (tip - root) / length
    across = unit(np.asarray(lead, float) - (np.dot(lead, along)) * along)
    normal = np.cross(along, across)
    if normal[2] < 0:
        normal = -normal
    poly = outline * (length, chord)

    def blade(p):
        q = p - root
        u, v, w = q @ along, q @ across, q @ normal
        s = np.clip(u / length, 0, 1)
        half = 0.5 * (thick[0] + (thick[1] - thick[0]) * s)
        w = w - arch * 4 * s * (1 - s) + 0.012 * v**2
        flat = polygon_distance(np.c_[u, v], poly)
        d = np.hypot(np.maximum(flat + half, 0), w) - half
        if quills:
            fan = s - 0.55 * v / chord if outline is WING else 0.5 + v / chord / (0.24 + 0.22 * s)
            line = smoothstep(np.cos(2 * np.pi * quills * fan), 0.72, 1.0)
            back = 1 - smoothstep(v / chord, -0.10, 0.06) if outline is WING else smoothstep(s, 0.25, 0.5)
            d = d + 0.75 * line * back
        return d

    reach = np.vstack([root, tip])
    b.shape(reach.min(0) - chord * 0.5, reach.max(0) + chord * 0.5, blade, k=k)


def _sparrow(f, bird):
    """Adds one sparrow: round breast, stout head, conical beak, feathered wings and tail."""
    fwd = unit(bird.heading)
    up = np.asarray(bird.back, float)
    up = unit(up - (up @ fwd) * fwd)
    left = np.cross(up, fwd)
    c = np.asarray(bird.centre, float)
    b = f.__class__.__new__(f.__class__)
    b.lo, b.h, b.axes, b.d = f.lo, f.h, f.axes, np.full_like(f.d, 60.0)

    def at(a, s, u):
        return c + 0.93 * (a * fwd + s * left + u * up)

    b.tube(spline([(*at(-30, 0, 1.5), 7.5), (*at(-16, 0, 0), 11), (*at(1, 0, -1.5), 14.2), (*at(14, 0, 1), 12.6), (*at(25, 0, 5.5), 10.8)], 24))
    b.ellipsoid(at(29, 0, 8), (10.9, 10.1, 9.9), [fwd, left, up], k=5)
    _feather(b, at(-20, 0, 2), bird.tail, left, FAN, 56, (11, 8.4), 0, 3, 8)
    for s, tip in zip((1, -1), bird.wings):
        _feather(b, at(7, 7 * s, 6), tip, fwd, WING, 40, (8.4, 5.0), 4, 7, 7)
    b.soften(0.8)
    b.tube([(*at(38, 0, 7.5), 4.6), (*at(48, 0, 5.5), 1.3)], k=2.5)  # beak
    for s in (1, -1):
        b.ellipsoid(at(33.5, 9 * s, 10.5), (2.1, 2.1, 2.1), k=0.6, cut=True)  # eye socket
        b.ellipsoid(at(33.5, 8.2 * s, 10.5), (1.6, 1.6, 1.6))
    f.union(b, 3)


def field(voxel=0.7, stripes=True):
    """Builds the whole sculpture.

    Args:
        voxel: Grid spacing in mm. Smaller is finer and slower.
        stripes: Whether to carve the tabby markings.

    Returns:
        The finished `Field`.
    """

    def new():
        return Field((-112, -122, -12), (134, 126, 508), voxel)

    f = _cat(new, stripes)
    for b in birds():
        _sparrow(f, b)

    angle = np.linspace(0, 2 * np.pi, 49)
    eye, r = np.array(eyelet_centre()), EYELET_HOLE_R + EYELET_R
    f.tube(np.c_[eye[0] + r * np.cos(angle), 0 * angle + eye[1], eye[2] + r * np.sin(angle), 0 * angle + EYELET_R], k=4)

    # Pierce last, so nothing intrudes on the feed space.
    along, across = HOLLOW_RADII
    cut = new()
    x, y, z = np.meshgrid(*[a.astype(np.float32) for a in cut.axes], indexing="ij", sparse=True)
    s = (x - HOLLOW[0]) * AXIS[0] + (z - HOLLOW[2]) * AXIS[2]
    b = (x - HOLLOW[0]) * BELLY[0] + (z - HOLLOW[2]) * BELLY[2]
    tunnel = (np.sqrt((s / along) ** 2 + (b / across) ** 2) - 1) * across
    limit = np.abs(y) - 68  # stop short of the tail
    cut.d = np.maximum(tunnel, limit).astype(np.float32)
    cut.ellipsoid((BOWL_X, 0, LIP_Z), BOWL_RADII, k=5)
    f.d = -smin(-f.d, cut.d, 7)
    for dx, dy in DRAINS:
        f.tube([(dx, dy, -5, DRAIN_R), (dx, dy, LIP_Z - 15, DRAIN_R)], cut=True)
    return f


def mesh(voxel=1.0, stripes=True):
    """Returns the sculpture as a trimesh."""
    from feeder.build import to_trimesh

    return to_trimesh(field(voxel, stripes).mesh())
