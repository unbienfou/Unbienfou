# Rasterise le logo canonique .mh-brand (SVG exact du skill/journal) en PNG via PIL.
# Rendu 4x (960x960) puis reduction LANCZOS -> antialiasing. Aucun path recree :
# chaque element suit les coordonnees du SVG verbatim.
from PIL import Image, ImageDraw, ImageFilter
import math

S = 4  # supersampling
W = 240 * S

def lerp(a, b, t): return a + (b - a) * t
def lerp3(c1, c2, t): return tuple(int(round(lerp(c1[i], c2[i], t))) for i in range(3))
def stops(stops_list, t):
    # stops_list = [(pos, (r,g,b)), ...] tries
    if t <= stops_list[0][0]: return stops_list[0][1]
    if t >= stops_list[-1][0]: return stops_list[-1][1]
    for (p1, c1), (p2, c2) in zip(stops_list, stops_list[1:]):
        if p1 <= t <= p2:
            f = (t - p1) / (p2 - p1) if p2 > p1 else 0
            return lerp3(c1, c2, f)
    return stops_list[-1][1]

im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(im)

# 1. vignette : rect rx60 fill #fdf3e4 stroke #f0dfc2 sw2
d.rounded_rectangle([0, 0, W - 1, W - 1], radius=60 * S, fill=(253, 243, 228, 255),
                    outline=(240, 223, 194, 255), width=2 * S)

# 2. halo : circle (120,160) r80, radial #f8c491 alpha 0.55 -> 0
halo = Image.new("RGBA", (W, W), (0, 0, 0, 0))
hd = ImageDraw.Draw(halo)
cx, cy, r = 120 * S, 160 * S, 80 * S
for rr in range(r, 0, -2):
    a = int(255 * 0.55 * (1 - rr / r))
    hd.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(248, 196, 145, a))
im = Image.alpha_composite(im, halo)

# 3. demi-soleil : path M 60 160 A 58 58 0 0 1 176 160 Z, radial gradient
#    bbox x[60,176] y[102,160] ; cx=50%->118, cy=100%->160, r=92% -> rx=0.92*116, ry=0.92*58
sun = Image.new("RGBA", (W, W), (0, 0, 0, 0))
sx0, sy0, sx1, sy1 = 60 * S, 102 * S, 176 * S, 160 * S
bw, bh = sx1 - sx0, sy1 - sy0
gcx, gcy = sx0 + 0.5 * bw, sy1
grx, gry = 0.92 * bw, 0.92 * bh
sun_stops = [(0.0, (240, 165, 106)), (0.55, (248, 196, 145)), (1.0, (255, 232, 205))]
px = Image.new("RGBA", (bw, bh))
pp = px.load()
for yy in range(bh):
    for xx in range(bw):
        dx = (xx - (gcx - sx0)) / grx
        dy = (yy - (gcy - sy0)) / gry
        dist = math.sqrt(dx * dx + dy * dy)
        c = stops(sun_stops, min(1.0, dist))
        pp[xx, yy] = (c[0], c[1], c[2], 255)
mask = Image.new("L", (W, W), 0)
md = ImageDraw.Draw(mask)
md.pieslice([60 * S, 102 * S, 176 * S, 218 * S], 180, 360, fill=255)  # demi-disque haut
sun.paste(px, (sx0, sy0), mask.crop((sx0, sy0, sx1, sy1)))
im = Image.alpha_composite(im, sun)

d = ImageDraw.Draw(im)
# 4. arc #fff3de w5 opacity .75 : M 84 160 A 34 34 0 0 1 152 160
arc = Image.new("RGBA", (W, W), (0, 0, 0, 0))
ad = ImageDraw.Draw(arc)
ad.arc([84 * S, 126 * S, 152 * S, 194 * S], 180, 360, fill=(255, 243, 222, int(255 * 0.75)), width=5 * S)
im = Image.alpha_composite(im, arc)

# 5. horizon #8a6547 w2.6 : M 52 161 Q 118 154 184 161
def quad(p0, p1, p2, n=60):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t**2*p2[0]
        y = (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t**2*p2[1]
        pts.append((x * S, y * S))
    return pts
d.line(quad((52, 161), (118, 154), (184, 161)), fill=(138, 101, 71, 255), width=int(2.6 * S), joint="curve")

# 6. cactus : gradient lineaire horizontal sur bbox groupe x[78,177]
#    stops : 0% #8aa882, 50% #6d8f68, 100% #527055
cac = Image.new("RGBA", (W, W), (0, 0, 0, 0))
cd = ImageDraw.Draw(cac)
cmask = Image.new("L", (W, W), 0)
cmd = ImageDraw.Draw(cmask)
# rect x106 y74 w24 h84 rx12
cmd.rounded_rectangle([106 * S, 74 * S, 130 * S, 158 * S], radius=12 * S, fill=255)
# bras gauche : M 106 118 q -28 -2 -28 -21 q 0 -10 10 -10 q 9 0 9 10 q 0 6 9 8 z
p = [(106, 118)]
p += quad((106, 118), (78, 116), (78, 97))
p += quad((78, 97), (78, 87), (88, 87))
p += quad((88, 87), (97, 87), (97, 97))
p += quad((97, 97), (97, 103), (106, 105))
cmd.polygon([(x * S, y * S) for x, y in p], fill=255)
# bras droit : M 130 106 q 28 -2 28 -26 q 0 -10 10 -10 q 9 0 9 10 q 0 40 -47 40 z
p = [(130, 106), (130, 120)]
p = [(130, 106)]
p += quad((130, 106), (158, 104), (158, 80))
p += quad((158, 80), (158, 70), (168, 70))
p += quad((168, 70), (177, 70), (177, 80))
p += quad((177, 80), (177, 120), (130, 120))
cmd.polygon([(x * S, y * S) for x, y in p], fill=255)
# gradient horizontal sur bbox [78..177]
gx0, gx1 = 78 * S, 177 * S
gw = gx1 - gx0
grad = Image.new("RGBA", (gw, 1))
gd = ImageDraw.Draw(grad)
for xx in range(gw):
    c = stops([(0.0, (138, 168, 130)), (0.5, (109, 143, 104)), (1.0, (82, 112, 85))], xx / (gw - 1))
    gd.point((xx, 0), fill=(c[0], c[1], c[2], 255))
grad_full = grad.resize((gw, W))
cac.paste(grad_full, (gx0, 0), cmask.crop((gx0, 0, gx1, W)))
im = Image.alpha_composite(im, cac)

# 7. fleur : (118,66) r6 #e88a6a + r2.4 #fff3de
d = ImageDraw.Draw(im)
d.ellipse([(118-6)*S, (66-6)*S, (118+6)*S, (66+6)*S], fill=(232, 138, 106, 255))
d.ellipse([(118-2.4)*S, (66-2.4)*S, (118+2.4)*S, (66+2.4)*S], fill=(255, 243, 222, 255))

out = im.resize((240, 240), Image.LANCZOS)
out.save("logo-240.png")
print("logo rendu :", out.size)
