"""Builds the Opsburg models and exports them for the site.

    blender --background --factory-startup --python blender/build.py -- [--out public/models/opsburg.glb] [--preview DIR] [--only a,b]

Everything is generated: there is no .blend to keep. The same scene renders the previews.
"""

import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assets  # noqa: E402
import kit  # noqa: E402


def parse():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out")
    parser.add_argument("--preview")
    parser.add_argument("--only", default="")
    parser.add_argument("--sheet", default="", help="assets to render side by side into the preview folder")
    return parser.parse_args(argv)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("world")
    library = bpy.data.collections.new("library")
    stage = bpy.data.collections.new("stage")
    scene.collection.children.link(library)
    scene.collection.children.link(stage)
    return scene, library, stage


def family(obj):
    return [obj, *[child for child in obj.children_recursive if child.type == "MESH"]]


def bake_occlusion(scene, jobs, ground, floor=0.34, distance=1.6, samples=64):
    """Bakes ambient occlusion into vertex colours. jobs: (root, stands on the ground, extra objects that shade it).
    Each asset is baked alone, so the copies of it in a scene all share one shading."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.world.light_settings.distance = distance
    scene.render.bake.target = "VERTEX_COLORS"
    meshes = [o for o in scene.objects if o.type == "MESH"]
    for root, grounded, shaders in jobs:
        members = family(root)
        for o in meshes:
            o.hide_render = o not in members and o not in shaders
        ground.hide_render = not grounded
        for obj in members:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.bake(type="AO")
            layer = obj.data.color_attributes["Col"]
            for item in layer.data:
                v = floor + (1 - floor) * item.color[0] ** 0.85
                item.color = (v, v, v, 1)
    for o in meshes:
        o.hide_render = False
    ground.hide_render = True


def preview(scene, stage, path, show, eye, target, size=(1100, 900), night=False):
    """An EEVEE still of the given objects, lit like the site's day or night."""
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = path
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    world = scene.world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = kit.srgb(0x11294A if night else 0xA9CDE6)
    background.inputs["Strength"].default_value = 0.6 if night else 1.0
    camera = bpy.data.objects.get("preview_camera")
    if not camera:
        camera = bpy.data.objects.new("preview_camera", bpy.data.cameras.new("preview_camera"))
        stage.objects.link(camera)
        sun = bpy.data.objects.new("preview_sun", bpy.data.lights.new("preview_sun", "SUN"))
        sun.rotation_euler = (math.radians(52), 0, math.radians(-38))
        stage.objects.link(sun)
    bpy.data.objects["preview_sun"].data.energy = 1.2 if night else 3.2
    bpy.data.objects["preview_sun"].data.color = (0.75, 0.82, 1.0) if night else (1.0, 0.94, 0.83)
    camera.data.sensor_fit = "VERTICAL"
    camera.data.angle = math.radians(38)
    camera.location = eye
    camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    visible = {o for root in show for o in [root, *root.children_recursive]}
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = o not in visible
    bpy.ops.render.render(write_still=True)
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = False


# name: (builder, stands on the ground while baking)
LIBRARY = {
    "island": (assets.island, False),
    "clocktower": (assets.clocktower, True),
    "boiler_house": (assets.boiler_house, True),
    "factory": (assets.factory, True),
    "vault": (assets.vault, True),
    "houses": (assets.houses, True),
    "house_tall": (assets.house_tall, True),
    "house_low": (assets.house_low, True),
    "telegraph": (assets.telegraph, True),
    "mast": (assets.mast, True),
    "observatory": (assets.observatory, True),
    "spire": (assets.spire, True),
    "dock": (assets.dock, True),
    "gear": (assets.gear, False),
    "gear_small": (assets.gear_small, False),
    "airship": (assets.airship, False),
    "automaton": (assets.automaton, False),
    "tree": (assets.tree, True),
    "tree_round": (assets.tree_round, True),
    "lamp_post": (assets.lamp_post, True),
    "rock_a": (assets.rock_a, False),
    "rock_b": (assets.rock_b, False),
}

TOP = 0.5  # every island's grass is at this height on the site


def compose_hero(collection, lib):
    """The home page's city, laid out here so the island, its lanes and its buildings agree.
    Positions are in the site's axes: x to the right, z toward the viewer."""
    root = bpy.data.objects.new("hero", None)
    collection.objects.link(root)
    ground = assets.hero_island(collection)
    ground.parent = root

    def put(asset, name, x, z, turn=0.0, scale=1.0, y=TOP):
        return kit.instance(lib[asset], f"hero_{name}", collection, (x, -z, y), turn, scale, root)

    low = assets.TERRACE
    put("clocktower", "clocktower", 0, 0)
    put("boiler_house", "boiler_a", -3.3, 1.2, 0.12)
    put("boiler_house", "boiler_b", 3.0, 1.6, -0.1)
    put("factory", "factory", -2.7, -2.5, 0.08)
    put("vault", "vault", 2.8, -2.5)
    put("mast", "mast", -0.9, -4.4)
    put("house_tall", "house_west", -5.0, -0.6, 0.5)
    put("house_tall", "house_east", 4.9, -1.0, -0.5)
    # The terrace: houses a level below the square
    put("houses", "houses", -2.7, 6.3, 0.08, y=low)
    put("house_low", "house_low", -0.65, 5.9, -0.12, y=low)
    for i, (x, z, y) in enumerate(
        [(-0.65, 2.7, TOP), (0.65, 2.7, TOP), (-0.2, 4.9, TOP), (1.5, 4.9, TOP), (-4.9, 2.6, TOP), (4.9, 2.9, TOP), (-1.4, -1.6, TOP), (1.6, -1.2, TOP), (-3.9, 7.4, low), (-0.9, 7.7, low)]
    ):
        put("lamp_post", f"lamp_{i}", x, z, y=y)
    for i, (x, z, s) in enumerate([(-5.3, -1.9, 1.3), (-4.2, -3.6, 1.6), (-2.0, -5.0, 1.5), (0.2, -5.4, 1.2), (4.0, -4.0, 1.6), (5.2, -2.3, 1.2), (-5.6, 0.9, 1.1)]):
        put("tree", f"tree_{i}", x, z, i * 1.3, s)
    for i, (x, z, s, y) in enumerate([(-3.9, 3.6, 1.2, TOP), (3.9, 4.2, 1.1, TOP), (5.6, 0.8, 1.3, TOP), (0.9, -4.6, 1.4, TOP), (-4.1, 5.3, 1.0, low)]):
        put("tree_round", f"round_{i}", x, z, i * 2.1, s, y=y)
    # The gears on the rock face turn: the site finds them by name
    put("gear", "gear", 1.6, 5.4, y=-2.4)
    put("gear_small", "gear_small", 3.72, 5.4, y=-0.72)
    return root, ground


def sheet(scene, stage, roots, path):
    """A few assets side by side, close up."""
    x = 0.0
    for root in roots:
        width = max(root.dimensions.x, root.dimensions.y, 1.0) + 0.8
        root.location = (x + width / 2, 0, 0)
        x += width
    bpy.context.view_layer.update()
    preview(scene, stage, path, roots, (x / 2 + x * 0.25, -x * 1.05 - 3, x * 0.42 + 1.5), (x / 2, 0, 0.9), size=(1700, 900))
    for root in roots:
        root.location = (0, 0, 0)


def export(path):
    """Writes the library collection as one .glb: no normals (the site shades flat), no UVs, vertex colours as baked."""
    view_layer = bpy.context.view_layer
    view_layer.active_layer_collection = view_layer.layer_collection.children["library"]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_active_collection=True,
        export_normals=False,
        export_texcoords=False,
        export_tangents=False,
        export_materials="EXPORT",
        export_vertex_color="ACTIVE",
        export_all_vertex_colors=False,
        export_active_vertex_color_when_no_material=True,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_cameras=False,
        export_lights=False,
        export_apply=False,
        export_yup=True,
    )


def main():
    args = parse()
    scene, library, stage = reset()
    only = {name for name in args.only.split(",") if name}
    lib = {name: builder(library) for name, (builder, _) in LIBRARY.items() if not only or name in only}

    plane = bpy.data.meshes.new("bake_ground")
    plane.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("bake_ground", plane)
    stage.objects.link(ground)
    ground.hide_render = True
    bake_occlusion(scene, [(lib[name], LIBRARY[name][1], []) for name in lib], ground)

    hero = None
    if not only:
        hero, hero_ground = compose_hero(library, lib)
        bpy.context.view_layer.update()
        bake_occlusion(scene, [(hero_ground, False, [o for o in hero.children_recursive if o.type == "MESH"])], ground)

    count = lambda root: sum(len(o.data.polygons) for o in family(root))
    print("TRIANGLES", {name: count(root) for name, root in lib.items()})
    if hero:
        print("HERO TRIANGLES", sum(len(o.data.polygons) for o in hero.children_recursive if o.type == "MESH"), "OBJECTS", len(hero.children_recursive))

    if args.out:
        export(args.out)

    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        if args.sheet:
            sheet(scene, stage, [lib[name] for name in args.sheet.split(",")], os.path.join(args.preview, "sheet.png"))
        if hero:
            # The site's wide layout: fov 38, 32 away, the city two thirds of the way across
            shift = 0.34 * math.tan(math.radians(19)) * 32 * 1.6
            for name, night in (("hero_day", False), ("hero_night", True)):
                preview(scene, stage, os.path.join(args.preview, f"{name}.png"), [hero], (-shift + 1, -32, 6.5), (-shift, 0, 1.2), size=(1440, 900), night=night)


main()
