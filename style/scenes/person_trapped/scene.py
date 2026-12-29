"""One person alone in an air pocket, sitting on a rock ledge, knocking on the rock to be heard."""
import bpy, math, numpy as np
import base as B, mesh as M, stage as PL, recorder as G, body as CO
import water as AG, grotto as GR, pocket as BO, props as CS, person as PS
C = B.keyed

def build(X, hits=(), listen=None, flooding=True, color=('#8a6148', '#3f2a20')):
    t, sg = X['t'], X['sec']; q = [sg(v) for v in hits]; mat = BO.scenery(t, color, flooding, (.1, -.6), .22); k = len(t) // 2
    aim = lambda c, fr, la: c.bone('R UpperArm')[k] - la * .34 + fr * .20 + np.array([0, 0, .14]); mf, g = PS.hits(t, q, aim); end = q[-1] if q else t[-1]; es = sg(listen) if listen is not None else t[-1] + 9
    P, c, F, ol, d = BO.survivor(t, 0., B.spring(C(t, (es, 0), (es + .4, .35)), 3, .8), (C(t, (t[0], -26), (es, -26), (es + .35, 6)), C(t, (t[0], 6), (es, 4), (es + .35, 26))), mf); F['EyeWide'] = F.get('EyeWide', 0) + .35 * B.sm(es, es + .4, t); PS.put(P, c, F, ol); PS.grime(.75)
    pa = aim(c, d['front'], d['side']); b = M.stone('corner', (.80, .95, 1.7), 31, mat, 6, .45); b.location = pa - d['side'] * .40 + np.array([0, 0, -.15]); bpy.context.view_layer.update()
    import mathutils; o = mathutils.Vector(pa + d['side'] * .6) - b.location; h = b.ray_cast(o, mathutils.Vector(-d['side'])); b.location = np.array(b.location) + (pa - (np.array(h[1]) + np.array(b.location))) if h[0] else b.location  # brings the stone to the point of the knock
    s = M.stone('stone_da_hand', (.120, .098, .088), 5, GR.rock('stone_hand', color=('#d9cbb4', '#a8967e')), 4, .5); PS.in_hand(s, c, 'R', 1.05, .040); CS.candle((.86, .10, BO.SEAT - .03), t, 17, 1.25)
    PL.light('AREA', (-.75, -1.05, 1.25), (.32, .05, 1.10), 15, .45, (1, .74, .48)); PL.light('AREA', (-.55, -.95, 1.5), tuple(pa), 7, .3, (1, .78, .55))  # lights the face and the knocking hand
    r = np.random.default_rng(4); m = GR.rock('chip', color=('#a08a74', '#5b4a3c'))
    for i, x in enumerate(q):  # chips and dust at each knock
        for j in range(5): v = np.array(d['side']) * r.uniform(.3, 1.0) + np.array([r.normal() * .3, r.normal() * .3, r.uniform(-.1, .9)]); dt = np.maximum(t - x, 0); p = pa + v * dt[:, None]; p[:, 2] -= 4.9 * dt ** 2; o = M.stone('chip', (.012, .010, .008), i * 9 + j, m, 1, .6); G.record(o, 'location', p); G.ve(o, (t >= x) & (p[:, 2] > .02))
    AG.drips(t, (-.3, -.2, 2.0), 7, t[0], t[-1], go=.5)
