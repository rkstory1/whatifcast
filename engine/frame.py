"""Draws one frame: sky, plate, characters, props, foreground, particles, overlays, grade."""
import math, os, random
from functools import lru_cache
import numpy as np
import cv2
import skia
import cam as C
import puppet as P
import items as I
from draw import col, mix, fill, stroke, lin, rad, path, smooth, rrect, oval, shape, text, font
from show import HEROES, HEIGHT, SPEAKER
import cards

W, H = 1920, 1080

SKY = {'day': ('#3f9bf0', '#c7ecff'), 'morning': ('#7fb6ff', '#ffe3c2'), 'golden': ('#5f8fe0', '#ffd08a'),
       'evening': ('#3b3f8f', '#ff9a6a'), 'night': ('#0b1140', '#33438f'), 'frozen': ('#14105a', '#4a63c8')}
TINT = {'day': (1.0, 1.0, 1.0), 'morning': (1.0, .97, .93), 'golden': (1.04, .93, .80), 'evening': (.98, .84, .82),
        'night': (.66, .72, 1.0), 'frozen': (.72, .80, 1.08), 'in_night': (.76, .76, 1.0)}
RIM = {'day': '#ffe2b0', 'morning': '#ffd9a0', 'golden': '#ffc060', 'evening': '#ff9a70', 'night': '#9ec4ff', 'frozen': '#b9e8ff'}

def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)

def back(t, k=1.7):
    t = max(0, min(1, t)) - 1
    return t * t * ((k + 1) * t + k) + 1

class Renderer:
    def __init__(self, show, plates):
        self.show = show
        self.dir = plates
        self.env = show.tl['env']
        self.speaking = []
        for b in show.tl['beats']:
            if b['who'] in SPEAKER:
                self.speaking.append((b['s'] - .05, b['e'] + .05, b['who']))
        x = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
        y = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
        v = 1 - .30 * np.clip((x * x * .75 + y * y) - .45, 0, 1.3)
        self.vig = cv2.merge([(v * 255).astype(np.uint8)] * 3)
        t = np.arange(256) / 255
        s = t + .40 * t * (1 - t) * (t - .5) * 4                       # S curve: luma contrast near .235 on the demo
        self.lut = np.clip(s * 255 + .5, 0, 255).astype(np.uint8)

    @lru_cache(maxsize=24)
    def plate(self, name):
        a = cv2.imread(os.path.join(self.dir, name), cv2.IMREAD_UNCHANGED)
        if a is None:
            raise FileNotFoundError(name)
        a = cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA)
        return skia.Image.fromarray(a, skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType)

    # ------------------------------------------------------------ entry
    def render(self, shot, frame):
        """Returns an RGB array for frame number `frame` of the video."""
        t = (frame - shot['f0']) / self.show.fps
        buf = np.zeros((H, W, 4), np.uint8)
        surf = skia.Surface(buf)
        with surf as cv:
            self.draw_spec(cv, shot['spec'], shot, t, frame)
        surf.flushAndSubmit()
        rgb = cv2.cvtColor(buf, cv2.COLOR_RGBA2RGB)
        return self.grade(rgb, shot, t)

    def grade(self, a, shot, t):
        sp = shot['spec']
        gray = cv2.cvtColor(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
        sat = 1.14 if sp.get('light') not in ('night', 'frozen') else 1.1
        a = cv2.addWeighted(a, sat, gray, 1 - sat, 0)
        small = cv2.resize(a, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        glow = cv2.GaussianBlur(cv2.subtract(small, (205, 205, 205, 0)), (0, 0), 5)
        a = cv2.add(a, cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR))
        a = cv2.LUT(a, self.lut)
        a = cv2.multiply(a, self.vig, scale=1 / 255)
        return a

    def draw_spec(self, cv, sp, shot, t, frame):
        if sp['kind'] == 'card':
            cards.draw(self, cv, sp, shot, t, frame)
        else:
            self.world(cv, sp, shot, t, frame)

    def sub(self, sp, shot, t, frame):
        """Render a sub shot to a skia image, for cards."""
        buf = np.zeros((H, W, 4), np.uint8)
        surf = skia.Surface(buf)
        with surf as cv:
            self.draw_spec(cv, sp, shot, t, frame)
        surf.flushAndSubmit()
        return skia.Image.fromarray(buf.copy(), skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)

    # ------------------------------------------------------------ camera moves (2D on top of the plate camera)
    def moves(self, sp, shot, t):
        """-> (zoom, dx, dy, pivot)"""
        d = max(.3, shot['dur'])
        u = max(0, min(1, t / d))
        cam = sp['cam3']
        px, py, _ = C.project(cam, sp['aim'])
        px, py = min(max(px, 300), W - 300), min(max(py, 220), H - 220)
        m = sp.get('move')
        if m is None:
            m = ('push', 'drift_l', 'push', 'pull', 'drift_r', 'push')[shot['i'] % 6]
        z, dx, dy = 1.0, 0.0, 0.0
        rate = min(.11, .028 * d + .02)
        if m == 'push':
            z = 1 + rate * (u * .75 + ease(u) * .25)
        elif m == 'pull':
            z = 1 + rate * (1 - u * .75 - ease(u) * .25)
        elif m in ('drift_l', 'drift_r', 'panl', 'panr'):
            big = 1.16 if m.startswith('pan') else 1.07
            z = big
            amp = W * (big - 1) * .38
            dx = (1 if m in ('drift_l', 'panl') else -1) * amp * (1 - 2 * (u * .7 + ease(u) * .3))
            px, py = W / 2, H / 2
        elif m == 'tiltup':
            z = 1.18
            dy = -H * .07 * (1 - 2 * ease(u))
            px, py = W / 2, H / 2
        elif m == 'punch':
            z = 1.02 + .13 * back(min(1, t / .28), 2.2) + .02 * u
        elif m == 'shake':
            z = 1.07
            k = math.exp(-t * 3.2) * 30              # about 4 shakes a second; faster reads as flicker
            dx, dy = math.sin(t * 27) * k, math.cos(t * 21) * k
        elif m == 'still':
            z = 1.0 + .012 * u
        if sp.get('hit') is not None and t >= sp['hit']:          # a small bump on a word
            e = t - sp['hit']
            z *= 1 + .05 * math.exp(-e * 7)
        return z, dx, dy, (px, py)

    def apply(self, cv, z, dx, dy, pivot, power=1.0):
        zz = z ** power
        px, py = pivot
        cv.translate(px + dx * power, py + dy * power)
        cv.scale(zz, zz)
        cv.translate(-px, -py)

    # ------------------------------------------------------------ sky
    def sky(self, cv, sp, shot, t):
        light = sp['light']
        top, hor = SKY[light]
        hz = C.project(sp['cam3'], (sp['cam3']['pos'][0], sp['cam3']['pos'][1] + 500, sp['cam3']['pos'][2]))[1]
        hz = min(max(hz, 250), 900)
        cv.drawRect(skia.Rect.MakeWH(W, H), fill('#000000', shader=lin((0, hz - 620), (0, hz + 40), [top, hor])))
        frozen = sp.get('frozen')
        clock = shot['t0'] + (0 if frozen else t)
        if light in ('night', 'frozen'):
            r = random.Random(11)
            for i in range(170):
                x, y, s = r.uniform(0, W), r.uniform(0, hz), r.uniform(1, 3.2)
                a = .5 + .5 * math.sin(i * 7 + (0 if frozen else t * 3))
                cv.drawCircle(x, y, s, fill('#ffffff', .35 + .6 * a))
            mx, my = 1560, max(150, hz - 430)
            cv.drawCircle(mx, my, 110, fill('#cfe4ff', .28, blur=40))
            cv.drawCircle(mx, my, 58, fill('#fff6d8'))
            for dx, dy, rr in ((-18, -12, 11), (20, 6, 15), (-6, 24, 8)):
                cv.drawCircle(mx + dx, my + dy, rr, fill('#eadfb8'))
        else:
            sx, sy = 360, max(130, hz - 480)
            cv.drawCircle(sx, sy, 190, fill('#fff3c0', .55, blur=70))
        cc = {'day': '#ffffff', 'morning': '#fff3ec', 'golden': '#ffe8c4', 'evening': '#ffb9a0', 'night': '#3d4a8a', 'frozen': '#6f7fd8'}[light]
        for i, (bx, by, s) in enumerate(((180, -390, 1.15), (760, -470, .8), (1240, -330, 1.0), (1700, -440, .9), (520, -240, .55), (1480, -200, .6))):
            x = (bx + clock * (9 + i * 2.3)) % (W + 500) - 250
            y = hz + by
            p = fill(cc, .93)
            sh = fill(mix(cc, top, .25), .93)
            for ddx, ddy, r_ in ((0, 0, 62), (70, 12, 46), (-72, 16, 42), (28, -34, 48), (-28, -22, 40)):
                cv.drawCircle(x + ddx * s, y + ddy * s + 9 * s, r_ * s, sh)
            for ddx, ddy, r_ in ((0, 0, 60), (70, 12, 44), (-72, 16, 40), (28, -34, 46), (-28, -22, 38)):
                cv.drawCircle(x + ddx * s, y + ddy * s, r_ * s, p)
            cv.drawRect(skia.Rect.MakeLTRB(x - 92 * s, y + 24 * s, x + 96 * s, y + 52 * s), p)

    # ------------------------------------------------------------ a world shot
    def world(self, cv, sp, shot, t, frame):
        z, dx, dy, piv = self.moves(sp, shot, t)
        cam = sp['cam3']
        indoor = sp['set'] in ('hospital', 'living', 'kitchen', 'bedroom', 'school', 'music', 'tower')
        cv.save()
        self.apply(cv, z, dx, dy, piv)
        img = self.plate(sp['plate'])
        if not indoor:
            self.sky(cv, sp, shot, t)
        else:
            cv.clear(col('#2a1d2e'))
        cv.drawImageRect(img, skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kNone))
        cv.restore()

        drawables = []
        for a in sp['actors']:
            drawables.append((a['y'], 'actor', a))
        for p in sp['props']:
            drawables.append((p['y'], 'prop', p))
        drawables.sort(key=lambda d: -d[0])
        fgy = sp.get('fgy', 1.0) if sp.get('fg') else None
        cv.save()
        self.apply(cv, z, dx, dy, piv, 1.0)
        behind = [d for d in drawables if fgy is None or d[0] > fgy]
        front = [d for d in drawables if fgy is not None and d[0] <= fgy]
        for _, kind, d in behind:
            (self.actor if kind == 'actor' else self.prop)(cv, sp, shot, d, t, frame)
        if fgy is not None:
            cv.drawImageRect(self.plate(sp['fgplate']), skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
        for _, kind, d in front:
            (self.actor if kind == 'actor' else self.prop)(cv, sp, shot, d, t, frame)
        cv.restore()
        self.fx(cv, sp, shot, t, frame, (z, dx, dy, piv))
        self.overlays(cv, sp, shot, t)

    # ------------------------------------------------------------ characters
    def state(self, a, t):
        keys = a['keys']
        i = 0
        while i + 1 < len(keys) and keys[i + 1][0] <= t:
            i += 1
        t0, po, fa = keys[i]
        p, f = P.pose(po, **a.get('pkw', {})), P.face(fa, **a.get('fkw', {}))
        since = t - t0 if i else 99
        if i and since < .34:
            q, g = keys[i - 1][1], keys[i - 1][2]
            p0, f0 = P.pose(q, **a.get('pkw', {})), P.face(g, **a.get('fkw', {}))
            p = P.blend(p0, p, back(since / .34, 1.9))
            f = P.blend(f0, f, ease(since / .2))
            p['squash'] += math.sin(min(1, since / .34) * math.pi) * .045
        return p, f, po, since

    def talking(self, who, T):
        for s, e, sp in self.speaking:
            if s <= T <= e and who in SPEAKER[sp]:
                return True
        return False

    def actor(self, cv, sp, shot, a, t, frame):
        who = a['who']
        ch = self.show.cast[who]
        frozen = bool(sp.get('frozen')) and who not in HEROES and not a.get('alive')
        tt = a.get('at', .9) if frozen else t
        T = frame / self.show.fps
        seed = (sum(map(ord, who)) * 37 + int(a['x'] * 10)) & 0xffff
        p, f, po, since = self.state(a, tt)
        x, y, zz = a['x'], a['y'], a.get('z', 0)
        yaw = a.get('yaw')
        # walking / running
        if 'walk' in a:
            x0, y0 = a['walk']
            dur = a.get('wt', shot['dur'] * .85)
            u = min(1, tt / max(.2, dur))
            x = x0 + (a['x'] - x0) * u
            y = y0 + (a['y'] - y0) * u
            if u < 1:
                rate = a.get('rate', 2.1)
                ph = tt * rate * math.pi
                lift = 9 if rate < 3 else 17
                p['lfy'] = max(0, math.sin(ph)) * lift
                p['rfy'] = max(0, -math.sin(ph)) * lift
                p['lfx'] = math.cos(ph) * 7
                p['rfx'] = -math.cos(ph) * 7
                p['hop'] += abs(math.sin(ph)) * (5 if rate < 3 else 10)
                if po in ('idle', 'hips'):
                    sw = math.cos(ph) * .28
                    p['lx'], p['rx'] = .18 + sw, .18 - sw
                    p['ly'] = p['ry'] = .86
                p['lean'] += (3 if rate < 3 else 8) * (1 if a['x'] > x0 else -1)
                if yaw is None:
                    yaw = .55 if a['x'] > x0 else -.55
        if yaw is None:
            others = [b['x'] for b in sp['actors'] if b is not a]
            yaw = 0.0
            if others:
                m = sum(others) / len(others)
                yaw = max(-.32, min(.32, (m - x) * .5))
        p['yaw'] += yaw
        # alive: breathing sway, blinks, glances, talking
        if not frozen:
            ph = seed % 100 / 7
            p['tilt'] += math.sin(T * 1.3 + ph) * 1.8
            p['yaw'] += math.sin(T * .7 + ph * 2) * .05
            p['hy'] += math.sin(T * 2.2 + ph) * 1.1
            per = 2.3 + (seed % 17) / 10
            bl = (T + ph) % per
            if bl < .16 and f['eye'] == 'open':
                f['lid'] = max(f['lid'], 1 - abs(bl - .08) / .08)
            g = int((T + ph) / 1.7)
            f['px'] += ((g * 2654435761 >> 8) % 5 - 2) * .9
            if self.talking(who, T):
                e = self.env[min(frame, len(self.env) - 1)]
                if f['eye'] != 'shut':
                    f['mo'] = max(.06, min(1.0, e * 1.05)) if e > .12 else .02
                    f['mw'] *= 1 - .18 * min(1, e)
                p['hy'] -= e * 4
                p['tilt'] += math.sin(T * 7) * 1.6 * e
        for k, v in a.get('wiggle', {}).items():
            p[k] += math.sin((0 if frozen else T) * v[1] * math.tau) * v[0]
        hop = a.get('jump')
        if hop and not frozen:
            p['hop'] += abs(math.sin(t * hop[1] * math.pi)) * hop[0]
        # place it
        size = self.show.height(who) * a.get('s', 1.0)
        foot = C.project(sp['cam3'], (x, y, zz))
        top = C.project(sp['cam3'], (x, y, zz + size))
        if foot[2] <= .2:
            return
        k = (foot[1] - top[1]) / P.height_units(ch)
        u, v = foot[0], foot[1]
        cv.save()
        if a.get('shadow', True) and zz < .05 and abs(a.get('rot', 0)) < 30:
            sw = 62 * k
            cv.drawOval(skia.Rect.MakeXYWH(u - sw, v - sw * .2, sw * 2, sw * .42), fill('#1a0f2e', .34, blur=max(1, sw * .1)))
        cv.translate(u, v)
        cv.scale(-k if a.get('flip') else k, k)
        if a.get('rot'):
            h = P.height_units(ch)
            cv.translate(0, -h * .5)
            cv.rotate(a['rot'])
            cv.translate(0, h * .5)
        light = sp['light']
        tint = TINT['in_night' if light == 'night' and sp['set'] in ('hospital', 'bedroom', 'living', 'kitchen', 'tower') else light]
        if frozen:
            tint = (tint[0] * .80, tint[1] * .93, tint[2] * 1.08)
        elif sp.get('frozen'):
            tint = (1.0, .98, .95)
            cv.drawCircle(0, -P.height_units(ch) * .5, 150, fill('#ffd98a', .16, blur=55))
        layer = max(abs(c - 1) for c in tint) > .02 or frozen
        if layer:
            r, g, b = tint
            m = [r, 0, 0, 0, 0, 0, g, 0, 0, 0, 0, 0, b, 0, 0, 0, 0, 0, 1, 0]
            if frozen:          # pull towards a pale ice blue
                s = .42
                lr, lg, lb = .30 * s, .59 * s, .11 * s
                m = [r * (1 - s + lr), r * lg, r * lb, 0, .02, g * lr, g * (1 - s + lg), g * lb, 0, .03, b * lr, b * lg, b * (1 - s + lb), 0, .07, 0, 0, 0, 1, 0]
            paint = skia.Paint(ColorFilter=skia.ColorFilters.Matrix(m))
            h = P.height_units(ch)
            cv.saveLayer(skia.Rect.MakeLTRB(-230, -h - 130, 230, 40), paint)
        itm = {}
        for side in ('r', 'l'):
            it = a.get('item' if side == 'r' else 'item_l')
            if it:
                itm[side] = I.item(it)
        P.draw(cv, ch, p, f, t=0 if frozen else T, items=itm, rim=RIM[light])
        if layer:
            cv.restore()
        cv.restore()
        a['_screen'] = (u, v, k, v - P.height_units(ch) * k)
        if a.get('emote') and t >= a.get('emote_t', 0):
            cards.emote(cv, a['emote'], u + 70 * k, v - (P.height_units(ch) + 18) * k, max(.7, k), t - a.get('emote_t', 0), a['x'])

    def prop(self, cv, sp, shot, o, t, frame):
        frozen = bool(sp.get('frozen')) and not o.get('alive')
        tt = o.get('at', .5) if frozen else t
        T = 0 if frozen else frame / self.show.fps
        if t < o.get('from_t', 0) or t >= o.get('until_t', 1e9):
            return
        x, y, z = o['x'], o['y'], o['z']
        u = max(0, min(1, (tt - o.get('delay', 0)) / max(.1, o.get('wt', shot['dur']))))
        if 'to' in o:
            tx, ty, tz = o['to']
            x, y, z = x + (tx - x) * u, y + (ty - y) * u, z + (tz - z) * u + math.sin(u * math.pi) * o.get('arc', 0)
        if 'orbit' in o:                       # (radius x, radius z, turns per second, phase): juggling
            rx, rz, hz, ph = o['orbit']
            a = (tt * hz + ph) * math.tau
            x += math.cos(a) * rx
            z += max(0, math.sin(a)) * rz
        if o.get('float'):
            z += math.sin(T * 2 + x * 9) * o['float']
        rot = o.get('rot', 0) + o.get('spin', 0) * tt
        a0 = C.project(sp['cam3'], (x, y, z))
        a1 = C.project(sp['cam3'], (x, y, z + o['size']))
        if a0[2] <= .2:
            return
        k = (a0[1] - a1[1]) / 70.0
        if o.get('pop') is not None:
            e = tt - o['pop']
            if e < 0:
                return
            k *= back(min(1, e / .28), 2.4)
        cv.save()
        cv.translate(a0[0], a0[1])
        cv.scale(k, k)
        cv.rotate(rot)
        if o['item'] == 'kite':
            I.kite(cv)
        elif o['item'] == 'hedge':
            I.hedge(cv, 0, 0, 1.0)
        elif o['item'] == 'string':
            pass
        else:
            I.item(o['item'])(cv, 1)
        cv.restore()
        if o.get('string'):
            sx, sy, sz = o['string']
            b = C.project(sp['cam3'], (sx, sy, sz))
            q = skia.Path(); q.moveTo(a0[0], a0[1]); q.quadTo((a0[0] + b[0]) / 2, max(a0[1], b[1]) + 30, b[0], b[1])
            cv.drawPath(q, stroke('#123a45', 2.4))

    # ------------------------------------------------------------ particles and effects
    def fx(self, cv, sp, shot, t, frame, move):
        T = frame / self.show.fps
        frozen = sp.get('frozen')
        light = sp['light']
        indoor = sp['set'] in ('hospital', 'living', 'kitchen', 'bedroom', 'school', 'music', 'tower')
        r = random.Random(shot['i'] * 13 + 5)
        clock = shot['t0'] if frozen else T
        z, dx, dy, piv = move
        if frozen:
            cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=col('#6a7cff', .13), BlendMode=skia.BlendMode.kSoftLight))
            for i in range(70):                        # motes and drops that hang perfectly still
                x, y, s = r.uniform(0, W), r.uniform(0, H), r.uniform(1.4, 5.5) * (2.2 if i % 17 == 0 else 1)
                x = (x - piv[0]) * (z ** (1.6 + s / 6)) + piv[0] + dx * 1.6
                y = (y - piv[1]) * (z ** (1.6 + s / 6)) + piv[1] + dy * 1.6
                cv.drawCircle(x, y, s * 2.4, fill('#bfe6ff', .16, blur=s * 1.3))
                cv.drawCircle(x, y, s * .7, fill('#f2fbff', .9))
                if i % 9 == 0:
                    k = s * 4
                    cv.drawLine(x - k, y, x + k, y, stroke('#e8f8ff', 1.6, .8))
                    cv.drawLine(x, y - k, x, y + k, stroke('#e8f8ff', 1.6, .8))
        elif not indoor:
            if light in ('day', 'morning', 'golden'):
                pal = ['#ffb3c7', '#ffd1dc', '#8ddb4c'] if light != 'golden' else ['#ffc23d', '#f7a21b', '#ff8c42']
                for i in range(14):
                    x = (r.uniform(0, W) + clock * r.uniform(50, 120)) % (W + 80) - 40
                    y = (r.uniform(0, H) + clock * r.uniform(25, 70) + math.sin(clock * 2 + i) * 30) % (H + 60) - 30
                    cv.save(); cv.translate(x, y); cv.rotate(clock * 140 + i * 40)
                    cv.drawOval(skia.Rect.MakeXYWH(-9, -4.5, 18, 9 * abs(math.sin(clock * 3 + i)) + 2), fill(pal[i % 3], .92))
                    cv.restore()
            else:
                for i in range(30):
                    x = r.uniform(0, W) + math.sin(clock * .9 + i) * 40
                    y = r.uniform(H * .35, H) + math.cos(clock * 1.2 + i * 2) * 26
                    a = .5 + .5 * math.sin(clock * 3 + i * 4)
                    cv.drawCircle(x, y, 11, fill('#ffe98a', .28 * a, blur=6))
                    cv.drawCircle(x, y, 2.6, fill('#fffbd0', a))
        else:
            for i in range(34):
                x = (r.uniform(0, W) + clock * r.uniform(4, 22)) % W
                y = (r.uniform(0, H * .8) - clock * r.uniform(2, 12)) % (H * .8)
                cv.drawCircle(x, y, r.uniform(1.4, 3.6), fill('#fff1cf', r.uniform(.12, .4), blur=1.2))
        for e in sp.get('fx', []):
            name, at = (e, 0) if isinstance(e, str) else (e[0], e[1])
            if isinstance(at, str):
                at = max(0, self.show.word_time(shot['beat'], at) - shot['t0'] - .05)
            if t >= at:
                cards.effect(cv, name, t - at, piv, shot)

    def overlays(self, cv, sp, shot, t):
        if sp.get('label'):
            cards.label(cv, sp['label'], t)
        if sp.get('big'):
            cards.big(cv, sp['big'], t, sp.get('big_y', 880))
        if sp.get('counter'):
            cards.counter(cv, sp['counter'], t, shot['dur'])
