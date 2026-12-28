"""El sauroid: un lagarto parado, con hocico de cocodrilo, cresta de púas de la frente a la espalda, cola gruesa que se levanta por atrás y patas de tres dedos. De su lámina de 1997:
el vientre blanquecino, el lomo verde, la soga con la tira rayada a la cintura, el hacha de media luna y el escudo ovalado de metal batido. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import criatura as K
import cuerpo
import esqueleto as E
import malla as M
import nativo as N
import prendas
from ritmo import Ritmo, curva as ritmo
from criatura import cono, curva, elipsoide, rgb, suave, tubo, unidad
from pose import CAB, Pose, giro, mezcla_rot

X, Y, Z = np.eye(3)
b = K.Bicho("sauroid", escala=1.27)
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
FICHA = dict(nombre="sauroid", origen=dict(caucasian=1), edad=.55, musculo=1.0, peso=.50, proporciones=.8, rasgos={"torso-vshape-incr": .8, **dos("upperarm-muscle-incr", .8)})

# ---------------------------------------------------------------- el tronco, los brazos y las piernas salen de un hombre fornido, con otras proporciones
c = cuerpo.hacer(FICHA)
h = c.malla
H = {n: i for i, n in enumerate(cuerpo.NOMBRES)}
V, W = h["V"].copy(), h["W"]
de = lambda *q: sum(W[:, H[f"{x}_{l}"]] for x in q for l in "di")
V += h["N"] * (.0085 * de("clavicula", "brazo") + .0065 * de("antebrazo") + .006 * (W[:, H["pecho"]] + W[:, H["columna"]] + W[:, H["cadera"]]) + .020 * de("muslo") * suave(.27, .40, V[:, 2]) * suave(.56, .46, V[:, 2]) - .002 * de("pierna"))[:, None]
for l, s in (("d", 1), ("i", -1)):
    w = sum(W[:, H[f"{q}_{l}"]] for q in ("mano", "dedos", "yemas", "pulgar"))
    V += (V - E.MANGO * [s, 1, 1]) * (.32 * w)[:, None]
h = dict(h, V=V)
queda = ~np.isin(h["region"], [cuerpo.REGIONES.index(r) for r in ("cabeza", "pie")]) & ~((h["region"] == cuerpo.REGIONES.index("cuello")) & (V[h["T"]].mean(1)[:, 2] > .85)) & (V[h["T"]].mean(1)[:, 2] > .045)
piezas = [prendas.tapar(M.quedan({k: h[k] for k in ("V", "T", "UV", "W")}, queda))]

# el cuello y la cabeza
piezas.append(tubo([(0, .010, .74), (0, .014, .80), (0, .012, .85), (0, -.002, .90), (0, -.022, .95), (0, -.034, 1.00), (0, -.040, 1.03)], [(.070, .056), (.078, .066), (.068, .066), (.055, .060), (.049, .056), (.045, .046), (.030, .026)], 32, (0, 1, 0)))
yc = np.array([.045, .030, .000, -.035, -.070, -.105, -.140, -.180, -.220, -.255, -.280, -.290])
craneo = np.stack([0 * yc, yc, curva(-yc, (-.045, 1.012), (0, 1.022), (.07, 1.020), (.105, 1.008), (.14, .996), (.18, .986), (.22, .979), (.255, .977), (.290, .974))], 1)
ancho = curva(-yc, (-.045, .014), (-.03, .032), (0, .048), (.035, .055), (.07, .053), (.105, .043), (.14, .035), (.18, .029), (.22, .026), (.255, .0285), (.280, .022), (.290, .010))
alto = curva(-yc, (-.045, .012), (-.03, .028), (0, .040), (.035, .043), (.07, .038), (.105, .029), (.14, .0215), (.18, .0175), (.22, .0160), (.255, .0175), (.280, .0135), (.290, .006))
piezas.append(tubo(craneo, np.stack([ancho, alto], 1), 32, (0, 0, 1), exp=2.5))
BISAGRA, MENTON = np.array([0, -.040, .980]), np.array([0, -.268, .918])
t = np.linspace(0, 1, 9)
quijada = BISAGRA + (MENTON - BISAGRA) * t[:, None] + np.array([0, 0, -.010]) * np.sin(np.pi * t)[:, None]
piezas.append(tubo(quijada, np.stack([curva(t, (0, .040), (.25, .046), (.5, .034), (.8, .024), (.95, .0225), (1, .012)), curva(t, (0, .024), (.25, .021), (.5, .0150), (.8, .0115), (1, .007))], 1), 24, (0, 0, 1), exp=2.4))
OJO = np.array([.0405, -.078, 1.0385])
for s in (-1, 1):
    f = np.array([s, 1, 1])
    piezas += [elipsoide(OJO * f + [-.004 * s, .004, -.003], (.0165, .021, .0165), None, 14),
               tubo([OJO * f + d for d in ([-.012 * s, -.028, -.002], [.002 * s, -.014, .0125], [.004 * s, .006, .0155], [.000 * s, .030, .009])], [.0050, .0068, .0072, .0040], 9),      # la ceja
               elipsoide((.0135 * s, -.262, .9945), (.0105, .0130, .0085), None, 12),                                              # las narices
               tubo([(.050 * s, -.030, .992), (.054 * s, -.004, .984), (.046 * s, .020, .975)], [.014, .022, .012], 12),             # el músculo de la quijada
               tubo([(.012 * s, -.090, 1.0385), (.014 * s, -.150, 1.0145), (.012 * s, -.215, .9955)], [.004, .0055, .004], 8)]     # los dos cantos del hocico

# la cola: una línea que sale de la cadera
LARGO = 1.22
fino = np.linspace(0, LARGO, 123)
radio = lambda s: curva(s, (0, .088), (.12, .078), (.30, .062), (.60, .043), (.90, .024), (LARGO, .005))
TETA0 = 62 + 30 * suave(.0, .5, fino)


def cola(teta, fi, desde):
    te, f = np.radians(teta), np.radians(fi)
    t = np.stack([-np.sin(f) * np.sin(te), np.cos(f) * np.sin(te), -np.cos(te)], 1)
    return desde + np.concatenate([[[0, 0, 0]], np.cumsum((t[1:] + t[:-1]) / 2 * np.diff(fino)[:, None], 0)])


NACE = np.array([0, .015, .575])
P0 = cola(TETA0, fino * 0, NACE)
NUDOS = np.array([0, .10, .20, .32, .45, .59, .74, .90, 1.06])
iN = np.searchsorted(fino, NUDOS - 1e-9)
COLA = [f"cola_{i}" for i in range(len(NUDOS))]
piezas.append(tubo(P0, np.stack([radio(fino) * .92, radio(fino) * 1.06], 1), 32, np.stack([0 * fino, np.cos(np.radians(TETA0)), np.sin(np.radians(TETA0))], 1)))
piezas.append(elipsoide((0, -.012, .520), (.072, .070, .060), None, 18))

# las patas: tres dedos adelante, uno atrás, y el talón
GARRAS = []
for l, s in (("d", -1), ("i", 1)):
    tob = CAB[f"pie_{l}"]
    piezas += [tubo([tob + [0, .008, .085], tob + [0, .004, .030], tob + [0, -.012, .000], tob + [0, -.050, -.014], tob + [0, -.085, -.022]], [(.027, .029), (.028, .031), (.036, .028), (.044, .022), (.040, .017)], 20, (0, 1, .3)),
               elipsoide(tob + [0, .030, -.019], (.021, .026, .021), None, 12)]
    for a, lar, r in ((-24, .105, .0150), (0, .122, .0165), (24, .105, .0150), (66, .062, .0115)):
        d = giro(Z, a if s > 0 else a) @ np.array([0, -1, 0]) if a != 66 else np.array([-s * .75, -.66, 0])
        o = tob + [0, -.070, -.018]
        if a == 66:
            o = tob + [-s * .022, -.030, -.020]
        d = unidad(d)
        nud = o + d * lar * .55 + [0, 0, .006]
        fin = o + d * lar + [0, 0, -.006]
        piezas.append(tubo([o, o + d * lar * .28 + [0, 0, .004], nud, fin - d * .012 + [0, 0, .002], fin], [r * 1.05, r, r * 1.12, r * .86, r * .45], 12))
        GARRAS.append((fin - d * .010, d, r * .78, l))
fina = b.esculpir(piezas, .0038, 4)

# ---------------------------------------------------------------- lo duro
_af = N.Arbol(fina["V"], fina["T"])


def a_la_piel(p):
    t, w = _af.cercanos(np.array([p], float))
    return w[0] @ fina["V"][fina["T"][t[0]]]


for s in (-1, 1):
    f = np.array([s, 1, 1])
    b.sumar(elipsoide(OJO * f + [.0055 * s, -.002, .0005], (.0115, .0125, .0115), None, 10), 4, {"craneo": 1}, 2.2, tris=(1, .5, 0))
    # dientes: los de arriba para abajo, por afuera del labio, y los de abajo entre medio
    for i, y in enumerate((-.092, -.116, -.140, -.164, -.188, -.212, -.236, -.258)):
        w = np.interp(-y, -yc, ancho) * .90
        z = np.interp(-y, -yc, craneo[:, 2]) - np.interp(-y, -yc, alto) * .55
        l = (.019, .015, .024, .015, .018, .014, .026, .020)[i]
        b.sumar(cono((w * s, y, z), (w * s * 1.02, y - .003, z - l), .0043, (.002 * s, 0, 0), 2, 4), 3, {"craneo": 1}, 1.4, tris=(1, .5, 0))
    for i, k in enumerate((.42, .56, .70, .84, .95)):
        q = quijada[0] + (quijada[-1] - quijada[0]) * k
        w = np.interp(k, t, [.040, .045, .046, .040, .034, .029, .026, .0235, .012]) * .84
        b.sumar(cono((w * s, q[1], q[2] + .006), (w * s, q[1] - .002, q[2] + .006 + (.015, .013, .019, .014, .022)[i]), .0040, (0, 0, 0), 2, 4), 3, {"mandibula": 1}, 1.4, tris=(1, .5, 0))
# la cresta: púas chatas, echadas para atrás, de la frente a la espalda; en la cola, más bajas
for i, (y, z, al, hu) in enumerate(((-.040, 1.066, .040, "craneo"), (.004, 1.066, .062, "craneo"), (.040, 1.030, .080, "craneo"), (.052, .975, .088, "cabeza"), (.066, .925, .086, "cuello"), (.080, .870, .080, "pecho"), (.092, .810, .070, "pecho"),
                                    (.098, .750, .060, "pecho"), (.094, .690, .052, "columna"), (.088, .640, .044, "cadera"))):
    p = a_la_piel((0, y, z))
    d = unidad(np.array([0, .80, .58 - .05 * i])) if i else unidad(np.array([0, .75, .65]))
    b.sumar(cono(p - d * .012, p + d * al, .0155, (0, -.004, .010), 5, 6, .75, .38, (0, -.6, .8)), 1, {hu: 1}, tris=(1, .65, .42))
for i, s in enumerate((.10, .19, .28, .37, .46, .55, .64, .73, .82, .91, 1.0)):
    j = int(np.searchsorted(fino, s))
    te = np.radians(TETA0[j])
    n = np.array([0, np.cos(te), np.sin(te)])
    tg = np.array([0, np.sin(te), -np.cos(te)])
    p = P0[j] + n * radio(s) * 1.0
    a = .040 * (1 - .45 * s)
    k = int(np.clip(np.searchsorted(NUDOS, s + .02) - 1, 0, len(NUDOS) - 1))
    b.sumar(cono(p - n * .008, p + n * a * .8 + tg * a * .75, .0135 * (1 - .4 * s), n * .004, 3, 5, .75, .40, tg), 1, {COLA[k]: 1}, tris=(1, .65, .4 if i % 2 == 0 else 0))
for p, d, r, l in GARRAS:
    b.sumar(cono(p, p + d * .036 + [0, 0, -.009], r, (0, 0, .008), 4, 6, .8), 5, {f"punta_{l}": 1}, tris=(1, .6, .4))
for l, s in (("d", 1), ("i", -1)):
    nud, dm = CAB[f"dedos_{l}"], unidad(np.array(E.YEMA - E.NUDILLO) * [s, 1, 1])
    Q = h["V"][W[:, H[f"yemas_{l}"]] > .5]
    a = (Q - nud) @ (E.EJE_MANGO * [s, 1, 1])
    corte = np.linspace(a.min(), a.max(), 5)
    palma = E.PALMA * [s, 1, 1]
    pu = []
    for i in range(4):
        q = Q[(a >= corte[i]) & (a <= corte[i + 1])]
        pu.append((q[((q - nud) @ dm).argsort()[-14:]].mean(0), dm, f"yemas_{l}"))
    Q = h["V"][W[:, H[f"pulgar_{l}"]] > .6]
    dp = unidad((E.PULGAR_FIN - E.PULGAR) * [s, 1, 1])
    pu.append((Q[(Q @ dp).argsort()[-14:]].mean(0), dp, f"pulgar_{l}"))
    for p, d, hu in pu:
        b.sumar(cono(p - d * .010, p + d * .030 + palma * .010, .0078, -palma * .004, 4, 6, .8), 5, {hu: 1}, tris=(1, .6, 0))

# la soga y la tira rayada
an = np.linspace(0, 2 * np.pi, 29)
aro = []
for a in an[:-1]:
    d = np.array([np.sin(a), -np.cos(a), 0])
    z = .592 + .012 * np.cos(a) * -1
    r = _af.ray_cast([0, .005, z], d.tolist())[0]
    aro.append(np.array(r) + d * .004)
aro = np.array(aro + aro[:1])
b.sumar(tubo(aro, [.0105] * len(aro), 7, (0, 0, 1), (False, False)), 6, lambda P: pesos(P), .9, tris=(1, .5, .3))
frente = aro[0]
tz = np.linspace(0, 1, 9)
tira = np.stack([0 * tz, frente[1] - .010 - .030 * np.sin(np.pi * tz * .55), frente[2] + .012 - .310 * tz], 1)


def de_la_tira(P):
    k = suave(.57, .47, P[:, 2])
    baja = suave(.45, .30, P[:, 2]) * .25
    return np.stack([1 - k + k * baja, k * (1 - baja) * .5, k * (1 - baja) * .5], 1)


_TIRA = tubo(tira, np.stack([curva(tz, (0, .034), (.3, .041), (.8, .030), (1, .004)), .006 + 0 * tz], 1), 10, (0, -1, 0), exp=2.6)

# el hacha y el escudo, cada uno en su origen
O = E.ORIGEN["espada"]
b.sumar(tubo([O + [0, 0, z] for z in np.linspace(-.50, .50, 8)], [.0135] * 8, 7, (0, 1, 0)), 7, {"espada": 1}, .55, tris=(1, .5, .35), suelta=True)
fi = [(.215 + .020 * (1 - (2 * k - 1) ** 2) - .035 * abs(2 * k - 1) ** 3, .165 + .330 * k) for k in np.linspace(0, 1, 11)]
hacha = [(.040, .305), (.075, .290), (.115, .258), (.150, .215)] + fi + [(.150, .445), (.115, .402), (.075, .370), (.040, .355)]
b.sumar(K.hoja(hacha, .0105, O, (.115, .330)), 8, {"espada": 1}, 1.0, tris=(1, 1, .75), suelta=True)
b.sumar(tubo([O + [x, 0, .330] for x in (-.040, -.030, .000, .030, .062)], [(.012, .018), (.017, .024), (.021, .027), (.017, .026), (.010, .026)], 8, (0, 0, 1), exp=3), 8, {"espada": 1}, .9, tris=(1, .6, .5), suelta=True)
Oe = E.ORIGEN["escudo"]
esc = elipsoide((0, 0, 0), (1, 1, 1), None, 17)
VV = esc["V"]
esc["V"] = np.stack([VV[:, 0] * .150, np.where(VV[:, 1] < 0, VV[:, 1] * .052, VV[:, 1] * .010), VV[:, 2] * .205], 1) + Oe + [0, .022, 0]
b.sumar(esc, 9, {"escudo": 1}, .85, tris=(1, .55, .50), suelta=True)
ab = np.linspace(0, 2 * np.pi, 25)
b.sumar(tubo(np.stack([.147 * np.cos(ab), 0 * ab + .020, .202 * np.sin(ab)], 1) + Oe, [.0085] * 25, 6, (0, 1, 0), (False, False)), 8, {"escudo": 1}, .7, tris=(1, .5, 0), suelta=True)

# ---------------------------------------------------------------- quién mueve a quién
HOMBRE = ["cadera", "columna", "pecho", "cuello", "cabeza", "falda_del_d", "falda_del_i"] + [f"{q}_{l}" for l in "di" for q in ("clavicula", "brazo", "antebrazo", "mano", "dedos", "yemas", "pulgar", "muslo", "pierna", "pie", "punta")]
NUCA = np.array([0, -.020, 1.000])
HUESOS = {n: E.HUESOS[n][0] for n in HOMBRE} | {"craneo": NUCA, "mandibula": BISAGRA} | {n: P0[i] for n, i in zip(COLA, iN)} | {"espada": O, "escudo": Oe}
NOM = list(HUESOS)
I = {n: i for i, n in enumerate(NOM)}


def _pt(P):
    w = de_la_tira(P)
    r = np.zeros((len(P), len(NOM)))
    r[:, I["cadera"]], r[:, I["falda_del_d"]], r[:, I["falda_del_i"]] = w.T
    return r


b.sumar(_TIRA, 10, _pt, 1.1, tris=(1, .6, .5))
de_h = np.array([H.get(n, -1) for n in NOM])
kd = N.Arbol(np.concatenate([P0, P0 + [1e-5, 0, 0]]), np.stack([np.arange(len(fino) - 1), np.arange(1, len(fino)), np.arange(len(fino) - 1) + len(fino)], 1))


def donde(V):
    """En la cola: a qué distancia de donde nace, a qué ángulo del lomo, y a cuántos radios del eje."""
    t, w = kd.cercanos(V)
    s = fino[np.minimum(t, len(fino) - 1)] + w[:, 1] * (fino[1] - fino[0])
    C = np.stack([np.interp(s, fino, P0[:, j]) for j in range(3)], 1)
    te = np.radians(np.interp(s, fino, TETA0))
    d = V - C
    return s, np.degrees(np.arctan2(d[:, 0], d[:, 1] * np.cos(te) + d[:, 2] * np.sin(te))), np.linalg.norm(d, axis=1) / radio(s)


def es_cola(P):
    s, _, r = donde(P)
    return suave(.07, .17, s) * suave(1.45, 1.20, r) * suave(.045, .085, P[:, 1])


def es_quijada(P):
    """Lo que queda por debajo de la boca."""
    k = (BISAGRA[1] - P[:, 1]) / (BISAGRA[1] - MENTON[1])
    boca = np.interp(-P[:, 1], [.040, .10, .29], [.978, .966, .944])
    return suave(-.0015, .0015, boca - P[:, 2]) * suave(.10, .22, k) * (P[:, 2] > .88)


def pesos(V):
    W_, _ = K.pesos_cercanos(h, V)
    r = np.where(de_h >= 0, W_[:, np.maximum(de_h, 0)], 0)
    for l in "di":                                       # el pie es nuevo
        s = -1 if l == "d" else 1
        k = (V[:, 0] * s > 0) & (V[:, 2] < .16)
        a = suave(.115, .045, V[:, 2])
        p = suave(-.066, -.098, V[:, 1])
        r[k] = 0
        r[k, I[f"pierna_{l}"]], r[k, I[f"pie_{l}"]], r[k, I[f"punta_{l}"]] = (1 - a)[k], (a * (1 - p))[k], (a * p)[k]
    # el cuello, largo: de los hombros al cráneo en cuatro huesos
    z = V[:, 2] - .25 * (V[:, 1] + .02) * (V[:, 1] > -.09)
    k = suave(.815, .850, z) * (np.abs(V[:, 0]) < .11)
    a, q, m = suave(.835, .885, z), suave(.89, .94, z), np.where(V[:, 1] < -.095, 1, suave(.955, 1.000, z))
    g = np.zeros_like(r)
    g[:, I["pecho"]], g[:, I["cuello"]], g[:, I["cabeza"]], g[:, I["craneo"]] = (1 - a) * (1 - q) * (1 - m), a * (1 - q) * (1 - m), q * (1 - m), m
    r = r * (1 - k)[:, None] + g * k[:, None]
    j = es_quijada(V)
    r *= (1 - j)[:, None]
    r[:, I["mandibula"]] += j
    s, _, _ = donde(V)
    k = es_cola(V)
    j = np.clip(np.searchsorted(NUDOS, s, side="right") - 1, 0, len(NUDOS) - 2)
    t = np.clip((s - NUDOS[j]) / (NUDOS[j + 1] - NUDOS[j]), 0, 1)
    f = np.arange(len(V))
    q = np.zeros((len(V), len(NUDOS)))
    q[f, j], q[f, j + 1] = 1 - t, t
    r *= (1 - k)[:, None]
    r[:, I["cola_0"]:I["cola_0"] + len(NUDOS)] += q * k[:, None]
    return r / np.maximum(r.sum(1, keepdims=True), 1e-9)


def isla(P, n):
    nom = np.array(NOM)[pesos(P).argmax(1)]
    es = lambda *k: np.isin(nom, k)
    g = 0 + (n[:, 1] > 0).astype(int)
    s, a, _ = donde(P)
    k = es(*COLA)
    g[k] = 10 + (P[k, 0] > 0) + 2 * (s[k] > .55)
    k = es("cuello", "cabeza", "craneo")
    g[k] = 20 + (P[k, 0] > 0)
    k = es("craneo", "mandibula") & (P[:, 1] < -.075)
    # adentro de la boca, el paladar y la lengua van aparte
    boca = np.interp(-P[:, 1], [.040, .10, .29], [.978, .966, .944])
    ar = P[:, 2] > boca
    g[k & ar] = np.where(n[k & ar, 2] < -.35, 24, 20 + (P[k & ar, 0] > 0))
    g[k & ~ar] = np.where(n[k & ~ar, 2] > .35, 25, 26)
    for i, l in enumerate("di"):
        sg = -1 if l == "d" else 1
        k = es(f"brazo_{l}", f"antebrazo_{l}", f"clavicula_{l}") & (P[:, 0] * sg > .105)
        g[k] = 40 + 10 * i + (n[k, 1] > 0)
        k = es(f"mano_{l}", f"dedos_{l}", f"yemas_{l}", f"pulgar_{l}")
        g[k] = 42 + 10 * i + (n[k] @ (E.PALMA * [-sg, 1, 1]) > 0)
        k = es(f"muslo_{l}", f"pierna_{l}") & (P[:, 2] < .50)
        g[k] = 44 + 10 * i + (n[k, 1] > 0)
        k = es(f"pie_{l}", f"punta_{l}")
        g[k] = 46 + 10 * i + (n[k, 2] < -.2)
    return g


def importa(V):
    r = 1 + 3.2 * suave(.93, .97, V[:, 2]) * (np.abs(V[:, 0]) < .09)
    r = np.maximum(r, 1 + 2.6 * suave(.255, .285, np.abs(V[:, 0])) * (V[:, 2] > .4))
    r = np.maximum(r, 1 + 1.6 * suave(.09, .05, V[:, 2]) * (V[:, 1] < .06))
    return np.maximum(r, 1 + .4 * suave(.105, .135, np.abs(V[:, 0])))


def detalle(P):
    r = np.ones(len(P))
    r[(P[:, 2] > .93) & (np.abs(P[:, 0]) < .1)] = 1.55
    boca = np.interp(-P[:, 1], [.040, .10, .29], [.978, .966, .944])
    r[(np.abs(P[:, 2] - boca) < .012) & (P[:, 1] < -.10) & (np.abs(P[:, 0]) < .018)] = .6
    return r


# ---------------------------------------------------------------- la piel
VERDE, OSCURO, OLIVA, BLANCO, GRIS = rgb(.42, .55, .09), rgb(.14, .20, .05), rgb(.56, .51, .11), rgb(.68, .645, .485), rgb(.40, .365, .275)


def pinta(L):
    az = np.random.default_rng(17)
    k = L.clase == 0
    P, n = L.P, L.N
    s, a, _ = donde(P)
    kc = es_cola(P) * k
    x = np.abs(P[:, 0])
    gran, med, chi = L.ruido(8, 3, 3), L.ruido(28, 4, 5), L.ruido(120, 3, 9)
    cab = suave(.985, 1.0, P[:, 2] - .25 * (P[:, 1] + .02) * (P[:, 1] > -.09)) * (x < .1)
    cab = np.where((P[:, 1] < -.085) & (P[:, 2] > .88) & (x < .1), 1, cab)
    lomo = np.where(kc > .5, suave(120, 40, np.abs(a) + 24 * (med - .5)), suave(-.35, .35, n[:, 1] + .35 * (gran - .5)))
    cuello = suave(.83, .87, P[:, 2]) * (x < .1) * (1 - cab)
    lomo = np.where(cuello > .5, suave(-.045, .005, P[:, 1] + .012 * (med - .5)), lomo)
    lomo = np.where(cab > .5, suave(.966, .990, P[:, 2] + .012 * (med - .5)), lomo)
    lejos_ = np.maximum(suave(.225, .275, x) * (P[:, 2] > .45), suave(.17, .07, P[:, 2]) * (P[:, 1] < .10))      # manos y pies, grises
    codo = suave(.150, .220, x) * (P[:, 2] > .45)
    # ------ dónde nace cada escama y para dónde se echa
    def tam(p):
        q = np.where(p[:, 2] < .50, .0185, .0190)
        q = np.where((p[:, 2] < .16) & (p[:, 1] < .08), .0115, q)
        ax = np.abs(p[:, 0])
        q = np.where((ax > .13) & (p[:, 2] > .45), curva(ax, (.13, .0190), (.24, .0145), (.29, .0095), (.40, .0080)), q)
        ce = (p[:, 1] < -.085) & (p[:, 2] > .88) & (ax < .1)
        q = np.where((p[:, 2] > .86) & (ax < .1), .0135, q)
        q = np.where(ce, .0098, q)
        q = np.where((p[:, 1] > .05) & (ax < .040) & (p[:, 2] > .30) & (p[:, 2] < .92), .0300, q)          # las placas del lomo
        return np.where((p[:, 1] > .26), np.interp(p[:, 1], (.26, 1.2), (.0200, .0085)), q)
    C, A, R = K.sembrar(L.fina, tam, 11)
    ax = np.abs(C[:, 0])
    va = np.zeros_like(C)
    va[:] = (0, 0, -1)
    q = (ax > .115) & (C[:, 2] > .45)
    va[q] = np.stack([np.sign(C[q, 0]) * .62, -.25 + 0 * C[q, 0], -.75 + 0 * C[q, 0]], 1)
    q = (C[:, 2] > .955) & (ax < .1)
    va[q] = (0, 1, 0)
    q = (C[:, 2] < .10) & (C[:, 1] < .02)
    va[q] = (0, -1, -.2)
    q = es_cola(C) > .5
    te = np.radians(np.interp(donde(C)[0], fino, TETA0))
    va[q] = np.stack([0 * te, np.sin(te), -np.cos(te)], 1)[q]
    D = unidad(va - A * (va * A).sum(1, keepdims=True))
    z = np.nonzero(k)[0]
    al, cual, la, lb = K.escamas(P[z], C, D, A, R * .86, largo=1.05)
    m_, o_ = az.random(len(C)), az.random(len(C))
    tono, tinte, alto, filo, lado, medida = (np.zeros(len(P)) for _ in range(6))
    tono[z], tinte[z], alto[z], filo[z], lado[z], medida[z] = m_[cual], o_[cual], al, np.clip(la, -1, 1), np.clip(lb, -1, 1), R[cual]
    # el vientre: placas anchas en hileras, desde la garganta
    vi = suave(.056, .046, x / np.interp(P[:, 2], (.50, .60, .75, .84, .95), (.80, 1.0, 1.0, .72, .52)) + .012 * (med - .5)) * suave(.05, -.30, n[:, 1]) * (P[:, 2] > .50) * suave(.965, .945, P[:, 2]) * (P[:, 1] < .02) * (P[:, 1] > -.15) * k * (1 - cab * (P[:, 1] < -.10))
    vc = suave(128, 140, np.abs(a) + 6 * (med - .5)) * kc
    fila = np.where(kc > .5, s, P[:, 2] + .16 * np.abs(P[:, 0]) ** 1.3 * 1.0 + .004 * (med - .5)) / .0265
    ff = np.where(kc > .5, fila % 1, 1 - fila % 1)
    fc = np.abs(np.abs(P[:, 0]) - .026 - .006 * np.sin(np.floor(fila) * 2.4)) / .0022        # una junta suave a cada lado del medio
    placa = suave(0, .14, ff) * suave(1.0, .90, ff) * (1 - .35 * ff) * (.55 + .45 * suave(.2, 1.4, fc))
    vientre = np.maximum(vi, vc)
    # ------ el relieve: escamas con quilla; en el lomo, placas
    quilla = suave(.34, .0, np.abs(lado)) * suave(-.9, .0, filo) * alto
    estria = L.ruido(260, 2, 77)
    gr = medida * (.17 + .12 * suave(.024, .029, medida))
    he = (alto + .22 * (1 - lado ** 2) * alto + .45 * quilla * lomo + .10 * (estria - .5) * alto) * gr
    arruga = np.abs(L.ruido(34, 4, 91, (1, 1, 2.2)) - .5) * 2            # pliegues del cuero
    L.h = np.where(k, np.where(vientre > .5, placa * .0036, he) + (chi - .5) * .0008 + suave(0, .35, arruga) * .0030 * (1 - .5 * lomo) + (med - .5) * .0020, 0)
    # ------ el color
    m = lambda x, y, q: x * (1 - q[:, None]) + y * q[:, None]
    col = m(OLIVA, VERDE, np.clip(suave(.25, .7, gran) + .7 * (tinte - .5), 0, 1))
    col = m(col, OSCURO, np.clip(.80 * lomo * suave(.30, .62, med + .25 * (tono - .5)) + .22 * lomo, 0, .92))
    palido = np.clip((1 - lomo) * (.35 + .55 * suave(.40, .65, L.ruido(16, 3, 61))) + .55 * codo * suave(.35, .60, med), 0, .85)
    col = m(col, BLANCO, palido * .78 * (1 - .5 * cab))
    col = m(col, GRIS, .72 * lejos_)
    col = m(col, BLANCO * .95, vientre * .90)
    # rayas atravesadas en la cola y las patas
    raya = suave(.55, .75, .5 + .5 * np.sin(2 * np.pi * s / .150) + .5 * (med - .5)) * lomo * (kc > .5)
    col = m(col, OSCURO * .8, .55 * raya)
    al_ = np.where(vientre > .5, placa, alto)
    col = col * (.55 + .62 * np.where(vientre > .5, .6, tono))[:, None] * (.80 + .40 * estria)[:, None]
    col = col * (.20 + .82 * al_ ** 1.2)[:, None] * (1 + .30 * quilla)[:, None]
    col = m(col, rgb(.27, .21, .13), np.clip(suave(.16, .0, P[:, 2]) * (.25 + .65 * med), 0, .7) * k)
    # la boca: negra y roja por dentro, y el labio oscuro
    boca = np.interp(-P[:, 1], [.040, .10, .29], [.978, .966, .944])
    adentro = (P[:, 1] < -.075) & (P[:, 1] > -.285) & (np.abs(P[:, 2] - boca) < .022) & (np.abs(n[:, 2]) > .35) & (np.where(P[:, 2] > boca, -n[:, 2], n[:, 2]) > .35) & (x < .042) & k
    col = np.where(adentro[:, None], rgb(.36, .10, .09) * (.5 + .7 * med)[:, None], col)
    L.h = np.where(adentro, (med - .5) * .003, L.h)
    labio = suave(.0085, .0045, np.abs(P[:, 2] - boca)) * (P[:, 1] < -.075) * (P[:, 2] > .88) * k * ~adentro
    col = m(col, rgb(.07, .06, .04), .8 * labio)
    for sg in (-1, 1):
        p = OJO * [sg, 1, 1] + [.006 * sg, -.002, 0]
        d = np.linalg.norm(P - p, axis=1)
        col = m(col, rgb(.05, .05, .03), .85 * suave(.026, .015, d) * k)
        d = np.linalg.norm(P - [.0150 * sg, -.2740, .9975], axis=1)
        col = m(col, rgb(.03, .02, .02), .95 * suave(.0068, .0042, d) * k)
        L.h -= .004 * suave(.0068, .0036, d) * k
    hueco = suave(.80, .25, L.ao)
    col = col * (1 - .50 * hueco[:, None] * np.array([1, .95, 1.1]))
    L.color = np.where(k[:, None], col, L.color)
    L.rug = np.where(k, np.clip(np.where(adentro, .25, .60 - .22 * al_ + .20 * (chi - .5) + .12 * (1 - tono)), .15, .95), L.rug)
    # ------ lo duro
    v = L.ruido(60, 4, 21)
    for cl, claro, oscur, rug in ((1, rgb(.44, .43, .32), rgb(.10, .11, .07), .55), (3, rgb(.86, .80, .62), rgb(.55, .42, .24), .3), (5, rgb(.27, .22, .16), rgb(.06, .05, .04), .35)):
        q = L.clase == cl
        t = np.clip(v[q] * 1.5 - .3, 0, 1)[:, None]
        L.color[q], L.rug[q], L.h[q] = claro * t + oscur * (1 - t), rug, (v[q] - .5) * .003
    for sg in (-1, 1):
        p = OJO * [sg, 1, 1] + [.0055 * sg, -.002, .0005]
        q = (L.clase == 4) & (np.linalg.norm(P - p, axis=1) < .03)
        eje = unidad(np.array([.86 * sg, -.46, .12]))
        d = unidad(P[q] - p)
        ang = np.degrees(np.arccos(np.clip(d @ eje, -1, 1)))
        cos_ = d @ unidad(np.cross(eje, Z))
        c_ = np.where((ang < 52)[:, None], m(np.tile(rgb(.93, .78, .16), (len(d), 1)), np.tile(rgb(.80, .36, .05), (len(d), 1)), suave(18, 52, ang)), rgb(.10, .09, .05))
        L.color[q] = np.where((np.abs(cos_) < .13 * np.sqrt(np.clip(1 - (ang / 46) ** 2, 0, 1)))[:, None], rgb(.015, .015, .01), c_)
        L.rug[q] = .08
    q = L.clase == 6                                       # la soga, torcida
    an = np.arctan2(P[q, 0], -P[q, 1])
    f = np.sin(an * 46 + 500 * (P[q, 2] - .592))
    L.color[q], L.h[q], L.rug[q] = rgb(.27, .17, .10) * (.75 + .35 * f + .3 * (v[q] - .5))[:, None], .0014 * f, .85
    q = L.clase == 7
    v2 = L.ruido(90, 4, 31, (1, 1, .08))
    L.color[q], L.h[q], L.rug[q] = rgb(.33, .245, .155) * (.40 + 1.0 * v2[q])[:, None], (v2[q] - .5) * .004, .72
    v3 = L.ruido(55, 5, 41)
    for cl, claro, golpes in ((8, rgb(.60, .59, .56), .0010), (9, rgb(.56, .545, .51), .0060)):
        q = L.clase == cl
        g = L.ruido(34, 2, 71)[q]
        L.color[q] = claro * (.66 + .5 * v3[q])[:, None]
        L.color[q] = np.where((v3[q] < .36)[:, None], L.color[q] * .70 + rgb(.38, .24, .14) * .18, L.color[q])
        L.rug[q], L.metal[q], L.h[q] = .32 + .26 * v3[q], .46, (g - .5) * golpes + (v3[q] - .5) * .0008
    q = (L.clase == 8) & (P[:, 0] - O[0] > .150) & (P[:, 0] < 0)                    # el filo, afilado
    L.color[q] = m(L.color[q], np.tile(rgb(.76, .75, .72), (q.sum(), 1)), suave(.185, .205, P[q, 0] - O[0]) * .7)
    q = L.clase == 10                                      # la tira de cuero, rayada
    f = ((tira[0, 2] - P[q, 2]) / .0360) % 1
    r_ = suave(.0, .06, f) * suave(.52, .46, f)
    L.color[q] = m(np.tile(rgb(.16, .09, .055), (q.sum(), 1)), np.tile(rgb(.47, .31, .19), (q.sum(), 1)), r_) * (.65 + .7 * v[q])[:, None]
    L.h[q], L.rug[q] = .0016 * r_ + (v[q] - .5) * .002, .78


# ---------------------------------------------------------------- los movimientos
s_ = fino
QUIETA = 62 + 34 * suave(0, .30, s_) + 42 * suave(.45, LARGO, s_)
TUERCE = 78 * suave(.08, .62, s_) - 150 * suave(.60, LARGO, s_)      # sale para un costado y la punta vuelve: derecha, de frente parecía un palo clavado en la espalda
onda = lambda f, k=0.0: np.sin(2 * np.pi * (f + k))


def armar(pos, cadera, columna, pecho, mira, pies, hacha, escudo, col=(QUIETA, 0 * s_), boca=0, tumbado=0.0, cuello=0, suelta=None, filo=(-.35, -.9, -.2), rodilla=(.45, -1, .15)):
    """pies = {lado: (x, y, alto, alza, giro)}; hacha = (dónde va el puño en el pecho, codo, hacia dónde la hoja); escudo = (dónde, hacia dónde mira, qué queda arriba): el lugar, en el pecho."""
    p = Pose()
    p.tronco(pos, cadera, columna, pecho, mira, .85)
    for l, (x, y, al, alza, gi) in pies.items():
        p.pierna(l, (x, y, al), alza, gi, rodilla=(rodilla[0] * (-1 if l == "d" else 1), *rodilla[1:]), punta=-min(max(alza, 0), 50))
    p.faldas(acostado=tumbado)
    if tumbado > 0:                                      # de costado, la cuenta de para dónde cuelga da vueltas: acompaña a la cadera
        for n in ("falda_del_d", "falda_del_i", "falda_tra_d", "falda_tra_i"):
            p.hijo(n, R_abs=mezcla_rot(p.R[n], p.R["cadera"], min(tumbado / .35, 1.0)))
    en = lambda q: p.punto("pecho", q)
    p.hombro("d", 5), p.hombro("i", 5)
    q, codo, hoja = hacha
    p.brazo_mango("d", en(q), codo, unidad(np.array(hoja, float)))
    p.espada_en_mano(inclina=0)
    z = p.R["espada"][:, 2]                              # el mango es redondo: el filo mira para donde va el golpe
    x = unidad(np.array(filo, float) - z * (np.array(filo, float) @ z))
    p.R["espada"] = np.stack([x, np.cross(z, x), z], 1)
    p.escudo(en(escudo[0]), escudo[1], escudo[2])
    p.brazo_escudo()
    p.cerrar()
    r = K.de_pose(p, HOMBRE + ["espada", "escudo"])
    Rc = p.R["cabeza"] @ giro(X, cuello)
    rc = K.matriz(Rc, NUCA, p.punto("cabeza", NUCA))
    r["craneo"] = rc
    r["mandibula"] = K.matriz(Rc @ giro(X, boca), BISAGRA, (rc @ np.append(BISAGRA, 1))[:3])
    yaw = np.degrees(np.arctan2(p.R["cadera"][1, 0], p.R["cadera"][0, 0]))
    te, fi = col[0], col[1] + TUERCE * (1 - tumbado) + yaw * suave(.6, .0, s_)
    A = cola(te, fi, p.punto("cadera", NACE))
    alza = np.maximum(radio(s_) * .95 - A[:, 2], 0)                  # no se mete en el suelo
    A[:, 2] += alza
    for n, i in zip(COLA, iN):
        R = giro(Z, fi[i]) @ giro(X, te[i] - TETA0[i])
        r[n] = K.matriz(R, P0[i], A[i])
    if suelta is not None:
        for n, (R, lugar, k) in suelta.items():
            D, o = r[n], HUESOS[n]
            r[n] = K.matriz(mezcla_rot(D[:3, :3], R, k), o, (D[:3, :3] @ o + D[:3, 3]) * (1 - k) + np.array(lugar) * k + [0, 0, .12 * np.sin(np.pi * k)])
    return r


AGACHA = -.052
PIES = {"d": (-.125, -.050, 0, 0, -16), "i": (.125, .055, 0, 0, 18)}
HACHA_Q = ((-.215, -.150, .625), (-.7, .75, -.4), (-.10, -.55, .82))
ESCUDO_Q = ((.235, -.155, .700), (.50, -.86, .10), (.30, .10, .95))


def quieto(f, t):
    r = onda(2 * f)
    te = QUIETA + 4 * onda(f) * suave(.1, .6, s_)
    fi = 20 * suave(.1, LARGO, s_) * onda(f, .1) + 26 * suave(.45, LARGO, s_) * np.sin(2 * np.pi * 2 * f - 3.0 * s_)
    q = np.array(HACHA_Q[0]) + [0, 0, .004 * r]
    e = np.array(ESCUDO_Q[0]) + [0, -.004 * r, .005 * r]
    return armar((.008 * onda(f), .012, AGACHA + .004 * r), (17, 4 * onda(f, .2), 2 * onda(f)), (5 - 1.2 * r, 0, 0), (4 - 2 * r, 3 * onda(f, .3), 0), (4 + 2 * onda(f, .4), 20 * onda(f, .15), 3 * onda(f, .1)),
                 PIES, (q, HACHA_Q[1], (-.10, -.55 + .03 * onda(f), .82)), (e, *ESCUDO_Q[1:]), (te, fi), boca=2 + 6 * suave(.4, 1, onda(f, -.2)), cuello=3 * onda(f, .6))


PASO = .84


def _pie(f):
    """El pie en su ciclo: apoyado, retrocede lo que avanza el cuerpo; después se levanta con la punta caída y vuelve."""
    f %= 1
    ap = .60
    largo = PASO * ap
    if f < ap:
        k = f / ap
        return largo * (k - .5), 0.0, 38 * suave(.70, 1, k) - 12 * suave(.12, 0, k)
    k = (f - ap) / (1 - ap)
    e = k * k * (3 - 2 * k)
    return largo * (.5 - e), .105 * np.sin(np.pi * k) ** 1.1, 38 + 14 * np.sin(np.pi * k) - 50 * suave(.25, 1, k)


def caminar(f, t):
    pies = {}
    for l, s, k in (("d", -1, 0), ("i", 1, .5)):
        y, al, alza = _pie(f + k)
        pies[l] = (s * .088, y - .012, al, alza, s * 9)
    a, cc = onda(f, .06), onda(f, .31)
    baja = -.060 + .016 * np.cos(4 * np.pi * (f + .05)) * -1
    te = QUIETA + 5 * onda(2 * f, .1) * suave(0, .5, s_)
    fi = 30 * suave(0, .9, s_) * np.sin(2 * np.pi * f - 4.0 * s_ + .6)
    q = np.array(HACHA_Q[0]) + [0, -.040 * a, .020 * a]
    e = np.array(ESCUDO_Q[0]) + [0, .035 * a, 0]
    return armar((-.018 * a, 0, baja), (25 + 2 * onda(2 * f), 9 * a, 4 * a), (6, -5 * a, -2 * a), (5, -11 * a, -2 * a), (0, 0, 2 * a), pies, (q, HACHA_Q[1], (-.12, -.72 - .10 * a, .62 - .20 * a)),
                 (e, *ESCUDO_Q[1:]), (te, fi), boca=5, cuello=2 + 3 * onda(2 * f, .3))


# ---------------------------------------------------------------- la pelea, como en 1997
PEGA = .50
DURA = 23 / 30                                           # la simulación vuelve a atacar a los 0,75 s
ALTA = 70 + 62 * suave(0, .34, s_) + 74 * suave(.36, LARGO, s_)      # la cola al cargar: enroscada para arriba, detrás de la cabeza
BAJA = 82 + 6 * suave(0, .4, s_) + 26 * suave(.70, LARGO, s_)        # y con el hachazo: tendida para atrás, casi al ras


def _cola(t, *k, tarde=.085):
    """k: cuándo va alta (1), en guardia (0) o tendida (-1). La punta llega después que la base. De perfil tiene que leerse, así que pelea menos torcida que andando."""
    u = np.array([ritmo(max(t - tarde * x, 0.0), k) for x in s_])
    return QUIETA + (ALTA - QUIETA) * np.maximum(u, 0) + (QUIETA - BAJA) * np.minimum(u, 0), u


def guardia(f, t):
    """Agachado sobre las dos patas, el escudo adelante y el hacha lista; la cola barre despacio."""
    r = onda(f)
    te = QUIETA + 5 * onda(f, .1) * suave(.1, .6, s_)
    fi = -.45 * TUERCE + 13 * suave(.1, LARGO, s_) * np.sin(2 * np.pi * f - 2.4 * s_)
    q, e = np.array(HACHA_Q[0]) + [0, .004 * r, .007 * onda(f, -.1)], np.array(ESCUDO_Q[0]) + [0, -.005 * r, .006 * onda(f, .1)]
    return armar((.010 * r, .014 + .010 * onda(f, .25), AGACHA - .022 + .006 * r), (20 + 1.5 * r, -10 + 1.5 * onda(f, .1), 0), (6 - r, -4, 0), (5 - r, -6, 0), (3 + r, 3 * onda(f, .3), 0), PIES_P,
                 (q, HACHA_Q[1], (-.10, -.55 + .04 * onda(f, -.12), .82)), (e, *ESCUDO_Q[1:]), (te, fi), boca=5 + 4 * r, cuello=2 * onda(f, -.1))


PIES_P = {"d": (-.135, .040, 0, 0, -20), "i": (.125, -.055, 0, 0, 14)}


def _pelea(t, pos, inclina, tuerce, mira, d, i, q, hoja, filo, e, col, boca, cuello=0, ladea=0.0, codo=HACHA_Q[1], cara=ESCUDO_Q[1], alto=ESCUDO_Q[2], fi=None):
    """d, i: lo que cada pie se corre de su lugar (x, y, alto, cuánto levanta el talón)."""
    pies = {l: tuple(np.array(PIES_P[l]) + [*c, 0]) for l, c in (("d", d), ("i", i))}
    te, u = col
    return armar(pos, (inclina * .42, tuerce * .34, ladea * .5), (inclina * .28, tuerce * .30, ladea * .25), (inclina * .30, tuerce * .36, ladea * .25), mira, pies, (q, codo, hoja), (e, cara, alto),
                 (te, -(.45 + .30 * np.minimum(np.abs(u), 1)) * TUERCE + (0 if fi is None else fi)), boca=boca, cuello=cuello, filo=filo)


def atacar_1(f, t):
    """El hachazo: se endereza para atrás con el hacha colgando sobre la nuca, el escudo adelante y la cola enroscada arriba; la baja con todo el cuerpo a los 0,50 s y queda doblado, con el escudo
    atrás y la cola tendida."""
    c, g, T = Ritmo(t), PEGA, DURA
    return _pelea(t, c((0, (0, .024, -.074)), (.10, (0, .040, -.095)), (.29, (-.01, .075, -.012)), (.37, (-.01, .050, -.020)), (g, (.0, -.085, -.125)), (.57, (0, -.100, -.165)), (.62, (0, -.094, -.158)), (T, (0, .024, -.074))),
                  c((0, 31), (.10, 35), (.30, -20), (.37, -12), (g, 52), (.58, 72), (.63, 68), (T, 31)), c((0, -20), (.30, -46), (.37, -36), (g, 16), (.58, 28), (T, -20)), c((0, (3, 0, 0)), (.30, (-6, 0, 0)), (g, (10, 0, 0)), (.60, (22, 0, 0)), (T, (3, 0, 0))),
                  c((0, (0, 0, 0, 0)), (.28, (0, 0, 0, 10)), (g, (0, 0, 0, 34)), (.58, (0, 0, 0, 42)), (.72, (0, 0, 0, 0)), (T, (0, 0, 0, 0))),
                  c((0, (0, 0, 0, 0)), (.18, (0, 0, .01, 0)), (.32, (0, -.035, .085, -16)), (.44, (0, -.135, 0, 0)), (.61, (0, -.135, 0, 0)), (.68, (0, -.07, .03, 6)), (.75, (0, 0, 0, 0)), (T, (0, 0, 0, 0))),
                  c((0, HACHA_Q[0]), (.11, (-.265, -.170, .790)), (.24, (-.200, -.030, .985)), (.32, (-.165, .010, 1.015)), (.38, (-.150, -.060, 1.010)), (.45, (-.105, -.290, .880)), (g, (-.080, -.330, .730)), (.57, (-.070, -.315, .665)), (.62, (-.072, -.312, .668)), (T, HACHA_Q[0])),
                  c((0, HACHA_Q[2]), (.11, (-.14, -.20, .97)), (.21, (.02, .60, .80)), (.32, (.08, .96, .02)), (.38, (.08, .72, .68)), (.44, (.05, -.45, .89)), (g, (.08, -1, -.05)), (.57, (.10, -.98, -.07)), (.62, (.10, -.98, -.07)), (T, HACHA_Q[2])),
                  c((0, (-.35, -.9, -.2)), (.11, (-.2, -.9, .3)), (.21, (0, -.7, .7)), (.32, (0, .1, 1)), (.38, (0, -.6, .8)), (.44, (0, -.9, -.45)), (g, (0, .1, -1)), (.62, (0, .3, -1)), (T, (-.35, -.9, -.2))),
                  c((0, ESCUDO_Q[0]), (.26, (.215, -.250, .800)), (.37, (.230, -.235, .780)), (g, (.285, -.060, .740)), (.58, (.300, .010, .730)), (T, ESCUDO_Q[0])), _cola(t, (0, 0), (.27, 1), (.35, .95), (g + .02, -1), (.58, -1), (.68, 0), (T, 0)),
                  c((0, 5), (.28, 14), (.42, 32), (.58, 26), (T, 5)), c((0, 0), (.30, -8), (g, 6), (T, 0)), codo=c((0, HACHA_Q[1]), (.30, (-.9, .35, .4)), (g, (-.8, .3, -.1)), (T, HACHA_Q[1])),
                  cara=c((0, ESCUDO_Q[1]), (.30, (.30, -.95, .15)), (g, (.85, -.45, .15)), (.58, (.95, -.1, .25)), (T, ESCUDO_Q[1])), alto=c((0, ESCUDO_Q[2]), (.30, (.10, .15, .98)), (g, (-.05, .35, .93)), (T, ESCUDO_Q[2])))


def atacar_2(f, t):
    """El otro: un barrido. Se tuerce con el hacha a la derecha y atrás, bien abierta, y la cruza por delante a la altura de la cintura; la cola le hace contrapeso para el otro lado."""
    c, g, T = Ritmo(t), PEGA, DURA
    lado = c((0, 0), (.28, 1), (.37, .9), (g, -.5), (.60, -1), (T, 0))
    return _pelea(t, c((0, (0, .024, -.074)), (.28, (-.030, .070, -.120)), (.37, (-.028, .055, -.120)), (g, (.010, -.075, -.115)), (.59, (.020, -.090, -.125)), (T, (0, .024, -.074))),
                  c((0, 31), (.28, 22), (g, 38), (.59, 42), (T, 31)), c((0, -20), (.29, -78), (.36, -72), (g, 22), (.59, 54), (.63, 50), (T, -20)), c((0, (3, 0, 0)), (.29, (0, 8, 0)), (g, (4, 0, 0)), (.59, (8, -10, 0)), (T, (3, 0, 0))),
                  c((0, (0, 0, 0, 0)), (.30, (0, 0, 0, 0)), (g, (0, 0, 0, 32)), (.59, (0, 0, 0, 40)), (.73, (0, 0, 0, 0)), (T, (0, 0, 0, 0))),
                  c((0, (0, 0, 0, 0)), (.18, (0, 0, .01, 0)), (.32, (.01, -.030, .060, -12)), (.44, (.015, -.120, 0, 0)), (.61, (.015, -.120, 0, 0)), (.68, (0, -.06, .03, 6)), (.75, (0, 0, 0, 0)), (T, (0, 0, 0, 0))),
                  c((0, HACHA_Q[0]), (.13, (-.310, -.130, .680)), (.28, (-.345, -.020, .730)), (.37, (-.340, -.060, .725)), (.45, (-.240, -.270, .700)), (g, (-.120, -.345, .690)), (.59, (.040, -.310, .680)), (.63, (.030, -.310, .680)), (T, HACHA_Q[0])),
                  c((0, HACHA_Q[2]), (.13, (-.55, -.15, .75)), (.28, (-.70, .72, .26)), (.36, (-.82, .55, .16)), (.43, (-1, -.35, .0)), (g, (-.06, -1, -.12)), (.55, (.62, -.80, -.12)), (.60, (.80, -.60, -.10)), (.64, (.74, -.66, .0)), (T, HACHA_Q[2])),
                  c((0, (-.35, -.9, -.2)), (.16, (-.8, -.5, .2)), (.30, (-.6, -.8, 0)), (.42, (.3, -1, 0)), (g, (1, -.1, 0)), (.60, (.6, .8, 0)), (T, (-.35, -.9, -.2))),
                  c((0, ESCUDO_Q[0]), (.28, (.190, -.260, .740)), (g, (.290, -.050, .700)), (.59, (.305, .020, .690)), (T, ESCUDO_Q[0])), _cola(t, (0, 0), (.28, .45), (.37, .4), (g + .02, -.7), (.59, -.7), (.68, 0), (T, 0)),
                  c((0, 5), (.30, 10), (.45, 30), (.60, 22), (T, 5)), 0, ladea=c((0, 0), (.29, -10), (g, 4), (.59, 8), (T, 0)), codo=c((0, HACHA_Q[1]), (.30, (-.7, .7, -.1)), (g, (-.8, .3, -.3)), (T, HACHA_Q[1])),
                  cara=c((0, ESCUDO_Q[1]), (.30, (.45, -.88, .10)), (g, (.80, -.55, .15)), (.59, (.92, -.25, .2)), (T, ESCUDO_Q[1])), fi=46 * lado * suave(.05, .9, s_))


def golpeado(f, t):
    """El golpe lo endereza y le tuerce el hocico; la cola le da un latigazo y vuelve."""
    c = Ritmo(t)
    k, z = c((0, 0), (.09, 1), (.25, .42), (.38, -.10), (.5, 0)), c((0, 0), (.14, 1), (.29, .3), (.42, -.12), (.5, 0))
    return _pelea(t, (0, .024 + .050 * k, -.074 - .035 * c((0, 0), (.18, 1), (.5, 0))), 31 - 34 * k, -20 - 14 * k, (3 - 20 * z, 18 * z, 0), (0, 0, 0, 0), (0, 0, .020 * max(k, 0), -12 * max(k, 0)),
                  np.array(HACHA_Q[0]) + np.array([-.030, .030, .03]) * z, np.array(HACHA_Q[2]) + np.array([-.25, .25, 0]) * z, (-.35, -.9, -.2), np.array(ESCUDO_Q[0]) + np.array([.02, .02, .04]) * z,
                  _cola(t, (0, 0), (.13, .6), (.28, -.15), (.40, 0), (.5, 0), tarde=.05), 5 + 26 * max(z, 0), -10 * z, ladea=8 * k)


def morir_2(f, t):
    """De atrás: se arquea con el hocico al cielo, cae sobre las rodillas y se va de cara; la cola cae última."""
    c = Ritmo(t)
    k = float(suave(.12, .46, t))
    cae = c((0, 0), (.20, 0), (.58, 1), (1.1, 1))
    fin_h = np.stack([[-1, -.45, 0], [0, 0, 1], [.45, -1, 0]], 1)
    fin_h[:, 0] /= np.linalg.norm(fin_h[:, 0])
    fin_h[:, 2] /= np.linalg.norm(fin_h[:, 2])
    fin_h[:, 1] = np.cross(fin_h[:, 2], fin_h[:, 0])
    cara = unidad(np.array([-.15, -.10, .97]))
    eu = np.array([.5, -.85, 0.0])
    eu = unidad(eu - cara * (eu @ cara))
    fin_e = np.stack([np.cross(-cara, eu), -cara, eu], 1)
    lat = c((0, 0), (.14, 1), (.40, .3), (.60, 0), (1.1, 0))
    u = np.array([ritmo(max(t - .13 * x, 0.0), ((0, 0), (.20, 0), (.66, 1), (.76, .93), (.88, 1), (1.1, 1))) for x in s_])
    te = QUIETA * (1 - u) + (58 + 32 * suave(0, .25, s_)) * u + 34 * lat * suave(0, .6, s_)
    pies = {"d": tuple(np.array(PIES_P["d"]) + c((0, (0, 0, 0, 0, 0)), (.18, (0, 0, .01, 30, 0)), (.38, (0, .11, .040, 84, 0)), (.60, (-.01, .27, .135, 126, 0)), (1.1, (-.01, .28, .130, 128, 0)))),
            "i": tuple(np.array(PIES_P["i"]) + c((0, (0, 0, 0, 0, 0)), (.08, (0, 0, .02, 0, 0)), (.20, (0, -.03, 0, 6, 0)), (.32, (0, .12, .06, 62, 0)), (.45, (0, .27, .05, 94, 0)), (.62, (.02, .40, .135, 128, 0)), (1.1, (.02, .41, .130, 130, 0))))}
    rod = np.array([.45, -1, .15]) * (1 - cae) + np.array([.25, -1, -.5]) * cae
    return armar(c((0, (0, .024, -.074)), (.11, (0, -.05, -.045)), (.34, (0, -.12, -.215)), (.45, (0, -.15, -.235)), (.60, (.01, -.22, -.375)), (.69, (.01, -.22, -.358)), (.80, (.01, -.22, -.377)), (1.1, (.01, -.22, -.379))),
                 (c((0, 13), (.11, -8), (.34, 14), (.46, 38), (.60, 88), (.70, 83), (.82, 86), (1.1, 86)), c((0, -7), (.6, -10), (1.1, -10)), 0), (c((0, 9), (.11, -16), (.36, 8), (.50, 16), (.62, 2), (1.1, 3)), c((0, -6), (.6, 0), (1.1, 0)), 0),
                 (c((0, 9), (.12, -20), (.36, 10), (.50, 14), (.62, -2), (.76, 1), (1.1, 1)), c((0, -7), (.6, 0), (1.1, 0)), 0), c((0, (3, 0, 0)), (.13, (-44, 0, 0)), (.42, (24, 0, 0)), (.60, (34, 14, 0)), (.72, (50, 34, 0)), (1.1, (47, 38, 0))), pies,
                 (c((0, HACHA_Q[0]), (.13, (-.33, -.06, .88)), (.36, (-.26, -.30, .80)), (.60, (-.30, -.100, .93)), (1.1, (-.31, -.095, .92))), c((0, (-.8, .4, -.3)), (.3, (-.9, .1, .2)), (1.1, (-.9, .1, .2))), c((0, HACHA_Q[2]), (.13, (-.5, .1, .8)), (.6, (-.3, -1, 0)), (1.1, (-.3, -1, 0)))),
                 (c((0, ESCUDO_Q[0]), (.13, (.31, -.08, .85)), (.36, (.26, -.26, .76)), (.60, (.31, -.09, .74)), (1.1, (.32, -.085, .73))), *ESCUDO_Q[1:]), (te, -.45 * TUERCE * (1 - .4 * u) + 24 * suave(.2, LARGO, s_) * u), boca=c((0, 5), (.13, 34), (.6, 16), (1.1, 10)),
                 tumbado=0, cuello=c((0, 0), (.13, -14), (.6, 0), (1.1, 0)), rodilla=rod, suelta={"espada": (fin_h, (-.40, -.62, .024), k), "escudo": (fin_e, (.48, -.50, .050), k)})


def morir(f, t):
    """Tambalea para atrás con el hocico abierto al cielo, se le aflojan las patas y cae de costado."""
    c = lambda *k: curva(t, *k)
    arq, cae = c((0, 0), (.11, 1), (.20, .85), (.40, 0), (1, 0)), c((0, 0), (.15, 0), (.48, 1), (.57, .95), (.66, 1), (1, 1))
    pies = {"d": (-.135 - .01 * cae, .040 + .37 * cae, .045 * cae, 70 * cae, -20), "i": (.125 + .07 * cae, -.055 + .40 * cae, .040 * cae, 62 * cae, 14 + 24 * cae)}
    q = c((0, HACHA_Q[0]), (.13, (-.33, -.05, .90)), (.48, (-.30, -.05, .90)), (1, (-.30, -.05, .89)))
    d = c((0, HACHA_Q[2]), (.13, (-.7, .1, .7)), (.48, (-.8, -.6, .05)), (1, (-.8, -.6, 0)))
    e = c((0, ESCUDO_Q[0]), (.13, (.33, -.10, .86)), (.48, (.30, -.05, .87)), (1, (.30, -.05, .87)))
    k = float(suave(.16, .42, t))
    fin_h = np.stack([[-.55, -.83, 0], [0, 0, 1], [-.83, .55, 0]], 1)
    fin_h[:, 1] = np.cross(fin_h[:, 2], fin_h[:, 0])
    cara, alt = unidad(np.array([.25, -.15, .95])), None
    eu = unidad(np.array([.4, -.9, 0]) - cara * (np.array([.4, -.9, 0]) @ cara))
    fin_e = np.stack([np.cross(-cara, eu), -cara, eu], 1)
    te = QUIETA * (1 - cae) + (62 + 28 * suave(0, .18, s_)) * cae - 20 * arq * suave(0, .5, s_) + 14 * suave(.5, LARGO, s_) * onda(2 * t) * (1 - suave(.55, .9, t))
    fi = -70 * suave(.05, LARGO, s_) * cae + 26 * arq * suave(.1, LARGO, s_)
    return armar((.02 * cae, .012 + .05 * arq - .06 * cae, AGACHA - .02 * arq - .362 * cae), (17 - 30 * arq + 62 * cae, 24 * cae, 30 * cae), (5 - 12 * arq - 2 * cae, 0, 4 * cae), (4 - 14 * arq + 2 * cae, 8 * cae, 6 * cae),
                 (4 - 34 * arq + 26 * cae, 34 * cae, 34 * cae), pies, (q, (-.8, .4, .3), d), (e, *ESCUDO_Q[1:]), (te, fi), boca=4 + 26 * arq + 9 * cae, tumbado=cae, cuello=-14 * arq,
                 suelta={"espada": (fin_h, (-.42, -.28, .022), k), "escudo": (fin_e, (.44, -.26, .050), k)})


if __name__ == "__main__":
    b.sacar(HUESOS, {"quieto-loop": (4, quieto), "caminar-loop": (1, caminar), "guardia-loop": (1.6, guardia), "atacar_1": (DURA, atacar_1), "atacar_2": (DURA, atacar_2), "golpeado": (.5, golpeado),
                     "morir": (1, morir), "morir_2": (1.1, morir_2)}, pesos, isla, pinta, paso=PASO * b.escala, imp=importa, dens=detalle, duro=(1, .60, .42))
