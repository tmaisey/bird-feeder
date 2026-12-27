"""Stress check: do the linked paws, tails and wings carry the feeder?

A linear-elastic finite element model of the crown (forearms to eyelet) on a voxel grid.
The forearms are held and the load pulls up on the eyelet. The material is treated as solid,
which is fair here: at 4 walls these slim parts print almost solid.
"""

from dataclasses import dataclass

import numpy as np

from feeder import design

YOUNG, POISSON = 1800.0, 0.38  # MPa, conservative for ASA and PETG


@dataclass
class Result:
    """Outcome of a stress check."""

    stress_mpa: float
    at: tuple
    stretch_mm: float
    converged: bool


def _element(h):
    """Returns the stiffness matrix and centre stress matrix of a cube element of side `h`."""
    corners = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]) * 2.0 - 1
    lam = YOUNG * POISSON / ((1 + POISSON) * (1 - 2 * POISSON))
    mu = YOUNG / (2 * (1 + POISSON))
    c = np.diag([2 * mu] * 3 + [mu] * 3)
    c[:3, :3] += lam

    def strain(p):
        b = np.zeros((6, 24))
        for n, s in enumerate(corners):
            g = [s[a] / 8 * np.prod([1 + s[o] * p[o] for o in range(3) if o != a]) * 2 / h for a in range(3)]
            x, y, z = 3 * n, 3 * n + 1, 3 * n + 2
            b[0, x], b[1, y], b[2, z] = g
            b[3, x], b[3, y] = g[1], g[0]
            b[4, y], b[4, z] = g[2], g[1]
            b[5, x], b[5, z] = g[2], g[0]
        return b

    q = 1 / np.sqrt(3)
    k = sum(strain(p).T @ c @ strain(p) for p in corners * q) * (h / 2) ** 3
    return k, c @ strain((0, 0, 0))


def analyse(path, kilograms=5.0, h=1.5, base=300.0):
    """Runs the stress check on a master STL.

    Args:
        path: The master STL.
        kilograms: Load hung from the eyelet.
        h: Element size in mm.
        base: Height below which the sculpture is held fixed.

    Returns:
        A `Result`. Stress is the 99.9th percentile of von Mises stress, because single
        voxel corners give false peaks.
    """
    import pyvista as pv
    import scipy.sparse as sp
    from scipy.ndimage import label
    from scipy.sparse.linalg import LinearOperator, cg

    mesh = pv.read(path)
    lo = np.array([mesh.bounds[0], mesh.bounds[2], base]) - (h, h, 0)
    n = np.ceil((np.array([mesh.bounds[1], mesh.bounds[3], mesh.bounds[5]]) + h - lo) / h).astype(int)
    grid = pv.ImageData(dimensions=n, spacing=(h,) * 3, origin=lo + h / 2)
    mask = np.asarray(grid.select_interior_points(mesh)["selected_points"], bool).reshape(n, order="F")
    # Keep the forearms and birds; leave out the head, which carries no load.
    y = lo[1] + h * (np.arange(n[1]) + 0.5)
    z = lo[2] + h * (np.arange(n[2]) + 0.5)
    mask &= ~((np.abs(y)[None, :, None] < 38) & (z[None, None, :] < 348))
    labels, _ = label(mask)
    eye = np.array(design.eyelet_centre())
    top = eye + (0, 0, design.EYELET_HOLE_R + design.EYELET_R)
    mask = labels == labels[tuple(((top - lo) / h).astype(int))]

    cells = np.argwhere(mask)
    node = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    shape = n + 1
    ids = np.ravel_multi_index((cells[:, None] + node).transpose(2, 0, 1), shape)
    used, ids = np.unique(ids, return_inverse=True)
    ids = ids.reshape(-1, 8)
    xyz = np.stack(np.unravel_index(used, shape), 1) * h + lo
    dof = (3 * ids[:, :, None] + np.arange(3)).reshape(-1, 24)
    ke, se = _element(h)
    size = 3 * len(used)
    stiff = sp.csr_matrix(
        (np.tile(ke.ravel(), len(cells)), (np.repeat(dof, 24, 1).ravel(), np.tile(dof, 24).ravel())), (size, size))

    load = np.zeros(size)
    grip = np.nonzero((np.abs(xyz - top)[:, 0] < 3) & (np.abs(xyz - top)[:, 1] < 6) & (np.abs(xyz - top)[:, 2] < 5))[0]
    load[3 * grip + 2] = kilograms * 9.81 / len(grip)
    free = np.repeat(xyz[:, 2] > base + h / 2, 3)
    k, f = stiff[free][:, free], load[free]
    scale = 1 / k.diagonal()
    u = np.zeros(size)
    u[free], info = cg(k, f, rtol=1e-5, maxiter=20000, M=LinearOperator(k.shape, lambda v: scale * v.ravel()))

    s = u[dof] @ se.T
    mises = np.sqrt(0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2)
                    + 3 * (s[:, 3:] ** 2).sum(1))
    peak = np.percentile(mises, 99.9)
    worst = cells[np.argmin(np.abs(mises - peak))] * h + lo
    return Result(float(peak), tuple(worst.round()), float(np.abs(u).max()), info == 0)


if __name__ == "__main__":
    from pathlib import Path

    print(analyse(Path(__file__).parent.parent / "models" / "cat-feeder-master.stl"))
