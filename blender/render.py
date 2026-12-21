"""Renders the background plates. blender -b -P render.py -- jobs.json
jobs.json: {"res": [2304, 1296], "samples": 24, "worlds": [{"set": "village", "light": "day", "v": {...},
            "shots": [{"file": "plates/x.png", "cam": {pos, rot(deg), lens}, "focus": 3.1, "fstop": 1.4}]}]}
A plate that already exists is skipped, so a render can be stopped and started again."""
import bpy, sys, os, json, math, time, random

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib, sets

# light presets: sun colour, sun strength, sun direction (euler deg), ambient colour, ambient strength, exposure
LIGHT = {
    'day':     ('#fff1d0', 3.4, (48, 8, 32), '#bcd8ff', .85, 0.0),
    'morning': ('#ffd9a8', 3.2, (62, 6, 48), '#ffd6e0', .80, 0.0),
    'golden':  ('#ffb561', 3.6, (68, 4, -46), '#c9b6ff', .65, 0.0),
    'evening': ('#ff9a5c', 2.4, (74, 2, -55), '#8a7fd6', .60, 0.0),
    'night':   ('#8fb0ff', 1.1, (40, 10, -30), '#4a5ac0', .55, 0.05),
    'frozen':  ('#9fc4ff', 1.5, (45, 12, -28), '#5a55c8', .65, 0.10),
    # indoors: a window light from the front left, warm bounce
    'in_day':    ('#fff4e4', 2.3, (56, 0, -28), '#dfe6ff', .66, 0.0),
    'in_warm':   ('#ffe2b8', 2.2, (60, 0, -38), '#cfd2ff', .60, 0.0),
    'in_night':  ('#a8bcff', .9, (52, 0, -34), '#6a70c8', .42, 0.0),
    'in_frozen': ('#a6d4ff', 1.3, (52, 0, -34), '#7a6fe0', .50, 0.05),
}

def setup(res, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib._M.clear(); lib._shared.clear()
    lib.R.seed(7); random.seed(7)
    s = bpy.context.scene
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            s.render.engine = eng
            break
        except TypeError:
            pass
    s.render.resolution_x, s.render.resolution_y = res
    s.render.film_transparent = True
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.render.image_settings.compression = 15
    e = s.eevee
    for a, val in (('taa_render_samples', samples), ('use_shadows', True), ('use_raytracing', True), ('shadow_ray_count', 2),
                   ('shadow_step_count', 8), ('use_fast_gi', True), ('fast_gi_distance', 1.4), ('bokeh_max_size', 120)):
        try:
            setattr(e, a, val)
        except Exception:
            pass
    try:
        s.view_settings.view_transform = 'Standard'
    except Exception:
        pass
    return s

def light(s, name, interior):
    if interior and not name.startswith('in_'):
        name = {'day': 'in_day', 'morning': 'in_warm', 'golden': 'in_warm', 'evening': 'in_warm', 'night': 'in_night', 'frozen': 'in_frozen'}[name]
    sc, st, rot, ac, ast, ex = LIGHT[name]
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*lib.lin(ac), 1)
    bg.inputs[1].default_value = ast
    l = bpy.data.lights.new('sun', 'SUN')
    l.color = lib.lin(sc); l.energy = st; l.angle = math.radians(6)
    o = bpy.data.objects.new('sun', l); s.collection.objects.link(o)
    o.rotation_euler = [math.radians(a) for a in rot]
    if interior:                      # ceiling and walls are closed, so light the room with soft area lamps too
        l.use_shadow = False if name in ('in_night', 'in_frozen') else l.use_shadow
        l.energy = st * .55
        for pos, e_, c, size in (((-2.5, -2.0, 3.0), 85, sc, 2.5), ((2.8, .2, 3.1), 40, '#ffd9b0' if 'night' not in name else '#8f86ff', 1.5)):
            a = bpy.data.lights.new('area', 'AREA')
            a.color = lib.lin(c); a.energy = e_ * (1 if name in ('in_day', 'in_warm') else .55); a.size = size
            ob = bpy.data.objects.new('area', a); s.collection.objects.link(ob)
            ob.location = pos
            d = lib.Vector((0, 1.6, .6)) - lib.Vector(pos)
            ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    s.view_settings.exposure = ex

def main():
    jobs = json.load(open(sys.argv[sys.argv.index('--') + 1]))
    own = os.path.join(jobs.get('project', ''), 'sets.py')
    if os.path.exists(own):                  # the story's own places, without touching the skill
        import runpy
        sets.SETS.update(runpy.run_path(own)['SETS'])
    for wj in jobs['worlds']:
        todo = [x for x in wj['shots'] if not os.path.exists(x['file'])]
        if not todo:
            continue
        t0 = time.time()
        s = setup(jobs['res'], jobs.get('samples', 24))
        kind = sets.SETS[wj['set']](dict(wj.get('v', {}), night=wj['light'] in ('night', 'frozen')))
        light(s, wj['light'], kind == 'in')
        cam = bpy.data.cameras.new('cam'); cam.sensor_width = 36
        co = bpy.data.objects.new('cam', cam); s.collection.objects.link(co); s.camera = co
        cam.clip_end = 600
        fgs = [o for o in bpy.data.objects if o.get('fg')]
        print(f'PLATE built {wj["set"]} {wj["light"]} in {time.time() - t0:.1f}s, {len(todo)} plates', flush=True)
        for x in todo:
            c = x['cam']
            co.location = c['pos']
            co.rotation_euler = [math.radians(a) for a in c['rot']]
            cam.lens = c['lens']
            cam.dof.use_dof = bool(x.get('fstop'))
            if x.get('fstop'):
                cam.dof.focus_distance = x['focus']
                cam.dof.aperture_fstop = x['fstop']
            for o in bpy.data.objects:
                if o.type in ('MESH', 'CURVE'):
                    o.is_holdout = bool(x.get('fg')) and o not in fgs
            tmp = x['file'] + '.tmp.png'
            s.render.filepath = os.path.abspath(tmp)
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            os.replace(tmp, x['file'])
            print(f'PLATE {x["file"]} {time.time() - t1:.2f}s', flush=True)

main()
