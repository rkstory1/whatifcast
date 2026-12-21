"""render.py PROJECT [plates | stills | video | test FROM TO] [--jobs N] [--shots a,b] [--scale 1]

plates : render every background the shot list needs (Blender; finished plates are kept)
stills : one frame per shot -> sheets/contact-NN.jpg
video  : resumable muted segments -> out/seg/, then out/video.mp4 (audio is added by sound.py)
test A B : the seconds A..B as out/test.mp4 (with the voice)"""
import os, sys, json, subprocess, time, math, argparse
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from show import Show

def blender():
    for p in (os.environ.get('BLENDER'), '/Applications/Blender.app/Contents/MacOS/Blender',
              os.path.expanduser('~/Applications/Blender.app/Contents/MacOS/Blender'), 'blender'):
        if p and (p == 'blender' or os.path.exists(p)):
            return p

def plates(show, root):
    out = os.path.join(root, 'out', 'plates')
    os.makedirs(out, exist_ok=True)
    jobs, n = show.plate_jobs(out)
    jf = os.path.join(root, 'out', 'plates.json')
    json.dump(jobs, open(jf, 'w'))
    missing = [s for w in jobs['worlds'] for s in w['shots'] if not os.path.exists(s['file'])]
    print(f'plates: {n} needed, {len(missing)} to render', flush=True)
    if missing:
        t0 = time.time()
        with open(os.path.join(root, 'out', 'blender.log'), 'a') as log:
            subprocess.run([blender(), '-b', '-P', os.path.join(HERE, '..', 'blender', 'render.py'), '--', jf], check=True, stdout=log, stderr=log)
        left = [s for w in jobs['worlds'] for s in w['shots'] if not os.path.exists(s['file'])]
        if left:
            raise SystemExit(f'plates: {len(left)} missing, see out/blender.log')
        print(f'plates: {len(missing)} rendered in {time.time() - t0:.0f}s', flush=True)

_R = None
def _init(root):
    global _R
    import cv2
    cv2.setNumThreads(1)
    from frame import Renderer
    _R = Renderer(Show(root), os.path.join(root, 'out', 'plates'))

def encoder(path, fps, scale=1.0, crf=17):
    vf = ['-vf', f'scale={int(1920 * scale)}:{int(1080 * scale)}:flags=lanczos'] if scale != 1 else []
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(fps),
                             '-i', '-', *vf, '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p',
                             '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', path], stdin=subprocess.PIPE)

def shot_at(show, f, start=0):
    i = start
    while i + 1 < len(show.shots) and show.shots[i + 1]['f0'] <= f:
        i += 1
    return show.shots[i]

def segment(job):
    idx, f0, f1, path = job
    t0 = time.time()
    tmp = path + '.tmp.mp4'
    p = encoder(tmp, _R.show.fps)
    s = shot_at(_R.show, f0)
    for f in range(f0, f1):
        s = shot_at(_R.show, f, s['i'])
        p.stdin.write(_R.render(s, f).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError('ffmpeg failed')
    os.replace(tmp, path)
    return idx, f1 - f0, time.time() - t0

def still(job):
    i, f = job
    s = _R.show.shots[i]
    return i, _R.render(s, f)

def segments(show, root, fr=0, to=None, length=250):
    """Segments follow shot boundaries, about `length` frames each, and are named by their content."""
    import hashlib
    to = to or show.shots[-1]['f1']
    jobs, a = [], None
    code = ''.join(open(os.path.join(HERE, f)).read() for f in ('frame.py', 'scene.py', 'acting.py', 'cards.py', 'puppet.py', 'items.py', 'draw.py', 'cam.py'))
    code += ''.join(open(os.path.join(root, f)).read() for f in ('items.py', 'cards.py') if os.path.exists(os.path.join(root, f)))
    code += open(os.path.join(root, show.pj['cast'])).read()
    group = []
    for s in show.shots:
        if s['f1'] <= fr or s['f0'] >= to:
            continue
        group.append(s)
        if group[-1]['f1'] - group[0]['f0'] >= length or s['f1'] >= to or s is show.shots[-1]:
            f0, f1 = max(fr, group[0]['f0']), min(to, group[-1]['f1'])
            sig = json.dumps([[g['f0'], g['f1'], g['spec']] for g in group], sort_keys=True, default=str) + code
            name = f'{f0:06d}-{hashlib.md5(sig.encode()).hexdigest()[:8]}.mp4'
            jobs.append((len(jobs), f0, f1, os.path.join(root, 'out', 'seg', name)))
            group = []
    return jobs

def video(show, root, n, fr=0, to=None, out='video.mp4'):
    os.makedirs(os.path.join(root, 'out', 'seg'), exist_ok=True)
    jobs = segments(show, root, fr, to)
    todo = [j for j in jobs if not os.path.exists(j[3])]
    frames = sum(j[2] - j[1] for j in todo)
    print(f'video: {len(jobs)} segments, {len(todo)} to render ({frames} frames)', flush=True)
    t0, done = time.time(), 0
    with Pool(n, initializer=_init, initargs=(root,)) as pool:
        for idx, nf, sec in pool.imap_unordered(segment, todo, chunksize=1):
            done += nf
            el = time.time() - t0
            print(f'  seg {idx:03d} done  {done}/{frames}  {el / done:.3f} s/frame wall  eta {el / done * (frames - done) / 60:.1f} min', flush=True)
    lst = os.path.join(root, 'out', 'seg', 'list.txt')
    with open(lst, 'w') as f:
        f.writelines(f"file '{os.path.basename(j[3])}'\n" for j in jobs)
    dst = os.path.join(root, 'out', out)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', dst], check=True)
    wall = time.time() - t0
    print(f'video: {dst} ({wall:.0f}s wall for {frames} frames)', flush=True)
    if frames:
        with open(os.path.join(root, 'out', 'render-times.txt'), 'a') as f:
            f.write(f'{time.strftime("%F %T")} frames={frames} wall={wall:.0f}s jobs={n} s_per_frame={wall / frames:.3f}\n')
    return dst

def stills(show, root, n, only=None, cols=4, rows=6):
    import cv2, glob, numpy as np
    d = os.path.join(root, 'sheets')
    sd = os.path.join(root, 'out', 'stills')
    os.makedirs(sd, exist_ok=True)
    os.makedirs(d, exist_ok=True)
    jobs = [(s['i'], s['f0'] + int((s['f1'] - s['f0']) * .68)) for s in show.shots if only is None or s['i'] in only]
    with Pool(n, initializer=_init, initargs=(root,)) as pool:
        for i, a in pool.imap(still, jobs):
            cv2.imwrite(os.path.join(sd, f'{i:03d}.jpg'), cv2.cvtColor(a, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
    per = cols * rows

    def sheets(ids, stem):
        for old in glob.glob(os.path.join(d, stem + '-*.jpg')):
            os.remove(old)
        for k in range(0, len(ids), per):
            sheet = np.zeros((272 * rows, 484 * cols, 3), np.uint8) + 30
            for j, i in enumerate(ids[k:k + per]):
                c = cv2.resize(cv2.imread(os.path.join(sd, f'{i:03d}.jpg')), (480, 270), interpolation=cv2.INTER_AREA)
                s = show.shots[i]
                lab = f'{i:03d} b{s["beat"]} {s["t0"]:.1f}s +{s["dur"]:.1f}'
                cv2.putText(c, lab, (8, 262), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 0), 4, cv2.LINE_AA)
                cv2.putText(c, lab, (8, 262), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA)
                y, x = (j // cols) * 272, (j % cols) * 484
                sheet[y:y + 270, x:x + 480] = c
            cv2.imwrite(os.path.join(d, f'{stem}-{k // per + 1:02d}.jpg'), sheet, [cv2.IMWRITE_JPEG_QUALITY, 86])

    if only is not None:
        sheets([j[0] for j in jobs], 'picked')
    everything = [s['i'] for s in show.shots]
    if all(os.path.exists(os.path.join(sd, f'{i:03d}.jpg')) for i in everything):
        sheets(everything, 'contact')
    print(f'stills: {len(jobs)} shots -> {d}' + (' (picked-NN.jpg, and contact sheets refreshed if every shot has a still)' if only is not None else ''))

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('mode', choices=['info', 'plates', 'stills', 'video', 'test'])
    ap.add_argument('range', nargs='*', type=float)
    ap.add_argument('--jobs', type=int, default=max(2, (os.cpu_count() or 8) - 3))
    ap.add_argument('--shots', help='e.g. 0-29,104 (stills only)')
    a = ap.parse_args()
    root = os.path.abspath(a.project)
    show = Show(root)
    d = [s['dur'] for s in show.shots]
    srt = sorted(d)
    print(f'{len(show.shots)} shots, {show.tl["end"]:.1f}s, mean {sum(d) / len(d):.2f}s, median {srt[len(d) // 2]:.2f}s, max {srt[-1]:.1f}s')
    for w in show.warn:
        print('  note:', w)
    only = None
    if a.shots:
        only = set()
        for part in a.shots.split(','):
            x, _, y = part.partition('-')
            only |= set(range(int(x), int(y or x) + 1))
    if a.mode != 'info':
        plates(show, root)
    if a.mode == 'stills':
        stills(show, root, a.jobs, only)
    elif a.mode == 'video':
        video(show, root, a.jobs)
    elif a.mode == 'test':
        fr, to = int(a.range[0] * show.fps), int(a.range[1] * show.fps)
        v = video(show, root, a.jobs, fr, to, 'test-muted.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, '-ss', str(a.range[0]), '-t', str(a.range[1] - a.range[0]), '-i',
                        os.path.join(root, 'voice', 'voice.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', os.path.join(root, 'out', 'test.mp4')], check=True)
