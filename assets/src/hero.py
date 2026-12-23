"""Builds hero.svg: the painting, cut into layers and set in motion."""
import base64
import numpy as np, cv2
import kit
from kit import *
import painting as pt

LINES = [('zh', ['蒸散发与总初级生产力', '耦合模型']), ('en', ['Coupled evapotranspiration', 'and gross primary production']), ('ja', ['蒸発散と総一次生産の', '結合モデル'])]
kit.CHARS |= set(''.join(''.join(l) for _, l in LINES))
SEED, K = 31, .75            # K: exported pixels per painting pixel (1920 px wide)


def uri(im, q):
    im = np.clip(im, 0, 1); im = im[..., [2, 1, 0]+([3] if im.shape[2] == 4 else [])]
    ok, b = cv2.imencode('.webp', (im*255+.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q]); return 'data:image/webp;base64,'+base64.b64encode(b).decode()


def shrink(im):
    a = im
    if im.shape[2] == 4: a = im.copy(); a[..., :3] *= a[..., 3:]
    a = cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_AREA)
    if im.shape[2] == 4: a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
    return a


def build(out):
    r = np.random.default_rng(3); T = Type()
    C = pt.paint(1.0, SEED); base = C.light(); vs = pt.veils(1.0, SEED); sl = {k: C.slab(*q) for k, q in pt.SLABS.items()}
    img = lambda L, q, c: f'<image{c} x="{L["x"]/2:.1f}" y="{L["y"]/2:.1f}" width="{L["w"]/2:.1f}" height="{L["h"]/2:.1f}" preserveAspectRatio="none" href="{uri(shrink(L["rgba"]), q)}"/>'
    b = [f'<rect width="1280" height="560" fill="#E9E4DA"/><image width="1280" height="560" preserveAspectRatio="none" href="{uri(shrink(base), 84)}"/>']
    css = ['.c{transform:scaleX(0);animation:wipe 1.3s cubic-bezier(.6,.05,.25,1) backwards}@keyframes wipe{from{transform:scaleX(1)}}',
           '.v{opacity:.55;animation:rise 12s linear infinite}@keyframes rise{0%{transform:translateY(70px);opacity:0}30%{opacity:.95}65%{opacity:.7}100%{transform:translateY(-110px);opacity:0}}',
           '@keyframes lay{from{transform:scaleX(0)}}@keyframes drift{from{transform:translate(0,0) rotate(0)}to{transform:var(--d)}}',
           '.t{animation:fi 1s 1.9s both}']
    for i, v in enumerate(vs): b.append(f'<g class="v" style="animation-duration:{[11, 14, 10, 13, 12][i]}s;animation-delay:{[-3, -9, -6, -1, -8][i]}s">{img(v, 60, "")}</g>')
    # bare canvas retreats to the right, as if the blade had just passed
    y = -4
    while y < 560:
        h = r.uniform(16, 46); n = 7; e = ' '.join(f'L{r.uniform(0, 46):.0f} {y+h*(j+.5)/n:.1f}' for j in range(n))
        b.append(f'<path class="c" style="transform-origin:1290px 0;animation-delay:{r.uniform(0, .45):.2f}s;animation-duration:{r.uniform(.9, 1.5):.2f}s" d="M1290 {y:.1f}L20 {y:.1f} {e} L20 {y+h+1:.1f}H1290Z" fill="#E9E4DA"/>'); y += h
    moves = dict(Rn=(5, 4, -.25, 17), Es=(-4, -7, .4, 13), GPP=(-6, 4, .3, 15), Ec=(4, -9, -.5, 11), Ei=(8, 2, .2, 19), ETw=(-5, 5, -.3, 14))
    for i, (k, q) in enumerate(sl.items()):
        dx, dy, a, d = moves[k]; cx, cy = (q['x']+q['w']/2)/2, (q['y']+q['h']/2)/2
        b.append(f'<g style="transform-origin:{q["x"]/2 if i%2==0 else (q["x"]+q["w"])/2:.0f}px 0;animation:lay .75s {1.0+i*.16:.2f}s cubic-bezier(.3,.7,.2,1) backwards"><g style="--d:translate({dx}px,{dy}px) rotate({a}deg);transform-origin:{cx:.0f}px {cy:.0f}px;animation:drift {d/2}s 2.6s ease-in-out infinite alternate">{img(q, 84, "")}</g></g>')
    b.append(f'<svg x="48" y="50" width="104" height="104" viewBox="0 0 120 120" overflow="visible">{mark(cls=True)}</svg>')
    b.append(T.set(172, 147, 'PML_V2', 66, 'display', INK, extra=' class="t" style="animation-delay:1.2s"'))
    for i, (lg, ls) in enumerate(LINES):
        x = [55, 412, 868][i]
        b.append(f'<g class="t" style="animation-delay:{1.7+i*.2:.1f}s">'+''.join(T.set(x, 476+j*34, t, 25 if lg != 'en' else 26, 'text', WHITE, lang=lg) for j, t in enumerate(ls))+'</g>')
    open(out, 'w').write(svg(1280, 560, ''.join(b), MARK_CSS+''.join(css), T.defs(), 'PML_V2 · 蒸散发与总初级生产力耦合模型 · Coupled evapotranspiration and gross primary production · 蒸発散と総一次生産の結合モデル',
        'Abstract painting. Horizontal drags stand for land and water, vertical pulls for vapour. Six planes: red for radiation, pink for transpiration, ochre for soil evaporation, viridian for primary production, cerulean for interception, ultramarine for open water.'))

