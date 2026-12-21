"""The camera used twice: Blender renders the plate with it, and the compositor projects the puppets with it."""
import math

SIZES = {'vast': (9.0, 26), 'wide': (4.6, 30), 'full': (2.6, 40), 'mid': (1.6, 50), 'close': (1.1, 65), 'xclose': (.72, 85)}

def look(pos, target, lens):
    dx, dy, dz = (t - p for t, p in zip(target, pos))
    rz = math.atan2(-dx, dy)
    p = math.atan2(dz, math.hypot(dx, dy))
    return {'pos': [round(v, 4) for v in pos], 'rot': [round(90 + math.degrees(p), 4), 0, round(math.degrees(rz), 4)], 'lens': lens}

def basis(cam):
    p = math.radians(cam['rot'][0] - 90)
    rz = math.radians(cam['rot'][2])
    fwd = (-math.sin(rz) * math.cos(p), math.cos(rz) * math.cos(p), math.sin(p))
    right = (math.cos(rz), math.sin(rz), 0.0)
    up = (right[1] * fwd[2] - right[2] * fwd[1], right[2] * fwd[0] - right[0] * fwd[2], right[0] * fwd[1] - right[1] * fwd[0])
    return fwd, right, up

def project(cam, pt, w=1920, h=1080):
    """World point -> (u, v, depth). depth <= 0 means behind the camera."""
    fwd, right, up = basis(cam)
    rel = [a - b for a, b in zip(pt, cam['pos'])]
    d = sum(a * b for a, b in zip(rel, fwd))
    if d < .05:
        return (-9999, -9999, d)
    f = cam['lens'] / 36 * w
    return (w / 2 + f * sum(a * b for a, b in zip(rel, right)) / d,
            h / 2 - f * sum(a * b for a, b in zip(rel, up)) / d, d)

def frame(subject, size='mid', yaw=0.0, elev=6.0, hmul=1.0, dx=0.0):
    """A camera that frames `subject` (x, y, z = the point in the middle of the picture).
    size: a name from SIZES; yaw: degrees round the subject (+ = camera moves to the right); elev: degrees above."""
    fh, lens = SIZES[size]
    d = fh * hmul * lens / 20.25
    a, e = math.radians(yaw), math.radians(elev)
    x, y, z = subject
    pos = (x + dx + math.sin(a) * d * math.cos(e), y - math.cos(a) * d * math.cos(e), z + d * math.sin(e))
    return look(pos, (x + dx, y, z), lens)
