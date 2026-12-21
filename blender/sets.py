"""The worlds. Each function builds one set around the origin. Cameras look toward +Y; characters stand on z = 0,
usually between y = -0.5 and y = 2.5. `v` is the variant dict of the shot (trophies, birthday and so on).
Every set returns 'out' (open sky: film stays transparent and the sky is painted in 2D) or 'in'."""
import math, random
import bpy
from lib import *

def room(wall='#ffd9a8', floor=None, trim='#fff0d8', wain=None, back=3.0, width=9.4, height=6.5):
    floor = floor or brick('#d99a55', '#c98846', '#a86c34', 1.1, .22, False, .008)
    box(0, back - 4.5, -.1, width, 9, .1, floor, 0)
    box(0, back + .1, 0, width, .2, height, wall, 0)
    for s in (-1, 1):
        box(s * (width / 2 + .1), back - 4.5, 0, .2, 9.4, height, wall, 0)
    box(0, back - .02, 0, width, .04, .14, trim, .01)
    if wain:
        box(0, back - .015, .12, width, .02, .82, wain, 0)
        for i in range(int(width / .32) + 1):
            box(-width / 2 + i * .32, back - .035, .12, .018, .012, .82, shade(wain, .84), 0)
        box(0, back - .05, .94, width, .08, .07, trim, .012)
    box(0, back - .04, 3.2, width, .1, .14, trim, .02)

def shade(c, k):
    return lib_shade(c, k)

def fg(fn, *a, **kw):
    """Objects made by fn can be rendered again on their own, so characters can stand or sit behind them."""
    before = set(bpy.data.objects)
    fn(*a, **kw)
    for o in set(bpy.data.objects) - before:
        o['fg'] = 1

from lib import _shade as lib_shade

def dots(x0, x1, z0, z1, y, c, step=.5):
    z, row = z0, 0
    while z < z1:
        x = x0 + (step / 2 if row % 2 else 0)
        while x < x1:
            disc(x, y, z, .035, c, seg=10)
            x += step
        z += step * .7
        row += 1

# ---------------------------------------------------------------- hospital (the night you were born)
def hospital(v):
    room('#bfe8dc', checker('#dff1ee', '#9fd2cc', .45), '#ffffff', '#7fc4bd')
    window(-2.3, 2.96, 1.05, 1.5, 1.35, glass='#1d2f6f', curtain='#ff9e80')
    disc(-2.0, 2.9, 2.05, .16, mat('#fff4c2', .5, 2.0))
    for i in range(14):
        disc(-2.3 + R.uniform(-.65, .65), 2.91, 1.2 + R.uniform(0, 1.1), .012, mat('#ffffff', .5, 2.0), seg=8)
    clock(.35, 2.95, 2.35, .34, 12 if v.get('midnight', 1) else 11, 0 if v.get('midnight', 1) else 59)
    box(2.76, 1.7, .2, .08, 1.1, .9, '#d6deea', .03)
    def beds():
        # mum's bed (right)
        box(1.75, 1.7, .25, 2.0, 1.05, .22, '#e9eef6', .05)
        box(1.75, 1.7, .45, 1.9, .98, .15, '#ffffff', .07)
        box(2.02, 1.69, .52, 1.36, 1.02, .12, '#7fb4f2', .06)
        box(.9, 1.7, .55, .34, .8, .26, '#ffffff', .1, rot=(0, -20, 0))
        for sx in (-.9, .9):
            for sy in (-.42, .42):
                cyl(1.75 + sx, 1.7 + sy, 0, .035, .28, '#9aa7bd', seg=8)
        # crib (left of centre): see through sides, a soft blue mattress
        for sx in (-.34, .34):
            for sy in (-.26, .26):
                cyl(-.75 + sx, .9 + sy, 0, .025, .78, '#c9d3e3', seg=8)
        box(-.75, .9, .5, .78, .6, .08, '#f4f7ff', .02)
        box(-.75, .9, .57, .7, .52, .05, '#8fc3ff', .02)
        for sy in (-.3, .3):
            box(-.75, .9 + sy, .58, .8, .02, .22, mat('#dff4ff', .1, 0, .6, .28), 0)
    fg(beds)
    # cabinet, flowers, poster
    box(-3.4, 2.6, 0, 1.0, .6, .9, '#f4f1ea', .03)
    for k in (.18, .5):
        box(-3.4, 2.29, k, .9, .02, .26, '#dcd6c8', .01)
    plant(-3.55, 2.55, .9, .8, '#5aa9e6')
    picture(1.75, 2.95, 1.6, .8, .6, '#ffd6e0', '#7fc4bd')
    box(3.45, 2.8, 1.5, .5, .08, .65, '#ffffff', .02)
    box(3.45, 2.74, 1.72, .28, .02, .08, '#e8483b', 0)
    box(3.45, 2.74, 1.62, .08, .02, .28, '#e8483b', 0)
    return 'in'

# ---------------------------------------------------------------- living room (home)
def living(v):
    room('#f4e6c8', None, '#fff6e8', '#4f9c97')
    dots(-4.4, 4.4, 1.15, 3.0, 2.985, '#e6cfa2', .55)
    window(1.9, 2.96, 1.1, 1.6, 1.3, glass='#1d2f6f' if v.get('night') else '#9fdcff', curtain='#e8603c')
    rug(.0, .7, 2.1, 1.2)
    sofa(-1.55, 2.25, v.get('sofa', '#2a9d8f'))
    shelf_unit(3.55, 2.75, 1.2, 1.9, 4, seed=11)
    picture(-2.1, 2.95, 1.75, .6, .46)
    picture(-1.3, 2.95, 1.9, .42, .52, '#ffd6e0', '#2f3b52')
    picture(-2.85, 2.95, 1.95, .4, .34, '#c5f2c7')
    clock(.15, 2.95, 2.3, .26, 12, 0)
    plant(.55, 2.6, 0, 1.3, '#ffb627')
    cyl(-3.4, 2.5, 0, .2, .05, '#5a3a22', seg=16)
    cyl(-3.4, 2.5, 0, .025, 1.5, '#5a3a22', seg=8)
    cyl(-3.4, 2.5, 1.45, .34, .34, mat('#ffe2a0', .8, 1.6 if v.get('night') else .2), r2=.2, seg=20, bevel=0)
    for i, c in enumerate(('#e8483b', '#2f7fd8', '#ffb627', '#1fa58c')):
        box(1.55 + i * .17 - (i // 2) * .1, .25 + (i % 2) * .22, .02, .15, .15, .15, c, .03, rot=(0, 0, i * 23))
    for i, c in enumerate(('#e8483b', '#ff8c42', '#ffd43b', '#4caf50', '#2f7fd8')):
        cyl(-2.6, .6, .02 + i * .07, .17 - i * .025, .065, c, seg=20)
    if v.get('easel'):
        for s in (-.3, .3):
            rope([(1.3 + s, 1.9, 0), (1.3 + s * .2, 2.05, 1.5)], .025, '#8a5a33')
        picture(1.3, 1.95, .65, .75, .66, '#ffc6d9', '#fff6e6')
    return 'in'

# ---------------------------------------------------------------- kitchen
def kitchen(v):
    room('#9fd9c6', checker('#f4ede0', '#c98a63', .42), '#fff6e6', '#cfe4f0')
    box(0, 2.93, .95, 8.8, .03, .9, brick('#ffffff', '#f2f7ff', '#b8d8d0', .3, .15, True, .012), 0)
    for x in (-3.3, -2.45, -1.6):
        box(x, 2.6, 0, .83, .65, .86, '#2a9d8f', .03)
        box(x, 2.27, .66, .3, .03, .04, '#fff0c8', .01)
    box(-2.45, 2.58, .86, 2.6, .72, .07, '#c1752f', .015)
    box(-2.6, 2.6, .93, .5, .4, .06, '#2f3b52', .02)
    cyl(-2.6, 2.55, .99, .17, .2, '#e8483b', seg=20)
    box(3.2, 2.55, 0, .95, .75, 2.05, '#fff6ec', .12)
    box(3.2, 2.16, 1.28, .9, .02, .03, '#c9c0b0', 0)
    for z in (1.5, .7):
        box(2.86, 2.14, z, .05, .05, .42, '#c9c0b0', .012)
    for i, c in enumerate(('#e8483b', '#2f7fd8', '#ffd43b')):
        disc(3.1 + i * .16, 2.14, 1.75 - (i % 2) * .14, .045, c, seg=12)
    window(.5, 2.95, 1.25, 1.5, 1.05, glass='#1d2f6f' if v.get('night') else '#9fdcff', curtain='#ff6b5e', box_='#ffd43b')
    box(-1.7, 2.82, 1.85, 1.3, .28, .06, '#c1752f', .012)
    for i, c in enumerate(('#e8483b', '#ffb627', '#4caf50', '#8a5cd6', '#2f7fd8')):
        cyl(-2.2 + i * .25, 2.82, 1.91, .08, .2 + (i % 2) * .06, c, seg=14)
    clock(2.0, 2.95, 2.3, .25, 8, 10)
    fg(table, .25, .95, 2.0, .95, .66, cloth=checker('#ff6b5e', '#fff3e0', .14))
    chair(-1.15, 1.1, '#ffb627')
    chair(1.65, 1.1, '#ffb627')
    before = set(bpy.data.objects)
    if v.get('pancakes'):
        for px in (-.35, .55):
            cyl(px, .8, .69, .2, .02, '#ffffff', seg=24)
            for k in range(4):
                cyl(px, .8, .71 + k * .033, .14, .03, '#e9a04a' if k < 3 else '#b96a2a', seg=20)
            ball(px, .8, .86, .035, '#e8483b', 2)
        cyl(.15, .9, .69, .07, .2, mat('#ffb000', .2, .2, .6, .8), seg=16)
    if v.get('cups', 1):
        cyl(-.55, .75, .69, .06, .12, '#2f7fd8', seg=16)
        cyl(.9, 1.05, .69, .06, .12, '#f26a8d', seg=16)
    cyl(.15, 1.2, .69, .2, .08, '#f4ede0', r2=.25, seg=24)
    for i, c in enumerate(('#e8483b', '#ff8c42', '#ffd43b', '#6cc544')):
        ball(.06 + (i % 2) * .16, 1.16 + (i // 2) * .09, .8, .075, c, 2)
    for o in set(bpy.data.objects) - before:
        if o.location.z > .6 and abs(o.location.x) < 1.2:
            o['fg'] = 1
    return 'in'

# ---------------------------------------------------------------- the child's bedroom
def bedroom(v):
    room('#8fb8ff', brick('#d99a55', '#c98846', '#a86c34', 1.1, .22, False, .008), '#fff6e6', '#5b7fd1')
    dots(-4.4, 4.4, 1.2, 3.0, 2.985, '#ffe27a', .7)
    window(.2, 2.96, 1.2, 1.4, 1.15, glass='#16245c' if v.get('night') else '#9fdcff', curtain='#ffb627')
    bed(-2.35, 2.2, v.get('quilt', '#e8603c'))
    shelf_unit(3.2, 2.75, 1.45, 2.0, 4, trophies=v.get('trophies', 0), seed=5)
    if v.get('trophies', 0) > 8:
        shelf_unit(1.72, 2.78, 1.2, 1.7, 3, trophies=v['trophies'] - 8, seed=9)
    else:
        box(1.75, 2.55, .62, 1.2, .62, .07, '#c1752f', .015)
        for s in (-.54, .54):
            box(1.75 + s, 2.55, 0, .07, .55, .62, '#a9663a', .012)
        cyl(2.15, 2.6, .69, .09, .03, '#2f3b52', seg=16)
        rope([(2.15, 2.6, .7), (2.2, 2.6, 1.0), (2.02, 2.52, 1.1)], .018, '#2f3b52')
        cyl(2.0, 2.5, .98, .12, .13, mat('#ffd36b', .5, 3.0 if v.get('night') else .2), r2=.05, seg=16, rot=(0, 30, 0))
        books(1.35, 2.62, .69, .35, seed=3)
        chair(1.55, 1.95, '#2a9d8f', face=-1)
    rug(-.2, .8, 1.5, .9, ('#8a5cd6', '#ffd27a', '#2a9d8f'))
    picture(-2.7, 2.95, 1.75, .62, .8, '#1d2f6f', '#fff6e6')
    picture(-1.75, 2.95, 1.9, .5, .4, '#ffd6e0')
    clock(1.7, 2.95, 2.3, .22, 12, 0)
    box(-.9, 2.6, 0, .55, .5, .5, '#c1752f', .03)
    cyl(-.9, 2.55, .5, .08, .06, '#2f3b52', seg=16)
    box(-.9, 2.55, .56, .26, .12, .16, '#e8483b', .03)
    box(-.9, 2.485, .59, .2, .01, .1, mat('#8ff7ff', .5, 2.5), 0)
    ball(.95, 2.3, .16, .16, '#ffd43b', 3)
    ball(.95, 2.3, .16, .163, '#e8483b', 2, scale=(1, .25, 1))
    if v.get('kite'):
        kite_prop(-.2, 2.15, .95, .5)
    return 'in'

def kite_prop(x, y, z, s=1.0, c1='#e8483b', c2='#ffd43b'):
    v = [(0, 0, .62 * s), (.4 * s, 0, .2 * s), (0, 0, -.55 * s), (-.4 * s, 0, .2 * s), (0, 0, .2 * s)]
    poly(v, [(0, 1, 4), (2, 3, 4)], c1, (x, y, z))
    poly(v, [(1, 2, 4), (3, 0, 4)], c2, (x, y, z))
    rope([(x, y - .01, z + .62 * s), (x, y - .01, z - .55 * s)], .012 * s, '#5a3a22')
    rope([(x - .4 * s, y - .01, z + .2 * s), (x + .4 * s, y - .01, z + .2 * s)], .012 * s, '#5a3a22')
    pts = [(x + math.sin(i * 1.3) * .12 * s, y, z - (.55 + i * .16) * s) for i in range(6)]
    rope(pts, .006 * s, '#5a3a22')
    for i, p in enumerate(pts[1:]):
        for sx in (-1, 1):
            poly([(0, 0, 0), (sx * .09 * s, 0, .05 * s), (sx * .09 * s, 0, -.05 * s)], [(0, 1, 2)], ('#2f7fd8', '#1fa58c', '#8a5cd6')[i % 3], p)

# ---------------------------------------------------------------- school room
def school(v):
    room('#ffe0a6', checker('#d9c39a', '#c9ad7d', .5), '#fff6e6', '#6fae9a', back=3.6)
    box(-.4, 3.55, 1.05, 3.4, .06, 1.55, '#8a5a33', .02)
    box(-.4, 3.5, 1.12, 3.24, .03, 1.41, '#2f6b4f', 0)
    R2 = random.Random(4)
    for row in range(4):
        x = -1.8
        while x < .8:
            w = R2.uniform(.12, .42)
            box(x + w / 2, 3.47, 2.28 - row * .27, w, .01, .025, '#e8f4ea', 0)
            x += w + .09
    disc(.75, 3.47, 1.45, .2, '#e8f4ea'); disc(.75, 3.465, 1.45, .17, '#2f6b4f')
    for x in (-3.4, 3.0):
        window(x, 3.55, 1.15, 1.2, 1.35, glass='#9fdcff', box_=None)
    clock(1.85, 3.55, 2.55, .24, 10, 10)
    for i in range(3):
        for j in range(2):
            x, y = -2.3 + i * 2.1, 1.35 + j * 1.2
            fg(table, x, y, 1.0, .55, .58, '#f2b35b', '#4a6fa5')
            chair(x, y + .48, '#2f7fd8', face=1)
            fg(box, x - .2, y - .05, .585, .28, .22, .02, '#ffffff', .004)
            fg(box, x + .25, y, .585, .12, .18, .05, ('#e8483b', '#2f7fd8', '#8a5cd6')[i], .008)
    box(3.7, 1.9, 0, .5, .9, 1.1, '#c1752f', .02)
    plant(3.7, 1.9, 1.1, .9)
    return 'in'

# ---------------------------------------------------------------- music room and concert stage
def music(v):
    room('#c65b6a', brick('#b9703a', '#a8602f', '#82481f', 1.4, .2, False, .01), '#ffd98a', None, back=3.2)
    for s in (-1, 1):
        for k in range(8):
            cyl(s * (4.3 - k * .2), 2.95 + (k % 2) * .08, 0, .16, 3.4, '#a3243b' if k % 2 else '#c0314a', seg=12)
    box(0, 2.9, 3.0, 9, .4, .45, '#a3243b', .12)
    # upright piano, side on to the room
    px = v.get('px', 1.05)
    box(px, 1.75, 0, 1.6, .55, 1.15, mat('#2b2238', .25, 0, .6), .04)
    box(px, 1.42, .6, 1.6, .28, .1, mat('#2b2238', .25, 0, .6), .02)
    box(px, 1.38, .7, 1.45, .2, .025, '#fffdf4', 0)
    for i in range(20):
        if i % 7 not in (2, 6):
            box(px - .68 + i * .072, 1.42, .722, .035, .11, .02, '#1d1726', 0)
    box(px, 1.46, 1.17, 1.7, .6, .05, mat('#2b2238', .25, 0, .6), .02)
    box(px - .15, 1.47, .84, .55, .02, .25, '#fff6dd', .004)
    for s in (-.72, .72):
        cyl(px + s, 1.34, 0, .04, .6, mat('#2b2238', .25, 0, .6), seg=10)
    box(px, .85, .34, .7, .3, .09, '#a3243b', .03)
    for s in (-.28, .28):
        cyl(px + s, .85, 0, .025, .35, '#2b2238', seg=8)
    if v.get('keys'):
        def keys():
            box(px, .55, .56, 1.25, .34, .11, mat('#20304f', .3, 0, .6), .03)
            box(px, .42, .665, 1.14, .1, .015, '#fffdf4', 0)
            for i in range(16):
                if i % 7 not in (2, 6):
                    box(px - .52 + i * .07, .455, .678, .033, .06, .014, '#1d1726', 0)
            for s in (-.48, .48):
                rope([(px + s - .14, .55, 0), (px + s + .14, .55, .56)], .022, '#2b2238')
                rope([(px + s + .14, .55, 0), (px + s - .14, .55, .56)], .022, '#2b2238')
        fg(keys)
    if v.get('crowd'):
        for row in range(3):
            for i in range(8):
                chair(-3.6 + i * 1.02, -1.6 - row * .8, '#d9573b', face=-1)
    for i in range(6):
        x, z = R.uniform(-3, -.4), R.uniform(1.6, 2.7)
        ball(x, 3.0, z, .07, '#ffd98a', 2, scale=(1, .4, .75))
        rope([(x + .06, 3.0, z), (x + .06, 3.0, z + .28), (x + .16, 3.0, z + .22)], .012, '#ffd98a')
    return 'in'

# ---------------------------------------------------------------- the village (one big set, many places)
def village(v):
    ground = noise('#62b83c', '#7ccd47', .7)
    box(0, 30, -.2, 160, 80, .2, ground, 0)
    # the street and square
    box(0, 1.2, -.19, 40, 3.6, .2, brick('#d9c7a4', '#cbb590', '#a89470', .55, .34, False, .03), 0)
    box(0, -.75, -.17, 40, .2, .2, '#e8dcc0', .03)
    box(0, 3.15, -.17, 40, .2, .2, '#e8dcc0', .03)
    box(0, 12, -.195, 14, 12, .2, brick('#dcc9a6', '#cdb48c', '#a89470', .7, .45, False, .035), 0)
    lit = bool(v.get('night'))
    specs = [(-13.5, 8.5, '#ffd6a5', '#c94f3d', '#2a9d8f'), (-9.2, 9.2, '#bde0fe', '#5a6fb5', '#e76f51'),
             (-5.0, 7.2, '#ffe8a3', '#d9573b', '#1f9c8f'), (5.2, 7.4, '#ffc2d1', '#8a4fbf', '#2f7fd8'),
             (9.6, 9.0, '#caf0c0', '#c9622f', '#d94848'), (14.0, 8.4, '#fff1d6', '#3a7d6a', '#e9a23b'),
             (-19, 12, '#e8d5ff', '#d9573b', '#1f9c8f'), (19, 12, '#ffd9b8', '#5a6fb5', '#2a9d8f')]
    for i, (x, y, w, r, s) in enumerate(specs):
        house(x, y, 3.5, 2.7, 2.7 + (i % 3) * .25, w, r, s, ('#3a6ea5', '#a5563a', '#2f7d5f')[i % 3], lit=lit and i % 2 == 0, stone=i % 2 == 0)
    for x in (-10, -3, 4, 11, -16, 17):
        house(x + R.uniform(-1, 1), 21 + R.uniform(-2, 3), 3.6, 2.8, 2.8, ('#ffe0b5', '#d9ecff', '#ffd1c4')[int(x) % 3], ('#c94f3d', '#a9503a', '#5a6fb5')[int(x) % 3], '#2a9d8f', lit=lit, chimney=False)
    clock_tower(0, 17, v)
    for x, y in ((-7.2, 5.2), (7.4, 5.0), (-11.5, 5.4), (12, 5.6), (-2.6, 11), (3.2, 11.5)):
        tree(x, y, R.uniform(.95, 1.25), 'blossom' if x in (-11.5, 3.2) else v.get('season', 'round'))
    for x in range(-24, 25, 3):
        tree(x + R.uniform(-1, 1), 27 + R.uniform(-2, 3), R.uniform(1.0, 1.6), v.get('season', 'round'))
    for x in range(-46, 47, 3):
        pine(x + R.uniform(-1.2, 1.2), 36 + R.uniform(-3, 4), R.uniform(1.5, 2.8), '#2f7d4f' if x % 2 else '#3a9460')
    for i, x in enumerate(range(-60, 61, 15)):
        mountain(x + R.uniform(-4, 4), 66 + R.uniform(-6, 6), 12, 13 + R.uniform(-3, 6), '#6f86b3' if i % 2 else '#8199c2', seed=i)
    for x, r in ((-30, 10), (-8, 12), (16, 9), (34, 12)):
        hill(x, 48, r, r * .28, '#5cae45')
    for x in (-6.9, -3.2, 3.3, 7.1):
        bush(x, 3.9, .9, ('#ff6b8a', '#ffd43b', '#b197fc')[int(x) % 3])
    fence(-12.5, -7.6, 3.7)
    fence(7.9, 12.5, 3.7)
    lamp(-4.0, 3.45, lit)
    lamp(4.3, 3.45, lit)
    bench(2.4, 3.75)
    grass(-13, 13, 3.3, 6.5, 1500, flowers=260)
    grass(-10, 10, -4.5, -.95, 700, flowers=90)
    if v.get('oak'):
        cyl(-5.6, 2.7, 0, .28, 2.0, '#7a4f30', r2=.2, seg=12)
        canopy(-5.6, 2.8, 2.7, 1.15, ('#4aa83a', '#66bd42', '#38862f'))
        canopy(-6.4, 2.9, 2.25, .7)
        if v.get('kite'):
            kite_prop(-5.1, 1.55, 2.3, .55)
    if v.get('balcony'):
        box(-5.0, 5.55, 1.95, 1.5, .55, .09, '#d9c7a4', .02)
        for i in range(9):
            cyl(-5.7 + i * .175, 5.3, 2.04, .018, .45, '#2f3b52', seg=6)
        box(-5.0, 5.3, 2.47, 1.52, .05, .05, '#2f3b52', .01)
    if v.get('puddle'):
        cyl(1.3, .45, .0, .75, .016, mat('#5fb7e8', .03, .06, 1.0), seg=40).scale = (1, .55, 1)
    if v.get('bunting'):
        pal = ['#e8483b', '#ffd43b', '#2f7fd8', '#4caf50', '#f26a8d']
        for y, z in ((4.6, 3.0), (9, 3.6)):
            pts = [(x * .5, y, z - math.sin(math.pi * ((x % 16) / 16)) * .5) for x in range(-20, 21)]
            rope(pts, .012, '#5a3a22')
            for i, p in enumerate(pts[:-1]):
                poly([(0, 0, 0), (.3, 0, 0), (.15, 0, -.32)], [(0, 1, 2)], pal[i % 5], (p[0] + .1, p[1], p[2] - .01))
    if v.get('finish'):
        for s in (-2.2, 2.2):
            cyl(s, 1.9, 0, .07, 2.5, '#fff6e6', seg=12)
        box(0, 1.9, 2.1, 4.5, .06, .4, checker('#2f3b52', '#ffffff', .2), 0)
    if v.get('teapot'):
        table(-1.6, 2.4, .8, .5, .55, '#c1752f')
        ball(-1.6, 2.4, .76, .2, '#2f7fd8', 3, scale=(1, 1, .85))
        rope([(-1.45, 2.4, .72), (-1.27, 2.4, .8), (-1.2, 2.4, .9)], .035, '#2f7fd8')
        ball(-1.6, 2.4, .95, .05, '#ffd43b', 2)
    if v.get('cameras'):
        for x, y, z in ((-2.8, 2.9, 1.2), (2.6, 3.0, 1.5), (.3, 3.5, .9), (-1.6, 2.18, .76)):
            if z > 1:
                cyl(x, y, 0, .03, z, '#5a3a22', seg=8)
            box(x, y, z, .28, .24, .18, '#2f3b52', .03)
            cyl(x, y - .2, z + .04, .07, .1, '#16202f', seg=16, rot=(90, 0, 0))
            disc(x, y - .205, z + .09, .04, mat('#7fe3ff', .1, 1.0))
            disc(x + .1, y - .13, z + .15, .018, mat('#ff3b30', .5, 4))
    return 'out'

def clock_tower(x, y, v):
    stone = brick('#e6d3ae', '#d8c098', '#a8916c', .7, .35, True, .025)
    box(x, y, 0, 2.6, 2.6, 8.0, stone, .06)
    box(x, y, 8.0, 3.0, 3.0, .3, '#fff0d8', .05)
    cyl(x, y, 8.3, 2.0, 2.6, '#3a7d8c', r2=0.05, seg=4, rot=(0, 0, 45))
    ball(x, y, 10.95, .16, '#ffd25a', 2)
    box(x, y - 1.33, 0, .9, .1, 1.7, '#7a4a2a', .06)
    for z in (2.6, 4.4):
        window(x, y - 1.32, z, .55, .8, lit=bool(v.get('night')) and z > 4)
    clock(x, y - 1.34, 6.7, .9, v.get('hour', 12), v.get('minute', 0), '#3a7d8c',
          mat('#fff3c4', .5, 2.2) if v.get('night') else '#fffaf0')

# ---------------------------------------------------------------- inside the clock tower
def tower(v):
    planks = brick('#9a6a40', '#86582f', '#5c3a1f', 1.3, .24, False, .012)
    box(0, -1, -.15, 10, 9, .15, planks, 0)
    wall = brick('#9b8466', '#8a7357', '#66543f', .8, .4, True, .03)
    for x in (-3.6, 3.6):
        box(x, 3.6, 0, 3.6, .3, 5.0, wall, 0)
    box(0, 3.6, 3.75, 3.6, .3, 1.3, wall, 0)
    box(0, 3.6, 0, 3.6, .3, .35, wall, 0)
    face = mat('#ffe9a8', .5, 1.4)
    box(0, 3.95, 0, 4.2, .1, 5.0, '#1c1512', 0)
    disc(0, 3.72, 2.05, 1.72, face, seg=64)
    for i in range(12):
        a = math.radians(i * 30)
        cx, cz = math.sin(a) * 1.42, 2.05 + math.cos(a) * 1.42
        rope([(cx - math.sin(a) * .1, 3.66, cz - math.cos(a) * .1), (cx + math.sin(a) * .1, 3.66, cz + math.cos(a) * .1)], .045, '#3a2c20')
    for ang, ln, w in ((v.get('hand_h', 0), .85, .085), (v.get('hand_m', 0), 1.35, .06)):
        a = math.radians(ang)
        rope([(-math.sin(a) * .2, 3.55, 2.05 - math.cos(a) * .2), (math.sin(a) * ln, 3.55, 2.05 + math.cos(a) * ln)], w, '#2b2018')
    ball(0, 3.5, 2.05, .17, '#c9a24b', 2)
    ring = [(math.sin(math.radians(a)) * 1.74, 3.55, 2.05 + math.cos(math.radians(a)) * 1.74) for a in range(0, 361, 10)]
    rope(ring, .09, '#3a2c20')
    for x, z, r in ((-3.0, 2.8, .7), (3.1, 1.2, .55), (2.7, 3.2, .4)):
        cog(x, 3.35, z, r)
    for x in (-2.35, 2.35):
        box(x, 3.0, 0, .26, .3, 5.0, '#6b4526', .03)
    box(0, 2.9, 3.85, 9, .34, .3, '#6b4526', .03)
    rope([(-4.2, 2.8, 1.6), (-2.4, 2.9, 3.9)], .08, '#6b4526')
    chair(-1.75, 1.9, '#8a5a33')
    fg(table, -2.6, 1.8, .9, .65, .6, '#8a5a33', '#6b4526')
    box(-2.7, 1.75, .6, .42, .32, .07, '#7a2f45', .01)
    box(-2.7, 1.75, .665, .4, .3, .01, '#fff0d0', 0)
    cyl(-2.32, 1.9, .6, .07, .11, '#dfe8f0', seg=16)
    cyl(-2.32, 1.9, .6, .11, .012, '#dfe8f0', seg=20)
    for i in range(70):
        box(R.uniform(-4, 4), R.uniform(-.5, 3.2), .001, .05, .03, .004, '#c9b594', 0, rot=(0, 0, R.uniform(0, 180)))
    l = bpy.data.lights.new('face', 'AREA')
    l.color = lin('#ffd489'); l.energy = 120; l.size = 3
    o = bpy.data.objects.new('face', l)
    bpy.context.scene.collection.objects.link(o)
    o.location = (0, 3.1, 2.1); o.rotation_euler = (math.radians(-90), 0, 0)
    return 'in'

def cog(x, y, z, r, c='#b58a3c'):
    n = 14
    v = []
    for i in range(n * 4):
        a = 2 * math.pi * i / (n * 4)
        k = 1.0 if i % 4 < 2 else .84
        v.append((math.cos(a) * r * k, 0, math.sin(a) * r * k))
    poly(v, [tuple(range(len(v)))], c, (x, y, z))
    disc(x, y - .02, z, r * .45, '#6b4526')
    disc(x, y - .03, z, r * .16, c)

# ---------------------------------------------------------------- the hill where kites fly
def meadow(v):
    box(0, 30, -.2, 160, 90, .2, noise('#69bf3f', '#8ad44c', .5), 0)
    grass(-9, 9, -4, 7, 2600, flowers=380)
    for x, y in ((-8, 9), (9, 11), (-13, 16), (14, 18)):
        tree(x, y, 1.3)
    for x, r, y in ((-20, 9, 30), (6, 13, 36), (27, 10, 28)):
        hill(x, y, r, r * .3, '#57ab42')
    for x in range(-45, 46, 4):
        pine(x + R.uniform(-1.5, 1.5), 44 + R.uniform(-4, 4), R.uniform(1.6, 2.8))
    for i, x in enumerate(range(-60, 61, 16)):
        mountain(x + R.uniform(-4, 4), 70 + R.uniform(-6, 6), 13, 14 + R.uniform(-3, 6), '#6f86b3' if i % 2 else '#8199c2', seed=i + 20)
    for x in (-5.5, -3.0, 4.6, 6.4):
        bush(x, R.uniform(4.5, 7), 1.1, '#ffffff')
    fence(-9, -3.5, 6.0)
    return 'out'

SETS = dict(hospital=hospital, living=living, kitchen=kitchen, bedroom=bedroom, school=school, music=music,
            village=village, tower=tower, meadow=meadow)
