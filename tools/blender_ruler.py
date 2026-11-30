"""3D modeldən piksel-art: Blender (bpy) ilə hökmdar modeli qurulur, ayaqlar animasiya edilir,
yandan 32x32 render olunur, sonra rənglər palitraya salınır və kontur əlavə olunur.
İşlətmək: python3 tools/blender_ruler.py   (pip install bpy tələb edir)
"""
import math
import sys
from pathlib import Path

import bpy
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from hand_ruler import PAL, outline  # eyni palitra və kontur – ədalətli müqayisə üçün

SIZE = 32
OUT = ROOT / "assets" / "compare"
TMP = OUT / "_raw"


def srgb_to_lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def mat(name, key):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    r, g, b = PAL[key]
    bsdf.inputs["Base Color"].default_value = (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    return m


def add(kind, name, loc, scale=(1, 1, 1), rot=(0, 0, 0), material=None, parent=None, **kw):
    fn = {"cube": bpy.ops.mesh.primitive_cube_add, "cyl": bpy.ops.mesh.primitive_cylinder_add,
          "sphere": bpy.ops.mesh.primitive_uv_sphere_add, "cone": bpy.ops.mesh.primitive_cone_add}[kind]
    fn(location=loc, rotation=[math.radians(a) for a in rot], **kw)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    if material:
        o.data.materials.append(material)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = {k: mat(k, v) for k, v in
         {"gold": "G", "skin": "S", "hair": "h", "cape": "C", "tunic": "T", "belt": "L",
          "pants": "p", "boot": "o", "eye": "k", "wood": "w"}.items()}

    root = bpy.data.objects.new("root", None)
    bpy.context.collection.objects.link(root)

    # Ayaqlar – hər biri omba nöqtəsindən fırlanır
    legs = {}
    for side, y in (("front", -0.09), ("back", 0.09)):
        bpy.ops.object.empty_add(location=(0, y, 0.78))
        hip = bpy.context.active_object
        hip.parent = root
        add("cyl", f"leg_{side}", (0, y, 0.43), (0.085, 0.085, 0.35), material=M["pants"], parent=hip, vertices=12)
        add("cube", f"boot_{side}", (0.05, y, 0.06), (0.14, 0.08, 0.06), material=M["boot"], parent=hip)
        legs[side] = hip

    add("cube", "torso", (0, 0, 1.08), (0.17, 0.15, 0.3), material=M["tunic"], parent=root)
    add("cube", "belt", (0, 0, 0.86), (0.18, 0.16, 0.035), material=M["belt"], parent=root)
    add("sphere", "head", (0.02, 0, 1.56), (0.19, 0.19, 0.2), material=M["skin"], parent=root, segments=16, ring_count=8)
    add("sphere", "hair", (-0.09, 0, 1.63), (0.15, 0.2, 0.17), material=M["hair"], parent=root, segments=16, ring_count=8)
    add("sphere", "eye", (0.13, -0.15, 1.58), (0.03, 0.03, 0.035), material=M["eye"], parent=root, segments=8, ring_count=4)
    add("cyl", "crown", (0, 0, 1.78), (0.17, 0.17, 0.06), material=M["gold"], parent=root, vertices=12)
    for i, a in enumerate((0, 120, 240)):
        add("cone", f"spike{i}", (0.13 * math.cos(math.radians(a)), 0.13 * math.sin(math.radians(a)), 1.88),
            (0.05, 0.05, 0.07), material=M["gold"], parent=root, vertices=6)
    add("cube", "cape", (-0.27, 0.05, 0.9), (0.09, 0.17, 0.52), rot=(0, -16, 0), material=M["cape"], parent=root)
    add("cube", "arm", (0.17, -0.17, 1.1), (0.06, 0.06, 0.2), rot=(0, -25, 0), material=M["tunic"], parent=root)
    add("sphere", "hand", (0.31, -0.2, 0.98), (0.06, 0.06, 0.06), material=M["skin"], parent=root, segments=8, ring_count=4)
    add("cyl", "scepter", (0.34, -0.2, 1.1), (0.025, 0.025, 0.55), material=M["wood"], parent=root, vertices=8)
    add("sphere", "orb", (0.34, -0.2, 1.68), (0.07, 0.07, 0.07), material=M["gold"], parent=root, segments=8, ring_count=4)

    # İşıq: yuxarı-ön-sağdan günəş + zəif ətraf işıq
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(-30), math.radians(-40)))
    bpy.context.active_object.data.energy = 6
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    bpy.context.scene.world = world

    # Ortoqrafik kamera – yandan
    bpy.ops.object.camera_add(location=(0, -10, 1.0), rotation=(math.radians(90), 0, 0))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.05
    bpy.context.scene.camera = cam

    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 32
    sc.cycles.device = "CPU"
    sc.cycles.pixel_filter_type = "BOX"
    sc.cycles.filter_width = 0.01           # kənar hamarlanmasın – kəskin piksellər
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    return root, legs


# (ön ayaq bucağı, arxa ayaq bucağı, bədən qalxması) – əl ilə çəkilmiş variantla eyni ritm
POSES = [(28, -28, 0.0), (8, -8, 0.06), (-28, 28, 0.0), (-8, 8, 0.06)]


def quantize(img):
    """Hər pikseli palitranın ən yaxın rənginə salır (toon görünüşü)."""
    cols = list(PAL.values())
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a < 128:
                px[x, y] = (0, 0, 0, 0)
                continue
            best = min(cols, key=lambda c: (c[0] - r) ** 2 * 2 + (c[1] - g) ** 2 * 4 + (c[2] - b) ** 2 * 3)
            px[x, y] = (*best, 255)
    return img


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    root, legs = build()
    frames = []
    for i, (fa, ba, lift) in enumerate(POSES):
        legs["front"].rotation_euler = (0, math.radians(-fa), 0)
        legs["back"].rotation_euler = (0, math.radians(-ba), 0)
        root.location.z = lift
        path = TMP / f"f{i}.png"
        bpy.context.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        f = quantize(Image.open(path).convert("RGBA"))
        outline(f)
        frames.append(f)

    sheet = Image.new("RGBA", (SIZE * 4, SIZE), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.alpha_composite(f, (SIZE * i, 0))
    sheet.save(OUT / "blender_walk_sheet.png")
    gif = []
    for f in frames:
        c = Image.new("RGBA", (256, 256), (40, 46, 66, 255))
        c.alpha_composite(f.resize((256, 256), Image.NEAREST))
        gif.append(c.convert("RGB"))
    gif[0].save(OUT / "blender_walk.gif", save_all=True, append_images=gif[1:], duration=150, loop=0)
    for p in TMP.iterdir():
        p.unlink()
    TMP.rmdir()
    print("ok")


if __name__ == "__main__":
    main()
