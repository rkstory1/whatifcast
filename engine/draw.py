"""Small Skia helpers shared by the puppet, the overlays and the effects."""
import math, os, glob
import skia

def col(c, a=1.0):
    """'#rrggbb' -> skia colour."""
    if isinstance(c, int):
        return c
    c = c.lstrip('#')
    return skia.Color(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), max(0, min(255, int(a * 255))))

def mix(c1, c2, t):
    a, b = c1.lstrip('#'), c2.lstrip('#')
    return '#%02x%02x%02x' % tuple(int(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))

def fill(c, a=1.0, shader=None, blur=0):
    p = skia.Paint(AntiAlias=True, Color=col(c, a))
    if shader is not None:
        p.setShader(shader)
        p.setAlphaf(a)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p

def stroke(c, w, a=1.0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=col(c, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                   StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p

def lin(p0, p1, colors, pos=None):
    return skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)], [col(c) for c in colors], pos)

def rad(c, r, colors, pos=None):
    return skia.GradientShader.MakeRadial(skia.Point(*c), max(r, .01), [c_ if isinstance(c_, int) else col(c_) for c_ in colors], pos)

def path(pts, close=False):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p

def smooth(pts, close=True, k=0.5):
    """Catmull-Rom through pts as cubic beziers."""
    n = len(pts)
    p = skia.Path()
    p.moveTo(*pts[0])
    last = n if close else n - 1
    for i in range(last):
        p0 = pts[(i - 1) % n] if (close or i > 0) else pts[0]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (close or i + 2 < n) else pts[-1]
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3)
        p.cubicTo(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if close:
        p.close()
    return p

def squircle(cx, cy, rx, ry, n=2.5, steps=72):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s = math.cos(t), math.sin(t)
        pts.append((cx + rx * math.copysign(abs(c) ** (2 / n), c), cy + ry * math.copysign(abs(s) ** (2 / n), s)))
    return path(pts, True)

def rrect(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r))
    return p

def oval(cx, cy, rx, ry):
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry))
    return p

def shape(cv, p, fc, oc=None, ow=4.0, shader=None):
    """Outlined flat shape: outline first (double width), fill on top, so the line sits outside the fill."""
    if oc:
        cv.drawPath(p, stroke(oc, ow * 2))
    cv.drawPath(p, fill(fc, shader=shader))

_TF = {}
def typeface(weight='Bold'):
    if weight not in _TF:
        cands = [os.path.expanduser(f'~/.whatifcast/fonts/Poppins-{weight}.ttf'),
                 os.path.expanduser(f'~/Library/Fonts/Poppins-{weight}.ttf')]
        cands += glob.glob(f'/usr/share/fonts/**/Poppins-{weight}.ttf', recursive=True)
        for c in cands:
            if os.path.exists(c):
                _TF[weight] = skia.Typeface.MakeFromFile(c)
                break
        else:
            _TF[weight] = skia.Typeface('Arial', skia.FontStyle.Bold())
    return _TF[weight]

def font(size, weight='Bold'):
    f = skia.Font(typeface(weight), size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    return f

def text(cv, s, x, y, size, c='#ffffff', weight='Bold', align='center', outline=None, ow=0, a=1.0):
    f = font(size, weight)
    w = f.measureText(s)
    if align == 'center':
        x -= w / 2
    elif align == 'right':
        x -= w
    if outline:
        cv.drawString(s, x, y, f, stroke(outline, ow * 2, a))
    cv.drawString(s, x, y, f, fill(c, a))
    return w
