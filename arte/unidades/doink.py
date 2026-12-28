"""Doink: el jorobado calvo de orejas de murciélago que caza a lanzazos. Ancho, de brazos largos, patas cortas y torcidas; taparrabos azul, carcaj a la espalda y
una lanza más alta que él. Manda su dibujo de 1997 (original.py doink). Se arma con brutos.py. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import brutos as B
from ritmo import Ritmo, arma_suelta, manos_sueltas
import numpy as np
from brutos import V3, mezcla, nubes, paso, unidad

ALTO = 1.13                            # casilleros, parado derecho; en marcha va agachado


def cara(P, b):
    """Frente pesada, nariz chata y ancha, boca grande caída y mandíbula de fiera."""
    P = B.empujar(P, (0, -.092, .952), (.034, .024, .011), (0, -.014, -.004))            # el arco de las cejas
    P = B.empujar(P, (.021, -.086, .955), (.013, .016, .008), (.002, -.010, .003))
    P = B.empujar(P, (0, -.080, .980), (.040, .030, .020), (0, .010, .004))              # la frente huye
    P = B.agrandar(P, (0, -.098, .916), (.018, .018, .013), (1.65, 1.25, 1.05))           # nariz ancha
    P = B.empujar(P, (0, -.100, .914), (.013, .013, .010), (0, -.008, .002))
    P = B.agrandar(P, (0, -.085, .893), (.034, .026, .014), (1.42, 1.08, 1.15))           # boca de lado a lado
    P = B.empujar(P, (0, -.092, .889), (.026, .016, .008), (0, -.010, 0))                 # el labio de abajo, salido
    P = B.empujar(P, (.030, -.078, .888), (.010, .014, .010), (.003, 0, -.007))           # las comisuras, para abajo
    P = B.empujar(P, (0, -.076, .872), (.034, .026, .014), (0, -.012, -.007))             # mandíbula
    P = B.empujar(P, (.036, -.045, .885), (.015, .026, .022), (.011, 0, -.003))
    P = B.empujar(P, (.034, -.066, .925), (.013, .016, .011), (.008, -.007, .001))        # pómulos
    P = B.empujar(P, (.016, -.080, .936), (.010, .012, .008), (0, .006, .001))            # ojos hundidos
    # orejas: lo que sale del costado de la cabeza se estira para arriba y para afuera, en punta
    x = np.abs(P[:, 0])
    k = np.clip((x - .0385) / .0125, 0, 1) * paso(-.036, -.028, P[:, 1]) * paso(.018, .008, P[:, 1]) * paso(.900, .915, P[:, 2]) * paso(.962, .948, P[:, 2])
    a = np.clip((P[:, 2] - .912) / .032, 0, 1.15)
    P = P + (k ** 1.1)[:, None] * np.stack([np.sign(P[:, 0]) * (.016 + .026 * a), .014 + .012 * a, -.012 + .060 * a ** 1.4], 1)
    return P


b = B.Bruto("doink", dict(edad=.80, musculo=.86, peso=.72, alto=.4, rasgos={"l-ear-shape-pointed": 1, "r-ear-shape-pointed": 1, "l-ear-scale-incr": 1, "r-ear-scale-incr": 1, "l-ear-wing-incr": .8, "r-ear-wing-incr": .8,
                                             "nose-flaring-incr": 1, "nose-width3-incr": 1, "nose-compression-compress": .8}, gesto={"cejas_abajo": 1.0, "comisuras_abajo": 1.0, "entrecierra": .5}, asimetria=.8),
            esculpir=cara, alto=ALTO,
            proporciones={"cabeza": 1.50, "cuello": (.62, 1.75, 1.7), "pecho": (1.0, 1.18, 1.22), "columna": (.95, 1.18, 1.26), "cadera": (1, 1.12, 1.12), "clavicula": (1.22, 1.35, 1.3),
                          "brazo": (1.24, 1.46, 1.46), "antebrazo": (1.26, 1.46, 1.46), "mano": 1.42, "muslo": (.76, 1.12, 1.15), "pierna": (.80, 1.32, 1.34), "pie": 1.42})

# ---------------------------------------------------------------- lo que lleva
Z_CINTO = b.hueso("cadera")[2] + .020
C_CAD = np.array([0, b.hueso("cadera")[1], Z_CINTO])
CAD = ("torso", "cadera", "muslo")


def taparrabos():
    """Una vuelta de tela que cuelga del cinto en pliegues, larga adelante y atrás y rota en el ruedo."""
    n, filas = 72, 15
    vuelta = [b.contorno(C_CAD - [0, 0, .013 * i], (0, 0, 1), n=n, aire=.013, cuales=CAD) for i in range(filas)]
    th = np.arange(n) / n * 2 * np.pi
    r = np.array([np.linalg.norm(v[:, :2] - C_CAD[:2], axis=1) for v in vuelta])
    r = np.maximum.accumulate(np.minimum(r, r[0] * 1.16), 0)
    largo = .098 + .100 * np.abs(np.cos(th)) ** 6 + .014 * np.sin(7 * th + 1) + .012 * np.sin(17 * th) + .010 * np.sin(29 * th + 2)
    t = np.linspace(0, 1, filas)[:, None]
    pliegue = (np.sin(11 * th + 2 * np.sin(2 * th)) * .6 + np.sin(23 * th + 1) * .4) * (.004 + .013 * t ** .8)
    r = r + pliegue + .016 * t ** .6
    d = np.stack([np.sin(th), -np.cos(th)], 1)
    v0 = vuelta[0][:, :2] - C_CAD[:2]
    th0 = np.arctan2(v0[:, 1], v0[:, 0])
    d = np.stack([np.cos(th0), np.sin(th0)], 1)
    P = np.concatenate([C_CAD[:2] + d[None] * r[..., None], np.broadcast_to(C_CAD[2] - t * largo, (filas, n))[..., None]], 2)
    m = B.tela(P, .004, True)
    W = np.zeros((len(m["V"]), len(B.E.HUESOS)))
    N = list(B.E.HUESOS)
    baja = np.clip((C_CAD[2] - m["V"][:, 2]) / .09, 0, 1) ** .8
    der, atras = paso(.03, -.03, m["V"][:, 0]), paso(-.03, .03, m["V"][:, 1] - C_CAD[1])
    W[:, N.index("cadera")] = 1 - baja
    for l, kl in (("d", der), ("i", 1 - der)):
        for q, kq in (("del", 1 - atras), ("tra", atras)):
            W[:, N.index(f"falda_{q}_{l}")] = baja * kl * kq
    return dict(m, W=W)


def cinto():
    v = b.contorno(C_CAD + [0, 0, .002], (0, 0, 1), n=40, aire=.010, cuales=CAD)
    m = B.tubo(np.concatenate([v, v[:2]]), .0095, 7, tapas=False, achata=1.5)
    return dict(m, W=b.cerca_de(m["V"])[0])


def correa():
    """La que sostiene el carcaj: del hombro izquierdo a la cadera derecha."""
    c = (b.hueso("pecho") + b.hueso("columna")) / 2 + [0, 0, .035]
    v = b.contorno(c, unidad(V3(-.75, .10, .62)), n=48, aire=.007, tope=.36, suave=4, cuales=("torso", "cadera", "cuello", "brazo"))
    m = B.tubo(np.concatenate([v, v[:2]]), .0045, 8, tapas=False, achata=2.6, arriba=unidad(V3(-.75, .10, .62)))
    return dict(m, W=b.cerca_de(m["V"])[0])


c0 = b.hueso("pecho") + [0, 0, .03]
atras = b.contorno(c0, (0, 0, 1), desde=(0, 1, 0), n=40)[0]
Q0, Q1 = atras + [-.105, .036, -.150], atras + [.075, .050, .085]            # el fondo y la boca del carcaj
QD = unidad(Q1 - Q0)


def carcaj():
    t = np.linspace(0, 1, 9)[:, None]
    e = Q0 + (Q1 - Q0) * t
    r = np.array([.030, .040, .042, .042, .043, .044, .045, .049, .050])
    afuera = B.tubo(e, r, 16)
    boca = B.tubo(np.array([Q1, Q1 + QD * .012]), [.050, .047], 16, tapas=False)
    return B.juntar(B.en_cuadro(afuera, 0, 0, 1, .8), B.en_cuadro(boca, 0, .8, 1, .1))


def dardos():
    """Los dardos que asoman, con sus aletas claras."""
    lado = unidad(np.cross(QD, [0, 1, 0]))
    fondo = np.cross(lado, QD)
    ms = []
    for i, (x, y, l, g) in enumerate(((-.022, .008, .085, .3), (.018, .016, .110, 1.4), (.004, -.018, .070, 2.2), (.026, -.012, .092, .9))):
        a = Q1 + lado * x + fondo * y - QD * .03
        d = unidad(QD + lado * x * 4 + fondo * y * 4)
        c = a + d * (l + .03)
        ms.append(B.en_cuadro(B.tubo([a, c], .0045, 6), 0, 0, .2, 1))
        u = unidad(np.cross(d, V3(np.cos(g), np.sin(g), .2)))
        for s in (0, 1, 2):
            v = np.cos(s * 2.094) * u + np.sin(s * 2.094) * np.cross(d, u)
            P = np.array([[c - d * .052 * (1 - j / 5) + v * .034 * np.sin(np.pi * min(1, (j / 5) * .85 + .12)) ** .7 * k for k in (0, .5, 1)] for j in range(6)])
            ms.append(B.en_cuadro(B.tela(P, .002), .22, 0, .76, 1))
    return B.juntar(*ms)


O = B.E.ORIGEN["espada"]
LARGA, ABAJO = .52, O[2] + .02


def lanza():
    e = np.array([O + [.003 * np.sin(z * 9), .003 * np.cos(z * 7), z] for z in np.linspace(-ABAJO, LARGA, 12)])
    palo = B.tubo(e, np.linspace(.0105, .0125, 12), 9)
    z0 = O + [0, 0, LARGA - .01]
    t = np.linspace(0, 1, 12)
    an = np.interp(t, [0, .14, .22, .34, .5, .75, 1], [.013, .015, .017, .036, .040, .024, .001])
    hoja = B.tubo(z0 + V3(0, 0, .25) * t[:, None], an, 8, achata=.24, arriba=(0, 1, 0), forma=lambda a, i: 1 + .25 * np.cos(2 * a) ** 2 * (t[i] > .3))
    ata = B.tubo(np.array([O + [0, 0, z] for z in np.linspace(LARGA - .07, LARGA + .02, 9)]), [.013, .0165, .015, .0175, .0155, .0175, .015, .0165, .013], 9)
    return B.juntar(B.en_cuadro(palo, 0, 0, .34, 1)), B.juntar(B.en_cuadro(hoja, 0, 0, 1, 1)), ata


# ---------------------------------------------------------------- la piel
F = B.foto_de("old_caucasian_male")


def piel(L):
    foto, fino, medio = B.de_foto(F, L)
    P, V = L.P, L.V0
    gris = foto @ [.3, .5, .2]
    n1, n2, n3 = nubes(P, 7, 4, 1), nubes(P, 30, 4, 2), nubes(P, 130, 3, 3)
    base = mezcla((.80, .64, .49), (.60, .42, .29), paso(-.35, .5, n1 + .35 * n2))
    base = mezcla(base, (.90, .78, .62), .6 * paso(.05, .6, -n1) * paso(.2, .9, L.ao))
    # quemado del sol arriba, rojizo en codos, rodillas, orejas, nariz y nudillos; pálido en la panza
    cabeza = paso(.862, .878, V[:, 2]) * (np.abs(V[:, 0]) < .12)
    panza = paso(.03, -.03, P[:, 1]) * paso(.10, .02, np.abs(V[:, 0])) * paso(.55, .62, V[:, 2]) * paso(.80, .72, V[:, 2])
    base = mezcla(base, (.80, .64, .47), .5 * panza)
    oreja = cabeza * paso(.046, .058, np.abs(V[:, 0]))
    nariz = np.exp(-(((V - [0, -.100, .914]) / [.018, .016, .013]) ** 2).sum(1))
    manos, pies = paso(.27, .30, np.abs(V[:, 0])), paso(.07, .03, V[:, 2])
    rojo = np.clip(.75 * oreja + .55 * nariz + .45 * manos + .35 * pies, 0, 1)
    base = mezcla(base, (.56, .29, .20), rojo * .55)
    # lo hundido, sucio; los lomos, gastados
    hondo = paso(.0, -.0035, L.lomo)
    base = base * (1 - .45 * hondo - .30 * paso(.75, .25, L.ao))[:, None]
    base = base * (1 + .55 * np.clip(medio, -.45, .35) + .55 * np.clip(fino, -.4, .3))[:, None]
    # manchas de vejez y verrugas
    d, _, cual = B.celdas(P, 24, 9, 1.0)
    mancha = paso(.40, .12, d + n2 * .35 + n3 * .15) * (cual > .62)
    base = mezcla(base, (.38, .22, .14), .42 * mancha)
    d, _, cual = B.celdas(P, 42, 12, 1.0)
    verruga = paso(.26, .05, d) * (cual > .86)
    # labios, y el hueco del ojo oscuro
    ojo = np.exp(-(((V * [1, 1, 1] - np.where(V[:, :1] < 0, [[-.017, -.080, .937]], [[.017, -.080, .937]])) / [.014, .03, .009]) ** 2).sum(1))
    base = mezcla(base, (.16, .07, .05), .72 * ojo)
    boca = np.exp(-(((V - [0, -.088, .8935]) / [.026, .02, .0032]) ** 2).sum(1))
    base = mezcla(base, (.22, .08, .06), .75 * boca)
    barro = paso(.16, .0, P[:, 2] + n2 * .05)
    base = mezcla(base, (.20, .13, .08), .65 * barro)
    L.color = base
    # arrugas hondas: la foto manda; y venas en los brazos
    surcos = nubes(P * [1, 1, 2.6], 34, 3, 21)
    arruga = -np.abs(surcos) ** .5
    vena = np.exp(-(np.abs(nubes(P * [1, 1, .55], 17, 2, 31)) / .035) ** 2) * paso(.13, .2, np.abs(V[:, 0])) * (V[:, 2] > .3)
    L.alto = .0040 * np.clip(medio, -.5, .3) + .0026 * np.clip(fino, -.5, .35) + .0011 * arruga * (.4 + .6 * cabeza) + .0004 * n3 + .0042 * verruga + .0013 * vena
    L.color = mezcla(L.color, (.40, .30, .27), .22 * vena)
    L.rug = .56 + .12 * barro + .06 * n2 - .10 * cabeza * paso(.3, .9, L.N[:, 2])
    L.pasa = .5 + .5 * np.clip(oreja * paso(.05, .062, np.abs(V[:, 0])), 0, 1)


def ojos(L):
    v = L.uv[:, 1]
    iris, pupila = paso(.215, .195, v), paso(.075, .060, v)
    L.color = mezcla((.70, .62, .42), (.30, .52, .10), iris)
    L.color = mezcla(L.color, (.10, .22, .03), paso(.16, .21, v) * iris)
    L.color = mezcla(L.color, (.01, .01, .01), pupila)
    L.color = mezcla(L.color, (.45, .10, .06), .55 * paso(.24, .42, v))
    L.rug, L.pasa = np.full(len(v), .13), np.zeros(len(v))
    L.ao = np.maximum(L.ao, .55)


def tela(L):
    B.lienzo_basto(L, (.115, .165, .31), sucio=.42, s=4)
    v = L.uv[:, 1]
    L.color = mezcla(L.color, (.25, .24, .27), .35 * paso(.7, 1, v + nubes(L.P, 40, 2, 5) * .3))


def cinto_(L):
    B.cuero(L, (.34, .20, .12), (.12, .07, .045), 70, 6)


def carcaj_(L):
    B.cuero(L, (.46, .26, .15), (.17, .09, .055), 55, 7)
    v = L.uv[:, 1]
    for c in (.08, .40, .74):
        k = paso(.030, .022, np.abs(v - c))
        L.color, L.alto = mezcla(L.color, (.20, .11, .07), .85 * k), L.alto + .003 * k
    L.color = mezcla(L.color, (.03, .02, .02), (v > .795) * 1.0)


def dardo_(L):
    n = nubes(L.P, 90, 3, 8)
    barba = np.sin((L.uv[:, 1] * 60 + L.uv[:, 0] * 9) * 2 * np.pi)
    L.color = mezcla((.76, .72, .62), (.42, .37, .30), np.clip(.35 + n + .18 * barba, 0, 1))
    L.color = mezcla(L.color, (.30, .19, .11), (L.uv[:, 0] < .21) * 1.0)
    L.rug = np.full(len(n), .8)


def palo_(L):
    L.P = (L.P - O) @ R0 + O
    B.madera(L, (.36, .24, .15), (.13, .08, .05), 2, 9)
    mano = paso(.09, .05, np.abs(L.P[:, 2] - O[2]))
    L.color, L.rug = mezcla(L.color, (.20, .12, .07), .6 * mano), L.rug - .25 * mano


def hoja_(L):
    L.P = (L.P - O) @ R0 + O
    B.hierro(L, .62, .30, 10)
    x = np.abs(L.P[:, 0] - O[0])
    filo = paso(.018, .034, x)
    L.color, L.rug = mezcla(L.color, (.80, .81, .83), .6 * filo), L.rug - .10 * filo
    golpe = nubes(L.P, 55, 2, 11)
    L.alto = L.alto + .0022 * golpe * (1 - filo)


def ata_(L):
    v = L.uv[:, 1]
    hilo = np.sin((v * 26 + L.uv[:, 0]) * 2 * np.pi)
    L.color = mezcla((.50, .40, .27), (.20, .13, .08), np.clip(.45 - .4 * hilo + nubes(L.P, 90, 2, 12) * .4, 0, 1))
    L.alto, L.rug = hilo * .0012, np.full(len(v), .85)


def diente(L):
    B.hueso(L, (.84, .77, .58), (.40, .28, .15), s=13)


INCLINADA = B.unidad(V3(-.25, 0, .97))                      # en la pose de modelado, un poco volcada para afuera: así se la ve en la mano
R0 = np.stack([np.cross([0, 1, 0], INCLINADA), [0, 1, 0], INCLINADA], 1)
palo, hoja, ata = (B.girar(m, R0, O) for m in lanza())


def colmillos():
    """Dos, de abajo, que asoman por las comisuras."""
    ms = []
    q = b.m
    for s in (-1, 1):
        k = np.linalg.norm(q["V0"] - [s * .0165, -.0885, .8925], axis=1).argmin()
        p = q["V"][k]
        ms.append(B.garra(p + [0, .006, -.006], p + [s * .006, -.008, .030], (s * .003, -.007, 0), .0062, 6, 5))
    return B.juntar(*ms)


def unas(que, islas, radio, largo):
    """Una garra corta en la punta de cada dedo. La punta es lo más lejano del dedo en la malla de MakeHuman."""
    m = b.m
    ms, puntas = [], []
    for s in (-1, 1):
        k = (m["V0"][:, 0] * s > 0) & que(m["V0"])
        V0, V, N, W = m["V0"][k], m["V"][k], m["N"][k], m["W"][k]
        libres = np.ones(len(V), bool)
        dirs = islas(V0, s)
        for _ in range(5):
            i = int(np.argmax(np.where(libres, dirs, -9)))
            puntas.append((V[i], N[i], W[i], s))
            libres &= np.linalg.norm(V0 - V0[i], axis=1) > radio
    return puntas


b.sumar(B.Pieza("cuerpo", b.piel(b.region("cadera", "torso", "muslo") & (np.abs(b.m["V"][b.m["T"]].mean(1)[:, 2] - Z_CINTO + .056) < .044)), piel, (6600, 1900, 700), cuida=lambda V: 1 + 2.2 * (V[:, 2] > b.hueso("cabeza")[2]) - .4 * (np.abs(V[:, 0]) > abs(b.hueso("mano_d")[0]))))
for s, c in zip((-1, 1), b.ojos):
    b.sumar(B.Pieza("ojo", B.bola(c + [0, -.0010, 0], b.ojo_r * 1.06, 12, 8, frente=(s * .06, -1, -.04)), ojos, (90, 24, 0), (962, 60, 40, 40), hueso="cabeza", rayos=False))
b.sumar(B.Pieza("colmillos", colmillos(), diente, (96, 40, 0), (1000, 60, 18, 40), hueso="cabeza"),
        B.Pieza("taparrabos", taparrabos(), tela, (1500, 420, 150), (380, 690, 400, 130)),
        B.Pieza("cinto", cinto(), cinto_, (420, 130, 0), (380, 826, 400, 24)),
        B.Pieza("correa", correa(), cinto_, (420, 130, 40), (380, 854, 400, 24)),
        B.Pieza("carcaj", carcaj(), carcaj_, (440, 130, 60), (790, 690, 226, 170), hueso="pecho"),
        B.Pieza("dardos", dardos(), dardo_, (560, 170, 40), (790, 866, 110, 70), hueso="pecho"),
        B.Pieza("palo", palo, palo_, (200, 90, 30), (904, 866, 30, 154), hueso="espada"),
        B.Pieza("hoja", hoja, hoja_, (180, 90, 40), (940, 866, 76, 154), hueso="espada"),
        B.Pieza("atadura", ata, ata_, (150, 40, 0), (380, 884, 60, 60), hueso="espada"))

# ---------------------------------------------------------------- cómo se mueve
Q = b.pose
CAB, giro, curva = Q.CAB, Q.giro, Q.curva
sen, cos = (lambda x: np.sin(2 * np.pi * x)), (lambda x: np.cos(2 * np.pi * x))
PIERNA = float(np.linalg.norm(CAB["pierna_d"] - CAB["muslo_d"]) + np.linalg.norm(CAB["pie_d"] - CAB["pierna_d"]))
BRAZO = float(B.E.LARGO_BRAZO)
Xm = abs(CAB["muslo_d"][0])
K = 1 / (ALTO / b.m["V"][:, 2].max())            # de casilleros a unidades del guion
PASO = .62


def fin(P, ver=True, caida=0.0):
    P.espada_en_mano(ver, inclina=0)
    P.R["espada"] = P.R["espada"] @ R0.T
    P.faldas(1.0, caida)
    return P


def quieto(t, T):
    """Agazapado, apoyado en la lanza; respira hondo, y la cabeza busca a los costados."""
    f = t / T
    r = sen(2 * f)
    P = Q.Pose()
    P.tronco(pos=(.012 * sen(f), .020, -.050 - .006 * r), cadera=(12, -8 + 2 * sen(f), 1.5 * sen(f)), columna=(9 + 1.2 * r, -2, 0), pecho=(13 - 2.2 * r, 2, 0), cabeza=(6 + 2 * r, 24 * sen(f + .05) * (1 - .3 * cos(2 * f)), 4 * sen(f + .3)), mirada=.95)
    for l, s in (("d", -1), ("i", 1)):
        P.hombro(l, 5 + 2.5 * r, 6)
        P.pierna(l, (s * (Xm + .040), -.030 if l == "d" else .045, 0), 0, s * 24, rodilla=(s * .55, -1, .1))
    P.brazo_mango("d", (-.255, -.165, .56 + .004 * r), (-.8, .45, -.5), (-.05, -.10 + .02 * sen(f), 1))
    ho = P.punto("pecho", CAB["brazo_i"])
    P.brazo("i", ho + [.075, -.050 + .010 * sen(f), -BRAZO * .88], (.7, .6, .1), palma=(-1, .1, 0))
    P.mano("i", .55 + .1 * r)
    return fin(P)


def pie(f, largo, alto):
    f %= 1
    A = .60
    if f < A:
        return largo * (f / A - .5) * A / .60, 0.0, curva(f, [(0, -14), (.07, 0), (.38, 4), (A, 42)])
    q = (f - A) / (1 - A)
    s = q * q * (3 - 2 * q)
    return largo * (.5 - s), alto * np.sin(np.pi * q) ** 1.1, curva(q, [(0, 42), (.4, 30), (.85, -14), (1, -14)])


def caminar(t, T):
    """A zancadas y bamboleándose, casi tocando el suelo con los nudillos y la lanza cruzada."""
    f = t / T
    P = Q.Pose()
    P.tronco(pos=(-.030 * sen(f - .03), .030, -.075 + .020 * cos(2 * (f - .30))), cadera=(20, 12 * cos(f), 6 * sen(f)), columna=(15 + 2 * cos(2 * f), -10 * cos(f), -5 * sen(f)), pecho=(17 - 2 * cos(2 * f), -12 * cos(f - .03), -5 * sen(f)),
             cabeza=(8 + 4 * cos(2 * (f - .12)), 4 * cos(f), 3 * sen(f)), mirada=.92)
    largo = PASO * K * .60
    for l, s, d in (("d", -1, 0), ("i", 1, .5)):
        y, z, al = pie(f + d, largo, .085)
        P.hombro(l, 6 + 4 * cos(2 * f), 10 * -cos(f + d))
        P.pierna(l, (s * (Xm + .025), y + .012, z), al, s * 14, rodilla=(s * .45, -1, .2))
    v = -cos(f - .04)                      # el derecho va contra la pierna derecha
    P.brazo_mango("d", P.punto("pecho", CAB["brazo_d"]) + V3(-.085, -.120 - .110 * v, -.240 + .03 * abs(v)), (-.9, .5, .1), (.22, -1, .20 + .14 * sen(f)))
    P.brazo("i", P.punto("pecho", CAB["brazo_i"]) + V3(.085, -.085 + .150 * v, -.275 + .045 * abs(v)), (.9, .5, .15), palma=(-1, .3, 0))
    P.mano("i", .6)
    return fin(P)


# ---------------------------------------------------------------- la pelea, como en 1997
SUELTA = 5 / 12                                                  # cuando sale el tiro: tiros3d.gd lo dibuja desde ahí, con la misma lanza (jabalina)
_M, _H = V3(-.345, -.050, .665), V3(.10, -1, .16)                 # la guardia: la lanza ya apuntando, al costado, y la otra mano adelante para medir
_IZQ = V3(.150, -.330, .670)
_PD, _PI = V3(-(Xm + .050), .090, 0), V3(Xm + .040, -.080, 0)


def _cuerpo(P, pos, inclina, tuerce, cab, pd=(0, 0, 0), ad=0.0, pi=(0, 0, 0), ai=0.0, gira=0.0, ladea=0.0, hombro=(5, 6, 5, 6)):
    P.tronco(pos=pos, cadera=(inclina * .34, tuerce * .36, ladea * .4), columna=(inclina * .30, tuerce * .30, ladea * .3), pecho=(inclina * .36, tuerce * .34, ladea * .3), cabeza=(cab, gira, 0), mirada=.92)
    P.hombro("d", *hombro[:2]), P.hombro("i", *hombro[2:])
    P.pierna("d", _PD + pd, ad, -30, rodilla=(-.6, -1, .1))
    P.pierna("i", _PI + pi, ai, 18, rodilla=(.4, -1, .1))


def guardia(t, T):
    """Agazapado y de costado, la lanza apuntando; la mece apenas, buscando el tiro."""
    f = t / T
    r = sen(f)
    P = Q.Pose()
    _cuerpo(P, (.010 * r, .020 * cos(f) - .008, -.070 - .008 * r), 26 + 2 * r, -30 + 2 * sen(f + .1), 6 + r, gira=2 * sen(f + .2))
    P.brazo_mango("d", _M + V3(0, .016 * sen(f - .12), .006 * r), (-.8, .6, .1), _H + V3(0, 0, .03 * sen(f - .15)))
    P.brazo("i", _IZQ + V3(0, .008 * r, .012 * sen(f + .1)), (.8, .4, -.4), palma=(-.3, -.3, -1))
    P.mano("i", .35 + .1 * r)
    return fin(P)


def atacar(t, T):
    """Se echa atrás y se tuerce, con la mano libre señalando y la lanza baja y lejos; pasa el peso, la trae por encima del hombro y la suelta a los 0,42 s. El brazo sigue de largo y lo dobla
    hasta abajo; al enderezarse saca otra de la espalda."""
    c, g = Ritmo(t), SUELTA
    P = Q.Pose()
    _cuerpo(P, c((0, (0, .012, -.070)), (.20, (-.010, .100, -.095)), (g, (.010, -.095, -.085)), (.56, (.015, -.125, -.140)), (.68, (.01, -.10, -.125)), (1.0, (0, .012, -.070))),
            c((0, 26), (.20, -24), (g, 40), (.56, 82), (.68, 66), (.86, 22), (1.0, 26)), c((0, -30), (.21, -84), (g, 26), (.55, 52), (.68, 40), (.88, -36), (1.0, -30)), c((0, 6), (.20, -8), (g, 10), (.56, 24), (.80, 2), (1.0, 6)),
            ad=c((0, 0), (.20, 0), (g, 40), (.56, 50), (.72, 42), (.92, 0), (1.0, 0)),
            pi=c((0, (0, 0, 0)), (.18, (0, .02, .055)), (.33, (0, -.105, 0)), (.72, (0, -.105, 0)), (.83, (0, -.05, .03)), (.94, (0, 0, 0)), (1.0, (0, 0, 0))), ai=c((0, 0), (.18, -18), (.34, 0), (1.0, 0)),
            hombro=(c((0, 5), (.20, 8), (.36, 20), (.56, 0), (.76, 16), (1.0, 5)), c((0, 6), (.20, -16), (g, 24), (.55, 28), (.76, -12), (1.0, 6)), 5, c((0, 6), (.20, 20), (g, -8), (1.0, 6))))
    puno = c((0, _M), (.10, (-.360, .130, .680)), (.20, (-.320, .320, .790)), (.29, (-.250, .200, .960)), (.36, (-.190, -.110, 1.060)), (g, (-.110, -.390, .950)), (.48, (.000, -.440, .640)), (.56, (.080, -.330, .380)), (.66, (-.080, -.260, .520)),
             (.76, (-.200, .080, .900)), (.81, (-.190, .100, .890)), (.90, (-.260, .070, .760)), (1.0, _M))
    hoja = c((0, _H), (.20, (.14, -1, .30)), (.31, (.08, -1, .14)), (g, (.0, -1, .02)), (.60, (0, -1, -.3)), (.70, (0, -.3, 1)), (.78, (.0, -.25, 1)), (.90, (.06, -1, .55)), (1.0, _H))
    P.brazo_mango("d", puno, c((0, (-.8, .6, .1)), (.22, (-.8, .5, .1)), (.34, (-1, .1, .2)), (g, (-.9, .2, .1)), (.58, (-.8, .4, .2)), (.76, (-.8, -.3, .6)), (1.0, (-.8, .6, .1))), hoja)
    if g < t < .76:
        P.mano("d", 1 - .85 * float(Q.suave(g - .02, g + .13, t)) + .85 * float(Q.suave(.62, .76, t)))
    P.brazo("i", c((0, _IZQ), (.19, (.060, -.440, .960)), (.30, (.180, -.330, .800)), (g, (.330, .060, .600)), (.56, (.330, .180, .640)), (.70, (.300, .040, .560)), (1.0, _IZQ)), c((0, (.8, .4, -.4)), (g, (.8, .4, -.2)), (1.0, (.8, .4, -.4))), palma=(-.5, .1, -1))
    P.mano("i", c((0, .35), (.19, .1), (g, .6), (1.0, .35)))
    fin(P, t <= g or t > .75)
    if .75 < t < .86:                                            # la que saca de la espalda va saliendo de a poco
        P.esc["espada"] = .35 + .65 * float(Q.suave(.74, .86, t))
    return P


def golpeado(t, T):
    """Chico y liviano: el golpe lo tira medio paso atrás, se tapa con el brazo y vuelve."""
    c = Ritmo(t)
    k, z = c((0, 0), (.09, 1), (.25, .42), (.38, -.10), (.5, 0)), c((0, 0), (.14, 1), (.29, .3), (.42, -.12), (.5, 0))
    P = Q.Pose()
    _cuerpo(P, (0, .012 + .060 * k, -.070 - .040 * c((0, 0), (.18, 1), (.5, 0))), 26 - 34 * k, -30 - 18 * k, 6 - 26 * z, pi=(0, 0, .025 * max(k, 0)), ai=-14 * max(k, 0), gira=22 * z, ladea=9 * k)
    P.brazo_mango("d", _M + V3(-.03, .05, .02) * z, (-.8, .6, .1), _H + V3(-.1, .1, .45) * z)
    P.brazo("i", _IZQ + V3(.02, .06, .16) * z, (.8, .4, -.3), palma=(-.3, -.3, -1))
    P.mano("i", .35)
    return fin(P)


def _caida(P, t, sale, cae, donde, hoja, *manos, **k):
    """La lanza en la mano, hasta que se le va."""
    P.espada_en_mano(True, inclina=0)
    P.R["espada"] = P.R["espada"] @ R0.T
    manos_sueltas(Q, P, t, *manos, **k)
    arma_suelta(P, R0, t, sale, cae, donde, hoja, (0, .1, 1), alto=.10)


def morir(t, T):
    """El golpe lo endereza, da un paso atrás, gira y cae de espaldas; pica, y los brazos y la cabeza llegan después. La lanza se le va de la mano."""
    c = Ritmo(t)
    baja = CAB["cadera"][2]
    e = float(Q.suave(.18, .52, t))
    P = Q.Pose()
    P.tronco(pos=c((0, (0, .012, -.070)), (.12, (.01, .07, -.02)), (.30, (.03, .15, -.15)), (.50, (.05, .26, -baja + .110)), (.60, (.05, .27, -baja + .134)), (.72, (.05, .27, -baja + .108)), (1.0, (.05, .27, -baja + .105))),
             cadera=(c((0, 9), (.12, -14), (.30, -38), (.50, -88), (.60, -79), (.74, -84), (1.0, -83)), c((0, -11), (.12, 10), (.50, 24), (1.0, 25)), 0), columna=(c((0, 8), (.12, -14), (.50, 5), (.62, 1), (.76, 5), (1.0, 5)), c((0, -9), (.3, 0), (1.0, 0)), c((0, 0), (.50, 8), (1.0, 8))),
             pecho=(c((0, 9), (.12, -18), (.38, 8), (.50, 3), (.62, -2), (.78, 4), (1.0, 4)), c((0, -10), (.3, 0), (1.0, 0)), 0), cabeza=(c((0, 6), (.12, -34), (.34, -48), (.51, -98), (.63, -76), (.80, -88), (1.0, -88)), c((0, 0), (.50, 20), (1.0, 34)), 0), mirada=.85)
    P.hombro("d", 8), P.hombro("i", 8)
    P.pierna("d", _PD + c((0, (0, 0, 0)), (.22, (0, 0, 0)), (.36, (-.02, -.10, .03)), (.52, (-.04, -.20, .02)), (.62, (-.06, -.22, 0)), (1.0, (-.06, -.22, 0))), c((0, 0), (.24, 0), (.40, -14), (.62, -32), (1.0, -34)), -24, rodilla=(-.5, -.5, 1))
    P.pierna("i", _PI + c((0, (0, 0, 0)), (.10, (0, .05, .05)), (.19, (.01, .18, 0)), (.30, (.02, .14, .03)), (.46, (.06, -.06, .12)), (.62, (.08, -.13, 0)), (1.0, (.08, -.13, 0))), c((0, 0), (.10, 12), (.19, 0), (.31, 16), (.46, -28), (.64, -54), (1.0, -58)), 26, rodilla=(.4, -.4, 1))
    k = c((0, 0), (.12, 1), (1.0, 1))
    P.brazo_mango("d", _M + V3(-.06, .0, .14) * k, (-.8, .6, .1), _H + V3(-.2, .3, .7) * k)
    P.brazo("i", _IZQ + V3(.05, .02, .22) * k, (.8, .4, -.3), palma=(-.3, -.3, -1))
    hd, hi = P.punto("pecho", CAB["brazo_d"]), P.punto("pecho", CAB["brazo_i"])
    _caida(P, t, .13, .56, (-.44, -.02, .022), (.35, -1, 0), .08, .22, hd + c((0, (-.20, -.10, .10)), (.16, (-.26, -.10, .12)), (.34, (-.24, -.10, .24)), (.53, (-.29, .10, -.10)), (.62, (-.29, .10, -.05)), (.74, (-.29, .10, -.10)), (1.0, (-.29, .10, -.10))),
           hi + c((0, (.16, -.18, .10)), (.18, (.22, -.16, .18)), (.36, (.22, -.18, .22)), (.57, (.28, .14, -.10)), (.66, (.28, .14, -.06)), (.79, (.28, .15, -.10)), (1.0, (.28, .15, -.10))), piso=.045)
    P.faldas(.5, e)
    return P


def morir_2(t, T):
    """De atrás: sale despedido para adelante, cae de rodillas y se va de boca con la lanza por delante."""
    c = Ritmo(t)
    baja = CAB["cadera"][2]
    P = Q.Pose()
    P.tronco(pos=c((0, (0, .012, -.070)), (.10, (0, -.06, -.03)), (.30, (0, -.15, -.170)), (.40, (0, -.18, -.190)), (.54, (0, -.25, -baja + .165)), (.63, (0, -.25, -baja + .182)), (.75, (0, -.25, -baja + .163)), (1.0, (0, -.25, -baja + .161))),
             cadera=(c((0, 9), (.10, -8), (.30, 14), (.42, 40), (.54, 91), (.64, 84), (.76, 88), (1.0, 88)), c((0, -11), (.54, 8), (1.0, 8)), 0), columna=(c((0, 8), (.10, -18), (.32, 8), (.44, 16), (.56, 0), (1.0, 1)), c((0, -9), (.5, 0), (1.0, 0)), 0),
             pecho=(c((0, 9), (.11, -20), (.32, 10), (.45, 14), (.56, -4), (.70, 0), (1.0, 0)), c((0, -10), (.5, 0), (1.0, 0)), 0), cabeza=(c((0, 6), (.12, -34), (.38, 28), (.54, 42), (.66, 60), (1.0, 58)), c((0, 0), (.42, 12), (.68, 50), (1.0, 54)), 0), mirada=.85)
    P.hombro("d", 8), P.hombro("i", 8)
    P.pierna("d", _PD + c((0, (0, 0, 0)), (.16, (0, 0, .01)), (.34, (0, .06, .04)), (.54, (-.01, .15, .085)), (1.0, (-.01, .16, .080))), c((0, 0), (.16, 30), (.34, 84), (.54, 128), (1.0, 130)), -14, rodilla=(-.25, -1, -.5))
    P.pierna("i", _PI + c((0, (0, 0, 0)), (.08, (0, 0, .02)), (.18, (0, -.03, 0)), (.29, (0, .08, .06)), (.40, (0, .19, .05)), (.56, (.02, .28, .085)), (1.0, (.02, .29, .080))), c((0, 0), (.18, 6), (.29, 62), (.40, 94), (.56, 130), (1.0, 132)), 12, rodilla=(.25, -1, -.5))
    k = c((0, 0), (.13, 1), (1.0, 1))
    P.brazo_mango("d", _M + V3(-.05, -.06, .14) * k, (-.8, .6, .1), _H + V3(-.1, 0, .2) * k)
    P.brazo("i", _IZQ + V3(.05, .02, .20) * k, (.8, .4, -.3), palma=(-.3, -.3, -1))
    hd, hi = P.punto("pecho", CAB["brazo_d"]), P.punto("pecho", CAB["brazo_i"])
    _caida(P, t, .12, .50, (-.26, -.62, .022), (.30, -1, 0), .10, .24, hd + c((0, (-.20, -.14, .10)), (.16, (-.22, -.20, .16)), (.32, (-.12, -.30, -.16)), (.54, (-.18, -.26, -.10)), (1.0, (-.19, -.25, -.10))),
           hi + c((0, (.16, -.18, .10)), (.18, (.22, -.20, .16)), (.34, (.12, -.28, -.18)), (.56, (.27, -.06, -.10)), (1.0, (.28, -.05, -.10))), palma=(0, -.2, -1), polo=(1, .2, .6), piso=.075)
    P.faldas(1.0, 0)
    return P


if __name__ == "__main__":
    b.sacar({"quieto-loop": (3.0, quieto), "caminar-loop": (.7, caminar), "guardia-loop": (1.4, guardia), "atacar_1": (1.0, atacar), "golpeado": (.5, golpeado), "morir": (1.0, morir), "morir_2": (1.0, morir_2)}, paso=PASO)
