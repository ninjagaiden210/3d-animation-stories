"""Finds the scenes of the style. Each scene is a folder with scene.json and scene.py. Yours live in style/my_scenes and
replace an original that has the same name. Nothing here needs to change to add a new scene."""
import importlib.util, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in (os.path.join(HERE, 'my_scenes'), os.path.join(ROOT, 'engine'), os.path.join(HERE, 'core')):  # the last one goes first: a file of yours never replaces an engine file
    if p not in sys.path: sys.path.insert(0, p)
MODELS, TEX = os.path.join(HERE, 'models'), os.path.join(HERE, 'tex'); _done = {}

def cards(extras=()):
    F = {}
    for folder in (os.path.join(HERE, 'scenes'), os.path.join(HERE, 'my_scenes'), *extras):
        for n in sorted(os.listdir(folder)) if os.path.isdir(folder) else ():
            f = os.path.join(folder, n, 'scene.json')
            if os.path.exists(f) and os.path.exists(os.path.join(folder, n, 'scene.py')): F[n] = dict(json.load(open(f, encoding='utf-8')), name=n, folder=os.path.join(folder, n))
    return F

def _with_camera(build):
    """the scene can say where the subject ended up (X['offset']); camera keys with 'loose': 1 move along"""
    def f(X, **k):
        import person; person.CAST.clear(); person.CAST.update(X.get('F', {}).get('cast', {}))
        build(X, **k); d = X.get('offset')
        if 'follow' in X:  # moving subject: keys with 'follow': 1 move with it, whatever the duration
            d0 = d if d is not None else [0, 0, 0]; d = None
            for c in X['take']['camera']:
                w, e = c.get('loose', 0), [c.get('follow', 1) * v for v in X['follow'](X['sec'](c['t']))]; c['pos'] = [float(a + w * b + x) for a, b, x in zip(c['pos'], d0, e)]; c['aim'] = [float(a + w * b + x) for a, b, x in zip(c['aim'], d0, e)]
        if d is not None:
            for c in X['take']['camera']:
                w = c.get('loose', 0); c['pos'] = [float(a + w * b) for a, b in zip(c['pos'], d)]; c['aim'] = [float(a + w * b) for a, b in zip(c['aim'], d)]
    return f

def piece(name):
    if name not in _done:
        F = cards()
        if name not in F: raise AttributeError(name)
        s = importlib.util.spec_from_file_location('piece_' + name, os.path.join(F[name]['folder'], 'scene.py')); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); _done[name] = _with_camera(m.build)
    return _done[name]
