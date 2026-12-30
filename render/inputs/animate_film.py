#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Film « Un bien fou pour votre entreprise » — moteur d'animation paramétrique.
6 plans, 24,0 s, 1920×1080 @ 30 fps (720 frames), logo + unbienfou.fr sur chaque frame.

PRINCIPE : render_frame(t) dessine l'image au temps t. À l'état de repos,
chaque plan reproduit EXACTEMENT les masters v2 validés par Tony
(render_keyframes.py, MD5 archivés au journal), à DEUX corrections QA près,
défauts présents dans les masters mais invisibles à l'échelle de la planche :
  - plan1 : ligne parasite « Vos équipes lisent quoi, » dupliquée (copie non
    centrée à y=720) — supprimée ;
  - plan2 : « bonne » (corail) dessiné PAR-DESSUS « une » à x=880 au lieu de
    suivre à x=880+wl — corrigé, la ligne se lit « une bonne ».

Transitions : fondu dip vers le crème marque #fffaf2 (signature maison).
Le film commence et finit dans le crème → boucle propre en <video loop>.

Usage :
  python animate_film.py --qa                 # frames de repos vs masters + rapport
  python animate_film.py --film DIR [N]       # frames f_%04d.png (1/N) + qa/*.jpg
  python animate_film.py --gif OUT.gif [N]   # aperçu GIF (1 frame sur N)
  python animate_film.py --frame T OUT.png   # une frame au temps t (debug)

Env : FONT_DIR et ASSET_DIR (défauts = chemins canoniques locaux ;
dans GitHub Actions : render/inputs).
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1920, 1080
CREME=(255,250,242); CACAO=(107,74,53); CORAIL=(232,138,106); SAUGE=(109,143,104)
PECHE=(240,165,106); CADRE=(240,223,194); BRUN=(28,25,23); BLANC=(255,255,255)
GRIS_T=(74,58,48); ORANGE=(232,160,106); VERT=(5,150,105)

FONT_DIR=os.environ.get("FONT_DIR","/home/user/skills/presentation-builder/runtime/library/.bundled/")
ASSET_DIR=os.environ.get("ASSET_DIR","/home/user/knowledge/communication-un-bien-fou/assets/")
if FONT_DIR and not FONT_DIR.endswith("/"): FONT_DIR+="/"
if ASSET_DIR and not ASSET_DIR.endswith("/"): ASSET_DIR+="/"
def GEL_IT(): return FONT_DIR+"Gelasio-Italic-1d8bda4f.ttf"
def GEL_BDIT(): return FONT_DIR+"Gelasio-BoldItalic-aa87e21b.ttf"
def GEL_REG(): return FONT_DIR+"Gelasio-Regular-48c797fb.ttf"

CACTUS=Image.open(ASSET_DIR+"cactus-cut.png").convert("RGBA")
_LOGO=None
def _logo():
    global _LOGO
    if _LOGO is None:
        p=ASSET_DIR+"logo240.png"                       # plat (GitHub Actions)
        if not os.path.exists(p):
            p=ASSET_DIR+"film-noel-25-12-jour/logo240.png"  # canonique local
        _LOGO=Image.open(p).convert("RGBA")
    return _LOGO

FPS=30.0
DUR=24.0
NF=int(DUR*FPS)                 # 720 frames
BOUNDS=[0.0,3.5,7.0,11.5,15.5,19.5,24.0]

def font(p,s): return ImageFont.truetype(p,s)

# ─── Easings ───────────────────────────────────────────────────────────
def clamp01(x): return 0.0 if x<0 else (1.0 if x>1 else x)
def ease_out_cubic(p): p=clamp01(p); return 1-(1-p)**3
def ease_in_quad(p): p=clamp01(p); return p*p
def ease_out_back(p,k=1.70158):
    p=clamp01(p); q=p-1; return 1+(k+1)*q**3+k*q*q

# ─── Primitives (copie exacte de render_keyframes.py v2) ────────────────
def grain(img, alpha=9, seed=7):
    rng=np.random.default_rng(seed)
    a=np.zeros((H,W,4),dtype=np.uint8)
    a[...,0:3]=(28,25,23)
    a[...,3]=rng.integers(0,alpha,(H,W))
    g=Image.fromarray(a,"RGBA")
    base=img.convert("RGBA"); base.alpha_composite(g); return base

_VIGN_MASK=None
def _vign_mask():
    global _VIGN_MASK
    if _VIGN_MASK is None:
        v=Image.new("L",(W,H),0); d=ImageDraw.Draw(v)
        d.ellipse([-W*0.18,-H*0.22,W*1.18,H*1.22],fill=255)
        v=v.filter(ImageFilter.GaussianBlur(160))
        _VIGN_MASK=Image.eval(v,lambda x:(255-x)*26//255)
    return _VIGN_MASK

def vignette(img):
    dark=Image.new("RGBA",(W,H),(74,48,33,255))
    base=img.convert("RGBA")
    base.paste(dark,(0,0),_vign_mask()); return base

def soleil(cx,cy,r,hmax):
    yy,xx=np.mgrid[0:H,0:W]
    dist=np.sqrt((xx-cx)**2+(yy-cy)**2)/r
    g=np.clip(dist,0,1)[...,None]
    c1=np.array([240,165,106]); c2=np.array([255,232,205])
    rgb=(c1*(1-g)+c2*g).astype(np.uint8)*np.ones((H,W,1),dtype=np.uint8)
    alpha=(np.clip(1-dist,0,1)*255).astype(np.uint8)
    masque_haut=(yy<=cy).astype(np.uint8)*255
    a=(alpha*0.92).astype(np.uint8)
    a=np.minimum(a,masque_haut)
    im=Image.fromarray(rgb,"RGB").convert("RGBA")
    aimg=Image.fromarray(a,"L"); im.putalpha(aimg)
    return im.filter(ImageFilter.GaussianBlur(6))

def halo_radial(cx,cy,r,color,alpha_top=70):
    yy,xx=np.mgrid[0:H,0:W]
    dist=np.sqrt((xx-cx)**2+(yy-cy)**2)/r
    a=(np.clip(1-dist,0,1)*alpha_top).astype(np.uint8)
    rgb=np.zeros((H,W,3),dtype=np.uint8); rgb[:,:]=color
    im=Image.fromarray(rgb,"RGB").convert("RGBA")
    im.putalpha(Image.fromarray(a,"L"))
    return im.filter(ImageFilter.GaussianBlur(30))

def ombre(base,x0,y0,x1,y1,blur=30,alpha=60,offset=14):
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    d.rounded_rectangle([x0,y0+offset,x1,y1+offset],18,fill=(74,48,33,alpha))
    lay=lay.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(lay); return base

def pastille(base,x,y,w,h,fill,radius=22,outline=None,ow=0):
    d=ImageDraw.Draw(base)
    d.rounded_rectangle([x,y,x+w,y+h],radius,fill=fill,outline=outline,width=ow)

def texte_cadre(draw,x,y,txt,f,fill):
    w=draw.textlength(txt,font=f)
    assert w<=1600, f"DÉBORDEMENT ({w:.0f}px): {txt}"
    draw.text((x,y),txt,font=f,fill=fill)

def ligne_cadree(draw,x,y,txt,f,fill):
    w=draw.textlength(txt,font=f); assert w<=1600,f"DÉBORDEMENT ({w:.0f}px): {txt}"
    draw.text((x,y),txt,font=f,fill=fill)

def check(d,x,y,s,color,w=6):
    d.line([x,y+s*0.55,x+s*0.33,y+s*0.9],fill=color,width=w)
    d.line([x+s*0.33,y+s*0.9,x+s,y],fill=color,width=w)

def marque(base):
    lg=_logo().resize((64,64),Image.LANCZOS)
    base.alpha_composite(lg,(W-232,H-118))
    d=ImageDraw.Draw(base)
    d.text((W-156,H-118),"Un bien fou",font=font(GEL_BDIT(),26),fill=CACAO)
    d.text((W-156,H-82),"unbienfou.fr",font=font(GEL_REG(),17),fill=ORANGE)
    return base

def nouvelle_carte(base,x,y,w,h,titre_l1,titre_l2,tint):
    ombre(base,x,y,x+w,y+h,blur=26,alpha=46,offset=12)
    d=ImageDraw.Draw(base)
    d.rounded_rectangle([x,y,x+w,y+h],20,fill=BLANC,outline=CADRE,width=3)
    d.rounded_rectangle([x+26,y+24,x+w-26,y+24+92],14,fill=tint)
    d.ellipse([x+w/2-26,y+34,x+w/2+26,y+86],outline=BLANC,width=6)
    d.rounded_rectangle([x+26,y+132,x+26+168,y+132+34],17,fill=VERT)
    tw=d.textlength("✓ VÉRIFIÉ",font=font(GEL_BDIT(),17))
    d.text((x+26+(168-tw)/2,y+132+7),"✓ VÉRIFIÉ",font=font(GEL_BDIT(),17),fill=BLANC)
    d.rounded_rectangle([x+204,y+132,x+204+150,y+132+34],17,outline=VERT,width=2)
    tw=d.textlength("SOURCÉ",font=font(GEL_BDIT(),17))
    d.text((x+204+(150-tw)/2,y+132+7),"SOURCÉ",font=font(GEL_BDIT(),17),fill=VERT)
    d.text((x+26,y+186),titre_l1,font=font(GEL_IT(),25),fill=BRUN)
    d.text((x+26,y+220),titre_l2,font=font(GEL_IT(),25),fill=BRUN)
    for i,c in enumerate([CADRE,CADRE,(248,220,200)]):
        d.rounded_rectangle([x+26,y+262+i*20,x+26+(w-52)*(1-0.12*i),y+262+i*20+8],4,fill=c)
    d.text((x+26,y+330),"Source : presse nationale · lien vérifié",font=font(GEL_REG(),15),fill=(138,122,110))
    return base

# ─── Mise en scène : calque animé ───────────────────────────────────────
class DrawCtx:
    """Draw + accès au calque (._img) pour ombre/pastille/composite."""
    def __init__(self,lay):
        self._img=lay
        self._d=ImageDraw.Draw(lay)
    def __getattr__(self,name): return getattr(self._d,name)

def staged(img, draw_fn, alpha=1.0, off=(0,0)):
    """draw_fn reçoit un DrawCtx sur calque transparent ; alpha<1 ou
    off != 0 anime l'élément. alpha=1, off=(0,0) => pixels du master."""
    if alpha<=0: return img
    lay=Image.new("RGBA",(W,H),(0,0,0,0))
    draw_fn(DrawCtx(lay))
    if alpha<1:
        a=lay.getchannel("A").point(lambda v:int(v*alpha))
        lay.putalpha(a)
    ox,oy=off
    img.alpha_composite(lay,(int(round(ox)),int(round(oy))))
    return img

CREME_IMG=Image.new("RGBA",(W,H),CREME+(255,))

def dip(img,a):
    if a<=0: return img
    return Image.blend(img,CREME_IMG,clamp01(a))

def slide(p,dy):
    """prog -> (alpha, offset) pour entrées glissées."""
    e=ease_out_cubic(p)
    return e,(0,dy*(1-e))

# ══════════ PLAN 1 — LA QUESTION (0 → 3,5 s) ══════════
def plan1(u):
    p_kb=ease_out_cubic(u/1.6)
    img=Image.new("RGBA",(W,H),CREME)
    img.alpha_composite(halo_radial(W/2,H*0.42+26*(1-p_kb),900*(0.94+0.06*p_kb),PECHE,32))
    img.alpha_composite(halo_radial(W*0.2,H*0.2+16*(1-p_kb),520*(0.94+0.06*p_kb),(170,205,168),22))
    def kicker(dd):
        k="U N   B I E N   F O U   P O U R   V O T R E   E N T R E P R I S E"
        f=font(GEL_IT(),30)
        texte_cadre(dd,W/2-dd.textlength(k,font=f)/2,150,k,f,ORANGE)
    al,of=slide((u-0.10)/0.55,12); of=(0,-of[1])
    staged(img,kicker,alpha=al,off=of)
    def ligne1(dd):
        f=font(GEL_BDIT(),104); l1="Vos équipes lisent quoi,"
        w1=dd.textlength(l1,font=f)
        dd.text(((W-w1)/2,400),l1,font=f,fill=CACAO)
    pr=clamp01((u-0.40)/0.70)
    staged(img,ligne1,alpha=ease_out_cubic(pr),off=(0,-80*(1-ease_out_back(pr))))
    def ligne2(dd):
        f=font(GEL_BDIT(),104); l2="ce lundi matin ?"
        w2=dd.textlength(l2,font=f); x2=(W-w2)/2
        dd.text((x2,520),l2,font=f,fill=CACAO)
        wl=dd.textlength("ce ",font=f)
        dd.text((x2+wl,520),"lundi",font=f,fill=CORAIL)
        wl2=wl+dd.textlength("lundi",font=f)
        dd.text((x2+wl2,520)," matin ?",font=f,fill=CACAO)
    pr=clamp01((u-0.85)/0.70)
    staged(img,ligne2,alpha=ease_out_cubic(pr),off=(0,-80*(1-ease_out_back(pr))))
    return img

# ══════════ PLAN 2 — LE CONTRASTE (3,5 → 7 s) ══════════
def plan2(u):
    p_kb=ease_out_cubic(u/1.5)
    img=Image.new("RGBA",(W,H),CREME)
    img.alpha_composite(halo_radial(560,760+20*(1-p_kb),560*(0.94+0.06*p_kb),PECHE,34))
    # pile grise statique (identique master), entrée glissée douce
    def pile(dd):
        grays=[((390,700),(210,252),3),((410,660),(190,250),-3),((430,700),(180,248),5)]
        for (x,y),(w,h),rot in grays:
            lay=Image.new("RGBA",(w,h),(235,231,225,255))
            dd2=ImageDraw.Draw(lay)
            dd2.rounded_rectangle([0,0,w-1,h-1],16,fill=(235,231,225),outline=(216,210,202),width=3)
            for i in range(4):
                dd2.rounded_rectangle([28,40+i*46,w-40,40+i*46+12],6,fill=(209,203,195))
            lay=lay.rotate(rot,expand=True,resample=Image.BICUBIC)
            ombre(dd._img,x,y,x+w,y+h,blur=24,alpha=36,offset=10)
            dd._img.alpha_composite(lay,(x,y-30))
    al,of=slide(u/0.50,10)
    staged(img,pile,alpha=al,off=of)
    # dossier qui tombe (ombre + dossier + badge sur un même calque mobile)
    def dossier(dd):
        dx,dy,dw,dh=430,330,300,250
        ombre(dd._img,dx,dy,dx+dw,dy+dh,blur=40,alpha=80,offset=18)
        d2=ImageDraw.Draw(dd._img)
        d2.rounded_rectangle([dx,dy,dx+dw,dy+dh],22,fill=BLANC,outline=CORAIL,width=5)
        d2.rounded_rectangle([dx,dy,dx+dw,dy+62],22,fill=CORAIL)
        d2.rectangle([dx,dy+40,dx+dw,dy+62],fill=CORAIL)
        tw=d2.textlength("UN BIEN FOU",font=font(GEL_BDIT(),26))
        d2.text((dx+(dw-tw)/2,dy+16),"UN BIEN FOU",font=font(GEL_BDIT(),26),fill=BLANC)
        for i,c in enumerate([CADRE,CADRE,(248,220,200),CADRE]):
            d2.rounded_rectangle([dx+30,dy+92+i*38,dx+30+(dw-60)*(1-0.08*i),dy+92+i*38+12],6,fill=c)
        d2.rounded_rectangle([dx+dw-120,dy-18,dx+dw+8,dy+18],18,fill=VERT)
        tw=d2.textlength("3 NOUVELLES",font=font(GEL_BDIT(),17))
        d2.text((dx+dw-120+(128-tw)/2,dy-11),"3 NOUVELLES",font=font(GEL_BDIT(),17),fill=BLANC)
    pr=clamp01((u-0.35)/0.50); q=ease_in_quad(pr)
    off=-700*(1-q)
    if u>0.85:
        r=min((u-0.85)/0.28,1.0)
        off+= -16*math.sin(math.pi*r)*math.exp(-2.5*r)
    staged(img,dossier,alpha=1.0 if pr>0 else 0.0,off=(0,off))
    # soleil qui se lève + ligne d'horizon
    ps=ease_out_cubic((u-0.55)/1.10)
    if ps>0:
        sun=soleil(560,830+70*(1-ps),150,80)
        if ps<1:
            a=sun.getchannel("A").point(lambda v:int(v*ps))
            sun.putalpha(a)
        img.alpha_composite(sun)
        d=ImageDraw.Draw(img)
        d.line([380,832,740,832],fill=(138,101,71),width=6)
    # texte à droite, lignes séquencées (« une bonne » corrigé : bonne suit une)
    f96=font(GEL_BDIT(),96)
    def t1(dd): ligne_cadree(dd,880,300,"Et si c'était",f96,CACAO)
    def t2(dd):
        ligne_cadree(dd,880,418,"une",f96,CACAO)
        wl=dd.textlength("une ",font=f96)
        dd.text((880+wl,418),"bonne",font=f96,fill=CORAIL)
    def t3(dd): ligne_cadree(dd,880,536,"nouvelle ?",f96,CACAO)
    for i,fn in enumerate([t1,t2,t3]):
        al,of=slide((u-1.10-0.28*i)/0.50,26)
        staged(img,fn,alpha=al,off=of)
    return img

# ══════════ PLAN 3 — LE CONTENU (7 → 11,5 s) ══════════
def plan3(u):
    p_kb=ease_out_cubic(u/1.6)
    img=Image.new("RGBA",(W,H),CREME)
    img.alpha_composite(halo_radial(W/2,300+22*(1-p_kb),900*(0.94+0.06*p_kb),(170,205,168),24))
    def kicker(dd):
        k="C H A Q U E   S E M A I N E ,   D A N S   V O T R E   B O Î T E"
        f=font(GEL_IT(),28)
        texte_cadre(dd,W/2-dd.textlength(k,font=f)/2,120,k,f,ORANGE)
    al,of=slide((u-0.10)/0.50,10); of=(0,-of[1])
    staged(img,kicker,alpha=al,off=of)
    f72=font(GEL_BDIT(),72)
    l1="Des nouvelles vérifiées et sourcées,"
    l2="prêtes à publier."
    def tt1(dd):
        w1=dd.textlength(l1,font=f72)
        dd.text(((W-w1)/2,180),l1,font=f72,fill=CACAO)
    def tt2(dd):
        w2=dd.textlength(l2,font=f72)
        dd.text(((W-w2)/2,272),l2,font=f72,fill=CACAO)
    al,of=slide((u-0.35)/0.50,18); staged(img,tt1,alpha=al,off=of)
    al,of=slide((u-0.50)/0.50,18); staged(img,tt2,alpha=al,off=of)
    cards=[("Des voisins grecs partagent","leur électricité solaire",(226,244,228)),
           ("En Occitanie, une filière","ressuscite 40 fermes",(253,243,228)),
           ("Une PME française fait de la","remise en état son métier",(233,240,247))]
    cw,ch=520,400; gap=60; x0=(W-3*cw-2*gap)/2; y0=430
    for i,(t1,t2,tint) in enumerate(cards):
        pr=clamp01((u-(0.80+0.45*i))/0.50)
        if pr<=0: continue
        lay=Image.new("RGBA",(W,H),(0,0,0,0))
        nouvelle_carte(lay,x0+i*(cw+gap),y0,cw,ch,t1,t2,tint)
        a=ease_out_cubic(pr)
        if a<1:
            aa=lay.getchannel("A").point(lambda v:int(v*a)); lay.putalpha(aa)
        img.alpha_composite(lay,(0,int(round(50*(1-a)))))
    return img

# ══════════ PLAN 4 — L'USAGE RH (11,5 → 15,5 s) ══════════
def plan4(u):
    p_kb=ease_out_cubic(u/1.5)
    img=Image.new("RGBA",(W,H),CREME)
    img.alpha_composite(halo_radial(W/2,620+18*(1-p_kb),900*(0.94+0.06*p_kb),PECHE,26))
    def kicker(dd):
        k="V O T R E   N E W S L E T T E R   I N T E R N E"
        f=font(GEL_IT(),28)
        texte_cadre(dd,W/2-dd.textlength(k,font=f)/2,120,k,f,ORANGE)
    al,of=slide((u-0.10)/0.50,10); of=(0,-of[1])
    staged(img,kicker,alpha=al,off=of)
    wx,wy,ww,wh=360,230,1200,700
    def win_chrome(dd):
        ombre(dd._img,wx,wy,wx+ww,wy+wh,blur=44,alpha=70,offset=20)
        dd.rounded_rectangle([wx,wy,wx+ww,wy+wh],24,fill=BLANC,outline=CADRE,width=3)
        dd.rounded_rectangle([wx,wy,wx+ww,wy+64],24,fill=(250,243,230))
        dd.rectangle([wx,wy+34,wx+ww,wy+64],fill=(250,243,230))
        for i,c in enumerate([CORAIL,(240,200,160),SAUGE]):
            dd.ellipse([wx+30+i*36,wy+22,wx+48+i*36,wy+40],fill=c)
        dd.text((wx+140,wy+18),"Intranet — Bonnes nouvelles de la semaine",font=font(GEL_REG(),26),fill=GRIS_T)
    pw=ease_out_cubic((u-0.12)/0.70)
    staged(img,win_chrome,alpha=pw,off=(0,90*(1-pw)))
    def hero(dd):
        dd.rounded_rectangle([wx+40,wy+110,wx+ww-40,wy+330],18,fill=(226,244,228))
        dd.text((wx+90,wy+150),"La bonne nouvelle de la semaine",font=font(GEL_BDIT(),34),fill=BRUN)
        for i,c in enumerate([CADRE,(248,220,200)]):
            dd.rounded_rectangle([wx+90,wy+220+i*34,wx+90+800-100*i,wy+228+i*34+10],5,fill=c)
        dd.rounded_rectangle([wx+ww-320,wy+140,wx+ww-80,wy+300],14,fill=PECHE)
    ph=ease_out_cubic((u-0.60)/0.50)
    staged(img,hero,alpha=ph,off=(0,50*(1-ph)))
    mini=[(248,220,200),(233,240,247),(226,244,228)]
    for i in range(3):
        def minis(dd,i=i):
            mx=wx+40+i*380; my=wy+380
            dd.rounded_rectangle([mx,my,mx+340,my+230],16,fill=mini[i])
            dd.rounded_rectangle([mx+24,my+24,mx+316,my+90],12,fill=BLANC)
            for j in range(3):
                dd.rounded_rectangle([mx+24,my+110+j*34,mx+24+260-j*50,my+118+j*34+9],5,fill=(214,204,192))
        pm=ease_out_cubic((u-0.95-0.22*i)/0.45)
        staged(img,minis,alpha=pm,off=(0,40*(1-pm)))
    def legende(dd):
        l="Vos équipes l'ouvrent vraiment."
        f=font(GEL_BDIT(),56)
        dd.text(((W-dd.textlength(l,font=f))/2,960),l,font=f,fill=CACAO)
    pl=ease_out_cubic((u-1.50)/0.50)
    staged(img,legende,alpha=pl,off=(0,16*(1-pl)))
    return img

# ══════════ PLAN 5 — L'OFFRE (15,5 → 19,5 s) ══════════
def plan5(u):
    p_kb=ease_out_cubic(u/1.5)
    img=Image.new("RGBA",(W,H),CREME)
    img.alpha_composite(halo_radial(W/2,360+20*(1-p_kb),860*(0.94+0.06*p_kb),PECHE,30))
    def kicker(dd):
        k="S A N S   E N G A G E M E N T"
        f=font(GEL_IT(),28)
        texte_cadre(dd,W/2-dd.textlength(k,font=f)/2,110,k,f,ORANGE)
    al,of=slide((u-0.10)/0.50,10); of=(0,-of[1])
    staged(img,kicker,alpha=al,off=of)
    bx=W/2-330; by=210; bw=160; bh=230; gap=25
    digits=[1,4,9]
    def odo_frame(dd):
        ombre(dd._img,bx,by,bx+3*bw+2*gap,by+bh,blur=36,alpha=60,offset=14)
        for i in range(3):
            x=bx+i*(bw+gap)
            dd.rounded_rectangle([x,by,x+bw,by+bh],18,fill=(28,25,23))
            dd.rounded_rectangle([x+8,by+8,x+bw-8,by+bh-8],12,outline=(70,60,52),width=3)
            dd.line([x+6,by+bh/2,x+bw-6,by+bh/2],fill=(70,60,52),width=3)
    po=ease_out_cubic((u-0.20)/0.45)
    staged(img,odo_frame,alpha=po,off=(0,34*(1-po)))
    # roulement mécanique des chiffres (bande verticale masquée par la fenêtre)
    f150=font(GEL_BDIT(),150)
    for i,D in enumerate(digits):
        pr=ease_out_cubic((u-0.70-0.20*i)/0.80)
        if pr<=0: continue
        x=bx+i*(bw+gap)
        off_y=bh*pr*(D+1)
        tmp=Image.new("RGBA",(W,H),(0,0,0,0))
        td=ImageDraw.Draw(tmp)
        for k in range(D+2):
            dg=str(D if k==D+1 else k)
            tw=td.textlength(dg,font=f150)
            td.text((x+(bw-tw)/2,by+28+bh*k-off_y),dg,font=f150,fill=CREME)
        m=Image.new("L",(W,H),0)
        ImageDraw.Draw(m).rectangle([x,by,x+bw,by+bh],fill=255)
        tmp.putalpha(ImageChops.multiply(tmp.getchannel("A"),m))
        img.alpha_composite(tmp)
    # la ligne séparatrice repasse AU-DESSUS des chiffres (ordre du master)
    if po>=1:
        d=ImageDraw.Draw(img)
        for i in range(3):
            x=bx+i*(bw+gap)
            d.line([x+6,by+bh/2,x+bw-6,by+bh/2],fill=(70,60,52),width=3)
    def prix(dd):
        dd.text((bx+3*bw+2*gap+50,by+60),"€ TTC",font=font(GEL_BDIT(),72),fill=CACAO)
        dd.text((bx+3*bw+2*gap+50,by+150),"par mois",font=font(GEL_IT(),40),fill=ORANGE)
    pp=ease_out_cubic((u-1.60)/0.45)
    staged(img,prix,alpha=pp,off=(0,14*(1-pp)))
    cw,ch=380,240; gap2=60; x0=(W-3*cw-2*gap2)/2; y0=560
    forfaits=[("Découverte","79 €",False),("Standard","149 €",True),("Entreprise","299 €",False)]
    for i,(nom,prix_t,ved) in enumerate(forfaits):
        pr=clamp01((u-1.80-0.22*i)/0.45)
        if pr<=0: continue
        x=x0+i*(cw+gap2)
        lay=Image.new("RGBA",(W,H),(0,0,0,0))
        ombre(lay,x,y0,x+cw,y0+ch,blur=30,alpha=50,offset=14)
        dd=ImageDraw.Draw(lay)
        dd.rounded_rectangle([x,y0,x+cw,y0+ch],20,fill=BLANC,outline=CORAIL if ved else CADRE,width=6 if ved else 3)
        dd.text((x+cw/2-dd.textlength(nom,font=font(GEL_IT(),32))/2,y0+30),nom,font=font(GEL_IT(),32),fill=CACAO)
        dd.text((x+cw/2-dd.textlength(prix_t,font=font(GEL_BDIT(),58))/2,y0+86),prix_t,font=font(GEL_BDIT(),58),fill=BRUN)
        if ved:
            dd.rounded_rectangle([x+cw/2-95,y0-20,x+cw/2+95,y0+18],19,fill=CORAIL)
            dd.text((x+cw/2-dd.textlength("LE PLUS CHOISI",font=font(GEL_BDIT(),19))/2,y0-12),"LE PLUS CHOISI",font=font(GEL_BDIT(),19),fill=BLANC)
        st="1 dossier/semaine" if ved else "4 dossiers/mois"
        dd.text((x+cw/2-dd.textlength(st,font=font(GEL_REG(),20))/2,y0+168),st,font=font(GEL_REG(),20),fill=(138,122,110))
        a=ease_out_cubic(pr)
        if a<1:
            aa=lay.getchannel("A").point(lambda v:int(v*a)); lay.putalpha(aa)
        img.alpha_composite(lay,(0,int(round(40*(1-a)))))
    def chips(dd):
        cs=["Sans engagement","Réponse sous 48 h","Premier dossier sous 5 j ouvrés"]
        f=font(GEL_REG(),24)
        xx=(W-sum(dd.textlength(c,font=f)+36+24 for c in cs))/2
        for c in cs:
            wd=dd.textlength(c,font=f)
            pastille(dd._img,xx,880,wd+36,52,fill=(255,255,255),radius=26,outline=CADRE,ow=2)
            dd.text((xx+18,892),c,font=f,fill=CACAO)
            xx+=wd+36+24
    pc=ease_out_cubic((u-2.75)/0.45)
    staged(img,chips,alpha=pc,off=(0,14*(1-pc)))
    return img

# ══════════ PLAN 6 — LE DÉCOLLAGE (19,5 → 24 s) ══════════
def confetti_state():
    """Rejoue EXACTEMENT la séquence rng(42) du master (positions, types,
    couleurs, paramètres) pour que l'état de repos soit identique."""
    rng=np.random.default_rng(42)
    cols=[PECHE,SAUGE,CORAIL,(248,196,145),ORANGE,(138,168,130)]
    out=[]
    for i in range(26):
        cx=rng.integers(160,W-160); cy=rng.integers(240,760)
        typ=rng.integers(0,3); col=cols[i%6]
        if typ==0: par=int(rng.integers(10,22))
        elif typ==1: par=int(rng.integers(14,26))
        else: par=int(rng.integers(7,14))
        out.append((int(cx),int(cy),int(typ),col,int(par)))
    return out

_CONF=None
_CONF_FLIGHT=None
def confetti():
    global _CONF,_CONF_FLIGHT
    if _CONF is None:
        _CONF=confetti_state()
        rng2=np.random.default_rng(99)
        _CONF_FLIGHT=[(float(rng2.uniform(60,190)),
                       0.80+0.45*float(rng2.random()),
                       0.22*float(rng2.random())) for _ in range(26)]
    return _CONF,_CONF_FLIGHT

def draw_confetti(d,cx,cy,typ,col,par,alpha):
    if alpha<1: col=col+(int(255*alpha),)
    if typ==0:
        r=par
        d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=col,width=5)
        for a8 in range(8):
            an=a8*math.pi/4
            d.line([cx+math.cos(an)*r*1.4,cy+math.sin(an)*r*1.4,
                    cx+math.cos(an)*r*1.9,cy+math.sin(an)*r*1.9],fill=col,width=4)
    elif typ==1:
        check(d,cx-par/2,cy-par/2,par,col,w=5)
    else:
        d.ellipse([cx-par,cy-par,cx+par,cy+par],fill=col)

def plan6(u):
    p_kb=ease_out_cubic(u/1.4)
    img=Image.new("RGBA",(W,H),CREME)
    img.alpha_composite(halo_radial(W/2,430+20*(1-p_kb),860*(0.94+0.06*p_kb),PECHE,36))
    img.alpha_composite(halo_radial(W/2,430+20*(1-p_kb),520*(0.94+0.06*p_kb),(255,232,205),46))
    def kicker(dd):
        k="L I V R É   S O U S   5   J O U R S   O U V R É S"
        f=font(GEL_IT(),28)
        texte_cadre(dd,W/2-dd.textlength(k,font=f)/2,110,k,f,ORANGE)
    al,of=slide((u-0.10)/0.50,10); of=(0,-of[1])
    staged(img,kicker,alpha=al,off=of)
    # enveloppe qui tombe (ombre + enveloppe sur un même calque)
    ex,ey,ew,eh=int(W/2)-320,330,640,420
    pr=clamp01((u-0.15)/0.45); q=ease_in_quad(pr)
    off=-620*(1-q)
    if u>0.60:
        r=min((u-0.60)/0.30,1.0)
        off+= -16*math.sin(math.pi*r)*math.exp(-2.5*r)
    def enveloppe(dd):
        tmp=Image.new("RGBA",(ew,eh),(0,0,0,0))
        dd2=ImageDraw.Draw(tmp)
        dd2.rounded_rectangle([0,0,ew-1,eh-1],26,fill=BLANC,outline=CADRE,width=6)
        dd2.line([18,26,ew/2,eh/2-6],fill=CORAIL,width=10)
        dd2.line([ew/2,eh/2-6,ew-18,26],fill=CORAIL,width=10)
        tmp=tmp.rotate(4,resample=Image.BICUBIC,expand=True)
        ombre(dd._img,ex+40,ey+40,ex+ew-20,ey+eh+40,blur=50,alpha=70,offset=30)
        dd._img.alpha_composite(tmp,(ex,ey))
    staged(img,enveloppe,alpha=1.0 if pr>0 else 0.0,off=(0,off))
    d=ImageDraw.Draw(img)
    # tampon qui s'écrase (échelle autour du centre (W/2, 258))
    pst=clamp01((u-0.86)/0.14)
    if pst>0:
        s=1+0.9*(1-ease_in_quad(pst))
        cx,cy=W/2,258
        d.ellipse([cx-78*s,cy-78*s,cx+78*s,cy+78*s],fill=CORAIL,outline=(250,243,230),width=8)
        check(d,cx-40*s,cy-33*s,80*s,(255,243,222),w=14)
    # anneau de choc → anneau final du master (ellipse rx=150, ry=108 au repos)
    if pst>=1:
        e=ease_out_cubic((u-1.00)/0.55)
        rx=78+72*e; ry=78+30*e
        al=int(255*(0.35+0.65*e))
        d.ellipse([W/2-rx,258-ry,W/2+rx,258+ry],outline=(232,138,106,al),width=5)
    # confettis balistiques vers leurs positions du master
    etat,vol=confetti()
    for i,(cx0,cy0,typ,col,par) in enumerate(etat):
        h,dur,dly=vol[i]
        qq=clamp01((u-(1.00+dly))/dur)
        if qq<=0: continue
        e=ease_out_cubic(qq)
        px_=W/2+(cx0-W/2)*e
        py_=258+(cy0-258)*e-h*math.sin(math.pi*e)
        draw_confetti(d,px_,py_,typ,col,par,min(1.0,qq*5))
    # cactus canonique (montée)
    pcx=ease_out_cubic((u-1.25)/0.65)
    if pcx>0:
        cw2=int(CACTUS.width*0.62); ch2=int(CACTUS.height*0.62)
        c=CACTUS.resize((cw2,ch2),Image.LANCZOS)
        lay=Image.new("RGBA",(W,H),(0,0,0,0))
        lay.alpha_composite(c,(130,H-ch2-40))
        if pcx<1:
            a=lay.getchannel("A").point(lambda v:int(v*pcx)); lay.putalpha(a)
        img.alpha_composite(lay,(0,int(round(110*(1-pcx)))))
    def etvoila(dd):
        l1="Et voilà"
        f=font(GEL_BDIT(),130)
        w1=dd.textlength(l1,font=f)
        dd.text(((W-w1)/2-24,700),l1,font=f,fill=CACAO)
        dd.text(((W-w1)/2+w1-24,700),".",font=f,fill=CORAIL)
    pe=ease_out_cubic((u-1.95)/0.55)
    staged(img,etvoila,alpha=pe,off=(0,26*(1-pe)))
    def cta(dd):
        cta_t="Demandez votre devis"
        fc=font(GEL_BDIT(),44)
        wc=dd.textlength(cta_t,font=fc)
        pastille(dd._img,W/2-(wc+120)/2,900,(wc+120),84,fill=CORAIL,radius=42)
        dd.text((W/2-wc/2,918),cta_t,font=fc,fill=BLANC)
    pcv=ease_out_cubic((u-2.55)/0.45)
    staged(img,cta,alpha=pcv,off=(0,14*(1-pcv)))
    return img

PLANS=[plan1,plan2,plan3,plan4,plan5,plan6]
REST=[2.4,2.6,3.5,2.8,3.3,3.5]   # u de repos (tout posé, avant fondu sortant)

def render_frame(t,frame_idx=None,qa=False):
    t=min(max(t,0.0),DUR-1e-6)
    for i in range(6):
        if BOUNDS[i]<=t<BOUNDS[i+1]:
            u=t-BOUNDS[i]; dur=BOUNDS[i+1]-BOUNDS[i]
            img=PLANS[i](u)
            break
    img=marque(img)
    seed=7 if (qa or frame_idx is None) else 1000+frame_idx
    img=grain(img,9,seed)
    img=vignette(img)
    a_in=(1-ease_out_cubic(t/0.45)) if i==0 else (1-ease_out_cubic(u/0.32))
    if i==5:
        a_out=ease_in_quad((u-(dur-0.55))/0.55)
    else:
        a_out=ease_in_quad((u-(dur-0.30))/0.30)
    a=a_in if a_in>a_out else a_out
    if a>0: img=dip(img,a)
    return img

# ─── QA : frames de repos vs masters ────────────────────────────────────
def qa():
    masters_dir=os.environ.get("MASTERS_DIR","/home/user/work-film")
    print("QA frames de repos (grain seed 7) vs masters v2")
    for i in range(6):
        t=BOUNDS[i]+REST[i]
        f=np.array(render_frame(t,qa=True).convert("RGB"))
        mpath=os.path.join(masters_dir,f"plan{i+1}.png")
        if not os.path.exists(mpath):
            print(f"plan{i+1}: master absent"); continue
        m=np.array(Image.open(mpath).convert("RGB"))
        diff=np.abs(f.astype(int)-m.astype(int)).max(axis=2)
        ys,xs=np.where(diff>12)
        if len(ys):
            box=(int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))
        else:
            box=None
        print(f"plan{i+1}: px>12 : {(diff>12).sum()} (bbox {box}), max {diff.max()}, "
              f"px>0 : {(diff>0).sum()}")

# ─── Rendu des frames ───────────────────────────────────────────────────
def _pool_render_film(args):
    f,outdir=args
    img=render_frame((f+0.5)/FPS,frame_idx=f).convert("RGB")
    img.save(os.path.join(outdir,f"f_{f:04d}.png"))
    return f

def _pool_render_gif(args):
    f,every=args
    img=render_frame((f+0.5)/FPS,frame_idx=f).convert("RGB")
    im=img.resize((512,288),Image.LANCZOS)
    im=im.filter(ImageFilter.GaussianBlur(0.6))
    return f,im.quantize(colors=128,method=Image.MEDIANCUT,dither=Image.NONE)

def _pool(every,outdir=None):
    from multiprocessing import Pool
    idxs=list(range(0,NF,every))
    nproc=max(1,os.cpu_count() or 1)
    if every==1:
        with Pool(nproc) as pool:
            for f in pool.imap_unordered(_pool_render_film,[(i,outdir) for i in idxs]):
                pass
        return None
    small={}
    with Pool(nproc) as pool:
        for f,im in pool.imap_unordered(_pool_render_gif,[(i,every) for i in idxs]):
            small[f]=im
    return small

QA_MOMENTS={"01-question":0.90,"02-dossier":4.15,"03-cartes":8.30,"04-intranet":12.40,
            "05-odometre":17.00,"06-tampon":20.90,"07-cta":23.30,"08-depart":0.18}

def qa_stills(outdir):
    os.makedirs(outdir,exist_ok=True)
    for name,tm in QA_MOMENTS.items():
        f=int(tm*FPS)
        img=render_frame((f+0.5)/FPS,frame_idx=f).convert("RGB")
        prev=img.resize((1088,612),Image.LANCZOS)
        prev=prev.filter(ImageFilter.UnsharpMask(radius=2,percent=60,threshold=2))
        prev.save(os.path.join(outdir,f"{name}.jpg"),quality=88)

def render_film(outdir,every=1):
    os.makedirs(outdir,exist_ok=True)
    _pool(every,outdir)
    qa_stills(os.path.join(outdir,"qa"))
    print(f"frames -> {outdir}")

def render_gif(out,every=5):
    small=_pool(every)
    ims=[small[f] for f in sorted(small)]
    dur_ms=int(1000*every/FPS)
    ims[0].save(out,save_all=True,append_images=ims[1:],duration=dur_ms,loop=0,optimize=True)
    print(f"GIF {len(ims)} frames x {dur_ms} ms -> {out} ({os.path.getsize(out)/1048576:.2f} Mio)")

def one_frame(t,out):
    render_frame(t,frame_idx=int(t*FPS)).convert("RGB").save(out)
    print("frame",round(t,3),"->",out)

if __name__=="__main__":
    if len(sys.argv)<2: print(__doc__); sys.exit(1)
    a=sys.argv[1]
    if a=="--qa": qa()
    elif a=="--film":
        every=int(sys.argv[3]) if len(sys.argv)>3 else 1
        render_film(sys.argv[2],every)
    elif a=="--gif":
        every=int(sys.argv[3]) if len(sys.argv)>3 else 5
        render_gif(sys.argv[2],every)
    elif a=="--frame": one_frame(float(sys.argv[2]),sys.argv[3])
    else: print(__doc__); sys.exit(1)
