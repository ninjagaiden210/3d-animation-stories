"""The earth cut in half: weather and mine tower on top; shaft, tunnels and air pocket below.
The same scene shows the water coming down, the flooded tunnel and whoever listens from above."""
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G, body as CO, cave as CV
import earth as TE, grotto as GR, person as PS, load as K
from body import HAND
C = B.keyed
# measures of the scene: change the shape of the hole here
SHAFT = (-.85, .85); HIGH = (-6.4, .4, -10.7, -8.75, .30); TUNNEL = (-7.6, .5, -16.3, -14.35, .30); POCKET = (-6.7, -4.1, -16.1, -11.75, .55)
HOLES = [(SHAFT[0], SHAFT[1], -17.4, .8, .12), HIGH, TUNNEL, POCKET, (-.5, 9.5, -6.4, -4.7, .3), (-.5, 9.5, -13.9, -12.1, .3)]
SIT, WATER_NO_POCKET = (-5.72, .55, -13.30), -13.86

def struts(x0, x1, z0, z1, step=1.75):
    md = TE.wood()
    for x in np.arange(x0, x1, step):
        L = [M.pipe('foot', [(x, .10, z0 - .05), (x + .03, .10, z1 + .02)], .075, md, 8), M.pipe('foot', [(x, 1.30, z0 - .05), (x + .03, 1.30, z1 + .02)], .075, md, 8), M.pipe('beam', [(x + .02, .0, z1), (x + .02, 1.42, z1 + .02)], .085, md, 8)]; M.merge('strut', L)

def build(X, rain=True, soil='outback', sky=None, fill=None, level=(-16.9, -14.6), full=False, hear=None, hits=None, flash=None, survivor=True, gold=1., tower=True, some=()):
    t, sg = X['t'], X['sec']; dt = t - t[0]; next(n for n in PL.S().world.node_tree.nodes if n.type == 'BACKGROUND').inputs[1].default_value = .50
    mat = TE.strata(soil, gold=gold); top = lambda x: TE.bumps(x, 0 * x); vert = X['vertical']; wid = 8.2 if vert else 14.
    TE.cut_at(mat, HOLES, (-wid, wid), -19.5, top, .030 if vert else .04)
    for z, x0, x1 in ((HIGH[2] + .12, HIGH[0] + .1, SHAFT[0] + .1), (TUNNEL[2] + .12, TUNNEL[0], SHAFT[1]), (-6.28, SHAFT[1] - .1, 9.3), (-13.78, SHAFT[1] - .1, 9.3)): TE.floor(mat, x0, x1, z, seed=int(abs(z) * 3))
    struts(-5.6, -1.2, HIGH[2] + .1, HIGH[3] - .10); struts(-3.6, -1.2, TUNNEL[2] + .1, TUNNEL[3] - .10); struts(1.6, 8.6, -6.3, -4.82); struts(1.6, 8.6, -13.8, -12.22)
    md, fe = TE.wood(), TE.iron()
    for z in np.arange(-1.0, -17, -1.9): M.merge('frame', [M.pipe('q', [(SHAFT[0] - .05, 1.25, z), (SHAFT[1] + .05, 1.25, z)], .06, md, 8), M.pipe('q', [(SHAFT[0] + .06, .08, z), (SHAFT[0] + .06, 1.3, z)], .055, md, 8), M.pipe('q', [(SHAFT[1] - .06, .08, z), (SHAFT[1] - .06, 1.3, z)], .055, md, 8)])
    M.merge('ladder', [M.pipe('l', [(x, 1.02, .9), (x, 1.02, -16.6)], .028, md, 6) for x in (.36, .70)] + [M.pipe('d', [(.36, 1.0, z), (.70, 1.0, z)], .016, md, 5) for z in np.arange(.6, -16.5, -.32)]); M.pipe('handle', [(-.32, .8, 2.), (-.32, .8, -16.)], .014, fe, 6)
    for z, x0, x1 in ((TUNNEL[2] + .19, TUNNEL[0] + 1., SHAFT[1] - .1),): M.merge('rail', [M.pipe('t', [(x0, y, z), (x1, y, z)], .022, fe, 6) for y in (.38, .92)] + [M.box('d', (x, .65, z - .04), (.13, .85, .05), md, .008) for x in np.arange(x0, x1, .5)])
    # water
    q0 = sg(fill) if fill is not None else None; end_t = X.get('t_end', t[-1])
    if full: nv = -11.35 + .03 * np.sin(t * 1.3)
    elif q0 is not None: nv = C(t, (q0, level[0]), (max(end_t, q0 + 1), level[1]), curve='straight') + .03 * np.sin(t * 2.1)
    else: nv = None
    if nv is not None:
        TE.flooding(t, HOLES, nv, (-wid, wid), pocket_ceiling=(POCKET[1] + .22, WATER_NO_POCKET) if full else None, denso=.60 if full else .72)
        if full: TE.bubbles(t, (-7.2, .6, -16.1, -14.6), 46); TE.bubbles(t, (-.7, .7, -16.8, -11.6), 26, 6)
    if q0 is not None and not full:  # the water goes down the shaft and runs along the tunnel
        front = np.maximum(-.05 - 15.5 * np.maximum(t - q0, 0) * .72 - 2.2 * np.maximum(t - q0, 0) ** 2, nv); TE.gush(t, -.05, 1.15, .25, front, .16); TE.gush(t, .30, .55, .2, front, .34, .8, 5, 'gush2'); TE.foam(t, 0, 1.2, nv, .05, 60, enable=front <= nv + .05); TE.gush(t, SHAFT[1] + .02, .34, -6.10, np.maximum(-6.2 - np.maximum(t - q0 - .5, 0) * 7, nv), .12, .8, 7, 'gush3')
    # above
    TE.ground(soil, wet=1. if rain else 0., hole=(SHAFT[0] - .02, SHAFT[1] + .02, -1, 1.45)); r = np.random.default_rng(5); p_ = TE.SOLOS[soil]
    if tower: TE.mine_tower(t=t, spin=.0); TE.shed((4.4, 5.2, .02))
    TE.scatter(TE.shrub(1, p_['bush']), [(x, y) for x, y in zip(r.uniform(-18, 18, 260), .15 + 26 * r.random(260) ** 1.7) if not (abs(x) < 3.2 and y < 3.4) and not (2.3 < x < 6.5 and 3.4 < y < 7)], esc=(.5, 1.25)); av = TE.tree(3)
    TE.scatter(av, [(x, y) for x, y in zip(r.uniform(-45, 45, 60), 14 + 70 * r.random(60))] + [(-6.2, 8.5), (8.6, 11.)], esc=(.7, 1.15), seed=4)
    kind = sky or ('storm' if rain else 'day'); cs, fs = TE.sky(kind); sol = PL.light('SUN', (0, 0, 30), (11, 14, 12), fs * (1.5 if kind == 'storm' else 1), .06 if kind != 'storm' else .5, cs); PL.light('SUN', (0, 0, 30), (-13, 12, 20), .55 * fs, .4, (.55, .8, 1), shade=False)
    if rain: TE.rain(t, (-9, 9, -3.2, 14), 1300, base=-.05); TE.rain(t, (-6, 6, -5.6, -3.), 90, 12, base=.0); TE.drips_no_ground(t, (-6, 6, .02, 6.), 240)
    if flash is not None:
        f = TE.lightning(t, sg(flash), (-21, 60, 36), (-17., 60, 2.5)); l = PL.light('SUN', (0, 0, 30), (-9, 20, 12), 0, .1, (.72, .86, 1)); PL.animate_strength(l, 7. * f); w = next(n for n in PL.S().world.node_tree.nodes if n.type == 'BACKGROUND'); G.record(PL.S().world.node_tree, f'nodes["{w.name}"].inputs[1].default_value', .5 + 1.2 * f)
    if fill is not None: PL.light('AREA', (-2.2, -6.5, -10.5), (-2.4, 0, -13.2), 420, 3.5, (.62, .82, 1))
    # the survivor in the air pocket
    if survivor:
        x, y, z = SIT; GR.ledge(mat, (x + .10, y + .42), z, (1.25, 1.1), 11); GR.ledge(mat, (x - .25, y - .12), z - .38, (.8, .7), 23); P = PS.person('survivor'); q = [sg(v) for v in (hits or ())]; shoulder = None
        aim = lambda c, fr, la: c.bone('R UpperArm')[len(t) // 2] - la * .30 + fr * .26 + np.array([0, 0, .16]); mf, _ = PS.hits(t, q, aim); c, F, ol, d = PS.sitting(t, (x, y), math.radians(24), z, z - .37, .1, 0., (0, 10), hands=mf, who=P); PS.put(P, c, F, ol); pa = aim(c, d['front'], d['side']); b = M.stone('ridge', (.55, .7, .8), 31, mat, 5, .5); b.scale = (1.5, 1.3, 1.6); b.location = pa - d['side'] * .42 + np.array([0, .10, 0]); s = M.stone('stone_da_hand', (.10, .08, .07), 5, GR.rock('stone_hand'), 4, .5); PS.in_hand(s, c, 'R', 1.05, .035)
        v, ch, L = CV.lantern('candle', .8); v.location = (x + .50, y + .02, z - .02); l = PL.light('POINT', (x + .30, y - .32, z + .42), None, 26, .05, (1, .58, .26)); PL.animate_strength(l, 34 * (1 + .1 * B.noise(t, 5, 3))); PL.light('AREA', (x + .2, -1.6, z + 1.0), (x, .6, z + .4), 20, .7, (1, .74, .5))
    if hear is not None:  # rescuer kneeling right above the pocket
        x, y, z = -4.45, .62, HIGH[2] + .13; P = PS.person('rescuer'); qo = sg(hear); inc = B.spring(C(t, (qo - .5, 22), (qo + .25, 40)), 2.5, .8)
        def hands(c, fr, la, re, su, r):
            c.hand('R', c.bone('L Calf') + fr * .02 - la * .035 + np.array([0, 0, .105]), 1., -la * 1. + np.array([0, 0, -.5]), c.palm('R', fr * .75 + la * .55 + np.array([0, 0, -.35]), np.array([0, 0, -1.]) - fr * .3)); c.fingers('R', HAND['released']); o = c.hold('Head', (.125, -.005, 1.665)); c.hand('L', o + la * .02 + np.array([0, 0, -.07]) + fr * .02, 1., la * 1. + np.array([0, 0, -.5]), c.palm('L', np.array([0, 0, 1.]) + fr * -.1, -la * .75 + fr * .55)); c.fingers('L', HAND['released'])
        c, F, ol, d = PS.kneeling(t, (x, y), math.radians(-62), z, inc, 14, (8, -10), hands=hands, who=P); PS.put(P, c, F, ol); PS.hat(P, c)
        v, ch, L = CV.lantern('lantern', 1.2); v.location = (x + 1.15, .42, z + .02); l = PL.light('POINT', (x + 1.1, .22, z + .32), None, 40, .03, (1, .58, .26)); PL.animate_strength(l, 42 * (1 + .1 * B.noise(t, 5, 8))); PL.light('AREA', (x + .4, -1.8, z + 1.2), (x, .6, z + .6), 26, .7, (1, .76, .52))
    PS.grime(.7)
