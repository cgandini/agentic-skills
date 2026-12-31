"""Split stone that turns a corner: one volume proud of the plaster, with the picture unrolled round the corner so the courses go on.
It is a finish, not a piece of the library: a project script calls it after modelo.construir().

    import modelo as m, piedra_esquina
    mat = m.Materiales(pl)
    piedra_esquina.poner('Mueble piedra', M, mat('piedra fachada'), frente=4.2, lado=1.5, alto=4.65,
                         z0=-.03, huecos_frente=[(1.0, 3.4, .93, 1.48)], huecos_lado=[(0, .8, .93, 1.48)])

Local axes of M: the origin is the corner of the finished wall. The front wall runs along +x and looks to -y; the side wall
runs along +y and looks to -x. M turns and places that corner (a mirrored corner: swap which face is "frente").
    frente, lado    length of the stone on each face, from the corner, metres
    z0, alto        bottom and top, metres
    espesor         how far it stands out of the plaster
    huecos_frente   openings as (from, to, z from, z to), "from" measured along the face from the corner
    huecos_lado     the same on the side face
"""
import bpy
from mathutils import Matrix
import modelo as m


def _paños(a, b, z0, z1, huecos):
    """Rectangles (from, to, z from, z to) that cover the face a..b, z0..z1 round its openings."""
    X = sorted({a, b, *(min(b, max(a, x)) for h in huecos for x in h[:2])})
    for p, q in zip(X, X[1:]):
        z = z0
        for h0, h1 in sorted((h[2], h[3]) for h in huecos if h[0] < q - 1e-6 and h[1] > p + 1e-6):
            if h0 > z + 1e-6:
                yield p, q, z, min(h0, z1)
            z = max(z, h1)
        if z1 > z + 1e-6:
            yield p, q, z, z1


def poner(nombre, M, material, frente, lado, alto, z0=0.0, espesor=.04, huecos_frente=(), huecos_lado=(), coleccion='Muebles'):
    e, V, F, U = espesor, [], [], []

    def caja(x0, x1, y0, y1, a, b, cara):
        """cara: which face of the corner, 'f' front or 'l' side; it decides how the picture is laid on each side of the box."""
        def uv(p, n):
            x, y, z = p
            if n == 'z':                                       # top and bottom: the courses fold over the edge
                return (x, z + y) if cara == 'f' else (-2 * e - y, z + x)
            if n == 'y':                                       # faces looking along y: the front, and the jambs of the side
                return (x, z)
            return (-2 * e - y, z)                             # faces looking along x: the side, and the jambs of the front
        for q, n in ((((x0, y1, a), (x0, y0, a), (x0, y0, b), (x0, y1, b)), 'x'), (((x1, y0, a), (x1, y1, a), (x1, y1, b), (x1, y0, b)), 'x'),
                     (((x0, y0, a), (x1, y0, a), (x1, y0, b), (x0, y0, b)), 'y'), (((x1, y1, a), (x0, y1, a), (x0, y1, b), (x1, y1, b)), 'y'),
                     (((x0, y0, b), (x1, y0, b), (x1, y1, b), (x0, y1, b)), 'z'), (((x0, y1, a), (x1, y1, a), (x1, y0, a), (x0, y0, a)), 'z')):
            k = len(V)
            V.extend(q)
            F.append((k, k + 1, k + 2, k + 3))
            U.extend(uv(p, n) for p in q)

    for p, q, a, b in _paños(0, frente, z0, alto, huecos_frente):
        caja(-e if p <= 1e-6 else p, q, -e, 0, a, b, 'f')      # the front slab takes the corner
    for p, q, a, b in _paños(0, lado, z0, alto, huecos_lado):
        caja(-e, 0, p, q, a, b, 'l')

    me = bpy.data.meshes.new(nombre)
    me.from_pydata(V, [], F)
    me.materials.append(material)
    capa = me.uv_layers.new(name='UVMap').data
    for i, c in enumerate(U):
        capa[i].uv = c
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    ob.matrix_world = M if M is not None else Matrix.Identity(4)
    ob['clase'], ob['mueble'] = 'mueble', nombre.replace('Mueble ', '')
    m.coleccion(coleccion).objects.link(ob)
    return ob
