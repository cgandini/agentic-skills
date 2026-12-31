#!/usr/bin/env python3
"""Photographic look, as the very last pass: what a real camera does to a picture. No AI, so nothing of the house can move. 0 credits.

    python3 foto_real.py --in <frames or stills> --out <folder> [--pases <pases/C01>] [--rango A:B] [--ancho 1920] [--fuerza 1] [--hilos 4]

Order, the one of a camera: edges without stairs (film only), shutter (motion blur from the exact depth and path, about 145 degrees, in linear light), lens (glow around burnt windows, soft corners,
vignette), film (shoulder in the whites, calmer blues and greens, slightly warm lights and cool shadows), sharpening at the output size, grain on top.
Without --pases (stills) there is no shutter. The grain changes every frame and is weaker in the whites, like the real one.
"""
import argparse, glob, os
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
ap=argparse.ArgumentParser(); ap.add_argument('--in',dest='ent',required=True); ap.add_argument('--out',required=True); ap.add_argument('--pases',default=''); ap.add_argument('--rango',default='')
ap.add_argument('--ancho',type=int,default=0); ap.add_argument('--fuerza',type=float,default=1); ap.add_argument('--hilos',type=int,default=4); ap.add_argument('--obturador',type=float,default=.4); ap.add_argument('--jpg',action='store_true',help='frames as JPEG 97: a third of the disk'); ap.add_argument('--grano',type=float,default=1); a=ap.parse_args()
EXT='jpg' if a.jpg else 'png'; cv2.setNumThreads(1); os.makedirs(a.out,exist_ok=True); F=a.fuerza
if a.pases:
    c=np.load(a.pases+'/camara.npz'); POS,ROT,FOC=c['pos'].astype(float),c['R'].astype(float),np.ravel(c['f']).astype(float); fo=lambda t:float(FOC[min(t,len(FOC)-1)])
lin=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4).astype(np.float32)
srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,1e-8)**(1/2.4)-.055).astype(np.float32)


def obturar(L,t):
    """Gather along the true path of every pixel while the shutter is open, centred on the frame."""
    n=len(POS); h,w=L.shape[:2]; d=np.load(f'{a.pases}/{t:04d}.npz'); z=cv2.resize(np.minimum(d['z'],1e4).astype(np.float32),(w,h),interpolation=cv2.INTER_NEAREST); e=w/float(c['tam'][0])
    y,x=np.mgrid[0:h,0:w].astype(np.float32); f=fo(t)*e; P=np.stack([(x-w/2+.5)/f*z,-(y-h/2+.5)/f*z,-z],-1)@ROT[t].T+POS[t]
    V=[]
    for s in(max(0,t-1),min(n-1,t+1)):
        q=(P-POS[s])@ROT[s]; f2=fo(s)*e; k=np.maximum(-q[...,2],.05); V.append((q[...,0]/k*f2+w/2-.5,-q[...,1]/k*f2+h/2-.5))
    vx,vy=(V[1][0]-V[0][0])/2*a.obturador,(V[1][1]-V[0][1])/2*a.obturador; m=np.hypot(vx,vy); g=np.minimum(1,.035*w/np.maximum(m,1e-3)); vx,vy=cv2.blur((vx*g).astype(np.float32),(5,5)),cv2.blur((vy*g).astype(np.float32),(5,5))
    if np.percentile(m,98)<.6: return L
    N=int(np.clip(np.percentile(m,98)*w/1280*.7,7,21))|1; S=np.zeros_like(L)
    for i in range(N):
        u=i/(N-1)-.5; S+=cv2.remap(L,x+vx*u,y+vy*u,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return S/N


def bordes(I):
    """Stairs on thin straight edges, left by carrying stills pixel by pixel: smooth ALONG the edge, never across it."""
    g=cv2.GaussianBlur(cv2.cvtColor(np.clip(I,0,1),cv2.COLOR_BGR2GRAY),(0,0),1.0); gx,gy=cv2.Sobel(g,cv2.CV_32F,1,0)/8,cv2.Sobel(g,cv2.CV_32F,0,1)/8
    A,B,C=(cv2.GaussianBlur(v,(0,0),2.6) for v in(gx*gx,gy*gy,gx*gy)); d=np.sqrt((A-B)**2+4*C*C); an=.5*np.arctan2(2*C,A-B)+np.pi/2; co=d/(A+B+1e-7); w=np.clip((co-.80)/.14,0,1)*np.clip((np.sqrt(A+B)-.012)/.02,0,1)
    if w.max()<=0: return I
    y,x=np.mgrid[0:I.shape[0],0:I.shape[1]].astype(np.float32); ux,uy=np.cos(an).astype(np.float32),np.sin(an).astype(np.float32); S=np.zeros_like(I); T=0
    for k in range(-6,7):
        p=float(np.exp(-k*k/18)); S+=p*cv2.remap(I,x+ux*k,y+uy*k,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); T+=p
    w=cv2.GaussianBlur(w.astype(np.float32),(0,0),.8)[...,None]; return I*(1-w)+S/T*w


def hacer(f):
    n=os.path.splitext(os.path.basename(f))[0]; I=cv2.imread(f).astype(np.float32)/255; L=lin(bordes(I) if a.pases else I)
    if a.pases: L=obturar(L,int(n))
    h,w=L.shape[:2]
    if a.ancho and a.ancho!=w: L=np.clip(cv2.resize(L,(a.ancho,round(h*a.ancho/w)),interpolation=cv2.INTER_CUBIC if a.ancho>w else cv2.INTER_AREA),0,None); h,w=L.shape[:2]
    L=L*(1+.09*F)                                                          # a photographer exposes a room bright; the shoulder below keeps the whites
    Y=L @ np.float32([.0722,.7152,.2126]); br=L*np.clip((Y-.62)/.38,0,1)[...,None]; ch=cv2.resize(br,(w//4,h//4),interpolation=cv2.INTER_AREA); H=0
    for s,p in((w*.003,.10),(w*.012,.07),(w*.045,.05)): H=H+p*cv2.GaussianBlur(ch,(0,0),s/4)
    L=L+F*cv2.resize(H,(w,h),interpolation=cv2.INTER_LINEAR)*np.float32([.90,.98,1.08])                       # glow of the glass and the sun, a little warm
    y,x=np.mgrid[0:h,0:w].astype(np.float32); r=((x/w-.5)**2+((y/h-.5)*h/w)**2)/(.25+.25*(h/w)**2); L=L*(1-F*.10*r**1.5)[...,None]
    s=srgb(L); lu=s @ np.float32([.114,.587,.299]); t=lu; t2=t+F*(.028*np.sin((t-.5)*np.pi*2)*-1*(-1)*np.clip(1-t,0,1)*np.where(t<.5,1.0,.5))   # deeper darks, soft whites
    t2=np.where(t2>.80,.80+(1-np.exp(-(t2-.80)/.17))*.17,t2); s=s*(t2/np.maximum(lu,1e-3))[...,None]
    lu=(s @ np.float32([.114,.587,.299]))[...,None]; b,g,ro=s[...,0:1],s[...,1:2],s[...,2:3]; azul=np.clip((b-ro)*3,0,1); verde=np.clip((g-np.maximum(b,ro))*5,0,1); s=lu+(s-lu)*(1-F*(.05+.22*azul+.24*verde))
    s=s+F*(np.float32([.012,.004,-.006])*(1-lu)**2*np.clip(lu*6,0,1)+np.float32([-.012,-.001,.007])*lu**2)
    s=s+F*.10*(s-cv2.GaussianBlur(s,(0,0),w*.012))+F*.45*(s-cv2.GaussianBlur(s,(0,0),w/1600))
    R=np.random.default_rng(abs(hash(n))%2**32 if not n.isdigit() else int(n)); q=max(1,w/1920); gh,gw=int(h/q)+1,int(w/q)+1; G=cv2.GaussianBlur(R.standard_normal((gh,gw)).astype(np.float32),(0,0),.65); C=cv2.GaussianBlur(R.standard_normal((gh,gw,3)).astype(np.float32),(0,0),1.0)
    G=G[...,None]/G.std()+.35*C/C.std(); G=cv2.resize(G,(w,h),interpolation=cv2.INTER_CUBIC); s=s+a.grano*F*.0125*G*(1.15-.85*np.clip(lu,0,1))
    cv2.imwrite(f'{a.out}/{n}.{EXT}',(np.clip(s,0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,97] if a.jpg else [cv2.IMWRITE_PNG_COMPRESSION,2])


L=sorted(glob.glob(a.ent+'/*.png')) if os.path.isdir(a.ent) else a.ent.split(',')
if a.rango: i,j=map(int,a.rango.split(':')); L=[f for f in L if i<=int(os.path.basename(f)[:4])<j]
L=[f for f in L if not os.path.exists(f'{a.out}/{os.path.splitext(os.path.basename(f))[0]}.{EXT}')]
with ThreadPoolExecutor(a.hilos) as ex: list(ex.map(hacer,L))
print('listo',len(L))
