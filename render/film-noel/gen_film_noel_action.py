#!/usr/bin/env python3
# Film « Joyeux Noël du kiosque » — version JOUR, vrai motion design frame par frame.
# 6 plans × 4.0 s @30 fps = 720 frames 1080×1920. Ken Burns + parallaxe neige + cactus
# qui entre en spring + typo mot à mot + fondu signature crème entre plans + watermark.
import sys, math, random, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
GRAIN = os.environ.get('GRAIN','1')=='1'
OUTDIR = sys.argv[2] if len(sys.argv) > 2 else 'frames'
STEP = int(sys.argv[3]) if len(sys.argv) > 3 else 1  # échantillonnage preview
W, H = int(1080 * SCALE), int(1920 * SCALE)
FPS = 30
PLAN = 4.0
NPLAN = int(PLAN * FPS)  # 120
TOTAL = NPLAN * 6

CREME = (255, 250, 242); CORAIL = (232, 138, 106); CACAO = (107, 74, 53)
BRUN = (28, 25, 23); ORANGE = (232, 160, 106); BLANC = (255, 255, 255)
FDIR = 'fonts/'
def F(name, size): return ImageFont.truetype(FDIR + name, int(size * SCALE))
GEL_BI = 'Gelasio-BoldItalic-aa87e21b.ttf'; GEL_I = 'Gelasio-Italic-1d8bda4f.ttf'
GEL_B = 'Gelasio-Bold-e0ef3add.ttf'

LOGO = Image.open('logo240.png').convert('RGBA')
CACTUS = Image.open('cactus-cut.png').convert('RGBA')

def cover(src, cw, ch, zoom=1.0, dx=0, dy=0):
    sw, sh = src.size
    scale = max(cw / sw, ch / sh) * zoom
    nw, nh = int(sw * scale + 0.5), int(sh * scale + 0.5)
    im = src.resize((nw, nh), Image.LANCZOS)
    x = (nw - cw) // 2 + int(dx); y = (nh - ch) // 2 + int(dy)
    return im.crop((x, y, x + cw, y + ch))

def warm(im):
    im = ImageEnhance.Color(im).enhance(1.05)
    r, g, b = im.split()
    r = r.point(lambda v: min(255, int(v * 1.035 + 3)))
    b = b.point(lambda v: int(v * 0.95))
    return Image.merge('RGB', (r, g, b))

def ease(t):  # ease-in-out cubique
    t = max(0.0, min(1.0, t))
    return 3 * t * t - 2 * t * t * t
def spring(t):  # dépassement doux type Apple
    t = max(0.0, min(1.0, t))
    return 1 + (-0.55 * math.sin((1 - t) * math.pi * 2.4)) * (1 - t)

def scrim(img, alpha=140):
    layer = Image.new('RGBA', img.size, (28, 25, 23, 0))
    dl = ImageDraw.Draw(layer, 'RGBA')
    dl.rectangle([0, int(H * 0.58), W, H], fill=(28, 25, 23, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(30 * SCALE))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')

def tw(d, s, f): return d.textbbox((0, 0), s, font=f)[2]

# --- neige : flocons déterministes, 2 couches parallaxe ---
random.seed(2512)
FLAKES = [(random.random(), random.random(), random.uniform(0.35, 1.0),
           random.uniform(1.2, 3.4), random.uniform(-0.5, 0.5)) for _ in range(70)]
def snow(img, t, n=46):
    d = ImageDraw.Draw(img, 'RGBA')
    for (x0, y0, depth, size, drift) in FLAKES[:n]:
        y = ((y0 + (t / PLAN) * depth * 1.6) % 1.0) * H
        x = ((x0 + (t / PLAN) * drift * 0.25) % 1.0) * W
        r = max(1, size * depth * 1.5 * SCALE)
        a = int(120 + 90 * depth)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))

def sparkles(img, t, cx, cy, rad):
    d = ImageDraw.Draw(img, 'RGBA')
    random.seed(int(t * 8) + 77)
    for _ in range(8):
        ang = random.random() * math.tau
        rr = rad * (0.4 + 0.6 * random.random())
        x, y = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr * 1.3
        s = (2 + 3 * random.random()) * SCALE
        a = int(150 * (0.5 + 0.5 * math.sin(t * 6 + ang * 5)))
        d.line([x - s, y, x + s, y], fill=(255, 246, 220, a), width=max(1, int(SCALE)))
        d.line([x, y - s, x, y + s], fill=(255, 246, 220, a), width=max(1, int(SCALE)))

def watermark(img):
    # grain fin cinéma (signature pub) : bruit léger, sous le seuil de perception
    if GRAIN:
        noise = Image.effect_noise((W // 2, H // 2), 18).resize((W, H)).convert('L')
        grain = Image.merge('RGB', (noise, noise, noise))
        img = Image.blend(img, grain, 0.045)
    d = ImageDraw.Draw(img)
    s = int(92 * SCALE)
    lg = LOGO.resize((s, s), Image.LANCZOS)
    img.paste(lg, (int(44 * SCALE), int(52 * SCALE)), lg)
    fp = F(GEL_B, 34)
    ptxt = 'unbienfou.fr'
    pw = tw(d, ptxt, fp) + int(56 * SCALE)
    x0 = W - int(44 * SCALE)
    d.rounded_rectangle([x0 - pw, int(76 * SCALE), x0, int(76 * SCALE) + int(62 * SCALE)],
                        int(31 * SCALE), fill=CORAIL, outline=BLANC, width=max(2, int(3 * SCALE)))
    d.text((x0 - pw / 2, int(76 * SCALE) + int(31 * SCALE)), ptxt, font=fp, fill=BLANC, anchor='mm')
    return img

def words_rise(d, line, f, yc, t_start, t, fill, stroke=None, maxw=None):
    """typo mot à mot : montée 10 px + fondu, mots centrés sur la ligne.
    Si la ligne dépasse maxw, on réduit le corps jusqu'à rentrer (jamais skip)."""
    maxw = maxw or (950 * SCALE)
    size = f.size
    fname = f.path
    while True:
        total = sum(tw(d, w + ' ', f) for w in line.split()) - tw(d, ' ', f)
        if total <= maxw or size <= int(20 * SCALE): break
        size = int(size * 0.92)
        f = ImageFont.truetype(fname, size)
    words = line.split()
    widths = [tw(d, w + ' ', f) for w in words]
    total = sum(widths) - tw(d, ' ', f)
    x = W / 2 - total / 2
    for i, (w, wwidth) in enumerate(zip(words, widths)):
        tt = (t - t_start - 0.12 * i) / 0.45
        if tt <= 0: alpha, dy = 0, 12 * SCALE
        elif tt >= 1: alpha, dy = 255, 0
        else:
            e = ease(tt); alpha = int(255 * e); dy = (1 - e) * 12 * SCALE
        if alpha > 0:
            col = fill + (alpha,) if len(fill) == 3 else fill[:3] + (alpha,)
            d.text((x, yc + dy), w, font=f, fill=col, anchor='lm',
                   stroke_width=max(1, int(1.5 * SCALE)) if stroke else 0,
                   stroke_fill=stroke or fill)
        x += wwidth
    return True

def cactus_layer(img, x, y, ch, ang=0):
    c = CACTUS.resize((int(ch * CACTUS.width / CACTUS.height), ch), Image.LANCZOS)
    if ang: c = c.rotate(ang, expand=True, resample=Image.BICUBIC)
    ombre = Image.new('RGBA', c.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ombre)
    od.ellipse([14, c.height - 52, c.width - 14, c.height - 4], fill=(45, 22, 8, 95))
    ombre = ombre.filter(ImageFilter.GaussianBlur(10 * SCALE))
    cc = Image.alpha_composite(c, ombre)
    img.paste(cc, (int(x), int(y)), cc)


def enseigne(img, cx, cy, w, ang=0, label=False):
    """Enseigne de marque « Un bien fou » composée par PIL (jamais l'IA).
    cx/cy/w en unités 1080, ang en degrés. label=True → étiquette manchette."""
    ws = max(60, int(w * SCALE)); 
    ratio = 0.40 if not label else 0.50
    hs = int(ws * ratio)
    panel = Image.new('RGBA', (ws, hs), (0, 0, 0, 0))
    d = ImageDraw.Draw(panel)
    d.rounded_rectangle([0, 0, ws - 1, hs - 1], max(4, int(hs * 0.14)),
                        fill=(255, 250, 242, 238), outline=(150, 105, 72, 255),
                        width=max(2, int(2 * SCALE)))
    f1 = ImageFont.truetype(FDIR + GEL_BI, max(8, int(hs * (0.44 if not label else 0.40))))
    f2 = ImageFont.truetype(FDIR + GEL_B, max(6, int(hs * (0.15 if not label else 0.12))))
    t1 = 'Un bien fou' if not label else 'UN BIEN FOU'
    t2 = 'LE MÉDIA POSITIF'
    d.text((ws / 2, hs * 0.42), t1, font=f1, fill=CACAO, anchor='mm')
    d.text((ws / 2, hs * 0.76), t2, font=f2, fill=ORANGE, anchor='mm')
    if ang:
        panel = panel.rotate(ang, expand=True, resample=Image.BICUBIC)
    px, py = int(cx * SCALE) - panel.width // 2, int(cy * SCALE) - panel.height // 2
    ombre = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ombre)
    od.rounded_rectangle([px + 3 * SCALE, py + 4 * SCALE, px + panel.width + 3 * SCALE,
                          py + panel.height + 4 * SCALE], 8, fill=(40, 22, 8, 90))
    ombre = ombre.filter(ImageFilter.GaussianBlur(4 * SCALE))
    base = img.convert('RGBA')
    base = Image.alpha_composite(base, ombre)
    base.paste(panel, (px, py), panel)
    return base.convert('RGB')

SOURCES = [Image.open(f'j{i}.jpg').convert('RGB') for i in range(1, 7)]

# --- OPTIM v2 (après timeout run 1) : base par plan pré-calculée UNE fois (LANCZOS),
# overlays figés dedans ; chaque frame = crop bilinéaire rapide + textes/neige/grain. ---
BASES = []
_SCRIM = {0: 135, 1: 135, 3: 130, 5: 150}
def build_bases():
    for p in range(6):
        img = warm(cover(SOURCES[p], W, H, zoom=1.0))
        if p in _SCRIM:
            img = scrim(img, _SCRIM[p])
        elif p == 4:
            layer = Image.new('RGBA', img.size, (28, 25, 23, 0))
            dl = ImageDraw.Draw(layer, 'RGBA')
            dl.rectangle([0, int(H * 0.30), W, int(H * 0.76)], fill=(28, 25, 23, 115))
            layer = layer.filter(ImageFilter.GaussianBlur(30 * SCALE))
            img = Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')
        BASES.append(img)
build_bases()

def plan_crop(p, zoom=1.0, dx=0, dy=0):
    base = BASES[p]
    z = max(1.0, zoom)
    if z <= 1.001 and dx == 0 and dy == 0:
        return base
    cw, ch = W / z, H / z
    cx, cy = base.width / 2 + dx, base.height / 2 + dy
    x0 = min(max(0, cx - cw / 2), base.width - cw)
    y0 = min(max(0, cy - ch / 2), base.height - ch)
    return base.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)



def plan_frame(p, t):
    """p: 0..5, t: temps local en secondes 0..4"""
    k = t / PLAN
    if p == 0:
        img = plan_crop(0, 1.00 + 0.07 * ease(k), 0, -26 * SCALE * k)
        img = enseigne(img, 540, 700, 240, ang=-2)
        d = ImageDraw.Draw(img, 'RGBA')
        fk = F(GEL_B, 36); kt = '25 DÉCEMBRE · MATIN DE NOËL'
        a = int(255 * ease((t - 0.3) / 0.4))
        d.text((W / 2, int(H * 0.66)), kt, font=fk, fill=ORANGE + (a,), anchor='mm')
        words_rise(d, "Ce matin, c'est Noël.", F(GEL_BI, 92), int(H * 0.66) + int(96 * SCALE), 0.7, t, BLANC, (60, 30, 10))
        words_rise(d, "Le kiosque de Gaspard ouvre ses portes.", F(GEL_I, 42), int(H * 0.66) + int(330 * SCALE), 1.3, t, (255, 240, 220))
        snow(img, t)
    elif p == 1:
        img = plan_crop(1, 1.05, (ease(k) - 0.5) * 38 * SCALE, 0)
        img = enseigne(img, 540, 240, 300, ang=-2)
        d = ImageDraw.Draw(img, 'RGBA')
        fk = F(GEL_B, 36); kt = 'AU KIOSQUE DE GASPARD'
        a = int(255 * ease((t - 0.3) / 0.4))
        d.text((W / 2, int(H * 0.66)), kt, font=fk, fill=ORANGE + (a,), anchor='mm')
        words_rise(d, "Gaspard allume sa lanterne,", F(GEL_BI, 92), int(H * 0.66) + int(96 * SCALE), 0.7, t, BLANC, (60, 30, 10))
        words_rise(d, "comme chaque matin.", F(GEL_BI, 92), int(H * 0.66) + int(204 * SCALE), 1.2, t, (255, 214, 168), (60, 30, 10))
        words_rise(d, "Même un 25 décembre.", F(GEL_I, 42), int(H * 0.66) + int(380 * SCALE), 1.8, t, (255, 240, 220))
        snow(img, t, 34)
    elif p == 2:
        img = plan_crop(2, 1.00 + 0.06 * ease(k))
        # cactus entre en courant depuis la gauche (spring + rebond)
        ch = int(460 * SCALE)
        sp = spring(max(0.0, (t - 0.4) / 1.8))
        x = -ch * 0.9 + (W * 0.62) * sp
        hop = abs(math.sin(t * 7)) * 26 * SCALE if 0.4 < t < 2.4 else 0
        cactus_layer(img, x, int(830 * SCALE) - hop, ch, ang=-6)
        d = ImageDraw.Draw(img, 'RGBA')
        fk = F(GEL_B, 36); kt = "MAIS QUELQU'UN ARRIVE…"
        a = int(255 * ease((t - 0.3) / 0.4))
        d.text((W / 2, int(H * 0.66)), kt, font=fk, fill=ORANGE + (a,), anchor='mm')
        words_rise(d, "Une bonne nouvelle", F(GEL_BI, 92), int(H * 0.66) + int(96 * SCALE), 0.9, t, BLANC, (60, 30, 10))
        words_rise(d, "arrive en courant.", F(GEL_BI, 92), int(H * 0.66) + int(204 * SCALE), 1.4, t, (255, 214, 168), (60, 30, 10))
        snow(img, t)
    elif p == 3:
        img = plan_crop(3, 1.00 + 0.09 * ease(k))
        img = enseigne(img, 540, 950, 380, ang=-3, label=True)
        d = ImageDraw.Draw(img, 'RGBA')
        fk = F(GEL_B, 36); kt = 'UN CADEAU SUR LE COMPTOIR'
        a = int(255 * ease((t - 0.3) / 0.4))
        d.text((W / 2, int(H * 0.70)), kt, font=fk, fill=ORANGE + (a,), anchor='mm')
        words_rise(d, "Emballée comme un cadeau,", F(GEL_BI, 88), int(H * 0.70) + int(96 * SCALE), 0.7, t, BLANC, (60, 30, 10))
        words_rise(d, "une bonne nouvelle.", F(GEL_BI, 88), int(H * 0.70) + int(200 * SCALE), 1.2, t, (255, 214, 168), (60, 30, 10))
        words_rise(d, "Vérifiée. Sourcée. Prête à être ouverte.", F(GEL_I, 42), int(H * 0.70) + int(376 * SCALE), 1.8, t, (255, 240, 220))
        sparkles(img, t, W / 2, H * 0.38, W * 0.30)
        snow(img, t, 30)
    elif p == 4:
        img = plan_crop(4, 1.02 + 0.04 * ease(k), 0, 18 * SCALE * (1 - k))
        d = ImageDraw.Draw(img, 'RGBA')
        ft = F(GEL_BI, 138)
        txt = 'Joyeux Noël.'
        sp = spring(max(0.0, (t - 0.35) / 0.8))
        wpx = tw(d, txt, ft)
        assert wpx <= 950 * SCALE, f"DEBORD {wpx}"
        d.text((W / 2, int(H * 0.50)), txt, font=ft, fill=BLANC, anchor='mm',
               stroke_width=max(2, int(2 * SCALE)), stroke_fill=(120, 60, 20))
        words_rise(d, "de la part du média positif", F(GEL_BI, 60), int(H * 0.50) + int(130 * SCALE), 1.0, t, (255, 226, 190))
        snow(img, t, 26)
    else:  # p == 5 end card
        img = plan_crop(5, 1.05 - 0.03 * ease(k))
        img = enseigne(img, 540, 940, 360, ang=-2)
        d = ImageDraw.Draw(img, 'RGBA')
        ls = int(200 * SCALE)
        sp = spring(max(0.0, (t - 0.25) / 0.7))
        lgs = max(2, int(ls * sp))
        lg = LOGO.resize((lgs, lgs), Image.LANCZOS)
        img.paste(lg, (W // 2 - lgs // 2, int(1080 * SCALE)), lg)
        d = ImageDraw.Draw(img, 'RGBA')
        fk = F(GEL_B, 38); kt = 'LE MÉDIA POSITIF · SOURCÉ · VÉRIFIÉ'
        a = int(255 * ease((t - 0.5) / 0.4))
        d.text((W / 2, int(1310 * SCALE)), kt, font=fk, fill=ORANGE + (a,), anchor='mm')
        words_rise(d, "Une bonne nouvelle", F(GEL_BI, 84), int(1390 * SCALE), 0.8, t, BLANC, (60, 30, 10))
        words_rise(d, "chaque matin à 7 h.", F(GEL_BI, 84), int(1490 * SCALE), 1.3, t, BLANC, (60, 30, 10))
        # bouton pulsant
        fp = F(GEL_B, 42); ptxt = 'unbienfou.fr  →'
        pw = tw(d, ptxt, fp) + int(100 * SCALE)
        pulse = 1 + 0.035 * math.sin(t * 3.2)
        bw, bh = int(pw * pulse), int(92 * SCALE * pulse)
        bx, by = W // 2 - bw // 2, int(1630 * SCALE)
        aa = int(255 * ease((t - 1.7) / 0.4))
        if aa > 0:
            d.rounded_rectangle([bx, by, bx + bw, by + bh], bh // 2, fill=CORAIL + (aa,), outline=BLANC + (aa,), width=max(2, int(4 * SCALE)))
            d.text((W // 2, by + bh // 2), ptxt, font=fp, fill=BLANC + (aa,), anchor='mm')
        fe = F(GEL_I, 38); e = 'Et on vous rend le matin meilleur. Même à Noël.'
        a2 = int(255 * ease((t - 2.2) / 0.4))
        d.text((W / 2, int(1780 * SCALE)), e, font=fe, fill=(255, 240, 220, a2), anchor='mm')
        hop = 6 * SCALE * math.sin(t * 2.2)
        cactus_layer(img, int(90 * SCALE), int(1060 * SCALE) - hop, int(300 * SCALE), ang=-4)
        snow(img, t, 22)
    return watermark(img)

import os
os.makedirs(OUTDIR, exist_ok=True)
idx = 0
for f in range(TOTAL):
    if f % STEP: continue
    p, tf = divmod(f, NPLAN)
    t = tf / FPS
    img = plan_frame(p, t)
    # fondu signature crème : 8 frames de début/fin de plan
    if tf < 8 or tf >= NPLAN - 8:
        fade = tf if tf < 8 else (NPLAN - 1 - tf)
        fa = 1.0 - fade / 8.0
        cr = Image.new('RGB', (W, H), CREME)
        img = Image.blend(img, cr, fa * 0.9)
    img.save(f'{OUTDIR}/f{idx:04d}.jpg', quality=90)
    idx += 1
print('frames:', idx, 'taille', (W, H))
