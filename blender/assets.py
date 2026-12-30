"""The buildings, machines and islands of Opsburg, as low-poly meshes.

Each builder returns the asset's root object, standing on z = 0 with its front toward -Y. Moving parts
(clock hands, propellers, the automaton's ring) are child objects, and so are the empties the site reads
for positions. Names are the contract with the site: `piece` and `part` in src/components/scene/kit.ts.
"""

import math

from mathutils import Matrix, Vector

from kit import TAU, Shape, empty

HALF = math.pi / 2


# ---------------------------------------------------------------- rock and islands


def rock_mass(shape, radius, depth, at=(0, 0, 0), segs=12, levels=7, mat="rock", dark="rockDark", lean=(0.0, 0.0)):
    """Faceted rock hanging from a flat top at `at`, tapering to a point `depth` below."""
    rng = shape.rng
    bm = shape.bm
    x0, y0, z0 = at
    rings = []
    for level in range(levels):
        f = level / levels
        profile = (1 - f) ** 0.85 * (1 + 0.1 * math.sin(f * 9 + radius))
        ring = []
        for i in range(segs):
            a = TAU * (i + (0.5 if level % 2 else 0)) / segs + (rng.random() - 0.5) * 0.3
            r = radius * profile * (1 + (rng.random() - 0.5) * (0.1 + 0.35 * f)) if level else radius
            z = -depth * f**1.15 + ((rng.random() - 0.5) * depth * 0.06 if level else 0)
            ring.append(bm.verts.new((x0 + lean[0] * f + math.cos(a) * r, y0 + lean[1] * f + math.sin(a) * r, z0 + z)))
        rings.append(ring)
    apex = bm.verts.new((x0 + lean[0], y0 + lean[1], z0 - depth))
    light, shade = shape.slot(mat), shape.slot(dark)
    for level, (upper, lower) in enumerate(zip(rings, rings[1:])):
        # The lower ring is half a step ahead on odd levels: pick the diagonal that keeps the strip tidy
        shift = 0 if level % 2 == 0 else 1
        index = shade if level >= levels * 0.55 else light
        for i in range(segs):
            j = (i + 1) % segs
            if shift == 0:
                bm.faces.new((upper[i], lower[i], upper[j])).material_index = index
                bm.faces.new((upper[j], lower[i], lower[j])).material_index = index
            else:
                bm.faces.new((upper[i], lower[i], lower[j])).material_index = index
                bm.faces.new((upper[i], lower[j], upper[j])).material_index = index
    last = rings[-1]
    for i in range(segs):
        bm.faces.new((last[i], apex, last[(i + 1) % segs])).material_index = shade
    bm.faces.new(rings[0]).material_index = light
    return rings[0]


def turf(shape, radius, thick, at=(0, 0, 0), segs=12, mat="grass", wobble=0.06):
    """The grass cap: a slab a little wider than the rock, with an uneven rim."""
    rng = shape.rng
    x0, y0, z0 = at
    rim = [radius * (1.03 + (rng.random() - 0.5) * wobble) for _ in range(segs)]
    profile_top = [(x0 + math.cos(TAU * i / segs) * rim[i], y0 + math.sin(TAU * i / segs) * rim[i], z0 + thick) for i in range(segs)]
    profile_low = [(x0 + math.cos(TAU * i / segs) * rim[i] * 0.97, y0 + math.sin(TAU * i / segs) * rim[i] * 0.97, z0) for i in range(segs)]
    bm = shape.bm
    top = [bm.verts.new(p) for p in profile_top]
    low = [bm.verts.new(p) for p in profile_low]
    index = shape.slot(mat)
    bm.faces.new(top).material_index = index
    bm.faces.new(low[::-1]).material_index = index
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((low[i], low[j], top[j], top[i])).material_index = index


def island(collection, name="island", radius=1.0, depth=1.45, seed=7):
    """The generic island, one unit in radius: the site scales it. Its grass top is at z = 0."""
    shape = Shape(name, seed)
    rock_mass(shape, radius * 0.97, depth, (0, 0, -0.08), segs=11, levels=6)
    rock_mass(shape, radius * 0.42, depth * 0.55, (radius * 0.34, 0.12, -depth * 0.42), segs=7, levels=4, mat="rockDark")
    turf(shape, radius, 0.08, (0, 0, -0.08), segs=11)
    return shape.finish(collection)


# ---------------------------------------------------------------- the clocktower: the control plane


def clock_face(shape, r, at, facing):
    """A lit dial with a brass bezel and four dark ticks, looking along `facing` (0 is -Y)."""
    m = Matrix.Translation(at) @ Matrix.Rotation(facing, 4, "Z")
    shape.disc(r, at, facing, "clock", 16)
    shape.torus(r + 0.04, 0.07, m @ Vector((0, 0.0, 0)), "brass", segs=16, tube_segs=5, rot=(HALF, 0, facing))
    for i in range(4):
        a = TAU * i / 4
        inner = r * 0.8 - 0.07
        shape.box(0.05, 0.02, 0.14, m @ Vector((math.cos(a) * inner, -0.012, math.sin(a) * inner)), "dark", rot=(0, HALF - a, facing))


def clocktower(collection):
    shape = Shape("clocktower", 11)
    # Plinth
    shape.box(2.2, 2.2, 0.32, (0, 0, 0), "stone")
    shape.box(1.9, 1.9, 0.28, (0, 0, 0.32), "stone")
    base = 0.6
    shaft = 3.8
    shape.box(1.5, 1.5, shaft, (0, 0, base), "wall")
    for sx in (-1, 1):
        for sy in (-1, 1):
            shape.box(0.24, 0.24, shaft, (sx * 0.68, sy * 0.68, base), "stone")
    for z in (1.9, 3.15):
        shape.box(1.62, 1.62, 0.08, (0, 0, z), "stone")
    # Door and a lamp over it
    shape.window(0.5, 0.95, (0, -0.75, base), 0, frame="stone", pane="timber", sill=False)
    shape.box(0.1, 0.1, 0.1, (0, -0.82, base + 1.12), "lamp")
    # Slit windows up the shaft, front and sides
    for z in (2.15, 3.4):
        for x in (-0.25, 0.25):
            shape.window(0.2, 0.5, (x, -0.75, z), 0)
            shape.window(0.2, 0.5, (0.75, x, z), HALF)
            shape.window(0.2, 0.5, (-0.75, x, z), -HALF)
    top = base + shaft
    shape.box(1.95, 1.95, 0.14, (0, 0, top), "stone")
    shape.box(1.78, 1.78, 0.1, (0, 0, top + 0.14), "brass")
    # The clock stage, a dial on every side
    stage = top + 0.24
    shape.box(1.7, 1.7, 1.4, (0, 0, stage), "wallDark")
    for sx in (-1, 1):
        for sy in (-1, 1):
            shape.box(0.16, 0.16, 1.4, (sx * 0.8, sy * 0.8, stage), "brass")
    dial = stage + 0.7
    for facing, (dx, dy) in ((0, (0, -1)), (HALF, (1, 0)), (math.pi, (0, 1)), (-HALF, (-1, 0))):
        clock_face(shape, 0.55, (dx * 0.86, dy * 0.86, dial), facing)
        if facing != 0:
            m = Matrix.Translation((dx * 0.875, dy * 0.875, dial)) @ Matrix.Rotation(facing, 4, "Z")
            shape.box(0.05, 0.02, 0.4, m @ Vector((0, 0, 0)), "dark", rot=(0, 0.6, facing))
            shape.box(0.05, 0.02, 0.28, m @ Vector((0, 0, 0)), "dark", rot=(0, -1.9, facing))
    crown = stage + 1.4
    shape.box(1.98, 1.98, 0.12, (0, 0, crown), "brass")
    # The lantern: an open belfry with a light inside
    lantern = crown + 0.12
    for sx in (-1, 1):
        for sy in (-1, 1):
            shape.box(0.14, 0.14, 0.6, (sx * 0.62, sy * 0.62, lantern), "brass")
    shape.box(0.8, 0.8, 0.42, (0, 0, lantern + 0.06), "lamp")
    shape.box(1.6, 1.6, 0.1, (0, 0, lantern + 0.6), "brass")
    roof = lantern + 0.7
    shape.pyramid(1.75, 1.75, 1.7, (0, 0, roof), "verdigris")
    for sx in (-1, 1):
        for sy in (-1, 1):
            shape.cyl(0.09, 0.5, (sx * 0.74, sy * 0.74, roof), "brass", segs=5, r2=0.0)
    shape.ball(0.13, (0, 0, roof + 1.72), "brass", segs=6, rings=4)
    shape.cyl(0.04, 0.45, (0, 0, roof + 1.8), "brass", segs=4, r2=0.0)
    root = shape.finish(collection, max_edge=1.0)

    # Hands of the front dial: children that turn around the dial's axis (the site's z)
    for name, length, width in (("clocktower__hand_hour", 0.3, 0.07), ("clocktower__hand_minute", 0.44, 0.05)):
        hand = Shape(name)
        hand.box(width, 0.02, length, (0, 0, -0.03), "dark")
        obj = hand.finish(collection)
        obj.parent = root
        obj.location = (0, -0.9 if name.endswith("hour") else -0.925, dial)
    empty("top", (0, 0, roof + 2.25), root, collection)
    return root


# ---------------------------------------------------------------- houses


def house(shape, w, d, h, at=(0, 0, 0), body="wall", roof="verdigris", rise=None, chimney=False, door=True, floors=1):
    """A gabled house with its gable end on the street (-Y)."""
    x, y, z = at
    rise = rise or w * 0.6
    shape.box(w + 0.08, d + 0.08, 0.1, (x, y, z), "stone")
    shape.box(w, d, h, (x, y, z + 0.1), body)
    shape.gable(w, d, rise, (x, y, z + 0.1 + h), roof, overhang=0.09, ridge="y", wall=body)
    front = y - d / 2
    if door:
        shape.window(0.2, 0.42, (x - w * 0.2, front, z + 0.1), 0, frame="stone", pane="timber", sill=False)
        shape.window(0.18, 0.3, (x + w * 0.2, front, z + 0.3), 0)
    else:
        for dx in (-0.2, 0.2):
            shape.window(0.18, 0.3, (x + dx * w, front, z + 0.3), 0)
    for floor in range(1, floors):
        for dx in (-0.2, 0.2):
            shape.window(0.18, 0.3, (x + dx * w, front, z + 0.22 + floor * 0.6), 0)
    shape.window(0.15, 0.22, (x, front, z + 0.1 + h + rise * 0.16), 0, sill=False)
    side = 0.3 + (floors - 1) * 0.3
    shape.window(0.18, 0.3, (x + w / 2, y, z + side), HALF)
    shape.window(0.18, 0.3, (x - w / 2, y, z + side), -HALF)
    if chimney:
        shape.box(0.16, 0.16, rise * 0.75 + 0.3, (x + w * 0.27, y + d * 0.2, z + 0.1 + h), "stone")
        shape.box(0.2, 0.2, 0.05, (x + w * 0.27, y + d * 0.2, z + 0.4 + h + rise * 0.75), "copper")


def houses(collection):
    """Three houses in a row: where the city's people live."""
    shape = Shape("houses", 21)
    house(shape, 0.85, 0.9, 0.75, (-0.9, 0, 0), "wall", "verdigris", chimney=True)
    house(shape, 0.9, 1.0, 1.3, (0, 0.03, 0), "wallDark", "copper", floors=2)
    house(shape, 0.8, 0.85, 0.85, (0.88, -0.03, 0), "wall", "verdigris", door=False)
    return shape.finish(collection, max_edge=0.8)


def house_tall(collection):
    shape = Shape("house_tall", 22)
    house(shape, 1.0, 1.0, 1.55, (0, 0, 0), "wall", "verdigris", floors=2, chimney=True)
    return shape.finish(collection, max_edge=0.8)


def house_low(collection):
    shape = Shape("house_low", 23)
    house(shape, 1.1, 0.95, 0.7, (0, 0, 0), "wallDark", "copper", chimney=True)
    # A lean-to on the side
    shape.box(0.5, 0.7, 0.5, (0.8, 0.05, 0), "wall")
    shape.prism([(-0.27, 0), (0.3, 0), (0.3, 0.06), (-0.27, 0.36), (-0.27, 0.3)], 0.8, (0.8, -0.35, 0.5), "copper")
    shape.window(0.16, 0.24, (0.8, -0.3, 0.16), 0)
    return shape.finish(collection, max_edge=0.8)


# ---------------------------------------------------------------- boiler house: a compute node


def boiler_house(collection):
    shape = Shape("boiler_house", 31)
    bx = -0.35
    shape.box(1.76, 1.76, 0.16, (bx, 0, 0), "stone")
    shape.box(1.6, 1.6, 1.3, (bx, 0, 0.16), "wall")
    shape.gable(1.6, 1.6, 0.72, (bx, 0, 1.46), "copper", overhang=0.1, ridge="x", wall="wall")
    for dx in (-0.48, 0, 0.48):
        shape.window(0.24, 0.52, (bx + dx, -0.8, 0.6), 0)
    for dy in (-0.36, 0.36):
        shape.window(0.22, 0.46, (bx - 0.8, dy, 0.64), -HALF)
    # Two chimneys behind the ridge
    tops = []
    for cx, height in ((bx - 0.42, 2.25), (bx + 0.25, 1.9)):
        shape.cyl(0.17, height, (cx, 0.42, 1.55), "copper", segs=7, r2=0.13)
        shape.cyl(0.2, 0.1, (cx, 0.42, 1.55 + height * 0.5), "brass", segs=7)
        shape.cyl(0.16, 0.12, (cx, 0.42, 1.55 + height - 0.08), "brass", segs=7, r2=0.2)
        tops.append((cx, 0.42, 1.55 + height + 0.08))
    # The boiler itself: the tank the site dims when a storm strikes
    tx = 0.88
    shape.cyl(0.62, 0.14, (tx, 0, 0), "stone", segs=10)
    shape.lathe([(0.5, 0.14), (0.5, 1.45), (0.42, 1.72), (0.22, 1.9), (0, 1.96)], (tx, 0, 0), "engine", segs=10)
    for z in (0.5, 1.2):
        shape.band(0.47, 0.545, 0.08, (tx, 0, z), "copper", segs=10)
    shape.box(0.44, 0.22, 0.42, (tx, -0.5, 0.14), "iron")
    shape.window(0.26, 0.26, (tx, -0.61, 0.2), 0, frame="copper", pane="window", sill=False)
    shape.disc(0.15, (tx, -0.483, 1.0), 0, "brass", 10)
    shape.disc(0.11, (tx, -0.492, 1.0), 0, "clock", 10)
    shape.pipe([(tx, 0, 1.9), (tx, 0, 2.22), (bx + 0.6, 0, 2.22), (bx + 0.6, 0, 1.8)], 0.07, "copper", segs=6)
    # The alarm lamp's mast, at the front corner
    shape.cyl(0.035, 2.05, (tx + 0.5, -0.56, 0), "iron", segs=4)
    shape.box(0.16, 0.16, 0.05, (tx + 0.5, -0.56, 2.05), "iron")
    root = shape.finish(collection, max_edge=0.8)
    for i, at in enumerate(tops):
        empty(f"steam_{i + 1}", at, root, collection)
    empty("lamp", (tx + 0.5, -0.56, 2.24), root, collection)
    empty("roof", (bx, 0, 2.2), root, collection)
    return root


# ---------------------------------------------------------------- factory: a service


def factory(collection):
    shape = Shape("factory", 41)
    shape.box(2.76, 1.76, 0.14, (0, 0, 0), "stone")
    shape.box(2.6, 1.6, 1.15, (0, 0, 0.14), "wall")
    top = 1.29
    width = 2.6 / 3
    for i in range(3):
        x0 = -1.3 + i * width
        # Sawtooth: glass on the upright face, a copper slope behind it
        shape.prism([(x0, top), (x0 + width, top), (x0, top + 0.62)], 1.6, (0, -0.8, 0), "wall")
        shape.prism([(x0, top + 0.62), (x0 + width, top), (x0 + width, top + 0.07), (x0, top + 0.69)], 1.72, (0, -0.86, 0), "copper")
        shape.window(1.36, 0.44, (x0, 0, top + 0.09), -HALF, arched=False, frame="iron", sill=False)
    shape.window(0.56, 0.82, (-0.82, -0.8, 0.14), 0, frame="stone", pane="timber", sill=False)
    for x in (-0.08, 0.42, 0.92):
        shape.window(0.24, 0.52, (x, -0.8, 0.5), 0)
    for dy in (-0.4, 0.4):
        shape.window(0.24, 0.52, (1.3, dy, 0.5), HALF)
    # The stack
    sx, sy = 0.98, 0.5
    shape.box(0.46, 0.46, 3.0, (sx, sy, 0.14), "wallDark", top=0.72)
    shape.box(0.42, 0.42, 0.1, (sx, sy, 2.3), "brass")
    shape.box(0.4, 0.4, 0.1, (sx, sy, 3.1), "copper")
    root = shape.finish(collection, max_edge=0.8)
    empty("steam_1", (sx, sy, 3.3), root, collection)
    return root


# ---------------------------------------------------------------- vault: a database


def vault(collection):
    shape = Shape("vault", 51)
    turn = math.radians(15)  # twelve sides, with a flat one toward the front
    shape.cyl(1.25, 0.14, (0, 0, 0), "stone", segs=12, phase=turn)
    shape.cyl(1.1, 0.78, (0, 0, 0.14), "wall", segs=12, phase=turn)
    for i in range(12):
        if i in (8, 9):
            continue
        a = turn + TAU * i / 12
        shape.box(0.18, 0.12, 0.78, (math.cos(a) * 1.07, math.sin(a) * 1.07, 0.14), "stone", rot=(0, 0, a + HALF))
    shape.band(0.98, 1.22, 0.1, (0, 0, 0.97), "brass", segs=12, phase=turn)
    shape.lathe([(1.08, 1.02), (1.02, 1.3), (0.8, 1.62), (0.46, 1.82), (0.17, 1.9)], (0, 0, 0), "verdigris", segs=12, phase=turn)
    shape.cyl(0.17, 0.2, (0, 0, 1.9), "brass", segs=6)
    shape.ball(0.11, (0, 0, 2.18), "brass", segs=6, rings=4)
    # The door: a brass disc with a wheel
    shape.box(0.92, 0.32, 0.98, (0, -1.02, 0.14), "stone")
    shape.disc(0.36, (0, -1.185, 0.62), 0, "brass", 12)
    shape.torus(0.2, 0.035, (0, -1.21, 0.62), "copper", segs=10, tube_segs=4, rot=(HALF, 0, 0))
    shape.box(0.42, 0.03, 0.045, (0, -1.21, 0.6), "copper")
    shape.box(0.045, 0.03, 0.42, (0, -1.21, 0.41), "copper")
    shape.box(1.05, 0.28, 0.08, (0, -1.3, 0), "stone")
    for a in (math.radians(-60), math.radians(-120), math.radians(0), math.radians(180)):
        shape.window(0.2, 0.4, (math.cos(a) * 1.066, math.sin(a) * 1.066, 0.4), a + HALF)
    return shape.finish(collection, max_edge=0.8)


# ---------------------------------------------------------------- telegraph: queues and logs


def lattice(shape, at, foot, tip, height, levels=5, mat="iron", r=0.032):
    """A four-legged lattice mast, braced on every side."""
    x, y, z = at
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    half = lambda k: foot + (tip - foot) * k / levels
    for cx, cy in corners:
        shape.strut((x + cx * foot, y + cy * foot, z), (x + cx * tip, y + cy * tip, z + height), r, mat)
    for k in range(1, levels + 1):
        zk, hk = z + height * k / levels, half(k)
        zp, hp = z + height * (k - 1) / levels, half(k - 1)
        for i in range(4):
            (ax, ay), (bx, by) = corners[i], corners[(i + 1) % 4]
            shape.strut((x + ax * hk, y + ay * hk, zk), (x + bx * hk, y + by * hk, zk), r * 0.7, mat)
            if k % 2:
                shape.strut((x + ax * hp, y + ay * hp, zp), (x + bx * hk, y + by * hk, zk), r * 0.6, mat)
            else:
                shape.strut((x + bx * hp, y + by * hp, zp), (x + ax * hk, y + ay * hk, zk), r * 0.6, mat)


def telegraph(collection):
    shape = Shape("telegraph", 61)
    house(shape, 0.95, 0.8, 0.6, (-0.3, 0, 0), "wall", "copper")
    mx, my, height = 0.6, 0.1, 3.7
    lattice(shape, (mx, my, 0), 0.34, 0.07, height)
    for z, span in ((height - 0.45, 1.3), (height - 0.9, 0.95)):
        shape.box(span, 0.06, 0.06, (mx, my, z), "brass")
        for sx in (-1, 1):
            shape.box(0.07, 0.07, 0.12, (mx + sx * (span / 2 - 0.06), my, z + 0.06), "cream")
    shape.box(0.11, 0.11, 0.11, (mx, my, height), "lamp")
    return shape.finish(collection, max_edge=0.8)


def mast(collection):
    """The tall lattice mast behind the tower."""
    shape = Shape("mast", 62)
    shape.box(0.9, 0.9, 0.16, (0, 0, 0), "stone")
    lattice(shape, (0, 0, 0.16), 0.38, 0.06, 5.6, levels=7)
    shape.cyl(0.03, 1.1, (0, 0, 5.76), "brass", segs=4, r2=0.0)
    for z, span in ((5.0, 1.0), (4.4, 0.7)):
        shape.box(span, 0.05, 0.05, (0, 0, z), "brass")
    shape.box(0.1, 0.1, 0.1, (0, 0, 5.72), "lamp")
    return shape.finish(collection)


# ---------------------------------------------------------------- observatory: monitoring


def observatory(collection):
    shape = Shape("observatory", 71)
    shape.cyl(0.98, 0.12, (0, 0, 0), "stone", segs=10)
    shape.cyl(0.85, 1.0, (0, 0, 0.12), "wall", segs=10, r2=0.8)
    shape.band(0.76, 0.93, 0.1, (0, 0, 1.17), "brass", segs=10)
    shape.lathe([(0.84, 1.22), (0.8, 1.5), (0.62, 1.8), (0.34, 1.98), (0, 2.05)], (0, 0, 0), "verdigris", segs=10)
    # The slit and the telescope looking out of it
    shape.box(0.3, 0.08, 0.95, (0, -0.83, 1.22), "dark", rot=(0.62, 0, 0))
    shape.pipe([(0, -0.2, 1.7), (0.1, -1.0, 2.42)], 0.11, "brass", segs=7)
    shape.pipe([(0.085, -0.88, 2.31), (0.105, -1.04, 2.455)], 0.15, "copper", segs=7)
    shape.window(0.26, 0.5, (0, -0.812, 0.12), 0, frame="stone", pane="timber", sill=False)
    for a in (math.radians(-18), math.radians(-162)):
        shape.window(0.18, 0.34, (math.cos(a) * 0.795, math.sin(a) * 0.795, 0.5), a + HALF)
    return shape.finish(collection, max_edge=0.8)


# ---------------------------------------------------------------- lightning spire and airship dock


def spire(collection):
    shape = Shape("spire", 81)
    shape.cyl(0.62, 0.2, (0, 0, 0), "stone", segs=8)
    shape.cyl(0.44, 0.38, (0, 0, 0.2), "wallDark", segs=8, r2=0.3)
    shape.cyl(0.2, 3.9, (0, 0, 0.58), "brass", segs=6, r2=0.05)
    for z, r in ((1.3, 0.52), (2.0, 0.42), (2.7, 0.32), (3.4, 0.22)):
        shape.torus(r, 0.05, (0, 0, z), "copper", segs=10, tube_segs=4)
        for i in range(3):
            a = TAU * i / 3 + z
            shape.strut((0, 0, z - 0.12), (math.cos(a) * r, math.sin(a) * r, z), 0.02, "copper")
    shape.ball(0.2, (0, 0, 4.58), "brass", segs=8, rings=5)
    for i in range(3):
        a = TAU * i / 3 + 0.5
        shape.strut((0, 0, 2.3), (math.cos(a) * 1.05, math.sin(a) * 1.05, 0), 0.018, "iron")
    return shape.finish(collection)


def dock(collection):
    """Where an airship moors: a deck on a lattice of copper legs."""
    shape = Shape("dock", 91)
    legs = []
    for i in range(3):
        a = TAU * i / 3 + HALF
        foot = (math.cos(a) * 0.7, math.sin(a) * 0.7, 0)
        head = (math.cos(a) * 0.5, math.sin(a) * 0.5, 2.55)
        legs.append((foot, head))
        shape.strut(foot, head, 0.06, "copper", segs=5)
        shape.cyl(0.12, 0.08, foot, "stone", segs=6)
    for k in (0.33, 0.66):
        ring = [tuple(f[i] + (h[i] - f[i]) * k for i in range(3)) for f, h in legs]
        for i in range(3):
            shape.strut(ring[i], ring[(i + 1) % 3], 0.03, "iron")
    shape.cyl(0.85, 0.08, (0, 0, 2.47), "copper", segs=12, r2=1.0)
    shape.cyl(1.0, 0.1, (0, 0, 2.55), "brass", segs=12)
    for i in range(12):
        a = TAU * i / 12
        shape.cyl(0.025, 0.32, (math.cos(a) * 0.94, math.sin(a) * 0.94, 2.65), "iron", segs=4)
    shape.torus(0.94, 0.022, (0, 0, 2.97), "iron", segs=12, tube_segs=4)
    shape.cyl(0.04, 0.8, (0.7, 0.5, 2.65), "brass", segs=4)
    shape.box(0.1, 0.1, 0.1, (0.7, 0.5, 3.45), "lamp")
    return shape.finish(collection)


# ---------------------------------------------------------------- gears


def gear(collection, name="gear", teeth=14, r_in=1.12, r_out=1.6, width=0.44, tooth=(0.38, 0.36), hub=0.42, spokes=5):
    """A toothed wheel facing the viewer: it turns around the site's z."""
    shape = Shape(name)
    shape.band(r_in, r_out, width, (0, 0, 0), "brass", segs=teeth * 2)
    for i in range(teeth):
        a = TAU * i / teeth
        shape.box(width * 0.92, tooth[0], tooth[1], (math.cos(a) * (r_out - 0.03), math.sin(a) * (r_out - 0.03), 0), "brass", rot=(0, HALF, a), top=0.7)
    for i in range(spokes):
        a = TAU * (i + 0.5) / spokes
        shape.box(width * 0.45, r_out * 0.14, r_in - hub + 0.12, (math.cos(a) * (hub - 0.06), math.sin(a) * (hub - 0.06), 0), "brass", rot=(0, HALF, a))
    shape.cyl(hub, width * 1.3, (0, 0, -width * 0.65), "copper", segs=10)
    shape.cyl(hub * 0.45, width * 1.6, (0, 0, -width * 0.8), "brass", segs=6)
    shape.transform(Matrix.Rotation(HALF, 4, "X"))
    return shape.finish(collection)


def gear_small(collection):
    return gear(collection, "gear_small", teeth=9, r_in=0.5, r_out=0.82, width=0.36, tooth=(0.3, 0.26), hub=0.24, spokes=3)


# ---------------------------------------------------------------- airship: a deploy


def airship(collection):
    """Points along +X. Its origin is the envelope's centre; the propeller is a child that turns around x."""
    shape = Shape("airship", 101)
    length, radius = 2.25, 0.84
    stations = [(-1.0, 0.0), (-0.93, 0.26), (-0.78, 0.52), (-0.55, 0.78), (-0.25, 0.94), (0.08, 1.0), (0.4, 0.95), (0.66, 0.8), (0.86, 0.54), (0.97, 0.26), (1.0, 0.0)]
    shape.lathe([(radius * r, length * u) for u, r in stations], (0, 0, 0), "cream", segs=12, rot=(0, HALF, 0))
    for u, r in ((-0.55, 0.78), (0.08, 1.0), (0.66, 0.8)):
        shape.band(radius * r - 0.03, radius * r + 0.025, 0.08, (length * u, 0, 0), "brass", segs=12, rot=(0, HALF, 0))
    shape.lathe([(radius * 0.3, 0), (radius * 0.17, 0.11), (0, 0.17)], (length * 0.955, 0, 0), "brass", segs=12, rot=(0, HALF, 0))
    # Tail fins
    upper = [(-2.3, 0.12), (-1.5, 0.36), (-1.75, 0.98), (-2.42, 1.04)]
    lower = [(-2.42, -1.04), (-1.75, -0.98), (-1.5, -0.36), (-2.3, -0.12)]
    shape.prism(upper, 0.05, (0, -0.025, 0), "copper")
    shape.prism(lower, 0.05, (0, -0.025, 0), "copper")
    shape.prism(upper, 0.05, (0, 0, -0.025), "copper", rot=(HALF, 0, 0))
    shape.prism(upper, 0.05, (0, 0, 0.025), "copper", rot=(-HALF, 0, 0))
    # Gondola
    gz = -1.3
    shape.box(1.1, 0.36, 0.36, (0.1, 0, gz), "copper", top=1.25)
    shape.box(1.0, 0.06, 0.05, (0.1, 0, gz - 0.05), "brass")
    shape.box(1.4, 0.48, 0.04, (0.1, 0, gz + 0.36), "brass")
    for x in (-0.3, -0.03, 0.24, 0.5):
        shape.window(0.13, 0.12, (x, -0.212, gz + 0.17), 0, arched=False, frame="brass", sill=False)
        shape.window(0.13, 0.12, (x, 0.212, gz + 0.17), math.pi, arched=False, frame="brass", sill=False)
    for sx in (-0.42, 0.62):
        for sy in (-0.2, 0.2):
            shape.strut((sx, sy, gz + 0.38), (sx * 1.15, sy * 1.6, -0.66), 0.022, "iron")
    shape.box(0.09, 0.09, 0.09, (0.8, 0, gz + 0.12), "lamp")
    shape.cyl(0.05, 0.22, (-0.67, 0, gz + 0.2), "iron", segs=5, rot=(0, HALF, 0))
    root = shape.finish(collection, max_edge=0.9)

    blades = Shape("airship__propeller")
    blades.ball(0.07, (0, 0, 0), "brass", segs=6, rings=4)
    for k in range(3):
        blades.box(0.03, 0.13, 0.5, (0, 0, 0), "brass", rot=(TAU * k / 3, 0, 0), top=0.6)
    propeller = blades.finish(collection)
    propeller.parent = root
    propeller.location = (-0.72, 0, gz + 0.2)
    return root


# ---------------------------------------------------------------- automaton: an AI agent


def automaton(collection):
    """Looks toward -Y (the site turns it to face the camera). The ring is a child that spins around the site's y."""
    shape = Shape("automaton", 111)
    shape.ball(0.34, (0, 0, 0), "brass", segs=10, rings=6)
    shape.cyl(0.16, 0.1, (0, -0.27, 0), "copper", segs=8, rot=(HALF, 0, 0))
    shape.disc(0.11, (0, -0.375, 0), 0, "eye", 8)
    for sx in (-1, 1):
        shape.strut((sx * 0.12, 0, 0.3), (sx * 0.25, 0.02, 0.58), 0.018, "copper")
        shape.ball(0.045, (sx * 0.25, 0.02, 0.6), "brass", segs=5, rings=3)
        shape.pipe([(sx * 0.27, -0.05, -0.2), (sx * 0.36, -0.2, -0.38), (sx * 0.27, -0.31, -0.46)], 0.03, "copper", segs=4)
    shape.cyl(0.06, 0.22, (0, 0.2, 0.22), "copper", segs=5)
    shape.cyl(0.21, 0.13, (0, 0, -0.46), "copper", segs=7, r2=0.12)
    root = shape.finish(collection)

    ring = Shape("automaton__ring")
    ring.torus(0.56, 0.05, (0, 0, 0), "copper", segs=18, tube_segs=5)
    for i in range(3):
        a = TAU * i / 3
        ring.box(0.13, 0.13, 0.13, (math.cos(a) * 0.56, math.sin(a) * 0.56, -0.065), "brass", rot=(0, 0, a))
    obj = ring.finish(collection)
    obj.parent = root
    return root


# ---------------------------------------------------------------- props


def tree(collection):
    shape = Shape("tree", 121)
    shape.cyl(0.07, 0.35, (0, 0, 0), "timber", segs=5, r2=0.05)
    for z, r, h in ((0.24, 0.38, 0.52), (0.55, 0.29, 0.46), (0.83, 0.2, 0.44)):
        shape.cyl(r, h, (0, 0, z), "leaf", segs=6, r2=0.0)
    return shape.finish(collection)


def tree_round(collection):
    shape = Shape("tree_round", 122)
    shape.cyl(0.06, 0.45, (0, 0, 0), "timber", segs=5, r2=0.045)
    shape.ico(0.36, (0, 0, 0.7), "leaf", subdiv=1, scale=(1, 1, 1.12), jitter=0.13)
    return shape.finish(collection)


def lamp_post(collection):
    shape = Shape("lamp_post", 123)
    shape.cyl(0.06, 0.1, (0, 0, 0), "iron", segs=5)
    shape.cyl(0.028, 0.92, (0, 0, 0.1), "iron", segs=4)
    shape.box(0.12, 0.12, 0.14, (0, 0, 1.0), "lamp")
    shape.pyramid(0.19, 0.19, 0.1, (0, 0, 1.14), "iron")
    return shape.finish(collection)


def rock_a(collection):
    shape = Shape("rock_a", 131)
    shape.ico(0.55, (0, 0, 0), "rock", subdiv=1, scale=(1.25, 0.95, 0.8), jitter=0.22)
    shape.ico(0.3, (0.45, 0.1, -0.3), "rockDark", subdiv=1, scale=(1, 1, 1.2), jitter=0.25)
    return shape.finish(collection)


def rock_b(collection):
    shape = Shape("rock_b", 132)
    shape.ico(0.4, (0, 0, 0), "rockDark", subdiv=1, scale=(1, 0.8, 1.3), jitter=0.28)
    return shape.finish(collection)


# ---------------------------------------------------------------- the hero's island


TERRACE = -1.1  # the lower ledge at the front of the hero's island, in the site's y


def hero_island(collection):
    """The home page's island: the grass top is at z = 0.5, like every island on the site.
    A lower terrace juts out at the front left, so houses can stand there without hiding the square."""
    shape = Shape("hero_island", 5)
    top = 0.5
    rock_mass(shape, 6.25, 9.0, (0, 0, top - 0.32), segs=18, levels=10, lean=(0.5, 0.0))
    rock_mass(shape, 2.7, 5.4, (3.3, 0.4, -3.2), segs=9, levels=5, mat="rockDark")
    rock_mass(shape, 2.1, 4.2, (-3.5, 0.6, -2.4), segs=8, levels=5)
    rock_mass(shape, 1.5, 3.2, (-0.6, 2.6, -4.6), segs=7, levels=4, mat="rockDark")
    turf(shape, 6.35, 0.32, (0, 0, top - 0.32), segs=18)
    # The terrace
    tx, ty = -2.0, -5.7
    rock_mass(shape, 2.6, 4.6, (tx, ty, TERRACE - 0.24), segs=11, levels=5, lean=(0.4, 1.2))
    turf(shape, 2.66, 0.24, (tx, ty, TERRACE - 0.24), segs=11)
    shape.cyl(1.9, 0.04, (tx, ty - 0.3, TERRACE - 0.01), "cobble", segs=10)
    for i in range(9):
        a = math.radians(196) + math.radians(150) * i / 8
        shape.cyl(0.03, 0.34, (tx + math.cos(a) * 2.5, ty + math.sin(a) * 2.5, TERRACE), "iron", segs=4)
    shape.torus(2.5, 0.022, (tx, ty, TERRACE + 0.33), "iron", segs=10, tube_segs=4, rot=(0, 0, math.radians(196)), arc=math.radians(150))
    # Cobbles: a square around the tower and lanes to the boiler houses
    shape.cyl(2.3, 0.05, (0, 0, top - 0.01), "cobble", segs=14)
    shape.box(2.0, 0.6, 0.04, (-2.6, -0.9, top - 0.005), "cobble", rot=(0, 0, 0.32))
    shape.box(2.0, 0.6, 0.04, (2.6, -1.2, top - 0.005), "cobble", rot=(0, 0, -0.38))
    shape.box(0.7, 2.6, 0.04, (0.6, -3.4, top - 0.005), "cobble")
    # A railing along the front rim
    rim, start, sweep = 6.05, math.radians(198), math.radians(144)
    for i in range(17):
        a = start + sweep * i / 16
        shape.cyl(0.03, 0.34, (math.cos(a) * rim, math.sin(a) * rim, top), "iron", segs=4)
    shape.torus(rim, 0.022, (0, 0, top + 0.33), "iron", segs=16, tube_segs=4, rot=(0, 0, start), arc=sweep)
    # The mount that carries the gears on the rock face, a steam pipe up to the boiler house, a lantern below
    shape.box(1.1, 1.5, 1.0, (1.6, -4.5, -2.9), "iron")
    shape.cyl(0.2, 0.95, (1.6, -4.5, -2.4), "copper", segs=6, rot=(HALF, 0, 0))
    shape.box(0.5, 1.3, 0.5, (3.72, -4.5, -0.97), "iron")
    shape.cyl(0.14, 0.9, (3.72, -4.5, -0.72), "copper", segs=6, rot=(HALF, 0, 0))
    shape.pipe([(2.15, -4.95, -2.7), (4.6, -4.95, -2.7), (4.6, -4.95, -0.2), (4.6, -4.3, 0.4)], 0.09, "copper", segs=6)
    shape.strut((1.15, -5.0, -3.0), (1.15, -5.0, -4.2), 0.02, "iron")
    shape.box(0.2, 0.2, 0.22, (1.15, -5.0, -4.42), "lamp")
    shape.pyramid(0.3, 0.3, 0.12, (1.15, -5.0, -4.2), "iron")
    return shape.finish(collection, max_edge=1.6)
