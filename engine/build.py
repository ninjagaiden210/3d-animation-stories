# Joins frames + captions + sound into the MP4, without personal data. python engine/build.py <film.json> <frames folder> <sound folder> <captions.ass> <output.mp4> [step] [crf]
import json, sys, os, glob, subprocess, re
FJ, Q, S, A, O = sys.argv[1:6]; step = int(sys.argv[6]) if len(sys.argv) > 6 else 1; crf = sys.argv[7] if len(sys.argv) > 7 else '17'; F = json.load(open(FJ, encoding='utf-8')); n = round(F['duration'] * F['fps']); W, H = F['format']; has = {int(re.search(r'q_(\d+)', p)[1]) for p in glob.glob(f'{Q}/q_*.png')}
import shutil; L = f'{Q}/_seq'; sob = {int(re.search(r'q_(\d+)', p)[1]): p for p in glob.glob(f'{Q}/leftover/q_*.png')}
def blended(k, base):  # k = frame; base = its file. blends with the leftover of the previous take
    import cv2; g = [j for j in sob if abs(j - k) < 60]; i, f = min(g), max(g); u = (k - i + 1) / (f - i + 2); u = u * u * (3 - 2 * u); A, B_ = cv2.imread(sob[k]).astype('float32'), cv2.imread(base).astype('float32'); cv2.imwrite(f'{L}/q_{k:05d}.png', (A * (1 - u) + B_ * u + .5).clip(0, 255).astype('uint8'))
if step == 1:
    missing = [k for k in range(n) if k not in has]
    if missing: print('MISSING FRAMES', len(missing), missing[:12]); sys.exit(1)
    shutil.rmtree(L, ignore_errors=True); os.makedirs(L); [blended(k, f'{Q}/q_{k:05d}.png') if k in sob else os.link(f'{Q}/q_{k:05d}.png', f'{L}/q_{k:05d}.png') for k in range(n)]
else:  # preview: each frame stays on screen until the next one
    ks = sorted(k for k in has if k < n); shutil.rmtree(L, ignore_errors=True); os.makedirs(L); j = 0
    for k in range(n):
        while j + 1 < len(ks) and ks[j + 1] <= k: j += 1
        blended(k, f'{Q}/q_{ks[j]:05d}.png') if k in sob else os.link(f'{Q}/q_{ks[j]:05d}.png', f'{L}/q_{k:05d}.png')
ent = ['-framerate', str(F['fps']), '-start_number', '0', '-i', f'{L}/q_%05d.png']; esc = ''
r = subprocess.run(['ffmpeg', '-hide_banner', '-y', '-loglevel', 'error', *ent, '-i', f'{S}/master.wav', '-vf', f'{esc}scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,ass={A}', '-c:v', 'libx264', '-preset', 'slow' if step == 1 else 'fast', '-crf', crf, '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-t', str(F['duration']), '-map_metadata', '-1', '-movflags', '+faststart', O])
shutil.rmtree(L, ignore_errors=True)
if r.returncode: sys.exit(r.returncode)
print(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames', '-of', 'default=nw=1', O], capture_output=True, text=True).stdout.replace('\n', '  ')); e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', O, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; print('  '.join(x.strip() for x in e.splitlines()[-14:] if re.search(r'I:|LRA:|Peak:', x)))
