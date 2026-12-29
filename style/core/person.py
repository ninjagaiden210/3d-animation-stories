"""Acting that works for any story. Everything returns (body, face, eyes, data)."""
import bpy, math, numpy as np
import base as B, body as CO, recorder as G, stage as PL, measure as ME
import os
from body import HAND
C = B.keyed; to_body, no_world, scale = ME.to_body, ME.no_world, ME.scale
CAST = {}   # role -> person. Filled in by the film

def person(role):
    """brings a person into the scene. role: 'survivor' or 'rescuer'.
    The film can change who plays the role, so always use who=P in the pose functions."""
    import load as K
    who = CAST.get(role, role).replace('+', '_'); f = f'{K.MODELS}/{who}.blend'
    if not os.path.exists(f): raise FileNotFoundError(f'this character is not in the free edition: {CAST.get(role, role)}')
    P = PL.bring(f, who.upper()); e = P['arm'].get('scale'); P['who'] = who
    if e: b = list(P['arm']['base']); P['arm'].matrix_basis = __import__('mathutils').Matrix([b[i:i + 4] for i in range(0, 16, 4)]); bpy.context.view_layer.update(); P['scale'] = float(e); P['skel'] = ME.Skeleton(P['arm']); P['bone'] = 1 / P['arm'].matrix_world.to_scale()[0]; P['place'].scale = (e, e, e)
    return P

def put(P, c, F, ol):
    if 'skel' in P:
        if getattr(c, 'skel', None) is None: raise ValueError('this pose was made without who=P: the body of ' + P['who'] + ' has another size')
        c.scale = P['scale']; G.body(P['arm'], c, P['place'], P['bone']); G.record(P['place'], 'location', c.rp * P['scale'])
    else: G.body(P['arm'], c, P['place'])
    G.face(P['face'], F); G.eyes(P['eye_L'], P['eye_R'], *ol)

def face(t, seed=1, spring=6, **k):
    """living base: breathes, blinks and moves the eyes; k adds channels on top"""
    n = len(t); r = .5 + .5 * np.sin(2 * math.pi * .28 * t + seed); F = dict(JawOpen=.03 + .03 * r, BrowInnerUp=.05 + .04 * B.noise(t, .3, seed), MouthPress=.06 * (1 - r), EyeSquint=.05 + 0 * t)
    for a, b in k.items(): F[a] = F.get(a, 0) + np.asarray(b) * np.ones(n)
    F = {a: B.spring(np.clip(np.asarray(v) * np.ones(n), 0, 1.2), spring, .85) for a, v in F.items()}; F['EyeBlink'] = np.maximum(CO.blinks(t, CO.hours_since_blink(t, seed)), np.asarray(k.get('EyeBlink', 0)) * np.ones(n)); o = CO.gaze(t, seed + 3); return F, B.spring(o[:, 0], 14, .9), B.spring(o[:, 1], 14, .9)

def turn(g): return B.qa((0, 0, 1), np.asarray(g, float))

@ME.measures('place', 'seat', 'ground')
def sitting(t, place, g, seat, ground, startle=0., pull_back=0., look=(0., 0.), seed=3, hands=None, cough=0.):
    """sitting on a ledge. place = (x, y) of the hips; g = turn in radians (0 looks at -y); seat and ground are world heights.
    startle and pull_back: 0 to 1 per frame. look = (degrees to their left, degrees up)."""
    n = len(t); un = lambda v: np.broadcast_to(np.asarray(v, float), (n,)); su, re, yw, pt = un(startle), un(pull_back), un(look[0]), un(look[1]); c = CO.Body(t, 'm_sit_chair_breathe_01', 1. + seed, .9); r = np.sin(2 * math.pi * np.cumsum(.34 + .5 * su) / B.FPS)
    q = turn(np.full(n, g)); c.root((0, 0, 0), q); c.fk(); ph = c.P[:, CO.I['Pelvis']].mean(0); fr = B.qv(q[:1], np.array([[0, -1., 0]]))[0]; la = B.qv(q[:1], np.array([[1., 0, 0]]))[0]
    base = np.array([place[0], place[1], seat + .115]) - ph; c.root(base + (-fr * .10)[None] * re[:, None] + np.array([0, 0, 1.]) * (.004 * r + .02 * re)[:, None], q)
    c.add_on('Spine', pitch=-10 + 16 * re + .8 * r + 1.0 * B.noise(t, .22, seed)); c.add_on('Spine1', pitch=-5 + 6 * re + 1.2 * r, yaw=.15 * yw); c.add_on('Spine2', pitch=-3 + 1.4 * r, yaw=.2 * yw); c.add_on('Neck', pitch=B.spring(.35 * pt + 5 * re, 3, .7), yaw=B.spring(.3 * yw, 3, .7)); c.add_on('Head', pitch=B.spring(.5 * pt - 4 * re, 3.4, .6) + .6 * r, yaw=B.spring(.45 * yw, 3.2, .65) + 1.5 * B.noise(t, .3, seed + 4), roll=2 * B.noise(t, .25, seed + 6)); c.fk()
    for l, s in (('L', 1), ('R', -1)):
        foot = np.array([place[0], place[1], 0]) + fr * (.50 if l == 'L' else .43) + la * s * .15; foot = np.repeat(foot[None], n, 0) + np.array([0, 0, ground + .098]) - fr * (.09 * re)[:, None]; c.foot(l, foot, 1., fr * .8 + np.array([0, 0, 1.]) + la * s * .25, B.qm(turn(np.full(n, g + s * .16)), np.broadcast_to(CO.REP_R[CO.I[f'{l} Foot']], (n, 4))))
    if hands: hands(c, fr, la, re, su, r)
    F, oy, op = face(t, seed, 7, BrowInnerUp=.25 + .6 * su, BrowOuterUp=.55 * su, EyeWide=.85 * su, JawOpen=.08 + .34 * su * (.8 + .2 * r), MouthStretch=.35 * su, MouthFrown=.22 * (1 - su), MouthLowerDown=.25 * su)
    return c, CO.asymmetry(F, t), (oy * (1 - .7 * su) + .2 * yw, op + .25 * pt), dict(front=fr, side=la, gap_s=r)

# ---------- things in the hand, knocking, kneeling, walking ----------
def point_da_hand(c, l, far=1.0, palm=0.):
    """middle of the closed hand, in the world. palm = meters towards the inside of the hand"""
    of = (getattr(c, 'skel', None) or CO).OF; k = CO.I[f'{l} Hand']; q = c.R[:, k]; fl = of[CO.I[f'{l} Finger2']]; tl = of[CO.I[f'{l} Finger0']]; tl = tl - (tl @ B.nz(fl)) * B.nz(fl); nl = B.nz(np.cross(fl, tl)) * (-1 if l == 'R' else 1)
    return (c.P[:, k] + B.qv(q, np.broadcast_to(fl * far + nl * palm, (len(c.t), 3)))) * ME.scale(c)

def in_hand(o, c, l, far=1.0, palm=.03, rot=None):
    """attaches an object to the hand: it moves and turns along. rot = initial turn in the world (w, x, y, z)"""
    q = B.continuous(c.R[:, CO.I[f'{l} Hand']]); r0 = np.array(rot if rot is not None else (1, 0, 0, 0), float); o.rotation_mode = 'QUATERNION'
    G.record(o, 'location', point_da_hand(c, l, far, palm)); G.record(o, 'rotation_quaternion', B.continuous(B.qm(B.qm(q, np.broadcast_to(B.qc(q[:1]), q.shape)), np.broadcast_to(r0, q.shape)))); return o

def strikes(t, when, rise=.16, loops=.12):
    """0 = touching the rock, 1 = hand pulled back. when = seconds of the hits"""
    y = np.ones(len(t))
    for q in when: y = np.minimum(y, C(t, (q - .10, 1), (q, 0, 'out'), (q + .05, 0), (q + loops + .06, 1)))
    return y

def hits(t, when, aim_from, w=1.):
    """returns the 'hands' function that knocks with a stone on a point of the wall. aim_from(c, front, side) -> point per frame"""
    g = strikes(t, when); X = {}
    def hands(c, fr, la, re, su, r):
        p = aim_from(c, fr, la); recoil = B.nz(fr * .55 + la * 1.0 + np.array([0, 0, .35])); m = p + recoil * (.055 + .20 * g)[:, None]; d = fr * .25 - la * .35 + np.array([0, 0, 1.]); c.hand('R', m, w, -la * .7 - fr * .3 + np.array([0, 0, -.9]), c.palm('R', d, -la * 1. + fr * .15)); c.fingers('R', HAND['claw']); X['c'] = c
        ml = c.bone('L UpperArm') + fr * .30 + np.array([0, 0, -.40]) - la * .06; c.hand('L', ml, 1., la * .7 + np.array([0, 0, -.6]), c.palm('L', fr * 1. - la * .35 + np.array([0, 0, -.25]), (0, 0, -1.))); c.fingers('L', HAND['released'])
    return hands, g

@ME.measures('place', 'ground')
def kneeling(t, place, g, ground, lean=30., becomes=0., look=(0., 0.), seed=5, hands=None):
    """one knee on the ground, trunk leaning to listen. place = (x, y); ground = height of the floor"""
    n = len(t); un = lambda v: np.broadcast_to(np.asarray(v, float), (n,)); inc, vi = un(lean), un(becomes); r = np.sin(2 * math.pi * .32 * t + seed); q = turn(np.full(n, g)); fr = B.qv(q[:1], np.array([[0, -1., 0]]))[0]; la = B.qv(q[:1], np.array([[1., 0, 0]]))[0]; c = CO.Body(t, 'm_idle_nervous_01', 2. + seed, .7); c.calms(['Pelvis', 'Spine', 'L Thigh', 'R Thigh', 'L Calf', 'R Calf', 'L Foot', 'R Foot'], 1.)
    c.root(np.array([place[0], place[1], ground - .455]) + np.array([0, 0, 1.]) * (.003 * r)[:, None], q); c.add_on('Pelvis', pitch=-.35 * inc); c.add_on('Spine', pitch=-.5 * inc + .7 * r); c.add_on('Spine2', pitch=-.35 * inc + r, yaw=.4 * vi); c.add_on('Neck', yaw=.3 * vi, pitch=.4 * inc); c.add_on('Head', yaw=.4 * vi + un(look[0]) + 1.5 * B.noise(t, .3, seed), pitch=.35 * inc + un(look[1]), roll=2 * B.noise(t, .2, seed + 1)); c.fk(); b = np.array([place[0], place[1], ground])
    c.foot('L', np.broadcast_to(b + fr * .40 + la * .13 + np.array([0, 0, .098]), (n, 3)), 1., fr + la * .25 + np.array([0, 0, .5]), B.qm(turn(np.full(n, g + .12)), np.broadcast_to(CO.REP_R[CO.I['L Foot']], (n, 4))))  # front foot planted
    c.foot('R', np.broadcast_to(b - fr * .40 - la * .12 + np.array([0, 0, .13]), (n, 3)), 1., fr * .5 - la * .1 + np.array([0, 0, -1.]), B.qm(turn(np.full(n, g)), B.qm(np.broadcast_to(B.qa((1, 0, 0), math.radians(62)), (n, 4)), np.broadcast_to(CO.REP_R[CO.I['R Foot']], (n, 4)))))
    if hands: hands(c, fr, la, 0 * t, 0 * t, r)
    F, oy, op = face(t, seed, 7, BrowInnerUp=.3, BrowDown=.25, EyeSquint=.25, JawOpen=.05); return c, CO.asymmetry(F, t), (oy, op), dict(front=fr, side=la)

@ME.measures('since', 'vel', 'alt')
def walking(t, since, heading, vel=1.0, per=1.12, alt=None, weight=1., seed=1, phase=0., hands=None, ramp=0., **k):
    """walks in a straight line from 'since' (x, y, z at the start). heading in radians (0 = -y). high(x, y) = height of the ground"""
    import crowd as MU
    c = MU.step(t, vel, per, phase, seed, weight); q = turn(np.full(len(t), heading)); fr = np.array([math.sin(heading), -math.cos(heading), 0]); la = np.array([math.cos(heading), math.sin(heading), 0]); p = np.array(since, float) + fr * (vel * (t - t[0]))[:, None]
    if alt is not None: p[:, 2] = B.spring(alt(p[:, 0], p[:, 1]), 2., .9)
    else: p[:, 2] += ramp * vel * (t - t[0])
    G0 = B.qm(B.qc(c.rq)[:, None], c.R); X0 = c.P.copy(); base = p; c.P = base[:, None] + B.qv(q[:, None], X0); c.R = B.qm(q[:, None], c.R); c.rp = base + B.qv(q, c.rp); c.rq = B.continuous(B.qm(q, c.rq))
    if hands: hands(c, fr, la, t)
    F, oy, op = face(t, seed, 7, **k); return c, CO.asymmetry(F, t), (oy, op), dict(front=fr, side=la, pos=p)

@ME.measures('place', 'ground')
def standing(t, place, g=0., ground=0., clip_of='m_idle_neutral_01', beginning=1., vel=1., look=(0., 0.), lean=0., seed=5, hands=None, **k):
    """standing in one place, with real motion capture underneath (the captures are in engine/assets/mov). place = (x, y) of the feet; g = turn (0 looks at -y)"""
    c = CO.Body(t, clip_of, beginning + seed * .37, vel); c.root((place[0], place[1], ground), turn(np.full(len(t), g))); c.add_on('Spine', pitch=-np.asarray(lean) * .5); c.add_on('Spine2', pitch=-np.asarray(lean) * .5); c.add_on('Neck', yaw=.35 * np.asarray(look[0]), pitch=.35 * np.asarray(look[1])); c.add_on('Head', yaw=.55 * np.asarray(look[0]) + 1.5 * B.noise(t, .3, seed), pitch=.55 * np.asarray(look[1])); c.fk()
    q = turn(np.full(1, g)); fr = B.qv(q, np.array([[0, -1., 0]]))[0]; la = B.qv(q, np.array([[1., 0, 0]]))[0]
    if hands: hands(c, fr, la, t)
    F, oy, op = face(t, seed, 7, **k); return c, CO.asymmetry(F, t), (oy, op), dict(front=fr, side=la)

def becomes_head(c, degrees, who=(('Spine2', .22), ('Neck', .30), ('Head', .48))):
    """turns the head (and the trunk a little) sideways, in the world, without moving the feet. degrees + = the person's left"""
    for o, k in who: i = CO.I[o]; c._move(i, B.qm(B.qa((0, 0, 1), np.radians(np.asarray(degrees) * k)), c.R[:, i]), c.P[:, i])

def grime(v):
    for m in bpy.data.materials:
        if m.node_tree and m.node_tree.nodes.get('GRIME'): m.node_tree.nodes['GRIME'].outputs[0].default_value = v
def hat(P, c):
    """hat firmly on the head"""
    if 'hat' not in P: return
    h = P['hat']; [h.constraints.remove(k) for k in list(h.constraints)]; hq, hp = c.head(); e = h.rotation_euler.to_quaternion() if h.rotation_mode != 'QUATERNION' else h.rotation_quaternion; e_ = ME.scale(c); wp = hp(np.array(h.location) / e_) * e_; h.rotation_mode = 'QUATERNION'; G.record(h, 'location', wp); G.record(h, 'rotation_quaternion', B.continuous(B.qm(hq, np.broadcast_to(np.array([e.w, e.x, e.y, e.z]), hq.shape))))

def skin_opaca():
    """turns off the light that goes through skin and cloth. Use it when a strong light is closer than about 30 cm to the person."""
    for ma in bpy.data.materials:
        for no in (ma.node_tree.nodes if ma.node_tree else ()):
            if no.type == 'BSDF_PRINCIPLED':
                e = no.inputs['Subsurface Weight']; [ma.node_tree.links.remove(k) for k in list(e.links)]; e.default_value = 0.
