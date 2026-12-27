# /// script
# requires-python = "==3.13.*"
# dependencies = ["bpy==5.3.1", "numpy"]
# ///
"""Path-traces the feeder in polished stone, hanging from a garden tree.

Lens blur is real: a thin-lens camera in Blender's Cycles renderer, not a filter.

Usage: uv run --script scripts/garden_render.py ASSET_DIR [--draft] [shot ...]

ASSET_DIR must hold these CC0 files from polyhaven.com, renamed:
    garden.hdr (garden_nook, 8k), bark_Diffuse.jpg, bark_nor_gl.jpg, bark_Rough.jpg,
    bark_Displacement.jpg (jolcham_oak_bark_01, 4k)
"""

import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
MM = 0.001
EYE = Vector((0.003, 0.001, 0.4871))  # the string eyelet

# name: camera direction, distance, target, lens mm, f-stop, size, world turn (degrees)
SHOTS = {
    "garden-hero": ((0.92, 0.66, 0.0), 1.62, (0.012, 0.0, 0.326), 85, 1.6, (1600, 2000), 142),
    "garden-detail": ((1.0, 0.42, 0.10), 1.05, (0.045, 0.0, 0.375), 100, 2.8, (1600, 1600), 150),
    "garden-feeding": ((0.22, 1.0, 0.33), 0.95, (0.0, 0.0, 0.215), 90, 3.2, (1600, 1600), 100),
    "garden-wide": ((0.80, 0.95, 0.03), 2.5, (0.12, -0.12, 0.33), 72, 1.6, (2200, 1300), 135),
}


def nodes(material):
    """Returns a material's node tree, cleared apart from output and shader."""
    material.use_nodes = True
    tree = material.node_tree
    return tree, tree.nodes["Principled BSDF"]


def stone():
    """Polished grey-green marble with pale veins, polished to a gloss."""
    m = bpy.data.materials.new("stone")
    t, b = nodes(m)
    add, link = t.nodes.new, t.links.new
    pos = add("ShaderNodeNewGeometry")
    warp = add("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value, warp.inputs["Detail"].default_value = 11, 6
    link(pos.outputs["Position"], warp.inputs["Vector"])
    mix = add("ShaderNodeMix")
    mix.data_type = "VECTOR"
    mix.inputs["Factor"].default_value = 0.10
    link(pos.outputs["Position"], mix.inputs[4])
    link(warp.outputs["Color"], mix.inputs[5])
    # Cloudy body colour.
    cloud = add("ShaderNodeTexNoise")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 34, 10
    cloud.inputs["Roughness"].default_value = 0.62
    link(mix.outputs[1], cloud.inputs["Vector"])
    ramp = add("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.30, (0.19, 0.215, 0.175, 1)
    e[1].position, e[1].color = 0.74, (0.58, 0.57, 0.47, 1)
    mid = e.new(0.52)
    mid.color = (0.36, 0.385, 0.31, 1)
    link(cloud.outputs["Fac"], ramp.inputs["Fac"])
    # Veins: thin ridges where warped noise crosses its midpoint.
    vein = add("ShaderNodeTexNoise")
    vein.inputs["Scale"].default_value, vein.inputs["Detail"].default_value = 15, 4
    vein.inputs["Distortion"].default_value = 0.8
    link(mix.outputs[1], vein.inputs["Vector"])
    ridge = add("ShaderNodeValToRGB")
    r = ridge.color_ramp.elements
    r[0].position, r[0].color = 0.486, (0, 0, 0, 1)
    r[1].position, r[1].color = 0.514, (0, 0, 0, 1)
    r.new(0.5).color = (0.42, 0.42, 0.42, 1)
    link(vein.outputs["Fac"], ridge.inputs["Fac"])
    colour = add("ShaderNodeMix")
    colour.data_type = "RGBA"
    link(ridge.outputs["Color"], colour.inputs["Factor"])
    link(ramp.outputs["Color"], colour.inputs[6])
    colour.inputs[7].default_value = (0.80, 0.77, 0.66, 1)
    # Grooves hold a little shadow, as carved lines in polished stone do.
    crease = add("ShaderNodeAmbientOcclusion")
    crease.samples = 16
    crease.inputs["Distance"].default_value = 0.0055
    hollow = add("ShaderNodeMapRange")
    hollow.inputs["From Min"].default_value, hollow.inputs["From Max"].default_value = 0.55, 0.97
    hollow.inputs["To Min"].default_value, hollow.inputs["To Max"].default_value = 0.16, 1.0
    link(crease.outputs["AO"], hollow.inputs["Value"])
    shade = add("ShaderNodeMix")
    shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
    shade.inputs["Factor"].default_value = 1
    link(colour.outputs[2], shade.inputs[6])
    link(hollow.outputs["Result"], shade.inputs[7])
    link(shade.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.16
    b.inputs["IOR"].default_value = 1.56
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.04
    return m


def bark(assets):
    """Scanned oak bark."""
    m = bpy.data.materials.new("bark")
    t, b = nodes(m)
    uv = t.nodes.new("ShaderNodeUVMap")

    def image(kind, colour=False):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(assets / f"bark_{kind}.jpg"))
        if not colour:
            n.image.colorspace_settings.name = "Non-Color"
        t.links.new(uv.outputs["UV"], n.inputs["Vector"])
        return n.outputs["Color"]

    t.links.new(image("Diffuse", True), b.inputs["Base Color"])
    t.links.new(image("Rough"), b.inputs["Roughness"])
    normal = t.nodes.new("ShaderNodeNormalMap")
    t.links.new(image("nor_gl"), normal.inputs["Color"])
    t.links.new(normal.outputs["Normal"], b.inputs["Normal"])
    return m


def plain(name, colour, rough, through=0.0):
    """A simple material; `through` lets light glow through, as in leaves."""
    m = bpy.data.materials.new(name)
    t, b = nodes(m)
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    if through:
        glow = t.nodes.new("ShaderNodeBsdfTranslucent")
        glow.inputs["Color"].default_value = (colour[0] * 2.6, colour[1] * 2.4, colour[2] * 1.2, 1)
        mix = t.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = through
        out = t.nodes["Material Output"]
        t.links.new(b.outputs["BSDF"], mix.inputs[1])
        t.links.new(glow.outputs["BSDF"], mix.inputs[2])
        t.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mesh_object(name, verts, faces, material, uvs=None):
    """Makes a smooth-shaded object from raw geometry."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    if uvs is not None:
        layer = me.uv_layers.new()
        for i, uv in enumerate(uvs):
            layer.data[i].uv = uv
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(material)
    bpy.context.collection.objects.link(ob)
    return ob


def limb(name, path, radii, material, rng, knobbly=0.10, around=72):
    """Sweeps a lumpy, tapering branch along a smooth path."""
    path = np.asarray(path, float)
    n = max(24, int(np.linalg.norm(np.diff(path, axis=0), axis=1).sum() / 0.006))
    t0 = np.linspace(0, 1, len(path))
    t = np.linspace(0, 1, n)

    def smooth(values):
        out = np.interp(t, t0, values)
        k = max(3, n // 8) | 1
        pad = np.pad(out, k // 2, mode="reflect", reflect_type="odd")
        return np.convolve(pad, np.ones(k) / k, "valid")

    c = np.c_[[smooth(path[:, i]) for i in range(3)]].T
    r = np.interp(t, np.linspace(0, 1, len(radii)), radii)
    ph = rng.uniform(0, 6.28, 6)
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    verts, uv_at = [], []
    side = Vector((0, 0, 1))
    for i in range(n):
        d = Vector(c[min(i + 1, n - 1)] - c[max(i - 1, 0)]).normalized()
        side = (side - side.dot(d) * d).normalized()
        other = d.cross(side)
        for a in range(around):
            th = 2 * math.pi * a / around
            s = length[i]
            lump = 1 + knobbly * (
                0.45 * math.sin(2 * th + 9 * s + ph[0]) + 0.35 * math.sin(3 * th - 17 * s + ph[1])
                + 0.25 * math.sin(5 * th + 31 * s + ph[2]) + 0.4 * math.sin(23 * s + ph[3]))
            verts.append(Vector(c[i]) + float(r[i] * lump) * (math.cos(th) * side + math.sin(th) * other))
    faces, uvs = [], []
    wraps = max(1, round(2 * math.pi * radii[0] / 0.22))
    for i in range(n - 1):
        for a in range(around):
            b = (a + 1) % around
            faces.append((i * around + a, i * around + b, (i + 1) * around + b, (i + 1) * around + a))
            u0, u1 = wraps * a / around, wraps * (a + 1) / around
            v0, v1 = length[i] / 0.22, length[i + 1] / 0.22
            uvs += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    mesh_object(name, verts, faces, material, uvs)
    return c


def leaf_mesh(material):
    """One gently folded leaf with a point, 1 unit long."""
    rows, cols = 13, 7
    verts, faces = [], []
    for i in range(rows):
        s = i / (rows - 1)
        w = 0.36 * math.sin(math.pi * s**0.8) ** 0.85 * (1 + 0.05 * math.sin(i * 2.6))
        for j in range(cols):
            x = 2 * j / (cols - 1) - 1
            verts.append((x * w, s, 0.16 * abs(x) * w * 1.6 - 0.22 * s * s + 0.012 * math.sin(9 * s + 3 * abs(x))))
    for i in range(rows - 1):
        for j in range(cols - 1):
            a = i * cols + j
            faces.append((a, a + 1, a + cols + 1, a + cols))
    ob = mesh_object("leaf", verts, faces, material)
    bpy.context.collection.objects.unlink(ob)
    return ob.data


def tree(assets):
    """Builds the bough the feeder hangs from, with twigs and leaves."""
    rng = np.random.default_rng(11)
    wood = bark(assets)
    greens = [plain(f"leaf{i}", c, 0.38, 0.45) for i, c in enumerate(
        [(0.060, 0.125, 0.022), (0.085, 0.160, 0.028), (0.045, 0.100, 0.020), (0.120, 0.170, 0.030)])]
    leaves = [leaf_mesh(g) for g in greens]
    hang = np.array([EYE.x, EYE.y, 0.640])
    along = np.array([-0.62, 0.78, 0.0])  # across the picture
    bough = [hang + along * s + np.array([0, 0, z]) for s, z in
             [(-1.5, 0.20), (-1.0, 0.085), (-0.5, 0.045), (-0.15, 0.020), (0.15, 0.024), (0.5, 0.055), (0.95, 0.060), (1.5, 0.17)]]
    main = limb("bough", bough, [0.050, 0.043, 0.036, 0.030, 0.028, 0.023, 0.017, 0.010], wood, rng)

    def leaf(at, out):
        ob = bpy.data.objects.new("leaf", leaves[rng.integers(len(leaves))])
        size = rng.uniform(0.045, 0.078)
        y = Vector(out + rng.normal(0, 0.45, 3) + (0, 0, -0.35)).normalized()
        z = Vector(rng.normal(0, 0.5, 3) + (0, 0, 1.0))
        x = y.cross(z).normalized()
        ob.matrix_world = Matrix.Translation(at) @ Matrix((x, y, x.cross(y))).transposed().to_4x4() @ Matrix.Scale(size, 4)
        bpy.context.collection.objects.link(ob)

    count = 0
    for i in np.linspace(10, len(main) - 8, 34).astype(int):
        start = main[i]
        near = abs(np.dot(start - hang, along)) < 0.16
        for _ in range(1 if near else 2):
            out = along * rng.uniform(-0.5, 0.8) + np.array([0.78, 0.62, 0]) * rng.uniform(-1, 0.55)
            out += np.array([0, 0, rng.uniform(0.35, 1.0) if near else rng.uniform(-0.12, 0.95)])
            out /= np.linalg.norm(out)
            length = rng.uniform(0.12, 0.34)
            bend = rng.normal(0, 0.05, 3)
            tip = start + out * length + (0, 0, -0.10 * length)
            twig = limb(f"twig{count}", [start, start + out * length * 0.5 + bend, tip], [0.0052, 0.0034, 0.0014], wood, rng, around=10)
            count += 1
            for k in np.linspace(len(twig) * 0.25, len(twig) - 1, int(length / 0.021)).astype(int):
                side = np.cross(out, (0, 0, 1)) * rng.choice([-1, 1])
                leaf(twig[k], out * 0.5 + side * 0.9)
            leaf(twig[-1], out)


def string():
    """Hangs a twisted cord from the bough: through the eyelet, up and round the branch."""
    cord = plain("cord", (0.42, 0.33, 0.20), 0.85)
    top, r = 0.664, 0.0335
    along = Vector((-0.62, 0.78, 0))
    across = Vector((0.78, 0.62, 0))
    centre = Vector((EYE.x, EYE.y, top))
    eye = Vector((EYE.x, EYE.y, EYE.z + 0.0032))  # cord rests under the top of the ring
    paths = []
    knot = eye + Vector((0, 0, 0.028))
    # Loop through the ring (its hole faces along y).
    loop = [knot + Vector((0.0006, 0, 0))]
    for a in np.linspace(0.35, 2 * math.pi - 0.35, 30):
        loop.append(eye + Vector((0, 0.0085 * math.sin(a), 0.0105 + 0.0115 * math.cos(a))))
    paths.append(loop + [knot - Vector((0.0006, 0, 0))])
    paths.append([knot + Vector((0, 0, z)) for z in np.linspace(0, top - r - knot.z, 30)])
    for shift in (-0.0028, 0.0006, 0.0040):
        paths.append([centre + along * (shift + 0.0008 * math.sin(a)) + r * (math.cos(a) * across + math.sin(a) * Vector((0, 0, 1)))
                      for a in np.linspace(0, 2 * math.pi, 60)])
    for base in (knot, Vector((EYE.x, EYE.y, top - r - 0.004))):
        for turn in range(4):
            paths.append([base + Vector((0.0024 * math.cos(a), 0.0024 * math.sin(a), 0.0019 * (turn - 1.5) + 0.0003 * a))
                          for a in np.linspace(0, 2 * math.pi, 16)])
    # Each path becomes three twisted strands.
    for path in paths:
        p = [Vector(q) for q in path]
        dist = 0.0
        strands = [[], [], []]
        dense = []
        for a, b in zip(p[:-1], p[1:]):
            m = max(1, int((b - a).length / 0.0007))
            dense += [a.lerp(b, i / m) for i in range(m)]
        dense.append(p[-1])
        for i, q in enumerate(dense):
            d = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)]).normalized()
            u = d.cross(Vector((0.31, 0.9, 0.2))).normalized()
            w = d.cross(u)
            for s in range(3):
                th = 2 * math.pi * (dist / 0.0085 + s / 3)
                strands[s].append(q + 0.00082 * (math.cos(th) * u + math.sin(th) * w))
            if i + 1 < len(dense):
                dist += (dense[i + 1] - q).length
        for strand in strands:
            curve = bpy.data.curves.new("cord", "CURVE")
            curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", 0.00088, 3
            line = curve.splines.new("POLY")
            line.points.add(len(strand) - 1)
            for pt, q in zip(line.points, strand):
                pt.co = (*q, 1)
            curve.materials.append(cord)
            bpy.context.collection.objects.link(bpy.data.objects.new("cord", curve))


def seed():
    """Fills the bowl with sunflower hearts."""
    from_bowl = (-0.007, 0.0, 0.1455)
    husk = [plain("heart", (0.52, 0.40, 0.24), 0.5), plain("seed", (0.045, 0.040, 0.036), 0.45)]
    rng = random.Random(4)
    kinds = []
    for m, size in zip(husk, ((0.0024, 0.0046, 0.0016), (0.0028, 0.0058, 0.0019))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10)
        ob = bpy.context.object
        for v in ob.data.vertices:
            v.co.x *= size[0] * (1 - 0.35 * v.co.y)
            v.co.y *= size[1]
            v.co.z *= size[2]
        ob.data.materials.append(m)
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
        kinds.append(ob.data)
        bpy.data.objects.remove(ob)
    for _ in range(620):
        r, a = math.sqrt(rng.random()), rng.uniform(0, 6.283)
        x, y = 0.029 * r * math.cos(a), 0.033 * r * math.sin(a)
        ob = bpy.data.objects.new("seed", kinds[rng.random() < 0.22])
        ob.location = (from_bowl[0] + x, y, from_bowl[2] + 0.006 * (1 - r * r) + rng.uniform(-0.005, 0.003))
        ob.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.6, 0.6), rng.uniform(0, 6.28))
        bpy.context.collection.objects.link(ob)


def scene(assets, model):
    """Assembles everything except the camera."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=str(model), global_scale=MM)
    cat = bpy.context.object
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-7)
    bpy.ops.object.mode_set(mode="OBJECT")
    cat.data.polygons.foreach_set("use_smooth", [True] * len(cat.data.polygons))
    cat.data.materials.clear()
    cat.data.materials.append(stone())
    tree(assets)
    string()
    seed()

    world = bpy.data.worlds.new("garden")
    bpy.context.scene.world = world
    world.use_nodes = True
    t = world.node_tree
    env = t.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(assets / "garden.hdr"))
    turn = t.nodes.new("ShaderNodeMapping")
    turn.name = "turn"
    t.links.new(t.nodes.new("ShaderNodeTexCoord").outputs["Generated"], turn.inputs["Vector"])
    t.links.new(turn.outputs["Vector"], env.inputs["Vector"])
    t.links.new(env.outputs["Color"], t.nodes["Background"].inputs["Color"])

    # A large soft light from the camera's left, like open sky through a gap in the leaves.
    lamp = bpy.data.lights.new("sky-gap", "AREA")
    lamp.energy, lamp.size, lamp.color = 16, 0.9, (1.0, 0.95, 0.86)
    ob = bpy.data.objects.new("sky-gap", lamp)
    ob.location = (0.35, 1.5, 1.05)
    ob.rotation_euler = (Vector((0, 0, 0.3)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    bpy.context.collection.objects.link(ob)


def shoot(name, draft, out):
    """Sets up the camera for one shot and renders it."""
    direction, distance, target, lens, stop, size, turn = SHOTS[name]
    s = bpy.context.scene
    cam = bpy.data.cameras.new(name)
    ob = bpy.data.objects.new(name, cam)
    target = Vector(target)
    ob.location = target + Vector(direction).normalized() * distance
    ob.rotation_euler = (target - ob.location).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(ob)
    s.camera = ob
    cam.lens, cam.sensor_width = lens, 36
    cam.dof.use_dof = True
    cam.dof.focus_distance = distance - 0.055
    cam.dof.aperture_fstop = stop
    s.world.node_tree.nodes["turn"].inputs["Rotation"].default_value = (0, 0, math.radians(turn))
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    s.cycles.device = "GPU"
    s.cycles.samples = 48 if draft else 256
    s.cycles.use_denoising = True
    s.cycles.sample_clamp_indirect = 8
    s.render.resolution_x, s.render.resolution_y = size
    s.render.resolution_percentage = 45 if draft else 100
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.25
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 93
    s.render.filepath = str(out / f"{name}.jpg")
    bpy.ops.render.render(write_still=True)


def main():
    """Renders the requested shots, or all of them."""
    args = sys.argv[1:]
    draft = "--draft" in args
    args = [a for a in args if a != "--draft"]
    assets = Path(args[0]).resolve()
    out = assets if draft else ROOT / "renders"
    scene(assets, ROOT / "models" / "cat-feeder-master.stl")
    for name in args[1:] or SHOTS:
        shoot(name, draft, out)


if __name__ == "__main__":
    main()
