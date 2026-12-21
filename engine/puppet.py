"""The puppet: a flat vector character with outlines, soft shading and a full face, drawn with Skia.

Local units: feet at (0, 0), y goes down (so the head is at negative y). A child is about 205 units tall,
a grown-up about 270. The compositor scales that to the character's real height in the 3D world.

A pose is a flat dict of numbers (lerpable) plus a few switches. See POSES and FACES below.
"""
import math
import skia
from draw import col, mix, fill, stroke, lin, rad, path, smooth, squircle, rrect, oval, shape, text

INK = '#123a45'          # the outline colour of the whole cast (deep teal, our own)

# ---------------------------------------------------------------- characters
BASE = dict(kind='child', skin='#ffeccb', skin_shade='#f2c99a', hair='#d9572b', hair_hi='#f48a4a', hair_style='tuft',
            top='#f2a517', top_shade='#d9800b', top_hi='#ffc54a', shirt='#fff6e6', pants='#2f4a7d', shoes='#e8483b',
            outfit='jacket', accent='#1fb5a3', glasses=False, beard=None, hat=None, ink=INK, iris='#123a45', lashes=False, hero=False)

BODY = {  # hip_y, shoulder_y, head_y, head_rx, head_ry, shoulder_half, arm_len, leg_w, arm_w, torso_hem
    'baby': dict(hip=-24, sh=-52, head=-91, rx=45, ry=41, sw=18, arm=33, lw=17, aw=15, hem=-22),
    'teen': dict(hip=-76, sh=-134, head=-184, rx=53, ry=49, sw=28, arm=73, lw=19, aw=17, hem=-70),
    'little': dict(hip=-36, sh=-72, head=-118, rx=50, ry=46, sw=22, arm=46, lw=17, aw=15, hem=-32),
    'child': dict(hip=-62, sh=-109, head=-157, rx=54, ry=49, sw=26, arm=62, lw=19, aw=17, hem=-57),
    'adult': dict(hip=-98, sh=-168, head=-219, rx=52, ry=50, sw=32, arm=86, lw=21, aw=19, hem=-90),
    'big': dict(hip=-92, sh=-168, head=-218, rx=51, ry=47, sw=46, arm=88, lw=27, aw=25, hem=-84),
    'old': dict(hip=-86, sh=-150, head=-199, rx=51, ry=49, sw=31, arm=80, lw=20, aw=19, hem=-78),
}

def height_units(ch):
    b = BODY[ch.get('kind', 'child')]
    return -b['head'] + b['ry'] + 4

# ---------------------------------------------------------------- poses
# hands are offsets from the shoulder in arm lengths; +x is outward (away from the body), +y is down
P0 = dict(lx=.16, ly=.93, rx=.16, ry=.93, lb=1, rb=1, lean=0, hx=0, hy=0, tilt=0, yaw=0, pitch=0, squash=0,
          sit=0, lfx=0, lfy=0, rfx=0, rfy=0, hop=0, rot=0, back=0, turn=0, crawl=0, lh='relax', rh='relax', lfront=1, rfront=1)

POSES = {
    'idle': {},
    'hips': dict(lx=.22, ly=.68, rx=.22, ry=.68, lb=1.0, rb=1.0, lh='fist', rh='fist'),
    'wave': dict(rx=.72, ry=-.55, rh='open', tilt=5),
    'point': dict(rx=.98, ry=-.06, rh='point', lean=3),
    'point_up': dict(rx=.35, ry=-.92, rh='point'),
    'think': dict(rx=-.12, ry=-.06, rh='fist', lx=-.45, ly=.55, tilt=-7, yaw=.25, pitch=-.35),
    'shock': dict(lx=.9, ly=-.16, rx=.9, ry=-.16, lh='open', rh='open', squash=-.06, lean=0),
    'cheer': dict(lx=.82, ly=-.7, rx=.82, ry=-.7, lh='open', rh='open', squash=-.05, hop=14),
    'fists': dict(lx=.42, ly=.2, rx=.42, ry=.2, lh='fist', rh='fist'),
    'shrug': dict(lx=.72, ly=.28, rx=.72, ry=.28, lh='open', rh='open', tilt=8, squash=.02),
    'crossed': dict(lx=-.5, ly=.45, rx=-.5, ry=.5, lh='flat', rh='flat'),
    'facepalm': dict(rx=-.34, ry=-.38, rh='open', tilt=10, pitch=.4, hy=4, lx=.12, ly=.94),
    'hands_face': dict(lx=-.14, ly=-.22, rx=-.14, ry=-.22, lh='open', rh='open', squash=.03),
    'hold': dict(lx=-.3, ly=.45, rx=-.3, ry=.45, lh='hold', rh='hold'),
    'hold_r': dict(rx=.42, ry=.28, rh='hold'),
    'hold_up': dict(rx=.45, ry=-.55, rh='hold'),
    'read': dict(lx=-.28, ly=.33, rx=-.28, ry=.33, lh='hold', rh='hold', pitch=.45, hy=3),
    'phone': dict(rx=-.28, ry=.22, rh='hold', pitch=.45, lx=.14, ly=.92),
    'write': dict(lx=-.2, ly=.58, rx=-.32, ry=.55, lh='flat', rh='hold', pitch=.55, lean=4, hy=5),
    'play': dict(lx=.05, ly=.55, rx=.05, ry=.55, lh='open', rh='open', pitch=.35),
    'reach': dict(rx=.85, ry=-.35, lx=.55, ly=-.05, rh='open', lh='open', lean=9),
    'catch': dict(lx=.62, ly=-.62, rx=.62, ry=-.62, lh='open', rh='open', pitch=-.55, squash=.05),
    'give': dict(lx=.28, ly=.32, rx=.6, ry=.22, lh='hold', rh='flat', lean=5),
    'hug': dict(lx=-.42, ly=.26, rx=-.42, ry=.34, lh='flat', rh='flat', tilt=9, lean=3),
    'sneak': dict(lx=.5, ly=.22, rx=.5, ry=.22, lh='open', rh='open', lean=8, squash=.07, hy=4),
    'slump': dict(lx=.08, ly=.98, rx=.08, ry=.98, lean=6, pitch=.55, hy=9, squash=.04, tilt=4),
    'proud': dict(lx=.22, ly=.68, rx=-.28, ry=.3, lh='fist', rh='flat', pitch=-.3, squash=-.03),
    'sit': dict(sit=1, lx=-.1, ly=.72, rx=-.1, ry=.72),
    'sit_read': dict(sit=1, lx=-.28, ly=.36, rx=-.28, ry=.36, lh='hold', rh='hold', pitch=.45),
    'sit_write': dict(sit=1, lx=-.15, ly=.55, rx=-.3, ry=.5, lh='flat', rh='hold', pitch=.55),
    'sit_play': dict(sit=1, lx=.1, ly=.5, rx=.1, ry=.5, lh='open', rh='open', pitch=.3),
    'sit_think': dict(sit=1, rx=-.12, ry=-.06, rh='fist', pitch=-.35, tilt=-8),
    'sit_slump': dict(sit=1, pitch=.6, hy=10, tilt=8),
    'sit_cheer': dict(sit=1, lx=.82, ly=-.66, rx=.82, ry=-.66, lh='open', rh='open'),
    'sleep': dict(sit=1, pitch=.2, tilt=-10, lx=-.3, ly=.6, rx=-.3, ry=.6),
}

def pose(name='idle', **kw):
    p = dict(P0)
    p.update(POSES[name])
    p.update(kw)
    return p

# ---------------------------------------------------------------- faces
# lid: 0 open .. 1 shut. wide: bigger eyes, small pupils. eye: 'open'|'happy'|'shut'
F0 = dict(lid=.12, wide=0, lbr=0, rbr=0, lba=0, rba=0, mo=0, mw=1, mc=.55, mr=0, pup=1, px=0, py=0, blush=.5,
          eye='open', teeth=0, tear=0, sweat=0, mx=0)
FACES = {
    'neutral': dict(mc=.25),
    'smile': {},
    'grin': dict(mo=.55, mw=1.25, mc=.9, teeth=1, lbr=3, rbr=3),
    'laugh': dict(eye='happy', mo=.95, mw=1.2, mc=.9, teeth=1, lbr=5, rbr=5, blush=.9),
    'happy': dict(eye='happy', mc=1.0, mw=1.1, blush=.9),
    'shock': dict(lid=0, wide=1, pup=.55, lbr=11, rbr=11, mo=.85, mw=.6, mr=1, mc=0, blush=.1),
    'surprised': dict(lid=0, wide=.55, pup=.8, lbr=9, rbr=9, mo=.4, mw=.55, mr=1, mc=.1),
    'worried': dict(lid=.05, lba=-13, rba=-13, lbr=4, rbr=4, mc=-.5, mw=.75, sweat=1),
    'sad': dict(lid=.34, lba=-15, rba=-15, mc=-.8, mw=.7, py=3, blush=.2),
    'cry': dict(lid=.45, lba=-17, rba=-17, mc=-.9, mo=.25, mw=.8, tear=1, py=3),
    'angry': dict(lid=.22, lba=16, rba=16, lbr=-3, rbr=-3, mc=-.6, mw=.85, blush=.2),
    'determined': dict(lid=.2, lba=12, rba=12, mc=.5, mw=1.0),
    'smug': dict(lid=.42, lbr=6, rbr=-2, rba=6, mc=.75, mx=5, mw=.9),
    'suspicious': dict(lid=.48, lbr=-3, rbr=7, lba=8, mc=-.15, mw=.7, px=4, mx=-4),
    'sleepy': dict(lid=.6, lbr=-2, rbr=-2, mc=0, mw=.6, py=2),
    'asleep': dict(eye='shut', mc=.2, mw=.5, mo=.12, mr=1, blush=.7),
    'peace': dict(eye='shut', mc=.8, mw=.8, blush=.9),
    'curious': dict(lid=0, wide=.25, lbr=8, rbr=0, mc=.15, mw=.6),
    'wow': dict(lid=0, wide=.45, pup=1.15, lbr=10, rbr=10, mo=.6, mw=1.0, mc=.7, teeth=1, blush=.8),
    'tired': dict(lid=.55, lba=-7, rba=-7, mc=-.2, mw=.65, py=3, blush=.1),
}

def face(name='smile', **kw):
    f = dict(F0)
    f.update(FACES[name])
    f.update(kw)
    return f

def blend(a, b, t):
    """Blend two pose or face dicts. Numbers lerp (t may overshoot), switches flip half way."""
    out = {}
    for k, va in a.items():
        vb = b.get(k, va)
        if isinstance(va, str):
            out[k] = vb if t > .45 else va
        else:
            out[k] = va + (vb - va) * t
    return out

# ---------------------------------------------------------------- drawing
def _ik(sx, sy, tx, ty, l1, l2, bend):
    dx, dy = tx - sx, ty - sy
    d = max(2.0, math.hypot(dx, dy))
    reach = l1 + l2 - .5
    if d > reach:
        tx, ty = sx + dx / d * reach, sy + dy / d * reach
        d = reach
    a = math.atan2(ty - sy, tx - sx)
    b = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    ex, ey = sx + l1 * math.cos(a + b * bend), sy + l1 * math.sin(a + b * bend)
    return (ex, ey), (tx, ty)

def _noodle(s, e, h):
    p = skia.Path()
    p.moveTo(*s)
    p.quadTo(2 * e[0] - (s[0] + h[0]) / 2, 2 * e[1] - (s[1] + h[1]) / 2, h[0], h[1])
    return p

def _tube(cv, p, w, c, ink, ow, hi=None):
    cv.drawPath(p, stroke(ink, w + ow * 2))
    cv.drawPath(p, stroke(c, w))
    if hi:
        cv.save()
        cv.translate(-w * .14, -w * .16)
        cv.drawPath(p, stroke(hi, w * .2, .75))
        cv.restore()

def draw_hand(cv, x, y, ang, kind, ch, r, side):
    """A soft four finger mitten. ang: direction the fingers point (radians). side: -1 left, +1 right."""
    ink, skin, ow = ch['ink'], ch['skin'], 3.2
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang) - 90)     # local +y = finger direction
    if side < 0:
        cv.scale(-1, 1)
    parts = []                            # (x0, y0, x1, y1, width)
    fw = r * .66
    if kind == 'open':
        for i, (a, ln) in enumerate(((-24, 1.5), (0, 1.66), (24, 1.45))):
            t = math.radians(a)
            parts.append((math.sin(t) * r * .5, r * .35, math.sin(t) * r * ln, math.cos(t) * r * ln, fw))
        parts.append((-r * .6, -r * .1, -r * 1.38, r * .42, fw))
    elif kind == 'relax':
        for i, dx in enumerate((-.46, .04, .5)):
            parts.append((dx * r, r * .35, dx * r * 1.15, r * (1.18 - .08 * i), fw))
        parts.append((-r * .65, 0, -r * .98, r * .7, fw * .94))
    elif kind == 'point':
        parts.append((-r * .42, r * .3, -r * .5, r * 1.95, fw))
        parts.append((r * .08, r * .35, r * .1, r * .88, fw))
        parts.append((r * .52, r * .3, r * .55, r * .72, fw))
        parts.append((-r * .65, 0, -r * .3, r * .74, fw))
    elif kind == 'flat':
        for i, dx in enumerate((-.4, .06, .5)):
            parts.append((dx * r, r * .3, dx * r, r * 1.3, fw * .92))
        parts.append((-r * .65, -r * .1, -r * .85, r * .6, fw))
    elif kind in ('fist', 'hold'):
        parts.append((-r * .6, -r * .1, -r * .2, r * .72, fw))
    palm = oval(0, r * .15, r, r * .95)
    cv.drawPath(palm, stroke(ink, ow * 2))
    for x0, y0, x1, y1, w in parts:
        cv.drawLine(x0, y0, x1, y1, stroke(ink, w + ow * 2))
    cv.drawPath(palm, fill(skin))
    for x0, y0, x1, y1, w in parts:
        cv.drawLine(x0, y0, x1, y1, stroke(skin, w))
    if kind in ('fist', 'hold'):
        for dx in (-.15, .3, .72):
            q = skia.Path()
            q.moveTo(dx * r - r * .2, r * .55)
            q.quadTo(dx * r, r * .85, dx * r + r * .14, r * .6)
            cv.drawPath(q, stroke(ink, 2.0))
    elif kind in ('relax', 'flat'):
        for dx in (-.2, .28):
            cv.drawLine(dx * r, r * .55, dx * r * 1.1, r * .98, stroke(ink, 1.8, .7))
    elif kind == 'open':
        for dx in (-.3, .3):
            cv.drawLine(dx * r, r * .48, dx * r * 1.6, r * .98, stroke(ink, 1.8, .6))
    cv.restore()

def _hair_back(cv, ch, hx, hy, rx, ry):
    st, c, ink = ch['hair_style'], ch['hair'], ch['ink']
    if st == 'bob':
        p = smooth([(hx - rx * 1.14, hy - ry * .2), (hx, hy - ry * 1.24), (hx + rx * 1.14, hy - ry * .2),
                    (hx + rx * 1.2, hy + ry * .62), (hx + rx * .55, hy + ry * .86), (hx, hy + ry * .5),
                    (hx - rx * .55, hy + ry * .86), (hx - rx * 1.2, hy + ry * .62)])
        shape(cv, p, c, ink, 3.6)
    elif st == 'pigtails':
        for s in (-1, 1):
            p = smooth([(hx + s * rx * .82, hy - ry * .5), (hx + s * rx * 1.45, hy - ry * .62), (hx + s * rx * 1.62, hy + ry * .02),
                        (hx + s * rx * 1.36, hy + ry * .5), (hx + s * rx * 1.2, hy - ry * .02), (hx + s * rx * .86, hy - ry * .1)])
            shape(cv, p, c, ink, 3.4)
    elif st == 'bun':
        shape(cv, oval(hx, hy - ry * 1.2, rx * .42, ry * .38), c, ink, 3.4)
    elif st == 'long':
        p = smooth([(hx - rx * 1.1, hy - ry * .3), (hx, hy - ry * 1.24), (hx + rx * 1.1, hy - ry * .3),
                    (hx + rx * 1.14, hy + ry * 1.3), (hx + rx * .4, hy + ry * 1.1), (hx - rx * .4, hy + ry * 1.1),
                    (hx - rx * 1.14, hy + ry * 1.3)])
        shape(cv, p, c, ink, 3.6)

def _hair_front(cv, ch, hx, hy, rx, ry, yaw, bounce):
    st, c, hi, ink = ch['hair_style'], ch['hair'], ch['hair_hi'], ch['ink']
    s = -yaw * 6
    def cap(pts, lines=()):
        p = smooth([(hx + x * rx + s * (1 if abs(x) < .7 else 0), hy + y * ry) for x, y in pts], True, .8)
        shape(cv, p, c, ink, 3.6)
        for ln in lines:
            q = smooth([(hx + x * rx + s, hy + y * ry) for x, y in ln], False, .9)
            cv.drawPath(q, stroke(hi, 4.2))
    if st == 'baby':
        b = bounce
        q = skia.Path()                               # one curl: the hero's tuft, before the hair arrives
        q.moveTo(hx + s - rx * .14, hy - ry * .96)
        q.cubicTo(hx + s - rx * .3, hy - ry * 1.5 - b, hx + s + rx * .2, hy - ry * 1.6 - b, hx + s + rx * .46 + b * .5, hy - ry * 1.34 - b)
        q.cubicTo(hx + s + rx * .16, hy - ry * 1.36 - b * .5, hx + s + rx * .1, hy - ry * 1.22, hx + s + rx * .2, hy - ry * .97)
        q.close()
        shape(cv, q, c, ink, 3.6)
    elif st == 'tuft':
        cap([(-1.03, -.18), (-.98, -.74), (-.55, -1.08), (.05, -1.16), (.66, -1.03), (1.02, -.66), (1.03, -.2),
             (.86, -.5), (.5, -.62), (.1, -.52), (-.18, -.72), (-.55, -.6), (-.86, -.46)],
            [[(-.62, -.86), (-.3, -1.0), (.05, -1.0)]])
        b = bounce
        q = skia.Path()                               # the tuft: our hero's signature
        q.moveTo(hx + s - rx * .16, hy - ry * 1.08)
        q.cubicTo(hx + s - rx * .34, hy - ry * 1.62 - b, hx + s + rx * .2, hy - ry * 1.72 - b, hx + s + rx * .55 + b * .5, hy - ry * 1.44 - b)
        q.cubicTo(hx + s + rx * .2, hy - ry * 1.46 - b * .5, hx + s + rx * .18, hy - ry * 1.3, hx + s + rx * .28, hy - ry * 1.09)
        q.close()
        shape(cv, q, c, ink, 3.6)
        w = skia.Path()
        w.moveTo(hx + s - rx * .04, hy - ry * 1.3)
        w.quadTo(hx + s + rx * .02, hy - ry * 1.52 - b, hx + s + rx * .28, hy - ry * 1.52 - b)
        cv.drawPath(w, stroke(hi, 4))
    elif st == 'short':
        cap([(-1.02, -.12), (-.96, -.76), (-.5, -1.1), (.2, -1.13), (.78, -.96), (1.02, -.56), (1.02, -.12),
             (.84, -.54), (.3, -.7), (-.3, -.64), (-.82, -.48)], [[(-.5, -.9), (0, -1.0), (.5, -.9)]])
    elif st in ('bob', 'long'):
        cap([(-1.08, .05), (-1.02, -.74), (-.5, -1.14), (.2, -1.17), (.82, -.98), (1.08, -.4), (1.08, .05),
             (.82, -.42), (.55, -.62), (.12, -.66), (-.1, -.44), (-.55, -.6), (-.86, -.38)],
            [[(-.66, -.86), (-.2, -1.02), (.4, -.96)]])
    elif st == 'pigtails':
        cap([(-1.02, -.14), (-.96, -.78), (-.45, -1.12), (.3, -1.12), (.92, -.82), (1.02, -.14),
             (.78, -.55), (.4, -.7), (0, -.44), (-.4, -.7), (-.8, -.52)], [[(-.6, -.9), (-.1, -1.0), (.4, -.93)]])
        for sx in (-1, 1):
            shape(cv, oval(hx + sx * rx * .93, hy - ry * .48, 8, 8), ch['accent'], ink, 3)
    elif st == 'bun':
        cap([(-1.02, -.08), (-.96, -.76), (-.45, -1.1), (.3, -1.12), (.9, -.84), (1.02, -.08),
             (.78, -.6), (.25, -.74), (-.1, -.66), (-.55, -.62), (-.85, -.42)], [[(-.5, -.9), (0, -1.0), (.45, -.92)]])
    elif st == 'curly':
        pts = [(-1.0, -.2), (-1.05, -.62), (-.78, -.98), (-.38, -1.16), (.06, -1.2), (.5, -1.13), (.86, -.92), (1.05, -.56), (1.0, -.2)]
        for x, y in pts:
            shape(cv, oval(hx + x * rx * .96, hy + y * ry * .96, rx * .27, ry * .27), c, ink, 3.6)
        for x, y in pts:
            cv.drawPath(oval(hx + x * rx * .96, hy + y * ry * .96, rx * .25, ry * .25), fill(c))
        for x, y in pts[1:-1]:
            cv.drawArc(skia.Rect.MakeXYWH(hx + x * rx * .96 - 9, hy + y * ry * .96 - 9, 18, 18), 190, 110, False, stroke(hi, 3.4))
    elif st == 'bald':
        for sx in (-1, 1):
            p = smooth([(hx + sx * rx * .98, hy - ry * .45), (hx + sx * rx * 1.2, hy - ry * .1), (hx + sx * rx * 1.02, hy + ry * .22),
                        (hx + sx * rx * .9, hy - ry * .1)])
            shape(cv, p, c, ink, 3.2)
    if ch.get('hat') == 'cap':
        p = smooth([(hx - rx * 1.04, hy - ry * .46), (hx - rx * .8, hy - ry * 1.12), (hx, hy - ry * 1.36),
                    (hx + rx * .8, hy - ry * 1.12), (hx + rx * 1.04, hy - ry * .46), (hx, hy - ry * .62)])
        shape(cv, p, ch['accent'], ink, 3.6)
        shape(cv, smooth([(hx - rx * .6 + s * 3, hy - ry * .66), (hx + rx * .7 + s * 3, hy - ry * .7), (hx + rx * 1.35 + s * 3, hy - ry * .46),
                          (hx + rx * .5 + s * 3, hy - ry * .48)]), mix(ch['accent'], '#000000', .18), ink, 3.2)
    elif ch.get('hat') == 'chef':
        for dx, r in ((-.45, .36), (0, .46), (.45, .36)):
            shape(cv, oval(hx + dx * rx, hy - ry * 1.38, r * rx, r * ry), '#fffdf6', ink, 3.4)
        shape(cv, rrect(hx - rx * .72, hy - ry * 1.32, rx * 1.44, ry * .56, 8), '#fffdf6', ink, 3.4)
    elif ch.get('hat') == 'detective':
        p = smooth([(hx - rx * .88, hy - ry * .72), (hx - rx * .55, hy - ry * 1.36), (hx, hy - ry * 1.46), (hx + rx * .55, hy - ry * 1.36),
                    (hx + rx * .88, hy - ry * .72)])
        shape(cv, p, '#8a6a43', ink, 3.6)
        shape(cv, smooth([(hx - rx * 1.32, hy - ry * .66), (hx, hy - ry * .92), (hx + rx * 1.32, hy - ry * .66), (hx, hy - ry * .74)]), '#705432', ink, 3.4)
        cv.drawLine(hx - rx * .72, hy - ry * .95, hx + rx * .72, hy - ry * .95, stroke('#5a3f24', 6))

def _eye(cv, ch, x, y, f, w, h, side):
    ink = ch['ink']
    style = f['eye']
    if style in ('happy', 'shut'):
        q = skia.Path()
        d = -h * .5 if style == 'happy' else h * .36
        q.moveTo(x - w * .82, y - d * .25)
        q.quadTo(x, y + d, x + w * .82, y - d * .25)
        cv.drawPath(q, stroke(ink, 4.6))
        return
    wd = f['wide']
    w *= 1 + wd * .2
    h *= 1 + wd * .16
    lid = max(0.0, min(1.0, f['lid']))
    if lid > .93:
        q = skia.Path()
        q.moveTo(x - w * .85, y)
        q.quadTo(x, y + h * .34, x + w * .85, y)
        cv.drawPath(q, stroke(ink, 4.4))
        return
    white = squircle(x, y, w, h, 2.2, 36)
    cv.save()
    cut = y - h + 2 * h * lid
    cv.clipRect(skia.Rect.MakeLTRB(x - w - 8, cut, x + w + 8, y + h + 8), True)
    cv.drawPath(white, stroke(ink, 5.4))
    cv.drawPath(white, fill('#ffffff'))
    cv.save()
    cv.clipPath(white, doAntiAlias=True)
    ir = min(w, h) * .74 * (.62 + .38 * f['pup'])
    ix = x + f['px'] * .9
    iy = y + f['py'] + h * .08
    cv.drawCircle(ix, iy, ir, fill(ch['iris']))
    cv.drawCircle(ix, iy + ir * .34, ir * .6, fill('#2f8f99', .55, blur=2.5))
    cv.drawCircle(ix - ir * .32, iy - ir * .36, ir * .34, fill('#ffffff'))
    cv.drawCircle(ix + ir * .38, iy + ir * .3, ir * .17, fill('#ffffff', .9))
    cv.drawRect(skia.Rect.MakeLTRB(x - w, y - h, x + w, max(cut, y - h) + h * .22), fill(ch['skin_shade'], .38, blur=3))
    cv.restore()
    cv.restore()
    if lid > .02:                      # the upper lid line, with a skin coloured lid above it
        half = w * math.sqrt(max(0.05, 1 - ((cut - y) / h) ** 2)) + 2
        q = skia.Path()
        q.moveTo(x - half - 1.5, cut + 1)
        q.quadTo(x, cut - 3 * (1 - lid), x + half + 1.5, cut + 1)
        cv.drawPath(q, stroke(ink, 4.6))
    if ch.get('lashes'):
        ex = x + side * w * .9
        cv.drawLine(ex, max(cut, y - h * .55), ex + side * 6, max(cut, y - h * .55) - 4, stroke(ink, 3.2))

def draw_face(cv, ch, hx, hy, rx, ry, f, yaw, pitch, turn=0.0):
    ink = ch['ink']
    at = abs(turn)
    far = 1 if turn > 0 else 0                          # the eye on the far side of a turned head
    ox, oy = (yaw * .34 + turn * .42) * rx, pitch * ry * .2
    squeeze = [1 - max(0, -yaw) * .06 - max(0, yaw) * .2, 1 - max(0, yaw) * .06 - max(0, -yaw) * .2]
    if at > .05:
        squeeze[far] *= 1 - .45 * at
    ey = hy + ry * .04 + oy
    spread = rx * .37 * (1 - .12 * abs(yaw)) * (1 - .30 * at)
    exs = [hx + ox - spread, hx + ox + spread]
    for i, side in enumerate((-1, 1)):
        ex = exs[i]
        if at > .8 and i == far:
            continue
        if f['blush'] > .02:
            bx, by = ex + side * rx * .14, ey + ry * .33
            cv.drawOval(skia.Rect.MakeXYWH(bx - 11, by - 6.5, 22, 13), fill('#ff7f66', .42 * f['blush'], blur=4.5))
        _eye(cv, ch, ex, ey, f, rx * .205 * squeeze[i], ry * .265, side)
        br = f['lbr'] if i == 0 else f['rbr']
        ba = f['lba'] if i == 0 else f['rba']
        bw = rx * .2 * squeeze[i]
        by = ey - ry * .43 - br - f['wide'] * 4
        inner, outer = ex - side * bw, ex + side * bw
        q = skia.Path()
        q.moveTo(inner, by + ba * .45)
        q.quadTo(ex, by - 4.5, outer, by - ba * .45)
        cv.drawPath(q, stroke(mix(ch['hair'], '#3a1a10', .5) if ch['hair_style'] != 'bald' else ink, 6.2))
    if f['sweat'] > .4:
        sx, sy = hx + rx * .72, hy - ry * .42
        d = skia.Path()
        d.moveTo(sx, sy - 11)
        d.cubicTo(sx + 9, sy + 1, sx + 8, sy + 9, sx, sy + 9)
        d.cubicTo(sx - 8, sy + 9, sx - 9, sy + 1, sx, sy - 11)
        shape(cv, d, '#9fe4ff', ink, 2.4)
    if f['tear'] > .4:
        for i, side in enumerate((-1, 1)):
            d = smooth([(exs[i] + side * 6, ey + 11), (exs[i] + side * 10, ey + 30), (exs[i] + side * 5, ey + 38), (exs[i] + side * 1, ey + 28)])
            shape(cv, d, '#8fdcff', ink, 2.0)
    # nose
    nx, ny = hx + ox * 1.25, ey + ry * .26
    nd = -1 if turn < -.05 else 1
    q = skia.Path()
    q.moveTo(nx - 2 * nd, ny - 4)
    q.quadTo(nx + (6 + abs(yaw) * 6 + at * 10) * nd, ny + 1, nx - 2 * nd, ny + 3)
    if at <= .6:
        cv.drawPath(q, stroke(mix(ch['skin_shade'], '#8a3b20', .35), 3.4))
    # mouth
    mx, my = hx + ox * 1.15 + f['mx'], hy + ry * .55 + oy * .9
    half = rx * .2 * f['mw'] * (1 - .3 * at)
    o, c, r = max(0, f['mo']), f['mc'], f['mr']
    if o < .08:
        q = skia.Path()
        q.moveTo(mx - half, my - c * 5)
        q.quadTo(mx, my + c * 11, mx + half, my - c * 5 + (f['mx'] * -.6))
        cv.drawPath(q, stroke(ink, 4.4))
    else:
        h = 4 + o * ry * .34
        if r > .5:
            m = oval(mx, my + h * .2, half * .8, h * .62)
        else:
            m = skia.Path()
            m.moveTo(mx - half, my - c * 3)
            m.quadTo(mx, my + (3 - c * 3), mx + half, my - c * 3)
            m.cubicTo(mx + half * .9, my + h * .9, mx + half * .45, my + h * 1.1, mx, my + h * 1.1)
            m.cubicTo(mx - half * .45, my + h * 1.1, mx - half * .9, my + h * .9, mx - half, my - c * 3)
            m.close()
        cv.drawPath(m, stroke(ink, 5.2))
        cv.drawPath(m, fill('#5a1626'))
        cv.save()
        cv.clipPath(m, doAntiAlias=True)
        cv.drawOval(skia.Rect.MakeXYWH(mx - half * .7, my + h * .66, half * 1.4, h * .8), fill('#ff6f7d'))
        if f['teeth'] > .5 and o > .25:
            cv.drawRect(skia.Rect.MakeXYWH(mx - half, my - 12, half * 2, 12 + 3.5 + o * 3), fill('#fffdf5'))
        cv.restore()
    if ch.get('beard') == 'mustache':
        p = smooth([(mx, my - 9), (mx + half * 1.1, my - 12), (mx + half * 1.9, my - 1), (mx + half * .8, my - 3), (mx, my - 4),
                    (mx - half * .8, my - 3), (mx - half * 1.9, my - 1), (mx - half * 1.1, my - 12)])
        shape(cv, p, ch['hair'], ink, 2.6)
    if ch.get('glasses'):
        for i in range(2):
            if at > .8 and i == far:
                continue
            cv.drawCircle(exs[i], ey, rx * .27, stroke('#3b2f52', 4.2))
            cv.drawCircle(exs[i], ey, rx * .27, fill('#bfeaff', .14))
            cv.drawLine(exs[i] - 9, ey - 9, exs[i] - 3, ey - 14, stroke('#ffffff', 3, .8))
        cv.drawLine(exs[0] + rx * .27, ey - 2, exs[1] - rx * .27, ey - 2, stroke('#3b2f52', 4))

def draw_head(cv, ch, hx, hy, rx, ry, f, yaw, pitch, bounce=0.0, rim='#ffd9a0', back=False, turn=0.0):
    ink = ch['ink']
    at = abs(turn)
    if ch.get('kind') == 'baby':
        ch = dict(ch, hair_style='baby')
    _hair_back(cv, ch, hx - yaw * 5 - turn * rx * .2, hy, rx, ry)
    head = squircle(hx, hy, rx, ry, 2.45)
    for s in (-1, 1):                                  # ears
        if s * yaw < .35 and at < .3:
            ex = hx + s * (rx * .99) - yaw * 8
            shape(cv, oval(ex, hy + ry * .14, 9, 12), ch['skin'], ink, 3.4)
    cv.drawPath(head, stroke(ink, 7.6))
    cv.drawPath(head, fill(ch['skin'], shader=rad((hx - rx * .25, hy - ry * .35), rx * 1.75,
                                                 [mix(ch['skin'], '#ffffff', .35), ch['skin'], ch['skin_shade']], [0, .55, 1])))
    cv.save()
    cv.clipPath(head, doAntiAlias=True)
    cv.drawPath(squircle(hx - 7, hy - 8, rx, ry, 2.45), stroke(rim, 1, 0))
    edge = skia.Path()
    edge.addPath(head)
    cv.translate(-6, 2)
    cv.drawPath(edge, stroke(rim, 6, .75, blur=1.6))   # warm rim light on the right edge
    cv.restore()
    for s in (-1, 1):                                  # inner ear line
        if s * yaw < .35 and at < .3:
            ex = hx + s * (rx * 1.02) - yaw * 8
            cv.drawArc(skia.Rect.MakeXYWH(ex - 4, hy + ry * .14 - 5, 8, 10), 90 if s < 0 else -90, 150, False, stroke(ch['skin_shade'], 2.4))
    if back:                                           # seen from behind: hair covers the head, no face
        if ch['hair_style'] not in ('bald', 'baby'):
            cv.save()
            cv.clipPath(head, doAntiAlias=True)
            hb = skia.Path()
            hb.moveTo(hx - rx * 1.5, hy - ry * 2)
            hb.lineTo(hx + rx * 1.5, hy - ry * 2)
            hb.lineTo(hx + rx * 1.5, hy + ry * .3)
            hb.quadTo(hx, hy + ry * 1.05, hx - rx * 1.5, hy + ry * .3)
            hb.close()
            shape(cv, hb, ch['hair'], ink, 4)
            q = skia.Path()
            q.moveTo(hx - rx * .55, hy - ry * .1)
            q.quadTo(hx - rx * .1, hy + ry * .2, hx + rx * .3, hy)
            cv.drawPath(q, stroke(ch['hair_hi'], 4.2))
            cv.restore()
    else:
        draw_face(cv, ch, hx, hy, rx, ry, f, yaw, pitch, turn)
    _hair_front(cv, ch, hx - turn * rx * .09, hy, rx, ry, yaw + turn * .9, bounce)
    if at >= .3 and not back:
        near = -1 if turn > 0 else 1
        ex = hx + near * rx * (.99 - .72 * min(1, at))          # the near ear moves towards the middle
        shape(cv, oval(ex, hy + ry * .16, 9.5, 12.5), ch['skin'], ink, 3.2)
        cv.drawArc(skia.Rect.MakeXYWH(ex - 4, hy + ry * .16 - 5, 8, 10), 90 if near < 0 else -90, 150, False, stroke(ch['skin_shade'], 2.6))
    if at > .6 and not back:                                    # in profile the nose breaks the outline
        d = 1 if turn > 0 else -1
        ny = hy + ry * .30 + pitch * ry * .2
        nose = skia.Path()
        nose.moveTo(hx + d * rx * .90, ny - 11)
        nose.cubicTo(hx + d * rx * 1.20, ny - 6, hx + d * rx * 1.22, ny + 9, hx + d * rx * .92, ny + 9)
        cv.drawPath(nose, stroke(ink, 6.4))
        cv.drawPath(nose, fill(ch['skin']))

def _torso(cv, ch, b, cx_top, cx_bot, sh, hem, sw, yaw, turn=0.0):
    ink = ch['ink']
    w = 1 - abs(yaw) * .14 - abs(turn) * .26
    hw, hb = sw * w + 5, sw * w * 1.12 + 5
    body = skia.Path()
    body.moveTo(cx_top - hw * .55, sh - 5)
    body.cubicTo(cx_top - hw * 1.08, sh - 2, cx_top - hw * 1.08, sh + 14, cx_bot - hb, hem - 6)
    body.quadTo(cx_bot - hb, hem + 5, cx_bot - hb + 10, hem + 5)
    body.lineTo(cx_bot + hb - 10, hem + 5)
    body.quadTo(cx_bot + hb, hem + 5, cx_bot + hb, hem - 6)
    body.cubicTo(cx_top + hw * 1.08, sh + 14, cx_top + hw * 1.08, sh - 2, cx_top + hw * .55, sh - 5)
    body.close()
    o = ch['outfit'] if not ch.get('_back') else None
    cv.drawPath(body, stroke(ink, 7.4))
    cv.drawPath(body, fill(ch['top'], shader=lin((cx_top - hw, sh), (cx_top + hw, hem), [ch['top_hi'], ch['top'], ch['top_shade']], [0, .45, 1])))
    cv.save()
    cv.clipPath(body, doAntiAlias=True)
    mx = cx_top + (yaw * .5 + turn * .78) * sw
    bx = cx_bot + (yaw * .5 + turn * .78) * sw
    H = hem - sh
    if o == 'jacket':
        v = path([(mx - hw * .42, sh - 8), (mx + hw * .42, sh - 8), (mx + 1, sh + H * .48), (mx - 1, sh + H * .48)], True)
        shape(cv, v, ch['shirt'], ink, 2.6)
        cv.drawLine(mx, sh + H * .48, bx, hem + 6, stroke(ink, 3))
        for s in (-1, 1):
            lap = path([(mx + s * hw * .42, sh - 8), (mx + s * hw * .66, sh + H * .2), (mx + s * hw * .2, sh + H * .28), (mx + s * 2, sh + H * .5)], True)
            shape(cv, lap, ch['top_hi'], ink, 2.4)
            pk = skia.Path()
            pk.moveTo(bx + s * hb * .32, hem - H * .24)
            pk.quadTo(bx + s * hb * .62, hem - H * .2, bx + s * hb * .86, hem - H * .32)
            cv.drawPath(pk, stroke(ink, 2.6))
            cv.drawLine(bx + s * hb * .34, hem - H * .17, bx + s * hb * .84, hem - H * .24,
                        skia.Paint(AntiAlias=True, Color=col(ink, .55), StrokeWidth=1.6, Style=skia.Paint.kStroke_Style,
                                   PathEffect=skia.DashPathEffect.Make([4, 4], 0)))
        cv.drawCircle(mx + 6, sh + H * .62, 3.2, fill(ch['accent']))
        cv.drawCircle(mx + 6, sh + H * .8, 3.2, fill(ch['accent']))
    elif o == 'sweater':
        cv.drawRect(skia.Rect.MakeLTRB(mx - hw * 2, sh + H * .3, mx + hw * 2, sh + H * .48), fill(ch['accent']))
        cv.drawLine(mx - hw * 2, sh + H * .3, mx + hw * 2, sh + H * .3, stroke(ink, 2))
        cv.drawLine(mx - hw * 2, sh + H * .48, mx + hw * 2, sh + H * .48, stroke(ink, 2))
        cv.drawRect(skia.Rect.MakeLTRB(bx - hb * 2, hem - 8, bx + hb * 2, hem + 8), fill(ch['top_shade']))
        cv.drawLine(bx - hb * 2, hem - 8, bx + hb * 2, hem - 8, stroke(ink, 2.2))
        cv.drawOval(skia.Rect.MakeXYWH(mx - hw * .5, sh - 14, hw, 20), fill(ch['top_shade']))
    elif o == 'pajamas':
        for i in range(-6, 7):
            cv.drawLine(mx + i * 13, sh - 12, bx + i * 14, hem + 10, stroke('#ffffff', 4, .55))
        cv.drawLine(mx, sh - 4, bx, hem + 6, stroke(ink, 2.6))
        for t in (.28, .5, .72):
            cv.drawCircle(mx + 5, sh + H * t, 3, fill('#ffffff'))
        for s in (-1, 1):
            shape(cv, path([(mx, sh + 3), (mx + s * hw * .5, sh - 8), (mx + s * hw * .48, sh + 12)], True), '#ffffff', ink, 2.2)
    elif o == 'apron':
        ap = path([(mx - hw * .45, sh + 8), (mx + hw * .45, sh + 8), (bx + hb * .72, hem + 12), (bx - hb * .72, hem + 12)], True)
        shape(cv, ap, ch['shirt'], ink, 2.8)
        cv.drawLine(mx - hw * .45, sh + 8, mx - hw * .3, sh - 10, stroke(ch['shirt'], 6))
        cv.drawLine(mx + hw * .45, sh + 8, mx + hw * .3, sh - 10, stroke(ch['shirt'], 6))
        shape(cv, rrect(bx - hb * .34, hem - H * .34, hb * .68, H * .2, 5), ch['shirt'], ink, 2.2)
    elif o == 'coat':
        cv.drawLine(mx, sh - 8, bx, hem + 6, stroke(ink, 3))
        v = path([(mx - hw * .36, sh - 8), (mx + hw * .36, sh - 8), (mx, sh + H * .3)], True)
        shape(cv, v, ch['shirt'], ink, 2.4)
        shape(cv, path([(mx - 5, sh - 1), (mx + 5, sh - 1), (mx + 6, sh + H * .2), (mx, sh + H * .28), (mx - 6, sh + H * .2)], True), ch['accent'], ink, 2)
        for t in (.45, .62, .8):
            cv.drawCircle(mx + 8, sh + H * t, 3.4, fill(ink))
    elif o == 'dress':
        for i, (dx, dy) in enumerate(((-.6, .35), (.3, .25), (-.1, .6), (.65, .65), (-.55, .82), (.2, .9))):
            cv.drawCircle(mx + dx * hw, sh + H * dy, 4, fill(ch['shirt'], .9))
        cv.drawLine(mx - hw * 2, sh + H * .48, mx + hw * 2, sh + H * .48, stroke(ink, 2.4))
    cv.drawPath(body, stroke('#000000', 9, .09, blur=4))
    cv.restore()

def draw(cv, ch, p, f, t=0.0, items=None, rim='#ffd9a0'):
    """Draw one character with its feet at the canvas origin.
    p: pose dict, f: face dict, t: time (for breathing), items: {'r': fn, 'l': fn} drawn in the hands."""
    if p.get('back', 0) > .5:
        ch = dict(ch, _back=1)
    b = BODY[ch.get('kind', 'child')]
    ink = ch['ink']
    q = p['squash']
    breathe = math.sin(t * 2.2 + ch.get('phase', 0)) * .009
    cv.save()
    cv.translate(0, -p['hop'])
    if abs(p['rot']) > .1:
        cv.rotate(p['rot'], 0, b['sh'])
    cv.scale(1 + q * .8, 1 - q - breathe)
    sit = max(0, min(1, p['sit']))
    drop = sit * (-b['hip'] * .42)                     # sitting lowers the whole upper body
    hip, sh, hem = b['hip'] + drop, b['sh'] + drop, b['hem'] + drop
    lean = math.radians(p['lean'])
    cx_bot = 0.0
    cx_top = math.sin(lean) * (hip - sh) * 1.0
    yaw, pitch = p['yaw'], p['pitch']
    turn = max(-1.0, min(1.0, p.get('turn', 0)))
    at = abs(turn)
    far = (1 if turn > 0 else -1) if at > .25 else 0     # this side of the body is behind the torso
    if p.get('crawl', 0) > .5:
        _crawl(cv, ch, p, f, b, t, rim)
        cv.restore()
        return
    # legs
    legs = []
    for s, fx, fy in sorted(((-1, p['lfx'], p['lfy']), (1, p['rfx'], p['rfy'])), key=lambda q: q[0] != far):
        hx0 = s * b['sw'] * .48 * (1 - .65 * at)
        foot = (s * b['sw'] * .58 * (1 - .6 * at) + fx + yaw * 3, -7 - fy)
        if sit > .5:
            knee = (s * b['sw'] * 1.25 + fx, hip + 12)
            leg = _noodle((hx0, hip), knee, (s * b['sw'] * .9 + fx, foot[1]))
        else:
            L = (-b['hip'] - 7) * .502        # nearly straight at rest, bends when a foot lifts
            knee, foot2 = _ik(hx0, hip, foot[0], foot[1], L, L, -s)
            leg = _noodle((hx0, hip), knee, foot2)
            foot = foot2
        legs.append((leg, foot if sit <= .5 else (s * b['sw'] * .9 + fx, foot[1]), s))
    for leg, foot, s in legs:
        _tube(cv, leg, b['lw'], ch['pants'], ink, 3.6, mix(ch['pants'], '#ffffff', .25))
    for leg, foot, s in legs:
        sx, sy = foot[0] + s * 2 * (1 - at) + yaw * 6 + turn * 6, foot[1]
        w = b['lw'] * .84
        cv.save()
        if turn < -.3:                                   # the toe points where the body faces
            cv.translate(sx, sy); cv.scale(-1, 1); cv.translate(-sx, -sy)
        shoe = smooth([(sx - w, sy - 3), (sx - w * .2, sy - 8), (sx + w * .9, sy - 5), (sx + w * 1.12 + s * 2, sy + 4),
                       (sx + w * .5, sy + 8), (sx - w * .8, sy + 8), (sx - w * 1.1, sy + 3)])
        shape(cv, shoe, ch['shoes'], ink, 3.6)
        cv.drawLine(sx - w * .8, sy + 4.5, sx + w * .8, sy + 4.5, stroke('#ffffff', 3.4, .9))
        cv.restore()
    # arm geometry
    arms = []
    L = b['arm']
    for s, ax, ay, bend, hand, front, key in ((-1, p['lx'], p['ly'], p['lb'], p['lh'], p['lfront'], 'l'),
                                              (1, p['rx'], p['ry'], p['rb'], p['rh'], p['rfront'], 'r')):
        shx = cx_top + s * b['sw'] * (1 - abs(yaw) * .14 - at * .55) * .94 - turn * b['sw'] * .18
        shy = sh + 10
        tx, ty = shx + s * ax * L, shy + ay * L
        ty += math.sin(t * 2.2 + ch.get('phase', 0) + .6) * .9
        e, h = _ik(shx, shy, tx, ty, L * .52, L * .5, -s * (1 if bend >= 0 else -1))
        arms.append(((shx, shy), e, h, hand, s, key, front and not (s * yaw > .55) and s != far))

    def arm(a):
        s0, e, h, hand, side, key, _ = a
        ang = math.atan2(h[1] - e[1], h[0] - e[0])
        ux, uy = math.cos(ang), math.sin(ang)
        wrist = (h[0] - ux * 3, h[1] - uy * 3)
        _tube(cv, _noodle(s0, e, wrist), b['aw'], ch['top'], ink, 3.6, ch['top_hi'])
        nx, ny = -uy, ux
        w = b['aw'] * .56
        cx, cy = wrist[0] - ux * 4, wrist[1] - uy * 4
        cuff = path([(cx + nx * w, cy + ny * w), (wrist[0] + nx * w * 1.05, wrist[1] + ny * w * 1.05),
                     (wrist[0] - nx * w * 1.05, wrist[1] - ny * w * 1.05), (cx - nx * w, cy - ny * w)], True)
        shape(cv, cuff, ch['top_shade'], ink, 2.4)
        hx_, hy_ = h[0] + ux * 8, h[1] + uy * 8
        item = (items or {}).get(key)
        if item:
            cv.save()
            cv.translate(hx_, hy_)
            item(cv, side)
            cv.restore()
        draw_hand(cv, hx_, hy_, ang, hand, ch, b['aw'] * .56, side)

    for a in arms:
        if not a[6]:
            arm(a)
    # neck + torso
    hx = cx_top + p['hx'] + yaw * 3 + turn * 7
    hy = b['head'] + drop + p['hy'] + (p['squash'] * 10)
    neck = rrect(cx_top - 9, sh - 16, 18, 22, 7)
    shape(cv, neck, ch['skin_shade'], ink, 3.2)
    _torso(cv, ch, b, cx_top, cx_bot, sh, hem, b['sw'], yaw, turn)
    # head (in front of the collar, behind the hands)
    cv.save()
    cv.rotate(p['tilt'] + p['lean'] * .6, hx, sh - 6)
    bounce = math.sin(t * 3.1) * 1.4 - p['hop'] * .12
    draw_head(cv, ch, hx, hy, b['rx'], b['ry'], f, yaw, pitch, bounce, rim, back=bool(ch.get('_back')), turn=turn)
    cv.restore()
    for a in arms:
        if a[6]:
            arm(a)
    cv.restore()

def _crawl(cv, ch, p, f, b, t, rim):
    """On hands and knees, seen from the side, head turned to the camera."""
    ink = ch['ink']
    d = 1 if p.get('turn', 0) >= 0 else -1
    ph = p.get('phase', 0)
    hip = (-d * b['sw'] * 1.25, -b['arm'] * .92 - 4)
    sh = (d * b['sw'] * .95, -b['arm'] * 1.02 - 6)
    def limb(root, end, mid, w, colour, hi, hand=None):
        _tube(cv, _noodle(root, mid, end), w, colour, ink, 3.6, hi)
        if hand == 'shoe':
            shape(cv, oval(end[0] - d * 4, end[1], w * .72, w * .46), ch['shoes'], ink, 3.4)
        elif hand:
            shape(cv, oval(end[0] + d * 3, end[1], w * .66, w * .5), ch['skin'], ink, 3.4)
    for near in (False, True):
        k = math.sin(ph + (0 if near else math.pi))
        up = max(0, math.cos(ph + (0 if near else math.pi))) * 9
        dx = 0 if near else d * 10
        dim = 0 if near else .2
        knee = (hip[0] + d * (6 + k * 10) + dx, -7 - up)
        limb((hip[0] + dx, hip[1]), (knee[0] - d * b['sw'] * 1.1, -8 - up * .4), knee, b['lw'], mix(ch['pants'], '#000000', dim), None, 'shoe')
        hand = (sh[0] + d * (8 - k * 13) + dx, -6 - (max(0, -math.cos(ph + (0 if near else math.pi)))) * 10)
        limb((sh[0] + dx, sh[1] + 4), hand, ((sh[0] + hand[0]) / 2 + dx + d * 2, (sh[1] + hand[1]) / 2), b['aw'], mix(ch['top'], '#000000', dim), None, 'hand')
        if not near:
            _tube(cv, _noodle((hip[0] - d * 4, hip[1]), ((hip[0] + sh[0]) / 2, min(hip[1], sh[1]) - 5), (sh[0], sh[1])),
                  b['sw'] * 1.55, ch['top'], ink, 3.8, ch['top_hi'])
    hx, hy = sh[0] + d * b['rx'] * .55, sh[1] - b['ry'] * .52 + math.sin(ph * 2) * 2.5
    draw_head(cv, ch, hx, hy, b['rx'] * .94, b['ry'] * .94, f, p['yaw'] * .4, p['pitch'] - .15, -2, rim, turn=d * .42)

def make(**kw):
    c = dict(BASE)
    c.update(kw)
    return c
