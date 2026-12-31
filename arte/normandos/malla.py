"""Constructor de mallas para los edificios.

Lo que lleva cada vértice, y no hay otra manera de usarlo:
  UV     el lugar en el atlas (atlas.py): el de base o, con una V de más de 5, el de la etnia, que va en un segundo material
  UV2    el lugar en el mapa propio del edificio (mapa.py); lo que no tiene paño lee la esquina neutra
  COLOR  rgb = tono, multiplica el color (1 = igual, hasta 2); alfa = oclusión, y si va pintado del color del reino (x=1)
Las piezas chicas (vigas, tablillas, clavos) llevan la oclusión y la mugre por vértice; los paños grandes (muros, bloques, techos),
en el mapa propio. Cada pieza (piedra, viga, tabla, teja) va suelta de las demás: así se la puede levantar y derrumbar.
Dos versiones con el mismo código: la de cerca y, con BAJO, la de la cámara de juego, que es la que se paga.
Ejes de Blender: X este, Y norte, Z arriba. Los modelos miran al sur (-Y); el glTF los deja mirando a +Z.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import functools
import math
import multiprocessing
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import atlas
from atlas import ANCHO, APARTE, CAPAS, CLASE, FILA_TEJA, HILERAS, PX, REG, RENGLON, TABLAS, borde_paja, cortes_tejado, lado, se_repite

BORRADOR = bool(os.environ.get("BORRADOR"))     # BORRADOR=1 construir.sh ...: menos rayos de oclusión, para probar formas
BAJO = False     # versión para ver de lejos: mismas piezas sin biseles, con menos lados y tejas de a pares

V = Vector
ARRIBA = V((0, 0, 1))
T1 = RENGLON / PX       # ancho de una fila de "tablon", en celdas

# Tonos de piedra para la franja «roca», que es gris neutra (y para teñir cualquier otra)
PARDO, GRIS, CALIZA, OSCURO = (1.04, .94, .82), (.90, .95, 1.02), (1.34, 1.27, 1.12), (.66, .64, .62)


def terna(t):
    return (t, t, t) if isinstance(t, (int, float)) else tuple(t)


def por(t, k):
    t, k = terna(t), terna(k)
    return (t[0] * k[0], t[1] * k[1], t[2] * k[2])


def pieza(f):
    """Le da a la función su propio azar, que nace de un solo número del de la malla: aunque de lejos haga menos cosas, lo que sigue sale
    igual. Toda pieza nueva la lleva. En las que ya estaban se usa m.sembrar(), para no cambiarles las formas elegidas."""
    @functools.wraps(f)
    def g(m, *a, **k):
        fuera, m.r = m.r, random.Random(m.r.random())
        try:
            return f(m, *a, **k)
        finally:
            m.r = fuera
    return g


def ruido(p, esc=1.0, sem=0.0):
    """Ruido suave de -1 a 1, siempre igual para el mismo punto."""
    return noise.noise(V((p[0] * esc + sem * 17.13, p[1] * esc - sem * 5.7, p[2] * esc + sem * 3.1)))


_ARBOL = None


def _tapado(tarea):
    """Cuánto cielo ve cada punto, de 0 a 1. tarea = (puntos, normales, rayos, alcance, hay piso, rebote)."""
    P, N, rayos, dist, piso, rebote = tarea
    dirs = []
    for i in range(rayos):
        r, a = math.sqrt((i + .5) / rayos), 2 * math.pi * ((i * .61803398875) % 1)
        dirs.append((r * math.cos(a), r * math.sin(a), math.sqrt(1 - (i + .5) / rayos)))
    sal = np.empty(len(P), np.float32)
    lanzar = _ARBOL.ray_cast
    for i in range(len(P)):
        n = V(P[i] * 0 + N[i]).normalized()
        t = n.orthogonal().normalized()
        b = n.cross(t)
        o = V(P[i]) + n * .008
        suma = peso = 0.0
        for dx, dy, dz in dirs:
            d = t * dx + b * dy + n * dz
            w = .65 + .35 * d.z
            peso += w
            h = lanzar(o, d, dist)[3]
            if h is not None:
                suma += w * rebote * (h / dist) ** .8
            elif piso and d.z < -.01 and o.z / -d.z < dist:
                suma += w * (.45 + .35 * (o.z / -d.z) / dist)
            else:
                suma += w
        sal[i] = suma / peso
    return sal


def oclusion(P, T, puntos, normales, rayos=32, dist=.9, piso=True, rebote=.55):
    """Oclusión de una lista de puntos contra la malla (P, T), repartida en cuatro procesos."""
    global _ARBOL
    if not len(puntos):               # una malla sin piezas chicas: todo lo hace el mapa propio
        return np.ones(0)
    if BORRADOR:
        rayos = 9
    _ARBOL = BVHTree.FromPolygons(P, T, epsilon=0.0)
    puntos, normales = np.asarray(puntos, np.float64), np.asarray(normales, np.float64)
    k = max(1, len(puntos) // 64)
    partes = [(puntos[i:i + k], normales[i:i + k], rayos, dist, piso, rebote) for i in range(0, len(puntos), k)]
    with multiprocessing.get_context("fork").Pool(4) as pool:
        return np.concatenate(pool.map(_tapado, partes, 1))


def uvr(reg, u, v):
    """Coordenada de atlas: u en celdas desde el borde izquierdo, v en celdas desde arriba de la franja."""
    x, y, w, h = REG[reg]
    if reg == "hueco":              # es todo igual: no hace falta cuidar el tamaño
        u, v = min(max(u, .02), .9), min(max(v, .02), .12)
    a, b = lado(reg)
    return ((x + u * PX) / a, 1 - (y + v * PX) / b + (APARTE if reg in CLASE else 0))


def alto_reg(reg):
    return REG[reg][3] / PX


def ancho_reg(reg):
    return REG[reg][2] / PX


class Malla:
    def __init__(s, semilla=1):
        s.P, s.N, s.UV, s.C, s.X, s.T = [], [], [], [], [], []
        s.manchas = []           # de dónde chorrea o se ahúma algo: las usa mapa.py. Ver mancha()
        s.r = random.Random(semilla)
        s.M = Matrix.Identity(4)
        s.tinte = V((1, 1, 1))   # tono que se aplica a todo lo que se agregue
        s.reino = 0.0            # pintura de reino que se aplica a todo lo que se agregue

    def sembrar(s, k):
        """Azar propio para cada elemento: la versión de lejos saltea piezas y sin esto cambiaría todo lo que sigue."""
        s.r = random.Random(k)

    def mancha(s, p, tipo, ancho=.05, largo=.4, fuerza=1.0):
        """tipo: 'chorro' (agua sucia), 'oxido', 'hollin' (una nube de radio 'ancho'), 'remiendo' (paja o revoque nuevos), 'barro'."""
        s.manchas.append((s.M @ V(p), tipo, ancho, largo, fuerza))

    # ---------- lo básico ----------
    def vert(s, p, n, uv, c=None, x=None):
        c = c if c is not None else (1, 1, 1)
        s.P.append(s.M @ V(p))
        s.N.append((s.M.to_3x3() @ V(n)).normalized())
        s.UV.append(uv)
        s.C.append((c[0] * s.tinte[0], c[1] * s.tinte[1], c[2] * s.tinte[2]))
        s.X.append(s.reino if x is None else x)
        return len(s.P) - 1

    def tri(s, a, b, c):
        """Agrega el triángulo con el giro correcto según las normales de sus vértices."""
        g = (s.P[b] - s.P[a]).cross(s.P[c] - s.P[a])
        if g.length < 1e-10:
            return
        m = s.N[a] + s.N[b] + s.N[c]
        s.T.append((a, b, c) if g.dot(m) >= 0 else (a, c, b))

    def cara(s, pts, uvs, hacia, c=None, normales=None, x=None):
        """Polígono convexo plano. 'hacia' es la dirección de afuera; 'c' puede ser un tono o uno por vértice."""
        pts = [V(p) for p in pts]
        if normales is None:
            n = V((0, 0, 0))
            for i in range(1, len(pts) - 1):
                n += (pts[i] - pts[0]).cross(pts[i + 1] - pts[0])
            if n.length < 1e-12:
                return
            n.normalize()
            if n.dot(V(hacia)) < 0:
                n = -n
            normales = [n] * len(pts)
            alreves = None
        else:       # hojas: la luz usa las normales dadas, pero la cara mira hacia 'hacia'
            alreves = (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(V(hacia)) < 0
        porv = c is not None and not isinstance(c[0], (int, float))
        ids = [s.vert(p, normales[i], uvs[i], c[i] if porv else c, x) for i, p in enumerate(pts)]
        for i in range(1, len(ids) - 1):
            if alreves is None:
                s.tri(ids[0], ids[i], ids[i + 1])
            else:
                s.T.append((ids[0], ids[i + 1], ids[i]) if alreves else (ids[0], ids[i], ids[i + 1]))

    def grilla(s, f, nu, nv, hacia=None, x=None):
        """Superficie f(i, j) -> (pos, uv, tono) de (nu+1) x (nv+1) puntos con normales suaves."""
        pts = [[f(i, j) for j in range(nv + 1)] for i in range(nu + 1)]
        ids = []
        for i in range(nu + 1):
            fila = []
            for j in range(nv + 1):
                a = V(pts[min(i + 1, nu)][j][0]) - V(pts[max(i - 1, 0)][j][0])
                b = V(pts[i][min(j + 1, nv)][0]) - V(pts[i][max(j - 1, 0)][0])
                n = a.cross(b)
                n = n.normalized() if n.length > 1e-12 else V(hacia or ARRIBA)
                h = hacia(pts[i][j][0]) if callable(hacia) else (hacia or ARRIBA)
                if n.dot(V(h)) < 0:
                    n = -n
                fila.append(s.vert(pts[i][j][0], n, pts[i][j][1], pts[i][j][2], x))
            ids.append(fila)
        for i in range(nu):
            for j in range(nv):
                a, b, c, d = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
                s.tri(a, b, c)
                s.tri(a, c, d)
        return ids

    # ---------- piezas ----------
    def viga(s, p0, p1, ancho, alto, arriba=ARRIBA, bisel=0.18, segs=1, combado=0.0, reg="viga", tono=None,
             caps=True, desgaste=1.35, torsion=0.0, afinar=1.0, x=None, fila=None, oculta=None):
        """Viga de sección rectangular con los cantos gastados. ancho = de costado, alto = según 'arriba'."""
        p0, p1 = V(p0), V(p1)
        eje = p1 - p0
        L = eje.length
        if L < 1e-6:
            return
        if BAJO:
            if max(ancho, alto) < .011:
                return
            bisel, segs, caps = 0, 1, caps and min(ancho, alto) > .038
        eje.normalize()
        arr = V(arriba) - eje * eje.dot(V(arriba))
        if arr.length < 1e-4:
            arr = V((0, 1, 0)) - eje * eje.y
        arr.normalize()
        lado = eje.cross(arr)
        t = tono if tono is not None else s.r.uniform(0.82, 1.15)
        t = (t, t, t) if isinstance(t, (int, float)) else t
        b = min(ancho, alto) * bisel
        a, h = ancho / 2, alto / 2
        oct8 = [(a, h - b), (a - b, h), (-a + b, h), (-a, h - b), (-a, -h + b), (-a + b, -h), (a - b, -h), (a, -h + b)]
        if bisel <= 0:
            oct8 = [(a, h), (-a, h), (-a, -h), (a, -h)]
        n8 = len(oct8)
        angosta = not se_repite(reg)        # las franjas chicas no se repiten: hay que quedarse adentro
        Lu = min(L, ancho_reg(reg) - .03) if angosta else L
        u0 = s.r.uniform(.012, ancho_reg(reg) - Lu - .012) if angosta else s.r.uniform(0, 4)
        franja = alto_reg(reg)
        com = V((s.r.uniform(-1, 1), s.r.uniform(-1, 1))) * combado
        fases = s.r.uniform(-torsion, torsion)

        def punto(k, q):
            f = k / segs
            esc = 1 + (afinar - 1) * f
            ang = fases * (f - 0.5)
            cx, cy = q[0] * esc, q[1] * esc
            cx, cy = cx * math.cos(ang) - cy * math.sin(ang), cx * math.sin(ang) + cy * math.cos(ang)
            curva = math.sin(math.pi * f)
            return p0 + eje * (L * f) + lado * (cx + com.x * curva) + arr * (cy + com.y * curva)

        for q in range(n8):
            q2 = (q + 1) % n8
            A, B = oct8[q], oct8[q2]
            canto = bisel > 0 and q % 2 == 0
            largo = math.hypot(B[0] - A[0], B[1] - A[1])
            n = (lado * (B[1] - A[1]) + arr * -(B[0] - A[0]))
            m = lado * (A[0] + B[0]) + arr * (A[1] + B[1])
            n = n.normalized() if n.dot(m) > 0 else -n.normalized()
            if oculta is not None and n.dot(oculta) > .5:      # queda contra la pared: no se dibuja
                continue
            g = desgaste if canto else 1.0
            c = (t[0] * g, t[1] * g, t[2] * g)
            if reg in ("tabla", "pintura"):
                nf, fh = (TABLAS, 22) if reg == "tabla" else (4, 24)
                fl = fila if fila is not None else s.r.randrange(nf)
                lv = min(largo, (fh - 5) / PX)
                v0 = ((fl % nf) * fh + fh / 2) / PX - lv / 2
            else:
                lv = min(largo, franja - 0.02)
                v0 = s.r.uniform(0.01, max(0.011, franja - lv - 0.01))
            for k in range(segs):
                pts = [punto(k, A), punto(k + 1, A), punto(k + 1, B), punto(k, B)]
                u1, u2 = u0 + Lu * k / segs, u0 + Lu * (k + 1) / segs
                s.cara(pts, [uvr(reg, u1, v0), uvr(reg, u2, v0), uvr(reg, u2, v0 + lv), uvr(reg, u1, v0 + lv)], n, c, x=x)
        if caps:
            tc = (t[0] * 1.1, t[1] * 1.1, t[2] * 1.1)
            rt = REG["testa"][2] / PX / 2
            for k, d in ((0, -eje), (segs, eje)):
                esc = rt * 0.95 / max(a, h)
                uv = [uvr("testa", rt + q[0] * esc, rt + q[1] * esc) for q in oct8]
                s.cara([punto(k, q) for q in oct8], uv, d, tc, x=x)

    def bloque(s, centro, tam, reg="piedra", bisel=0.012, giro=0.0, inclina=(0, 0), tono=None, sin=(), jit=0.0,
               desgaste=1.18, base=None, x=None):
        """Piedra o caja con todos los cantos biselados. 'sin' = caras que no se ven: 'z-', 'y+', etc."""
        R = Matrix.Rotation(giro, 4, 'Z') @ Matrix.Rotation(inclina[0], 4, 'X') @ Matrix.Rotation(inclina[1], 4, 'Y')
        if base is not None:
            R = base @ R
        T = Matrix.Translation(V(centro)) @ R
        hx, hy, hz = tam[0] / 2, tam[1] / 2, tam[2] / 2
        b = 0 if BAJO else min(bisel, hx * 0.8, hy * 0.8, hz * 0.8)
        t = tono if tono is not None else s.r.uniform(0.86, 1.12)
        t = (t, t, t) if isinstance(t, (int, float)) else t
        if reg == "mampo":         # piedra de campo: lisa, más parda y despareja
            reg = "piedra"
            q = s.r.choice(((.72, .70, .72), (.80, .73, .71), (.60, .58, .60), (.92, .87, .84), (.74, .64, .60), (.55, .55, .59)))
            t = (t[0] * q[0], t[1] * q[1], t[2] * q[2])
        elif reg == "sillar":
            reg = "piedra"
            q = s.r.uniform(-.04, .05)
            t = (t[0] * (1.02 + q), t[1] * 1.01, t[2] * (1 - q))
        g = tuple(q * desgaste for q in t)
        des = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    des[sx, sy, sz] = V((s.r.uniform(-jit, jit), s.r.uniform(-jit, jit), s.r.uniform(-jit, jit)))

        def esquina(sx, sy, sz, eje):
            """Vértice de la cara 'eje' en la esquina dada (retirado el bisel en los otros dos ejes)."""
            # el bisel no se retira hacia una cara que no se dibuja: si no, quedaría una rendija contra lo de al lado
            r = [0 if eje == i or "xyz"[i] + ("+" if k > 0 else "-") in sin else b for i, k in enumerate((sx, sy, sz))]
            q = V((sx * (hx - r[0]), sy * (hy - r[1]), sz * (hz - r[2])))
            return T @ (q + des[sx, sy, sz])

        al, an = alto_reg(reg), ancho_reg(reg)
        r3 = T.to_3x3()
        nom = "xyz"
        for eje in range(3):
            o = [i for i in range(3) if i != eje]
            for sg in (-1, 1):
                if nom[eje] + ("+" if sg > 0 else "-") in sin:
                    continue
                n = V((0, 0, 0))
                n[eje] = sg
                cs = []
                for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]
                    k[eje], k[o[0]], k[o[1]] = sg, s1, s2
                    cs.append(esquina(*k, eje))
                l1, l2 = tam[o[0]], tam[o[1]]
                e = min(1.0, (al - 0.02) / l2)
                v0 = s.r.uniform(0.01, max(0.011, al - l2 * e - 0.01))
                u0 = s.r.uniform(0, 4) if an > 4 else s.r.uniform(0.01, max(0.011, an - l1 * e - 0.01))
                uv = [uvr(reg, u0 + (l1 * e if a > 0 else 0), v0 + (0 if c > 0 else l2 * e)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                s.cara(cs, uv, r3 @ n, t, x=x)
        if b <= 0:
            return
        # cantos
        uvc = uvr(reg, s.r.uniform(0.05, min(an, 4) - 0.1), al * s.r.uniform(0.2, 0.8))
        AN, AL = lado(reg)
        d = 0.02
        for eje in range(3):   # canto paralelo a 'eje'
            o = [i for i in range(3) if i != eje]
            for s1 in (-1, 1):
                for s2 in (-1, 1):
                    f1 = nom[o[0]] + ("+" if s1 > 0 else "-")
                    f2 = nom[o[1]] + ("+" if s2 > 0 else "-")
                    if f1 in sin or f2 in sin:
                        continue
                    k = [0, 0, 0]
                    k[o[0]], k[o[1]] = s1, s2
                    ka, kb = k[:], k[:]
                    ka[eje], kb[eje] = -1, 1
                    n = V((0, 0, 0))
                    n[o[0]], n[o[1]] = s1, s2
                    L = min(tam[eje] * 0.6, .15)
                    s.cara([esquina(*ka, o[0]), esquina(*kb, o[0]), esquina(*kb, o[1]), esquina(*ka, o[1])],
                           [uvc, (uvc[0] + L * PX / AN, uvc[1]), (uvc[0] + L * PX / AN, uvc[1] - d * PX / AL), (uvc[0], uvc[1] - d * PX / AL)],
                           r3 @ n, g, x=x)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    fs = ["x" + "-+"[sx > 0], "y" + "-+"[sy > 0], "z" + "-+"[sz > 0]]
                    if any(f in sin for f in fs):
                        continue
                    s.cara([esquina(sx, sy, sz, e) for e in range(3)], [uvc, (uvc[0] + 0.004, uvc[1]), (uvc[0], uvc[1] - 0.004)],
                           r3 @ V((sx, sy, sz)), g, x=x)

    def tubo(s, p0, p1, r0, r1=None, n=8, reg="viga", tono=None, caps=(True, True), segs=1, combado=0.0, x=None, punta=0.0,
             tono_punta=1.5):
        """Poste, tronco o rama. 'punta' = largo del afilado en la parte de arriba."""
        if BAJO:
            if max(r0, r1 or 0) < .006:
                return
            n, segs = max(4, n // 2), 1
        p0, p1 = V(p0), V(p1)
        r1 = r0 if r1 is None else r1
        eje = (p1 - p0)
        L = eje.length
        eje.normalize()
        a = eje.orthogonal().normalized()
        b = eje.cross(a)
        t = tono if tono is not None else s.r.uniform(0.85, 1.12)
        t = (t, t, t) if isinstance(t, (int, float)) else t
        u0, fase = s.r.uniform(0, 4), s.r.uniform(0, 6.28)
        com = a * s.r.uniform(-combado, combado) + b * s.r.uniform(-combado, combado)
        al = alto_reg(reg)
        per = min(2 * math.pi * max(r0, r1), al - 0.02)
        v0 = s.r.uniform(0.01, max(0.011, al - per - 0.01))
        estrecha = not se_repite(reg)
        Lu = min(L, ancho_reg(reg) - 0.03) if estrecha else L
        if estrecha:
            u0 = s.r.uniform(.01, max(.011, ancho_reg(reg) - Lu - .015))

        def f(i, j):
            k = j / segs
            an = fase + 2 * math.pi * i / n
            rr = r0 + (r1 - r0) * k
            p = p0 + eje * (L * k) + (a * math.cos(an) + b * math.sin(an)) * rr + com * math.sin(math.pi * k)
            return p, uvr(reg, u0 + Lu * k, v0 + per * i / n), t
        ids = [[None] * (segs + 1) for _ in range(n + 1)]
        for i in range(n + 1):
            for j in range(segs + 1):
                p, uv, c = f(i, j)
                an = fase + 2 * math.pi * i / n
                ids[i][j] = s.vert(p, a * math.cos(an) + b * math.sin(an), uv, c, x)
        for i in range(n):
            for j in range(segs):
                s.tri(ids[i][j], ids[i + 1][j], ids[i + 1][j + 1])
                s.tri(ids[i][j], ids[i + 1][j + 1], ids[i][j + 1])
        rt = REG["testa"][2] / PX / 2
        for k, (pc, d, rr) in enumerate(((p0, -eje, r0), (p1, eje, r1))):
            if not caps[k] or (k == 1 and punta > 0):
                continue
            pts = [pc + (a * math.cos(fase + 2 * math.pi * i / n) + b * math.sin(fase + 2 * math.pi * i / n)) * rr for i in range(n)]
            uv = [uvr("testa", rt + 0.93 * rt * math.cos(2 * math.pi * i / n), rt + 0.93 * rt * math.sin(2 * math.pi * i / n)) for i in range(n)]
            s.cara(pts, uv, d, tuple(q * 1.15 for q in t), x=x)
        if punta > 0:
            tp = tuple(q * tono_punta for q in t)
            ap = p1 + eje * punta + (a * s.r.uniform(-1, 1) + b * s.r.uniform(-1, 1)) * r1 * 0.3
            for i in range(n):
                q = [p1 + (a * math.cos(fase + 2 * math.pi * (i + e) / n) + b * math.sin(fase + 2 * math.pi * (i + e) / n)) * r1 for e in (0, 1)]
                m = (q[0] + q[1]) / 2 - p1
                s.cara([q[0], q[1], ap], [uvr(reg, u0 + Lu, v0 + per * i / n), uvr(reg, u0 + Lu, v0 + per * (i + 1) / n), uvr(reg, u0 + Lu + punta, v0 + per * (i + .5) / n)],
                       m + eje * 0.2 * r1, tp, x=x)

    def torno(s, centro, perfil, n=10, reg="viga", tono=1.0, x=None, fase=0.0, giro=None):
        """Sólido de revolución: perfil = [(radio, z), ...] de abajo hacia arriba."""
        if BAJO:
            n = max(5, n // 2 + 1)
        c = V(centro)
        t = (tono, tono, tono) if isinstance(tono, (int, float)) else tono
        al, an = alto_reg(reg), ancho_reg(reg)
        G = giro or Matrix.Identity(3)
        lon = [0]
        for a, b in zip(perfil, perfil[1:]):
            lon.append(lon[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        rm = max(p[0] for p in perfil)
        eu = min(1.0, (an - 0.02) / (2 * math.pi * rm)) if not se_repite(reg) else 1.0
        ev = min(1.0, (al - 0.02) / lon[-1])
        u0 = s.r.uniform(0, 4) if se_repite(reg) else s.r.uniform(.01, max(.011, an - 2 * math.pi * rm * eu - .015))
        ids = []
        for i in range(n + 1):
            an_ = fase + 2 * math.pi * i / n
            f = []
            for j, (r, z) in enumerate(perfil):
                j0, j1 = max(j - 1, 0), min(j + 1, len(perfil) - 1)
                dr, dz = perfil[j1][0] - perfil[j0][0], perfil[j1][1] - perfil[j0][1]
                nn = V((dz * math.cos(an_), dz * math.sin(an_), -dr))
                if nn.length < 1e-9:
                    nn = V((0, 0, 1))
                f.append(s.vert(c + G @ V((r * math.cos(an_), r * math.sin(an_), z)), G @ nn,
                                uvr(reg, u0 + 2 * math.pi * rm * eu * i / n, 0.01 + (lon[-1] - lon[j]) * ev), t, x))
            ids.append(f)
        for i in range(n):
            for j in range(len(perfil) - 1):
                s.tri(ids[i][j], ids[i + 1][j], ids[i + 1][j + 1])
                s.tri(ids[i][j], ids[i + 1][j + 1], ids[i][j + 1])

    def muro(s, o, dirr, L, H, reg="revoque", huecos=(), paso=0.14, fondo=0.06, u0=None, tono=None, tapa="hueco",
             v0=None, corte=None, vacio=False, denso=1.0):
        """Paño de pared desde la esquina 'o' hacia 'dirr', con aberturas de verdad (con espesor).
        huecos = [(x, z, ancho, alto)]; corte(x) = altura del paño en x (para hastiales)."""
        if BAJO:
            paso *= 2
        o, d = V(o), V(dirr).normalized()
        n = d.cross(ARRIBA)     # afuera
        ar = ancho_reg(reg)
        u0 = (s.r.uniform(0, 8) if ar > 9 else s.r.uniform(.01, max(.011, ar - L * denso - .02))) if u0 is None else u0
        al = alto_reg(reg)
        t = tono or (1, 1, 1)
        xs = {0.0, L}
        zs = {0.0, H}
        for hx, hz, hw, hh in huecos:
            xs |= {hx, hx + hw}
            zs |= {hz, hz + hh}

        def llenar(q):
            q = sorted(q)
            r = [q[0]]
            for a, b in zip(q, q[1:]):
                m = max(1, round((b - a) / paso))
                r += [a + (b - a) * k / m for k in range(1, m + 1)]
            return r
        per = reg == "sillar"      # esta franja se repite en vertical cada 1 celda: se corta ahí
        if per and v0 is None:
            v0 = 0.0
        if per:
            k = math.floor(v0) + 1
            while k < v0 + H - 1e-4:
                if v0 + H - k > 1e-4:
                    zs.add(v0 + H - k)
                k += 1
        xs, zs = llenar(xs), llenar(zs)
        # el revoque no se repite en vertical: se estira apenas o se parte
        ev = 1.0 if per else min(1.0, (al - 0.03) / (H * denso))
        v0 = s.r.uniform(0.01, max(0.011, al - H * ev * denso - 0.01)) if v0 is None else v0
        cache = {}

        def pv(x, z, vuelta=0):
            if corte:
                z = min(z, corte(x))
            k = (round(x, 5), round(z, 5), vuelta)
            if k not in cache:
                cache[k] = s.vert(o + d * x + ARRIBA * z, n, uvr(reg, u0 + x * denso, v0 + (H - z) * ev * denso - vuelta), t)
            return cache[k]
        for xa, xb in zip(xs, xs[1:]):
            for za, zb in zip(zs, zs[1:]):
                xm, zm = (xa + xb) / 2, (za + zb) / 2
                if any(hx < xm < hx + hw and hz < zm < hz + hh for hx, hz, hw, hh in huecos):
                    continue
                if corte and max(corte(xa), corte(xb)) <= za + 1e-6:
                    continue
                q = math.floor(v0 + H - zm) if per else 0
                a, b, c, e = pv(xa, za, q), pv(xb, za, q), pv(xb, zb, q), pv(xa, zb, q)
                if len({a, b, c}) == 3:
                    s.tri(a, b, c)
                if len({a, c, e}) == 3:
                    s.tri(a, c, e)
        for hx, hz, hw, hh in huecos:
            q = [o + d * hx + ARRIBA * hz, o + d * (hx + hw) + ARRIBA * hz, o + d * (hx + hw) + ARRIBA * (hz + hh), o + d * hx + ARRIBA * (hz + hh)]
            m = sum(q, V((0, 0, 0))) / 4
            for i in range(4):
                a, b = q[i], q[(i + 1) % 4]
                l = (b - a).length
                s.cara([a, b, b - n * fondo, a - n * fondo], [uvr(reg, u0, v0 + 0.02), uvr(reg, u0 + l, v0 + 0.02), uvr(reg, u0 + l, v0 + 0.02 + fondo), uvr(reg, u0, v0 + 0.02 + fondo)],
                       m - (a + b) / 2, tuple(k * 0.8 for k in t))
            if not vacio:
                s.cara([p - n * fondo for p in q], [uvr(tapa, 0.03, 0.3), uvr(tapa, 0.08, 0.3), uvr(tapa, 0.08, 0.05), uvr(tapa, 0.03, 0.05)], n, (1, 1, 1))

    def tejado(s, a0, a1, c0, c1, tono=(1, 1, 1), hundir=None, pinta=None, faltan=.012, grueso=.020, u=None, abajo=True, suelto=1.0):
        """Faldón de tablillas levantadas, entre el alero a0-a1 y la cumbrera c0-c1 (de izquierda a derecha mirándolo de frente).
        Cada tablilla cae justo sobre la que está dibujada en la franja «tejado». pinta(hilada desde el alero, x de 0 a 1) = va del color del
        reino; sin pinta, madera pelada. suelto = cuánto se levanta y se tuerce cada una."""
        a0, a1, c0, c1 = V(a0), V(a1), V(c0), V(c1)
        eje = (a1 - a0).normalized()
        n = (a1 - a0).cross(((c0 + c1) - (a0 + a1)) / 2)
        n = (n if n.z > 0 else -n).normalized()
        baja = eje.cross(n)
        baja = baja if baja.z < 0 else -baja
        o = (a0 + a1) / 2
        S = (o - (c0 + c1) / 2).dot(baja)               # largo de la pendiente
        cm = o - baja * S
        xs = lambda q: ((c0 + (a0 - c0) * q - cm).dot(eje), (c1 + (a1 - c1) * q - cm).dot(eje))
        hundir = hundir or (lambda p: 0.0)
        FH = FILA_TEJA / PX
        filas = max(2, round(S / FH))
        fh = S / filas
        u0 = s.r.uniform(0, 8) if u is None else u
        r = random.Random(int(u0 * 1e4))
        pos = lambda x, z, e: (lambda p: p + n * e + V((0, 0, hundir(p))))(cm + eje * x + baja * z)
        f0 = r.randrange(HILERAS)
        W = max(xs(0)[1] - xs(0)[0], xs(1)[1] - xs(1)[0])
        medio = -W / 2

        def vieja(q):
            """Tono de una tablilla según dónde está: (color, cuánto musgo). Lenguas de musgo que bajan desde la sombra y mugre en el alero."""
            z = (q - cm).dot(baja)
            x = (q - cm).dot(eje)
            mu = max(0.0, min(1.0, (ruido((x * 1.0, z * .45, 1), 5.5, u0) + .55 * ruido((x, z, 2), 15, u0) + .35 * (z / S) - .30) * 2.2))
            os = max(0.0, min(1.0, (ruido((x * 1.0, z * .22, 3), 8.0, u0) + .25) * 1.1))
            k = (1.10 - .30 * os) * (1 - .25 * max(0.0, 1 - (S - z) / .07)) * (1 - .18 * max(0.0, 1 - z / .06))
            return tuple(k * (1 - mu * (1 - c)) for c in (.52, .70, .36)), mu

        def tablillas():
            """Cada tablilla con todo su azar, que es el mismo de cerca y de lejos: (hilada, sus cuatro puntos en el techo, cuánto baja de más, cuánto se
            levanta, alabeo, tono, si va pintada). La que falta sale con tono None."""
            cortes, ini = cortes_tejado(), (u0 * PX) % ANCHO
            for f in range(filas):
                za, zb = f * fh, (f + 1) * fh
                (la, ra), (lb, rb) = xs(max(0, za / S)), xs(min(1, zb / S))
                for vuelta in (0, ANCHO, 2 * ANCHO):
                    for x0, x1, dz, al in cortes[(f0 + f) % HILERAS]:
                        xa, xb = (x0 + vuelta - ini) / PX + medio, (x1 + vuelta - ini) / PX + medio
                        if xb < min(la, lb) or xa > max(ra, rb):
                            continue
                        ta, tb = max(xa, la), min(xb, ra)
                        ba, bb = max(xa, lb), min(xb, rb)
                        if bb - ba < .004 and tb - ta < .004:
                            continue
                        lugar = min(ta, ra), max(tb, la), min(ba, rb), max(bb, lb)
                        if r.random() < faltan:
                            yield f, lugar, 0, 0, 0, None, 0.0
                            continue
                        lev = grueso * (1 + suelto * (r.uniform(-.25, .55) + (.7 if r.random() < .04 else 0)))
                        al = al * grueso * .22 * suelto
                        k = r.uniform(.86, 1.12)
                        cv, mu = vieja(pos(lugar[2] + .0012, zb + dz / PX, lev - al))
                        pint = 1.0 if pinta and pinta(filas - 1 - f, ((xa + xb) / 2 - lb) / max(.01, rb - lb)) and r.random() > .05 + .5 * mu * (mu > .55) else 0.0
                        yield f, lugar, dz / PX, lev, al, tuple(h * k * c for h, c in zip(tono, cv)), pint
        if BAJO and pinta:
            # Los techos pintados son lo que se recuerda: cada paño junta las tablillas vecinas que van iguales, y lo pintado, lo pelado y lo que falta caen
            # justo donde caen de cerca. Con una cuadrícula aparte, los manchones saltaban de lugar al acercarse
            panos = []
            for f, (ta, tb, ba, bb), _, _, _, t, pint in sorted(tablillas(), key=lambda q: (q[0], q[1][2])):
                an = max(bb - ba, tb - ta)
                q = panos[-1] if panos else None
                if q and q["f"] == f and (q["t"] is None) == (t is None) and q["pint"] == pint and max(bb, tb) - min(q["x"][0], q["x"][2]) < .17:
                    q["x"][1], q["x"][3] = tb, bb
                    if t:
                        q["t"] = tuple((a * q["an"] + b * an) / (q["an"] + an) for a, b in zip(q["t"], t))
                    q["an"] += an
                else:
                    panos.append({"f": f, "x": [ta, tb, ba, bb], "t": t, "pint": pint, "an": an})
            for w in panos:
                za, zb, fv, (ta, tb, ba, bb) = w["f"] * fh, (w["f"] + 1) * fh + .004, (f0 + w["f"]) % HILERAS, w["x"]
                falta = w["t"] is None
                e = .001 if falta else grueso
                q = [pos(ta, za, .001 if falta else .003), pos(tb, za, .001 if falta else .003), pos(bb, zb, e), pos(ba, zb, e)]
                uv = [uvr("tejado", u0 + (p - cm).dot(eje) - medio, fv * FH + h) for p, h in zip(q, (0, 0, FH, FH))]
                s.cara(q, uv, n, w["t"] or (.30, .28, .26), x=w["pint"])
                if not falta:                      # el canto, del color de su paño: gris de punta a punta, el techo se veía a rayas
                    s.cara([q[3], q[2], q[2] - n * grueso, q[3] - n * grueso], [uv[3], uv[2], (uv[2][0], uv[2][1] + .002), (uv[3][0], uv[3][1] + .002)], baja, tuple(h * .50 for h in w["t"]), x=w["pint"])
        elif BAJO:
            seg, salto = max(1, round(W / .24)), 2
            for f in range(0, filas, salto):
                k = min(salto, filas - f)
                za, zb = f * fh, (f + k) * fh + .004
                (la, ra), (lb, rb) = xs(za / S), xs(min(1, zb / S))
                for i in range(seg):
                    q = [pos(la + (ra - la) * i / seg, za, .003), pos(la + (ra - la) * (i + 1) / seg, za, .003), pos(lb + (rb - lb) * (i + 1) / seg, zb, grueso), pos(lb + (rb - lb) * i / seg, zb, grueso)]
                    fv = (f0 + f) % HILERAS
                    if fv + k > HILERAS:       # las dos hiladas tienen que ser seguidas en la franja
                        fv = 0
                    uv = [uvr("tejado", u0 + (p - cm).dot(eje) - medio, fv * FH + h) for p, h in zip(q, (0, 0, k * FH, k * FH))]
                    s.cara(q, uv, n, [tuple(a * b for a, b in zip(tono, vieja(e)[0])) for e in q], x=0.0)
                b0, b1 = pos(lb, zb, grueso), pos(rb, zb, grueso)
                s.cara([b0, b1, b1 - n * grueso, b0 - n * grueso], [uvr("tejado", u0, .02), uvr("tejado", u0 + .3, .02), uvr("tejado", u0 + .3, .03), uvr("tejado", u0, .03)], baja, tuple(h * .45 for h in tono))
        else:
            for f, (ta, tb, ba, bb), dz, lev, al, t, pint in tablillas():
                if t is None:
                    continue
                za, zz, fv, g = f * fh, (f + 1) * fh + dz, (f0 + f) % HILERAS, .0012
                q = [pos(ta + g, za - .3 * fh, .002), pos(tb - g, za - .3 * fh, .002), pos(bb - g, zz, lev + al), pos(ba + g, zz, lev - al)]
                uv = [uvr("tejado", u0 + (p - cm).dot(eje) - medio, fv * FH + h) for p, h in zip(q, (0, 0, FH + dz - .002, FH + dz - .002))]
                s.cara(q, uv, n, t, x=pint)
                s.cara([q[3], q[2], q[2] - n * (lev + .002), q[3] - n * (lev + .002)], [uv[3], uv[2], (uv[2][0], uv[2][1] + .002), (uv[3][0], uv[3][1] + .002)], baja, tuple(h * .50 for h in t), x=pint)
        # el entablado de abajo, por arriba y por abajo
        seg = 2 if BAJO else 5
        for dz, sg in ((-.002, 1), (-.022, -1)) if abajo else ((-.002, 1),):
            if BAJO and sg > 0:
                continue

            def f(i, j):
                q = j / 2
                l, d = xs(q)
                return pos(l + (d - l) * i / seg, S * q, dz), uvr("tabla", .1 + W * i / seg, .02 + .2 * q), (.42, .40, .38)
            s.grilla(f, seg, 2, hacia=n * sg)

    def faldon_paja(s, a0, a1, c0, c1, tono=(1, 1, 1), hundir=None, capa=.030, esp=.09, u=None, mechones=1.0, seg=.045, redondo=.05):
        """Faldón de paja por capas. Las capas del modelo terminan donde terminan las dibujadas en la franja «paja». esp = lo gruesa que es: es lo
        que se ve en el alero, cortado a pique y con las puntas de los tallos."""
        a0, a1, c0, c1 = V(a0), V(a1), V(c0), V(c1)
        eje = (a1 - a0).normalized()
        n = (a1 - a0).cross(((c0 + c1) - (a0 + a1)) / 2)
        n = (n if n.z > 0 else -n).normalized()
        baja = eje.cross(n)
        baja = baja if baja.z < 0 else -baja
        o = (a0 + a1) / 2
        S = (o - (c0 + c1) / 2).dot(baja)
        cm = o - baja * S
        xs = lambda q: ((c0 + (a0 - c0) * q - cm).dot(eje), (c1 + (a1 - c1) * q - cm).dot(eje))
        hundir = hundir or (lambda p: 0.0)
        W = max(xs(0)[1] - xs(0)[0], xs(1)[1] - xs(1)[0])
        u0 = s.r.uniform(0, 8) if u is None else u
        r = random.Random(int(u0 * 1e4) + 5)
        nu = max(2, round(W / (seg * (3.2 if BAJO else 1))))
        sem = u0

        def pos(x, z, e):
            p = cm + eje * x + baja * z
            e = e + .010 * ruido(p, 5.0, sem) + .012 * ruido(p, 2.2, sem + 3)
            return p + n * e + V((0, 0, hundir(p)))
        medio = -W / 2
        fin = lambda f, x: borde_paja(f, ((u0 + x - medio) * PX) % ANCHO) / PX
        desde = REG["paja"][3] / PX - S                   # la última capa termina siempre en el alero
        ncap = CAPAS
        largo = lambda f, x: fin(f, x) - desde if f < ncap - 1 else S + (fin(ncap - 1, x) - REG["paja"][3] / PX) * .8 + .02
        franja = REG["paja"][3] / PX
        bordes = []
        for f in range(ncap):
            zmin = min(largo(f, medio + W * i / nu) for i in range(nu + 1))
            if zmin < .03:
                continue
            filas = [0.0, .35, .75, 1.0] if not BAJO else [0.0, .6, 1.0]

            def sup(i, j):
                h = filas[j]
                xt = i / nu
                x_ = medio + W * xt
                z0 = max(0.0, largo(f - 1, x_) - .035) if f else 0.0
                z1 = largo(f, x_)
                z = z0 + (z1 - z0) * h
                q = min(1, max(0, z / S))
                l, d = xs(q)
                x = l + (d - l) * xt
                e = esp + capa * h ** .8 * (1 + .35 * ruido((x_ * 9, f, sem), 1))
                e *= min(1.0, .45 + z / redondo * .55) if redondo else 1
                k = 1 + .10 * ruido((x_, z, f), 6, sem)
                return pos(x, z, e), uvr("paja", (u0 + x - medio), min(franja - .004, max(.004, z + desde))), (tono[0] * k, tono[1] * k, tono[2] * k)
            s.grilla(sup, nu, len(filas) - 1, hacia=n)
            j1 = len(filas) - 1
            ult = f == ncap - 1
            for i in range(nu):                      # el canto de la capa; el de la última es el alero, con todo su grueso
                p, q = sup(i, j1), sup(i + 1, j1)
                uu = r.uniform(.02, 1.5)
                k = r.uniform(.88, 1.1)
                if ult:
                    h = esp + capa
                    s.canto_paja((p[0], q[0]), (p[0] - n * h - baja * h * .30, q[0] - n * h - baja * h * .30), baja, k, tono, uu)
                else:
                    h = capa * .95
                    s.cara([p[0], q[0], q[0] - n * h - baja * h * .35, p[0] - n * h - baja * h * .35], [uvr("corte", uu, .004), uvr("corte", uu + .05, .004), uvr("corte", uu + .05, .08), uvr("corte", uu, .08)],
                           baja, [tuple(c * k for c in tono)] * 2 + [tuple(c * k * .5 for c in tono)] * 2)
                if ult:
                    bordes.append((p[0], q[0]))
                if not BAJO:
                    for _ in range(int((3 if ult else 1.6) * mechones + r.random())):
                        a = p[0].lerp(q[0], r.random())
                        l, w = r.uniform(.018, .05) * (1.25 if ult else 1), r.uniform(.004, .010)
                        d = (baja + n * r.uniform(-.55, .15) + eje * r.uniform(-.45, .45)).normalized()
                        uu, k = r.uniform(0, 8), r.uniform(.75, 1.25)
                        s.cara([a - eje * w - baja * .012, a + eje * w - baja * .012, a + d * l], [uvr("paja", uu, .52), uvr("paja", uu + .02, .52), uvr("paja", uu + .01, .57)], n + baja * .4, tuple(c * k for c in tono))
        # por debajo del alero
        l, d = xs(1)
        lt, dt = xs(.55)
        pb = [pos(l, S, .0), pos(d, S, .0), pos(dt, S * .55, 0), pos(lt, S * .55, 0)]
        s.cara(pb, [uvr("paja", 0, .3), uvr("paja", .5, .3), uvr("paja", .5, .1), uvr("paja", 0, .1)], -n, (.42, .40, .36))
        return dict(pos=pos, xs=xs, S=S, n=n, eje=eje, baja=baja, bordes=bordes)

    def canto_paja(s, arriba, abajo, fuera, k=1.0, tono=(1, 1, 1), u=0.0):
        """Un tramo del borde grueso: entre dos puntos de arriba y los dos de abajo, con panza y las puntas de los tallos a la vista."""
        a, b, c, d = V(arriba[0]), V(arriba[1]), V(abajo[1]), V(abajo[0])
        la, h = min(.25, (b - a).length), (a - d).length
        v = min(.27, h * 1.6)
        f = V(fuera).normalized()
        t = lambda q: tuple(e * k * q for e in tono)
        if BAJO:
            s.cara([a, b, c, d], [uvr("corte", u, .006), uvr("corte", u + la, .006), uvr("corte", u + la, v), uvr("corte", u, v)], f, [t(1.14)] * 2 + [t(.50)] * 2)
            return
        m0, m1 = a.lerp(d, .46) + f * h * .14, b.lerp(c, .46) + f * h * .14
        na, nd = (f + (a - d) / h * .8).normalized(), (f - (a - d) / h * .5).normalized()
        s.cara([a, b, m1, m0], [uvr("corte", u, .006), uvr("corte", u + la, .006), uvr("corte", u + la, v * .46), uvr("corte", u, v * .46)], f, [t(1.18)] * 2 + [t(.98)] * 2, normales=[na, na, f, f])
        s.cara([m0, m1, c, d], [uvr("corte", u, v * .46), uvr("corte", u + la, v * .46), uvr("corte", u + la, v), uvr("corte", u, v)], f, [t(.98)] * 2 + [t(.46)] * 2, normales=[f, f, nd, nd])

    def rollo_paja(s, pts, r=.045, tono=(1, 1, 1), varas=True, n=8, chato=.7):
        """Burlete de paja que tapa la cumbrera o una limatesa, atado con varas de avellano."""
        pts = [V(p) for p in pts]
        if BAJO:
            n, pts = 5, [pts[0]] + pts[2:-1:2] + [pts[-1]] if len(pts) > 3 else pts
        L = [0]
        for a, b in zip(pts, pts[1:]):
            L.append(L[-1] + (b - a).length)
        u0 = s.r.uniform(0, 8)
        dirs = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]

        def f(i, j):
            d = dirs[i]
            lat = d.cross(ARRIBA).normalized()
            up = lat.cross(d)
            a = math.pi * (j / n) * 1.12 - .06 * math.pi
            rr = r * (1 + .18 * ruido((L[i] * 6, a, u0), 1.3))
            return pts[i] + lat * math.cos(a) * rr * 1.25 + up * math.sin(a) * rr * chato, uvr("paja", (u0 + L[i]), .03 + .16 * abs(j / n - .5) * 2), tuple(c * (1.02 - .22 * abs(j / n - .5) * 2) for c in tono)
        s.grilla(f, len(pts) - 1, n, hacia=lambda p: ARRIBA)
        for i, sg in ((0, -1), (len(pts) - 1, 1)):
            q = [f(i, j)[0] for j in range(n + 1)]
            s.cara(q, [uvr("corte", .1 + .02 * j, .03 + .05 * (j % 2)) for j in range(n + 1)], dirs[i] * sg, tuple(c * .8 for c in tono))
        if varas and not BAJO:
            k = max(3, round(L[-1] / .07))
            for sg in (-1, 1):
                ant = None
                for i in range(k + 1):
                    x = L[-1] * (i + .0) / k
                    j = next(q for q in range(len(L) - 1) if L[q + 1] >= x - 1e-6)
                    t = (x - L[j]) / max(1e-6, L[j + 1] - L[j])
                    d = dirs[j]
                    lat = d.cross(ARRIBA).normalized()
                    up = lat.cross(d)
                    a = math.radians(28 if i % 2 else 62)
                    p = pts[j].lerp(pts[j + 1], t) + lat * sg * math.cos(a) * r * 1.32 + up * math.sin(a) * r * (chato + .1)
                    if ant is not None:
                        s.viga(ant, p, .008, .008, bisel=0, caps=False, tono=s.r.uniform(.55, .8))
                    ant = p

    @pieza
    def tabla(s, p0, p1, ancho, grueso=.016, afuera=(0, -1, 0), tono=None, fila=None, segs=1, comba=.0, rota=.0, dorso=False, x=None):
        """Tabla ancha partida a hacha, de p0 a p1, con la franja «tablon». 'afuera' es para dónde mira su cara; usa una fila entera del atlas, así
        los cantos gastados caen en los cantos. 'rota' = cuánto le falta, despareja, en la punta p1."""
        p0, p1 = V(p0), V(p1)
        eje = p1 - p0
        L = eje.length
        t = por(terna(tono if tono is not None else 1.0), s.r.uniform(.84, 1.12))
        fl = fila if fila is not None else s.r.randrange(REG["tablon"][3] // RENGLON)
        q1, q2 = s.r.uniform(-1, 1), s.r.uniform(-1, 1)
        k = 3 if rota and not BAJO else 1       # la punta rota tiene varios dientes
        dientes = [s.r.uniform(0, rota) for _ in range(4)]
        if L < 1e-5:
            return
        u0 = s.r.uniform(.02, max(.021, ancho_reg("tablon") - L - .03))
        eu = min(1.0, (ancho_reg("tablon") - .05) / L)
        segs = 1 if BAJO else segs
        eje.normalize()
        n = V(afuera) - eje * eje.dot(V(afuera))
        n.normalize()
        lado = eje.cross(n)
        lv = T1 * min(.97, max(.4, ancho / .10))
        v0 = (fl + .5) * T1 - lv / 2
        a = ancho / 2

        def punto(f, l):
            return p0 + eje * (L * f) + lado * (l * a) + n * (comba * q1 * math.sin(math.pi * f) + comba * .6 * q2 * l * (f - .5))
        for i in range(segs):
            f0, f1 = i / segs, (i + 1) / segs
            ult = i == segs - 1
            ls = [-1 + 2 * j / k for j in range(k + 1)] if ult else [-1, 1]
            pts = [punto(f0, -1), punto(f0, 1)] + [punto(max(f0 + .02, f1 - (dientes[j] / L if ult else 0)), ls[j]) for j in range(len(ls) - 1, -1, -1)]
            uvs = [uvr("tablon", u0 + (q - p0).dot(eje) * eu, v0 + lv * (.5 + .5 * (q - p0).dot(lado) / a)) for q in pts]
            s.cara([q + n * grueso / 2 for q in pts], uvs, n, t, x=x)
            if dorso:
                s.cara([q - n * grueso / 2 for q in pts], uvs, -n, por(t, .7), x=x)
            for sg in (-1, 1):
                A, B = punto(f0, sg), punto(f1, sg) - (eje * dientes[k if sg > 0 else 0] if ult else V((0, 0, 0)))
                u = (u0 + L * f0 * eu, u0 + L * f1 * eu)
                s.cara([A + n * grueso / 2, B + n * grueso / 2, B - n * grueso / 2, A - n * grueso / 2],
                       [uvr("tablon", u[0], v0 + lv * .4), uvr("tablon", u[1], v0 + lv * .4), uvr("tablon", u[1], v0 + lv * .4 + grueso), uvr("tablon", u[0], v0 + lv * .4 + grueso)], lado * sg, por(t, .82), x=x)
        for f, sg in ((0, -1), (1, 1)) if not BAJO or grueso >= .018 else ():
            e = [q - eje * (dientes[0] if sg > 0 else 0) for q in (punto(f, -1), punto(f, 1))]
            s.cara([e[0] + n * grueso / 2, e[1] + n * grueso / 2, e[1] - n * grueso / 2, e[0] - n * grueso / 2],
                   [uvr("testa", .1, .2), uvr("testa", .1 + min(ancho, .2), .2), uvr("testa", .1 + min(ancho, .2), .2 + grueso), uvr("testa", .1, .2 + grueso)], eje * sg, por(t, 1.05), x=x)

    @pieza
    def laja(s, c, a, b, n, w, h, prof, tono=None, tosca=1.0):
        """Una piedra grande de muro, tallada: mira hacia n, mide w a lo largo de a y h a lo largo de b, y sale 'prof' de la pared.
        La cara es casi plana y los cantos vivos: con normales redondas parecía una bolsa de arena. 32 triángulos de cerca; 10 de lejos."""
        c, a, b, n = V(c), V(a), V(b), V(n)
        k, q = s.r.uniform(.80, 1.20), s.r.gauss(0, .045)
        t = por(terna(tono if tono is not None else 1.0), (k * (1 + q), k * .99, k * (.98 - q)))
        an, al = ancho_reg("roca"), alto_reg("roca")
        hv = min(h, al - .04)
        u0, v0 = s.r.uniform(.08, max(.081, an - w - .10)), s.r.uniform(.015, max(.016, al - hv - .02))
        esq = [(s.r.uniform(-.13, .13) * tosca, s.r.uniform(-.13, .13) * tosca) for _ in range(4)]
        gi, gj, sem = s.r.gauss(0, .22) * tosca, s.r.gauss(0, .22) * tosca, s.r.uniform(0, 99)
        qui = [s.r.uniform(.0, .55) if s.r.random() < .45 else 0 for _ in range(4)]     # esquinas que perdieron un pedazo
        bw, bh = min(.42, .030 / w), min(.42, .026 / h)      # ancho del canto, en proporción
        lu = [-1, -1 + 2 * bw, gi * .3, 1 - 2 * bw, 1]
        lv = [-1, -1 + 2 * bh, gj * .3, 1 - 2 * bh, 1]

        def f(u, v):
            au, av = (u + 1) / 2, (v + 1) / 2
            dx = (esq[0][0] * (1 - au) + esq[1][0] * au) * (1 - av) + (esq[3][0] * (1 - au) + esq[2][0] * au) * av
            dy = (esq[0][1] * (1 - au) + esq[1][1] * au) * (1 - av) + (esq[3][1] * (1 - au) + esq[2][1] * au) * av
            bor = max(abs(u), abs(v)) >= 1
            r = 1 - .07 * (abs(u) * abs(v)) ** 4
            q = qui[(0 if v < 0 else 3) if u < 0 else (1 if v < 0 else 2)] * (abs(u * v)) ** 2
            z = -.35 if bor else 1 + gi * u + gj * v + .22 * tosca * ruido((u * 1.6, v * 1.6, 0), 1.2, sem) - q
            p = c + a * (w / 2 * (u * r + dx)) + b * (h / 2 * (v * r + dy)) + n * prof * z
            nn = (n * (.32 if bor else 1.0) + a * (gi * -.25 * prof / w * 4 + (u if abs(u) >= 1 else u * .30)) + b * (gj * -.25 * prof / h * 4 + (v if abs(v) >= 1 else v * .30))).normalized()
            fu, fv = (prof * 1.2 * (1 if q_ > 0 else -1) if abs(q_) >= 1 else 0 for q_ in (u, v))       # el canto baja: la textura también, o se estira en rayas
            return p, nn, uvr("roca", u0 + au * w + fu, min(al - .004, max(.004, v0 + (1 - av) * hv - fv))), por(t, .60 if bor else 1.0 + .10 * q)
        if not BAJO and w * h > .026:
            ids = [[s.vert(*f(u, v)) for v in lv] for u in lu]
            for i in range(4):
                for j in range(4):
                    A, B, C, D = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
                    s.tri(A, B, C)
                    s.tri(A, C, D)
        else:
            k = [f(u, v) for u, v in ((lu[1], lv[1]), (lu[3], lv[1]), (lu[3], lv[3]), (lu[1], lv[3]))]
            o = [f(u, v) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            # las grandes, de lejos, con la luz de las de cerca: con cada cara plana eran cajas de canto recto, y al acercarse se redondeaban
            como = lambda *q: [e[1] for e in q] if w * h > .026 else None
            s.cara([e[0] for e in k], [e[2] for e in k], n, t, normales=como(*k))
            for i, d in enumerate((-b, a, b, -a)):
                j = (i + 1) % 4
                s.cara([k[i][0], k[j][0], o[j][0], o[i][0]], [k[i][2], k[j][2], o[j][2], o[i][2]], d + n * .7, [por(t, 1.05)] * 2 + [por(t, .60)] * 2, normales=como(k[i], k[j], o[j], o[i]))

    @pieza
    def muro_piedra(s, c, nor, alto, hiladas=5, ancho=(.13, .30), prof=.035, talud=.05, tono=PARDO, tosca=1.0, huecos=(), dorso=None, z0=-.02, partir=.12, fondo=True):
        """Muro de bloques grandes e irregulares a lo largo de la línea c (puntos en el suelo) con 'nor' = afuera en cada punto.
        alto: número o función del recorrido (0 a 1). tono: una terna, o una función del recorrido y la altura (0 a 1) que la da.
        huecos = [(s0, s1, za, zb)] en celdas de recorrido: ahí no hay piedras. dorso = espesor: hace también la cara de atrás.
        Devuelve lugar(s, z, fuera) -> punto, en(s) -> (punto, afuera), y el largo."""
        c = [V(p) for p in c]
        L = [0.0]
        for p, q in zip(c, c[1:]):
            L.append(L[-1] + (q - p).length)
        T = L[-1]
        al = alto if callable(alto) else (lambda f: alto)
        pinta = tono if callable(tono) else (lambda f, z: terna(tono))

        def en(x):
            x = min(max(x, 0), T)
            k = 0
            while k < len(L) - 2 and L[k + 1] < x:
                k += 1
            f = (x - L[k]) / max(1e-9, L[k + 1] - L[k])
            return c[k].lerp(c[k + 1], f), V(nor[k]).lerp(V(nor[min(k + 1, len(nor) - 1)]), f).normalized()

        def lugar(x, z, fuera=0.0):
            p, n = en(x)
            H = al(x / T)
            return p + n * (fuera + talud * max(0, 1 - z / H) ** 1.4) + ARRIBA * z
        # el fondo que asoma por las juntas: mampostería chica, metida para adentro y en sombra
        curvo = len(c) > 2
        nx = max(1, round(T / ((.22 if BAJO else .16) if curvo else (.6 if BAJO else .3))))
        u0, v1 = s.r.uniform(0, 4), alto_reg("mampo") - .012
        k0 = pinta(.5, .5)

        def pared(x, z):
            return lugar(x, z, -prof * .25), uvr("mampo", u0 + x, max(.01, v1 - z)), por(k0, .48)
        zs = [0, .22, .6, 1] if curvo else [0, .3, 1]
        xs = sorted({T * i / nx for i in range(nx + 1)} | {min(T, max(0, q)) for h in huecos for q in h[:2]})
        for xa, xb in zip(xs, xs[1:]) if fondo else ():
            tapado = [h for h in huecos if h[0] <= (xa + xb) / 2 <= h[1]]
            _, n = en((xa + xb) / 2)
            if tapado:
                for za, zb in ((z0, tapado[0][2]), (tapado[0][3], al(xa / T))):
                    if zb - za > .02:
                        q = [pared(xa, za), pared(xb, za), pared(xb, zb), pared(xa, zb)]
                        s.cara([e[0] for e in q], [e[1] for e in q], n, [e[2] for e in q])
                continue
            f = lambda x, t: pared(x, z0 + (al(x / T) - z0) * t)
            na, nb = en(xa)[1], en(xb)[1]
            for ta, tb in zip(zs, zs[1:]):
                q = [f(xa, ta), f(xb, ta), f(xb, tb), f(xa, tb)]
                s.cara([e[0] for e in q], [e[1] for e in q], n, [e[2] for e in q], normales=[na, nb, nb, na])
        for xa, xb in zip(xs, xs[1:]) if dorso else ():
            q = []
            for x, z in ((xa, z0), (xb, z0), (xb, al(xb / T)), (xa, al(xa / T))):
                p, n = en(x)
                q.append((p - n * dorso + ARRIBA * z, uvr("mampo", u0 + x + 1, max(.01, v1 - z)), por(k0, 1.0)))
            s.cara([e[0] for e in q], [e[1] for e in q], -n, [e[2] for e in q])
        # las piedras, en hiladas que suben y bajan
        cor = [0.0]
        for _ in range(hiladas):
            cor.append(cor[-1] + s.r.uniform(.72, 1.3) * (1.25 if len(cor) == 1 else 1))
        cor = [q / cor[-1] for q in cor]
        for h in range(hiladas):
            x = -s.r.uniform(0, ancho[0]) if curvo else 0.0
            while x < T - .02:
                w = s.r.uniform(*ancho)
                if T - x - w < ancho[0] * .6:
                    w = T - x
                x1 = min(x + w, T)
                xm = (max(x, 0) + x1) / 2
                H = al(xm / T)
                on = .022 * ruido((xm * 2.2, h, 0), 1, 3) if 0 < h else 0
                za, zb = z0 + (H - z0) * cor[h] + on, z0 + (H - z0) * cor[h + 1] + (.022 * ruido((xm * 2.2, h + 1, 0), 1, 3) if h < hiladas - 1 else 0)
                dos = s.r.random() < partir and w < sum(ancho) / 2 and zb - za > .09
                sale = s.r.uniform(.75, 1.35)
                if not any(x1 > e[0] - .01 and x < e[1] + .01 and zb > e[2] - .02 and za < e[3] + .02 for e in huecos):
                    zm = (za + zb) / 2
                    p, n = lugar(xm, zm), en(xm)[1]
                    b = (lugar(xm, zb) - lugar(xm, za)).normalized()
                    a = b.cross(n).normalized()
                    n = a.cross(b)
                    t = pinta(xm / T, zm / H)
                    if dos:
                        for q in (-.25, .25):
                            s.laja(p + b * (zb - za) * q, a, b, n, x1 - max(x, 0) - .010, (zb - za) / 2 - .010, prof * sale * .8, t, tosca)
                    else:
                        s.laja(p, a, b, n, x1 - max(x, 0) - .010, zb - za - .010, prof * sale, t, tosca)
                x = x1
        return lugar, en, T

    def roca(s, c, r, achata=.7, tono=None, reg="piedra"):
        """Peñasco: cubo inflado y golpeado por el ruido, con normales suaves (48 triángulos)."""
        c = V(c)
        k = tono or s.r.uniform(.52, .82)
        q = s.r.uniform(-.04, .05)
        t = (k * (1 + q), k * .97, k * (.95 - q))
        sem = s.r.uniform(0, 99)
        giro = Matrix.Rotation(s.r.uniform(0, 6.28), 3, 'Z')
        est = V((s.r.uniform(.8, 1.25), s.r.uniform(.8, 1.1), achata))
        for eje in range(3):
            for sg in (-1, 1):
                if eje == 2 and sg < 0:
                    continue
                o = [i for i in range(3) if i != eje]
                u0, v0 = s.r.uniform(.02, 1.9), s.r.uniform(.005, .03)

                def f(i, j):
                    p = V((0, 0, 0))
                    p[eje], p[o[0]], p[o[1]] = sg, i - 1, j - 1
                    p = p.normalized() * (1 + .12 * (abs(p[o[0]]) + abs(p[o[1]])))
                    p *= 1 + .30 * ruido(p, 1.3, sem)
                    p = giro @ V((p.x * est.x, p.y * est.y, p.z * est.z)) * r
                    return c + p, uvr(reg, u0 + i * r * .9, v0 + j * .045), t
                if BAJO:
                    s.grilla(lambda i, j: f(2 * i, 2 * j), 1, 1, hacia=lambda p: V(p) - c)
                else:
                    s.grilla(f, 2, 2, hacia=lambda p: V(p) - c)

    # ---------- terminar ----------
    def pegar(s, otra, M=None):
        """Suma otra malla ya terminada, movida por M."""
        M = M or Matrix.Identity(4)
        R = M.to_3x3()
        b = len(s.P)
        s.P += [M @ p for p in otra.P]
        s.N += [(R @ n).normalized() for n in otra.N]
        s.UV += otra.UV
        s.C += otra.C
        s.X += otra.X
        s.T += [(a + b, c + b, d + b) for a, c, d in otra.T]
        s.manchas += [(M @ p, *q) for p, *q in otra.manchas]
        if hasattr(otra, "A"):
            s.A = getattr(s, "A", []) + otra.A

    def sumar(s, otra):
        """Suma otra malla ya cerrada, con sus paños: queda como si se hubieran hecho juntas."""
        b = len(s.P)
        s.pegar(otra)
        s.G += otra.G
        s.paneles += [([(a + b, c + b, d + b) for a, c, d in ts], {i + b: p for i, p in q.items()}, w, h) for ts, q, w, h in otra.paneles]

    def deformar(s, amp=0.02, esc=1.6, sem=0.0, vertical=0.5, inclina=(0, 0)):
        """Tuerce todo junto con ruido suave: nada queda a escuadra y no se abren juntas."""
        for i, p in enumerate(s.P):
            k = min(1.0, max(0.0, p.z / 0.25))
            s.P[i] = V((p.x + (ruido(p, esc, sem) * amp + inclina[0] * p.z) * k, p.y + (ruido(p, esc, sem + 3) * amp + inclina[1] * p.z) * k,
                        p.z + ruido(p, esc, sem + 7) * amp * vertical * k))

    def separar(s, area=.035, fino=.075):
        """Marca en s.G los vértices de los paños grandes y arma s.paneles: [(triángulos, esquina a esquina en celdas por vértice)]."""
        padre = list(range(len(s.P)))

        def raiz(a):
            while padre[a] != a:
                padre[a] = padre[padre[a]]
                a = padre[a]
            return a
        for a, b, c in s.T:
            ra = raiz(a)
            padre[raiz(b)] = ra
            padre[raiz(c)] = ra
        grupos = {}
        for t in s.T:
            grupos.setdefault(raiz(t[0]), []).append(t)
        s.G = [False] * len(s.P)
        s.paneles = []
        for ts in grupos.values():
            ar = sum((s.P[b] - s.P[a]).cross(s.P[c] - s.P[a]).length for a, b, c in ts) / 2
            if ar < area:
                continue
            ids = sorted({i for t in ts for i in t})
            # las piezas curvas se aplanan con su UV del atlas, que ya está a escala; las planas, sobre su propio plano
            n0 = s.N[ids[0]]
            if all(s.N[i].dot(n0) > .995 for i in ids):
                h = n0.cross(ARRIBA)
                h = h.normalized() if h.length > .1 else V((1, 0, 0))
                v = n0.cross(h)
                q = {i: (s.P[i].dot(h), s.P[i].dot(v)) for i in ids}
            else:
                q = {i: (u * an / PX, v * al / PX) for i, (u, v, an, al) in ((i, atlas.de_quien(s.UV[i])) for i in ids)}
            x0, y0 = min(p[0] for p in q.values()), min(p[1] for p in q.values())
            q = {i: (a - x0, b - y0) for i, (a, b) in q.items()}
            w, h = max(p[0] for p in q.values()), max(p[1] for p in q.values())
            if min(w, h) < fino or not .4 < sum(abs((q[b][0] - q[a][0]) * (q[c][1] - q[a][1]) - (q[c][0] - q[a][0]) * (q[b][1] - q[a][1])) for a, b, c in ts) / 2 / ar < 2.5:
                continue
            for i in ids:
                s.G[i] = True
            s.paneles.append((ts, q, w, h))

    def hornear(s, rayos=40, dist=0.9, suelo=True, otras=(), suciedad=1.0, alto_suciedad=0.22, sem=0.0, mancha=.10):
        """Oclusión por vértice (con rebote del piso) y mugre en la base y los rincones, para las piezas chicas."""
        s.separar()
        P = [tuple(p) for p in s.P]
        T = list(s.T)
        for o in otras:
            b = len(P)
            P += [tuple(p) for p in o.P]
            T += [(a + b, c + b, d + b) for a, c, d in o.T]
        clave = [None if g else (round(p.x, 4), round(p.y, 4), round(p.z, 4), round(n.x, 2), round(n.y, 2), round(n.z, 2)) for p, n, g in zip(s.P, s.N, s.G)]
        unicos = {k: i for i, k in enumerate(clave) if k}
        ks = list(unicos)
        ao = oclusion(P, T, [tuple(s.P[unicos[k]]) for k in ks], [tuple(s.N[unicos[k]]) for k in ks], rayos, dist, suelo)
        ao = dict(zip(ks, np.clip(ao * 1.08, .30, 1.0).tolist()))      # el piso evita que un vértice enterrado manche toda la cara
        s.A = [ao[k] if k else 1.0 for k in clave]
        for i, p in enumerate(s.P):
            if s.G[i]:                      # paño grande: la mugre la pone mapa.py
                continue
            base = max(0.0, 1 - max(0.0, p.z) / (alto_suciedad * (1 + 0.6 * ruido(p, 5, sem)))) ** 1.3
            rin = max(0.0, 0.75 - s.A[i]) * 0.9
            q = min(1.0, (base * .8 + rin) * suciedad)
            k = 1 + mancha * ruido(p, 1.7, sem + 4) + mancha * .6 * ruido(p, 5.5, sem + 8)
            c = s.C[i]
            s.C[i] = tuple(c[j] * k * (1 - q * (1 - (.50, .46, .38)[j])) for j in range(3))

    def objeto(s, nombre, material="normando", padre=None):
        """Lo pasa a un objeto de Blender, listo para exportar. Las caras que usan el atlas de la etnia van con el segundo material: ver material_suyo()."""
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in s.P], [], s.T)
        idx = np.array(s.T, dtype=np.int32).ravel()
        capa = me.uv_layers.new(name="UVMap")
        uv = np.array(s.UV, dtype=np.float64).reshape(-1, 2)
        suyas = uv[:, 1] > APARTE / 2
        uv[suyas, 1] -= APARTE
        capa.data.foreach_set("uv", uv.astype(np.float32)[idx].ravel())
        capa2 = me.uv_layers.new(name="Propio")
        propio = np.array(getattr(s, "UV2", [(.002, .998)] * len(s.P)), dtype=np.float32)
        capa2.data.foreach_set("uv", propio[idx].ravel())
        col = me.color_attributes.new("Color", 'FLOAT_COLOR', 'POINT')
        c = np.ones((len(s.P), 4), dtype=np.float32)
        c[:, :3] = np.clip(np.array(s.C, dtype=np.float32) * 0.5, 0, 1)
        # el alfa lleva dos cosas: de 0 a 0,45 la oclusión de lo que no está pintado; de 0,55 a 1, la de lo pintado
        c[:, 3] = np.array(getattr(s, "A", [1.0] * len(s.P)), dtype=np.float32) * .45 + np.where(np.array(s.X) > .5, .55, 0)
        col.data.foreach_set("color", c.ravel())
        me.color_attributes.active_color = col
        me.normals_split_custom_set_from_vertices([tuple(n) for n in s.N])
        caras = suyas[idx.reshape(-1, 3)[:, 0]] if len(idx) else suyas[:0]
        for m in ([material] if not caras.all() or not len(caras) else []) + ([material_suyo(material)] if caras.any() else []):
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        if caras.any() and not caras.all():
            me.polygons.foreach_set("material_index", caras.astype(np.int32))
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(ob)
        if padre:
            ob.parent = padre
        return ob

    @property
    def tris(s):
        return len(s.T)


def material_suyo(material):
    """El segundo material de un modelo, con el atlas de la etnia y el mismo mapa propio: NOMBRE_suyo. Los que no tienen mapa propio son los de la
    etnia: normando -> vikinga, y normando_viento -> vikinga_viento."""
    return material.replace("normando", atlas.SUYO[0]) if material in ("normando", "normando_viento") else material + "_suyo"


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def exportar(ruta, objetos=None):
    for o in bpy.context.scene.objects:
        o.select_set(objetos is None or o in objetos)
    bpy.ops.export_scene.gltf(filepath=str(ruta), export_format='GLB', use_selection=True, export_yup=True, export_normals=True,
                              export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False,
                              export_materials='EXPORT', export_image_format='NONE', export_animations=False, export_skins=False,
                              export_morph=False, export_extras=False, export_apply=False)
