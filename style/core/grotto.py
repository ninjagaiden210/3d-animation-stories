"""Rock pocket: U-shaped wall with a ceiling, a ledge for the person and water below. Camera on the -y side."""
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G, cave as CV

def rock(name='rock_mina', color=('#8a6148', '#3f2a20'), wet=.75): return CV.rock(name, wet, color)

def pocket(mat, radius=(1.05, .95), high=2.6, bottom=-.9, seed=4, open_up=2.6, ceiling=True):
    s = np.linspace(0, 1, 260); z = np.linspace(0, 1, 210); S, Zz = np.meshgrid(s, z, indexing='ij'); a = math.pi * np.clip((S - .28) / .44, 0, 1)
    x = -radius[0] * np.cos(a); y = radius[1] * np.sin(a); y = np.where(S < .28, -(.28 - S) / .28 * open_up, np.where(S > .72, -(S - .72) / .28 * open_up, y)); h = bottom + (high - bottom) * np.clip(Zz / .80, 0, 1); close_up = B.sm(.62, 1., Zz) if ceiling else 0 * Zz
    P = np.stack([x * (1 - close_up), y * (1 - close_up) + (-.7 * close_up), h + .35 * np.sin(close_up * math.pi / 2)], -1); nrm = np.stack([-np.cos(a) * (1 - close_up), np.sin(a) * (1 - close_up), 1.2 * close_up], -1); nrm = B.nz(nrm)
    d = .30 * B.fbm(P * 1.25 + seed, 4, seed) + .10 * B.fbm(P * 4.2, 4, seed + 3) + .03 * B.fbm(P * 13, 3, seed + 5); bench = (np.round((P[..., 2] + .16 * B.fbm(P * .9, 2, 5)) * 4.2) / 4.2 - P[..., 2]) * .45 * (1 - close_up)
    P = P + nrm * (d + abs(bench))[..., None]; return M.grade('pocket', P, mat, becomes=True)

def ledge(mat, pos=(.55, .42), high=.42, size_of=(1.15, 1.0), seed=11):
    o = M.stone('ledge', (size_of[0], size_of[1], 1.5), seed, mat, 6, .45); M.apply(o, lambda v: np.c_[v[:, 0] * (1 + .25 * (v[:, 2] < 0)), v[:, 1], np.where(v[:, 2] > .30, .30 + (v[:, 2] - .30) * .10, v[:, 2]) + .02 * B.fbm(v * 5, 3, 2)]); top = max(w.co.z for w in o.data.vertices); o.location = (*pos, high - .335); return o
