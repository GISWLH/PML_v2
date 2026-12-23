"""Procedural oil painting used as the README hero.

Every mark is a ribbon-shaped brush stroke with bristles, paint load and
thickness. Strokes are composited in order, then the accumulated thickness is
lit from the upper left so the paint reads as impasto.
"""
import numpy as np, cv2

W0, H0 = 2560, 1120
P = dict(white=(244,241,234), ink=(18,22,34), red=(226,58,36), orange=(240,120,44),
         ochre=(219,158,44), sienna=(150,78,38), viridian=(20,112,86), sap=(92,140,58),
         deep=(12,52,54), cerulean=(74,160,202), ultra=(28,52,158), navy=(16,28,84),
         pink=(236,146,170), lilac=(196,196,220), sky=(206,221,232), bone=(226,216,198))
P = {k: np.array(v, np.float32)/255 for k, v in P.items()}


class Canvas:
    def __init__(s, scale=1.0, seed=7):
        s.k = scale; s.W = int(W0*scale); s.H = int(H0*scale)
        s.rng = np.random.default_rng(seed)
        s.c = np.zeros((s.H, s.W, 3), np.float32); s.h = np.zeros((s.H, s.W), np.float32)

    def n1(s, n, freq):
        m = max(4, int(freq)+3)
        return np.interp(np.linspace(0, m-1, n), np.arange(m), s.rng.random(m)).astype(np.float32)

    def stroke(s, pts, width, col, col2=None, load=1.0, dry=.35, op=.97, thick=1.0, pick=.25, taper=.12, jitter=.05):
        k = s.k; pts = np.array(pts, np.float32)*k; width = max(2.0, width*k)
        t = np.linspace(0, 1, len(pts)); L = np.hypot(*np.diff(pts, axis=0).T).sum()
        ns = int(max(8, L*1.5)); nt = int(max(4, width*1.5))
        u = np.linspace(0, 1, ns)
        # Catmull-Rom through the control points
        if len(pts) > 2:
            q = np.vstack([2*pts[0]-pts[1], pts, 2*pts[-1]-pts[-2]])
            f = u*(len(pts)-1); i = np.minimum(f.astype(int), len(pts)-2); f = (f-i)[:, None]
            a, b, c, d = q[i], q[i+1], q[i+2], q[i+3]
            xy = .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f**2+(3*b-a-3*c+d)*f**3)
        else:
            xy = pts[0]+(pts[-1]-pts[0])*u[:, None]
        tan = np.gradient(xy, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)+1e-6
        nrm = np.stack([-tan[:, 1], tan[:, 0]], 1)
        wprof = (.86+.22*s.n1(ns, 5))*np.clip(np.minimum(u/taper+.55, (1-u)/taper+.35), 0, 1)
        v = np.linspace(-.5, .5, nt)
        br = .55*s.n1(nt, width/k/2.2)+.3*s.n1(nt, width/k/7)+.15*s.n1(nt, width/k/22)   # bristles
        br = (br-br.min())/(np.ptp(br)+1e-6)
        slow = cv2.resize(s.rng.random((max(3, int(L/k/90)+2), max(3, int(width/k/9)+2))).astype(np.float32), (nt, ns), interpolation=cv2.INTER_CUBIC)
        B = .62*br[None]+.38*slow
        left = load*(1-u**1.7*.95)                       # paint left on the brush
        edge = 1-np.abs(v*2)**7
        ragged = s.n1(ns, L/k/26)*.10
        ends = np.clip(np.minimum((u-ragged*.35*br.mean())*ns/8, (1-u)*ns/8), 0, 1)
        a = np.clip((left[:, None]+B*1.05-dry-.42)*5.2, 0, 1)*np.clip(edge*3, 0, 1)[None]*op*ends[:, None]
        # bristles leave the canvas at different moments
        off = 1-br*.16; a *= (u[:, None] < off[None]+.0)
        X = xy[:, 0:1]+nrm[:, 0:1]*v[None]*width*wprof[:, None]; Y = xy[:, 1:2]+nrm[:, 1:2]*v[None]*width*wprof[:, None]
        ix = np.round(X).astype(int); iy = np.round(Y).astype(int)
        ok = (ix >= 0) & (ix < s.W) & (iy >= 0) & (iy < s.H) & (a > .004)
        c1 = np.asarray(col, np.float32); c2 = c1 if col2 is None else np.asarray(col2, np.float32)
        mixv = np.clip(s.n1(nt, 3.2)*1.5-.25+(br-.5)*.5, 0, 1)[None, :, None]
        base = c1*(1-mixv)+c2*mixv
        base = base*(1+(B[..., None]-.5)*.26)+s.rng.normal(0, jitter*.35, 3).astype(np.float32)
        ix, iy, a = ix[ok], iy[ok], a[ok][:, None]
        cur = s.c[iy, ix]; bb = np.broadcast_to(base, (ns, nt, 3))[ok]
        uu = np.broadcast_to(u[:, None], (ns, nt))[ok][:, None]
        pk = pick*uu
        s.c[iy, ix] = cur*(1-a)+(bb*(1-pk)+cur*pk)*a
        ridge = np.exp(-((np.abs(v)-.47)/.03)**2)*.5
        hh = np.broadcast_to((B*.9+ridge[None])*thick, (ns, nt))[ok]*(a[:, 0])
        s.h[iy, ix] = s.h[iy, ix]*(1-a[:, 0]*.75)+hh*(.4+.6*(1-uu[:, 0]))*min(1.0, .35+width/k/120)

    def splat(s, x, y, r, col, th=1.0):
        k = s.k; r = max(.7, r*k)
        m = np.zeros((s.H, s.W), np.uint8) if r > 60 else None
        x, y = x*k, y*k; R = int(r*1.5+3); x0, y0 = int(x)-R, int(y)-R
        yy, xx = np.mgrid[y0:y0+2*R, x0:x0+2*R]
        an = np.arctan2(yy-y, xx-x); w = 1+.12*np.sin(an*3+x)+.07*np.sin(an*5+y)
        a = np.clip((r*w-np.hypot(xx-x, yy-y))+.5, 0, 1)
        ok = (xx >= 0) & (xx < s.W) & (yy >= 0) & (yy < s.H) & (a > 0)
        xx, yy, a = xx[ok], yy[ok], a[ok]
        s.c[yy, xx] = s.c[yy, xx]*(1-a[:, None])+np.asarray(col)*a[:, None]; s.h[yy, xx] = s.h[yy, xx]*(1-a)+a*th*.9

    def squeegee(s, x0, y0, x1, y1, d='up', press=.5, pick=.05, load=None, grain=1.0, wob=0., relief=.35):
        """Drag a wide blade across a rectangle. The blade lifts wet paint, carries it and skips over hollows."""
        k = s.k; x0, x1, y0, y1 = [int(round(v*k)) for v in (x0, x1, y0, y1)]
        x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(s.W, x1), min(s.H, y1)
        c = s.c[y0:y1, x0:x1]; h = s.h[y0:y1, x0:x1]
        if d in ('up', 'down'): c, h = c.transpose(1, 0, 2), h.T
        if d in ('up', 'left'): c, h = c[:, ::-1], h[:, ::-1]
        nb, ns = c.shape[:2]
        blade = np.array(c[:, :max(2, int(30*k))].mean(1))
        if load is not None: blade = np.broadcast_to(np.asarray(load, np.float32), blade.shape).copy()*(1+(s.n1(nb, nb/k/6)[:, None]-.5)*.2)
        fine = .5*s.n1(nb, nb/k/3)+.5*s.n1(nb, nb/k/14)
        sl = cv2.resize(s.rng.random((max(3, int(nb/k/22)+2), max(3, int(ns/k/210)+2))).astype(np.float32), (ns, nb), interpolation=cv2.INTER_CUBIC)
        gr = cv2.resize(s.rng.random((max(3, int(nb/k/2.6)), max(3, int(ns/k/34)))).astype(np.float32), (ns, nb), interpolation=cv2.INTER_LINEAR)
        fr = np.clip(np.minimum(np.arange(nb), np.arange(nb)[::-1])/(7*k)+s.n1(nb, nb/k/9)*.5, 0, 1)
        stop = 1-.24*s.n1(nb, nb/k/26)-.05*s.n1(nb, nb/k/3)      # the drag lets go unevenly
        start = .035*s.n1(nb, nb/k/30)
        for j in range(ns):
            u = j/ns; on = np.clip((stop-u)*ns/(26*k), 0, 1)*np.clip((u-start)*ns/(5*k), 0, 1)
            con = np.clip((press-.5+.62*sl[:, j]+.34*fine+.36*grain*gr[:, j]-.42)*4.2, 0, 1)*fr*on
            cur = c[:, j].copy(); w = con[:, None]*.94
            c[:, j] = cur*(1-w)+blade*w
            blade += (cur-blade)*(pick*(.35+.65*con))[:, None]
            h[:, j] = h[:, j]*(1-con*.8)+con*(fine*.55+gr[:, j]*.2)*relief

    def slab(s, cx, cy, w, hh, col, col2, ang=0., scrape=.0):
        """Palette-knife plane. Returns its own RGBA layer so the SVG can move it independently."""
        k = s.k; pad = 26; W, H = int((w+2*pad)*k), int((hh+2*pad)*k); r = s.rng
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); x = (xx-W/2)/k; y = (yy-H/2)/k
        x, y = x*np.cos(ang)+y*np.sin(ang), -x*np.sin(ang)+y*np.cos(ang)
        el, er = [(s.n1(H, hh/16)-.5)*7+(s.n1(H, hh/4)-.5)*3 for _ in (0, 1)]
        et, eb = [(s.n1(W, w/44)-.5)*5 for _ in (0, 1)]
        d = np.minimum(np.minimum(x+w/2+el[:, None], w/2+er[:, None]-x), np.minimum(y+hh/2+et[None], hh/2+eb[None]-y))
        m = np.clip(d*k+.5, 0, 1)
        flow = cv2.resize(r.random((int(hh/15)+3, 4)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        fine = cv2.resize(r.random((int(hh/2.4)+3, int(w/60)+3)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        broad = cv2.resize(r.random((3, 4)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        t = np.clip(broad*.9+flow*.35-.35, 0, 1)[..., None]
        c = np.asarray(col)*(1-t)+np.asarray(col2)*t; c = c*(1+(fine[..., None]-.5)*.07+(flow[..., None]-.5)*.05)
        skip = np.clip((fine*.55+flow*.6+broad*.3-scrape)*7, 0, 1) if scrape else 1.
        side = np.exp(-((w/2+er[:, None]-x-4)/5)**2)*(.10+.30*s.n1(H, 5)[:, None])   # paint gathers where the knife lifts
        h = (.45+.07*fine+.07*flow+.10*broad)*m*skip+side*m*skip
        h = cv2.GaussianBlur(h, (0, 0), 1.5*k); gy, gx = np.gradient(h)
        sh = np.clip((gx*.75+gy*.95)/k*2.4, -.24, .24)
        c = np.clip(c*(1+sh[..., None]*.9)+np.clip(sh, 0, 1)[..., None]*.25, 0, 1)
        return dict(x=cx-W/k/2, y=cy-H/k/2, w=W/k, h=H/k, rgba=np.dstack([c, m*skip]).astype(np.float32))

    def light(s, amt=1.0):
        k = s.k; h = cv2.GaussianBlur(s.h, (0, 0), .9*k)+.6*cv2.GaussianBlur(s.h, (0, 0), 3*k)
        yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32)/k
        weave = (np.sin(xx*1.05)*np.sin(yy*1.05)+.4*np.sin(xx*.5+yy*.02))*.018
        h = h+weave*np.clip(1.2-h, 0, 1)
        gy, gx = np.gradient(h); g = (gx*.75+gy*.95)/k
        sh = np.clip(g*1.5*amt, -.22, .20)
        out = s.c*(1+sh[..., None]*.9)+np.clip(sh, 0, 1)[..., None]*.16
        return np.clip(out, 0, 1)


def mix(a, b, t): return P[a]*(1-t)+P[b]*t


def paint(scale=1.0, seed=7):
    C = Canvas(scale, seed); r = C.rng; U = r.uniform
    C.c[:] = mix('bone', 'white', .5)
    def field(n, x0, x1, y0, y1, w, L, cols, ang=0., spread=.12, **kw):
        for i in range(n):
            x, y, l = U(x0, x1), U(y0, y1), U(*L); t = ang+r.normal(0, spread); dx, dy = np.cos(t)*l/2, np.sin(t)*l/2
            if U() < .5: dx, dy = -dx, -dy
            a, b = r.choice(cols, 2); bow = U(-.06, .06)*l
            C.stroke([(x-dx, y-dy), (x+bow*.3, y+bow), (x+dx, y+dy)], U(*w), P[a], P[b], **kw)
    # 1. underpainting: what the blade will later uncover
    field(46, 0, 2560, 0, 620, (110, 230), (420, 1000), ['white', 'sky', 'lilac', 'bone', 'white'], load=1.2, dry=.2, thick=.6)
    field(34, 900, 2560, 120, 640, (70, 190), (260, 720), ['cerulean', 'viridian', 'pink', 'lilac', 'cerulean', 'white'], ang=.25, spread=.5, load=1.15, dry=.25, thick=.8)
    field(24, 1500, 2460, 90, 560, (70, 170), (240, 620), ['red', 'orange', 'red', 'pink', 'ochre'], ang=-.2, spread=.4, load=1.15, dry=.25, thick=.9)
    field(44, 500, 2560, 560, 860, (80, 190), (300, 860), ['deep', 'viridian', 'navy', 'viridian', 'sap'], spread=.3, load=1.2, dry=.2, thick=.8)
    field(16, -100, 1500, 640, 800, (50, 130), (400, 900), ['ochre', 'orange', 'sienna', 'ochre'], spread=.05, load=1.2, dry=.25, thick=.9)
    field(40, -100, 2660, 850, 1130, (90, 200), (500, 1200), ['navy', 'ultra', 'navy', 'ink', 'deep'], spread=.05, load=1.3, dry=.15, thick=.6)
    # 2. land: horizontal drags
    for y0, y1, x0, x1, d, pr, ld in [(560, 760, 0, 2560, 'right', .42, None), (690, 850, 0, 2560, 'left', .5, None), (820, 1120, 0, 2560, 'right', .52, None),
                                    (80, 330, 700, 2560, 'left', .40, None), (300, 560, 900, 2560, 'left', .46, None), (0, 170, 0, 2560, 'right', .5, P['white']),
                                    (150, 520, 0, 1250, 'right', .62, P['white']), (480, 640, 0, 1050, 'right', .5, mix('white', 'sky', .5))]:
        C.squeegee(x0, y0, x1, y1, d, pr, pick=.018 if ld is None else .006, load=ld)
    # 3. flux: vertical pulls that lift the land into the air
    pulls = [(1040, 1230, 250, 900, .50, None), (1210, 1330, 60, 860, .46, 'viridian'), (1330, 1580, 150, 930, .52, None), (1560, 1660, 20, 800, .44, 'white'),
             (1650, 1900, 210, 900, .47, 'deep'), (1880, 1990, 60, 700, .46, None), (2060, 2290, 180, 880, .48, None), (2300, 2400, 40, 760, .42, 'cerulean'), (820, 930, 420, 830, .44, None), (560, 640, 520, 820, .40, 'ochre')]
    for x0, x1, y0, y1, pr, ld in pulls:
        C.squeegee(x0, y0, x1, y1, 'up', pr, pick=.012, load=None if ld is None else P[ld])
    for x0, x1, y0, y1, pr, ld in [(1420, 1500, 0, 560, .46, 'white'), (1130, 1190, 0, 480, .40, 'white'), (1740, 1830, 0, 420, .42, 'pink'), (2130, 2200, 0, 520, .42, 'white')]:
        C.squeegee(x0, y0, x1, y1, 'down', pr, pick=.01, load=P[ld])
    C.squeegee(1000, 640, 2560, 790, 'left', .24, pick=.02)
    C.squeegee(0, 850, 2560, 1000, 'right', .28, pick=.03, load=P['ultra'])
    # 4. a quiet passage for the title
    field(40, -100, 2660, 950, 1140, (100, 170), (700, 1400), ['navy', 'navy', 'ink', 'navy'], spread=.012, load=1.3, dry=.1, thick=.35)
    C.squeegee(0, 880, 2560, 1120, 'left', .34, pick=.012)
    C.squeegee(300, 800, 2560, 930, 'right', .30, pick=.02, load=P['ultra'])
    return C




# cx, cy, w, h, pigment, second pigment, tilt, scrape
SLABS = dict(
    Rn=(1868, 318, 430, 336, P['red'], mix('red', 'orange', .55), -.010, .24),
    Es=(2166, 500, 214, 316, P['ochre'], mix('ochre', 'orange', .3), .014, .22),
    GPP=(1566, 566, 316, 208, P['viridian'], mix('viridian', 'deep', .5), .010, .25),
    Ec=(1316, 372, 150, 286, P['pink'], mix('pink', 'white', .4), -.016, .22),
    Ei=(1936, 652, 404, 116, P['cerulean'], mix('cerulean', 'white', .35), .004, .24),
    ETw=(1690, 762, 250, 168, P['ultra'], mix('ultra', 'cerulean', .2), .008, .22))


def veils(scale, seed):
    """Loose vertical pulls on transparent ground, used as the rising layer."""
    out = []
    for i, (x, w, hh, a, b) in enumerate([(1130, 90, 620, 'white', 'sky'), (1420, 120, 700, 'white', 'pink'), (1640, 70, 560, 'cerulean', 'white'), (2060, 110, 660, 'white', 'ochre'), (2330, 80, 560, 'sky', 'white')]):
        r = np.random.default_rng(seed+i); W, H = int(w*scale), int(hh*scale)
        n = lambda n_, f: np.interp(np.linspace(0, f+1, n_), np.arange(int(f)+3), r.random(int(f)+3)).astype(np.float32)
        fib = .5*n(W, w/3)+.5*n(W, w/12); gr = cv2.resize(r.random((int(hh/30), int(w/2.2))).astype(np.float32), (W, H))
        sl = cv2.resize(r.random((int(hh/150)+2, int(w/14)+2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        v = np.linspace(0, 1, H)[:, None]; e = np.clip(np.minimum(np.arange(W), np.arange(W)[::-1])/(9*scale), 0, 1)[None]
        top = .3*n(W, w/7)[None]; al = np.clip((fib[None]*.8+gr*.35+sl*.5-.78)*3.4, 0, 1)*e*np.clip((v-top)*4, 0, 1)*np.clip((1-v)*3.2, 0, 1)*.85
        t = np.clip(sl*1.3-.2, 0, 1)[..., None]; c = P[a]*(1-t)+P[b]*t; c = np.clip(c*(1+(gr[..., None]-.5)*.12), 0, 1)
        out.append(dict(x=x-w/2, y=150, w=w, h=hh, rgba=np.dstack([c, al]).astype(np.float32)))
    return out


def over(im, L, k):
    x, y = int(round(L['x']*k)), int(round(L['y']*k)); h, w = L['rgba'].shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(im.shape[1], x+w), min(im.shape[0], y+h)
    q = L['rgba'][y0-y:y1-y, x0-x:x1-x]; a = q[..., 3:]
    im[y0:y1, x0:x1] = im[y0:y1, x0:x1]*(1-a)+q[..., :3]*a
