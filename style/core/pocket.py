"""The air pocket from the inside: rock all around, a ledge, water and candlelight. Several scenes happen here."""
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G, body as CO
import water as AG, grotto as GR, person as PS, props as CS, load as K
from body import HAND
C = B.keyed; PLACE, TURN, SEAT, GROUND = (.50, .22), math.radians(-48), .40, .13

def scenery(t, color=('#8a6148', '#3f2a20'), flooding=True, center=(-.33, -.38), ring=0., frame=.22):
    next(n for n in PL.S().world.node_tree.nodes if n.type == 'BACKGROUND').inputs[1].default_value = frame; mat = GR.rock(color=color); GR.pocket(mat, (1.55, 1.45), 2.9); GR.ledge(mat, (.62, .42), SEAT); GR.ledge(mat, (.26, -.02), .10, (.70, .62), 23)
    if flooding: AG.reflection(); AG.surface(t, (-2.4, 2.4, -2.9, 1.9), 0., center, ring)
    else: GR.ledge(mat, (0, 0), .02, (4.5, 4.5), 41)
    PL.light('AREA', (-1.3, -1.7, 1.9), (-.3, -.3, .4), 34, .6, (.42, .78, 1)); PL.light('AREA', (-1.0, .75, 1.3), (-.33, -.3, .5), 34, .3, (.45, .82, 1)); PL.light('AREA', (.75, -1.9, 1.3), (.4, .2, .9), 14, .6, (1, .70, .46)); PL.light('AREA', (.2, 1.0, 2.2), (.1, .4, 0), 26, .5, (.40, .75, 1)); return mat

def survivor(t, startle=0., pull_back=0., look=(0., 0.), hands=None, seed=3):
    P = PS.person('survivor'); c, F, ol, d = PS.sitting(t, PLACE, TURN, SEAT - .035, GROUND - .018, startle, pull_back, look, seed, hands, who=P); return P, c, F, ol, d
