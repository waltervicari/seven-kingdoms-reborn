"""La balista. El dibujo del mapa y la lámina: cuatro ruedas macizas con púas en las esquinas; un carro con el piso de atrás hecho de palos cruzados; dos postes altos y
gruesos que sostienen una cama, con riostras del color del reino; y arriba, dos lanzones larguísimos de hierro ancho, uno al lado del otro. Atrás, el banquito torcido de
la lámina. No lleva gente. atacar_1 tira el de su derecha y atacar_2 el de su izquierda, como en el juego: lo empuja una corredera con sogas retorcidas en los postes.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import armas as A
from armas import V, X, atado, clavo, cordon, estirar, madero, malla, onda, pieza, pintada, por, rodar, rueda, tirante, volumen, zuncho

T = A.T

R, EJES = .158, (-.400, .420)
RUEDAS = {"rueda_1": (-.375, EJES[0]), "rueda_2": (.375, EJES[0]), "rueda_3": (-.375, EJES[1]), "rueda_4": (.375, EJES[1])}
CAMA = .600                                       # la altura de la cama; los lanzones van .07 más arriba
LANZON, TENSA = .672, .315                        # su altura, y hasta dónde va atrás la corredera (y)
POSTE = -.090                                     # y de los postes
LADO = {"d": -.105, "i": .105}
SOGA = .40
PASO = 2 * math.pi * R

HUESOS = {"chasis": ((0, 0, .20), None), "cama": ((0, POSTE, .22), "chasis"), **{n: ((x, y, R), "raiz") for n, (x, y) in RUEDAS.items()}}
for l, x in LADO.items():
    HUESOS |= {f"lanzon_{l}": ((x, 0, LANZON), "cama"), f"corre_{l}": ((x, TENSA, LANZON), "cama")}
    for k, s in (("a", -1), ("b", 1)):
        HUESOS[f"soga_{l}{k}"] = ((x + s * .085, POSTE + .02, LANZON), "cama")


@pieza
def carro(m):
    with m.en("chasis"):
        for s in (-1, 1):
            madero(m, (s * .235, -.560, .205), (s * .235, .590, .205), .058, .075, A.VIEJO, segs=1 if malla.BAJO else 2)
            for t in (.10, .88):
                zuncho(m, (s * .235, -.560, .205), (s * .235, .590, .205), t, .058, .075, .045)
        for y in EJES:
            m.tubo((-.475, y, R), (.475, y, R), .027, n=7, reg="madero", tono=.8)
        # el rolo de adelante, con su chapa clara: es lo blanco que se ve de frente en el dibujo
        m.tubo((-.280, -.520, .240), (.280, -.520, .240), .046, n=9, reg="viga", tono=(1.3, 1.1, .9))
        A.tubo_de_hierro(m, (-.150, -.520, .240), (.150, -.520, .240), [(0, .050), (.06, .054), (.94, .054), (1, .050)], 10, tono=1.45)
        for s in (-1, 1):
            atado(m, (-.280, -.520, .240), (.280, -.520, .240), .5 + s * .36, .046, 3, .010)
        # el piso de atrás: palos cruzados, uno al lado del otro
        k = 5 if malla.BAJO else 9
        for i in range(k):
            y, r = .085 + .455 * (i + .5) / k, .455 / k * .50
            m.tubo((-.282 + m.r.uniform(-.014, .014), y, .262), (.282 + m.r.uniform(-.014, .014), y + m.r.uniform(-.004, .004), .262), r, r * .94, 7, reg="madero", tono=por((1.10, 1.0, .90), m.r.uniform(.78, 1.15)))
        for s in (-1, 1) if not malla.BAJO else ():
            for d in (0, .014):
                cordon(m, [(s * .235 + d, .062 + .0253 * j, .293 if j % 2 else .284) for j in range(19)], .0062, tono=(.72, .64, .54))
        madero(m, (-.262, .010, .235), (.262, .010, .235), .070, .050)
        # el banquito torcido de la lámina
        f = volumen(m, [((.02, .505, .275), .020, .020, .020), ((.02, .560, .370), .018, .018, .018), ((.02, .560, .450), .016, .016, .016), ((.02, .520, .500), .016, .016, .016)], 5, 6, "madero", .95, arriba=(0, 1, .2))
        m.bloque((.02, .520, .515), (.170, .115, .036), "madero", .012, .0, (-.30, .05), tono=1.15, jit=.006)
        m.bloque((.02, .516, .536), (.150, .098, .014), "hierro", .006, .0, (-.30, .05), tono=1.2)


@pieza
def cama(m):
    with m.en("cama"):
        for s in (-1, 1):
            a, b = V((s * .205, POSTE, .180)), V((s * .200, POSTE + .004, .790))                      # los dos postes, gruesos
            madero(m, a, b, .088, .092, A.CLARO, arriba=(0, 1, 0), bisel=.12, segs=1 if malla.BAJO else 2)
            zuncho(m, a, b, .10, .088, .092, .050, arriba=(0, 1, 0))
            zuncho(m, a, b, .90, .088, .092, .050, arriba=(0, 1, 0), reg="pintado", x=1.0, tono=1.05)
            madero(m, (s * .255, -.480, CAMA), (s * .255, .230, CAMA), .040, .095, (1.12, 1.03, .92))      # los costados de la cama
            for t in (.07, .92):
                atado(m, (s * .255, -.480, CAMA), (s * .255, .230, CAMA), t, .052, 3, .010)
            # las riostras, del color del reino: de lejos es lo que dice de quién es
            for y0, z0, y1, z1 in ((-.480, .245, -.180, .575), (.130, .250, -.020, .560), (-.150, .250, -.430, .560)):
                pintada(m, (s * .268, y0, z0), (s * .268, y1, z1), .036, .052, arriba=X * s)
                clavo(m, (s * .288, y0 + (y1 - y0) * .1, z0 + (z1 - z0) * .1), (s, 0, 0), .010)
                clavo(m, (s * .288, y0 + (y1 - y0) * .9, z0 + (z1 - z0) * .9), (s, 0, 0), .010)
        for y, p in ((-.450, True), (.200, True), (-.250, False), (.030, False)):
            (pintada if p else madero)(m, (-.285, y, CAMA - .010), (.285, y, CAMA - .010), .062, .044)
        madero(m, (0, -.500, CAMA + .026), (0, .260, CAMA + .026), .046, .040, (.9, .84, .78))              # la guía del medio
        for l, x in LADO.items():                                                                          # las canaletas donde corren los lanzones
            for s in (-1, 1):
                madero(m, (x + s * .030, -.500, CAMA + .036), (x + s * .030, .335, CAMA + .036), .018, .034, (1.05, .96, .86), bisel=0)
        for x in (-.200, 0, .200) if not malla.BAJO else (-.200, .200):                                     # las madejas retorcidas que dan la fuerza
            atado(m, (x, POSTE + .02, .630), (x, POSTE + .02, .730), .5, .040 if x else .024, 4, .012, .95)
        m.tubo((0, POSTE + .02, .600), (0, POSTE + .02, .750), .022, n=6, reg="hierro", tono=1.2)
        for s in (-1, 1):
            A.domo(m, (s * .249, POSTE, .672), X * s, .032, .6)


@pieza
def lanzon(m, l):
    x = LADO[l]
    with m.en(f"lanzon_{l}"):
        a, b = V((x, TENSA - .010, LANZON)), V((x, -.560, LANZON))
        m.tubo(a, b, .0165, .0175, 6, reg="acero", tono=1.65, segs=1)
        A.tubo_de_hierro(m, (x, -.500, LANZON), (x, -.600, LANZON), [(0, .017), (.25, .024), (1, .020)], 8, tono=1.2)
        A.hoja(m, (x, -.575, LANZON), (0, -1, 0), (1, 0, .25), .285, .115, 1.30)
        atado(m, a, b, .82, .015, 3, .007)
        for i in range(3):                                                 # las plumas: tablitas finas
            g = math.radians(90 + 120 * i)
            d = V((math.cos(g), 0, math.sin(g)))
            c = V((x, TENSA - .030, LANZON))
            for s in (1, -1):
                m.cara([c + d * .012, c + d * .046 + V((0, -.012, 0)), c + d * .040 + V((0, -.090, 0)), c + d * .012 + V((0, -.125, 0))], [A.uvr("pintado", .1 + .05 * q, .03 + .03 * (q in (1, 2))) for q in range(4)], d.cross((0, 1, 0)) * s, (1.05,) * 3, x=1.0)
    with m.en(f"corre_{l}"):
        m.bloque((x, TENSA + .012, LANZON - .012), (.085, .044, .050), "hierro", .008, tono=1.35)
        m.tubo((x - .060, TENSA + .012, LANZON), (x + .060, TENSA + .012, LANZON), .013, n=6, reg="hierro", tono=1.2)
    for k, s in (("a", -1), ("b", 1)):
        tirante(m, f"soga_{l}{k}", (x + s * .085, POSTE + .02, LANZON), SOGA, .0075, (.80, .72, .60))


def armar(m):
    carro(m)
    cama(m)
    for l in LADO:
        lanzon(m, l)
    for n, (x, y) in RUEDAS.items():
        with m.en(n):
            rueda(m, (x, y, R), R, .185, 8, .060, panza=.72, mazas=(-1 if x < 0 else 1,))


# ---------- cómo se mueve ----------
def con_correderas(d=0.0, i=0.0):
    """Cuánto se fue para adelante cada corredera, con sus dos sogas siguiéndola."""
    r = {}
    for l, va in (("d", d), ("i", i)):
        x = LADO[l]
        r[f"corre_{l}"] = ((0, 0, 0), (0, -va, 0))
        r[f"lanzon_{l}"] = ((0, 0, 0), (0, -va, 0), 1.0)
        for k, s in (("a", -1), ("b", 1)):
            r[f"soga_{l}{k}"] = estirar((x + s * .085, POSTE + .02, LANZON), (x + s * .050, TENSA + .012 - va, LANZON), SOGA)
    return r


def quieto(f, t):
    return con_correderas(.003 * onda(f), .003 * onda(f, .4)) | {"cama": (.10 * onda(f), 0, 0)}


def caminar(f, t):
    return rodar(f, *RUEDAS) | con_correderas() | {"chasis": ((.40 * onda(2 * f), .5 * onda(f, .15) + .3 * onda(3 * f), 0), (0, 0, .004 * onda(4 * f))), "cama": (.5 * onda(2 * f, .3), .5 * onda(3 * f, .2), 0)}


def tiro(l):
    def f(_, t):
        """A los 0,25 s sale el lanzón. Después la corredera vuelve, y otro sube a la canaleta desde el piso de atrás."""
        va = T.pasa(t, (0, 0), (.14, -.045)) if t < .14 else -.045 + .425 * min(1, ((t - .14) / .11)) ** 1.6 if t < .25 else T.pasa(t, (.25, .38), (.42, .38), (.86, 0))
        r = con_correderas(**{l: va})
        entra = T.pasa(t, (.55, 0), (.90, 1))
        r[f"lanzon_{l}"] = ((0, 0, 0), (0, -va, 0), 1.0 if t < .24 else A.NADA) if t < .55 else ((-26 * (1 - entra), 0, 0), (0, .46 * (1 - entra), -.06 * (1 - entra)), min(1, .3 + (t - .55) / .10))
        golpe = T.pasa(t, (.20, 0), (.27, 1), (.40, -.30), (.55, 0))
        return r | {"chasis": ((-1.8 * golpe, 0, 0), (0, .030 * golpe, 0)), "cama": (-2.2 * golpe, 0, 0)}
    return f


def morir(f, t):
    """Se le quiebra una rueda de adelante, los postes ceden y la cama se viene abajo con los lanzones."""
    a, b, c = T.pasa(t, (0, 0), (.30, 1), (.40, .90), (.50, 1)), T.pasa(t, (.12, 0), (.66, 1), (.78, .93), (.88, 1)), T.pasa(t, (.05, 0), (1.0, 1))
    r = {"chasis": ((7 * a, 11 * a, 3 * a), (0, 0, -.060 * a)), "cama": ((46 * b, 12 * b, -8 * b), (0, -.02 * b, -.03 * b))}
    r |= con_correderas(.10 * b, .20 * b)
    for n in HUESOS:
        if n.startswith("soga"):
            r[n] = ((0, 0, 0), (0, 0, 0), A.NADA)
    r["lanzon_d"] = ((10 * c, -20 * c, -24 * c), (-.16 * c, -.10 * c, -.10 * b), 1.0)
    r["lanzon_i"] = ((-14 * c, 10 * c, 38 * c), (.26 * c, .02 * c, .02 * b), 1.0)
    acuesta = T.pasa(t, (.42, 0), (.98, 1), (1.10, .94), (1.21, 1))
    r["rueda_2"] = ((210 * c, 84 * acuesta, 30 * c), (.20 * c, -.30 * c, -.040 * acuesta))
    r["rueda_1"] = ((25 * c, -16 * b, 10 * b), (-.05 * b, -.04 * b, 0))
    r["rueda_3"] = ((-20 * c, -10 * b, 0), (-.03 * b, .03 * b, 0))
    r["rueda_4"] = ((-15 * c, 22 * b, 0), (.06 * b, .02 * b, 0))
    return r


T.sacar("balista", armar, HUESOS, {"quieto-loop": (3, quieto), "caminar-loop": (1, caminar), "atacar_1": (.9, tiro("d")), "atacar_2": (.9, tiro("i")), "morir": (1.3, morir)}, paso=PASO, sem=12, **A.SACAR)
