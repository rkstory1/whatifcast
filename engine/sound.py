"""sound.py PROJECT: the whole soundtrack, synthesized here (no libraries, no downloads, nothing to license).

  voice   voice/voice.wav (made by scripts/voice.py)
  music   an original score in moods; project.json "music": {"moods": {"<section>": mood or [mood, ...]}}
          moods: mystery, playful, tender, lesson, adventure, sneaky, sad, warm
  sounds  read from the shot list: freeze shimmers, pops, whooshes, ticks, shutters, confetti, ambience per world
writes out/mix.wav (48 kHz stereo, about -15 LUFS) and, when out/video.mp4 exists, out/final.mp4."""
import os, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from show import Show

SR = 48000
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- small synth
def t_(d):
    return np.arange(int(d * SR)) / SR

def noise(d):
    return rng.standard_normal(int(d * SR))

def box(x, n):
    """A cheap low pass: running mean over n samples."""
    if n < 2:
        return x
    c = np.cumsum(np.concatenate([np.zeros(n), x]))
    return (c[n:] - c[:-n]) / n

def sine(f, d):
    t = t_(d)
    f = f(t) if callable(f) else np.full(t.shape, float(f))
    return np.sin(2 * np.pi * np.cumsum(f) / SR)

def fade(x, a=.005, r=.02):
    n = len(x)
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] *= np.linspace(0, 1, na)[:n]
    e[-nr:] *= np.linspace(1, 0, nr)[-n:]
    return x * e

def freq(n):
    return 440.0 * 2 ** ((n - 69) / 12)

_cache = {}
def note(kind, midi, d):
    k = (kind, midi, round(d, 2))
    if k in _cache:
        return _cache[k]
    f = freq(midi)
    t = t_(d)
    if kind == 'pluck':
        n = len(t); p = max(2, int(SR / f))
        buf = rng.uniform(-1, 1, p) * .7
        buf = box(np.concatenate([buf, buf]), 3)[:p]
        out = np.zeros(n)
        for i in range(0, n, p):
            out[i:i + p] = buf[:min(p, n - i)]
            buf = .5 * (buf + np.roll(buf, -1)) * .993
        x = out * np.exp(-t * 2.2)
    elif kind == 'bell':
        x = (np.sin(2 * np.pi * f * t) + .45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 5) + .2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 9)) * np.exp(-t * 3.0) * .6
    elif kind == 'piano':
        x = sum(a * np.sin(2 * np.pi * f * h * t * (1 + h * h * .00012)) * np.exp(-t * (1.6 + h)) for h, a in ((1, 1), (2, .45), (3, .22), (4, .1), (5, .06))) * .7
    elif kind == 'pad':
        x = sum(np.sin(2 * np.pi * f * m * t + p) * a for m, a, p in ((1, .6, 0), (1.004, .5, 1), (.996, .5, 2), (2, .15, 3), (3, .05, 0)))
        e = np.minimum(t / .7, 1) * np.minimum((d - t) / .9, 1)
        x = x * np.clip(e, 0, 1) * .5
    elif kind == 'bass':
        x = (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 2.6)
    elif kind == 'marimba':
        x = (np.sin(2 * np.pi * f * t) + .35 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t * 22)) * np.exp(-t * 7)
    _cache[k] = fade(x, .004, .05)
    return _cache[k]

def kick():
    return fade(sine(lambda t: 45 + 90 * np.exp(-t * 30), .28) * np.exp(-t_(.28) * 13), .002, .03)

def shaker():
    x = noise(.07)
    return (x - box(x, 6)) * np.exp(-t_(.07) * 55) * .5

def snap():
    x = noise(.12)
    return (box(x, 3) - box(x, 14)) * np.exp(-t_(.12) * 40)

# ---------------------------------------------------------------- the score
# chords as midi roots + quality; melody is a list of scale steps per eighth (None = rest)
MAJ, MIN = (0, 4, 7), (0, 3, 7)
MOODS = {
    'mystery': dict(bpm=72, chords=[(57, MIN), (53, MAJ), (50, MIN), (52, MAJ)], lead='bell', mel=[12, None, None, 7, None, 3, None, None, 12, None, 15, None, 14, None, None, None], pad=.30, arp='bell', arp_every=2, drums=0),
    'playful': dict(bpm=112, chords=[(60, MAJ), (57, MIN), (53, MAJ), (55, MAJ)], lead='marimba', mel=[12, None, 16, 14, None, 12, None, 7, 9, None, 12, None, 14, 16, 14, None], pad=.10, arp='pluck', arp_every=1, drums=1),
    'tender': dict(bpm=80, chords=[(53, MAJ), (55, MAJ), (52, MIN), (57, MIN)], lead='piano', mel=[16, None, None, 14, 12, None, None, None, 9, None, 12, None, 14, None, None, None], pad=.28, arp='piano', arp_every=2, drums=0),
    'lesson': dict(bpm=96, chords=[(60, MAJ), (55, MAJ), (57, MIN), (53, MAJ)], lead='piano', mel=[12, 14, 16, 19, 16, 14, 12, 7, 9, 12, 16, 14, 12, None, 11, None], pad=.14, arp='piano', arp_every=1, drums=0),
    'adventure': dict(bpm=120, chords=[(62, MIN), (58, MAJ), (53, MAJ), (60, MAJ)], lead='pluck', mel=[12, None, 12, 15, 19, None, 17, 15, 12, None, 10, 12, 15, None, None, None], pad=.16, arp='pluck', arp_every=1, drums=2),
    'sneaky': dict(bpm=100, chords=[(57, MIN), (57, MIN), (50, MIN), (52, MAJ)], lead='marimba', mel=[0, None, 3, None, 5, 6, 7, None, None, None, 3, None, 0, None, -1, None], pad=0, arp='bass', arp_every=2, drums=1),
    'sad': dict(bpm=66, chords=[(57, MIN), (53, MAJ), (48, MAJ), (55, MAJ)], lead='piano', mel=[19, None, None, None, 16, None, 14, None, 12, None, None, None, 7, None, None, None], pad=.34, arp='piano', arp_every=2, drums=0),
    'warm': dict(bpm=92, chords=[(60, MAJ), (53, MAJ), (57, MIN), (55, MAJ)], lead='bell', mel=[12, None, 16, None, 19, None, 16, 14, 12, None, 9, 12, 14, None, None, None], pad=.24, arp='pluck', arp_every=1, drums=1),
}

class Track:
    def __init__(self, n):
        self.L = np.zeros(n); self.R = np.zeros(n)

    def add(self, x, t, g=1.0, pan=0.0):
        i = int(t * SR)
        if i < 0:
            x = x[-i:]; i = 0
        if i >= len(self.L) or not len(x):
            return
        x = x[:len(self.L) - i]
        self.L[i:i + len(x)] += x * g * min(1, 1 - pan)
        self.R[i:i + len(x)] += x * g * min(1, 1 + pan)

def play(tr, mood, a, b):
    m = MOODS[mood]
    beat = 60 / m['bpm']
    bar, t, k = 4 * beat, a, 0
    while t < b - .3:
        root, q = m['chords'][k % len(m['chords'])]
        left = b - t
        if m['pad']:
            for j, iv in enumerate(q):
                tr.add(note('pad', root + iv, min(bar + .4, left + .5)), t, m['pad'] * .32, (j - 1) * .5)
        for e in range(8):
            te = t + e * beat / 2
            if te >= b - .1:
                break
            if e % m['arp_every'] == 0:
                iv = (q + (12,))[[0, 1, 2, 3, 2, 1, 2, 1][e]]
                if m['arp'] == 'bass':
                    tr.add(note('bass', root - 12 + iv, .5), te, .30)
                else:
                    tr.add(note(m['arp'], root + iv, .9), te, .15, -.35 if e % 2 else .35)
            if e in (0, 4) and m['arp'] != 'bass':
                tr.add(note('bass', root - 12, 1.2), te, .26)
            st = m['mel'][(k * 8 + e) % 16]
            if st is not None and k % 4 != 3 or (st is not None and e < 4):
                tr.add(note(m['lead'], root + st if m['lead'] != 'bell' else root + st, 1.0), te, .17, .12)
            if m['drums']:
                if e in (0, 4):
                    tr.add(kick(), te, .24 if m['drums'] == 2 else .14)
                if m['drums'] == 2 and e in (2, 6):
                    tr.add(snap(), te, .22)
                if e % 2:
                    tr.add(shaker(), te, .10, .4)
        t += bar; k += 1

# ---------------------------------------------------------------- sounds
def sfx(kind):
    if kind == 'pop':
        return fade(sine(lambda t: 320 + 900 * t / .1, .1) * np.exp(-t_(.1) * 30))
    if kind == 'whoosh':
        d = .42; x = noise(d); e = np.sin(np.pi * t_(d) / d) ** 2
        return (box(x, 14) - box(x, 120)) * e * 1.5
    if kind == 'swish':
        d = .22; x = noise(d); e = np.sin(np.pi * t_(d) / d) ** 2
        return (box(x, 5) - box(x, 30)) * e * .7
    if kind == 'freeze':                       # a cold shimmer: falling glass bells over a thump
        d = 2.0; t = t_(d); x = np.zeros(len(t))
        for i, m in enumerate((100, 96, 93, 91, 88, 84, 81)):
            n = note('bell', m, 1.3); j = int(i * .055 * SR); x[j:j + len(n)] += n[:len(x) - j] * (.34 - i * .02)
        th = sine(lambda t: 40 + 80 * np.exp(-t * 14), .9) * np.exp(-t_(.9) * 4)
        x[:len(th)] += th * .9
        hiss = noise(d); x += (hiss - box(hiss, 4)) * np.exp(-t * 3.5) * .09
        return fade(x, .002, .3)
    if kind == 'tick':
        x = noise(.03)
        return (x - box(x, 4)) * np.exp(-t_(.03) * 220) + sine(2300, .03) * np.exp(-t_(.03) * 180) * .5
    if kind == 'bong':
        return fade((note('bell', 45, 2.6) + .6 * note('bell', 57, 2.6)), .003, .5)
    if kind == 'boing':
        t = t_(.45)
        return fade(np.sin(2 * np.pi * np.cumsum(170 + 130 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4)) / SR) * np.exp(-t * 6))
    if kind == 'thud':
        x = noise(.35)
        return fade(sine(lambda t: 50 + 90 * np.exp(-t * 30), .35) * np.exp(-t_(.35) * 9) + box(x, 40) * np.exp(-t_(.35) * 18) * 1.5)
    if kind == 'shutter':
        x = noise(.16); t = t_(.16)
        return (x - box(x, 5)) * (np.exp(-t * 90) + np.exp(-np.abs(t - .075) * 140) * .8)
    if kind == 'bling':
        d = .9; t = t_(d); x = np.zeros(len(t))
        for i, m in enumerate((84, 88, 91, 96)):
            n = note('bell', m, .7); j = int(i * .06 * SR); x[j:j + len(n)] += n[:len(x) - j] * .4
        return x
    if kind == 'confetti':
        d = 1.0; x = noise(d); g = box((rng.random(len(x)) < .003).astype(float), 60) * 60
        return (x - box(x, 6)) * g * np.exp(-t_(d) * 3) * .35 + np.pad(sfx('pop'), (0, len(x)))[:len(x)]
    if kind == 'clack':
        x = noise(.08)
        return (box(x, 2) - box(x, 12)) * np.exp(-t_(.08) * 90)
    raise ValueError(kind)

def ambience(tr, spec, a, b):
    d = b - a
    if d <= 0:
        return
    frozen = spec.get('frozen')
    s, light = spec.get('set'), spec.get('light')
    if frozen:                                  # a held, airy note: the world is holding its breath
        t = t_(d)
        x = (np.sin(2 * np.pi * 1174.7 * t) * .5 + np.sin(2 * np.pi * 1760 * t) * .25) * (.6 + .4 * np.sin(2 * np.pi * .7 * t))
        tr.add(fade(x, .25, .25), a, .010)
    elif s in ('village', 'meadow'):
        if light in ('night',):
            t = .2
            while t < d - .2:
                x = sine(4300, .22) * (np.sin(2 * np.pi * 28 * t_(.22)) > 0) * np.sin(np.pi * t_(.22) / .22)
                tr.add(x, a + t, .018, rng.uniform(-.8, .8)); t += rng.uniform(.35, .8)
        else:
            t = .1
            while t < d - .3:
                f0 = rng.uniform(2600, 4100); dd = rng.uniform(.07, .13)
                x = sine(lambda tt: f0 + 700 * np.sin(np.pi * tt / dd), dd) * np.sin(np.pi * t_(dd) / dd) ** 2
                pan = rng.uniform(-.8, .8)
                for k in range(int(rng.integers(1, 4))):
                    tr.add(x, a + t + k * (dd + .05), .028, pan)
                t += rng.uniform(.8, 2.0)

def build(root):
    show = Show(root)
    end = show.tl['end']
    n = int(end * SR)
    mus, fx, air = Track(n), Track(n), Track(n)
    # music, section by section
    secs = {}
    for b in show.tl['beats']:
        secs.setdefault(b['sec'], []).append(b)
    order = sorted(secs, key=lambda k: secs[k][0]['s'])
    names = list(MOODS)
    conf = show.pj.get('music', {}).get('moods', {})
    for i, sec in enumerate(order):
        a = 0 if not i else secs[sec][0]['s'] - .6
        b = secs[order[i + 1]][0]['s'] - .6 if i + 1 < len(order) else end
        mood = conf.get(str(sec), names[i % len(names)])
        parts = mood if isinstance(mood, list) else [mood]
        # "playful" or ["adventure", [beat_number, "sad"]]
        cuts = [(a, parts[0])] + [(show.beats[p[0]]['s'] - .3, p[1]) for p in parts[1:]]
        for j, (s0, md) in enumerate(cuts):
            s1 = cuts[j + 1][0] if j + 1 < len(cuts) else b
            seg = Track(n)
            play(seg, md, s0, s1)
            i0, i1 = int(s0 * SR), min(n, int((s1 + .6) * SR))
            env = np.ones(i1 - i0)
            ni, no = min(len(env), int(.5 * SR)), min(len(env), int(.9 * SR))
            env[:ni] *= np.linspace(0, 1, ni); env[-no:] *= np.linspace(1, 0, no)
            mus.L[i0:i1] += seg.L[i0:i1] * env; mus.R[i0:i1] += seg.R[i0:i1] * env
    # sounds from the shots
    prev_frozen = False
    for s in show.shots:
        sp, t, d = s['spec'], s['t0'], s['dur']
        card = sp['kind'] == 'card'
        inner = sp.get('sub') or sp.get('left') or sp
        ambience(air, inner if card else sp, t, t + d)
        names_ = [(e, 0) if isinstance(e, str) else (e[0], e[1]) for e in sp.get('fx', [])]
        for name, at in names_:
            if isinstance(at, str):
                at = max(0, show.word_time(s['beat'], at) - t - .05)
            if name == 'freeze':
                fx.add(sfx('freeze'), t + at, .55)
            elif name == 'flash':
                fx.add(sfx('swish'), t + at, .5)
            elif name == 'sparkle':
                fx.add(sfx('bling'), t + at + .05, .16)
            elif name == 'confetti':
                fx.add(sfx('confetti'), t + at, .5)
            elif name in ('spot', 'dark'):
                fx.add(sfx('thud'), t + at, .30)
            elif name == 'dust':
                fx.add(sfx('thud'), t + at, .55)
            elif name in ('speed', 'heartsrain'):
                fx.add(sfx('whoosh' if name == 'speed' else 'bling'), t + at, .3)
        if card:
            c = sp['card']
            fx.add(sfx('whoosh' if c != 'photo' else 'shutter'), t, .30 if c != 'photo' else .55)
            if c == 'clock':
                at = sp.get('at', d * .5)
                if at < d:
                    k = .0
                    while k < at - .1:
                        fx.add(sfx('tick'), t + k, .35); k += .5
                    fx.add(sfx('bong'), t + at, .34)
            elif c == 'counter':
                k = .05
                while k < d * .6:
                    fx.add(sfx('tick'), t + k, .18); k += .085
                fx.add(sfx('bling'), t + d * .62, .28)
            elif c == 'timeline':
                for i in range(len(sp['marks'])):
                    fx.add(sfx('pop'), t + .12 + i * .22, .25)
            elif c == 'chat':
                k = .3
                while k < d:
                    fx.add(sfx('pop'), t + k, .16); k += sp.get('every', .55)
            elif c == 'phone':
                for i in range(sp.get('sends', 0)):
                    fx.add(sfx('swish'), t + .35 + i * .11, .18)
        else:
            mv = sp.get('move')
            if mv == 'punch':
                fx.add(sfx('swish'), t, .26)
            if mv == 'shake':
                fx.add(sfx('thud'), t, .42)
            if sp.get('big'):
                fx.add(sfx('pop'), t + .02, .35)
            if sp.get('label'):
                fx.add(sfx('bling'), t + .05, .22)
            for a in sp['actors']:
                if a.get('emote') in ('!', '?', 'anger'):
                    fx.add(sfx('boing' if a['emote'] != '?' else 'pop'), t + a.get('emote_t', 0), .24)
                if a.get('jump') and not sp.get('frozen'):
                    k = 0
                    while k < min(d, 1.6):
                        fx.add(sfx('clack'), t + k, .10); k += 1 / a['jump'][1]
                if len(a['keys']) > 1:
                    for kt, _, _ in a['keys'][1:]:
                        fx.add(sfx('swish'), t + kt, .14)
                if 'walk' in a and not sp.get('frozen') or ('walk' in a and a['who'].startswith(('you', 'teen', 'toddler', 'baby'))):
                    wt = a.get('wt', d * .85); rate = a.get('rate', 2.1); k = .1
                    while k < min(wt, d):
                        fx.add(sfx('clack'), t + k, .09); k += 1 / rate
            for p in sp['props']:
                if p.get('pop') is not None and p['pop'] < d:
                    fx.add(sfx('pop'), t + p['pop'], .18)
        prev_frozen = sp.get('frozen', False)
    # voice on top, music ducked under it
    w = wave.open(os.path.join(root, 'voice', 'voice.wav'))
    v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    v = v[:n]; v = np.pad(v, (0, n - len(v)))
    e = box(np.abs(v), int(.16 * SR))
    e = np.roll(e, -int(.06 * SR))
    duck = 1 - .62 * np.clip(e / (np.percentile(e[e > .005], 70) + 1e-9), 0, 1)
    duck = box(duck, int(.08 * SR))
    duck[:4000] = duck[4000]; duck[-4000:] = duck[-4001]
    tail = np.clip((end - np.arange(n) / SR) / 2.0, 0, 1)
    gm = show.pj.get('music', {}).get('gain', .34)
    L = v + (mus.L * gm * duck + air.L * .8 + fx.L * .42) * tail
    R = v + (mus.R * gm * duck + air.R * .8 + fx.R * .42) * tail
    mix = np.stack([L, R], 1)
    mix = np.tanh(mix * 1.05) / 1.05
    os.makedirs(os.path.join(root, 'out'), exist_ok=True)
    raw = os.path.join(root, 'out', 'mix-raw.wav')
    w = wave.open(raw, 'w'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
    out = os.path.join(root, 'out', 'mix.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-ar', str(SR), out], check=True)
    os.remove(raw)
    print('sound:', out)
    video = os.path.join(root, 'out', 'video.mp4')
    if os.path.exists(video):
        final = os.path.join(root, 'out', 'final.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', out, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', final], check=True)
        print('sound:', final)
    else:
        sys.exit('sound: out/video.mp4 is not there yet, so NO final.mp4 was made. Wait for "render.py . video" to finish, '
                 'then run sound.py again (or chain them: render.py . video && sound.py .).')

if __name__ == '__main__':
    build(os.path.abspath(sys.argv[1]))
