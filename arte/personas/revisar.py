"""Mide qué atraviesa a qué cuando se mueven: arte/personas/blender.sh arte/personas/revisar.py ETNIA [ASPECTO...] [--nivel=cerca] [--detalle] [--tope=6]

Lleva cada modelo del juego (ETNIA.glb, con sus cuatro huesos por punto) a cada cuadro de los movimientos que ese aspecto usa de verdad, igual que Tropa, y cuenta:
    asoma     lo de abajo (piel, calzas, sayo) que en la pose de modelado tapaba una prenda y ahora le queda adelante
    se mete   la mano, la manga o lo que lleva, adentro de una prenda suelta
En centímetros cuadrados de una persona de 1,74 m. Con la cámara más cerca un píxel son 0,6 cm2: menos de 5 no se ve. Lo que dice es para buscar; se decide mirando:
    ./sk godot revision_gente ... --aspectos=soldado --nivel=cerca --clip=MOVIMIENTO --tiempos=0,0.1,0.2
Necesita lo que deja armar.py en .sk/personas/ETNIA_prendas.json (qué triángulos son de cada prenda). 7k-moderno. GPL-3.0-or-later.
"""
import json
import pathlib
import struct
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI / "ropa")]

import numpy as np

import esqueleto as E
import movimientos as MV
import nativo as N

RAIZ = AQUI.parents[1]
NOMBRES = list(E.HUESOS)
CM2 = 174.0 ** 2
SUPLE = {"guardia": "quieto", "quieto_2": "quieto", "quieto_3": "quieto", "guardia_2": "guardia", "avanzar": "caminar", "atacar_2": "atacar_1", "ballesta": "atacar_2", "cubrirse": "guardia", "golpeado": "guardia"}


def leer_glb(ruta):
    """{malla: {superficie: dict(V, T, W)}}, en ejes de Blender."""
    b = ruta.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j, bin_ = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = {5126: "<f4", 5121: "u1", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        return np.frombuffer(bin_, t, a["count"] * k, v["byteOffset"]).reshape(a["count"], k)
    r = {}
    for m in j["meshes"]:
        r[m["name"]] = {}
        for p in m["primitives"]:
            v = acc(p["attributes"]["POSITION"]).astype(float)
            W = np.zeros((len(v), len(NOMBRES)))
            h, w = acc(p["attributes"]["JOINTS_0"]).astype(int), acc(p["attributes"]["WEIGHTS_0"]).astype(float)
            for k in range(4):
                np.add.at(W, (np.arange(len(v)), h[:, k]), w[:, k])
            r[m["name"]][j["materials"][p["material"]]["name"]] = dict(V=np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1), T=acc(p["indices"]).reshape(-1, 3).astype(int), W=W)
    return r


def clips_de(maneras):
    """Los que usa: ver Tropa.clips_de."""
    r = {}
    for n in MV.CLIPS:
        b = n.removesuffix("-loop")
        if "__" in b or b == "reposo" or b.startswith("sigue_") or b.endswith("_l"):      # las mismas poses que en los "atacar" (pelea.py)
            continue
        r[b] = n
        for m in maneras:
            v = next((x for x in (f"{b}__{m}", f"{b}__{m}-loop") if x in MV.CLIPS), None)
            if v:
                r[b] = v
                break
    if maneras and not any(m == "ballesta" or f"ballesta__{m}" in MV.CLIPS for m in maneras):
        r.pop("ballesta", None)
    return r


_hechos = {}


def _de_uno(nombre):
    return np.stack([[D[h] for h in NOMBRES] for D in MV.de_uno(nombre)])      # con la tela y el pelo como van en la partida


def preparar(nombres):
    """Las poses de esos movimientos, una sola vez y de a varios."""
    import multiprocessing
    falta = [n for n in nombres if n not in _hechos]
    if len(falta) > 1:
        with multiprocessing.get_context("fork").Pool(min(6, multiprocessing.cpu_count())) as hilos:
            _hechos.update(zip(falta, hilos.map(_de_uno, falta, chunksize=1)))


def cuadros(nombre, cada):
    Ds = _hechos[nombre] if nombre in _hechos else _hechos.setdefault(nombre, _de_uno(nombre))
    for i in range(0, len(Ds) - nombre.endswith("-loop"), cada):
        yield i / MV.FPS, Ds[i]


def posar(m, D):
    A = np.einsum("ij,jkl->ikl", m["W"], D[:, :3, :])
    return np.einsum("ikl,il->ik", A[:, :, :3], m["V"]) + A[:, :, 3]


BARI = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4]], float)
BARI /= BARI.sum(1, keepdims=True)


def puntos(V, T):
    """Cuatro por triángulo, con su normal y su superficie."""
    a = V[T]
    n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    s = np.linalg.norm(n, axis=1)
    return np.einsum("bk,tkc->tbc", BARI, a).reshape(-1, 3), np.repeat(n / np.maximum(s, 1e-12)[:, None], 4, 0), np.repeat(s / 8, 4)


def choca(arbol, P, Nn, lejos):
    """A cuánto choca cada punto mirando para allá; infinito, si no."""
    v = arbol.cielo(P, Nn, np.array([[0, 0, 1.0]]), lejos, .0004)
    return np.where(v > .9, np.inf, (np.clip(v, 0, .8) / .8) ** (1 / .6) * lejos)


def adentro(arbol, P, R):
    """De ocho rayos que salen del punto hacia los costados (R: cómo está girado el tronco), cuántos chocan."""
    n = np.zeros(len(P), int)
    for g in np.arange(8) * np.pi / 4 + .2:
        n += arbol.cielo(P, np.tile(R @ [np.cos(g), np.sin(g), 0], (len(P), 1)), np.array([[0, 0, 1.0]]), .45, .0) < .9
    return n


BRAZOS = [NOMBRES.index(f"{h}_{l}") for h in ("brazo", "antebrazo", "mano", "dedos", "yemas", "pulgar") for l in "di"]
SUELTO = ("mano", "dedos", "yemas", "pulgar", "antebrazo")
LLEVA = ("espada", "escudo", "ballesta", "vaina", "vaina_mango")


def rigida(m):
    """Si es de lo que lleva (arma, escudo, vaina): va con un hueso y no con el cuerpo."""
    return {NOMBRES[h] for h in np.unique(m["W"][np.unique(m["T"])].argmax(1))} <= set(LLEVA)


def a_la_vista(mallas, tapan, maneras, cuerpo, cada=3):
    """Por prenda, qué triángulos se llegan a ver de verdad en algún cuadro de los movimientos de ese aspecto. No cuenta el que sólo aparece atravesando a la
    prenda de encima (la tiene pegada atrás): ése se borra, y si la tela se le acerca al moverse no hay nada que asome.
    cuerpo: la malla de la persona entera, que también tapa. mallas: dicts V, T, N, W de adentro para afuera, o None lo que no se mira; tapan: cuáles tapan. Lo que está siempre a la vista ni se prueba."""
    ve = [None if m is None else np.zeros(len(m["T"]), bool) for m in mallas]
    # desde dónde se la puede ver: la cámara está siempre arriba, así que lo que sólo se ve desde el suelo no cuenta
    g = np.arange(8) * np.pi / 4
    lados = np.concatenate([[[0, 0, 1.0]], np.stack([np.cos(g) * .94, np.sin(g) * .94, 0 * g + .34], 1), np.stack([np.cos(g + .4) * .64, np.sin(g + .4) * .64, 0 * g + .77], 1)])
    flaco = dict(cuerpo, V=cuerpo["V"] - cuerpo["N"] * .005)
    for b, clip in clips_de(maneras).items():
        for _, D in cuadros(clip, 24 if b.startswith("quieto") else 12 if b.startswith("guardia") else cada):
            pos, cu = [None if m is None else posar(m, D) for m in mallas], None
            for i, m in enumerate(mallas):
                enc = [j for j in range(i + 1, len(mallas)) if mallas[j] is not None and tapan[j]]
                falta = np.nonzero(~ve[i])[0] if m is not None else []
                if not enc:
                    if m is not None:
                        ve[i][:] = True
                    continue
                if not len(falta):
                    continue
                n0 = np.cumsum([0] + [len(pos[j]) for j in enc])
                arbol = N.Arbol(np.concatenate([pos[j] for j in enc]), np.concatenate([mallas[j]["T"] + o for j, o in zip(enc, n0)]))
                cu = cu if cu is not None else N.Arbol(posar(flaco, D), flaco["T"])
                a = pos[i][m["T"][falta]]
                n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                c = a.mean(1)
                libre = np.zeros(len(c), bool)
                for d in lados:
                    q = np.nonzero(~libre & (n @ d > .12))[0]
                    if len(q):
                        o, u = c[q] + n[q] * .0006, np.tile(d, (len(q), 1))
                        libre[q] = (choca(arbol, o, u, .45) == np.inf) & (choca(cu, o, u, .45) == np.inf)
                k = np.nonzero(libre)[0]
                ve[i][falta[k[choca(arbol, c[k], -n[k], .028) == np.inf]]] = True
    # y los vecinos, para que el borde quede debajo de la de encima
    for i, m in enumerate(mallas):
        if m is not None and not ve[i].all():
            for _ in range(2):
                p = np.zeros(len(m["V"]), bool)
                p[m["T"][ve[i]]] = True
                ve[i] |= p[m["T"]].any(1)
    return ve


def revisar(etnia, solo, niveles, cada, tope, detalle):
    base = RAIZ / "frente3d/arte/personas"
    glb = leer_glb(base / f"{etnia}.glb")
    ficha = json.loads((base / f"{etnia}.json").read_text())["aspectos"]
    pz = json.loads((RAIZ / f".sk/personas/{etnia}_prendas.json").read_text())
    peores = []
    for a in solo or list(ficha):
        for nv in niveles:
            sup = glb[f"{a}_{nv}"]
            capas = []                                           # de adentro para afuera: (nombre, malla con sus triángulos)
            piel = next(k for k in sup if k.startswith("piel"))
            capas.append(("piel", dict(sup[piel]), True))
            i0 = 0
            for n, cuantos, tapa in pz[f"{a}_{nv}"]:
                capas.append((n, dict(sup[a], T=sup[a]["T"][i0:i0 + cuantos]), tapa))
                i0 += cuantos
            assert i0 == len(sup[a]["T"]), f"{a}_{nv}: ETNIA_prendas.json no es de este .glb"
            lo = [set(NOMBRES[h] for h in np.unique(m["W"][np.unique(m["T"])].argmax(1))) for _, m, _ in capas]
            suelto = [bool(s) and s <= set(LLEVA) for s in lo]          # lo que lleva en la mano o colgado
            Hs = [NOMBRES.index(h) for h in NOMBRES if h.rsplit("_", 1)[0] in SUELTO]
            # en la pose de modelado, qué tapa cada una
            arb = [N.Arbol(m["V"], m["T"]) for _, m, _ in capas]
            q0 = [puntos(m["V"], m["T"]) for _, m, _ in capas]
            brazo = [np.repeat(m["W"][m["T"]].mean(1)[:, Hs].sum(1) > .5, 4) for _, m, _ in capas]
            canto = []                                           # el dobladillo mira para adentro de la prenda: no cuenta
            for _, m, _ in capas:
                us, F = np.unique(np.round(m["V"][m["T"]].reshape(-1, 3), 6), axis=0, return_inverse=True)
                F = F.reshape(-1, 3)
                k, cu = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0, return_counts=True)
                b_ = np.zeros(len(us), bool)
                b_[k[cu == 1]] = True
                canto.append(np.repeat(b_[F].any(1), 4))
            tapada = {(i, j): ~canto[i] & (choca(arb[j], q0[i][0], q0[i][1], .16) < np.inf) for j in range(1, len(capas)) for i in range(j) if capas[j][2] and not suelto[j] and not suelto[i]}
            # las que envuelven (falda, capucha, cota): desde su eje se choca con ellas para todos lados. Sin las mangas
            cuerpo, eje, envuelve = [], [], []
            for _, m, _ in capas:
                w = m["W"][m["T"]].mean(1)
                cuerpo.append(m["T"][w[:, BRAZOS].sum(1) < .5])
                eje.append(NOMBRES.index("pecho" if w[:, [NOMBRES.index(h) for h in ("pecho", "cuello", "cabeza", "columna")]].sum() > w.sum() * .5 else "cadera"))
                envuelve.append(False)
                if len(cuerpo[-1]) > 8:
                    v = m["V"][np.unique(cuerpo[-1])]
                    lo_, hi_ = v[:, 2].min(), v[:, 2].max()
                    ce = np.array([[0, .005, lo_ + (hi_ - lo_) * k] for k in (.3, .5, .7)])
                    envuelve[-1] = bool((adentro(N.Arbol(m["V"], cuerpo[-1]), ce, np.eye(3)) >= 7).any())
            for b, clip in clips_de(ficha[a]["maneras"]).items():
                peor = {}
                for t, D in cuadros(clip, 8 if b.startswith("quieto") else 5 if b.startswith("guardia") else cada):
                    pos = [posar(m, D) for _, m, _ in capas]
                    arb = [N.Arbol(v, m["T"]) for v, (_, m, _) in zip(pos, capas)]
                    q = [puntos(v, m["T"]) for v, (_, m, _) in zip(pos, capas)]
                    for (i, j), tp in tapada.items():
                        k = tp & (q[i][2] > 1e-9)
                        if k.any():
                            P, Nn, S = (x[k] for x in q[i])
                            sale = (choca(arb[j], P, Nn, .08) == np.inf) & (choca(arb[j], P, -Nn, .028) < np.inf)
                            x = S[sale].sum() * CM2
                            if x > peor.get((i, j, "asoma"), (0,))[0]:
                                peor[(i, j, "asoma")] = (x, t, P[sale].mean(0))
                    for i in range(len(capas)):
                        if suelto[i] and np.ptp(pos[i][np.unique(capas[i][1]["T"])], 0).max() < .02:
                            continue                                    # lo que no usa está escondido, achicado
                        k = np.ones(len(q[i][0]), bool) if suelto[i] else brazo[i]
                        if not k.any():
                            continue
                        P, S = q[i][0][k], q[i][2][k]
                        for j in range(1, len(capas)):
                            if suelto[j] or not capas[j][2] or not envuelve[j]:
                                continue
                            m = adentro(N.Arbol(pos[j], cuerpo[j]), P, D[eje[j], :3, :3]) >= 7
                            x = S[m].sum() * CM2
                            if x > peor.get((i, j, "se mete"), (0,))[0]:
                                peor[(i, j, "se mete")] = (x, t, P[m].mean(0))
                for (i, j, que), (x, t, donde) in peor.items():
                    if x > 1:
                        peores.append((x, a, nv, clip, round(t, 3), que, capas[i][0], capas[j][0], donde.round(2).tolist()))
    peores.sort(key=lambda e: -e[0])
    por = {}
    for p in peores:
        por.setdefault((p[1], p[2]), []).append(p)
    for (a, nv), ps in por.items():
        print(f"REVISAR {etnia} {a} {nv}: {sum(p[0] > tope for p in ps)} cruces de más de {tope} cm2 en su peor cuadro; suma {sum(p[0] for p in ps):.0f}")
        for x, _, _, clip, t, que, i, j, d in ps[:60 if detalle else 14]:
            if x > tope:
                print(f"REVISAR   {x:6.1f} cm2  {clip:24s} {t:5.2f} s  {i} {que} {'por' if que == 'asoma' else 'en'} {j}, cerca de {d}")
    return peores


if __name__ == "__main__":
    arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    op = dict(x[2:].split("=") if "=" in x else (x[2:], "1") for x in arg if x.startswith("--"))
    lo = [x for x in arg if not x.startswith("--")]
    revisar(lo[0], lo[1:], op["nivel"].split(",") if "nivel" in op else ("cerca", "juego", "lejos"), int(op.get("cada", 2)), float(op.get("tope", 6)), "detalle" in op)
