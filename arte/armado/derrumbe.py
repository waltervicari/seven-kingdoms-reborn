"""Derrumbe de un edificio hecho de piezas: cuerpos rígidos de Blender, pegados entre sí con uniones que se rompen.

Todas las piezas están pegadas a las que tocan. El guion dice qué cede y cuándo; lo demás lo hacen el peso y los golpes: la
torre se vuelca hacia donde le falta la base, arrastra lo que tiene pegado, se parte al chocar y rompe lo que agarra abajo.
Lo que se guarda es, por cuerpo, cuánto se corrió y cuánto giró en los cuadros que hacen falta: una textura que el sombreador lee.

Se simula a escala 10: Bullet deja un margen fijo alrededor de cada cuerpo y con piezas de centímetros sería más grande que
la pieza. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import collections
import heapq
import math
import random
import time

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

from .piezas import ADORNO, FALDON, PARED, PIEDRA, POSTE, TECHO, VIGA, godot

V = Vector
ARRIBA = V((0, 0, 1))
VERSION = 5           # subirlo si cambia la simulación: lo guardado en .sk/obra deja de valer
ESC = 10.0
CPS = 24              # cuadros simulados por segundo. Cuáles se guardan, en comprimir()
PASOS = 14            # pasos de la física por cuadro
G = 3.9               # casilleros por segundo al cuadrado: algo menos que lo real a esta escala, para que pese
TOLERA = .003         # casilleros: cuánto se puede apartar lo guardado de lo simulado. Con la cámara lo más cerca que va, menos de un píxel
ANCHO = 1024          # puntos por renglón de la textura: PZ_ANCHO, en piezas.gdshaderinc
RAPIDO = (2.4, 1.3)   # casilleros por segundo: de costado y para arriba
DENSIDAD = {"piedra": 2.4, "revoque": 1.6, "madera": .7, "teja": 1.5, "metal": 5.0, "tela": .3, "tierra": 1.5, "hueco": .1, "planta": .1, "hueso": 1.5, "barro": 1.7, "nieve": .5, "cuero": .9}
# cuánto aguanta una unión, en veces el peso de la pieza más pesada de las dos
AGUANTE = {"piedra": 130.0, "revoque": 50.0, "madera": 420.0, "teja": 70.0, "metal": 400.0, "tela": 200.0, "tierra": 10.0, "hueso": 260.0, "barro": 60.0, "nieve": 35.0, "cuero": 220.0}


def agrupar(ed, minimo=2.2e-4, tejas=(.24, .17)):
    """Junta piezas en cuerpos: las tejas de a tres o cuatro, y lo muy chico con la vecina más grande. Numera p.cuerpo."""
    toca = ed.toca
    vol = {}
    for p in ed.piezas:
        fino = max(p.fino, ed.grueso(p) if p.hoja else .012)
        vol[p.id] = p.largo * max(p.ancho, .01) * fino
    padre = list(range(len(ed.piezas)))

    def raiz(a):
        while padre[a] != a:
            padre[a] = padre[padre[a]]
            a = padre[a]
        return a
    paquetes = collections.defaultdict(list)
    for p in ed.piezas:
        if p.rango == TECHO and p.n.length > .5:
            n = p.n
            h = V((-n.y, n.x, 0)).normalized() if V((n.x, n.y, 0)).length > .05 else V((1, 0, 0))
            f = math.floor(p.c.z / tejas[1] / max(.3, math.hypot(n.x, n.y)))
            paquetes[p.parte, round(math.atan2(n.y, n.x) / .5), f, math.floor(p.c.dot(h) / tejas[0] + .5 * (f % 2))].append(p.id)
    for ids in paquetes.values():
        for k in ids[1:]:
            padre[raiz(k)] = raiz(ids[0])
    for p in sorted(ed.piezas, key=lambda p: vol[p.id]):
        if p.mat in ("hueco", "planta", "tierra") or p.rango == TECHO and p.n.length > .5:
            continue
        if vol[p.id] < minimo or p.fino < .034 and p.mat == "piedra" and not p.hoja:
            v = [k for k in toca[p.id] if ed.piezas[k].mat not in ("hueco", "planta", "tierra") and vol[k] > vol[p.id]]
            if v:
                k = max(v, key=lambda k: vol[k] - 9 * toca[p.id][k] * vol[k])
                padre[raiz(p.id)] = raiz(k)
    # lo que está metido adentro de otra (el esquinero en su pared, la piedra que asoma) cae con ella
    tam = {}
    for p in ed.piezas:
        r = raiz(p.id)
        a = tam.setdefault(r, [V(p.lo), V(p.hi)])
        for e in range(3):
            a[0][e], a[1][e] = min(a[0][e], p.lo[e]), max(a[1][e], p.hi[e])
    for p in sorted(ed.piezas, key=lambda p: vol[p.id]):
        if p.rango != PIEDRA or p.mat == "tierra":
            continue
        for k, d in sorted(toca[p.id].items(), key=lambda e: e[1]):
            q = ed.piezas[k]
            if q.rango != PIEDRA or q.mat == "tierra" or d > .004 or q.parte != p.parte:
                continue
            e = ed.grueso(q) * .6 if q.hoja else 0
            if all(q.lo[i] - e - .01 < p.c[i] < q.hi[i] + e + .01 for i in range(3)):
                a, b = raiz(p.id), raiz(k)
                if a == b:
                    break
                lo = V([min(tam[a][0][i], tam[b][0][i]) for i in range(3)])
                hi = V([max(tam[a][1][i], tam[b][1][i]) for i in range(3)])
                if max(hi - lo) < .34:
                    padre[a] = b
                    tam[b] = [lo, hi]
                    break
    num = {}
    cuerpos = []
    for p in ed.piezas:
        if p.mat in ("hueco", "planta"):
            p.cuerpo = -1
            continue
        r = raiz(p.id)
        if r not in num:
            num[r] = len(cuerpos)
            cuerpos.append([])
        p.cuerpo = num[r]
        cuerpos[num[r]].append(p)
    ed.cuerpos = cuerpos
    return cuerpos


def _forma(ed, ps, achica=.86):
    """Puntos de la forma de choque: el contorno convexo de las piezas, un poco más chico, para que al soltarse no se empujen."""
    m = ed.m
    q = []
    for p in ps:
        ids = {tuple(round(e, 4) for e in m.P[i]): i for i in p.ids}.values()
        e = ed.grueso(p) if p.hoja and p.mat != "teja" else .016 if p.n.length > .5 else 0
        for i in ids:
            q.append(m.P[i])
            if e:
                q.append(m.P[i] - p.n * e)
        if p.fondo:
            q.append(p.fondo)
    lo = V([min(p[e] for p in q) for e in range(3)])
    hi = V([max(p[e] for p in q) for e in range(3)])
    c = sum(q, V((0, 0, 0))) / len(q)
    c = (c + (lo + hi) / 2) / 2
    pts = [(p - c) * achica * ESC for p in q]
    bm_v = np.array([tuple(p) for p in pts])
    # nunca más fino que un dedo: Bullet se lleva mal con las láminas
    for e in range(3):
        if np.ptp(bm_v[:, e]) < .12:
            bm_v = np.concatenate([bm_v + np.eye(3)[e] * .06, bm_v - np.eye(3)[e] * .06])
    return c, bm_v


def _casco(nombre, pts):
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in np.unique(np.round(pts, 4), axis=0)]
    r = bmesh.ops.convex_hull(bm, input=vs)
    sobra = [v for v in r["geom_interior"] + r["geom_unused"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.delete(bm, geom=list(set(sobra)), context='VERTS')
    vol = bm.calc_volume(signed=False)
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    return me, vol


def _acostar(P):
    """El giro más corto que deja acostado algo chato o largo: lo más fino, para arriba. Lo que es parejo queda como está."""
    q = P - P.mean(0)
    w, v = np.linalg.eigh(q.T @ q / len(q))
    if w[0] > .25 * w[1]:
        if w[1] > .25 * w[2]:
            return Quaternion()
        largo = V(v[:, 2])                         # un palo: el largo, al ras
        return largo.rotation_difference(V((largo.x, largo.y, 0)).normalized()) if V((largo.x, largo.y)).length > .05 else Quaternion((1, 0, 0), math.pi / 2)
    n = V(v[:, 0])
    return n.rotation_difference(ARRIBA if n.z >= 0 else -ARRIBA)


class Ruina:
    """Cómo quedó todo, para saber qué está apoyado en qué. de = {cuál: (puntos, triángulos)}, en casilleros y con z para arriba."""

    def __init__(s, de, piso=0.0, tol=.04):
        s.piso, s.tol = piso, tol
        s.P, s.T, s.Q, s.arbol = {}, {}, {}, {}
        for k, (P, T) in de.items():
            s.poner(k, P, T)

    def poner(s, k, P, T):
        s.P[k], s.T[k] = P, T
        t = np.array(T)
        lados = [(P[t[:, a]] + P[t[:, b]]) / 2 for a, b in ((0, 1), (1, 2), (2, 0))]
        s.Q[k] = np.unique(np.round(np.concatenate([P, P[t].mean(1), *lados]), 3), axis=0)
        s.arbol[k] = BVHTree.FromPolygons(P.tolist(), T, all_triangles=True)

    def _toca(s, a, b):
        """A qué altura se tocan, lo más abajo; None si no."""
        z = []
        for i, j in ((a, b), (b, a)):
            q = s.Q[i]
            q = q[np.all(q > s.P[j].min(0) - s.tol, axis=1) & np.all(q < s.P[j].max(0) + s.tol, axis=1)]
            z += [p[2] for p in q.tolist() if s.arbol[j].find_nearest(p, s.tol)[0] is not None]
        if not z:
            z = [float(max(s.P[a][list(s.T[a][i])][:, 2].min(), s.P[b][list(s.T[b][j])][:, 2].min())) for i, j in s.arbol[a].overlap(s.arbol[b])]
        return min(z) if z else None

    def sueltos(s, firmes=()):
        """{cuál: a qué altura del piso está su punto más bajo} de lo que no se apoya en nada que llegue al piso. Lo que toca sólo por arriba de su medio cuelga: no cuenta."""
        ks = list(s.P)
        lo, hi = np.array([s.P[k].min(0) for k in ks]) - s.tol, np.array([s.P[k].max(0) for k in ks]) + s.tol
        medio = (lo + hi)[:, 2] / 2
        lleva = collections.defaultdict(list)
        for a in range(len(ks)):
            for b in np.nonzero(np.all(lo[a + 1:] < hi[a], axis=1) & np.all(hi[a + 1:] > lo[a], axis=1))[0] + a + 1:
                z = s._toca(ks[a], ks[b])
                if z is not None:
                    if z < medio[a] + .02:
                        lleva[b].append(a)
                    if z < medio[b] + .02:
                        lleva[a].append(b)
        cola = [a for a in range(len(ks)) if lo[a, 2] < s.piso or ks[a] in firmes]
        ya = set(cola)
        while cola:
            for b in lleva[cola.pop()]:
                if b not in ya:
                    ya.add(b)
                    cola.append(b)
        return {ks[a]: float(lo[a, 2] + s.tol - s.piso) for a in range(len(ks)) if a not in ya}

    def cuanto_baja(s, P, T, en):
        """Cuánto cae derecho eso hasta tocar el piso o alguno de esos."""
        s.poner(None, P, T)
        Q, arbol = s.Q.pop(None), s.arbol.pop(None)
        s.P.pop(None), s.T.pop(None)
        lo, hi = P.min(0), P.max(0)
        d = float(lo[2]) - s.piso
        for k in en:
            a, b = s.P[k].min(0), s.P[k].max(0)
            if a[0] > hi[0] or a[1] > hi[1] or b[0] < lo[0] or b[1] < lo[1] or a[2] > hi[2]:
                continue
            if s.arbol[k].overlap(arbol):
                return 0.0
            for q, otro, abajo in ((Q, s.arbol[k], -1), (s.Q[k], arbol, 1)):
                for p in q.tolist():
                    if (e := otro.ray_cast(p, (0, 0, abajo))[3]) is not None:
                        d = min(d, e)
        return max(0.0, d)


class Derrumbe:
    def __init__(s, ed, dura=4.0, piso_firme=.10, hasta=None, corral=None, tolera=False, agua=None, apoya=False):
        """hasta = sólo lo que ya está con ese avance: para el derrumbe de una obra que recién empieza. corral = (este y oeste, sur y norte): hasta dónde
        puede rodar una piedra o una teja, desde el medio. Lo largo (un poste, una tabla) lo cruza: apoyado en una pared que no se ve, se notaría. tolera = un «voltea» que no
        encuentra su palo avisa y no corta: en una variante puede ser una columna de tambores. agua = a qué altura está, si lo que cae cae al agua: los golpes
        son de donde la cruza. apoya = al final, nada queda en el aire: ver _apoyar()."""
        s.apoya = apoya
        s.agua, piso_firme = agua, piso_firme + ed.piso
        s.tolera = tolera
        s.ed, s.dura, s.hasta, s.corral = ed, dura, hasta, corral
        s.cuadros = round(dura * CPS) + 1
        s.cuerpos = getattr(ed, "cuerpos", None) or agrupar(ed)
        s.firmes = {k for k, ps in enumerate(s.cuerpos) if max(p.hi.z for p in ps) < piso_firme or
                    all(p.rango == PIEDRA for p in ps) and max(p.c.z for p in ps) < piso_firme or all(p.mat == "tierra" for p in ps)}      # una loma no se cae
        s.golpes = []
        s.estan = [hasta is None or s.turno(k) <= hasta for k in range(len(s.cuerpos))]

    def centros(s):
        s.centro, s.masa = [], []
        for ps in s.cuerpos:
            c, pts = _forma(s.ed, ps)
            s.centro.append(c)
            e = np.ptp(pts, axis=0)
            s.masa.append(float(e.prod()) * .7)

    def armar(s, semilla=1):
        """Escena nueva con todos los cuerpos en su lugar y pegados."""
        r = random.Random(semilla)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        esc = bpy.context.scene
        esc.render.fps = CPS
        esc.frame_start, esc.frame_end = 1, s.cuadros + 1
        esc.gravity = (0, 0, -G * ESC)
        bpy.ops.rigidbody.world_add()
        rw = esc.rigidbody_world
        rw.substeps_per_frame, rw.solver_iterations, rw.use_split_impulse = PASOS, 24, True
        rw.point_cache.frame_start, rw.point_cache.frame_end = 1, s.cuadros + 1
        rw.collection = bpy.data.collections.new("cuerpos")
        rw.constraints = bpy.data.collections.new("uniones")
        s.obs, s.centro, s.masa = [], [], []
        for k, ps in enumerate(s.cuerpos):
            c, pts = _forma(s.ed, ps)
            me, vol = _casco(f"c{k}", pts)
            ob = bpy.data.objects.new(f"c{k}", me)
            ob.location = c * ESC
            ob.rotation_mode = 'QUATERNION'
            esc.collection.objects.link(ob)
            s.obs.append(ob)
            s.centro.append(c)
            mat = collections.Counter(p.mat for p in ps).most_common(1)[0][0]
            s.masa.append(max(.02, vol * DENSIDAD[mat]))
        me = bpy.data.meshes.new("piso")
        me.from_pydata([(x, y, z) for z in (3, -3) for x, y in ((-90, -90), (90, -90), (90, 90), (-90, 90))], [],
                       [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
        piso = bpy.data.objects.new("piso", me)
        piso.location.z = -3 + s.ed.piso * ESC       # la caja de choque va centrada en el origen del objeto
        esc.collection.objects.link(piso)
        cercos = []
        for lado in range(8) if s.corral else ():        # ocho tablas en ronda: contra un cuadrado, los escombros harían un cuadrado
            a = lado * math.pi / 4
            lejos = 1 / math.hypot(math.cos(a) / s.corral[0], math.sin(a) / s.corral[1]) * (1.12 if lado % 2 else 1)
            me = bpy.data.meshes.new(f"cerco{lado}")
            me.from_pydata([(x * ESC, y * ESC, z * ESC) for z in (6, -6) for x, y in ((-1, -2), (1, -2), (1, 2), (-1, 2))], [],
                           [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
            c = bpy.data.objects.new(f"cerco{lado}", me)
            c.location, c.rotation_euler.z = V((math.cos(a), math.sin(a), 0)) * (lejos + 1) * ESC, a
            esc.collection.objects.link(c)
            cercos.append(c)
        for ob in [ob for ob, si in zip(s.obs, s.estan) if si] + [piso] + cercos:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = piso
        bpy.ops.rigidbody.objects_add(type='ACTIVE')
        for k, ob in enumerate(s.obs):
            if not s.estan[k]:
                continue
            b = ob.rigid_body
            b.collision_shape, b.use_margin, b.collision_margin = 'CONVEX_HULL', True, .02
            b.mass, b.friction, b.restitution = s.masa[k], .85, .04
            b.linear_damping, b.angular_damping = .05, .22
            b.use_deactivation, b.use_start_deactivated = True, True
            b.deactivate_linear_velocity, b.deactivate_angular_velocity = .5, .6
            if k in s.firmes:
                b.type = 'PASSIVE'
        b = piso.rigid_body
        b.type, b.collision_shape, b.friction, b.restitution = 'PASSIVE', 'BOX', 1.0, .02
        if cercos:
            # los del cerco van en otra capa: chocan con lo corto, que está en las dos
            for c in cercos:
                b = c.rigid_body
                b.type, b.collision_shape, b.friction, b.restitution = 'PASSIVE', 'BOX', .1, 0
                b.collision_collections = [i == 1 for i in range(20)]
            largos = s.radios()
            for k, ob in enumerate(s.obs):
                if s.estan[k] and largos[k] < .20:
                    ob.rigid_body.collision_collections = [i < 2 for i in range(20)]
        # las uniones
        pares = {}
        ed = s.ed
        for p in ed.piezas:
            for v, d in ed.toca[p.id].items():
                a, b = p.cuerpo, ed.piezas[v].cuerpo
                if a >= 0 and b >= 0 and a < b and not (a in s.firmes and b in s.firmes) and s.estan[a] and s.estan[b]:
                    pares[a, b] = min(d, pares.get((a, b), 9))
        s.uniones, nunca = [], []
        for ob in bpy.context.selected_objects:
            ob.select_set(False)

        def vacio(nombre, a, b):
            e = bpy.data.objects.new(f"{nombre}{a}_{b}", None)
            e.location = (s.obs[a].location + s.obs[b].location) / 2
            esc.collection.objects.link(e)
            rw.constraints.objects.link(e)
            return e, a, b
        for a, b in pares:
            s.uniones.append(vacio("u", a, b))
        # las que están encajadas una en otra no se chocan nunca: al soltarse saltarían. Se mira la forma de choque, que es convexa
        # y ocupa más que la pieza: también pasa entre piezas que no se tocan
        n = len(s.obs)
        q = [np.array([tuple(v.co + ob.location) for v in ob.data.vertices]) for ob in s.obs]
        lo, hi = np.array([e.min(0) for e in q]), np.array([e.max(0) for e in q])
        arbol = [BVHTree.FromPolygons(e.tolist(), [tuple(f.vertices) for f in ob.data.polygons]) for e, ob in zip(q, s.obs)]
        for a in range(n):
            for b in (np.nonzero(np.all(lo[a + 1:] < hi[a], axis=1) & np.all(hi[a + 1:] > lo[a], axis=1))[0] + a + 1).tolist():
                if not (a in s.firmes and b in s.firmes) and s.estan[a] and s.estan[b] and (arbol[a].overlap(arbol[b]) or s._adentro(q[a], q[b])):
                    nunca.append(vacio("n", a, b))
        bpy.context.view_layer.update()
        # el tipo de unión lo pone Blender la primera vez que ve el vacío en la colección
        for e, a, b in s.uniones + nunca:
            if e.rigid_body_constraint is None:
                bpy.context.view_layer.objects.active = e
                e.select_set(True)
                bpy.ops.rigidbody.constraint_add(type='FIXED')
                e.select_set(False)
        for e, a, b in nunca:
            c = e.rigid_body_constraint
            c.type, c.object1, c.object2, c.disable_collisions = 'GENERIC', s.obs[a], s.obs[b], True
        dt = 1 / CPS / PASOS
        s.lugar_u, s.aguante = [], []
        for e, a, b in s.uniones:
            c = e.rigid_body_constraint
            c.type = 'FIXED'
            c.object1, c.object2 = s.obs[a], s.obs[b]
            c.disable_collisions = True
            c.use_breaking = True
            mats = [s.cuerpos[k][0].mat for k in (a, b)]
            techo = any(s.cuerpos[k][0].rango == TECHO for k in (a, b))
            q = min(AGUANTE.get(mm, 10) for mm in mats) * (.8 if techo else 1)
            c.breaking_threshold = q * max(s.masa[a], s.masa[b]) * G * ESC * dt * r.uniform(.6, 1.5)
            s.aguante.append(c.breaking_threshold)
            s.lugar_u.append(e.location / ESC)
        print(f"  derrumbe: {len(s.cuerpos)} cuerpos ({len(s.firmes)} fijos), {len(s.uniones)} uniones, {len(nunca)} encajadas", flush=True)
        return s

    @staticmethod
    def _adentro(a, b):
        """Una entera adentro de la caja de la otra: las mallas no se cortan, pero están encajadas."""
        c, d = (a, b) if np.ptp(a, axis=0).prod() < np.ptp(b, axis=0).prod() else (b, a)
        return bool(np.all(c.mean(0) > d.min(0)) and np.all(c.mean(0) < d.max(0)))

    def _entre(s, partes):
        """Por cada unión, si es entre dos cuerpos de esas partes."""
        es = np.array([bool(ps[0].parte) and (ps[0].parte in partes or ps[0].parte[0] in partes) for ps in s.cuerpos])
        return np.array([es[a] and es[b] for _, a, b in s.uniones], bool)

    def _palo(s, parte, donde):
        """De los cuerpos más altos que un casillero de esa parte, el que tiene el pie más cerca de 'donde': (cuál, su pie)."""
        P, mejor = s.ed.m.P, None
        for k, ps in enumerate(s.cuerpos):
            altos = [p for p in ps if parte in (p.parte, p.parte and p.parte[0], p.junta) and p.hi.z - p.lo.z > 1]
            if altos:
                q = [P[i] for p in altos for i in p.ids]
                lo = min(p.z for p in q)
                q = [p for p in q if p.z < lo + .10]
                pie = sum(q, V((0, 0, 0))) / len(q)
                d = math.hypot(pie.x - donde[0], pie.y - donde[1])
                if mejor is None or d < mejor[0]:
                    mejor = d, k, V((pie.x, pie.y, lo))
        if mejor is None and s.tolera:
            print(f"  OJO, voltea: en «{parte}» no hay ningún palo de más de un casillero; cae solo", flush=True)
            return None, None
        if mejor is None:
            raise SystemExit(f"voltea: en «{parte}» no hay ningún palo de más de un casillero")
        return mejor[1:]

    def correr(s, guion, semilla=1):
        """guion = lista de (segundo, qué, datos):
             "corta"   donde, radio  |  caja=((x, y, z), (x, y, z))     rompe las uniones de esa zona
             "separa"  parte, de                  esa parte del edificio se suelta de esas otras (si no, las vecinas la sostienen)
             "afloja"  donde, velocidad, hasta    desde ahí, una onda deja las uniones flojas (hasta = qué parte aguantan todavía); con 'alcance', sólo hasta ahí,
                       y con 'salvo', menos las de esas partes entre sí: un muro que tiene que quedar en pie
             "revienta" caja, desde, lejos, dura  lo de esa caja sale despedido hacia afuera de 'desde' y deja el hueco: es lo que hace que lo de arriba se vuelque
             "empuja"  donde, fuerza, alcance, dura       un soplo desde ese punto, para que lo cortado haga lugar
             "suelta"  altura, en, salvo          rompe todo lo que siga pegado por encima de esa altura, a lo largo de 'en' segundos. 'salvo', ídem
             "voltea"  parte, donde, hacia, dura, angulo, con      un palo parado (una lanza, un poste) se inclina sobre su pie hacia ese lado, cada vez más rápido, y desde
                       ahí cae solo. donde = (x, y): de los cuerpos altos de esa parte, o de esa junta, el que tenga el pie más cerca
             "hunde"   parte, baja, dura, hacia, angulo       lo que no se cae (una loma, el corazón de un cerro) se hunde bajo lo que tiene encima, y de paso se ladea
           Devuelve (cuadros, cuerpos, 7): corrimiento y cuaternión, en ejes de Blender."""
        s.armar(semilla)
        r = random.Random(semilla * 7 + 1)
        esc = bpy.context.scene
        for t, que, d in guion:
            if que == "empuja":
                e = bpy.data.objects.new("soplo", None)
                e.location = V(d["donde"]) * ESC
                esc.collection.objects.link(e)
                bpy.context.view_layer.objects.active = e
                e.select_set(True)
                bpy.ops.object.forcefield_toggle()
                f = e.field
                f.type, f.use_max_distance, f.distance_max, f.falloff_power = 'FORCE', True, d["alcance"] * ESC, 0
                f.strength = 0
                for q, v in ((t, 0), (t + .04, d["fuerza"]), (t + d.get("dura", .15), d["fuerza"]), (t + d.get("dura", .15) + .04, 0)):
                    f.strength = v
                    f.keyframe_insert("strength", frame=max(1, 1 + q * CPS))
                e.select_set(False)
        U = np.array([tuple(p) for p in s.lugar_u])
        floja = np.full(len(s.uniones), 1e9)       # a qué segundo se afloja cada una
        hasta = np.ones(len(s.uniones))
        cortes, sale, volteados, hunden = [], {}, {}, {}
        for t, que, d in guion:
            if que == "voltea":
                k, pie = s._palo(d["parte"], d["donde"])
                if k is None:
                    continue
                h = V((*d["hacia"], 0)).normalized()
                volteados[k] = (t, t + d.get("dura", .7), pie, ARRIBA.cross(h), d.get("angulo", .32))
                if d.get("con"):               # lo que lleva puesto: su punta de hierro. Suelta de golpe y sin que nada la toque, se quedaba en el aire
                    for _, a, b in s.uniones:
                        o = b if a == k else a if b == k else None
                        if o is not None and o not in s.firmes and any(p.parte and p.parte[0] in d["con"] for p in s.cuerpos[o]):
                            volteados[o] = volteados[k]
                            cortes.append((t, np.array([i for i, (_, a2, b2) in enumerate(s.uniones) if o in (a2, b2)], dtype=int)))
                cortes.append((t, np.array([i for i, (_, a, b) in enumerate(s.uniones) if k in (a, b)], dtype=int)))
            elif que == "hunde":
                ks = [k for k in s.firmes if any(d["parte"] in (p.parte, p.parte and p.parte[0], p.junta) for p in s.cuerpos[k])]
                if not ks:
                    print(f"  OJO, hunde: no hay nada firme que se llame «{d['parte']}»", flush=True)
                for k in ks:
                    if s.estan[k]:
                        h = V((*d.get("hacia", (0, -1)), 0)).normalized()
                        hunden[k] = (t, d.get("dura", 1.5), d["baja"], ARRIBA.cross(h), d.get("angulo", 0))
                        s.obs[k].rigid_body.kinematic = True
            elif que == "revienta":
                lo, hi, o = V(d["caja"][0]), V(d["caja"][1]), V(d["desde"])
                fuera = [k for k, c in enumerate(s.centro) if all(lo[e] <= c[e] <= hi[e] for e in range(3)) and k not in s.firmes and s.estan[k]]
                for k in fuera:
                    v = V((s.centro[k].x - o.x, s.centro[k].y - o.y, 0))
                    v = (v.normalized() if v.length > .01 else V((1, 0, 0))) + V((r.uniform(-.35, .35), r.uniform(-.35, .35), r.uniform(-.05, .25)))
                    ini = t + r.uniform(0, .08)
                    sale[k] = (ini, ini + d.get("dura", .26) * r.uniform(.8, 1.2), v * d.get("lejos", .4) * r.uniform(.7, 1.25), V((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * 1.6)
                q = set(fuera)
                cortes.append((t, np.array([i for i, (_, a, b) in enumerate(s.uniones) if a in q or b in q], dtype=int)))
            elif que == "corta":
                if "caja" in d:
                    k = np.nonzero(np.all((U >= np.array(d["caja"][0])) & (U <= np.array(d["caja"][1])), axis=1))[0]
                else:
                    k = np.nonzero(np.linalg.norm(U - np.array(d["donde"]), axis=1) < d["radio"])[0]
                cortes.append((t, k))
            elif que == "separa":
                es = lambda n: {k for k, ps in enumerate(s.cuerpos) if ps[0].parte and n in (ps[0].parte, ps[0].parte[0])}
                una, otras = es(d["parte"]), set().union(*(es(n) for n in d["de"]))
                cortes.append((t, np.array([i for i, (_, a, b) in enumerate(s.uniones) if a in una and b in otras or b in una and a in otras], dtype=int)))
            elif que == "suelta":
                k = np.nonzero(U[:, 2] > d["altura"])[0]
                k = k[~s._entre(d.get("salvo", ()))[k]]
                cortes += [(t + r.uniform(0, d.get("en", .5)), np.array([q])) for q in k]
            elif que == "afloja":
                q = t + np.linalg.norm(U - np.array(d["donde"]), axis=1) / d["velocidad"] + np.array([r.uniform(-.12, .12) for _ in U])
                cambia = (q < floja) & (np.linalg.norm(U - np.array(d["donde"]), axis=1) < d.get("alcance", 99)) & ~s._entre(d.get("salvo", ()))
                floja[cambia], hasta[cambia] = q[cambia], d["hasta"]
        cortes.sort(key=lambda e: e[0])
        palos = set(volteados)
        M = np.zeros((s.cuadros, len(s.obs), 7), dtype=np.float64)
        t0, frenados = time.time(), {}
        for f in range(s.cuadros):
            t = f / CPS
            while cortes and cortes[0][0] <= t:
                for k in cortes.pop(0)[1].tolist():
                    s.uniones[k][0].rigid_body_constraint.enabled = False
            for k in np.nonzero((floja <= t) & (hasta < 1))[0].tolist():
                s.uniones[k][0].rigid_body_constraint.breaking_threshold = s.aguante[k] * hasta[k]
                hasta[k] = 1
            for k, (ini, fin, v, g) in list(sale.items()):
                ob, b = s.obs[k], s.obs[k].rigid_body
                if t < ini:
                    continue
                if t > fin:
                    b.kinematic = False        # sigue con la velocidad que traía
                    del sale[k]
                    continue
                b.kinematic = True
                e = (t - ini) / (fin - ini)
                e = e * (.55 + .45 * e)        # sale acelerando
                ob.location = (s.centro[k] + v * e) * ESC
                ob.rotation_quaternion = Quaternion(g, g.length * e) if g.length > 0 else Quaternion()
            for k, (ini, fin, pie, eje, ang) in list(volteados.items()):
                ob, b = s.obs[k], s.obs[k].rigid_body
                if t < ini:
                    continue
                if t > fin + 1.1:              # ya está abajo: que se quede. Con el cabo afuera del muro, cualquier piedra la haría saltar como una palanca
                    b.linear_damping, b.angular_damping = .80, .85
                    del volteados[k]
                    continue
                if t > fin:
                    b.kinematic = False
                    continue
                b.kinematic = True
                q = Quaternion(eje, ang * ((t - ini) / (fin - ini)) ** 2)
                ob.location = (pie + q @ (s.centro[k] - pie)) * ESC
                ob.rotation_quaternion = q
            for k, (ini, dura, baja, eje, ang) in hunden.items():
                e = min(1, max(0, (t - ini) / dura))
                e = e * e * (3 - 2 * e)
                s.obs[k].location = (s.centro[k] - ARRIBA * baja * e) * ESC
                s.obs[k].rotation_quaternion = Quaternion(eje, ang * e)
            esc.frame_set(f + 1)
            for k, ob in enumerate(s.obs):
                w = ob.matrix_world
                q = w.to_quaternion()
                M[f, k] = (*(w.translation / ESC - s.centro[k]), q.w, q.x, q.y, q.z)
            # lo que sale disparado porque quedó apretado entre dos cosas se frena en el aire: nada vuela como una bala
            if f:
                v = (M[f, :, :3] - M[f - 1, :, :3]) * CPS
                rapido = (np.linalg.norm(v[:, :2], axis=1) > RAPIDO[0]) | (v[:, 2] > RAPIDO[1])
                for k in np.nonzero(rapido & np.array(s.estan))[0].tolist():
                    s.obs[k].rigid_body.linear_damping = .9995
                    frenados[k] = f + 1
                for k in [k for k, g in frenados.items() if g < f]:
                    s.obs[k].rigid_body.linear_damping = .80 if k in palos else .05
                    del frenados[k]
        # el mismo giro se puede escribir con dos signos: que no salte entre cuadros
        for f in range(1, s.cuadros):
            m = np.sum(M[f, :, 3:] * M[f - 1, :, 3:], axis=1) < 0
            M[f, m, 3:] *= -1
        quietos = np.linalg.norm(M[-1, :, :3] - M[-6, :, :3], axis=1).max() if s.cuadros > 6 else 0
        z = np.array([c.z for c in s.centro]) + M[-1, :, 2]
        print(f"  simulado en {time.time() - t0:.0f} s; al final lo más alto está a {z.max():.2f}, lejos {np.abs(M[-1, :, :2] + np.array([tuple(c)[:2] for c in s.centro])).max():.2f}, "
              f"y lo que más se mueve todavía, {quietos:.3f}", flush=True)
        s.M = M
        return M

    def asentar(s, M, segundos=.5, hasta=1.75, cola=.4):
        """Los últimos cuadros se frenan de a poco: lo que venía rodando no se clava. Y nada se va lejos: pasado 'hasta', medido desde el
        medio, lo que sale despedido se acerca a un tope sin saltos (el lugar de al lado puede ser de otro)."""
        n = round(segundos * CPS)
        M = M.copy()
        C = np.array([tuple(c) for c in s.centro])
        P = C[None] + M[:, :, :3]
        r = np.linalg.norm(P[:, :, :2], axis=2)
        k = np.where(r > hasta, (hasta + cola * (1 - np.exp(-np.maximum(r - hasta, 0) / cola))) / np.maximum(r, 1e-6), 1.0)
        P[:, :, :2] *= k[:, :, None]
        techo = C[None, :, 2] + .35
        P[:, :, 2] = np.where(P[:, :, 2] > techo, techo + .4 * np.tanh((P[:, :, 2] - techo) / .4), P[:, :, 2])
        M[:, :, :3] = P - C[None]
        if s.corral:
            M[:, :, :2] += s._para_adentro(M)
        F = M.copy()
        v = M[-n - 1] - M[-n - 2]
        for i in range(n):
            k = (1 - (i + 1) / n) ** 2
            v = (M[-n + i] - M[-n + i - 1]) * k
            F[-n + i] = F[-n + i - 1] + v
        q = F[:, :, 3:]
        F[:, :, 3:] = q / np.linalg.norm(q, axis=2, keepdims=True)
        if s.agua is not None:                     # después de frenar: si no, el freno se come lo último que bajan
            F[:, :, 2] -= s._al_fondo(F)
        elif s.apoya:
            s._apoyar(F)
        return F

    def _en_su_lugar(s, k, lugar):
        """Los puntos y los triángulos de un cuerpo, corrido y girado así (7 números), en casilleros."""
        m, c = s.ed.m, np.array(tuple(s.centro[k]))
        q, t = [], []
        for p in s.cuerpos[k]:
            num = {i: len(q) + j for j, i in enumerate(p.ids)}
            q += [tuple(m.P[i]) for i in p.ids]
            t += [tuple(num[i] for i in m.T[w]) for w in p.tris]
        return (np.array(q) - c) @ np.array(Quaternion(lugar[3:]).to_matrix()).T + c + lugar[:3], t

    def _apoyar(s, M):
        """Lo que terminó sin nada debajo cae hasta tocar algo, y se acuesta. Pasa por tres cosas: lo que todavía venía cayendo cuando se acaba el tiempo, lo que
        Bullet durmió arriba de una forma de choque (que es convexa: un arco sostiene en su hueco) y lo que quedó pegado a algo que se fue. Cambia M."""
        F, piso = M[-1], s.ed.piso
        hay = [k for k in range(len(s.cuerpos)) if s.estan[k]]
        ruina = Ruina({k: s._en_su_lugar(k, F[k]) for k in hay}, piso)
        firmes = {k for k in s.firmes if s.centro[k].z < piso + .15}

        def baja(k, en):
            """Lo acuesta y lo baja hasta que toque algo de 'en'."""
            antes, P = F[k].copy(), ruina.P[k]
            gira = _acostar(P)
            a = antes.copy()
            a[3:] = gira @ Quaternion(antes[3:])
            a[:3] += P.mean(0) - s._en_su_lugar(k, a)[0].mean(0)      # gira sobre su medio, no sobre el centro de su forma
            cuanto = ruina.cuanto_baja(*s._en_su_lugar(k, a), en)
            a[2] -= cuanto
            ruina.poner(k, *s._en_su_lugar(k, a))
            # desde que se quedó quieto, o antes si no le alcanza el tiempo
            n, lejos = len(M), np.linalg.norm(M[:, k, :3] - antes[None, :3], axis=1) > .02
            quieto = int(np.nonzero(lejos)[0][-1]) + 1 if lejos.any() else 0
            cae = max(.25, math.sqrt(2 * cuanto / G)) * CPS
            ini = max(0.0, min(quieto, n - 2 - cae))
            for f in range(int(ini), n):
                e = min(1.0, max(0.0, (f - ini) / cae)) ** 2
                M[f, k, :3] += (a[:3] - antes[:3]) * e
                M[f, k, 3:] = Quaternion().slerp(gira, e) @ Quaternion(M[f, k, 3:])
                if f and np.dot(M[f, k, 3:], M[f - 1, k, 3:]) < 0:
                    M[f, k, 3:] *= -1

        sueltos = ruina.sueltos(firmes)
        quedan = set(hay) - set(sueltos)
        for k in sorted(sueltos, key=lambda k: float(ruina.P[k][:, 2].min())):
            baja(k, quedan)
            quedan.add(k)
        print(f"  apoyados: {len(sueltos)} cuerpos de {len(hay)} quedaban en el aire, el peor a {max(sueltos.values(), default=0):.2f}; ahora, "
              f"{sum(v > .05 for v in ruina.sueltos(firmes).values())}", flush=True)

    def _al_fondo(s, M, tarda=1.3, tapa=.06):
        """En el agua, cuánto más bajar cada cuerpo para que al final ninguno asome: lo que quedó encima de los demás parecería flotar."""
        m, n = s.ed.m, len(s.cuerpos)
        baja = np.zeros(n)
        for k, ps in enumerate(s.cuerpos):
            if s.estan[k]:
                c = np.array(tuple(s.centro[k]))
                q = (np.array([tuple(m.P[i]) for p in ps for i in p.ids]) - c) @ np.array(Quaternion(M[-1, k, 3:]).to_matrix()).T + c + M[-1, k, :3]
                baja[k] = max(0.0, q[:, 2].max() - s.agua + tapa)
        p = np.clip((np.arange(len(M)) - (len(M) - 1 - tarda * CPS)) / (tarda * CPS), 0, 1)
        print(f"  al fondo: {int((baja > 0).sum())} cuerpos de {n} asomaban del agua; el que más baja, {baja.max():.2f}", flush=True)
        return (p * p * (3 - 2 * p))[:, None] * baja[None]

    def _para_adentro(s, M, tarda=1.6, margen=.15):
        """Con corral, cuánto correr cada cuerpo en cada cuadro para que al final ninguna punta quede más afuera: una lanza de tres casilleros y medio
        rueda, y el cabo se le mete en el muro al vecino. Se corre de a poco mientras cae, y no se nota. Lo que quedó adentro no se toca."""
        m, n, r = s.ed.m, len(s.cuerpos), random.Random(41)
        F, X = M[-1], s.corral
        corre, largos = np.zeros((n, 2)), s.radios()
        # el que se pasa se acerca al límite de a poco, y cada uno al suyo: todos en la misma línea se notarían
        pasa = lambda x, hasta: x - hasta - margen * (1 - math.exp(-(x - hasta) / margen)) if x > hasta else 0.0
        for k, ps in enumerate(s.cuerpos):
            if not s.estan[k] or k in s.firmes:
                continue
            c = np.array(tuple(s.centro[k]))
            q = (np.array([tuple(m.P[i]) for p in ps for i in p.ids]) - c) @ np.array(Quaternion(F[k, 3:]).to_matrix()).T + c + F[k, :3]
            menos = margen * r.uniform(.4, 1.2)
            if largos[k] < .34:            # lo corto, contra un borde de puntas redondas: contra un cuadrado, los escombros harían un cuadrado
                d = np.hypot(q[:, 0], q[:, 1])
                borde = ((np.abs(q[:, 0]) / X[0]) ** 4 + (np.abs(q[:, 1]) / X[1]) ** 4) ** .25 / np.maximum(d, 1e-6)      # uno sobre el radio, para ese lado
                e = int((d * borde).argmax())
                corre[k] = -q[e, :2] / d[e] * pasa(d[e], 1 / borde[e] - menos)
                continue
            for e in (0, 1):
                a, b = q[:, e].min(), q[:, e].max()
                corre[k, e] = -(a + b) / 2 if b - a > 2 * X[e] else pasa(-a, X[e] - menos) - pasa(b, X[e] - menos)
        se_mueve = np.linalg.norm(M[:, :, :3], axis=2) > .04
        desde = np.where(se_mueve.any(0), se_mueve.argmax(0), len(M))
        p = np.clip((np.arange(len(M))[:, None] - desde[None]) / (tarda * CPS), 0, 1)
        movidos = np.linalg.norm(corre, axis=1) > .01
        print(f"  corral: {int(movidos.sum())} cuerpos de {n} quedaban afuera; el que más se corre, {np.linalg.norm(corre, axis=1).max():.2f}", flush=True)
        return (p * p * (3 - 2 * p))[:, :, None] * corre[None]

    def turno(s, k):
        """Desde qué avance está ese cuerpo: cuando llegó la primera de sus piezas."""
        return min(p.turno for p in s.cuerpos[k])

    def cuando_hay(s, ks, pesos):
        """Con qué avance de la obra está ya el 10, el 50 y el 90 % de eso: un derrumbe a mitad de la obra no levanta el polvo ni hace el
        ruido de lo que todavía no estaba."""
        q = sorted(zip((s.turno(k) for k in ks), pesos))
        tot, va, r = sum(w for _, w in q), 0.0, []
        for t, w in q:
            va += w
            while len(r) < 3 and va >= tot * (.1, .5, .9)[len(r)]:
                r.append(round(t, 3))
        return r + [r[-1]] * (3 - len(r)) if r else [9.0, 9.0, 9.0]

    def golpes_de(s, M, minimo=.9):
        """Dónde y cuándo pega fuerte algo: para el polvo, las astillas y el sonido. [segundo, x, y, z, fuerza, material, cuándo hay]"""
        C = np.array([tuple(c) for c in s.centro])
        m = np.array(s.masa)
        P = C[None] + M[:, :, :3]
        v = np.diff(P, axis=0) * CPS
        r = []
        for f in range(1, len(v)):
            frena = np.maximum(0, np.linalg.norm(v[f - 1], axis=1) - np.linalg.norm(v[f], axis=1))
            e = frena * m ** .5
            e[list(s.firmes)] = 0          # lo que se hunde no golpea
            if s.agua is not None:         # al agua: la salpicadura es de donde la cruza, y abajo no se ve nada
                cruza = (P[f, :, 2] > s.agua) & (P[f + 1, :, 2] <= s.agua)
                e = np.where(cruza, np.linalg.norm(v[f], axis=1) * m ** .5, np.where(P[f, :, 2] < s.agua + .02, 0, e))
            grupos = collections.defaultdict(lambda: [0.0, V((0, 0, 0)), collections.Counter(), []])
            corrido = np.linalg.norm(M[f, :, :3], axis=1)       # acomodarse en el lugar no es un golpe
            for k in np.nonzero((e > .25) & (corrido > .10))[0].tolist():
                p = P[f, k]
                g = grupos[math.floor(p[0] / .45), math.floor(p[1] / .45), math.floor(p[2] / .6)]
                g[0] += e[k]
                g[1] += V(p) * e[k]
                g[2][s.cuerpos[k][0].mat] += e[k]
                g[3].append(k)
            for g in grupos.values():
                if g[0] > minimo:
                    r.append([f / CPS, *(g[1] / g[0]), g[0], "agua" if s.agua is not None and (g[1] / g[0]).z < s.agua + .12 else g[2].most_common(1)[0][0], s.cuando_hay(g[3], [e[k] for k in g[3]])])
        return r

    def apoyos(s, M, tol=.035):
        """Lo que en la ruina quedó arriba de otra cosa, por si esa cosa todavía no estaba cuando la obra se cayó. Por cuerpo: (con qué
        avance tiene en qué apoyarse, cuánto hay que bajarlo si no, y a qué segundo termina de moverse)."""
        m = s.ed.m
        F = M[-1]
        P, T = [], []
        for k, ps in enumerate(s.cuerpos):
            R = np.array(Quaternion(F[k, 3:]).to_matrix())
            c = np.array(tuple(s.centro[k]))
            q, t = [], []
            for p in ps:
                e = s.ed.grueso(p) if p.hoja and p.mat != "teja" else .012 if p.n.length > .5 else 0
                num = {i: len(q) + j for j, i in enumerate(p.ids)}
                q += [tuple(m.P[i]) for i in p.ids]
                t += [tuple(num[i] for i in m.T[w]) for w in p.tris]
                if e:                  # una cáscara: también su dorso
                    b = len(q)
                    q += [tuple(m.P[i] - p.n * e) for i in p.ids]
                    t += [tuple(b + num[i] - num[p.ids[0]] for i in m.T[w]) for w in p.tris]
            P.append((np.array(q) - c) @ R.T + c + F[k, :3])
            T.append(t)
        n = len(P)
        lo, hi = np.array([q.min(0) for q in P]) - tol, np.array([q.max(0) for q in P]) + tol
        arbol = [BVHTree.FromPolygons(q.tolist(), t, all_triangles=True) for q, t in zip(P, T)]
        toca = collections.defaultdict(list)
        for a in range(n):
            if not s.estan[a]:
                continue
            pts = np.unique(np.round(P[a], 3), axis=0)
            for b in np.nonzero(np.all(lo < hi[a], axis=1) & np.all(hi > lo[a], axis=1))[0].tolist():
                if b == a or not s.estan[b] or s.centro[b].z + F[b, 2] > s.centro[a].z + F[a, 2] + .03:
                    continue           # sostiene lo de abajo, no lo de arriba
                if arbol[a].overlap(arbol[b]) or any(arbol[b].find_nearest(q, tol)[0] is not None for q in pts.tolist()):
                    toca[b].append(a)
        piso = [float(q[:, 2].min()) for q in P]
        turno = [s.turno(k) for k in range(n)]
        mejor, cola = [9.0] * n, []
        for k in range(n):
            if piso[k] < s.ed.piso + tol or k in s.firmes:
                mejor[k] = 0.0
                heapq.heappush(cola, (0.0, k))
        while cola:
            t, k = heapq.heappop(cola)
            if t > mejor[k]:
                continue
            for a in toca[k]:
                w = max(t, turno[k])
                if w < mejor[a] - 1e-6:
                    mejor[a] = w
                    heapq.heappush(cola, (w, a))
        lejos = np.linalg.norm(M[:, :, :3] - F[None, :, :3], axis=2) > .02
        r = []
        for k in range(n):
            f = np.nonzero(lejos[:, k])[0]
            r.append((0.0 if mejor[k] > 8 or mejor[k] <= turno[k] else mejor[k], max(0.0, piso[k] - s.ed.piso - .004), (f[-1] + 1) / CPS if len(f) else 0.0))
        return r

    def radios(s):
        """Hasta dónde llega cada cuerpo desde su centro: lo que un error de giro corre a su punta más lejana."""
        P = s.ed.m.P
        return np.array([max((P[i] - V(c)).length for p in ps for i in p.ids) for ps, c in zip(s.cuerpos, s.centro)])

    def textura(s, variantes, baja=None):
        """Todo lo que hace falta para mover los cuerpos, en una textura de cuatro enteros de 16 bits por punto y ANCHO puntos por renglón, seguidos.
        Primero, por cuerpo: su centro; y por cada variante, qué cuadros tienen clave (un bit cada uno, del 1 al 96), dónde está la primera y hasta dónde
        llega (dos puntos), y en qué se apoya al final (uno, ver apoyos()). Después, las claves, una por punto. baja = el Derrumbe de la última variante,
        si es la de la obra que recién empieza. La lee pz_cuerpo(), en sombreadores/piezas.gdshaderinc: si cambia una, cambia la otra."""
        n, por = len(s.cuerpos), 1 + 3 * len(variantes)
        R = s.radios()
        C = np.zeros((n, por, 4), np.int64)
        C[:, 0, :3] = np.round((np.array([godot(q) for q in s.centro]) + 8) * 4096)
        claves, va = [], n * por
        for v, M in enumerate(variantes):
            hay, alcance, K = comprimir(M, R)
            cuantas = hay.sum(1)
            desde = va + np.concatenate([[0], np.cumsum(cuantas)[:-1]])
            assert va + len(K) < 2 ** 20, "demasiadas claves: no entran en 20 bits"
            bits = np.zeros((n, 96), np.int64)
            bits[:, :hay.shape[1]] = hay
            bits = (bits.reshape(n, 6, 16) << np.arange(16)).sum(2)
            C[:, 1 + 3 * v], C[:, 2 + 3 * v, :2] = bits[:, :4], bits[:, 4:]
            junto = desde | alcance << 20
            C[:, 2 + 3 * v, 2], C[:, 2 + 3 * v, 3] = junto & 65535, junto >> 16
            C[:, 3 + 3 * v, :3] = np.round(np.clip(np.array((baja if baja and v == len(variantes) - 1 else s).apoyos(M)), 0, 7.99) * 8192)
            claves.append(K)
            va += len(K)
        T = np.concatenate([C.reshape(-1, 4), *claves])
        T = np.concatenate([T, np.zeros((-len(T) % ANCHO, 4), np.int64)])
        assert T.min() >= 0 and T.max() < 65536
        return T.reshape(-1, ANCHO, 4).astype("<u2")


# ---------- achicar: de todos los cuadros, los que hacen falta
def _empacar(M, alcance):
    """Corrimiento y giro de cada cuadro en cuatro enteros de 16 bits: el giro, sus tres números más chicos en 10 bits y cuál falta; el corrimiento, 11,
    11 y 10 bits (el que va hacia la cámara, que es donde menos se ve) de lo que más se corre ese cuerpo."""
    paso = alcance / 512 / 1023
    p = np.stack([M[..., 0], M[..., 2], -M[..., 1]], -1) / paso[..., None]
    q = np.stack([M[..., 4], M[..., 6], -M[..., 5], M[..., 3]], -1)
    cual = np.abs(q).argmax(-1)
    q = q * np.where(np.take_along_axis(q, cual[..., None], -1) < 0, -1, 1)
    otros = np.array([[1, 2, 3], [0, 2, 3], [0, 1, 3], [0, 1, 2]])[cual]
    g = np.round(np.take_along_axis(q, otros, -1) * math.sqrt(2) * 511).astype(np.int64) + 512
    g = g[..., 0] | g[..., 1] << 10 | g[..., 2] << 20 | cual << 30
    c = np.round(p / np.array([1, 1, 2])).astype(np.int64) + np.array([1024, 1024, 512])
    c = c[..., 0] | c[..., 1] << 11 | c[..., 2] << 22
    return np.stack([g & 65535, g >> 16, c & 65535, c >> 16], -1)


def _desempacar(K, alcance):
    """Lo que lee el sombreador, con la misma cuenta (pz_clave), en ejes de Godot: corrimiento y cuaternión (x, y, z, w)."""
    g, c = K[..., 0] | K[..., 1] << 16, K[..., 2] | K[..., 3] << 16
    p = (np.stack([c & 2047, c >> 11 & 2047, c >> 22], -1) - np.array([1024, 1024, 512])) * np.array([1, 1, 2]) * (alcance / 512 / 1023)[..., None]
    t = (np.stack([g & 1023, g >> 10 & 1023, g >> 20 & 1023], -1) - 512) / 511 / math.sqrt(2)
    w = np.sqrt(np.maximum(1 - (t * t).sum(-1), 0))[..., None]
    q = np.concatenate([w, t], -1)
    lugar = np.array([[0, 1, 2, 3], [1, 0, 2, 3], [1, 2, 0, 3], [1, 2, 3, 0]])[g >> 30]
    return p, np.take_along_axis(q, lugar, -1)


def _mezclar(p, q, a, b, e):
    """La cuenta del sombreador entre dos claves. a y b: índices por cuerpo; e: de 0 a 1."""
    n = np.arange(p.shape[1])
    qa, qb = q[a, n], q[b, n]
    qb = np.where((qa * qb).sum(-1, keepdims=True) < 0, -qb, qb)
    e = e[..., None]
    r = qa * (1 - e) + qb * e
    return p[a, n] * (1 - e) + p[b, n] * e, r / np.linalg.norm(r, axis=-1, keepdims=True)


def comprimir(M, R, tol=TOLERA):
    """De M (cuadros, cuerpos, 7), qué cuadros guardar para que, yendo derecho de uno al otro, ningún punto de ningún cuerpo se aparte más que tol
    casilleros de lo simulado. R = radio de cada cuerpo. Así lo que todavía no se movió, lo que ya quedó quieto y lo que cae parejo no cuesta nada.
    Devuelve (cuerpos, cuadros - 1) con cuáles tienen clave (el cuadro 0 no se guarda: es el edificio entero), el alcance de cada cuerpo y las claves."""
    F, N = M.shape[:2]
    assert F <= 97, "un derrumbe de más de 4 segundos no entra: un bit por cuadro, 96"
    alcance = np.clip(np.ceil(np.abs(M[:, :, :3]).max((0, 2)) * 512 * 1.002), 1, 4095).astype(np.int64)
    K = _empacar(M, np.broadcast_to(alcance, (F, N)))
    p, q = _desempacar(K, np.broadcast_to(alcance, (F, N)))
    vp, vq = np.stack([M[..., 0], M[..., 2], -M[..., 1]], -1), np.stack([M[..., 4], M[..., 6], -M[..., 5], M[..., 3]], -1)
    p[0], q[0] = 0, (0, 0, 0, 1)

    def lejos(f, a, b):
        """Cuánto se aparta en el cuadro f el que va de la clave a a la b."""
        x, g = _mezclar(p, q, a, b, np.clip((f - a) / np.maximum(b - a, 1), 0, 1))
        n = np.arange(N)
        cos = np.clip(np.abs((g * vq[f, n]).sum(-1)), 0, 1)
        return np.linalg.norm(x - vp[f, n], axis=-1) + 2 * np.sqrt(1 - cos * cos) * R
    hay = np.zeros((F, N), bool)
    a = np.zeros(N, np.int64)
    # lo que nunca se aparta de su lugar no lleva ninguna; y el último tramo, el quieto, tampoco: desde qué cuadro ya está en su lugar final
    fin = np.zeros(N, np.int64)
    for f in range(F):
        fin = np.where(lejos(np.full(N, f), np.full(N, F - 1), np.full(N, F - 1)) > tol, min(f + 1, F - 1), fin)
    fin = np.where(np.array([lejos(np.full(N, f), a, a) for f in range(F)]).max(0) <= tol, 0, fin)
    n = np.arange(N)
    p[fin, n], q[fin, n], K[fin, n] = p[F - 1, n], q[F - 1, n], K[F - 1, n]      # y ahí se guarda ese lugar final, no uno casi igual
    p[0], q[0] = 0, (0, 0, 0, 1)
    b = np.minimum(a + 1, fin)
    while (a < fin).any():
        # se estira cada tramo un cuadro: si adentro alguno se aparta, el tramo termina donde estaba
        mas = np.minimum(b + 1, fin)
        largo = int((mas - a).max())
        peor = np.zeros(N)
        for k in range(1, largo):
            f = np.minimum(a + k, mas)
            peor = np.maximum(peor, lejos(f, a, mas))
        corta = (a < fin) & ((peor > tol) | (b >= fin))
        hay[b[corta], np.nonzero(corta)[0]] = True
        a = np.where(corta, b, a)
        b = np.where(corta, np.minimum(b + 1, fin), mas)
    hay = hay[1:].T
    de, cuadro = np.nonzero(hay)
    claves = K[cuadro + 1, de]
    # y se prueba leyéndolas como las lee la placa
    p2, q2 = _desempacar(claves, alcance[de])
    peor, donde = 0.0, 0
    for k in range(N):
        c = np.nonzero(hay[k])[0] + 1
        if len(c):
            x = np.concatenate([[[0.0] * 3], p2[donde:donde + len(c)]])
            g = np.concatenate([[[0.0, 0, 0, 1]], q2[donde:donde + len(c)]])
            t = np.concatenate([[0], c])
            i = np.minimum(np.searchsorted(t, np.arange(F), side="right") - 1, len(t) - 1)
            j = np.minimum(i + 1, len(t) - 1)
            e = np.where(j > i, (np.arange(F) - t[i]) / np.maximum(t[j] - t[i], 1), 0)[:, None]
            gj = np.where((g[i] * g[j]).sum(-1, keepdims=True) < 0, -g[j], g[j])
            r = g[i] * (1 - e) + gj * e
            r /= np.linalg.norm(r, axis=1, keepdims=True)
            cos = np.clip(np.abs((r * vq[:, k]).sum(-1)), 0, 1)
            peor = max(peor, float((np.linalg.norm(x[i] * (1 - e) + x[j] * e - vp[:, k], axis=1) + 2 * np.sqrt(1 - cos * cos) * R[k]).max()))
        donde += len(c)
    print(f"  achicado: {len(claves)} claves de {F * N} cuadros, {len(claves) * 8 / 2 ** 20:.2f} MB; lo que más se aparta de lo simulado, {peor:.4f} casilleros", flush=True)
    return hay, alcance, claves
