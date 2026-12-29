# Sound box: effects made from scratch + CC0 recordings + music, all in stereo and in time with the picture.
# The film says WHAT plays and WHEN in a JSON ("sound": [[time, name, {options}], ...]). python engine/sound.py <film.json> <output folder>  -> music.wav, effects.wav, mix_raw.wav
import numpy as np, sys, os, json
from scipy.io import wavfile; from scipy.signal import stft, istft, fftconvolve, butter, sosfiltfilt, sosfilt, resample_poly
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQ); import timing as T
SR = 48000; TAU = 2 * np.pi; rng = np.random.default_rng(12); B = {}; N = 0; CC0 = os.path.join(AQ, '..', 'audio', 'cc0')
db = lambda x: 10 ** (np.asarray(x) / 20); L = lambda d: int(SR * d); tt = lambda d: np.arange(L(d)) / SR; norm = lambda y: y / (np.abs(y).max() + 1e-9)
def begin(dur): global N; N = int(SR * dur); [B.__setitem__(k, np.zeros((N + SR * 6, 2))) for k in ('music', 'sfx', 'room', 'music_room')]
def put(b, t, y, g=0., pan=0., room=None):
    y = np.asarray(y, float); i = int(round(t * SR)); j = max(0, -i); i = max(0, i)
    if i >= N + SR * 5: return
    if y.ndim == 1: p = np.interp(np.linspace(0, 1, len(y)), np.linspace(0, 1, np.size(pan)), np.atleast_1d(pan)) if np.size(pan) > 1 else pan; a = (p + 1) * np.pi / 4; y = np.stack([y * np.cos(a) * 1.414, y * np.sin(a) * 1.414], 1)
    y = y[j:j + len(B[b]) - i] * db(g); B[b][i:i + len(y)] += y
    if room is not None: B['music_room' if b == 'music' else 'room'][i:i + len(y)] += y * db(room)
def filt(y, lo=None, hi=None, o=2): return sosfiltfilt(butter(o, (lo, hi) if lo and hi else (lo or hi), 'band' if lo and hi else 'high' if lo else 'low', fs=SR, output='sos'), y, axis=0)
def curve(d, *k): x = tt(d); return np.interp(x, [a * d for a, _ in k], [b for _, b in k])
def noise(d, fc, wid=1.0, env=None):  # noise with a moving color: fc = points (0..1, Hz)
    n = L(d); f, TT, Z = stft(rng.normal(size=n + 4096), SR, nperseg=1024, noverlap=768); c = np.exp(np.interp(TT / (d + 1e-9), [a for a, _ in fc], [np.log(b) for _, b in fc])); w = np.exp(-(np.log2((f[:, None] + 1) / c[None]) / wid) ** 2); y = istft(Z * w, SR, nperseg=1024, noverlap=768)[1][:n]; y = y / (np.sqrt((y ** 2).mean()) + 1e-9) * .25; return y * (curve(d, *env) if env is not None else 1)
_c = {}
def open_up(f):
    if f not in _c: r_, y = wavfile.read(f); y = y.astype(float) / (32768 if y.dtype == np.int16 else 1); y = y if y.ndim == 2 else np.stack([y, y], 1); _c[f] = resample_poly(y, SR, r_, axis=0) if r_ != SR else y
    return _c[f]
def real(t, name, g=-10, pan=0., tone=1., room=-14, lo=None, hi=None, peak=True, a=None, b=None, **k):  # CC0 recording; tone < 1 = slower and deeper; aligned by the peak
    y = open_up(os.path.join(CC0, name + '.wav')); y = y[int((a or 0) * SR):int(b * SR) if b else None]; x = np.arange(0, len(y) - 1, tone); y = np.stack([np.interp(x, np.arange(len(y)), y[:, k]) for k in (0, 1)], 1); y = filt(y, lo, hi) if lo or hi else y; m = min(400, len(y) // 4); y[-m:] *= np.linspace(1, 0, m)[:, None]; y = y / (np.abs(y).max() + 1e-9); bal = np.array([min(1, 1 - pan), min(1, 1 + pan)]); put('sfx', t - (np.argmax(np.abs(y).max(1)) / SR if peak else 0), y * bal * .8, g, 0, room)
# ---------- effects ----------
_w = [0]
def whoosh(t, d=.8, g=-9, since=-.7, stop=.7, strength=1.):  # t = instant of the peak
    e = [(0, 0), (.25, .12), (.52, .75), (.60, 1), (.72, .55), (1, 0)]; y = noise(d, [(0, 220), (.58, 1500 * strength), (1, 300)], 1.1, e) + .8 * noise(d, [(0, 90), (.58, 320), (1, 80)], .8, e) + .35 * noise(d, [(0, 1500), (.58, 6500), (1, 2000)], .8, [(0, 0), (.45, .3), (.6, 1), (.75, .3), (1, 0)]); put('sfx', t - .6 * d, y, g, np.array([since, since * .5, stop]), -14); _w[0] += 1; real(t, f'whoosh_air_{_w[0] % 6:02d}', g - 3, stop * .3, .8, -14)
def boom(t, g=-6, f0=105, f1=33, q=4.2, d=1.3): x = tt(d); f = f1 + (f0 - f1) * np.exp(-x * 22); y = np.tanh(1.6 * np.sin(TAU * np.cumsum(f) / SR) * np.exp(-x * q)) * np.minimum(1, x / .003); put('sfx', t, y * .8 + .25 * noise(d, [(0, 900), (.1, 200), (1, 100)], 1, [(0, 1), (.05, .2), (.2, 0), (1, 0)]), g, 0, -16); real(t, f'thud_impactSoft_heavy_00{int(t * 10) % 5}', g - 1, 0, .8, -16)
def bang(t, g=-7): boom(t, g); x = tt(1.8); y = sum(np.sin(TAU * f * x + i) * np.exp(-x * (3 + i * 1.3)) / (1 + i * .6) for i, f in enumerate((58, 87.4, 131, 197, 311, 523))); put('sfx', t, norm(y) * .5 * np.minimum(1, x / .004), g - 1, 0, -8); put('sfx', t, noise(.35, [(0, 3500), (1, 500)], 1.3, [(0, 1), (.08, .35), (1, 0)]), g - 4, 0, -8)
def cobble(t, g=-20, pan=0., f=None):  # click of stone: dry partials
    f = f or np.exp(rng.uniform(np.log(700), np.log(3200))); x = tt(.09); y = sum(np.sin(TAU * f * m * x + m) * np.exp(-x * (70 + 40 * i)) / (1 + i) for i, m in enumerate((1, 1.63, 2.41, 3.3))) + .7 * rng.normal(size=len(x)) * np.exp(-x * 260); put('sfx', t, norm(y) * .6, g, pan, -12)
def gravel(t, d=1., g=-20, n=30, pan=0., fall_in=1.6): [cobble(t + d * u, g + rng.uniform(-10, 2), np.clip(pan + rng.uniform(-.5, .5), -1, 1)) for u in rng.random(int(n)) ** fall_in]
def stone(t, g=-6, size_of=1., pan=0.):  # heavy stone hits and settles
    boom(t, g, 150 / size_of, 52 / size_of, 9, .7); x = tt(.35); y = sum(np.sin(TAU * f / size_of * x + i) * np.exp(-x * (26 + 7 * i)) / (1 + .35 * i) for i, f in enumerate((210, 334, 520, 790, 1240, 1900))) + 1.1 * filt(rng.normal(size=len(x)), 300, 5000) * np.exp(-x * 48); put('sfx', t, norm(y) * .8, g - 1, pan, -10); real(t, f'punch_impactPunch_heavy_00{int(t * 7) % 5}', g - 3, pan, .62, -12); gravel(t + .04, .7, g - 13, 18, pan)
def scrape(t, d=1., g=-20, rhythm=1.7, pan=0., color=1100):  # body and cloth scraping on rock, in jerks
    x = tt(d); e = np.clip(np.sin(TAU * rhythm * x - 1.2) + .25, 0, 1) ** 1.3; y = noise(d, [(0, color), (.5, color * 1.35), (1, color)], .9) * (.6 + .4 * np.interp(x, np.linspace(0, d, int(d * 60) + 2), rng.random(int(d * 60) + 2))) + .5 * noise(d, [(0, 260), (1, 300)], .8); put('sfx', t, y * e * np.minimum(1, np.minimum(x / .05, (d - x) / .1)), g, pan, -13); [real(t + (i + .55) / rhythm, f'cloth_cloth{1 + i % 4}', g + 1, pan, .7, -14) for i in range(int(d * rhythm))]; gravel(t, d, g - 6, d * 6, pan, 1)
def tin(t, g=-14, pan=.3):  # a lantern falls over: tin, glass
    x = tt(.8); y = sum(np.sin(TAU * f * x + i) * np.exp(-x * (7 + 3 * i)) / (1 + .4 * i) for i, f in enumerate((612, 1015, 1490, 2230, 3170, 4480))); put('sfx', t, norm(y) * .5, g, pan, -9); put('sfx', t + .13, norm(y) * .3, g - 4, pan, -9); real(t, 'thud_impactSoft_heavy_003', g - 2, pan, 1.5, -12)
def fade_out(t, g=-14, pan=.3): put('sfx', t, noise(.45, [(0, 3000), (.3, 1400), (1, 300)], 1., [(0, 0), (.06, 1), (.3, .35), (1, 0)]), g, pan, -12); real(t, 'steam_hiss_02', g - 6, pan, .8, -12, 400, 7000)
def breath(t, d=.7, g=-20, going_in=True, pan=0.): f = [(0, 900), (.7, 1900), (1, 2100)] if going_in else [(0, 1500), (1, 600)]; e = [(0, 0), (.3, .6), (.75, 1), (1, 0)] if going_in else [(0, 0), (.12, 1), (.5, .5), (1, 0)]; put('sfx', t, noise(d, f, .55, e) + .5 * noise(d, [(0, 420), (1, 520)], .5, e), g, pan, -12)
def range_(t, d=.8, g=-20, f0=60, f1=110, n=26): x = tt(d); f = np.interp(x / d, [0, 1], [f0, f1]) * (1 + .10 * np.interp(x, np.linspace(0, d, n), rng.normal(size=n))); y = np.tanh(3 * np.sin(TAU * np.cumsum(f) / SR)) * (.35 + .65 * np.clip(np.interp(x, np.linspace(0, d, n * 2), rng.random(n * 2)) * 1.6 - .4, 0, 1)); y = filt(y, 180, 2400) * np.sin(np.pi * x / d) ** .7; put('sfx', t, norm(y) * .5, g, 0, -13)
def droplet(t, g=-24, pan=0.): f = rng.uniform(700, 1500); x = tt(.12); put('sfx', t, np.sin(TAU * f * (x + 2.6 * x ** 2)) * np.exp(-x * 42) * np.minimum(1, x / .001), g, pan, -2)
def droplets(t, d=4., g=-26, each=1.1): u = t + .2; e = t + d; 
def _droplets(t, d=4., g=-26, each=1.1):
    u = t + rng.uniform(.1, .5)
    while u < t + d: droplet(u, g + rng.uniform(-5, 2), rng.uniform(-.8, .8)); u += rng.uniform(.5, 1.6) * each
droplets = _droplets
def cave(t, d=4., g=-30, rise=.25, down=.4): x = tt(d); y = np.stack([noise(d, [(0, 150), (.5, 210), (1, 140)], 1.0) + .35 * noise(d, [(0, 520), (1, 430)], .7) for _ in (0, 1)], 1); put('sfx', t, y * np.minimum(1, np.minimum(x / rise, (d - x) / down))[:, None], g)
def wind(t, d=4., g=-26, rise=.5, down=.5): x = tt(d); m = lambda s: .55 + .45 * np.sin(TAU * .23 * x + s) * np.sin(TAU * .11 * x + 2 * s); y = np.stack([noise(d, [(0, 420), (.35, 700), (.7, 380), (1, 560)], .55) * m(s) + .4 * noise(d, [(0, 180), (1, 200)], .8) for s in (0, 1.3)], 1); put('sfx', t, y * np.minimum(1, np.minimum(x / rise, (d - x) / down))[:, None], g)
def crowd(t, d=4., g=-16, vol=None, muffle=None, near=-8, rise=.05, down=.05, a=0., **k):  # vol and muffle: [(0..1 of the span, value)]; muffle 1 = heard from under the earth
    n = L(d); y = open_up(f'{AQ}/assets/sound/crowd.wav'); p = open_up(f'{AQ}/assets/sound/crowd_near.wav'); i = (L(a) + np.arange(n)) % len(y); y = y[i] / np.sqrt((y ** 2).mean()) * .12; p = p[i] / np.sqrt((p ** 2).mean()) * .12; x = tt(d); m = filt(y, 60, 260) * 1.5; bright = filt(y, 170, 6500) + p * db(near); q = curve(d, *muffle)[:, None] if muffle else 0.; v = curve(d, *vol)[:, None] if vol else 1.; put('sfx', t, (bright * (1 - q) + m * q) * v * np.minimum(1, np.minimum(x / rise, (d - x) / down))[:, None], g, 0, -18)
def horn(t, g=-18, pan=0., tone=1.): x = tt(.62); f = tone * np.interp(x, [0, .10, .30, .36, .46, .62], [230, 430, 455, 455, 300, 215]); s = np.tanh(2.4 * np.sin(TAU * np.cumsum(f) / SR) + .8 * np.sin(2 * TAU * np.cumsum(f) / SR)); y = filt(s, 350, 3600) * np.interp(x, [0, .04, .5, .62], [0, 1, .8, 0]) * (1 + .3 * np.sin(TAU * 31 * x)); put('sfx', t, norm(y) * .5, g, pan, -10)
def engine(t, d=1.6, g=-20, since=.9, stop=.1, tone=1.):  # old car: rhythmic explosions
    n = L(d); y = np.zeros(n + 6000); u = 0.
    while u < d: a = L(u); m = 3600; x = np.arange(m) / SR; y[a:a + m] += (np.sin(TAU * 74 * tone * x) * np.exp(-x * 34) + .5 * filt(rng.normal(size=m), 200, 1800) * np.exp(-x * 90)) * rng.uniform(.6, 1); u += rng.normal(.062, .005) / tone
    y = y[:n] * curve(d, (0, 0), (.25, 1), (.7, .8), (1, 0)); put('sfx', t, norm(y) * .6, g, np.array([since, stop]), -14)
def hammer(t, n=4, step=.23, g=-18, pan=0.):
    for i in range(int(n)): x = tt(.12); y = sum(np.sin(TAU * f * x) * np.exp(-x * q) for f, q in ((410, 38), (890, 60), (1730, 90))) + .8 * rng.normal(size=len(x)) * np.exp(-x * 300); put('sfx', t + i * step + rng.normal() * .008, norm(y) * .6, g + rng.uniform(-3, 0), pan, -10)
def canvas(t, g=-18, pan=0.): real(t, f'cloth_cloth{1 + int(t * 9) % 4}', g, pan, .5, -13); put('sfx', t - .06, noise(.3, [(0, 500), (.4, 1500), (1, 400)], .9, [(0, 0), (.35, 1), (1, 0)]), g - 2, pan, -13)
def coin(t, g=-16, pan=.2): real(t, 'chime_ding_03', g, pan, 1.25, -12); real(t + .06, 'chime_ding_01', g - 5, pan, 1.6, -12)
def crockery(t, g=-20, pan=0.): x = tt(.3); put('sfx', t, norm(sum(np.sin(TAU * f * x) * np.exp(-x * q) for f, q in ((1850, 26), (2930, 34), (4700, 50)))) * .5, g, pan, -11)
def collapse(t, d=1.6, g=-4):  # the tunnel collapses: thunder, blows of stone, dust
    real(t + .15, 'rumble_thunder_01', g - 2, 0, .9, -12); put('sfx', t - .1, noise(d + .5, [(0, 70), (.3, 120), (1, 60)], 1., [(0, 0), (.15, 1), (.5, .7), (1, 0)]), g + 2); [stone(t + d * u, g - 2 - 5 * abs(u - .25), rng.uniform(.8, 1.5), rng.uniform(-.7, .7)) for u in (.04, .13, .22, .30, .41, .55, .72)]; gravel(t, d * 1.3, g - 12, 60); put('sfx', t + .25, noise(d + .6, [(0, 1500), (.4, 700), (1, 350)], 1.1, [(0, 0), (.15, 1), (1, 0)]), g - 9, 0, -10)
def pickaxe(t, g=-12, pan=-.3): x = tt(.4); y = sum(np.sin(TAU * f * x + i) * np.exp(-x * (13 + 5 * i)) / (1 + .5 * i) for i, f in enumerate((2380, 3710, 5240, 6900))) * .6; put('sfx', t, y * .4, g - 4, pan, -8); cobble(t, g + 1, pan, 620); real(t, 'thud_impactSoft_heavy_001', g, pan, 1.2, -13); gravel(t + .05, .35, g - 10, 7, pan)
def pa(t, g=-15, pan=.3): put('sfx', t, noise(.30, [(0, 1400), (.5, 2600), (1, 900)], .8, [(0, 0), (.2, 1), (.6, .6), (1, 0)]), g, pan, -13); gravel(t + .22, .4, g - 7, 12, pan)
def dig(t, d=2., g=-12, step=.46):  # pickaxe on one side, shovel on the other
    i = 0
    while i * step < d: (pickaxe(t + i * step, g, -.35) if i % 2 == 0 else pa(t + i * step, g - 2, .35)); i += 1
def cord(t, d=1., g=-24): range_(t, d, g, 34, 40, 14)
def open_up_stones(t, d=1., g=-6): [stone(t + d * u, g - 7 * u, rng.uniform(.9, 1.6), rng.uniform(-.6, .6)) for u in (.0, .16, .27, .42, .6, .85)]; gravel(t, d * 1.4, g - 12, 40)
def cloth(t, g=-16, pan=0., tone=.8): real(t, f'cloth_cloth{1 + int(t * 5) % 4}', g, pan, tone, -13)
def thump(t, g=-10): boom(t, g, 78, 44, 13, .4); boom(t + .19, g - 4, 92, 52, 17, .3)
def heartbeat(t, d=2., g=-12, step=.8): [thump(t + i * step, g) for i in range(int(d / step) + 1)]
def going_up(t, d=1.2, g=-18, f0=180, f1=760): x = tt(d); f = f0 * (f1 / f0) ** ((x / d) ** 1.25); ph = TAU * np.cumsum(f) / SR; e = (x / d) ** 1.7 * np.minimum(1, (d - x) / .02); y = (np.sin(ph) + .5 * np.sin(ph * 1.503)) * e * .3 + noise(d, [(0, 300), (1, 5200)], .8) * e * 1.1; put('sfx', t, y, g, 0, -12)
def press(t, d=1.5, g=-20, step=.17):  # newspaper press
    i = 0
    while i * step < d: x = tt(.09); put('sfx', t + i * step, norm(filt(rng.normal(size=len(x)), 250 if i % 2 else 900, 1500 if i % 2 else 4200) * np.exp(-x * 55)) * .6, g - (i % 2) * 2, (-.3, .3)[i % 2], -12); i += 1
def telegraph(t, d=1.2, g=-24, pan=.4):
    u = 0.
    while u < d: k = rng.choice([.05, .14]); x = tt(k); put('sfx', t + u, np.sign(np.sin(TAU * 610 * x)) * .25 * np.minimum(1, np.minimum(x / .003, (k - x) / .004)), g, pan, -14); u += k + .06
def cricket(t, d=3., g=-34, pan=.5):
    u = 0.
    while u < d: x = tt(.05); [put('sfx', t + u + j * .062, np.sin(TAU * 4300 * x) * np.sin(np.pi * x / .05), g, pan) for j in range(3)]; u += rng.uniform(.5, .9)
# ---------- music ----------
NOTES = {n: i for i, n in enumerate(('C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'G#', 'A', 'Bb', 'B'))}
def hz(n): return n if isinstance(n, (int, float)) else 440 * 2 ** ((NOTES[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)
def finger(t, n, g=-18, d=1.1, pan=0., br=.6, dry=1.):  # plucked string; br = brightness; dry < 1 = muffled banjo
    f = hz(n); m = max(2, int(SR / f)); y = np.zeros(L(d)); b = filt(rng.normal(size=m * 3), None, min(1200 + 9000 * br, 20000))[m:2 * m]; b -= b.mean(); b = b - .6 * np.roll(b, max(1, m // 7)); y[:min(m, len(y))] = b[:len(y)]; q = (.988 if f > 200 else .993) * dry
    for i in range(m, len(y), m): s = y[i - m:i]; y[i:i + m] = (.5 * (s + np.roll(s, 1)) * q)[:len(y) - i]
    y = y + .25 * filt(y, 500, 2500); put('music', t, norm(y) * .5 * np.minimum(1, (d - tt(d)) / .05), g, pan, -10)
def banjo(t, d=4., notes=(), step=.14, g=-18, loose=.6, accent=4, br=.8, vol=None, human=.006):  # notes in a loop; '-' = rest
    i = 0
    while i * step < d - .02:
        n = notes[i % len(notes)]
        if n != '-': finger(t + i * step + rng.normal() * human, n, g + (0 if i % accent == 0 else -3.5) + (float(np.interp(i * step / d, [a for a, _ in vol], [b for _, b in vol])) if vol else 0), loose, (-.35, .1, .35, 0)[i % 4], br, .985)
        i += 1
def key_hit(t, n, g=-17, d=2.8, pan=0.): f = hz(n); x = tt(d); y = sum(np.sin(TAU * f * k * np.sqrt(1 + .0004 * k * k) * x + k) * np.exp(-x * (.9 + .5 * k)) / k ** 1.35 for k in range(1, 9)); put('music', t, norm(y) * .5 * np.minimum(1, x / .004) * np.minimum(1, (d - x) / .2), g, pan, -5)
def piano(t, notes=(), step=.9, g=-17, d=2.8): [key_hit(t + i * step, n, g, d, (-.25, .25)[i % 2]) for i, n in enumerate(notes) if n != '-']
def bed(t, d=4., notes=('D2', 'A2'), g=-18, cut_at=600, rise=.6, down=.6):
    x = tt(d); y = np.zeros((len(x), 2))
    for n in notes:
        for s in (-1, 1): y[:, (s + 1) // 2] += 2 * ((hz(n) * (1 + s * .0021) * x + rng.random()) % 1) - 1
    y = filt(y, 35, cut_at); y *= (1 + .18 * np.sin(TAU * .31 * x))[:, None] * np.minimum(1, np.minimum(x / max(rise, .01), (d - x) / max(down, .01)))[:, None]; put('music', t, y / np.abs(y).max() * .5, g, 0, -10)
def fiddle(t, notes=(('D4', 1.),), g=-18, pan=.1):  # bow: note, duration
    f, e = [], []
    for n, d in notes: k = L(d); u = np.linspace(0, 1, k); f.append(np.full(k, hz(n))); e.append(np.interp(u, [0, .18, .7, 1], [.35, 1, .85, .35]))
    f, e = np.concatenate(f), np.concatenate(e); w = np.hanning(2401); w /= w.sum(); f = np.exp(fftconvolve(np.pad(np.log(f), 1200, 'edge'), w, 'valid')); x = np.arange(len(f)) / SR; f = f * (1 + .006 * np.sin(TAU * 5.4 * x) * np.clip(x / .5, 0, 1)); ph = np.cumsum(f) / SR; y = 2 * (ph % 1) - 1 + .5 * (2 * ((ph * 1.0015) % 1) - 1); y = .55 * filt(y, 250, 900) + .5 * filt(y, 1000, 1700) + .22 * filt(y, 2300, 3600) + .02 * rng.normal(size=len(y)); put('music', t, norm(y * e * np.minimum(1, np.minimum(x / .12, (x[-1] - x) / .25))) * .5, g, pan, -5)
def knock(t, d=4., step=.56, g=-16):  # foot on the ground and clap
    i = 0
    while i * step / 2 < d - .05: x = tt(.25); put('music', t + i * step / 2, np.sin(TAU * (52 + 60 * np.exp(-x * 40)) * x) * np.exp(-x * 16) if i % 2 == 0 else filt(rng.normal(size=len(x)), 900, 3800) * np.exp(-x * 38) * .5, g - (i % 2) * 3, 0, -12); i += 1
def pulse(t, d=4., step=.6, n='D2', g=-16):
    i = 0
    while i * step < d - .02: x = tt(.5); f = hz(n); put('music', t + i * step, np.tanh(1.8 * np.sin(TAU * f * x)) * np.exp(-x * 7) * np.minimum(1, x / .006), g - (0 if i % 2 == 0 else 3), 0, -14); i += 1
# ---------- mix ----------
def automation(k, m, f=lambda v: v): x = np.arange(N) / SR; return np.interp(x, [T.sec(a, m) for a, _ in k], [f(b) for _, b in k])
def mixing(F, m, folder, voice):
    x = tt(1.9); ir = np.stack([filt(rng.normal(size=len(x)) * np.exp(-x * 3.6), 170, 4800) for _ in range(2)], 1); ir[:L(.012)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); room = lambda b: np.stack([fftconvolve(B[b][:, k], ir[:, k])[:len(B[b])] for k in (0, 1)], 1)
    mus, sfx = (B['music'] + room('music_room'))[:N], (B['sfx'] + room('room'))[:N]; M = F.get('mixing', {})
    if 'music_muffle' in M: q = automation(M['music_muffle'], m)[:, None]; mus = mus * (1 - q) + filt(mus, None, 420) * q
    if 'music_vol' in M: mus = mus * automation(M['music_vol'], m, lambda v: float(db(v)))[:, None]
    sr, v = wavfile.read(voice); v = v.astype(float) / (32768 if v.dtype == np.int16 else 1); v = v if v.ndim == 1 else v.mean(1); v = resample_poly(v, SR, sr) if sr != SR else v; v = np.r_[np.zeros(L(F.get('delay', 0))), v]; v = np.pad(v, (0, max(0, N - len(v))))[:N]
    v = filt(v, 75, None); e = np.sqrt(np.maximum(1e-9, sosfilt(butter(1, 9, 'low', fs=SR, output='sos'), v ** 2))); r = np.clip(e / np.quantile(e, .85), .35, 3); v = v / r ** .35; v += .18 * filt(v, 3500, 11000); v = v / np.sqrt((v[np.abs(v) > .02] ** 2).mean()) * db(-17.5); c = np.clip(e / np.quantile(e, .8), 0, 1); d1, d2 = 1 - .45 * c, 1 - .42 * c
    GM, GS = db(M.get('GM', 2)), db(M.get('GS', -7)); mix = v[:, None] + mus * d1[:, None] * GM + sfx * d2[:, None] * GS; end = np.minimum(1, (N - np.arange(N)) / L(M.get('end', .3))); mix *= end[:, None]; os.makedirs(folder, exist_ok=True)
    g = lambda n, y: wavfile.write(f'{folder}/{n}.wav', SR, (np.clip(y, -1, 1) * 32767).astype(np.int16)); g('music', mus * GM); g('effects', sfx * GS); g('mix_raw', np.tanh(mix * 1.15) / 1.02); R = lambda y: round(20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)); h = SR
    print('second: voice / music / effects'); print('  '.join(f'{k}:{R(v[k * h:(k + 1) * h])}/{R((mus * d1[:, None] * GM)[k * h:(k + 1) * h])}/{R((sfx * d2[:, None] * GS)[k * h:(k + 1) * h])}' for k in range(N // h)))
def main():
    FJ, folder = sys.argv[1:3]; F = json.load(open(FJ, encoding='utf-8')); PF = os.path.dirname(os.path.abspath(FJ)); V = f'{PF}/{F["voice"]}'; m = T.cues(F, T.Speech(f'{V}/voice.words.json', f'{V}/lines.json', F.get('delay', 0))); begin(F['duration']); G = globals()
    for q in F['sound']:
        t, name, k = T.sec(q[0], m), q[1], dict(q[2]) if len(q) > 2 else {}
        if 'until' in k: k['d'] = T.sec(k.pop('until'), m) - t
        G[name](t, **k)
    mixing(F, m, folder, f'{V}/voice.wav')
if __name__ == '__main__': main()
