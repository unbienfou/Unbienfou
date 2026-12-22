#!/usr/bin/env python3
# Générateur du film « Le matin qui fait du bien » (motion design UBF).
# Rendu frame par frame 1080x1920 ; --preview pour GIF aperçu, sinon dossier frames.
import sys, os, glob, math, random, argparse
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
CREME=(255,250,242); CADRE=(240,223,194); CORAIL=(232,138,106); CACAO=(107,74,53)
BRUN=(28,25,23); ORANGE=(232,160,106); VERT=(5,150,105); BLANC=(255,255,255)
FDIR='fonts/'
GEL_BI='font-bi.ttf'; GEL_I='font-i.ttf'; GEL_B='font-b.ttf'
def F(n,s): return ImageFont.truetype(FDIR+n, s)

TOOL='assets/'
KIT='assets/'
def scene(pat):
    g=glob.glob(TOOL+f'{pat}.jpg') or glob.glob(KIT+f'{pat}.jpg')
    return Image.open(g[0]).convert('RGB')
SCENES={
 'gris': scene('scene1'),
 'trott': scene('scene2'),
 'journal': scene('scene3'),
 'kiosque': scene('scene4'),
 'cafe': scene('scene5'),
 'soir': scene('scene6'),
}
CACTUS=Image.open('assets/cactus-cut.png').convert('RGBA')
LOGO=Image.open('assets/logo240.png').convert('RGBA')

# ---------- easing ----------
def clamp01(x): return 0.0 if x<0 else (1.0 if x>1 else x)
def ease_out(x): x=clamp01(x); return 1-(1-x)**3
def ease_io(x): x=clamp01(x); return x*x*(3-2*x)
def spring(x):  # léger dépassement
    x=clamp01(x)
    if x==0: return 0
    if x>=1: return 1
    return 1 - math.exp(-6*x)*math.cos(9*x)

# ---------- géométrie planche (identité marque) ----------
PX,PY,PW,PH = 48,140,984,900   # fenêtre photo
def tw(d,s,f): return d.textbbox((0,0),s,font=f)[2]
def cover(src, cw, ch):
    sw,sh=src.size
    k=max(cw/sw, ch/sh)
    nw,nh=int(sw*k+0.5), int(sh*k+0.5)
    im=src.resize((nw,nh), Image.LANCZOS)
    return im.crop(((nw-cw)//2,(nh-ch)//2,(nw-cw)//2+cw,(nh-ch)//2+ch))
RMASK=Image.new('L',(PW,PH),0); ImageDraw.Draw(RMASK).rounded_rectangle([0,0,PW,PH],28,fill=255)

def kb_cover(src, zoom0, zoom1, panx, pany, t):
    """Ken Burns : fenêtre zoomée qui dérive. Pré-crop 1.12x puis fenêtre glissante."""
    big=cover(src, int(PW*1.12), int(PH*1.12))
    z = zoom0 + (zoom1-zoom0)*ease_io(t)
    # fenêtre de taille PW/z sur le big
    wz = PW*1.12/z; wh = PH*1.12/z
    cx = PW*1.12/2 + panx*ease_io(t)*(PW*1.12-wz)/2
    cy = PH*1.12/2 + pany*ease_io(t)*(PH*1.12-wh)/2
    x0 = min(max(cx-wz/2, 0), PW*1.12-wz); y0 = min(max(cy-wh/2, 0), PH*1.12-wh)
    return big.crop((int(x0),int(y0),int(x0+wz),int(y0+wh))).resize((PW,PH), Image.LANCZOS)

def vignette(cov):
    vg=Image.new('L',(PW,PH),0); dv=ImageDraw.Draw(vg)
    dv.rounded_rectangle([0,0,PW,PH],28,fill=110)
    dv.rounded_rectangle([60,60,PW-60,PH-60],20,fill=0)
    vg=vg.filter(ImageFilter.GaussianBlur(40))
    dark=Image.new('RGB',(PW,PH),(50,25,8))
    return Image.composite(dark, cov, vg)

def watermark(img):
    """Logo + unbienfou.fr persistants sur CHAQUE frame (règle 08/12)."""
    d=ImageDraw.Draw(img,'RGBA')
    ls=84
    lg=LOGO.resize((ls,ls), Image.LANCZOS)
    img.paste(lg,(48,52),lg)
    f=F(GEL_B,26)
    t='unbienfou.fr'
    w=tw(d,t,f)+40
    d.rounded_rectangle([W-48-w,72,W-48,124],26,fill=(255,250,242,215),outline=CADRE,width=2)
    d.text((W-48-w/2,98),t,font=f,fill=CACAO,anchor='mm')

def border(img):
    d=ImageDraw.Draw(img)
    d.rounded_rectangle([24,24,W-24,H-24],40,outline=CADRE,width=2)

def badge(img, t_anim):
    d=ImageDraw.Draw(img,'RGBA')
    f=F(GEL_B,26)
    btxt='✓ VÉRIFIÉ · SOURCÉ · 22 DÉC. 2026'
    bw=tw(d,btxt,f)+44
    a=ease_out(t_anim)
    x = W-48-bw + (1-a)*80
    d.rounded_rectangle([x,164,x+bw,220],28,fill=(28,25,23,int(255*a)))
    d.text((x+bw/2,192),btxt,font=f,fill=(255,255,255,int(255*a)),anchor='mm')

def words(layer_d, text, font, fill, x, y, t0, t, dt=0.22, rise=26):
    fill = tuple(fill[:3])
    """Texte mot à mot : montée + fondu."""
    words_=text.split(' ')
    cx=x
    for i,wd in enumerate(words_):
        ta=(t-(t0+i*dt))/0.35
        if ta<=0:
            cx+=tw(layer_d,wd+' ',font); continue
        a=ease_out(ta)
        yy=y - rise*a
        al=int(255*a)
        layer_d.text((cx,yy),wd,font=font,fill=fill+(al,),anchor='lm')
        cx+=tw(layer_d,wd+' ',font)

def cactus_sprite(h):
    w=int(h*CACTUS.width/CACTUS.height)
    return CACTUS.resize((w,h), Image.LANCZOS)

def paste_cactus(img, spr, x, y, alpha=255, flip=False):
    c=spr if not flip else spr.transpose(Image.FLIP_LEFT_RIGHT)
    if alpha<255:
        a=c.split()[3].point(lambda v: v*alpha//255); c.putalpha(a)
    img.paste(c,(int(x),int(y)),c)

def pastille(img, t_anim):
    d=ImageDraw.Draw(img,'RGBA')
    f=F(GEL_B,40)
    ptxt='unbienfou.fr  →'
    pw=tw(d,ptxt,f)+88
    a=spring(t_anim)
    s=0.9+0.1*a
    pwS=int(pw*s); hS=int(86*s)
    d.rounded_rectangle([66,1748-hS,66+pwS,1748],hS//2,fill=CORAIL+(int(255*a),),outline=BLANC+(int(255*a),),width=4)
    d.text((66+pwS/2,1748-hS/2),ptxt,font=f,fill=(255,255,255,int(255*a)),anchor='mm')

def kicker(img, txt, t_anim):
    d=ImageDraw.Draw(img,'RGBA')
    f=F(GEL_B,34)
    a=ease_out((t_anim)/0.4)
    d.text((66,1140+16*(1-a)),txt,font=f,fill=CORAIL+(int(255*a),),anchor='lm')

def chip(img, txt, color, t_anim, y=1052):
    d=ImageDraw.Draw(img,'RGBA')
    f=F(GEL_B,30)
    w=tw(d,txt,f)+52
    a=ease_out(t_anim)
    d.rounded_rectangle([48,y+(1-a)*30,48+w,y+58+(1-a)*30],29,fill=color+(int(255*a),))
    d.text((48+w/2,y+29+(1-a)*30),txt,font=f,fill=(255,255,255,int(255*a)),anchor='mm')

def footer(img):
    d=ImageDraw.Draw(img)
    d.text((W/2,H-92),'UN BIEN FOU · LE MÉDIA POSITIF · SOURCÉ · VÉRIFIÉ',font=F(GEL_B,26),fill=CACAO,anchor='mm')

def photo_base(key, t, dur, zoom0=1.0, zoom1=1.06, panx=0, pany=0):
    img=Image.new('RGB',(W,H),CREME)
    cov=vignette(kb_cover(SCENES[key], zoom0, zoom1, panx, pany, t/dur))
    img.paste(cov,(PX,PY),RMASK)
    return img

def text_block(img, l1, l2, t0, t, size=74):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    ft=F(GEL_BI,size)
    words(ld,l1,ft,BRUN+(255,),66,1268,t0,t)
    words(ld,l2,ft,ORANGE+(255,),66,1268+int(size*1.12),t0+0.5,t)
    img.paste(lay,(0,0),lay)
    d=ImageDraw.Draw(img,'RGBA')
    fe=F(GEL_I,36); a=ease_out((t-(t0+1.4))/0.4)
    if a>0:
        d.text((66,1420),'',font=fe,fill=CACAO,anchor='lm')
    return img

def extrait(img, txt, t_start, t, y=1444):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    fe=F(GEL_I,36)
    words(ld,txt,fe,CACAO+(255,),66,y,t_start,t,dt=0.1,rise=14)
    img.paste(lay,(0,0),lay)

# ================= PLANS =================
DUR=[3.6,3.6,3.6,3.6,3.6,3.6,4.2]
def shot1(t):  # Réveil gris + pluie
    img=photo_base('gris',t,DUR[0],1.0,1.07,panx=0.6)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    rnd=random.Random(11)
    # pluie : traits fins qui tombent
    for i in range(70):
        x=rnd.uniform(40,W-40); ln=rnd.uniform(24,60)
        sp=520+rnd.uniform(0,260)
        yy=((t*sp)+rnd.uniform(0,900)) % (PH+120) - 60
        ld.line([x,PY+yy,x-7,PY+yy+ln],fill=(200,205,215,90),width=2)
    img.paste(lay,(0,0),lay)
    # cactus à contre-jour, immobile, regarde la pluie
    spr=cactus_sprite(300)
    paste_cactus(img,spr,700,780)
    badge(img,t-0.3); kicker(img,'UN BIEN FOU · ÉDITION DU MATIN',t-0.4)
    chip(img,'7 HEURES CHAQUE MATIN',(28,25,23),t-0.2)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    words(ld,'Vos matins',F(GEL_BI,74),BRUN+(255,),66,1268,0.3,t)
    words(ld,'commencent mal ?',F(GEL_BI,74),ORANGE+(255,),66,1352,0.9,t)
    img.paste(lay,(0,0),lay)
    extrait(img,'Un matin grisonnant. Puis une bonne nouvelle.',1.8,t)
    pastille(img,t-1.6); footer(img); watermark(img); border(img)
    return img

def shot2(t):  # Le cactus livreur arrive en trottinette
    img=photo_base('trott',t,DUR[1],1.04,1.0,panx=-0.5)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    a=ease_out(t/1.1)
    x=-260 + a*(300+260)
    bob=math.sin(t*7)*7
    spr=cactus_sprite(330)
    paste_cactus(img,spr,x,700+bob)
    # lignes de vitesse derrière lui
    if 0.05<t<1.6:
        rnd=random.Random(int(t*30))
        for i in range(14):
            yy=rnd.uniform(760,1000); ln=rnd.uniform(60,190); off=rnd.uniform(0,90)
            ld.line([x-40-off,yy+bob,x-40-off-ln,yy+bob],fill=(255,255,255,120),width=3)
    img.paste(lay,(0,0),lay)
    badge(img,t-0.3); kicker(img,'LE CACTUS LIVREUR',t-0.4)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    words(ld,'La bonne nouvelle',F(GEL_BI,74),BRUN+(255,),66,1268,0.6,t)
    words(ld,'arrive chez vous.',F(GEL_BI,74),ORANGE+(255,),66,1352,1.2,t)
    img.paste(lay,(0,0),lay)
    extrait(img,'Une nouvelle souriante, vérifiée à la source.',2.0,t)
    pastille(img,t-1.8); footer(img); watermark(img); border(img)
    return img

def shot3(t):  # La Une du journal
    img=photo_base('journal',t,DUR[2],1.0,1.08,pany=-0.4)
    badge(img,t-0.3); kicker(img,'LA UNE DU MATIN',t-0.4)
    chip(img,'✓ VÉRIFIÉ',VERT,t-0.2)
    spr=cactus_sprite(300); paste_cactus(img,spr,700,780)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    words(ld,'Une bonne nouvelle',F(GEL_BI,74),BRUN+(255,),66,1268,0.4,t)
    words(ld,'vérifiée chaque matin.',F(GEL_BI,74),ORANGE+(255,),66,1352,1.0,t)
    img.paste(lay,(0,0),lay)
    extrait(img,'Pas de rumeur, pas de clickbait : des faits.',1.9,t)
    pastille(img,t-1.7); footer(img); watermark(img); border(img)
    return img

def shot4(t):  # Kiosque + cartes rubriques qui volent
    img=photo_base('kiosque',t,DUR[3],1.05,1.0,panx=0.5)
    badge(img,t-0.3); kicker(img,'AU KIOSQUE DE GASPARD',t-0.4)
    d=ImageDraw.Draw(img,'RGBA')
    f=F(GEL_B,30)
    cards=[('SANTÉ',VERT),('SPORT',CORAIL),('SOLIDARITÉ',(107,74,53))]
    for i,(txt,col) in enumerate(cards):
        ta=ease_out((t-(0.4+i*0.35))/0.5)
        if ta<=0: continue
        w=tw(d,txt,f)+44
        x=W+40-(W+40-320)*ta
        y=986+i*74
        d.rounded_rectangle([x,y,x+w,y+54],27,fill=col+(255,),outline=(255,255,255,220),width=3)
        d.text((x+w/2,y+27),txt,font=f,fill=BLANC,anchor='mm')
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    words(ld,'Sourcé. Vérifié. Positif.',F(GEL_BI,74),BRUN+(255,),66,1300,0.6,t)
    img.paste(lay,(0,0),lay)
    extrait(img,'Des nouvelles positives relues chaque jour.',2.0,t)
    pastille(img,t-1.8); footer(img); watermark(img); border(img)
    return img

def shot5(t):  # Café 7h : vapeur + carte téléphone qui monte
    img=photo_base('cafe',t,DUR[4],1.02,1.07,panx=-0.4)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    # vapeur du café : courbes qui montent en boucle
    for i in range(3):
        ph=t*1.1+i*0.7
        prog=ph % 1.15
        xx=300+i*46+prog*40
        yy=660-prog*260
        al=int(120*(1-prog/1.15))
        pts=[]
        for k in range(18):
            pts.append((xx+math.sin(k/18*math.pi*2+i)*22*(k/18+0.3), yy-k*2))
        ld.line(pts,fill=(255,255,255,al),width=9)
    img.paste(lay,(0,0),lay)
    # carte "newsletter" qui monte depuis le bas de la photo
    a=ease_out((t-0.6)/0.7)
    if a>0:
        cw,ch=520,300
        x=PX+PW-cw-40; y=PY+PH-ch-30+(1-a)*180
        card=Image.new('RGBA',(cw,ch),(0,0,0,0))
        cd=ImageDraw.Draw(card)
        cd.rounded_rectangle([0,0,cw,ch],24,fill=(255,250,242,242),outline=CADRE,width=2)
        lg=LOGO.resize((64,64)); card.paste(lg,(24,20),lg)
        cd.text((100,44),'Un bien fou',font=F(GEL_BI,34),fill=CACAO,anchor='lm')
        cd.text((100,86),'ÉDITION DU MATIN · 7 H',font=F(GEL_B,20),fill=ORANGE,anchor='lm')
        cd.text((24,150),'« Une bonne nouvelle pour',font=F(GEL_I,26),fill=BRUN,anchor='lm')
        cd.text((24,186),'démarrer la journée. »',font=F(GEL_I,26),fill=BRUN,anchor='lm')
        img.paste(card,(int(x),int(y)),card)
    badge(img,t-0.3); kicker(img,'LA NEWSLETTER · GRATUITE',t-0.4)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    words(ld,'Dans votre boîte mail,',F(GEL_BI,74),BRUN+(255,),66,1268,0.4,t)
    words(ld,'à 7 h et à 17 h.',F(GEL_BI,74),ORANGE+(255,),66,1352,1.0,t)
    img.paste(lay,(0,0),lay)
    extrait(img,'Deux éditions par jour, sept jours sur sept.',2.0,t)
    pastille(img,t-1.8); footer(img); watermark(img); border(img)
    return img

def shot6(t):  # Signature rue dorée
    img=photo_base('soir',t,DUR[5],1.0,1.06,panx=0.7)
    badge(img,t-0.3); kicker(img,'UN BIEN FOU',t-0.4)
    spr=cactus_sprite(340)
    bob=math.sin(t*2.2)*8
    paste_cactus(img,spr,120,760+bob)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    words(ld,'Et si on vous rendait',F(GEL_BI,74),BRUN+(255,),66,1268,0.4,t)
    words(ld,'le matin meilleur ?',F(GEL_BI,74),ORANGE+(255,),66,1352,1.0,t)
    img.paste(lay,(0,0),lay)
    extrait(img,'Le média positif français. unbienfou.fr',2.0,t)
    pastille(img,t-1.8); footer(img); watermark(img); border(img)
    return img

def shot7(t):  # End card vivante
    img=Image.new('RGB',(W,H),CREME)
    d=ImageDraw.Draw(img)
    # halo respirant
    a=spring((t-0.2)/0.8)
    if a>0:
        hs=int(340*a*(1+0.02*math.sin(t*3)))
        halo=Image.new('RGBA',(W,H),(0,0,0,0))
        hd=ImageDraw.Draw(halo)
        hd.ellipse([W/2-hs,720-hs,W/2+hs,720+hs],fill=(248,196,145,60))
        halo=halo.filter(ImageFilter.GaussianBlur(70))
        img.paste(halo,(0,0),halo)
    ls=int(340*a)
    if ls>4:
        lg=LOGO.resize((ls,ls), Image.LANCZOS)
        img.paste(lg,(int(W/2-ls/2),int(700-ls/2+10*math.sin(t*2.5))),lg)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    aa=ease_out((t-0.5)/0.5)
    if aa>0:
        ld.text((W/2,1030+16*(1-aa)),'Un bien fou',font=F(GEL_BI,92),fill=CACAO+(int(255*aa),),anchor='mm')
    ab=ease_out((t-0.8)/0.5)
    if ab>0:
        ld.text((W/2,1090+10*(1-ab)),'LE MÉDIA POSITIF',font=F(GEL_B,32),fill=ORANGE+(int(255*ab),),anchor='mm')
        ld.text((W/2,1150),'Une bonne nouvelle vérifiée chaque matin à 7 h.',font=F(GEL_I,38),fill=BRUN+(int(255*ab),),anchor='mm')
    # bouton qui pulse
    btn_a=ease_out((t-1.1)/0.5)
    if btn_a>0:
        fb=F(GEL_B,44); btxt='S\u2019abonner à la newsletter'
        bw=tw(ld,btxt,fb)+120
        pulse=1+0.025*math.sin(t*4)
        bwp=int(bw*pulse)
        bx=W/2-bwp/2; by=1300
        ld.rounded_rectangle([bx,by,bx+bwp,by+110],55,fill=CORAIL+(int(255*btn_a),),outline=BLANC+(int(255*btn_a),),width=5)
        ld.text((W/2,by+55),btxt,font=fb,fill=(255,255,255,int(255*btn_a)),anchor='mm')
        ld.text((W/2,1452),'Gratuit · Sans spam · Désinscription en 1 clic',font=F(GEL_I,32),fill=CACAO+(int(255*btn_a),),anchor='mm')
    img.paste(lay,(0,0),lay)
    spr=cactus_sprite(280); bob=math.sin(t*3)*10
    paste_cactus(img,spr,W-140-int(280*CACTUS.width/CACTUS.height),H-460+bob)
    d=ImageDraw.Draw(img,'RGBA')
    pastille(img,t-1.0)
    footer(img); watermark(img); border(img)
    return img

SHOTS=[shot1,shot2,shot3,shot4,shot5,shot6,shot7]
TOTAL=sum(DUR)  # 25.8
TR=0.45  # fondu signature vers crème

def render_frame(t):
    # localise le plan
    acc=0
    for i,du in enumerate(DUR):
        if t < acc+du or i==len(DUR)-1:
            shot=SHOTS[i]; local=t-acc; break
        acc+=du
    # fondu crème en fin de plan (sauf dernier)
    if local > du-TR and i<len(DUR)-1:
        f=(local-(du-TR))/TR
        a=render_into_creme(shot, local, f)
        return a
    return shot(local)

def render_into_creme(shot, local, f):
    fr=shot(local)
    c=Image.new('RGB',(W,H),CREME)
    return Image.blend(fr,c,ease_io(f*2)) if f<0.5 else Image.blend(c,shot2next_helper(f),0)

def shot2next_helper(f):
    # 2e moitié : crème -> début du plan suivant
    # plan suivant démarré à t = fin - TR/2
    return NEXT_FRAME_CACHE

# NB : pour la 2e moitié du fondu on affiche le plan suivant démarré à local=-TR/2 :
# géré dans la boucle principale (cache NEXT_FRAME_CACHE).

NEXT_FRAME_CACHE=None
def frame_at(t):
    """Point d'entrée avec fondu croisé vers crème géré proprement."""
    global NEXT_FRAME_CACHE
    acc=0
    for i,du in enumerate(DUR):
        if t < acc+du:
            local=t-acc
            if local > du-TR and i < len(DUR)-1:
                f=(local-(du-TR))/TR
                a=SHOTS[i](local)
                nxt_t = acc+du-TR/2
                b=SHOTS[i+1]((t-nxt_t))
                c=Image.new('RGB',(W,H),CREME)
                if f<0.5: return Image.blend(a,c,ease_io(f/0.5))
                else: return Image.blend(c,b,ease_io((f-0.5)/0.5))
            return SHOTS[i](local)
        acc+=du
    return SHOTS[-1](DUR[-1])

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--mode',default='preview',choices=['preview','frames'])
    ap.add_argument('--fps',type=float,default=12)
    ap.add_argument('--scale',type=float,default=0.25)
    ap.add_argument('--outdir',default='frames')
    a=ap.parse_args()
    os.makedirs(a.outdir,exist_ok=True)
    n=int(TOTAL*a.fps)
    if a.mode=='preview':
        frames=[]
        sw,sh=int(W*a.scale),int(H*a.scale)
        for k in range(n):
            t=k/a.fps
            fr=frame_at(t).resize((sw,sh), Image.LANCZOS)
            frames.append(fr.convert('P', palette=Image.ADAPTIVE, colors=48))
        frames[0].save(a.outdir+'/apercu.gif', save_all=True, append_images=frames[1:],
                        duration=int(1000/a.fps), loop=0, optimize=True)
        print('GIF', os.path.getsize(a.outdir+'/apercu.gif'), n,'frames')
    else:
        for k in range(n):
            frame_at(k/a.fps).save(f'{a.outdir}/f{k:04d}.jpg', quality=92)
        print('frames:',n)
