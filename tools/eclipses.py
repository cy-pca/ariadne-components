#!/usr/bin/env python3
"""tools/eclipses.py: the eclipses by components/earth_view.ari's own ephemeris.

    python3 tools/eclipses.py [FROM_YEAR [TO_YEAR]]      # default: this year to five years on

The component puts the sun and the moon where the Astronomical Almanac's low-precision formulas
say: the sun by the Astronomical Almanac's low-precision formulas (about 0.01 degree), the moon by
Meeus's Astronomical Algorithms, chapter 47 (about 10 arc seconds; the tables are checked against
his example 47.a to the last digit, `python3 tools/eclipses.py --check`). So its shadows fall
where those put them: within a minute or so of the published times, and in the right class. This
is the same arithmetic in Python: for each
new and full moon it finds when the moon is nearest the line from the earth to the sun (or away
from it), and says whether its shadow reaches the earth (central or partial), or the earth's
shadow reaches it (total, partial or penumbral; the earth's shadow 2% larger for its air). The
controls' Eclipses list is these, the span five hours round each greatest.

Python's standard library only.
"""
import datetime
import math
import sys

R = math.radians
def ecef(v, gm):
    return (v[0]*math.cos(gm) + v[1]*math.sin(gm), v[1]*math.cos(gm) - v[0]*math.sin(gm), v[2])
# Meeus, Astronomical Algorithms (2nd ed.), chapter 47: tables 47.A (D M M' F, sum-l, sum-r)
# and 47.B (D M M' F, sum-b)
LR = [
(0,0,1,0,6288774,-20905355),(2,0,-1,0,1274027,-3699111),(2,0,0,0,658314,-2955968),(0,0,2,0,213618,-569925),
(0,1,0,0,-185116,48888),(0,0,0,2,-114332,-3149),(2,0,-2,0,58793,246158),(2,-1,-1,0,57066,-152138),
(2,0,1,0,53322,-170733),(2,-1,0,0,45758,-204586),(0,1,-1,0,-40923,-129620),(1,0,0,0,-34720,108743),
(0,1,1,0,-30383,104755),(2,0,0,-2,15327,10321),(0,0,1,2,-12528,0),(0,0,1,-2,10980,79661),
(4,0,-1,0,10675,-34782),(0,0,3,0,10034,-23210),(4,0,-2,0,8548,-21636),(2,1,-1,0,-7888,24208),
(2,1,0,0,-6766,30824),(1,0,-1,0,-5163,-8379),(1,1,0,0,4987,-16675),(2,-1,1,0,4036,-12831),
(2,0,2,0,3994,-10445),(4,0,0,0,3861,-11650),(2,0,-3,0,3665,14403),(0,1,-2,0,-2689,-7003),
(2,0,-1,2,-2602,0),(2,-1,-2,0,2390,10056),(1,0,1,0,-2348,6322),(2,-2,0,0,2236,-9884),
(0,1,2,0,-2120,5751),(0,2,0,0,-2069,0),(2,-2,-1,0,2048,-4950),(2,0,1,-2,-1773,4130),
(2,0,0,2,-1595,0),(4,-1,-1,0,1215,-3958),(0,0,2,2,-1110,0),(3,0,-1,0,-892,3258),
(2,1,1,0,-810,2616),(4,-1,-2,0,759,-1897),(0,2,-1,0,-713,-2117),(2,2,-1,0,-700,2354),
(2,1,-2,0,691,0),(2,-1,0,-2,596,0),(4,0,1,0,549,-1423),(0,0,4,0,537,-1117),
(4,-1,0,0,520,-1571),(1,0,-2,0,-487,-1739),(2,1,0,-2,-399,0),(0,0,2,-2,-381,-4421),
(1,1,1,0,351,0),(3,0,-2,0,-340,0),(4,0,-3,0,330,0),(2,-1,2,0,327,0),
(0,2,1,0,-323,1165),(1,1,-1,0,299,0),(2,0,3,0,294,0),(2,0,-1,-2,0,8752)]
B = [
(0,0,0,1,5128122),(0,0,1,1,280602),(0,0,1,-1,277693),(2,0,0,-1,173237),(2,0,-1,1,55413),(2,0,-1,-1,46271),
(2,0,0,1,32573),(0,0,2,1,17198),(2,0,1,-1,9266),(0,0,2,-1,8822),(2,-1,0,-1,8216),(2,0,-2,-1,4324),
(2,0,1,1,4200),(2,1,0,-1,-3359),(2,-1,-1,1,2463),(2,-1,0,1,2211),(2,-1,-1,-1,2065),(0,1,-1,-1,-1870),
(4,0,-1,-1,1828),(0,1,0,1,-1794),(0,0,0,3,-1749),(0,1,-1,1,-1565),(1,0,0,1,-1491),(0,1,1,1,-1475),
(0,1,1,-1,-1410),(0,1,0,-1,-1344),(1,0,0,-1,-1335),(0,0,3,1,1107),(4,0,0,-1,1021),(4,0,-1,1,833),
(0,0,1,-3,777),(4,0,-2,1,671),(2,0,0,-3,607),(2,0,2,-1,596),(2,-1,1,-1,491),(2,0,-2,1,-451),
(0,0,3,-1,439),(2,0,2,1,422),(2,0,-3,-1,421),(2,1,-1,1,-366),(2,1,0,1,-351),(4,0,0,1,331),
(2,-1,1,1,315),(2,-2,0,-1,302),(0,0,1,3,-283),(2,1,1,-1,-229),(1,1,0,-1,223),(1,1,0,1,223),
(0,1,-2,-1,-220),(2,1,-1,-1,-220),(1,0,1,1,-185),(2,-1,-2,-1,181),(0,1,2,1,-177),(4,0,-2,-1,176),
(4,-1,-1,-1,166),(1,0,1,-1,-164),(4,0,1,-1,132),(1,0,-1,-1,-119),(4,-1,0,-1,115),(2,-2,0,1,107)]


def moon(jde):
    T = (jde - 2451545.0) / 36525.0
    Lp = 218.3164477 + 481267.88123421*T - 0.0015786*T*T + T**3/538841 - T**4/65194000
    D = 297.8501921 + 445267.1114034*T - 0.0018819*T*T + T**3/545868 - T**4/113065000
    M = 357.5291092 + 35999.0502909*T - 0.0001536*T*T + T**3/24490000
    Mp = 134.9633964 + 477198.8675055*T + 0.0087414*T*T + T**3/69699 - T**4/14712000
    F = 93.2720950 + 483202.0175233*T - 0.0036539*T*T - T**3/3526000 + T**4/863310000
    A1 = 119.75 + 131.849*T; A2 = 53.09 + 479264.290*T; A3 = 313.45 + 481266.484*T
    E = 1 - 0.002516*T - 0.0000074*T*T
    r = math.radians
    sl = sr = sb = 0.0
    for d, m, mp, f, cl, cr in LR:
        a = r(d*D + m*M + mp*Mp + f*F); e = E**abs(m)
        sl += cl*e*math.sin(a); sr += cr*e*math.cos(a)
    for d, m, mp, f, cb in B:
        a = r(d*D + m*M + mp*Mp + f*F); e = E**abs(m)
        sb += cb*e*math.sin(a)
    sl += 3958*math.sin(r(A1)) + 1962*math.sin(r(Lp - F)) + 318*math.sin(r(A2))
    sb += (-2235*math.sin(r(Lp)) + 382*math.sin(r(A3)) + 175*math.sin(r(A1 - F)) + 175*math.sin(r(A1 + F))
           + 127*math.sin(r(Lp - Mp)) - 115*math.sin(r(Lp + Mp)))
    return (Lp + sl/1e6) % 360, sb/1e6, 385000.56 + sr/1000, (sl, sb, sr)


DT = 69.0  # terrestrial time less UT, seconds (2026)


def place(when):
    n = when/86400.0 + 2440587.5 - 2451545.0
    g = R(357.528 + 0.9856003*n)
    lam = R(280.460 + 0.9856474*n + 1.915*math.sin(g) + 0.020*math.sin(2*g))
    eps = R(23.439 - 0.0000004*n)
    gm = R((280.46061837 + 360.98564736629*n) % 360)
    se = ecef((math.cos(lam), math.cos(eps)*math.sin(lam), math.sin(eps)*math.sin(lam)), gm)
    lm, bm, dkm, _ = moon((when + DT)/86400.0 + 2440587.5)
    lm, bm = R(lm), R(bm)
    ml = (math.cos(bm)*math.cos(lm), math.cos(bm)*math.sin(lm), math.sin(bm))
    me = ecef((ml[0], ml[1]*math.cos(eps) - ml[2]*math.sin(eps), ml[1]*math.sin(eps) + ml[2]*math.cos(eps)), gm)
    return se, me, dkm/6378.137


def dot(a, b): return sum(x*y for x, y in zip(a, b))
def perp(m, s):  # m's distance from the line through the origin along s, and its distance along it
    a = dot(m, s); return math.sqrt(max(dot(m, m) - a*a, 0)), a
RM, RS, DS = 0.2724, 109.2, 23455.0
if sys.argv[1:2] == ["--check"]:  # Meeus's example 47.a: 1992 April 12, 0h TD
    lam, beta, dist, _ = moon(2448724.5)
    print(f"lambda {lam:.6f} (Meeus 133.162655), beta {beta:.6f} (-3.229126), delta {dist:.1f} km (368409.7)")
    sys.exit(0 if (round(lam, 6), round(beta, 6), round(dist, 1)) == (133.162655, -3.229126, 368409.7) else 1)
now = datetime.datetime.now(datetime.timezone.utc).year
y0 = int(sys.argv[1]) if len(sys.argv) > 1 else now
y1 = int(sys.argv[2]) if len(sys.argv) > 2 else y0 + 5
t0 = int(datetime.datetime(y0, 1, 1, tzinfo=datetime.timezone.utc).timestamp())
t1 = int(datetime.datetime(y1, 1, 1, tzinfo=datetime.timezone.utc).timestamp())
def scan(kind):
    out = []
    t = t0
    while t < t1:
        def f(tt):
            se, me, d = place(tt)
            m = tuple(x*d for x in me)
            s = se if kind == "solar" else tuple(-x for x in se)
            p, a = perp(m, s)
            return p if a > 0 else 1e9
        if f(t) < 3.0:
            lo, hi = t - 86400, t + 86400
            for _ in range(60):  # golden-section on the minimum
                m1, m2 = lo + (hi-lo)*0.382, lo + (hi-lo)*0.618
                if f(m1) < f(m2): hi = m2
                else: lo = m1
            tm = int((lo+hi)/2)
            se, me, d = place(tm); p = f(tm)
            if kind == "solar":
                ok = p < 1.0 + 0.55  # the penumbra reaches the earth
                kind2 = "central" if p < 0.997 else "partial"
            else:
                ru = 1.02*(1 - d*(RS-1)/DS); rp = 1.02*(1 + d*(RS+1)/DS)
                ok = p - RM < rp
                kind2 = "total" if p + RM < ru else "partial" if p - RM < ru else "penumbral"
            if ok and (not out or tm - out[-1][0] > 5*86400):
                out.append((tm, kind2, p, d))
            t += 20*86400
        else:
            t += 3600
    return out
for kind in ("solar", "lunar"):
    for tm, k, p, d in scan(kind):  # p: the axis's distance from the centre; d: the moon's
        print(f"{kind:5} {k:9} {datetime.datetime.fromtimestamp(tm, datetime.timezone.utc):%Y-%m-%d %H:%M} UTC  t={tm}  axis {p:.3f} R  moon {d:.1f} R")
