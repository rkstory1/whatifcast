"""Overlays, effects and the full screen 2D cards (clock, timeline, note, counter, tv, chat, split, photo, phone)."""
import math, random
import skia
import puppet as P
import items as I
from draw import col, mix, fill, stroke, lin, rad, path, smooth, squircle, rrect, oval, shape, text, font

W, H = 1920, 1080
INK = '#123a45'
SMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)

def back(t, k=1.9):
    t = max(0, min(1, t)) - 1
    return t * t * ((k + 1) * t + k) + 1

def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)

def pop(cv, x, y, t, k=2.2, d=.3):
    cv.translate(x, y)
    s = back(t / d, k)
    cv.scale(s, s)
    cv.translate(-x, -y)

# ---------------------------------------------------------------- overlays
def label(cv, s, t):
    w = font(46, 'Bold').measureText(s)
    x = 56 - (1 - back(t / .35)) * (w + 200)
    r = rrect(x, 50, w + 112, 86, 43)
    cv.drawPath(rrect(x + 4, 58, w + 112, 86, 43), fill('#000000', .25, blur=8))
    shape(cv, r, '#ffffff', INK, 3.5)
    cv.drawCircle(x + 45, 93, 21, fill('#ffb627'))
    cv.drawCircle(x + 45, 93, 21, stroke(INK, 3.5))
    cv.drawLine(x + 45, 93, x + 45, 80, stroke(INK, 4))
    cv.drawLine(x + 45, 93, x + 55, 97, stroke(INK, 4))
    text(cv, s, x + 82, 110, 46, INK, align='left')

def big(cv, s, t, y=880, c='#ffffff'):
    lines = s.split('|')
    cv.save()
    pop(cv, W / 2, y, t)
    for i, ln in enumerate(lines):
        yy = y + (i - (len(lines) - 1) / 2) * 120
        size = 104
        while font(size, 'ExtraBold').measureText(ln) > W - 200:
            size -= 6
        text(cv, ln, W / 2, yy + 36 + 9, size, '#000000', 'ExtraBold', a=.35, outline='#000000', ow=12)
        text(cv, ln, W / 2, yy + 36, size, c if i % 2 == 0 else '#ffd43b', 'ExtraBold', outline=INK, ow=11)
    cv.restore()

def counter(cv, spec, t, dur):
    """spec: (caption, from, to, suffix). A rolling number, top right."""
    cap, a, b, suf = spec
    u = ease(min(1, t / max(.5, dur * .7)))
    v = int(round(a + (b - a) * u))
    n = f'{v}{suf[:-1] if v == 1 and suf.endswith("s") else suf}'
    cv.save()
    pop(cv, 1660, 170, t)
    r = rrect(1450, 56, 420, 222, 38)
    cv.drawPath(rrect(1456, 68, 420, 222, 38), fill('#000000', .25, blur=10))
    shape(cv, r, '#20305c', '#ffffff', 4)
    text(cv, cap, 1660, 114, 38, '#9fe4ff')
    text(cv, n, 1660, 238, 112, '#ffd43b', 'ExtraBold')
    cv.restore()

def emote_star(cv, x, y, r):
    pts = [(x + math.cos(i * math.pi / 5 - math.pi / 2) * (r if i % 2 == 0 else r * .45),
            y + math.sin(i * math.pi / 5 - math.pi / 2) * (r if i % 2 == 0 else r * .45)) for i in range(10)]
    shape(cv, path(pts, True), '#ffd43b', INK, max(1.5, r * .16))

def emote(cv, kind, x, y, k, t, seed=0):
    cv.save()
    cv.translate(x, y)
    s = k * back(t / .28, 2.6)
    cv.scale(s, s)
    cv.rotate(math.sin(t * 6) * 5)
    if kind in ('!', '?'):
        text(cv, kind, 0, 0, 92, '#ffd43b' if kind == '!' else '#8fe3ff', 'ExtraBold', outline=INK, ow=7)
    elif kind == 'heart':
        for i in range(3):
            u = (t * .7 + i / 3) % 1
            cv.save(); cv.translate(math.sin(u * 7 + i) * 26, -u * 110)
            p = smooth([(0, 16), (-18, -2), (-13, -16), (0, -8), (13, -16), (18, -2)])
            shape(cv, p, '#ff5d73', INK, 3)
            cv.restore()
    elif kind == 'zzz':
        for i in range(3):
            u = (t * .5 + i / 3) % 1
            text(cv, 'Z', u * 60, -u * 110, 30 + u * 40, '#ffffff', 'ExtraBold', outline=INK, ow=4)
    elif kind == 'notes':
        for i in range(4):
            u = (t * .6 + i / 4) % 1
            cv.save(); cv.translate(-90 + i * 55 + math.sin(u * 8) * 18, -u * 140)
            I.note(cv, ('#ffd43b', '#ff6b8a', '#5ad1ff', '#8ddb4c')[i])
            cv.restore()
    elif kind == 'sweat':
        for i in range(3):
            u = (t * 1.3 + i / 3) % 1
            cv.save(); cv.translate(-20 + i * 28, -30 + u * 60); I.tear(cv); cv.restore()
    elif kind == 'anger':
        for a in range(4):
            cv.save(); cv.rotate(a * 90)
            q = skia.Path(); q.moveTo(8, 26); q.quadTo(8, 8, 26, 8)
            cv.drawPath(q, stroke(INK, 14)); cv.drawPath(q, stroke('#ff4b3a', 8))
            cv.restore()
    cv.restore()

def effect(cv, name, t, pivot, shot):
    px, py = pivot
    r = random.Random(shot['i'] + 99)
    if name == 'flash':
        a = max(0, 1 - t / .28)
        if a:
            cv.drawRect(skia.Rect.MakeWH(W, H), fill('#ffffff', a))
    elif name == 'freeze':                             # a ring of cold races across the picture
        u = t / .9
        if u < 1:
            R = 60 + ease(u) * 1900
            cv.drawCircle(px, py, R, stroke('#bfefff', 120 * (1 - u) + 8, .55 * (1 - u), blur=22))
            cv.drawCircle(px, py, R, stroke('#ffffff', 10, .9 * (1 - u)))
            for i in range(40):
                a = i / 40 * math.tau
                cv.drawLine(px + math.cos(a) * R * .9, py + math.sin(a) * R * .9, px + math.cos(a) * R * 1.05, py + math.sin(a) * R * 1.05,
                            stroke('#e8fbff', 5, 1 - u))
    elif name == 'confetti':
        pal = ['#e8483b', '#ffd43b', '#2f7fd8', '#4caf50', '#f26a8d', '#8a5cd6']
        for i in range(150):
            x0, v = r.uniform(0, W), r.uniform(320, 640)
            y = -r.uniform(0, 700) + v * (t + .45)
            if y < H + 20:
                cv.save(); cv.translate(x0 + math.sin(t * 4 + i) * 40, y); cv.rotate(t * 300 + i * 33)
                cv.drawRect(skia.Rect.MakeXYWH(-9, -5 * abs(math.sin(t * 7 + i)), 18, 10 * abs(math.sin(t * 7 + i)) + 2), fill(pal[i % 6]))
                cv.restore()
    elif name == 'sparkle':
        for i in range(16):
            x, y = px + r.uniform(-420, 420), py + r.uniform(-300, 220)
            u = (t * 1.4 + r.random()) % 1
            s = math.sin(u * math.pi) * r.uniform(14, 30)
            p = path([(x, y - s), (x + s * .22, y - s * .22), (x + s, y), (x + s * .22, y + s * .22), (x, y + s),
                      (x - s * .22, y + s * .22), (x - s, y), (x - s * .22, y - s * .22)], True)
            cv.drawPath(p, fill('#fff6c2'))
    elif name == 'speed':
        for i in range(46):
            a = r.uniform(0, math.tau)
            d0 = r.uniform(520, 800) + (t * 900 + r.uniform(0, 300)) % 300
            cv.drawLine(px + math.cos(a) * d0, py + math.sin(a) * d0, px + math.cos(a) * (d0 + 260), py + math.sin(a) * (d0 + 260),
                        stroke('#ffffff', r.uniform(3, 9), .7))
    elif name == 'dust':
        if t < .8:
            for i in range(14):
                a = math.pi + i / 13 * math.pi
                d = 40 + ease(t / .8) * r.uniform(160, 340)
                cv.drawCircle(px + math.cos(a) * d, py + 250 + math.sin(a) * d * .25, 34 * (1 - t / .8) + 6, fill('#f4e3c4', .8 * (1 - t / .8)))
    elif name == 'dark':
        cv.drawRect(skia.Rect.MakeWH(W, H), fill('#06041a', min(.4, t * 1.3)))
    elif name == 'spot':
        a = min(.66, t * 2)
        cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=rad((px, py), 760, [skia.Color(5, 3, 20, 0), skia.Color(5, 3, 20, 0), skia.Color(5, 3, 20, int(255 * a))], [0, .42, 1])))
    elif name == 'fadein':
        a = max(0, 1 - t / .7)
        if a:
            cv.drawRect(skia.Rect.MakeWH(W, H), fill('#05030f', a))
    elif name == 'fadeout':
        d = shot['dur']
        cv.drawRect(skia.Rect.MakeWH(W, H), fill('#05030f', max(0, min(1, (t - 0) / max(.2, d * .8)))))
    elif name == 'heartsrain':
        for i in range(26):
            x, v = r.uniform(0, W), r.uniform(120, 260)
            y = H + 60 - (v * t + r.uniform(0, 500))
            if y > -40:
                cv.save(); cv.translate(x + math.sin(t * 3 + i) * 24, y); cv.scale(1.2, 1.2)
                shape(cv, smooth([(0, 16), (-18, -2), (-13, -16), (0, -8), (13, -16), (18, -2)]), '#ff5d73', INK, 3)
                cv.restore()

# ---------------------------------------------------------------- cards
def backdrop(cv, c1, c2, t, seed=1, dots=True):
    cv.drawRect(skia.Rect.MakeWH(W, H), fill('#000000', shader=rad((W * .5, H * .45), W * .72, [c1, c2])))
    if dots:
        r = random.Random(seed)
        for i in range(26):
            x = (r.uniform(0, W) + t * r.uniform(-30, 30)) % W
            y = (r.uniform(0, H) - t * r.uniform(8, 30)) % H
            cv.drawCircle(x, y, r.uniform(18, 80), fill('#ffffff', r.uniform(.04, .12), blur=8))

def clockface(cv, x, y, R, mins, ticking=0.0, face='#fffaf0', rim='#e8603c'):
    cv.drawCircle(x + 10, y + 22, R * 1.13, fill('#000000', .3, blur=24))
    cv.drawCircle(x, y, R * 1.13, fill(rim))
    cv.drawCircle(x, y, R * 1.13, stroke(INK, 10))
    cv.drawCircle(x, y, R, fill(face, shader=rad((x - R * .3, y - R * .4), R * 1.6, ['#ffffff', face, '#f0e2c8'])))
    cv.drawCircle(x, y, R, stroke(INK, 7))
    for i in range(60):
        a = i / 60 * math.tau
        r0 = R * (.84 if i % 5 == 0 else .9)
        cv.drawLine(x + math.sin(a) * r0, y - math.cos(a) * r0, x + math.sin(a) * R * .95, y - math.cos(a) * R * .95,
                    stroke(INK, 10 if i % 5 == 0 else 4))
    for i in range(1, 13):
        a = i / 12 * math.tau
        text(cv, str(i), x + math.sin(a) * R * .68, y - math.cos(a) * R * .68 + R * .055, R * .15, INK, 'ExtraBold')
    for ang, ln, w in ((mins / 720 * math.tau, .48, .065), (mins % 60 / 60 * math.tau, .76, .042)):
        ex, ey = x + math.sin(ang) * R * ln, y - math.cos(ang) * R * ln
        cv.drawLine(x - math.sin(ang) * R * .1, y + math.cos(ang) * R * .1, ex, ey, stroke(INK, R * w))
    if ticking:
        a = ticking * math.tau
        cv.drawLine(x, y, x + math.sin(a) * R * .82, y - math.cos(a) * R * .82, stroke('#e8483b', R * .016))
    cv.drawCircle(x, y, R * .06, fill('#e8483b'))
    cv.drawCircle(x, y, R * .06, stroke(INK, 5))

def card_clock(rn, cv, sp, shot, t, frame):
    """from_/to: minutes after midnight-12:00 (719 = 11:59). at: when the hand moves."""
    frozen = sp.get('frozen')
    backdrop(cv, *(('#4a63c8', '#14105a') if frozen else sp.get('bg', ('#ffb457', '#c8404a'))), t)
    a, b = sp.get('from_', 719), sp.get('to', 720)
    at = sp.get('at', shot['dur'] * .5)
    u = back((t - at) / .35, 3.0) if t > at else 0
    mins = a + (b - a) * u
    cv.save()
    s = 1 + .10 * ease(t / max(.5, shot['dur']))
    if sp.get('text'):                                   # make room under the face for the words
        s *= .84
        cv.translate(0, -80)
    cv.translate(W / 2, H / 2)
    cv.scale(s, s)
    k = math.exp(-(t - at) * 6) * 16 if t > at else 0
    cv.translate(math.sin(t * 27) * k - W / 2, math.cos(t * 21) * k - H / 2)
    for bx in (-1, 1):                                    # bells
        cv.save(); cv.translate(W / 2 + bx * 310, 190); cv.rotate(bx * 32)
        shape(cv, smooth([(-120, 40), (-90, -56), (0, -86), (90, -56), (120, 40), (0, 22)]), '#ffc83d', INK, 7)
        cv.restore()
    clockface(cv, W / 2, H / 2 + 20, 390, mins, 0 if frozen else (shot['t0'] + t) / 60)
    cv.restore()
    if sp.get('text') and t > sp.get('text_at', 0):
        big(cv, sp['text'], t - sp.get('text_at', 0), sp.get('text_y', 980))

def paper(cv, x, y, w, h, t, ruled=False, seed=3):
    cv.drawPath(rrect(x + 14, y + 26, w, h, 26), fill('#000000', .35, blur=26))
    shape(cv, rrect(x, y, w, h, 26), '#fff6e0', INK, 8)
    cv.drawPath(rrect(x + 26, y + 26, w - 52, h - 52, 14), stroke(INK, 3, .5))
    r = random.Random(seed)
    for i in range(240):
        cv.drawCircle(x + r.uniform(30, w - 30), y + r.uniform(30, h - 30), r.uniform(1, 3), fill('#c9a878', .35))
    if ruled:
        for i in range(1, int((h - 200) / 78) + 1):
            yy = y + 170 + i * 78
            cv.drawLine(x + 70, yy, x + w - 70, yy, stroke('#9fc8e8', 3))
        cv.drawLine(x + 150, y + 30, x + 150, y + h - 30, stroke('#f08a8a', 4))

def card_timeline(rn, cv, sp, shot, t, frame):
    """title, marks: [(position 0..1, label, sub)], fill: (from, to) of the coloured span, stamp."""
    backdrop(cv, *sp.get('bg', ('#5ec2b7', '#1f5f7a')), t)
    cv.save()
    s = .96 + .06 * ease(t / max(.5, shot['dur']))
    cv.translate(W / 2, H / 2); cv.scale(s, s); cv.translate(-W / 2, -H / 2)
    paper(cv, 160, 150, 1600, 780, t)
    text(cv, sp['title'], W / 2, 300, 68, INK, 'ExtraBold')
    y = 620
    cv.drawLine(300, y, 1620, y, stroke(INK, 14))
    a, b = sp.get('fill', (0, 1))
    u = ease(min(1, t / max(.6, shot['dur'] * .6)))
    cv.drawLine(300 + 1320 * a, y, 300 + 1320 * (a + (b - a) * u), y, stroke(sp.get('color', '#ff7a45'), 26))
    for i, (pos, lab, sub) in enumerate(sp['marks']):
        x = 300 + 1320 * pos
        e = t - .12 - i * .22
        if e < 0:
            continue
        cv.save(); pop(cv, x, y, e)
        cv.drawCircle(x, y, 28, fill('#ffd43b')); cv.drawCircle(x, y, 28, stroke(INK, 7))
        text(cv, lab, x, y - 72 - (i % 2) * 76, 54, INK, 'ExtraBold')
        if i % 2:
            cv.drawLine(x, y - 30, x, y - 130, stroke(INK, 4))
        text(cv, sub, x, y + 92 + (i % 2) * 56, 38, '#7a4a2a', 'Bold')
        cv.restore()
    if sp.get('stamp') and t > shot['dur'] * .55:
        e = t - shot['dur'] * .55
        cv.save(); cv.translate(sp.get('stamp_x', 930), sp.get('stamp_y', 850)); cv.rotate(-7)
        k = 1 + max(0, 1 - e / .18) * 1.2
        cv.scale(k, k)
        w = font(62, 'ExtraBold').measureText(sp['stamp'])
        cv.drawPath(rrect(-w / 2 - 34, -64, w + 68, 98, 16), stroke('#d8362f', 10))
        text(cv, sp['stamp'], 0, 10, 62, '#d8362f', 'ExtraBold')
        cv.restore()
    cv.restore()

def card_note(rn, cv, sp, shot, t, frame):
    """A notebook page. lines: list of strings, written one after another. draw: 'clock' adds a sketch."""
    backdrop(cv, *sp.get('bg', ('#7a4a2f', '#2a150f')), t, dots=False)
    cv.save()
    s = 1.0 + .07 * ease(t / max(.5, shot['dur']))
    cv.translate(W / 2, H / 2); cv.rotate(-1.6); cv.scale(s, s); cv.translate(-W / 2, -H / 2)
    paper(cv, 420, 70, 1080, 940, t, ruled=True)
    if sp.get('head'):
        text(cv, sp['head'], 1010, 180, 54, '#7a2f45', 'ExtraBold')
    speed = sp.get('speed', 26)
    shown = int(max(0, t - sp.get('delay', .1)) * speed) if not sp.get('done') else 9999
    y = 312
    for ln in sp.get('lines', []):
        part = ln[:max(0, shown)]
        shown -= len(ln) + 4
        if part:
            text(cv, part, 610, y, sp.get('size', 46), '#1f3a7a', 'SemiBold', align='left')
        y += 78
    if sp.get('draw') == 'clock':
        clockface(cv, 960, 710, 175, sp.get('mins', 715), face='#fff6e0', rim='#c9a878')
        e = t - sp.get('arrow_at', 1.0)
        if e > 0:
            u = ease(e / .8)
            cv.drawArc(skia.Rect.MakeXYWH(960 - 250, 710 - 250, 500, 500), -20, -130 * u, False, stroke('#d8362f', 16))
            a = math.radians(-20 - 130 * u)
            hx, hy = 960 + math.cos(a) * 250, 710 + math.sin(a) * 250
            cv.save(); cv.translate(hx, hy); cv.rotate(math.degrees(a) - 90)
            cv.drawPath(path([(0, 34), (-28, -12), (28, -12)], True), fill('#d8362f'))
            cv.restore()
    cv.restore()
    if sp.get('text'):
        big(cv, sp['text'], t - sp.get('text_at', 0), 940) if t > sp.get('text_at', 0) else None

def card_counter(rn, cv, sp, shot, t, frame):
    """A huge number on colour: caption, from_, to, suffix, sub. icons: rows of small items."""
    backdrop(cv, *sp.get('bg', ('#6b5bd6', '#241a5c')), t)
    text(cv, sp['caption'], W / 2, 250, 66, '#ffffff', 'ExtraBold', outline=INK, ow=8)
    a, b = sp.get('from_', 0), sp['to']
    u = ease(min(1, t / max(.4, shot['dur'] * .62)))
    v, suf = int(round(a + (b - a) * u)), sp.get('suffix', '')
    n = f"{v:,}{suf[:-1] if v == 1 and suf.endswith('s') else suf}"
    cv.save()
    k = 1 + .10 * math.exp(-max(0, t - shot['dur'] * .62) * 7) * (t > shot['dur'] * .62)
    cv.translate(W / 2, 600); cv.scale(k, k); cv.translate(-W / 2, -600)
    size = 330 if len(n) < 7 else 250
    text(cv, n, W / 2, 690 + 14, size, '#000000', 'ExtraBold', a=.3)
    text(cv, n, W / 2, 690, size, '#ffd43b', 'ExtraBold', outline=INK, ow=14)
    cv.restore()
    if sp.get('foot'):
        text(cv, sp['foot'], W / 2, 860, 56, '#bfe9ff', 'Bold', outline=INK, ow=6)

def card_title(rn, cv, sp, shot, t, frame):
    img = rn.sub(sp['sub'], shot, t, frame)
    cv.drawImage(img, 0, 0)
    cv.drawRect(skia.Rect.MakeWH(W, H), fill('#0a0730', min(.35, t)))
    big(cv, sp['text'], t, sp.get('y', 900))

def framed(cv, img, rect, radius=30, border=10, c='#ffffff'):
    r = skia.Rect.MakeXYWH(*rect)
    cv.drawPath(rrect(r.x() + 8, r.y() + 18, r.width(), r.height(), radius), fill('#000000', .35, blur=18))
    cv.drawPath(rrect(*rect, radius), stroke(c, border * 2))
    cv.save()
    cv.clipPath(rrect(*rect, radius), doAntiAlias=True)
    k = max(r.width() / W, r.height() / H)
    sw, sh = r.width() / k, r.height() / k
    cv.drawImageRect(img, skia.Rect.MakeXYWH((W - sw) / 2, (H - sh) / 2, sw, sh), r, SMP)
    cv.restore()

def card_split(rn, cv, sp, shot, t, frame):
    l, r = rn.sub(sp['left'], shot, t, frame), rn.sub(sp['right'], shot, t, frame)
    backdrop(cv, *sp.get('bg', ('#ffd43b', '#f07b2f')), t)
    u = back(t / .4, 1.4)
    framed(cv, l, (34 - (1 - u) * 1000, 34, 912, 1012))
    framed(cv, r, (974 + (1 - u) * 1000, 34, 912, 1012))
    for i, key in enumerate(('lcap', 'rcap')):
        if sp.get(key):
            x = 490 if i == 0 else 1430
            w = font(52, 'ExtraBold').measureText(sp[key]) + 70
            shape(cv, rrect(x - w / 2, 900, w, 96, 48), '#ffffff', INK, 5)
            text(cv, sp[key], x, 966, 52, INK, 'ExtraBold')

def card_tv(rn, cv, sp, shot, t, frame):
    img = rn.sub(sp['sub'], shot, t, frame)
    backdrop(cv, '#4a3b7a', '#130e2a', t, dots=False)
    z = 1.0 + .05 * ease(t / max(.5, shot['dur']))
    cv.save(); cv.translate(W / 2, H / 2); cv.scale(z, z); cv.translate(-W / 2, -H / 2)
    shape(cv, rrect(110, 40, 1700, 970, 60), '#2b2f45', INK, 10)
    framed(cv, img, (150, 80, 1620, 890), 36, 4, '#10131f')
    cv.save(); cv.clipPath(rrect(150, 80, 1620, 890, 36), doAntiAlias=True)
    for y in range(80, 970, 8):
        cv.drawRect(skia.Rect.MakeXYWH(150, y, 1620, 2), fill('#000000', .08))
    u = back(t / .4)
    cv.drawRect(skia.Rect.MakeXYWH(150 - (1 - u) * 1700, 790, 1620, 130), fill('#d8362f'))
    cv.drawRect(skia.Rect.MakeXYWH(150 - (1 - u) * 1700, 920, 1620, 50), fill('#ffffff'))
    text(cv, sp.get('head', ''), 200 - (1 - u) * 1700, 878, 68, '#ffffff', 'ExtraBold', align='left')
    f = font(32, 'Bold')
    tick = sp.get('ticker', '') + '     '
    w = f.measureText(tick)
    x = 190 - (t * 150) % w
    for k in range(4):
        cv.drawString(tick, x + k * w, 956, f, fill(INK))
    shape(cv, rrect(184, 112, 200, 72, 14), '#d8362f', '#ffffff', 3)
    cv.drawCircle(220, 148, 11, fill('#ffffff', .5 + .5 * math.sin(t * 8)))
    text(cv, 'LIVE', 242, 164, 42, '#ffffff', 'ExtraBold', align='left')
    cv.restore()
    cv.restore()

def card_chat(rn, cv, sp, shot, t, frame):
    """The fourth wall: the picture shrinks and a live chat of viewers fills up beside it."""
    img = rn.sub(sp['sub'], shot, t, frame)
    backdrop(cv, '#3a2f6e', '#120d2b', t)
    u = ease(t / .45)
    framed(cv, img, (40 * u, 100 * u, W - (W - 1330) * u, H - (H - 790) * u), 30 * u + 1, 8 * u)
    x = 1400 + (1 - u) * 600
    shape(cv, rrect(x, 100, 480, 880, 34), '#ffffff', INK, 6)
    shape(cv, rrect(x, 100, 480, 96, 34), '#ff5d73', INK, 5)
    text(cv, 'LIVE CHAT', x + 240, 166, 46, '#ffffff', 'ExtraBold')
    msgs = sp.get('msgs', [])
    pal = ['#2f7fd8', '#1fa58c', '#8a5cd6', '#e8713a', '#d8366f']
    n = min(len(msgs), int(max(0, t - .3) / sp.get('every', .55)) + 1) if t > .3 else 0
    start = max(0, n - 6)
    for j, (who, msg) in enumerate(msgs[start:n]):
        y = 240 + j * 122
        c = pal[(start + j) % 5]
        cv.drawCircle(x + 56, y + 30, 30, fill(c))
        text(cv, who[0].upper(), x + 56, y + 43, 34, '#ffffff', 'ExtraBold')
        text(cv, who, x + 100, y + 18, 27, c, 'Bold', align='left')
        text(cv, msg, x + 100, y + 58, 30, INK, 'SemiBold', align='left')

def card_photo(rn, cv, sp, shot, t, frame):
    """Instant photos dropping on a table. sub: a world shot (frozen at `freeze` seconds)."""
    img = rn.sub(sp['sub'], shot, sp.get('freeze', t), frame)
    backdrop(cv, *sp.get('bg', ('#a9663a', '#4a2616')), t, dots=False)
    for y in range(0, H, 180):
        cv.drawLine(0, y, W, y + 4, stroke('#3a1d10', 5, .5))
    e = back(t / .42, 1.3)
    cv.save()
    cv.translate(W / 2, H / 2 - (1 - e) * 900)
    rot = sp.get('rot', -3.5) * e
    cv.rotate(rot)
    s = 1 + .06 * ease(t / max(.5, shot['dur']))
    cv.scale(s, s)
    cv.drawPath(rrect(-700 + 16, -450 + 30, 1400, 930, 14), fill('#000000', .4, blur=24))
    shape(cv, rrect(-700, -450, 1400, 930, 14), '#fffdf6', INK, 6)
    r = skia.Rect.MakeXYWH(-655, -405, 1310, 737)
    cv.drawImageRect(img, skia.Rect.MakeWH(W, H), r, SMP)
    cv.drawRect(r, stroke(INK, 5))
    if sp.get('caption'):
        text(cv, sp['caption'], 0, 436, 62, '#2a3b6b', 'SemiBold')
    if sp.get('circle') and t > sp.get('circle_at', .6):
        u = ease((t - sp.get('circle_at', .6)) / .45)
        cx, cy, rx, ry = sp['circle']
        cv.drawArc(skia.Rect.MakeXYWH(cx - rx, cy - ry, rx * 2, ry * 2), -100, 372 * u, False, stroke('#e8362f', 17))
    cv.restore()
    if t < .2:
        cv.drawRect(skia.Rect.MakeWH(W, H), fill('#ffffff', 1 - t / .2))

def card_phone(rn, cv, sp, shot, t, frame):
    img = rn.sub(sp['sub'], shot, t, frame)
    backdrop(cv, *sp.get('bg', ('#ff8ca0', '#8a2f6f')), t)
    e = back(t / .4, 1.3)
    cv.save()
    cv.translate(W / 2 - 300, H / 2 + (1 - e) * 1000)
    cv.rotate(-4)
    shape(cv, rrect(-270, -500, 540, 1000, 80), '#20243a', INK, 8)
    framed(cv, img, (-240, -440, 480, 860), 34, 3, '#000000')
    shape(cv, rrect(-80, -484, 160, 30, 15), '#000000')
    cv.drawCircle(-195, -398, 13, fill('#ff3b30', .5 + .5 * math.sin(t * 9)))
    text(cv, 'REC', -170, -386, 34, '#ffffff', 'ExtraBold', align='left')
    cv.restore()
    n = sp.get('sends', 0)
    for i in range(n):                                  # paper planes: sent to everyone she knows
        e = t - .35 - i * .11
        if e < 0:
            continue
        r = random.Random(i)
        u = min(1, e / 1.1)
        x0, y0 = W / 2 - 60, H / 2 - 100 + r.uniform(-200, 200)
        x1, y1 = r.uniform(1150, 1840), r.uniform(90, 990)
        x, y = x0 + (x1 - x0) * ease(u), y0 + (y1 - y0) * ease(u) - math.sin(u * math.pi) * 160
        cv.save(); cv.translate(x, y); cv.rotate(math.degrees(math.atan2(y1 - y0, x1 - x0)) * .5)
        shape(cv, path([(46, 0), (-34, -30), (-14, 0), (-34, 30)], True), '#ffffff', INK, 4)
        cv.restore()
        if u >= 1:
            shape(cv, oval(x, y - 52, 30, 30), '#ffd43b', INK, 4)
            text(cv, '!', x, y - 37, 44, INK, 'ExtraBold')

CARDS = dict(clock=card_clock, timeline=card_timeline, note=card_note, counter=card_counter, title=card_title,
             split=card_split, tv=card_tv, chat=card_chat, photo=card_photo, phone=card_phone)

def draw(rn, cv, sp, shot, t, frame):
    cv.save()
    CARDS[sp['card']](rn, cv, sp, shot, t, frame)
    cv.restore()
    for e in sp.get('fx', []):
        name, at = (e, 0) if isinstance(e, str) else e
        if isinstance(at, str):
            at = max(0, rn.show.word_time(shot['beat'], at) - shot['t0'] - .05)
        if t >= at:
            effect(cv, name, t - at, (W / 2, H / 2), shot)
