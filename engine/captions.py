# Short captions timed to the voice, in the film's format (vertical or horizontal). python engine/captions.py <film.json> <output.ass>
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import timing as T
FJ, out = sys.argv[1:3]; F = json.load(open(FJ, encoding='utf-8')); V = os.path.join(os.path.dirname(os.path.abspath(FJ)), F['voice']); W, H = F['format']; tall = H > W; at = F.get('delay', 0); speech = T.Speech(f'{V}/voice.words.json', f'{V}/lines.json', at); C = F.get('captions', {}); MAXP, MAXC = C.get('words', 3 if tall else 4), C.get('letters', 18 if tall else 26)
SURVIVOR = {'a', 'an', 'the', 'of', 'in', 'to', 'his', 'her', 'your', 'and', 'but', 'so', 'has', 'can', 'is', 'was', 'you', 'under', 'through', 'for', 'one', 'by', 'at', 'on', 'he', 'they', 'it', 'its', 'that', 'with', 'from', 'about', 'just', 'only', 'ten', 'two', 'right', 'day', 'would', 'too', 'who', 'no', 'not', 'then', 'or', 'as', 'their', 'into', 'over', 'had', 'be', 'been', "it's", 'when', 'because'}; NUM = {'ten', 'sixty', 'thirty', 'eleven', 'eighteen', 'twenty', 'nineteen', 'twenty-seven', 'thirty-seven', 'twenty-five', 'eighty-nine', 'four', 'three', 'two', 'six'}; L = []
import difflib  # words from the written text, times from the voice: aligns the whole script at once
TX = [(w, ln['i']) for ln in speech.l for w in ln['text'].split()]; lim = lambda w: re.sub(r"[^a-z0-9]", '', w.lower()); V_ = speech.p; TT = [None] * len(TX)
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [lim(w) for w, _ in TX], [lim(p['w']) for p in V_], False).get_opcodes():
    if i2 > i1 and j2 > j1: a0, b0 = V_[j1]['s'], V_[j2 - 1]['e']; [TT.__setitem__(i1 + k, (V_[j1 + k]['s'], V_[j1 + k]['e']) if i2 - i1 == j2 - j1 else (a0 + (b0 - a0) * k / (i2 - i1), a0 + (b0 - a0) * (k + 1) / (i2 - i1))) for k in range(i2 - i1)]
for k, v in enumerate(TT):
    if v is None: prev = TT[k - 1][1] if k else 0; prx = next((x[0] for x in TT[k + 1:] if x), prev + .3); TT[k] = (prev, max(prx, prev + .05)); print('CHECK word without timing:', TX[k][0])
FRACA = SURVIVOR - {'one', 'it', 'you', 'they', 'he', 'day', 'right', 'too', 'just', 'only'} | {'are', 'were', 'will', 'than', 'my', 'our', 'this', 'she', 'we', 'i', 'if', 'as', 'do', 'no'}; STICK = {'it', 'him', 'them', 'me', 'us', 'herself', 'himself', 'itself', 'themselves', 'up', 'out', 'down', 'away', 'off', 'back', 'alive', 'alone'}
def per_idea(Q):
    """only with captions.cuts: breaks the sentence where it breathes, without leaving an article at the end or 'it herself' alone"""
    n = len(Q); w = [re.sub(r"[^\w']", '', x[0].lower()) for x in Q]; M = [0.] + [1e9] * n; since = [0] * (n + 1); mp = MAXP if tall else max(4, MAXP)
    for b in range(1, n + 1):
        for a in range(max(0, b - mp), b):
            s = ' '.join(x[0] for x in Q[a:b]); k = b - a; so = (a == 0 or re.search(r'[.,!?;:]$', Q[a - 1][0])) and re.search(r'[.,!?;:]$', Q[b - 1][0])
            if k > 1 and len(s) > MAXC or any(re.search(r'[.,!?;:]$', x[0]) for x in Q[a:b - 1]): continue
            c = M[a] + 1 + .4 * (k - 2.6) ** 2 + (2 if k == 1 and not so else 0) + (5 if b < n and w[b - 1] in FRACA else 0) + (3 if a and w[a] in STICK and not so else 0)
            if c < M[b]: M[b], since[b] = c, a
    G, b = [], n
    while b: G.insert(0, Q[since[b]:b]); b = since[b]
    return G
for ln in speech.l:
    Q = [(w, *TT[k]) for k, (w, i) in enumerate(TX) if i == ln['i']]; G, c = [], []
    if C.get('cuts'): G = per_idea(Q)
    for i, p in enumerate(Q if not C.get('cuts') else ()):
        c.append(p); s = ' '.join(x[0] for x in c); prox = Q[i + 1][0] if i + 1 < len(Q) else ''; cut = bool(re.search(r'[.,!?;:]$', p[0])) or (prox.lower().strip('.,') in NUM and p[0].lower() not in NUM | {'about', 'day', 'a'} and len(c) > 1)
        if cut or len(c) == MAXP or len(s) + 1 + len(prox) > MAXC or (len(c) >= 2 and p[0].lower() not in SURVIVOR): G.append(c); c = []
    if c: G.append(c)
    for k in range(len(G) - 1, 0, -1) if not C.get('cuts') else ():
        if len(G[k]) == 1 and len(re.sub(r'\W', '', G[k][0][0])) <= 3 and len(' '.join(x[0] for x in G[k - 1] + G[k])) <= MAXC + 2: G[k - 1] += G.pop(k)
    for k in range(len(G) - 1) if not C.get('cuts') else ():  # a loose preposition at the end moves to the next block
        while len(G[k]) > 1 and G[k][-1][0].lower() in SURVIVOR and len(' '.join(x[0] for x in [G[k][-1]] + G[k + 1])) <= MAXC and len(G[k + 1]) < MAXP: G[k + 1].insert(0, G[k].pop())
    L += [(c[0][1], c[-1][2], re.sub(r'[.,;:]$', '', ' '.join(x[0] for x in c)), int(C.get('high', {}).get(str(ln['i']), 0))) for c in G]  # 'high': {sentence number: distance from the bottom edge}, so the caption does not cover anyone
f = lambda s: f'{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}'; E = [(a, min(L[i + 1][0] if i + 1 < len(L) else b + .5, b + .45), mv, t) for i, (a, b, t, mv) in enumerate(L)]
if C.get('cuts'):  # the caption disappears at the cut, if its line has already ended
    m_ = T.cues(F, speech); K = [T.sec(x['since'], m_) for x in F['takes']]; E = [(a, min([e] + [max(k, l[1]) for k in K if a < k and l[1] <= k + .12]), mv, t) for (a, e, mv, t), l in zip(E, L)]
size_of, base, co, so = (93, 378, 3.2, 3) if tall else (58, 88, 2.4, 2.2)
open(out, 'w', encoding='utf-8').write(f'[Script Info]\nPlayResX: {W}\nPlayResY: {H}\nScaledBorderAndShadow: yes\nWrapStyle: 2\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Z,Verdana,{size_of},&H00FFFFFF,&H00FFFFFF,&H00101010,&H64000000,-1,0,0,0,100,100,0,0,1,{co},{so},2,40,40,{base},1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n' + '\n'.join(f'Dialogue: 0,{f(a)},{f(b)},Z,,0,0,{mv},,{t}' for a, b, mv, t in E) + '\n'); print(len(E), ' | '.join(t for *_, t in E))
