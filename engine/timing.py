# Film time from the speech: 'when this word is spoken' becomes a second. The cues of a film live in its JSON, never in the code.
import json, re
clean = lambda w: re.sub(r"[^a-z0-9'\-]", '', w.lower())
class Speech:
    def __init__(s, words, lines, delay=0.):
        s.p = [dict(w=x['w'], s=x['s'] + delay, e=x['e'] + delay) for x in json.load(open(words, encoding='utf-8'))]; s.l = [dict(m, since=m['since'] + delay, until=m['until'] + delay) for m in json.load(open(lines, encoding='utf-8'))]
    def __call__(s, sentence, word=None, nth=1, end=False):  # sentence = index; word inside it
        L = s.l[sentence]
        if word is None: return L['until'] if end else L['since']
        k = [x for x in s.p if L['since'] - .12 <= x['s'] < L['until'] + .05 and clean(x['w']).startswith(word.lower())]
        if len(k) < nth: raise KeyError(f'word "{word}" (number {nth}) is not in sentence {sentence}: {L["text"]}')
        return k[nth - 1]['e' if end else 's']
def cues(film, speech):  # {"name": {"sentence": 3, "word": "tunnel", "plus": -0.1} | {"t": 2.5} | {"cue": "other", "plus": .3}}
    m = {}
    for n, d in film['cues'].items(): m[n] = round((d['t'] if 't' in d else m[d['cue']] if 'cue' in d else speech(d['sentence'], d.get('word'), d.get('nth', 1), d.get('end', False))) + d.get('plus', 0), 3)
    return m
def sec(v, m):  # second, name of a cue or "cue+0.3"
    if isinstance(v, (int, float)): return float(v)
    k = re.match(r'^([A-Za-z_]\w*)((?:\s*[+-]\s*[\d.]+)*)$', v)
    if not k or k[1] not in m: raise KeyError(f'unknown cue: {v}')
    return m[k[1]] + sum(float(a + b) for a, b in re.findall(r'([+-])\s*([\d.]+)', k[2]))
