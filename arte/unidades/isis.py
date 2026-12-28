"""Isis, la diosa de los egipcios: vuela erguida, con los brazos abiertos delante de sus alas, el vestido de oro hasta los pies, y los cuernos con el sol sobre la peluca negra,
como en la lámina de 1997. Es una persona de arte/personas (isis_base.py), estilizada, en vuelo y vestida (isis_cuerpo.py); sus alas (isis_alas.py) son de plumas sueltas y tienen
sus propios huesos, así los brazos quedan libres. Las pinturas, en isis_pinta.py. Usa el taller de cielo.py y el de thor_taller.py; el material es isis.gdshaderinc.

    construir.sh isis           BORRADOR=1 adelante para probar.          GPL-3.0-or-later. Parte de 7k-moderno.
"""
import copy
import math
import os

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import cielo as C
import isis_alas as AL
import isis_cuerpo as K
import isis_luz as IL
import isis_pinta as P
import thor_taller as TT
from cielo import M, curva, mez, rgb, suave, unidad
from isis_cuerpo import A, TALLA, W, hueso_en, rigido

TT.CLASES.update(tela=.2, pluma=1.0)
C.LADO = int(os.environ.get("LADO", 4096))                       # el color queda así; lo demás, a la mitad (achicar_mapas)
_pend = C._pendiente


def _pendiente(H, P, hay):
    """Lo hondo se oscurece según lo más hondo de cada parte; la piel no tiene nada hondo, y cualquier grano le salía como una mancha."""
    g, c = _pend(H, P, hay)
    return g, 1 - (1 - c) * float(np.clip(np.percentile(np.abs(H[hay]), 90) / .0012, 0, 1) ** 2)


C._pendiente = _pendiente
pi = math.pi
TOPES = (40000, 3500, 1200)
NEGRO = (rgb(4, 4, 8), rgb(13, 15, 27), rgb(40, 48, 84))      # la peluca: negra, con el lomo azul
LUZ = "aaa_luz"                                                  # no mueve nada: su lugar dice cuánto se enciende y cuánto se deshizo. Va primero, por orden de nombre
SOL = A(0, -.030, 1.128)
corona = lambda p: rigido("cabeza")(p)

# ---------------------------------------------------------------- los huesos
DEDOS = {f"dedos_{l}": hueso_en(f"mayo1_{l}") for l in "di"}
CUERPO = ["cadera", "columna", "pecho", "cuello", "cabeza"] + [f"{h}_{l}" for l in "di" for h in ("clavicula", "brazo", "antebrazo", "mano", "muslo", "pierna", "pie")]
HUESOS = {LUZ: ((0, 0, 0), None)} | {n: (tuple(hueso_en(n)), K.PADRE[n] if K.PADRE[n] in CUERPO else None) for n in CUERPO}
HUESOS |= {n: (tuple(p), "mano_" + n[-1]) for n, p in DEDOS.items()}
HUESOS |= AL.HUESOS


_t = K.falda()
_n, _m = _t.shape[:2]
_en = lambda u, a: tuple(_t[int(u * (_n - 1)), int(a / 360 * _m) % _m])      # a: 0 atrás, 90 su izquierda, 180 adelante
HUESOS |= {"vuelo_i": (_en(.52, 90), "pierna_i"), "vuelo_d": (_en(.52, 270), "pierna_d"), "vuelo_a": (_en(.52, 0), "pierna_d"), "ruedo_i": (_en(.78, 90), "vuelo_i"), "ruedo_d": (_en(.78, 270), "vuelo_d"), "ruedo_a": (_en(.78, 0), "vuelo_a")}
HUESOS |= {"pelo_i": (tuple(corona(A(.058, -.03, .885))), "cabeza"), "pelo_d": (tuple(corona(A(-.058, -.03, .885))), "cabeza"), "pelo_a": (tuple(corona(A(0, .035, .885))), "cabeza")}
HUESOS |= {"sol": (tuple(corona(SOL)), "cabeza"), "parpado_i": (tuple(corona(K.B["ojo_V"][K.B["ojo_V"][:, 0] > 0].mean(0))), "cabeza"), "parpado_d": (tuple(corona(K.B["ojo_V"][K.B["ojo_V"][:, 0] < 0].mean(0))), "cabeza")}
# las colas de lino, que le salen de atrás de la cintura, y las puntas de la faja: por dónde van
_c = K.listo(K.H["cadera"]) + A(0, .02, .10)
COLAS = {"cola_i": [_c + A(*p) for p in ((.20, .32, -.12), (.25, .47, -.40), (.18, .58, -.70), (.33, .64, -.98), (.55, .84, -1.10), (.52, 1.08, -1.26))],
         "cola_d": [_c + A(*p) for p in ((-.17, .32, -.14), (-.20, .44, -.44), (-.33, .50, -.70), (-.25, .70, -.92), (-.40, .90, -.98), (-.52, .98, -1.14))]}
COLAS["cola_i"][:0] = [A(*_en(.045, 22)), A(*_en(.09, 24)) + [.02, .03, 0]]       # nacen del cinturón
COLAS["cola_d"][:0] = [A(*_en(.045, 338)), A(*_en(.09, 336)) + [-.02, .03, 0]]
FAJA = {}
for _l, _a in (("i", 146), ("d", 158)):
    _p = [A(*_en(u, _a + g)) for u, g in ((.045, 0), (.105, 0), (.18, 0), (.32, 1), (.44, 0))]
    _s = [unidad(q - _t[int(u * (_n - 1))].mean(0)) for q, u in zip(_p, (.045, .105, .18, .32, .44))]
    _L = 1 if _l == "i" else .72
    FAJA["faja_" + _l] = [_p[0] + _s[0] * .004, _p[1] + _s[1] * .026, _p[2] + _s[2] * .048, _p[3] + _s[3] * (.055 if _L == 1 else .06)] + ([_p[4] + _s[4] * .09, _p[4] + _s[4] * .17 + A(.05, .05, -.20), _p[4] + _s[4] * .20 + A(.13, .16, -.38)] if _L == 1 else [_p[4] + _s[4] * .12 + A(-.05, 0, .02)])
for n, c in (COLAS | FAJA).items():
    q = curva(c, 41)
    HUESOS |= {f"{n}1": (tuple(q[2]), "cadera"), f"{n}2": (tuple(q[15]), f"{n}1"), f"{n}3": (tuple(q[28]), f"{n}2")}


def pesos_de(w):
    """De los setenta huesos de la persona a los de acá: los dedos van juntos."""
    r = {}
    for j, n in enumerate(K.NOM):
        if w[:, j].max() > 0:
            a = n if n in CUERPO else f"dedos_{n[-1]}" if n[:4] in K.DEDOS else K.PADRE.get(n) or "cadera"
            r[a if a in HUESOS else "cadera"] = r.get(a if a in HUESOS else "cadera", 0) + w[:, j]
    return r


# ---------------------------------------------------------------- láminas
def lamina(r, ancho, afuera, cols=3, comba=.15):
    """Una tira por el camino r (n, 3): (V, T, uv), con u a lo largo. afuera: para dónde mira. comba: cuánto se arquea a lo ancho."""
    r = np.asarray(r, float)
    t = unidad(np.gradient(r, axis=0))
    l = unidad(np.cross(t, np.broadcast_to(afuera, r.shape)))
    for _ in range(3):
        l[1:-1] = l[1:-1] * .5 + (l[:-2] + l[2:]) * .25
    l = unidad(l - t * (l * t).sum(1, keepdims=True))
    s = np.cross(l, t)
    x = np.linspace(-1, 1, cols)
    g = np.broadcast_to(ancho, (len(r),))[:, None, None]
    Q = r[:, None] + l[:, None] * x[None, :, None] * g / 2 - s[:, None] * (np.abs(x) ** 1.7)[None, :, None] * g * comba
    V, T, uv = C.grilla(Q)
    if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * s[T[:, 0] // cols]).sum() < 0:
        T = T[:, ::-1]
    return V, T, uv


def pasa(n, x, corte=(0, .30, .62, 1)):
    """Los pesos a lo largo de algo que cuelga de tres huesos: n1, n2, n3."""
    a, b = suave(corte[0] + .18, corte[1] + .20, x), suave(corte[1] + .20, corte[2] + .22, x)
    return {f"{n}1": 1 - a, f"{n}2": a * (1 - b), f"{n}3": a * b}


DENTRO = lambda uv: uv * [.986, .95] + [.007, .025]             # los dibujos vecinos no se tocan: se veía un hilo en el borde de cada pluma
ESPEJO = lambda uv, n=2: np.stack([np.abs((uv[:, 0] * n + 1e-9) % 2 - 1), uv[:, 1]], 1)      # el dibujo de una fila va y vuelve a lo largo del ala: cada pluma tiene más lugar en el mapa
DENTRO_F = lambda uv: DENTRO(uv) * [1, 1 / P.AIRE]              # las filas dejan aire abajo: de lejos se les metía el dibujo vecino


def aire(pint, k=1.16):
    """El mismo dibujo con una orilla vacía a cada costado, para que de lejos no se le meta el vecino. Al que lo usa se le achica la UV con _aire."""
    def f(q):
        q = copy.copy(q)
        v = (q.uv[:, 1] - .5) * k + .5
        q.uv = np.stack([q.uv[:, 0], np.clip(v, 0, 1)], 1)
        r = pint(q)
        r.recorte = np.where((v > 0) & (v < 1), r.recorte, 0)
        return r
    return f


_aire = lambda uv, k=1.16: np.stack([uv[:, 0], (uv[:, 1] - .5) / k + .5], 1)


def armar(solo=None):
    """solo: para probar, nada más que la piel y los ojos."""
    e = TT.Escultura("isis")
    e.propio_entero = True
    e.clases = {"piel": "piel", "ojos": "ojo", "remera": "pluma", "cobertera": "pluma", "hilera": "pluma", "canto": "pluma", "pelo": "pelo", "trenza": "pelo", "casco": "pelo", "corpino": "metal", "vestido": "tela", "cola": "tela", "faja": "tela",
                "collar": "metal", "cinturon": "metal", "aro": "metal", "cuerno": "metal", "sol": "ojo", "modio": "metal", "vincha": "metal"}
    # ------------ las alas. Los dibujos de sus plumas van abajo en el mapa
    # seis dibujos distintos: tres afinados, de la mano; tres más romos, del antebrazo y el hombro
    f_ = dict(afila=1.7, cano=1.0, punta_reino=1.0)
    REM = [P.pluma(3, rgb(26, 74, 136), rgb(9, 38, 138), rgb(6, 11, 52), barras=.06, cortes=2, redonda=.27, romo=.1, **f_), P.pluma(6, rgb(24, 82, 140), rgb(10, 48, 146), rgb(7, 14, 62), barras=.06, cortes=3, redonda=.34, romo=.0, ancho_ade=.38, **f_),
           P.pluma(8, rgb(40, 96, 134), rgb(12, 70, 152), rgb(8, 22, 82), barras=.06, cortes=1, redonda=.24, romo=.2, **f_), P.pluma(12, rgb(150, 150, 118), rgb(44, 118, 142), rgb(20, 46, 104), barras=.06, cortes=2, ancho_ade=.46, redonda=.20, afila=2.0, punta_reino=1.0),
           P.pluma(15, rgb(140, 146, 116), rgb(34, 108, 146), rgb(16, 40, 104), barras=.06, cortes=1, ancho_ade=.43, redonda=.26, afila=1.8, punta_reino=1.0), P.pluma(17, rgb(186, 158, 100), rgb(126, 130, 78), rgb(34, 84, 104), barras=.06, cortes=2, ancho_ade=.48, redonda=.22, afila=2.0, punta_reino=1.0)]
    COB = [P.pluma(21 + 5 * i, *t, cortes=i % 2, romo=.5, ancho_ade=.46, redonda=.20 + .05 * i, afila=2.0, orla=o) for i, (t, o) in enumerate((((rgb(150, 152, 110), rgb(38, 132, 138), rgb(22, 70, 128)), None), ((rgb(168, 154, 104), rgb(54, 142, 128), rgb(24, 88, 124)), None)))]
    MED = P.cobijas(5, [(-.12, .48, 22, (4,)), (.10, .50, 19, (4,)), (.30, .52, 17, (4,)), (.50, .49, 15, (4,))], 1.0)
    COBIJAS = P.cobijas()
    az = np.random.default_rng(11)
    for L in () if solo else (1, -1):
        a = AL.Ala(L)
        for desde, hasta, nu, vs in ((0, 0, 18, (-1, -.62, -.30, -.10, 0, .10, .30, .62, 1)), (1, 1, 12, (-1, -.45, 0, .45, 1)), (2, 2, 8, (-1, -.35, .35, 1))):
            V, T, uv, w = AL.borde(a, nu, vs, desde == 2)
            e.parte("canto", V, T, w, COBIJAS, uv=DENTRO_F(ESPEJO(uv) if desde < 2 else uv * [1, 1]), hoja=("cobijas", 1.0, .090), hasta=hasta, sombra=desde == 0)
            e.partes[-1].desde = desde
            if desde == 2:
                e.partes[-1].cuida = 14.0
        us = np.concatenate([.05 + (a.u_m - .085) * np.linspace(0, 1, 12), a.u_m + .025 + (.965 - a.u_m) * np.linspace(0, 1, 10) ** .94])
        for i, u in enumerate(us):
            k = i - 12
            pint = 5 if i < 2 else (3, 4)[i % 2] if i < 9 else 2 if i < 12 else (0, 1, 2)[int(az.integers(3))] if i < 17 else (0, 1)[i % 2]
            largo = AL.largo_remera(a, u) * az.uniform(.955, 1.035)
            ancho = np.interp(i, [0, 11, 12, 21], [.165, .158, .140, .112]) * TALLA / 2 * az.uniform(.94, 1.06)
            u0 = az.uniform(-.09, .09)                          # cada una muestra otro pedazo del dibujo: las aberturas no caen todas a la misma altura
            corta = lambda q: DENTRO(np.stack([q[:, 0] + u0 * np.sin(np.pi * q[:, 0]), q[:, 1]], 1))
            m = dict(gira=L * az.uniform(-.030, .030), comba=AL.COMBA + az.uniform(-.008, .008), cae=AL.CAE + az.uniform(-.01, .03) + (.05 if k > 4 else 0), barre=az.uniform(-.02, .05), tuerce=.10 + az.uniform(-.02, .04), sube=-.004)
            for desde, hasta, filas, cols in ((0, 0, 5, 3), (1, 1, 3, 2)):
                V, T, uv, w = AL.pluma(a, u, largo, ancho, filas=filas, cols=cols, **m)
                e.parte("remera", V, T, w, REM[pint], uv=corta(uv), hoja=(f"remera{pint}", .5, .055), hasta=hasta, sombra=False)
                e.partes[-1].desde = desde
            if 1:                                            # de lejos, todas: dos triángulos cada una, algo más anchas; si no, la punta del ala era una sola
                V, T, uv, w = AL.pluma(a, u, largo * .84, ancho * 1.16, filas=2, cols=2, de=.16 * largo, **(m | dict(comba=0, cae=.04)))
                uv = np.stack([.16 + .84 * uv[:, 0], uv[:, 1]], 1)      # sin la raíz: las esquinas asomaban por delante del filo de oro
                e.parte("remera", V, T, w, REM[pint], uv=DENTRO(uv), hoja=(f"remera{pint}", .5, .055), sombra=False)
                e.partes[-1].desde, e.partes[-1].cuida = 2, 14.0
        for i, u in enumerate(np.linspace(.045, .955, 21)):
            l = AL.largo_remera(a, u) * np.interp(u, [0, a.u_m, 1], [.70, .65, .57]) * az.uniform(.94, 1.06)
            V, T, uv, w = AL.pluma(a, u, l, .128 * TALLA / 2 * az.uniform(.95, 1.08), sube=.013 + .004 * (i % 2), filas=4, cols=3, gira=L * az.uniform(-.03, .03), tuerce=.06, apoyada=True)
            e.parte("cobertera", V, T, w, COB[i % 2], uv=DENTRO(uv), hoja=(f"cobertera{i % 2}", .25, .055), hasta=0, sombra=False)
        f_ = lambda k: (lambda u: AL.largo_remera(a, u) * k)
        for lado in (1, -1.6):                               # la cara de adelante, y la de atrás
            ab = lado < 0
            for nombre, pint, de, largo, sube, alto in (("cobertera", None, .10, .46, .016, 0), ("hilera", MED, .10, .330, .029, .105)):
                for desde, hasta, nu in ((0, 0, 16), (1, 1, 10), (2, 2, 8)):
                    if pint is None:
                        if not ab and desde == 0:
                            continue                         # adelante y de cerca van sueltas
                        V, T, uv, w = AL.fila(a, .015, .985, lambda u: de, f_(largo), lambda u: (np.sign(lado) * (1.6 if lado > 0 else 1) if desde == 2 else lado) * sube, nu, 1 if desde == 2 else 2, abajo=ab, recta=desde == 2)
                        e.parte("hilera", V, T, w, GRA, uv=DENTRO_F(ESPEJO(uv)), hoja=("grandes", .5, .062), hasta=hasta, sombra=False)
                    else:
                        V, T, uv, w = AL.fila(a, .012, .988, lambda u: de, f_(largo), lambda u: (np.sign(lado) * (1.6 if lado > 0 else 1) if desde == 2 else lado) * sube, nu, 1 if desde == 2 else 2, abajo=ab, recta=desde == 2)
                        e.parte(nombre, V, T, w, pint, uv=DENTRO_F(ESPEJO(uv) if desde < 2 else uv * [.5, 1]), hoja=("medianas", .5, alto), hasta=hasta, sombra=False)
                    e.partes[-1].desde = desde
                    if desde == 2:
                        e.partes[-1].cuida = 14.0
    # ------------ el cuerpo, sólo lo que no tapa el vestido
    G, m = K.FINA, K.MEDIA                                    # la cara, las manos y los pies quedan enteros: achicados, los labios y el párpado se hacían facetas, y la boca, trompa
    V0, w = m["W"][:, -3:], m["W"][:, :-3]
    x0, y0, z0 = np.abs(V0[:, 0]), V0[:, 1], V0[:, 2]
    cara_ = suave(.866, .874, z0) * suave(.968, .955, z0) * (y0 < -.030) * suave(.064, .054, x0)
    rasgo = np.exp(-(((x0 - K.OJO_XZ[0]) / .015) ** 4 + ((z0 - K.OJO_XZ[1]) / .010) ** 4)) * (y0 < -.045) + np.exp(-((x0 / .020) ** 4 + ((z0 - K.BOCA - .006) / .018) ** 4)) * (y0 < -.06)
    mano = np.isin(np.argmax(w, 1), [i for i, n in enumerate(K.NOM) if n[:4] in K.DEDOS])
    imp = 1 + 4 * suave(.845, .872, z0) * (y0 < .0) + 60 * cara_ + 3000 * np.minimum(rasgo, 1) + 25 * mano + 25 * (z0 < .1)
    print("   la piel:", len(G["T"]), "triángulos tallados,", len(m["T"]), "de una vuelta,", int((cara_[m["T"]].min(1) > .5).sum()), "en la cara")
    ch = M.reducir(m, int(os.environ.get("PIEL", 26900)), imp=imp)
    w = ch["W"][:, :-3]
    ws = pesos_de(w)
    for l, L in (("i", 1), ("d", -1)):                        # el párpado de arriba, que baja
        c = K.B["ojo_V"][np.sign(K.B["ojo_V"][:, 0]) == L]
        c, rad = (c.min(0) + c.max(0)) / 2, .0097
        q = ch["W"][:, -3:] - (c + A(0, .0012, 0))
        d = np.linalg.norm(q, axis=1)
        k = suave(rad * 1.75, rad * 1.18, d) * suave(-.0002, .0022, q[:, 2] + .06 * np.abs(q[:, 0])) * (q[:, 1] < .002)
        for h in ws:
            ws[h] = ws[h] * (1 - k)
        ws["parpado_" + l] = k
    isl = K_isla(ch)
    e.parte("piel", ch["V"], ch["T"], ws, P.piel(dict(V=G["V"], T=G["T"], V0=G["W"][:, -3:])), uv=ch["UV"], cuida=3.0)
    p = e.partes[-1]
    ojo_ = np.exp(-(((x0 - K.OJO_XZ[0]) / .016) ** 2 + ((z0 - K.OJO_XZ[1]) / .010) ** 2)) * (y0 < -.045)
    boca = np.exp(-((x0 / .020) ** 2 + ((z0 - K.BOCA) / .008) ** 2)) * (y0 < -.06)
    nariz = np.exp(-((x0 / .013) ** 2 + ((z0 - K.BOCA - .017) / .012) ** 2)) * (y0 < -.06)
    lejos_ = (1 + 6 * suave(.870, .884, z0) * (y0 < -.02) + 30 * ojo_ + 30 * boca + 14 * nariz + 3 * mano) * (1 + 3 * suave(.868, .882, z0) * (y0 < -.05))
    p.cuida = lambda q, i=imp_de(ch, V0, lejos_): i      # y de lejos la cara sigue siendo una cara
    p.grande, p.islas = (G["V"], G["T"]), isl
    p.densos = np.where(isl == 2, 2.5, 1.0)
    p.denso = 1.35
    e.parte("ojos", corona(K.B["ojo_V"]), K.B["ojo_T"], {"cabeza": 1.0}, P.ojo, uv=K.B["ojo_UV"], denso=2.6, cuida=3)      # también de lejos: sin ellos quedaban dos pozos negros
    e.partes[-1].islas = (K.B["ojo_V"][K.B["ojo_T"]].mean(1)[:, 0] > 0).astype(int)
    if solo:
        return e
    # ------------ el vestido
    fal = _t
    n, m = fal.shape[:2]
    filas, cols = np.unique(np.concatenate([[3, 6], np.interp(np.linspace(0, 1, 16), [0, .22, .72, 1], [9 / (n - 1), .30, .72, 1]) * (n - 1)]).round().astype(int)), np.linspace(0, m, 53).round().astype(int)
    F = np.concatenate([fal, fal[:, :1]], 1)
    V, T, _ = C.grilla(F[filas][:, cols])
    uu, vv = np.meshgrid(filas / (n - 1), cols / m, indexing="ij")
    uv = np.stack([uu, vv], -1).reshape(-1, 2)
    Vg, Tg, _ = C.grilla(F[filas[0]:])
    if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * (V[T].mean(1) - F.mean(1)[filas][T[:, 0] // len(cols)])).sum() < 0:
        T, Tg = T[:, ::-1], Tg[:, ::-1]
    largo = np.linalg.norm(np.diff(fal, axis=0), axis=2).sum(0).mean()
    vuelta = np.linalg.norm(np.diff(F[n // 3], axis=0), axis=1).sum()
    # de la cadera a los tobillos va con las dos piernas, que se mueven juntas; el ruedo, además, con su vuelo
    pier = (K.del_brazo < .1) & (K.z0 < .72)
    Vq, Wq = K.VP[pier], W[pier]
    w = np.zeros((len(V), W.shape[1]))
    for i in range(0, len(V), 200):
        d = np.linalg.norm(V[i:i + 200, None] - Vq[None], axis=-1)
        g = np.exp(-(d - d.min(1, keepdims=True)) / .13)
        w[i:i + 200] = g @ Wq / g.sum(1, keepdims=True)
    ws = pesos_de(w)
    for h in ("muslo", "pierna", "pie"):                      # cada costado sigue a su pierna, y el medio, a las dos
        x = ws.pop(f"{h}_i", 0) + ws.pop(f"{h}_d", 0)
        k = suave(-.75, .75, np.sin(uv[:, 1] * 2 * pi))
        h = "pierna" if h == "pie" else h
        ws[f"{h}_i"], ws[f"{h}_d"] = ws.get(f"{h}_i", 0) + x * k, ws.get(f"{h}_d", 0) + x * (1 - k)
    a, b = suave(.50, .80, uv[:, 0]), suave(.72, 1.0, uv[:, 0])
    g = uv[:, 1] * 2 * pi
    lad = {"a": np.clip(np.cos(g), 0, 1) ** 2, "i": np.clip(.5 + .5 * np.sin(g), 0, 1), "d": np.clip(.5 - .5 * np.sin(g), 0, 1)}
    lad["i"], lad["d"] = lad["i"] * (1 - lad["a"]), lad["d"] * (1 - lad["a"])
    ws = {h: x * (1 - a) for h, x in ws.items()}
    for l, x in lad.items():
        ws |= {f"vuelo_{l}": x * a * (1 - b), f"ruedo_{l}": x * a * b}
    # qué tan alto u hondo queda cada pliegue, para pintarle su luz y su sombra: con el sol de frente no se veían
    rd = np.linalg.norm(fal - fal.mean(1, keepdims=True), axis=2)
    pli = np.clip((rd - M.difuminar(np.concatenate([rd[:, -40:], rd, rd[:, :40]], 1)[..., None], 13)[:, 40:-40, 0]) / .020, -1, 1)
    e.parte("vestido", V, T, ws, P.vestido(dict(largo=largo, vuelta=vuelta, pliegue=np.concatenate([pli, pli[:, :1]], 1)[..., None])), uv=uv, denso=1.30, cuida=1.2)
    e.partes[-1].grande = (Vg, Tg)
    # el corpiño
    n, m = K.VC.shape[:2]
    F, Fw = np.concatenate([K.VC, K.VC[:, :1]], 1), np.concatenate([K.WC, K.WC[:, :1]], 1)
    filas, cols = np.linspace(0, n - 1, 9).astype(int), np.linspace(0, m, 19).round().astype(int)
    V, T, _ = C.grilla(F[filas][:, cols])
    uv = np.stack(np.meshgrid(filas / (n - 1), cols / m, indexing="ij"), -1).reshape(-1, 2)
    Vg, Tg, _ = C.grilla(F)
    if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * (V[T].mean(1) - F.mean(1)[filas][T[:, 0] // len(cols)])).sum() < 0:
        T, Tg = T[:, ::-1], Tg[:, ::-1]
    e.parte("corpino", V, T, pesos_de(Fw[filas][:, cols].reshape(len(V), -1)), P.corpino, uv=uv, denso=1.5, cuida=1.2)
    e.partes[-1].grande = (Vg, Tg)
    # ------------ el collar ancho, apoyado en los hombros: el pedazo del cuerpo que está a esa distancia del cuello
    collar(e)
    # ------------ el cinturón, las puntas de la faja y las colas
    f0 = np.concatenate([fal, fal[:, :1]], 1)
    medio_ = lambda i: fal[i].mean(0)
    base = K.lisa(np.linalg.norm(fal[4] - medio_(4), axis=1)[:, None], 6)[:, 0]
    dire = (fal[4] - medio_(4)) / np.linalg.norm(fal[4] - medio_(4), axis=1)[:, None]
    eje = unidad(medio_(2) - medio_(12))
    j = np.linspace(0, len(fal[0]), 25).astype(int) % len(fal[0])
    # el borde de arriba se apoya en el corpiño, que ahí es más angosto: si no, quedaba un escalón
    alto_ = lambda q: (q - medio_(4)) @ eje
    anillo = K.VC.reshape(-1, 3)[np.abs(alto_(K.VC.reshape(-1, 3)) - .075) < .03] - medio_(4)
    plano_ = lambda q: unidad(q - np.outer(q @ eje, eje))
    cual_ = np.argsort(-(plano_(dire) @ plano_(anillo).T), 1)[:, :14]
    ciñe = np.einsum("ijk,ik->ij", anillo[cual_], dire).mean(1) - base
    ciñe = K.lisa(np.concatenate([ciñe[-12:], ciñe, ciñe[:12]])[:, None], 5)[12:-12, 0]
    arr = np.minimum(ciñe, .004)[j]
    prof = [(-.062, -.012), (-.058, .018), (-.046, .023), (.046, arr + .013), (.058, arr + .010), (.066, arr - .045)]
    baja = lambda g: -.030 * np.cos(g - pi) ** 3 * (np.cos(g - pi) > 0)           # adelante cae un poco
    g = j / len(fal[0]) * 2 * pi
    Q = np.stack([medio_(4) + dire[j] * (base[j] + s)[:, None] + eje * (h + .012 + baja(g))[:, None] for h, s in prof], 1)
    V, T, uv = C.grilla(Q)
    uv[:, 1] = np.tile([0, .06, .14, .86, .94, 1], len(j))
    afuera(e, "cinturon", V, T, uv, {"cadera": 1.0}, P.cinturon, medio_(4), denso=1.4)
    for i, (n, c) in enumerate(FAJA.items()):
        r = curva(c, 23 if n[-1] == "i" else 13)
        centro = np.stack([np.interp(r[:, 2], fal.mean(1)[::-1, 2], fal.mean(1)[::-1, k]) for k in range(3)], 1)
        V, T, uv = lamina(r, np.linspace(.085, .165, len(r)), unidad((r - centro) * [1, 1, .2]), 3, .10)
        e.parte("faja", V, T, pasa(n, uv[:, 0]), P.panio(1.0), uv=uv, hoja=("faja", .5, .060), cuida=1.5)
    for i, (n, c) in enumerate(COLAS.items()):
        nc = 31
        r = curva(c, 121)
        for _ in range(60):                                  # los puntos dicen por dónde; la curva, sin codos
            r[1:-1] = r[1:-1] * .5 + (r[:-2] + r[2:]) * .25
        lar = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))])
        x = np.linspace(0, 1, nc)
        r = np.stack([np.interp(x * lar[-1], lar, r[:, k]) for k in range(3)], 1)
        s = 1 if n[-1] == "i" else -1
        g = s * (.35 + 2.5 * suave(.05, 1, x) + .45 * np.sin(x * 7 + i))      # se retuerce de a poco al caer, siempre para el mismo lado
        t = unidad(np.gradient(r, axis=0))
        a0 = unidad(np.cross(t, A(1, 0, 0)))
        giro = a0 * np.cos(g)[:, None] + np.cross(t, a0) * np.sin(g)[:, None]
        V, T, uv = lamina(r, np.interp(x, [0, .15, .45, .75, .92, 1], [.09, .135, .185, .165, .20, .185]) * (1 + .05 * np.sin(x * 19 + i)), giro, 3, .06)
        V = V + giro[np.repeat(np.arange(nc), 3)] * (.040 * np.sin(uv[:, 0] * 15 - uv[:, 1] * 1.6 + i) * uv[:, 0] ** 1.3)[:, None]      # y la punta flamea
        e.parte("cola", V, T, pasa(n, uv[:, 0]), P.panio(0.0, True, 2.0), uv=uv, hoja=("cola", .5, .060), cuida=1.5)
    # ------------ brazaletes y ajorcas
    for l in "di":
        for h, sigue, t, an, sale in ((f"brazo_{l}", f"antebrazo_{l}", .52, .024, .0032), (f"antebrazo_{l}", f"mano_{l}", .86, .034, .0030)):
            aro(e, h, sigue, t, an, sale)
    # ------------ el pelo y la corona
    peluca(e)
    tocado(e)
    return e


GRA = P.hilera(7, 11, [(rgb(150, 152, 110), rgb(38, 132, 138), rgb(22, 70, 128)), (rgb(168, 154, 104), rgb(54, 142, 128), rgb(24, 88, 124))], redonda=.24)


def imp_de(ch, V0, imp):
    """Lo que se cuida cada vértice que quedó: el del punto de donde salió."""
    from mathutils.kdtree import KDTree
    t = KDTree(len(V0))
    for i, v in enumerate(V0):
        t.insert(v, i)
    t.balance()
    r = A(*[imp[t.find(v)[1]] for v in ch["W"][:, -3:]])
    return 1 + (r - 1) * .8


def K_isla(ch):
    """La isla de UV de cada triángulo: la cara (2), y lo demás como venga desplegado."""
    n = len(ch["T"])
    q = np.round(ch["UV"], 5)
    ll = np.concatenate([ch["T"].reshape(-1, 1), q.reshape(-1, 2)], 1)
    _, inv = np.unique(ll, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    rot = np.arange(inv.max() + 1)
    while True:
        m = rot[inv].min(1)
        nuevo = rot.copy()
        np.minimum.at(nuevo, inv.ravel(), np.repeat(m, 3))
        nuevo = nuevo[nuevo]
        if (nuevo == rot).all():
            break
        rot = nuevo
    g = rot[inv[:, 0]]
    z, y = ch["W"][ch["T"]][..., -1].mean(1), ch["W"][ch["T"]][..., -2].mean(1)
    r = np.zeros(n, int)
    for i, k in enumerate(np.unique(g)):
        c = g == k
        r[c] = 2 if z[c].mean() > .87 else 3 + i
    return np.minimum(r, 990)


def afuera(e, nombre, V, T, uv, w, pint, centro, **k):
    """Una parte, con las caras para afuera de ese centro (o de esos, uno por punto)."""
    c = np.broadcast_to(centro, V.shape)
    if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * (V[T].mean(1) - c[T].mean(1))).sum() < 0:
        T = T[:, ::-1]
    e.parte(nombre, V, T, w, pint, uv=uv, **k)


def collar(e):
    """Doce hileras de cuentas y una de gotas."""
    import heapq
    z, x = K.V0[:, 2], np.abs(K.V0[:, 0])
    va = np.flatnonzero((z > .70) & (z < .875) & (x < .19))
    esta = np.zeros(len(z), bool)
    esta[va] = True
    lad = TT.lados(K.T)
    lad = lad[esta[lad].all(1)]
    vec = {}
    for a, b in lad.tolist():
        d = float(np.linalg.norm(K.VR[a] - K.VR[b]))
        vec.setdefault(a, []).append((b, d))
        vec.setdefault(b, []).append((a, d))
    plano = z - (.846 + .16 * (K.V0[:, 1] + .004))           # la base del cuello, más baja adelante
    D = np.full(len(z), 9.0)
    cola = []
    for i in va:
        if plano[i] > 0 and x[i] < .06:
            D[i] = 0
            cola.append((0.0, int(i)))
    heapq.heapify(cola)
    while cola:
        d, i = heapq.heappop(cola)
        if d > D[i] or d > .13:
            continue
        for j, l in vec.get(i, ()):
            if d + l < D[j]:
                D[j] = d + l
                heapq.heappush(cola, (d + l, j))
    D = np.where(plano > 0, -plano, np.minimum(D, .2))       # del cuello para arriba, negativo
    for _ in range(9):
        s, n = np.zeros(len(z)), np.zeros(len(z))
        np.add.at(s, lad[:, 0], D[lad[:, 1]]), np.add.at(s, lad[:, 1], D[lad[:, 0]])
        np.add.at(n, lad.ravel(), 1)
        D = np.where((n > 0), D * .4 + .6 * s / np.maximum(n, 1), D)
    de, hasta = .004, .094
    tri = K.T[esta[K.T].all(1) & (D[K.T].min(1) < hasta) & (D[K.T].max(1) > de) & (np.abs(K.V0[K.T][..., 2].max(1)) < .868)]
    us, T = np.unique(tri, return_inverse=True)
    T = T.reshape(-1, 3)
    liso = TT.alisar(K.VR, K.T, 6)
    Q = (liso + M.normales(liso, K.T) * (.0062 + .0022 * suave(de, .03, D) * suave(hasta, .06, D))[:, None])[us]
    ang = np.arctan2(K.VR[us, 0], -(K.VR[us, 1] - .000)) / (2 * pi) + .5
    v = (D[us] - de) / (hasta - de)
    m = dict(V=K.llevar(Q, W[us]), T=T, UV=np.stack([ang, v], 1)[T], W=W[us], N=M.normales(Q, T))
    q = m["UV"][..., 0]
    q[(q.max(1) - q.min(1)) > .5] += (q[(q.max(1) - q.min(1)) > .5] < .5)
    c = M.reducir(m, 420)
    f, n = [], 11
    bor = np.linspace(.0, .80, n + 1)
    col = [P.ORO, P.LAPIS * 1.5, P.ORO, P.TURQUESA, P.ORO, P.CORNALINA * 1.1, P.ORO, P.TURQUESA, P.LAPIS * 1.5, P.ORO, P.CORNALINA * 1.1]
    for i in range(n):
        f.append((bor[i], bor[i + 1], col[i], (104, 72)[i % 2], "bc"[i % 2]))
    f.append((.80, .995, P.TURQUESA * 1.05, 44, "g"))
    # las gotas alternan: de oro las de abajo
    e.parte("collar", c["V"], c["T"], pesos_de(c["W"]), P.cuentas(f, .012, rgb(132, 88, 34)), uv=c["UV"], denso=2.3, cuida=1.3)
    e.partes[-1].grande = (m["V"], m["T"])


def aro(e, h, sigue, t, ancho, sale):
    a, b = K.CAB[h], K.CAB[sigue]
    ej = unidad(b - a)
    c = a + (b - a) * t
    lado = unidad(np.cross(ej, A(0, 1, 0)))
    otro = np.cross(ej, lado)
    q = K.VR - c
    cerca = (np.abs(q @ ej) < .010) & (np.linalg.norm(q, axis=1) < .06)
    ang = np.linspace(0, 2 * pi, 13)
    q = np.stack([q[cerca] @ lado, q[cerca] @ otro], 1)
    m = (q.min(0) + q.max(0)) / 2
    r = K.apoyo(q - m, ang)
    c = c + lado * m[0] + otro * m[1]
    prof = [(-.52, -.002), (-.44, sale * 1.4), (.44, sale * 1.4), (.52, -.002)]
    Q = np.stack([c + ej * f * ancho + np.outer(np.sin(ang) * (r + s), lado) + np.outer(np.cos(ang) * (r + s), otro) for f, s in prof], 1)
    V, T, uv = C.grilla(Q)
    uv[:, 1] = np.tile([0, .08, .92, 1], len(ang))
    w = K.cerca_de(V, 12)
    c1 = K.llevar(np.broadcast_to(c, V.shape), w)
    afuera(e, "aro", K.llevar(V, w), T, uv, pesos_de(w), P.brazalete, c1, denso=1.7, hasta=1)


# ---------------------------------------------------------------- la peluca, en la persona parada y sin estilizar; de ahí va a la pose
CRANEO = A(0, -.010, .938)
_q = K.V0[(K.V0[:, 2] > .872) & (np.abs(K.V0[:, 0]) < .058)] - CRANEO
_f = np.arange(700) + .5
_d = np.stack([np.sqrt(1 - (1 - 2 * _f / 700) ** 2) * np.cos(_f * 2.39996), np.sqrt(1 - (1 - 2 * _f / 700) ** 2) * np.sin(_f * 2.39996), 1 - 2 * _f / 700], 1)
_h = (_q @ _d.T).max(0)


def craneo(d, sale=.0):
    """El punto de la cabeza, redondeada, en esa dirección."""
    d = unidad(np.atleast_2d(d))
    k = d @ _d.T
    return CRANEO + d * (np.min(np.where(k > .1, _h / np.maximum(k, .1), 9), 1) + sale)[:, None]


dir_ = lambda g, h: np.stack(np.broadcast_arrays(np.sin(g) * np.cos(h), -np.cos(g) * np.cos(h), np.sin(h)), -1)      # g: 0 adelante, 90 su izquierda


def peinar(Q):
    """De la persona parada a la pose: arriba manda la cabeza, y lo que descansa en los hombros va con el pecho."""
    k = suave(.800, .880, Q[:, 2])[:, None]
    return rigido("cabeza")(Q) * k + rigido("pecho")(Q) * (1 - k)


def pesos_pelo(Q, cual):
    z = Q[:, 2]
    a, b = suave(.905, .860, z), suave(.850, .770, z)
    return {"cabeza": 1 - a, cual: a * (1 - .45 * b), "pecho": a * .45 * b}


_bvh = BVHTree.FromPolygons(K.VR.tolist(), K.T.tolist())


def peluca(e):
    az = np.random.default_rng(4)
    MEC = [TT.mechon(41 + i, NEGRO, rug=.40, pasa=.10, L=1024, W=224, n=300, mechones=5 + i, junta=.45, onda=.035 + .02 * i, corto=.80, fina=1.7) for i in range(3)]
    MECA = [aire(x) for x in MEC]
    TRE, FLE = P.trenza(3, NEGRO), P.flequillo(NEGRO)
    # lo pegado a la cabeza
    g = np.linspace(0, 2 * pi, 37)
    filas = []
    for i, f in enumerate(np.linspace(0, 1, 11)):
        baja = np.interp(np.abs((np.degrees(g) + 180) % 360 - 180), [0, 40, 62, 80, 110, 180], [26, 25, 14, -28, -46, -52])
        filas.append(craneo(dir_(g, np.radians(88 - (88 - baja) * f)), .0065 * (1 - f) + .0045 * f))
    V, T, uv = C.grilla(np.stack(filas))
    afuera(e, "casco", peinar(V), T, uv, {"cabeza": 1.0}, P.casco_pelo(NEGRO), corona(CRANEO), denso=1.1)

    def mecha(g0, g1, fin, sale, ancho, pint, hoja, cual, n=9, cols=3, onda=0.0, comba=.16, hasta=1, rulo=0.0, nombre="pelo"):
        """Un mechón que nace en la cabeza en el ángulo g0, de abajo de la vincha, baja por ella y cae hasta la altura fin, corriéndose hasta el ángulo g1."""
        h0 = float(VINCHA(math.radians(g0)))                    # de abajo de la vincha
        p0 = craneo(dir_(math.radians(g0), math.radians(h0)), sale)[0]
        zs = p0[2] + (fin - p0[2]) * np.linspace(0, 1, n) ** .92
        r = []
        for i, z in enumerate(zs):
            f = i / (n - 1)
            gg = math.radians(g0 + (g1 - g0) * suave(.05, .75, f))
            if z > .905:
                alto = math.asin(np.clip((z - CRANEO[2]) / .066, -1, .999))
                q = craneo(dir_(gg, alto), sale)[0]
                q[2] = z
                radio = np.linalg.norm(q[:2] - CRANEO[:2])
                ult = radio
            else:                                            # libre: baja derecho, y se abre apenas sobre los hombros
                radio = max(ult, .050) + .020 * suave(.905, .840, z)
            q = A(CRANEO[0] + math.sin(gg) * radio, CRANEO[1] - math.cos(gg) * radio * 1.05, z)
            q = q + dir_(gg + pi / 2, 0.0) * onda * math.sin(f * 7 + g0) * f + dir_(gg, 0.0) * rulo * math.sin(f * 15) * suave(.45, 1, f)
            for _ in range(3):
                h = _bvh.find_nearest(Vector(K.figura(q)))
                d = (A(*K.figura(q)) - A(*h[0])) @ A(*h[1])
                falta = (sale + .003 if z > .87 else .0125 + sale * .8)
                if d < falta:
                    q = q + A(*h[1]) * (falta - d)
            r.append(q)
        r = np.array(r)
        r[1:-1] = r[1:-1] * .5 + (r[:-2] + r[2:]) * .25
        eje = r - [CRANEO[0], CRANEO[1] + .0, 0]
        Q = peinar(r)
        c = peinar(np.stack([0 * r[:, 0] + CRANEO[0], 0 * r[:, 0] + CRANEO[1], r[:, 2]], 1))
        V, T, uv = lamina(Q, ancho * TALLA * np.interp(np.linspace(0, 1, n), [0, .25, .8, 1], [.80, 1, 1, .82]), unidad(Q - c), cols, comba)
        uv = _aire(uv) if nombre == "pelo" else uv
        # la vincha va inclinada y el mechón nace parejo: en las sienes una esquina le quedaba por arriba. Cada punto de la raíz nace a su altura, abajo de ella
        medio_ = math.degrees(ancho / 2 / .058)
        arr = [corona(craneo(dir_(math.radians(g0 + s * medio_), VINCHA(math.radians(g0 + s * medio_)) * pi / 180), .0035 + .0015 * (sale > .012)))[0] for s in np.linspace(-1, 1, cols)]
        arr = arr if np.linalg.norm(V[0] - arr[0]) < np.linalg.norm(V[0] - arr[-1]) else arr[::-1]
        corre = np.array(arr) - V[:cols]
        for i, k in ((0, 1.0), (1, .45), (2, .12)):
            V[i * cols:(i + 1) * cols] += corre * k
        w = {h: np.repeat(x, cols) for h, x in pesos_pelo(r, cual).items()}
        e.parte(nombre, V, T, w, pint, uv=uv * [.99, .96] + [.005, .02], hoja=hoja, sombra=False, hasta=hasta)
        return r
    M_ = lambda i: (MECA[i % 3], (f"mecha{i % 3}", .5, .045))
    # atrás y a los costados, en dos vueltas; adelante de los hombros, un manojo de cada lado
    for vuelta, (cu, sale) in enumerate(((9, .0095), (8, .0140))):
        for i, g0 in enumerate(np.linspace(98 + 8 * vuelta, 262 - 8 * vuelta, cu)):
            g1 = 180 + (g0 - 180) * .60
            mecha(g0 + az.uniform(-4, 4), g1 + az.uniform(-4, 4), .770 + az.uniform(-.012, .012) + .02 * abs(g0 - 180) / 82, sale + az.uniform(-.001, .001), .042 * az.uniform(.9, 1.15), *M_(i + vuelta), "pelo_a", n=8, onda=.004, hasta=1 if vuelta else 2)
    for l, L in (("i", 1), ("d", -1)):
        for i, (g0, g1, fin, sale, an) in enumerate(((88, 58, .745, .0095, .040), (74, 42, .735, .0100, .038), (62, 30, .742, .0105, .034), (80, 50, .728, .0145, .038), (66, 36, .720, .0150, .036))):
            mecha(L * (g0 + az.uniform(-2, 2)), L * (g1 + az.uniform(-2, 2)), fin + az.uniform(-.008, .008), sale, an, *M_(i + (L > 0)), "pelo_" + l, n=9, onda=.005, rulo=.004, hasta=2 if i in (1, 3) else 1)
        for i, (g0, g1, fin) in enumerate(((70, 26, .708), (84, 60, .722))):      # y dos trenzas finas, sueltas
            mecha(L * g0, L * g1, fin + .008 * (L > 0), .0165, .0125, TRE, ("trenza", .5, .035), "pelo_" + l, n=12, cols=4, comba=.42, onda=.007, nombre="trenza", hasta=0)
    # el flequillo: dos capas enteras, sin huecos, que siguen la frente y llegan a las sienes. Las puntas desparejas vienen en el dibujo
    for capa, sale, baja, cols, fs, desde, hasta in ((0, .0035, 12.0, 16, (0, .30, .65, 1), 0, 0), (1, .0056, 14.5, 16, (0, .30, .65, 1), 0, 0),
                                                     (1, .0056, 13.5, 8, (0, .35, 1), 1, 1), (1, .0056, 13.5, 8, (0, 1), 2, 2)):      # de media distancia y de lejos, la suya: achicada quedaba gris
        g_ = np.linspace(-72, 72, cols + 1)
        sien = suave(44, 72, np.abs(g_))
        filas = []
        for f in fs:
            arriba, abajo = VINCHA(np.radians(g_)), baja - 13 * sien
            filas.append(craneo(dir_(np.radians(g_), np.radians(arriba + (abajo - arriba) * f)), .0035 + (sale - .0035) * suave(0, .30, f)))
        V, T, uv = C.grilla(np.stack(filas))
        if desde:
            uv[:, 0] = .78 + .22 * uv[:, 0]                   # sólo la punta del dibujo: entero, a lo largo, se achicaba tanto que se le mezclaban los vecinos
        x = uv[:, 1] * 4 + .5 * capa                          # el dibujo va y vuelve cuatro veces: nunca se ve la costura
        uv = np.stack([uv[:, 0], .16 + .68 * np.abs((x % 2) - 1)], 1)      # sin llegar a la orilla del dibujo
        afuera(e, "pelo", corona(V), T, uv * [.98, .96] + [.01, .02], {"cabeza": 1.0}, FLE, corona(CRANEO), hoja=("flequillo", .5, .060), sombra=False, hasta=hasta, cuida=14.0 if desde else 1.5)
        e.partes[-1].desde = desde


VINCHA = lambda g: np.interp(np.cos(g), [-1, 1], [4, 34])      # a qué altura va la vincha, en grados: más baja atrás
ANCHO_V, GRUESO_V = 5.0, .0014                                  # su medio ancho, en grados, y cuánto sale del pelo


def _pelo_de(e):
    """El pelo de cerca, en una sola malla."""
    return BVHTree.FromPolygons(*(lambda j: (j[0].tolist(), j[1].tolist()))(C.juntar([(p.V, p.T) for p in e.partes if p.nombre in ("casco", "pelo", "trenza") and not getattr(p, "desde", 0)])))


def radio_pelo(arbol, g, h):
    """Hasta dónde llega el pelo desde el centro de la cabeza, en esa dirección (en radianes), en medidas de la persona parada: un rayo de afuera para adentro."""
    o, r = corona(CRANEO), []
    g, h = np.broadcast_arrays(g, h)
    for d in unidad(corona(craneo(dir_(g.ravel(), h.ravel()))) - o):
        p = arbol.ray_cast(Vector(o + d * .5), Vector(-d), .5)[3]
        r.append(np.nan if p is None else (.5 - p) / K.TALLA / .925)
    return np.array(r).reshape(g.shape)


def _vuelta(x, n):
    """Un promedio alrededor, que cierra."""
    k = np.hanning(2 * n + 3)[1:-1]
    return np.convolve(np.concatenate([x[-n:], x, x[:n]]), k / k.sum(), "valid")


def medir_vincha(arbol, n=144):
    """La vincha se hace sobre el pelo ya peinado, no sobre el cráneo: por ángulo, el radio de su cara de afuera abajo y arriba, y hasta dónde llega el pelo en cada orilla."""
    g = np.arange(n) / n * 2 * pi
    x = np.linspace(-1, 1, 9) * ANCHO_V
    R = radio_pelo(arbol, g[:, None], np.radians(VINCHA(g)[:, None] + x[None]))
    afuera_ = []
    for cual in (slice(0, 5), slice(4, 9)):                   # la mitad de abajo, y la de arriba
        q = np.nanmax(R[:, cual], 1)
        q = np.max([np.roll(q, k) for k in range(-1, 2)], 0)      # el mechón que más sale ahí mismo: ninguno la atraviesa
        afuera_.append(_vuelta(_vuelta(q, 3), 3))
    return dict(g=g, x=x, R=R, abajo=np.maximum(afuera_[0], np.nanmax(R[:, :5], 1)), arriba=np.maximum(afuera_[1], np.nanmax(R[:, 4:], 1)))


_en_g = lambda m, que, g: np.interp(np.mod(g, 2 * pi), np.append(m["g"], 2 * pi), np.append(m[que], m[que][0]))


def cinta_vincha(m, n, gruesa=True):
    """Los puntos de la vincha: (n + 1, 6, 3). Las dos orillas se meten en el pelo, así nunca se le ve la cara de adentro ni queda en el aire."""
    g = np.linspace(0, 2 * pi, n + 1)
    c, h0 = CRANEO, VINCHA(g)
    orilla = lambda j: np.interp(np.mod(g, 2 * pi), np.append(m["g"], 2 * pi), np.append(v := np.nanmin([np.roll(m["R"][:, j], k) for k in range(-2, 3)], 0), v[0]))
    ab, ar = _en_g(m, "abajo", g), _en_g(m, "arriba", g)
    en = lambda x, r: c + dir_(g, np.radians(h0 + x)) * r[:, None]
    lisa_ = lambda x: ab + (ar - ab) * suave(-.6, .6, x / ANCHO_V) + GRUESO_V
    if not gruesa:
        return np.stack([en(x, lisa_(x)) for x in (-ANCHO_V, ANCHO_V)], 1)
    return np.stack([en(-ANCHO_V, orilla(0) - .0030), en(-ANCHO_V * .98, lisa_(-ANCHO_V) - .0010), en(-ANCHO_V * .88, lisa_(-ANCHO_V * .88)), en(ANCHO_V * .88, lisa_(ANCHO_V * .88)), en(ANCHO_V * .98, lisa_(ANCHO_V) - .0010), en(ANCHO_V, orilla(8) - .0030)], 1)


def pelo_contra_vincha(e, m):
    """En toda la vuelta: cuántos puntos del pelo asoman por afuera de la vincha, o por encima; cuánto se despega ella del pelo, como mucho; y si alguna orilla queda en el aire."""
    n, malos = 0, {}
    Rm, H = K.R["cabeza"], K.H["cabeza"]
    c = K.figura(CRANEO)
    for p in e.partes:
        if p.nombre not in ("pelo", "trenza") or getattr(p, "desde", 0):
            continue
        b = np.array([(i, j, 10 - i - j) for i in range(11) for j in range(11 - i)]) / 10
        P = np.einsum("bk,tkj->tbj", b, p.V[p.T]).reshape(-1, 3)
        q = CRANEO + ((P / K.TALLA + K.CENTRO - H) @ Rm + K.CAB["cabeza"] - c) / .925      # de la pose a la persona parada
        q = q[q[:, 2] > .905] - CRANEO
        r = np.linalg.norm(q, axis=1)
        g, h = np.arctan2(q[:, 0], -q[:, 1]), np.degrees(np.arcsin(q[:, 2] / r))
        d = h - VINCHA(g)
        ab, ar = _en_g(m, "abajo", g), _en_g(m, "arriba", g)
        afuera_ = ab + (ar - ab) * suave(-.6, .6, d / ANCHO_V) + GRUESO_V
        mal = (np.abs(d) < ANCHO_V * .86) & (r > afuera_ - .0004) | (d >= ANCHO_V) & (r - np.linalg.norm(craneo(q) - CRANEO, axis=1) > .008)
        n += int(mal.sum())
        if mal.any():
            malos[p.nombre] = int(mal.sum())
    mm = 1650
    sale = np.stack([m["abajo"] + GRUESO_V - np.nanmax(m["R"][:, :5], 1), m["arriba"] + GRUESO_V - np.nanmax(m["R"][:, 4:], 1)]) * mm
    borde = cinta_vincha(m, 144)[:-1]
    aire_ = np.stack([np.linalg.norm(borde[:, j] - CRANEO, axis=1) - m["R"][:, i] for j, i in ((0, 0), (5, 8))]) * mm
    print(f"   pelo contra vincha: {n} puntos que asoman {malos}; la cara de afuera, a {np.nanmin(sale):.1f} mm del pelo como poco y {np.nanmax(sale):.1f} como mucho; las orillas, metidas en él: la que menos, {-np.nanmax(aire_):.1f} mm", flush=True)
    return n


def tocado(e):
    """La vincha, el cerco de cobras, los cuernos y el sol."""
    cab = {"cabeza": 1.0}
    arbol = _pelo_de(e)
    m = e.vincha_ = medir_vincha(arbol)
    n = 48
    V, T, uv = C.grilla(cinta_vincha(m, n))
    uv[:, 1] = np.tile([0, .02, .08, .92, .98, 1], n + 1)
    afuera(e, "vincha", corona(V), T, uv, cab, P.vincha, corona(CRANEO), denso=2.0, hasta=1, cuida=4.0)
    V, T, uv = C.grilla(cinta_vincha(m, 10, False))                  # la de lejos: una sola cinta, que si no se deshacía
    afuera(e, "vincha", corona(V), T, uv, cab, P.vincha, corona(CRANEO), denso=1.0, cuida=14.0)
    e.partes[-1].desde = 2
    # la corona se apoya en un aro liso que sigue la forma del pelo: antes lo cortaba, y el corte quedaba en serrucho
    c, n = A(0, -.022, 1.006), 48
    g = np.linspace(0, 2 * pi, n + 1)
    baja = unidad(corona(c) - corona(c + A(0, 0, .1)))
    def piso(r):
        z = []
        for a in g[:-1]:
            o = corona(c + A(math.sin(a) * r, -math.cos(a) * r, .05))
            d = arbol.ray_cast(Vector(o), Vector(baja), .4)[3]
            z.append(c[2] + .05 - d / K.TALLA / .925)
        z = _vuelta(np.array(z), 4)
        return np.append(z, z[0])
    ra, rb = .0362, .0036
    za = np.maximum(piso(ra), piso(ra + rb * .8) + .0004)
    f = np.linspace(0, 2 * pi, 9)
    Q = np.stack([np.stack([c[0] + np.sin(g) * (ra + rb * math.cos(x)), c[1] - np.cos(g) * (ra + rb * math.cos(x)), za + .0008 + rb * math.sin(x)], 1) for x in f], 1)
    V, T, uv = C.grilla(Q)
    eje_ = np.repeat(np.stack([c[0] + np.sin(g) * ra, c[1] - np.cos(g) * ra, za], 1), len(f), 0)
    afuera(e, "modio", corona(V), T, uv, cab, P.oro, corona(eje_), denso=1.0, hasta=1)
    pr = [(None, ra), (.004, .0352), (.0240, .0368), (.0262, .0390), (.0285, .0400), (.0308, .0390), (.0314, .0360), (.0300, .030)]      # nace del medio del aro, y arriba termina en un labio redondo
    V, T, uv = C.grilla(np.stack([np.stack([c[0] + np.sin(g) * r, c[1] - np.cos(g) * r, za if z is None else 0 * g + c[2] + z], 1) for z, r in pr], 1))
    uv[:, 1] = np.tile([0, .07, .92, .97, 1, 1, 1, 1], len(g))
    afuera(e, "modio", corona(V), T, uv, cab, P.modio, corona(c), denso=1.8)
    V, T = C.cano([(*corona(c + A(0, 0, .024)), .036 * TALLA, .036 * TALLA), (*corona(c + A(0, 0, .0275)), .030 * TALLA, .030 * TALLA), (*corona(c + A(0, 0, .034)), .004 * TALLA, .004 * TALLA)], 4, 14, arriba=(0, 1, 0))
    e.parte("modio", V, T, cab, P.oro, uv=C.lateral(4, 14), denso=.8, hasta=1)
    for L in (1, -1):
        cu = [A(0, -.024, 1.0405), A(L * .034, -.026, 1.043), A(L * .058, -.029, 1.062), A(L * .069, -.032, 1.098), A(L * .068, -.034, 1.146), A(L * .060, -.034, 1.196), A(L * .056 + .001 * L, -.030, 1.242), A(L * .060, -.026, 1.272 + .004 * (L > 0))]
        r = [.0098, .0118, .0124, .0114, .0096, .0070, .0042, .0006]
        V, T = C.cano([(*corona(p), q * TALLA, q * TALLA * .92) for p, q in zip(cu, r)], 30, 12, arriba=(0, 1, 0))
        e.parte("cuerno", V, T, cab, P.cuerno, uv=C.lateral(30, 12), denso=1.25, cuida=2.0)
    V, T = C.cano([(*corona(A(x, -.0243, 1.0406)), r * TALLA, r * TALLA * .95) for x, r in ((-.0052, .0096), (-.0050, .0112), (-.0030, .0116), (.0030, .0116), (.0050, .0112), (.0052, .0096))], 6, 12, arriba=(0, 1, 0))
    e.parte("modio", V, T, cab, P.oro, uv=C.lateral(6, 12), denso=.8, hasta=1)      # el anillo de oro que junta los dos cuernos
    for L in (1, -1):                                        # dos brazos finos que lo sostienen de los cuernos
        a, b = SOL + A(L * .0400, 0, -.0060), SOL + A(L * .0640, -.0025, -.0125)
        V, T = C.cano([(*corona(a + (b - a) * t), r * TALLA, r * TALLA) for t, r in ((0, .0034), (.10, .0036), (.22, .0021), (.60, .0017), (.85, .0021), (1, .0034))], 9, 8, arriba=(0, 1, 0))
        e.parte("modio", V, T, cab, P.oro, uv=C.lateral(9, 8), denso=.8, hasta=1)
    lados = 40                                               # dos caras abombadas, cada una con su dibujo entero, y un cerco redondo
    g = np.linspace(0, 2 * pi, lados, endpoint=False)
    i, j = np.arange(lados), (np.arange(lados) + 1) % lados
    aro_ = lambda r, y: np.stack([np.sin(g) * r, 0 * g + y, np.cos(g) * r], 1)
    perfil = [(.0425, .0008), (.0415, .0046), (.0385, .0066), (.0354, .0054), (.0345, .0042), (.0290, .0092), (.0200, .0131), (.0100, .0152)]
    Vs, Ts, us = [], [], []
    for k, s in enumerate((-1, 1)):
        q = np.concatenate([aro_(r, s * y) for r, y in perfil] + [[[0, s * .0158, 0]]])
        t = []
        for f in range(len(perfil) - 1):
            t += [np.stack([i, j, j + lados], 1) + lados * f, np.stack([i, j + lados, i + lados], 1) + lados * f]
        f = lados * (len(perfil) - 1)
        t.append(np.stack([i + f, j + f, 0 * i + f + lados], 1))
        Ts.append(np.concatenate(t)[:, ::-s] + len(q) * k)
        Vs.append(q * TALLA + corona(SOL))
        us.append(np.stack([q[:, 0], q[:, 2]], 1) / .085 + .5 + [1.05 * k, 0])
    V, T, uv = np.concatenate(Vs), np.concatenate(Ts), np.concatenate(us)
    e.parte("sol", V, T, {"sol": 1.0}, P.sol(corona(SOL)), uv=uv, denso=1.3, cuida=lambda q: np.where(np.hypot(*(q.P - corona(SOL))[:, [0, 2]].T) > .0420 * TALLA, 40.0, 3.0))


# ---------------------------------------------------------------- los movimientos
TAU = 2 * pi
ola = lambda f, d=0.0: math.sin(TAU * (f - d))
pasa_ = C.T.pasa


def alas(sube, dobla, mano, atrasa, punta, barre=0.0, tuerce=0.0, lado=0.0):
    """Grados. sube: el ala entera; dobla: el codo; mano: la muñeca. atrasa y punta: cuánto se quedan atrás las plumas y sus puntas. barre: hacia adelante. tuerce: el filo de adelante, para abajo."""
    r = {}
    for l, L in (("i", 1), ("d", -1)):
        s = sube + L * lado
        r |= {f"ala1_{l}": (tuerce, -L * s, -L * barre), f"ala2_{l}": (tuerce * .4, -L * dobla, -L * barre * .3), f"ala3_{l}": (tuerce * .3, -L * mano, -L * barre * .2)}
        for i, k in ((1, .7), (2, .95), (3, 1.2)):
            r |= {f"plumas{i}_{l}": (atrasa * k * (.9 if i < 3 else .5), L * atrasa * k * (.25 if i < 3 else .55), 0), f"puntas{i}_{l}": (punta * k * (.9 if i < 3 else .5), L * punta * k * (.25 if i < 3 else .6), 0)}
    return r


def cuelga(f, k, v=1, atras=0.0):
    """Lo que el aire mueve: el ruedo, las colas, la faja y el pelo. k: cuánto; v: cuántas veces por vuelta; atras: cuánto se lo lleva para atrás. Cada cosa llega más tarde que de la que cuelga."""
    o = lambda d: ola(f * v, d)
    r = {"pelo_a": (1.4 * k * o(.32) + atras * .30, 0, 1.0 * k * o(.2)), "pelo_i": (1.2 * k * o(.30) + atras * .10, 0, 1.0 * k * o(.36)), "pelo_d": (1.2 * k * o(.38) + atras * .10, 0, 1.0 * k * o(.42))}
    for l, d in (("i", 0), ("d", .11), ("a", .06)):
        z, tira = (1.0, atras) if l == "a" else (.40, -.3 * atras)                             # la cola flamea; adelante y a los costados, donde están los pies, apenas
        r |= {f"vuelo_{l}": (z * 2.0 * k * o(.20 + d) + tira * .25, z * 1.4 * k * o(.28 + d), 0), f"ruedo_{l}": (z * 6.0 * k * o(.38 + d) + tira * .4, z * 3.0 * k * o(.46 + d), 0)}
    for l, d in (("i", 0), ("d", .17)):
        r |= {f"cola_{l}1": (3 * k * o(.10 + d) + atras * .3, 0, 3 * k * o(.05 + d)), f"cola_{l}2": (6 * k * o(.30 + d) + atras * .4, 0, 5 * k * o(.24 + d)), f"cola_{l}3": (10 * k * o(.52 + d) + atras * .4, 4 * k * o(.60 + d), 7 * k * o(.46 + d))}
        r |= {f"faja_{l}1": (.8 * k * o(.15 + d), 0, 0), f"faja_{l}2": (2.2 * k * o(.32 + d) - .5, 1.5 * k * o(.3 + d), 0), f"faja_{l}3": (6 * k * o(.50 + d), 4 * k * o(.48 + d), 0)}
    return r


def brazos(f, k, sube=0.0, junta=0.0, dedos=0.0):
    """Los brazos acompañan el aire: sube; junta: para adelante. Las muñecas llegan tarde, y los dedos, después."""
    r = {}
    for l, L, d in (("i", 1, 0), ("d", -1, .07)):
        s = sube + k * ola(f, .12 + d)
        r |= {f"clavicula_{l}": (0, -L * s * .16, -L * junta * .12), f"brazo_{l}": (0, -L * s * .84, -L * junta * .75), f"antebrazo_{l}": (0, -L * .45 * k * ola(f, .24 + d), -L * junta * .30),
              f"mano_{l}": (0, -L * (1.3 * k * ola(f, .36 + d) + .25 * sube), 0), f"dedos_{l}": (0, -L * (1.5 * k * ola(f, .46 + d) - dedos), 0)}
    return r


def piernas(f, k, atras=0.0):
    """Las dos juntas, como una sola cola: la falda es una y las sigue. atras: cuánto se las lleva el aire."""
    m, p, q = k * ola(f, .10), 1.4 * k * ola(f, .27) + atras, 1.5 * k * ola(f, .45) + .3 * atras
    return {"muslo_i": (m, 0, 0), "muslo_d": (.9 * m, 0, 0), "pierna_i": (p, 0, 0), "pierna_d": (.94 * p, 0, 0), "pie_i": (q, 0, 0), "pie_d": (.8 * q, 0, 0)}


def parpadeo(t, *cuando):
    """Los dos párpados, abajo y arriba en dos décimas."""
    k = max([DESCANSO] + [math.exp(-((t - c) / .055) ** 2) for c in cuando])
    return {"parpado_i": (PARPADO * k, 0, 0), "parpado_d": (PARPADO * k, 0, 0)}


PARPADO, DESCANSO = 38, .17                                    # el párpado de arriba nunca está abierto del todo: con el ojo redondo miraba asustada


def quieto(f, t):
    """Flota en su lugar: dos aletazos largos en la vuelta, y en una sola respira hondo, se le corre el peso de una cadera a la otra, y mira."""
    g = 2 * f
    a, tarde = ola(g), ola(g, .15)
    return {"cadera": ((1.6 * ola(g, .12), 1.4 * ola(f, .05), 1.5 * ola(f, .1)), (.010 * ola(f), 0, -.042 * ola(g, .13))), "columna": (.9 * ola(g, .2), -1.0 * ola(f, .10), 0), "pecho": ((1.4 * ola(g, .26) - .6, -.8 * ola(f, .14), -1.0 * ola(f, .1)), (0, -.004 * ola(g, .4), .005 * ola(g, .4))),
            "cuello": (-.9 * ola(g, .30), 0, 1.6 * ola(f, .02)), "cabeza": (-1.2 * ola(g, .34) + .8 * ola(f, .4), 1.4 * ola(f, .30), 3.6 * ola(f, .03)), "sol": (0, 25 * ola(f), 0)} \
        | alas(3 + 13 * a, 2 - 11 * tarde, 1 - 12 * ola(g, .25), 7 * ola(g, .24), 12 * ola(g, .37), 3 * ola(g, .3), 3 * ola(g, .28), 1.8 * ola(f, .2)) | brazos(g, 2.2) | cuelga(f, 1, 2) | piernas(g, 1.1) | parpadeo(t, 1.1, 1.38, 3.2)


def caminar(f, t):
    """Vuela inclinada hacia adelante; la bajada de las alas es más rápida que la subida."""
    h = f + .055 * math.sin(TAU * f)
    a = ola(h)
    return {"cadera": ((17 + 2.5 * ola(f, .1), 0, 0), (0, 0, -.080 * ola(f, .14))), "columna": (2.5 * ola(f, .2) - 2, 0, 0), "pecho": (3 * ola(f, .25) - 3, 0, 0), "cuello": (-6 - 1.5 * ola(f, .25), 0, 0), "cabeza": (-7 - 1.8 * ola(f, .3), 0, 0)} \
        | alas(2 + 31 * a, 2 - 20 * ola(h, .15), 4 - 26 * ola(h, .26), 12 * ola(h, .24), 20 * ola(h, .37), 7 * ola(h, .30), 5 * ola(h, .25)) | brazos(f, 3.5, -7, -14) | cuelga(f, 1.7, 1, 11) | piernas(f, 2.2, 7) | parpadeo(t)


def atacar(f, t):
    """Se echa atrás y junta luz en el disco, con los brazos y las alas en alto; a los 0,50 s los baja hacia adelante, y de las manos sale el poder."""
    alza = pasa_(t, (0, 0), (.30, 1), (.37, 1.04), (.54, -.30), (.80, -.22), (1.2, 0))
    da = pasa_(t, (0, 0), (.34, 0), (.52, 1), (.60, 1.05), (.82, .95), (1.2, 0))
    cola = pasa_(t, (0, 0), (.22, .35), (.40, 1), (.62, -1), (.86, .35), (1.05, -.1), (1.2, 0))
    luz = pasa_(t, (0, 0), (.40, 1), (.52, 1.35), (.75, .8), (1.2, 0))
    sale = math.sin(pi * t / 1.2)
    arriba = max(alza, 0)
    r = {"cadera": ((-7 * alza + 7 * da, 0, 0), (0, -.08 * da, .12 * arriba - .03 * da)), "columna": (-6 * alza + 3 * da, 0, 0), "pecho": (-7 * alza + 3 * da, 0, 0), "cuello": (3 * alza - 4 * da, 0, 0), "cabeza": (-8 * alza - 5 * da, 0, 0),
         LUZ: ((0, 0, 0), (luz, 0, 0))} \
        | alas(3 + 24 * alza, 2 + 14 * arriba - 4 * da, 1 + 16 * arriba - 4 * da, 13 * cola, 20 * cola, 26 * da - 8 * arriba, 5 * arriba - 6 * da) | cuelga(f, 1.9 * sale) | piernas(f, 3 * sale)
    b = brazos(f, 0, 46 * arriba + 6 * da, 30 * da - 10 * arriba, 10 * arriba)
    return r | b | parpadeo(t)


def morir(f, t):
    """0,67 s en el original: se enciende, y se deshace en motas que suben (poder_isis.gd)."""
    k, s = pasa_(t, (0, 0), (.35, 1)), pasa_(t, (.18, 0), (.85, 1.05))
    return {"cadera": ((-8 * k, 0, 0), (0, 0, .30 * f)), "pecho": (-9 * k, 0, 0), "cabeza": (-14 * k, 0, 0), LUZ: ((0, 0, 0), (2.4 * pasa_(t, (0, 0), (.16, 1), (.5, .7), (1, .7)), 0, s))} \
        | alas(3 + 26 * k, 2 + 12 * k, 1 + 14 * k, 6 * k, 10 * k, -5 * k) | brazos(0, 0, 40 * k, 0) | cuelga(f, k) | piernas(0, 0) | {f"parpado_{l}": (PARPADO * (DESCANSO + (1 - DESCANSO) * k), 0, 0) for l in "id"}


def _tapar(q, hueco):
    """Lo que quedó sin pintar entre dibujo y dibujo toma el color de lo que tiene al lado. Era gris, y de lejos, en los mapas chicos, se metía: agrisaba el flequillo y dejaba un hilo
    claro en el borde de cada fila de plumas."""
    pisos, w = [], (~hueco).astype(np.float32)[..., None]
    a = q * w
    while len(a) > 4:
        pisos.append((a, w))
        n = len(a) // 2
        a, w = (x.reshape(n, 2, n, 2, -1).sum((1, 3)) for x in (a, w))
        k = np.maximum(w, 1)
        a, w = a / k, w / k
    r = a / np.maximum(w, 1e-6)
    for a, w in pisos[::-1]:
        r = a + r.repeat(2, 0).repeat(2, 1) * (1 - w)
    return np.where(hueco[..., None], r, q)


def achicar_mapas():
    """Todo se pinta al doble. El color queda grande, que es donde están las barbas, el kohl y las hebras; el relieve, la rugosidad y el recorte van a la mitad. El recorte de las
    plumas y las gotas lleva el borde blando: tajante, la placa lo guarda en cuadraditos de cuatro y quedaba dentado. El del pelo no, que es más fino que eso."""
    hueco = None
    for que in ("orm", "color", "normal", "propio"):
        ruta = C.T.RAIZ / f".sk/unidades/isis_{que}.png"
        im = C.bpy.data.images.load(str(ruta))
        im.colorspace_settings.name, im.alpha_mode = "Non-Color", "CHANNEL_PACKED"
        n = im.size[0]
        q = np.empty(n * n * 4, np.float32)
        im.pixels.foreach_get(q)
        q = q.reshape(n, n, 4)
        if que == "orm":
            hueco = np.abs(q[..., :3] - A(1, .8, 0)).max(-1) < .003
            print(f"   sin pintar: {hueco.mean():.0%} del mapa")
        q = _tapar(q, hueco)
        if que == "propio":
            a = M.difuminar(q[..., 3:], 1)[..., 0]
            q[..., 3] = np.where(np.abs(q[..., 2] - .4) < .1, q[..., 3], np.clip(a - .08, 0, 1))
        if n > 2048 and que != "color":
            q = q.reshape(n // 2, 2, n // 2, 2, 4).mean((1, 3))
        if que == "normal":
            q[..., :3] = unidad(q[..., :3] * 2 - 1) * .5 + .5
        C.lienzo.png(ruta, (q if que in ("propio", "color") else q[..., :3])[::-1])
        C.bpy.data.images.remove(im)


def choques(e, movs):
    """En cada cuadro de cada movimiento, cuántos triángulos de los pies cruzan la falda. Tiene que dar cero: un pie que asomaba por la tela se veía mal hecho."""
    piel, ves = next(p for p in e.partes if p.nombre == "piel"), next(p for p in e.partes if p.nombre == "vestido")
    pie = piel.T[piel.V[piel.T][..., 2].max(1) < -.60]
    r = {}

    def pone(p, G):
        t = sum(np.broadcast_to(w, len(p.V)) for w in p.pesos.values())
        return sum((np.broadcast_to(w, len(p.V)) / np.maximum(t, 1e-9))[:, None] * (p.V @ G[h][0].T + G[h][1]) for h, w in p.pesos.items() if h in G)
    for n, (dura, f) in movs.items():
        r[n] = []
        for i in range(round(dura * 30) + 1):
            m, G = f(i / round(dura * 30), i / 30), {}
            for h, (c, padre) in HUESOS.items():
                q, va = C.T._pose(m.get(h))
                q, va, c = np.array(q.to_matrix()), np.array(va), A(*c)
                R0, t0 = G[padre] if padre else (np.eye(3), np.zeros(3))
                G[h] = (R0 @ q, R0 @ (c + va - q @ c) + t0)
            a, b = (BVHTree.FromPolygons(pone(p, G).tolist(), T.tolist()) for p, T in ((piel, pie), (ves, ves.T)))
            k = len(a.overlap(b))
            if k:
                r[n].append((round(i / 30, 2), k))
        print(f"   pies contra falda, {n}: {len(r[n])} cuadros con cruces", r[n][:12], flush=True)
    return r


if __name__ == "__main__":
    e = armar()
    MOVS = {"quieto-loop": (4.0, quieto), "caminar-loop": (.8, caminar), "atacar_1": (1.2, atacar), "morir": (1.0, morir)}
    choques(e, MOVS)
    pelo_contra_vincha(e, e.vincha_)
    print("   el disco, en el juego:", (corona(SOL) * [1, 1, 1])[[0, 2, 1]].round(3) * [1, 1, -1], "; las manos:", *[hueso_en(f"mayo1_{l}")[[0, 2, 1]].round(3) * [1, 1, -1] for l in "di"])
    for n in dict.fromkeys(p.nombre for p in e.partes):
        print("  ", n, *[sum(len(p.T) for p in e.partes if p.nombre == n and p.hasta >= k >= getattr(p, "desde", 0)) for k in (0, 1, 2)])
    print("   total", *[sum(len(p.T) for p in e.partes if p.hasta >= k >= getattr(p, "desde", 0)) for k in (0, 1, 2)], flush=True)
    if os.environ.get("CUENTA"):
        raise SystemExit
    e.sacar(HUESOS, MOVS, paso=2.0, sombreador="isis", topes=TOPES)
    tres = C.T.SALIDA / "isis.tres"
    tres.write_text(tres.read_text().replace("dios_sombra", "isis_sombra"))
    achicar_mapas()
    IL.pintar(C.lienzo.SALIDA / "isis_luz_color.png")
