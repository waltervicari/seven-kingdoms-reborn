"""Los huesos que asoman cuando un cuerpo se pudre (frente3d/guiones/restos3d.gd): un esqueleto liviano por cada esqueleto de animación, con los mismos huesos y
las mismas articulaciones. No se modela a mano ninguno: se leen las articulaciones del .glb que ya está hecho y se arma encima costillar, columna, cadera,
calavera, brazos, piernas y cola, a la medida de cada uno. El de las personas es uno solo para las diez etnias y todos sus oficios.

  arte/restos/construir.sh            todos, a frente3d/arte/restos/NOMBRE.glb ("cerca" y "lejos"), con su .import
  arte/restos/construir.sh rattus     uno

Cada punto lleva en la UV cuánta luz le llega (la cuenca del ojo, casi nada) y su turno para irse: 0 las manos y los pies, 1 el costillar y la calavera, que son lo
último que queda en el dibujo de 1997. Rehacerlos da los mismos archivos. Con el python de Blender, que trae numpy. 7k-moderno. GPL-3.0-or-later.
"""
import hashlib
import json
import pathlib
import struct
import sys

import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ARTE = RAIZ / "frente3d/arte"
A = lambda *p: np.array(p, float)
# de qué .glb se leen; cuánto mide la calavera contra el ancho de los hombros, y cuánto se le alarga el hocico
RIGS = {"persona": ("personas/movimientos.glb", 1.42, 0), "gente": ("gente/movimientos.glb", 1.18, 0), "soldado": ("normandos/soldado.glb", 1.18, 0),
        "rattus": ("unidades/rattus.glb", 1.05, .95), "broosken": ("unidades/broosken.glb", 1.10, .30), "haubudam": ("unidades/haubudam.glb", .78, .05),
        "pfith": ("unidades/pfith.glb", 1.50, .10), "doink": ("unidades/doink.glb", 1.40, .40), "wyrm": ("unidades/wyrm.glb", 1.40, .70),
        "droog": ("unidades/droog.glb", 1.20, .55), "ick": ("unidades/ick.glb", 1.50, .20), "sauroid": ("unidades/sauroid.glb", 1.10, 1.25),
        "holgh": ("unidades/holgh.glb", 0, 0), "caravana": ("unidades/caravana.glb", 0, 0)}


def articulaciones(ruta):
    """{hueso: dónde está, en la pose de modelado}, en los ejes de Godot: mira a +Z, y su derecha (_d) es -X."""
    b = ruta.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    s = j["skins"][0]
    a = j["accessors"][s["inverseBindMatrices"]]
    v = j["bufferViews"][a["bufferView"]]
    m = np.frombuffer(b, "<f4", a["count"] * 16, 28 + n + v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, 4, 4).transpose(0, 2, 1)
    p = np.linalg.inv(m.astype(float))[:, :3, 3]
    return {j["nodes"][k]["name"]: p[i] for i, k in enumerate(s["joints"])}


def carne(ruta):
    """Los puntos y las normales del cuerpo de un monstruo o del camello, en la misma pose: adentro de eso tienen que entrar los huesos."""
    b = ruta.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])

    def lista(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        tipo, cuantos = {5126: "<f4", 5120: "i1", 5122: "<i2"}[a["componentType"]], 3
        salto, desde = v.get("byteStride", np.dtype(tipo).itemsize * cuantos), 28 + n + v.get("byteOffset", 0) + a.get("byteOffset", 0)
        crudo = np.frombuffer(b, "u1", salto * (a["count"] - 1) + np.dtype(tipo).itemsize * cuantos, desde)
        q = np.lib.stride_tricks.as_strided(crudo, (a["count"], np.dtype(tipo).itemsize * cuantos), (salto, 1)).copy().view(tipo).astype(float)
        return q if tipo == "<f4" else q / np.iinfo(tipo).max
    m = next(m for m in j["meshes"] if m["name"].endswith("cerca"))
    V, N = (np.concatenate([lista(q["attributes"][c]) for q in m["primitives"]]) for c in ("POSITION", "NORMAL"))
    return V, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


def sale(P, cuerpo):
    """De cada punto: cuánto asoma del cuerpo (negativo, está adentro) y para qué lado. Con los seis puntos más cercanos, que una punta suelta no manda."""
    V, N = cuerpo
    d, n = np.zeros(len(P)), np.zeros((len(P), 3))
    for a in range(0, len(P), 256):
        k = np.argsort(((P[a:a + 256, None] - V[None]) ** 2).sum(2), axis=1, kind="stable")[:, :6]
        d[a:a + 256] = np.median(((P[a:a + 256, None] - V[k]) * N[k]).sum(2), 1)
        n[a:a + 256] = N[k].mean(1)
    return d, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


class Malla:
    def __init__(s, huesos):
        s.nombres = sorted(huesos)
        s.anillos = []                                             # de cada pieza, de a cuántos puntos va cada anillo; 0, una calavera
        s.V, s.N, s.UV, s.J, s.T, s.n = [], [], [], [], [], 0

    def sumar(s, V, T, luz, turno, huesos, anillo=0):
        V, T = np.asarray(V, float), np.asarray(T)
        c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        N = np.zeros_like(V)
        for k in range(3):
            np.add.at(N, T[:, k], c)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        s.V.append(V); s.N.append(N); s.T.append(T + s.n); s.anillos.append(anillo)
        s.UV.append(np.stack([np.broadcast_to(luz, len(V)), np.broadcast_to(turno, len(V))], 1).astype(float))
        s.J.append(np.broadcast_to([s.nombres.index(h) for h in (huesos if isinstance(huesos, list) else [huesos])], len(V)) if not isinstance(huesos, list)
                   else np.array([s.nombres.index(h) for h in huesos]))
        s.n += len(V)

    def meter(s, cuerpo, hondo):
        """Lo que asoma, para adentro: el tronco, todo junto y parejo, que las costillas no se amontonen; los demás tubos, de a un anillo, que así no se achatan;
        una calavera, entera, y si no entra, más chica."""
        suyos = [s.nombres.index(n) for n in ("pecho", "columna", "cadera", "tronco") if n in s.nombres]
        es = [np.isin(h, suyos) & bool(de) for h, de in zip(s.J, s.anillos)]
        tronco = [i for i, q in enumerate(es) if q.any()]
        for _ in range(8):
            V = np.concatenate([s.V[i][es[i]] for i in tronco])
            d = sale(V, cuerpo)[0]
            if (d > 0).mean() < .06:
                break
            lomo = V.mean(0)
            for i in tronco:
                s.V[i] = s.V[i] + (lomo - s.V[i]) * A(.04, 0, .04) * es[i][:, None]
        for i, (V, de) in enumerate(zip(s.V, s.anillos)):
            if i and es[i].all():                                  # la columna, que es la primera, sí: sigue la espalda
                continue
            medio = V.mean(0)
            for _ in range(6):
                d, n = sale(V, cuerpo)
                if de:
                    q = np.clip(d + hondo, 0, .05).reshape(-1, de)
                    peor = q.argmax(1)
                    mueve = -(q.max(1)[:, None] * n.reshape(-1, de, 3)[np.arange(len(q)), peor]) * .8
                    if len(q) > 3:                                 # sin quebrar el hueso
                        mueve[1:-1] = (mueve[:-2] + 2 * mueve[1:-1] + mueve[2:]) / 4
                    V = V + np.repeat(mueve, de, axis=0)
                else:
                    q = np.clip(d + hondo, 0, .06)
                    if (q > hondo).mean() < .04:
                        break
                    V = V - (q[:, None] * n).mean(0) * 1.6
                    medio = V.mean(0)
                    V = medio + (V - medio) * .95
            s.V[i] = V

    def tubo(s, P, r, lados, hueso, turno, luz=1.0, chato=1.0, plano=None):
        """Por los puntos P, de radio r en cada uno. chato: cuánto mide de grueso contra lo ancho; plano: para dónde es ancho. hueso: uno, o uno por punto."""
        P = np.asarray(P, float)
        k = len(P)
        r = np.broadcast_to(r, k)
        t = np.gradient(P, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        ref = np.broadcast_to(A(0, 0, 1) if plano is None else plano, (k, 3)).copy()
        malo = np.abs((ref * t).sum(1)) > .92
        ref[malo] = A(1, .1, 0)
        u = ref - t * (ref * t).sum(1, keepdims=True)
        u /= np.linalg.norm(u, axis=1, keepdims=True)
        w = np.cross(t, u)
        g = np.arange(lados) / lados * 2 * np.pi
        V = (P[:, None] + r[:, None, None] * (np.cos(g)[None, :, None] * u[:, None] + chato * np.sin(g)[None, :, None] * w[:, None])).reshape(-1, 3)
        T = []
        for i in range(k - 1):
            for q in range(lados):
                a, b = i * lados + q, i * lados + (q + 1) % lados
                T += [[a, b, a + lados], [b, b + lados, a + lados]]
        for i, orden in ((0, 1), (k - 1, -1)):                    # las tapas
            for q in range(1, lados - 1):
                T.append([i * lados, i * lados + (q + 1 if orden > 0 else q), i * lados + (q if orden > 0 else q + 1)])
        h = [hueso] * (k * lados) if isinstance(hueso, str) else [x for x in hueso for _ in range(lados)]
        s.sumar(V, T, np.repeat(np.broadcast_to(luz, k), lados), np.repeat(np.broadcast_to(turno, k), lados), h, lados)

    def largo(s, a, b, r, hueso, turno, cerca):
        """Un fémur, un húmero: fino en el medio, y en las puntas dos cabezas."""
        if cerca:
            t, k = A(0, .05, .13, .25, .60, .86, .95, 1), A(.7, 1.45, 1.25, .82, .72, 1.05, 1.5, .75)
        else:
            t, k = A(0, .10, .5, .90, 1), A(1.1, 1.3, .8, 1.3, 1.1)
        s.tubo(a + (b - a) * t[:, None], r * k, 6 if cerca else 4, hueso, turno, luz=np.where(k > 1.2, .92, 1))

    def calavera(s, centro, h, hocico, hueso, cerca):
        """De alto h, mirando a +Z. Cuencas, nariz, pómulos, dientes y quijada salen de hundir y levantar una bola."""
        nu, nv = (24, 17) if cerca else (12, 9)
        u = np.linspace(0, 2 * np.pi, nu, endpoint=False)
        u = u - .42 * np.sin(u)                                    # más puntos en la cara (u = 0 mira adelante)
        v = np.linspace(-.5, .5, nv)
        v = (v - .055 * np.sin(2 * np.pi * (v + .13)) - .055 * np.sin(2 * np.pi * .37)) * np.pi      # y entre los ojos y la boca
        v[0], v[-1] = -np.pi / 2, np.pi / 2
        if not cerca:                                              # con tan pocos, que caigan justo en las cuencas y en la nariz
            u = np.array([0, .19, .42, .68, 1.15, 2.1, np.pi]); u = np.concatenate([u, 2 * np.pi - u[-2:0:-1]])
            v = np.arcsin([-1, -.80, -.58, -.33, -.16, .03, .25, .72, 1])
        U, W = np.meshgrid(u, v)
        d = np.stack([np.sin(U) * np.cos(W), np.sin(W), np.cos(U) * np.cos(W)], -1).reshape(-1, 3)
        p = d * A(.37, .50, .46)
        x, y, z = d.T
        frente = np.clip(z, 0, 1)
        cerca_de = lambda cx, cy, a, b: np.exp(-(((np.abs(x) - cx) / a) ** 2 + ((y - cy) / b) ** 2) ** 1.6) * (z > 0)
        ojo, nariz = cerca_de(.40, .02, .22, .20), cerca_de(0, -.33, .13, .15)
        pomulo, ceja = cerca_de(.62, -.26, .20, .13), cerca_de(.36, .26, .30, .09)
        quijada = np.clip((-y - .38) / .45, 0, 1)
        p[:, 0] *= 1 - .22 * quijada - .06 * np.clip(-y, 0, 1)
        p[:, 2] *= 1 - .18 * np.clip(-z, 0, 1) * quijada
        p[:, 2] += .07 * quijada * frente
        p[:, 1] += .07 * np.clip(-z, 0, 1) * quijada * 2           # la nuca termina más arriba que la quijada
        p *= (1 - .40 * ojo - .25 * nariz + .07 * pomulo + .05 * ceja)[:, None]
        boca = np.exp(-((y + .66) / .055) ** 2) * (z > .15)
        p *= (1 - .07 * boca)[:, None]
        if hocico:
            bajo = 1 - .42 * min(hocico, 1) * np.clip(y * 3, 0, 1)      # la de un animal es baja: con la frente de una persona parecía una bola con pico
            p[:, 1] *= bajo
            p[:, 0] *= 1 - .14 * min(hocico, 1)
            k = frente * np.clip((.20 - y) / .45, 0, 1)
            p[:, 2] += hocico * .55 * k
            p[:, 0] *= 1 - .35 * min(hocico, 1) * k
            p[:, 1] *= 1 - .25 * min(hocico, 1) * k
        luz = np.clip(1 - .93 * ojo ** .7 - .85 * nariz - .55 * boca, .05, 1)
        T = []
        for i in range(nv - 1):
            for q in range(nu):
                a, b = i * nu + q, i * nu + (q + 1) % nu
                T += [[a, b, a + nu], [b, b + nu, a + nu]] if q < nu // 2 else [[a, b, b + nu], [a, b + nu, a + nu]]      # las dos mitades, en espejo
        s.sumar(centro + p * h, [t for t in T if not (t[0] < nu and t[1] < nu and t[2] < nu)], luz, 1.0, hueso)

    def costillar(s, h_y, h_z, abajo, arriba, a, b, zc, cuantas, hueso_de, r, cerca, atras):
        """cuantas costillas de cada lado, de la columna (atras) al esternón."""
        n = 8 if cerca else 5
        for i in range(cuantas):
            f = i / max(cuantas - 1, 1)                             # 0 la de más abajo
            y = abajo + (arriba - abajo) * f
            ancho = a * (.80 + .34 * np.sin(np.pi * min(f * .85 + .12, 1)) - .42 * f ** 3)
            hondo = b * (.86 + .22 * np.sin(np.pi * min(f + .1, 1)) - .30 * f ** 3)
            fin = .93 if f > .30 else .60 + f                       # las flotantes no llegan adelante
            g = np.linspace(.10, fin, n) * np.pi
            cae = (arriba - abajo) / cuantas * 1.5
            for lado in (-1, 1):
                P = np.stack([lado * ancho * np.sin(g), y - cae * np.sin(g * .62) + cae * .55 * np.clip(g / np.pi - .6, 0, 1), zc - hondo * np.cos(g)], 1)
                P[0] = A(lado * .10 * a, y + .1 * cae, atras)
                s.tubo(P, r * np.linspace(1.05, .85, n), 5 if cerca else 3, hueso_de(y), .92, luz=np.linspace(.75, 1, n), chato=.60, plano=A(0, 1, 0))


def bipedo(p, calavera, hocico, cerca):
    m = Malla(p)
    s = abs(p["brazo_d"][0] - p["brazo_i"][0]) / 2
    r = .118 * s
    cintura, pecho, cuello, cadera = p.get("columna", (p["cadera"] + p["pecho"]) / 2), p["pecho"], p.get("cuello", (p["brazo_d"] + p["brazo_i"]) / 2 + A(0, .45 * s, 0)), p["cadera"]
    hc = "columna" if "columna" in p else "cadera"
    cabezas = [n for n in ("craneo", "cabeza", "cabeza_d", "cabeza_i") if n in p]
    cabezas = cabezas[:1] if "craneo" in cabezas else cabezas
    # la columna: de la cadera al cuello, por atrás, con sus nudos
    atras = A(0, 0, -.34 * s)
    eje = [(cadera + atras * .9, "cadera"), (cintura + atras, hc), (pecho + atras * 1.1, "pecho"), ((pecho + cuello) / 2 + atras * 1.15, "pecho"), (cuello + atras * .5, "pecho")]
    if cabezas and "cuello" in p and calavera:
        eje.append((p[cabezas[0]] + atras * .25, "cuello"))
    P = np.array([q for q, _ in eje])
    k = 18 if cerca else 6
    t = np.linspace(0, len(P) - 1, k)
    fila = np.stack([np.interp(t, np.arange(len(P)), P[:, e]) for e in range(3)], 1)
    nudo = np.where(np.arange(k) % 2 == 0, 1.75, 1.05) if cerca else 1.35
    m.tubo(fila, r * nudo, 5 if cerca else 4, [eje[min(int(q + .5), len(eje) - 1)][1] for q in t], np.interp(t, [0, 1, 2, 5], [.55, .7, .9, .95]), luz=np.where(np.arange(k) % 2 == 0, 1, .7))
    # las costillas y el esternón
    alto = cuello[1] - pecho[1]
    centro = np.array([(pecho[0] + cuello[0]) / 2, 0, pecho[2] + .05 * s])
    antes = len(m.V)
    m.costillar(0, 0, pecho[1] - .30 * alto, cuello[1] - .12 * alto, .74 * s, .58 * s, centro[2], 9 if cerca else 6, lambda y: hc if y < pecho[1] - .12 * alto else "pecho",
                r * (.62 if cerca else .85), cerca, pecho[2] - .40 * s)
    for i in range(antes, len(m.V)):
        m.V[i] = m.V[i] + A(centro[0], 0, 0)
    fr = centro[2] + .56 * s
    m.tubo([A(centro[0], cuello[1] - .20 * alto, fr - .16 * s), A(centro[0], pecho[1] + .45 * alto, fr + .03 * s), A(centro[0], pecho[1] + .12 * alto, fr)], r * A(1.3, 1.0, .7), 5 if cerca else 4, "pecho", .92, chato=.5,
           plano=A(1, 0, 0))
    # la pelvis: dos alas que se abren atrás y se juntan adelante
    for l, lado in (("d", -1), ("i", 1)):
        x = abs(p["muslo_" + l][0] - cadera[0])
        ala = [A(.10 * x, .18 * s, -.34 * s), A(.95 * x, .42 * s, -.22 * s), A(1.45 * x, .34 * s, .06 * s), A(1.15 * x, .02 * s, .22 * s), A(.55 * x, -.16 * s, .26 * s), A(.04 * x, -.16 * s, .27 * s)]
        m.tubo([cadera + q * A(lado, 1, 1) for q in ala], r * A(1.4, 2.5, 2.3, 1.5, 1.1, 1.0), 5 if cerca else 4, "cadera", .60, luz=A(.7, .9, 1, .9, .85, .8), chato=.42, plano=A(0, 1, .4))
        # el brazo
        b, c, d = p["brazo_" + l], p["antebrazo_" + l], p["mano_" + l]
        m.tubo([A(centro[0] + lado * .10 * s, cuello[1] - .16 * alto, fr - .20 * s), (A(centro[0] + lado * .10 * s, cuello[1], fr - .2 * s) + b) / 2 + A(0, .02 * s, .05 * s), b + A(0, .06 * s, 0)], r * .75, 5 if cerca else 3,
               "clavicula_" + l if "clavicula_" + l in p else "pecho", .80)
        om = A(centro[0] + lado * .42 * s, b[1] - .10 * s, pecho[2] - .44 * s)      # el omóplato
        m.tubo([b + A(0, 0, -.08 * s), om + A(0, .16 * s, 0), om + A(0, -.42 * s, .04 * s)], r * A(.8, 2.6, .7), 5 if cerca else 4, "clavicula_" + l if "clavicula_" + l in p else "pecho", .80, chato=.35, plano=A(1, .3, 0))
        m.largo(b, c, r * 1.02, "brazo_" + l, .35, cerca)
        lat = np.cross(d - c, A(0, 0, 1))
        lat = lat / max(np.linalg.norm(lat), 1e-6) * r * .75
        if cerca:                                                 # cúbito y radio; de lejos, uno
            m.largo(c + lat, d + lat, r * .66, "antebrazo_" + l, .25, cerca)
            m.largo(c - lat, d - lat * 1.2, r * .60, "antebrazo_" + l, .25, cerca)
        else:
            m.largo(c, d, r * .95, "antebrazo_" + l, .25, cerca)
        # la mano
        va = p["dedos_" + l] - d if "dedos_" + l in p else (d - c) / np.linalg.norm(d - c) * .42 * s
        fin = p["yemas_" + l] + (p["yemas_" + l] - p["dedos_" + l]) * 1.3 if "dedos_" + l in p else d + va * 1.7
        an = np.cross(va, A(1, 0, 0) if abs(va[1]) > abs(va[0]) else A(0, 0, 1))
        an /= max(np.linalg.norm(an), 1e-6)
        hs = ["mano_" + l, "dedos_" + l if "dedos_" + l in p else "mano_" + l, "yemas_" + l if "yemas_" + l in p else "mano_" + l]
        for q in ((-1.5, -.5, .5, 1.5) if cerca else (0,)):
            e = an * q * r * 1.05
            m.tubo([d + e * .5, d + va + e, fin + e * 1.1], r * (A(.55, .52, .30) if cerca else A(1.0, 1.5, .8)), 4 if cerca else 3, hs, .05)
        # la pierna
        a, b, c = p["muslo_" + l], p["pierna_" + l], p["pie_" + l]
        m.largo(a, b, r * 1.35, "muslo_" + l, .45, cerca)
        m.largo(b, c, r * 1.12, "pierna_" + l, .30, cerca)
        if cerca:
            e = A(lado * r * 1.5, 0, -r * .5)
            m.tubo([b + e, (b + c) / 2 + e * 1.1, c + e * .8], r * A(.55, .38, .55), 4, "pierna_" + l, .30)
        pu = p.get("punta_" + l, c + A(0, -c[1] * .8, .75 * s))
        fin = pu + (pu - c) * A(1, 0, 1) * .55
        m.tubo([c, A(c[0], max(c[1] * .35, .012), c[2] - .30 * s)], r * A(1.3, 1.0), 5 if cerca else 3, "pie_" + l, .10)
        for q in ((-1.2, 0, 1.2) if cerca else (0,)):
            m.tubo([c, pu + A(q * r, 0, 0), fin + A(q * r * 1.4, 0, 0)], r * (A(.75, .55, .35) if cerca else A(1.4, 1.5, .8)), 4 if cerca else 3, ["pie_" + l, "pie_" + l, "punta_" + l if "punta_" + l in p else "pie_" + l], .05)
    if calavera:
        h = calavera * s
        for n in cabezas:
            m.calavera(p[n] + A(0, .27 * h, .02 * h), h, hocico, n, cerca)
    # la cola, y si es de serpiente, con costillas
    cola = sorted((n for n in p if n.startswith("cola")), key=lambda n: int(n.removeprefix("cola").strip("_")))
    if cola:
        serpiente = "muslo_d" not in p
        P = np.array([p[n] for n in cola] + [p[cola[-1]] * 2 - p[cola[-2]]])
        k = len(P)
        d = np.linspace(0, 1, 2 * k - 1)
        fila = np.stack([np.interp(np.linspace(0, k - 1, 2 * k - 1), np.arange(k), P[:, e]) for e in range(3)], 1)
        m.tubo(fila, r * (1.7 - 1.35 * d) * np.where(np.arange(2 * k - 1) % 2 == 0, 1.35, .85), 5 if cerca else 3, [cola[min(i // 2, len(cola) - 1)] for i in range(2 * k - 1)], .62 - .45 * d)
    return m


def serpiente(p, calavera, hocico, cerca):
    """El wyrm: de la cintura para arriba, un hombre; para abajo, cola con costillas."""
    q = dict(p)
    for l, x in (("d", -1), ("i", 1)):                            # unas piernas de mentira, que después se sacan
        q |= {f"muslo_{l}": p["cadera"] + A(.06 * x, 0, 0), f"pierna_{l}": p["cadera"] + A(.06 * x, -.1, 0), f"pie_{l}": p["cadera"] + A(.06 * x, -.2, 0)}
    m = bipedo(q, calavera, hocico, cerca)
    fuera = [i for i in range(len(m.V)) if set(np.asarray(m.nombres)[m.J[i]]) & {f"{n}_{l}" for n in ("muslo", "pierna", "pie") for l in "di"}]
    r = Malla(p)
    for i in range(len(m.V)):
        if i not in fuera:
            r.anillos.append(m.anillos[i]); r.V.append(m.V[i]); r.N.append(m.N[i]); r.UV.append(m.UV[i]); r.T.append(m.T[i] - sum(len(v) for v in m.V[:i]) + r.n)
            r.J.append(np.array([r.nombres.index(m.nombres[j]) for j in m.J[i]])); r.n += len(m.V[i])
    cola = sorted((n for n in p if n.startswith("cola")), key=lambda n: int(n.removeprefix("cola_")))
    for i, n in enumerate(cola[:-3]):
        eje = p[cola[i + 1]] - p[n]
        for f in ((.15, .65) if cerca else (.3,)):
            c = p[n] + eje * f
            t = eje / np.linalg.norm(eje)
            frente = np.cross(A(1, 0, 0) if abs(t[0]) < .8 else A(0, 0, 1), t)
            frente /= np.linalg.norm(frente)
            costado = np.cross(t, frente)
            ancho = .085 * (1 - .06 * i)
            for lado in (-1, 1):
                g = np.linspace(.05, .72, 5 if cerca else 4) * np.pi
                r.tubo([c + lado * costado * ancho * np.sin(x) - frente * ancho * (np.cos(x) - .4) * .9 for x in g], .0060, 4 if cerca else 3, n, .85, chato=.6, plano=t)
    return r


def camello(p, cerca):
    m = Malla(p)
    r = .017
    lomo = [(p["cola"] + A(0, -.02, .02), "tronco"), (A(0, .735, -.25), "tronco"), (A(0, .80, -.02), "tronco"), (A(0, .745, .20), "tronco"), (p["cuello"] + A(0, .02, 0), "tronco"), (A(0, .60, .44), "cuello"), (A(0, .66, .56), "cuello"),
            (p["nuca"], "nuca"), (A(0, .95, .655), "nuca"), (p["cabeza"] + A(0, -.01, -.01), "nuca")]
    P = np.array([q for q, _ in lomo])
    k = 27 if cerca else 10
    t = np.linspace(0, len(P) - 1, k)
    m.tubo(np.stack([np.interp(t, np.arange(len(P)), P[:, e]) for e in range(3)], 1), r * (np.where(np.arange(k) % 2 == 0, 1.55, .95) if cerca else 1.2), 5 if cerca else 4, [lomo[min(int(q + .5), len(lomo) - 1)][1] for q in t],
           np.interp(t, [0, 4, 9], [.8, .85, .6]))
    if cerca:
        for z in np.linspace(-.22, .26, 9):                      # las puntas del lomo, bajo la joroba
            y = np.interp(z, P[:5, 2], P[:5, 1])
            m.tubo([A(0, y, z), A(0, y + .05 + .03 * np.exp(-(z / .12) ** 2), z - .02)], [.009, .005], 4, "tronco", .85)
    n = 9 if cerca else 6
    for i, z in enumerate(np.linspace(-.15, .27, n)):              # las costillas cuelgan del lomo
        f = i / (n - 1)
        y = np.interp(z, P[:5, 2], P[:5, 1])
        ancho, hondo = .135 * (1 - .35 * f ** 2), .27 * (1 - .15 * f)
        g = np.linspace(.04, .86 if f > .25 else .62, 8 if cerca else 5) * np.pi
        for lado in (-1, 1):
            m.tubo(np.stack([lado * ancho * np.sin(g), y - hondo * (1 - np.cos(g)) / 2 * 1.1, z - .05 * np.sin(g * .5)], 1), .0085 if cerca else .012, 5 if cerca else 3, "tronco", .95, chato=.6, plano=A(0, 0, 1))
    m.tubo([A(0, .50, .30), A(0, .475, .12)], [.016, .010], 5 if cerca else 3, "tronco", .9, chato=.6)
    for lado in (-1, 1):
        m.tubo([A(.02 * lado, .72, -.20), A(.095 * lado, .74, -.27), A(.085 * lado, .62, -.27), A(.03 * lado, .55, -.36)], r * A(1.2, 2.2, 1.7, 1.0), 5 if cerca else 4, "tronco", .65, chato=.45, plano=A(0, .6, 1))
        m.tubo([A(.05 * lado, .74, .17), A(.10 * lado, .66, .20), A(.098 * lado, .58, .215)], r * A(2.2, 1.7, 1.0), 5 if cerca else 4, "tronco", .65, chato=.35, plano=A(0, .2, 1))
    for l in "di":
        for c in "dt":
            a, b, d = (p[f"{q}_{c}{l}"] for q in ("pata", "cana", "pie"))
            m.largo(a, b, r * 1.1, f"pata_{c}{l}", .40, cerca)
            m.largo(b, d, r * .90, f"cana_{c}{l}", .25, cerca)
            m.tubo([d, A(d[0], .012, d[2] + .03), A(d[0], .008, d[2] + .07)], r * A(1.0, .9, .6), 5 if cerca else 3, f"pie_{c}{l}", .05)
    m.calavera(p["cabeza"] + A(0, .015, .035), .150, 1.45, "cabeza", cerca)
    return m


def escribir(ruta, p, mallas):
    nombres, b, vistas, acc = sorted(p), bytearray(), [], []

    def poner(a, tipo, comp, destino):
        a = np.ascontiguousarray(a, {5126: "<f4", 5121: "u1", 5123: "<u2"}[comp])
        b.extend(b"\0" * (-len(b) % 4))
        vistas.append({"buffer": 0, "byteOffset": len(b), "byteLength": a.nbytes} | ({"target": destino} if destino else {}))
        b.extend(a.tobytes())
        acc.append({"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo} | ({"min": a.min(0).tolist(), "max": a.max(0).tolist()} if tipo == "VEC3" else {}))
        return len(acc) - 1
    inv = np.tile(np.eye(4), (len(nombres), 1, 1))
    for i, n in enumerate(nombres):
        inv[i, 3, :3] = -np.round(p[n], 6)
    J = {"asset": {"version": "2.0", "generator": "7k-moderno arte/restos/esqueletos.py"}, "scene": 0, "materials": [{"name": "huesos"}], "meshes": [],
         "nodes": [{"name": n, "translation": np.round(p[n], 6).tolist()} for n in nombres]}
    J["nodes"].append({"name": "esqueleto", "children": list(range(len(nombres)))})
    J["skins"] = [{"joints": list(range(len(nombres))), "inverseBindMatrices": poner(inv.reshape(-1, 16), "MAT4", 5126, None)}]
    raices = [len(nombres)]
    for nombre, m in mallas.items():
        V, N, UV, H, T = np.concatenate(m.V), np.concatenate(m.N), np.concatenate(m.UV), np.concatenate(m.J), np.concatenate(m.T)
        h, w = np.zeros((len(V), 4)), np.zeros((len(V), 4))
        h[:, 0], w[:, 0] = H, 1
        J["meshes"].append({"name": nombre, "primitives": [{"material": 0, "indices": poner(T.reshape(-1), "SCALAR", 5123, 34963), "attributes": {
            "POSITION": poner(np.round(V, 5), "VEC3", 5126, 34962), "NORMAL": poner(np.round(N, 4), "VEC3", 5126, 34962), "TEXCOORD_0": poner(np.round(UV, 3), "VEC2", 5126, 34962),
            "JOINTS_0": poner(h, "VEC4", 5121, 34962), "WEIGHTS_0": poner(w, "VEC4", 5126, 34962)}}]})
        raices.append(len(J["nodes"]))
        J["nodes"].append({"name": nombre, "mesh": len(J["meshes"]) - 1, "skin": 0})
    J["scenes"] = [{"nodes": raices}]
    b.extend(b"\0" * (-len(b) % 4))
    J |= {"buffers": [{"byteLength": len(b)}], "bufferViews": vistas, "accessors": acc}
    j = json.dumps(J, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    ruta.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(b)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(b), b"BIN\0") + bytes(b))
    de = (ARTE / "personas/griega.glb.import").read_text()         # como se importa la gente: con importar_tropa.gd
    f = ruta.with_name(ruta.name + ".import")
    if not f.exists():
        import re
        md5 = hashlib.md5(f"res://arte/restos/{ruta.name}".encode()).hexdigest()
        de = de.replace("res://arte/personas/griega.glb", f"res://arte/restos/{ruta.name}")
        de = re.sub(r"griega\.glb-[0-9a-f]{32}", f"{ruta.name}-{md5}", de)
        f.write_text(re.sub(r'uid="[^"]*"\n', "", de).replace("meshes/ensure_tangents=true", "meshes/ensure_tangents=false"))


def main():
    (ARTE / "restos").mkdir(exist_ok=True)
    for n in sys.argv[1:] or RIGS:
        de, calavera, hocico = RIGS[n]
        p = articulaciones(ARTE / de)
        hacer = (lambda c: camello(p, c)) if n == "caravana" else (lambda c: serpiente(p, calavera, hocico, c)) if n == "wyrm" else (lambda c: bipedo(p, calavera, hocico, c))
        m = {"cerca": hacer(True), "lejos": hacer(False)}
        if de.startswith("unidades/"):                             # a la gente le entra: es la misma medida para todos
            cuerpo = carne(ARTE / de)
            for x in m.values():
                x.meter(cuerpo, .006)
        escribir(ARTE / f"restos/{n}.glb", p, m)
        print(n, *(f"{k}: {sum(len(t) for t in x.T)} triángulos" for k, x in m.items()))


if __name__ == "__main__":
    main()
