"""Narration on this computer (Kokoro voice) and the time of every word, with no internet and no account.
    python style/narrate.py <script.json> <output folder> [voice] [speed]
script.json: {"lines": ["sentence 1", "sentence 2"], "voice": "am_michael", "speed": 1.03, "gap": 0.3, "pauses": {"1": 0.45}}
Writes voice.wav, lines.json (when each sentence starts) and voice.words.json (when each word starts).
The word times come from the voice itself: the model decides how long each sound lasts before speaking, and that is read here."""
import difflib, json, os, re, shutil, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LANGUAGE = {'a': 'en-us', 'b': 'en-gb', 'p': 'pt-br', 'e': 'es', 'f': 'fr-fr', 'i': 'it'}

def models():
    for d in (os.environ.get('MODELS'), f'{ROOT}/programs/voice'):
        if d and os.path.exists(f'{d}/kokoro-v1.0.onnx'): return d
    raise SystemExit('Voice not found. Run INSTALL.bat again.')
def open_up():
    from kokoro_onnx import Kokoro, EspeakConfig
    import espeakng_loader
    d = espeakng_loader.get_data_path()
    if len(d) > 100:   # espeak does not accept a long path
        c = os.path.join(tempfile.gettempdir(), 'stories3d-espeak-data')
        if not os.path.exists(os.path.join(c, 'phontab')): shutil.copytree(d, c, dirs_exist_ok=True)
        d = c
    import onnxruntime as rt
    m = models(); ec = EspeakConfig(lib_path=espeakng_loader.get_library_path(), data_path=d); S = rt.InferenceSession(open(f'{m}/kokoro-v1.0.onnx', 'rb').read() + _enable_duration()); S._model_path = f'{m}/kokoro-v1.0.onnx'; return Kokoro.from_session(S, f'{m}/voices-v1.0.bin', espeak_config=ec)
def _enable_duration(since='/encoder/Round_output_0'):
    """a piece that, added to the end of the model (only in memory), returns the length of every sound together with the voice"""
    n = lambda k, b: bytes([k << 3 | 2]) + _v(len(b)) + b; i = lambda k, v: _v(k << 3) + _v(v); arr = n(1, n(1, since.encode()) + n(2, b'dur_float') + n(4, b'Identity')) + n(1, n(1, b'dur_float') + n(2, b'dur_min') + n(4, b'Relu')) + n(1, n(1, b'dur_min') + n(2, b'duration') + n(4, b'Cast') + n(5, n(1, b'to') + i(3, 7) + i(20, 2)))
    return n(7, arr + n(12, n(1, b'duration') + n(2, n(1, i(1, 7)))))
def _v(x):
    r = b''
    while x > 127: r += bytes([x & 127 | 128]); x >>= 7
    return r + bytes([x])

LEAD = .05   # measured: the model runs 0.05 s behind the sound
def words(K, sentence, lg, sounds):
    """[(word, start, end)]: joins the sounds (with their times) into the written words"""
    W = sentence.split(); so = lambda x: re.sub(r"[^\w]|[\u02c8\u02cc\u02d0]", '', x); L = [q for q in sounds if so(q.phoneme)]; B = ''.join(so(q.phoneme) for q in L); I = [i for i, q in enumerate(L) for _ in so(q.phoneme)]; A, owner = '', []
    for k, w in enumerate(W): f = so(K.tokenizer.phonemize(w, lg)) or '?'; A += f; owner += [k] * len(f)
    T = [None] * len(W)
    for x, y, n in difflib.SequenceMatcher(None, A, B, False).get_matching_blocks():
        for j in range(n): k, q = owner[x + j], L[I[y + j]]; a, b = q.start - LEAD, q.end - LEAD; T[k] = (min(T[k][0], a), max(T[k][1], b)) if T[k] else (a, b)
    for k in range(len(W)):   # word spoken very differently from expected: it fills the gap between its neighbours
        if T[k] is None: a = T[k - 1][1] if k else 0.; b = next((q[0] for q in T[k + 1:] if q), a + .2); T[k] = (a, max(b, a + .05))
    for k in range(len(W) - 1): T[k] = (T[k][0], max(min(T[k][1], T[k + 1][0]), T[k][0] + .03))
    return [(w, a, b) for w, (a, b) in zip(W, T)]

def narrate(rot, out, voice=None, vel=None):
    import soundfile as sf
    J = json.load(open(rot, encoding='utf-8')); J = J if isinstance(J, dict) else {'lines': J}; voice = voice or J.get('voice', 'am_michael'); vel = float(vel or J.get('speed', 1.03)); gap_s = J.get('gap', .30); pau = {int(k): v for k, v in J.get('pauses', {}).items()}; K = open_up(); lg = LANGUAGE.get(voice[0], 'en-us'); sr = 24000
    def speech(x):
        y, _, q = K.create_timed(x, voice=voice, speed=vel, lang=lg, sentence_pause=0, clause_pause=0); y = np.asarray(y, np.float32).reshape(-1); z = np.flatnonzero(np.abs(y) > .01); c = max(0, z[0] - int(.02 * sr)); y = y[c:z[-1] + int(.05 * sr)]; return y, [(w, max(0., a - c / sr), min(len(y) / sr, b - c / sr)) for w, a, b in words(K, x, lg, q)]
    os.makedirs(out, exist_ok=True); sound_, t, L, P = [], 0., [], []
    for i, x in enumerate(J['lines']):
        y, T = speech(x); p = pau.get(i, gap_s); L.append(dict(i=i, text=x, since=round(t, 3), until=round(t + len(y) / sr, 3), rest=p)); P += [dict(w=w, s=round(t + a, 3), e=round(t + b, 3)) for w, a, b in T]; v = np.zeros(int(p * sr), np.float32); sound_ += [y, v]; t += (len(y) + len(v)) / sr
        print(f'{L[-1]["since"]:6.2f} s  {x}', flush=True)
    sf.write(f'{out}/voice.wav', np.concatenate(sound_), sr)
    for n, o in (('lines', L), ('voice.words', P)): json.dump(o, open(f'{out}/{n}.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'voice ready: {t:.1f} s, {voice}'); return L, P
if __name__ == '__main__': narrate(*sys.argv[1:5])
