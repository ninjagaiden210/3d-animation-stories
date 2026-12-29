# Paints the clothes and the masks of a character from the Rocketbox pieces. python engine/clothing.py <cast.json> <tex folder> [names...]
import cv2, json, sys, os, glob, numpy as np
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'people') + '/'
hexa = lambda c: np.array([int(c[i:i + 2], 16) for i in (5, 3, 1)], np.float32) / 255  # BGR
def parse(n, f): p = glob.glob(f'{G}{n}/*_{f}.jpg')[0]; return cv2.imread(p).astype(np.float32) / 255
def areas(H, W, woman=False):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); x /= W; y /= H; xs = np.minimum(x, 1 - x)
    if woman: a = dict(trousers=(xs < .335) & (y > .53), trunk=(xs >= .275), limb=(xs < .29) & (y > .28) & (y < .53), hand=(xs < .2) & (y < .28), shoe=(xs > .10) & (xs < .33) & (y < .30)); a['hand'] &= ~a['shoe'] | (xs < .13); a['shoe'] &= ~a['hand']; return a, x, y
    sap = ((xs > .235) & (xs < .30) & (y > .70)) | ((xs > .20) & (xs < .42) & (y > .84)); return dict(trousers=(xs < .312) & (y < .455), trunk=(xs >= .30) & ~sap, limb=(xs < .31) & (y > .425) & (y < .835) & ~sap, hand=(xs < .25) & (y >= .835) & ~sap, shoe=sap), x, y
def region(n, H, W):  # class of the bone at each point of the texture: 0 trunk 1 leg 2 arm 3 hand 4 foot
    d = np.load(f'{G}{n}/region.npz'); r = np.full((H, W), 255, np.uint8)
    for t, c, z in zip(d['uv'], d['c'], d['z']): c = 2 if c == 0 and z > 1.1 and not .31 < t[:, 0].mean() < .69 and t[:, 1].mean() > .5 else c; cv2.fillConvexPoly(r, np.round(np.c_[t[:, 0] * W, (1 - t[:, 1]) * H]).astype(np.int32), int(c))
    _, lab = cv2.distanceTransformWithLabels((r == 255).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL); tab = np.zeros(lab.max() + 1, np.uint8); tab[lab[r != 255]] = r[r != 255]; return tab[lab]
def body(f):
    n = f['body']; mu = n.startswith('Female'); im = parse(n, 'body_color'); H, W = im.shape[:2]; A, x, y = areas(H, W, mu); R = region(n, H, W); l = im.mean(2); r = f['clothing']; torso = A['trunk'] | ((R == 0) & ~A['trousers']); limb = (A['limb'] | A['hand'] | A['trousers']) & (R == 2); A['hand'] = (A['hand'] & (R != 2)) | (R == 3); A['trousers'] = A['trousers'] & ~limb & (R != 4); A['shoe'] = (A['shoe'] | (R == 4)) & (R != 0) & (R != 2) & (R != 3) & ~A['trousers']; A['trunk'] = torso & ~A['shoe'] & ~limb & ~A['hand']; A['limb'] = limb; out = im.copy(); skin = np.zeros((H, W), np.float32)
    def dye(m, color, strength=.75):
        mf = (m & (im.max(2) > .02)).astype(np.float32); g = cv2.GaussianBlur(l * mf, (0, 0), 45) / (cv2.GaussianBlur(mf, (0, 0), 45) + 1e-3) + .01; d = np.clip(l / g, .5, 1.3) ** strength; w = cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8), np.ones((3, 3))).astype(np.float32), (0, 0), .8)[..., None]; return w, hexa(color) * d[..., None]
    end = r.get('sleeve_to', .835); xs = np.minimum(x, 1 - x); sleeve = A['limb'] & ((y < end) if not mu else (xs > r.get('sleeve_to', 0))); bare = (A['limb'] & ~sleeve) | A['hand']
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); is_skin = (hsv[..., 0] < 42) & (hsv[..., 1] > .18) & (hsv[..., 2] > .33); skin = (bare & is_skin).astype(np.float32)
    if f.get('head') and skin.sum() > 100:  # arm in the tone of the face
        c = parse(f['head'], 'head_color'); h = c.shape[0]; aim = c[int(.55 * h):int(.62 * h), int(.37 * h):int(.62 * h)].reshape(-1, 3).mean(0); has = im[skin > 0].mean(0); w = cv2.GaussianBlur(skin, (0, 0), 2)[..., None]; out = out * (1 - w) + np.clip(out * aim / has, 0, 1) * w
    if 'pattern' in r: x0, y0, x1, y1 = r['pattern']; e = np.zeros((H, W), np.uint8); e[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 255; l = cv2.inpaint((np.clip(l, 0, 1) * 255).astype(np.uint8), e, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
    for k, m in (('shirt', A['trunk'] | sleeve), ('trousers', A['trousers']), ('shoe', A['shoe'])):
        if r.get(k): w, c = dye(m & (im.max(2) > .02), r[k], .75 if k != 'shoe' else .6); out = out * (1 - w) + c * w
    if r.get('vest'): w, c = dye(A['trunk'], r['vest']); out = out * (1 - w) + c * w
    for (x0, y0, x1, y1, color) in r.get('rects', []): w, c = dye((x > x0) & (x < x1) & (y > y0) & (y < y1), color); out = out * (1 - w) + c * w
    return np.clip(out, 0, 1), cv2.GaussianBlur(skin, (0, 0), 2)
def head(f):
    im = parse(f['head'], 'head_color'); H, W = im.shape[:2]; y, x = np.mgrid[0:H, 0:W].astype(np.float32); x /= W; y /= H; xs = np.minimum(x, 1 - x); c = f.get('hair', {}); forehead = c.get('forehead', .135); lim = c.get('nape', .42)
    u = np.abs(x - .5) / (.172 + c.get('hairline', 0)); face = (u < 1) & (y > forehead + .055 * u ** 5 - c.get('hairline', 0) * np.exp(-((u - .72) / .2) ** 2) + .006 * np.sin(x * 190) * np.sin(x * 77)); ear = (xs > .205) & (xs < .283) & (y > .29); m = (y < lim) & ~face & ~ear & ~((xs > .283) & (y > .385)); lu = cv2.GaussianBlur(im, (0, 0), 3).mean(2)
    if c.get('dark', True): m &= lu < c.get('light_limit', .40)
    h = cv2.morphologyEx(m.astype(np.float32), cv2.MORPH_CLOSE, np.ones((21, 21))); h = cv2.morphologyEx(h, cv2.MORPH_OPEN, np.ones((9, 9))); h = np.minimum(h, 1 - ear.astype(np.float32)); hs = cv2.GaussianBlur(h, (0, 0), 7)[..., None]; s = im * (1 - hs) + cv2.GaussianBlur(im, (0, 0), 9) * (hexa(c['color_leather']) / .5 if 'color_leather' in c else c.get('leather', .45)) * hs
    sob = np.zeros((H, W), np.uint8); dy = f.get('eyebrow', {}).get('dy', 0); gr = f.get('eyebrow', {}).get('thick', 1.)
    for C in ([(396, 267, 2), (410, 259, 4), (426, 252, 6), (446, 249, 7), (468, 251, 8), (486, 255, 8), (492, 257, 7)], [(630, 268, 2), (612, 258, 4), (594, 251, 6), (574, 249, 7), (556, 251, 8), (543, 255, 8), (538, 257, 7)]):
        C = np.array(C, float)
        for t in np.linspace(0, len(C) - 1, 300): i = min(int(t), len(C) - 2); q = C[i] + (C[i + 1] - C[i]) * (t - i); cv2.circle(sob, (int(round(q[0] * W / 1024)), int(round((q[1] + dy) * H / 1024))), int(round(q[2] * gr * W / 1024)), 255, -1)
    mouth = ((y > .605) & (x < .225)).astype(np.float32)[..., None]; tooth = (s.min(2, keepdims=True) > .30) * mouth; g = np.clip(s * np.array([1.35, 1.3, 1.3]) + np.array([.035, .03, .05]), 0, 1); s = s * (1 - mouth) + (g * (1 - tooth) + np.clip(s * 1.12, 0, 1) * tooth) * mouth; esp = np.clip(1 - np.maximum(hs[..., 0] * .8, mouth[..., 0] * (1 - .6 * tooth[..., 0])), 0, 1)
    lab = ((x - .5) / .062) ** 2 + ((y - .405) / .024) ** 2 < 1; beard = ((xs > .295) & (y > .405 + .035 * np.clip((.40 - xs) / .1, 0, 1)) & (y < .535)) | ((xs > .43) & (y > .368) & (y < .42)); beard |= (xs > .285) & (xs < .325) & (y > .30) & (y < .45); beard &= ~lab; beard = cv2.GaussianBlur(beard.astype(np.float32), (0, 0), 13) * (1 - cv2.GaussianBlur(lab.astype(np.float32), (0, 0), 4)); b = f.get('beard')
    if b: s = s * (1 - beard[..., None] * b.get('shade', .25)) + hexa(b.get('color', '#2a211c')) * beard[..., None] * b.get('shade', .25)
    skin = np.clip(1 - hs[..., 0] - mouth[..., 0], 0, 1); tone = np.array(f.get('tone_skin', [1, 1, 1]), np.float32)[::-1]; s = s * (1 - skin[..., None]) + np.clip(s * tone, 0, 1) * skin[..., None]
    return np.clip(s, 0, 1), h, sob / 255., esp, beard
if __name__ == '__main__':
    E = json.load(open(sys.argv[1], encoding='utf-8')); D = sys.argv[2]; os.makedirs(D, exist_ok=True); fol = []
    for n in sys.argv[3:] or E:
        f = E[n]; w = lambda s, i: cv2.imwrite(f'{D}/{n}_{s}.png', np.clip(i * 255, 0, 255).astype(np.uint8)); c, p = body(f); w('body', c); w('skin', p); l = [c]
        if f.get('head'): r, h, s, e, b = head(f); w('face', r); w('hair', h); w('eyebrow', s); w('shine', e); w('beard', b); l += [r, np.dstack([h, s, b])]
        fol.append(np.hstack([cv2.resize(np.asarray(i, np.float32), (420, 420)) for i in l] + [np.zeros((420, 420, 3), np.float32)] * (3 - len(l)))); print(n, 'ok')
    cv2.imwrite(f'{D}/_leaf_{list(E)[0]}.jpg', np.clip(np.vstack(fol) * 255, 0, 255).astype(np.uint8))
