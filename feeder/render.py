"""CAD-style images of the generated STLs.

Usage: uv run python -m feeder.render
"""

from pathlib import Path

import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

from feeder import build

ROOT = Path(__file__).parent.parent
OUT = ROOT / "renders"
PAPER, INK, CLAY = "#f4f4f1", "#23282b", "#b9c0c2"
TINTS = ("#8fa9a0", "#c3c7c4", "#d9a35f")  # legs, body, birds

# Close-ups: camera direction, target, half-height in mm.
VIEWS = {
    "cad-face": ((1, 0.2, 0.55), (62, 0, 315), 62),
    "cad-birds": ((1, 0.35, 0.15), (30, 0, 418), 100),
    "cad-hollow": ((0.25, 1, 0.55), (0, 0, 195), 105),
    "cad-three-quarter": ((0.85, 1, 0.22), (5, 0, 250), 262),
}


def _font(size):
    for path in ("/System/Library/Fonts/Helvetica.ttc", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def shot(parts, direction, target, half_height, size, outline=True, wire=False):
    """Renders shaded parts in parallel projection with a drawn outline.

    Args:
        parts: Pairs of (mesh, colour).
        direction: From the target towards the camera.
        target: Centre of the view.
        half_height: Half the visible height in mm.
        size: Image size in pixels.
        outline: Whether to ink the silhouette.
        wire: Whether to draw the triangle mesh.
    """
    p = pv.Plotter(off_screen=True, window_size=[2 * s for s in size], lighting="none")
    p.set_background(PAPER)
    for mesh, colour in parts:
        p.add_mesh(mesh, color=colour, smooth_shading=True, ambient=0.22, diffuse=0.75, specular=0.18, specular_power=18,
                   show_edges=wire, edge_color=INK, line_width=1.2,
                   silhouette={"color": INK, "line_width": 3.0, "feature_angle": None, "decimate": None} if outline else None)
    for position, strength in (((-0.6, 0.8, 1.2), 0.78), ((1.0, 0.2, 0.3), 0.34), ((0, -0.4, -1), 0.14)):
        p.add_light(pv.Light(position=position, light_type="camera light", intensity=strength))
    p.camera.focal_point = target
    p.camera.position = [target[i] + 1500 * direction[i] for i in range(3)]
    p.camera.up = (0, 0, 1) if abs(direction[2]) < 0.99 * sum(abs(d) for d in direction) else (1, 0, 0)
    p.camera.parallel_projection = True
    p.camera.parallel_scale = half_height
    p.camera.clipping_range = (100, 5000)
    image = Image.fromarray(p.screenshot(return_img=True))
    p.close()
    return image.resize(size, Image.LANCZOS)


def _load(name):
    return pv.read(build.MODELS / f"{name}.stl").clean()


def sheet(master):
    """Draws a dimensioned sheet: front, side, back and top views to one scale."""
    w, h = 2400, 1560
    page = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(page)
    x0, x1, y0, y1, z0, z1 = master.bounds
    mid = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    scale = 1180 / 560  # pixels per mm
    cell = (590, 1180)
    top = 190
    views = [("Front", (1, 0, 0), y1 - y0), ("Left side", (0, 1, 0), x1 - x0), ("Back", (-1, 0, 0), y1 - y0), ("Top", (0, 0, 1), y1 - y0)]
    text, small = _font(34), _font(28)
    for i, (label, direction, width) in enumerate(views):
        cx = 330 + i * 580
        page.paste(shot([(master, CLAY)], direction, mid, 280, cell), (cx - cell[0] // 2, top))
        d.text((cx, 100), label, font=text, fill=INK, anchor="mm")
        cy = top + cell[1] / 2
        high = (x1 - x0 if label == "Top" else z1 - z0) * scale / 2
        line = cy + high + 50
        half = width * scale / 2
        d.line([(cx - half, line), (cx + half, line)], fill=INK, width=2)
        for x in (cx - half, cx + half):
            d.line([(x, line - 12), (x, line + 12)], fill=INK, width=2)
        d.text((cx, line + 32), f"{width:.0f} mm", font=small, fill=INK, anchor="mm")
        if i == 0:
            d.line([(48, cy - high), (48, cy + high)], fill=INK, width=2)
            for y in (cy - high, cy + high):
                d.line([(36, y), (60, y)], fill=INK, width=2)
            tag = Image.new("RGB", (170, 40), PAPER)
            ImageDraw.Draw(tag).text((85, 20), f"{z1 - z0:.0f} mm", font=small, fill=INK, anchor="mm")
            page.paste(tag.rotate(90, expand=True), (28, int(cy) - 85))
    d.text((w - 60, h - 45), "Parallel projection, all views to one scale", font=small, fill=INK, anchor="rm")
    page.save(OUT / "cad-sheet.png", optimize=True)


def exploded():
    """Shows the three printed parts lifted apart, with their pins."""
    legs, body, birds = (_load(n) for n in build.PART_NAMES)
    legs = legs.rotate_x(180, inplace=False)  # it is stored feet-up for printing
    legs = legs.translate((0, 0, build.HIP_CUT - legs.bounds[5] - 45), inplace=False)
    body = body.translate((0, 0, build.HIP_CUT), inplace=False)
    birds = birds.translate((0, 0, build.WRIST_CUT + 60), inplace=False)
    parts = list(zip((legs, body, birds), TINTS))
    pin = _load("cat-feeder-pin")
    for j in build.JOINTS:
        lift = -33 if j.z == build.HIP_CUT else 19
        parts.append((pin.translate((*j.xy, j.z + lift), inplace=False), "#3b4347"))
    shot(parts, (0.85, 1, 0.12), (5, 0, 258), 325, (1200, 1500)).save(OUT / "cad-exploded.png", optimize=True)


def main():
    """Writes every CAD image to renders/."""
    OUT.mkdir(exist_ok=True)
    master = _load("cat-feeder-master")
    for name, (direction, target, half) in VIEWS.items():
        size = (1200, 1500) if name == "cad-three-quarter" else (1300, 1200)
        shot([(master, CLAY)], direction, target, half, size).save(OUT / f"{name}.png", optimize=True)
    shot([(master, CLAY)], *VIEWS["cad-face"], (1300, 1200), wire=True).save(OUT / "cad-mesh.png", optimize=True)
    sheet(master)
    exploded()


if __name__ == "__main__":
    main()
