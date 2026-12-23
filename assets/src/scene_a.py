"""Panel (a): how PML_V2 couples carbon and water."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bkit import *
import view
reset()
atm = mat('atm', '#86C49A', .6, .12, 9, '#9BD0A8', mscale=1.6); co2 = mat('co2', '#F1F4E2', .5, emit=.35); gpp = mat('gpp', '#63BE66', .65, .9, 70, '#79CC78', mscale=9); inkg = mat('inkg', '#1E5B34', .7)
pane = mat('pane', '#8DBCC4', .25, alpha=.46, spec=.6); st = mat('st', '#86C79A', .5, .15, 30, '#9BD6A6', mscale=5); rg = mat('rg', '#C4EFB4', .4)
teal = mat('teal', '#3FA6B6', .5, .10, 30, '#55B6C3', mscale=4); leaf = mat('leaf', '#4DB01E', .28, coat=.4); water = mat('water', '#45B4DC', .15, trans=.25, alpha=.9, spec=.6); rib = mat('rib', '#FFFFFF', .45, attr=True)
sd = mat('sd', '#6A544B', .9, .5, 24, '#4A3A34', mscale=5); bead = mat('bead', '#DDF7CC', .3, emit=.25); drop = mat('drop', '#6FD3EE', .15, emit=.12)
# atmosphere
box(-5.5, -3.55, 0, .5, 2.15, 3.4, co2, .05); box(-3.55, 6.5, 0, .5, 2.15, 3.4, atm, .06)
# coupling pane, stoma, GPP
slab(-5.0, -1.15, .32, .72, -1.85, 1.55, pane, .28, .05)
stoma(-4.12, -.05, .55, 1.35, 1.75, st, rg)
g = slab(-3.05, -1.45, -.42, .3, -.27, 1.33, gpp, .16, .07); engrave(g, 'GPP', -2.25, -.42, .53, 0.59, inkg, .1)
ribbon([(-5.22, 2.12), (-5.22, .55), (-3.08, .55)], .2, rib, (-.13, .05), '#EFFBE0', '#8CE08E', rad=.6)
for p, q in (((-4.75, 2.1), (-4.25, 1.5)), ((-3.75, 2.1), (-2.75, 1.33))): ribbon([p, q], .13, rib, (-.1, -.02), '#C9F5B4', '#A5EE9A', rad=.05, head=2.2)
# fluxes
X = dict(Ec=.62, Ei=1.78, Es=3.55, ETw=5.02)
for k, x in X.items():
    disc(x, -.35, .52, -.3, .22, teal)
    ribbon([(x, -1.72), (x, -.93)], .24, rib, (-.16, .02), '#2C8BA2' if k != 'Es' else '#7A6458', '#4FC3D8', head=2.0)
    ribbon([(x, .18), (x, 2.62)], .24, rib, (-.24, -.06), '#3FB1C6', '#7FE3F2', head=2.0, tail=1)
ribbon([(-1.3, -.36), (.06, -.36)], .24, rib, (-.36, -.16), '#63BE66', '#46B3BE', rad=.4, head=2.1)
c = slab(.1, 2.3, -.42, .34, -3.05, -1.72, leaf, .16, .07); s = box(2.95, 4.2, -.42, .34, -3.05, -1.72, sd, .0); rough(s, .075, 2.6, 46, 3.)
slab(4.46, 5.6, -.42, .34, -3.05, -1.72, water, .10, .05)
rr = random.Random(2)
def onsoil(r):
    f = r.random()
    if f < .55: return (r.uniform(2.95, 4.2), -.45, r.uniform(-3.05, -1.72))
    if f < .8: return (4.23, r.uniform(-.42, .34), r.uniform(-3.05, -1.72))
    return (r.uniform(2.95, 4.2), r.uniform(-.42, .34), -1.70)
pebbles(420, onsoil, [mat('p1', '#7C665B', .9), mat('p2', '#57443C', .95), mat('p3', '#8F7A6C', .85)], .015, .055)
# radiation
ribbon([(-.42, 2.5), (-.42, -2.4), (.14, -2.4)], .25, rib, (-.12, .06), '#D9402F', '#8F1210', rad=.5, head=2.0)
ribbon([(2.28, -2.4), (2.98, -2.4)], .2, rib, (-.3, -.14), '#A81E1C', '#D2453A', head=2.1)
ribbon([(6.28, 2.5), (6.28, -2.4), (5.56, -2.4)], .25, rib, (-.12, .06), '#D9402F', '#8F1210', rad=.3, head=2.0)
# carbon and water moving
for x, y, z in [(-5.0, -.3, 1.5), (-5.45, -.3, .75), (-3.75, -.35, .75), (-4.65, -.35, .35), (-3.5, -.4, .3)]: ball(x, y, z, .075, bead)
for i, (k, x) in enumerate(X.items()):
    for j in range(3): ball(x+rr.choice((-.24, .24)), -.35, .55+j*.55+rr.uniform(-.1, .1), .06, drop)
for j in range(9):
    z = 1.8-j*.36+rr.uniform(-.06, .06); x = 2.66+rr.uniform(-.13, .13); o = ball(x, -.2, z, .07, drop); o.scale = (.8, .8, 1.35)
def catch():
    m = mat('cat', '#B5B5B5', 1); return meshobj('wall', [(-30, 2.2, -30), (30, 2.2, -30), (30, 2.2, 30), (-30, 2.2, 30)], [(0, 1, 2, 3)], m)
studio(view.A, OUT, SAMPLES, SCALE, catch=catch)
