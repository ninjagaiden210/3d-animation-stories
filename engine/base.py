# Common math of the engine: film time, curves, quaternions in batches and noise. Nothing here knows a specific film.
import numpy as np, math
FPS = 30
def use_fps(f): global FPS; FPS = f
# ---------- quaternions (w, x, y, z) in batches ----------
def qm(a, b): a, b = np.broadcast_arrays(a, b); w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0); return np.stack([w*W-x*X-y*Y-z*Z, w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W], -1)
def qc(a): return a * np.array([1, -1, -1, -1.0])
def qv(q, v): v = np.asarray(v, float); t = 2 * np.cross(q[..., 1:], v); return v + q[..., :1] * t + np.cross(q[..., 1:], t)
def qa(axis, ang): axis = np.asarray(axis, float); ang = np.asarray(ang, float)[..., None] / 2; return np.concatenate([np.cos(ang), np.sin(ang) * axis], -1)
def nz(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def mixing(a, b, w):
    w = np.asarray(w)[..., None]; d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.clip(abs(d), 0, 1); th = np.arccos(d); s = np.sin(th); k = s > 1e-4; s = np.where(k, s, 1)
    return nz(np.where(k, np.sin((1 - w) * th) / s, 1 - w) * a + np.where(k, np.sin(w * th) / s, w) * b)
def between(u, v): u, v = nz(u), nz(v); c = np.cross(u, v); return nz(np.concatenate([1 + (u * v).sum(-1, keepdims=True), c], -1))
def base(x, y): x = nz(x); y = nz(y - (y * x).sum(-1, keepdims=True) * x); return np.stack([x, y, np.cross(x, y)], -1)
def m2q(M):
    M = np.asarray(M, float); t = M[..., 0, 0] + M[..., 1, 1] + M[..., 2, 2]; q = np.stack([1 + t, M[..., 2, 1] - M[..., 1, 2], M[..., 0, 2] - M[..., 2, 0], M[..., 1, 0] - M[..., 0, 1]], -1); alt = []
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        z = np.zeros(M.shape[:-2] + (4,)); z[..., 0] = M[..., c, b] - M[..., b, c]; z[..., 1 + a] = 1 + M[..., a, a] - M[..., b, b] - M[..., c, c]; z[..., 1 + b] = M[..., b, a] + M[..., a, b]; z[..., 1 + c] = M[..., a, c] + M[..., c, a]; alt.append(z)
    T = np.stack([q] + alt, -2); k = np.linalg.norm(T, axis=-1).argmax(-1); return nz(np.take_along_axis(T, k[..., None, None], -2)[..., 0, :])
def continuous(q):  # avoids the sign jump between frames
    q = np.array(q)
    for i in range(1, len(q)):
        if (q[i] * q[i - 1]).sum() < 0: q[i] = -q[i]
    return q
# ---------- curves ----------
def keyed(t, *k, curve='easing'):  # k = (time, value[, curve])
    k = sorted(k, key=lambda a: a[0]); y = np.full(np.shape(t), float(k[0][1]))
    for a, b in zip(k, k[1:]):
        u = np.clip((t - a[0]) / max(b[0] - a[0], 1e-6), 0, 1); c = b[2] if len(b) > 2 else curve
        e = u*u*(3-2*u) if c == 'easing' else 1-(1-u)**3 if c == 'arrive' else u**3 if c == 'out' else u if c == 'straight' else 1-(1-u)**5
        y = np.where(t >= a[0], a[1] + (b[1] - a[1]) * e, y)
    return np.where(t >= k[-1][0], k[-1][1], y)
def keyed_v(t, *k, curve='easing'): return np.stack([keyed(t, *[(a[0], a[1][j], *a[2:]) for a in k], curve=curve) for j in range(len(k[0][1]))], -1)
def spring(y, freq=4., damping=.75, sub=8):  # follows the aim with mass: lags, overshoots a little and settles
    y = np.asarray(y, float); x, v, o = y[0], 0 * y[0], np.empty_like(y); w = 2 * math.pi * freq; h = 1 / FPS / sub
    for i in range(len(y)):
        a = y[i - 1] if i else y[0]
        for j in range(sub): aim = a + (y[i] - a) * (j + 1) / sub; v = v + h * (w * w * (aim - x) - 2 * damping * w * v); x = x + h * v
        o[i] = x
    return o
def noise(t, freq, seed, octaves=3):  # irregular shake, deviation 1
    r = np.random.default_rng(seed); y = 0
    for o in range(octaves): f = freq * 1.9 ** o; y = y + sum(np.sin(2 * math.pi * f * r.uniform(.6, 1.4) * t + r.uniform(0, 6.28)) for _ in range(4)) / 2.83 * .6 ** o
    return y / 1.25
def noise_v(t, freq, seed, n=3, octaves=3): return np.stack([noise(t, freq, seed + i, octaves) for i in range(n)], -1)
def sm(a, b, x): u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
# ---------- spatial noise (for rock, clay, earth) ----------
def _h(ix, iy, iz, s): n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + s * 1274126177) & 0x7fffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
def value3(P, s=0):
    P = np.asarray(P, float); I = np.floor(P).astype(np.int64); F = P - I; F = F * F * (3 - 2 * F); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): r = r + _h(I[..., 0] + dx, I[..., 1] + dy, I[..., 2] + dz, s) * (F[..., 0] if dx else 1 - F[..., 0]) * (F[..., 1] if dy else 1 - F[..., 1]) * (F[..., 2] if dz else 1 - F[..., 2])
    return r * 2 - 1
def fbm(P, octaves=4, s=0, gain=.5): a, y, f = 1., 0., 1.; P = np.asarray(P, float); return sum((gain ** o) * value3(P * 2.03 ** o + 17.3 * o, s + o) for o in range(octaves))
