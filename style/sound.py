"""The sounds of the style on top of the engine's sound box. python style/sound.py <film.json> <output folder>"""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine')); import sound as S
tt, noise, norm, put, real, db, TAU, rng = S.tt, S.noise, S.norm, S.put, S.real, S.db, S.TAU, S.rng
def _wave(d, rise=.2, down=.3): x = tt(d); return np.minimum(1, x / max(rise, .01)) * np.minimum(1, (d - x) / max(down, .01))
def rain(t, d=2., g=-20): put('sfx', t, np.stack([(noise(d, [(0, 5200), (1, 4600)], 1.2) + .5 * noise(d, [(0, 900), (1, 800)], 1.)) * _wave(d, .05, .6) for _ in (0, 1)], 1), g, 0, -20)
def thunder(t, g=-6, n=1): real(t + .05, f'rumble_thunder_0{n % 3}', g, 0, .9, -8, peak=False); put('sfx', t, noise(.5, [(0, 5200), (.2, 1500), (1, 200)], 1.4, [(0, 0), (.02, 1), (.2, .5), (1, 0)]), g - 3, -.3, -8)
def torrent(t, d=3., g=-13):
    x = tt(d); m = 1 + .25 * np.sin(TAU * 1.7 * x) * np.sin(TAU * .6 * x + 1); y = np.stack([(noise(d, [(0, 1900), (.4, 1000), (1, 620)], 1.3) + 1.1 * noise(d, [(0, 240), (1, 130)], 1.) + .35 * noise(d, [(0, 5000), (1, 3200)], .9)) * m for _ in (0, 1)], 1); put('sfx', t, y * _wave(d, .18, .35)[:, None], g, 0, -10); [real(t + u * d, f'splash_splash_0{k}', g - 5, (-.4, .4)[k % 2], .7, -10) for k, u in enumerate((.04, .22, .43, .66, .84))]
def _bubble(t, g, f, pan): x = tt(.11); put('sfx', t, np.sin(TAU * np.cumsum(f * (1 + 5 * x)) / S.SR) * np.exp(-x * 34) * np.minimum(1, x / .004), g, pan, -10)
def bubbling(t, d=1.5, g=-14): [_bubble(t + u, g + rng.uniform(-8, 0), rng.uniform(260, 780), rng.uniform(-.5, .5)) for u in np.sort(rng.uniform(0, max(.05, d - .1), int(d * 17)))]; put('sfx', t, noise(d, [(0, 190), (1, 260)], .9) * _wave(d), g - 5, 0, -12)
def water_rise(t, g=-10): real(t, 'splash_splash_02', g, -.15, .75, -8); real(t + .16, 'splash_splash_04', g - 4, .1, .9, -8); put('sfx', t - .05, noise(1.3, [(0, 420), (.3, 1700), (1, 2600)], 1.2, [(0, 0), (.15, 1), (.5, .4), (1, 0)]), g - 7, -.1, -10)
def helmet_air(t, g=-18): real(t, 'steam_hiss_01', g, -.2, .8, -12); put('sfx', t, noise(.8, [(0, 1300), (1, 2300)], .7, [(0, 0), (.3, 1), (1, 0)]), g - 3, -.2, -12)
def rock_knock(t, g=-10, pan=-.15): S.cobble(t, g, pan, 1450); S.cobble(t + .004, g - 3, pan, 900); x = tt(.16); put('sfx', t, np.sin(TAU * 170 * x) * np.exp(-x * 38), g - 2, pan, -6); put('sfx', t, noise(.05, [(0, 4200), (1, 1800)], 1., [(0, 1), (1, 0)]), g - 5, pan, -8)
def footsteps(t, d=2., g=-15, step=.56):
    k = 0
    while k * step < d - .1: q = t + k * step; p = (-.15, .15)[k % 2]; put('sfx', q, noise(.17, [(0, 1700), (.4, 900), (1, 500)], 1.2, [(0, 0), (.08, 1), (.35, .4), (1, 0)]), g, p, -20); real(q, f'thud_impactSoft_heavy_00{k % 5}', g - 3, p, .8, -20); k += 1
def _bell(t, g, f, pan=0., q=9., d=.5): x = tt(d); put('sfx', t, norm(sum(np.sin(TAU * f * r * x + i) * np.exp(-x * (q + 5 * i)) / (1 + .7 * i) for i, r in enumerate((1, 2.41, 3.9, 5.2)))) * np.minimum(1, x / .001) * .4, g, pan, -14)
def jingle(t, d=1.4, g=-15, n=None): [_bell(t + d * u, g + rng.uniform(-9, 0), rng.uniform(2300, 5200), rng.uniform(-.7, .7)) for u in np.sort(rng.random(n or int(26 * d)) ** .9)]; put('sfx', t, noise(d, [(0, 700), (.7, 2600), (1, 3800)], 1.1, [(0, 0), (.3, .5), (.8, 1), (1, 0)]), g - 3, np.array([-.4, .1, .5]), -14)
def tag_swing(t, d=1., g=-16): [_bell(t + u, g - 7 * u, 2750 + 60 * k, .05, 6, .8) for k, u in enumerate(np.arange(0, max(.1, d - .1), .31))]
def low_room(t, d=2., g=-27): put('sfx', t, noise(d, [(0, 140), (1, 170)], 1.) * _wave(d), g, 0, -20)
def startle(t, g=-12): x = tt(1.3); f = 58 + 6 * np.sin(TAU * 5 * x); y = np.tanh(2 * np.sin(TAU * np.cumsum(f) / S.SR)) * np.exp(-x * 3); put('sfx', t, y, g, 0, -8); put('music', t, norm(sum(np.sin(TAU * q * x * (1 + .004 * np.sin(TAU * 6 * x))) for q in (311, 330, 466, 494))) * np.exp(-x * 2.6) * np.minimum(1, x / .02) * .5, g - 3, 0, -8)
def scratching(t, g=-10, d=.32): put('sfx', t, noise(d, [(0, 2400), (.5, 3300), (1, 2700)], .7, [(0, 0), (.08, 1), (.4, .6), (.8, .9), (1, 0)]) * (1 + .5 * np.sin(TAU * 70 * tt(d))), g, .1, -10); S.cobble(t, g - 4, .1, 1900)
for n, f in list(globals().items()):
    if callable(f) and not n.startswith('_') and n not in ('norm', 'put', 'real', 'db', 'noise', 'tt'): setattr(S, n, f)
if __name__ == '__main__': S.main()
