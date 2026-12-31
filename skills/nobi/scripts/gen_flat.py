#!/usr/bin/env python3
"""Sinh DXF ban trai tam gap tu spec JSON. Dung: gen_flat.py spec.json out.dxf"""
import json, math, sys

spec = json.load(open(sys.argv[1]))
out = sys.argv[2]
segs = [float(s) for s in spec["segments"]]
W = float(spec["width"]); B = float(spec.get("bend", 7))
nb = len(segs) - 1
LEN = sum(segs) - nb * B

# doan thang & vung gap
straights = []
for i, s in enumerate(segs):
    cut = B * ((1 if i > 0 else 0) + (1 if i < len(segs) - 1 else 0))
    straights.append(s - cut)
xs = []; zones = []; x = 0.0
for i, s in enumerate(straights):
    xs.append(x); x += s
    if i < nb:
        zones.append((x, x + B)); x += B
assert abs(x - LEN) < 1e-6, (x, LEN)

holes = []
for h in spec.get("holes", []):
    if "x" in h: px = float(h["x"])
    elif "from_start" in h: px = xs[h["seg"]] + float(h["from_start"])
    else: px = xs[h["seg"]] + straights[h["seg"]] - float(h["from_end"])
    holes.append((px, float(h["y"]), float(h["d"])))

L = []
def a(*p):
    for i in range(0, len(p), 2): L.append(f"{p[i]}\n{p[i+1]}")
def f(v): return f"{v:.4f}"
def line(l, x1, y1, x2, y2): a(0,"LINE",8,l,10,f(x1),20,f(y1),30,0,11,f(x2),21,f(y2),31,0)
def circle(l, x, y, r): a(0,"CIRCLE",8,l,10,f(x),20,f(y),30,0,40,r)
def text(l, x, y, h, s, rot=0, center=False):
    if center: a(0,"TEXT",8,l,10,f(x),20,f(y),30,0,40,h,1,s,50,rot,72,1,11,f(x),21,f(y),31,0)
    else: a(0,"TEXT",8,l,10,f(x),20,f(y),30,0,40,h,1,s,50,rot)
def arrow(l, x, y, dx, dy, s=3.5):
    n = math.hypot(dx, dy); dx /= n; dy /= n
    for sg in (1, -1):
        ang = math.radians(15) * sg
        ux = dx*math.cos(ang) - dy*math.sin(ang); uy = dx*math.sin(ang) + dy*math.cos(ang)
        line(l, x, y, x - ux*s, y - uy*s)
def g(v): return f"{v:g}"

a(0,"SECTION",2,"HEADER",9,"$ACADVER",1,"AC1009",0,"ENDSEC")
a(0,"SECTION",2,"TABLES")
a(0,"TABLE",2,"LTYPE",70,3)
a(0,"LTYPE",2,"CONTINUOUS",70,0,3,"Solid line",72,65,73,0,40,0.0)
a(0,"LTYPE",2,"DASHDOT",70,0,3,"Dash dot",72,65,73,4,40,9.0,49,6.0,49,-1.5,49,0.0,49,-1.5)
a(0,"LTYPE",2,"CENTER",70,0,3,"Center",72,65,73,4,40,21.0,49,12.0,49,-3.0,49,3.0,49,-3.0)
a(0,"ENDTAB")
a(0,"TABLE",2,"LAYER",70,6)
a(0,"LAYER",2,"0",70,0,62,7,6,"CONTINUOUS")
a(0,"LAYER",2,"OUTLINE",70,0,62,3,6,"CONTINUOUS")
a(0,"LAYER",2,"HOLES",70,0,62,3,6,"CONTINUOUS")
a(0,"LAYER",2,"BEND",70,0,62,7,6,"DASHDOT")
a(0,"LAYER",2,"CENTER",70,0,62,1,6,"CENTER")
a(0,"LAYER",2,"DIM",70,0,62,4,6,"CONTINUOUS")
a(0,"ENDTAB")
a(0,"ENDSEC")
a(0,"SECTION",2,"ENTITIES")

for (x1,y1,x2,y2) in [(0,0,LEN,0),(LEN,0,LEN,W),(LEN,W,0,W),(0,W,0,0)]:
    line("OUTLINE", x1,y1,x2,y2)
for (p, q) in zones:
    line("BEND", p, 0, p, W); line("BEND", q, 0, q, W)
for (hx, hy, hd) in holes:
    circle("HOLES", hx, hy, hd/2)
    m = max(10, hd*0.8)
    line("CENTER", hx-m, hy, hx+m, hy); line("CENTER", hx, hy-m, hx, hy+m)

# kich thuoc do gian no tai moi vung gap
yd = -22
for (p, q) in zones:
    for xx in (p, q): line("DIM", xx, -3, xx, yd-6)
    line("DIM", p-14, yd, q+14, yd)
    arrow("DIM", p, yd, 1, 0); arrow("DIM", q, yd, -1, 0)
    text("DIM", p-12, yd+2.5, 7, g(B))
# tong dai
y2 = -45
line("DIM",0,-3,0,y2-5); line("DIM",LEN,-3,LEN,y2-5)
line("DIM",0,y2,LEN,y2); arrow("DIM",0,y2,1,0); arrow("DIM",LEN,y2,-1,0)
text("DIM", LEN/2, y2+3, 8, g(LEN), 0, True)
# be rong
xd = -20
line("DIM",-3,0,xd-5,0); line("DIM",-3,W,xd-5,W)
line("DIM",xd,0,xd,W); arrow("DIM",xd,0,0,1); arrow("DIM",xd,W,0,-1)
text("DIM", xd-3, W/2, 8, g(W), 90, True)
# vi tri lo theo chieu rong (cot lo ben phai)
ys = sorted({0.0, W} | {hy for (_, hy, _) in holes})
if len(ys) > 2:
    xr = LEN + 20
    for yy in ys: line("DIM", LEN+3, yy, xr+5, yy)
    line("DIM", xr, ys[0], xr, ys[-1])
    for i in range(len(ys)-1):
        arrow("DIM", xr, ys[i], 0, 1); arrow("DIM", xr, ys[i+1], 0, -1)
        text("DIM", xr+3, (ys[i]+ys[i+1])/2, 7, g(round(ys[i+1]-ys[i], 4)), 90, True)
# vi tri lo doc theo chieu dai (hang tren)
xsx = sorted({0.0, LEN} | {hx for (hx, _, _) in holes})
yh = W + 15
for xx in xsx: line("DIM", xx, W+3, xx, yh+5)
line("DIM", xsx[0], yh, xsx[-1], yh)
for i in range(len(xsx)-1):
    arrow("DIM", xsx[i], yh, 1, 0); arrow("DIM", xsx[i+1], yh, -1, 0)
    text("DIM", (xsx[i]+xsx[i+1])/2, yh+2.5, 7, g(round(xsx[i+1]-xsx[i], 4)), 0, True)
if holes:
    dd = sorted({hd for (_,_,hd) in holes})
    text("DIM", LEN/2-20, W+30, 8, f"{len(holes)}-%%c" + "/".join(g(d) for d in dd), 0, True)
a(0,"ENDSEC",0,"EOF")
open(out, "w").write("\n".join(L) + "\n")
print(f"OK {out}: dai={LEN:g} rong={W:g} vung_gap={[(round(p,3),round(q,3)) for p,q in zones]} lo={[(round(x,3),y,d) for x,y,d in holes]}")
