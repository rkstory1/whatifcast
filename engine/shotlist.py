"""shotlist.py PROJECT: writes shotlist.md (time, length, what is on screen, the words spoken during the shot)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from show import Show

def what(sp):
    if sp['kind'] == 'card':
        return 'card: ' + sp['card']
    who = ', '.join(a['who'] for a in sp['actors']) or 'no characters'
    return f"{sp['size']}, {sp['set']} ({sp['light']}): {who}"

def main(root):
    show = Show(root)
    words = [w for b in show.tl['beats'] for w in b['words']]
    lines = [f"# Shot list: {show.pj['title']}", '', f"{len(show.shots)} shots, {show.tl['end']:.0f} s", '',
             '| # | start | sec | picture | narration |', '|---|---|---|---|---|']
    for s in show.shots:
        said = ' '.join(w['w'] for w in words if s['t0'] <= w['s'] + .05 < s['t0'] + s['dur'])
        m, sec = divmod(s['t0'], 60)
        lines.append(f"| {s['i']} | {int(m)}:{sec:04.1f} | {s['dur']:.1f} | {what(s['spec'])} | {said} |")
    open(os.path.join(root, 'shotlist.md'), 'w').write('\n'.join(lines) + '\n')
    print('shot list ->', os.path.join(root, 'shotlist.md'))

if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]))
