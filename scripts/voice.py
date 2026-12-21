"""voice.py: voice/orig/NN.mp3 (+ voice/raw/NN.json from transcribe.py) -> voice/NN.wav, voice/voice.wav, timeline.json.

1. every unit is trimmed at both ends, levelled to -17 LUFS and (project.json "voices".<WHO>.pitch/tempo) pitched
2. script words are matched to Whisper's words (difflib), so every script word has a time
3. units are laid on one timeline with breathing gaps (project.json "gaps"), and long pauses inside a unit are kept
timeline.json: {fps, end, beats:[{n, sec, who, s, e, text, words:[{w,s,e}]}], env: loudness per frame}"""
import json, os, re, subprocess, difflib, wave
import numpy as np

pj = json.load(open('project.json'))
U = json.load(open('voice/units.json'))
FPS = pj.get('fps', 25)
SR = 48000
G = pj.get('gaps', {})

def sh(*a):
    subprocess.run(a, check=True)

def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())

def prep(u):
    i = u['id']
    v = pj.get('voices', {}).get(u['who'], {})
    p, t = float(v.get('pitch', 1)), float(v.get('tempo', 1))
    fx = []
    if abs(p - 1) > .005:
        fx += [f'asetrate={SR}*{p}', f'aresample={SR}', f'atempo={1 / p:.5f}']
    if abs(t - 1) > .005:
        fx.append(f'atempo={t}')
    trim = 'silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.08,areverse'
    af = ','.join([f'aresample={SR}', trim] + fx + [f'loudnorm=I={v.get("lufs", -17)}:TP=-1.5:LRA=11', f'aresample={SR}'])
    sh('ffmpeg', '-v', 'error', '-y', '-i', f'voice/orig/{i}.mp3', '-af', af, '-ac', '1', '-ar', str(SR), f'voice/{i}.wav')

def read(f):
    w = wave.open(f)
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    w.close()
    return a

if __name__ == '__main__':
    import sys
    if '--prep' in sys.argv:
        for u in U['units']:
            prep(u)
        sys.exit()
    beats = {b['n']: b for b in U['beats']}
    t = pj.get('lead', 0.35)
    track, out, prev = [], [], None
    for u in U['units']:
        a = read(f'voice/{u["id"]}.wav')
        if prev:
            gap = G.get('section', 1.0) if u['sec'] != prev['sec'] else G.get('speaker', .28) if u['who'] != prev['who'] else G.get('unit', .3)
            gap = G.get('before', {}).get(u['id'], gap)
            t += gap
        sw, owner = [], []
        for n in u['beats']:
            for w in beats[n]['plain'].split():
                sw.append(w)
                owner.append(n)
        ww = [w for w in json.load(open(f'voice/raw/{u["id"]}.json')) if w['end'] > w['start']]
        x, y = [norm(w) for w in sw], [norm(w['text']) for w in ww]
        times = [None] * len(sw)
        bad = []
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            if tag == 'equal':
                for q in range(i2 - i1):
                    times[i1 + q] = (ww[j1 + q]['start'], ww[j1 + q]['end'])
            elif i2 > i1:
                if j2 > j1:
                    s, e = ww[j1]['start'], ww[j2 - 1]['end']
                else:
                    s = ww[j1 - 1]['end'] if j1 else 0
                    e = ww[j1]['start'] if j1 < len(ww) else s + .3
                step = (e - s) / (i2 - i1)
                for q in range(i2 - i1):
                    times[i1 + q] = (s + q * step, s + (q + 1) * step)
                bad.append((' '.join(sw[i1:i2]), ' '.join(w['text'] for w in ww[j1:j2])))
        if bad:
            print(u['id'], u['who'], 'check:', bad)
        for n in u['beats']:
            ws = [{'w': sw[k], 's': round(t + times[k][0], 3), 'e': round(t + times[k][1], 3)} for k in range(len(sw)) if owner[k] == n]
            b = dict(beats[n])
            b.update(words=ws, s=ws[0]['s'], e=ws[-1]['e'], unit=u['id'])
            out.append(b)
        track.append((t, a))
        t += len(a) / SR
        prev = u
    end = t + pj.get('tail', 2.5)
    mix = np.zeros(int(end * SR) + 1, np.float32)
    for s, a in track:
        i = int(s * SR)
        mix[i:i + len(a)] += a
    w = wave.open('voice/voice.wav', 'w')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()
    hop = SR // FPS
    nf = int(end * FPS)
    env = np.array([np.sqrt((mix[i * hop:(i + 1) * hop] ** 2).mean() + 1e-12) for i in range(nf)])
    env = np.clip(env / (np.percentile(env[env > .01], 90) + 1e-6), 0, 1.2)
    json.dump({'fps': FPS, 'end': round(nf / FPS, 3), 'beats': out, 'env': [round(float(v), 3) for v in env]}, open('timeline.json', 'w'))
    print(f'timeline: {len(out)} beats, {nf / FPS:.1f} s')
