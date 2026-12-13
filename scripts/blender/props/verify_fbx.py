"""Round-trip check: re-import every FBX listed in manifest.json and compare bbox (cm) + material slots.

  blender.exe -b --factory-startup --python scripts/blender/props/verify_fbx.py -- --out assets_src/yard/props

Writes <out>/verify_report.json. Blender's FBX importer applies the file's UnitScaleFactor, so a mesh that
imports at the manifest size here imports at the same size in UE (cm, import scale 1.0).
"""
import bpy, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = os.path.abspath(argv[argv.index('--out') + 1] if '--out' in argv else 'assets_src/yard/props')
man = json.load(open(os.path.join(out, 'manifest.json')))
rep, bad = {}, 0
for name, e in man.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(out, e['fbx']))
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bpy.context.view_layer.update()
    cs = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    mn = [min(c[i] for c in cs) * 100 for i in range(3)]
    mx = [max(c[i] for c in cs) * 100 for i in range(3)]
    size = [round(b - a, 1) for a, b in zip(mn, mx)]
    slots = [s.material.name if s.material else None for o in obs for s in o.material_slots]
    exp = e['bbox_cm']['size']
    ok_size = all(abs(a - b) < 0.5 for a, b in zip(size, exp))
    ok_min = all(abs(a - b) < 0.5 for a, b in zip(mn, e['bbox_cm']['min']))
    ok_slots = [s.split('.')[0] for s in slots] == e['material_slots']
    ok = ok_size and ok_min and ok_slots and len(obs) == 1
    bad += not ok
    rep[name] = {'ok': ok, 'objects': len(obs), 'size_cm': size, 'min_cm': [round(v, 1) for v in mn],
                 'expected_size_cm': exp, 'slots': slots}
    print('[verify] %-26s %s size=%s slots=%s' % (name, 'OK ' if ok else 'BAD', size, slots))
json.dump(rep, open(os.path.join(out, 'verify_report.json'), 'w'), indent=1)
print('[verify] %d assets, %d bad' % (len(rep), bad))
