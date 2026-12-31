"""Ready pieces for modelo.py: furniture, bathroom fixtures and plants with the shape of a real thing instead of a block.

In planta.json, one more key on a piece:   {"id": "sofa", "tipo": "sofa", "pieza": "sofa", "centro": ..., "frente": ..., "medidas": ...}
    "pieza"   name in biblioteca/catalogo.json, which also has the usual size and the options of each one (see biblioteca/catalogo.jpg)
    "op"      its options, and always "materiales": {"tela": "lino oliva"} to swap a material of the piece for another one
The place, the size and every check of modelo.py stay the same: the piece only replaces the drawing of the block.
Most are drawn here to any size. The ones in biblioteca/modelos are bought shapes: they keep their proportions (see biblioteca/LICENSES.md; the public repository does not ship them: scripts/fetch_library.py gets the free ones).
Colours and textures: biblioteca/materiales.json, and a project redefines any of them by its name in "materiales".

Local axes: x = width, y = towards the front, z = up, floor of the piece at 0. Metres.
"""
import json,math,os,random
import bmesh,bpy
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import modelo as m
BIB=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'biblioteca'); _C={}; CAT=json.load(open(BIB+'/catalogo.json'))
_mat,_cambia=None,{}
def MAT(n): return _mat(_cambia.get(n,n))

class Pieza:
    def __init__(s): s.V=[];s.F=[];s.I=[];s.S=[];s.mats=[]
    def malla(s,V,F,mat,suave=True):
        b=len(s.V); s.V+=[tuple(v) for v in V]; s.F+=[tuple(b+i for i in f) for f in F]
        if mat not in s.mats: s.mats.append(mat)
        s.I+=[s.mats.index(mat)]*len(F); s.S+=[suave]*len(F)
    def caja(s,x0,x1,y0,y1,z0,z1,mat,r=.003):                                   # box with a small round edge
        s.super(x0,x1,y0,y1,z0,z1,mat,None,r)
    def super(s,x0,x1,y0,y1,z0,z1,mat,e=5,r=0,almohada=0,n=None):
        '''e: roundness of a cushion (4 soft, 9 crisp). e None: box with edge radius r. almohada: thin rim like a pillow.'''
        h=[(x1-x0)/2,(y1-y0)/2,(z1-z0)/2]; c=[(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]
        if e is None: r=min(r,*(q*.98 for q in h)); T=[-1,-.5,.5,1]; n=3
        else: n=n or 14; T=[math.sin(math.pi/2*(2*i/n-1)*.98)/math.sin(math.pi/2*.98) for i in range(n+1)]
        d={};V=[];F=[]
        def pt(p):
            k=tuple(round(q,5) for q in p)
            if k in d: return d[k]
            if e is None:
                q=[]; cen=[max(-1,min(1,p[i]*2)) if abs(p[i])<1 else (1 if p[i]>0 else -1) for i in range(3)]
                dentro=[cen[i]*(h[i]-r) for i in range(3)]; dirc=[(1 if p[i]>0 else -1) if abs(p[i])==1 else 0 for i in range(3)]
                l=math.sqrt(sum(a*a for a in dirc)); q=[dentro[i]+dirc[i]*r/l for i in range(3)]
            else:
                l=sum(abs(a)**e for a in p)**(1/e); q=[p[i]/l*h[i] for i in range(3)]
                if almohada:
                    a,b=abs(p[0]/l),abs(p[1]/l); q[2]*=max(.10,((1-a**3.2)*(1-b**3.2))**.42); pin=1-.06*(1-max(0,(a*b))**.5)*max(a,b)**4; q[0]*=pin; q[1]*=pin
            d[k]=len(V); V.append([q[i]+c[i] for i in range(3)]); return d[k]
        for ax in range(3):
            for sg in(-1,1):
                for i in range(n):
                    for j in range(n):
                        f=[]
                        for a,b in((T[i],T[j]),(T[i+1],T[j]),(T[i+1],T[j+1]),(T[i],T[j+1])):
                            p=[0,0,0]; p[ax]=sg; p[(ax+1)%3]=a; p[(ax+2)%3]=b; f.append(pt(p))
                        F.append(f if sg>0 else f[::-1])
        s.malla(V,F,mat,e is not None)
    def almohadon(s,c,ancho,alto,grueso,mat,inclina=0,giro=0):                  # pillow standing: leans back 'inclina' degrees
        t=Pieza(); t.super(-ancho/2,ancho/2,-alto/2,alto/2,-grueso/2,grueso/2,mat,7,0,1,18); a=math.radians(90+inclina); g=math.radians(giro); V=[]
        for x,y,z in t.V:
            y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a); x,y=x*math.cos(g)-y*math.sin(g),x*math.sin(g)+y*math.cos(g); V.append((x+c[0],y+c[1],z+c[2]))
        s.malla(V,t.F,mat)
    def cojin(s,c,ancho,alto,grueso,mat,inclina=14,giro=0,semilla=0):             # square linen cushion: pinched corners, soft folds. c = middle of its lower edge
        n=20; a,g=math.radians(inclina),math.radians(giro); f1,f2=semilla*1.7+.3,semilla*2.3+1.1; V=[];d={};F=[]
        def pt(i,j,l):
            if i in(0,n) or j in(0,n): l=0
            if (i,j,l) in d: return d[i,j,l]
            u,v=2*i/n-1,2*j/n-1; e=1+.052*(abs(u)*abs(v))**2.2; x=u*ancho/2*e*(1+.012*(1-v*v)); z=(v*e*(1+.012*(1-u*u))+1.05)*alto/2
            p=(max(0,math.cos(u*math.pi/2))**.72)*(max(0,math.cos(v*math.pi/2))**.72); y=0 if l==0 else l*(grueso/2*p+.007*(1-max(abs(u),abs(v))**3))+.006*math.sin(u*4.2+f1)*math.cos(v*3.1+f2)*(1-.4*v)*(1 if l>0 else .35)
            y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a); x,y=x*math.cos(g)-y*math.sin(g),x*math.sin(g)+y*math.cos(g)
            d[i,j,l]=len(V); V.append((x+c[0],y+c[1],z+c[2])); return d[i,j,l]
        for l in(1,-1):
            for i in range(n):
                for j in range(n):
                    q=[pt(i,j,l),pt(i+1,j,l),pt(i+1,j+1,l),pt(i,j+1,l)]; q=q[::-1] if l>0 else q; F.append(tuple(dict.fromkeys(q)))
        s.malla(V,F,mat)
    def vara(s,p,q,r0,r1,mat,k=14):                                             # tapered round bar
        p,q=Vector(p),Vector(q); d=(q-p).normalized(); a=d.orthogonal().normalized(); b=d.cross(a); V=[]
        for c,r in((p,r0),(q,r1)): V+=[c+a*r*math.cos(2*math.pi*i/k)+b*r*math.sin(2*math.pi*i/k) for i in range(k)]
        s.malla(V,[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)],mat); s.malla(V,[tuple(range(k))[::-1],tuple(range(k,2*k))],mat,False)
    def torno(s,perfil,mat,k=48,cx=0,cy=0):                                     # turned shape: [(radius, z)...]
        V=[(cx+r*math.cos(2*math.pi*i/k),cy+r*math.sin(2*math.pi*i/k),z) for r,z in perfil for i in range(k)]
        s.malla(V,[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(perfil)-1) for i in range(k)],mat)
    def respaldo(s,rx,ry,z0,z1,esp,mat,abre=205,baja=.45):                      # one curved upholstered shell around the back, lower at the arms
        na,nt=36,14; V=[]
        for i in range(na+1):
            u=2*i/na-1; g=math.radians(-90+u*abre/2); alto=z0+(z1-z0)*(1-baja*abs(u)**2.6); fin=max(.25,(1-abs(u)**14)**.5) if abs(u)<1 else .25
            for j in range(nt):
                t=2*math.pi*j/nt; co,si=math.cos(t),math.sin(t); co=math.copysign(abs(co)**.8,co); si=math.copysign(abs(si)**.35,si)
                zz=(z0+alto)/2+(alto-z0)/2*si; rr=esp/2*co*fin+.035*(zz-z0)/(z1-z0)
                V.append(((rx+rr)*math.cos(g),(ry+rr)*math.sin(g),zz))
        F=[(i*nt+j,(i+1)*nt+j,(i+1)*nt+(j+1)%nt,i*nt+(j+1)%nt) for i in range(na) for j in range(nt)]
        F+=[tuple(range(nt)),tuple(na*nt+j for j in range(nt))[::-1]]; s.malla(V,F,mat)
    def poner(s,nombre,M,**k):
        mats=[MAT(q) for q in s.mats]
        return m.objeto(nombre,s.V,s.F,mats,s.I,k.pop('col','Muebles'),M,s.S,clase='mueble',mueble=nombre.replace('Mueble ',''),**k)

def asiento(p,w,d,zs,zb,tela,pata,aro=False):                                   # chair and stool: one family, shell on slim splayed legs
    p.super(-w/2+.02,w/2-.02,-d/2+.03,d/2,zs-.085,zs,tela,5)
    p.respaldo(w/2-.03,d/2-.02,zs-.10,zb,.045,tela)
    p.caja(-w/2+.08,w/2-.08,-d/2+.09,d/2-.07,zs-.10,zs-.075,'negro')
    q=[]
    for x in(-1,1):
        for y in(-1,1):
            a=(x*(w/2-.10),y*(d/2-.10),zs-.085); b=(x*(w/2-.01),y*(d/2-.015),0); p.vara(b,a,.009,.015,pata); t=.24/(zs-.085); q.append((x,y,[b[i]+(a[i]-b[i])*t for i in range(3)]))
    if aro:
        k={(x,y):c for x,y,c in q}
        for a,b in(((-1,-1),(1,-1)),((1,-1),(1,1)),((1,1),(-1,1)),((-1,1),(-1,-1))): p.vara(k[a],k[b],.007,.007,'negro')

def sofa(p,w,d,n,tela,cojines=()):
    x,y=w/2,d/2
    p.super(-x,x,-y,y-.02,.13,.29,tela,14); a=.15
    for s in(-1,1): p.super(*sorted((s*x,s*(x-a))),-y,y-.01,.14,.60,tela,9)
    p.super(-x+.02,x-.02,-y,-y+.17,.20,.70,tela,10)
    k=(w-2*a)/n
    for i in range(n):
        l=-x+a+i*k; p.super(l+.004,l+k-.004,-y+.15,y+.01,.27,.45,tela,7); p.almohadon((l+k/2,-y+.315,.645),k-.012,.44,.20,tela,11)
    for i,(cx,mt,g) in enumerate(cojines): p.cojin((cx,-y+.55,.435),.46,.43,.15,mt,19,g,i+n)
    for sx in(-1,1):
        for sy in(-1,1): p.vara((sx*(x-.09),sy*(y-.09),0),(sx*(x-.12),sy*(y-.12),.15),.010,.016,'negro')

def cama(p,w,d,dos):
    x,y=w/2,d/2
    p.caja(-x-.02,x+.02,-y,-y+.05,.12,1.02,'roble',.006); p.caja(-x,x,-y+.05,y,.13,.27,'roble',.008); p.caja(-x+.12,x-.12,-y+.2,y-.15,0,.13,'negro')

TELAS=['camisa blanca','camisa arena','camisa azul','camisa gris','camisa negra','lino crudo','lino oliva','sabana']; Q=random.Random(11)
def prenda(p,x,z,largo,ancho,mt):                                            # one garment on its hanger, seen from the side of the rail
    ny,nz=10,12; e=.017+Q.random()*.010; f0=Q.random()*6; V=[]
    for s in(-1,1):
        for j in range(nz+1):
            t=j/nz; h=ancho/2*(.90+.16*t) 
            for i in range(ny+1):
                y=2*i/ny-1; hombro=.07*abs(y)**1.3*(1-t); V.append((x+s*e*(1-.55*y**4)*(.8+.5*t)+.010*t*math.sin(y*7+f0),y*h,z-.03-hombro-t*largo+.008*math.sin(y*5+f0)*t))
    k=ny+1; F=[]; o=(nz+1)*k
    for b in(0,o): F+=[(b+j*k+i,b+j*k+i+1,b+(j+1)*k+i+1,b+(j+1)*k+i) for j in range(nz) for i in range(ny)]
    F+=[(j*k+c,(j+1)*k+c,o+(j+1)*k+c,o+j*k+c) for j in range(nz) for c in(0,ny)]+[(j*k+i,j*k+i+1,o+j*k+i+1,o+j*k+i) for j in(0,nz) for i in range(ny)]
    p.malla(V,F,mt); p.vara((x,0,z-.03),(x,0,z+.018),.002,.002,'acero',6)
def pila(p,x,y,z,a,f,n):
    for i in range(n): h=.032+Q.random()*.014; p.super(x-a/2+Q.uniform(-.006,.006),x+a/2+Q.uniform(-.006,.006),y-f/2,y+f/2+Q.uniform(-.012,.004),z,z+h,Q.choice(TELAS),7,0,0,10); z+=h-.002
def zapatos(p,x,y,z,mt):
    for s in(-.055,.055): p.super(x+s-.042,x+s+.042,y-.12,y+.13,z,z+.022,'negro',5,0,0,8); p.super(x+s-.040,x+s+.040,y-.12,y+.125,z+.016,z+.062,mt,3.2,0,0,10); p.super(x+s-.036,x+s+.036,y-.12,y-.02,z+.03,z+.095,mt,4,0,0,10)
def cartera(p,x,y,z,mt):
    p.super(x-.15,x+.15,y-.06,y+.06,z,z+.20,mt,8); K=[(x+.075*math.cos(a),y,z+.185+.10*math.sin(a)) for a in[math.pi*i/14 for i in range(15)]]; [p.vara(a,b,.005,.005,mt,8) for a,b in zip(K,K[1:])]
def canasto(p,x,y,z): p.super(x-.17,x+.17,y-.13,y+.12,z,z+.22,'fibra',9)
def caja_tela(p,x,y,z):                                                      # storage box in cloth, with its lid
    p.super(x-.19,x+.19,y-.15,y+.13,z,z+.17,'lino greige',14); p.super(x-.195,x+.195,y-.155,y+.135,z+.165,z+.20,'lino greige',14); p.caja(x-.03,x+.03,y+.131,y+.137,z+.08,z+.10,'cuero',.001)
def abierto(p,w,d,h,mods,telas=None,cajas=None):
    '''mods: names, or (name, width) in metres; the widths are stretched to fill w. telas: fabrics to choose from. cajas: "tela" for cloth boxes.'''
    telas=telas or TELAS; guarda=caja_tela if cajas=='tela' else canasto
    mods=[(m,1) if isinstance(m,str) else tuple(m) for m in mods]; k=w/sum(m[1] for m in mods); X=[-w/2]
    for m in mods: X.append(X[-1]+m[1]*k)
    mods=[m[0] for m in mods]; n=len(mods); e=.018; p.caja(-w/2,w/2,-d/2,-d/2+.012,0,h,'roble'); p.caja(-w/2,w/2,-d/2,d/2-.03,0,.06,'negro'); p.caja(-w/2,w/2,-d/2,d/2,h-e,h,'roble')
    for i in range(n+1): x=min(max(X[i]-e/2,-w/2),w/2-e); p.caja(x,x+e,-d/2,d/2,.0,h,'roble')
    for i,t in enumerate(mods):
        x0,x1=X[i]+e/2,X[i+1]-e/2; xm=(x0+x1)/2; est=lambda z: (p.caja(x0,x1,-d/2+.012,d/2-.012,z-e,z,'roble'),p.caja(x0+.02,x1-.02,d/2-.045,d/2-.035,z-e-.006,z-e,'luz calida',.001))
        y=.0
        if t=='cajones':                                                     # hanging clothes over four drawers with a thin black pull
            zc=.90; b=x1-x0; hc=(zc-e-.07)/4
            for c in range(4): z=.07+c*hc; p.caja(x0+.002,x1-.002,-d/2+.012,d/2-.004,z,z+hc-.005,'roble',.002); p.caja(xm-.13,xm+.13,d/2-.006,d/2+.006,z+hc-.022,z+hc-.012,'negro',.001)
            p.caja(x0,x1,-d/2+.012,d/2-.002,zc-e,zc,'roble'); est(2.02); p.vara((x0,0,1.96),(x1,0,1.96),.011,.011,'negro'); x=x0+.09; mt=Q.choice(telas); lg=.78
            while x<x1-.07:
                if Q.random()<.55: mt=Q.choice(telas); lg=Q.uniform(.66,.92)
                prenda(p,x,1.96,lg,min(.42,d-.03),mt); x+=Q.uniform(.062,.105)
            guarda(p,x0+b*.27,0,2.02); guarda(p,x0+b*.73,0,2.02); continue
        if t in('largo','corto'):
            if t=='largo': cj=2; zb=.52
            else: cj=0; zb=.08
            for c in range(cj): z=.07+c*.22; p.caja(x0+.002,x1-.002,-d/2+.012,d/2-.004,z,z+.212,'roble',.002); p.caja(x0+.002,x1-.002,d/2-.012,d/2-.006,z+.212,z+.22,'negro',.001)
            p.caja(x0,x1,-d/2+.012,d/2-.006,zb-e,zb,'roble'); est(2.02); L=[1.96] if t=='largo' else [1.96,1.02]
            if t=='corto': est(1.07)
            for zr in L:
                p.vara((x0,0,zr),(x1,0,zr),.011,.011,'negro'); x=x0+.05; mt=Q.choice(telas); lg=(1.05 if t=='largo' else .74)
                while x<x1-.05:
                    if Q.random()<.45: mt=Q.choice(telas); lg=(Q.uniform(.95,1.28) if t=='largo' else Q.uniform(.68,.80))
                    if Q.random()>.07: prenda(p,x,zr,lg,min(.42,d-.03),mt)
                    x+=Q.uniform(.045,.062)
            if t=='largo': zapatos(p,xm-.28,.03,zb,'cuero'); zapatos(p,xm+.05,.03,zb,'camisa negra')
            for x in(xm-.24,xm+.24): guarda(p,x,0,2.02)
        else:
            Z={'estantes':(.36,.68,1.00,1.32,1.64,2.02),'zapatos':(.30,.54,.78,1.02,1.36,1.70,2.02),'carteras':(.40,.78,1.16,1.54,2.02)}[t]; z0=.06; p.caja(x0,x1,-d/2+.012,d/2-.006,.042,.06,'roble')
            for j,z in enumerate((.06,)+Z):
                if j: est(z)
                b=x1-x0; 
                if z>2: guarda(p,x0+b*.27,0,z); guarda(p,x0+b*.73,0,z); continue
                if t=='carteras' and j>1: cartera(p,x0+b*(.30 if j%2 else .66),0,z,Q.choice(['cuero','cuero crudo','camisa negra','lino crudo'])); (pila(p,x0+b*.76,0,z,.26,min(.28,d-.05),3) if j%2 else None)
                elif t=='estantes' and j>0 or t=='zapatos' and j>4:
                    k=max(2,int(b/.31)); [pila(p,x0+b*(c+.5)/k,0,z,.255,min(.30,d-.05),Q.randint(3,5)) for c in range(k)]
                else: k=max(2,int(b/.25)); [zapatos(p,x0+b*(c+.5)/k,.01,z,Q.choice(['cuero','cuero crudo','camisa negra','camisa blanca','camisa gris'])) for c in range(k)]
def cesto(p,w,d,h):                                                          # woven dome: crossed rods and hoops
    r=lambda t: w/2*(.16+.84*math.sin(t*math.pi/2)**.8); z=lambda t: h*(1-t**1.7); n=56
    for g in(-1,1):
        for i in range(n):
            P=[(r(j/9)*math.cos(2*math.pi*i/n+g*.55*j/9),r(j/9)*math.sin(2*math.pi*i/n+g*.55*j/9),z(j/9)) for j in range(10)]
            for a,b in zip(P,P[1:]): p.vara(a,b,.0028,.0028,'fibra',4)
    for t in(0,.2,.4,.6,.8,1):
        P=[(r(t)*math.cos(2*math.pi*i/40),r(t)*math.sin(2*math.pi*i/40),z(t)) for i in range(41)]
        for a,b in zip(P,P[1:]): p.vara(a,b,.005,.005,'fibra',6)
    p.torno([(.06*math.sin(math.pi*i/12),.20-.06*math.cos(math.pi*i/12)) for i in range(13)],'luz calida',24)

# ------------------------------------------------------------------ bought shapes (biblioteca/modelos)
# models drawn standing on their back: +Y up, +Z front, +X to the left
class FaltaModelo(Exception):
    '''A bought model of biblioteca/modelos is not on this machine: the public repository does not ship them'''
def _hay(ruta,archivo):
    if not os.path.exists(ruta):
        raise FaltaModelo(f'biblioteca/modelos/{archivo} is not on this machine. Free CC0 pieces: python3 scripts/fetch_library.py. BlenderKit pieces: see biblioteca/LICENSES.md')
    return ruta
def parada(z,yref,dx=0,dy=.002,k=1): return Matrix.Translation((dx,dy,z-k*yref))@Matrix.Scale(k,4)@Matrix(((-1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1)))
def partes(archivo):
    '''{object name: (mesh in the model's own space, [material names])}, modifiers applied'''
    if archivo in _C: return _C[archivo]
    antes=set(bpy.data.objects)
    with bpy.data.libraries.load(_hay(f'{BIB}/modelos/{archivo}.blend',f'{archivo}.blend'),link=False) as(hay,trae): nombres=list(hay.objects); trae.objects=list(nombres)
    obs=dict(zip(nombres,trae.objects)); esc=bpy.context.scene.collection
    for o in obs.values():
        if o and not o.users_scene: esc.objects.link(o)
        for q in(o.modifiers if o else []):
            if q.type=='SUBSURF': q.levels=q.render_levels=min(q.levels or 1,1)
            if q.type in('COLLISION','CLOTH'): q.show_viewport=False
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); R={}
    for n,o in obs.items():
        if o and o.type in('MESH','CURVE'):
            me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg)
            if len(me.vertices): me.transform(o.matrix_world); R[n]=(me,[q.name.split('.')[0] if q else '' for q in me.materials])
    for o in set(bpy.data.objects)-antes: bpy.data.objects.remove(o,do_unlink=True)
    _C[archivo]=R; return R
def traer(archivo,nombre,M,mats,solo=None,mapa=None,**k):
    '''mats: {material or object name: name here}, '*' for the rest. mapa: function that bends the points (own mesh).'''
    for i,(n,(me,orig)) in enumerate(partes(archivo).items()):
        if solo and n not in solo: continue
        if mapa: me=me.copy()
        else:
            clave=(archivo,n,str(sorted(mats.items())),str(sorted(_cambia.items())))
            if clave in _C: me=_C[clave]
            else: me=_C[clave]=me.copy()
        if mapa:
            for v in me.vertices: v.co=mapa(n,v.co)
            me.update()
        me.materials.clear() if not orig else None
        for j in range(max(1,len(orig))):
            q=mats.get(n) or (mats.get(orig[j]) if orig else None) or mats['*']; q=MAT(q)
            if j<len(me.materials): me.materials[j]=q
            else: me.materials.append(q)
        ob=bpy.data.objects.new(f'{nombre} {i+1}',me); ob.matrix_world=M; ob['clase']='mueble'; ob['mueble']=nombre.replace('Mueble ','')
        for a,b in k.items(): ob[a]=b
        m.coleccion('Muebles').objects.link(ob)
def hojas(ruta,mats):
    '''Poly Haven gives the outline of the leaves in a separate "..._alpha_" picture that the glTF never names: without it leaves are black cards'''
    d=os.path.dirname(ruta)+'/textures'; A=[f for f in(os.listdir(d) if os.path.isdir(d) else []) if '_alpha' in f]
    for q in mats:
        n=q.name.split('.')[0]; f=next((f for f in sorted(A,key=len,reverse=True) if n.startswith(f.split('_alpha')[0])),None)
        if not f or not(len(mats)==1 or any(k in n for k in('leaves','twigs','branches'))): continue
        N,L=q.node_tree.nodes,q.node_tree.links; b=next(x for x in N if x.type=='BSDF_PRINCIPLED'); i=N.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f'{d}/{f}',check_existing=True); i.image.colorspace_settings.name='Non-Color'
        c=next((x for x in N if x.type=='TEX_IMAGE' and x!=i and x.inputs[0].links),None)
        if c: L.new(c.inputs[0].links[0].from_socket,i.inputs[0])
        L.new(i.outputs['Color'],b.inputs['Alpha'])
def crudo(archivo,solo=None):
    '''[(name, mesh, matrix)] of a bought model with ITS OWN materials: .blend or .gltf of biblioteca/modelos, scattered grass included'''
    clave=('crudo',archivo,tuple(solo or()))
    if clave in _C: return _C[clave]
    antes=set(bpy.data.objects); ruta=_hay(f'{BIB}/modelos/{archivo}',archivo); ya=set(bpy.data.materials)
    if archivo.endswith('.gltf'): bpy.ops.import_scene.gltf(filepath=ruta); hojas(ruta,[q for q in bpy.data.materials if q not in ya])
    else:
        with bpy.data.libraries.load(ruta,link=False) as(hay,trae): trae.objects=[n for n in hay.objects if not solo or n in solo]
    nue=[o for o in bpy.data.objects if o not in antes]; esc=bpy.context.scene.collection; mios=set()
    for o in nue:
        if solo and o.name.rsplit('.',1)[0] not in solo and o.name not in solo: continue
        mios.add(o)
        if not o.users_scene: esc.objects.link(o)
        o.hide_viewport=False; o.hide_set(False)
        for q in o.modifiers:
            if q.type=='SUBSURF': q.levels=q.render_levels=min(q.render_levels,2)
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); R=[]; mallas={}
    for i in dg.object_instances:
        dueno=i.parent.original if i.is_instance else i.object.original
        if dueno not in mios or i.object.type not in('MESH','CURVE'): continue
        k=i.object.data.name if i.is_instance else i.object.name
        if k not in mallas: mallas[k]=bpy.data.meshes.new_from_object(i.object if i.is_instance else i.object.original.evaluated_get(dg),depsgraph=dg)
        if len(mallas[k].vertices): R.append((k,mallas[k],i.matrix_world.copy()))
    for o in nue: bpy.data.objects.remove(o,do_unlink=True)
    if not R: raise SystemExit(f'ERROR    biblioteca: nothing to draw in {archivo} {solo or ""}')
    _C[clave]=R; return R
def caja_modelo(e,variante=1):
    '''parts of a "modelo" entry of catalogo.json, turned to look at +y, and their box'''
    V=e.get('variantes'); solo=V[(int(variante)-1)%len(V)] if V else e.get('solo'); G=Matrix.Rotation(math.radians(e.get('giro',0)),4,'Z')@Matrix.Rotation(math.radians(e.get('vuelco',0)),4,'X')
    R=[(n,me,G@Mw) for n,me,Mw in crudo(e['archivo'],solo)]; lo,hi=[9e9]*3,[-9e9]*3
    for n,me,Mw in R:
        c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); A=np.array(Mw); c=c.reshape(-1,3)@A[:3,:3].T+A[:3,3]; lo=np.minimum(lo,c.min(0)); hi=np.maximum(hi,c.max(0))
    return R,lo,hi
def _modelo(p,f,w,d,h,op):
    '''keeps its proportions: the height asked for decides the size ("manda": "ancho" in the entry: the width). It stands centred on its place'''
    e=CAT[f['datos']['pieza']]['modelo']; R,lo,hi=caja_modelo(e,op.get('variante',1)); k=w/(hi[0]-lo[0]) if e.get('manda')=='ancho' else h/(hi[2]-lo[2])
    T=f['M']@Matrix.Scale(k,4)@Matrix.Translation((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2])); cambia={**e.get('mats',{}),**_cambia}
    for i,(n,me,Mw) in enumerate(R):
        if cambia and any(q and q.name.split('.')[0] in cambia or '*' in cambia for q in me.materials):
            me=me.copy()
            for j,q in enumerate(me.materials):
                x=cambia.get(q.name.split('.')[0] if q else '',cambia.get('*'))
                if x: me.materials[j]=_mat(x)
        ob=bpy.data.objects.new(f"Mueble {f['id']} {i+1}",me); ob.matrix_world=T@Mw; ob['clase']='mueble'; ob['mueble']=f['id']; m.coleccion('Muebles').objects.link(ob)
SABANA,ACOLCHADO,GRANDES,CHICAS='Куб','Плоскость',('Куб.005','Куб.006'),('Куб.007','Куб.008')
def manta():
    '''the throw of one bed, dropped on the duvet of the other'''
    if 'manta' in _C: return
    P=partes('bed_slipson'); T=[BVHTree.FromPolygons([v.co for v in P[n][0].vertices],[f.vertices for f in P[n][0].polygons]) for n in(SABANA,ACOLCHADO)]; me=partes('bed_ultima_throw')['Cloth'][0]
    for v in me.vertices:
        p=v.co.copy(); p.x*=1.09; p.y-=.16; p.z+=.052; zs=[h[0].z for h in(t.ray_cast(Vector((p.x,p.y,1.5)),Vector((0,0,-1)),2) for t in T) if h[0]]
        if zs:
            z=max(zs)
            if p.z<z+.008: p.z=z+.008
            elif abs(p.x)<.82 and p.z>z+.013: p.z=z+.011
        v.co=p
    _C['manta']=1
def ropa(nombre,M,w,d,dos,acolchado='lino crudo',acento='lino oliva'):
    '''linen bedding: sheet, creased duvet, big pillows against the headboard and small olive ones in front'''
    manta(); borde=.85; k=(w/2-.02)/borde; sy=(d-.10)/2.12
    def cuerpo(n,c):
        x=c.x*k if abs(c.x)<borde else math.copysign(borde*k+(abs(c.x)-borde),c.x); return Vector((-x,-d/2+.075+(1.045-c.y)*sy,c.z-.045))
    for a,n in(('bed_slipson',SABANA),('bed_slipson',ACOLCHADO),('bed_ultima_throw','Cloth')): traer(a,f'{nombre} ropa {n}',M,{'*':'sabana' if n==SABANA else acento if n=='Cloth' else acolchado},{n},cuerpo)
    P=partes('bed_slipson'); cx=lambda n:(min(v.co.x for v in P[n][0].vertices)+max(v.co.x for v in P[n][0].vertices))/2
    L=[(GRANDES[0],.41,1.10),(GRANDES[1],-.41,1.16),(CHICAS[0],.36,1.06),(CHICAS[1],-.38,1.06)] if dos else [(GRANDES[0],0,1.10),(CHICAS[0],.05,1.06)]
    for n,x,e in L:
        c=cx(n); y1=max(v.co.y for v in P[n][0].vertices); atras=.075 if n in GRANDES else .44 if dos else .38
        traer('bed_slipson',f'{nombre} almohada {n}',M,{'*':'sabana' if n in GRANDES else acento},{n},lambda _,q,c=c,x=x,e=e,y1=y1,atras=atras:Vector((x-(q.x-c)*e,-d/2+atras+(y1-q.y)*e,(q.z-.55)*e+(.505 if dos or n in GRANDES else .625))))

# ------------------------------------------------------------------ plants, drawn leaf by leaf
def malla(n,V,F,mts,I=None,suave=True):
    me=bpy.data.meshes.new(n); me.from_pydata(V,[],F)
    for q in mts: me.materials.append(MAT(q))
    if I: me.polygons.foreach_set('material_index',I)
    if suave: me.shade_smooth()
    me.update(); return me
def tubo(V,F,P,r0,r1,k=6):                                                    # tapered tube along points
    b=len(V); n=len(P)
    for i,p in enumerate(P):
        t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized(); a=t.cross(Vector((.31,.95,.07))).normalized(); c=t.cross(a); r=r0+(r1-r0)*i/(n-1)
        V+=[tuple(p+a*math.cos(6.283*j/k)*r+c*math.sin(6.283*j/k)*r) for j in range(k)]
    F+=[(b+i*k+j,b+i*k+(j+1)%k,b+(i+1)*k+(j+1)%k,b+(i+1)*k+j) for i in range(n-1) for j in range(k)]
def helecho(s):                                                               # fern about 1.3 m wide: arching fronds with leaflets
    r=random.Random(s); V=[];F=[]
    for q in range(22):
        g=q*2.4+r.random()*.5; L=.62+.28*r.random(); up=1.25-.75*q/22+r.uniform(-.1,.1); d=Vector((math.cos(g),math.sin(g),0)); lado=Vector((-d.y,d.x,0)); P=[]; p=Vector((0,0,0)); a=up; N=26
        for i in range(N+1): P.append(p.copy()); p+=(d*math.cos(a)+Vector((0,0,math.sin(a))))*(L/N); a-=(1.5+.5*r.random())/N
        tubo(V,F,P[::5]+[P[-1]],.004,.001,4)
        for i in range(3,N):
            t=i/N; l=.135*math.sin(math.pi*min(1,t*.86+.16))**.8+.012; e=(P[i+1]-P[i]).normalized(); nor=lado.cross(e)
            for s_ in(-1,1):
                dd=(lado*s_*.93+e*.36-Vector((0,0,.16+.1*r.random()))).normalized(); w=e*.0115; b=len(V); q0=P[i]; V+=[tuple(q0-w*.6),tuple(q0+w*.6),tuple(q0+dd*l*.55+w+nor*.008),tuple(q0+dd*l),tuple(q0+dd*l*.55-w+nor*.008)]; F.append((b,b+1,b+2,b+3,b+4))
    return malla('helecho',V,F,['hoja helecho'])
def filodendro(s,n=17):                                                       # large lobed leaves on long stalks
    r=random.Random(s); V=[];F=[];I=[]
    for q in range(n):
        g=q*2.4+r.random()*.6; h=.30+.42*(1-q/n)+.1*r.random(); al=.10+.40*q/n+.08*r.random(); d=Vector((math.cos(g),math.sin(g),0)); lado=Vector((-d.y,d.x,0)); fin=d*al+Vector((0,0,h)); f0=len(F)
        tubo(V,F,[Vector((0,0,0)),d*al*.3+Vector((0,0,h*.5)),fin],.009,.005,5); I+=[1]*(len(F)-f0)
        L=.34+.12*r.random(); A=L*.50; cae=.35+.9*q/n+r.uniform(-.15,.15); nx,ny=44,5; b=len(V); f0=len(F)
        for i in range(nx+1):
            t=i/nx; ancho=A*(math.sin(math.pi*min(1,.10+t*.90))**.62)*(1-.35*t); lob=.52+.48*abs(math.cos(t*math.pi*3.6))**.6; a=cae+t*1.0; c=fin+d*(L*(t-.14)*math.cos(cae+t*.5))-Vector((0,0,1))*(L*max(0,t-.14)*math.sin(cae+t*.5))
            for j in range(-ny,ny+1):
                y=j/ny; ex=ancho*y*(1 if abs(y)<.5 else 1-(1-lob)*(abs(y)-.5)*2); V.append(tuple(c+lado*ex+d*(abs(y)**1.5*L*.12)+Vector((0,0,.10*abs(ex)-.35*ex*ex/A+.006*math.sin(t*33)*abs(y)))))
        k=2*ny+1; F+=[(b+i*k+j,b+(i+1)*k+j,b+(i+1)*k+j+1,b+i*k+j+1) for i in range(nx) for j in range(k-1)]; I+=[0]*(len(F)-f0)
    return malla('filodendro',V,F,['hoja grande','tallo'],I)
def arbusto(s,hoja='hoja arbusto'):                                           # dense low shrub, half a metre high
    r=random.Random(s); V=[];F=[]
    for _ in range(4600):
        g=r.random()*6.283; f=math.acos(r.uniform(-.22,1)); q=(.70+.30*r.random()**.5)*(1+.13*math.sin(g*3+s)*math.sin(f*4)); c=Vector((math.cos(g)*math.sin(f)*.36,math.sin(g)*math.sin(f)*.36,math.cos(f)*.46+.10))*q
        d=(c.normalized()+Vector((r.uniform(-.7,.7),r.uniform(-.7,.7),r.uniform(-.2,.8)))).normalized(); w=d.cross(Vector((r.random(),r.random(),r.random()))).normalized()*.011; l=.034+.02*r.random(); b=len(V); V+=[tuple(c),tuple(c+d*l*.5+w),tuple(c+d*l),tuple(c+d*l*.5-w)]; F.append((b,b+1,b+2,b+3))
    return malla('arbusto',V,F,[hoja])
def arbol(s,alto=6.5,suelto=False):                                           # slim tree, light bark, airy crown; suelto: small, open and uneven, seen close
    r=random.Random(s); V=[];F=[]; puntas=[]
    def rama(p,d,l,rad,niv):
        P=[p.copy()]; n=7
        for i in range(n): d=(d+Vector((r.uniform(-.13,.13),r.uniform(-.13,.13),.05 if niv else r.uniform(-.02,.06)))).normalized(); p=p+d*l/n; P.append(p.copy())
        tubo(V,F,P,rad,rad*(.42 if niv else .30),8 if niv<1 else 5)
        if niv>=2: puntas.extend((q,niv) for q in P[1:])
        if niv<3:
            for i in range(9 if niv==0 else 5):
                t=(.36+.62*(i+r.random()*.5)/9) if niv==0 else .25+.7*i/5; k=min(n-1,int(t*n)); g=i*2.4+r.random(); lat=Vector((math.cos(g),math.sin(g),0)); inc=.85 if niv==0 else .6
                rama(P[k],(d*(1-inc*.45)+lat*inc*(1.15 if suelto else 1)+Vector((0,0,.12 if suelto else .35))).normalized(),l*((.40-.16*t if niv==0 else .52) if not suelto else (.50-.34*t)*r.uniform(.60,1.10) if niv==0 else r.uniform(.42,.66)),rad*(.40-.18*t if niv==0 else .5),niv+1)
    rama(Vector((0,0,0)),Vector((r.uniform(-.05,.05),r.uniform(-.05,.05),1)).normalized(),alto*.92,.056,0); nt=len(F)
    for c,_ in puntas:
        for _ in range(9 if not suelto else r.choice((1,2,3,5))):
            o=c+Vector((r.gauss(0,.09),r.gauss(0,.09),r.gauss(0,.08))); d=Vector((r.uniform(-1,1),r.uniform(-1,1),r.uniform(-1,.3))).normalized(); w=d.cross(Vector((r.random(),r.random(),r.random()))).normalized()*.017; l=.055+.025*r.random(); b=len(V); V+=[tuple(o),tuple(o+d*l*.45+w),tuple(o+d*l),tuple(o+d*l*.45-w)]; F.append((b,b+1,b+2,b+3))
    return malla('arbol fino',V,F,['corteza','hoja arbol'],[0]*nt+[1]*(len(F)-nt))
def reposera(p,f,w,d,h,op):
    for s in(-1,1):
        p.caja(*sorted((s*.31,s*.35)),-.98,.98,.20,.27,'roble',.004)
        for y in(-.85,.80): p.caja(*sorted((s*.31,s*.35)),y,y+.05,0,.20,'roble',.004)
    for i in range(12): p.caja(-.31,.31,-.35+i*.112,-.35+i*.112+.085,.245,.262,'roble',.002)
    p.super(-.32,.32,-.32,.97,.262,.36,'lino crudo',9); b=len(p.V); p.super(-.32,.32,0,.72,0,.10,'lino crudo',9); a=math.radians(48)
    for i in range(b,len(p.V)): x,y,z=p.V[i]; p.V[i]=(x,-.32-y*math.cos(a)+z*math.sin(a),.29+y*math.sin(a)+z*math.cos(a))
    p.V=[(x*w/.70,y*d/2.0,z) for x,y,z in p.V]; p.V=[(-x,-y,z) for x,y,z in p.V] if op.get('al_reves') else p.V

# ------------------------------------------------------------------ pieces: fn(p, f, w, d, h, op)
def fila(p,x0,x1,d,z0,z1,mat,n):                                                # flat fronts without handles
    p.caja(x0,x1,-d/2,d/2-.02,z0,z1,mat); k=(x1-x0)/n
    for i in range(n): p.caja(x0+i*k+.0015,x0+(i+1)*k-.0015,d/2-.018,d/2,z0+.002,z1-.002,mat,.0015)
def _sofa(p,f,w,d,h,op):
    n=op.get('cuerpos',3 if w>=2.2 else 2); c=op.get('cojines',['lino oliva','lino crudo']); L=[(-w/2+.44,c[0],-5)]+([(w/2-.43,c[1],6)] if len(c)>1 else []) if c else []
    sofa(p,w,d,n,'lino gris claro',L)
def _silla(p,f,w,d,h,op): asiento(p,w,d,.46,h,'lino topo',op.get('patas','negro'))
def _butaca(p,f,w,d,h,op): asiento(p,w,d,.41,h,'lino arena',op.get('patas','roble'))
def _banqueta(p,f,w,d,h,op): z=op.get('asiento',.66); asiento(p,w,d,z,z+.24,'lino topo',op.get('patas','roble'),True)
def _mesa(p,f,w,d,h,op):
    p.caja(-w/2,w/2,-d/2,d/2,h-.04,h,'roble',.012); b=min(.36,d/2-.10)
    for s in(-1,1):
        x=s*(w/2-min(.42,w*.23)); p.caja(x-.05,x+.05,-b,b,h-.052,h-.04,'negro'); p.caja(x-.05,x+.05,-b,b,0,.012,'negro')
        for t in(-1,1): p.vara((x,t*(b-.03),.006),(x,-t*(b-.03),h-.046),.022,.022,'negro',4)
def _baja(p,f,w,d,h,op): e=min(.16,w/5,d/5); p.caja(-w/2,w/2,-d/2,d/2,h-.06,h,'roble',.008); p.caja(-w/2+e,w/2-e,-d/2+e,d/2-e,0,h-.06,'negro',.004)
def _redonda(p,f,w,d,h,op): p.torno([(0,h),(w/2-.004,h),(w/2,h-.004),(w/2,h-.018),(.02,h-.022),(.016,.02),(w*.30,.012),(w*.30,0)],'negro',64)
def _tv(p,f,w,d,h,op):                                                          # floating low unit; put it at "z": 0.24
    n=max(2,round(w/.85)); p.caja(-w/2,w/2,-d/2,d/2-.02,0,h,'roble',.004); [p.caja(-w/2+i*w/n+.0015,-w/2+(i+1)*w/n-.0015,d/2-.02,d/2,.002,h-.03,'laca gris',.002) for i in range(n)]
def _luz(p,f,w,d,h,op): a=min(.26,h-.12); p.caja(-w/2,w/2,-d/2,d/2-.02,a,h,'roble',.004); p.caja(-w/2+.002,w/2-.002,d/2-.02,d/2,a+.002,h-.025,'roble',.002)
def _escritorio(p,f,w,d,h,op):
    p.caja(-w/2,w/2,-d/2,d/2,h-.03,h,'roble',.004); x=w/2-.05; y=d/2-.05
    for s in(-1,1):
        for t in(-1,1): p.caja(s*x-.0125,s*x+.0125,t*y-.0125,t*y+.0125,0,h-.03,'negro')
        p.caja(s*x-.0125,s*x+.0125,-y,y,h-.055,h-.03,'negro')
def _laptop(p,f,w,d,h,op):                                                      # its front is where the person sits
    p.caja(-.16,.16,-.11,.11,.001,.014,'aluminio',.004); p.caja(-.138,.138,-.092,.005,.0138,.0146,'negro',.0003); p.caja(-.05,.05,.025,.092,.0138,.0144,'acero',.0003)
    t=Pieza(); t.caja(-.16,.16,-.004,.003,0,.215,'aluminio',.003); t.caja(-.153,.153,.0028,.0036,.008,.207,'pantalla apagada',.0003); a=math.radians(16); b=len(p.V)
    p.V+=[(x,-.11+y*math.cos(a)-z*math.sin(a),.012+y*math.sin(a)+z*math.cos(a)) for x,y,z in t.V]; p.F+=[tuple(b+i for i in q) for q in t.F]
    p.mats+=[q for q in t.mats if q not in p.mats]; p.I+=[p.mats.index(t.mats[i]) for i in t.I]; p.S+=t.S
def _cama(p,f,w,d,h,op):
    x,y=w/2,d/2; dos=w>=1.3; p.caja(-x-.02,x+.02,-y,-y+.05,.12,h,'roble',.006); p.caja(-x,x,-y+.05,y,.13,.27,'roble',.008); p.caja(-x+.12,x-.12,-y+.2,y-.15,0,.13,'negro')
    ropa('Mueble '+f['id'],f['M'],w,d,dos,op.get('acolchado','lino crudo'),op.get('acento','lino oliva'))
def _alacena(p,f,w,d,h,op):                                                     # wall cupboards in one line; "campana": x of the hob, a slim built-in hood under the doors
    fila(p,-w/2,w/2,d,0,h,op.get('frente','laca gris'),max(1,round(w/.6))); c=op.get('campana')
    if c is not None: p.caja(c-.45,c+.45,-d/2+.02,d/2+.10,-.045,-.001,'negro',.004)
def _barra(p,f,w,d,h,op):                                                       # the stools go on its front; "punta": the free end, "derecha" or "izquierda" of who sits
    s=-1 if op.get('punta','derecha')=='derecha' else 1; v=op.get('vuelo',.30); p.caja(-w/2,w/2,-d/2,d/2,h-.04,h,'piedra barra',.003); p.caja(*sorted((s*w/2,s*(w/2-.04))),-d/2,d/2,0,h-.04,'piedra barra',.003)
    a,b=(-w/2,w/2-.045) if s>0 else (-w/2+.045,w/2); p.caja(a,b,-d/2+.04,d/2-v-.02,0,.09,'negro'); p.caja(a,b,-d/2+.02,d/2-v,.09,h-.042,'laca gris')
    for i in range(int((b-a)/.05)): p.caja(a+i*.05+.006,a+i*.05+.044,d/2-v-.002,d/2-v+.018,.09,h-.045,'roble',.004)
def _heladera(p,f,w,d,h,op):                                                    # steel, two doors, inside an oak column that reaches the height of the pantry
    fr=op.get('frente','roble')
    for s in(-1,1): p.caja(*sorted((s*w/2,s*(w/2-.02))),-d/2,d/2,0,h,fr)
    a=min(1.86,h); p.caja(-w/2+.02,w/2-.02,-d/2,d/2-.02,0,h,'negro'); g=(w-.04)/2
    for s in(-1,1):
        p.caja(*sorted((s*.002,s*g)),d/2-.03,d/2-.004,.09,a,'acero',.004); p.caja(*sorted((s*.03,s*.042)),d/2-.004,d/2+.026,.75,1.35,'acero',.004)
        if h>a+.1: p.caja(*sorted((s*.0015,s*g)),d/2-.02,d/2,a+.015,h-.002,fr)
def _nicho(p,f,w,d,h,op):                                                       # open lit niche in a run of closed cabinets: where two runs meet
    e,fr=.018,op.get('frente','laca gris'); x0,x1=-w/2,w/2; p.caja(x0,x1,-d/2,-d/2+.012,0,h,'roble'); [p.caja(a,a+e,-d/2,d/2,0,h,fr) for a in(x0,x1-e)]; Z=[0,h*.36,h*.70,h]
    for i,z in enumerate(Z): p.caja(x0+e,x1-e,-d/2,d/2-(0 if i in(0,3) else .015),z-(e if i else 0),z+(0 if i else e),'roble' if i in(1,2) else fr)
    for z in Z[1:]: p.caja(x0+.03,x1-.03,-d/2+.016,-d/2+.026,z-e-.008,z-e,'luz calida',.001)
    if op.get('objetos',True):
        J=lambda r,k:[(0,0),(r*.7,0),(r,k*.35),(r*.85,k*.7),(r*.38,k*.9),(r*.45,k),(r*.36,k),(r*.30,k*.88)]; B=lambda r,k:[(0,0),(r*.45,0),(r*.9,k*.6),(r,k),(r*.95,k),(r*.8,k*.55),(0,k*.15)]
        for i,g,fx,r,k,mt in((0,J,.30,.055,.20,'ceramica'),(0,B,.70,.085,.07,'piedra bacha'),(1,B,.35,.09,.08,'ceramica'),(1,J,.74,.045,.16,'negro'),(2,J,.55,.06,.17,'piedra bacha')):
            z=Z[i]+(e if i==0 else 0); r=min(r,w*.2); p.torno([(a,z+b) for a,b in g(r,k)],mt,40,x0+w*fx,-.01)
def _hornos(p,f,w,d,h,op):                                                      # oven and microwave in black glass, drawer below, door above
    fr=op.get('frente','laca gris'); p.caja(-w/2,w/2,-d/2,d/2-.02,.09,h,fr); p.caja(-w/2,w/2,-d/2,d/2-.06,0,.09,'negro'); g=w/2-.0015
    p.caja(-g,g,d/2-.02,d/2,.092,.70,fr,.0015); p.caja(-g,g,d/2-.02,d/2,1.822,h-.002,fr,.0015)
    for z0,z1,b in((.705,1.30,.10),(1.305,1.817,.07)):
        p.caja(-g,g,d/2-.02,d/2+.004,z0,z1,'pantalla apagada',.003); p.caja(-g,g,d/2+.004,d/2+.006,z1-b,z1-.004,'acero',.001); p.vara((-g+.05,d/2+.035,z1-b-.045),(g-.05,d/2+.035,z1-b-.045),.007,.007,'acero',12)
        for s in(-1,1): p.vara((s*(g-.07),d/2,z1-b-.045),(s*(g-.07),d/2+.035,z1-b-.045),.005,.005,'acero',8)
def _lavarropas(p,f,w,d,h,op):                                                  # front loader: under the laundry counter, one centimetre in front of its doors
    y=d/2-.03; p.caja(-w/2,w/2,-d/2,y,0,h,'porcelana',.008); p.caja(-w/2+.05,-w/2+.26,y-.001,y+.003,h-.11,h-.04,'pantalla apagada',.001)
    for r,k,mt,z,x in((.205,.020,'aluminio',h*.47,0),(.165,.028,'pantalla apagada',h*.47,0),(.028,.028,'aluminio',h-.075,w*.2)):
        t=Pieza(); t.torno([(0,k),(r-.006,k),(r,k-.006),(r,0)],mt,64); b=len(p.V); p.V+=[(x+i,y+q,z-j) for i,j,q in t.V]; p.F+=[tuple(b+i for i in q) for q in t.F]
        p.mats+=[q for q in t.mats if q not in p.mats]; p.I+=[p.mats.index(t.mats[i]) for i in t.I]; p.S+=t.S
def _placard(p,f,w,d,h,op): fila(p,-w/2,w/2,d,0,h,op.get('frente','roble'),op.get('puertas',max(1,round(w/.5))))
def _cono(p,f,w,d,h,op):
    k=w/.30; p.torno([(a*k,b*h/.30) for a,b in((.012,.30),(.03,.29),(.045,.25),(.06,.20),(.10,.13),(.135,.06),(.15,0),(.143,0),(.128,.06),(.093,.125),(.05,.19),(0,.21))],'negro'); p.torno([(0,.035),(.03,.04),(.045,.07),(.03,.105),(0,.115)],'luz calida',24)
def _cesto(p,f,w,d,h,op): cesto(p,w,d,h)
def _wishbone(p,f,w,d,h,op): traer('ch24_wishbone_chair',f"Mueble {f['id']}",f['M']@Matrix.Translation((0,.03,0))@Matrix.Rotation(math.pi,4,'Z'),{'Wood':'roble','Wood_bambo':'cuerda','*':'roble'})
def _inodoro(p,f,w,d,h,op): traer('wall_hung_toilet',f"Mueble {f['id']}",f['M']@Matrix.Translation((0,-d/2,0))@parada(.08,-.4589),{'Chrome':'negro','*':'porcelana'},{'body','seat'})
def _bidet(p,f,w,d,h,op): traer('wall_hung_bidet',f"Mueble {f['id']}",f['M']@Matrix.Translation((0,-d/2,0))@parada(.10,-.2665),{'metal chrome':'negro','*':'porcelana'})
def _pulsador(p,f,w,d,h,op): [p.caja(a*w,b*w,-d/2,d/2,0,h,'negro',.002) for a,b in((-.5,-.02),(.02,.5))]
def _bacha(p,f,w,d,h,op):                                                       # floating oak unit, stone bowl, black wall tap, round mirror with light behind
    M=f['M']@Matrix.Translation((0,-d/2,0)); n=f['id']; e=d-.04
    p.caja(-w/2,w/2,0,e,.34,.76,'roble',.004); p.caja(-w/2,w/2,0,e-.03,.76,.78,'negro'); p.caja(-w/2,w/2,0,e+.012,.78,.825,'roble',.004)
    if op.get('espejo',True):
        r=min(.36,w/2-.04); cz=1.54; c=lambda r,y,k=64:[(r*math.cos(2*math.pi*i/k),y,cz+r*math.sin(2*math.pi*i/k)) for i in range(k)]
        p.malla(c(r*.98,.040),[tuple(range(64))],'espejo',False)
        for r0,y0,r1,y1,mt in((r*.98,.042,r,.042,'negro'),(r,.042,r,.022,'negro'),(r*.80,.012,r*.97,.012,'luz calida')): V=c(r0,y0)+c(r1,y1); p.malla(V,[(i,(i+1)%64,64+(i+1)%64,64+i) for i in range(64)],mt)
    p.V=[(x,y-d/2,z) for x,y,z in p.V]; L='minimalist_bathroom_vanity'
    traer(L,f'Mueble {n} lavabo',M@parada(.823,.5462,-.0344*.68,.52*e-.68*.2238,.68),{'*':'piedra bacha'},{'Cylinder.001'}); traer('axor_wall_faucet',f'Mueble {n} griferia',M@parada(1.12,0,-.0635),{'*':'negro'})
    if op.get('objetos',True) and w>=.9:
        traer(L,f'Mueble {n} vaso',M@parada(.824,.5492,-.38*w+.72*.5239,.50*e-.72*.0824,.72),{'*':'ceramica'},{'Cylinder.002'}); traer(L,f'Mueble {n} frasco',M@parada(.824,.2790,.32*w+.86*.5285,.44*e-.86*.2483,.86),{'*':'frasco','Procedural pearl black painted plastic':'negro'},{'Cylinder.004'})
def _ducha(p,f,w,d,h,op): traer('black_shower_system',f"Mueble {f['id']}",f['M']@Matrix.Translation((0,-d/2,0))@parada(.96,-.3797),{'*':'negro'})
def _vestidor(p,f,w,d,h,op): abierto(p,w,d,h,op.get('modulos') or [('largo','corto','estantes','zapatos','carteras')[i%5] if d>=.45 else ('estantes','zapatos','carteras')[i%3] for i in range(max(1,round(w/1.0)))],op.get('telas'),op.get('cajas'))
def _planta(cual):
    def fn(p,f,w,d,h,op):                                                       # scaled as a whole to the width asked for (trees: to the height)
        s=op.get('semilla',sum(map(ord,f['id']))%7); su=cual=='arbol fino' and bool(op.get('suelto')); k=(cual,s,str(sorted(_cambia.items())))+(('suelto',) if su else ()); me=_C[k]=_C.get(k) or {'helecho':helecho,'hoja grande':filodendro,'arbusto':arbusto,'arbol fino':lambda s:arbol(s,2.55 if su else 6.5,su)}[cual](s); V=[v.co for v in me.vertices]
        e=h/max(v.z for v in V) if cual=='arbol fino' else w/max(max(v.x for v in V)-min(v.x for v in V),.01)
        ob=bpy.data.objects.new('Mueble mata '+f['id'] if cual!='arbol fino' else 'Mueble arbol '+f['id'],me); ob.matrix_world=f['M']@Matrix.Rotation(s*1.3,4,'Z')@Matrix.Scale(e,4); ob['clase']='mueble'; ob['mueble']=f['id']; m.coleccion('Muebles').objects.link(ob)
    return fn
def _cantero(p,f,w,d,h,op):                                                     # concrete planter with its plants; "plantas": which ones, in order
    e=.10; [p.caja(*q,0,h,'hormigon',.006) for q in((-w/2,w/2,-d/2,-d/2+e),(-w/2,w/2,d/2-e,d/2),(-w/2,-w/2+e,-d/2+e,d/2-e),(w/2-e,w/2,-d/2+e,d/2-e))]; p.caja(-w/2+e,w/2-e,-d/2+e,d/2-e,0,h-.05,'tierra')
    L=op.get('plantas',['hoja grande','helecho','arbusto']); n=max(1,round((w-.2)/.55)); r=random.Random(w*7+d)
    for i in range(n):
        q=dict(f,id=f"{f['id']} {i+1}",M=f['M']@Matrix.Translation((-w/2+.1+(i+.5)*(w-.2)/n,r.uniform(-.1,.1)*d,h-.06))); k=L[i%len(L)]; _planta(k)(None,q,{'helecho':.95,'hoja grande':.95,'arbusto':.55}.get(k,.8)*r.uniform(.9,1.1),0,0,{'semilla':i%4})
# ------------------------------------------------------------------ floor-standing fixtures, guest toilet, laundry, screen, pool
def contorno(w,y0,y1,k=40,e=2.5):                                              # plan of a bowl: straight back, round front
    c=y0+(y1-y0)*.46; P=[]
    for i in range(k+1): a=math.pi*i/k; co,si=math.cos(a),math.sin(a); P.append((w/2*math.copysign(abs(co)**(2/e),co),c+(y1-c)*abs(si)**(2/e)))
    return P+[(-w/2,y0+.004),(-w/2+.004,y0),(w/2-.004,y0),(w/2,y0+.004)]
def anillos(p,L,mat,tapas=(1,1)):                                              # skin through outlines [(outline,z)...]
    k=len(L[0][0]); V=[(x,y,z) for P,z in L for x,y in P]; p.malla(V,[(a*k+i,a*k+(i+1)%k,(a+1)*k+(i+1)%k,(a+1)*k+i) for a in range(len(L)-1) for i in range(k)],mat)
    if tapas[0]: p.malla([(x,y,L[0][1]) for x,y in L[0][0]],[tuple(range(k))[::-1]],mat,False)
    if tapas[1]: p.malla([(x,y,L[-1][1]) for x,y in L[-1][0]],[tuple(range(k))],mat,False)
def _inodoro_pie(p,f,w,d,h,op):                                                 # floor-standing, with cistern: closed base down to the floor; h = top of the cistern
    b=-d/2; y1=d/2; C=contorno
    anillos(p,[(C(.25,b+.10,y1-.13),0),(C(.25,b+.10,y1-.13),.02),(C(.255,b+.10,y1-.12),.12),(C(.28,b+.09,y1-.085),.22),(C(.325,b+.06,y1-.035),.31),(C(.35,b+.03,y1-.010),.365),(C(.355,b+.03,y1-.006),.39),(C(.350,b+.03,y1-.009),.398)],'porcelana')
    for a,z0,z1 in((.0,.401,.416),(-.002,.419,.440)): anillos(p,[(C(.352+a,b+.185,y1-.004+a),z0),(C(.360+a,b+.180,y1+a),z0+.004),(C(.360+a,b+.180,y1+a),z1-.006),(C(.350+a,b+.186,y1-.006+a),z1)],'porcelana')
    p.super(-.175,.175,b+.006,b+.176,.385,h-.035,'porcelana',13,n=24); p.super(-.184,.184,b+.002,b+.186,h-.040,h,'porcelana',12,n=24)
    for s in(-1,1): p.caja(*sorted((s*.002,s*.030)),b+.070,b+.118,h-.001,h+.005,'negro',.002)
    for s in(-1,1): p.caja(*sorted((s*.06,s*.10)),b+.172,b+.20,.41,.436,'porcelana',.004)
    p.V=[(x*w/.368,y,z) for x,y,z in p.V]
def _bidet_pie(p,f,w,d,h,op):                                                   # floor-standing, black tap; h = top of the tap
    b=-d/2; y1=d/2; C=contorno; t=.40
    anillos(p,[(C(.24,b+.03,y1-.12),0),(C(.24,b+.03,y1-.12),.02),(C(.25,b+.03,y1-.11),.12),(C(.285,b+.02,y1-.075),.24),(C(.335,b,y1-.025),.33),(C(.352,b,y1-.004),.375),(C(.352,b,y1-.002),.393),(C(.344,b+.003,y1-.007),t),(C(.270,b+.155,y1-.045),t),(C(.255,b+.165,y1-.055),t-.012),(C(.22,b+.18,y1-.085),t-.07),(C(.12,b+.24,y1-.16),t-.115)],'porcelana')
    p.torno([(0,t-.112),(.020,t-.112),(.022,t-.115)],'negro',24,0,b+.31)
    p.vara((0,b+.075,t-.005),(0,b+.075,t+.10),.017,.016,'negro',24); p.vara((0,b+.075,t+.082),(0,b+.185,t+.062),.010,.009,'negro',16); p.caja(-.006,.006,b+.03,b+.10,t+.100,t+.110,'negro',.002)
    p.V=[(x*w/.352,y,z*h/.51) for x,y,z in p.V]
def _mesada_pared(p,f,w,d,h,op):                                                # shallow wall-hung cabinet from wall to wall, basin in the middle; h = 0.85 puts the top at 0.825
    M=f['M']@Matrix.Translation((0,-d/2,0)); n=f['id']; w-=.006; dz=h-.85; L='minimalist_bathroom_vanity'
    p.caja(-w/2,w/2,0,d-.02,.42+dz,.76+dz,'roble',.003); k=max(1,round(w/.7))
    for i in range(k): p.caja(-w/2+i*w/k+.0015,-w/2+(i+1)*w/k-.0015,d-.02,d,.422+dz,.758+dz,'roble',.0015)
    p.caja(-w/2,w/2,0,d-.03,.76+dz,.78+dz,'negro'); p.caja(-w/2,w/2,0,d,.78+dz,.825+dz,'roble',.004)
    if op.get('espejo',True):
        r=min(.36,w/2-.04); cz=1.54+dz; c=lambda r,y,k=64:[(r*math.cos(2*math.pi*i/k),y,cz+r*math.sin(2*math.pi*i/k)) for i in range(k)]
        p.malla(c(r*.98,.040),[tuple(range(64))],'espejo',False)
        for r0,y0,r1,y1,mt in((r*.98,.042,r,.042,'negro'),(r,.042,r,.022,'negro'),(r*.80,.012,r*.97,.012,'luz calida')): V=c(r0,y0)+c(r1,y1); p.malla(V,[(i,(i+1)%64,64+(i+1)%64,64+i) for i in range(64)],mt)
    p.V=[(x,y-d/2,z) for x,y,z in p.V]; b=min(.68,.56*d/.26,w)                  # b: size of the basin; the tap is shortened on a shallow top
    traer(L,f'Mueble {n} lavabo',M@parada(.823+dz,.5462,-.0344*b,.5*d-b*.2238,b),{'*':'piedra bacha'},{'Cylinder.001'})
    traer('axor_wall_faucet',f'Mueble {n} griferia',M@parada(1.12+dz,0,-.0635)@Matrix.Diagonal((1,min(1,.72*d/.26),1,1)),{'*':'negro'})
    if op.get('objetos',True) and w>=.8: traer(L,f'Mueble {n} frasco',M@parada(.824+dz,.2790,.30*w+.80*.5285,.5*d-.80*.2483,.80),{'*':'frasco','Procedural pearl black painted plastic':'negro'},{'Cylinder.004'})
def _tendedero(p,f,w,d,h,op):                                                   # folding rack fixed to a wall: the rack is at the top, the linen hangs down to the floor of the piece
    b=-d/2; z=lambda q:(q-.88)*h/.84; x=w/2
    for s in(-x,x-.012): p.caja(s,s+.012,b,d/2,z(1.685),z(1.70),'negro')
    p.caja(-x,x,b,b+.012,z(1.66),z(1.72),'negro')
    for i in range(5): u=b+(.10+i*.095)*d/.49; p.caja(-x+.005,x-.005,u-.005,u+.005,z(1.687),z(1.697),'acero')
    if not op.get('ropa',True): return
    for i,(u,v0,v1,z0,mt) in enumerate(((.47,.12,.76,1.02,'lino crudo'),(.29,.70,1.28,.88,'sabana'))):      # two sheets folded over a bar: they meet on top
        for k,du in enumerate((-.012,.012)):
            P=[(v0+(v1-v0)*j/40,(u+du+.006*math.sin(j*.42+i+k))) for j in range(41)]
            p.malla([(-x+v*w/1.40,b+q*d/.49,z(zz)) for v,q in P for zz in(z0+k*.10,1.70)],[(2*j,2*j+2,2*j+3,2*j+1) for j in range(40)],mt)
def _calada(p,f,w,d,h,op):                                                      # leaf cut-out steel screen: two thin sheets, holes from texturas/calado.png; wide screens repeat the panel
    base=MAT(op.get('chapa','negro')); clave=('calada',base.name)
    q=bpy.data.materials.get(_C.get(clave,''))
    if not q:
        q=base.copy(); q.name='chapa calada'; _C[clave]=q.name; N,K=q.node_tree.nodes,q.node_tree.links; s=next(x for x in N if x.type=='BSDF_PRINCIPLED'); s.inputs['Roughness'].default_value=.5
        i=N.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(BIB+'/texturas/calado.png',check_existing=True); i.image.colorspace_settings.name='Non-Color'; K.new(i.outputs[0],s.inputs['Alpha'])
    n=max(1,round(w/(h*1.72/2.70)))
    for k,y in enumerate((-d*.2,d*.2)):                                        # 8 mm apart at the usual depth
        V=[];F=[]
        for c in range(n): a=-w/2+c*w/n; b=len(V); V+=[(a,y,0),(a+w/n,y,0),(a+w/n,y,h),(a,y,h)]; F.append((b,b+1,b+2,b+3))
        me=bpy.data.meshes.new('calado'); me.from_pydata(V,[],F); uv=me.uv_layers.new(name='UVMap').data
        for i in range(len(uv)): uv[i].uv=((0,0),(1,0),(1,1),(0,1))[i%4]
        me.materials.append(q); suelta(f,f'{k+1}',me)
def suelta(f,parte,me):
    '''an object of a piece that needs its own mesh (own UVs, bevel, water)'''
    ob=bpy.data.objects.new(f"Mueble {f['id']} {parte}",me); ob.matrix_world=f['M']; ob['clase']='mueble'; ob['mueble']=f['id']; m.coleccion('Muebles').objects.link(ob); return ob
def casco_pileta():
    '''the fibreglass of the pool, bluer with depth (what water does, so that each step reads); height comes from the object, not from the world'''
    base=MAT('fibra pileta'); q=bpy.data.materials.get(_C.get(('casco',base.name),''))
    if q: return q
    q=base.copy(); q.name='casco pileta'; _C[('casco',base.name)]=q.name; N,K=q.node_tree.nodes,q.node_tree.links; s=next(x for x in N if x.type=='BSDF_PRINCIPLED'); col=list(s.inputs['Base Color'].default_value[:3])
    g=N.new('ShaderNodeAttribute'); g.attribute_name='hondo'; c=N.new('ShaderNodeValToRGB'); K.new(g.outputs['Fac'],c.inputs[0]); E=c.color_ramp.elements
    while len(E)<5: E.new(.5)
    ref=m.rgb('#A9D3DE')
    for x,(pos,tono) in zip(E,((0,'#A9D3DE'),(.12,'#9ACDDB'),(.27,'#7DBFD2'),(.63,'#5CA9C3'),(1,'#4C9BB9'))): x.position=pos; x.color=(*(min(1,a*b/c_) for a,b,c_ in zip(col,m.rgb(tono),ref)),1)
    K.new(c.outputs[0],s.inputs['Base Color']); return q
def agua_pileta():
    '''clear water: refracts for the eye, lets the light through to the shell'''
    q=bpy.data.materials.get('agua pileta')
    if q: return q
    w=m.con_nodos(bpy.data.materials.new('agua pileta')); N,K=w.node_tree.nodes,w.node_tree.links; [N.remove(x) for x in list(N) if x.type!='OUTPUT_MATERIAL']; o=next(x for x in N if x.type=='OUTPUT_MATERIAL')
    g=N.new('ShaderNodeBsdfRefraction'); g.inputs['Color'].default_value=(.80,.94,.97,1); g.inputs['IOR'].default_value=1.2; g.inputs['Roughness'].default_value=0; h=N.new('ShaderNodeBsdfGlossy'); h.inputs['Roughness'].default_value=.02; t=N.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value=(.86,.96,.98,1)
    fr=N.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.33; lp=N.new('ShaderNodeLightPath'); s1=N.new('ShaderNodeMixShader'); s2=N.new('ShaderNodeMixShader'); mx=N.new('ShaderNodeMath'); mx.operation='MAXIMUM'
    K.new(fr.outputs[0],s1.inputs[0]); K.new(g.outputs[0],s1.inputs[1]); K.new(h.outputs[0],s1.inputs[2]); K.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]); K.new(lp.outputs['Is Diffuse Ray'],mx.inputs[1]); K.new(mx.outputs[0],s2.inputs[0]); K.new(s1.outputs[0],s2.inputs[1]); K.new(t.outputs[0],s2.inputs[2]); K.new(s2.outputs[0],o.inputs['Surface'])
    ge=N.new('ShaderNodeNewGeometry'); no=N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.6; no.inputs['Detail'].default_value=2; K.new(ge.outputs['Position'],no.inputs['Vector']); bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.18; bu.inputs['Distance'].default_value=.03; K.new(no.outputs[0],bu.inputs['Height'])
    for x in(g,h,fr): K.new(bu.outputs[0],x.inputs['Normal'])
    w.diffuse_color=(.35,.70,.78,1); return w
def _pileta(p,f,w,d,h,op):
    '''One-piece pool, 6.04 x 2.76 x 1.30, fibreglass. From -x to +x: entry step, beach, second step, flat bottom. The first two step depths (0.24 and 0.42) are assumed.
    The thin rim is at the top of the piece: "z" = level of the deck - h'''
    r=.07; k=h/1.312; sx=w/6.04; z=lambda hondo:(1.30-hondo)*k+.003*(hondo>=1.30); top=h; a,b=-w/2+r,w/2-r; c,e=-d/2+r,d/2-r
    S=[(a,top),(a,z(.24)),(-w/2+.39*sx,z(.24)),(-w/2+.39*sx,z(.42)),(-w/2+1.46*sx,z(.42)),(-w/2+1.46*sx,z(.86)),(-w/2+1.85*sx,z(.86)),(-w/2+1.85*sx,z(1.30)),(b,z(1.30)),(b,top)]; n=len(S)
    V=[(x,c,q) for x,q in S]+[(x,e,q) for x,q in S]; F=[(i,i+1,n+i+1,n+i) for i in range(n-1)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]
    me=bpy.data.meshes.new('pileta'); me.from_pydata(V,[],F); me.materials.append(casco_pileta())
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.normal_update()
    if sum(q.calc_area()*q.normal.z for q in bm.faces)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    ed=[q for q in bm.edges if len(q.link_faces)==2 and not all(abs(v.co.z-top)<1e-5 for v in q.verts)]
    bmesh.ops.bevel(bm,geom=ed,offset=.05,offset_type='OFFSET',segments=5,profile=.5,affect='EDGES',clamp_overlap=True); bm.to_mesh(me); bm.free(); me.shade_smooth()
    hondo=me.attributes.new('hondo','FLOAT','POINT')
    for i,v in enumerate(me.vertices): hondo.data[i].value=min(1,max(0,(z(.10)-v.co.z)/(z(.10)-z(1.30))))
    suelta(f,'casco',me)
    for x0,y0,x1,y1 in((-w/2,-d/2,w/2,-d/2+r+.01),(-w/2,d/2-r-.01,w/2,d/2),(-w/2,-d/2+r,-w/2+r+.01,d/2-r),(w/2-r-.01,-d/2+r,w/2,d/2-r)): p.caja(x0,x1,y0,y1,h-.112*k,h,'fibra pileta',.006)      # rim, 7 cm wide
    if op.get('agua',True):
        zw=z(.10); me=bpy.data.meshes.new('agua'); me.from_pydata([(a+.004,c+.004,zw),(b-.004,c+.004,zw),(b-.004,e-.004,zw),(a+.004,e-.004,zw)],[],[(0,1,2,3)]); me.materials.append(agua_pileta()); suelta(f,'agua',me)

def tela_cortina(n):
    '''the cloth of the library, half of the light goes through it'''
    base=MAT(n); q=bpy.data.materials.get('cortina '+base.name)
    if q: return q
    q=base.copy(); q.name='cortina '+base.name; N,K=q.node_tree.nodes,q.node_tree.links; o=next(x for x in N if x.type=='OUTPUT_MATERIAL' and x.is_active_output); b=o.inputs['Surface'].links[0].from_socket
    t=N.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value=(.88,.86,.82,1); x=N.new('ShaderNodeMixShader'); x.inputs[0].default_value=.5; K.new(b,x.inputs[1]); K.new(t.outputs[0],x.inputs[2]); K.new(x.outputs[0],o.inputs['Surface']); return q
def _cortina(p,f,w,d,h,op):
    '''Linen curtain on a rail that ALWAYS runs from end to end of the piece, so that the cloth can close the window. Give it the width of the window plus 10 to 25 cm a side.'''
    r=min(.02,d/2); p.caja(-w/2,w/2,-r,r,h-.032,h,op.get('riel','carpinteria'),.002)
    lados=op.get('lados','ambos'); k=min(1,max(.08,op.get('recogida',.2))); T=[(-w/2+.02,w/2-.02)] if lados=='cerrada' else [(-w/2+.02,-w/2+w*k)]*(lados in('ambos','izquierda'))+[(w/2-w*k,w/2-.02)]*(lados in('ambos','derecha'))
    for j,(a,b) in enumerate(T):
        n=max(12,int((b-a)*90)); g=min(.042,d/2-.004); V=[]                       # pleats: one wave every 9.7 cm, never two alike
        for i in range(n+1): y=g*(.76*math.sin(i*.72)+.24*math.sin(i*.31+a)); V+=[(a+(b-a)*i/n,y,.015),(a+(b-a)*i/n,y,h-.03)]
        me=bpy.data.meshes.new('cortina'); me.from_pydata(V,[],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]); me.materials.append(tela_cortina(op.get('tela','sabana'))); me.shade_smooth(); suelta(f,f'cortina {j+1}',me)

# ------------------------------------------------------------------ rounded, low furniture and grey-stone kitchen
def _modular(p,f,w,d,h,op):                                                     # one low upholstered block with round corners and no legs; "brazos": ambos, izquierda, derecha, ninguno (of who sits: +x is the right hand)
    t=op.get('tela','lino greige'); x,y=w/2,d/2; b=op.get('brazos','ambos'); zi,dr=b in('ambos','derecha'),b in('ambos','izquierda'); a=.24; n=op.get('cuerpos',max(1,round((w-.4)/1.05)))
    p.caja(-x+.06,x-.06,-y+.06,y-.06,0,.05,'negro'); p.super(-x+.01,x-.01,-y+.01,y-.01,.03,.27,t,10,n=20)
    x0,x1=-x+(a-.02 if dr else .01),x-(a-.02 if zi else .01); k=(x1-x0)/n
    for i in range(n): p.super(x0+i*k+.003,x0+(i+1)*k-.003,-y+.22,y,.22,.43,t,6,n=20)
    if op.get('respaldo',True):
        for i in range(n): p.super(x0+i*k+.003,x0+(i+1)*k-.003,-y,-y+.31,.20,h,t,5.5,n=20)
    if dr: p.super(-x,-x+a,-y+.01,y-.02,.05,.55,t,5.5,n=20)
    if zi: p.super(x-a,x,-y+.01,y-.02,.05,.55,t,5.5,n=20)
    for i,(cx,mt,g) in enumerate((q[0]*w/2,q[1],q[2]) for q in op.get('cojines',[])): p.cojin((cx,-y+.45,.41),.48,.45,.15,mt,20,g,i+3)
def _puff(p,f,w,d,h,op):                                                        # the free block of the same sofa: next to it, it makes the chaise
    t=op.get('tela','lino greige'); p.caja(-w/2+.06,w/2-.06,-d/2+.06,d/2-.06,0,.05,'negro'); p.super(-w/2+.004,w/2-.004,-d/2+.01,d/2-.01,.03,.27,t,10,n=20); p.super(-w/2+.003,w/2-.003,-d/2,d/2,.22,h,t,6,n=20)
def _redondo(p,f,w,d,h,op):                                                     # tub chair: round seat inside one low thick curved back
    t=op.get('tela','boucle gris'); r=min(w,d)/2; p.torno([(0,.02),(r*.80,.02),(r*.84,.06),(r*.84,.20)],'negro',48); p.torno([(0,.16),(r*.86,.16),(r*.93,.20),(r*.93,.30),(r*.90,.38),(r*.80,.425),(r*.55,.44),(0,.445)],t,64)
    p.respaldo(r-.085,r-.085,.10,h,.17,t,215,.26)
def elipse(p,a,b,z0,z1,mat,k=72,r=.012):
    L=[(1-r/a*1.0,z0),(1,z0+r),(1,z1-r),(1-r/a,z1)]; V=[(a*s*math.cos(2*math.pi*i/k),b*s*math.sin(2*math.pi*i/k),z) for s,z in L for i in range(k)]
    p.malla(V,[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(3) for i in range(k)],mat); p.malla(V[:k],[tuple(range(k))[::-1]],mat,False); p.malla(V[-k:],[tuple(range(k))],mat,False)
def _ovalada(p,f,w,d,h,op):                                                     # round or oval top on four tapered splayed legs
    elipse(p,w/2,d/2,h-.032,h,'roble claro')
    for i in range(op.get('patas',4)): g=math.pi/4+i*2*math.pi/op.get('patas',4); c,s=math.cos(g),math.sin(g); p.vara((c*w*.41,s*d*.41,0),(c*w*.30,s*d*.30,h-.03),.013,.022,'roble claro',20)
def _maciza(p,f,w,d,h,op):                                                      # heavy dining table: thick top with a fine inlaid line, two slab legs
    p.caja(-w/2,w/2,-d/2,d/2,h-.075,h,'nogal claro',.014); e=.055
    for q in((-w/2+e,w/2-e,-d/2+e,-d/2+e+.005),(-w/2+e,w/2-e,d/2-e-.005,d/2-e),(-w/2+e,-w/2+e+.005,-d/2+e,d/2-e),(w/2-e-.005,w/2-e,-d/2+e,d/2-e)): p.caja(*q,h-.004,h+.0004,'negro',.0002)
    for s in(-1,1): p.super(*sorted((s*(w/2-.30),s*(w/2-.44))),-d*.30,d*.30,0,h-.07,'nogal claro',9,n=18)
def _cuero(p,f,w,d,h,op):                                                       # low heavy chair: round oak posts, leather seat and one curved leather band as a back
    t=op.get('tela','cuero terracota'); m_=op.get('madera','roble claro'); x,y=w/2-.035,d/2-.04
    for s in(-1,1): p.vara((s*x,y,0),(s*x,y,.43),.021,.024,m_,24); p.vara((s*x,-y,0),(s*x,-y,h-.205),.024,.022,m_,24); p.vara((s*x,-y,.36),(s*x,y,.36),.013,.013,m_,14)
    for yy in(-y,y): p.vara((-x,yy,.36),(x,yy,.36),.013,.013,m_,14)
    p.super(-x+.005,x-.005,-y+.01,y+.02,.375,.465,t,5,n=18)
    q=Pieza(); q.super(-w/2,w/2,-.032,.032,h-.215,h,t,6,n=22); p.malla([(a,-y-.012+b+.055*(1-(2*a/w)**2)*-1+.03,c) for a,b,c in q.V],q.F,t)
def _banq_roble(p,f,w,d,h,op):                                                  # backless oak bar stool, dished seat; h = height of the seat
    q=Pieza(); q.super(-w/2,w/2,-d/2,d/2,h-.045,h,'roble claro',4,n=20); p.malla([(x,y,z-.020*(1-min(1,(2*x/w)**2+(2*y/d)**2)) if z>h-.02 else z) for x,y,z in q.V],q.F,'roble claro'); K={}
    for sx in(-1,1):
        for sy in(-1,1): a,b=Vector((sx*(w/2-.01),sy*(d/2-.01),0)),Vector((sx*(w/2-.10),sy*(d/2-.09),h-.035)); p.vara(a,b,.012,.017,'roble claro',20); K[sx,sy]=(a,b)
    for i,(u,v,t) in enumerate((((-1,1),(1,1),.34),((-1,-1),(1,-1),.34),((-1,-1),(-1,1),.46),((1,-1),(1,1),.46))): p.vara(K[u][0].lerp(K[u][1],t),K[v][0].lerp(K[v][1],t),.009,.009,'roble claro',14)
def _isla_h(p,f,w,d,h,op):                                                      # island: pale stone top that falls to the floor on both ends, boarded concrete front under the overhang; stools on its front. "anafe", "bacha": metres from the middle
    v=op.get('vuelo',.30); e=.05; s=op.get('tapa','piedra barra'); p.caja(-w/2,w/2,-d/2,d/2,h-e,h,s,.003); [p.caja(a,a+e,-d/2,d/2,0,h-e,s,.003) for a in(-w/2,w/2-e)]
    a,b=-w/2+e,w/2-e; p.caja(a,b,-d/2+.05,d/2-v-.02,0,.08,'negro'); p.caja(a,b,-d/2+.02,d/2-v-.02,.08,h-e,op.get('frente','laca greige')); n=round((b-a)/.085); k=(b-a)/n
    li=op.get('listones','hormigon tablas'); liso=op.get('liso')                   # "liso": plain panels of about 0.60 (melamine) instead of boards
    if liso: n=max(1,round((b-a)/.62)); k=(b-a)/n; p.caja(a,b,d/2-v-.0215,d/2-v-.012,.0,h-e-.002,'negro')
    for i in range(n): p.caja(a+i*k+(.0015 if liso else .003),a+(i+1)*k-(.0015 if liso else .003),d/2-v-.022,d/2-v+(.004 if i%2 and not liso else 0),.0,h-e-.002,li,.0015 if liso else .003)
    n=max(1,round((b-a)/.62)); k=(b-a)/n
    for i in range(n): p.caja(a+i*k+.0015,a+(i+1)*k-.0015,-d/2,-d/2+.02,.082,h-e-.022,op.get('frente','laca greige'),.0015)
    if op.get('anafe') is not None:
        c=op['anafe']; y=-d/2+.32; p.caja(c-.45,c+.45,y-.25,y+.25,h,h+.005,'pantalla apagada',.002)
        for dx,dy,r in((-.28,-.10,.085),(-.28,.12,.065),(0,.01,.115),(.28,-.10,.065),(.28,.12,.085)): V=[(c+dx+q*math.cos(2*math.pi*i/48),y+dy+q*math.sin(2*math.pi*i/48),h+.0054) for q in(r,r-.003) for i in range(48)]; p.malla(V,[(i,(i+1)%48,48+(i+1)%48,48+i) for i in range(48)],'aluminio')
def _cocina(p,f,w,d,h,op):                                                      # one wall, floor to ceiling: base units, stone splashback, two long lit shelves, one row of cupboards on top. "bacha": metres from the middle
    fr=op.get('frente','laca greige'); fa=op.get('frente_alto',fr); pi=op.get('piedra','piedra gris'); sa=op.get('salpicadero',pi); es=op.get('estante',pi); hu=.42; zu=h-hu; y=-d/2; n=max(2,round(w/.6)); fila(p,-w/2,w/2,d,.09,.86,fr,n); p.caja(-w/2,w/2,y,d/2-.06,0,.09,'negro')
    c=op.get('bacha'); bw=.30
    if c is None: p.caja(-w/2,w/2,y,d/2+.01,.86,.90,pi,.003)
    else:
        y0,y1=y+.13,d/2-.09; p.caja(-w/2,c-bw,y,d/2+.01,.86,.90,pi,.003); p.caja(c+bw,w/2,y,d/2+.01,.86,.90,pi,.003); p.caja(c-bw,c+bw,y,y0,.86,.90,pi,.003); p.caja(c-bw,c+bw,y1,d/2+.01,.86,.90,pi,.003)
        for q in((c-bw,c+bw,y0-.004,y0),(c-bw,c+bw,y1,y1+.004),(c-bw-.004,c-bw,y0,y1),(c+bw,c+bw+.004,y0,y1)): p.caja(*q,.8605,.899,'acero',.001)
        p.caja(c-bw,c+bw,y0,y1,.862,.866,'acero',.001)
        P=[Vector((c,y+.07,.90)),Vector((c,y+.07,1.20))]+[Vector((c,y+.07+.09*(1-math.cos(g)),1.20+.09*math.sin(g))) for g in[math.pi*i/10 for i in range(1,11)]]+[Vector((c,y+.25,1.15))]
        for a,b in zip(P,P[1:]): p.vara(a,b,.011,.011,'negro',16)
        p.vara((c,y+.07,.90),(c,y+.07,.96),.019,.019,'negro',20); p.vara((c+.015,y+.07,.94),(c+.07,y+.07,.955),.005,.005,'negro',10)
    p.caja(-w/2,w/2,y,y+.02,.90,zu,sa,.002); m_=[(-w/2,w/2*.98,1.42),(-w*.10,w/2*.98,1.74)] if op.get('estantes',True) else []
    for a,b,z in m_: p.caja(a,b,y+.02,y+.25,z,z+.035,es,.003); p.caja(a+.02,b-.02,y+.028,y+.040,z-.008,z-.0005,'luz calida',.001)
    uy=y+.36; p.caja(-w/2,w/2,y,uy-.02,zu,h,fa)
    for i in range(n): k=w/n; p.caja(-w/2+i*k+.0015,-w/2+(i+1)*k-.0015,uy-.018,uy,zu+.002,h-.002,fa,.0015)
    p.caja(-w/2+.02,w/2-.02,y+.03,y+.045,zu-.008,zu-.0005,'luz calida',.001)
    J=lambda r,k:[(0,0),(r*.7,0),(r,k*.35),(r*.85,k*.7),(r*.38,k*.9),(r*.45,k),(r*.36,k),(r*.30,k*.88)]; B=lambda r,k:[(0,0),(r*.45,0),(r*.9,k*.6),(r,k),(r*.95,k),(r*.8,k*.55),(0,k*.15)]
    if m_:
        for z,g,x,r,k,mt in((1.455,B,-.36,.10,.07,'ceramica'),(1.455,B,-.27,.075,.09,'loza'),(1.455,J,.30,.055,.17,'ceramica'),(1.455,B,.38,.085,.06,'negro'),(1.775,J,.02,.05,.19,'loza'),(1.775,J,.07,.038,.13,'ceramica'),(1.775,B,.25,.095,.07,'loza'),(1.775,B,.35,.07,.10,'piedra bacha')): p.torno([(a,z+b) for a,b in g(r,k)],mt,40,w*x,y+.135)
def _cama_t(p,f,w,d,h,op):                                                      # upholstered low bed without headboard, for a wall panel ("respaldo curvo") behind it
    x,y=w/2,d/2; t=op.get('tela','lino greige'); p.caja(-x+.10,x-.10,-y+.05,y-.12,0,.08,'negro'); p.super(-x,x,-y+.01,y,.06,.30,t,12,n=22)
    ropa('Mueble '+f['id'],f['M'],w,d,w>=1.3,op.get('acolchado','lino greige'),op.get('acento','lino topo'))
def _curvo(p,f,w,d,h,op):                                                       # oak wall panel behind a bed, one upper corner in a wide curve; vertical boards. "lado": izquierda or derecha of who looks at it
    s=1 if op.get('lado','derecha')=='izquierda' else -1; r=min(op.get('radio',.62),h-.1,w-.1); n=max(4,round(w/.20)); k=w/n; borde=lambda x: h if x<w/2-r else h-r+math.sqrt(max(0,r*r-(x-w/2+r)**2))
    for i in range(n):
        a,b=-w/2+i*k+(.0015 if i else 0),-w/2+(i+1)*k-(.0015 if i<n-1 else 0); m_=10 if b>w/2-r else 1; X=[a+(b-a)*j/m_ for j in range(m_+1)]; T=[(x*s,borde(x)) for x in X]; P=[(X[0]*s,0)]+T+[(X[-1]*s,0)]; q=len(P)
        V=[(x,-d/2,z) for x,z in P]+[(x,d/2,z) for x,z in P]; F=[tuple(range(q)),tuple(range(q,2*q))[::-1]]+[(j,(j+1)%q,q+(j+1)%q,q+j)[::-1] for j in range(q)]
        p.malla(V,F if s>0 else [c[::-1] for c in F],op.get('madera','roble'),False)
def _tambor(p,f,w,d,h,op):                                                      # round bedside drum: thick top, ribbed body with one drawer line
    r=w/2; e='roble'; p.torno([(0,h),(r-.006,h),(r,h-.006),(r,h-.040),(r-.02,h-.046)],e,64); N=40; p.torno([(r-.028,h-.046),(r-.028,.03)],e,64); p.torno([(r-.04,.03),(r-.04,0)],'negro',48)
    for i in range(N): g=2*math.pi*i/N; c,s=(r-.026)*math.cos(g),(r-.026)*math.sin(g); p.vara((c,s,.03),(c,s,h-.05),.014,.014,e,10)
def _globo(p,f,w,d,h,op):                                                       # hanging smoked glass globe with a mirror cap; h includes the cord
    r=w/2; p.torno([(r*math.sin(math.pi*i/24),r-r*math.cos(math.pi*i/24)) for i in range(25)],op.get('vidrio','cromo humo'),48); p.torno([(.0,2*r+.06),(.022,2*r+.06),(.022,2*r-.012),(.0,2*r-.012)],'cromo',24); p.vara((0,0,2*r+.05),(0,0,h),.0025,.0025,'negro',8); p.torno([(0,h),(.045,h),(.045,h-.02),(0,h-.022)],'cromo',32)
def _spot(p,f,w,d,h,op): r=w/2; p.torno([(0,h),(r,h),(r,0),(r-.006,0),(r-.010,.022)],'negro',40); p.torno([(r-.010,.022),(0,.022)],op.get('luz','luz calida'),32)
def _aplique(p,f,w,d,h,op):                                                     # outdoor wall light, up and down
    p.caja(-w/2,w/2,-d/2,d/2,.004,h-.004,'negro',.003); [p.caja(-w/2+.01,w/2-.01,-d/2+.012,d/2-.01,a,b,'luz aplique',.001) for a,b in((.001,.0045),(h-.0045,h-.001))]
def _cuentas(p,f,w,d,h,op):                                                     # garland of big ceramic beads laid on a table
    r=h/2; L=[]; n=int(w*2.3/(1.9*r))
    for i in range(n): t=i/(n-1); L.append((-w/2+r+(w-2*r)*(t+.10*math.sin(t*12.6)),(d/2-r)*math.sin(t*9.5+.6)*(1-.25*t)))
    for i,(x,y) in enumerate(L): q=r*(.78+.22*math.sin(i*2.1)); p.torno([(q*math.sin(math.pi*j/14),q-q*math.cos(math.pi*j/14)) for j in range(15)],op.get('tono','ceramica'),24,x,y)
def _cuadro(p,f,w,d,h,op):                                                      # abstract canvas, soft patches with a few dark strokes; "semilla" changes it; "z" = its lower edge
    p.caja(-w/2,w/2,-d/2,d/2,0,h,'roble claro',.002); s=op.get('semilla',1); n=f'lienzo suave {s}'; q=bpy.data.materials.get(n)
    if not q:
        q=m.con_nodos(bpy.data.materials.new(n)); N,L=q.node_tree.nodes,q.node_tree.links; b=next(x for x in N if x.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=.95; u=N.new('ShaderNodeUVMap'); q.diffuse_color=(*m.rgb('#E2DBCF'),1)
        def capa(esc,det,dis,ps,w4,ent=None):
            r=N.new('ShaderNodeTexNoise'); r.noise_dimensions='4D'; r.inputs['W'].default_value=w4; r.inputs['Scale'].default_value=esc; r.inputs['Detail'].default_value=det; r.inputs['Distortion'].default_value=dis; L.new(u.outputs[0],r.inputs['Vector']); c=N.new('ShaderNodeValToRGB'); e=c.color_ramp.elements
            while len(e)<len(ps): e.new(.5)
            for k,(a,t) in zip(e,ps): k.position=a; k.color=(*m.rgb(t),1)
            L.new(r.outputs[0],c.inputs[0]); return c.outputs[0]
        A=capa(1.5,3,.9,[(.36,'#CDBFA9'),(.44,'#E9E4DA'),(.55,'#EFEBE3'),(.63,'#B9A88F'),(.70,'#D9CDB9')],s*3.7); B=capa(.85,8,2.6,[(.482,'#000000'),(.492,'#FFFFFF'),(.503,'#FFFFFF'),(.512,'#000000')],s*5.1+2); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(B,x.inputs[0]); L.new(A,x.inputs[6]); x.inputs[7].default_value=(*m.rgb('#4A4540'),1); L.new(x.outputs[2],b.inputs['Base Color'])
    e=.012; me=bpy.data.meshes.new('lienzo'); y=d/2+.001; me.from_pydata([(-w/2+e,y,e),(w/2-e,y,e),(w/2-e,y,h-e),(-w/2+e,y,h-e)],[],[(3,2,1,0)]); uv=me.uv_layers.new(name='UVMap').data
    for i,l in enumerate(me.loops): v=me.vertices[l.vertex_index].co; uv[i].uv=(v.x+s,v.z)
    me.materials.append(q); suelta(f,'lienzo',me)
def _barra_r(p,a,b,ax,ay,mat):                                                  # rectangular bar between two points, ax by ay
    V=[(c[0]+sx*ax/2,c[1]+sy*ay/2,c[2]) for c in(a,b) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]; p.malla(V,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],mat,False)
def _mesa_ext(p,f,w,d,h,op):                                                    # outdoor table: long weathered boards between two steel portals
    m_=op.get('madera','teca gris'); ac=op.get('marco','acero'); b=.085; n=max(4,round(d/.15)); k=(d-.012)/n
    for s in(-1,1): x0,x1=sorted((s*w/2,s*(w/2-b))); p.caja(x0,x1,-d/2,d/2,h-.06,h,ac,.002); [p.caja(x0,x1,*sorted((q*d/2,q*(d/2-.06))),0,h-.0605,ac,.002) for q in(-1,1)]
    for i in range(n): p.caja(-w/2+b+.002,w/2-b-.002,-d/2+.006+i*k+.0045,-d/2+.006+(i+1)*k-.0045,h-.040,h-.002,m_,.003)
    for q in(-1,1): p.caja(-w/2+b,w/2-b,*sorted((q*(d/2-.02),q*(d/2-.055))),h-.10,h-.041,m_,.003)
    for x in(-w*.22,0,w*.22): p.caja(x-.03,x+.03,-d/2+.06,d/2-.06,h-.08,h-.041,m_,.003)
def _silla_ext(p,f,w,d,h,op):                                                   # outdoor chair of thick weathered wood: two-board seat, one solid curved board as a back
    m_=op.get('madera','teca gris'); x,y=w/2-.022,d/2-.03; z=.445
    for s in(-1,1): _barra_r(p,(s*x,y,0),(s*x,y,z-.03),.044,.05,m_); _barra_r(p,(s*x,-y+.015,0),(s*x,-y+.06,z-.02),.044,.055,m_); _barra_r(p,(s*x,-y+.06,z-.02),(s*x,-y-.005,h-.03),.044,.045,m_); p.caja(*sorted((s*(x-.018),s*(x+.018))),-y+.07,y-.02,z-.095,z-.03,m_,.003)
    for a,b in((-d/2+.10,.018),(.026,d/2)): p.caja(-w/2+(.03 if a<0 else 0),w/2-(.03 if a<0 else 0),a,b,z-.028,z,m_,.006)
    p.caja(-x+.02,x-.02,y-.02,y+.012,z-.095,z-.03,m_,.003); p.caja(-x+.02,x-.02,-y+.045,-y+.075,z-.095,z-.03,m_,.003)
    q=Pieza(); q.super(-w/2,w/2,-.016,.016,h-.215,h,m_,9,n=22); p.malla([(a,-y+.030-.045*(c-z)/(h-z)-.030*(1-(2*a/w)**2)+b,c) for a,b,c in q.V],q.F,m_)
def _farol(p,f,w,d,h,op):                                                       # glass jar with a band of rope and a candle
    R=w/2-.006; p.torno([(0,0),(R*.97,0),(R,.01),(R,h-.012),(R+.005,h-.004),(R+.002,h),(R-.005,h-.004),(R-.005,.012),(0,.010)],'vidrio',40); n=max(4,round(h*.42/.010)); g=h*.42/n; z0=h*.22
    p.torno([(R+.001,z0)]+[q for i in range(n) for q in((R+.003,z0+i*g+.0005),(R+.0075,z0+(i+.5)*g),(R+.003,z0+(i+1)*g-.0005))]+[(R+.001,z0+n*g)],'soga',40)
    p.torno([(0,.012),(R*.55,.012),(R*.55,h*.40),(R*.48,h*.415),(0,h*.405)],'vela',28); p.vara((0,0,h*.40),(0,0,h*.44),.0012,.0012,'negro',6)
def _parrilla_a(p,f,w,d,h,op):                                                  # the same built in plaster, with a steel frame, a steel shutter half down and steel doors below
    c=op.get('cuerpo','revoque gris'); a=op.get('acero') if isinstance(op.get('acero'),str) else 'acero'; y=-d/2; Y=d/2-.022; X=w/2-.16; z0,z1=.86,1.86; m=.07
    for q in((-w/2,-X,0,h),(X,w/2,0,h),(-X,X,z1,h),(-X,X,.0,.08),(-X,X,.74,z0)): p.caja(q[0],q[1],y,Y,q[2],q[3],c,.002)
    p.caja(-X,X,y,y+.04,.80,z1,'ladrillo refractario'); p.caja(-X,X,y+.04,Y-.02,z0-.02,z0-.0005,'ladrillo refractario')
    for q in((-X-.02,-X+m,z0,z1),(X-m,X+.02,z0,z1),(-X+m,X-m,z1-.045,z1),(-X+m,X-m,z0,z0+.045)): p.caja(q[0],q[1],Y-.03,d/2,q[2],q[3],a,.002)
    zc=op.get('cierre',.5); zt=z0+.045+(z1-z0-.09)*zc; p.caja(-X+m+.002,X-m-.002,Y-.012,Y+.004,z0+.046,zt,a,.002); p.caja(-.11,.11,Y+.004,Y+.007,z0+.10,z0+.125,'negro' if a=='acero' else 'acero',.001)
    for i in range(24): x=-X+.10+(2*X-.2)*i/23; p.vara((x,y+.08,1.02),(x,Y-.08,1.02),.005,.005,a,8)
    n=max(2,round(2*X/.34)); k=2*X/n; p.caja(-X,X,y+.05,Y-.02,.08,.74,'negro',.001)
    for q in((-X-.02,X+.02,.725,.75),(-X-.02,X+.02,.065,.09),(-X-.02,-X,.09,.725),(X,X+.02,.09,.725)): p.caja(q[0],q[1],Y-.015,d/2-.006,q[2],q[3],a,.001)
    for i in range(n): p.caja(-X+i*k+.003,-X+(i+1)*k-.003,Y-.018,d/2-.010,.093,.690,a,.002); p.caja(-X+i*k+.003,-X+(i+1)*k-.003,Y-.018,d/2-.004,.700,.722,a,.002)
def _parrilla(p,f,w,d,h,op):                                                    # built-in barbecue: brick-lined niche with a black hood, grill and wood store below
    if op.get('acero'): return _parrilla_a(p,f,w,d,h,op)
    y=-d/2; p.caja(-w/2+.07,w/2-.07,y,d/2,.70,.80,'piedra gris',.003); [p.caja(a,b,y,d/2-.02,0,h,'hormigon') for a,b in((-w/2,-w/2+.07),(w/2-.07,w/2))]; p.caja(-w/2+.07,w/2-.07,y,y+.03,.80,1.75,'ladrillo refractario'); p.caja(-w/2+.07,w/2-.07,y,y+.03,0,.70,'hormigon')
    p.caja(-w/2+.07,w/2-.07,y+.03,d/2-.01,1.62,h,'negro',.004); x0,x1=-w/2+.38,w/2-.14
    for i in range(26): x=x0+(x1-x0)*i/25; p.vara((x,y+.08,1.0),(x,d/2-.10,1.0),.005,.005,'acero',8)
    for yy in(y+.08,d/2-.10): p.vara((x0,yy,1.0),(x1,yy,1.0),.009,.009,'negro',10)
    for x in(x0,x1): p.vara((x,y+.08,1.0),(x,y+.08,1.62),.008,.008,'negro',10)
    r=random.Random(5)
    for i in range(9):
        for j in range(3): R=.045+r.random()*.02; x=-w/2+.16+i*(w-.30)/8; p.vara((x,y+.05,.07+j*.115),(x+r.uniform(-.01,.01),d/2-.08,.07+j*.115),R,R*.92,'corteza',12)

def _reposera_al(p,f,w,d,h,op):                                                 # powder-coated aluminium lounger: feet end and head end closed with thin horizontal slats, thick boxed cushion, back raised on a strut. The person looks at its front (+y)
    mt=op.get('marco','aluminio gris claro'); te=op.get('tela','lona arena'); t=.045; X,Y=w/2,d/2; z0,z1=.215,.27; g=math.radians(op.get('respaldo',38)); yb=-Y+d*.40
    for s in(-1,1):
        p.caja(*sorted((s*X,s*(X-t))),-Y,Y,z0,z1,mt,.003)
        for q in(-1,1): p.caja(*sorted((s*X,s*(X-t))),*sorted((q*Y,q*(Y-t))),0,z0,mt,.003)
        p.caja(*sorted((s*(X-t-.004),s*(X-t-.034))),yb-.02,Y-t,z0+.01,z1-.004,mt,.002)
    for q in(-1,1):
        p.caja(-X+t,X-t,*sorted((q*Y,q*(Y-t))),z0,z1,mt,.003)
        for i in range(5): z=.022+i*.039; p.caja(-X+t,X-t,*sorted((q*(Y-.008),q*(Y-t+.008))),z,z+.021,mt,.002)
    n=11; k=(Y-t-yb)/n
    for i in range(n): p.caja(-X+t,X-t,yb+i*k+.006,yb+(i+1)*k-.006,z1-.022,z1-.004,mt,.002)
    L=yb+Y-.02                                                                    # back: y along it, z out of it, towards the front
    R=lambda x,y,z:(x,yb-y*math.cos(g)+z*math.sin(g),z1-.02+y*math.sin(g)+z*math.cos(g))
    q=Pieza()
    for s in(-1,1): q.caja(*sorted((s*(X-t-.006),s*(X-t-.04))),0,L,-.012,.018,mt,.002)
    for i in range(8): q.caja(-X+t+.03,X-t-.03,.02+i*(L-.04)/8,.02+(i+1)*(L-.04)/8-.014,.0,.017,mt,.002)
    _mezcla(p,q,R)
    for s in(-1,1): _barra_r(p,R(s*(X-t-.05),L*.62,-.012),(s*(X-t-.05),-Y+.16,z0+.02),.018,.03,mt)
    e=.125; q=Pieza(); q.super(-X+.006,X-.006,0,L+.03,.020,.020+e,te,None,.022); _mezcla(p,q,R)
    a=math.tan(g/2)*e; p.super(-X+.006,X-.006,yb+a*.35,Y-.004,z1,z1+e,te,None,.022)
    for zz in(z1+.012,z1+e-.012): p.caja(-X+.003,X-.003,yb+a*.35+.02,Y-.001,zz-.0025,zz+.0025,te,.002)                              # piping
def _mezcla(p,q,R):
    b=len(p.V); p.V+=[tuple(R(*v)) for v in q.V]; N=[]
    for a in q.mats:
        if a not in p.mats: p.mats.append(a)
        N.append(p.mats.index(a))
    p.F+=[tuple(b+i for i in c)[::-1] for c in q.F]; p.I+=[N[i] for i in q.I]; p.S+=q.S
def _mesita_al(p,f,w,d,h,op):                                                    # low outdoor side table of the same family: slatted top on two closed frames
    mt=op.get('marco','aluminio gris claro'); t=.045; X,Y=w/2,d/2
    for s in(-1,1):
        p.caja(*sorted((s*X,s*(X-t))),-Y,Y,h-.05,h,mt,.003); p.caja(*sorted((s*X,s*(X-t))),-Y+t,Y-t,0,.03,mt,.003); p.caja(-X+t,X-t,*sorted((s*Y,s*(Y-t))),h-.05,h,mt,.003)
        for q in(-1,1): p.caja(*sorted((s*X,s*(X-t))),*sorted((q*Y,q*(Y-t))),0,h-.05,mt,.003)
    n=max(3,round((d-2*t)/.075)); k=(d-2*t)/n
    for i in range(n): p.caja(-X+t,X-t,-Y+t+i*k+.004,-Y+t+(i+1)*k-.004,h-.022,h-.003,mt,.002)
HACER={'reposera de aluminio':_reposera_al,'mesita de aluminio':_mesita_al,'sofa':_sofa,'silla tapizada':_silla,'butaca':_butaca,'banqueta':_banqueta,'silla wishbone':_wishbone,'mesa de comedor':_mesa,'mesa baja':_baja,'mesa redonda':_redonda,'mueble tv':_tv,'mesa de luz':_luz,'escritorio':_escritorio,
 'laptop':_laptop,'cama':_cama,'alacena':_alacena,'barra':_barra,'heladera':_heladera,'lavarropas':_lavarropas,'torre de hornos':_hornos,'nicho abierto':_nicho,'placard liso':_placard,'lampara cono':_cono,'lampara cesto':_cesto,'inodoro suspendido':_inodoro,'bidet suspendido':_bidet,'pulsador':_pulsador,'bacha':_bacha,
 'ducha':_ducha,'vestidor abierto':_vestidor,'reposera':reposera,'helecho':_planta('helecho'),'hoja grande':_planta('hoja grande'),'arbusto':_planta('arbusto'),'arbol fino':_planta('arbol fino'),'cantero':_cantero,
 'inodoro de pie':_inodoro_pie,'bidet de pie':_bidet_pie,'mesada de pared a pared':_mesada_pared,'tendedero plegable':_tendedero,'pileta de fibra':_pileta,'pantalla calada':_calada,'cortina':_cortina,
 'sofa modular':_modular,'puff modular':_puff,'sillon redondo':_redondo,'mesa ovalada':_ovalada,'mesa maciza':_maciza,'silla de cuero':_cuero,'banqueta de roble':_banq_roble,'isla de hormigon':_isla_h,'cocina de pared':_cocina,
 'cama tapizada':_cama_t,'respaldo curvo':_curvo,'mesa de luz tambor':_tambor,'lampara globo':_globo,'spot negro':_spot,'aplique exterior':_aplique,'cuentas':_cuentas,'cuadro':_cuadro,'parrilla':_parrilla,'mesa de exterior':_mesa_ext,'silla de exterior':_silla_ext,'farol de soga':_farol}
def construir(f,M,mat,props):
    global _mat
    d=f['datos']; op=d.get('op') or {}; _mat=mat; _cambia.clear(); _cambia.update(op.get('materiales',{})); p=Pieza(); q=dict(f,M=M); HACER.get(d['pieza'],_modelo)(p,q,*f['med'],op)
    if p.F: p.poner(f"Mueble {f['id']}",M,**{k:v for k,v in props.items() if k not in('clase','mueble')})
    if props.get('movil'):
        for o in bpy.data.objects:
            if o.get('mueble')==f['id']: o['movil']=props['movil']
