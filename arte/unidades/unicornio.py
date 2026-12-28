"""El unicornio («Unicorn», la balista de una sola flecha). El dibujo del mapa y la lámina: un bastidor largo y bajo de vigas cuadradas con cinchas del color del reino,
cuatro ruedas macizas lisas, y dos discos gruesos de madera parados, cada uno con sus dos cuernos de hierro, el de adelante pintado del reino; por el agujero de los dos
pasa una flecha descomunal, con tres hojas de hierro. No lleva gente. atacar_1 embiste con la flecha sin soltarla, a un casillero; atacar_2 la dispara.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import armas as A
from armas import ARRIBA, V, anillo, atado, clavo, estirar, madero, malla, onda, pieza, pintada, pua, rodar, rueda, tirante, uvr, zuncho

T = A.T

R, EJES = .165, (-.370, .385)
RUEDAS = {"rueda_1": (-.395, EJES[0]), "rueda_2": (.395, EJES[0]), "rueda_3": (-.395, EJES[1]), "rueda_4": (.395, EJES[1])}
Z = .545                                                     # la altura de la flecha
AROS = {"aro_1": -.330, "aro_2": .060}                       # y de cada disco
CULO, PUNTA = .440, -.930
SOGA = .50
PASO = 2 * math.pi * R

HUESOS = {"chasis": ((0, 0, .20), None), "aro_1": ((0, AROS["aro_1"], .26), "chasis"), "aro_2": ((0, AROS["aro_2"], .26), "chasis"), "flecha": ((0, 0, Z), "chasis"), "corredera": ((0, CULO, Z), "chasis"),
          "soga_i": ((.235, AROS["aro_1"] + .02, .425), "chasis"), "soga_d": ((-.235, AROS["aro_1"] + .02, .425), "chasis"), **{n: ((x, y, R), "raiz") for n, (x, y) in RUEDAS.items()}}


@pieza
def bastidor(m):
    with m.en("chasis"):
        for s in (-1, 1):
            a, b = V((s * .275, -.640, .238)), V((s * .275, .660, .238))
            madero(m, a, b, .078, .092, (1.10, .98, .86), segs=1 if malla.BAJO else 3)
            for t in (.045, .955):
                zuncho(m, a, b, t, .078, .092, .055, tono=1.3)
            for t in (.44, .56):                                          # las cinchas dobles del medio, pintadas
                zuncho(m, a, b, t, .078, .092, .060, reg="pintado", x=1.0, tono=1.1, grueso=.009)
            for y in (-.115, .235) if not malla.BAJO else ():
                clavo(m, (s * .275, y, .284), ARRIBA, .017, 1.6)
            # las patas en V que sostienen cada disco
            for n, y in AROS.items():
                with m.en(n):
                    for dy in (-.135, .135):
                        madero(m, (s * .270, y + dy, .275), (s * .150, y + dy * .12, .500), .044, .056, (1.02, .92, .82), arriba=(0, 1, 0))
            with m.en("aro_1"):                                           # los postes de las madejas, donde se atan las sogas
                p = V((s * .235, AROS["aro_1"] + .02, .270))
                madero(m, p, p + ARRIBA * .235, .070, .070, (1.08, .97, .86), arriba=(0, 1, 0))
                atado(m, p, p + ARRIBA * .235, .66, .048, 4, .013)
                zuncho(m, p, p + ARRIBA * .235, .95, .070, .070, .028, arriba=(0, 1, 0), tono=1.3)
        for y, z in ((-.590, .238), (.610, .238)):                         # los cabezales, pintados: son lo azul de adelante y de atrás
            pintada(m, (-.245, y, z), (.245, y, z), .070, .080)
        for y in EJES:
            madero(m, (-.300, y, .236), (.300, y, .236), .070, .070, .92)
            m.tubo((-.500, y, R), (.500, y, R), .029, n=7, reg="madero", tono=.8)
        k = 3 if malla.BAJO else 5
        for i in range(k):                                               # el piso de tablas de atrás
            x = -.200 + .400 * i / (k - 1)
            m.tabla((x, .130, .285), (x + m.r.uniform(-.006, .006), .575, .285), .400 / (k - 1) * .92, .018, ARRIBA, (1.0, .84, .70))
        for y in (.300, .520) if not malla.BAJO else ():
            for x in (-.15, .05, .16):
                clavo(m, (x, y, .295), ARRIBA, .013, 1.5)


@pieza
def discos(m):
    for n, y in AROS.items():
        with m.en(n):
            suyo = n == "aro_1"
            r = .198 if suyo else .178
            anillo(m, (0, y, Z), (0, 1, 0), r, .064, .115, "pintado" if suyo else "madero", 1.12 if suyo else (1.05, .93, .82), 1.0 if suyo else None, lados=16)
            A._vuelta(m, V((0, y, Z)), V((0, 1, 0)).to_track_quat("Z", "Y").to_matrix(), [(.066, -.064), (.092, -.062)], 8 if malla.BAJO else 14, "fundido", (1.3, 1.3, 1.3), None)
            for s in (-1, 1):                                             # los cuernos
                d = V((s * .78, 0, .72)).normalized()
                pua(m, V((0, y, Z)) + d * (r - .008), d + ARRIBA * .25, .150, .034, lados=6, tono=1.12)
            if not malla.BAJO:
                for i in range(6):
                    g = math.pi / 6 + math.pi * i / 3
                    clavo(m, (math.cos(g) * r * .70, y - .058, Z + math.sin(g) * r * .70), (0, -1, 0), .015, 1.6)


@pieza
def flecha(m):
    with m.en("flecha"):
        a, b = V((0, CULO, Z)), V((0, -.590, Z))
        m.tubo(a, b, .029, .031, 8, reg="madero", tono=(1.45, 1.28, 1.08), segs=1)
        for t in (.16, .985):
            zuncho_redondo(m, a, b, t, .031)
        atado(m, a, b, .93, .031, 4, .010)
        # la punta: el cubo y tres hojas anchas con la barba para atrás
        A.tubo_de_hierro(m, (0, -.560, Z), (0, -.880, Z), [(0, .036), (.10, .046), (.45, .040), (1, .010)], 8, tono=1.5)
        for i in range(3):
            g = math.radians(90 + 120 * i)
            d, lado = V((math.cos(g), 0, math.sin(g))), V((-math.sin(g), 0, math.cos(g)))
            # el contorno de la hoja: (hacia la punta, desde el eje, grueso)
            perfil = [(.0, .020, .016), (-.085, .165, .003), (.055, .105, .008), (.235, .052, .008), (.360, .0, .002)]
            q = [V((0, -.590 - y, Z)) + d * r for y, r, _ in perfil]
            medio = V((0, -.590 - .080, Z)) + d * .030
            for s in (1, -1):
                c = medio + lado * s * .017
                anillo_ = [q[0] + lado * s * .010, q[1], q[2] + lado * s * .003, q[3] + lado * s * .003, q[4]]
                uv = [uvr("pua", .33, .03), uvr("pua", .20, .12), uvr("pua", .40, .11), uvr("pua", .52, .09), uvr("pua", .62, .07)]
                for (p0, u0), (p1, u1), t in zip(zip(anillo_, uv), zip(anillo_[1:], uv[1:]), (.95, 1.25, 1.15, 1.2)):
                    m.cara([c, p0, p1], [uvr("pua", .36, .02), u0, u1], lado * s + d * .15, (1.12 * t,) * 3)
        for i in range(3):                                                # las plumas de atrás, de tabla
            g = math.radians(90 + 120 * i)
            d, lado = V((math.cos(g), 0, math.sin(g))), V((-math.sin(g), 0, math.cos(g)))
            c = V((0, CULO - .015, Z))
            for s in (1, -1):
                m.cara([c + d * .026, c + d * .090 + V((0, .010, 0)), c + d * .080 + V((0, -.110, 0)), c + d * .026 + V((0, -.175, 0))],
                       [uvr("pintado", .1, .02), uvr("pintado", .1, .09), uvr("pintado", .22, .09), uvr("pintado", .28, .02)], lado * s, (1.1,) * 3, x=1.0)
    with m.en("corredera"):
        m.bloque((0, CULO + .022, Z), (.120, .050, .085), "hierro", .010, tono=1.3)
        m.tubo((-.095, CULO + .022, Z), (.095, CULO + .022, Z), .018, n=6, reg="hierro", tono=1.25)
    for n, s in (("soga_i", 1), ("soga_d", -1)):
        tirante(m, n, (s * .235, AROS["aro_1"] + .02, .425), SOGA, .0115, (.80, .72, .60))


def zuncho_redondo(m, a, b, t, r):
    G = (V(b) - V(a)).to_track_quat("Z", "Y").to_matrix()
    if not malla.BAJO:
        m.torno(V(a).lerp(V(b), t), [(r, -.020), (r + .007, -.017), (r + .007, .017), (r, .020)], 8, "hierro", 1.35, giro=G)


def armar(m):
    bastidor(m)
    discos(m)
    flecha(m)
    with m.en("chasis"):                                                  # la guía donde apoya la flecha, entre disco y disco y hasta el final
        for y in (.330, .480):
            madero(m, (0, y, .285), (0, y, Z - .036), .050, .056, .95, arriba=(0, 1, 0))
        madero(m, (0, .110, Z - .046), (0, .560, Z - .046), .060, .028, (1.05, .94, .84))
    for n, (x, y) in RUEDAS.items():
        with m.en(n):
            rueda(m, (x, y, R), R, .150, 0, lados=10, panza=.88, maza=.34, pintar=False, tono=(1.12, 1.0, .88), aros=True, mazas=(-1 if x < 0 else 1,))


# ---------- cómo se mueve ----------
def con_flecha(va=0.0, corre=None, se_ve=1.0, sube=(0, 0, 0)):
    """va = cuánto salió la flecha; corre = cuánto se adelantó la corredera, con las sogas siguiéndola."""
    corre = va if corre is None else corre
    r = {"flecha": (sube, (0, -va, 0), se_ve), "corredera": ((0, 0, 0), (0, -corre, 0))}
    for n, s in (("soga_i", 1), ("soga_d", -1)):
        r[n] = estirar((s * .235, AROS["aro_1"] + .02, .425), (s * .085, CULO + .022 - corre, Z), SOGA)
    return r


def quieto(f, t):
    return con_flecha(.004 * onda(f)) | {"chasis": (.10 * onda(f, .3), 0, 0)}


def caminar(f, t):
    return rodar(f, *RUEDAS) | con_flecha(.004 * onda(3 * f)) | {"chasis": ((.4 * onda(2 * f), .5 * onda(f, .15) + .3 * onda(3 * f), 0), (0, 0, .004 * onda(4 * f)))}


def embestir(f, t):
    """La flecha sale un casillero por delante, pega a los 0,25 s y vuelve."""
    va = T.pasa(t, (0, 0), (.09, -.07)) if t < .09 else -.07 + .67 * min(1, (t - .09) / .16) ** 1.7 if t < .25 else T.pasa(t, (.25, .60), (.30, .57), (.60, 0))
    golpe = T.pasa(t, (.18, 0), (.26, 1), (.36, -.3), (.50, 0))
    return con_flecha(va) | {"chasis": ((-2.0 * golpe, 0, 0), (0, -.045 * golpe, 0))}


def disparar(f, t):
    """A los 0,25 s sale la flecha; la corredera vuelve y otra entra por atrás."""
    corre = T.pasa(t, (0, 0), (.13, -.05)) if t < .13 else -.05 + .55 * min(1, (t - .13) / .12) ** 1.6 if t < .25 else T.pasa(t, (.25, .50), (.32, .50), (.56, 0))
    golpe = T.pasa(t, (.20, 0), (.27, 1), (.38, -.3), (.50, 0))
    r = con_flecha(corre, corre, 1.0 if t < .24 else A.NADA)
    if t > .40:
        entra = T.pasa(t, (.40, 0), (.60, 1))
        r["flecha"] = ((-10 * (1 - entra), 0, 0), (0, .60 * (1 - entra), .12 * (1 - entra)), .25 + .75 * min(1, (t - .40) / .06))
    return r | {"chasis": ((2.4 * golpe, 0, 0), (0, .045 * golpe, 0))}


def morir(f, t):
    """Se van dos ruedas, los discos se caen uno para cada lado y la flecha queda cruzada."""
    a, b, c = T.pasa(t, (0, 0), (.32, 1), (.42, .90), (.52, 1)), T.pasa(t, (.12, 0), (.68, 1), (.80, .93), (.90, 1)), T.pasa(t, (.05, 0), (1.0, 1))
    r = con_flecha(0) | {"chasis": ((5 * a, 12 * a, 4 * a), (0, 0, -.075 * a)), "aro_1": ((58 * b, 12 * b, 10 * b), (0, -.02 * b, 0)), "aro_2": ((-52 * b, -8 * b, -12 * b), (0, .02 * b, 0))}
    r["flecha"] = ((10 * c, -8 * c, -34 * c), (-.16 * c, -.12 * c, -.17 * b), 1.0)
    r["corredera"] = ((0, 0, 40 * c), (.10 * c, .05 * c, -.20 * b), 1.0)
    r["soga_i"] = r["soga_d"] = ((0, 0, 0), (0, 0, 0), A.NADA)
    acuesta = T.pasa(t, (.42, 0), (.98, 1), (1.10, .94), (1.21, 1))
    r["rueda_2"] = ((210 * c, 84 * acuesta, 34 * c), (.22 * c, -.30 * c, -.080 * acuesta))
    r["rueda_1"] = ((25 * c, -14 * b, 8 * b), (-.04 * b, -.04 * b, 0))
    r["rueda_4"] = ((-60 * c, 40 * b, -14 * c), (.10 * b, .05 * b, -.03 * b))
    r["rueda_3"] = ((-20 * c, -8 * b, 0), (-.02 * b, .02 * b, 0))
    return r


T.sacar("unicornio", armar, HUESOS, {"quieto-loop": (3, quieto), "caminar-loop": (1, caminar), "atacar_1": (.6, embestir), "atacar_2": (.6, disparar), "morir": (1.3, morir)}, paso=PASO, sem=24, **A.SACAR)
