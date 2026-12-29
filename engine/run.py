# Runs one take. blender -b --factory-startup --python engine/run.py -- <film.json> <take> <height of the smaller side> <samples> <folder> <frames: all | step:N | a-b[/n] | 1,2,3> [blur 0/1]
import bpy, sys, os, json, time, importlib, traceback, numpy as np
AQ = os.path.dirname(os.path.abspath(__file__)); a = sys.argv[sys.argv.index('--') + 1:]; FJ = os.path.abspath(a[0]); PF = os.path.dirname(FJ); sys.path[:0] = [AQ, PF]; import base as B, timing as T, recorder as G, stage as PL
def load(FJ):
    F = json.load(open(FJ, encoding='utf-8')); PF = os.path.dirname(FJ); speech = T.Speech(f'{PF}/{F["voice"]}/voice.words.json', f'{PF}/{F["voice"]}/lines.json', F.get('delay', 0)); return F, T.cues(F, speech)
def window(F, m, take): fps = F['fps']; return int(round(T.sec(take['since'], m) * fps)), int(round(T.sec(take['until'], m) * fps)) - 1
def main():
    F, m = load(FJ); take = next(x for x in F['takes'] if x['name'] == a[1]); fps = F['fps']; B.use_fps(fps); f0, f1 = window(F, m, take); side, am, folder = int(a[2]), int(a[3]), os.path.abspath(a[4]); os.makedirs(folder, exist_ok=True); q = a[5] if len(a) > 5 else 'all'
    leftover = folder.rstrip('/\\').endswith('leftover'); end = f1 + (int(take.get('leftover', 0)) if leftover else 0)  # folder .../leftover: only the frames after the end, for the blend
    if leftover: Q = list(range(f1 + 1, end + 1))
    elif q == 'all': Q = list(range(f0, f1 + 1))
    elif q.startswith('step:'): Q = list(range(f0, f1 + 1, int(q[len('step:'):])))
    elif '-' in q: p = q.split('/'); x, y = map(int, p[0].split('-')); Q = list(range(max(x, f0), min(y, f1) + 1, int(p[1]) if len(p) > 1 else 1))
    else: Q = [int(x) for x in q.split(',') if f0 <= int(x) <= f1]
    Q = [k for k in Q if not os.path.exists(f'{folder}/q_{k:05d}.png')]
    if not Q: print('NOTHING', a[1]); return
    blurring = (a[6] == '1') if len(a) > 6 else True; pre = int(.6 * fps); i0 = f0 - pre; t = np.arange(i0, end + 4) / fps; W, H = F['format']; esc = side / min(W, H); G.frames(sorted({k + d for k in Q for d in (-1, 0, 1)}), i0); t0 = time.time(); PL.clean(); PL.prepare(round(W * esc / 2) * 2, round(H * esc / 2) * 2, fps, am, blurring)
    M = importlib.import_module(F['module']); ctx = dict(t=t, t_end=(f1 + 3) / fps, m=m, F=F, take=take, sec=lambda v: T.sec(v, m), vertical=H > W, PF=PF, side=side); getattr(M, take['scene'])(ctx, **take.get('data', {})); cam = PL.camera(t, take['camera'], m, take.get('shake', 1), [(T.sec(s, m), f) for s, f in take.get('shakes', [])]); hasattr(M, 'after') and M.after(ctx, cam); print(f'BUILT {a[1]} {time.time() - t0:.1f}s, {len(Q)} frames from {f0} to {f1}', flush=True); S = bpy.context.scene; S.frame_start, S.frame_end = min(Q) - 1, max(Q) + 1; t1 = time.time()
    for n, k in enumerate(Q):
        S.frame_set(k); tmp = f'{folder}/_{a[1]}_{os.getpid()}.png'; S.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, f'{folder}/q_{k:05d}.png')
        if n in (0, 4) or n % 25 == 24: print(f'FRAME {k} {(time.time() - t1) / (n + 1):.2f}s/frame', flush=True)
    print('END', a[1], f'{(time.time() - t1) / len(Q):.2f}s/frame', flush=True)
if __name__ == '__main__':
    try: main()
    except Exception: traceback.print_exc(); print('FAILED', a[1], flush=True); os._exit(1)
