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
import bpy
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
def abierto(p,w,d,h,mods):
    n=len(mods); a=w/n; e=.018; p.caja(-w/2,w/2,-d/2,-d/2+.012,0,h,'roble'); p.caja(-w/2,w/2,-d/2,d/2-.03,0,.06,'negro'); p.caja(-w/2,w/2,-d/2,d/2,h-e,h,'roble')
    for i in range(n+1): x=min(max(-w/2+i*a-e/2,-w/2),w/2-e); p.caja(x,x+e,-d/2,d/2,.0,h,'roble')
    for i,t in enumerate(mods):
        x0,x1=-w/2+i*a+e/2,-w/2+(i+1)*a-e/2; xm=(x0+x1)/2; est=lambda z: (p.caja(x0,x1,-d/2+.012,d/2-.012,z-e,z,'roble'),p.caja(x0+.02,x1-.02,d/2-.045,d/2-.035,z-e-.006,z-e,'luz calida',.001))
        y=.0
        if t in('largo','corto'):
            if t=='largo': cj=2; zb=.52
            else: cj=0; zb=.08
            for c in range(cj): z=.07+c*.22; p.caja(x0+.002,x1-.002,-d/2+.012,d/2-.004,z,z+.212,'roble',.002); p.caja(x0+.002,x1-.002,d/2-.012,d/2-.006,z+.212,z+.22,'negro',.001)
            p.caja(x0,x1,-d/2+.012,d/2-.006,zb-e,zb,'roble'); est(2.02); L=[1.96] if t=='largo' else [1.96,1.02]
            if t=='corto': est(1.07)
            for zr in L:
                p.vara((x0,0,zr),(x1,0,zr),.011,.011,'negro'); x=x0+.05; mt=Q.choice(TELAS); lg=(1.05 if t=='largo' else .74)
                while x<x1-.05:
                    if Q.random()<.45: mt=Q.choice(TELAS); lg=(Q.uniform(.95,1.28) if t=='largo' else Q.uniform(.68,.80))
                    if Q.random()>.07: prenda(p,x,zr,lg,min(.42,d-.03),mt)
                    x+=Q.uniform(.045,.062)
            if t=='largo': zapatos(p,xm-.28,.03,zb,'cuero'); zapatos(p,xm+.05,.03,zb,'camisa negra')
            for x in(xm-.24,xm+.24): canasto(p,x,0,2.02)
        else:
            Z={'estantes':(.36,.68,1.00,1.32,1.64,2.02),'zapatos':(.30,.54,.78,1.02,1.36,1.70,2.02),'carteras':(.40,.78,1.16,1.54,2.02)}[t]; z0=.06; p.caja(x0,x1,-d/2+.012,d/2-.006,.042,.06,'roble')
            for j,z in enumerate((.06,)+Z):
                if j: est(z)
                b=x1-x0; 
                if z>2: canasto(p,x0+b*.27,0,z); canasto(p,x0+b*.73,0,z); continue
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
def arbol(s,alto=6.5):                                                        # slim tree, light bark, airy crown
    r=random.Random(s); V=[];F=[]; puntas=[]
    def rama(p,d,l,rad,niv):
        P=[p.copy()]; n=7
        for i in range(n): d=(d+Vector((r.uniform(-.13,.13),r.uniform(-.13,.13),.05 if niv else r.uniform(-.02,.06)))).normalized(); p=p+d*l/n; P.append(p.copy())
        tubo(V,F,P,rad,rad*(.42 if niv else .30),8 if niv<1 else 5)
        if niv>=2: puntas.extend((q,niv) for q in P[1:])
        if niv<3:
            for i in range(9 if niv==0 else 5):
                t=(.36+.62*(i+r.random()*.5)/9) if niv==0 else .25+.7*i/5; k=min(n-1,int(t*n)); g=i*2.4+r.random(); lat=Vector((math.cos(g),math.sin(g),0)); inc=.85 if niv==0 else .6
                rama(P[k],(d*(1-inc*.45)+lat*inc+Vector((0,0,.35))).normalized(),l*(.40-.16*t if niv==0 else .52),rad*(.40-.18*t if niv==0 else .5),niv+1)
    rama(Vector((0,0,0)),Vector((r.uniform(-.05,.05),r.uniform(-.05,.05),1)).normalized(),alto*.92,.056,0); nt=len(F)
    for c,_ in puntas:
        for _ in range(9):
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
def _vestidor(p,f,w,d,h,op): abierto(p,w,d,h,op.get('modulos') or [('largo','corto','estantes','zapatos','carteras')[i%5] if d>=.45 else ('estantes','zapatos','carteras')[i%3] for i in range(max(1,round(w/1.0)))])
def _planta(cual):
    def fn(p,f,w,d,h,op):                                                       # scaled as a whole to the width asked for (trees: to the height)
        s=op.get('semilla',sum(map(ord,f['id']))%7); k=(cual,s,str(sorted(_cambia.items()))); me=_C[k]=_C.get(k) or {'helecho':helecho,'hoja grande':filodendro,'arbusto':arbusto,'arbol fino':lambda s:arbol(s,6.5)}[cual](s); V=[v.co for v in me.vertices]
        e=h/max(v.z for v in V) if cual=='arbol fino' else w/max(max(v.x for v in V)-min(v.x for v in V),.01)
        ob=bpy.data.objects.new('Mueble mata '+f['id'] if cual!='arbol fino' else 'Mueble arbol '+f['id'],me); ob.matrix_world=f['M']@Matrix.Rotation(s*1.3,4,'Z')@Matrix.Scale(e,4); ob['clase']='mueble'; ob['mueble']=f['id']; m.coleccion('Muebles').objects.link(ob)
    return fn
def _cantero(p,f,w,d,h,op):                                                     # concrete planter with its plants; "plantas": which ones, in order
    e=.10; [p.caja(*q,0,h,'hormigon',.006) for q in((-w/2,w/2,-d/2,-d/2+e),(-w/2,w/2,d/2-e,d/2),(-w/2,-w/2+e,-d/2+e,d/2-e),(w/2-e,w/2,-d/2+e,d/2-e))]; p.caja(-w/2+e,w/2-e,-d/2+e,d/2-e,0,h-.05,'tierra')
    L=op.get('plantas',['hoja grande','helecho','arbusto']); n=max(1,round((w-.2)/.55)); r=random.Random(w*7+d)
    for i in range(n):
        q=dict(f,id=f"{f['id']} {i+1}",M=f['M']@Matrix.Translation((-w/2+.1+(i+.5)*(w-.2)/n,r.uniform(-.1,.1)*d,h-.06))); k=L[i%len(L)]; _planta(k)(None,q,{'helecho':.95,'hoja grande':.95,'arbusto':.55}.get(k,.8)*r.uniform(.9,1.1),0,0,{'semilla':i%4})
HACER={'sofa':_sofa,'silla tapizada':_silla,'butaca':_butaca,'banqueta':_banqueta,'silla wishbone':_wishbone,'mesa de comedor':_mesa,'mesa baja':_baja,'mesa redonda':_redonda,'mueble tv':_tv,'mesa de luz':_luz,'escritorio':_escritorio,
 'laptop':_laptop,'cama':_cama,'alacena':_alacena,'barra':_barra,'heladera':_heladera,'lavarropas':_lavarropas,'torre de hornos':_hornos,'nicho abierto':_nicho,'placard liso':_placard,'lampara cono':_cono,'lampara cesto':_cesto,'inodoro suspendido':_inodoro,'bidet suspendido':_bidet,'pulsador':_pulsador,'bacha':_bacha,
 'ducha':_ducha,'vestidor abierto':_vestidor,'reposera':reposera,'helecho':_planta('helecho'),'hoja grande':_planta('hoja grande'),'arbusto':_planta('arbusto'),'arbol fino':_planta('arbol fino'),'cantero':_cantero}
def construir(f,M,mat,props):
    global _mat
    d=f['datos']; op=d.get('op') or {}; _mat=mat; _cambia.clear(); _cambia.update(op.get('materiales',{})); p=Pieza(); q=dict(f,M=M); HACER.get(d['pieza'],_modelo)(p,q,*f['med'],op)
    if p.F: p.poner(f"Mueble {f['id']}",M,**{k:v for k,v in props.items() if k not in('clase','mueble')})
    if props.get('movil'):
        for o in bpy.data.objects:
            if o.get('mueble')==f['id']: o['movil']=props['movil']
