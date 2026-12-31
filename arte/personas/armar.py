"""Arma una etnia: cuerpo, ropa y pelo de cada aspecto, en tres niveles, con sus texturas. arte/personas/construir.sh ETNIA [ASPECTO...]

Lee rasgos/ETNIA.py (las personas: cara, cuerpo, piel, pelo) y ropa/ETNIA.py (qué lleva cada aspecto). Escribe en frente3d/arte/personas/:
    ETNIA.glb                              mallas ASPECTO_cerca, ASPECTO_juego y ASPECTO_lejos, con hasta tres superficies: pielN (N: de quién es el cuerpo), ASPECTO (la ropa) y pelo
    ETNIA_pelo_{color,normal}.webp         las hebras de cada persona, de 512 (pelo_juego.py), una debajo de la otra
    ETNIA_piel_{color,normal,orm}.webp     la de cada persona, de 1024, una debajo de la otra. La comparten todos los aspectos
    ETNIA_ASPECTO_{color,normal,orm}.webp  la ropa de cada aspecto, 1024. orm: R oclusión, G rugosidad, B metal (de ,55 a 1) o tela que cambia de tinte (de 0 a ,5), A color del reino
    ETNIA.json                             qué persona, maneras, tez y pelo lleva cada aspecto; lo lee tropa.gd
Cada aspecto lo llevan las tres personas de la etnia, sin una orden de dibujo más: el cuerpo es el de su `persona`, y cada punto de la cabeza sabe además dónde está en las otras dos
(glb.py, "otros"); el pelo y los adornos de cada una van como lo que llevan sólo algunos (clase 9, 10 y 11). Quién es cada unidad lo dice su tono: personas.gdshaderinc, cara_de.
Las texturas salen en PNG en .sk/personas y las pasa a WebP a_webp.py. 7k-moderno. GPL-3.0-or-later.
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np
from mathutils import Vector

import base
import ceder
import cuerpo as C
import esqueleto as E
import glb
import malla as M
import pelo_juego as J
import piel as P
import prendas as R
import revisar as V_

arg = sys.argv[sys.argv.index("--") + 1:]
LEE, SOLO = arg[0], [a for a in arg[1:] if not a.startswith("--")]
ETNIA = next((a.split("=")[1] for a in arg if a.startswith("--como=")), LEE)      # --como=griega: escribe con otro nombre, para mirar dos versiones una al lado de la otra. No comitear
RAPIDO, MACIZO = "--rapido" in arg, "--macizo" in arg
DEST, TRABAJO = base.RAIZ / "frente3d/arte/personas", base.RAIZ / ".sk/personas"
TAM, MARGEN, SS = 1024, 4, 1 if RAPIDO else 2
NIVELES = ("cerca", "juego", "lejos")
# triángulos de la piel: cabeza, cada mano, y lo demás que se vea
DE_PIEL = {"cerca": (2400, 520, 700), "juego": (560, 90, 240), "lejos": (150, 22, 50)}
LIMITE = {"cerca": 12000, "juego": 3200, "lejos": 900}            # los que se ven de cada uno (probar_gente.gd)
BORDE = .016                                                      # metros: el pelo que pasa así de cerca de la boca de una capucha se mete por debajo
DE_OTRO = 9                                                       # clase de lo que es sólo de la persona 0; 10 y 11, de las otras
# lo mismo para el que muestra el torso y las piernas (piel="descubierta" en ASPECTOS): lo que se le suma a la piel sale de la ropa, que es poca
DESCUBIERTA = {"cerca": (2300, 460, 2350), "juego": (500, 72, 660), "lejos": (130, 18, 200)}
PIEZAS = {}                                                       # de cada malla, cuántos triángulos son de cada prenda: lo lee revisar.py
_t0 = time.time()


def decir(*a):
    print("PERSONAS", ETNIA, f"{time.time() - _t0:6.1f} s |", *a, flush=True)


# ---------------------------------------------------------------- qué queda tapado
def tapados(m, bvh, lejos=.14):
    """Por triángulo, si no se lo puede ver: desde sus tres puntas, para todos lados se choca con lo que lleva encima."""
    V, N = m["V"], m["N"]
    ref = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]])
    t = M.unidad(np.cross(ref, N))
    b = np.cross(N, t)
    ve = np.zeros(len(V), bool)
    for i in range(len(V)):
        o = Vector(V[i] - N[i] * .0015)
        for x, y in ((0, 0), (.8, 0), (-.8, 0), (0, .8), (0, -.8), (.6, .6), (-.6, .6), (.6, -.6), (-.6, -.6)):
            if bvh.ray_cast(o, Vector(M.unidad(N[i] + t[i] * x + b[i] * y)), lejos)[0] is None:
                ve[i] = True
                break
    return ~ve[m["T"]].any(1)


# ---------------------------------------------------------------- lugar en la textura
def repartir(cajas):
    """{nombre: (ancho, alto) en unidades del mundo por su densidad} -> {nombre: (x, y, ancho, alto)} en texeles, con la densidad más alta que entra."""
    def probar(d):
        r, cielo = {}, np.zeros(TAM, int)
        for n, (w, h) in sorted(cajas.items(), key=lambda e: (-e[1][1], e[0])):
            an, al = max(8, int(w * d)) + 2 * MARGEN, max(8, int(h * d)) + 2 * MARGEN
            if an > TAM:
                return None
            y = min((int(cielo[x:x + an].max()), x) for x in range(0, TAM - an + 1, 4))
            if y[0] + al > TAM:
                return None
            r[n] = (y[1] + MARGEN, y[0] + MARGEN, an - 2 * MARGEN, al - 2 * MARGEN)
            cielo[y[1]:y[1] + an] = y[0] + al
        return r
    a, b = 50, 6000
    while b - a > 4:
        c = (a + b) // 2
        a, b = (c, b) if probar(c) else (a, c)
    return probar(a), a


def escala_uv(m):
    """Cuánto mide en el mundo una unidad de sus UV."""
    a, u = m["V"][m["T"]], m["UV"]
    k = lambda p: np.linalg.norm(np.cross(np.pad(p[:, 1] - p[:, 0], ((0, 0), (0, 3 - p.shape[2]))), np.pad(p[:, 2] - p[:, 0], ((0, 0), (0, 3 - p.shape[2])))), axis=1).sum()
    return np.sqrt(k(a) / max(k(u), 1e-12))


# ---------------------------------------------------------------- pintar una prenda
def hornear_prenda(q, m, chica, rect, ao):
    x, y, an, al = [v * SS for v in rect]
    lo, hi = m["caja"]
    pasar = lambda uv: (uv - lo) / (hi - lo)
    mg = MARGEN * SS
    W, Hh = an + 2 * mg, al + 2 * mg
    a_ca = lambda uv: (pasar(uv) * [an, al] + mg) / [W, Hh]
    T = m["T"]
    extra = [m[k][T].reshape(len(T), 3, -1) if k in m else np.zeros((len(T), 3, n)) for k, n in (("hilo", 2), ("largo", 1))]
    zonas = m.get("zonas", {})
    extra += [np.asarray(v, float)[T][..., None] for v in zonas.values()]
    A, hay = M.raster(a_ca(m["UV"]), np.concatenate([m["V"][T], m["N"][T], m["UV"], ao[T][..., None]] + extra, -1), W, Hh)
    A = M.rellenar(A, hay, 3 * mg)
    P_, N = A[..., :3], M.unidad(A[..., 3:6])
    texel = np.sqrt((np.linalg.norm(np.gradient(P_, axis=1), axis=-1) * np.linalg.norm(np.gradient(P_, axis=0), axis=-1))[hay].mean()) if hay.any() else 1e-3
    curva = lambda r, k: np.clip(((P_ - M.difuminar(P_, max(1, int(r / texel)))) * N).sum(-1) / k, -1, 1)
    L = R.Lienzo(P=P_, N=N, uv=A[..., 6:8], ao=A[..., 8], cv=np.clip(.6 * curva(.006, .0010) + .6 * curva(.016, .0040), -1, 1), hilo=A[..., 9:11], largo=A[..., 11], texel=texel,
                 **{n: A[..., 12 + i] for i, n in enumerate(zonas)})
    if callable(q.pinta):
        q.pinta(L)
        nt0 = None
    else:
        im = {k: (P.imagen(v) if not isinstance(v, np.ndarray) else v) for k, v in q.pinta.items()}
        lee = lambda k, d: M.muestra(im[k], L.uv)[..., :3] if k in im else d
        L.color = lee("color", None)
        for k in ("rug", "metal", "reino", "tinte"):
            if k in im:
                setattr(L, k, lee(k, None)[..., 0])
        nt0 = lee("normal", None)
    t, s = M.tangentes(chica["V"], chica["T"], chica["UV"], chica["N"])
    B, hb = M.raster(a_ca(chica["UV"]), np.concatenate([chica["N"][chica["T"]], t, s[..., None]], -1), W, Hh)
    B = M.rellenar(B, hb, 3 * mg)
    nt = M.a_tangente(N, B[..., :3], B[..., 3:6], B[..., 6])
    nt[np.linalg.norm(B[..., :3], axis=-1) < .1] = [0, 0, 1]
    if nt0 is not None:
        d = nt0 * 2 - 1
        nt = M.unidad(np.stack([nt[..., 0] + d[..., 0], nt[..., 1] + d[..., 1], nt[..., 2]], -1))
    gx = np.gradient(L.h, axis=1) / np.maximum(np.linalg.norm(np.gradient(P_, axis=1), axis=-1), texel * .3)
    gy = np.gradient(L.h, axis=0) / np.maximum(np.linalg.norm(np.gradient(P_, axis=0), axis=-1), texel * .3)
    nt = M.unidad(np.stack([nt[..., 0] - gx, nt[..., 1] - gy, nt[..., 2]], -1))
    ocl = .28 + .72 * np.clip(L.ao * 1.08, 0, 1) * np.clip(1 + .45 * np.minimum(L.cv, 0), .3, 1)      # nunca negro: al andar los pliegues se abren, y el fondo se ve
    met = np.where(L.metal > .25, .55 + .45 * L.metal, .5 * np.clip(L.tinte, 0, 1))
    return (slice(y - mg, y + al + mg), slice(x - mg, x + an + mg)), P.lineal(L.color), nt, np.stack([ocl, np.clip(L.rug, .05, 1), met, np.clip(L.reino, 0, 1)], -1), hay


# ---------------------------------------------------------------- la piel en tres niveles
def niveles_de_piel(c, ve, cuanta=DE_PIEL):
    m = dict(c.malla)
    m = M.quedan({k: m[k] for k in ("V", "T", "UV", "N", "W")}, ve) | {"isla": m["isla"][ve], "region": m["region"][ve]}
    grupos = {"cabeza": ["cabeza", "cuenca_d", "cuenca_i"], "mano_d": ["mano_d"], "mano_i": ["mano_i"], "resto": ["cuerpo", "pie_d", "pie_i"]}
    r = {}
    ant = {g: _parte(m, np.isin(m["isla"], [list(C.ISLAS).index(n) for n in ns])) for g, ns in grupos.items()}
    for nv in NIVELES:
        cab, mano, resto = cuanta[nv]
        sale = []
        for g, p in ant.items():
            if not len(p["T"]):
                continue
            if g == "cabeza" and nv == "lejos":
                p = _ojos_pintados(c, p)
            imp = _importa(c, p) if g == "cabeza" else None
            p = _reducir(p, {"cabeza": cab, "mano_d": mano, "mano_i": mano, "resto": resto}[g], imp)
            ant[g] = p
            sale.append(p)
        r[nv] = _unir(sale)
    return r


def _ojos_pintados(c, p):
    """De lejos, el ojo no es una bola en una cuenca: en ocho triángulos asoma y mancha la cara. Se cierra el hueco con la piel, que en la foto de MakeHuman lo trae dibujado."""
    k = ~np.isin(p["isla"], [list(C.ISLAS).index(n) for n in ("cuenca_d", "cuenca_i")])
    p = _parte(p, k)
    T, UV = p["T"], p["UV"]
    lados = {(int(t[i]), int(t[(i + 1) % 3])): (UV[f, i], UV[f, (i + 1) % 3]) for f, t in enumerate(T) for i in range(3)}
    sigue = {b: a for a, b in lados if (b, a) not in lados}
    V, W, N, nt, nu = list(p["V"]), list(p["W"]), list(p["N"]), [], []
    for x in (-1, 1):
        ojo = c.ojos["V"][c.ojos["V"][:, 0] * x > 0].mean(0)
        cerca = [a for a in sigue if np.linalg.norm(p["V"][a] - ojo) < .024]
        if not cerca:
            continue
        vuelta = [min(cerca)]
        while sigue[vuelta[-1]] != vuelta[0] and len(vuelta) < 200:
            vuelta.append(sigue[vuelta[-1]])
        uvs = [lados[(sigue[a], a)][1] for a in vuelta]
        V.append(np.mean([p["V"][a] for a in vuelta], 0) + [0, -.0015, 0]), W.append(p["W"][vuelta[0]]), N.append(M.unidad(np.mean([p["N"][a] for a in vuelta], 0)))
        for i, a in enumerate(vuelta):
            j = (i + 1) % len(vuelta)
            nt.append((a, vuelta[j], len(V) - 1))
            nu.append((uvs[i], uvs[j], np.mean(uvs, 0)))
    if not nt:
        return p
    return p | {"V": np.array(V), "W": np.array(W), "N": np.array(N), "T": np.concatenate([T, nt]), "UV": np.concatenate([UV, nu]),
                "isla": np.concatenate([p["isla"], np.full(len(nt), list(C.ISLAS).index("cabeza"))])}


def _parte(m, k):
    r = M.quedan({q: m[q] for q in ("V", "T", "UV", "N", "W")}, k)
    return r | {"isla": m["isla"][k]}


def _reducir(p, n, imp=None):
    # la isla de cada triángulo se recupera por dónde caen sus UV: reducir no las mueve
    r = M.reducir({k: p[k] for k in ("V", "T", "UV", "N", "W")}, n, imp)
    return r | {"isla": C.isla_de(r["UV"], r["V"][r["T"]])}


def _unir(ps):
    return M.juntar(ps) | {"isla": np.concatenate([p["isla"] for p in ps])}


def _importa(c, p):
    """La cara se cuida más que la nuca: ojos, nariz y boca."""
    V = p["V"]
    ojo = c.ojos["V"].mean(0)
    cara = R.M_suave(.02, -.02, V[:, 1] - (ojo[1] + .035)) * R.M_suave(.845, .875, V[:, 2])
    k = 1 + 5 * cara
    for dx, dz, r, w in ((.019, 0, .012, 14), (-.019, 0, .012, 14), (0, -.022, .014, 10), (0, -.045, .015, 9)):
        k += w * cara * np.exp(-(((V[:, 0] - dx) / r) ** 2 + ((V[:, 2] - ojo[2] - dz) / r) ** 2))
    return k


# ---------------------------------------------------------------- las tres caras
def otras_cabezas(c, cuerpos, caras):
    """De las otras dos personas, en orden: cuánto se corre cada punto del cuerpo de c para tener su cabeza (los hombros quedan), con su normal, y los ojos. Los cuerpos de MakeHuman
    tienen los mismos puntos y los mismos triángulos."""
    n = next(k for k, v in cuerpos.items() if v is c)
    V, T = c.malla["V"], c.malla["T"]
    k = (R.M_suave(.812, .848, V[:, 2]) * R.M_suave(.095, .065, np.abs(V[:, 0])))[:, None]
    r = []
    for i in range(1, 3):
        o = cuerpos[caras[(caras.index(n) + i) % len(caras)]]
        if len(o.malla["T"]) != len(T) or (o.malla["T"] != T).any():
            raise SystemExit(f"{ETNIA}: {o.q['nombre']} y {c.q['nombre']} no tienen los mismos triángulos")
        d = (o.malla["V"] - V) * k
        r.append(dict(o=o, d=d, N=M.normales(V + d, T), blando=R.promediar(d, T, 24), ojos=o.ojos["V"] - c.ojos["V"], ojosN=o.ojos["N"]))
    return r


def _pegado(c, V, que, cerca=None):
    """Lo que vale en el punto de la piel más cercano, para cada uno de V."""
    import nativo as N
    if not hasattr(c, "_cabeza_y_cuello"):
        t = c.malla["T"]
        t = t[c.malla["V"][t][:, :, 2].min(1) > .80]
        c._cabeza_y_cuello = t, N.Arbol(c.malla["V"], t)
    t, arbol = c._cabeza_y_cuello
    cual, w = arbol.cercanos(np.asarray(V, float))
    return np.einsum("ij,ijk->ik", w, que[t[cual]])


def con_otras(c, m, otras, tapa=None, piel=True):
    """Le suma a una malla dónde queda en las otras dos caras. tapa: por cara, lo que lleva encima (para su oclusión). piel=False: ropa, que sigue a la cabeza sin copiarle los rasgos."""
    V, r = m["V"], []
    arriba = (V[:, 2] > .79) & (np.abs(V[:, 0]) < .22)
    for i, o in enumerate(otras):
        d, n, ao = np.zeros((len(V), 3)), m["N"].copy(), np.ones(len(V))
        if arriba.any():
            d[arriba] = _pegado(c, V[arriba], o["d"] if piel else o["blando"])
            if piel:
                n[arriba] = M.unidad(_pegado(c, V[arriba], o["N"]))
        if piel:
            ao = P.oclusion(V + d, n, tapa[i], 24, .16) if tapa and tapa[i] else ao
        r += [d, n, ao[:, None]]
    return dict(m, otros=np.concatenate(r, 1))


# ---------------------------------------------------------------- todo
def main():
    ropa = base.modulo(f"ropa/{next((a.split('=')[1] for a in arg if a.startswith('--ropa=')), LEE)}.py")
    fichas = base.leer(LEE)
    aspectos = {a: v for a, v in ropa.ASPECTOS.items() if not SOLO or a in SOLO}
    cuerpos, vestidos, pelos = {}, {}, {}
    caras = list(range(3)) if len(fichas) >= 3 and all("tez" in q for q in fichas[:3]) else sorted({v.get("persona", 0) for v in aspectos.values()})[:1]
    for n in caras:
        cuerpos[n] = C.hacer(fichas[n], {a: v["cabellera"][n] for a, v in ropa.ASPECTOS.items() if n in v.get("cabellera", {})})        # las de todos los aspectos, aunque se arme uno: el lugar en la textura es el mismo
        decir(f"persona {n}, {fichas[n]['nombre']}: {cuerpos[n].alto:.2f} m; lo que más se corrió, {max(cuerpos[n].desvio.items(), key=lambda e: e[1])}")
    propias, quienes = {}, {}                                    # los aspectos con caras que no lleva nadie más: rostros="REYES", la lista de rasgos/ETNIA.py. Su piel va aparte, en ETNIA_piel11_*, _piel21_*...
    for i, a in enumerate([a for a, v in ropa.ASPECTOS.items() if "rostros" in v]):
        if a in aspectos and len(caras) > 1:
            quienes[a] = getattr(base.modulo(f"rasgos/{LEE}.py"), ropa.ASPECTOS[a]["rostros"])
            propias[a] = {n: C.hacer(quienes[a][n]) for n in caras}
            propias[a]["piel"] = f"piel{10 * (i + 1) + aspectos[a].get('persona', 0)}"
            decir(f"{a}: caras propias, {', '.join(q['nombre'] for q in quienes[a])}, en {propias[a]['piel']}")
    for a, v in aspectos.items():
        n = v.get("persona", 0)
        cuerpos_, pelos_ = propias.get(a, cuerpos), {} if a in propias else pelos
        c = cuerpos_[n]
        R.limpiar_escena()
        lista = []
        for q in list(_aplanar(v["prendas"](c))) + ([_adorno(*x, len(cuerpos_[p].adornos), DE_OTRO + p if len(caras) > 1 else 0) for p in caras for x in cuerpos_[p].adornos] if v.get("adornos", True) else []):
            m = q.malla if isinstance(q.malla, dict) else C.de_objeto(q.malla)
            if q.metros:
                m["V"], m["W"] = c.de_metros(m["V"])
                m["N"] = M.normales(m["V"], m["T"])
            if isinstance(q.pesos, str):
                m["W"] = np.zeros((len(m["V"]), len(E.HUESOS)))
                m["W"][:, list(E.HUESOS).index(q.pesos)] = 1
            elif callable(q.pesos):
                m["W"] = q.pesos(m)
            elif "W" not in m:
                m["W"] = R.pesos_del_cuerpo(c, m["V"], 2, m["T"])
            q.malla = m
            lista.append(q)
        decir(f"{a}: {len(lista)} prendas, {[(q.nombre, len(q.malla['T'])) for q in lista]}")
        R.acompasar(lista, V_.rigida)
        ceder.ceder(lista, c.malla, v.get("maneras", ()), RAPIDO, lambda t: decir(f"{a}: {t}"))
        # lo tapado: cada cosa, por las que van después
        for q in lista:
            q.tapa = q.tapa and not q.clase
        for i, q in enumerate(lista):
            enc = [w.malla for w in lista[i + 1:] if w.tapa]
            if enc and not isinstance(q.pesos, str):
                q.malla = _sin(q.malla, tapados(q.malla, P.arbol(enc)))
        # y lo que en ningún movimiento se ve más que atravesando a la de encima
        cuales = [q.malla if not isinstance(q.pesos, str) and q.tapa and not V_.rigida(q.malla) else None for q in lista]
        antes = sum(len(m["T"]) for m in cuales if m)
        for q, k in zip(lista, V_.a_la_vista(cuales, [q.tapa for q in lista], v.get("maneras", ()), c.malla, 6 if RAPIDO else 3)):
            if k is not None and not k.all():
                q.malla = _sin(q.malla, ~k)
        decir(f"{a}: de {antes} triángulos de tela, {antes - sum(len(q.malla['T']) for q, m in zip(lista, cuales) if m)} no se ven en ningún movimiento")
        enc = [w.malla for w in lista if w.tapa]
        ve = ~np.isin(c.malla["region"], [C.REGIONES.index(r) for r in {"cadera"}.union(*(q.borra for q in lista))])
        if enc:
            justa = ve & ~tapados({k: c.malla[k] for k in ("V", "T", "N")}, P.arbol(enc))
            siempre = np.isin(c.malla["region"], [C.REGIONES.index(r) for r in v.get("muestra", ("torso", "muslo") if v.get("piel") == "descubierta" else ())])       # con ropa corta, la piel que al moverse queda a la vista
            ve &= siempre | justa
        else:
            justa = ve
        if "piel_hasta" in v:                                    # con un casco cerrado: la nuca y el cráneo no van, que de lejos, con pocos triángulos, asoman por la chapa
            import medidas
            q = c.malla["V"][c.malla["T"]] * medidas.METRO
            fuera = np.isin(c.malla["region"], [C.REGIONES.index(r) for r in ("cabeza", "cuello")]) & (q[..., 2] > v["piel_hasta"][0] + v["piel_hasta"][1] * q[..., 1]).all(1)
            ve, justa = ve & ~fuera, justa & ~fuera
        pel, otras = {}, otras_cabezas(c, cuerpos_, caras) if len(caras) > 1 else []
        for p in caras if v.get("pelo", True) else ():
            if p not in pelos_:
                pelos_[p] = J.preparar(cuerpos_[p], MACIZO)
            if a in propias:                                         # las hebras y el color del pelo siguen siendo los de la etnia: mismos tipos, en el mismo orden
                tipos = lambda x: [t.split("_")[1] for t in dict.fromkeys(t for t, _, _ in x.pelos)]
                q = quienes[a][p].get("hebras_de", p)                # o las de otra de las tres: al que tiene 50 no le van las canas del mayor
                if tipos(cuerpos_[p]) != tipos(cuerpos[q]):
                    raise SystemExit(f"{ETNIA}, {a}: {quienes[a][p]['nombre']} lleva hebras {tipos(cuerpos_[p])} y {fichas[q]['nombre']}, {tipos(cuerpos[q])}")
                if q not in pelos:
                    pelos[q] = J.preparar(cuerpos[q], MACIZO)
            cu, ju = cuerpos_[p].suyos.get(a, cuerpos_[p].suyos[None])
            pel[p] = [_debajo_del_gorro(h, v.get("pelo_hasta"), lista, cuerpos_[p], c, next((o for o in otras if o["o"] is cuerpos_[p]), None)) for h in (J.macizo if MACIZO else J.laminas)(cuerpos_[p], pelos_[p][0][cu], pelos_[p][2][ju])]
        vestidos[a] = dict(c=c, n=n, piel=propias[a]["piel"] if a in propias else f"piel{n}", hebras={p: quienes[a][p].get("hebras_de", p) for p in caras} if a in propias else {}, prendas=lista, ve=ve, justa=justa, pelo=pel, cuanta=DESCUBIERTA if v.get("piel") == "descubierta" else DE_PIEL, otras=otras)
        decir(f"{a}: queda la piel de " + ", ".join(f"{r} {int(k)} de {int(t)}" for r, k, t in zip(C.REGIONES, np.bincount(c.malla["region"][ve], minlength=10), np.bincount(c.malla["region"], minlength=10)) if k))
    TRABAJO.mkdir(parents=True, exist_ok=True)
    if not SOLO:                                                 # lo de una vez anterior: a_webp.py pasa todo lo que encuentra
        for f in TRABAJO.glob(f"{ETNIA}_*.png"):
            f.unlink()
    ve, cuanta = np.any([w["ve"] for w in vestidos.values()], 0), max((w["cuanta"] for w in vestidos.values()), key=lambda q: q["cerca"][2])
    pieles, tiras = {}, {}
    for n in caras:
        c = cuerpos[n]
        p = pieles[f"piel{n}"] = P.Piel(c, ve)
        tx = p.hornear(niveles_de_piel(c, ve, cuanta)["cerca"], encima=[h.malla for w in vestidos.values() for h in w["pelo"].get(n, ())][:4], color_pelo=fichas[n].get("color_pelo", (.10, .07, .05)))
        for k, im in tx.items():
            tiras.setdefault(f"piel_{k}", []).append(im)
        for k, im in ((pelos[n][1] or {}) if n in pelos and any(w["pelo"] for w in vestidos.values()) else {}).items():      # si todos la llevan tapada, no va
            tiras.setdefault(f"pelo_{k}", {})[n] = im
        decir(f"piel {n}")
    for a, suyos in propias.items():
        w = vestidos[a]
        for n in caras:
            p = P.Piel(suyos[n], w["ve"])
            if n == w["n"]:
                pieles[w["piel"]] = p
            for k, im in p.hornear(niveles_de_piel(suyos[n], w["ve"], w["cuanta"])["cerca"], encima=[h.malla for h in w["pelo"].get(n, ())], color_pelo=quienes[a][n].get("color_pelo", (.10, .07, .05))).items():
                tiras.setdefault(f"{w['piel']}_{k}", []).append(im)
        decir(f"piel de {a}")
    for k, d in tiras.items():                                   # el rapado no trae hebras, pero su renglón va igual, vacío: las UV cuentan todas las caras (la peluca egipcia salía canosa)
        if isinstance(d, dict):
            tiras[k] = [d[n] if n in d else np.zeros_like(next(iter(d.values()))) for n in caras]
    for k, ims in tiras.items():                                 # la 0 arriba de todo; las imágenes tienen la fila 0 abajo
        P.guardar(TRABAJO / f"{ETNIA}_{k}.png", np.concatenate(ims[::-1]))
    mallas = {}
    for a, w in vestidos.items():
        mallas |= armar(a, w, pieles[w["piel"]], caras)
    DEST.mkdir(parents=True, exist_ok=True)
    for f in DEST.glob(f"{ETNIA}_p[ie][el][lo][0-9]_*.webp*"):      # las de cuando cada persona tenía su archivo
        f.unlink()
    glb.escribir(DEST / f"{ETNIA}.glb", mallas)
    (TRABAJO / f"{ETNIA}_prendas.json").write_text(json.dumps(PIEZAS))
    ficha(ropa, fichas, vestidos, caras)
    decir("listo", (DEST / f"{ETNIA}.glb").stat().st_size // 1024, "KB")


def _debajo_del_gorro(h, hasta, lista=(), c=None, vestido=None, otra=None):
    """Sin el pelo que queda adentro de un gorro. hasta=(z, pendiente), en metros: lo que está más arriba que z + pendiente * y.
    hasta="cofia", el nombre de una prenda: por su boca. Se va el que tapa, y el mechón que la cruza, o que pasa a menos de BORDE del ruedo, se mete por debajo en vez de asomar por la tela.
    c: la cabeza de ese pelo. vestido y otra: si no es la que llevaba puesta la prenda, dónde le queda (con_otras la corre después)."""
    if isinstance(hasta, str):
        from mathutils.bvhtree import BVHTree
        import medidas
        g = next(q.malla for q in lista if q.nombre == hasta)
        G = np.asarray(g["V"], float)
        G = G + _pegado(vestido, G, otra["blando"]) * ((G[:, 2] > .79) & (np.abs(G[:, 0]) < .22))[:, None] if otra else G
        arbol = BVHTree.FromPolygons((G * medidas.METRO).tolist(), np.asarray(g["T"]).tolist())
        eje = c.ojos["V"].mean(0) * medidas.METRO * [0, 1, 1] + [0, .085, .030]
        for k in ("malla", "juego"):
            m = getattr(h, k)
            if m:
                V, tapa = m["V"] * medidas.METRO, np.zeros(len(m["V"]), bool)
                for i, x in enumerate(V):
                    lejos = np.linalg.norm(x - eje)
                    d = (x - eje) / lejos
                    toca = arbol.ray_cast(Vector(eje), Vector(d), .30)[3]                # la cara de adentro de la tela, vista desde el medio de la cabeza
                    tapa[i] = toca is not None
                    if toca is None and d[1] < .35:                                      # por la boca, pero al lado del ruedo: apuntando un poco más allá, para arriba y para afuera
                        a = d * [1, 0, 1]
                        a = a / max(np.linalg.norm(a), 1e-6)
                        for corre in (BORDE / 2, BORDE):
                            q = d * lejos + (a + [0, .6, 0]) * corre
                            toca = arbol.ray_cast(Vector(eje), Vector(q / np.linalg.norm(q)), .30)[3]
                            if toca is not None:
                                break
                    if toca is not None:
                        V[i] = eje + d * min(lejos, toca - .005)
                setattr(h, k, M.quedan(dict(m, V=V / medidas.METRO), ~tapa[m["T"]].all(1)))
        return h
    if hasta:
        import medidas
        for k in ("malla", "juego"):
            m = getattr(h, k)
            if m:
                q = m["V"][m["T"]] * medidas.METRO
                setattr(h, k, M.quedan({x: m[x] for x in ("V", "T", "UV", "N", "W")}, ~(q[..., 2] > hasta[0] + hasta[1] * q[..., 1]).all(1)))
    return h


def _adorno(nombre, m, p, entre, clase=0):
    """Lo que la ficha le puso en la cabeza (aros, vinchas, plumas): de un color, con la ropa."""
    def pinta(L):
        L.color = np.broadcast_to(P.srgb(p["color"]), L.P.shape).copy() * (.86 + .28 * L.ruido(90, 7))[..., None]
        L.rug = np.full_like(L.h, p["rug"])
        L.metal = np.full_like(L.h, float(p["metal"] > .5))
    v = m["V"]
    k = max(np.ptp(v[:, 0]), np.ptp(v[:, 2]), 1e-3)
    uv = np.stack([v[:, 0] - v[:, 0].min(), v[:, 2] - v[:, 2].min()], 1) / k * .45 + np.where(m["N"][:, 1:2] > 0, .5, .0) * [1, 0]
    n = len(m["T"])
    return R.Prenda(f"adorno{clase or ''}_" + nombre, dict(m, UV=uv[m["T"]]), pinta, tris=(min(n, 900 // entre), min(n, 220 // entre), min(n, 50 // entre) if entre < 5 else 0), dens=.8, tapa=False, clase=clase)


def _aplanar(x):
    for q in x if isinstance(x, (list, tuple)) else [x]:
        if isinstance(q, (list, tuple)):
            yield from _aplanar(q)
        elif q is not None:
            yield q


def _sin(m, fuera):
    r = M.quedan({k: v for k, v in m.items() if k in ("V", "T", "UV", "N", "W")}, ~fuera)
    us = np.unique(m["T"][~fuera])
    for k in ("hilo", "largo"):
        if k in m:
            r[k] = m[k][us]
    if "canto" in m:
        r["canto"] = m["canto"][~fuera]
    if "zonas" in m:
        r["zonas"] = {n: np.asarray(v)[us] for n, v in m["zonas"].items()}
    return r


def armar(a, w, p, caras):
    c, lista, otras, mio = w["c"], w["prendas"], w["otras"], w["pelo"].get(w["n"], [])
    de_todos = [q for q in lista if not q.clase]                # lo que llevan sólo algunos no les hace sombra a los demás
    todo = P.arbol([M.quedan({k: c.malla[k] for k in ("V", "T")}, w["ve"])] + [q.malla for q in de_todos] + [h.malla for h in mio])
    cajas = {}
    for q in lista:
        uv = q.malla["UV"].reshape(-1, 2)
        q.malla["caja"] = (uv.min(0), np.maximum(uv.max(0), uv.min(0) + 1e-6))
        cajas[q.nombre] = tuple((q.malla["caja"][1] - q.malla["caja"][0]) * escala_uv(q.malla) * q.dens)
    if len(cajas) != len(lista):
        raise SystemExit(f"{ETNIA}, {a}: hay dos prendas que se llaman igual")
    rects, dens = repartir(cajas) if cajas else ({}, 0)
    G = TAM * SS
    cubre = np.zeros((G, G), bool)
    col, nor, orm = np.zeros((G, G, 3)) + .05, np.zeros((G, G, 3)) + [0, 0, 1.0], np.zeros((G, G, 4)) + [1, .9, 0, 0]
    niveles, niveles_n = {nv: [] for nv in NIVELES}, {nv: [] for nv in NIVELES}
    pi = niveles_de_piel(c, w["ve"], w["cuanta"])
    if (w["justa"] != w["ve"]).any():                            # de lejos no va la piel tapada por si se mueve: con tan pocos triángulos atraviesa lo que lleva encima
        pi["lejos"] = niveles_de_piel(c, w["justa"], {nv: x if nv != "lejos" else (x[0], x[1], int(x[2] * .8)) for nv, x in w["cuanta"].items()})["lejos"]
    for i, nv in enumerate(NIVELES):                             # la ropa se achica a lo que deja libre el de más pelo y más adornos
        pelo_ = {n: sum(min(len((h.juego if i and h.juego else h.malla)["T"]), h.tris[i]) for h in hs) + sum(min(len(q.malla["T"]), q.tris[i]) for q in lista if q.clase == DE_OTRO + n) for n, hs in ({n: w["pelo"].get(n, []) for n in caras}).items()}
        queda = LIMITE[nv] - len(pi[nv]["T"]) - (len(c.ojos["T"]), 60, 0)[i] - max(pelo_.values())
        pide = sum(min(len(q.malla["T"]), q.tris[i]) for q in lista if q.clase < DE_OTRO)
        if pide > queda:
            decir(f"{a}, {nv}: la ropa pide {pide} triángulos y le quedan {queda}")
            for q in lista:
                if q.clase < DE_OTRO:
                    q.tris = tuple(int(t * queda / pide * .985) if j == i else t for j, t in enumerate(q.tris))
        elif nv == "lejos":                                      # y lo que sobra, de lejos, es para el pelo: con cien triángulos quedaba pelado
            for hs in w["pelo"].values():
                for h in hs:
                    h.tris = (*h.tris[:2], h.tris[2] + min(120, max(0, int((queda - pide) * .9 / len(hs)))))
    for q in lista:
        m = q.malla
        ao = P.oclusion(m["V"], m["N"], todo, 16 if RAPIDO else 40, .25, .0025)
        ant = {k: m[k] for k in ("V", "T", "UV", "N", "W")}
        for i, nv in enumerate(NIVELES):
            if not q.tris[i]:
                continue
            if i == 1 and "canto" in m and not m["canto"].all():               # sin el dobladillo: a la cámara de juego el ruedo quedaba en picos oscuros
                ant = M.quedan({k: m[k] for k in ("V", "T", "UV", "N", "W")}, ~m["canto"])
            ant = M.reducir(ant, q.tris[i], q.imp(ant) if q.imp else None)
            if i == 0:
                chica = ant
            x, y, an, al = rects[q.nombre]
            lo, hi = m["caja"]
            niveles[nv].append(dict(ant, UV=((ant["UV"] - lo) / (hi - lo) * [an, al] + [x, y]) / TAM, clase=np.full(len(ant["T"]), q.clase)))
            if otras:                                                         # los adornos ya están en la cabeza de su dueño
                niveles[nv][-1] = con_otras(c, niveles[nv][-1], otras if q.clase < DE_OTRO else [dict(o, blando=o["blando"] * 0) for o in otras], piel=False)
            niveles_n[nv].append((q.nombre, niveles[nv][-1], q.tapa))
        sl, c_, n_, o_, hay = hornear_prenda(q, m, chica, rects[q.nombre], ao)
        col[sl], nor[sl], orm[sl], cubre[sl] = c_, n_, o_, hay
    for i, nv in enumerate(NIVELES):                             # y si igual se pasó (una pieza chica no baja de cierta cantidad), sale de la más grande
        ropa_ = lambda n: sum(len(x["T"]) for q, x in zip([q for q in lista if q.tris[i]], niveles[nv]) if q.clase in (0, 1, 2, 3, DE_OTRO + n))
        pelo_ = lambda n: sum(min(len((h.juego if i and h.juego else h.malla)["T"]), h.tris[i]) for h in w["pelo"].get(n, []))
        sobra = len(pi[nv]["T"]) + (len(c.ojos["T"]), 60, 0)[i] + max(ropa_(n) + pelo_(n) for n in caras) - LIMITE[nv]
        if sobra > 0 and niveles[nv]:
            k = max((j for j, q in enumerate([q for q in lista if q.tris[i]]) if q.clase < DE_OTRO), key=lambda j: len(niveles[nv][j]["T"]))
            x = niveles[nv][k]
            x = _reducir_con_otros(x, len(x["T"]) - sobra - 2) | {"clase": np.full(1, x["clase"][0])}
            niveles[nv][k] = x | {"clase": np.full(len(x["T"]), x["clase"][0])}
            niveles_n[nv][k] = (niveles_n[nv][k][0], niveles[nv][k], niveles_n[nv][k][2])
            decir(f"{a}, {nv}: sobraban {sobra} triángulos y salieron de {niveles_n[nv][k][0]}")
    red = lambda x: x.reshape(TAM, SS, TAM, SS, -1).mean((1, 3))
    # lo que ninguna malla usa toma el color de lo más cercano: si no, de lejos se cuela por las costuras
    llena = M.rellenar(np.concatenate([red(col), red(nor), red(orm)], -1), red(cubre[..., None] * 1.0)[..., 0] > .9, 64)
    col, nr, orm = llena[..., :3], llena[..., 3:6], llena[..., 6:].copy()
    orm[..., 1] = np.clip(np.sqrt(orm[..., 1] ** 2 + .35 * (1 - np.linalg.norm(nr, axis=-1))), 0, 1)
    for k, im in (("color", P.srgb(col)), ("normal", M.unidad(nr) * .5 + .5), ("orm", orm)):
        P.guardar(TRABAJO / f"{ETNIA}_{a}_{k}.png", im)
    decir(f"{a}: ropa a {dens} texeles por unidad")
    # ------------ la piel que se ve, los ojos y el pelo
    puesto = [q.malla for q in de_todos]
    tapan = {n: P.arbol(puesto + [h.malla for h in w["pelo"].get(n, ())]) if puesto or w["pelo"] else None for n in caras}
    encima = tapan[w["n"]]
    sigue = [caras[(caras.index(w["n"]) + i) % len(caras)] for i in (1, 2)]
    r = {}
    for i, nv in enumerate(NIVELES):
        m = pi[nv]
        s = {k: m[k] for k in ("V", "T", "N", "W")} | {"UV": p.uv(m), "ao": P.oclusion(m["V"], m["N"], encima, 24, .16) if encima else np.ones(len(m["V"])), "clase": np.zeros(len(m["T"]))}
        o = {k: c.ojos[k] for k in ("V", "T", "N", "W")} | {"UV": p.uv_ojo(c.ojos["UV"])}
        if otras:
            s = con_otras(c, s, otras, [tapan[n] for n in sigue]) | {"clase": s["clase"]}
            o["otros"] = np.concatenate([x for q in otras for x in (q["ojos"], q["ojosN"], np.full((len(o["V"]), 1), .80))], 1)
        if nv == "juego":
            o = _reducir_con_otros(o, 60)
        if nv != "lejos":
            s = M.juntar([s, dict(o, ao=np.full(len(o["V"]), .80))]) | {"clase": np.concatenate([s["clase"], np.full(len(o["T"]), 6)])}
        sup = {w["piel"]: s}
        if niveles[nv]:
            sup[a] = M.juntar(niveles[nv]) | {"clase": np.concatenate([x["clase"] for x in niveles[nv]])}
        hs = []
        for n, suyos in w["pelo"].items():
            for h in suyos:
                if h.tris[i]:
                    x = M.reducir({k: (h.juego if i and h.juego else h.malla)[k] for k in ("V", "T", "UV", "N", "W")}, h.tris[i])
                    x["UV"] = np.stack([x["UV"][..., 0], 1 - (1 - x["UV"][..., 1] + caras.index(w["hebras"].get(n, n))) / len(caras)], -1)
                    hs.append(x | {"ao": P.oclusion(x["V"], x["N"], tapan[n], 16, .06, .004), "clase": np.full(len(x["T"]), DE_OTRO + n if len(caras) > 1 else h.clase)})
        if hs:
            sup["pelo"] = M.juntar(hs) | {"clase": np.concatenate([x["clase"] for x in hs])}
        r[f"{a}_{nv}"] = sup
        PIEZAS[f"{a}_{nv}"] = [(n, len(x["T"]), tapa) for n, x, tapa in niveles_n[nv]]
        propios = lambda n: sum(int((~np.isin(x["clase"], [DE_OTRO + q for q in caras if q != n])).sum()) for x in sup.values())
        decir(f"{a}, {nv}: " + ", ".join(f"{k} {len(x['T'])}" for k, x in sup.items()) + f"; de cada uno se ven {'/'.join(str(propios(n)) for n in caras)} triángulos, y en la malla hay {sum(len(x['T']) for x in sup.values())}")
    return r


def _reducir_con_otros(o, n):
    """M.reducir siempre deja puntos que ya estaban: lo que valía cada uno en las otras caras se recupera por su lugar."""
    r = M.reducir({k: o[k] for k in ("V", "T", "UV", "N", "W")}, n)
    if "otros" in o:
        r["otros"] = o["otros"][np.array([np.linalg.norm(o["V"] - v, axis=1).argmin() for v in r["V"]])]
    return r


def ficha(ropa, fichas, vestidos, caras):
    l3 = lambda v: [round(float(x), 4) for x in v]
    d = {"aspectos": {a: {"persona": w["n"], "maneras": list(ropa.ASPECTOS[a].get("maneras", ()))} for a, w in vestidos.items()}, "personas": {}, "caras": len(caras)}
    for n in caras:
        q = fichas[n]
        a, b = q.get("tono", ((1.07, 1.06, 1.05), (.92, .90, .89)) if "tez" in q else ((1.08, 1.06, 1.05), (.84, .82, .80)))      # con `tez` el color ya está dicho: de uno a otro cambia poco
        pelos = q.get("pelos") or [q.get("color_pelo", (.10, .07, .05))]
        if "pelo_color" in q and "pelos" not in q:               # las de cara.py dicen un color: los demás individuos, algo más claros o más oscuros
            c = P.lineal([int(q["pelo_color"][i:i + 2], 16) / 255 for i in (1, 3, 5)])
            pelos = [P.srgb(c * k) for k in (1, .72, 1.3, .5)]
        d["personas"][str(n)] = {"nombre": q["nombre"], "talla": q.get("talla", 1.0), "tez": [l3(a), l3(b)], "pelos": [l3(P.lineal(pelos[i % len(pelos)])) for i in range(4)],
                                 "con_barba": q.get("con_barba", 1.0)}
    ruta = DEST / f"{ETNIA}.json"
    if SOLO and ruta.exists():
        viejo = json.loads(ruta.read_text())
        d = {k: viejo.get(k, {}) | d[k] if isinstance(d[k], dict) else d[k] for k in d}
    ruta.write_text(json.dumps(d, indent=1, ensure_ascii=False, sort_keys=True) + "\n")


main()
