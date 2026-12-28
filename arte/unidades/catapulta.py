"""La catapulta. El dibujo del mapa y la lámina: tres ruedas macizas con púas adelante y dos atrás, casi pegadas; un marco bajo de maderos con un piso de rollos atados;
un caballete inclinado, de dos tablones atrás y dos arcos curvos adelante, con un travesaño envuelto en soga; y un brazo largo y curvo que termina en una cuchara
enorme, tallada en una sola pieza. No lleva gente. Al tirar, la cuchara sube de golpe, da contra el travesaño y tiembla; después el torno la vuelve a bajar.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import armas as A
from armas import V, X, atado, clavo, cordon, estirar, girado, madero, malla, onda, pieza, pintada, por, rodar, rueda, ruido, tirante, uvr, volumen, zuncho

T = A.T

# ---------- medidas: mira al sur (-Y)
R, ADELANTE, ATRAS = .185, -.400, .330                     # radio de las ruedas y dónde va cada eje
RUEDAS = {"rueda_1": (-.300, ADELANTE, .255), "rueda_2": (0, ADELANTE, .255), "rueda_3": (.300, ADELANTE, .255), "rueda_4": (-.158, ATRAS, .250), "rueda_5": (.158, ATRAS, .250)}
EJE = (-.055, .345)                                          # donde gira el brazo (y, z)
TOPE = (-.250, .675)                                         # el travesaño que lo frena
TORNO, GANCHO = (.105, .315), (.300, .462)                   # el tambor de la soga, y de dónde agarra al brazo
SOGA = .20
ALZA = 86                                                    # grados que sube el brazo
PASO = 2 * math.pi * R

HUESOS = {"chasis": ((0, .0, .20), None), "brazo": ((0, *EJE), "chasis"), "piedra": ((0, .735, .560), "brazo"), "torno": ((0, *TORNO), "chasis"), "soga": ((0, *TORNO), "chasis"),
          "caballete": ((0, .08, .26), "chasis"), "arco_i": ((.15, -.46, .24), "chasis"), "arco_d": ((-.15, -.46, .24), "chasis"),
          **{n: ((x, y, R), "raiz") for n, (x, y, _) in RUEDAS.items()}}


def chasis(m):
    with m.en("chasis"):
        for s in (-1, 1):
            madero(m, (s * .150, -.545, .222), (s * .150, .150, .222), .034, .070, A.VIEJO)                # los largueros de adelante, entre rueda y rueda
            madero(m, (s * .332, .000, .200), (s * .332, .545, .190), .050, .062, (1, .95, .9), segs=1)    # y los de atrás, por afuera
            zuncho(m, (s * .332, .000, .200), (s * .332, .545, .190), .60, .050, .062, .05)
            atado(m, (s * .332, 0, .200), (s * .332, .545, .190), .12, .042, 3)
        m.tubo((-.475, ADELANTE, R), (.475, ADELANTE, R), .026, n=7, reg="madero", tono=.8)            # los ejes
        m.tubo((-.365, ATRAS, R), (.365, ATRAS, R), .026, n=7, reg="madero", tono=.8)
        pintada(m, (-.395, .058, .262), (.395, .058, .262), .070, .055)                                  # los travesaños; el de atrás y el del medio, pintados
        pintada(m, (-.390, .555, .205), (.390, .555, .205), .058, .070)
        madero(m, (-.235, -.205, .262), (.235, -.205, .262), .060, .050)
        for s in (-1, 1):
            zuncho(m, (-.395, .058, .262), (.395, .058, .262), .5 + s * .40, .070, .055, .030)
            zuncho(m, (-.390, .555, .205), (.390, .555, .205), .5 + s * .42, .058, .070, .034)
        for i in range(3 if malla.BAJO else 6):                                                       # el piso: rollos de leño, atados
            k = 3 if malla.BAJO else 6
            x, r = (i - (k - 1) / 2) * (.112 if malla.BAJO else .056), .034 if malla.BAJO else .027
            a, b = V((x, -.300 + m.r.uniform(-.012, .012), .294)), V((x + m.r.uniform(-.004, .004), .125 + m.r.uniform(-.015, .015), .292))
            m.tubo(a, b, r, r * .93, 7, reg="madero", tono=por((.88, .80, .74), m.r.uniform(.8, 1.15)), segs=2, combado=.004)
        if not malla.BAJO:                                                                             # la soga que los cose, por arriba de uno y por abajo del otro
            for y in (-.262, .012):
                for s in (0, 1):
                    cordon(m, [(x * .028 - .196, y + s * .013, .322 if x % 4 == 1 else .306 if x % 2 == 0 else .318) for x in range(15)], .0075, tono=.92 + .1 * s)
        # los dos bloques que aprietan la madeja, y la madeja: la fuerza del brazo sale de esa soga retorcida
        for s in (-1, 1):
            m.bloque((s * .195, EJE[0], .352), (.062, .150, .190), "madero", .012, tono=A.VIEJO, jit=.003)
            m.torno((s * .228, *EJE), [(.050, 0), (.050, .010), (.030, .014), (.001, .015)], 9, "hierro", 1.2, giro=(X * s).to_track_quat("Z", "Y").to_matrix())
            if not malla.BAJO:
                for y, z in ((-.05, -.06), (.05, -.06), (-.05, .06), (.05, .06)):
                    clavo(m, (s * .227, EJE[0] + y, EJE[1] + z + .007), (s, 0, 0), .010)
        atado(m, (-.165, *EJE), (.165, *EJE), .5, .034, 3 if malla.BAJO else 10, .055 if malla.BAJO else .0165, .95, 8)
    with m.en("torno"):                                                                                # el torno, con sus palancas
        m.tubo((-.255, *TORNO), (.255, *TORNO), .024, n=7, reg="madero", tono=.95)
        atado(m, (-.255, *TORNO), (.255, *TORNO), .5, .024, 6, .009)
        for s in (-1, 1):
            for g in (0, 90):
                d = V((0, math.cos(math.radians(g + 30)), math.sin(math.radians(g + 30)))) * .085
                m.viga(V((s * .238, *TORNO)) - d, V((s * .238, *TORNO)) + d, .014, .014, reg="madero", tono=1.1, bisel=0)


@pieza
def caballete(m):
    arriba = [V((s * .118, *TOPE)) for s in (-1, 1)]
    with m.en("caballete"):
        for s, p in zip((-1, 1), arriba):
            a, b = V((s * .185, .125, .262)), p + V((0, -.012, .045))
            m.viga(a, b, .036, .082, arriba=(0, 1, .9), reg="madero", tono=por(A.CLARO, m.r.uniform(.92, 1.05)), bisel=.14)
            zuncho(m, a, b, .30, .036, .082, .05, arriba=(0, 1, .9), reg="pintado", x=1.0, tono=1.05)
            clavo(m, a.lerp(b, .12) + X * s * .02, X * s, .010)
        a, b = V((-.205, *TOPE)), V((.205, *TOPE))
        m.tubo(a, b, .030, n=8, reg="madero", tono=.9)
        atado(m, a, b, .5, .031, 3 if malla.BAJO else 5, .022 if malla.BAJO else .015, .95)                      # el acolchado donde pega el brazo
        for t in (.215, .785):
            atado(m, a, b, t, .034, 2, .012, 1.08)
    for s, h in ((1, "arco_i"), (-1, "arco_d")):
        with m.en(h):                                                                                 # los arcos de adelante: varas dobladas al vapor
            pts = [((s * .150, -.500, .235), .026), ((s * .150, -.548, .360), .027), ((s * .142, -.520, .500), .026), ((s * .130, -.420, .615), .024), ((s * .118, TOPE[0] - .02, TOPE[1] + .018), .021)]
            f = volumen(m, [(p, r * 1.1, r * .8, r * .8) for p, r in pts], 8, 7, "madero", lambda p, n, u, a: por((1.02, .94, .86), 1 + .12 * ruido(p, 14, s)), arriba=(0, 1, .4))
            for u in (.06, .93):
                q = f(u, 0)[0].lerp(f(u, 180)[0], .5)
                d = (f(min(u + .05, 1), 90)[0] - f(max(u - .05, 0), 90)[0]).normalized()
                atado(m, q - d * .1, q + d * .1, .5, .025, 3, .009)
    with m.en("caballete"):                                                                           # el rollo atado que junta los dos arcos, y su taco
        a, b = V((-.185, -.530, .415)), V((.185, -.530, .415))
        m.tubo(a, b, .026, n=7, reg="madero", tono=.85)
        atado(m, a, b, .5, .030, 3 if malla.BAJO else 6, .024 if malla.BAJO else .012, 1.0)
        m.bloque((0, -.502, .398), (.135, .060, .085), "madero", .012, inclina=(.35, 0), tono=A.VIEJO, jit=.004)


@pieza
def brazo(m):
    with m.en("brazo"):
        eje = [((0, -.115, .322), .020, .020, .020), ((0, -.055, .345), .042, .040, .040), ((0, .080, .425), .037, .036, .036), ((0, .230, .497), .032, .031, .031), ((0, .380, .545), .027, .026, .026),
               ((0, .510, .562), .026, .023, .023), ((0, .600, .553), .034, .018, .020)]
        f = volumen(m, eje, 14, 9, "madero", lambda p, n, u, a: por((1.0, .90, .80), 1 + .15 * ruido(p, 12, 3)))
        medio = lambda u: f(u, 0)[0].lerp(f(u, 180)[0], .5)
        for u, r, k in ((.40, .037, 4), (.62, .031, 3), (.86, .029, 5)):
            p, d = medio(u), (medio(u + .04) - medio(u - .04)).normalized()
            atado(m, p - d * .1, p + d * .1, .5, r, k, .009, .95)
        zuncho(m, medio(.70), medio(.80), .5, .056, .052, .040)
        # la cuchara: una hoja ancha y honda, tallada, con el borde comido
        nu, nv = (5, 4) if malla.BAJO else (12, 8)
        ancho = lambda u: .150 * (math.sin(math.pi * min(1, .10 + .90 * u) ** .80)) ** .62 * (1 - .10 * u)
        LARGO = .355

        def hoja(u, v, grueso=0.0):
            w = ancho(u)
            y = .575 + LARGO * u
            z = .552 + .018 * math.sin(math.pi * u) - .085 * u ** 1.7
            hondo = .068 * (1 - v * v) * math.sin(math.pi * min(1, u * .92 + .08)) ** .8
            borde = .005 * ruido((u * 5, v * 2, 0), 2.0, 4)
            return V((w * v, y, z + .024 - hondo + borde - grueso * (1 - .55 * v * v)))
        for lado, gr in ((1, 0.0), (-1, .026)):
            def punto(i, j):
                u, v = i / nu, 2 * j / nv - 1
                t = (1.08, .98, .88) if lado > 0 else (.80, .70, .62)
                claro = 1 + .10 * ruido((u * 3, v * 2, lado), 2.5, 1) - (.24 * (1 - v * v) * math.sin(math.pi * u) if lado > 0 else 0)
                return hoja(u, v, gr), uvr("madero", .10 + u * .37, .004 + .135 * j / nv), por(t, claro)
            m.grilla(punto, nu, nv, hacia=(0, 0, lado))
        if not malla.BAJO:                                    # el canto
            for v in (-1, 1):
                m.grilla(lambda i, j: (hoja(i / nu, v, .012 * j), uvr("madero", .1 + i / nu * .37, .06 + .012 * j), (1.25, 1.12, 1.0)), nu, 1, hacia=lambda p: V((p[0], 0, .02)))
    with m.en("piedra"):
        volumen(m, [((0, .735 + .078 * math.sin(math.radians(g)), .562), *(max(.004, .080 * math.cos(math.radians(g)) * k) for k in (1, .88, .88))) for g in (-90, -58, -20, 20, 58, 90)], 6, 8, "roca", (.80, .76, .70),
                bulto=lambda u, a: .013 * ruido((math.sin(math.radians(a)) * 1.3, math.cos(math.radians(a)) * 1.3, u * 3), 1.3, 6) if .1 < u < .9 else 0, cuadrado=2.3)


def armar(m):
    chasis(m)
    caballete(m)
    brazo(m)
    tirante(m, "soga", (0, *TORNO), SOGA, .0085, 1.05)
    for i, (n, (x, y, w)) in enumerate(RUEDAS.items()):
        with m.en(n):
            borde = {0: (-1,), 2: (1,), 3: (-1,), 4: (1,)}.get(i, ())
            rueda(m, (x, y, R), R, w, 9, mazas=borde)


# ---------- cómo se mueve ----------
def con_brazo(alza, tiembla=0.0, piedra=1.0, afloja=0.0):
    """El brazo levantado tantos grados, con la soga del torno yendo a donde quedó."""
    g = alza + tiembla
    q = girado(GANCHO, EJE, g)
    return {"brazo": (g, 0, 0), "soga": estirar(TORNO, q, SOGA), "torno": (-alza * 9 - afloja, 0, 0), "piedra": ((0, 0, 0), (0, 0, 0), piedra)}


def quieto(f, t):
    return con_brazo(.25 * onda(f), 0, 1.0) | {"chasis": (.12 * onda(f, .1), 0, 0)}


def caminar(f, t):
    r = rodar(f, *RUEDAS)
    return r | con_brazo(0, .9 * onda(3 * f, .1) + .5 * onda(5 * f)) | {"chasis": ((.45 * onda(2 * f), .55 * onda(f, .15) + .3 * onda(3 * f), 0), (0, 0, .004 * onda(4 * f)))}


def atacar(f, t):
    """A los 0,25 s sale la piedra. Después tiembla, y el torno baja el brazo con otra piedra puesta."""
    sube = T.pasa(t, (0, 0), (.10, -4), (.25, ALZA), (.31, ALZA - 7), (.38, ALZA), (.46, ALZA - 2.5), (.54, ALZA), (.90, ALZA), (2.10, 0))
    if .10 <= t <= .25:                                        # sale con toda la fuerza, no suave
        sube = -4 + (ALZA + 4) * ((t - .10) / .15) ** 1.7
    salto = T.pasa(t, (0, 0), (.20, 0), (.27, 1), (.40, -.35), (.55, .12), (.70, 0))
    r = con_brazo(sube, 0, 1.0 if t < .235 else A.NADA if t < 1.95 else (t - 1.95) / .15 if t < 2.1 else 1.0)
    return r | {"chasis": ((3.2 * salto, 0, 0), (0, .035 * salto, .012 * max(0, salto))), "caballete": (2.0 * salto, 0, 0)}


def morir(f, t):
    """Se le va una rueda de adelante, clava la punta, el caballete se cierra y la cuchara cae a un costado."""
    a, b = T.pasa(t, (0, 0), (.34, 1), (.44, .90), (.54, 1)), T.pasa(t, (.10, 0), (.62, 1), (.72, .93), (.82, 1))
    c = T.pasa(t, (.05, 0), (.95, 1))
    r = {"chasis": ((9 * a, 10 * a, -4 * a), (0, 0, -.070 * a)), "caballete": (34 * b, -8 * b, 0), "arco_i": (-26 * b, 30 * b, 0), "arco_d": (40 * b, -24 * b, 0)}
    r |= con_brazo(-10 * b + 24 * math.sin(math.pi * min(1, t / .5)) * (t < .5), 0, 1.0)
    r["brazo"] = ((r["brazo"][0][0] if isinstance(r["brazo"][0], tuple) else r["brazo"][0]) - 4 * b, 26 * b, -16 * b)
    r["soga"] = ((0, 0, 0), (0, 0, 0), A.NADA)
    r["piedra"] = ((60 * c, 90 * c, 0), (.34 * c, .10 * c, -.34 * b), 1.0)
    # las ruedas: la del este rueda hacia adelante y se acuesta; la del oeste se abre; las demás se van de lado
    acuesta = T.pasa(t, (.45, 0), (1.0, 1), (1.12, .94), (1.23, 1))
    r["rueda_3"] = ((200 * c, 82 * acuesta, 40 * c), (.26 * c, -.36 * c, -.045 * acuesta))
    r["rueda_1"] = ((20 * c, -20 * b, 12 * b), (-.07 * b, -.03 * b, .0))
    r["rueda_2"] = ((50 * c, 9 * b, 0), (0, -.05 * c, 0))
    r["rueda_4"] = ((-30 * c, -14 * b, 0), (-.05 * b, .06 * b, .0))
    r["rueda_5"] = ((-15 * c, 5 * b, 0), (.02 * b, .03 * b, 0))
    return r


T.sacar("catapulta", armar, HUESOS, {"quieto-loop": (3, quieto), "caminar-loop": (1, caminar), "atacar_1": (2.1, atacar), "morir": (1.3, morir)}, paso=PASO, sem=9, **A.SACAR)
