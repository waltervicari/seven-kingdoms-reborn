"""Lo que hay alrededor de una obra y se va cuando termina: estacas y cuerdas, banderas en las esquinas, tierra removida, pilas
de piedra y de madera que se gastan, andamios que crecen con el muro, escaleras, caballetes, la grúa y las herramientas.

Sirve para cualquier edificio: se le dice qué caja hay que rodear y busca solo dónde entra. Usa las mismas vigas, tubos y piedras del
constructor de mallas que se le pase. Cada cosa es una pieza con dos turnos: cuándo llega y cuándo se va.
Ejes de Blender. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from .piezas import ARRIMA, CAE, CRECE, CUELGA, MATERIAL, PARA, Pieza, caida

V = Vector
ARRIBA = V((0, 0, 1))
QUEDA = -1.0        # en p.dano: es material, se ve también cuando el edificio se desarma
DERECHO = 5.0       # en p.dano: al terminar la obra se baja derecho; volcado, atravesaría el edificio nuevo


class Utileria:
    def __init__(s, m, ed, banda=(.90, .975), semilla=3):
        """m = malla vacía donde se dibuja; ed = el edificio (piezas.Edificio) ya ordenado; banda = cuándo se desarma todo."""
        s.m, s.ed, s.banda = m, ed, banda
        s.piezas, s.hacia = [], {}
        s.r = random.Random(semilla)
        em = ed.m
        s.arbol = BVHTree.FromPolygons([tuple(p) for p in em.P], em.T, all_triangles=True)
        s.de = [0] * len(em.T)
        for p in ed.piezas:
            for t in p.tris:
                s.de[t] = p.id
        s.grua = None

    def pieza(s, hacer, turno, sale=None, modo=CAE, desde=(0, 0, .28), giro=(0, 0, 0), dura=.6, pivote=None, mat="madera", dano=9.0, fuera=None, sigue=None, hacia=None):
        """sigue = la pieza de la que cuelga: cae con ella (el trapo con su mástil). hacia = para dónde se vuelca, si importa."""
        m = s.m
        a, b = len(m.T), len(m.P)
        hacer()
        p = Pieza(id=len(s.piezas), tris=range(a, len(m.T)), mat=mat, rango=0, parte=None, hoja=False)
        s.piezas.append(p)
        P = m.P[b:]
        p.extra = (b, len(m.P))
        p.n = V(fuera) if fuera else V((0, 0, 0))
        p.c = sum(P, V((0, 0, 0))) / len(P) if P else V((0, 0, 0))
        p.lo = V([min(q[e] for q in P) for e in range(3)]) if P else V((0, 0, 0))
        p.hi = V([max(q[e] for q in P) for e in range(3)]) if P else V((0, 0, 0))
        p.pivote = V(pivote) if pivote is not None else p.c.copy()
        p.turno, p.modo, p.desde, p.giro, p.dura, p.dano = turno, modo, V(desde), V(giro), dura, dano
        # se va de arriba para abajo
        p.sale = sale if sale is not None else s.banda[0] + (s.banda[1] - s.banda[0]) * max(0, 1 - p.lo.z / 2.4) * .9 + s.r.uniform(0, .006)
        p.azar, p.area, p.cuerpo = s.r.random(), .02, -1
        p.sigue = sigue
        if sigue:
            p.sale = sigue.sale
        if hacia is not None:
            s.hacia[p.id] = V(hacia)
        return p

    def caidas(s):
        """Cómo cae y cómo queda cada cosa: ver piezas.caida."""
        r = random.Random(23)
        for p in s.piezas:
            Q = np.array([tuple(q) for q in s.m.P[p.extra[0]:p.extra[1]]])
            f = V((p.c.x, p.c.y, 0))
            a = math.atan2(f.y, f.x) + r.uniform(-.5, .5)
            caida(p, Q, r, (math.cos(a), math.sin(a)), s.hacia.get(p.id), piso=s.ed.piso)
        for p in s.piezas:
            if p.sigue:
                alto, esp = p.cae["alto"], p.sigue.cae["espera"]
                p.cae = dict(p.sigue.cae, alto=min(alto, p.sigue.cae["alto"]), espera=esp)

    def choca(s, a, b, r=.02, salvo=None):
        """Si el tramo de a hasta b pasa a menos de r de algo del edificio terminado."""
        a, b = V(a), V(b)
        n = max(2, int((b - a).length / .05))
        for i in range(n + 1):
            h = s.arbol.find_nearest(a.lerp(b, i / n), r)
            if h[0] is not None and not (salvo and salvo(s.ed.piezas[s.de[h[2]]])):
                return True
        return False

    # ---------- marcar el terreno
    def traza(s, lado, alto=.13, turno=(0.0, .035), hasta=.30, reino=1.0, banderas=True, grueso=1.0):
        """Estacas y cuerda en el borde de la huella, y las cuatro banderas del original en las esquinas. Con banderas=False va una
        estaca en su lugar: es para cuando las banderas las pone el juego. grueso = de la cuerda y las estacas: con 2 se ven desde la cámara de juego."""
        m, r = s.m, s.r
        w, d = lado if isinstance(lado, tuple) else (lado, lado)
        esq = [V((-w / 2, -d / 2, 0)), V((w / 2, -d / 2, 0)), V((w / 2, d / 2, 0)), V((-w / 2, d / 2, 0))]
        t0, t1 = turno
        for k, a in enumerate(esq):
            b = esq[(k + 1) % 4]
            n = max(2, round((b - a).length / .75))
            for i in range(n):
                q = a.lerp(b, i / n)
                t = t0 + (t1 - t0) * (k + i / n) / 4
                if i:      # estacas del medio; en la esquina va el mástil
                    inc = V((r.uniform(-.015, .015), r.uniform(-.015, .015), 0))
                    s.pieza(lambda: m.tubo(q - ARRIBA * .02, q + inc + ARRIBA * (alto + .03), .013 * grueso ** .6, .011 * grueso ** .6, 6, tono=1.15, punta=.012), t, hasta + r.uniform(0, .02),
                            CAE, (0, 0, .16), (r.uniform(-.2, .2), r.uniform(-.2, .2), 0), .5, pivote=q)
                q2 = a.lerp(b, (i + 1) / n)
                z = ARRIBA * alto
                med = (q + q2) / 2 + z - ARRIBA * .018

                def cuerda():
                    m.tubo(q + z, med, .0045 * grueso, n=4, reg="soga", tono=1.7 * grueso ** .3, caps=(False, False))
                    m.tubo(med, q2 + z, .0045 * grueso, n=4, reg="soga", tono=1.7 * grueso ** .3, caps=(False, False))
                s.pieza(cuerda, t + .010, hasta + r.uniform(-.02, 0), CRECE, (0, 0, 0), (0, 0, 0), .5, pivote=q + z)
            if banderas:
                s.bandera(a, t0 + (t1 - t0) * k / 4, reino)
            else:
                s.pieza(lambda: m.tubo(a - ARRIBA * .02, a + ARRIBA * (alto + .05), .015, .012, 6, tono=1.15, punta=.012), t0 + (t1 - t0) * k / 4, hasta + .02,
                        CAE, (0, 0, .16), (0, 0, 0), .5, pivote=a)

    def bandera(s, q, turno, reino=1.0, alto=.62, largo=.27, caida=.15):
        """Un mástil con su banderín, como los del original. El trapo flamea solo (el sombreador mueve lo que es tela)."""
        m, r = s.m, s.r
        q = V(q)
        # se vuelca para el norte o para el sur, para afuera: así el trapo, que mira para ahí, queda extendido en el piso
        mastil = s.pieza(lambda: m.tubo(q - ARRIBA * .02, q + ARRIBA * alto, .013, .009, 6, tono=1.2, punta=.03), turno, s.banda[0] + .05 + r.uniform(0, .02),
                         PARA, (0, 0, .1), (r.uniform(-.5, .5), r.uniform(-.5, .5), 0), .8, pivote=q, hacia=(0, 1 if q.y > 0 else -1, 0))
        from malla import uvr
        nu, nv = 5, 2
        o = q + ARRIBA * (alto - .02)

        def trapo():
            for lado in (1, -1):
                def f(i, j):
                    a, b = i / nu, j / nv
                    h = caida * (1 - .75 * a)
                    return o + V((largo * a, -.0015 * lado, -caida / 2 + (.5 - b) * h)), uvr("tela", .30 + a * .28, .06 + b * .2), (1, 1, 1)
                m.grilla(f, nu, nv, hacia=(0, -lado, 0), x=reino)
        s.pieza(trapo, turno + .004, s.banda[0] + .045 + r.uniform(0, .02), CRECE, (0, 0, 0), (0, 0, 0), .5, pivote=o, mat="tela", fuera=(0, 1, 0), sigue=mastil)

    def monton(s, c, rad, alto, tono=1.0, reg="tierra", lado=.30):
        """Un montón de algo suelto: tierra, cal, cascote. lado = cuánto mide el dibujo de esa franja: se espeja, así no se ven las costuras."""
        import malla
        from malla import uvr
        m, r = s.m, s.r
        n, k = 8, 3
        irreg = [[r.uniform(.84, 1.14) for _ in range(n)] for _ in range(k + 1)]
        if getattr(malla, "BAJO", False):          # el mismo azar, con la mitad de las puntas
            irreg, n, k = [irreg[0][::2], irreg[3][::2]], 4, 1
        espejo = lambda x: .004 + (lado - .008) * abs((x / lado) % 2 - 1)

        def f(i, j):
            a, t = math.tau * (i % n) / n, j / k
            g = rad * (t * irreg[j][i % n] if j else .05)
            x, y = math.cos(a) * g, math.sin(a) * g
            z = alto * (1 - t) ** 1.25 * (irreg[j][(i + n // 2) % n] if j else 1) - .012 * (j == k)
            return V(c) + V((x, y, z)), uvr(reg, espejo(x * 1.3 + 5), espejo(y * 1.3 + 5)), (tono * (.86 + .22 * (1 - t)),) * 3
        m.grilla(f, n, k, hacia=lambda p: V((p[0] - c[0], p[1] - c[1], rad * .8)))

    def tierra(s, puntos, turno=(.015, .05), hasta=(.13, .22)):
        """Montones de la tierra que salió de cavar: están mientras la zanja está abierta. puntos = [(x, y, radio)]"""
        m, r = s.m, s.r
        for k, (x, y, rad) in enumerate(puntos):
            f = k / max(1, len(puntos) - 1)

            def monton():
                for _ in range(2):
                    a, d = r.uniform(0, 6.28), rad * r.uniform(0, .5)
                    s.monton((x + math.cos(a) * d, y + math.sin(a) * d, 0), rad * r.uniform(.75, 1.05), rad * r.uniform(.55, .85), r.uniform(.85, 1.05))
            s.pieza(monton, turno[0] + (turno[1] - turno[0]) * f, hasta[0] + (hasta[1] - hasta[0]) * f, CRECE, (0, 0, 0), (0, 0, 0), .9, pivote=(x, y, 0), mat="tierra")

    # ---------- materiales
    def pila_piedra(s, x, y, giro, usa, filas=(4, 2, 3), tam=(.13, .10, .085), turno=.02, reg="sillar"):
        """Piedras labradas, listas. usa = (desde, hasta): en qué tramo del avance se gasta, de arriba para abajo."""
        m, r = s.m, s.r
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(giro, 4, 'Z')
        lista = [(i, j, k) for k in range(filas[2]) for j in range(filas[1]) for i in range(filas[0] - (k == filas[2] - 1))]
        n = len(lista)
        for q, (i, j, k) in enumerate(lista):
            c = M @ V(((i - (filas[0] - 1) / 2 + .5 * (k == filas[2] - 1)) * (tam[0] + .012), (j - (filas[1] - 1) / 2) * (tam[1] + .012), tam[2] * (k + .5)))
            s.pieza(lambda: m.bloque(c, (tam[0], tam[1], tam[2] * .97), reg, .012, giro + r.uniform(-.09, .09), jit=.005, tono=r.uniform(.86, 1.1)),
                    turno + .02 * q / n, usa[1] - (usa[1] - usa[0]) * q / n, CAE, (0, 0, .25), (r.uniform(-.2, .2), r.uniform(-.2, .2), .2), .5, mat="piedra", dano=QUEDA)

    def pila_madera(s, x, y, giro, usa, largo=.62, filas=(4, 3), r0=.032, turno=.03, tablas=False):
        """Troncos o tablas estibados sobre dos durmientes."""
        m, r = s.m, s.r
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(giro, 4, 'Z')
        for e in (-.3, .3):
            s.pieza(lambda: m.viga(M @ V((e * largo, -filas[0] * r0 * 1.15, .016)), M @ V((e * largo, filas[0] * r0 * 1.15, .016)), .03, .032, tono=.8), turno, usa[1] + .015,
                    CAE, (0, 0, .2), (0, 0, .1), .5, dano=QUEDA)
        n = filas[0] * filas[1]
        q = 0
        for k in range(filas[1]):
            for i in range(filas[0]):
                y0 = (i - (filas[0] - 1) / 2) * r0 * 2.12
                l = largo * r.uniform(.92, 1.04)
                if tablas:
                    z = .032 + .010 + k * .021
                    f = lambda: m.viga(M @ V((-l / 2, y0, z)), M @ V((l / 2, y0 + r.uniform(-.006, .006), z)), r0 * 2, .017, reg="tabla", tono=r.uniform(1.0, 1.4), bisel=.12)
                else:
                    z = .032 + r0 + k * r0 * 1.85
                    f = lambda: m.viga(M @ V((-l / 2, y0, z)), M @ V((l / 2, y0, z)), r0 * 1.9, r0 * 1.75, tono=r.uniform(.95, 1.25), bisel=.2)
                s.pieza(f, turno + .004 + .02 * q / n, usa[1] - (usa[1] - usa[0]) * q / n, CAE, (0, 0, .25), (r.uniform(-.1, .1), 0, r.uniform(-.3, .3)), .55, dano=QUEDA)
                q += 1

    def caballetes(s, x, y, giro, turno=.06, sale=None, largo=.55):
        """Dos caballetes con un tablón a medio serrar, y las astillas en el piso."""
        m, r = s.m, s.r
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(giro, 4, 'Z')
        q = lambda a, b, c: M @ V((a, b, c))
        for e in (-1, 1):
            X = e * largo * .32

            def burro():
                m.viga(q(X, -.10, .17), q(X, .10, .17), .03, .034, tono=1.0)
                for sy in (-1, 1):
                    for sx in (-1, 1):
                        m.viga(q(X + sx * .045, sy * .095, 0), q(X + sx * .006, sy * .075, .17), .018, .018, tono=.95, bisel=.1, caps=False)
            s.pieza(burro, turno + (.004 if e > 0 else 0), sale, CAE, (0, 0, .2), (0, 0, .4), .6, pivote=q(X, 0, 0))
        s.pieza(lambda: m.viga(q(-largo / 2, .01, .197), q(largo / 2, .02, .197), .085, .02, reg="tabla", tono=1.35, bisel=.12), turno + .012, sale, CAE, (0, 0, .25), (0, 0, .2), .6)

        def serrucho():
            m.viga(q(.10, -.10, .215), q(.125, .13, .245), .004, .035, reg="hierro", bisel=0, tono=1.6)
            m.viga(q(.10, -.14, .212), q(.10, -.09, .218), .016, .045, tono=.8)
        s.pieza(serrucho, turno + .02, sale, CAE, (0, 0, .15), (0, 0, .3), .5, mat="metal")

    def herramientas(s, x, y, giro, turno=.05, sale=None):
        """Un tocón con la maza apoyada, una pala y un balde."""
        m, r = s.m, s.r
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(giro, 4, 'Z')
        q = lambda a, b, c: M @ V((a, b, c))
        s.pieza(lambda: m.tubo(q(0, 0, 0), q(0, 0, .085), .058, .052, 9, tono=.95), turno, sale, CAE, (0, 0, .18), (0, 0, .5), .5)

        def maza():
            m.viga(q(.03, .0, .10), q(.19, .02, .03), .013, .013, tono=1.3, bisel=.2)
            m.bloque(q(.015, .0, .11), (.05, .085, .05), "viga", .008, giro, (0, .4), tono=.8)
        s.pieza(maza, turno + .006, sale, CAE, (0, 0, .15), (.2, 0, .4), .5)

        def balde():
            m.torno(q(-.13, .05, 0), [(.036, 0), (.044, .03), (.050, .075), (.044, .075), (.040, .05)], 9, "tabla", 1.0)
            m.torno(q(-.13, .05, 0), [(.047, .05), (.050, .056), (.049, .064)], 9, "hierro", 1.0)
        s.pieza(balde, turno + .010, sale, CAE, (0, 0, .15), (.2, 0, .4), .5)

    def escalera(s, a, b, turno, sale=None, ancho=.10, peldano=.085):
        """Escalera de mano de a (abajo) hasta b (arriba)."""
        m = s.m
        a, b = V(a), V(b)
        eje = (b - a).normalized()
        lat = eje.cross(ARRIBA)
        lat = lat.normalized() if lat.length > .05 else V((1, 0, 0))

        def f():
            for e in (-1, 1):
                m.viga(a + lat * e * ancho / 2, b + eje * .08 + lat * e * ancho * .42, .017, .02, tono=1.15, bisel=.15)
            L = (b - a).length
            n = int(L / peldano)
            for i in range(n):
                q = a.lerp(b, (i + .7) / n)
                m.tubo(q - lat * ancho * .55, q + lat * ancho * .55, .008, n=5, tono=1.25)
        s.pieza(f, turno, sale, PARA, (0, 0, .1), lat * -.5, .9, pivote=a)

    # ---------- andamio
    def altura_en(s, parte):
        """Función z -> turno en que esa parte del edificio llega a la altura z."""
        ps = sorted((p.hi.z, p.turno) for p in s.ed.piezas if p.parte in (parte if isinstance(parte, (list, tuple)) and isinstance(parte[0], tuple) else (parte,)) and p.mat in ("piedra", "revoque", "madera"))

        if not ps:
            return None

        def f(z):
            t = [q for h, q in ps if h <= z + .02]
            return max(t) if t else ps[0][1]
        return f

    def andamio(s, caja, alto, parte, lados="SNEO", nivel=.44, paso=.36, sep=.27, piso=0.0, sale=None, giro=0.0, salvo=None):
        """Andamio de postes y tablones contra las caras de una caja (cx, cy, ancho, fondo), girada 'giro' radianes. Cada tramo se arma
        cuando el muro llega a esa altura. Lo que chocaría con otra parte del edificio terminado no se pone, y un poste sin compañero
        tampoco: por eso no hace falta decirle dónde entra. salvo(pieza) = con cuáles puede chocar: si se saca antes (sale), las que se ponen después."""
        choca = lambda a, b, r=.02: s.choca(a, b, r, salvo)
        m, r = s.m, s.r
        cx, cy, w, d = caja
        cuando = s.altura_en(parte)
        if cuando is None:
            return print(f"  sin andamio: esta variante no tiene {parte}", flush=True)
        niveles = max(1, round((alto - .1) / nivel))
        nivel = (alto - .1) / niveles
        R = Matrix.Rotation(giro, 3, 'Z')
        C = V((cx, cy, 0))
        cara = lambda x, y, dx, dy, L: (C + R @ V((x, y, 0)), R @ V((dx, dy, 0)), L)
        caras = {"S": cara(-w / 2, -d / 2, 1, 0, w), "E": cara(w / 2, -d / 2, 0, 1, d), "N": cara(w / 2, d / 2, -1, 0, w), "O": cara(-w / 2, d / 2, 0, -1, d)}
        hechos = 0
        for l in lados:
            o, dr, L = caras[l]
            n = dr.cross(ARRIBA)
            k = max(1, round((L + .16) / paso))
            xs = [-.08 + (L + .16) * i / k for i in range(k + 1)]
            # cada poste, hasta dónde llega sin chocar; y cada paño entre dos postes, hasta dónde se puede poner el piso
            llega = []
            for x in xs:
                q = o + dr * x + n * sep
                h = 0
                while h < niveles and not choca(q + ARRIBA * (piso + nivel * h + .03), q + ARRIBA * (piso + nivel * (h + 1) + .08), .020):
                    h += 1
                llega.append(h)
            pano = [min(llega[i], llega[i + 1]) for i in range(k)]
            for i in range(k):
                h = 0
                a, b = o + dr * xs[i], o + dr * xs[i + 1]
                while h < pano[i]:
                    z = piso + nivel * (h + 1)
                    if all(choca(a + n * f + ARRIBA * (z + .02), b + n * f + ARRIBA * (z + .02), .020) for f in (sep - .05, sep * .6)):
                        break
                    h += 1
                pano[i] = h
            llega = [max(pano[max(0, i - 1)] if i else 0, pano[i] if i < k else 0) for i in range(k + 1)]
            for i, x in enumerate(xs):
                q = o + dr * x + n * sep
                for h in range(llega[i]):
                    z0, z1 = piso + nivel * h, piso + nivel * (h + 1)
                    t = max(.05, cuando(z0 + .02) - .012)
                    j = r.uniform(-.008, .008)
                    poste = s.pieza(lambda: m.tubo(q + dr * j + ARRIBA * (z0 - .02 if h == 0 else z0 - .07), q + ARRIBA * (z1 + .06), .0185, .016, 6, tono=r.uniform(.95, 1.2)),
                            t, sale, PARA, (0, 0, .12), dr * .5, .9, pivote=q + ARRIBA * z0)
                    hechos += 1
                    if h:      # la atadura
                        s.pieza(lambda: m.tubo(q + ARRIBA * (z0 - .03), q + ARRIBA * (z0 + .012), .023, n=7, reg="soga", tono=1.5, caps=(False, False)), t + .006, sale, CRECE, (0, 0, 0), (0, 0, 0), .4, sigue=poste)
                for h in range(1, llega[i] + 1):           # el travesaño, que entra en la pared
                    z = piso + nivel * h
                    t = max(.05, cuando(z - .10) - .004)
                    e = o + dr * x
                    if not choca(e + n * .05 + ARRIBA * z, e + n * (sep + .05) + ARRIBA * z, .012):
                        s.pieza(lambda: m.viga(e - n * .02 + ARRIBA * z, e + n * (sep + .06) + ARRIBA * z, .024, .024, tono=r.uniform(.9, 1.1), bisel=.15), t + .003, sale, CAE, (0, 0, .2), n * .2, .55)
            for i in range(k):
                a, b = o + dr * xs[i], o + dr * xs[i + 1]
                for h in range(1, pano[i] + 1):
                    z = piso + nivel * h
                    t = max(.05, cuando(z - .10) - .004)
                    s.pieza(lambda: m.viga(a - dr * .05 + n * (sep - .02) + ARRIBA * (z - .022), b + dr * .05 + n * (sep - .02) + ARRIBA * (z - .022), .022, .026, tono=r.uniform(.9, 1.15), bisel=.15),
                            t, sale, CAE, (0, 0, .2), (0, 0, .15), .6)
                    for e in range(3):       # el piso de tablones, desparejo
                        f = .055 + (sep - .06) * (e + .5) / 3
                        A, B = a + n * f + ARRIBA * (z + .018), b + n * f + ARRIBA * (z + .018)
                        A, B = A - dr * r.uniform(.02, .07), B + dr * r.uniform(.02, .07)
                        falta = r.random() < .06
                        if falta or choca(A, B, .018):
                            continue
                        s.pieza(lambda: m.viga(A, B, (sep - .06) / 3 - .006, .016, reg="tabla", tono=r.uniform(1.0, 1.4), bisel=.12), t + .008 + .002 * e, sale, CAE, (0, 0, .22), (0, 0, r.uniform(-.3, .3)), .55)
                    if (i + h) % 2 == 0:       # riostra
                        A, B = a + n * (sep + .020) + ARRIBA * (z - nivel + .04), b + n * (sep + .020) + ARRIBA * (z - .03)
                        s.pieza(lambda: m.viga(A, B, .016, .022, tono=1.0, bisel=.1), t + .004, sale, ARRIMA, n * .1, (0, 0, 0), .55)
                    if h == pano[i] and h > 1:                      # baranda de arriba
                        A, B = a + n * (sep + .012) + ARRIBA * (z + .05), b + n * (sep + .012) + ARRIBA * (z + .05)
                        if not choca(A, B, .02):
                            s.pieza(lambda: m.viga(A, B, .015, .018, tono=1.1, bisel=.1), t + .012, sale, CAE, (0, 0, .15), (0, 0, .1), .5)
            # escaleras: una por piso, alternando la punta
            for h in range(max(pano)):
                bien = [i for i in range(k) if pano[i] > h]
                i = bien[0] if h % 2 == 0 else bien[-1]
                x0, x1 = (xs[i] + .05, xs[i] + .20) if h % 2 == 0 else (xs[i + 1] - .05, xs[i + 1] - .20)
                a = o + dr * x0 + n * (sep + .10 if h == 0 else sep - .06) + ARRIBA * (piso + nivel * h + (.02 if h else 0))
                b = o + dr * x1 + n * (sep + .01 if h == 0 else sep - .09) + ARRIBA * (piso + nivel * (h + 1) + .06)
                if not choca(a, b, .025):
                    s.escalera(a, b, max(.055, cuando(piso + nivel * (h + 1) - .06)) + .002, sale)
        print(f"  andamio de {parte}: {hechos} tramos de poste en {niveles} niveles", flush=True)

    # ---------- grúa
    def poner_grua(s, x, y, alto, brazo, pila, turno=.09, sale=.885, gancho=False, hacia=None):
        """Grúa de madera: el poste es una pieza más; el brazo, la soga y la carga son nodos aparte, que mueve piezas3d.gd. gancho = de la soga cuelga un gancho
        con sus eslingas, y no una plataforma con piedras: para la que lleva piezas del edificio (Edificio.izar). Su brazo sube y baja: tiene que alcanzar. hacia = para dónde se
        vuelca si la dejan o la destruyen; si no, busca un claro."""
        m = s.m
        q = V((x, y, 0))

        def poste():
            m.viga(q, q + ARRIBA * alto, .075, .075, tono=1.0, bisel=.2)
            for a in range(4):
                e = V((math.cos(a * math.pi / 2 + .78), math.sin(a * math.pi / 2 + .78), 0))
                m.viga(q + e * .20 + ARRIBA * .012, q + ARRIBA * .42, .026, .028, tono=.9, bisel=.12)
                m.viga(q + e * .02 + ARRIBA * .018, q + e * .25 + ARRIBA * .018, .036, .036, tono=.85, bisel=.12)
            for z in (.40, alto - .10):
                m.torno(q + ARRIBA * z, [(.043, 0), (.048, .008), (.048, .026), (.043, .034)], 8, "hierro", 1.0)
        p = s.pieza(poste, turno, sale, PARA, (0, 0, .15), (.5, .3, 0), 1.0, pivote=q, hacia=V((*hacia, 0)).normalized() if hacia else s._claro(q, alto), dano=DERECHO)
        s.grua = {"poste": p, "donde": q, "alto": alto, "brazo": brazo, "pila": V(pila), "turno": turno + .012, "sale": sale - .006, "gancho": gancho}

    def _claro(s, q, largo, borde=1.5):
        """Para dónde se puede volcar un palo de ese largo parado en q: que no caiga en el lugar de al lado ni atraviese lo que ya está alto."""
        muros = [p for p in s.ed.piezas if p.mat in ("piedra", "revoque") and p.hi.z > .5]

        def costo(a):
            d = V((math.cos(a), math.sin(a), 0))
            e = q + d * largo
            c = 6 * max(0, max(abs(e.x), abs(e.y)) - borde - .30)
            for i in range(3, 13):
                x = q + d * largo * i / 13
                c += .35 * any(p.lo.x < x.x < p.hi.x and p.lo.y < x.y < p.hi.y for p in muros)
            return c
        a = min((k * math.tau / 72 for k in range(72)), key=costo)
        return V((math.cos(a), math.sin(a), 0))

    def mallas_de_grua(s, Malla):
        """Tres nodos: 'grua_brazo' (gira en la punta del poste, mira a +X), 'grua_soga' (de 1 de largo, cuelga) y 'grua_carga'."""
        g = s.grua
        a = Malla(7)
        R = g["brazo"]
        a.viga((-.34, 0, .03), (R, 0, .16), .055, .065, tono=1.05, bisel=.2)
        a.viga((0, 0, -.02), (0, 0, .34), .04, .04, tono=.95, bisel=.2)
        a.viga((-.30, 0, .05), (0, 0, .33), .018, .02, tono=1.0, bisel=.1)
        a.viga((0, 0, .33), (R * .86, 0, .155), .018, .02, tono=1.0, bisel=.1)
        a.bloque((-.33, 0, -.03), (.11, .12, .11), "mampo", .016, tono=.9)
        a.torno(V((R - .015, -.018, .13)), [(.006, 0), (.032, .003), (.026, .018), (.032, .033), (.006, .036)], 9, "viga", .9, giro=Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))))
        b = Malla(8)
        b.tubo((0, 0, -1), (0, 0, 0), .0080, n=5, reg="soga", tono=1.9, caps=(False, False))
        c = Malla(9)
        if g["gancho"]:
            c.tubo((0, 0, -.02), (0, 0, .05), .016, .012, n=6, reg="hierro", tono=1.3)
            for sx, sy in ((-1, -.4), (1, .4), (-.4, 1), (.4, -1)):
                c.tubo((0, 0, 0), (sx * .062, sy * .062, -.11), .0065, n=4, reg="soga", tono=1.6, caps=(False, False))
        for sx in () if g["gancho"] else (-1, 1):
            for sy in (-1, 1):
                c.tubo((0, 0, 0), (sx * .085, sy * .065, -.17), .0038, n=4, reg="soga", tono=1.6, caps=(False, False))
        for k in () if g["gancho"] else range(3):
            c.viga((-.10, (k - 1) * .05, -.175), (.10, (k - 1) * .05, -.175), .046, .014, reg="tabla", tono=1.2, bisel=.12)
        c.tubo((0, 0, -.03), (0, 0, .015), .010, n=6, reg="hierro", tono=1.2)
        for i, (x, y, z) in () if g["gancho"] else enumerate(((-.045, -.03, -.135), (.05, -.025, -.135), (-.01, .035, -.135), (0, -.01, -.07))):
            c.bloque((x, y, z), (.085, .062, .062), "sillar", .010, .15 * (i - 1), jit=.004)
        for q in (a, b, c):
            q.A = [.95] * len(q.P)
        return {"grua_brazo": a, "grua_soga": b, "grua_carga": c}
