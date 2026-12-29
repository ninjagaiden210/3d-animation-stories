# Body: real motion capture underneath, intention on top, contact by IK on arm and leg, in any position in the world (standing, lying, walking). One value per frame.
import numpy as np, math, os
import base as B
from base import qm, qc, qv, qa, nz, mixing, between, keyed
P = os.path.join(os.path.dirname(__file__), 'assets', 'mov') + '/'; E = np.load(P + 'skeleton.npz'); NAMES = [str(n) for n in E['names']]; PARENT = [int(p) for p in E['parent']]; I = {n.replace('Bip01 ', ''): i for i, n in enumerate(NAMES)}; REP_R, REP_P = E['rot'], E['pos']; NB = len(NAMES)
OF = np.array([REP_P[k] if PARENT[k] < 0 else qv(qc(REP_R[PARENT[k]]), REP_P[k] - REP_P[PARENT[k]]) for k in range(NB)])
CHILDREN = {k: [j for j in range(NB) if j != k and (lambda f: f(f, j))(lambda f, x: x >= 0 and (x == k or f(f, PARENT[x])))] for k in range(NB)}
def clip_of(name, sec, seam=.6):  # capture at any instant, looping: the end blends into the part before the start. seam=0 for a step that is already a cycle
    c = np.load(P + name + '.npz'); R, X = c['rot'], c['pos']; n = len(R); m = int(min(seam * 30, n // 3)); L = n - 1 - m; g = np.asarray(sec, float) * 30 % L
    def em(f): i = np.clip(f.astype(int), 0, n - 2); u = f - i; return mixing(R[i], R[i + 1], np.repeat(u[:, None], NB, 1)), X[i] * (1 - u[:, None]) + X[i + 1] * u[:, None]
    A, a = em(g + m)
    if m:
        w = np.clip((g - (L - m)) / m, 0, 1); w = w * w * (3 - 2 * w); D, d = em(np.clip(g - (L - m), 0, m)); k = w > 0; A = np.where(k[:, None, None], mixing(A, D, np.repeat(w[:, None], NB, 1)), A); a = np.where(k[:, None], a * (1 - w[:, None]) + d * w[:, None], a)
    return A, a
class Body:
    """Local coordinates of the character: standing, front = -Y. s.R/s.P come out in the WORLD, with the root already applied."""
    def __init__(s, t, name='m_idle_neutral_01', beginning=0., vel=1., source=None, seam=.6, root_p=(0, 0, 0), root_q=(1, 0, 0, 0)):
        s.t = t; s.n = len(t); s.G, s.quad = clip_of(name, t * vel + beginning if source is None else source, seam); s._local(); s.ad = {}; s.root(root_p, root_q)
    def _local(s): s.L = np.stack([s.G[:, k] if PARENT[k] < 0 else qm(qc(s.G[:, PARENT[k]]), s.G[:, k]) for k in range(NB)], 1)
    def root(s, p, q): s.rp = np.broadcast_to(np.asarray(p, float), (s.n, 3)).copy(); s.rq = B.continuous(np.broadcast_to(np.asarray(q, float), (s.n, 4))); return s
    def join(s, other, w, bones=None):  # moves to another capture gradually
        w = np.broadcast_to(np.asarray(w, float), (s.n,)); ks = range(NB) if bones is None else sorted({k for n in bones for k in [I[n]] + CHILDREN[I[n]]})
        for k in ks: s.L[:, k] = mixing(s.L[:, k], other.L[:, k], w)
        if bones is None: s.quad = s.quad * (1 - w[:, None]) + other.quad * w[:, None]
        return s
    def calms(s, bones, w):  # pulls bones from the capture to the rest pose
        w = np.broadcast_to(np.asarray(w, float), (s.n,))
        for n in bones: k = I[n]; rel = REP_R[k] if PARENT[k] < 0 else qm(qc(REP_R[PARENT[k]]), REP_R[k]); s.L[:, k] = mixing(s.L[:, k], np.broadcast_to(rel, (s.n, 4)), w)
        if 'Pelvis' in bones: s.quad = s.quad * (1 - w[:, None]) + REP_P[I['Pelvis']] * w[:, None]
        return s
    def add_on(s, bone, pitch=0, yaw=0, roll=0):  # degrees, axes of the character: pitch + = backwards, yaw + = to their left, roll + = tips to their right
        p, y, r = (np.radians(np.broadcast_to(np.asarray(v, float), (s.n,))) for v in (pitch, yaw, roll)); q = qm(qa((0, 0, 1), y), qm(qa((-1, 0, 0), p), qa((0, 1, 0), r))); s.ad[bone] = qm(q, s.ad[bone]) if bone in s.ad else q; return s
    def fk(s):
        G = np.empty_like(s.L); X = np.empty((s.n, NB, 3)); loose = {I['L Clavicle']: 'Neck', I['R Clavicle']: 'Neck', I['L Thigh']: 'Spine', I['R Thigh']: 'Spine'}
        for k in range(NB):
            p = PARENT[k]
            if p < 0: G[:, k] = s.L[:, k]; X[:, k] = s.quad
            else: G[:, k] = qm(G[:, p], s.L[:, k]); X[:, k] = X[:, p] + qv(G[:, p], np.broadcast_to(OF[k], (s.n, 3)))
            if k in loose and loose[k] in s.ad: a = s.ad[loose[k]]; G[:, k] = qm(qc(a), G[:, k]); X[:, k] = X[:, p] + qv(qc(a), X[:, k] - X[:, p])  # the clavicle is a child of the neck, the thigh is a child of the spine
            n = NAMES[k].replace('Bip01 ', '')
            if n in s.ad: G[:, k] = qm(s.ad[n], G[:, k])
        s.R = qm(s.rq[:, None], G); s.P = s.rp[:, None] + qv(s.rq[:, None], X); return s
    # ---------- world ----------
    def world(s, p): return s.rp + qv(s.rq, np.broadcast_to(np.asarray(p, float), (s.n, 3)))  # point in character space to the world
    def dir(s, v): return qv(s.rq, np.broadcast_to(np.asarray(v, float), (s.n, 3)))
    def bone(s, n): return s.P[:, I[n]]
    def hold(s, n, p):  # point of the rest pose carried with the bone
        k = I[n]; q = qm(s.R[:, k], qc(REP_R[k])); return s.P[:, k] + qv(q, np.broadcast_to(np.asarray(p, float) - REP_P[k], (s.n, 3)))
    def head(s): return qm(s.R[:, I['Head']], qc(REP_R[I['Head']])), lambda p: s.hold('Head', p)
    def _move(s, h, Rh, H1):  # turns and carries a bone with everything that hangs from it
        g = qm(Rh, qc(s.R[:, h])); H0 = s.P[:, h].copy()
        for k in CHILDREN[h]: s.P[:, k] = H1 + qv(g, s.P[:, k] - H0); s.R[:, k] = qm(g, s.R[:, k])
        s.R[:, h] = Rh; s.P[:, h] = H1
    def member(s, a, f, h, aim_p, w, pole, aim_q=None, stretch=.995):  # 2-bone IK in the world. pole = direction (world) the bend points to
        a, f, h = I[a], I[f], I[h]; w = np.broadcast_to(np.asarray(w, float), (s.n,)); W = w[:, None]; aim_p = np.broadcast_to(np.asarray(aim_p, float), (s.n, 3)); S0, F0, H0 = s.P[:, a].copy(), s.P[:, f].copy(), s.P[:, h].copy(); l1, l2 = np.linalg.norm(OF[f]), np.linalg.norm(OF[h])
        d = H0 * (1 - W) + aim_p * W - S0; D = np.clip(np.linalg.norm(d, axis=1, keepdims=True), abs(l1 - l2) + .02, (l1 + l2) * stretch); u = nz(d); old = nz(F0 - S0 - ((F0 - S0) * u).sum(1, keepdims=True) * u); c = np.broadcast_to(np.asarray(pole, float), d.shape); new = nz(c - (c * u).sum(1, keepdims=True) * u); pol = nz(old * (1 - W) + new * W)
        ca = np.clip((l1 ** 2 + D ** 2 - l2 ** 2) / (2 * l1 * D), -1, 1); F1 = S0 + u * ca * l1 + pol * np.sqrt(1 - ca ** 2) * l1; H1 = S0 + u * D; q1 = between(F0 - S0, F1 - S0); Ra = qm(q1, s.R[:, a]); Rh0 = s.R[:, h].copy(); s._move(a, Ra, S0); v = s.P[:, h] - s.P[:, f]; q2 = between(v, H1 - F1); s._move(f, qm(q2, s.R[:, f]), F1)
        s._move(h, mixing(s.R[:, h] if aim_q is None else Rh0, s.R[:, h] if aim_q is None else np.broadcast_to(aim_q, (s.n, 4)), w), s.P[:, h].copy()); return s
    def hand(s, l, p, w, pole, q=None): return s.member(l + ' UpperArm', l + ' Forearm', l + ' Hand', p, w, pole, q)
    def foot(s, l, p, w, pole, q=None): return s.member(l + ' Thigh', l + ' Calf', l + ' Foot', p, w, pole, q)
    def palm(s, l, fingers, palm):  # rotation of the hand (world) so that the fingers point to 'fingers' and the palm faces 'palm'
        fl = nz(OF[I[l + ' Finger2']]); tl = OF[I[l + ' Finger0']]; tl = nz(tl - (tl @ fl) * fl); nl = np.cross(fl, tl) * (-1 if l == 'R' else 1)  # nl: side the fingers bend to, the palm on the axis of the hand
        fw = nz(np.broadcast_to(np.asarray(fingers, float), (s.n, 3))); pw = np.broadcast_to(np.asarray(palm, float), (s.n, 3)); return B.m2q(B.base(fw, pw) @ B.base(fl, nl).T)
    def fingers(s, l, pose, w=1.):  # {'Finger1': (bend, spread)} in radians
        w = np.broadcast_to(np.asarray(w, float), (s.n,)); h = I[l + ' Hand']
        for k in range(5):
            parent = h
            for j in ('', '1', '2'):
                n = f'Finger{k}{j}'; i = I[f'{l} {n}']; d, ab = pose.get(n, (0, 0)); rel = qm(qc(REP_R[parent]), REP_R[i]); aim = qm(qm(np.broadcast_to(rel, (s.n, 4)), qa((0, 0, 1), np.broadcast_to(np.asarray(d, float), (s.n,)))), qa((0, 1, 0), np.broadcast_to(np.asarray(ab, float), (s.n,)))); s.R[:, i] = qm(s.R[:, parent], mixing(s.L[:, i], aim, w)); s.P[:, i] = s.P[:, parent] + qv(s.R[:, parent], np.broadcast_to(OF[i], (s.n, 3))); parent = i
        return s
    def base_blender(s):  # matrix_basis of each bone; the root goes on the object
        G = qm(qc(s.rq)[:, None], s.R); X = qv(qc(s.rq)[:, None], s.P - s.rp[:, None]); o, loc = {}, {}
        for k, n in enumerate(NAMES):
            p = PARENT[k]; rel = REP_R[k] if p < 0 else qm(qc(REP_R[p]), REP_R[k]); o[n] = B.continuous(qm(qc(rel), G[:, k] if p < 0 else qm(qc(G[:, p]), G[:, k])))
            if p < 0: loc[n] = qv(qc(REP_R[k]), X[:, k] - REP_P[k])
            else:
                d = qv(qc(G[:, p]), X[:, k] - X[:, p]) - OF[k]
                if abs(d).max() > 2e-4: loc[n] = qv(qc(rel), d)
        return o, loc
HAND = dict(  # hand poses
    released={f'Finger{k}{j}': (v, 0) for k in range(1, 5) for j, v in (('', .30 + .05 * k), ('1', .35), ('2', .2))} | {'Finger0': (.1, .1), 'Finger01': (.2, 0), 'Finger02': (.15, 0)},
    opened={f'Finger{k}{j}': (v, 0) for k in range(1, 5) for j, v in (('', .02), ('1', .08), ('2', .05))} | {'Finger0': (-.1, 0), 'Finger01': (0, 0), 'Finger02': (0, 0)},
    claw={f'Finger{k}{j}': (v, 0) for k in range(1, 5) for j, v in (('', .25), ('1', .75), ('2', .55))} | {'Finger0': (.1, 0), 'Finger01': (.35, 0), 'Finger02': (.3, 0)},
    fist={f'Finger{k}{j}': (v, 0) for k in range(1, 5) for j, v in (('', 1.15), ('1', 1.45), ('2', .9))} | {'Finger0': (.45, .1), 'Finger01': (.5, 0), 'Finger02': (.6, 0)},
    handle={f'Finger{k}{j}': (v, 0) for k in range(1, 5) for j, v in (('', .85), ('1', 1.2), ('2', .75))} | {'Finger0': (.4, .1), 'Finger01': (.45, 0), 'Finger02': (.45, 0)})
# ---------- face and eyes ----------
def gaze(t, seed=3, amp=1.):  # irregular jumps in degrees: (yaw, pitch)
    r = np.random.default_rng(seed); y = np.zeros((len(t), 2)); q = t[0]
    while q < t[-1]: d = np.clip(r.lognormal(-.45, .6), .2, 1.8); y[(t >= q) & (t < q + d)] = r.normal(size=2) * np.array([2.2, 1.3]) * amp; q += d
    return y
def blinks(t, when):
    y = np.zeros(len(t))
    for q in when: y = np.maximum(y, keyed(t, (q - .001, 0), (q + .075, 1, 'arrive'), (q + .125, 1), (q + .29, .10, 'arrive'), (q + .55, 0)))
    return y
def hours_since_blink(t, seed, media=3.2):
    r = np.random.default_rng(seed); q = t[0] + r.uniform(.3, media); l = []
    while q < t[-1]: l.append(q); q += np.clip(r.lognormal(math.log(media), .45), 1.0, 7)
    return l
def asymmetry(F, t):  # {channel: values}: the left side lags one frame and comes a little weaker
    R = {}; middle = ('JawOpen', 'JawForward', 'MouthClose', 'BrowInnerUp', 'CheekPuff', 'MouthPucker', 'MouthFunnel', 'MouthRollLower', 'MouthRollUpper')
    for k, v in F.items():
        if k in middle or k.endswith(('Left', 'Right')): R[k] = v
        else: R[k + 'Right'] = v; R[k + 'Left'] = np.interp(t - (1 / B.FPS if 'Blink' not in k else .012), t, v) * (1 if 'Blink' in k else .92)
    return R
