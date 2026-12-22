#!/usr/bin/env python3
# FILM v2 « Le matin qui fait du bien » — refonte cinéma plein cadre.
# Plus de cartes : scène plein écran + caméra vivante + étalonnage + typographie cinétique.
import sys, os, glob, math, random, argparse
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W, H = 1080, 1920
CREME=(255,250,242); CORAIL=(232,138,106); CACAO=(107,74,53); BRUN=(28,25,23)
ORANGE=(232,160,106); BLANC=(255,255,255)
FDIR='fonts/'
GEL_BI='font-bi.ttf'; GEL_I='font-i.ttf'; GEL_B='font-b.ttf'
def F(n,s): return ImageFont.truetype(FDIR+n, s)

TOOL='assets/'
KIT='assets/'
def load(pat):
    g=glob.glob(TOOL+f'{pat}.jpg') or glob.glob(KIT+f'{pat}.jpg')
    return Image.open(g[0]).convert('RGB')
SCENES={
 'gris': load('scene1'), 'trott': load('scene2'),
 'journal': load('scene3'), 'kiosque': load('scene4'),
 'cafe': load('scene5'), 'soir': load('scene6'),
}
CACTUS=Image.open('assets/cactus-cut.png').convert('RGBA')
LOGO=Image.open('assets/logo240.png').convert('RGBA')

def clamp01(x): return 0.0 if x<0 else (1.0 if x>1 else x)
def eo(x): x=clamp01(x); return 1-(1-x)**3
def eio(x): x=clamp01(x); return x*x*(3-2*x)
def spring(x):
    x=clamp01(x)
    return 0 if x==0 else (1 if x>=1 else 1-math.exp(-6*x)*math.cos(9*x))

# ---------- caméra plein cadre ----------
_cache={'key':None,'big':None}
def cam(key, z0, z1, px, py, t):
    src=SCENES[key]; sw,sh=src.size
    k=max(W/sw,H/sh)*1.06
    ck=(key,)
    if _cache['key']!=ck:
        nw,nh=int(sw*k+0.5),int(sh*k+0.5)
        _cache['big']=src.resize((nw,nh), Image.LANCZOS)
        _cache['key']=ck
    big=_cache['big']
    z=z0+(z1-z0)*eio(t)
    cw=W/z; ch=H/z
    x0=(big.width-cw)/2 + px*eio(t)*(big.width-cw)/2
    y0=(big.height-ch)/2 + py*eio(t)*(big.height-ch)/2
    x0=max(0,min(x0,big.width-cw)); y0=max(0,min(y0,big.height-ch))
    return big.crop((int(x0),int(y0),int(x0+cw),int(y0+ch))).resize((W,H), Image.LANCZOS)

def grade(img, warm=1.0, vign=1.0):
    if warm!=1.0:
        r,g,b=img.split()
        r=r.point(lambda v: min(255,int(v*warm)))
        b=b.point(lambda v: int(v*(2-warm)))
        img=Image.merge('RGB',(r,g,b))
    img=ImageEnhance.Contrast(img).enhance(1.06)
    img=ImageEnhance.Color(img).enhance(1.05)
    if vign>0:
        vg=Image.new('L',(W,H),0); dv=ImageDraw.Draw(vg)
        dv.rectangle([0,0,W,H],fill=95); dv.ellipse([-W*0.25,-H*0.18,W*1.25,H*1.18],fill=0)
        vg=vg.filter(ImageFilter.GaussianBlur(160))
        dark=Image.new('RGB',(W,H),(20,10,5))
        img=Image.composite(dark,img,vg.point(lambda v:int(v*vign)))
    return img

def grain(img, seed):
    noise=Image.effect_noise((W,H), 18)
    return Image.blend(img, Image.merge('RGB',(noise,noise,noise)), 0.035)

def scrim(cy, strength=150):
    vg=Image.new('L',(W,H),0); dv=ImageDraw.Draw(vg)
    dv.ellipse([0,cy-260,W,cy+260],fill=strength)
    return vg.filter(ImageFilter.GaussianBlur(120))

def rays(img, t, seed=3, n=5, alpha=26):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    rnd=random.Random(seed)
    for i in range(n):
        x0=rnd.uniform(-300,W)+math.sin(t*0.35+i)*40
        wdt=rnd.uniform(90,220)
        ld.polygon([(x0,0),(x0+wdt,0),(x0+wdt+520,H),(x0+520,H)],fill=(255,238,205,alpha))
    return Image.alpha_composite(img.convert('RGBA'),lay).convert('RGB')

def dust(img, t, seed=5, n=26, warm=(255,240,210)):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    rnd=random.Random(seed)
    for i in range(n):
        bx,by=rnd.uniform(0,W),rnd.uniform(0,H)
        sp=rnd.uniform(8,26); ph=rnd.uniform(0,9)
        x=bx+math.sin(t*sp/40+ph)*30; y=(by - t*sp) % H
        a=int(70+60*math.sin(t*2+ph))
        r=rnd.uniform(1.5,3.6)
        ld.ellipse([x-r,y-r,x+r,y+r],fill=warm+(a,))
    return Image.alpha_composite(img.convert('RGBA'),lay).convert('RGB')

def rain(img, t, n=110):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    rnd=random.Random(11)
    for i in range(n):
        x=rnd.uniform(-100,W); ln=rnd.uniform(30,80); sp=rnd.uniform(700,1200)
        yy=(t*sp+rnd.uniform(0,H*2))%(H+140)-70
        ld.line([x,yy,x-16,yy+ln],fill=(205,212,222,80),width=3)
    return Image.alpha_composite(img.convert('RGBA'),lay).convert('RGB')

def watermark(img):
    ls=76
    lg=LOGO.resize((ls,ls), Image.LANCZOS)
    img.paste(lg,(44,44),lg)
    d=ImageDraw.Draw(img,'RGBA')
    f=F(GEL_B,27)
    t='unbienfou.fr'
    w=d.textbbox((0,0),t,font=f)[2]+44
    d.rounded_rectangle([W-44-w,66,W-44,118],26,fill=(20,12,8,120))
    d.text((W-44-w/2,92),t,font=f,fill=(255,250,242,235),anchor='mm')

def ktext(img, text, t0, t, cy=1330, size=96, fill=(255,250,242), scrim_s=150):
    if t<t0-0.01: return img
    # scrim qui apparaît
    vg=scrim(cy,scrim_s)
    ap=min(1.0,max(0.0,(t-t0)/0.4))
    dark=Image.new('RGB',(W,H),(12,8,4))
    img.paste(Image.composite(dark,img,vg.point(lambda v:int(v*ap))), (0,0))
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    ft=F(GEL_BI,size)
    ws=text.split(' ')
    widths=[ld.textbbox((0,0),w,font=ft)[2] for w in ws]
    sp=ld.textbbox((0,0),' ',font=ft)[2]
    total=sum(widths)+sp*(len(ws)-1)
    if total>W-160:
        size=int(size*(W-160)/total); ft=F(GEL_BI,size)
        widths=[ld.textbbox((0,0),w,font=ft)[2] for w in ws]
        sp=ld.textbbox((0,0),' ',font=ft)[2]
        total=sum(widths)+sp*(len(ws)-1)
    x=(W-total)/2
    for i,wd in enumerate(ws):
        ta=(t-(t0+0.25+i*0.24))/0.4
        if ta>0:
            a2=eo(ta); yy=cy+26*(1-a2)
            ld.text((x+4,yy+4),wd,font=ft,fill=(0,0,0,int(150*a2)),anchor='lm')
            ld.text((x,yy),wd,font=ft,fill=fill+(int(255*a2),),anchor='lm')
        x+=widths[i]+sp
    img.paste(lay,(0,0),lay)
    return img

def subtext(img, text, t0, t, cy, size=42, fill=(255,250,242)):
    if t<t0: return img
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    ft=F(GEL_I,size)
    a=eo((t-t0)/0.4)
    al=int(255*a); yy=cy+14*(1-a)
    ld.text((W/2,yy),text,font=ft,fill=fill+(al,),anchor='mm')
    img.paste(lay,(0,0),lay)

def cactus_at(img, cx, cy, h, alpha=255):
    spr=CACTUS.resize((int(h*CACTUS.width/CACTUS.height),h), Image.LANCZOS)
    c=spr
    if alpha<255: c.putalpha(spr.split()[3].point(lambda v:v*alpha//255))
    img.paste(c,(int(cx-c.width/2),int(cy-c.height)),c)

def badge(img, t0, t):
    if t<t0: return
    d=ImageDraw.Draw(img,'RGBA')
    f=F(GEL_B,27)
    btxt='✓ VÉRIFIÉ · SOURCÉ · 22 DÉC. 2026'
    w=d.textbbox((0,0),btxt,font=f)[2]+44
    a=eo((t-t0)/0.4)
    d.rounded_rectangle([W-44-w,140,W-44,192],26,fill=(20,12,8,int(170*a)))
    d.text((W-44-w/2,166),btxt,font=f,fill=(255,250,242,int(235*a)),anchor='mm')

# ================= PLANS (plein cadre) =================
DUR=[3.2,3.2,3.2,3.2,3.2,3.2,3.4,3.4]   # 26.0 s
def s1(t):  # matin gris + pluie, zoom avant lent
    img=grade(cam('gris',1.02,1.12,0,0,t/DUR[0]), warm=0.9, vign=1.1)
    img=rain(img,t)
    img=grain(img,int(t*30))
    badge(img,1.2,t)
    img=ktext(img,'Votre matin commence mal ?',0.6,t,cy=1250,size=88)
    subtext(img,'Un bien fou · le média positif',2.2,t,cy=1400)
    watermark(img); return img

def s2(t):  # cactus traverse l'écran en trottinette, pan L→R
    img=grade(cam('trott',1.06,1.0,0.8,0.0,t/DUR[1]), warm=1.06, vign=0.9)
    a=eo(t/1.4)
    cx=-320+a*(W+640)
    bob=math.sin(t*7)*12
    cactus_at(img,cx,1250+bob,460)
    if 0.1<t<1.5:
        lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
        rnd=random.Random(int(t*30))
        for i in range(16):
            yy=rnd.uniform(880,1220); ln=rnd.uniform(80,260); off=rnd.uniform(0,120)
            ld.line([cx-200-off,yy+bob,cx-200-off-ln,yy+bob],fill=(255,255,255,90),width=4)
        img.paste(lay,(0,0),lay)
    img=dust(img,t,seed=5)
    badge(img,0.9,t)
    img=ktext(img,'La bonne nouvelle arrive.',1.5,t,cy=1620,size=84)
    watermark(img); return img

def s3(t):  # push-in macro sur la Une
    img=grade(cam('journal',1.0,1.16,-0.3,0.3,t/DUR[2]), warm=1.05, vign=1.0)
    img=rays(img,t,seed=4,n=4,alpha=20)
    badge(img,0.8,t)
    img=ktext(img,'Une bonne nouvelle, vérifiée.',0.7,t,cy=1520,size=80)
    subtext(img,'pas de rumeur, pas de clickbait',1.8,t,cy=1660)
    watermark(img); return img

def s4(t):  # kiosque Gaspard, cactus remet le journal
    img=grade(cam('kiosque',1.05,1.0,-0.6,0.1,t/DUR[3]), warm=1.07, vign=0.9)
    a=eo((t-0.2)/0.8)
    bob=math.sin(t*3)*8
    cactus_at(img,300+a*120,1120+bob,520)
    img=dust(img,t,seed=8,n=18)
    badge(img,0.8,t)
    img=ktext(img,'Chaque matin à 7 h.',0.6,t,cy=1560,size=92)
    subtext(img,'deux éditions par jour · 7 h et 17 h',1.7,t,cy=1700)
    watermark(img); return img

def s5(t):  # café + vapeur
    img=grade(cam('cafe',1.0,1.1,0,-0.3,t/DUR[4]), warm=1.08, vign=0.8)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    for i in range(3):
        ph=t*1.0+i*0.75; prog=ph%1.2
        xx=430+i*54+prog*46; yy=760-prog*300
        al=int(130*(1-prog/1.2))
        pts=[(xx+math.sin(k/16*math.pi*2+i)*24*(k/16+0.3), yy-k*2.4) for k in range(16)]
        ld.line(pts,fill=(255,255,255,al),width=10)
    img.paste(lay,(0,0),lay)
    img=rays(img,t,seed=6,n=3,alpha=16)
    badge(img,0.8,t)
    img=ktext(img,'Dans votre boîte mail.',0.6,t,cy=1560,size=92)
    subtext(img,'gratuit · sans spam',1.8,t,cy=1700)
    watermark(img); return img

def s6(t):  # rue dorée, grand pan + poussière
    img=grade(cam('soir',1.02,1.1,1.0,0,t/DUR[5]), warm=1.1, vign=0.9)
    img=dust(img,t,seed=9,n=34)
    img=rays(img,t,seed=10,n=5,alpha=22)
    bob=math.sin(t*2.2)*10
    cactus_at(img,210,1080+bob,470)
    badge(img,0.8,t)
    img=ktext(img,'Et si demain était plus beau ?',0.6,t,cy=1520,size=86)
    watermark(img); return img

def s7(t):  # le cactus regarde la lumière
    img=grade(cam('gris',1.3,1.05,0,0,t/DUR[6]), warm=1.12, vign=0.7)
    img=rays(img,t,seed=12,n=6,alpha=30)
    bob=math.sin(t*1.8)*9
    cactus_at(img,W/2,1230+bob,560)
    img=dust(img,t,seed=13,n=30)
    img=ktext(img,'On vous rend le matin meilleur.',0.7,t,cy=420,size=84)
    watermark(img); return img

def s8(t):  # end card cinéma plein cadre
    img=Image.new('RGB',(W,H),CREME)
    hs=int(360*spring((t-0.2)/0.8)*(1+0.02*math.sin(t*3)))
    if hs>8:
        halo=Image.new('RGBA',(W,H),(0,0,0,0)); hd=ImageDraw.Draw(halo)
        hd.ellipse([W/2-hs,680-hs,W/2+hs,680+hs],fill=(248,196,145,60))
        halo=halo.filter(ImageFilter.GaussianBlur(80))
        img.paste(halo,(0,0),halo)
    ls=int(300*spring((t-0.2)/0.8))
    if ls>8:
        lg=LOGO.resize((ls,ls),Image.LANCZOS)
        img.paste(lg,(int(W/2-ls/2),int(700-ls/2+8*math.sin(t*2.4))),lg)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); ld=ImageDraw.Draw(lay)
    a1=eo((t-0.6)/0.5); a2=eo((t-0.9)/0.5); a3=eo((t-1.2)/0.5)
    if a1>0: ld.text((W/2,950+14*(1-a1)),'Un bien fou',font=F(GEL_BI,96),fill=CACAO+(int(255*a1),),anchor='mm')
    if a2>0: ld.text((W/2,1030+10*(1-a2)),'LE MÉDIA POSITIF',font=F(GEL_B,32),fill=ORANGE+(int(255*a2),),anchor='mm')
    if a3>0: ld.text((W/2,1120),'Une bonne nouvelle vérifiée chaque matin à 7 h.',font=F(GEL_I,36),fill=BRUN+(int(255*a3),),anchor='mm')
    ab=eo((t-1.5)/0.5)
    if ab>0:
        fb=F(GEL_B,46); btxt='S\u2019abonner à la newsletter'
        bw=ld.textbbox((0,0),btxt,font=fb)[2]+130
        pulse=1+0.03*math.sin(t*4)
        bw2=int(bw*pulse)
        ld.rounded_rectangle([W/2-bw2/2,1270,W/2+bw2/2,1382],56,fill=CORAIL+(int(255*ab),),outline=BLANC+(int(255*ab),),width=5)
        ld.text((W/2,1326),btxt,font=fb,fill=(255,255,255,int(255*ab)),anchor='mm')
        ld.text((W/2,1440),'Gratuit · Sans spam · Désinscription en 1 clic',font=F(GEL_I,33),fill=CACAO+(int(255*ab),),anchor='mm')
    img.paste(lay,(0,0),lay)
    bob=math.sin(t*3)*10
    cactus_at(img,W-230,1700+bob,340)
    d2=ImageDraw.Draw(img,'RGBA')
    if t>2.2:
        a=eo((t-2.2)/0.4); f=F(GEL_B,40); pt='unbienfou.fr  →'
        pw=d2.textbbox((0,0),pt,font=f)[2]+88
        d2.rounded_rectangle([70,1740,70+pw,1826],43,fill=CORAIL+(int(255*a),),outline=BLANC+(int(255*a),),width=4)
        d2.text((70+pw/2,1783),pt,font=f,fill=(255,255,255,int(255*a)),anchor='mm')
    watermark(img); return img

SHOTS=[s1,s2,s3,s4,s5,s6,s7,s8]
TOTAL=sum(DUR)  # 26.0
TR=0.5

def frame_at(t):
    acc=0
    for i,du in enumerate(DUR):
        if t<acc+du:
            local=t-acc
            if local>du-TR and i<len(DUR)-1:
                f=(local-(du-TR))/TR
                a=SHOTS[i](local); b=SHOTS[i+1](t-(acc+du-TR/2))
                c=Image.new('RGB',(W,H),CREME)
                if f<0.5: return Image.blend(a,c,eio(f/0.5))
                return Image.blend(c,b,eio((f-0.5)/0.5))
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
        frames=[]; sw,sh=int(W*a.scale),int(H*a.scale)
        for k in range(n):
            fr=frame_at(k/a.fps).resize((sw,sh), Image.LANCZOS)
            frames.append(fr.convert('P',palette=Image.ADAPTIVE,colors=40))
        frames[0].save(a.outdir+'/apercu.gif',save_all=True,append_images=frames[1:],duration=int(1000/a.fps),loop=0,optimize=True)
        print('GIF',os.path.getsize(a.outdir+'/apercu.gif'),n,'frames')
    else:
        for k in range(n):
            frame_at(k/a.fps).save(f'{a.outdir}/f{k:04d}.jpg',quality=92)
        print('frames:',n)
