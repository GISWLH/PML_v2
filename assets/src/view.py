"""Parallel camera shared by the Blender scenes and the SVG overlay."""
import math


class View:
    def __init__(s, az, el, scale, w, h, cx=0., cz=0.):
        a, e = math.radians(az), math.radians(el); s.w, s.h, s.k = w, h, w/scale; s.scale = scale; s.az, s.el = a, e
        s.r = (math.cos(a), math.sin(a), 0.); s.u = (-math.sin(a)*math.sin(e), math.cos(a)*math.sin(e), math.cos(e))
        s.d = (math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)); s.c = (cx, cz)

    def __call__(s, x, y, z):
        q = (x, y, z); X = sum(a*b for a, b in zip(q, s.r))-s.c[0]; Y = sum(a*b for a, b in zip(q, s.u))-s.c[1]
        return s.w/2+X*s.k, s.h/2-Y*s.k

    def face(s, x, y, z, ax='x'):
        """SVG matrix that lays 2D text (1 px = 1/100 unit) on the front ('x'), side ('y') or top ('t') face."""
        o = s(x, y, z); u = {'x': (1, 0, 0), 'y': (0, 1, 0), 't': (1, 0, 0)}[ax]; v = (0, 1, 0) if ax == 't' else (0, 0, 1)
        p, q = s(x+u[0], y+u[1], z+u[2]), s(x+v[0], y+v[1], z+v[2])
        return 'matrix(%.5f %.5f %.5f %.5f %.2f %.2f)' % ((p[0]-o[0])/100, (p[1]-o[1])/100, -(q[0]-o[0])/100, -(q[1]-o[1])/100, o[0], o[1])


A = View(24, 22, 12.7, 1000, 720, .4, .12)
B = View(28, 33, 17.0, 1000, 770, .1, 1.52)
