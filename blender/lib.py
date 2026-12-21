"""Building blocks for the whatifcast worlds: materials and props, all made by code (no downloads)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

R = random.Random(7)

def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

_M = {}

def mat(c, rough=0.75, emit=0.0, spec=0.25, alpha=1.0):
    key = (c, rough, emit, spec, alpha)
    if key in _M:
        return _M[key]
    m = bpy.data.materials.new(f'm{len(_M)}')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(c), 1)
    b.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = spec
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(c), 1)
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    _M[key] = m
    return m

def _tex_mat(key, build, rough=0.8):
    if key in _M:
        return _M[key]
    m = bpy.data.materials.new(f't{len(_M)}')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.2
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    out = build(nt, mp)
    nt.links.new(out, b.inputs['Base Color'])
    _M[key] = m
    return m

def checker(c1, c2, size=0.5):
    def b(nt, mp):
        n = nt.nodes.new('ShaderNodeTexChecker')
        n.inputs['Color1'].default_value = (*lin(c1), 1)
        n.inputs['Color2'].default_value = (*lin(c2), 1)
        n.inputs['Scale'].default_value = 1 / size
        mp.inputs['Location'].default_value = (0.001, 0.001, 0.001)
        nt.links.new(mp.outputs[0], n.inputs['Vector'])
        return n.outputs['Color']
    return _tex_mat(('chk', c1, c2, size), b)

def brick(c1, c2, mortar, bw=0.5, bh=0.25, vertical=True, mort=0.015):
    """Brick / stone / plank pattern. vertical=True maps it onto a wall facing -Y (x, z)."""
    def b(nt, mp):
        n = nt.nodes.new('ShaderNodeTexBrick')
        n.inputs['Color1'].default_value = (*lin(c1), 1)
        n.inputs['Color2'].default_value = (*lin(c2), 1)
        n.inputs['Mortar'].default_value = (*lin(mortar), 1)
        n.inputs['Scale'].default_value = 1.0
        n.inputs['Mortar Size'].default_value = mort
        n.inputs['Brick Width'].default_value = bw
        n.inputs['Row Height'].default_value = bh
        if vertical:
            mp.inputs['Rotation'].default_value = (math.radians(-90), 0, 0)
        nt.links.new(mp.outputs[0], n.inputs['Vector'])
        return n.outputs['Color']
    return _tex_mat(('brk', c1, c2, mortar, bw, bh, vertical, mort), b)

def noise(c1, c2, scale=3.0, lo=0.4, hi=0.62):
    def b(nt, mp):
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 3
        nt.links.new(mp.outputs[0], n.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB')
        e = r.color_ramp.elements
        e[0].position, e[0].color = lo, (*lin(c1), 1)
        e[1].position, e[1].color = hi, (*lin(c2), 1)
        nt.links.new(n.outputs['Fac'], r.inputs[0])
        return r.outputs['Color']
    return _tex_mat(('noi', c1, c2, scale, lo, hi), b, 0.9)

def M(c):
    return c if isinstance(c, bpy.types.Material) else mat(c)

# ---------------------------------------------------------------- meshes
def add(me, loc=(0, 0, 0), rot=(0, 0, 0), name='o'):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]
    return o

def _finish(bm, c, smooth_=False):
    me = bpy.data.meshes.new('me')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M(c))
    if smooth_:
        for p in me.polygons:
            p.use_smooth = True
    return me

def box(x, y, z, sx, sy, sz, c, bevel=0.03, rot=(0, 0, 0), name='box'):
    """Box centred at (x, y) with its BOTTOM at z."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(sx, sy, sz) * 0.45), segments=2, affect='EDGES', profile=0.5)
    return add(_finish(bm, c), (x, y, z + sz / 2), rot, name)

def cyl(x, y, z, r, h, c, r2=None, seg=24, bevel=0.02, rot=(0, 0, 0), name='cyl'):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = _finish(bm, c)
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    return add(me, (x, y, z + h / 2), rot, name)

def ball(x, y, z, r, c, sub=3, scale=(1, 1, 1), name='ball', smooth_=True):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    return add(_finish(bm, c, smooth_), (x, y, z), name=name)

def poly(verts, faces, c, loc=(0, 0, 0), rot=(0, 0, 0), name='poly'):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(M(c))
    return add(me, loc, rot, name)

def quad(p0, p1, p2, p3, c, name='quad'):
    return poly([p0, p1, p2, p3], [(0, 1, 2, 3)], c, name=name)

def disc(x, y, z, r, c, face='-y', seg=32):
    v = [(math.cos(2 * math.pi * i / seg) * r, 0, math.sin(2 * math.pi * i / seg) * r) for i in range(seg)]
    return poly(v, [tuple(range(seg))], c, (x, y, z))

def rope(pts, r, c):
    cu = bpy.data.curves.new('rope', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    s = cu.splines.new('POLY')
    s.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        s.points[i].co = (*p, 1)
    cu.materials.append(M(c))
    o = bpy.data.objects.new('rope', cu)
    bpy.context.scene.collection.objects.link(o)
    return o

# ---------------------------------------------------------------- nature
_shared = {}

def _leaf_cloud(col, n=260, r=1.0, leaf=0.16):
    key = ('leaf', col, n)
    if key not in _shared:
        rr = random.Random(hash(key) & 0xffff)
        verts, faces = [], []
        for i in range(n):
            u, v = rr.uniform(-1, 1), rr.uniform(0, 2 * math.pi)
            s = math.sqrt(1 - u * u)
            p = Vector((s * math.cos(v), s * math.sin(v), u)) * (r * rr.uniform(.92, 1.08))
            a = p.normalized().orthogonal().normalized()
            b = p.normalized().cross(a)
            t = rr.uniform(0, 6.28)
            a, b = a * math.cos(t) + b * math.sin(t), b * math.cos(t) - a * math.sin(t)
            k = len(verts)
            verts += [p + a * leaf, p + b * leaf * .6 + p.normalized() * .05, p - a * leaf, p - b * leaf * .6]
            faces.append((k, k + 1, k + 2, k + 3))
        me = bpy.data.meshes.new('leaves')
        me.from_pydata(verts, [], faces)
        me.materials.append(M(col))
        _shared[key] = me
    return _shared[key]

def canopy(x, y, z, r, cols=('#4fae3c', '#6cc544', '#3d9436')):
    ball(x, y, z, r * .86, cols[2], 2, smooth_=False)
    for i, c in enumerate(cols[:2]):
        o = add(_leaf_cloud(c, 230 - i * 60), (x, y, z + i * r * .06), (R.uniform(0, 360), R.uniform(-20, 20), R.uniform(0, 360)))
        o.scale = (r, r, r)

def tree(x, y, s=1.0, kind='round', cols=None):
    cyl(x, y, 0, .18 * s, 1.5 * s, '#8a5a33', r2=.11 * s, seg=10)
    if kind == 'blossom':
        cols = ('#ffb3c7', '#ffd1dc', '#f28ba8')
    elif kind == 'autumn':
        cols = ('#f7a21b', '#ffc23d', '#e2701a')
    cols = cols or ('#52b23f', '#74ca48', '#3f9838')
    canopy(x, y, 2.1 * s, .95 * s, cols)
    canopy(x - .55 * s, y + .1, 1.75 * s, .6 * s, cols)
    canopy(x + .6 * s, y - .05, 1.85 * s, .62 * s, cols)

def pine(x, y, s=1.0, c='#2f7d4f'):
    cyl(x, y, 0, .12 * s, .5 * s, '#7a4f30', seg=8)
    for i in range(3):
        cyl(x, y, (.4 + i * .55) * s, (.8 - i * .2) * s, .95 * s, c, r2=0.02, seg=12)

def bush(x, y, s=1.0, flowers=None, cols=('#43a047', '#66bb4a')):
    for dx, dy, r in ((-.28, 0, .26), (.05, .04, .34), (.34, -.02, .24)):
        ball(x + dx * s, y + dy * s, .2 * s, r * s, cols[1], 1, smooth_=False)
        o = add(_leaf_cloud(cols[0], 120), (x + dx * s, y + dy * s, .24 * s), (R.uniform(0, 360), 0, R.uniform(0, 360)))
        o.scale = (r * s * 1.05,) * 3
    if flowers:
        for i in range(18):
            ball(x + R.uniform(-.55, .55) * s, y - R.uniform(.15, .32) * s, R.uniform(.18, .5) * s, .035 * s, flowers, 1)

def _tuft_mesh(col):
    key = ('tuft', col)
    if key not in _shared:
        rr = random.Random(3)
        verts, faces = [], []
        for i in range(9):
            a = rr.uniform(0, 6.28)
            d = rr.uniform(0, .07)
            px, py = math.cos(a) * d, math.sin(a) * d
            h = rr.uniform(.07, .16)
            lx, ly = math.cos(a) * h * .45, math.sin(a) * h * .45
            w = .012
            k = len(verts)
            verts += [(px - w, py, 0), (px + w, py, 0), (px + lx, py + ly, h)]
            faces.append((k, k + 1, k + 2))
        me = bpy.data.meshes.new('tuft')
        me.from_pydata(verts, [], faces)
        me.materials.append(M(col))
        _shared[key] = me
    return _shared[key]

def grass(x0, x1, y0, y1, n, cols=('#6fcb3f', '#56b531', '#8ddb4c'), z=0.0, skip=None, flowers=0):
    for i in range(n):
        x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        if skip and skip(x, y):
            continue
        o = add(_tuft_mesh(cols[i % len(cols)]), (x, y, z), (0, 0, R.uniform(0, 360)))
        s = R.uniform(.7, 1.3)
        o.scale = (s, s, s)
    fc = ['#ffffff', '#ffd43b', '#ff6b8a', '#b197fc', '#ff922b']
    for i in range(flowers):
        x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        if skip and skip(x, y):
            continue
        h = R.uniform(.08, .15)
        cyl(x, y, z, .006, h, '#3f9838', seg=5, bevel=0)
        c = fc[R.randrange(len(fc))]
        ball(x, y, z + h, .032, c, 1, scale=(1, 1, .6))
        ball(x, y - .012, z + h + .016, .013, '#ffb000', 1)

def mountain(x, y, w, h, c='#7d93b8', snow='#f4f8ff', seed=0):
    rr = random.Random(seed)
    n = 11
    base, mid, top = [], [], (rr.uniform(-.08, .08) * w, rr.uniform(-.1, .1) * w, h)
    for i in range(n):
        a = 2 * math.pi * i / n
        base.append((math.cos(a) * w * rr.uniform(.85, 1.15), math.sin(a) * w * .6 * rr.uniform(.85, 1.15), -1))
    for i in range(n):
        t = rr.uniform(.55, .72)
        mid.append((base[i][0] * (1 - t) + top[0] * t, base[i][1] * (1 - t) + top[1] * t, h * t * rr.uniform(.93, 1.07)))
    v = base + mid + [top]
    poly(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], c, (x, y, 0))
    poly(v, [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)], snow, (x, y, 0))

def hill(x, y, r, h, c='#63b945'):
    ball(x, y, -0.02, r, c, 4, scale=(1, .7, h / r))

# ---------------------------------------------------------------- buildings and furniture
def window(x, y, z, w=1.0, h=1.0, frame='#fff6e8', glass='#8fd3ff', shutter=None, lit=False, box_=None, curtain=None):
    gl = mat('#ffd977', .4, 2.4) if lit else mat(glass, .15, 0.25, .6)
    box(x, y, z, w, .06, h, gl, 0)
    for dx in (-w / 2, 0, w / 2):
        box(x + dx, y - .04, z - .03, .06, .06, h + .06, frame, .012)
    for dz in (0, h * .55, h):
        box(x, y - .045, z + dz - .03, w + .06, .06, .06, frame, .012)
    box(x, y - .08, z - .1, w + .22, .16, .07, frame, .015)
    if shutter:
        for s in (-1, 1):
            sx = x + s * (w / 2 + .2)
            box(sx, y - .05, z - .02, .34, .05, h + .04, shutter, .012)
            for k in range(5):
                box(sx, y - .08, z + .08 + k * (h - .14) / 4, .28, .03, .05, shutter, .008)
    if box_:
        box(x, y - .16, z - .26, w + .05, .18, .16, '#a9663a', .02)
        for i in range(int(w * 16)):
            bx = x - w / 2 + R.uniform(0, w)
            ball(bx, y - .17 + R.uniform(-.05, .05), z - .06 + R.uniform(-.03, .05), R.uniform(.03, .055), box_ if i % 3 else '#4caf50', 1)
    if curtain:
        for s in (-1, 1):
            for k in range(4):
                cyl(x + s * (w / 2 + .03 - k * .065), y - .12, z - .1, .05, h + .2, curtain, r2=.035, seg=8)
        cyl(x - w / 2 - .12, y - .13, z + h + .12, .022, w + .24, '#8a5a33', seg=8, rot=(0, 90, 0)).location.x = x

def roof(x, y, z, w, d, h, c, over=.25):
    w2, d2 = w / 2 + over, d / 2 + over
    v = [(-w2, -d2, 0), (w2, -d2, 0), (w2, d2, 0), (-w2, d2, 0), (-w2, 0, h), (w2, 0, h)]
    poly(v, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], c, (x, y, z))
    n = int(h / .2)
    for i in range(1, n):
        t = i / n
        rope([(x - w2, y - d2 * (1 - t) - .012, z + h * t), (x + w2, y - d2 * (1 - t) - .012, z + h * t)], .018, c)
    rope([(x - w2 - .02, y, z + h), (x + w2 + .02, y, z + h)], .06, '#7a3b2e')

def house(x, y, w=3.4, d=2.6, h=2.6, wall='#ffe3b0', roofc='#d9573b', shutter='#1f9c8f', door='#3a6ea5', lit=False, stone=False, chimney=True, floors=2):
    wm = brick(wall, _shade(wall, .93), _shade(wall, .82), .62, .3, True, .02) if stone else mat(wall)
    box(x, y, 0, w, d, h, wm, .03)
    box(x, y, 0, w + .1, d + .1, .25, '#a89b8c', .03)
    roof(x, y, h, w, d, 1.2 + w * .08, roofc)
    f = y - d / 2 - .03
    dx = x - w * .22
    box(dx, f, 0, .8, .08, 1.55, door, .05)
    box(dx, f - .03, 1.55, .98, .1, .1, '#fff0d8', .02)
    ball(dx + .24, f - .08, .75, .045, '#ffd25a', 2)
    box(dx, f - .2, 0, 1.0, .35, .1, '#b9ada0', .02)
    window(x + w * .22, f, .75, .85, .85, shutter=shutter, lit=lit, box_='#ff5d73')
    if floors > 1 and h > 2.4:
        for k in (-.22, .22):
            window(x + w * k, f, h - .82, .62, .62, shutter=shutter, lit=lit and k > 0)
    if chimney:
        box(x + w * .28, y + d * .2, h + .4, .36, .36, 1.1, '#b5563f', .02)
        box(x + w * .28, y + d * .2, h + 1.5, .46, .46, .12, '#8c3e2e', .02)

def _shade(h, k):
    h = h.lstrip('#')
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4))

def fence(x0, x1, y, c='#fff0d6', h=.75, gap=.26):
    x = x0
    while x <= x1:
        box(x, y, 0, .09, .05, h, c, .02)
        ball(x, y, h, .06, c, 1, scale=(1, .6, 1))
        x += gap
    for z in (h * .3, h * .72):
        box((x0 + x1) / 2, y + .045, z, x1 - x0, .04, .07, c, .01)

def lamp(x, y, lit=False):
    cyl(x, y, 0, .05, 2.4, '#2f3b52', r2=.035, seg=10)
    cyl(x, y, 0, .14, .14, '#2f3b52', seg=10)
    box(x, y, 2.4, .26, .26, .32, mat('#ffd36b', .4, 9.0 if lit else .15), .04)
    cyl(x, y, 2.72, .24, .2, '#2f3b52', r2=.02, seg=4)
    if lit:
        l = bpy.data.lights.new('lampl', 'POINT')
        l.color = lin('#ffc46b')
        l.energy = 60
        l.shadow_soft_size = .2
        o = bpy.data.objects.new('lampl', l)
        bpy.context.scene.collection.objects.link(o)
        o.location = (x, y - .35, 2.5)

def bench(x, y, c='#c1752f'):
    for k in range(3):
        box(x, y - .18 + k * .17, .42, 1.5, .14, .06, c, .015)
    for k in range(3):
        box(x, y + .28, .62 + k * .16, 1.5, .05, .12, c, .015)
    for s in (-1, 1):
        box(x + s * .66, y, 0, .08, .45, .42, '#2f3b52', .015)
        box(x + s * .66, y + .29, .4, .06, .06, .65, '#2f3b52', .015)

def table(x, y, w=1.5, d=.8, h=.62, top='#d9904a', leg='#a9663a', cloth=None):
    box(x, y, h - .07, w, d, .08, top, .02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(x + sx * (w / 2 - .09), y + sy * (d / 2 - .09), 0, .09, .09, h - .07, leg, .015)
    if cloth:
        box(x, y, h + .005, w + .08, d + .08, .015, cloth, .005)
        box(x, y - d / 2 - .035, h - .2, w + .08, .012, .22, cloth, 0)

def chair(x, y, c='#e8a54b', back=True, seat=.4, face=1):
    box(x, y, seat, .46, .44, .07, c, .02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(x + sx * .18, y + sy * .17, 0, .028, seat, c, seg=8)
    if back:
        for sx in (-1, 1):
            cyl(x + sx * .19, y + .19 * face, seat, .028, .56, c, seg=8)
        box(x, y + .19 * face, seat + .42, .46, .05, .17, c, .02)

def books(x, y, z, w, depth=.22, seed=1):
    rr = random.Random(seed)
    cur = x - w / 2
    pal = ['#e8483b', '#2f7fd8', '#ffb627', '#1fa58c', '#8a5cd6', '#f26a8d', '#fff0c8', '#3b4f86', '#ff8c42']
    while cur < x + w / 2 - .05:
        bw, bh = rr.uniform(.045, .095), rr.uniform(.22, .34)
        box(cur + bw / 2, y, z, bw * .92, depth, bh, pal[rr.randrange(len(pal))], .006)
        cur += bw

def shelf_unit(x, y, w=1.4, h=1.8, rows=4, c='#c1752f', trophies=0, seed=2):
    for s in (-1, 1):
        box(x + s * w / 2, y, 0, .07, .32, h, c, .012)
    box(x, y + .15, 0, w, .03, h, _shade(c, .72), 0)
    left = trophies
    for i in range(rows + 1):
        z = i * (h - .06) / rows
        box(x, y, z, w, .32, .05, c, .012)
        if i < rows:
            if left > 0 and i >= 1:
                n = min(left, 4)
                for k in range(n):
                    trophy(x - w / 2 + .2 + k * (w - .4) / 3, y - .02, z + .05, .8 + (k % 2) * .25)
                left -= n
            else:
                books(x, y, z + .05, w - .2, seed=seed + i)

def trophy(x, y, z, s=1.0):
    g = mat('#ffc83d', .25, .25, .7)
    box(x, y, z, .14 * s, .12 * s, .06 * s, '#5a3a22', .008)
    cyl(x, y, z + .06 * s, .018 * s, .08 * s, g, seg=10)
    cyl(x, y, z + .13 * s, .035 * s, .14 * s, g, r2=.085 * s, seg=16)
    for sx in (-1, 1):
        rope([(x + sx * .06 * s, y, z + .24 * s), (x + sx * .13 * s, y, z + .22 * s), (x + sx * .11 * s, y, z + .16 * s), (x + sx * .05 * s, y, z + .15 * s)], .01 * s, g)

def picture(x, y, z, w=.5, h=.4, art='#7fd1ff', frame='#8a5a33'):
    box(x, y, z, w, .04, h, frame, .01)
    box(x, y - .025, z + .04, w - .09, .01, h - .08, art, 0)
    disc(x + w * .18, y - .04, z + h * .68, min(w, h) * .09, '#ffd43b')
    poly([(-w * .36, 0, 0), (-w * .08, 0, h * .34), (w * .14, 0, 0)], [(0, 1, 2)], '#4fae3c', (x, y - .037, z + .06))
    poly([(-w * .06, 0, 0), (w * .16, 0, h * .24), (w * .36, 0, 0)], [(0, 1, 2)], '#2f8f4f', (x, y - .042, z + .06))

def clock(x, y, z, r, hour=12, minute=0, rim='#2f3b52', face='#fffaf0'):
    disc(x, y, z, r * 1.12, rim)
    disc(x, y - .012, z, r, face)
    for i in range(12):
        a = math.radians(i * 30)
        box(x + math.sin(a) * r * .82, y - .02, z + math.cos(a) * r * .82 - r * .03, r * .05, .006, r * .06, '#2f3b52', 0)
    for ang, ln, w in (((hour % 12) * 30 + minute * .5, .5, .09), (minute * 6, .76, .06)):
        a = math.radians(ang)
        rope([(x, y - .03, z), (x + math.sin(a) * r * ln, y - .03, z + math.cos(a) * r * ln)], r * w * .5, '#2f3b52')
    ball(x, y - .035, z, r * .08, '#e8483b', 1)

def rug(x, y, rx, ry, cols=('#e8603c', '#ffd27a', '#2a9d8f', '#fff0d0')):
    for i, c in enumerate(cols):
        k = 1 - i * .2
        cyl(x, y, .002 + i * .003, 1.0, .006, c, seg=64).scale = (rx * k, ry * k, 1)

def sofa(x, y, c='#2a9d8f', w=2.1):
    d = _shade(c, .86)
    box(x, y, .1, w, .85, .32, d, .1)
    for s in (-1, 1):
        box(x + s * w / 4, y - .04, .4, w / 2 - .1, .76, .17, c, .08)
        box(x + s * (w / 2 + .1), y, .1, .24, .9, .62, c, .11)
    box(x, y + .36, .35, w, .26, .78, c, .12)
    box(x - w * .3, y + .15, .6, .42, .16, .36, '#ffb627', .08, rot=(0, 14, 0))
    box(x + w * .3, y + .15, .6, .42, .16, .36, '#f26a8d', .08, rot=(0, -12, 0))
    for s in (-1, 1):
        for t in (-.3, .3):
            cyl(x + s * (w / 2 - .1), y + t, 0, .05, .1, '#5a3a22', seg=8)

def bed(x, y, c='#3f7fd8', w=1.9, sheet='#fff6e6', wood='#c1752f'):
    box(x, y, .12, w, 1.0, .26, wood, .04)
    box(x, y, .36, w - .1, .94, .16, sheet, .07)
    box(x + w * .14, y - .01, .42, w * .68, .99, .14, c, .07)
    box(x - w * .34, y, .5, .42, .66, .14, '#ffffff', .07)
    box(x - w / 2 - .04, y, 0, .1, 1.04, 1.05, wood, .04)
    box(x + w / 2 + .03, y, 0, .08, 1.04, .62, wood, .04)

def plant(x, y, z=0, s=1.0, pot='#e8714a'):
    cyl(x, y, z, .13 * s, .24 * s, pot, r2=.17 * s, seg=16)
    cyl(x, y, z + .22 * s, .18 * s, .05 * s, _shade(pot, .85), seg=16)
    rr = random.Random(int(x * 100 + y * 10))
    for i in range(9):
        a, t = rr.uniform(0, 6.28), rr.uniform(.2, .8)
        h = rr.uniform(.3, .65) * s
        px, py = x + math.cos(a) * t * .25 * s, y + math.sin(a) * t * .25 * s
        rope([(x, y, z + .24 * s), (px, py, z + .24 * s + h)], .012 * s, '#3f9838')
        ball(px, py, z + .26 * s + h, .1 * s, '#4caf50' if i % 2 else '#69c54b', 2, scale=(1, .35, .72))
