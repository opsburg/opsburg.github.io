"""Low-poly modelling helpers for the Opsburg scenes.

Blender space: +X right, -Y toward the viewer, +Z up. The glTF exporter turns that into three.js space
(+X right, +Y up, +Z toward the viewer), so a building's front is its -Y side.

Every asset is one mesh with a material slot per palette name. Faces stay flat: the site shades them from
screen-space derivatives, so no normals are exported and vertices are shared.
"""

import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# Preview colours only: the site replaces every material by name with its own (src/components/scene/kit.ts).
PALETTE = {
    "brass": (0xC9952A, 0.75, 0.35),
    "copper": (0xB4642E, 0.6, 0.45),
    "verdigris": (0x2F8A78, 0.3, 0.6),
    "iron": (0x2B2F38, 0.5, 0.6),
    "wall": (0x6A5443, 0.1, 0.8),
    "wallDark": (0x4A3A2E, 0.1, 0.8),
    "stone": (0x8A7B68, 0.1, 0.85),
    "timber": (0x3A2C22, 0.1, 0.8),
    "rock": (0x4B5262, 0.1, 0.9),
    "rockDark": (0x2C3140, 0.1, 0.9),
    "grass": (0x4D6B3C, 0.1, 0.9),
    "leaf": (0x3C5A3A, 0.1, 0.9),
    "cobble": (0x6B6259, 0.1, 0.9),
    "cream": (0xF6ECD3, 0.1, 0.6),
    "dark": (0x0A1E35, 0.1, 0.8),
    # Lit from inside: unlit on the site
    "window": (0xF1D27A, 0.0, 1.0),
    "lamp": (0xFFD98A, 0.0, 1.0),
    "clock": (0xF6ECD3, 0.0, 1.0),
    "eye": (0x8FBBE2, 0.0, 1.0),
    # The boiler's tank: the site gives each one its own material, so a struck boiler can go dark
    "engine": (0xC9952A, 0.7, 0.35),
}
EMISSIVE = {"window", "lamp", "clock", "eye"}

TAU = math.tau


def srgb(hex_value):
    """sRGB hex to the linear floats Blender's shaders expect."""
    channel = lambda v: ((v / 255) / 12.92) if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4
    return (channel(hex_value >> 16 & 255), channel(hex_value >> 8 & 255), channel(hex_value & 255), 1.0)


def material(name):
    """A preview material: the palette colour times the baked vertex colour."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    color, metallic, roughness = PALETTE[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if name in EMISSIVE:
        bsdf.inputs["Base Color"].default_value = srgb(color)
        bsdf.inputs["Emission Color"].default_value = srgb(color)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    else:
        attribute = nodes.new("ShaderNodeVertexColor")
        attribute.layer_name = "Col"
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["A"].default_value = srgb(color)
        links.new(attribute.outputs["Color"], mix.inputs["B"])
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    mat.diffuse_color = srgb(color)
    return mat


def xform(at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.Translation(at) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


class Shape:
    """Collects geometry for one mesh. Sizes are full widths, `at` is the centre of the base unless noted."""

    def __init__(self, name, seed=1):
        self.name = name
        self.bm = bmesh.new()
        self.slots = []
        self.rng = random.Random(seed)

    def slot(self, mat):
        if mat not in self.slots:
            self.slots.append(mat)
        return self.slots.index(mat)

    def _paint(self, verts, mat):
        index = self.slot(mat)
        for face in {f for v in verts for f in v.link_faces}:
            face.material_index = index

    def box(self, sx, sy, sz, at=(0, 0, 0), mat="wall", rot=(0, 0, 0), top=1.0):
        """A box standing on `at`. top < 1 tapers it toward the top."""
        m = xform(at, rot) @ Matrix.Translation((0, 0, sz / 2)) @ Matrix.Diagonal((sx, sy, sz, 1))
        verts = bmesh.ops.create_cube(self.bm, size=1.0, matrix=Matrix.Identity(4))["verts"]
        if top != 1.0:
            for v in verts:
                if v.co.z > 0:
                    v.co.x *= top
                    v.co.y *= top
        bmesh.ops.transform(self.bm, matrix=m, verts=verts)
        self._paint(verts, mat)
        return verts

    def cyl(self, r, h, at=(0, 0, 0), mat="wall", segs=10, r2=None, rot=(0, 0, 0), caps=True, phase=0.0):
        """A cylinder or cone standing on `at`: radius r at the base, r2 at the top (0 for a point).
        Its corners sit at phase + k * 360 / segs degrees, so with phase 0 a ten-sided drum has a flat face toward -Y."""
        return self.lathe([(r, 0), (r if r2 is None else r2, h)], at, mat, segs, rot, phase=phase, caps=caps)

    def lathe(self, profile, at=(0, 0, 0), mat="brass", segs=12, rot=(0, 0, 0), scale=(1, 1, 1), phase=0.0, caps=True):
        """Revolves (radius, height) points around Z, traced from the bottom up along the outside.
        A radius of 0 closes the end to a point. caps=False leaves the ends open, for a profile that closes on itself."""
        m = xform(at, rot, scale)
        rings = []
        for radius, z in profile:
            if radius <= 1e-6:
                rings.append([self.bm.verts.new(m @ Vector((0, 0, z)))])
            else:
                rings.append(
                    [
                        self.bm.verts.new(m @ Vector((math.cos(phase + TAU * i / segs) * radius, math.sin(phase + TAU * i / segs) * radius, z)))
                        for i in range(segs)
                    ]
                )
        index = self.slot(mat)
        for lower, upper in zip(rings, rings[1:]):
            for i in range(segs):
                j = (i + 1) % segs
                if len(lower) == 1 and len(upper) == 1:
                    continue
                if len(lower) == 1:
                    face = self.bm.faces.new((lower[0], upper[j], upper[i]))
                elif len(upper) == 1:
                    face = self.bm.faces.new((lower[i], lower[j], upper[0]))
                else:
                    face = self.bm.faces.new((lower[i], lower[j], upper[j], upper[i]))
                face.material_index = index
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            if caps and len(ring) > 1:
                face = self.bm.faces.new(ring[::-1] if flip else ring)
                face.material_index = index
        return [v for ring in rings for v in ring]

    def ball(self, r, at=(0, 0, 0), mat="brass", segs=10, rings=6, scale=(1, 1, 1), rot=(0, 0, 0)):
        """A sphere centred on `at`."""
        profile = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
        profile[0] = (0, -r)
        profile[-1] = (0, r)
        return self.lathe(profile, at, mat, segs, rot, scale)

    def ico(self, r, at=(0, 0, 0), mat="rock", subdiv=1, scale=(1, 1, 1), rot=(0, 0, 0), jitter=0.0):
        """A faceted blob centred on `at`."""
        verts = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=r, matrix=Matrix.Identity(4))["verts"]
        for v in verts:
            v.co *= 1 + (self.rng.random() - 0.5) * 2 * jitter
        bmesh.ops.transform(self.bm, matrix=xform(at, rot, scale), verts=verts)
        self._paint(verts, mat)
        return verts

    def torus(self, radius, tube, at=(0, 0, 0), mat="brass", segs=16, tube_segs=6, rot=(0, 0, 0), arc=TAU):
        """A ring lying flat (around Z), centred on `at`."""
        m = xform(at, rot)
        closed = arc >= TAU - 1e-6
        count = segs if closed else segs + 1
        rings = []
        for i in range(count):
            a = arc * i / segs
            rings.append(
                [
                    self.bm.verts.new(
                        m
                        @ Vector(
                            (
                                math.cos(a) * (radius + tube * math.cos(TAU * j / tube_segs)),
                                math.sin(a) * (radius + tube * math.cos(TAU * j / tube_segs)),
                                tube * math.sin(TAU * j / tube_segs),
                            )
                        )
                    )
                    for j in range(tube_segs)
                ]
            )
        index = self.slot(mat)
        for i in range(count if closed else count - 1):
            a, b = rings[i], rings[(i + 1) % count]
            for j in range(tube_segs):
                k = (j + 1) % tube_segs
                self.bm.faces.new((a[j], b[j], b[k], a[k])).material_index = index
        return [v for ring in rings for v in ring]

    def poly(self, points, mat):
        """One flat face from points in order (counter-clockwise seen from outside)."""
        face = self.bm.faces.new([self.bm.verts.new(p) for p in points])
        face.material_index = self.slot(mat)
        return list(face.verts)

    def prism(self, outline, depth, at=(0, 0, 0), mat="wall", rot=(0, 0, 0)):
        """Extrudes an (x, z) outline along +Y by `depth`, starting at `at`. Outline counter-clockwise seen from -Y."""
        m = xform(at, rot)
        front = [self.bm.verts.new(m @ Vector((x, 0, z))) for x, z in outline]
        back = [self.bm.verts.new(m @ Vector((x, depth, z))) for x, z in outline]
        index = self.slot(mat)
        self.bm.faces.new(front).material_index = index
        self.bm.faces.new(back[::-1]).material_index = index
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            self.bm.faces.new((front[j], front[i], back[i], back[j])).material_index = index
        return front + back

    def pipe(self, points, r, mat="copper", segs=6):
        """A tube through the points, with a mitred ring at every bend."""
        points = [Vector(p) for p in points]
        rings = []
        up = Vector((0, 0, 1))
        for i, p in enumerate(points):
            before = (p - points[i - 1]).normalized() if i > 0 else None
            after = (points[i + 1] - p).normalized() if i < len(points) - 1 else None
            direction = ((before or after) + (after or before)).normalized()
            side = direction.cross(up)
            if side.length < 1e-4:
                side = direction.cross(Vector((1, 0, 0)))
            side.normalize()
            other = side.cross(direction).normalized()
            # Widen the ring at a bend so the tube keeps its radius on both legs
            widen = 1.0
            if before and after:
                widen = 1 / max(0.5, math.cos(before.angle(after) / 2))
            rings.append([self.bm.verts.new(p + (side * math.cos(TAU * j / segs) + other * math.sin(TAU * j / segs)) * r * widen) for j in range(segs)])
        index = self.slot(mat)
        for a, b in zip(rings, rings[1:]):
            for j in range(segs):
                k = (j + 1) % segs
                self.bm.faces.new((a[k], a[j], b[j], b[k])).material_index = index
        self.bm.faces.new(rings[0]).material_index = index
        self.bm.faces.new(rings[-1][::-1]).material_index = index
        return [v for ring in rings for v in ring]

    def gable(self, sx, sy, h, at=(0, 0, 0), mat="verdigris", overhang=0.12, ridge="x", wall="wall", thick=0.07):
        """A pitched roof on a sx by sy footprint whose walls end at `at`. ridge: the axis the ridge runs along.
        Two slabs that pass over the wall tops and dip below them at the eaves, and the gable ends in `wall`."""
        x, y, z = at
        along, across = (sx, sy) if ridge == "x" else (sy, sx)
        half = across / 2
        slope = h / half
        eave = half + overhang
        drop = -slope * overhang
        length = along + overhang * 2
        left = [(-eave, drop), (0, h), (0, h + thick), (-eave, drop + thick)]
        right = [(0, h), (eave, drop), (eave, drop + thick), (0, h + thick)]
        end = [(-half, 0), (half, 0), (0, h)]
        if ridge == "x":
            turn = (0, 0, -math.pi / 2)
            verts = self.prism(left, length, (x - length / 2, y, z), mat, turn) + self.prism(right, length, (x - length / 2, y, z), mat, turn)
            if wall:
                self.prism(end, along, (x - along / 2, y, z), wall, turn)
        else:
            verts = self.prism(left, length, (x, y - length / 2, z), mat) + self.prism(right, length, (x, y - length / 2, z), mat)
            if wall:
                self.prism(end, along, (x, y - along / 2, z), wall)
        return verts

    def pyramid(self, sx, sy, h, at=(0, 0, 0), mat="brass", top=0.0):
        return self.box(sx, sy, h, at, mat, top=max(top, 1e-4))

    def window(self, w, h, at, facing=0.0, arched=True, frame="stone", pane="window", sill=True, depth=0.03):
        """A lit window on a wall. at: the bottom centre on the wall's surface. facing: 0 looks toward -Y, pi/2 toward +X."""
        m = Matrix.Translation(at) @ Matrix.Rotation(facing, 4, "Z")
        border = 0.045

        def outline(width, height, y, inset=0.0):
            points = [(-width / 2, inset), (width / 2, inset)]
            if arched:
                rise = width / 2
                for i in range(7):
                    a = math.pi * i / 6
                    points.append((math.cos(a) * width / 2, height - rise + math.sin(a) * rise))
            else:
                points += [(width / 2, height), (-width / 2, height)]
            return [m @ Vector((px, y, pz)) for px, pz in points]

        # The frame is a plate behind the pane, a little larger; the pane sits proud of it
        self.poly(outline(w + border * 2, h + border, -depth * 0.5, -0.0), frame)
        self.poly(outline(w, h, -depth, border * 0.2), pane)
        if sill:
            self.box(w + border * 3, depth * 3, border, m @ Vector((0, -depth, -border)), frame, rot=(0, 0, facing))

    def disc(self, r, at, facing=0.0, mat="clock", segs=12):
        """A flat disc on a wall, looking along `facing` (0 is -Y)."""
        m = Matrix.Translation(at) @ Matrix.Rotation(facing, 4, "Z")
        return self.poly([m @ Vector((math.cos(TAU * i / segs) * r, 0, math.sin(TAU * i / segs) * r)) for i in range(segs)], mat)

    def band(self, r_in, r_out, width, at=(0, 0, 0), mat="brass", segs=16, rot=(0, 0, 0), phase=0.0):
        """A flat ring with a square section, lying around Z and centred on `at`."""
        h = width / 2
        return self.lathe([(r_in, -h), (r_out, -h), (r_out, h), (r_in, h), (r_in, -h)], at, mat, segs, rot, phase=phase, caps=False)

    def strut(self, a, b, r, mat="iron", segs=4):
        return self.pipe([a, b], r, mat, segs)

    def transform(self, matrix):
        bmesh.ops.transform(self.bm, matrix=matrix, verts=self.bm.verts)
        return self

    def tessellate(self, max_edge):
        """Cuts long edges so the baked vertex shading has somewhere to live."""
        for _ in range(3):
            groups = {}
            for edge in self.bm.edges:
                cuts = math.ceil(edge.calc_length() / max_edge) - 1
                if cuts > 0:
                    groups.setdefault(min(cuts, 6), []).append(edge)
            if not groups:
                break
            cuts = max(groups)
            bmesh.ops.subdivide_edges(self.bm, edges=groups[cuts], cuts=cuts, use_grid_fill=True)
        return self

    def finish(self, collection, max_edge=None):
        """Turns the collected geometry into an object with a white vertex-colour layer."""
        if max_edge:
            self.tessellate(max_edge)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for name in self.slots:
            mesh.materials.append(material(name))
        layer = mesh.color_attributes.new("Col", "BYTE_COLOR", "POINT")
        for item in layer.data:
            item.color = (1, 1, 1, 1)
        mesh.color_attributes.active_color = layer
        mesh.color_attributes.render_color_index = 0
        obj = bpy.data.objects.new(self.name, mesh)
        collection.objects.link(obj)
        return obj


def empty(name, at, parent, collection):
    """A named point the site reads: where steam rises, where a lamp sits. Named parent__name, like every child."""
    obj = bpy.data.objects.new(f"{parent.name}__{name}", None)
    obj.empty_display_size = 0.2
    obj.location = at
    obj.parent = parent
    collection.objects.link(obj)
    return obj


def instance(source, name, collection, at=(0, 0, 0), rot_z=0.0, scale=1.0, parent=None):
    """A linked copy of an asset and its children, sharing the mesh data. Children are named name__child."""
    obj = source.copy()
    obj.name = name
    obj.location = at
    obj.rotation_euler = (0, 0, rot_z)
    obj.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    obj.parent = parent
    collection.objects.link(obj)
    for child in source.children:
        twin = child.copy()
        twin.name = f"{name}__{child.name.split('__')[-1]}"
        twin.parent = obj
        collection.objects.link(twin)
    return obj
