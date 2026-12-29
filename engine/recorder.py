# Takes numbers to Blender: one key per frame, only on the requested frames. Each series has one value per frame of the time window in use.
import bpy, numpy as np
CH = np.arange(1); I0 = 0  # Blender frames that receive a key; index 0 of the series = frame I0
def frames(l, beginning=0):
    global CH, I0; CH = np.array(sorted(set(int(q) for q in l))); I0 = beginning
def _grab(v): return v[np.clip(CH - I0, 0, len(v) - 1)]
def record(owner, path, vals, const=False):
    v = np.asarray(vals, float); v = v[:, None] if v.ndim == 1 else v; v = _grab(v); ad = owner.animation_data or owner.animation_data_create()
    if not ad.action: ac = bpy.data.actions.new('a'); ad.action = ac; ad.action_slot = ac.slots.new(owner.id_type, 'a')
    fixed = len(v) > 2 and np.ptp(v, 0).max() < 1e-7; ch = CH[:1] if fixed else CH
    for j in range(v.shape[1]):
        fc = ad.action.fcurve_ensure_for_datablock(owner, path, index=j) if v.shape[1] > 1 else ad.action.fcurve_ensure_for_datablock(owner, path)
        n = len(ch); fc.keyframe_points.clear(); fc.keyframe_points.add(n); co = np.empty(n * 2); co[0::2] = ch; co[1::2] = v[:n, j]; fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', [0 if const else 1] * n); fc.update()
def ve(obs, vis): v = 1. - np.asarray(vis, float); [(record(o, 'hide_render', v, True)) for o in (obs if isinstance(obs, (list, tuple, set)) else [obs]) if o.type != 'EMPTY' or o.instance_type == 'COLLECTION']
def body(arm, c, place=None, esc=100.):  # place: empty that is the parent of the skeleton, receives the root
    q, l = c.base_blender()
    bad = [n for n, v in list(q.items()) + list(l.items()) if not np.isfinite(v).all()]
    if bad: raise ValueError(f'invalid pose (nan) in bones {bad[:6]}: that limb would vanish from the picture')
    for n, v in q.items():
        if n in arm.pose.bones: arm.pose.bones[n].rotation_mode = 'QUATERNION'; record(arm, f'pose.bones["{n}"].rotation_quaternion', v)
    for n, v in l.items():
        if n in arm.pose.bones: record(arm, f'pose.bones["{n}"].location', v * esc)
    if place: place.rotation_mode = 'QUATERNION'; record(place, 'location', c.rp); record(place, 'rotation_quaternion', c.rq)
def face(obj, channels):
    ks = obj.data.shape_keys
    for kb in ks.key_blocks:
        n = kb.name.split('_', 2)[-1]; b = n[:-4] if n.endswith('Left') else n[:-5] if n.endswith('Right') else n; v = channels.get(n, channels.get(b))
        if v is not None and kb.name.startswith('AK'): kb.slider_max = 1.3; record(ks, f'key_blocks["{kb.name}"].value', np.clip(v, 0, 1.2))
def eyes(L, R, yaw, pitch, vergence=0):
    for o, s in ((L, -1), (R, 1)): o.rotation_mode = 'XYZ'; record(o, 'rotation_euler', np.radians(np.stack([-np.asarray(pitch), 0 * np.asarray(yaw), np.asarray(yaw) + s * vergence], -1)))
