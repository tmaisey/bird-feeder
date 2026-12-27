"""Signed distance field (SDF) primitives on a voxel grid.

An SDF stores, for each point, the distance to the nearest surface (negative inside).
Blending distances instead of triangles gives the soft, carved joins the design needs.
"""

import numpy as np

FAR = 60.0


def smin(a, b, k):
    """Smooth union of two distances; `k` is the blend radius in mm."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def unit(v):
    """Returns `v` scaled to length one."""
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def spline(points, n=48):
    """Samples a smooth Catmull-Rom curve through control points.

    Args:
        points: Rows of control values. Columns may include a radius.
        n: Number of samples.

    Returns:
        An (n, columns) array.
    """
    from scipy.interpolate import PchipInterpolator, CubicSpline

    p = np.asarray(points, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))]
    s = np.linspace(0, t[-1], n)
    xyz = CubicSpline(t, p[:, :3])(s)
    rest = PchipInterpolator(t, p[:, 3:])(s)
    return np.c_[xyz, rest]


class Field:
    """A voxel grid of signed distances that primitives are added to or cut from."""

    def __init__(self, lo, hi, voxel):
        """Creates an empty field covering the box `lo`..`hi` with the given voxel size."""
        self.lo, self.h = np.asarray(lo, float), float(voxel)
        n = np.ceil((np.asarray(hi, float) - self.lo) / voxel).astype(int) + 1
        self.axes = [self.lo[i] + voxel * np.arange(n[i]) for i in range(3)]
        self.d = np.full(n, FAR, np.float32)

    def _box(self, lo, hi, margin):
        """Returns the grid slice and its x, y, z coordinates around a bounding box."""
        sl = tuple(
            slice(*np.searchsorted(self.axes[i], [lo[i] - margin, hi[i] + margin])) for i in range(3)
        )
        xyz = np.meshgrid(*[self.axes[i][sl[i]].astype(np.float32) for i in range(3)], indexing="ij", sparse=True)
        return sl, xyz

    def union(self, other, k=0.0):
        """Blends another field of the same grid into this one."""
        self.d = smin(self.d, other.d, k)

    def _apply(self, sl, dist, k, cut):
        if cut:
            self.d[sl] = -smin(-self.d[sl], dist, k)
        else:
            self.d[sl] = smin(self.d[sl], dist, k)

    def ellipsoid(self, c, radii, frame=None, k=0.0, cut=False):
        """Adds (or cuts) an ellipsoid.

        Args:
            c: Centre.
            radii: Three semi-axes.
            frame: Rows are the unit directions of the semi-axes. Defaults to x, y, z.
            k: Blend radius.
            cut: Subtract instead of add.
        """
        c, r = np.asarray(c, float), np.asarray(radii, float)
        f = np.eye(3) if frame is None else np.asarray(frame, float)
        reach = np.sqrt(((f * r[:, None]) ** 2).sum(0))
        sl, xyz = self._box(c - reach, c + reach, k + 6)
        rel = [xyz[i] - c[i] for i in range(3)]
        q = [sum(f[j, i] * rel[i] for i in range(3)) for j in range(3)]
        k0 = np.sqrt(sum((q[j] / r[j]) ** 2 for j in range(3)))
        k1 = np.sqrt(sum((q[j] / r[j] ** 2) ** 2 for j in range(3)))
        self._apply(sl, k0 * (k0 - 1) / np.maximum(k1, 1e-6), k, cut)

    def plate(self, c, radii, thickness, frame, k=0.0):
        """Adds an elliptical plate of even thickness with fully rounded edges.

        Args:
            c: Centre.
            radii: The two in-plane semi-axes.
            thickness: Full plate thickness.
            frame: Rows are the two in-plane directions, then the plate normal.
            k: Blend radius.
        """
        c, f, r = np.asarray(c, float), np.asarray(frame, float), np.asarray(radii, float)
        edge = thickness / 2
        reach = np.sqrt((f[0] * r[0]) ** 2 + (f[1] * r[1]) ** 2) + edge
        sl, xyz = self._box(c - reach, c + reach, k + 6)
        u, v, w = (sum(f[j, i] * (xyz[i] - c[i]) for i in range(3)) for j in range(3))
        inner = r - edge
        k0 = np.sqrt((u / inner[0]) ** 2 + (v / inner[1]) ** 2)
        k1 = np.sqrt((u / inner[0] ** 2) ** 2 + (v / inner[1] ** 2) ** 2)
        flat = np.maximum(k0 * (k0 - 1) / np.maximum(k1, 1e-6), 0)
        self._apply(sl, np.hypot(flat, w) - edge, k, False)

    def tube(self, pts, k=0.0, cut=False):
        """Adds (or cuts) a tube along a polyline given as rows of (x, y, z, radius).

        Each point uses the radius at its nearest place on the centreline, so narrow
        grooves in the radius are not filled in by their wider neighbours.
        """
        pts = np.asarray(pts, float)
        pad = pts[:, 3].max()
        sl, xyz = self._box(pts[:, :3].min(0) - pad, pts[:, :3].max(0) + pad, k + 6)
        best = np.full(np.broadcast_shapes(*[a.shape for a in xyz]), FAR, np.float32)
        radius = np.zeros_like(best)
        for a, b in zip(pts[:-1], pts[1:]):
            ab = b[:3] - a[:3]
            rel = [xyz[i] - a[i] for i in range(3)]
            t = np.clip(sum(rel[i] * ab[i] for i in range(3)) / (ab @ ab), 0, 1)
            dist = np.sqrt(sum((rel[i] - t * ab[i]) ** 2 for i in range(3)))
            closer = dist < best
            best = np.where(closer, dist, best)
            radius = np.where(closer, a[3] + t * (b[3] - a[3]), radius)
        self._apply(sl, best - radius, k, cut)

    def mesh(self):
        """Extracts the zero surface as a trimesh with a clean, watertight topology."""
        import manifold3d as m3
        import trimesh
        from skimage.measure import marching_cubes

        v, f, _, _ = marching_cubes(self.d, 0.0, spacing=(self.h,) * 3)
        t = trimesh.Trimesh(v + self.lo, f, process=True)
        if t.volume < 0:
            t.invert()
        solid = m3.Manifold(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
        if solid.status() != m3.Error.NoError:
            raise ValueError(f"mesh is not a valid solid: {solid.status()}")
        return solid
