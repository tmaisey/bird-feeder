"""Checks on the generated STLs. Run `uv run python -m feeder.build` first."""

from pathlib import Path

import numpy as np
import pytest
import trimesh

from feeder import build, design

MODELS = Path(__file__).parent.parent / "models"


def load(name):
    """Loads a generated STL by stem."""
    return trimesh.load_mesh(MODELS / f"{name}.stl")


@pytest.fixture(scope="module")
def master():
    return load("cat-feeder-master")


def inside(mesh, points):
    """Returns whether each point is in solid material, by signed distance to the mesh."""
    return trimesh.proximity.signed_distance(mesh, np.atleast_2d(points)) > 0


def shells(mesh):
    return mesh.split(only_watertight=False)


def test_fn001_master_is_one_solid_50cm_tall(master):
    assert master.is_watertight and master.volume > 0
    assert len(shells(master)) == 1
    assert 490 <= master.extents[2] <= 510


def test_fn002_hollow_and_bowl(master):
    x0, z0 = design.HOLLOW_X, design.HOLLOW_Z
    ring = [
        (x0 + 30 * np.cos(a), y, z0 + 35 * np.sin(a))
        for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)
        for y in np.linspace(-90, 90, 19)
    ]
    assert not inside(master, ring).any(), "opening is blocked"
    lip = design.LIP_Z
    assert not inside(master, [(design.BOWL_X, 0, lip - 20)]).any(), "bowl under 20 mm deep"
    for side in (-1, 1):
        wall = [(x0, side * y, lip - 6) for y in np.arange(38, 62, 1.0)]
        assert inside(master, wall).sum() >= 5, "no raised lip"


def test_fn003_feed_space_is_sealed(master):
    # An internal void would be a second, inward-facing shell.
    assert len(shells(master)) == 1
    rng = np.random.default_rng(0)
    v = rng.normal(size=(400, 3))
    v[:, 2] = -abs(v[:, 2])
    v /= np.linalg.norm(v, axis=1)[:, None]
    # Shell of points 5 mm outside the lower bowl surface.
    v = v[v[:, 2] < -0.5]
    pts = np.array([design.BOWL_X, 0, design.LIP_Z]) + v * (np.array(design.BOWL_RADII) + 5)
    in_drain = np.zeros(len(pts), bool)
    for dx, dy in design.DRAINS:
        in_drain |= np.hypot(pts[:, 0] - dx, pts[:, 1] - dy) < design.DRAIN_R + 1
    assert inside(master, pts[~in_drain]).all()


def test_fn004_drains_are_clear_and_small(master):
    assert 2 * design.DRAIN_R <= 5
    for dx, dy in design.DRAINS:
        z = np.arange(20, design.LIP_Z, 2.0)
        assert not inside(master, np.c_[np.full_like(z, dx), np.full_like(z, dy), z]).any()


def test_fn005_tail_is_the_perch(master):
    x0, y, z = design.HOLLOW_X, design.PERCH_Y, design.PERCH_Z
    assert inside(master, [(x0, y, z)]).all()
    zs = np.arange(z - 14, z + 14, 0.5)
    thick = inside(master, np.c_[np.full_like(zs, x0), np.full_like(zs, y), zs]).sum() / 2
    assert 9 <= thick <= 17
    gap = [(x0, g, z) for g in np.arange(y - 25, y - 9, 1.0)]
    assert not inside(master, gap).any(), "no toe room between tail and body"


def test_fn006_three_sparrows_escape(master):
    birds = design.birds()
    assert len(birds) == 3
    cat_top = design.CAT_TOP
    head = np.array(design.HEAD)
    flights = []
    for b in birds:
        assert inside(master, [b.centre]).all()
        assert b.centre[2] - 15 > cat_top
        assert np.dot(b.heading, b.centre - head) > 0
        flights.append(b.heading / np.linalg.norm(b.heading))
    for i in range(3):
        for j in range(i):
            assert np.degrees(np.arccos(np.dot(flights[i], flights[j]))) > 25


def test_fn007_hangs_upright(master):
    eye = np.array(design.eyelet_centre())
    r = design.EYELET_HOLE_R
    assert 2 * r >= 7
    ys = np.linspace(-10, 10, 21)
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        off = np.array([np.cos(a), 0, np.sin(a)]) * (r - 0.8)
        assert not inside(master, np.c_[np.full(21, eye[0]), ys, np.full(21, eye[2])] + off).any()
    shell = (master.triangles_center * master.area_faces[:, None]).sum(0) / master.area
    for com in (master.center_mass, shell):
        lean = np.hypot(*(com - eye)[:2]) / (eye[2] - com[2])
        assert np.degrees(np.arctan(lean)) < 3


def test_fn008_tabby_grooves(master):
    from scipy.spatial import cKDTree

    plain = design.mesh(voxel=1.5, stripes=False)
    pts, _ = trimesh.sample.sample_surface(master, 60000, seed=1)
    dist, _ = cKDTree(trimesh.sample.sample_surface(plain, 900000, seed=2)[0]).query(pts)
    carved = pts[dist > 1.0]
    assert dist.max() < 3.0
    regions = {
        "torso": (abs(carved[:, 0]) < 90) & (carved[:, 2] > 125) & (carved[:, 2] < 270),
        "hind legs": carved[:, 2] < 100,
        "tail": carved[:, 1] > 75,
        "forehead": np.linalg.norm(carved - np.array(design.HEAD), axis=1) < 40,
    }
    for name, mask in regions.items():
        assert mask.sum() > 30, f"no grooves on {name}"


def test_fn013_animals_link_directly(master):
    paws, meets = design.paws(), design.wing_meetings()
    assert inside(master, [*paws, *meets]).all()
    # Remove a small ball at each paw link: the birds must come away from the cat.
    solid = build.from_trimesh(master)
    for p in paws:
        solid = solid - build.m3.Manifold.sphere(17, 32).translate(tuple(p))
    pieces = [c for c in solid.decompose() if c.volume() > 5000]
    assert len(pieces) == 2


def test_fn014_crown_carries_5kg():
    from feeder import strength

    result = strength.analyse(MODELS / "cat-feeder-master.stl", kilograms=5)
    print(result)
    assert result.converged
    assert result.stress_mpa < 10


def test_fn009_parts_fit_and_rejoin(master):
    parts = [load(n) for n in build.PART_NAMES]
    for p in parts:
        assert p.is_watertight and len(shells(p)) == 1
        assert (p.extents <= 250).all(), p.extents
    sockets = sum(np.pi * j.radius**2 * 2 * j.depth for j in build.JOINTS)
    assert sum(p.volume for p in parts) == pytest.approx(master.volume - sockets, rel=0.003)
    for j in build.JOINTS:
        x, y = j.xy
        z = np.arange(j.z - j.depth + 1, j.z + j.depth - 1, 1.0)
        line = np.c_[np.full_like(z, x), np.full_like(z, y), z]
        assert inside(master, line).all(), "socket is not inside the sculpture"
        ring = [(x + (j.radius + 2.5) * np.cos(a), y + (j.radius + 2.5) * np.sin(a), zz)
                for a in np.linspace(0, 6.283, 12) for zz in (j.z - j.depth, j.z, j.z + j.depth)]
        assert inside(master, ring).all(), "socket wall is too thin"
    for p in parts:  # each part stands on its flat cut face
        flat = (p.triangles_center[:, 2] < 0.05) & (p.face_normals[:, 2] < -0.99)
        assert p.area_faces[flat].sum() > 300
    legs = parts[0]  # nothing but legs: a cut through the tail would leave a loose sliver
    assert np.ptp(legs.vertices[legs.vertices[:, 2] < 0.5, 0]) < 90
    pin = load("cat-feeder-pin")
    assert pin.is_watertight
    assert pin.extents[2] < 2 * min(j.depth for j in build.JOINTS)
    assert 0.1 <= min(j.radius for j in build.JOINTS) - pin.extents[0] / 2 <= 0.4
