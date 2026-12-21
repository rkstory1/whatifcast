"""The show: the shot language used by shots.py, the timing (cuts follow the narrated words) and the plate jobs.

shots.py is plain Python with these names available:
  beat(n)                      the narration beat the next shots belong to (see voice/units.json)
  shot(cue, spec)              cue: None = start of the beat, a word of the beat, or a fraction of the beat
  W(world, cam, *items, **o)   a world shot. world: 'village' or ('village','night',{'oak':1})
  A(who, x, y, *states, **o)   a character. state 'pose/face' or (cue, 'pose/face')
  O(item, x, y, z, size, **o)  a prop in the world
  K(card, **o)                 a 2D card (clock, timeline, note, counter, tv, chat, split, photo, phone, title)
cam = 'size target yaw elev': size vast|wide|full|mid|close|xclose, target an actor id or x,y,z, or - for the middle.
  crowd(n, x0, x1, y)          background people

The director (below) stages every world shot: it moves the subject off centre, turns heads and bodies, changes the
camera height, adds over the shoulder views, foreground pieces, passers by and a crowd in the street. Options
'direct=False' (leave this shot alone), 'ots=False', 'dress=False', 'passer=False', 'crowd=0' switch parts off."""
import hashlib, json, math, os, re, runpy, sys
import cam as C
import puppet as P
import items as I
import cards
import scene

HEIGHT = {'baby': .72, 'little': 1.05, 'child': 1.32, 'teen': 1.55, 'adult': 1.75, 'big': 1.82, 'old': 1.66}
FSTOP = dict(vast=None, wide=2.6, full=2.0, mid=1.4, close=1.15, xclose=.95)
# camera yaw, height in degrees, and which side of the frame the subject sits on (cycled shot by shot)
STAGE = [(-22, 3, 1), (17, 19, -1), (3, -5, 1), (-10, 27, -1), (25, 6, 1), (-6, -4, 0), (13, 1, -1), (-19, 13, 1), (8, 22, -1), (-27, 8, -1)]
OUTDOOR = ('village', 'meadow')

def crowd(n, x0, x1, y, seed=1, state='idle/smile', **o):
    """n background people spread between x0 and x1 at depth y."""
    return [A(f'xt{seed}_{i}', x0 + (x1 - x0) * (i + .5) / n, y + (i % 2) * .45, state, **o) for i in range(n)]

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
        f = os.path.join(self.root, 'items.py')
        self.items = runpy.run_path(f)['ITEMS'] if os.path.exists(f) else {}
        f = os.path.join(self.root, 'cards.py')
        if os.path.exists(f):                       # the story's own cards
            cards.CARDS.update(runpy.run_path(f)['CARDS'])
        f = os.path.join(self.root, 'sets.py')
        self.sets_src = open(f).read() if os.path.exists(f) else ''
        self.speakers = self._speakers()
        runpy.run_path(os.path.join(root, self.pj['shots']),
                       init_globals=dict(beat=self.beat, shot=self.shot, W=W, A=A, O=O, K=K, crowd=crowd))
        self._time()
        for s in self.shots:
            self._resolve(s['spec'], s)
        self._checks()

    def _speakers(self):
        """Who moves their mouth for each speaker: project.json "speakers", else the cast ids named like it."""
        given = self.pj.get('speakers', {})
        out = {}
        for b in self.tl['beats']:
            who = b['who']
            if who == 'NAR' or who in out:
                continue
            ids = given.get(who) or [c for c in self.cast if c == who.lower() or c.startswith(who.lower() + '_')]
            ids = [ids] if isinstance(ids, str) else list(ids)
            out[who] = tuple(ids)
            if not [i for i in ids if i in self.cast]:
                self.warn.append(f'speaker {who} has no character, so no mouth will move: add "speakers": {{"{who}": ["cast_id"]}} to project.json')
        return out

    def hero(self, who):
        """Heroes can still move when the world is frozen: P.make(hero=True), or ids starting with "you"."""
        return bool(self.cast[who].get('hero')) or who.startswith('you')

    def item(self, name):
        return (lambda cv, side=1: self.items[name](cv, side)) if name in self.items else I.item(name)

    def _checks(self):
        d = sorted(s['dur'] for s in self.shots)
        med = d[len(d) // 2]
        if not 1.4 <= med <= 1.9:
            self.warn.append(f'median shot {med:.2f}s, the style wants 1.5 to 1.7s')
        if d[-1] > 5.5:
            self.warn.append(f'longest shot {d[-1]:.1f}s, keep every shot under 5.5s')
        seen = set()
        for s in self.shots:
            sp = s['spec']
            if sp['kind'] == 'world':
                seen |= {(s['beat'], a['who']) for a in sp['actors']}
            else:
                for k in ('sub', 'left', 'right'):
                    if k in sp:
                        seen |= {(s['beat'], a['who']) for a in sp[k]['actors']}
        for n, b in self.beats.items():
            ids = self.speakers.get(b['who'])
            if ids and not any((n, i) in seen for i in ids):
                self.warn.append(f'beat {n}: {b["who"]} speaks but no shot of this line shows them')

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
            if s['dur'] < .3:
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

    def _extras(self, spec, s, size):
        """People in the street behind the main characters: walking by day, stuck mid step when time is frozen."""
        if spec['set'] != 'village' or size not in ('vast', 'wide', 'full') or spec.get('crowd') == 0 or spec['light'] == 'night':
            return
        main = [a['x'] for a in spec['actors']] or [0.0]
        mid = sum(main) / len(main)
        i = s['i']
        for j, dx in enumerate((-3.4, -1.7, 1.9, 3.3)):
            if (i + j) % 4 == 0:
                continue
            who = f'xt{(i // 3) % 9}_{j}'
            x, y = mid + dx, 3.0 + ((i + j * 3) % 4) * .45
            way = 1 if (i + j) % 2 else -1
            if (i + j) % 3 or spec.get('frozen'):
                spec['actors'].append(A(who, x, y, 'idle/smile', walk=(x - way * 1.1, y), wt=max(2.2, s['dur'] * 1.3), rate=1.8, calm=True, extra=True))
            else:
                spec['actors'].append(A(who, x, y, 'idle/smile', turn=way * .7, extra=True))

    def _stage(self, spec, s, size, name, yaw, el, given_el, inside_card):
        """-> (yaw, elev, side). Turns heads and bodies, picks the camera height and the side of the frame."""
        i = s['i']
        syaw, sel, side = STAGE[(i * 3 + int(s['t0'])) % len(STAGE)]
        big = size in ('vast', 'wide')
        yaw = yaw + syaw * (.55 if big else .85)
        if not given_el:
            el = {'vast': max(8, sel), 'wide': 4 + max(0, sel) * .9, 'full': sel * .9 + 3}.get(size, sel)
        else:
            el = el + sel * .35
        people = [a for a in spec['actors'] if not a.get('extra')]
        if len(people) == 1 and name == people[0]['who']:
            a = people[0]
            if 'turn' not in a and not a.get('yaw'):
                sitting = str(a['states'][0]).startswith(('sit', 'sleep'))
                a['turn'] = side * (.95 if i % 6 == 2 and not sitting else .5) * (.6 if sitting else 1)
        elif len(people) > 1:
            m = sum(a['x'] for a in people) / len(people)
            for a in people:
                if 'turn' not in a and not a.get('yaw') and abs(a['x'] - m) > .15:
                    a['turn'] = (1 if m > a['x'] else -1) * (.8 if i % 4 == 1 else .5)
            acts = {a['who']: a for a in people}
            if (name in acts and size in ('mid', 'close') and len(people) == 2 and spec.get('ots') is not False and i % 2 == 0):
                other = [a for a in people if a['who'] != name][0]
                if abs(other['x'] - acts[name]['x']) > .5 and not other.get('item'):
                    other['ots'] = 1 if other['x'] > acts[name]['x'] else -1
                    side = -other['ots']
        outdoor = spec['set'] in OUTDOOR
        if not inside_card and size in ('wide', 'full', 'mid') and spec['set'] != 'tower':
            if i % 3 == 0 and spec.get('dress') is not False:
                kind = ('branch', 'grass', 'branch')[i % 9 // 3] if outdoor else ('plant', 'curtain', 'plant')[i % 9 // 3]
                edge = -side if side else (1 if i % 2 else -1)
                if not any(a.get('ots') for a in people):
                    spec['dress'] = spec.get('dress') or (kind, edge)
            elif (outdoor and i % 4 == 1 and not spec.get('frozen') and spec['light'] != 'night' and spec.get('passer') is None and not spec.get('label')
                  and s['dur'] > .9):
                spec['passer'] = (('person', 'bird', 'ball', 'cat', 'person', 'leaves')[(i // 4) % 6], .1, max(1.1, s['dur'] * 1.05),
                                  1 if i % 8 < 4 else -1)
        if spec.get('passer') is False:
            spec.pop('passer')
        return yaw, el, side

    def _resolve(self, spec, s, inside_card=False):
        if spec['kind'] == 'card':
            for k in ('sub', 'left', 'right'):
                if k in spec:
                    self._resolve(spec[k], s, True)
            return
        spec['actors'] = [dict(a) for a in spec['actors']]     # shot lists reuse actors; staging is per shot
        parts = spec['cam'].split()
        size = parts[0]
        name = parts[1] if len(parts) > 1 else '-'
        yaw = float(parts[2]) if len(parts) > 2 else 0
        given_el = len(parts) > 3
        el = float(parts[3]) if given_el else (10 if size in ('wide', 'vast') else 6)
        side = 0
        if spec.get('direct', True) and spec['set'] != 'tower' and spec['actors']:     # empty views are composed by hand
            self._extras(spec, s, size)
            cam_as_written = (yaw, el, 0)
            yaw, el, side = self._stage(spec, s, size, name, yaw, el, given_el and abs(el) > 9, inside_card)
            if ',' in name:                              # the camera aims at a place: keep the view as written
                yaw, el, side = cam_as_written
        for a in spec['actors']:
            if a['who'] not in self.cast:
                if not a['who'].startswith('xt'):
                    raise SystemExit(f'shots: no character "{a["who"]}" in the cast (beat {s["beat"]})')
                self.cast[a['who']] = scene.extra(sum(map(ord, a['who'])) * 31 + len(a['who']))
        tgt = self._target(spec, size, name)
        aim = [tgt[0], tgt[1], tgt[2] + spec.get('up', 0)]
        fh = C.SIZES[size][0]
        people = [a['who'] for a in spec['actors'] if not a.get('extra')]
        if side and spec.get('direct', True) and (name in people or (name == '-' and len(people) != 1)):    # off centre, on the thirds
            share = {'xclose': .10, 'close': .16, 'mid': .19, 'full': .15, 'wide': .11, 'vast': .06}[size]
            r = math.radians(yaw)
            shift = side * fh * 1.778 * share
            aim[0] += math.cos(r) * shift
            aim[1] += math.sin(r) * shift
        acts = {a['who']: a for a in spec['actors']}
        for attempt in range(8):
            cam = C.frame(aim, size, yaw, el)
            pos = cam['pos']
            low = max(.22, pos[2])
            px = max(-4.45, min(4.45, pos[0])) if spec['set'] not in OUTDOOR else pos[0]
            if (low, px) != (pos[2], pos[0]):
                cam = C.look((px, pos[1], low), tuple(aim), cam['lens'])
            if name not in acts:
                break
            act = acts[name]
            tall = self.height(name) * act.get('s', 1)
            if size in ('close', 'xclose'):                   # a close up is framed on the face
                u, v, d = C.project(cam, (act['x'], act['y'], tgt[2] + (.02 if size == 'xclose' else 0)))
                want = 1080 * (.50 if size == 'xclose' else .48)
                if d > 0 and abs(v - want) < 25:
                    break
            else:                                             # everything else keeps the top of the head in
                u, v, d = C.project(cam, (act['x'], act['y'], act.get('z', 0) + tall * 1.12))
                want = 40
                if d > 0 and v >= 30:
                    break
            aim[2] += (want - v) * d / (cam['lens'] / 36 * 1920) if d > 0 else .2
        else:
            self.warn.append(f'shot {s["i"]}: could not frame {name}, check its still')
        people = [a for a in spec['actors'] if not a.get('extra')]
        if people and size != 'vast' and not inside_card:
            seen = []
            for a in people:
                h = self.height(a['who']) * a.get('s', 1)
                u, v, d = C.project(cam, (a['x'], a['y'], a.get('z', 0) + h * .72))
                seen.append(d > 0 and 0 < u < 1920 and 0 < v < 1010)
            if not any(seen) and 'walk' not in people[0] and 'rise' not in people[0] and name != '-' and ',' not in name:
                self.warn.append(f'shot {s["i"]} (beat {s["beat"]}): no face of {", ".join(a["who"] for a in people)} in the frame')
            elif not any(seen) and ',' in name and not any('walk' in a for a in people):
                self.warn.append(f'shot {s["i"]} (beat {s["beat"]}): the camera point leaves every face out of the frame')
        aim = tuple(aim)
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
            g = a.get('gag')
            if g:
                g = [g] if isinstance(g, (str, tuple)) else g
                a['gags'] = [(x, .1) if isinstance(x, str) else (x[0], self._at(x[1], s)) for x in g]

    def _at(self, cue, s):
        """A time inside the shot: seconds (a number) or the moment a word of the beat is spoken."""
        if isinstance(cue, (int, float)):
            return float(cue)
        return max(0, self.word_time(s['beat'], cue) - s['t0'] - .05)

    def plate_name(self, spec, cam, focus, fstop, fg=False):
        own = hashlib.md5(self.sets_src.encode()).hexdigest()[:8] if f"def {spec['set']}(" in self.sets_src else ''
        key = json.dumps([SETS_SIG, own, spec['set'], spec['light'], spec['v'], cam, round(focus, 2), fstop, fg], sort_keys=True)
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
        return dict(res=list(res), samples=samples, worlds=list(worlds.values()), project=self.root), len(seen)
