"""How much of a new take the finished stills already cover, by moment. Needs a few passes of the take (pases.py --fotos 72).

    python3 cobertura.py <stills folder: SHOT-000.png> <passes folder of the old shots> <passes folder of the new take>

Prints: second, % of the picture that some still shows with enough detail, and the best still. Under 80% = make a new still there.
"""
import numpy as np,cv2,glob,os,json,sys
from concurrent.futures import ThreadPoolExecutor
W,H=320,180; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); cv2.setNumThreads(1)
def dirs(f): return np.dstack([(xx+.5-W/2)/f,-(yy+.5-H/2)/f,-np.ones_like(xx)])
def pase(d,k):
    q=np.load(f'{d}/{k:04d}.npz'); z=q['z'];s=z.shape[1]//W; return z[s//2::s,s//2::s],q['k'][s//2::s,s//2::s]
def cam(d,k):
    c=np.load(d+'/camara.npz'); f=float(np.ravel(c['f'])[min(k,np.size(c['f'])-1)])*W/float(c['tam'][0]); return c['pos'][k],c['R'][k],f
R=[]
for p in sorted(glob.glob(sys.argv[1]+'/*.png')):
    t,k=os.path.basename(p)[:-4].split('-'); k=int(k); d=sys.argv[2]+'/'+t
    if os.path.exists(f'{d}/{k:04d}.npz'): R.append((t,k,*cam(d,k),*pase(d,k)))
print(len(R),'fotos terminadas'); N=sys.argv[3]; kk=sorted(int(os.path.basename(f)[:4]) for f in glob.glob(N+'/[0-9]*.npz'))
def una(t):
    pos,rot,f=cam(N,t); z,kd=pase(N,t); P=pos+(dirs(f)*z[...,None])@rot.T; best=np.zeros((H,W)); quien={}
    for (s,k,pk,rk,fk,zk,ck) in R:
        q=(P-pk)@rk; d=-q[...,2]; ok=d>.03; d=np.where(ok,d,1); u=(fk*q[...,0]/d+W/2-.5).astype(np.float32); v=(-fk*q[...,1]/d+H/2-.5).astype(np.float32)
        a=cv2.remap(zk,u,v,0,borderValue=0); c=cv2.remap(ck,u,v,0,borderValue=255)
        ig=(np.abs(d/np.maximum(a,1e-3)-1)<.05)|((z>60)&(a>40)); m=ok&(a>0)&ig&((c==kd)|(~np.isin(kd,(1,2,7))&~np.isin(c,(1,2,7,255))))
        det=np.clip((fk/d)/(f/z),0,1)          # cuanto detalle trae esa foto respecto del que hace falta
        w=m*np.where(z>60,1,det); quien[f'{s}-{k}']=w.mean(); best=np.maximum(best,w)
    return t,(best>.45).mean(),best,max(quien,key=quien.get)
with ThreadPoolExecutor(8) as e: out=list(e.map(una,kk))
for t,c,b,q in out: print(f'{t/24:5.1f}s {100*c:3.0f}%  {q}')
