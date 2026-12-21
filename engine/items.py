"""Things characters hold, and props placed in the world. Every item is drawn around (0, 0) in puppet units
(a child is about 205 units tall). item(name) -> fn(cv, side=1, t=0)."""
import math
import skia
from draw import col, mix, fill, stroke, lin, rad, path, smooth, squircle, rrect, oval, shape, text

INK = '#123a45'

def S(cv, p, c, w=2.6):
    shape(cv, p, c, INK, w)

def book(cv, c='#e8483b'):
    S(cv, rrect(-22, -16, 44, 32, 4), c)
    S(cv, rrect(-18, -13, 17, 26, 2), '#fff7e2', 1.6)
    S(cv, rrect(1, -13, 17, 26, 2), '#fff7e2', 1.6)
    for y in (-7, -1, 5):
        cv.drawLine(-15, y, -4, y, stroke(INK, 1.4, .5))
        cv.drawLine(4, y, 15, y, stroke(INK, 1.4, .5))

def spoon(cv):
    cv.drawLine(0, 6, 0, -20, stroke(INK, 9))
    cv.drawLine(0, 6, 0, -20, stroke('#dfe7f2', 4))
    S(cv, oval(0, -28, 9, 12), '#dfe7f2')
    cv.drawLine(-3, -32, -3, -26, stroke('#ffffff', 2.5))

def biscuit(cv):
    S(cv, oval(0, 0, 17, 16), '#e9a04a')
    for x, y in ((-7, -4), (5, -7), (2, 6), (-4, 8), (9, 2)):
        cv.drawCircle(x, y, 2.6, fill('#6b3a1c'))

def can(cv):
    S(cv, smooth([(16, -6), (34, -18), (42, -20), (40, -12), (20, 6)]), '#2f7fd8')
    S(cv, rrect(-18, -14, 36, 30, 8), '#3f9be0')
    cv.drawArc(skia.Rect.MakeXYWH(-20, -30, 34, 30), 180, 180, False, stroke(INK, 7))
    cv.drawArc(skia.Rect.MakeXYWH(-20, -30, 34, 30), 180, 180, False, stroke('#3f9be0', 3))

def pot(cv):
    S(cv, smooth([(-6, -18), (-22, -30), (-10, -40), (0, -26), (10, -44), (24, -32), (7, -18)]), '#4caf50')
    for x, y, c in ((-12, -36, '#ff6b8a'), (12, -40, '#ffd43b')):
        S(cv, oval(x, y, 7, 7), c, 2)
    S(cv, path([(-20, -12), (20, -12), (14, 20), (-14, 20)], True), '#e8714a')
    S(cv, rrect(-23, -20, 46, 11, 3), '#f2875f')

def kite(cv, s=1.0):
    cv.save(); cv.scale(s, s)
    a, b, c, d, m = (0, -52), (34, -12), (0, 46), (-34, -12), (0, -12)
    for tri, color in (((a, b, m), '#e8483b'), ((b, c, m), '#ffd43b'), ((c, d, m), '#e8483b'), ((d, a, m), '#ffd43b')):
        S(cv, path(list(tri), True), color)
    q = skia.Path(); q.moveTo(0, 46); q.cubicTo(22, 62, -18, 78, 6, 98)
    cv.drawPath(q, stroke(INK, 2.2))
    for x, y, color in ((8, 58, '#2f7fd8'), (-4, 76, '#1fa58c'), (3, 92, '#8a5cd6')):
        S(cv, path([(x - 11, y - 6), (x, y), (x - 11, y + 6)], True), color, 2)
        S(cv, path([(x + 11, y - 6), (x, y), (x + 11, y + 6)], True), color, 2)
    cv.restore()

def camera(cv):
    S(cv, rrect(-22, -16, 44, 30, 6), '#3b4658')
    S(cv, rrect(-10, -23, 18, 9, 3), '#3b4658')
    S(cv, oval(3, -1, 11, 11), '#16202f')
    cv.drawCircle(3, -1, 6, fill('#7fe3ff'))
    cv.drawCircle(1, -4, 2.4, fill('#ffffff'))
    cv.drawCircle(-15, -9, 3, fill('#ff3b30'))

def phone(cv):
    S(cv, rrect(-13, -24, 26, 46, 6), '#2b2f45')
    cv.drawRect(skia.Rect.MakeXYWH(-9, -19, 18, 34), fill('#8ff0ff'))
    cv.drawCircle(0, -2, 5, fill('#e8483b'))

def paper(cv, c='#fff7e2'):
    S(cv, rrect(-20, -26, 40, 50, 3), c)
    for y in range(-17, 18, 8):
        cv.drawLine(-13, y, 13, y, stroke(INK, 1.6, .45))

def photo(cv, hedgehog=False):
    S(cv, rrect(-28, -26, 56, 52, 3), '#fffdf6')
    cv.drawRect(skia.Rect.MakeXYWH(-23, -21, 46, 34), fill('#27354f'))
    if hedgehog:
        hedge(cv, 0, 4, .34)
    else:
        cv.drawCircle(-3, -6, 9, fill('#ffeccb'))
        cv.drawRect(skia.Rect.MakeXYWH(-11, 2, 17, 11), fill('#f2a517'))
        cv.drawCircle(-3, -13, 7, fill('#d9572b'))
        cv.drawRect(skia.Rect.MakeXYWH(8, -1, 9, 8), fill('#3f9be0'))

def hedge(cv, x=0, y=0, s=1.0, t=0.0):
    """A very large, very pleased hedgehog. (x, y) is the middle of its feet line."""
    cv.save(); cv.translate(x, y); cv.scale(s, s)
    pts = []
    for i in range(27):
        a = math.pi * (1.02 + i / 26 * .98)
        r = 1.0 if i % 2 == 0 else 1.24
        pts.append((math.cos(a) * 58 * r, math.sin(a) * 50 * r - 18))
    pts += [(58, 0), (-52, 0)]
    S(cv, path(pts, True), '#8a5a3b', 4)
    for i in range(16):
        a = math.pi * (1.1 + (i % 8) / 8 * .8)
        r = 30 + (i // 8) * 18
        cv.drawLine(math.cos(a) * r, math.sin(a) * r - 18, math.cos(a) * (r + 9), math.sin(a) * (r + 9) - 18, stroke('#c08a5e', 3.4))
    S(cv, smooth([(14, -40), (52, -38), (80, -14), (70, -4), (44, 2), (14, -2)]), '#ffe0b8', 4)
    S(cv, oval(80, -15, 8, 7), INK)
    for ex in (38, 56):
        cv.drawCircle(ex, -24, 5.4, fill(INK)); cv.drawCircle(ex - 1.6, -26, 1.8, fill('#ffffff'))
    cv.drawOval(skia.Rect.MakeXYWH(30, -16, 16, 9), fill('#ff7f66', .5, blur=3))
    q = skia.Path(); q.moveTo(50, -8); q.quadTo(58, -2, 66, -9)
    cv.drawPath(q, stroke(INK, 3.4))
    for fx in (-30, 8, 42):
        S(cv, oval(fx, 1, 12, 6), '#ffe0b8', 3)
    cv.restore()

def trophy(cv):
    for sx in (-1, 1):
        cv.drawArc(skia.Rect.MakeXYWH(sx * 18 - 11, -38, 22, 22), -90, 180 * sx, False, stroke(INK, 8))
        cv.drawArc(skia.Rect.MakeXYWH(sx * 18 - 11, -38, 22, 22), -90, 180 * sx, False, stroke('#ffc83d', 3.6))
    S(cv, smooth([(-22, -40), (0, -42), (22, -40), (13, -12), (0, -6), (-13, -12)]), '#ffc83d')
    cv.drawLine(-12, -34, -8, -18, stroke('#fff0b0', 4))
    S(cv, rrect(-4, -9, 8, 14, 2), '#ffc83d')
    S(cv, rrect(-17, 4, 34, 13, 3), '#8a5a33')

def plate(cv):
    S(cv, oval(0, 6, 34, 9), '#ffffff')
    for k in range(4):
        S(cv, oval(0, 0 - k * 7, 22, 6), '#e9a04a' if k < 3 else '#b96a2a', 2)
    S(cv, oval(0, -28, 5, 5), '#e8483b', 2)

def brush(cv):
    cv.drawLine(0, 8, 14, -26, stroke(INK, 8)); cv.drawLine(0, 8, 14, -26, stroke('#c1752f', 3.4))
    S(cv, smooth([(11, -26), (22, -44), (21, -26), (16, -22)]), '#e8486b')

def mug(cv):
    cv.drawArc(skia.Rect.MakeXYWH(6, -8, 18, 18), -90, 180, False, stroke(INK, 7))
    cv.drawArc(skia.Rect.MakeXYWH(6, -8, 18, 18), -90, 180, False, stroke('#2fc4b2', 3))
    S(cv, rrect(-13, -14, 26, 30, 6), '#2fc4b2')

def orange(cv):
    S(cv, oval(0, 0, 14, 14), '#ff9a1f')
    cv.drawCircle(-4, -5, 3.6, fill('#ffd08a'))
    S(cv, smooth([(0, -13), (8, -20), (12, -14), (4, -11)]), '#4caf50', 1.6)

def key(cv):
    cv.drawCircle(-10, 0, 11, stroke(INK, 10)); cv.drawCircle(-10, 0, 11, stroke('#ffc83d', 5))
    for a in ((0, 0, 30, 0), (22, 0, 22, 11), (30, 0, 30, 9)):
        cv.drawLine(*a, stroke(INK, 10))
    for a in ((0, 0, 30, 0), (22, 0, 22, 11), (30, 0, 30, 9)):
        cv.drawLine(*a, stroke('#ffc83d', 5))

def shoe(cv, c='#6b4a8c'):
    S(cv, smooth([(-18, -8), (-3, -12), (6, -2), (21, 2), (20, 10), (-18, 10)]), c)

def bell(cv):
    S(cv, oval(0, 0, 16, 16), '#ffc83d')

def lace(cv):
    q = skia.Path(); q.moveTo(-26, 6); q.cubicTo(-10, -30, 16, 26, 26, -10); q.moveTo(-20, -12); q.cubicTo(8, 22, -4, -30, 22, 12)
    cv.drawPath(q, stroke(INK, 9)); cv.drawPath(q, stroke('#e8b06a', 4.5))

def snail(cv, t=0.0):
    S(cv, smooth([(-34, 8), (-20, -2), (18, 0), (34, -14), (40, -4), (34, 10), (-10, 12)]), '#b9d96a')
    S(cv, oval(-8, -14, 22, 21), '#e8793b', 3)
    cv.drawArc(skia.Rect.MakeXYWH(-22, -28, 28, 28), 0, 290, False, stroke(INK, 3))
    for dx in (30, 40):
        cv.drawLine(dx - 2, -12, dx, -28, stroke(INK, 3.4))
        cv.drawCircle(dx, -30, 5, fill('#ffffff')); cv.drawCircle(dx + 1, -30, 2.6, fill(INK))

def tear(cv):
    S(cv, smooth([(0, -16), (9, 2), (6, 11), (0, 13), (-6, 11), (-9, 2)]), '#8fdcff', 2.4)
    cv.drawCircle(-3, 4, 2.6, fill('#ffffff'))

def note(cv, c='#ffd43b'):
    cv.drawLine(9, -24, 9, 6, stroke(INK, 8)); cv.drawLine(9, -24, 9, 6, stroke(c, 4))
    q = skia.Path(); q.moveTo(9, -24); q.quadTo(24, -18, 22, -6)
    cv.drawPath(q, stroke(INK, 8)); cv.drawPath(q, stroke(c, 4))
    S(cv, oval(0, 7, 10, 8), c)

def muddy(cv):
    S(cv, smooth([(-10, -14), (4, -16), (8, -2), (4, 12), (-8, 12), (-12, -2)]), '#6b4526', 2)
    for x, y in ((-9, -20), (-2, -23), (5, -22), (11, -17)):
        S(cv, oval(x, y, 3.2, 3.6), '#6b4526', 1.6)

_ALL = dict(book=book, spoon=spoon, biscuit=biscuit, can=can, pot=pot, kite=kite, camera=camera, phone=phone, paper=paper,
            photo=photo, trophy=trophy, plate=plate, brush=brush, mug=mug, orange=orange, key=key, shoe=shoe, lace=lace,
            snail=snail, tear=tear, note=note, muddy=muddy, hedge=hedge)

def item(name):
    base = _ALL['photo' if name == 'hedgephoto' else name]
    def fn(cv, side=1):
        if name == 'hedgephoto':
            base(cv, True)
        elif name == 'hedge':
            base(cv, 0, 0, 1.0)
        else:
            base(cv)
    return fn
