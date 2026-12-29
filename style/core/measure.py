"""Each person with their own skeleton. The engine knows a single body (a grown man); other bodies come in here with
their own proportions, without changing anything for the men.

Pose math happens in a body 1.80 m tall (the "person size"); on the way to the scene everything shrinks
together. Whoever writes a scene passes WORLD measures, in meters, and the parameter who=P. Inside the 'hands' functions
the measures are those of the body: use to_body(c, point) to bring a point of the world there."""
import contextlib, functools, inspect, numpy as np
import base as B, body as CO

HEIGHT = 1.80
class Skeleton:
    def __init__(s, arm):  # reads the model's own rest pose
        M = np.array(arm.matrix_world); Q = arm.matrix_world.to_quaternion(); R, P = [], []
        for k, n in enumerate(CO.NAMES):
            b = arm.data.bones.get(n)
            if b is None: R.append(CO.REP_R[k]); P.append(CO.REP_P[k]); continue
            q = Q @ b.matrix_local.to_quaternion(); R.append((q.w, q.x, q.y, q.z)); P.append(M[:3, :3] @ np.array(b.head_local) + M[:3, 3])
        s.R, s.P = np.array(R), np.array(P); s.OF = np.array([s.P[k] if CO.PARENT[k] < 0 else B.qv(B.qc(s.R[CO.PARENT[k]]), s.P[k] - s.P[CO.PARENT[k]]) for k in range(CO.NB)])
_CURRENT = [None]

@contextlib.contextmanager
def como(e):
    """inside this block the engine uses the skeleton e"""
    if e is None: yield; return
    before = (CO.REP_R, CO.REP_P, CO.OF, _CURRENT[0]); CO.REP_R, CO.REP_P, CO.OF, _CURRENT[0] = e.R, e.P, e.OF, e
    try: yield
    finally: CO.REP_R, CO.REP_P, CO.OF, _CURRENT[0] = before

def _swap(name, f):
    @functools.wraps(f)
    def g(s, *a, **k):
        e = s.__dict__.get('skel') or _CURRENT[0]
        if e is None: return f(s, *a, **k)
        s.skel = e; p0 = _DEFAULT[1]
        with como(e):
            if name != '__init__': return f(s, *a, **k)
            r = {}; real = CO.clip_of
            def clip_of(*x, **y): A, q = real(*x, **y); i = CO.I['Pelvis']; return A, e.P[i] + (q - p0[i]) * (e.P[i][2] / p0[i][2])  # the hips go up and down at the height of this person
            CO.clip_of = clip_of
            try: return f(s, *a, **k)
            finally: CO.clip_of = real
    g._measure = True; return g
_DEFAULT = (CO.REP_R, CO.REP_P, CO.OF)
for _n, _f in list(vars(CO.Body).items()):
    if inspect.isfunction(_f) and not getattr(_f, '_measure', False): setattr(CO.Body, _n, _swap(_n, _f))

def scale(c): return getattr(c, 'scale', 1.)
def to_body(c, p): return np.asarray(p, float) / scale(c)   # point of the world -> body measures
def no_world(c, p): return np.asarray(p, float) * scale(c)   # the opposite

def measures(*dist):
    """for pose functions: accepts who=P and converts the arguments that are distances"""
    def dec(f):
        S = inspect.signature(f)
        @functools.wraps(f)
        def g(*a, who=None, **k):
            e = who.get('scale', 1.) if who else 1.; skel = who.get('skel') if who else None
            if skel is None: return f(*a, **k)
            b = S.bind(*a, **k); A = b.arguments
            for d in dist:
                if A.get(d) is None: continue
                if callable(A[d]): h = A[d]; A[d] = lambda x, y, h=h: h(np.asarray(x) * e, np.asarray(y) * e) / e
                else: A[d] = np.asarray(A[d], float) / e if np.ndim(A[d]) else A[d] / e
            if 'hands' in A and A['hands']:
                m = A['hands']
                def hands(c, *x): c.scale = e; return m(c, *x)
                A['hands'] = hands
            with como(skel): r = f(*b.args, **b.kwargs)
            r[0].scale = e
            if 'pos' in r[-1]: r[-1]['pos'] = r[-1]['pos'] * e
            return r
        return g
    return dec
