"""Renders preview images of the master STL.

Usage: uv run python -m feeder.render
"""

from pathlib import Path

import pyvista as pv

ROOT = Path(__file__).parent.parent
VIEWS = {
    "side": ((0.05, -1, 0.05), None),
    "three-quarter": ((0.8, -1, 0.25), None),
    "back": ((-0.9, 0.9, 0.2), None),
    "front": ((1, 0.12, 0.1), None),
    "feed-hollow": ((0.25, -1, 0.55), (0, 0, 185, 150)),
    "face": ((1, -0.45, 0.7), (62, 0, 312, 75)),
    "birds": ((0.5, -1, 0.35), (-20, 0, 425, 110)),
}


def main():
    """Writes one PNG per view to renders/."""
    out = ROOT / "renders"
    out.mkdir(exist_ok=True)
    mesh = pv.read(ROOT / "models" / "cat-feeder-master.stl")
    for name, (direction, zoom) in VIEWS.items():
        p = pv.Plotter(off_screen=True, window_size=(900, 1200) if zoom is None else (1100, 1000))
        p.set_background("#e9e6df")
        p.add_mesh(mesh, color="#cdbfa8", smooth_shading=True, split_sharp_edges=True, ambient=0.18, diffuse=0.8, specular=0.12)
        p.enable_ssao(radius=14, bias=0.6)
        centre, scale = (zoom[:3], zoom[3]) if zoom else (mesh.center, 262)
        p.camera.focal_point = centre
        p.camera.position = [centre[i] + 1500 * direction[i] for i in range(3)]
        p.camera.up = (0, 0, 1)
        p.camera.parallel_projection = True
        p.camera.parallel_scale = scale
        p.camera.clipping_range = (100, 5000)
        p.screenshot(out / f"{name}.png")
        p.close()


if __name__ == "__main__":
    main()
