# -*- coding: utf-8 -*-
# « LA BD DU MATIN » — planche BD 4 cases, épisode du jeudi 10 décembre 2026.
# Méthode canonique UBF : scènes illustrées SANS personnage SANS texte (générées
# en amont) + composite programmatique du cactus officiel bit-exact (cactus-cut.png,
# JAMAIS redessiné) + logo canonique rasterisé par render_logo.py + typo maison.
# Sorties : bd-matin-10-12-carre.jpg (1080x1080) + bd-matin-10-12-tiktok.jpg (1080x1920)
# + QA crops qa-case1..4.jpg. Garde anti-débordement : assert sur chaque ligne.
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

INP = os.environ.get("BD_INPUTS", "render/inputs")
FNT = os.environ.get("BD_FONTS", "render/inputs")
OUT = os.environ.get("BD_OUT", "render/out")

CREME = (255, 250, 242); INK = (28, 25, 23); CORAIL = (232, 138, 106)
CACAO = (107, 74, 53); HAIR = (214, 204, 192); KICKOR = (232, 160, 106)
BULLE = (255, 253, 243); BULLE_BD = (229, 213, 171); CADRE = (240, 223, 194)

def fnt(name, size):
    return ImageFont.truetype(os.path.join(FNT, name), size)

F_TITLE = fnt("Gelasio-BoldItalic-aa87e21b.ttf", 58)
F_TITLE16 = fnt("Gelasio-BoldItalic-aa87e21b.ttf", 64)
F_KICK = fnt("Archivo-Bold-951a0eba.ttf", 20)
F_KICK16 = fnt("Archivo-Bold-951a0eba.ttf", 22)
F_BUB = fnt("Gelasio-Italic-1d8bda4f.ttf", 25)
F_BUB16 = fnt("Gelasio-Italic-1d8bda4f.ttf", 27)
F_CARD = fnt("Gelasio-Bold-e0ef3add.ttf", 26)
F_CARD16 = fnt("Gelasio-Bold-e0ef3add.ttf", 30)
F_CHIP = fnt("Archivo-Bold-951a0eba.ttf", 19)
F_CHIP16 = fnt("Archivo-Bold-951a0eba.ttf", 22)
F_PILL = fnt("Archivo-Bold-951a0eba.ttf", 24)
F_PILL16 = fnt("Archivo-Bold-951a0eba.ttf", 28)
F_FOOT = fnt("Archivo-Bold-951a0eba.ttf", 20)
F_FOOT16 = fnt("Archivo-Bold-951a0eba.ttf", 22)

CAC = Image.open(os.path.join(INP, "cactus-cut.png")).convert("RGBA")
LOGO = Image.open(os.path.join(INP, "logo-240.png")).convert("RGBA")

CASES = [
    dict(chip="CE MATIN", scene="scene1.jpg",
         title=["7 h du matin.", "Gaspard est déjà debout."],
         bub=["Bonjour ! Trois", "bonnes nouvelles", "avant le café !"],
         bub16=["Bonjour ! Trois bonnes", "nouvelles avant le café !"]),
    dict(chip="SPORT", scene="scene2.jpg",
         title=["Huit balles de match sauvées :", "la remontée de Kouome"],
         bub=["Quelle remontada", "de Kouome !"],
         bub16=["8 balles de match sauvées.", "Quelle remontada !"]),
    dict(chip="INSOLITE", scene="scene3.jpg",
         title=["Une pieuvre Lego retrouvée", "intacte après 29 ans en mer"],
         bub=["29 ans sous l'eau", "et pas une rayure !"],
         bub16=["29 ans sous l'eau,", "et pas une rayure !"]),
    dict(chip="SOLIDARITÉ", scene="scene4.jpg",
         title=["En Normandie, la solidarité", "se lève après l'incendie"],
         bub=["Un village entier", "se mobilise !"],
         bub16=["Un village entier", "se mobilise !"]),
]

def assert_lines(lines, font, maxw, tag):
    for l in lines:
        w = font.getlength(l)
        assert w <= maxw, "DEBORDEMENT %s : %r = %d px > %d" % (tag, l, w, maxw)

def cover(img, w, h):
    iw, ih = img.size
    s = max(w / iw, h / ih)
    r = img.resize((int(iw * s) + 1, int(ih * s) + 1), Image.LANCZOS)
    x0 = (r.width - w) // 2; y0 = (r.height - h) // 2
    return r.crop((x0, y0, x0 + w, y0 + h))

def scene_layer(w, h, path):
    sc = Image.open(os.path.join(INP, path)).convert("RGB")
    lay = cover(sc, w, h).convert("RGBA")
    # léger dégradé crème en bas : cactus et lisibilité
    grad = Image.new("L", (1, 120))
    for yy in range(120):
        grad.putpixel((0, yy), int(150 * (yy + 1) / 120))
    grad = grad.resize((w, 120))
    warm = Image.new("RGBA", (w, 120), CREME + (255,))
    lay.paste(warm, (0, h - 120), grad)
    # coins arrondis
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=14, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(lay, (0, 0), mask)
    return out

def chip(d, x, y, txt, font, hgt):
    tw = font.getlength(txt)
    d.rounded_rectangle([x, y, x + tw + 40, y + hgt], radius=hgt // 2, fill=CORAIL)
    d.text((x + 20, y + hgt / 2), txt, font=font, fill=(255, 253, 243), anchor="lm")

def cartouche(base, x, y, w, lines, font, lh, tag):
    assert_lines(lines, font, w - 32, tag)
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    hgt = lh * len(lines) + 30
    ld.rounded_rectangle([x, y, x + w, y + hgt], radius=12, fill=BULLE + (232,), outline=HAIR + (255,), width=2)
    for i, l in enumerate(lines):
        ld.text((x + 16, y + 15 + i * lh), l, font=font, fill=INK + (255,), anchor="la")
    return Image.alpha_composite(base, lay), hgt

def bubble(base, x, y, w, lines, font, lh, tail, tag):
    assert_lines(lines, font, w - 28, tag)
    hgt = lh * len(lines) + 40
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.polygon(tail, fill=BULLE + (235,), outline=BULLE_BD + (235,))
    ld.rounded_rectangle([x, y, x + w, y + hgt], radius=18, fill=BULLE + (235,), outline=BULLE_BD + (235,), width=2)
    for i, l in enumerate(lines):
        ld.text((x + w / 2, y + 20 + i * lh + lh / 2), l, font=font, fill=INK + (255,), anchor="mm")
    return Image.alpha_composite(base, lay), hgt

def cactus_paste(base, x, y, w, h):
    # ombre douce
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse([x + 14, y + h - 26, x + w - 14, y + h + 2], fill=(60, 40, 25, 80))
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    base = Image.alpha_composite(base, sh)
    c = CAC.resize((w, h), Image.LANCZOS)
    base.paste(c, (x, y), c)
    return base

def case(base, x0, y0, cw, ch, item, big):
    sc = scene_layer(cw, ch, item["scene"])
    base.paste(sc, (x0, y0), sc)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=14, outline=CACAO, width=3)
    if big:
        chip(d, x0 + 52, y0 + 24, item["chip"], F_CHIP16, 40)
        cx0, cw0, cf, clh = x0 + 52, 692, F_CARD16, 40
    else:
        chip(d, x0 + 16, y0 + 16, item["chip"], F_CHIP, 34)
        cx0, cw0, cf, clh = x0 + 16, 477, F_CARD, 36
    base, _ = cartouche(base, cx0, y0 + (76 if big else 58), cw0, item["title"], cf, clh, "titre " + item["chip"])
    if big:
        bw, bf, blh = 430, F_BUB16, 36
        bx, by = x0 + 52, y0 + 196
        mouth = (x0 + 798 + 133, y0 + 51 + 140)
    else:
        bw, bf, blh = 290, F_BUB, 34
        bx, by = x0 + 16, y0 + 168
        mouth = (x0 + 323 + 97, y0 + 156 + 102)
    lines = item["bub16"] if big else item["bub"]
    tail = [(bx + bw, by + (30 if len(lines) > 2 else 46)),
            mouth,
            (bx + bw, by + (76 if len(lines) > 2 else 84))]
    base, _ = bubble(base, bx, by, bw, lines, bf, blh, tail, "bulle " + item["chip"])
    if big:
        base = cactus_paste(base, x0 + 798, y0 + 51, 238, 323)
    else:
        base = cactus_paste(base, x0 + 323, y0 + 156, 172, 234)
    return base

def header(base, big):
    d = ImageDraw.Draw(base)
    if big:
        lg = LOGO.resize((156, 156), Image.LANCZOS)
        base.paste(lg, (48, 44), lg)
        kx, ty = 232, 84
        d.text((kx, ty), "JEUDI 10 DÉCEMBRE · ÉDITION DU MATIN", font=F_KICK16, fill=KICKOR, anchor="la")
        assert F_KICK16.getlength("JEUDI 10 DÉCEMBRE · ÉDITION DU MATIN") <= 600
        d.text((kx, ty + 46), "LA BD DU MATIN", font=F_TITLE16, fill=INK, anchor="la")
        d.text((kx, ty + 94), "avec Gaspard", font=F_BUB16, fill=CORAIL, anchor="la")
        d.rounded_rectangle([856, 64, 1040, 112], radius=24, fill=CORAIL)
        d.text((948, 88), "unbienfou.fr", font=F_PILL16, fill=(255, 253, 243), anchor="mm")
    else:
        lg = LOGO.resize((132, 132), Image.LANCZOS)
        base.paste(lg, (44, 40), lg)
        kx, ty = 200, 64
        d.text((kx, ty), "JEUDI 10 DÉCEMBRE · ÉDITION DU MATIN", font=F_KICK, fill=KICKOR, anchor="la")
        assert F_KICK.getlength("JEUDI 10 DÉCEMBRE · ÉDITION DU MATIN") <= 640
        d.text((kx, ty + 44), "LA BD DU MATIN", font=F_TITLE, fill=INK, anchor="la")
        d.text((kx, ty + 94), "avec Gaspard", font=F_BUB, fill=CORAIL, anchor="la")
        d.rounded_rectangle([866, 52, 1040, 96], radius=22, fill=CORAIL)
        d.text((953, 74), "unbienfou.fr", font=F_PILL, fill=(255, 253, 243), anchor="mm")
    return base

def footer(base, y, font):
    d = ImageDraw.Draw(base)
    txt = "unbienfou.fr · LE MÉDIA POSITIF · SOURCÉ · VÉRIFIÉ"
    assert font.getlength(txt) <= 1000
    d.text((base.width / 2, y), txt, font=font, fill=CACAO, anchor="mm")
    return base

def build(W, H, big):
    im = Image.new("RGB", (W, H), CREME).convert("RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle([24, 24, W - 24, H - 24], outline=CADRE, width=2)
    im = header(im, big)
    if big:
        cw, ch = 1032, 384
        for i, y in enumerate([250, 648, 1046, 1444]):
            im = case(im, 24, y, cw, ch, CASES[i], big)
    else:
        cw, ch = 509, 398
        for (cx, cy, i) in [(24, 190, 0), (547, 190, 1), (24, 602, 2), (547, 602, 3)]:
            im = case(im, cx, cy, cw, ch, CASES[i], big)
    im = footer(im, H - 52, F_FOOT16 if big else F_FOOT)
    return im.convert("RGB")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    carre = build(1080, 1080, False)
    carre.save(os.path.join(OUT, "bd-matin-10-12-carre.jpg"), quality=88)
    tik = build(1080, 1920, True)
    tik.save(os.path.join(OUT, "bd-matin-10-12-tiktok.jpg"), quality=88)
    for i, c in enumerate(CASES):
        crop = carre.crop((24 + (i % 2) * 523 + 4, 190 + (i // 2) * 412 + 4,
                           24 + (i % 2) * 523 + 509 - 4, 190 + (i // 2) * 412 + 398 - 4))
        crop = crop.resize((759, 585), Image.LANCZOS)
        crop.save(os.path.join(OUT, "qa-case%d.jpg" % (i + 1)), quality=86)
    print("planches rendues :", OUT)
