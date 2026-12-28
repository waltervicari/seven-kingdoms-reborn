"""Parte un edificio ya modelado en las piezas con las que se construye y se derrumba.

Recibe cualquier malla con listas P (posición), N (normal), UV (atlas), C (tono), X (suciedad y reino), A (oclusión) y T
(triángulos): la que arma arte/normandos/malla.py. No le pide nada especial al constructor: las piezas salen de mirar la
geometría. Con cada una hace tres cosas:
  - le pone un número, que va en los vértices como tercera capa de UV (en Godot, CUSTOM0: fila de la tabla y cuerpo del derrumbe);
  - escribe su fila en una tabla (una textura chica): pivote, turno en la obra, de dónde viene, con cuánto daño se cae;
  - le cierra los lados que en el edificio terminado no se ven, y que se verían con la pieza en el aire (malla "dentro").
El edificio terminado no cambia: mismos triángulos y mismo material, y se dibuja igual, píxel por píxel. Lo que hay que cortar (un piso en tablones) se
corta en una copia: el triángulo entero se esconde mientras algo se mueve, y en su lugar van sus pedazos (malla "partidas").

Ejes de Blender (Z arriba) en todo el módulo; la tabla sale en los de Godot. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import bisect
import collections
import functools
import heapq
import math
import random

import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d  # noqa: F401  (deja el módulo listo para quien lo necesite)

V = Vector
ARRIBA = V((0, 0, 1))

# Cómo se comporta cada franja del atlas (arte/normandos/atlas.py). Una nueva se agrega acá: la que no está va como piedra, y avisa.
MATERIAL = {
    "piedra": "piedra", "sillar": "piedra", "mampo": "piedra", "ladrillo": "piedra", "roca": "piedra", "revoque": "revoque",
    "viga": "madera", "tabla": "madera", "tablon": "madera", "pintura": "madera", "testa": "madera", "soga": "madera", "cuerda": "madera",
    "escudo": "madera", "escudon": "madera", "cometa": "madera", "cometa2": "madera",
    "tejado": "teja", "paja": "teja", "corte": "teja",      # «corte» es el borde grueso de la paja: se pone y se cae con el techo
    "tela": "tela", "pano": "tela", "lienzo": "tela", "toldo": "tela", "manto": "tela", "lona": "tela",
    "chapa": "metal", "acero": "metal", "hacha": "metal", "oro": "metal", "hierro": "metal",
    "hoja": "planta", "tierra": "tierra", "cesped": "tierra", "hueco": "hueco",
    # las de los edificios comunes (arte/normandos/atlas_comunes.py): cada una, cuando su edificio entra al juego
    "veta": "piedra", "mena": "piedra",                                                                    # mina
    "alfombra": "tela", "granos": "tierra", "cobre": "metal", "liquido": "hueco", "ceramica": "piedra",    # mercado
}
CODIGO = {"piedra": 0, "revoque": 0, "madera": 1, "teja": 2, "metal": 3, "tela": 4, "planta": 5, "tierra": 6, "hueco": 7}

# En qué orden se arma una parte: primero la piedra, después lo que para, lo que cruza, lo que cierra, el techo y los adornos.
PIEDRA, POSTE, VIGA, PARED, FALDON, TECHO, ADORNO, PLANTA = range(8)

# Cómo llega cada una (el sombreador los distingue por número: sombreadores/piezas.gdshaderinc)
# Los seis primeros crecen mientras llegan. Los otros vienen enteros y de algún lado: IZA, colgada de la grúa, desde su pila; TRAE, desde atrás o desde
# abajo: sube, pasa por arriba y se apoya; ALZA, acostada en el piso, la paran sobre su pie; DESPLIEGA, una tela que se suelta desde donde cuelga
CAE, PARA, ARRIMA, DESLIZA, CUELGA, CRECE, IZA, TRAE, ALZA, DESPLIEGA = range(10)
APOYA = {IZA: .94, TRAE: .97, ALZA: .80}        # a qué parte de su llegada se asienta: ahí levanta polvo. Las demás, a los .60


def godot(p):
    return (p[0], p[2], -p[1])


class Marcas:
    """Anota qué triángulos hizo cada función del modelo, sin tocar el modelo: Marcas(fuerte, partes=["muralla", "porton"]).
    'juntas' son las que arman un objeto entero (un barril, un escudo): va como una sola pieza.
    Cada malla lleva su cuenta: en un pueblo, de(m) da lo de una casa y nada de las demás."""

    def __init__(s, *modulos, partes=(), juntas=()):
        s.mallas, s.llamadas = {}, collections.Counter()       # id -> (la malla, para que nadie reuse el número; sus marcas; cuántas llamadas van)
        s.nombres = list(dict.fromkeys([*partes, *juntas]))
        for n in s.nombres:
            hay = [mod for mod in modulos if hasattr(mod, n)]
            if not hay:
                raise SystemExit(f"PARTES o JUNTAS nombra «{n}», y no hay ninguna función que se llame así en {', '.join(mod.__name__ for mod in modulos)}")
            for mod in hay:
                setattr(mod, n, s._envolver(getattr(mod, n), n, n in juntas))

    def _envolver(s, f, nombre, junta):
        @functools.wraps(f)
        def g(m, *a, **k):
            _, lista, cuenta = s.mallas.setdefault(id(m), (m, [], collections.Counter()))
            t, q = len(m.T), cuenta[nombre]
            cuenta[nombre] += 1
            r = f(m, *a, **k)
            lista.append((t, len(m.T), nombre, q, junta))
            s.llamadas[nombre] += len(m.T) > t
            return r
        return g

    def de(s, m):
        return s.mallas[id(m)][1] if id(m) in s.mallas else []

    def sobran(s):
        """Las que nadie llamó: si el modelo cambió, su nombre quedó viejo y lo suyo está cayendo en el plan de "*"."""
        return [n for n in s.nombres if not s.llamadas[n]]


class Pieza:
    __slots__ = ("id", "tris", "mat", "rango", "parte", "c", "lo", "hi", "eje", "largo", "ancho", "fino", "ids", "n", "area", "hoja", "junta",
                 "turno", "dura", "modo", "pivote", "desde", "giro", "dano", "sale", "cuerpo", "azar", "fila", "extra", "grupo", "cae", "sigue",
                 "espera", "tarda", "viaje", "ladea", "hacia")

    def __init__(s, **k):
        s.turno, s.dura, s.modo, s.dano, s.sale, s.cuerpo, s.extra, s.grupo = 0.0, .5, CAE, 9.0, 9.0, -1, None, 0
        s.desde, s.giro = V((0, 0, 0)), V((0, 0, 0))
        s.junta = s.cae = s.sigue = None
        s.espera = 9.0                 # desde qué avance está a la vista donde la dejaron, antes de que le toque. 9: no espera
        s.tarda = 0.0                  # cuánto avance le lleva llegar: lo que se apoya en ella no va antes
        s.viaje = 0.0                  # IZA: a qué altura la lleva la grúa
        s.hacia = None                 # para dónde se tumba, si es un palo parado y cae solo: al desarmar, o si atacan la obra
        s.ladea = None                 # (con cuánta vida, eje por ángulo): con el daño se inclina sobre su pie, y no se cae
        for q, v in k.items():
            setattr(s, q, v)

    @property
    def tam(s):
        return s.hi - s.lo


class Edificio:
    """Las piezas de un modelo, en un nivel de detalle. s.quieta es el modelo como vino, que es el que se exporta; s.m, el que se corta en piezas."""

    def __init__(s, m, marcas=(), franjas=None, lado=2048, px=448, trozo=(.20, .125), grueso=.075, semilla=5, alto=None, tablon=.16, losa=.23):
        s.quieta, s.marcas, s.px, s.lado, s.alto_atlas = m, list(marcas), px, lado, alto or lado
        s.franjas = franjas or {}
        s.trozo, s.tablon, s.losa = trozo, tablon, losa
        s.gruesos = grueso if isinstance(grueso, dict) else {"*": grueso}      # de los trozos de pared, por parte
        s.r = random.Random(semilla)
        nuevas = [n for n in s.franjas if n not in MATERIAL]
        if nuevas:
            print("  OJO, franjas del atlas sin clasificar en armado/piezas.py (MATERIAL); van como piedra:", ", ".join(nuevas), flush=True)
        if not hasattr(m, "A"):
            m.A = [1.0] * len(m.P)
        # todo lo que la malla guarda por vértice, lo conozca o no: al partir una pieza se copia entero
        s.capas = [n for n, L in vars(m).items() if isinstance(L, list) and n != "T" and len(L) == len(m.P)]
        s.m = s._copia(m)
        s._partir_paneles()
        s._separar()
        s.m.T, s.de = s._cerrar_vertices(s.m, s._de_quien())
        s._medir()
        s._numerar_quieta()

    def _copia(s, m):
        c = type(m)(1)
        for n in s.capas:
            setattr(c, n, list(getattr(m, n)))
        c.T = list(m.T)
        return c

    def _de_quien(s):
        de = [0] * len(s.m.T)
        for k, p in enumerate(s.piezas):
            p.id = k
            for t in p.tris:
                de[t] = k
        return de

    def _numerar_quieta(s):
        """De qué pieza es cada triángulo del modelo como vino. El que quedó repartido entre varias, de ninguna (-1): sus pedazos van aparte."""
        de = s._de_quien()
        quien = [None] * len(s.quieta.T)
        for t, (k, i, _) in enumerate(s.origen):
            quien[k] = de[t] if quien[k] in (None, de[t]) else -1
            if i >= 0:                       # un cuadrado: son dos triángulos seguidos, y lo que salió de él dice sólo el primero
                quien[k + 1] = quien[k]
        assert None not in quien, "un triángulo del modelo quedó sin pieza"
        s.cortados = [t for t, (k, _, _) in enumerate(s.origen) if quien[k] == -1]
        s.quieta.T, s.de_quieta = s._cerrar_vertices(s.quieta, quien)

    def partidas(s):
        """Los pedazos de lo que se cortó, para dibujarlos mientras algo se mueve: (malla, de qué pieza es cada vértice)."""
        c, num, de = type(s.m)(1), {}, []
        for n in s.capas:
            setattr(c, n, [])
        for t in s.cortados:
            for i in s.m.T[t]:
                if i not in num:
                    num[i] = len(de)
                    de.append(s.de[i])
                    for n in s.capas:
                        getattr(c, n).append(getattr(s.m, n)[i])
            c.T.append(tuple(num[i] for i in s.m.T[t]))
        return c, de

    def grueso(s, p):
        return s.gruesos.get(p.parte, s.gruesos.get(p.parte[0] if p.parte else None, s.gruesos["*"]))

    # ---------- de triángulos a piezas
    def _region(s, t):
        m = s.m
        u = sum(m.UV[i][0] for i in t) / 3 * s.lado % s.lado
        v = (1 - sum(m.UV[i][1] for i in t) / 3) * s.alto_atlas
        for n, (x, y, w, h) in s.franjas.items():
            if x <= u < x + w and y - 1 <= v < y + h + 1:
                return n
        return "piedra"

    def _partir_paneles(s, minimo=.05):
        """Un cuadrado grande de dos triángulos no se puede partir: se subdivide. Un piso o el entablado de un techo, en tablones; una pared de piedra o el
        dorso de un muro, en losas. La tierra queda entera: es una loma, no se cae."""
        m = s.m
        T, dueno = [], []
        s.origen = []
        k = 0
        while k < len(m.T):
            a = m.T[k]
            b = m.T[k + 1] if k + 1 < len(m.T) else None
            q = s._cuadrado(a, b) if b else None
            if q:
                p = [m.P[i] for i in q]
                l1, l2 = max((p[1] - p[0]).length, (p[2] - p[3]).length), max((p[3] - p[0]).length, (p[2] - p[1]).length)
                area = ((p[1] - p[0]).cross(p[2] - p[0]).length + (p[2] - p[0]).cross(p[3] - p[0]).length) / 2
                # ni la oscuridad de adentro ni el forro de abajo de un techo: no se ven caer
                mat = MATERIAL.get(s._region(a), "piedra")
                if mat in ("hueco", "tierra") or m.N[q[0]].z < -.3:
                    area = 0
                losa = mat in ("piedra", "revoque")
                if area > (.03 if losa else minimo) and max(l1, l2) > .3 and (losa or min(l1, l2) > .13) and all(m.N[i].dot(m.N[q[0]]) > .99 for i in q):
                    if losa:
                        nu, nv = (max(1, round(l / s.losa)) for l in (l1, l2))
                    else:
                        a_lo_largo, a_lo_ancho = (lambda l: max(1, round(l / .95))), (lambda l: max(1, round(l / s.tablon)))
                        nu, nv = (a_lo_largo(l1), a_lo_ancho(l2)) if l1 > l2 else (a_lo_ancho(l1), a_lo_largo(l2))
                    ids = [[s._mezcla(q, i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
                    for i in range(nu):
                        for j in range(nv):
                            # cada tablón con sus vértices: si no, se soldarían entre sí
                            e = [ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]]
                            for w in ((e[0], e[1], e[2]), (e[0], e[2], e[3])):
                                g = (m.P[w[1]] - m.P[w[0]]).cross(m.P[w[2]] - m.P[w[0]])
                                if g.length > 1e-9:
                                    T.append(w if g.dot(m.N[q[0]]) >= 0 else (w[0], w[2], w[1]))
                                    dueno.append((k, i, j))
                    k += 2
                    continue
            for w in s._en_pedazos(a):
                T.append(w)
                dueno.append((k, -1, -1))
            k += 1
        # las marcas hablan de los triángulos de antes
        s.origen, m.T = dueno, T

    def _en_pedazos(s, t, lado=.32, minimo=.10):
        """Un triángulo grande y ancho (el abanico de un piso o de un terraplén) se corta por la mitad de su lado más largo."""
        m = s.m
        a, b, c = t
        l = sorted((((m.P[j] - m.P[i]).length, i, j, k) for i, j, k in ((a, b, c), (b, c, a), (c, a, b))), reverse=True)
        area = (m.P[b] - m.P[a]).cross(m.P[c] - m.P[a]).length / 2
        if area < minimo or l[0][0] < lado * 1.5 or 2 * area / l[0][0] < .12 or MATERIAL.get(s._region(t), "piedra") in ("hueco", "tierra"):
            return [t]
        _, i, j, k = l[0]
        e = s._mezcla((i, j, j, i), .5, 0)
        return s._en_pedazos((i, e, k), lado, minimo) + s._en_pedazos((e, j, k), lado, minimo)

    def _cuadrado(s, a, b):
        """(a, b, c, d) si los dos triángulos salieron de una sola cara de cuatro puntas, como los hace Malla.cara."""
        A, B = set(a), set(b)
        com = A & B
        if len(com) != 2:
            return None
        p = next(iter(A - com))
        q = next(iter(B - com))
        c1, c2 = com
        if (s.m.P[c1] - s.m.P[p]).length < 1e-6 or (s.m.P[q] - s.m.P[p]).length < 1e-6:
            return None
        return (p, c1, q, c2)

    def _mezcla(s, q, u, v):
        m = s.m
        w = ((1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v)
        for n in s.capas:
            L = getattr(m, n)
            a = L[q[0]]
            if isinstance(a, bool) or not isinstance(a, (int, float, tuple, Vector)):
                L.append(a)
            elif isinstance(a, (int, float)):
                L.append(sum(L[i] * k for i, k in zip(q, w)))
            else:
                L.append(type(a)([sum(L[i][e] * k for i, k in zip(q, w)) for e in range(len(a))]))
        m.N[-1].normalize()
        return len(m.P) - 1

    def _separar(s):
        m = s.m
        P = np.array([tuple(p) for p in m.P])
        _, sold = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_inverse=True)
        s.sold = sold = sold.ravel()
        nt = len(m.T)
        reg = [s._region(t) for t in m.T]
        # a qué llamada pertenece cada triángulo: gana la más chica que lo contiene
        parte, junta = [None] * nt, [None] * nt
        eran = [o[0] for o in s.origen]                        # de qué triángulo del modelo salió cada uno: en orden
        for a, b, nombre, q, j in sorted(s.marcas, key=lambda e: (e[1] - e[0]) * (1 if e[4] else -1)):      # y de las juntas, la más grande: un objeto es uno solo
            t0, t1 = bisect.bisect_left(eran, a), bisect.bisect_left(eran, b)
            (junta if j else parte)[t0:t1] = [(nombre, q)] * (t1 - t0)
        s.parte_t = parte
        padre = {}

        def raiz(a):
            while padre.setdefault(a, a) != a:
                padre[a] = padre[padre[a]]
                a = padre[a]
            return a
        clave = lambda t, i: ("j",) + junta[t] if junta[t] else ("t", s.origen[t]) if s.origen[t][1] >= 0 else (sold[i], reg[t] == "hueco", parte[t])
        for t, (a, b, c) in enumerate(m.T):
            r = raiz(clave(t, a))
            padre[raiz(clave(t, b))] = r
            padre[raiz(clave(t, c))] = r
        comp = collections.defaultdict(list)
        for t, (a, _, _) in enumerate(m.T):
            comp[raiz(clave(t, a))].append(t)
        s.piezas = []
        for ts in comp.values():
            t0 = ts[0]
            pts = np.array([P[i] for t in ts for i in m.T[t]])
            tam = pts.max(0) - pts.min(0)
            cuenta = collections.Counter()
            for t in ts:
                a, b, c = (m.P[i] for i in m.T[t])
                cuenta[reg[t]] += (b - a).cross(c - a).length
            region = cuenta.most_common(1)[0][0]
            mat = MATERIAL.get(region, "piedra")
            hoja = s.origen[t0][1] >= 0 and mat in ("piedra", "revoque")      # una losa: tiene el espesor de su muro, no el de una lámina
            if mat == "madera" and sum(cuenta.values()) / 2 > .04 and all(m.N[i].z < -.3 for t in ts for i in m.T[t]):
                mat = "hueco"          # el forro de abajo de un techo: aparece y se va con él
            if not junta[t0] and mat in ("piedra", "revoque", "teja") and max(tam) > .34 and len(ts) >= 12:
                for sub in s._trozos(ts):
                    s.piezas.append(Pieza(tris=sub, mat=mat, parte=parte[t0], hoja=True))
                continue
            s.piezas.append(Pieza(tris=ts, mat=mat, parte=parte[t0], hoja=hoja, junta=junta[t0] and junta[t0][0]))

    def _trozos(s, ts):
        """Corta una superficie grande (un paño de pared, una muralla) en piedras por hiladas, trabadas como en un muro.
        Va por las líneas de la malla. A lo largo se guía por la U del atlas, que está a escala aunque la pared doble."""
        m = s.m
        L, H = s.trozo
        zmin = min(m.P[i].z for t in ts for i in m.T[t])
        r, k = collections.defaultdict(list), 0
        while k < len(ts):
            par = [ts[k]]
            if k + 1 < len(ts) and ts[k + 1] == ts[k] + 1 and len(set(m.T[ts[k]]) & set(m.T[ts[k + 1]])) == 2:
                par.append(ts[k + 1])
            ii = [i for t in par for i in m.T[t]]
            c = sum((m.P[i] for i in ii), V((0, 0, 0))) / len(ii)
            u = sum(m.UV[i][0] for i in ii) / len(ii) * s.lado / s.px
            n = sum((m.N[i] for i in ii), V((0, 0, 0))).normalized()
            fila = 99 if n.z > .75 else math.floor((c.z - zmin) / H + 1e-4)
            r[fila, math.floor(u / L + (.5 if fila % 2 else 0)), round(math.atan2(n.y, n.x) / 1.2) if fila != 99 else 0].append(par)
            k += len(par)
        # lo que quedó en un solo triángulo suelto se suma a un vecino de la misma hilada
        return [[t for par in g for t in par] for g in r.values()]

    def _cerrar_vertices(s, m, quien):
        """Cada vértice de una sola pieza: los que comparten dos se copian. quien = de qué pieza es cada triángulo. Devuelve los triángulos, y de qué pieza es
        cada vértice."""
        de = [None] * len(m.P)           # None: un vértice que nadie usa
        T, copia = [], {}
        for w, k in zip(m.T, quien):
            w = list(w)
            for e, i in enumerate(w):
                if de[i] in (None, k):
                    de[i] = k
                    continue
                if (i, k) not in copia:
                    for n in s.capas:
                        L = getattr(m, n)
                        L.append(L[i].copy() if isinstance(L[i], Vector) else L[i])
                    de.append(k)
                    copia[i, k] = len(m.P) - 1
                w[e] = copia[i, k]
            T.append(tuple(w))
        return T, [-1 if k is None else k for k in de]

    def _medir(s):
        m = s.m
        for p in s.piezas:
            ids = sorted({i for t in p.tris for i in m.T[t]})
            Q = np.array([tuple(m.P[i]) for i in ids])
            p.lo, p.hi = V(Q.min(0)), V(Q.max(0))
            n, area, c = V((0, 0, 0)), 0.0, V((0, 0, 0))
            for t in p.tris:
                a, b, d = (m.P[i] for i in m.T[t])
                g = (b - a).cross(d - a) / 2
                n += g
                area += g.length
                c += (a + b + d) / 3 * g.length
            p.c = c / area if area > 1e-12 else (p.lo + p.hi) / 2
            p.area = area
            p.n = n.normalized() if n.length > .25 * area else V((0, 0, 0))      # cero: es un cuerpo cerrado
            # eje largo
            W = Q - Q.mean(0)
            val, vec = np.linalg.eigh(W.T @ W)
            p.eje = V(vec[:, 2])
            d = W @ vec
            e = d.max(0) - d.min(0)
            p.largo, p.ancho, p.fino = float(e[2]), float(max(e[1], 1e-4)), float(max(e[0], 1e-4))
            p.ids = ids
            p.azar = s.r.random()
            p.rango = s._rango(p)

    @staticmethod
    def _rango(p):
        if p.mat == "planta":
            return PLANTA
        if p.junta or p.mat in ("metal", "tela"):
            return ADORNO
        if p.mat == "teja":
            return TECHO
        if p.mat in ("piedra", "revoque", "tierra"):
            return PIEDRA if p.mat != "revoque" else PARED
        if p.mat == "hueco":
            return PARED
        if .25 < abs(p.n.z) < .97 and p.largo > .1 and p.n.length > .5:
            return FALDON
        if p.largo > 3.2 * p.ancho and abs(p.eje.z) > .8 and p.fino > .5 * p.ancho:
            return POSTE
        if p.largo > 3.2 * p.ancho and abs(p.eje.z) <= .8:
            return VIGA
        return PARED

    # ---------- quién toca a quién
    def contactos(s, tol=.012):
        """{pieza: {vecina: a cuánto está}}, para las que están a menos de tol."""
        m = s.m
        n = len(s.piezas)
        lo = np.array([tuple(p.lo) for p in s.piezas]) - tol / 2
        hi = np.array([tuple(p.hi) for p in s.piezas]) + tol / 2
        arboles = {}

        def arbol(p):
            if p.id not in arboles:
                k = {i: j for j, i in enumerate(p.ids)}
                arboles[p.id] = BVHTree.FromPolygons([m.P[i] for i in p.ids], [tuple(k[i] for i in m.T[t]) for t in p.tris], all_triangles=True)
            return arboles[p.id]

        def puntas(p):       # sus vértices sin repetir, y el medio de sus caras
            v = {tuple(round(e, 4) for e in m.P[i]): m.P[i] for i in p.ids}
            return list(v.values()) + [(m.P[a] + m.P[b] + m.P[c]) / 3 for a, b, c in (m.T[t] for t in p.tris[:24])]
        pts = [puntas(p) for p in s.piezas]
        s.toca = {p.id: {} for p in s.piezas}
        for i in range(n):
            cerca = np.nonzero(np.all(lo[i + 1:] <= hi[i], axis=1) & np.all(hi[i + 1:] >= lo[i], axis=1))[0] + i + 1
            p = s.piezas[i]
            for j in cerca.tolist():
                q = s.piezas[j]
                d = tol
                if arbol(p).overlap(arbol(q)):
                    d = 0.0
                else:
                    for a, b in ((p, q), (q, p)):
                        for v in pts[a.id]:
                            h = arbol(b).find_nearest(v, d)
                            if h[0] is not None and h[3] < d:
                                d = h[3]
                if d < tol:
                    s.toca[i][j] = s.toca[j][i] = d
        s._agarrar_islas(tol)
        return s.toca

    def _agarrar_islas(s, tol):
        """Lo que quedó en el aire (un estandarte separado del muro, con su vara) se agarra de lo más cercano que llegue al piso."""
        cuenta = [p.mat not in ("hueco", "planta") for p in s.piezas]
        lo, hi, c = (np.array([tuple(getattr(p, e)) for p in s.piezas]) for e in ("lo", "hi", "c"))
        llega, cola = set(), [p.id for p in s.piezas if s.en_el_piso(p) and cuenta[p.id]]
        while cola:
            while cola:
                k = cola.pop()
                if k not in llega:
                    llega.add(k)
                    cola += [v for v in s.toca[k] if cuenta[v] and v not in llega]
            a, b = np.array([p.id for p in s.piezas if cuenta[p.id] and p.id not in llega], int), np.array(sorted(llega), int)
            if len(a):
                lejos = np.linalg.norm(np.maximum(np.maximum(lo[a][:, None] - hi[b][None], lo[b][None] - hi[a][:, None]), 0), axis=2) + .01 * np.linalg.norm(c[a][:, None] - c[b][None], axis=2)
                i, j = np.unravel_index(lejos.argmin(), lejos.shape)
                i, j = int(a[i]), int(b[j])
                s.toca[i][j] = s.toca[j][i] = tol
                cola = [i]

    def en_el_piso(s, p, z=.03):
        return p.lo.z < z

    # ---------- el turno de cada una en la obra
    def ordenar(s, plan, hilada=.09, salto=.0015):
        """plan = {parte: (desde, hasta)}: qué tramo del avance lleva cada parte. Los tramos se pueden encimar: son varias cuadrillas.
        Una parte puede llevar además un tramo distinto por rango: (desde, hasta, {TECHO: (desde, hasta)}).
        Al final, ninguna pieza queda puesta antes que alguna de las que la sostienen."""
        grupos = collections.defaultdict(list)
        for p in s.piezas:
            k = p.parte if p.parte in plan else p.parte[0] if p.parte else p.junta
            t = plan.get(k, plan["*"])
            for rangos, tramo in (t[2].items() if len(t) > 2 else ()):
                if p.rango in (rangos if isinstance(rangos, tuple) else (rangos,)):
                    grupos[k, rangos, tramo].append(p)
                    break
            else:
                grupos[k, None, tuple(t[:2])].append(p)
        for (_, _, (a, b)), ps in grupos.items():
            cen = sum((p.c for p in ps), V((0, 0, 0))) / len(ps)

            def clave(p):
                ang = math.atan2(p.c.y - cen.y, p.c.x - cen.x) / math.tau + .5
                z = p.lo.z
                if p.rango in (PIEDRA, PARED):
                    return (p.rango, math.floor(z / hilada), ang)
                if p.rango == TECHO:
                    return (p.rango, round(math.atan2(p.n.y, p.n.x) / 1.5), z // .05, ang)
                return (p.rango, z // .2, ang)
            ps.sort(key=clave)
            peso = [max(.02, p.area) ** .5 for p in ps]
            tot, va = sum(peso), 0.0
            for p, w in zip(ps, peso):
                p.turno = a + (b - a) * va / tot
                va += w
        s.apoyar(salto)

    def apoyar(s, salto=.0015):
        """El turno de una pieza nunca es anterior al de la primera vecina que la une con el piso."""
        toca = getattr(s, "toca", None) or s.contactos()
        listo, cola = {}, []
        for p in s.piezas:
            if s.en_el_piso(p):
                heapq.heappush(cola, (p.turno, p.id))
        while cola:
            t, k = heapq.heappop(cola)
            if k in listo:
                continue
            listo[k] = t
            for v in toca[k]:
                if v not in listo:
                    q = s.piezas[v]
                    if q.mat == "hueco":
                        continue
                    heapq.heappush(cola, (max(q.turno, t + max(salto, s.piezas[k].tarda)), v))
        s.sueltas = [p.id for p in s.piezas if p.id not in listo and p.mat != "hueco"]
        atraso = 0.0
        for k, t in listo.items():
            atraso = max(atraso, t - s.piezas[k].turno)
            s.piezas[k].turno = t
        techo = {}
        for p in s.piezas:
            if p.rango in (FALDON, TECHO):
                techo[p.parte] = max(techo.get(p.parte, 0), p.turno)
        for p in s.piezas:       # la oscuridad de adentro va con el techo puesto: antes se vería desde arriba
            if p.mat == "hueco":
                p.turno = max([s.piezas[v].turno for v in toca[p.id] if s.piezas[v].mat != "hueco"] + [techo.get(p.parte, p.turno)]) + salto
        for k in s.sueltas:
            p = s.piezas[k]
            q = min((s.piezas[j] for j in listo), key=lambda q: (q.c - p.c).length)
            p.turno = max(p.turno, q.turno + salto)
        cuales = "".join(f"; {p.parte[0] if p.parte else '*'} de {p.mat} en ({p.c.x:.2f}, {p.c.y:.2f}, {p.c.z:.2f})" for p in (s.piezas[k] for k in s.sueltas[:8]))
        print(f"  orden: {len(s.piezas)} piezas, {len(s.sueltas)} sin apoyo encontrado{cuales}. La que más se atrasó, {atraso:.3f}", flush=True)

    def recorridos(s, centro=(0, 0), gancho=None):
        """De dónde viene cada pieza y cómo se asienta. gancho(turno) = dónde está la carga de la grúa, o None."""
        r = s.r
        for p in s.piezas:
            fuera = V((p.c.x - centro[0], p.c.y - centro[1], 0))
            fuera = fuera.normalized() if fuera.length > .05 else V((0, -1, 0))
            if p.n.length > .5 and abs(p.n.z) < .5:
                fuera = V((p.n.x, p.n.y, 0)).normalized()
            p.pivote = p.c.copy()
            g = lambda k: V((r.uniform(-k, k), r.uniform(-k, k), r.uniform(-k, k)))
            if p.rango == PLANTA or p.mat == "tierra":         # una mata brota; una loma se levanta desde el suelo
                p.modo, p.dura, p.pivote = CRECE, .9, V((p.c.x, p.c.y, p.lo.z))
            elif p.mat == "hueco":
                p.modo, p.dura = CRECE, .05
            elif p.n.length > .5 and p.n.z < -.3:          # el forro de abajo: si bajara, pasaría a través del de arriba
                p.modo, p.dura = CRECE, .25
            elif p.rango in (PIEDRA, ADORNO) and not p.junta:
                p.modo, p.dura = CAE, .50
                p.desde = ARRIBA * r.uniform(.15, .24) + fuera * r.uniform(.01, .05)
                p.giro = g(.30)
            elif p.rango == POSTE:
                p.modo, p.dura = PARA, .95
                p.pivote = V((p.c.x, p.c.y, p.lo.z))
                p.giro = ARRIBA.cross(fuera) * min(.60, .42 / max(p.largo, .1)) * r.uniform(.8, 1.1)
                p.desde = ARRIBA * .12
            elif p.rango in (VIGA, FALDON):
                p.modo, p.dura = CAE, .75
                p.desde = ARRIBA * r.uniform(.20, .30)
                p.giro = V((r.uniform(-.10, .10), r.uniform(-.10, .10), r.uniform(-.30, .30)))
            elif p.rango == PARED:
                p.modo, p.dura = ARRIMA, .55
                p.pivote = V((p.c.x, p.c.y, p.lo.z))
                p.giro = ARRIBA.cross(fuera) * r.uniform(.45, .65)
                p.desde = fuera * .05 + ARRIBA * .05
            elif p.rango == TECHO:
                p.modo, p.dura = DESLIZA, .42
                n = p.n if p.n.length > .5 else ARRIBA
                baja = V((n.x, n.y, 0))
                baja = (baja.normalized() * n.z - ARRIBA * V((n.x, n.y, 0)).length) if baja.length > .1 else V((0, 0, 0))
                p.desde = n * .13 + baja * r.uniform(.06, .12)
                p.giro = V((-n.y, n.x, 0)) * -.35 + g(.12)
            else:                # un objeto entero: baja derecho y se hamaca
                p.modo, p.dura = CUELGA, 1.0
                p.pivote = V((p.c.x, p.c.y, p.hi.z))
                p.desde = ARRIBA * .30 + fuera * .10
                p.giro = ARRIBA.cross(fuera) * .30
            if gancho:
                q = gancho(p)
                if q is not None:
                    p.desde = q
        return s

    def enteras(s, piso=lambda p: 0.0, atras=(0, 1), salvo=lambda p: False, acuesta=lambda p: None, sale=lambda p: None):
        """Después de recorridos(): ninguna crece en el aire. Las piedras suben desde atrás del muro, para el lado de 'atras' (el que no mira a la cámara), y
        pasan por arriba; los postes y las tablas se paran desde el piso; las vigas suben desde adentro; una teja, desde el alero; una tela se suelta.
        piso(p) = a qué altura está parado el que la pone (un andamio, el patio). acuesta(p) = (hacia dónde, ángulo) en que estaba lo que se para, si no
        puede ser para afuera: que no pase a través de lo que ya está. sale(p) = de qué lugar (x, y) sale una madera que va en lo alto: un balcón, desde adentro
        de su torre, que es de donde lo arman."""
        r, atras = s.r, V((*atras, 0)).normalized()
        cen = {}
        for p in s.piezas:
            cen.setdefault(p.parte, []).append(p.c)
        cen = {k: sum(v, V((0, 0, 0))) / len(v) for k, v in cen.items()}
        g = lambda k: V((r.uniform(-k, k), r.uniform(-k, k), r.uniform(-k, k)))
        for p in s.piezas:
            if p.modo == CRECE or salvo(p):
                continue
            n = V((p.n.x, p.n.y, 0))
            de_atras = (-n.normalized() if n.dot(atras) <= .2 * n.length else n.normalized()) if n.length > .5 else atras
            baja = -min(r.uniform(.28, .36), max(0.0, p.lo.z - piso(p)))       # desde donde pisa el que la alcanza
            p.pivote = p.c.copy()
            if p.mat == "tela":
                p.modo, p.dura, p.pivote = DESPLIEGA, .9, V((p.c.x, p.c.y, p.hi.z))
            elif p.rango == TECHO:
                m = p.n if p.n.length > .5 else ARRIBA
                alero = V((m.x, m.y, 0))
                alero = (alero.normalized() * m.z - ARRIBA * alero.length) if alero.length > .1 else atras * -1
                p.modo, p.dura = TRAE, .60
                p.desde, p.giro = alero * r.uniform(.22, .32) + m * .02, V((-m.y, m.x, 0)) * -.35 + g(.12)
            elif p.rango in (POSTE, VIGA, FALDON, PARED) and sale(p) and not p.junta:
                h = V((sale(p)[0] - p.c.x, sale(p)[1] - p.c.y, 0))
                p.modo, p.dura = TRAE, .80
                p.desde, p.giro = h.normalized() * min(h.length, .42) - ARRIBA * .10, V((0, 0, r.uniform(-.25, .25)))
            elif p.rango in (POSTE, PARED) and p.hi.z - p.lo.z > .8 * p.largo and not p.junta:
                fuera = V((p.c.x - cen[p.parte].x, p.c.y - cen[p.parte].y, 0))
                fuera = fuera.normalized() if fuera.length > .03 else -atras
                p.modo, p.dura = ALZA, 1.0 if p.rango == POSTE else .75
                p.pivote = V((p.c.x, p.c.y, p.lo.z))
                h, ang = acuesta(p) or (fuera, 1.42 if p.lo.z < .25 else .8)
                if acuesta(p):                             # y para ese lado cae, si desarman o atacan la obra
                    p.hacia = V((*h, 0)[:3]).normalized()
                p.giro = ARRIBA.cross(V((*h, 0)[:3]).normalized()) * ang * r.uniform(.94, 1.04)
                p.desde = ARRIBA * .03
            elif p.rango in (VIGA, FALDON, PARED):
                h = V((cen[p.parte].x - p.c.x, cen[p.parte].y - p.c.y, 0)) * .5 if p.parte else atras * .2
                p.modo, p.dura = TRAE, .80
                p.desde, p.giro = h + ARRIBA * baja * 1.2, V((r.uniform(-.10, .10), r.uniform(-.10, .10), r.uniform(-.45, .45)))
            else:                                                              # una piedra, o un objeto entero
                p.modo, p.dura = TRAE, .62 if p.area < .05 else .75
                p.desde, p.giro = de_atras * r.uniform(.30, .38) + ARRIBA * baja, g(.25)
        return s

    def izar(s, ps, turno, tarda, desde, giro=(0, 0, 0), gancho=None, dura=2.7, viaje=None, espera=9.0):
        """La grúa lleva ps, todas juntas, como una sola cosa. turno = cuándo la engancha; tarda = cuánto avance tiene para dejarla (si la obra va rápido, no
        hay dos en el aire); desde = dónde estaba el gancho; giro = cómo estaba, medido desde cómo queda; gancho = de dónde se la agarra, ya puesta;
        espera = desde qué avance está en su pila. Después hay que volver a llamar a apoyar(): lo que va encima tiene que esperarla."""
        lo, hi = (V([f(getattr(p, q)[e] for p in ps) for e in range(3)]) for f, q in ((min, "lo"), (max, "hi")))
        gancho = V(gancho) if gancho is not None else V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z))
        for p in ps:
            p.modo, p.dura, p.turno, p.tarda, p.espera = IZA, dura, turno, tarda, espera
            p.pivote, p.desde, p.giro = gancho.copy(), V(desde) - gancho, V(giro)
            p.viaje = viaje if viaje is not None else max(gancho.z + .22, 1.45)
        return gancho

    # ---------- con cuánta vida se cae cada una
    def danar(s, focos, cuanto=.5, radio=.55, vida=(.12, .62)):
        """Las que se pierden cuando el edificio está dañado: primero tejas y tablas cerca de los focos, nunca algo que sostenga."""
        toca = getattr(s, "toca", None) or s.contactos()
        for p in s.piezas:
            p.dano = 9.0
            d = min((p.c - V(f)).length for f in focos)
            cerca = max(0.0, 1 - d / (radio * 2))
            prob = {TECHO: .62, PARED: .26, FALDON: .22, VIGA: .06, PIEDRA: .05, ADORNO: .05}.get(p.rango, 0) * cuanto * 2 * (.18 + 1.3 * cerca ** 1.5)
            if p.mat in ("hueco", "planta") or p.lo.z < .25 or s.r.random() > prob:
                continue
            # piedra: sólo las de arriba de todo, que no tienen nada encima
            if p.rango in (PIEDRA, VIGA) and any(s.piezas[v].c.z > p.c.z + .02 and s.piezas[v].rango in (PIEDRA, VIGA, POSTE) for v in toca[p.id]):
                continue
            p.dano = vida[0] + (vida[1] - vida[0]) * (.25 * s.r.random() + .75 * cerca ** .7) * (.55 if p.rango in (FALDON, PIEDRA) else 1.0)
        return s

    def dano_en_orden(s, salto=.02):
        """Nada se cae antes que lo que tiene encima; y al repararlo, vuelve primero: una tabla que llegara después que sus tejas las atravesaría. Lo que
        sostiene algo que no se cae, tampoco se cae. Después de tocar p.dano de a una, hay que volver a llamarla."""
        toca = getattr(s, "toca", None) or s.contactos()
        for p in sorted((p for p in s.piezas if p.dano < 2), key=lambda p: -p.turno):
            encima = [q for q in (s.piezas[k] for k in toca[p.id]) if q.turno > p.turno and q.c.z > p.c.z + .004 and q.mat not in ("hueco", "planta") and q.rango != PIEDRA]
            if any(q.dano > 2 for q in encima):
                p.dano = 9.0
            elif encima:
                p.dano = max(.03, min([p.dano] + [q.dano - salto for q in encima]))
        return s

    # ---------- lo que no se ve en el edificio terminado y sí con la pieza suelta
    def por_dentro(s, tono=.42, solo_hojas=False):
        """Malla aparte con los lados que faltan: el espesor de los trozos de pared, el dorso de las tejas, las caras escondidas."""
        m = s.m
        D = type(m)(1)
        for n in s.capas:
            setattr(D, n, [])
        resto = [n for n in s.capas if n not in ("P", "N", "UV", "C", "X", "A")]
        liso = (0.0, 1.0) if isinstance(m.X[0], tuple) else 0.0        # sin suciedad ni color de reino
        de = []

        def puntos(p, pts, uvs, n, c, x):
            b = len(D.P)
            for q, uv in zip(pts, uvs):
                D.P.append(V(q))
                D.N.append(n)
                D.UV.append(uv)
                D.C.append(c)
                D.X.append(x)
                D.A.append(.62)
                for e in resto:
                    getattr(D, e).append(getattr(m, e)[p.ids[0]])
                de.append(p.id)
            return b

        def tri(a, b, c, n):
            g = (D.P[b] - D.P[a]).cross(D.P[c] - D.P[a])
            if g.length > 1e-9:
                D.T.append((a, b, c) if g.dot(n) >= 0 else (a, c, b))

        def poner(p, pts, uvs, n, c, x):
            b = puntos(p, pts, uvs, n, c, x)
            for i in range(1, len(pts) - 1):
                tri(b, b + i, b + i + 1, n)
        for p in s.piezas:
            if p.mat in ("hueco", "planta") or p.junta or solo_hojas and not (p.hoja and p.mat != "teja"):
                continue
            pos = lambda i: tuple(round(e / 2e-5) for e in m.P[i])
            bordes, rep = {}, {}
            for t in p.tris:
                w = m.T[t]
                for a, b in ((w[0], w[1]), (w[1], w[2]), (w[2], w[0])):
                    k = frozenset((pos(a), pos(b)))
                    if len(k) == 2:
                        bordes[k] = None if k in bordes else (a, b)
                for i in w:
                    rep.setdefault(pos(i), i)
            bordes = [e for e in bordes.values() if e]
            if not bordes:
                continue
            i0 = m.T[p.tris[0]][0]
            med = lambda L: tuple(sum(L[i][e] for i in list(rep.values())[:8]) / min(8, len(rep)) for e in range(len(L[i0])))
            c = tuple(min(q, 1.4) * tono * 1.5 for q in med(m.C))
            x = liso
            suma = sum(((m.P[b] - m.P[a]).cross(m.P[q] - m.P[a]) / 2 for a, b, q in (m.T[t] for t in p.tris)), V((0, 0, 0))).length
            if p.hoja or p.n.length > .5 and (len(p.tris) <= 4 or suma > .93 * p.area):      # una sola lámina, aunque esté vencida: el entablado de un techo
                # una cáscara: dorso y, si es piedra, canto
                e = s.grueso(p) if p.hoja and p.mat != "teja" else .012
                atras = lambda i: m.P[i] - (p.n * .7 + m.N[i] * .3).normalized() * e
                dorso = tuple(max(q, .62 * k) for q, k in zip(c, (1.0, .96, .90))) if p.mat == "madera" else c
                ids = sorted({i for t in p.tris for i in m.T[t]})
                b0 = puntos(p, [atras(i) for i in ids], [m.UV[i] for i in ids], -p.n, dorso, m.X[ids[0]] if p.mat == "teja" else x)
                k = {i: b0 + j for j, i in enumerate(ids)}
                for t in p.tris:
                    tri(*(k[i] for i in m.T[t]), -p.n)
                tablon = p.mat == "madera" and p.n.z > -.3 and p.area > .01 and not solo_hojas
                if p.hoja and p.mat != "teja" or tablon:       # el canto: de costado, una lámina sola se vería como una raya negra
                    claro = tuple(max(q, k) for q, k in zip(c, (1.25, 1.18, 1.05))) if tablon else tuple(q * 1.25 for q in c)
                    for a, b in bordes:
                        n = (m.P[b] - m.P[a]).cross(p.n)
                        if n.length < 1e-9:
                            continue
                        n.normalize()
                        if n.dot((m.P[a] + m.P[b]) / 2 - p.c) < 0:
                            n = -n
                        poner(p, [m.P[a], m.P[b], atras(b), atras(a)], s._canto((m.P[b] - m.P[a]).length, e, p), n, claro, x)
                continue
            # un cuerpo al que le faltan caras: cada agujero se tapa con un abanico
            sig = collections.defaultdict(list)
            for a, b in bordes:
                sig[pos(a)].append((pos(b), a))
                sig[pos(b)].append((pos(a), b))
            visto = set()
            for ini in list(sig):
                if ini in visto:
                    continue
                aro, q = [], ini
                while q is not None and q not in visto:
                    visto.add(q)
                    aro.append(rep[q])
                    q = next((b for b, _ in sig[q] if b not in visto), None)
                if len(aro) < 3:
                    continue
                cen = sum((m.P[i] for i in aro), V((0, 0, 0))) / len(aro)
                n = V((0, 0, 0))
                for a, b in zip(aro, aro[1:] + aro[:1]):
                    n += (m.P[a] - cen).cross(m.P[b] - cen)
                if n.length < 1e-9:
                    continue
                n.normalize()
                mitad = (p.lo + p.hi) / 2
                if n.dot(cen - mitad) < 0:
                    n = -n
                b0 = puntos(p, [m.P[i] for i in aro] + [cen], [m.UV[i] for i in aro] + [m.UV[aro[0]]], n, c, x)
                k = len(aro)
                if k <= 8 and max(abs((m.P[i] - cen).dot(n)) for i in aro) < .004:       # plano: sin el punto del medio
                    for i in range(1, k - 1):
                        tri(b0, b0 + i, b0 + i + 1, n)
                else:
                    for i in range(k):
                        tri(b0 + i, b0 + (i + 1) % k, b0 + k, n)
        s.dentro, s.de_dentro = D, de
        return D

    def _canto(s, largo, alto, p):
        """UV para un lado que no existía: un pedazo de la franja de piedra lisa (o de viga), sin salirse."""
        x, y, w, h = s.franjas.get("piedra" if p.mat in ("piedra", "revoque") else "viga", (0, 0, s.lado, s.alto_atlas))
        a, b = min(largo * s.px, w * .3), min(alto * s.px, h * .9)
        u, v = x + (p.azar * 7 % 1) * (w - a), y + h * .05
        q = lambda i, j: ((u + i * a) / s.lado, 1 - (v + j * b) / s.alto_atlas)
        return [q(0, 0), q(1, 0), q(1, 1), q(0, 1)]

    # ---------- hacia Godot
    def parecidas(s, otras):
        """Para el modelo de lejos: cuál de las piezas de cerca es cada una (la más cercana del mismo material y parecido tamaño). Un objeto entero, con otro
        igual: de lejos puede tener más de otro material, y un hacha se iría con la de al lado."""
        C = np.array([tuple(q.c) for q in otras.piezas])
        E = np.array([tuple(q.tam) for q in otras.piezas])
        M = np.array([q.junta or str(CODIGO[q.mat]) for q in otras.piezas])
        r = []
        for p in s.piezas:
            d = np.linalg.norm(C - np.array(tuple(p.c)), axis=1) + .35 * np.linalg.norm(E - np.array(tuple(p.tam)), axis=1) + 5.0 * (M != (p.junta or str(CODIGO[p.mat])))
            k = int(d.argmin())
            r.append(k)
            q = otras.piezas[k]
            for n in ("turno", "dura", "modo", "desde", "giro", "dano", "sale", "cuerpo", "azar", "cae", "espera", "tarda", "viaje", "ladea"):
                setattr(p, n, getattr(q, n))
            p.pivote = q.pivote.copy()
        return r


G = 3.9               # el mismo peso que en el derrumbe y en el sombreador


def caida(p, Q, r, fuera, hacia=None, borde=1.9):
    """Cómo cae sola una pieza que no pasó por la simulación (un andamio, una estaca, una teja que se suelta, una piedra al desarmar) y
    cómo queda en el piso: acostada sobre su cara más grande y apoyada. Q, sus puntos; fuera, para dónde se va; hacia, para dónde se
    tumba, si importa. Deja p.cae = corrimiento y giro finales, segundos hasta el piso, cuánto espera, alrededor de qué gira,
    con cuánto impulso sale (-1: se tumba sobre su pie; -2, ídem, y justo hacia donde se le dijo) y su grosor tirada."""
    med = Q.mean(0)
    _, vec = np.linalg.eigh((Q - med).T @ (Q - med))
    ext = np.ptp((Q - med) @ vec, axis=0)
    orden = np.argsort(ext)
    ext = np.maximum(ext[orden], .004)
    ejes = [V(vec[:, k]) for k in orden]
    lo, hi = Q.min(0), Q.max(0)
    f = V((fuera[0], fuera[1], 0))
    f = f.normalized() if f.length > .02 else V((0, -1, 0))
    largo = ejes[2] if ejes[2].z > 0 else -ejes[2]
    if ext[2] > 2.6 * ext[1] and largo.z > .75:
        # parada: se vuelca alrededor de su pie
        pie = Q[Q[:, 2] < lo[2] + .1 * (hi[2] - lo[2])].mean(0)
        o = V((pie[0], pie[1], lo[2]))
        a = r.uniform(-.6, .6) if hacia is None else 0
        d = V(hacia).normalized() if hacia is not None else V((f.x * math.cos(a) - f.y * math.sin(a), f.x * math.sin(a) + f.y * math.cos(a), 0))
        q = largo.rotation_difference(d)
        # si el pie es ancho, no queda a nivel: la punta baja hasta tocar
        eje, ang = q.to_axis_angle()
        cola, punta = Q[Q[:, 2] < lo[2] + .3 * (hi[2] - lo[2])], Q[Q[:, 2] > hi[2] - .1 * (hi[2] - lo[2])]
        toca = lambda L, w: float(((L - np.array(tuple(o))) @ np.array(Quaternion(eje, w).to_matrix()).T)[:, 2].min())
        while ang < 2.2 and toca(punta, ang) > toca(cola, ang):
            ang += .01
        q = Quaternion(eje, ang)
        sube, seg = -1.0 if hacia is None else -2.0, max(.35 + .60 * math.sqrt(ext[2]), math.sqrt(2 * max(o.z, 0) / G) + .25)
        lejos = d * min(.02 + .12 * max(o.z, 0), .25)
    else:
        # de las caras sobre las que puede quedar, la que ya está más cerca del piso
        n = max((e for e, x in zip(ejes, ext) if x < 1.5 * ext[0]), key=lambda e: abs(e.z))
        q = n.rotation_difference(ARRIBA if n.z > 0 else -ARRIBA)
        q = Quaternion(ARRIBA, r.uniform(-.5, .5) * (1 if ext[2] < .5 else .4)) @ q
        o = V((lo + hi) / 2)
        sube = r.uniform(.05, .30)
        alto = max(0.0, lo[2])
        seg = max(.12, (sube + math.sqrt(sube * sube + 2 * G * alto)) / G)
        lejos = f * min(r.uniform(.25, .80) * seg, .85) + V((-f.y, f.x, 0)) * r.uniform(-.12, .12) * seg
    e, a = q.to_axis_angle()
    if a > math.pi:
        e, a = -e, math.tau - a
    if sube > 0 and lo[2] > .45 and ext[2] < .32:      # de lo alto, lo chico da una vuelta entera de más
        a += math.tau if r.random() < .7 else -math.tau
    R = np.array(Quaternion(e, a).to_matrix())
    T = (Q - np.array(tuple(o))) @ R.T
    fin = V((o.x + lejos.x, o.y + lejos.y, .003 - float(T[:, 2].min())))
    if hacia is None:      # nada se va lejos: el lugar de al lado puede ser de otro
        for k in (0, 1):
            if abs(o[k]) < borde:
                fin[k] = max(-borde, min(borde, fin[k]))
    p.cae = dict(corre=fin - o, giro=V(e) * a, seg=seg, espera=.12 + .5 * p.azar, centro=o, sube=sube, alto=float(np.ptp(T[:, 2])))
    return p.cae


def tabla(listas):
    """Una columna por pieza, para todas las listas seguidas. Devuelve los 10 renglones de la textura (alto, ancho, 4) y numera p.fila."""
    ps = [p for L in listas for p in L]
    R = np.zeros((10, len(ps), 4), dtype=np.float32)
    for k, p in enumerate(ps):
        p.fila = k
        R[0, k] = (*godot(p.pivote), p.turno)
        R[1, k] = (*godot(p.desde), p.dura)
        R[2, k] = (*godot(p.giro), p.modo)
        R[3, k] = (p.dano, p.sale, CODIGO[p.mat], p.azar)
        f = V((p.c.x, p.c.y, 0))
        f = (V((p.n.x, p.n.y, 0)) if p.n.length > .5 and abs(p.n.z) < .95 else f)
        f = f.normalized() if f.length > .02 else V((0, -1, 0))
        c = p.cae
        R[4, k] = (*godot(c["corre"]), c["seg"])
        R[5, k] = (*godot(c["giro"]), c["espera"])
        R[6, k] = (*godot(c["centro"]), c["sube"])
        R[7, k] = (*godot(f), c["alto"])
        R[8, k] = (p.espera, max(p.tarda, 1e-4), p.viaje, 0)
        if p.ladea:                       # el sombreador lo sabe por el daño, entre 2 y 3: así no lee este renglón de todas
            R[3, k, 0] = 2 + p.ladea[0]
            R[9, k] = (*godot(p.ladea[1]), 0)
    return R


def capa(ob, m, fila, cuerpo):
    """Escribe el número de fila y el de cuerpo en la tercera capa de UV. Van a la mitad del número: aguantan el redondeo."""
    me = ob.data
    while len(me.uv_layers) < 2:
        me.uv_layers.new(name=f"UV{len(me.uv_layers)}")
    c = me.uv_layers.new(name="Pieza")
    idx = np.array(m.T, dtype=np.int64).ravel()
    q = np.zeros((len(m.P), 2), dtype=np.float32)
    q[:, 0] = fila
    q[:, 1] = 1.0 - np.array(cuerpo, dtype=np.float32)       # el glTF da vuelta la V
    c.data.foreach_set("uv", q[idx].ravel())


def numerar(ob, m, de, piezas):
    # la oscuridad de adentro se marca con un cuarto de más: así el sombreador la reconoce sin leer la tabla. Con -1, lo que se esconde: ver partidas()
    capa(ob, m, [piezas[k].fila + .25 * (piezas[k].mat == "hueco") if k >= 0 else -1 for k in de], [piezas[k].cuerpo if k >= 0 else -1 for k in de])
