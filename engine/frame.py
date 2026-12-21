"""Draws one frame: sky, plate, characters, props, foreground, particles, overlays, grade."""
import math, os, random, zlib
from functools import lru_cache
import numpy as np
import cv2
import skia
import cam as C
import puppet as P
import items as I
from draw import col, mix, fill, stroke, lin, rad, path, smooth, rrect, oval, shape, text, font
import cards, scene, acting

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
            if b['who'] in show.speakers:
                self.speaking.append((b['s'] - .05, b['e'] + .05, b['who']))
        x = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
        y = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
        v = 1 - .30 * np.clip((x * x * .75 + y * y) - .45, 0, 1.3)
        self.vig = cv2.merge([(v * 255).astype(np.uint8)] * 3)
        t = np.arange(256) / 255
        s = t + .46 * t * (1 - t) * (t - .5) * 4                       # S curve plus a small stretch: luma
        s = (s - .5) * 1.07 + .478                                     # contrast about .225 on the demo
        self.lut = np.clip(s * 255 + .5, 0, 255).astype(np.uint8)

    @lru_cache(maxsize=24)
    def plate(self, name):
        a = cv2.imread(os.path.join(self.dir, name), cv2.IMREAD_UNCHANGED)
        if a is None:
            raise FileNotFoundError(name)
        a = cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA)
        return skia.Image.fromarray(a, skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType)

    @lru_cache(maxsize=16)
    def surround(self, name, light):
        """What a character standing in this plate is lit by: a tiny colour map, a blurred copy, and in or out."""
        a = cv2.imread(os.path.join(self.dir, name), cv2.IMREAD_UNCHANGED)
        indoor = float(a[:6, :, 3].mean()) > 250
        rgb = cv2.cvtColor(a[..., :3], cv2.COLOR_BGR2RGB).astype(np.float32)
        al = a[..., 3:].astype(np.float32) / 255
        sky = np.array(tuple(int(SKY[light][1][i:i + 2], 16) for i in (1, 3, 5)), np.float32)
        full = cv2.resize((rgb * al + sky * (1 - al)).astype(np.uint8), (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        small = cv2.resize(full, (24, 14), interpolation=cv2.INTER_AREA)
        bl = cv2.resize(cv2.GaussianBlur(full, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)
        bl = np.dstack([bl, np.full((H, W), 255, np.uint8)])
        return dict(small=small, blur=skia.Image.fromarray(bl, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), indoor=indoor)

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
        sat = .92 if sp.get('light') not in ('night', 'frozen') else .96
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
        if sp.get('size') in ('close', 'xclose') and m in ('punch', 'push', 'pull'):
            z = 1 + (z - 1) * .4                                   # a big zoom crops the head off a close up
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
        info = self.surround(sp['plate'], sp['light'])
        indoor = info['indoor']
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
            if not a.get('ots'):
                drawables.append((a['y'], 'actor', a))
        for p in sp['props']:
            drawables.append((p['y'], 'prop', p))
        drawables.sort(key=lambda d: -d[0])
        fgy = sp.get('fgy', 1.0) if sp.get('fg') else None
        move = (z, dx, dy, piv)
        behind = [d for d in drawables if fgy is None or d[0] > fgy]
        front = [d for d in drawables if fgy is not None and d[0] <= fgy]
        def put(kind, d):
            if kind == 'actor':
                self.actor(cv, sp, shot, d, t, frame, move, info)
            else:
                cv.save(); self.apply(cv, z, dx, dy, piv)
                self.prop(cv, sp, shot, d, t, frame)
                cv.restore()
        for _, kind, d in behind:
            put(kind, d)
        if fgy is not None:
            cv.save(); self.apply(cv, z, dx, dy, piv)
            cv.drawImageRect(self.plate(sp['fgplate']), skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
            cv.restore()
        for _, kind, d in front:
            put(kind, d)
        for a in sp['actors']:
            if a.get('ots'):
                self.shoulder(cv, sp, shot, a, t, frame, info)
        if sp.get('dress'):
            kind, side = sp['dress']
            scene.dress_shot(cv, kind, sp['light'], shot['i'], side, t, z)
        if sp.get('passer'):
            kind, at, dur, way = sp['passer']
            if at <= t <= at + dur:
                scene.passer(cv, kind, t - at, dur, way, sp['light'], shot['i'] * 7 + 3)
        self.fx(cv, sp, shot, t, frame, move)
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
            if s <= T <= e and who in self.show.speakers.get(sp, ()):
                return True
        return False

    def animate(self, sp, shot, a, t, frame):
        """Everything about a character this frame: -> (pose, face, x, y, z, frozen, T, effects)"""
        who = a['who']
        ch = self.show.cast[who]
        frozen = bool(sp.get('frozen')) and not self.show.hero(who) and not a.get('alive')
        tt = a.get('at', .9) if frozen else t
        T = frame / self.show.fps
        seed = (zlib.crc32(who.encode()) + int(a['x'] * 10)) & 0xffff
        p, f, po, since = self.state(a, tt)
        x, y, zz = a['x'], a['y'], a.get('z', 0)
        turn = a.get('turn', 0.0)
        walking = False
        if 'walk' in a:
            x0, y0 = a['walk']
            dur = a.get('wt', shot['dur'] * .9)
            u = min(1, tt / max(.2, dur))
            x = x0 + (a['x'] - x0) * u
            y = y0 + (a['y'] - y0) * u
            if u < 1:
                walking = True
                rate = a.get('rate', 2.1)
                ph = tt * rate * math.pi
                way = 1 if a['x'] >= x0 else -1
                if a.get('crawl'):
                    p['crawl'], p['turn'], p['phase'] = 1, way, ph
                elif p['sit'] < .5:
                    acting.walk(p, ph, way, rate, po)
        if a.get('crawl') and not walking:
            p['crawl'], p['turn'], p['phase'] = 1, a.get('face_way', 1), (0 if frozen else T * 3)
        if 'rise' in a:
            z0, z1 = a['rise']
            u = ease(min(1, tt / max(.2, a.get('wt', shot['dur'] * .9))))
            zz = z0 + (z1 - z0) * u + (0 if frozen else math.sin(T * 2.4) * .03)
        if not walking and not p['crawl']:
            p['turn'] += turn
        p['yaw'] += a.get('yaw') or 0.0
        effects = []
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
            if not walking and not p['crawl'] and not a.get('jump') and not a.get('wiggle') and not a.get('gags') and not a.get('calm'):
                acting.gesture(p, f, who, po, T, since, a.get('item'), a.get('item_l'), shot['i'])
            for name, at in a.get('gags', ()):
                effects += acting.gag(p, f, name, t - at)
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
        if sp.get('size') in ('close', 'xclose'):      # jumps and stretches would push the forehead out of a close up
            p['hop'] *= .2
            p['squash'] = max(p['squash'], -.012)
            p['hy'] = max(p['hy'], -3.0)
        return p, f, x, y, zz, frozen, (0 if frozen else T), effects

    def actor(self, cv, sp, shot, a, t, frame, move, info):
        who = a['who']
        ch = self.show.cast[who]
        p, f, x, y, zz, frozen, T, effects = self.animate(sp, shot, a, t, frame)
        size = self.show.height(who) * a.get('s', 1.0)
        foot = C.project(sp['cam3'], (x, y, zz))
        top = C.project(sp['cam3'], (x, y, zz + size))
        if foot[2] <= .2:
            return
        hu = P.height_units(ch)
        zm, dx, dy, piv = move
        k = (foot[1] - top[1]) / hu * zm
        u = piv[0] + dx + (foot[0] - piv[0]) * zm
        v = piv[1] + dy + (foot[1] - piv[1]) * zm
        if sp.get('size') in ('close', 'xclose') and not p['crawl']:
            # keep the forehead and hair in frame, as long as the mouth stays on screen
            body = P.BODY[ch.get('kind', 'child')]
            drop = max(0, min(1, p['sit'])) * (-body['hip'] * .42)
            centre = v + (body['head'] + drop - p['hop']) * k
            crown = centre - body['ry'] * 1.22 * k
            v += max(0, min(18 - crown, 1000 - (centre + body['ry'] * .62 * k)))
        wide = 300 if abs(a.get('rot', 0)) > 20 or a.get('gags') or p['crawl'] else 185
        x0, x1 = max(-60, int(u - wide * k)), min(W + 60, int(u + wide * k))
        y0, y1 = max(-60, int(v - (hu + 190) * k)), min(H + 60, int(v + (90 if wide > 200 else 45) * k))
        a['_screen'] = (u, v, k, v - hu * k)
        if x1 - x0 < 8 or y1 - y0 < 8:
            return
        items = {}
        for side in ('r', 'l'):
            it = a.get('item' if side == 'r' else 'item_l')
            if it:
                items[side] = self.show.item(it)
        rot = a.get('rot', 0)
        light = sp['light']

        def body(c):
            if a.get('flip'):
                c.scale(-1, 1)
            if rot:
                c.translate(0, -hu * .5); c.rotate(rot); c.translate(0, hu * .5)
            P.draw(c, ch, p, f, t=T, items=items, rim=RIM[light])

        tint = scene.light_at(info['small'], foot[0], foot[1] - (foot[1] - top[1]) * .5)
        warm = bool(sp.get('frozen')) and self.show.hero(who)    # the one who can still move keeps a warm light
        if warm:
            tint = (max(tint[0], 1.10), max(tint[1], 1.02), .94)
            cv.drawCircle(u, v - hu * .5 * k, 150 * k, fill('#ffd98a', .15, blur=min(80, 55 * k)))
        box = (x0, y0, x1, y1, u, v, k)
        lit, base = scene.puppet_layer(body, box, k, light, tint, info['blur'], frozen, warm)
        floor = a.get('shadow', True) and abs(rot) < 30
        if floor and zz < .06:
            scene.shadows(cv, base, box, k, light, standing=p['sit'] < .5 and not p['crawl'])
        elif floor and ('rise' in a or a.get('float')):     # off the ground: a faint shadow stays on the floor
            g = C.project(sp['cam3'], (x, y, 0))
            gu, gv = piv[0] + dx + (g[0] - piv[0]) * zm, piv[1] + dy + (g[1] - piv[1]) * zm
            fade = max(.3, 1 - zz * .5)
            cv.drawOval(skia.Rect.MakeXYWH(gu - 55 * k * fade, gv - 10 * k, 110 * k * fade, 20 * k), fill('#140a28', .4 * fade, blur=7 * k))
        sigma = 0.0
        if sp.get('fstop_'):
            sigma = min(7.0, abs(foot[2] - sp['focus']) / max(.3, foot[2]) * 9.0 / sp['fstop_'])
        cv.drawImage(lit, x0, y0, skia.SamplingOptions(skia.FilterMode.kLinear), scene.paint(blur=sigma if sigma > .9 else 0))
        for name, et in effects:
            if name == 'dust':
                cards.effect(cv, 'dust', et, (u, v), shot)
            elif name == 'stars' and et < 1.6:
                for i in range(4):
                    ang = et * 7 + i * math.pi / 2
                    cards.emote_star(cv, u + math.cos(ang) * 78 * k, v - (hu - 6) * k + math.sin(ang) * 22 * k, 16 * k)
        if a.get('emote') and t >= a.get('emote_t', 0):
            cards.emote(cv, a['emote'], u + 70 * k, v - (hu + 18) * k, max(.7, k), t - a.get('emote_t', 0), a['x'])

    def shoulder(self, cv, sp, shot, a, t, frame, info):
        """Over the shoulder: this character fills one near corner, seen from behind and out of focus."""
        ch = self.show.cast[a['who']]
        side = a['ots']
        p, f, _, _, _, frozen, T, _ = self.animate(sp, shot, a, t, frame)
        p['back'], p['turn'], p['sit'], p['crawl'] = 1, -side * .55, 0, 0
        b = P.BODY[ch.get('kind', 'child')]
        k = 250 / b['rx']
        u = W / 2 + side * (W / 2 - 190) + side * 60 * (1 - min(1, t / max(.3, shot['dur'])))
        v = H * .70 - b['head'] * k
        box = (max(-60, int(u - 190 * k)), max(-60, int(v - (P.height_units(ch) + 80) * k)), min(W + 60, int(u + 190 * k)), H + 40, u, v, k)
        tint = tuple(c * .62 for c in scene.light_at(info['small'], W / 2, H / 2))
        lit, _ = scene.puppet_layer(lambda c: P.draw(c, ch, p, f, t=T), box, k, sp['light'], tint, info['blur'], frozen)
        cv.drawImage(lit, box[0], box[1], skia.SamplingOptions(skia.FilterMode.kLinear), scene.paint(blur=7))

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
            self.show.item(o['item'])(cv, 1)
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
        indoor = self.surround(sp['plate'], light)['indoor']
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
            cards.big(cv, sp['big'], t, sp.get('big_y', 985))
        if sp.get('counter'):
            cards.counter(cv, sp['counter'], t, shot['dur'])
