#!/usr/bin/env python3
"""Is it the same light on the same point of the house? It follows each point with the exact depth and compares its light later on.

  python3 control_luz.py NAME video.mp4|FOLDER FIRST_FRAME COUNT [passes folder]

"lento": light of the wall, 2 seconds apart. "sombra fina": shadow of one stone, 1 second apart. "peor": the worst moment.
Run it on the 3D render too: that number is the floor, because shine really changes with the view. The finish passes when it is
within about 10% of the render in "lento" and 25% in "sombra fina". Natural logarithm: 0.10 is a change of 10%. Use stretches of
about 8 seconds, several at once."""
import sys,os,subprocess,numpy as np,cv2
from concurrent.futures import ThreadPoolExecutor
cv2.setNumThreads(1); nom,vid,i0,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); P=(sys.argv[5] if len(sys.argv)>5 else 'previa/continuo/cuadros/pases/C01').rstrip('/')+'/'; c=np.load(P+'camara.npz'); POS,ROT,F=c['pos'],c['R'],np.ravel(c['f']).astype(float); W=1280; w,h=320,180; s=4; PASO=4
T=list(range(0,n,PASO)); raw=None
if os.path.isdir(vid): V=[cv2.resize(cv2.imread(f'{vid}/{i0+t:04d}.png'),(w,h),interpolation=3) for t in T]
else:
    v=cv2.VideoCapture(vid); V=[]
    for t in range(n):
        ok,im=v.read()
        if ok and t%PASO==0: V.append(cv2.resize(im,(w,h),interpolation=3))
T=T[:len(V)]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
G=[(lambda d:(d['z'][2::4,2::4],d['k'][2::4,2::4]))(np.load(f'{P}{i0+t:04d}.npz')) for t in T]
def baja(i,g):
    z,k=G[i]; m=((k==0)&(z<60)).astype(np.float32); L=np.log(V[i].astype(np.float32)+6); b=lambda x:cv2.GaussianBlur(x,(0,0),g); return b(L*m[...,None])/np.maximum(b(m),1e-3)[...,None],m>0
def par(i,sal,B):
    j=i+sal//PASO
    if j>=len(T): return None
    a,b=i0+T[i],i0+T[j]; z,k=G[i]; D=np.dstack([(xx+.5-w/2)*s/F[a],-(yy+.5-h/2)*s/F[a],-np.ones_like(xx)])*z[...,None]; Y=(D@ROT[a].T+POS[a]-POS[b])@ROT[b]; zz=-Y[...,2]
    with np.errstate(all='ignore'): u=Y[...,0]/zz*F[b]/s+w/2-.5; v=-Y[...,1]/zz*F[b]/s+h/2-.5
    ok=(zz>.05)&(u>2)&(u<w-3)&(v>2)&(v<h-3)&B[i][1]; u=np.where(ok,u,0).astype(np.float32); v=np.where(ok,v,0).astype(np.float32); ok&=(abs(cv2.remap(G[j][0],u,v,0)-zz)<.03*zz+.03)&(cv2.remap(G[j][1],u,v,0)==0)
    if ok.sum()<2500: return None
    d=cv2.remap(B[j][0],u,v,1)[ok]-B[i][0][ok]; l=d.mean(1); cr=d[:,2]-d[:,0]; return np.mean(abs(l)),np.mean(abs(cr))
o=[]
for sal,g in ((48,5),(24,1.2)):
    B=[baja(i,g) for i in range(len(T))]; r=[x for x in (par(i,sal,B) for i in range(len(T))) if x]; r=np.array(r); o+=[*r.mean(0),r[:,0].max()]
print(f'{nom:22s} lento: luz {o[0]:.3f} color {o[1]:.3f} peor {o[2]:.3f} | sombra fina: luz {o[3]:.3f} color {o[4]:.3f} peor {o[5]:.3f}')
