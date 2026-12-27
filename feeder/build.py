"""Generates the STLs: the master, three printable parts and the joining pin.

Usage: uv run python -m feeder.build [voxel_mm]
"""

import sys
from dataclasses import dataclass
from pathlib import Path

import manifold3d as m3
import numpy as np
import trimesh

MODELS = Path(__file__).parent.parent / "models"
PART_NAMES = ["cat-feeder-part-1-legs", "cat-feeder-part-2-body", "cat-feeder-part-3-birds"]
CUTS = (113.0, 361.0)
PIN_CLEARANCE = 0.2


@dataclass
class Joint:
    """A pair of facing pin sockets, centred on a cut plane."""

    xy: tuple
    z: float
    radius: float = 4.2
    depth: float = 14.0


def _tail_xy(z):
    from feeder.design import TAIL

    rising = TAIL[TAIL[:, 2] > 200]
    return tuple(float(np.interp(z, rising[:, 2], rising[:, i])) for i in (0, 1))


JOINTS = [Joint((-9.0, 36.0), CUTS[0]), Joint((-11.0, -36.0), CUTS[0]), Joint(_tail_xy(CUTS[1]), CUTS[1])]


def to_trimesh(solid):
    """Converts a manifold solid to a trimesh, dropping specks under 1 mm3.

    Larger stray shells are kept on purpose, so the tests can catch them.
    """
    m = solid.to_mesh()
    mesh = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=True)
    shells = mesh.split(only_watertight=False)
    return trimesh.util.concatenate([s for s in shells if abs(s.volume) > 1.0])


def split(solid):
    """Cuts the master at each plane and drills the pin sockets.

    Returns:
        Solids ordered from bottom to top.
    """
    for j in JOINTS:
        hole = m3.Manifold.cylinder(2 * j.depth, j.radius, j.radius, 48).translate((*j.xy, j.z - j.depth))
        solid = solid - hole
    upper, legs = solid.split_by_plane((0, 0, 1), CUTS[0])
    crown, body = upper.split_by_plane((0, 0, 1), CUTS[1])
    return [legs, body, crown]


def main(voxel=0.7):
    """Builds and writes every STL."""
    from feeder.design import field

    MODELS.mkdir(exist_ok=True)
    solid = field(voxel).mesh().simplify(0.05)
    out = {"cat-feeder-master": solid}
    out.update(zip(PART_NAMES, split(solid)))
    r = min(j.radius for j in JOINTS) - PIN_CLEARANCE
    out["cat-feeder-pin"] = m3.Manifold.cylinder(26, r, r, 48)
    for name, s in out.items():
        m = to_trimesh(s)
        if name == PART_NAMES[0]:  # print the legs feet-up, flat face on the bed
            m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, (1, 0, 0)))
        if name != "cat-feeder-master":
            m.apply_translation((0, 0, -m.bounds[0, 2]))
        m.export(MODELS / f"{name}.stl")
        size = " x ".join(f"{e:.0f}" for e in m.extents)
        print(f"{name}: {size} mm, {m.volume / 1000:.0f} cm3, {len(m.faces)} triangles, "
              f"{len(s.decompose())} solid(s), watertight={m.is_watertight}, com={m.center_mass.round(1)}, z0={m.bounds[0, 2]:.1f}")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.7)
