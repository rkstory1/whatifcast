"""What makes a flat puppet sit inside a rendered room: light and colour taken from the plate, a rim light by time
of day, light wrap, cast and contact shadows, depth of field; plus the things that pass in front of the camera."""
import math, random, zlib
from functools import lru_cache
import numpy as np
import cv2
import skia
import puppet as P
from draw import col, mix, fill, stroke, lin, path, smooth, oval

W, H = 1920, 1080
LIN = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kNone)
# rim colour, rim strength, shade colour, shade strength, side the light comes from (-1 left)
TIME = {'day': ('#fff4d6', .55, '#3a2a6a', .20, -1), 'morning': ('#ffe3bc', .75, '#4a2f72', .22, -1),
        'golden': ('#ffc565', .95, '#5a2a63', .30, 1), 'evening': ('#ff9a72', .90, '#2b2060', .34, 1),
        'night': ('#9cc6ff', .68, '#0b1248', .42, -1), 'frozen': ('#c4efff', .72, '#141a66', .38, -1)}

def snapshot(buf):
    return skia.Image.fromarray(buf.copy(), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)

def layer(w, h):
    buf = np.zeros((h, w, 4), np.uint8)
    # the surface must be premultiplied: skia-python's default for an array is unpremultiplied
    return buf, skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)

def paint(mode=None, a=1.0, blur=0.0, cf=None):
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(a)
    if mode is not None:
        p.setBlendMode(mode)
    if blur > .3:
        p.setImageFilter(skia.ImageFilters.Blur(blur, blur))
    if cf is not None:
        p.setColorFilter(cf)
    return p

def flat(color):
    """A colour filter that turns a picture into a one colour silhouette."""
    c = col(color)
    return skia.ColorFilters.Blend(c, skia.BlendMode.kSrcIn)

def light_at(small, u, v):
    """The colour of the room around a point, from a tiny copy of the plate -> (r, g, b multipliers, brightness)."""
    h, w = small.shape[:2]
    x, y = int(np.clip(u / W * w, 1, w - 2)), int(np.clip(v / H * h, 1, h - 2))
    c = small[y - 1:y + 2, x - 1:x + 2].reshape(-1, 3).mean(0) / 255
    lum = float(c @ (.30, .59, .11)) + 1e-3
    tint = 1 + .18 * (np.clip(c / lum, .5, 1.6) - 1)
    k = .86 + .26 * min(.8, lum)
    return float(tint[0] * k), float(tint[1] * k), float(tint[2] * k)

def puppet_layer(draw_fn, box, scale, light, tint, back_img, frozen=False, warm=False):
    """draw_fn(canvas) draws the puppet with its feet at (0, 0), in puppet units. box = (left, top, right, bottom)
    in screen pixels around the puppet, scale = pixels per unit at the feet origin `box[4:]`.
    -> (lit image, silhouette image)"""
    x0, y0, x1, y1, u, v, sx = box
    w, h = x1 - x0, y1 - y0
    raw, s = layer(w, h)
    with s as cv:
        cv.translate(u - x0, v - y0)
        cv.scale(sx, scale)
        draw_fn(cv)
    s.flushAndSubmit()
    base = snapshot(raw)
    r, g, b = tint
    m = [r, 0, 0, 0, 0, 0, g, 0, 0, 0, 0, 0, b, 0, 0, 0, 0, 0, 1, 0]
    if frozen:                      # other people in a frozen world turn a pale ice blue
        a_ = .40
        lr, lg, lb = .30 * a_, .59 * a_, .11 * a_
        m = [r * (1 - a_ + lr), r * lg, r * lb, 0, .02, g * lr, g * (1 - a_ + lg), g * lb, 0, .03,
             b * lr, b * lg, b * (1 - a_ + lb), 0, .07, 0, 0, 0, 1, 0]
    rim, rim_a, shade, shade_a, side = TIME[light]
    if warm:
        rim, rim_a, shade_a = '#ffd48a', .9, shade_a * .6
    out, s = layer(w, h)
    k = scale
    with s as cv:
        cv.drawImage(base, 0, 0, LIN, paint(cf=skia.ColorFilters.Matrix(m)))
        atop = skia.BlendMode.kSrcATop
        # the side away from the light falls into shade, and the legs into the floor's shadow
        cx = u - x0
        a_side = lin((cx - 70 * k * side, 0), (cx - 8 * k * side, 0), [col(shade, 0), col(shade, shade_a)]) if side < 0 else \
            lin((cx - 70 * k * side, 0), (cx - 8 * k * side, 0), [col(shade, 0), col(shade, shade_a)])
        p = skia.Paint(Shader=a_side, BlendMode=atop)
        cv.drawRect(skia.Rect.MakeWH(w, h), p)
        foot = v - y0
        p = skia.Paint(Shader=lin((0, foot - 120 * k), (0, foot + 6 * k), [col(shade, 0), col(shade, shade_a * 1.15)]), BlendMode=atop)
        cv.drawRect(skia.Rect.MakeWH(w, h), p)
        # light wrap: the background bleeds over the edge of the figure
        if back_img is not None:
            eb, es = layer(w, h)
            with es as c2:
                c2.drawImage(base, 0, 0)
                c2.drawImage(base, 0, 0, LIN, paint(skia.BlendMode.kDstOut, 1.0, 7 * k))
                c2.drawImage(back_img, -x0, -y0, LIN, paint(skia.BlendMode.kSrcIn))
            es.flushAndSubmit()
            # only on the side the light comes from, or the figure gets a pale halo all round
            with es as c2:
                edge = cx + side * 75 * k
                c2.drawRect(skia.Rect.MakeWH(w, h), skia.Paint(
                    Shader=lin((cx, 0), (edge, 0), [col('#000000', 0), col('#000000', 1)]),
                    BlendMode=skia.BlendMode.kDstIn))
            es.flushAndSubmit()
            cv.drawImage(snapshot(eb), 0, 0, LIN, paint(atop, .22))
        # rim light on the edge that faces the light
        rb, rs = layer(w, h)
        with rs as c2:
            c2.drawImage(base, 0, 0, LIN, paint(cf=flat(rim)))
            c2.drawImage(base, -side * 5.0 * k, 2.0 * k, LIN, paint(skia.BlendMode.kDstOut))
        rs.flushAndSubmit()
        # overlay keeps the dark outline dark, so the rim colours the figure without a light fringe outside it
        cv.drawImage(snapshot(rb), 0, 0, LIN, paint(skia.BlendMode.kOverlay, rim_a * .8, .8 * k))
    s.flushAndSubmit()
    return snapshot(out), base

def shadows(cv, base, box, scale, light, standing=True):
    """A cast shadow (the figure's own shape laid on the floor) and a tight contact shadow under the feet."""
    x0, y0, x1, y1, u, v, sx = box
    rim, rim_a, shade, shade_a, side = TIME[light]
    k = scale
    if standing:
        cv.save()
        cv.translate(u, v)
        cv.concat(skia.Matrix.MakeAll(1, -.62 * side, 0, 0, -.20, 0, 0, 0, 1))
        cv.drawImage(base, x0 - u, y0 - v, LIN, paint(a=.24 if light in ('day', 'morning', 'golden') else .18, blur=4 * k, cf=flat('#1c1038')))
        cv.restore()
    for rw, rh, a, bl in ((78, 20, .26, 9), (48, 10, .42, 3)):
        cv.drawOval(skia.Rect.MakeXYWH(u - rw * k / 2 - rw * k * .12, v - rh * k / 2, rw * k * 1.24, rh * k), fill('#140a28', a, blur=max(1, bl * k)))

# ---------------------------------------------------------------- in front of the camera
def _leaf(cv, x, y, ang, size, c):
    cv.save(); cv.translate(x, y); cv.rotate(ang)
    p = path([(0, 0)], False)
    p = skia.Path(); p.moveTo(0, 0)
    p.quadTo(size * .5, -size * .36, size, 0); p.quadTo(size * .5, size * .36, 0, 0); p.close()
    cv.drawPath(p, fill(c))
    cv.drawLine(0, 0, size * .82, 0, stroke(mix(c, '#ffffff', .22), max(2, size * .03)))
    cv.restore()

@lru_cache(maxsize=24)
def dressing(kind, light, seed):
    """A still foreground piece on its own canvas (bigger than the screen edge it sits on), already out of focus."""
    r = random.Random(seed)
    w, h = 760, 620
    buf, s = layer(w, h)
    dim = .55 if light in ('night', 'frozen') else .12
    dimc = lambda c: mix(c, '#141a50', dim)
    with s as cv:
        if kind == 'plant':                      # a house plant in the lower corner
            cv.drawPath(smooth([(70, 620), (90, 500), (270, 500), (290, 620)]), fill(dimc('#c2603a')))
            for i in range(26):
                _leaf(cv, 180 + r.uniform(-50, 50), 500 + r.uniform(-30, 20), r.uniform(-165, -15), r.uniform(150, 330),
                      dimc(r.choice(('#2e8b57', '#37a366', '#226b46'))))
        elif kind == 'branch':                   # leaves hanging into the top corner
            cv.drawLine(-20, 60, 430, 190, stroke(dimc('#6a4630'), 26))
            for i in range(70):
                t = r.uniform(0, 1)
                _leaf(cv, t * 440 + r.uniform(-40, 40), 60 + t * 130 + r.uniform(-60, 70), r.uniform(0, 360), r.uniform(70, 140),
                      dimc(r.choice(('#4aa84a', '#63c04f', '#2f8a45'))))
        elif kind == 'grass':                    # tall grass and flowers at the bottom
            for i in range(150):
                x = r.uniform(0, 760); hh = r.uniform(60, 220)
                cv.drawPath(smooth([(x - 9, 625), (x + r.uniform(-30, 30), 620 - hh), (x + 9, 625)]), fill(dimc(r.choice(('#4caf50', '#7ed957', '#2e8b47')))))
            for i in range(9):
                x, y = r.uniform(40, 700), r.uniform(440, 560)
                for a in range(5):
                    cv.drawCircle(x + math.cos(a * 1.257) * 18, y + math.sin(a * 1.257) * 18, 15, fill(dimc(('#ff6f91', '#ffd43b', '#ffffff')[i % 3])))
                cv.drawCircle(x, y, 11, fill(dimc('#ff9f1c')))
        elif kind == 'curtain':                  # a curtain edge at the side
            for i, c in enumerate(('#d9534f', '#c0392b', '#e0655d', '#b33a30')):
                cv.drawPath(smooth([(-40 + i * 50, -40), (60 + i * 50, -40), (30 + i * 60, 320), (90 + i * 48, 680), (-40 + i * 40, 680)]), fill(dimc(c)))
    s.flushAndSubmit()
    return snapshot(buf)

def dress_shot(cv, kind, light, seed, side, t, zoom):
    img = dressing(kind, light, seed % 6)
    cv.save()
    if side > 0:
        cv.translate(W, 0); cv.scale(-1, 1)
    z = zoom ** 2.4                                   # nearer than the set, so it grows faster: parallax
    sway = math.sin(t * 1.4 + seed) * (1.2 if kind in ('branch', 'plant') else .4)
    if kind == 'branch':
        cv.translate(-60 - (z - 1) * 500, -110 - (z - 1) * 200); cv.rotate(sway)
    elif kind == 'curtain':
        cv.translate(-130 - (z - 1) * 700, 0); cv.scale(z, 1.8)
    elif kind == 'grass':
        cv.translate(-60 - (z - 1) * 400, 720 + (z - 1) * 260 - 60); cv.rotate(sway, 380, 620)
    else:
        cv.translate(-170 - (z - 1) * 600, 640 + (z - 1) * 300 - 60); cv.rotate(sway, 180, 600)
    cv.drawImage(img, 0, 0, LIN, paint(blur=7))
    cv.restore()

def passer(cv, kind, t, dur, direction, light, seed):
    """Something crossing in front of the camera: a person, a bird, a ball, a cat, falling leaves."""
    r = random.Random(seed)
    u = t / max(.6, dur)
    x = -350 + (W + 700) * u if direction > 0 else W + 350 - (W + 700) * u
    dim = .5 if light in ('night', 'frozen') else .12
    if kind == 'person':
        ch = extra(seed % 997)
        ph = t * 6.5
        buf, s = layer(560, 900)
        with s as c2:
            c2.translate(280, 1180)
            c2.scale(4.2, 4.2)
            P.draw(c2, ch, P.pose('idle', turn=.95 * direction, lfx=math.cos(ph) * 16, rfx=-math.cos(ph) * 16,
                                  lfy=max(0, math.sin(ph)) * 8, rfy=max(0, -math.sin(ph)) * 8), P.face('smile'), t=t)
        s.flushAndSubmit()
        m = skia.ColorFilters.Blend(col('#140c30', dim + .12), skia.BlendMode.kSrcATop)
        cv.drawImage(snapshot(buf), x - 280, H - 640 + abs(math.sin(ph)) * 14, LIN, paint(blur=11, cf=m))
    elif kind == 'bird':
        for i in range(3):
            bx, by = x - direction * i * 130, 190 + i * 55 + math.sin(t * 3 + i) * 30
            flap = math.sin(t * 17 + i * 2) * 30
            for side in (-1, 1):
                cv.drawPath(smooth([(bx, by - 6), (bx + side * 54, by - 16 - flap), (bx + side * 24, by + 4)]), fill(mix('#2b3a67', '#ffffff', .1)))
            cv.drawOval(skia.Rect.MakeXYWH(bx - 17, by - 10, 34, 22), fill('#2b3a67'))
    elif kind == 'ball':
        y = H - 130 - abs(math.sin(t * 4.2)) * 250
        cv.drawOval(skia.Rect.MakeXYWH(x - 80, H - 68, 160, 34), fill('#140a28', .3, blur=8))
        cv.save(); cv.translate(x, y); cv.rotate(x * .5)
        cv.drawCircle(0, 0, 78, fill('#e8483b')); cv.drawRect(skia.Rect.MakeXYWH(-76, -17, 152, 34), fill('#ffd43b'))
        cv.drawCircle(0, 0, 78, stroke('#123a45', 8))
        cv.restore()
    elif kind == 'cat':
        y = H - 70
        ph = t * 11
        cv.save(); cv.translate(x, y); cv.scale(direction * 1.5, 1.5)
        c = mix('#f08a3c', '#1a1450', dim)
        for i, lx in enumerate((-60, -30, 26, 54)):
            cv.drawLine(lx, -44, lx + math.sin(ph + i * 1.7) * 18, 0, stroke('#123a45', 22))
            cv.drawLine(lx, -44, lx + math.sin(ph + i * 1.7) * 18, 0, stroke(c, 14))
        tail = skia.Path(); tail.moveTo(-70, -66); tail.cubicTo(-130, -80, -110, -150, -130 + math.sin(t * 5) * 16, -170)
        cv.drawPath(tail, stroke('#123a45', 26)); cv.drawPath(tail, stroke(c, 17))
        cv.drawOval(skia.Rect.MakeXYWH(-84, -98, 160, 70), stroke('#123a45', 9)); cv.drawOval(skia.Rect.MakeXYWH(-84, -98, 160, 70), fill(c))
        head = oval(82, -102, 42, 38)
        for s_ in (-1, 1):
            ear = path([(82 + s_ * 14, -134), (82 + s_ * 38, -160), (82 + s_ * 40, -118)], True)
            cv.drawPath(ear, stroke('#123a45', 9)); cv.drawPath(ear, fill(c))
        cv.drawPath(head, stroke('#123a45', 9)); cv.drawPath(head, fill(c))
        for s_ in (-1, 1):
            cv.drawCircle(92 + s_ * 13, -106, 5.5, fill('#123a45'))
        cv.restore()
    elif kind == 'leaves':
        for i in range(9):
            lx = r.uniform(0, W) + math.sin(t * 2 + i) * 90 + t * 160 * direction
            ly = -80 + (t * r.uniform(280, 520) + r.uniform(0, 500)) % (H + 160)
            _leaf(cv, lx % (W + 100) - 50, ly, t * 150 + i * 50, r.uniform(40, 90), mix(r.choice(('#ffb627', '#ff8c42', '#8ddb4c')), '#1a1450', dim))

@lru_cache(maxsize=512)
def extra(seed):
    """A background person made from a number."""
    r = random.Random(zlib.crc32(str(seed).encode()))
    skin = r.choice((('#ffe4c2', '#eebb90'), ('#ffd9b8', '#e8ae86'), ('#c98a5e', '#a96a42'), ('#8a5234', '#6d3d24'), ('#f6cfa5', '#dca578')))
    top = r.choice(('#e8603c', '#2f8fbf', '#8a5cd6', '#1fa58c', '#f2b52e', '#d8366f', '#5b6fa8', '#5d7a3a'))
    kind = r.choice(('adult', 'adult', 'adult', 'old', 'child', 'big'))
    return P.make(kind=kind, skin=skin[0], skin_shade=skin[1],
                  hair=r.choice(('#6b2f22', '#2b1a18', '#d9a13b', '#8b4a22', '#3a2418', '#d8d4cf', '#e0662f')), hair_hi='#b58a6a',
                  hair_style=r.choice(('short', 'bun', 'bob', 'long', 'curly', 'short') + (('bald',) if kind == 'old' else ())),
                  outfit=r.choice(('sweater', 'coat', 'dress', 'jacket', 'sweater')), top=top, top_hi=mix(top, '#ffffff', .25),
                  top_shade=mix(top, '#000000', .25), pants=r.choice(('#3b4f86', '#4a3b6b', '#6b5540', '#2b5d6b', '#444a5e')),
                  shoes=r.choice(('#3d2a1e', '#e8483b', '#2e2a33', '#f26a2e')), glasses=r.random() < .2, phase=r.uniform(0, 6))
