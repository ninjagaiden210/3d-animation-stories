"""An old-style diver rises from the water in front of someone trapped in an air pocket. They get startled and then receive the food."""
import bpy, math, numpy as np
import base as B, mesh as M, stage as PL, recorder as G, body as CO
import water as AG, pocket as BO, props as CS, person as PS
from body import HAND
C = B.keyed

def build(X, rise=None, ve=None, give=None, color=('#8a6148', '#3f2a20'), candle=True):
    t, sg = X['t'], X['sec']; never = t[-1] + 99; q0 = sg(rise) if rise is not None else t[0] - 3; q1 = sg(ve) if ve is not None else never; q2 = sg(give) if give is not None else never
    out = B.spring(C(t, (q0 - .55, 0), (q0 + 1.15, 1, 'arrive')), 1.7, .8); mx, my = -.36, -.36; vz = np.clip(np.gradient(out) * B.FPS, 0, 2); BO.scenery(t, color, True, (mx, my), .25 + 1.1 * vz + .30 * (out > .02))
    # diver
    D, cap, bor = CS.diver(); c = CO.Body(t, 'm_idle_breathe_01', 1., .8); c.calms(['Spine', 'Spine1', 'Spine2', 'Neck', 'Head'], .8); becomes = B.spring(C(t, (q2 - .5, 66), (q2 + .5, 106)), 1.6, .9); z = -1.98 + .95 * out + .008 * B.noise(t, .5, 9)
    c.root(np.stack([mx + 0 * t, my + 0 * t, z], -1), PS.turn(np.radians(becomes))); ab = B.spring(C(t, (q2 - .2, 0), (q2 + .7, 1)), 1.6, .9); c.add_on('Spine', pitch=-4 + 2 * B.noise(t, .25, 3) - 5 * ab, roll=2.4 * np.sin(t * 1.3)); c.fk(); fr = c.dir((0, -1, 0)); la = c.dir((1, 0, 0)); w = B.spring(C(t, (q2 - .55, 0), (q2 - .25, 1)), 4, .9)
    low = c.bone('R UpperArm') + fr * .16 - la * .10 + np.array([0, 0, -.55]); high = c.bone('R UpperArm') + fr * .50 + la * .12 + np.array([0, 0, .30]); e = B.spring(C(t, (q2 - .45, 0), (q2 + .65, 1, 'arrive')), 2.2, .8)[:, None]; aim = low * (1 - e) + high * e; c.hand('R', aim, w, -la * .6 + np.array([0, 0, -1.]), c.palm('R', fr + np.array([0, 0, -.15]), np.array([0, 0, -1.]) + la * .2)); c.fingers('R', HAND['handle'], 1); c.fingers('L', HAND['released']); CS.put_diver(D, cap, c, bor)
    # the trapped person
    su = B.spring(C(t, (q1 - .05, 0), (q1 + .2, 1), (q1 + 1.3, .85), (q2 - .1, .8), (q2 + .8, .08)), 5, .7); re = B.spring(C(t, (q1, 0), (q1 + .4, 1), (q2 + .1, .9), (q2 + .9, -.42)), 2.6, .8); rec = B.spring(C(t, (q2 + .30, 0), (q2 + .95, 1)), 3.2, .85); PM = {}
    if q2 < never - 1: mm = CS.lunchbox(); pm = PS.in_hand(mm, c, 'R', .85, .034); PM['p'] = PS.point_da_hand(c, 'R', .85, .034); G.record(mm, 'rotation_quaternion', B.qm(PS.turn(np.radians(becomes) + .3), B.qa((1, 0, 0), .12 * np.sin(t * 5.1) * np.exp(-np.maximum(t - q2 - .6, 0) * 1.5) * e[:, 0])))
    def hands(c2, fr, la, re, su, r):
        omb = c2.bone('R UpperArm'); support = omb + np.array([.16, .22, -.40])
        if PM: g = rec[:, None]; aim = support * (1 - g) + (PM['p'] + np.array([.060, .115, -.150])) * g; c2.hand('R', B.spring(aim, 4, .9), 1., (.2, .8, -.8), c2.palm('R', np.broadcast_to(np.array([.5, .5, -.6]), (len(t), 3)) * (1 - g) + np.array([-.55, -.70, -.05]) * g, np.array([0, 0, -1.]) * (1 - g) + np.array([-.55, -.45, .25]) * g)); c2.fingers('R', HAND['released'])
        else: c2.hand('R', support, 1., (.6, .6, -.2), c2.palm('R', (.5, .5, -.6), (0, 0, -1))); c2.fingers('R', HAND['opened'])
        ml = c2.bone('L UpperArm') + fr * (.40 - .08 * re)[:, None] + np.array([0, 0, -.23]) + la * .07 + (la * .16 - fr * .10 + np.array([0, 0, .10])) * rec[:, None]; c2.hand('L', B.spring(ml, 4, .8), 1., np.array([0, 0, -1.]) + la * .5, c2.palm('L', -la * .3 + fr * .6 + np.array([0, 0, .5]), -la * 1. - fr * .1)); c2.fingers('L', HAND['handle'])
    P, c2, F, ol, d = BO.survivor(t, su, re, (C(t, (q0 - .35, 26), (q0 + .1, -8), (q2 + .1, -8), (q2 + .5, -2)), C(t, (q0 - .35, 4), (q0 + .15, -24), (q0 + 1.1, -14), (q2 - .1, -13), (q2 + .3, -20), (q2 + .8, -20), (q2 + 1.2, -4))), hands); so = rec * .9; F['MouthSmile'] = F.get('MouthSmile', 0) + .75 * so; F['MouthFrown'] = F.get('MouthFrown', 0) * (1 - so); F['CheekSquint'] = .4 * so; F['JawOpen'] = F.get('JawOpen', 0) + .26 * su; F['EyeWide'] = np.minimum(1.1, F.get('EyeWide', 0) + .25 * su); F['BrowInnerUp'] = F.get('BrowInnerUp', 0) + .15 * su
    if PM: print('REACH of the lunchbox (m):', round(float(np.linalg.norm(c2.bone('R Hand') - (PM['p'] + np.array([.060, .115, -.150])), axis=1)[-4]), 3))
    PS.put(P, c2, F, ol); PS.grime(.75)
    if candle: CS.candle(PS.point_da_hand(c2, 'L', .9, 0) + np.array([0, 0, -.03]), t)
    AG.drips(t, c.hold('Spine2', (0, 0, 1.62)), 46, q0 + .1, q0 + 2.6, radius=.0028); AG.spatter(t, q0 - .15, (mx, my, 0), 46, .75)
