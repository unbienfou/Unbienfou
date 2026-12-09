# -*- coding: utf-8 -*-
# « LA BD DU SOIR ANIMÉE » V3 — NATIF 1080x1920. ÉPISODE DU MERCREDI 9 DÉCEMBRE 2026.
# visibles sur CHAQUE frame (badge coin haut-droit + bandeau footer intégrés au fond).
# V3 : 6 nouvelles sourcées (édition 9/12), rythme ralenti (372 frames @12 fps = 31 s).
# Cactus officiel bit-exact (cut + mouthless), logo canonique rasterisé. VOIE A.
import math, random, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

INP = os.environ.get("BD_INPUTS", "/home/user/ubf-bdsoir")
FNT = os.environ.get("BD_FONTS", "/home/user/skills/presentation-builder/runtime/library/.bundled")
OUT = os.environ.get("BD_OUT", "/home/user/ubf-bdsoir/frames1080")

W, H = 1080, 1920
FPS = 12
N_FRAMES = 372
CREME = (255, 250, 242); CARD = (255, 253, 249); INK = (28, 25, 23)
GOLD = (180, 83, 9); CORAIL = (232, 138, 106); VERT = (5, 150, 105)
HAIR = (214, 204, 192); PECH = (240, 165, 106); CACAO = (107, 74, 53)

F_TITLE = ImageFont.truetype(FNT + "/Gelasio-BoldItalic-aa87e21b.ttf", 112)
F_KICK  = ImageFont.truetype(FNT + "/Archivo-Bold-951a0eba.ttf", 40)
F_BUB   = ImageFont.truetype(FNT + "/Gelasio-Italic-1d8bda4f.ttf", 62)
F_BUBB  = ImageFont.truetype(FNT + "/Gelasio-BoldItalic-aa87e21b.ttf", 62)
F_CARD  = ImageFont.truetype(FNT + "/Gelasio-Bold-e0ef3add.ttf", 46)
F_CHIP  = ImageFont.truetype(FNT + "/Archivo-Bold-951a0eba.ttf", 32)
F_BRAND = ImageFont.truetype(FNT + "/Archivo-Bold-951a0eba.ttf", 26)
F_FOOT  = ImageFont.truetype(FNT + "/Archivo-Bold-951a0eba.ttf", 22)

CAC_CUT = Image.open(INP + "/cactus-cut.png").convert("RGBA")
CAC_MUT = Image.open(INP + "/cactus-mouthless.png").convert("RGBA")
LOGO_IM = Image.open(INP + "/logo-240.png").convert("RGBA")

CS = 1.36
CAC_W, CAC_H = int(410 * CS), int(557 * CS)
CAC_X, CAC_Y = 40, 1080
MOUTH = (CAC_X + 230 * CS, CAC_Y + 242 * CS)

# Structure V2 (frames @12 fps) : intro 32, bonsoir 32, 6 cartes x 44, outro 44
T_INTRO, T_BONJOUR, T_CARD, T_OUTRO = 32, 32, 44, 44
CARDS_START = T_INTRO + T_BONJOUR            # 64
CARDS_END = CARDS_START + 6 * T_CARD         # 328
assert T_INTRO + T_BONJOUR + 6 * T_CARD + T_OUTRO == N_FRAMES

def ease_out_cubic(t): return 1 - (1 - t) ** 3
def ease_out_back(t, s=1.7):
    t -= 1; return 1 + t * t * ((s + 1) * t + s)
def ease_out_bounce(t):
    if t < 1/2.75: return 7.5625 * t * t
    if t < 2/2.75:
        t -= 1.5/2.75; return 7.5625 * t * t + 0.75
    if t < 2.5/2.75:
        t -= 2.25/2.75; return 7.5625 * t * t + 0.9375
    t -= 2.625/2.75; return 7.5625 * t * t + 0.984375
def clamp01(v): return max(0.0, min(1.0, v))

def make_bg():
    bg = Image.new("RGB", (W, H), CREME)
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W/2-520, -440, W/2+520, 440], fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    warm = Image.new("RGB", (W, H), (255, 243, 222))
    bg = Image.composite(warm, bg, glow)
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 1760, W, H], fill=(247, 236, 218))
    d.line([(0, 1760), (W, 1760)], fill=HAIR, width=4)
    # RÈGLE MARQUE : badge logo + unbienfou.fr sur CHAQUE frame (coin haut-droit)
    lg = LOGO_IM.resize((84, 84), Image.LANCZOS)
    bg.paste(lg, (int(960 - 42), 40), lg)
    tw = F_BRAND.getlength("unbienfou.fr")
    d.text((960, 152), "unbienfou.fr", font=F_BRAND, fill=CACAO, anchor="mm")
    # RÈGLE MARQUE : footer unbienfou.fr dans la bande basse
    d.text((W/2, 1848), "unbienfou.fr · LE MÉDIA POSITIF · SOURCÉ · VÉRIFIÉ", font=F_FOOT, fill=CACAO, anchor="mm")
    vin = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vin)
    vd.rectangle([0, 0, W, H], fill=70)
    vd.ellipse([-140, -140, W+140, H+140], fill=0)
    vin = vin.filter(ImageFilter.GaussianBlur(100))
    dark = Image.new("RGB", (W, H), (120, 96, 72))
    return Image.composite(bg, dark, vin)

BG = make_bg()

def text_a(base, xy, txt, font, fill, anchor="la"):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text(xy, txt, font=font, fill=fill, anchor=anchor)
    return Image.alpha_composite(base, layer)

def wrap(txt, font, maxw):
    words = txt.split(); lines = []; cur = ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if font.getlength(t) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w_
    if cur: lines.append(cur)
    return lines

def check_mark(d, cx, cy, r, col, wdt):
    d.line([(cx - r, cy), (cx - r*0.2, cy + r*0.7), (cx + r, cy - r*0.7)], fill=col, width=wdt, joint="curve")

def chip(d, x, y, txt, font, fg, bg, padx=24, hgt=68):
    tw = font.getlength(txt)
    d.rounded_rectangle([x, y, x + tw + 2*padx, y + hgt], radius=hgt//2, fill=bg)
    d.text((x + padx, y + hgt/2), txt, font=font, fill=fg, anchor="lm")

def grad_thumb(w_, h_, c1, c2):
    th = Image.new("RGB", (w_, h_))
    for yy in range(h_):
        t = yy / max(1, h_-1)
        col = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
        ImageDraw.Draw(th).line([(0, yy), (w_, yy)], fill=col)
    mask = Image.new("L", (w_, h_), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w_-1, h_-1], radius=32, fill=255)
    return th, mask

def bubble(base, lines, alpha, scale, words_frac, bold_first=False):
    if alpha <= 0 or scale <= 0: return base
    lh = 92; pad = 60
    bw = max(F_BUB.getlength(l) for l in lines) + 2*pad
    assert bw <= 980, "bulle trop large: " + repr(lines)
    bh = 2*pad + lh * len(lines)
    x1 = 1016; x0 = x1 - bw; y0 = 216
    cxp, cyp = (x0+x1)/2, y0 + bh
    sx0 = cxp - bw*scale/2; sx1 = cxp + bw*scale/2
    sy0 = cyp - bh*scale; sy1 = cyp
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    a = int(255 * alpha)
    mx, my = MOUTH
    tailx = max(sx0 + 60, mx + 80)
    ld.polygon([(tailx, sy1 - 16), (mx, my), (min(sx1 - 40, tailx + 180), sy1 - 16)], fill=(255, 253, 249, a))
    ld.rounded_rectangle([sx0, sy0, sx1, sy1], radius=68, fill=(255, 253, 249, a), outline=HAIR + (a,), width=6)
    total = sum(len(l.split()) for l in lines)
    shown = int(round(total * words_frac))
    ytext = sy0 + pad + 16
    for li, l in enumerate(lines):
        fnt = F_BUBB if (bold_first and li == 0) else F_BUB
        nshow = max(0, min(len(l.split()), shown))
        shown -= nshow
        if nshow > 0:
            sub = " ".join(l.split()[:nshow])
            ld.text(((sx0+sx1)/2, ytext + li*lh), sub, font=fnt, fill=INK + (a,), anchor="mm")
    return Image.alpha_composite(base, layer)

def news_card(base, xoff, item, alpha=1.0):
    if alpha <= 0: return base
    x0, y0, x1, y1 = 610 + xoff, 744, 1030 + xoff, 1472
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    a = int(255 * alpha)
    ld.rounded_rectangle([x0, y0, x1, y1], radius=44, fill=CARD + (a,), outline=HAIR + (a,), width=6)
    chip(ld, x0 + 32, y0 + 32, item["chip"], F_CHIP, (255, 253, 249, a), CORAIL + (a,))
    th, mk = grad_thumb(int(x1 - x0 - 64), 216, item["c1"], item["c2"])
    thm = Image.new("RGBA", th.size, (0, 0, 0, 0))
    thm.paste(th, (0, 0), mk)
    layer.paste(thm, (int(x0 + 32), int(y0 + 124)), thm)
    lines = wrap(item["title"], F_CARD, (x1 - x0) - 64)[:4]
    ty = y0 + 380
    for l in lines:
        ld.text((x0 + 32, ty), l, font=F_CARD, fill=INK + (a,), anchor="la")
        ty += 60
    bx, by = x0 + 32, y1 - 92
    ld.rounded_rectangle([bx, by, bx + 372, by + 60], radius=30, outline=VERT + (a,), width=4)
    check_mark(ld, bx + 36, by + 30, 12, VERT + (a,), 6)
    ld.text((bx + 64, by + 30), "VÉRIFIÉ · 9 DÉC.", font=F_CHIP, fill=VERT + (a,), anchor="lm")
    return Image.alpha_composite(base, layer)

def cactus(base, talking, bob, mouth=True, alpha=1.0):
    src = CAC_CUT if mouth else CAC_MUT
    if talking:
        src = CAC_CUT if (int(bob / 2) % 4) < 2 else CAC_MUT
    c = src.resize((CAC_W, CAC_H), Image.LANCZOS)
    if alpha < 1:
        c.putalpha(Image.eval(c.split()[3], lambda p: int(p * alpha)))
    base.paste(c, (int(CAC_X), int(CAC_Y + bob)), c)
    return base

def confetti(base, parts):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for (px, py, dx, dy, col, sz, rot) in parts:
        if rot % 2 == 0:
            ld.rectangle([px, py, px + sz*4, py + sz*2], fill=col)
        else:
            ld.ellipse([px, py, px + sz*4, py + sz*4], fill=col)
    return Image.alpha_composite(base, layer)

def stars(base, frame, positions):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for i, (sx, sy) in enumerate(positions):
        a = int(120 + 120 * math.sin(2 * math.pi * (frame + i * 5) / 22))
        a = max(0, min(255, a))
        r = 10 + 2 * (a // 60)
        ld.line([(sx - r, sy), (sx + r, sy)], fill=(255, 245, 220, a), width=4)
        ld.line([(sx, sy - r), (sx, sy + r)], fill=(255, 245, 220, a), width=4)
    return Image.alpha_composite(base, layer)

def title_group(base, alpha, logo_scale=1.0, yshift=0):
    if alpha <= 0: return base
    a = int(255 * alpha)
    lg = LOGO_IM.resize((int(176 * logo_scale),) * 2, Image.LANCZOS)
    base.paste(lg, (int((W - lg.width) / 2), int(128 + yshift)), lg)
    base = text_a(base, (W/2, 392 + yshift), "MERCREDI 9 DÉCEMBRE · 19 H", F_KICK, GOLD + (a,), "mm")
    base = text_a(base, (W/2, 516 + yshift), "LA BD DU SOIR", F_TITLE, INK + (a,), "mm")
    base = text_a(base, (W/2, 612 + yshift), "avec Gaspard", F_BUB, CORAIL + (a,), "mm")
    return base

def outro(base, f):
    s = f - CARDS_END  # 0..43
    base = title_group(base, ease_out_cubic(clamp01((s - 8) / 10)), 1.5, -16)
    if s >= 20:
        a = ease_out_cubic(clamp01((s - 20) / 10))
        base = text_a(base, (W/2, 840), "Toutes les bonnes nouvelles", F_BUB, INK + (int(255*a),), "mm")
        base = text_a(base, (W/2, 912), "sont sur unbienfou.fr", F_BUB, INK + (int(255*a),), "mm")
    if s >= 30:
        a = ease_out_cubic(clamp01((s - 30) / 10))
        base = text_a(base, (W/2, 1060), "CHAQUE SOIR · 19 H", F_KICK, GOLD + (int(255*a),), "mm")
    return base

NEWS = [
    dict(chip="SOLIDARITÉ", title="La boxe redonne espoir à La Réunion",
         c1=(146, 52, 52), c2=(244, 158, 124),
         bub2=["Au Chaudron, une « digue", "de la boxe » redonne", "espoir aux jeunes !"]),
    dict(chip="SPORT", title="Le relais français vice-champion du monde",
         c1=(28, 72, 120), c2=(118, 178, 224),
         bub2=["Avec Léon Marchand,", "le relais tricolore monte", "sur le podium mondial !"]),
    dict(chip="SCIENCE", title="Le télescope Roman dévoile ses premières images",
         c1=(24, 22, 56), c2=(120, 96, 190),
         bub2=["La NASA dévoile les", "premières images du", "télescope Roman. Waouh !"]),
    dict(chip="ÉCOLOGIE", title="59 % d'électricité verte en Allemagne",
         c1=(40, 96, 64), c2=(150, 204, 120),
         bub2=["Les renouvelables couvrent", "59 % de l'électricité", "allemande. Ça grimpe !"]),
    dict(chip="NATURE", title="Trois oursons polaires naissent à Copenhague",
         c1=(120, 160, 196), c2=(232, 242, 248),
         bub2=["Une naissance rarissime :", "trois oursons polaires", "au zoo de Copenhague !"]),
    dict(chip="SANTÉ", title="Le CHU de Bordeaux, meilleur hôpital de France",
         c1=(16, 110, 96), c2=(140, 216, 186),
         bub2=["Le CHU de Bordeaux", "désigné meilleur hôpital", "de France. Bravo !"]),
]
STAR_POS = [(660, 700), (1000, 780), (640, 1520), (1010, 1400), (820, 660), (700, 1560)]

rnd = random.Random(42)
CONF_SEEDS = []
for s in range(6):
    parts = []
    for i in range(16):
        parts.append((rnd.uniform(600, 1040), rnd.uniform(720, 800),
                      rnd.uniform(-6, 6), rnd.uniform(4, 14),
                      rnd.choice([CORAIL, PECH, VERT, GOLD, (255, 213, 74)]),
                      rnd.uniform(6, 12), rnd.randint(0, 3)))
    CONF_SEEDS.append(parts)
CONF_OUT = [(rnd.uniform(0, W), rnd.uniform(-80, 0), rnd.uniform(-2, 2), rnd.uniform(4, 10),
            rnd.choice([CORAIL, PECH, VERT, GOLD]), rnd.uniform(6, 12), rnd.randint(0, 3)) for _ in range(26)]

def render(f):
    im = BG.copy().convert("RGBA")
    bob = 10 * math.sin(2 * math.pi * f / 36)
    if f < T_INTRO:
        im = title_group(im, ease_out_cubic(clamp01((f - 4) / 10)))
        t = f / 16
        yoff = (1 - ease_out_bounce(t)) * 840 if f < 16 else 0
        im = cactus(im, False, bob - yoff, mouth=True, alpha=1.0 if f >= 8 else clamp01((f - 2) / 6))
    elif f < CARDS_START:
        if f < T_INTRO + 10:
            im = title_group(im, 1 - (f - T_INTRO) / 10)
        s = f - T_INTRO
        sc = 0.7 + 0.3 * ease_out_back(clamp01(s / 8))
        wf = clamp01((s - 8) / 20)
        im = bubble(im, ["Bonsoir !", "Six bonnes nouvelles ce soir."], 1.0, sc, wf, bold_first=True)
        talking = wf > 0 and wf < 1
        im = cactus(im, talking, bob, mouth=not talking)
    elif f < CARDS_END:
        idx = (f - CARDS_START) // T_CARD
        s = (f - CARDS_START) % T_CARD
        item = NEWS[idx]
        xoff = (1 - ease_out_back(clamp01(s / 10))) * 560 if s < 10 else 0
        im = news_card(im, xoff, item)
        sc = 0.7 + 0.3 * ease_out_back(clamp01((s - 2) / 8)) if s < 10 else 1.0
        wf = clamp01((s - 8) / 18)
        im = bubble(im, item["bub2"], 1.0, sc, wf)
        talking = wf > 0 and wf < 1
        im = cactus(im, talking, bob, mouth=not talking)
        if 12 <= s <= 30:
            parts = []
            for (px, py, dx, dy, col, sz, rot) in CONF_SEEDS[idx]:
                tt = s - 12
                parts.append((px + dx * tt * 2, py + dy * tt * 2 + 1.6 * tt * tt, dx, dy, col, sz, rot + tt))
            im = confetti(im, parts)
        if idx == 2:
            im = stars(im, f, STAR_POS)
    else:
        s = f - CARDS_END
        if s < 10:
            im = news_card(im, ease_out_cubic(s / 10) * 640, NEWS[5])
        im = outro(im, f)
        im = cactus(im, False, bob, mouth=True)
        parts = []
        for (px, py, dx, dy, col, sz, rot) in CONF_OUT:
            tt = s
            parts.append(((px + dx * tt * 3) % W, (py + dy * tt * 3) % 1000 + 120, dx, dy, col, sz, rot + tt))
        im = confetti(im, parts)
    return im.convert("RGB")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in range(N_FRAMES):
        render(f).save(OUT + "/f%03d.png" % f)
    for kf, name in [(0, "k0"), (40, "k40-bonsoir"), (100, "k100-boxe"), (188, "k188-roman"),
                     (276, "k276-oursons"), (300, "k300-chu"), (360, "k360-outro")]:
        render(kf).save(OUT + "/qa-" + name + ".jpg", quality=88)
    print("frames 1080x1920 V2 rendues :", N_FRAMES, "->", OUT)
