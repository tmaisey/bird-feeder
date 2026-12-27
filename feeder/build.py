"""Generates the STLs: the master, three printable parts and the joining pin.

Usage: uv run python -m feeder.build [voxel_mm]
"""

import sys
from dataclasses import dataclass
from pathlib import Path

import manifold3d as m3
import numpy as np
import trimesh

from feeder import design

MODELS = Path(__file__).parent.parent / "models"
PART_NAMES = ["cat-feeder-part-1-legs", "cat-feeder-part-2-body", "cat-feeder-part-3-birds"]
HIP_CUT = 107.0  # clears the underside of the tail
WRIST_CUT = 300.0  # through both forearms only
CROWN_CLEAR = 38.0  # half-width left to the head
CROWN_ABOVE = 348.0  # everything above this belongs to the birds
PIN_CLEARANCE = 0.2


@dataclass
class Joint:
    """A pair of facing pin sockets, centred on a cut plane."""

    xy: tuple
    z: float
    radius: float = 4.2
    depth: float = 12.0


def _limb_xy(limb, z):
    """Returns where a limb's centreline crosses height `z`."""
    order = np.argsort(limb[:, 2])
    return tuple(float(np.interp(z, limb[order, 2], limb[order, i])) for i in (0, 1))


JOINTS = [Joint(_limb_xy(limb, HIP_CUT), HIP_CUT) for limb in (design.LEG_L, design.LEG_R)] + [
    Joint(_limb_xy(limb, WRIST_CUT), WRIST_CUT) for limb in (design.ARM_L, design.ARM_R)
]


def to_trimesh(solid):
    """Converts a manifold solid to a trimesh, dropping specks under 1 mm3.

    Larger stray shells are kept on purpose, so the tests can catch them.
    """
    m = solid.to_mesh()
    mesh = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=True)
    shells = mesh.split(only_watertight=False)
    return trimesh.util.concatenate([s for s in shells if abs(s.volume) > 1.0])


def from_trimesh(mesh):
    """Converts a trimesh to a manifold solid."""
    return m3.Manifold(m3.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))


def split(solid):
    """Cuts the master at the hips and forearms and drills the pin sockets.

    The upper cut steps round the head, so the cat's face is never crossed by a seam.

    Returns:
        Solids ordered from bottom to top.
    """
    for j in JOINTS:
        hole = m3.Manifold.cylinder(2 * j.depth, j.radius, j.radius, 48).translate((*j.xy, j.z - j.depth))
        solid = solid - hole
    upper, legs = solid.split_by_plane((0, 0, 1), HIP_CUT)
    big = 400.0
    zone = m3.Manifold.cube((big, big, big)).translate((-big / 2, CROWN_CLEAR, WRIST_CUT))
    zone += m3.Manifold.cube((big, big, big)).translate((-big / 2, -CROWN_CLEAR - big, WRIST_CUT))
    zone += m3.Manifold.cube((big, big, big)).translate((-big / 2, -big / 2, CROWN_ABOVE))
    # Toes that lean inside the cut line still belong with their paw.
    body, *strays = sorted((upper - zone).decompose(), key=lambda s: -s.volume())
    crown = upper ^ zone
    for s in strays:
        crown += s
    return [legs, body, crown]


def main(voxel=0.7):
    """Builds and writes every STL."""
    MODELS.mkdir(exist_ok=True)
    solid = design.field(voxel).mesh().simplify(0.012)
    out = {"cat-feeder-master": solid}
    out.update(zip(PART_NAMES, split(solid)))
    r = min(j.radius for j in JOINTS) - PIN_CLEARANCE
    out["cat-feeder-pin"] = m3.Manifold.cylinder(22, r, r, 48)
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
