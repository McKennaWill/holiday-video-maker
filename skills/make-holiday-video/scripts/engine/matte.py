"""Cuts a pet, toy or drawing out of a photo, on this computer, for nothing.
The first outline comes from U2-Netp, a small model that ships in models/ (see references/engine.md for its source and licence). OpenCV then follows the real edge."""
import os
import cv2, numpy as np
from .cutouts import flat_edges
from .picture import bounds, read, write
from .scene import SceneError
MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models', 'u2netp.onnx')


def guess(im):
    """How likely each pixel is to be the subject, 0 to 1. None when the model can't run here."""
    try: import onnxruntime as ort
    except ImportError: return None
    o = ort.SessionOptions(); o.log_severity_level = 3; m = ort.InferenceSession(MODEL, o, providers=['CPUExecutionProvider']); x = cv2.resize(im, (320, 320), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32); x = (x / max(1., x.max()) - [.485, .456, .406]) / [.229, .224, .225]; y = m.run(None, {m.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]; y = (y - y.min()) / max(1e-6, np.ptp(y)); return cv2.resize(y, im.shape[1::-1], interpolation=cv2.INTER_CUBIC).clip(0, 1)


def cut(path, out=None, box=None, keep=(), drop=()):
    """Writes the cutout and a picture to judge it by. box, keep and drop are fractions of the photo: around the subject, points on it, points that are not it."""
    im = read(path, 'photo'); had = im.shape[2] == 4 and im[..., 3].min() < 200; H, W = im.shape[:2]; notes = []
    if had: A = im[..., 3].astype(np.float32) / 255; C = im[..., :3]; notes.append('It already had a see-through background, so that is kept.')
    else:
        x0, y0, x1, y1 = (0, 0, W, H) if not box else (int(max(0, box[0]) * W), int(max(0, box[1]) * H), int(min(1, box[2]) * W), int(min(1, box[3]) * H)); p = im[y0:y1, x0:x1]
        if min(p.shape[:2]) < 24: raise SceneError('The box is too small. Give left,top,right,bottom as fractions of the photo, such as 0.2,0.1,0.8,0.95.')
        h, w = p.shape[:2]; k = min(1., 1100 / max(h, w)); q = cv2.resize(p, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA) if k < 1 else p.copy(); g = guess(q); m = np.full(q.shape[:2], cv2.GC_PR_BGD, np.uint8)
        if g is None:
            if not box: raise SceneError('Say where the subject is, with --box left,top,right,bottom as fractions of the photo (the automatic finder needs: holiday.py setup).')
            m[:] = cv2.GC_PR_FGD; z = max(2, min(q.shape[:2]) // 60); m[:z] = m[:, :z] = m[:, -z:] = cv2.GC_BGD
        else:
            s = max(2, max(q.shape[:2]) // 130); e = np.ones((s, s), np.uint8); m[g > .5] = cv2.GC_PR_FGD; m[cv2.erode((g > .85).astype(np.uint8), e, iterations=2) > 0] = cv2.GC_FGD; m[cv2.dilate((g > .12).astype(np.uint8), e, iterations=2) == 0] = cv2.GC_BGD
        for pts, v in ((keep, cv2.GC_FGD), (drop, cv2.GC_BGD)):
            for a, b in pts: cv2.circle(m, (int((a * W - x0) * k), int((b * H - y0) * k)), max(4, max(q.shape[:2]) // 45), v, -1)
        if (m == cv2.GC_FGD).sum() + (m == cv2.GC_PR_FGD).sum() < 60 or not ((m == cv2.GC_BGD) | (m == cv2.GC_PR_BGD)).any(): raise SceneError('Nothing stands out in this photo. Draw a box around the subject with --box left,top,right,bottom, or use a photo where the whole pet is sharp, well lit, and a different colour from what is behind it.')
        b, f = np.zeros((1, 65)), np.zeros((1, 65)); cv2.setRNGSeed(1); cv2.grabCut(q, m, None, b, f, 5, cv2.GC_INIT_WITH_MASK); a = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(a)
        if n > 1: big = st[1:, 4].max(); a = np.isin(lab, [i for i in range(1, n) if st[i][4] > .12 * big]).astype(np.uint8)
        inv, L2, s2, _ = cv2.connectedComponentsWithStats(1 - a)
        for i in range(1, inv):
            if s2[i][4] < .004 * a.sum(): a[L2 == i] = 1      # pinholes
        if g is not None and a.sum() < .45 * (g > .5).sum(): a = (g > .5).astype(np.uint8); notes.append('The edge was hard to follow, so the outline is approximate.')
        I = cv2.cvtColor(q, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.); r = max(3, max(q.shape[:2]) // 160); B = lambda x: cv2.blur(x, (2 * r + 1, 2 * r + 1)); mi, ma = B(I), B(a); c = (B(I * a) - mi * ma) / (B(I * I) - mi * mi + 4e-4); d = B(ma - c * mi); a2 = np.clip(B(c) * I + d, 0, 1); a = np.where((a > .02) & (a < .98) | (np.abs(a2 - a) < .5), a2, a); a = np.clip((a - .16) / .7, 0, 1); a = cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1); A = np.zeros((H, W), np.float32); A[y0:y1, x0:x1] = a
        C = im[..., :3].astype(np.float32); s = (A > .93).astype(np.float32); z = max(2., max(H, W) / 260); u = cv2.GaussianBlur(s, (0, 0), z); inner = cv2.GaussianBlur(C * s[..., None], (0, 0), z) / np.maximum(u, 1e-3)[..., None]; t = np.clip((1 - A) * 1.3, 0, 1)[..., None] * (u > .01)[..., None]; C = (C * (1 - t) + inner * t).astype(np.uint8)      # the rim takes the coat's own colour, not the old background's
    if (A > .5).mean() < .004: raise SceneError('Nothing was left after cutting. Draw a box around the subject with --box left,top,right,bottom.')
    x0, y0, x1, y1 = bounds((A > .03).astype(np.uint8)); o = np.dstack([C[y0:y1, x0:x1], (A[y0:y1, x0:x1] * 255).astype(np.uint8)]); k = min(1., 1600 / max(o.shape[:2]))
    if k < 1: a = o[..., 3:] / 255.; q = cv2.resize(np.dstack([o[..., :3] * a, a * 255]), None, fx=k, fy=k, interpolation=cv2.INTER_AREA); o = np.dstack([q[..., :3] / np.maximum(q[..., 3:] / 255, 1e-3), q[..., 3]]).clip(0, 255).astype(np.uint8)
    out = out or os.path.splitext(path)[0] + '-cutout.png'; write(out, o); fl = flat_edges(o)
    if 'top' in fl: notes.append('The top of the head is cut off, because the photo ends there. Nothing can hide that: ask for a photo with the whole head in it.')
    elif fl: notes.append(f'It is cut straight off at the {" and ".join(fl)}, because the photo ends there. Use it only for a peek, or behind something that hides that edge.')
    if max(o.shape[:2]) < 500: notes.append(f'It is only {o.shape[1]}x{o.shape[0]} pixels. Keep it small in the room, or use a larger photo.')
    if (A > .5).mean() > .85: notes.append('Almost the whole photo was kept. Check it, and draw a --box if the background is still there.')
    h, w = o.shape[:2]; a = o[..., 3:] / 255.; ch = np.kron(np.indices((h // 24 + 1, w // 24 + 1)).sum(0) % 2, np.ones((24, 24)))[:h, :w, None] * 60 + 150; look = np.hstack([(o[..., :3] * a + b * (1 - a)).astype(np.uint8) for b in (ch, np.full((h, w, 1), 24.), np.full((h, w, 3), (60, 200, 60.)))]); k = min(1., 1600 / look.shape[1]); v = os.path.splitext(out)[0] + '-look.jpg'; write(v, cv2.resize(look, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)); return out, v, notes
