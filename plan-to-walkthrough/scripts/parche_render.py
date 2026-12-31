#!/usr/bin/env python3
"""A small change in the model, carried onto photos that are already finished and approved: only what differs between the old and the new render of the SAME camera
is taken from the new render, with the light of the photo around it. No AI, 0 credits, nothing else in the picture moves.

    python3 parche_render.py --antes finales-2 --despues finales-3 --fotos fotos-2 --out fotos-3 suite living-esquina [--zona x0,y0,x1,y1]

Good for thin or plain things (a rail, a door that opens the other way, a fixture in the plan from above). A changed piece that fills the picture goes through Flow again.
It prints the zones it changed: a zone where nothing was meant to change means the two renders differ for another reason; keep the old photo then.
"""
import argparse,os,cv2,numpy as np
ap=argparse.ArgumentParser(); ap.add_argument('--antes',required=True); ap.add_argument('--despues',required=True); ap.add_argument('--fotos',required=True); ap.add_argument('--out',required=True); ap.add_argument('--zona',default='',help='force this box, in pixels of the photo'); ap.add_argument('--umbral',type=float,default=26); ap.add_argument('n',nargs='+'); A=ap.parse_args(); os.makedirs(A.out,exist_ok=True)
for n in A.n:
    f=cv2.imread(f'{A.fotos}/{n}.png').astype(np.float32); H,W=f.shape[:2]; a,b=[cv2.resize(cv2.imread(f'{d}/{n}.png'),(W,H),interpolation=cv2.INTER_CUBIC).astype(np.float32) for d in(A.antes,A.despues)]
    d=np.abs(cv2.GaussianBlur(a,(0,0),1.2)-cv2.GaussianBlur(b,(0,0),1.2)).max(2); m=cv2.morphologyEx((d>A.umbral).astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3)))
    k,l,s,_=cv2.connectedComponentsWithStats(cv2.dilate(m,np.ones((15,15)))); q=np.zeros_like(m)
    for i in range(1,k):
        if s[i,4]>1200: q[l==i]=1; print(n,'zone',s[i,:4].tolist(),flush=True)
    if A.zona: x0,y0,x1,y1=map(int,A.zona.split(',')); q[y0:y1,x0:x1]=1
    q=cv2.dilate(q,np.ones((5,5))); fuera=(1-cv2.dilate(q,np.ones((9,9)))).astype(np.float32)*(b.max(2)>60); g=[cv2.GaussianBlur(x*fuera[...,None],(0,0),W*.012) for x in(f,b)]
    p=cv2.GaussianBlur(q.astype(np.float32),(0,0),2.2)[...,None]; cv2.imwrite(f'{A.out}/{n}.png',(f*(1-p)+np.clip(b*np.clip(g[0]/np.maximum(g[1],1e-3),.5,1.8),0,255)*p).clip(0,255).astype(np.uint8))
