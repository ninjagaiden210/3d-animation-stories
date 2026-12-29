"""Script reader: takes the sentences with their timing and returns the whole film (scenes, camera, sounds and warnings).
It uses no AI and nothing random: the same narration always gives the same film.
    python style/reader.py <narration folder> <film.json> [vertical|horizontal]
    python style/reader.py --text <script.json or .txt>      only shows the coverage, with estimated timing"""
import json, os, re, sys, unicodedata, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import load
UN = dict(zero=0, one=1, two=2, three=3, four=4, five=5, six=6, seven=7, eight=8, nine=9, ten=10, eleven=11, twelve=12, thirteen=13, fourteen=14, fifteen=15, sixteen=16, seventeen=17, eighteen=18, nineteen=19, twenty=20, thirty=30, forty=40, fifty=50, sixty=60, seventy=70, eighty=80, ninety=90)
TIMES = dict(hundred=100, thousand=1000, million=10 ** 6); JOINERS = {'and'}
def clean(w): w = unicodedata.normalize('NFD', w.lower().replace('\u2019', "'")); return re.sub(r"[^a-z0-9'\-]", '', ''.join(c for c in w if unicodedata.category(c) != 'Mn')).strip("'-")

def numbers(W):
    """[(value, first word, last word)] from a list of clean words"""
    R, i = [], 0
    def part(w):
        if re.fullmatch(r'\d+', w): return int(w)
        if w in UN: return UN[w]
        p = w.split('-'); return sum(UN[x] for x in p) if len(p) > 1 and all(x in UN for x in p) else None
    while i < len(W):
        j, tot, cur, seen, ult = i, 0, 0, False, i
        if W[i] == 'a' and i + 1 < len(W) and W[i + 1] in TIMES: cur, seen, j = 1, True, i + 1
        while j < len(W):
            v = part(W[j])
            if v is not None: cur += v; seen = True; ult = j
            elif W[j] in TIMES and seen: m = TIMES[W[j]]; cur = max(cur, 1) * m; seen = True; ult = j; (tot, cur) = (tot + cur, 0) if m >= 1000 else (tot, cur)
            elif seen and W[j] in JOINERS and j + 1 < len(W) and part(W[j + 1]) is not None: pass
            else: break
            j += 1
        if seen and ult >= i: R.append((tot + cur, i, ult)); i = ult + 1
        else: i += 1
    return R

class Pattern:
    """'flood*' = starts with flood; 'pocket of air' = words in a row"""
    def __init__(s, txt): s.p = [(clean(x.rstrip('*')), x.endswith('*')) for x in txt.split()]
    def find(s, W):
        for i in range(len(W) - len(s.p) + 1):
            if all((W[i + k].startswith(a) if b else W[i + k] == a) for k, (a, b) in enumerate(s.p)): return i
        return None
_P = {}
def find(txt, W):
    if txt not in _P: _P[txt] = Pattern(txt)
    return _P[txt].find(W)
def any_of(L, W): return next((i for i in sorted(k for k in (find(p, W) for p in L) if k is not None)), None)

# ---------- points ----------
def points(mo, W, H, nums):
    """how much a sentence asks for a moment. Strong counts 3, support counts 1 (up to 3). No strong word, no scene: when in doubt, do not show it."""
    if any(find(p, W) is not None for p in mo.get('no', ())): return 0
    for g in mo.get('needs_in_story', ()):
        if any_of(g, H) is None: return 0
    for g in mo.get('needs_in_sentence', ()):
        if any_of(g, W) is None: return 0
    n = mo.get('number'); pt = 0
    if n:
        k = [x for x in nums if x[0] >= n.get('minimum', 1) and (not n.get('near_word') or any(0 <= a < len(W) and any(Pattern(p).find([W[a]]) is not None for p in n['near_word']) for a in (x[1] - 1, x[2] + 1)))]
        if not k: return 0
        pt += n.get('worth', 0)
    f = sum(find(p, W) is not None for p in mo.get('strong', ())); pt += 3 * min(f, 2) if f else 0
    return pt + min(3, sum(find(p, W) is not None for p in mo.get('support', ()))) if pt >= 3 else 0

def parse(lines, words, cards):
    """splits the narration into spans and picks the scene of each one"""
    H = [clean(p['w']) for p in words]; T = []; av = []
    for i, l in enumerate(lines):
        P = [p for p in words if l['since'] - .12 <= p['s'] < l['until'] + .05]; W = [clean(p['w']) for p in P]; tx = l['text'].split(); cut_at = []
        if len(tx) == len(P): cut_at = [k + 1 for k, w in enumerate(tx[:-1]) if re.search(r'[,;:.!?]$', w)]
        def best(a, b, prev):
            w = W[a:b]; nu = numbers(w); C = []
            for n, F in cards.items():
                for m, mo in F['moments'].items():
                    sec = prev and prev['piece'] == n and m in cards[n]['moments'][prev['moments'][-1]['name']].get('continues_with', ())
                    if mo.get('only_after') and not (prev and prev['piece'] == n and prev['moments'][-1]['name'] in mo['only_after']): continue
                    pt = points(mo, w, H, nu)
                    if pt: C.append((pt + 1.5 * bool(sec) - .5 * bool(prev and prev['piece'] == n and not sec), F.get('weight', 0), n, m))
            return max(C, key=lambda c: (c[0], c[1], c[2], list(cards[c[2]]['moments']).index(c[3]))) if C else None
        prev = T[-1] if T else None; full = best(0, len(W), prev); parts = [(0, len(W), full)]
        for k in cut_at:  # a sentence becomes two scenes only when both sides ask for different scenes and there is time for both
            a, b = best(0, k, prev), best(k, len(W), prev)
            if a and b and a[2] != b[2] and P[k]['s'] - l['since'] >= cards[a[2]]['moments'][a[3]].get('minimum', 1.2) and l['until'] - P[k]['s'] >= cards[b[2]]['moments'][b[3]].get('minimum', 1.2) * .7: parts = [(0, k, a), (k, len(W), b)]; break
        for a, b, m in parts:
            t = dict(sentence=i, a=a, b=b, W=W[a:b], P=P[a:b], since=P[a]['s'] if P else l['since'], until=P[b - 1]['e'] if P else l['until'], text=' '.join(tx[a:b]) if len(tx) == len(P) else l['text'])
            if m and T and T[-1]['piece'] == m[2] and (not T[-1]['moments'] or m[3] in cards[m[2]]['moments'][T[-1]['moments'][-1]['name']].get('continues_with', ())): T[-1]['spans'].append(t); T[-1]['moments'].append(dict(name=m[3], points=m[0], span=t))
            elif m: T.append(dict(piece=m[2], spans=[t], moments=[dict(name=m[3], points=m[0], span=t)]))
            elif T: T[-1]['spans'].append(t); av.append(f'sentence {i + 1}: no scene fits "{t["text"]}"; the previous scene goes on'); t['no_scene'] = True
            else: T.append(dict(piece=None, spans=[t], moments=[])); av.append(f'sentence {i + 1}: no scene fits "{t["text"]}"'); t['no_scene'] = True
    for t in T:
        for m in t['moments']: m['mood'] = cards[t['piece']]['moments'][m['name']].get('mood', 'danger')
    av += review(T, cards, H)
    if T and T[0]['piece'] is None:
        if len(T) > 1: T[1]['spans'] = T[0]['spans'] + T[1]['spans']; T.pop(0)
        else: T = []
    return T, av, H

PERSONS = dict(child=['boy', 'boys', 'girl', 'girls', 'child', 'children', 'kid', 'kids', 'baby'], woman=['she', 'her', 'woman', 'women', 'wife', 'mother'], animal=['dog', 'dogs', 'horse*', 'cat'])
WHO = [('girl', ['girl', 'daughter', 'schoolgirl']), ('boy', ['boy', 'schoolboy', 'son']), ('woman', ['woman', 'she', 'her'])]
def cast(H, forced=None):
    """who plays the main role ('survivor'), judged from the whole story. A grown man is the default"""
    if forced: return dict(forced)
    if not json.load(open(os.path.join(HERE, 'people.json'), encoding='utf-8')).get('people'): return {}   # package without other people
    he = sum(w in ('he', 'him', 'his', 'man') for w in H); she = sum(w in ('she', 'her', 'hers', 'woman') for w in H)
    if any_of(WHO[0][1], H) is not None and she >= he: return {'survivor': 'girl'}
    if any_of(WHO[1][1], H) is not None and he >= she: return {'survivor': 'boy'}
    return {'survivor': 'woman'} if she > he else {}
def review(T, cards, H, who=None):
    """does the scene show who the story mentions? Does any picture stay on screen too long?"""
    R = []
    for t in T:
        if not t['piece']: continue
        F = cards[t['piece']]; make = {str(v).split('+')[0].split('_')[0] for v in (cast(H) if who is None else who).values()}; has = set(F.get('shows') or ()) | ({'woman'} if make & {'woman', 'girl'} else set()) | ({'child'} if make & {'girl', 'boy'} else set()) if 'man' in (F.get('shows') or ()) else set(F.get('shows') or ())
        for kind, L in PERSONS.items():
            w = [w for x in t['spans'] for w in x['W']]; i = any_of(L, w)
            if i is not None and F.get('shows') and kind not in has: R.append(f'sentence {t["spans"][0]["sentence"] + 1}: the line mentions "{w[i]}", but scene {t["piece"]} only shows a man')
        d = t['spans'][-1]['until'] - t['spans'][0]['since']; ds = len(t['moments'])
        if d / max(ds, 1) > 6: R.append(f'sentence {t["spans"][0]["sentence"] + 1}: scene {t["piece"]} would stay {d:.0f} s on screen; this part needs another scene')
    return R

# ---------- build the film ----------
def options(F, W, H):
    d = {}
    for k, o in F.get('options', {}).items():
        v = next((name for locate in (W, H) if not (locate is H and o.get('only_in_sentence')) for name, L in o['choices'] if any_of(L, locate) is not None), o.get('default')); d[k] = {'yes': True, 'no': False}.get(v, v)
    return d

def film(lines, words, cards, voice, format='vertical', leftover=1.3, forced=None):
    T, av, H = parse(lines, words, cards); M, takes, sound = {}, [], []; fps = 24; end = round((lines[-1]['until'] + leftover) * fps) / fps
    if not T: raise SystemExit('no sentence has a scene')
    uncovered = set(range(len(lines))) - {m['span']['sentence'] for t in T for m in t['moments']}
    if len(uncovered) > .4 * len(lines): av.insert(0, f'only {len(lines) - len(uncovered)} of {len(lines)} sentences have a scene: this script does not fit the scenes available')
    for k, t in enumerate(T):
        t['since'] = 0. if k == 0 else round(max(T[k - 1]['spans'][-1]['until'] + .04, t['spans'][0]['since'] - .20 if t['spans'][0]['a'] == 0 else t['spans'][0]['since'] - .06), 3)
    for k, t in enumerate(T): t['until'] = T[k + 1]['since'] if k + 1 < len(T) else end
    prev = None
    for k, t in enumerate(T):
        F = cards[t['piece']]; pre = f't{k + 1:02d}'; name = f'{k + 1:02d}_{t["piece"]}'; M[f'{pre}_start'], M[f'{pre}_end'] = {'t': t['since']}, {'t': t['until']}; data = options(F, [w for x in t['spans'] for w in x['W']], H); cam = []
        for j, mo in enumerate(t['moments']):
            R = F['moments'][mo['name']]; tr = mo['span']; p = pre + 'abcdefgh'[j]; start = t['since'] if j == 0 else max(tr['since'] - .10, 0); fi = t['moments'][j + 1]['span']['since'] - .10 if j + 1 < len(t['moments']) else t['until']; M[f'{p}_start'], M[f'{p}_end'] = {'t': round(start, 3)}, {'t': round(fi, 3)}; has = {'start', 'end'}; nums = numbers(tr['W'])
            def found(d):  # cue by word; by number; or fallback
                if 'number' in d and len(nums) > d['number']: n = nums[d['number']]; return n[2 if d.get('last') else 1]
                return any_of(d.get('words', ()), tr['W'])
            for a, d in R.get('cues', {}).items():
                i = found(d)
                if i is not None: nth = sum(1 for w in [clean(x['w']) for x in words if lines[tr['sentence']]['since'] - .12 <= x['s'] < tr['P'][i]['s']] if w.startswith(tr['W'][i])) + 1; M[f'{p}_{a}'] = dict(sentence=tr['sentence'], word=tr['W'][i], **({'nth': nth} if nth > 1 else {}), **({'end': True} if d.get('end') else {}), **({'plus': d['plus']} if 'plus' in d else {})); has.add(a)
                elif d.get('fallback'): u = re.match(r'start\+(\d+)%', d['fallback']); M[f'{p}_{a}'] = {'t': round(start + (fi - start) * int(u[1]) / 100, 3)}; has.add(a)
            def swap(v):  # 'water+.3' -> 't01a_water+0.3'; None when the cue does not exist in this sentence
                u = re.fullmatch(r'([a-z]\w*?)((?:[+-][\d.]+)?)(%?)', v)
                if u and u[1] in ('start', 'end') and u[3]: a = f'{p}_{u[1]}{u[2][1:]}'; M[a] = {'t': round(start + (fi - start) * float(u[2]) / 100, 3)}; return a
                if u and u[1] in R.get('cues', {}) or u and u[1] in ('start', 'end'): return f'{p}_{u[1]}{u[2]}' if u[1] in has else None
                return v
            def passes(v):
                if isinstance(v, str): return swap(v)
                if isinstance(v, list): L = [passes(x) for x in v]; return [x for x in L if x is not None]
                if isinstance(v, dict):
                    if 'number_at' in v: n = [x[0] for x in nums]; q = len(n) > v['number_at']; return n[v['number_at']] + (n[v['plus_number_at']] if len(n) > v.get('plus_number_at', 99) else 0) if q else v.get('fallback')
                    if 'if_story_has' in v: return passes(v['then']) if any_of(v['if_story_has'], tr['W'] if v.get('in_sentence') else H) is not None else passes(v.get('fallback'))
                    return {a: passes(b) for a, b in v.items()}
                return v
            for a, v in R.get('data', {}).items():
                q = passes(v)
                if q is not None: data[a] = q
            for c in R['camera'].get(format) or R['camera']['vertical']: cam.append(dict(c, t=swap(c['t'])))
            for s in R.get('sound', ()):
                q = swap(s[0]); o = {a: passes(v) for a, v in (s[2] if len(s) > 2 else {}).items()}; until_ = T_sec(o['until'], M, words, lines) if o.get('until') else None; se = o.pop('se', True)
                if q and se is not None and se is not False and not ('until' in o and (until_ is None or until_ - T_sec(q, M, words, lines) < .15)): sound.append([q, s[1], o])
        cam = [c for c in cam if c['t']]; cam.sort(key=lambda c: T_sec(c['t'], M, words, lines)); L = []
        for c in cam:
            if not L or T_sec(c['t'], M, words, lines) - T_sec(L[-1]['t'], M, words, lines) > .12: L.append(c)
        takes.append({'name': name, 'scene': t['piece'], 'since': f'{pre}_start', 'until': f'{pre}_end', 'data': data, 'camera': L, **({'shake': F['shake']} if 'shake' in F else {})})
        if k: sound.append([f'{pre}_start', 'whoosh', {'d': .55, 'g': -17}])
        prev = t
    sound += music(T, M, end); W_, H_ = (1080, 1920) if format == 'vertical' else (1920, 1080)
    return dict(format=[W_, H_], fps=fps, voice=voice, module='scenes', delay=0, duration=end, cues=M, takes=takes, sound=sound, mixing={'GM': 4, 'GS': 0, 'end': .7}, captions={'words': 3}, **({'cast': cast(H, forced)} if cast(H, forced) else {}), warnings=av, reading=[dict(scene=t['piece'], moments=[(m['name'], m['points']) for m in t['moments']], speech=' '.join(x['text'] for x in t['spans']), seconds=round(t['until'] - t['since'], 2)) for t in T])

def T_sec(v, M, words, lines):
    if isinstance(v, (int, float)): return float(v)
    import timing
    if M.get('_') is None or True:
        k = re.match(r'^([A-Za-z_]\w*)((?:\s*[+-]\s*[\d.]+)*)$', v); d = M[k[1]]
        if 't' in d: b = d['t']
        else:
            l = lines[d['sentence']]; L = [x for x in words if l['since'] - .12 <= x['s'] < l['until'] + .05 and timing.clean(x['w']).startswith(d['word'])]; b = L[d.get('nth', 1) - 1]['e' if d.get('end') else 's'] + d.get('plus', 0)
        return b + sum(float(a + b_) for a, b_ in re.findall(r'([+-])\s*([\d.]+)', k[2]))

def music(T, M, end):
    """low bed in danger, pulse while waiting, bright notes when the story turns"""
    R = []; mood = {'danger': ('D2', 'A2', 'F3'), 'waiting': ('D2', 'A2', 'D3'), 'fear': ('C2', 'F#2', 'C3'), 'relief': ('G2', 'D3', 'B3'), 'road': ('D2', 'A2', 'F#3')}
    F = [(M[f't{k + 1:02d}{"abcdefgh"[j]}_start']['t'], M[f't{k + 1:02d}{"abcdefgh"[j]}_end']['t'], m['mood']) for k, t in enumerate(T) for j, m in enumerate(t['moments'])]; J = []
    for a, b, c in F: J.append([a, b, c]) if not J or J[-1][2] != c else J[-1].__setitem__(1, b)
    for a, b, c in J:
        d = round(b - a, 2); R.append([round(a, 3), 'bed', {'d': round(d + .5, 2), 'notes': list(mood[c]), 'g': -20 if c != 'fear' else -17, 'cut_at': 520 if c in ('danger', 'waiting', 'fear') else 1300, 'rise': .25, 'down': .5}])
        if c in ('danger', 'waiting'): R.append([round(a, 3), 'pulse', {'d': d, 'step': .5 if c == 'danger' else .75, 'g': -19}])
        if c == 'road': R.append([round(a, 3), 'knock', {'d': d, 'step': .57, 'g': -19}]); R.append([round(a, 3), 'banjo', {'d': d, 'notes': ['D3', 'A3', 'D4', 'F#3', 'A3', 'D4'], 'step': .19, 'g': -22, 'dry': None}])
        if c == 'relief': R.append([round(a + .05, 3), 'piano', {'notes': ['D4', 'G4', 'B4', 'D5'], 'step': .42, 'g': -20}])
    for r in R: [r[2].pop(k) for k in [k for k, v in r[2].items() if v is None]]
    return R

SHIM = "import sys; sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), *['..'] * {n}, 'style')); import load\ndef __getattr__(n): return load.piece(n)\n"
def estimated(lines_txt, per=.36, rest=.3):
    L, P, t = [], [], 0.
    for i, x in enumerate(lines_txt):
        since = t
        for w in x.split(): d = per * (.55 + .09 * len(w)); P.append(dict(w=w, s=round(t, 3), e=round(t + d * .92, 3))); t += d
        L.append(dict(i=i, since=round(since, 3), until=round(t, 3), text=x)); t += rest
    return L, P
def prepare_cards():
    F = load.cards(); F = {n: f for n, f in F.items() if f.get('moments')}; return F

def main():
    a = sys.argv[1:]; F = prepare_cards(); forced = dict(x.split('=') for x in a if '=' in x) or None; a = [x for x in a if '=' not in x]
    if a[0] == '--text':
        x = json.load(open(a[1], encoding='utf-8')) if a[1].endswith('.json') else [l.strip() for l in open(a[1], encoding='utf-8') if l.strip()]; x = x if isinstance(x, list) else x.get('lines') or x.get('sentences') or next(v for v in x.values() if isinstance(v, list)); x = [q if isinstance(q, str) else q.get('text') or q.get('text') or q.get('speech') for q in x]; L, P = estimated(x); T, av, H = parse(L, P, F); summarize(T, av, L); return
    folder, out = a[:2]; fmt = a[2] if len(a) > 2 else 'vertical'; L = json.load(open(f'{folder}/lines.json', encoding='utf-8')); P = json.load(open(f'{folder}/voice.words.json', encoding='utf-8')); base = os.path.dirname(os.path.abspath(out))
    T, av, H = parse(L, P, F)
    if not T:
        summarize(T, av, L); print('NO SCENE yet for this story. The free edition covers mine, cave and rescue stories. See SCENES.md to build one, then run read again.\nMore scenes, characters and the complete scene guide: https://www.skool.com/akira-studio-9814/about')
        if os.path.exists(out): os.remove(out)
        return
    R = film(L, P, F, os.path.relpath(os.path.abspath(folder), base).replace(os.sep, '/'), fmt, forced=forced); json.dump(R, open(out, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); s = os.path.join(base, 'scenes.py'); n = len(os.path.relpath(base, os.path.dirname(HERE)).split(os.sep))
    if not os.path.exists(s): open(s, 'w', encoding='utf-8', newline='\n').write(SHIM.format(n=n))
    T, av, H = parse(L, P, F); summarize(T, av, L)
def summarize(T, av, L):
    for t in T: print(f"{t['piece'] or 'NO SCENE':18} {'+'.join(m['name'] + ':' + format(m['points'], 'g') for m in t['moments']):34} {' '.join(x['text'] for x in t['spans'])}")
    uncovered = set(range(len(L))) - {m['span']['sentence'] for t in T for m in t['moments']}; print(f'\ncoverage: {len(L) - len(uncovered)} of {len(L)} sentences' + ('  -> this script does NOT fit the scenes available' if len(uncovered) > .4 * len(L) else '') + ('\nMore scenes, characters and the complete scene guide: https://www.skool.com/akira-studio-9814/about' if uncovered and T else '')); [print('NOTE', x) for x in av]
if __name__ == '__main__': main()
