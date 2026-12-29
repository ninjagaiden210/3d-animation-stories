"""Commented EXAMPLE: a person standing outdoors looks up; on the marked word they flinch and cover their face.
To use it, copy the folder style/example to style/my_scenes/<scene_name>, then change scene.json and this file."""
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G, body as CO
import person as PS, earth as TE, props as CS
from body import HAND
C = B.keyed   # C(t, (second, value), (second, value)) = a smooth value over time

def build(X, startle=None, sky='afternoon'):
    # X['t'] = time of every frame (numpy array). X['sec']('cue') = second of a cue in scene.json. X['vertical'] = vertical film?
    t, sg = X['t'], X['sec']; q = sg(startle) if startle is not None else t[-1] + 99   # no cue: the flinch never happens

    # 1) light: a warm key light, and a cool one behind on the other side to separate the person
    color, strength = TE.sky(sky); PL.light('SUN', (0, 0, 20), (6, 9, 4), strength, .02, color)
    PL.light('AREA', (-2.4, -3.0, 2.6), (0, 0, 1.3), 120, 1.4, (1, .84, .66)); PL.light('AREA', (2.2, 2.4, 2.8), (0, 0, 1.4), 160, .8, (.62, .80, 1))

    # 2) place. The ground is uneven: read its height where the person stands
    alt = lambda x, y: .05 * B.fbm(np.stack([np.asarray(x, float) * .35, np.asarray(y, float) * .35, 0 * np.asarray(x, float)], -1), 4, 2)
    TE.ground('field', (-60, 60), (-8, 120), 0., None, 'ground', alt); z = float(alt(0., 0.))
    r = np.random.default_rng(4); TE.scatter(TE.tree(2, 6.), [(x, y) for x, y in zip(r.uniform(-26, 26, 16), r.uniform(14, 60, 16))], alt)
    TE.scatter(TE.shrub(1), [(x, y) for x, y in zip(r.uniform(-7, 7, 40), r.uniform(1.2, 16, 40)) if abs(x) > .8], alt)

    # 3) person. 'survivor' is the main character, 'rescuer' the one who helps. Always pass who=P
    P = PS.person('survivor'); s = B.spring(C(t, (q - .04, 0), (q + .16, 1), (q + 1.2, .75)), 4.5, .7)   # spring = rises fast, overshoots a little, settles
    look = (C(t, (t[0], -14), (q - .5, 10), (q + .1, 0)), C(t, (t[0], 6), (t[0] + .9, 24), (q, 26), (q + .3, -8)))   # degrees: (side, up +)
    def hands(c, front, side, t):   # body measures in meters. c.bone('Head') = where that bone is in every frame
        if q > t[-1]: return
        w = B.sm(q - .02, q + .22, t); aim = c.bone('Head') + front * .24 - side * .10 + np.array([0, 0, .06])
        c.hand('R', aim, w, -side * .8 + np.array([0, 0, -.6]), c.palm('R', side * .8 + np.array([0, 0, .6]), front)); c.fingers('R', HAND['opened'], w)
    c, F, ol, d = PS.standing(t, (0, 0), math.radians(12), z, look=look, lean=-9 * s, seed=4, hands=hands, who=P, EyeWide=.9 * s, BrowInnerUp=.7 * s, JawOpen=.45 * s, MouthFrown=.2 * s)
    PS.put(P, c, F, ol)

    # 4) how far camera keys with "loose": 1 move (here, down to the face of a shorter person)
    X['offset'] = [0, 0, z + 1.6 * (PS.scale(c) - 1)]
