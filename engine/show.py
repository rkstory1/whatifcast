"""The show: the shot language used by shots.py, the timing (cuts follow the narrated words) and the plate jobs.

shots.py is plain Python with these names available:
  beat(n)                      the narration beat the next shots belong to (see voice/units.json)
  shot(cue, spec)              cue: None = start of the beat, a word of the beat, or a fraction of the beat
  W(world, cam, *items, **o)   a world shot. world: 'village' or ('village','night',{'oak':1})
  A(who, x, y, *states, **o)   a character. state 'pose/face' or (cue, 'pose/face')
  O(item, x, y, z, size, **o)  a prop in the world
  K(card, **o)                 a 2D card (clock, timeline, note, counter, tv, chat, split, photo, phone, title)
cam = 'size target yaw elev': size vast|wide|full|mid|close|xclose, target an actor id or x,y,z, or - for the middle."""
import hashlib, json, math, os, re, runpy, sys
import cam as C
import puppet as P

HEROES = ('baby', 'toddler', 'you', 'you_pj', 'teen', 'teen_pj')
HEIGHT = {'baby': .72, 'little': 1.05, 'child': 1.32, 'teen': 1.55, 'adult': 1.75, 'big': 1.82, 'old': 1.66}
SPEAKER = {'MUM': ('mum', 'mum_work', 'mum_bed'), 'JUNO': ('juno', 'juno_big'), 'BRAM': ('bramble', 'bramble_det')}
FSTOP = dict(vast=None, wide=2.6, full=2.0, mid=1.4, close=1.15, xclose=.95)

def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())

def A(who, x, y=1.0, *states, **o):
    return dict(type='actor', who=who, x=x, y=y, states=list(states) or ['idle/smile'], **o)

def O(item, x, y, z, size=.4, **o):
    return dict(type='prop', item=item, x=x, y=y, z=z, size=size, **o)

def W(world, cam, *items, **o):
    if isinstance(world, str):
        world = (world,)
    world = tuple(world) + ('day', {})[len(world) - 1:]
    return dict(kind='world', set=world[0], light=world[1], v=world[2], cam=cam,
                actors=[i for i in items if i['type'] == 'actor'], props=[i for i in items if i['type'] == 'prop'], **o)

def K(card, **o):
    return dict(kind='card', card=card, **o)

# a change to any set, material or light renders the plates again
SETS_SIG = hashlib.md5(b''.join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender', f), 'rb').read()
                               for f in ('lib.py', 'sets.py', 'render.py'))).hexdigest()[:8]

class Show:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.pj = json.load(open(os.path.join(root, 'project.json')))
        self.tl = json.load(open(os.path.join(root, 'timeline.json')))
        self.fps = self.tl['fps']
        self.cast = runpy.run_path(os.path.join(root, self.pj['cast']))['CAST']
        self.beats = {b['n']: b for b in self.tl['beats']}
        self.shots, self._beat, self.warn = [], 0, []
        runpy.run_path(os.path.join(root, self.pj['shots']),
                       init_globals=dict(beat=self.beat, shot=self.shot, W=W, A=A, O=O, K=K))
        self._time()
        for s in self.shots:
            self._resolve(s['spec'], s)

    def beat(self, n):
        self._beat = n

    def word_time(self, n, cue):
        b = self.beats[n]
        if cue is None:
            return None
        if isinstance(cue, (int, float)):
            return b['s'] + (b['e'] - b['s']) * cue
        nth = 1
        if '#' in cue:
            cue, k = cue.split('#')
            nth = int(k)
        for w in b['words']:
            if norm(w['w']).startswith(norm(cue)):
                nth -= 1
                if not nth:
                    return w['s']
        raise SystemExit(f'shots: beat {n} has no word "{cue}" ({b["plain"]})')

    def shot(self, cue, spec):
        self.shots.append(dict(beat=self._beat, cue=cue, spec=spec))

    def _time(self):
        order = sorted(self.beats)
        lead = {}
        for i, n in enumerate(order):
            b = self.beats[n]
            prev = self.beats[order[i - 1]]['e'] if i else 0
            lead[n] = 0 if not i else max(prev + .05, b['s'] - min(.45, (b['s'] - prev) * .65))
        for s in self.shots:
            t = self.word_time(s['beat'], s['cue'])
            s['t0'] = lead[s['beat']] if t is None else max(0, t - .1)
        for i, s in enumerate(self.shots):
            s['i'] = i
            s['f0'] = round(s['t0'] * self.fps)
        for i, s in enumerate(self.shots):
            s['f1'] = self.shots[i + 1]['f0'] if i + 1 < len(self.shots) else round(self.tl['end'] * self.fps)
            s['t0'] = s['f0'] / self.fps
            s['dur'] = (s['f1'] - s['f0']) / self.fps
            if s['dur'] < .5:
                self.warn.append(f'shot {i} beat {s["beat"]} cue {s["cue"]}: {s["dur"]:.2f}s')
        missing = [n for n in self.beats if n not in {s['beat'] for s in self.shots}]
        if missing:
            self.warn.append(f'beats with no shot: {missing}')

    # ------------------------------------------------------------ geometry
    def height(self, who):
        return HEIGHT[self.cast[who].get('kind', 'child')]

    def _target(self, spec, size, name):
        acts = {a['who']: a for a in spec['actors']}
        if name in acts:
            a = acts[name]
            H = self.height(name) * a.get('s', 1)
            ch = self.cast[name]
            b = P.BODY[ch.get('kind', 'child')]
            first = str(a['states'][0]).split('/')[0]
            drop = -b['hip'] * .42 if first.startswith(('sit', 'sleep')) else 0
            unit = H / P.height_units(ch)
            head = (-b['head'] - drop) * unit + a.get('z', 0)
            z = {'close': head, 'xclose': head - .02, 'mid': head - .22}.get(size, H * .55 + a.get('z', 0))
            return (a['x'], a['y'], z)
        if ',' in name:
            return tuple(float(v) for v in name.split(','))
        xs = [a['x'] for a in spec['actors']] or [0]
        ys = [a['y'] for a in spec['actors']] or [1]
        return ((min(xs) + max(xs)) / 2, sum(ys) / len(ys), {'vast': 2.0, 'wide': 1.15, 'full': .85}.get(size, 1.0))

    def _resolve(self, spec, s):
        if spec['kind'] == 'card':
            for k in ('sub', 'left', 'right'):
                if k in spec:
                    self._resolve(spec[k], s)
            return
        parts = spec['cam'].split()
        size = parts[0]
        name = parts[1] if len(parts) > 1 else '-'
        yaw = float(parts[2]) if len(parts) > 2 else 0
        el = float(parts[3]) if len(parts) > 3 else (10 if size in ('wide', 'vast') else 6)
        if size in ('full', 'mid', 'close', 'xclose') and abs(yaw) < 5 and spec['set'] != 'tower' and spec.get('angle', True):
            k = int(s['t0'] * 10) % 5                  # vary the angle cut to cut, so the 3D world shows its depth
            dyaw, del_ = ((-11, 0), (8, 6), (0, -3), (-7, 9), (12, 2))[k]
            yaw += dyaw * (.7 if size == 'full' else 1)
            el += del_
        tgt = self._target(spec, size, name)
        aim = (tgt[0], tgt[1], tgt[2] + spec.get('up', 0))
        cam = C.frame(aim, size, yaw, el)
        spec['size'] = size
        spec['cam3'] = cam
        spec['aim'] = aim
        spec['focus'] = math.dist(cam['pos'], tgt)
        fs = spec.get('fstop', FSTOP[size])
        spec['plate'] = self.plate_name(spec, cam, spec['focus'], fs)
        spec['fstop_'] = fs
        if size in ('close', 'xclose') and not spec.get('keep_fg'):
            spec['fg'] = False                     # a table edge or chair back would sit across the face
        if spec.get('fg'):
            spec['fgplate'] = self.plate_name(spec, cam, spec['focus'], fs, True)
        for a in spec['actors']:
            keys = []
            for st in a['states']:
                cue, v = st if isinstance(st, tuple) else (None, st)
                t = 0 if cue is None else max(0, self.word_time(s['beat'], cue) - s['t0'] - .05)
                po, fa = v.split('/')
                if po not in P.POSES or fa not in P.FACES:
                    raise SystemExit(f'shots: unknown state {v} (beat {s["beat"]})')
                keys.append((t, po, fa))
            a['keys'] = sorted(keys)

    def plate_name(self, spec, cam, focus, fstop, fg=False):
        key = json.dumps([SETS_SIG, spec['set'], spec['light'], spec['v'], cam, round(focus, 2), fstop, fg], sort_keys=True)
        return f"{spec['set']}-{hashlib.md5(key.encode()).hexdigest()[:10]}.png"

    def world_specs(self):
        def walk(sp):
            if sp['kind'] == 'world':
                yield sp
            else:
                for k in ('sub', 'left', 'right'):
                    if k in sp:
                        yield from walk(sp[k])
        for s in self.shots:
            yield from walk(s['spec'])

    def plate_jobs(self, outdir, res=(2112, 1188), samples=24):
        worlds, seen = {}, set()
        for sp in self.world_specs():
            k = json.dumps([sp['set'], sp['light'], sp['v']], sort_keys=True)
            w = worlds.setdefault(k, dict(set=sp['set'], light=sp['light'], v=sp['v'], shots=[]))
            for name, fg in [(sp['plate'], False)] + ([(sp['fgplate'], True)] if sp.get('fg') else []):
                if name not in seen:
                    seen.add(name)
                    w['shots'].append(dict(file=os.path.join(outdir, name), cam=sp['cam3'], focus=sp['focus'],
                                           fstop=sp['fstop_'], fg=fg))
        return dict(res=list(res), samples=samples, worlds=list(worlds.values())), len(seen)
