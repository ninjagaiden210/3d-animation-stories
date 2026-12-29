"""Commands (from this folder):  run.bat <command>
    new <name> [horizontal]          creates films/<name>/script.json
    read <name>                      records the voice, picks the scenes, lists what is missing
    frames <name> [take[:n,n]]       quick pictures of each scene on one sheet
    preview <name>                   light video for approval
    final <name>                     full quality video
    test                             checks the installation
    report                           packs the error logs in one file"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); os.chdir(ROOT)
import locate, load   # load also puts engine/ and core/ on the path
sys.stdout.reconfigure(encoding='utf-8', errors='replace'); sys.stderr.reconfigure(encoding='utf-8', errors='replace')
PY = sys.executable; REG = 'programs/logs'
def shout(m): print('\nERROR: ' + m, flush=True); os.makedirs(REG, exist_ok=True); open(f'{REG}/errors.txt', 'a', encoding='utf-8').write(time.strftime('\n%Y-%m-%d %H:%M ') + ' '.join(sys.argv[1:]) + '\n' + m + '\n'); print('If you cannot solve it: run.bat report', flush=True); sys.exit(1)
def run(cmd, name, shows=None):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace'); s = (r.stdout or '') + (r.stderr or '')
    if r.returncode: shout(f'{name} stopped\n' + s[-2500:])
    if shows: [print('  ' + l) for l in s.splitlines() if re.search(shows, l)]
    return s
def folder(n):
    if not re.fullmatch(r'[a-zA-Z0-9_\-]+', n): shout('the film name can only have plain letters, numbers, _ and -')
    return f'films/{n}'
def parse(p):
    try: return json.load(open(p, encoding='utf-8-sig'))
    except FileNotFoundError: shout(f'could not find {p}')
    except json.JSONDecodeError as e: shout(f'{p} has a typing error on line {e.lineno}: {e.msg}')
def digest(*x): return hashlib.sha1(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
def hashes(*L): return [hashlib.sha1(open(p, 'rb').read()).hexdigest() for p in L]

KEY_NAMES = dict(mix='mixing')
def new(n, *k):
    D = folder(n)
    if os.path.exists(f'{D}/script.json'): shout(f'{D} already exists')
    os.makedirs(D, exist_ok=True); json.dump(dict(format='horizontal' if 'horizontal' in k else 'vertical', voice='am_michael', speed=1.03, gap=.3, pauses={}, lines=['Write one short sentence per line.', 'Each sentence becomes one scene.']), open(f'{D}/script.json', 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print(f'created {D}/script.json')
def read_film(n):
    D = folder(n); J = {KEY_NAMES.get(k, k): v for k, v in parse(f'{D}/script.json').items()}; A = f'{D}/audio'; voice = digest({k: J.get(k) for k in ('voice', 'speed', 'gap', 'pauses', 'lines')}); mark = f'{A}/_since.txt'
    if not (os.path.exists(mark) and open(mark).read() == voice): print('Recording the voice...', flush=True); os.makedirs(A, exist_ok=True); json.dump(J, open(f'{A}/_script.json', 'w', encoding='utf-8'), ensure_ascii=False); run([PY, f'{HERE}/narrate.py', f'{A}/_script.json', A], 'the voice', r'voice ready'); open(mark, 'w').write(voice)
    s = run([PY, f'{HERE}/reader.py', A, f'{D}/film.json', J.get('format', 'vertical'), *[f'{a}={b}' for a, b in J.get('cast', {}).items()]], 'the reader', '.')
    if not os.path.exists(f'{D}/film.json'): return s
    F = parse(f'{D}/film.json')
    F.setdefault('captions', {}).setdefault('cuts', 1)
    for k in ('captions', 'mixing'):
        if J.get(k): F[k] = {**F.get(k, {}), **J[k]}
    json.dump(F, open(f'{D}/film.json', 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print(f'\n{len(F["takes"])} takes, {F["duration"]:.1f} s. Takes: ' + ', '.join(t['name'] for t in F['takes'])); return s
def persons(F):
    """builds the people the film uses that do not exist yet"""
    import load; Fi = load.cards(); N = set()
    for t in F['takes']:
        tx = open(f'{Fi[t["scene"]]["folder"]}/scene.py', encoding='utf-8').read(); N |= set(re.findall(r"person\(\s*'([^']+)'", tx)) | ({'survivor', 'rescuer'} & set(re.findall(r'\w+', tx)))
    Q = {F.get('cast', {}).get(x, x) for x in N}; missing = [q for q in sorted(Q) if not os.path.exists(f'{HERE}/models/{q.replace("+", "_")}.blend')]
    if missing: print('Building ' + ', '.join(missing), flush=True); people(*missing)
def people(*n):
    H = [x for x in n if x in ('survivor', 'rescuer')]; O = [x for x in n if x not in H]
    if H: run([PY, f'{HERE}/core/dress.py', f'{HERE}/cast.json', f'{HERE}/tex', f'{HERE}/models', *H], 'building the people', 'ready')
    if O: run([PY, f'{HERE}/core/people.py', *O], 'building the people', 'ready')
def marks(F, D): import timing as T; V = f'{D}/{F["voice"]}'; m = T.cues(F, T.Speech(f'{V}/voice.words.json', f'{V}/lines.json', F.get('delay', 0))); return m, T
def clean_stale(F, D, Q, settings):
    """finished frames are kept; if a scene changed, its old frames are removed (only from the work folder)"""
    import load; m, T = marks(F, D); Fi = load.cards(); nuc = hashes(*sorted(glob.glob(f'{HERE}/core/*.py')), *sorted(glob.glob(f'{HERE}/my_scenes/*.py')), f'{HERE}/load.py', f'{HERE}/people.json'); S = f'{Q}/_versions.json'; V = json.load(open(S)) if os.path.exists(S) else {}; N = {}; Fps = F['fps']; worth = set()
    for t in F['takes']:
        a, b = round(T.sec(t['since'], m) * Fps), round(T.sec(t['until'], m) * Fps); s = digest(t, {k: v for k, v in m.items() if k.startswith(t['name'][:0] + 't' + t['name'][:2])}, a, b, nuc, hashes(*sorted(glob.glob(f'{Fi[t["scene"]]["folder"]}/*.py'))), F.get('cast'), settings); N[t['name']] = s
        if V.get(t['name']) == s: worth |= set(range(a, b))
    for p in glob.glob(f'{Q}/q_*.png'):
        if int(p[-9:-4]) not in worth: os.remove(p)
    os.makedirs(Q, exist_ok=True); json.dump(N, open(S, 'w'))
def film_takes(F, D, Q, side, am, step, bor):
    """one take at a time: two together fill the graphics card and run slower"""
    m, T = marks(F, D); lim = [(t['name'], round(T.sec(t['since'], m) * F['fps']), round(T.sec(t['until'], m) * F['fps'])) for t in F['takes']]; tot = sum(len(range(a, b, step)) for _, a, b in lim); t0 = time.time(); start = len(glob.glob(f'{Q}/q_*.png')); os.makedirs(REG, exist_ok=True)
    for n, a, b in lim:
        for tent in range(2):
            L = f'{REG}/{os.path.basename(D)}_{n}.txt'
            with open(L, 'w', encoding='utf-8') as f: subprocess.run([os.environ['BLENDER'], '-b', '--factory-startup', '--python', 'engine/run.py', '--', f'{D}/film.json', n, str(side), str(am), Q, f'step:{step}' if step > 1 else 'all', str(bor)], stdout=f, stderr=subprocess.STDOUT)
            s = open(L, encoding='utf-8', errors='replace').read()
            if re.search(r'^(END|NOTHING)', s, re.M): break
            if 'Traceback' in s: shout(f'scene {n} has an error:\n' + s[s.rfind('Traceback'):][:2500])
        else: shout(f'scene {n} stopped halfway (tried twice):\n' + s[-1500:])
        ha = len(glob.glob(f'{Q}/q_*.png')); fz = ha - start; g = time.time() - t0; print(f'  {n}: {ha} of {tot} frames' + (f', about {(tot - ha) * g / fz / 60:.0f} min left' if fz and ha < tot else ''), flush=True)
def volume(S, aim=-13):
    """sets the final loudness"""
    G = 0.
    for k in range(3):
        run(['ffmpeg', '-hide_banner', '-y', '-loglevel', 'error', '-i', f'{S}/mix_raw.wav', '-af', f'bass=f=55:g=-2:t=q:w=0.7,equalizer=f=175:t=q:w=0.9:g=2.2,equalizer=f=720:t=q:w=0.9:g=-2,equalizer=f=2900:t=q:w=1.1:g=-1.2,treble=f=8500:g=5:t=q:w=0.7,stereotools=slev=0.75,volume={G}dB,aresample=192000,alimiter=limit=0.74:attack=2:release=60:level=false,aresample=48000', '-c:a', 'pcm_s16le', f'{S}/master.wav'], 'the volume')
        s = run(['ffmpeg', '-hide_banner', '-nostats', '-i', f'{S}/master.wav', '-af', 'ebur128=peak=true', '-f', 'null', '-'], 'the volume'); I = float(re.findall(r'I:\s+(-?[\d.]+)', s)[-1]); G = round(G + aim - I, 2)
def join(F, D, Q, W, out, step, crf):
    print('Sound and captions...', flush=True); run([PY, 'engine/captions.py', f'{D}/film.json', f'{W}/l0.ass'], 'the captions', 'CHECK'); s = open(f'{W}/l0.ass', encoding='utf-8').read(); open(f'{W}/l.ass', 'w', encoding='utf-8').write(s.replace('Style: Z,Verdana,93', 'Style: Z,Poppins,90').replace('Style: Z,Verdana,58', 'Style: Z,Poppins,86').replace('Style: Z,Verdana', 'Style: Z,Poppins'))
    run([PY, f'{HERE}/sound.py', f'{D}/film.json', f'{W}/sound'], 'the sound'); volume(f'{W}/sound'); run([PY, 'engine/build.py', f'{D}/film.json', Q, f'{W}/sound', f'{W}/l.ass:fontsdir=style/fonts', out, str(step), str(crf)], 'putting the video together')
def video(n, mode):
    D = folder(n); F = parse(f'{D}/film.json'); os.makedirs(f'{D}/work', exist_ok=True); side, am, step, bor, crf = (1080, 24, 1, 1, 17) if mode == 'final' else (480, 8, 2, 0, 23); Q = f'{D}/work/{mode}'; W = f'{D}/work'; out = f'{D}/{n}_{mode}.mp4'; t0 = time.time(); persons(F); clean_stale(F, D, Q, [side, am, step, bor]); print(f'Rendering ({mode})...', flush=True); film_takes(F, D, Q, side, am, step, bor); join(F, D, Q, W, out, step, crf); print(f'\nDONE in {(time.time() - t0) / 60:.1f} min: {out}')
def frames(n, *so):
    import cv2, numpy as np
    D = folder(n); F = parse(f'{D}/film.json'); m, T = marks(F, D); persons(F); P = f'{D}/work/frames'; os.makedirs(P, exist_ok=True); [os.remove(p) for p in glob.glob(f'{P}/q_*.png')]; wanted = {x.split(':')[0]: x.split(':')[1] if ':' in x else None for x in so}; names = [t['name'] for t in F['takes']]; I = []
    for x in wanted:
        if not any(y.startswith(x) for y in names): shout(f'there is no take {x}. Takes: {", ".join(names)}')
    for t in F['takes']:
        c = next((x for x in wanted if t['name'].startswith(x)), None)
        if wanted and c is None: continue
        a, b = round(T.sec(t['since'], m) * F['fps']), round(T.sec(t['until'], m) * F['fps']) - 1; q = (wanted.get(c) if c else None) or ','.join(str(round(a + (b - a) * f)) for f in (.12, .5, .9)); L = f'{REG}/{n}_{t["name"]}.txt'; os.makedirs(REG, exist_ok=True)
        with open(L, 'w', encoding='utf-8') as f: subprocess.run([os.environ['BLENDER'], '-b', '--factory-startup', '--python', 'engine/run.py', '--', f'{D}/film.json', t['name'], '480', '8', P, q, '0'], stdout=f, stderr=subprocess.STDOUT)
        s = open(L, encoding='utf-8', errors='replace').read()
        if 'END' not in s: shout((f'scene {t["name"]} has an error:\n' if 'Traceback' in s else f'scene {t["name"]} was interrupted (the scene may be fine; try again):\n') + s[max(0, s.rfind('Traceback')):][-2500:])
        if '-' not in q and [k for k in q.split(',') if not a <= int(k) <= b]: print(f'  NOTE {t["name"]} runs from frame {a} to {b}: skipped the ones outside')
        [print('  ' + l) for l in s.splitlines() if l.startswith(('WARNING', 'REACH', 'END'))]
        for k in q.split(',') if '-' not in q else [os.path.basename(p)[2:7] for p in sorted(glob.glob(f'{P}/q_*.png'))]:
            p = f'{P}/q_{int(k):05d}.png'
            if os.path.exists(p): i = cv2.imread(p); h = 620 if i.shape[0] > i.shape[1] else 360; i = cv2.resize(i, (int(i.shape[1] * h / i.shape[0]), h), interpolation=cv2.INTER_AREA); cv2.putText(i, f'{t["name"]} q{int(k)}', (8, 22), 0, .55, (0, 0, 0), 4); cv2.putText(i, f'{t["name"]} q{int(k)}', (8, 22), 0, .55, (255, 255, 255), 1); I.append(i)
    if not I: shout('no frame was made: check the numbers')
    c = 3 if I[0].shape[1] > I[0].shape[0] else 6; I += [np.zeros_like(I[0])] * (-len(I) % c if len(I) > c else 0); cv2.imwrite(f'{P}/sheet.jpg', np.vstack([np.hstack(I[k:k + c]) for k in range(0, len(I), c)]), [1, 88]); print(f'sheet: {P}/sheet.jpg')

def self_test():
    """voice, person, scene, sound and video: a 3-second film"""
    t0 = time.time(); n = '_test'; D = folder(n); os.makedirs(D, exist_ok=True); json.dump(dict(format='horizontal', lines=["A miner is trapped in a pocket of air, tapping on the rock."]), open(f'{D}/script.json', 'w', encoding='utf-8')); [os.remove(p) for p in glob.glob(f'{D}/audio/_since.txt') + glob.glob(f'{D}/work/preview/q_*.png') + glob.glob(f'{D}/*.mp4')]
    print('Blender: ' + os.path.basename(os.path.dirname(os.environ['BLENDER']))); read_film(n); video(n, 'preview'); p = f'{D}/{n}_preview.mp4'; s = run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,nb_frames', '-of', 'csv=p=0', p], 'the check'); L = glob.glob(f'{REG}/{n}_*person*.txt') + glob.glob(f'{REG}/_test_*.txt'); v = re.findall(r'END \S+ ([\d.]+)s/frame', open(L[0], encoding='utf-8', errors='replace').read())
    import cv2; i = cv2.imread(f'{D}/work/preview/' + sorted(x for x in os.listdir(f'{D}/work/preview') if x.startswith('q_'))[20])
    if 'video' not in s or 'audio' not in s or i.std() < 12: shout(f'the test video came out wrong: {s} contrast {i.std():.1f}')
    v = float(v[0]) if v else 0; print(f'\nALL GOOD. Each preview frame takes {v:.2f} s: a 20-second preview takes about {max(1, 240 * v / 60 + .5):.0f} min. Test done in {(time.time() - t0) / 60:.1f} min.')
def report():
    """a single file, without names, e-mail or personal folders"""
    import zipfile
    home = os.path.expanduser('~'); strip_off = [x for x in {ROOT, home, os.environ.get('USERNAME', ''), os.environ.get('COMPUTERNAME', ''), os.path.basename(home)} if len(x) > 2]
    def cleaned(s):
        for x in sorted(strip_off, key=len, reverse=True):
            for y in {x, x.replace('\\', '/'), x.replace('\\', '\\\\')}: s = re.sub(re.escape(y), '<folder>' if len(x) > 14 else '<name>', s, flags=re.I)
        return re.sub(r'[\w.+-]+@[\w-]+\.\w+', '<e-mail>', re.sub(r'(?i)([a-z]:[\\/]+users[\\/]+)[^\\/\s"\']+', r'\1<name>', s))
    I = subprocess.run(['powershell', '-NoProfile', '-Command', "$o=Get-CimInstance Win32_OperatingSystem; 'Windows: '+$o.Caption+' '+$o.Version; 'Memory GB: '+[math]::Round($o.TotalVisibleMemorySize/1MB); Get-CimInstance Win32_VideoController | ForEach-Object {'Video: '+$_.Name+' '+$_.DriverVersion}"], capture_output=True, text=True, errors='replace').stdout; out = 'REPORT.zip'
    try: b = locate.blender(); b = subprocess.run([b, '--version'], capture_output=True, text=True).stdout.splitlines()[0]
    except BaseException as e: b = f'not found: {e}'
    free = shutil.disk_usage('.').free / 1e9; L = [p for p in glob.glob('programs/*.log') + glob.glob(f'{REG}/*.txt') if os.path.getsize(p)]; L = sorted(L, key=os.path.getmtime)[-25:]
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('computer.txt', cleaned(f'{I}\nBlender: {b}\nFree space GB: {free:.0f}\nPython {sys.version}\n'))
        for p in L: z.writestr(os.path.basename(p), cleaned(open(p, encoding='utf-8', errors='replace').read()[-60000:]))
    print(f'Created {out} ({len(L)} logs, without your user name or folders). Attach it to an issue.')

if __name__ == '__main__':
    a = sys.argv[1:]; C = dict(new=new, read=read_film, frames=frames, test=self_test, report=report, preview=lambda n: video(n, 'preview'), final=lambda n: video(n, 'final'))
    if not a or a[0] not in C: print(__doc__); sys.exit(0 if not a else 1)
    if a[0] not in ('report', 'new'):
        locate.prepare()
        if not shutil.which('ffmpeg'): shout('FFmpeg not found. Run INSTALL.bat again.')
    try: C[a[0]](*a[1:])
    except TypeError as e:
        if 'positional argument' in str(e): print(__doc__); sys.exit(1)
        raise
    except Exception: import traceback; shout(traceback.format_exc())
