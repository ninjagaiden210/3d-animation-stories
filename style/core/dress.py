"""Paints and builds the characters. Run it outside Blender:
    python style/core/dress.py style/cast.json style/tex style/models [names...]
Uses engine/clothing.py (painting) and engine/cast.py (building). The field "moustache": 1 leaves hair only above the lip."""
import json, os, subprocess, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ENGINE = os.path.join(HERE, '..', '..', 'engine')
BL = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')

def so_moustache(hashes, strong=1.6):
    m = cv2.imread(hashes, 0).astype(np.float32); H, W = m.shape
    y, x = np.mgrid[0:H, 0:W]; x = x / W; y = y / H; d = np.abs(x - .5)
    # curved band between the nose and the mouth, with drooping tips
    middle = .384 + 1.6 * d ** 2; wid = .0125 * (1 - (d / .066) ** 4).clip(0, 1)
    f = np.clip(1 - np.abs(y - middle) / np.maximum(wid, 1e-4), 0, 1) * (d < .066)
    f = cv2.GaussianBlur((f > .05).astype(np.float32), (0, 0), 2.2)
    cv2.imwrite(hashes, np.clip(np.maximum(m * .16, f * 255), 0, 255).astype(np.uint8))

if __name__ == '__main__':
    cast, tex, outlet = sys.argv[1:4]; E = json.load(open(cast, encoding='utf-8'))
    for n in sys.argv[4:] or list(E):
        subprocess.run([sys.executable, f'{ENGINE}/clothing.py', cast, tex, n], check=True)
        if E[n].get('moustache'): so_moustache(f'{tex}/{n}_beard.png')
        r = subprocess.run([BL, '-b', '--factory-startup', '--python', f'{ENGINE}/cast.py', '--', cast, n, tex, f'{outlet}/{n}.blend'], capture_output=True, text=True)
        print(n, 'ready' if 'SAVED' in r.stdout else r.stdout[-1500:] + r.stderr[-1500:])
