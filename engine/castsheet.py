"""castsheet.py PROJECT [hero]: the cast gate. Writes sheets/turnaround.png, expressions.png and cast.png."""
import os, sys, runpy, json
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import puppet as P
from draw import col, fill, text

W, H = 1920, 1080

def page(title):
    s = skia.Surface(W, H); cv = s.getCanvas(); cv.clear(col('#bfe3ee'))
    text(cv, title, W / 2, 80, 48, '#123a45')
    return s, cv

def put(cv, ch, x, y, k, p, f, label=None):
    cv.drawOval(skia.Rect.MakeXYWH(x - 46 * k, y - 8 * k, 92 * k, 16 * k), fill('#000000', .14))
    cv.save(); cv.translate(x, y); cv.scale(k, k); P.draw(cv, ch, p, f); cv.restore()
    if label:
        text(cv, label, x, y + 52, 30, '#123a45')

def main(root, hero=None):
    pj = json.load(open(os.path.join(root, 'project.json')))
    cast = runpy.run_path(os.path.join(root, pj.get('cast', 'cast.py')))['CAST']
    hero = hero or ('you' if 'you' in cast else next(iter(cast)))
    out = os.path.join(root, 'sheets'); os.makedirs(out, exist_ok=True)
    s, cv = page('Turnaround')
    for i, (lab, kw) in enumerate((('front', {}), ('three quarter left', {'turn': -.5}), ('three quarter right', {'turn': .5}),
                                   ('profile left', {'turn': -.95}), ('profile right', {'turn': .95}), ('back', {'back': 1}))):
        put(cv, cast[hero], 190 + i * 308, 820, 2.3, P.pose('idle', **kw), P.face('smile'), lab)
    s.makeImageSnapshot().save(os.path.join(out, 'turnaround.png'), skia.kPNG)
    s, cv = page('Expressions')
    names = ['neutral', 'smile', 'grin', 'laugh', 'happy', 'curious', 'wow', 'shock', 'worried', 'sad', 'cry', 'angry', 'determined', 'smug', 'suspicious', 'tired']
    for i, n in enumerate(names):
        r, c = divmod(i, 8)
        x, y = 135 + c * 236, 520 + r * 470
        cv.save(); cv.clipRect(skia.Rect.MakeXYWH(x - 115, y - 400, 230, 420)); put(cv, cast[hero], x, y + 60, 2.0, P.pose('idle'), P.face(n)); cv.restore()
        text(cv, n, x, y + 50, 30, '#123a45')
    s.makeImageSnapshot().save(os.path.join(out, 'expressions.png'), skia.kPNG)
    s, cv = page('The cast')
    keys = list(cast)
    per = (len(keys) + 2) // 3
    for i, k in enumerate(keys):
        r, c = divmod(i, per)
        put(cv, cast[k], (c + .5) * W / per, 335 + r * 325, .82, P.pose('hips' if i % 3 == 0 else 'idle'), P.face('smile'), k)
    s.makeImageSnapshot().save(os.path.join(out, 'cast.png'), skia.kPNG)
    print('cast sheets ->', out)

if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), *sys.argv[2:])
