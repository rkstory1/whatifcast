"""Nobody stands still: gestures on top of a held pose, physical gags, and walking that reads."""
import math, zlib
import puppet as P

ARMS_FREE = ('idle', 'hips', 'wave', 'point', 'shrug', 'proud', 'fists', 'slump', 'sneak', 'crossed', 'sit', 'sit_slump', 'think', 'point_up')
STILL = ('sleep',)
BEAT = .92                          # a new small action about this often, so no pose is held over a second

def env(u):
    return math.sin(math.pi * max(0.0, min(1.0, u / .82)))

def gesture(p, f, who, po, T, since, item_r, item_l, shot_i):
    """Adds one small action to a pose that has been held for a while."""
    if since < .45 or po in STILL or f['eye'] == 'shut':
        if po in STILL or f['eye'] == 'shut':
            p['hy'] += math.sin(T * 2.1) * 2.5
            p['tilt'] += math.sin(T * 1.1) * 3
        return
    ph = (zlib.crc32(who.encode()) % 97) / 97
    slot = int((T + ph) / BEAT)
    u = (T + ph) / BEAT - slot
    e = env(u)
    h = zlib.crc32(f'{who}:{slot}:{shot_i}'.encode())
    free = po in ARMS_FREE and not item_r and not item_l
    seated = p['sit'] > .5
    choices = ['nod', 'tilt', 'glance', 'brows', 'lean']
    if free:
        choices += ['hand', 'hands', 'scratch', 'hand']
    if free and not seated:
        choices += ['bounce', 'turn']
    k = choices[h % len(choices)]
    s = 1 if (h >> 9) & 1 else -1
    if k == 'nod':
        p['hy'] += 8 * math.sin(math.pi * min(1, u * 1.6) * 2) * (u < .62)
        p['pitch'] += .3 * e
    elif k == 'tilt':
        p['tilt'] += 11 * s * e
        f['lbr'] += 3 * e
    elif k == 'glance':
        p['yaw'] += .55 * s * e
        f['px'] += 5 * s * e
    elif k == 'brows':
        f['lbr'] += 8 * e; f['rbr'] += 8 * e
        p['hy'] -= 5 * e
        p['squash'] -= .025 * e
    elif k == 'lean':
        p['lean'] += 6 * s * e
        p['hx'] += 5 * s * e
    elif k in ('hand', 'scratch'):
        side = 'r' if s > 0 else 'l'
        tx, ty, hand = (.62, -.02, 'open') if k == 'hand' else (.06, -.74, 'open')
        p[side + 'x'] += (tx - p[side + 'x']) * e
        p[side + 'y'] += (ty - p[side + 'y']) * e
        if e > .35:
            p[side + 'h'] = hand
        p['tilt'] += 4 * s * e
    elif k == 'hands':
        for side in 'lr':
            p[side + 'x'] += (.66 - p[side + 'x']) * e
            p[side + 'y'] += (.20 - p[side + 'y']) * e
            if e > .35:
                p[side + 'h'] = 'open'
        p['squash'] += .02 * e
    elif k == 'bounce':
        p['hop'] += 12 * e
        p['squash'] += .05 * math.sin(math.tau * min(1, u / .82))
    elif k == 'turn':
        p['turn'] += .38 * s * e

def gag(p, f, name, t):
    """A physical gag starting at t = 0. Changes the pose and face; returns extra effects to draw."""
    out = []
    if t < 0:
        return out
    if name == 'fall':                       # over backwards, a bounce, a dazed face
        u = min(1, t / .38)
        p['rot'] += -84 * u * u + (8 * math.exp(-(t - .38) * 7) * math.sin((t - .38) * 22) if t > .38 else 0)
        p['hop'] += max(0, math.sin(min(1, t / .38) * math.pi)) * 34
        f.update(P.face('shock' if t < .9 else 'tired'))
        if t > .38:
            out.append(('dust', t - .38)); out.append(('stars', t - .38))
    elif name == 'trip':                     # pitches forward, windmills, catches itself
        if t < 1.1:
            e = math.sin(math.pi * min(1, t / 1.1))
            p['rot'] += 34 * e
            p['lx'] = .8; p['rx'] = .8
            p['ly'] = math.sin(t * 17) * .8; p['ry'] = -math.sin(t * 17) * .8
            p['lfy'] += 26 * e; p['lh'] = p['rh'] = 'open'
            f.update(P.face('shock'))
    elif name == 'bonk':                     # something hits the head
        e = math.exp(-t * 4)
        p['squash'] += .22 * e * math.cos(t * 19)
        p['hy'] += 14 * e
        if t < 1.4:
            f.update(P.face('tired', eye='shut' if t < .25 else 'open'))
            out.append(('stars', t))
    elif name == 'spin':
        if t < .9:
            p['turn'] = math.sin(t * 14)
            p['hop'] += 26 * math.sin(math.pi * t / .9)
    elif name == 'bounce':                   # jumping for joy
        p['hop'] += abs(math.sin(t * 7.5)) * 30 * math.exp(-t * .5)
        p['squash'] += .07 * math.sin(t * 15)
        p['lx'], p['ly'], p['rx'], p['ry'] = .8, -.6, .8, -.6
        p['lh'] = p['rh'] = 'open'
    elif name == 'shiver':
        p['hx'] += math.sin(t * 34) * 2.4
        p['lx'], p['ly'], p['rx'], p['ry'] = -.45, .4, -.45, .44
        f['lba'] -= 8; f['rba'] -= 8
    elif name == 'startle':                  # jumps out of its skin
        if t < .7:
            e = math.sin(math.pi * t / .7)
            p['hop'] += 46 * e
            p['squash'] -= .12 * e
            p['lx'], p['ly'], p['rx'], p['ry'] = .95, -.3, .95, -.3
            p['lh'] = p['rh'] = 'open'
            f.update(P.face('shock'))
    elif name == 'tiptoe':
        ph = t * 7
        p['lfy'] += max(0, math.sin(ph)) * 22
        p['rfy'] += max(0, -math.sin(ph)) * 22
        p['hop'] += abs(math.sin(ph)) * 8
    return out

def walk(p, ph, direction, rate, po):
    """A side view walk or run: long stride, lifted feet, swinging arms, a bob."""
    run = rate >= 3
    p['turn'] = direction * .92
    stride = 24 if run else 17
    p['lfx'] = math.cos(ph) * stride
    p['rfx'] = -math.cos(ph) * stride
    p['lfy'] = max(0, math.sin(ph)) * (22 if run else 13)
    p['rfy'] = max(0, -math.sin(ph)) * (22 if run else 13)
    p['hop'] += abs(math.sin(ph)) * (11 if run else 6)
    p['lean'] += (10 if run else 3.5) * direction
    if po in ('idle', 'hips', 'wave', 'slump', 'sneak', 'shrug'):
        swing = math.cos(ph) * (.62 if run else .42)
        p['lx'], p['rx'] = swing * direction, swing * direction
        p['ly'] = p['ry'] = .80 if not run else .62
        p['lh'] = p['rh'] = 'relax' if not run else 'fist'
