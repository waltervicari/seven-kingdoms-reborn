"""Ick: el duende verde de cara de mono, orejas paradas y pañuelo de cuero, flaco, de manos largas y pies enormes, que pelea a los saltos con una espada corta.
Manda su dibujo de 1997 (original.py ick). Se arma con brutos.py. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import brutos as B
import numpy as np
from fluido import acto, suelto
from brutos import V3, mezcla, nubes, paso, unidad

ALTO = 1.02                            # casilleros, parado derecho


def cara(P, b):
    """Hocico de mono: la boca salida y ancha, la nariz aplastada con los agujeros a la vista, las cejas como una visera y las orejas paradas como cuernos."""
    P = B.empujar(P, (0, -.086, .896), (.032, .030, .018), (0, -.017, .001))             # el hocico
    P = B.agrandar(P, (0, -.096, .892), (.036, .028, .015), (1.60, 1.05, 1.22))
    P = B.empujar(P, (0, -.098, .884), (.022, .014, .006), (0, -.009, 0))                 # el labio de abajo
    P = B.empujar(P, (0, -.108, .921), (.012, .020, .012), (0, .010, .003))              # la punta de la nariz, para adentro y para arriba
    P = B.agrandar(P, (0, -.100, .914), (.018, .022, .010), (1.70, 1.0, 1.1))
    P = B.empujar(P, (0, -.092, .953), (.036, .022, .009), (0, -.011, -.003))            # cejas
    P = B.empujar(P, (.024, -.086, .955), (.012, .018, .008), (.003, -.008, .005))
    P = B.empujar(P, (0, -.078, .984), (.042, .034, .020), (0, .012, -.004))             # poca frente
    P = B.empujar(P, (0, -.080, .872), (.030, .026, .012), (0, -.007, -.003))            # mandíbula
    P = B.empujar(P, (.036, -.045, .888), (.016, .026, .020), (.010, -.002, -.002))
    P = B.empujar(P, (.033, -.068, .926), (.013, .018, .010), (.007, -.009, .002))       # pómulos
    P = B.empujar(P, (.030, -.076, .905), (.010, .016, .010), (-.003, .006, 0))          # y debajo, hundido
    P = B.empujar(P, (.016, -.080, .936), (.010, .012, .008), (.001, .007, 0))
    x = np.abs(P[:, 0])
    k = np.clip((x - .0385) / .0125, 0, 1) * paso(-.036, -.028, P[:, 1]) * paso(.018, .008, P[:, 1]) * paso(.900, .915, P[:, 2]) * paso(.962, .948, P[:, 2])
    a = np.clip((P[:, 2] - .912) / .032, 0, 1.15)
    return P + (k ** 1.1)[:, None] * np.stack([np.sign(P[:, 0]) * (.012 + .010 * a), .006 + .006 * a, -.004 + .082 * a ** 1.5], 1)


b = B.Bruto("ick", dict(edad=.72, musculo=.72, peso=.36, alto=.45, rasgos={"l-ear-shape-pointed": 1, "r-ear-shape-pointed": 1, "l-ear-scale-incr": .8, "r-ear-scale-incr": .8,
                                            "nose-flaring-incr": 1, "nose-compression-compress": 1}, gesto={"cejas_abajo": 1.0, "comisuras_abajo": .9}, asimetria=.8),
            esculpir=cara, alto=ALTO,
            proporciones={"cabeza": 1.52, "cuello": (.70, 1.35, 1.35), "pecho": (.98, 1.12, 1.10), "columna": (.92, .98, 1.06), "cadera": (1, .95, .98), "clavicula": (1.10, 1.1, 1.1),
                          "brazo": (1.16, .98, .98), "antebrazo": (1.24, 1.04, 1.04), "mano": 1.36, "muslo": (.86, .88, .92), "pierna": (.92, 1.0, 1.0), "pie": 1.85})
CAB0 = b.hueso("cabeza")
Z_CINTO = b.hueso("cadera")[2] + .028
C_CAD = np.array([0, b.hueso("cadera")[1], Z_CINTO])
CAD = ("torso", "cadera", "muslo")
medio = lambda k: k[b.m["T"]].mean(1)

# ---------------------------------------------------------------- lo que lleva
_v0 = b.m["V0"]
_V = b.m["V"]


def pelliza():
    """Un chaleco de cuero sin mangas, abierto adelante y con el ruedo roto."""
    z, x, y = _V[:, 2], np.abs(_V[:, 0]), _V[:, 1] - b.hueso("pecho")[1]
    cu, ho = b.hueso("cuello"), abs(b.hueso("brazo_d")[0])
    abre = np.where(y < 0, .010 + .034 * paso(b.hueso("columna")[2] + .02, cu[2] - .01, z) + .003 * np.sin(z * 120), -1)
    ruedo = Z_CINTO - .046 + .010 * np.sin(np.arctan2(_V[:, 0], y) * 7) + .006 * np.sin(np.arctan2(_V[:, 0], y) * 17 + 1)
    campo = np.minimum.reduce([x - abre, z - ruedo, ho * .90 + .05 * paso(cu[2] - .10, cu[2] - .02, z) - x, cu[2] + np.where(y > 0, -.012, -.004) - z - .25 * np.maximum(.035 - x, 0) * (y > 0)])
    return b.cascara(campo, .0105, 6, onda=lambda P: nubes(P, 24, 3, 40) * .0045, donde=b.region("torso", "cadera", "cuello", "brazo"))


def panuelo():
    """El cuero atado a la cabeza: ceñido al cráneo, bajo en la nuca."""
    x, y, z = _v0.T
    campo = np.minimum(z - (.969 - .30 * (y + .085)) + .0015 * np.sin(x * 160), .0445 - np.abs(x))
    campo = np.where((np.abs(x) > .034) & (y < .014) & (y > -.05), np.minimum(campo, z - .962), campo)
    return b.cascara(campo, .0085, 5, onda=lambda P: (nubes(P * [1, 1, .4], 34, 2, 41) + .8 * np.sin(P[:, 2] * 190 + P[:, 0] * 30)) * .0028, donde=b.region("cabeza"), fino=True)


def puntas():
    """El nudo y las dos puntas que cuelgan atrás."""
    c = _V[(np.abs(_v0[:, 0]) < .006) & (_v0[:, 1] > .015) & (np.abs(_v0[:, 2] - .955) < .008)].mean(0) + [0, .010, 0]
    ms = [B.en_cuadro(B.bola(c, .017, 10, 7, (0, 1, 0)), 0, 0, .3, 1)]
    for s, l in ((-1, .135), (1, .105)):
        e = B.curva([c, c + [s * .022, .026, -.02], c + [s * .036, .034, -l * .6], c + [s * .050, .030, -l]], 8)
        an = np.interp(np.linspace(0, 1, 8), [0, .3, .8, 1], [.007, .016, .020, .006])
        P = np.stack([e + np.array([s * .75, .1, .3]) / 1.2 * a * an[:, None] + np.array([0, 1, 0]) * (1 - a * a) * .004 for a in (-1, -.35, .35, 1)], 1)
        ms.append(B.en_cuadro(B.tela(P, .003), .34 if s < 0 else .67, 0, .32, 1))
    m = B.juntar(*ms)
    W = np.zeros((len(m["V"]), len(B.E.HUESOS)))
    k = paso(.005, .05, c[2] - m["V"][:, 2])
    W[:, list(B.E.HUESOS).index("cabeza")], W[:, list(B.E.HUESOS).index("pelo")] = 1 - k, k
    return dict(m, W=W)


def taparrabos():
    """Dos paños retorcidos, adelante y atrás, que salen del cordón."""
    ms = []
    for lado, largo, ancho in ((-1, .190, .062), (1, .160, .074)):
        v = b.contorno(C_CAD, (0, 0, 1), desde=(0, lado, 0), n=48, aire=.012, cuales=CAD)
        sal = np.linspace(-1, 1, 13)
        ang = np.interp(sal * ancho / .115, np.linspace(-1, 1, 25) * 1.6, np.arange(-12, 13))
        arriba = np.array([[np.interp(a % 48, np.arange(49), np.append(v[:, i], v[0, i])) for i in range(3)] for a in ang])
        t = np.linspace(0, 1, 12)
        P = np.zeros((12, 13, 3))
        for i, q in enumerate(t):
            an = 1 - .28 * q + .10 * np.sin(q * 5)
            pl = np.sin(sal * 7 + q * 2.2 * (1 if lado < 0 else -1)) * .010 * q ** .6 + np.sin(sal * 13 + 1) * .004 * q
            P[i] = arriba * [an, 1, 1]
            P[i, :, 1] = arriba[:, 1] * (1 - q * .5) + arriba[:, 1].min() * q * .5 if lado < 0 else arriba[:, 1] * (1 - q * .5) + arriba[:, 1].max() * q * .5
            P[i, :, 1] += pl + lado * .010 * np.sin(q * np.pi)
            P[i, :, 2] -= q * (largo - .045 * np.abs(sal) ** 1.5 + .010 * np.sin(sal * 11) + .008 * np.sin(sal * 23))
        if lado < 0:
            P = P[:, ::-1]
        ms.append(B.en_cuadro(B.tela(P, .004), 0 if lado < 0 else .5, 0, .49, 1))
    m = B.juntar(*ms)
    W = np.zeros((len(m["V"]), len(B.E.HUESOS)))
    N = list(B.E.HUESOS)
    baja = np.clip((Z_CINTO - m["V"][:, 2]) / .10, 0, 1) ** .8 * .92
    der, atras = paso(.04, -.04, m["V"][:, 0]), (m["V"][:, 1] > C_CAD[1]) * 1.0
    W[:, N.index("cadera")] = 1 - baja
    for l, kl in (("d", der), ("i", 1 - der)):
        for q, kq in (("del", 1 - atras), ("tra", atras)):
            W[:, N.index(f"falda_{q}_{l}")] = baja * kl * kq
    return dict(m, W=W)


def cordon():
    v = b.contorno(C_CAD + [0, 0, .004], unidad(V3(.06, 0, 1)), n=44, aire=.014, cuales=CAD)
    m = B.tubo(np.concatenate([v, v[:2]]), .0100, 8, tapas=False)
    return dict(m, W=b.cerca_de(m["V"])[0])


# la vaina, colgada del cordón a la izquierda y para atrás
VA = b.contorno(C_CAD, (0, 0, 1), desde=(1, .25, 0), n=40, aire=.022, cuales=CAD)[0] + [0, 0, -.012]
VD = unidad(V3(.10, .78, -.62))


def vaina():
    t = np.linspace(-.02, .40, 9)
    e = VA + VD * t[:, None]
    r = np.interp(t, [-.02, 0, .30, .38, .40], [.024, .024, .020, .014, .004])
    return B.tubo(e, r, 8, achata=.42, arriba=unidad(np.cross(VD, [0, 0, 1])))


O = B.E.ORIGEN["espada"]


def espada():
    t = np.linspace(0, 1, 11)
    e = O + V3(0, 0, .055) + V3(0, 0, .43) * t[:, None] + V3(0, -.020, 0) * (t ** 2)[:, None]
    an = np.interp(t, [0, .5, .78, .93, 1], [.026, .029, .034, .020, .001])
    hoja = B.tubo(e, an, 8, achata=.20, arriba=(1, 0, 0), forma=lambda a, i: 1 + .22 * np.cos(2 * a) ** 2)
    cruz = B.tubo(O + np.array([[0, y, .050 + .10 * abs(y) + .9 * y * y] for y in np.linspace(-.082, .082, 9)]), [.013, .014, .012, .012, .015, .012, .012, .014, .013], 8, achata=.75)
    puno = B.tubo(np.array([O + [0, 0, z] for z in np.linspace(-.052, .050, 8)]), [.0105, .012, .0115, .0125, .0115, .0125, .012, .012], 9)
    pomo = B.bola(O + [0, 0, -.064], .019, 10, 7, (0, 0, -1))
    return hoja, B.juntar(B.en_cuadro(cruz, 0, 0, .6, 1), B.en_cuadro(pomo, .62, 0, .38, 1)), puno


# ---------------------------------------------------------------- las pieles
F = B.foto_de("old_african_male")


def piel(L):
    foto, fino, medio_ = B.de_foto(F, L)
    P, V = L.P, L.V0
    n1, n2, n3 = nubes(P, 8, 4, 1), nubes(P, 32, 4, 2), nubes(P, 140, 3, 3)
    base = mezcla((.40, .46, .25), (.17, .23, .12), paso(-.30, .40, n1 + .45 * n2))
    # la panza, las palmas y el hocico, pálidos; el lomo, casi negro
    cabeza = paso(.862, .878, V[:, 2]) * (np.abs(V[:, 0]) < .12)
    atras = paso(-.2, .8, L.N[:, 1])
    panza = paso(.02, -.05, P[:, 1]) * paso(.10, .02, np.abs(V[:, 0])) * paso(.50, .60, V[:, 2]) * paso(.84, .76, V[:, 2])
    hocico = np.exp(-(((V - [0, -.092, .898]) / [.034, .03, .020]) ** 2).sum(1))
    base = mezcla(base, (.62, .62, .42), np.clip(.55 * panza + .55 * hocico * (n2 > -.6), 0, 1))
    base = mezcla(base, (.10, .15, .08), .55 * atras * (1 - cabeza))
    # articulaciones y lomos gastados, gris hueso, como en su lámina
    claro = paso(.0004, .0042, L.lomo)
    base = mezcla(base, (.70, .74, .56), .42 * claro)
    pies = paso(.065, .03, V[:, 2])
    base = mezcla(base, (.36, .38, .32), .60 * pies)
    manos = paso(.27, .30, np.abs(V[:, 0]))
    base = mezcla(base, (.28, .33, .24), .45 * manos)
    hondo = paso(0, -.0035, L.lomo)
    base = base * (1 - .42 * hondo - .34 * paso(.75, .22, L.ao))[:, None]
    base = base * (1 + .95 * np.clip(medio_, -.45, .35) + .8 * np.clip(fino, -.4, .3))[:, None]
    oreja = cabeza * paso(.046, .056, np.abs(V[:, 0]))
    base = mezcla(base, (.42, .30, .20), .38 * oreja * paso(.9, .3, L.ao))
    ojo = np.exp(-(((V - np.where(V[:, :1] < 0, [[-.017, -.080, .937]], [[.017, -.080, .937]])) / [.014, .03, .009]) ** 2).sum(1))
    base = mezcla(base, (.07, .05, .04), .80 * ojo)
    boca = np.exp(-(((V - [0, -.088, .8935]) / [.026, .02, .0030]) ** 2).sum(1))
    base = mezcla(base, (.13, .05, .05), .85 * boca)
    nariz = sum(np.exp(-(((V - [s * .007, -.094, .908]) / [.0040, .012, .0032]) ** 2).sum(1)) for s in (-1, 1))
    base = mezcla(base, (.03, .03, .02), np.clip(nariz, 0, 1) * .85)
    d, borde, cual = B.celdas(P, 46, 9, 1.0)
    verruga = paso(.28, .05, d) * (cual > .80)
    base = mezcla(base, (.20, .22, .10), .5 * verruga)
    barro = paso(.13, .0, P[:, 2] + n2 * .04)
    base = mezcla(base, (.20, .14, .09), .55 * barro)
    L.color = base
    # piel de sapo: un empedrado fino, más grueso en el lomo
    d2, borde2, _ = B.celdas(P, 120, 14)
    vena = np.exp(-(np.abs(nubes(P * [1, 1, .55], 17, 2, 31)) / .035) ** 2) * paso(.13, .2, np.abs(V[:, 0])) * (V[:, 2] > .3)
    surcos = -np.abs(nubes(P * [1, 1, 3.0], 38, 3, 21)) ** .5
    L.alto = .0040 * np.clip(medio_, -.5, .3) + .0024 * np.clip(fino, -.5, .35) + .0012 * surcos * (.35 + .65 * cabeza) + .0006 * paso(.0, .25, borde2) * (.5 + .8 * atras) + .0045 * verruga + .0014 * vena
    L.rug = .50 + .16 * barro + .07 * n2 - .08 * cabeza
    L.pasa = .5 + .5 * oreja * paso(.05, .062, np.abs(V[:, 0]))


def ojos(L):
    v = L.uv[:, 1]
    L.color = mezcla((.78, .60, .22), (.80, .26, .04), paso(.24, .21, v))
    L.color = mezcla(L.color, (.30, .05, .01), paso(.17, .22, v) * paso(.25, .22, v))
    L.color = mezcla(L.color, (.01, .01, .01), paso(.090, .075, v))
    L.color = mezcla(L.color, (.35, .06, .04), .6 * paso(.27, .42, v))
    L.rug, L.ao = np.full(len(v), .12), np.maximum(L.ao, .6)


def chaleco(L):
    B.cuero(L, (.56, .33, .19), (.20, .11, .065), 48, 6)
    n = nubes(L.P, 14, 3, 44)
    L.color = mezcla(L.color, (.70, .46, .27), .35 * paso(.1, .6, n))
    L.alto += .0022 * nubes(L.P * [1, 1, .5], 24, 3, 45)
    # costuras a los lados y en la espalda
    for x0 in (0, .085):
        x = np.abs(np.abs(L.P[:, 0]) - x0)
        k = paso(.0045, .0015, x) * (L.N[:, 1] > .1)
        p = .5 + .5 * np.sin(L.P[:, 2] * 2 * np.pi / .016)
        L.alto += -.0016 * k + .0022 * k * paso(.5, .8, p)
        L.color = mezcla(L.color, (.12, .07, .04), .7 * k * paso(.7, .4, p))
        L.color = mezcla(L.color, (.62, .52, .36), .8 * k * paso(.6, .85, p))


def panuelo_(L):
    B.cuero(L, (.62, .33, .17), (.25, .12, .06), 80, 8)
    L.alto += .0004 * np.sin(L.P[:, 2] * 260 + 3 * nubes(L.P, 20, 2, 46))


def pano(L):
    B.lienzo_basto(L, (.62, .36, .29), (30, 40), sucio=.6, s=4)
    v = L.uv[:, 1]
    L.color = mezcla(L.color, (.22, .13, .09), .55 * paso(.55, 1.0, v + nubes(L.P, 40, 2, 5) * .3))


def cordon_(L):
    u = (L.uv[:, 1] * 60 + L.uv[:, 0] * 2) * 2 * np.pi
    t = np.sin(u)
    L.color = mezcla((.66, .42, .33), (.26, .14, .10), np.clip(.45 - .45 * t + .4 * nubes(L.P, 70, 2, 7), 0, 1))
    L.alto, L.rug = t * .0016, np.full(len(t), .85)


def vaina_(L):
    B.cuero(L, (.30, .20, .13), (.10, .065, .04), 70, 15)
    v = L.uv[:, 1]
    k = np.clip(paso(.17, .15, v) + paso(.80, .82, v) + paso(.035, .025, np.abs(v - .48)), 0, 1)
    c, r, m, a = L.color, L.rug, L.metal, L.alto
    B.hierro(L, .70, .22, 16)
    L.color, L.rug, L.metal, L.alto = mezcla(c, L.color, k), r * (1 - k) + L.rug * k, m * (1 - k) + L.metal * k, a + k * .003


def hoja_(L):
    B.hierro(L, .66, .22, 10)
    y = np.abs(L.P[:, 1] - O[1] + .020 * np.clip((L.P[:, 2] - O[2] - .055) / .43, 0, 1) ** 2)
    canal = paso(.0065, .003, y) * paso(.70, .5, L.uv[:, 1])
    filo = paso(.016, .026, y)
    L.color, L.rug = mezcla(L.color, (.82, .83, .85), .6 * filo), L.rug - .10 * filo
    L.alto = -.002 * canal + .0012 * nubes(L.P, 60, 2, 11)
    L.color = mezcla(L.color, (.20, .14, .11), .35 * canal)


def bronce(L):
    n = nubes(L.P, 50, 3, 17)
    k = np.clip(paso(.1, .6, n + (.6 - L.ao)), 0, 1)
    L.color = mezcla((.60, .36, .22), (.20, .16, .10), k)
    L.metal, L.rug, L.alto = 1 - .7 * k, .42 + .3 * k, n * .0014


def puno_(L):
    t = np.sin(L.uv[:, 1] * 2 * np.pi * 11 + L.uv[:, 0] * 6.28)
    L.color = mezcla((.32, .20, .13), (.11, .07, .05), np.clip(.4 - .5 * t, 0, 1))
    L.alto, L.rug = t * .0013, np.full(len(t), .7)


def diente(L):
    B.hueso(L, (.84, .78, .58), (.42, .32, .16), s=13)


def colmillos():
    ms = []
    for s in (-1, 1):
        for x, z, l, r in ((.0085, .8965, -.011, .0034), (.0170, .8900, .019, .0050)):      # los de arriba caen, los de abajo suben
            k = np.linalg.norm(_v0 - [s * x, -.0870, z], axis=1).argmin()
            p = _V[k]
            ms.append(B.garra(p + [0, .006, -.25 * l], p + [s * .003, -.004, l], (0, -.004, 0), r, 6, 5))
    return B.juntar(*ms)


H0 = unidad(V3(-.30, -.12, .94))
R0 = np.stack([np.cross([0, 1, 0], H0) / np.linalg.norm(np.cross([0, 1, 0], H0)), np.zeros(3), H0], 1)
R0[:, 1] = np.cross(R0[:, 2], R0[:, 0])
hoja, cruz, puno = (B.girar(m, R0, O) for m in espada())
_des = lambda f: (lambda L: (setattr(L, "P", (L.P - O) @ R0 + O), f(L)))

tapa = b.region("torso", "cadera") & (medio(_V[:, 2]) > Z_CINTO + .02) & (medio(_V[:, 2]) < b.hueso("cuello")[2] - .10) & (medio(_V[:, 1]) > .018 + b.hueso("pecho")[1])
tapa |= b.region("cabeza") & (medio(_v0[:, 2] + .30 * (_v0[:, 1] + .085)) > .981) & (np.abs(medio(_v0[:, 0])) < .036)
b.sumar(B.Pieza("cuerpo", b.piel(tapa), piel, (6600, 1900, 640), cuida=lambda V: 1 + 2.2 * (V[:, 2] > CAB0[2]) - .4 * (np.abs(V[:, 0]) > abs(b.hueso("mano_d")[0]))))
for s, c in zip((-1, 1), b.ojos):
    b.sumar(B.Pieza("ojo", B.bola(c + [0, -.0014, 0], b.ojo_r * 1.08, 12, 8, frente=(s * .06, -1, -.02)), ojos, (90, 24, 0), (962, 60, 40, 40), hueso="cabeza", rayos=False))
b.sumar(B.Pieza("colmillos", colmillos(), diente, (180, 40, 0), (1000, 60, 18, 40), hueso="cabeza"),
        B.Pieza("chaleco", pelliza(), chaleco, (1700, 470, 170), (380, 690, 330, 210)),
        B.Pieza("panuelo", panuelo(), panuelo_, (620, 190, 70), (716, 690, 160, 130)),
        B.Pieza("puntas", puntas(), panuelo_, (300, 90, 40), (716, 826, 160, 60)),
        B.Pieza("taparrabos", taparrabos(), pano, (760, 220, 60), (380, 906, 330, 114)),
        B.Pieza("cordon", cordon(), cordon_, (480, 130, 0), (716, 892, 300, 22)),
        B.Pieza("vaina", vaina(), vaina_, (180, 80, 40), (882, 690, 60, 196), hueso="vaina"),
        B.Pieza("hoja", hoja, _des(hoja_), (170, 80, 40), (948, 690, 60, 196), hueso="espada"),
        B.Pieza("cruz", cruz, _des(bronce), (260, 80, 20), (716, 920, 130, 60), hueso="espada"),
        B.Pieza("puno", puno, puno_, (150, 40, 0), (852, 920, 50, 60), hueso="espada"))

# ---------------------------------------------------------------- cómo se mueve
Q = b.pose
CAB, giro, curva = Q.CAB, Q.giro, Q.curva
sen, cos = (lambda x: np.sin(2 * np.pi * x)), (lambda x: np.cos(2 * np.pi * x))
BRAZO = float(B.E.LARGO_BRAZO)
Xm = abs(CAB["muslo_d"][0])
K = b.m["V"][:, 2].max() / ALTO                  # de casilleros a unidades del guion
PASO = .78
G_PUNO, G_HOJA = V3(-.285, -.150, .44), V3(-.34, -.86, .30)


def fin(P, vuelo=0.0, caida=0.0):
    P.espada_en_mano(True, inclina=8)
    P.R["espada"] = P.R["espada"] @ R0.T
    P.faldas(.9, caida)
    P.hijo("vaina", Q.giro(Q.X, vuelo))
    return P


def quieto(t, T):
    """En cuclillas, inquieto: se balancea, mueve los dedos y tuerce la cabeza de golpe, como un pájaro."""
    f = t / T
    r = sen(2 * f)
    P = Q.Pose()
    mira = curva(f, [(0, -18), (.12, -20), (.20, 26), (.46, 30), (.54, 4), (.80, -2)], 1)
    P.tronco(pos=(.020 * sen(f), .010, -.075 - .008 * sen(2 * f + .2)), cadera=(14, -10 + 3 * sen(f), 3 * sen(f)), columna=(10 + r, -2, 0), pecho=(12 - 2 * r, 2, -2 * sen(f)), cabeza=(2 + 2 * r, mira, curva(f, [(0, -8), (.2, 10), (.5, 4), (.8, -4)], 1)), mirada=.96)
    for l, s in (("d", -1), ("i", 1)):
        P.hombro(l, 3 + 2 * r, 8)
        P.pierna(l, (s * (Xm + .060), -.050 if l == "d" else .055, 0), 0, s * 28, rodilla=(s * .75, -1, .1))
    P.brazo_mango("d", G_PUNO + [.006 * sen(f), 0, .010 * r], (-.9, .5, -.2), G_HOJA + [.05 * sen(f + .1), 0, .07 * sen(2 * f + .2)])
    ho = P.punto("pecho", CAB["brazo_i"])
    P.brazo("i", ho + [.115 + .01 * sen(f), -.155 + .012 * sen(2 * f), -BRAZO * .70], (.8, .6, .1), palma=(-.5, .2, -1))
    P.mano("i", .40 + .28 * sen(4 * f))
    return fin(P, 2 * sen(f))


def pie(f, largo, alto):
    f %= 1
    A = .50
    if f < A:
        return largo * (f / A - .5) * A / .5, 0.0, curva(f, [(0, -16), (.06, 0), (.30, 5), (A, 50)])
    q = (f - A) / (1 - A)
    s = q * q * (3 - 2 * q)
    return largo * (.5 - s), alto * np.sin(np.pi * q) ** 1.1, curva(q, [(0, 50), (.4, 36), (.85, -16), (1, -16)])


def caminar(t, T):
    """Al trote y agachado, con los brazos revoleados: a cada paso casi salta."""
    f = t / T
    P = Q.Pose()
    P.tronco(pos=(-.024 * sen(f - .03), .040, -.085 + .034 * cos(2 * (f - .34))), cadera=(24, 14 * cos(f), 6 * sen(f)), columna=(14 + 3 * cos(2 * f), -11 * cos(f), -5 * sen(f)), pecho=(14 - 3 * cos(2 * f), -14 * cos(f - .03), -5 * sen(f)),
             cabeza=(4 + 5 * cos(2 * (f - .12)), 4 * cos(f), 4 * sen(f)), mirada=.94)
    largo = PASO * K * .50
    for l, s, d in (("d", -1, 0), ("i", 1, .5)):
        y, z, al = pie(f + d, largo, .11)
        P.hombro(l, 5 + 4 * cos(2 * f), 12 * -cos(f + d))
        P.pierna(l, (s * (Xm + .030), y + .010, z), al, s * 12, rodilla=(s * .40, -1, .25))
    v = -cos(f - .04)
    P.brazo_mango("d", P.punto("pecho", CAB["brazo_d"]) + V3(-.150, -.050 - .140 * v, -.200 + .04 * abs(v)), (-.9, .5, .2), (-.30, -1, -.10 + .22 * v))
    P.brazo("i", P.punto("pecho", CAB["brazo_i"]) + V3(.150, -.060 + .190 * v, -.200 + .060 * abs(v)), (.9, .5, .25), palma=(-.6, .2, -1))
    P.mano("i", .30)
    return fin(P, -14 - 8 * cos(2 * f))


# ---- la pelea: liviano y nervioso. Casi todo lo hace el brazo de la espada; el cuerpo lo sigue
MI = (.140, -.190, -BRAZO * .42)                          # la mano izquierda, desde su hombro: abierta y adelantada, para no caerse
G = dict(pos=(0, .010, -.100), cadera=(15, -12, 0), columna=(10, -2, 0), pecho=(9, 0, 0), cabeza=(2, 10, 0), hd=(6, 6), hi=(6, 6), pd=(-(Xm + .060), .080, 0), ad=0, pi=(Xm + .060, -.085, 0), ai=0,
         puno=(-.235, -.250, .560), hoja=(-.05, -.80, .62), codo=(-.8, .3, -.4), mi=MI, dedos=.25, vaina=0)


def pelea(v):
    P = Q.Pose()
    P.tronco(pos=v.pos, cadera=v.cadera, columna=v.columna, pecho=v.pecho, cabeza=v.cabeza, mirada=.92)
    P.hombro("d", *v.hd), P.hombro("i", *v.hi)
    P.pierna("d", v.pd, v.ad, -28, rodilla=(-.7, -1, .1))
    P.pierna("i", v.pi, v.ai, 22, rodilla=(.55, -1, .1))
    P.brazo_mango("d", v.puno, v.codo, unidad(v.hoja))
    P.brazo("i", P.punto("pecho", CAB["brazo_i"]) + v.mi, (.8, .6, .1), palma=(-.4, .2, -1))
    P.mano("i", v.dedos)
    return fin(P, v.vaina)


def guardia(t, T):
    """Rebota en las puntas de los pies y hace bailar la espada; no se queda quieto nunca."""
    f = t / T
    v = acto(1, G)(0)
    a, b, c = sen(f), 1 - cos(f), 1 - cos(2 * f)                # valen cero al empezar: de ahí salen los golpes
    v.pos = v.pos + V3(.022 * a, 0, .013 * c)
    v.cadera = v.cadera + V3(-1.5 * c, 5 * a, 3 * a)
    v.pecho = v.pecho + V3(1.5 * c, -3 * a, -2 * a)
    v.cabeza = v.cabeza + V3(0, -5 * b, 6 * a)
    v.ad, v.ai = 5 * c, 5 * c
    v.puno = v.puno + V3(.012 * a, -.010 * b, .012 * c)
    v.hoja = v.hoja + V3(.16 * a, 0, .07 * sen(2 * f))
    v.mi = v.mi + V3(.010 * a, -.012 * b, .016 * c)
    v.dedos = .25 + .12 * b
    return pelea(v)


# El tajo de arriba: se para derecho con la espada atrás de la cabeza y la baja con el brazo entero estirado. Llega la espada, no la cabeza. Toca a los 0,417 s y sigue hasta casi el suelo
_tajo = acto(.8, G,
             (.10, dict(pos=(0, .020, -.120), puno=(-.270, -.170, .640), hoja=(-.10, -.45, .90))),
             (.24, dict(pos=(-.012, .055, -.015), cadera=(-6, -20, 0), columna=(-9, -8, 0), pecho=(-10, -12, 0), cabeza=(-6, 10, 0), hd=(26, -6), hi=(8, 16), pd=(-(Xm + .060), .100, 0), pi=(Xm + .060, -.060, .045), ai=-8, puno=(-.150, .045, 1.040), hoja=(.05, .70, .70), codo=(-.9, .2, .3), mi=(.130, -.265, -.040), vaina=6)),
             (.33, dict(pos=(-.004, .010, -.020), cadera=(1, -8, 0), columna=(-3, -2, 0), pecho=(-4, -4, 0), hd=(28, 8), pi=(Xm + .060, -.160, .040), ai=-8, puno=(-.095, -.150, 1.080), hoja=(.03, .15, 1), codo=(-.9, .1, .2))),
             (.4167, dict(pos=(.010, -.115, -.075), cadera=(14, 8, 0), columna=(6, 6, 0), pecho=(7, 14, 0), cabeza=(4, -4, 0), hd=(10, 28), hi=(3, -10), pi=(Xm + .060, -.235, 0), ai=0, pd=(-(Xm + .060), .110, 0), ad=30, puno=(-.045, -.580, .690), hoja=(.03, -1, -.02), codo=(-.8, .3, -.5), mi=(.185, .120, -.150), vaina=-20)),
             (.475, dict(pos=(.010, -.125, -.130), cadera=(23, 12, 0), columna=(13, 7, 0), pecho=(14, 16, 0), hd=(4, 24), ad=36, puno=(.000, -.500, .400), hoja=(.08, -1, -.42), mi=(.190, .165, -.110), vaina=-26)),
             (.55, dict(pos=(.010, -.115, -.140), cadera=(24, 12, 0), puno=(.010, -.480, .360), hoja=(.10, -1, -.46))),
             (.67, dict(pos=(.004, -.015, -.115), cadera=(19, -2, 0), columna=(12, 1, 0), pecho=(11, 5, 0), hd=(5, 12), pi=(Xm + .060, -.135, .035), ai=-4, ad=8, puno=(-.150, -.350, .450), hoja=(.00, -.95, .15))),
             tarde=dict(cabeza=.02, mi=.03, vaina=.035))

# El salto: se agazapa, salta con las patas recogidas, se tiende en el aire detrás de la espada y cae sobre el otro. La clava a los 0,5 s, justo al pisar
_salto = acto(28 / 30, G,
              (.15, dict(pos=(0, .050, -.215), cadera=(27, -14, 0), columna=(16, -4, 0), pecho=(14, -4, 0), cabeza=(2, 10, 0), hd=(4, -10), ad=18, ai=10, puno=(-.290, .030, .440), hoja=(-.15, -.95, .30), mi=(.170, .080, -.230))),
              (.26, dict(pos=(0, .015, .060), cadera=(6, -20, 0), columna=(-8, -8, 0), pecho=(-10, -10, 0), cabeza=(-4, 8, 0), hd=(26, -4), pd=(-(Xm + .060), .120, .070), ad=58, pi=(Xm + .060, -.060, .090), ai=44, puno=(-.170, .000, 1.120), hoja=(.00, .45, .90), codo=(-.9, .2, .3), mi=(.190, -.220, .080), vaina=20)),
              (.38, dict(pos=(0, -.050, .185), cadera=(24, -10, 0), columna=(4, -2, 0), pecho=(2, 0, 0), cabeza=(8, 0, 0), hd=(24, 18), pd=(-(Xm + .055), .270, .330), ad=62, pi=(Xm + .065, .060, .260), ai=40, puno=(-.095, -.300, 1.110), hoja=(.02, -.55, .85), codo=(-.9, .1, .1), mi=(.215, -.090, .070), vaina=10)),
              (.50, dict(pos=(.008, -.140, -.060), cadera=(27, 8, 0), columna=(10, 6, 0), pecho=(9, 12, 0), cabeza=(8, -4, 0), hd=(8, 28), pd=(-(Xm + .060), .170, .030), ad=40, pi=(Xm + .060, -.180, 0), ai=0, puno=(-.045, -.540, .640), hoja=(.03, -1, -.16), codo=(-.8, .3, -.4), mi=(.200, .100, -.090), vaina=-30)),
              (.57, dict(pos=(.010, -.120, -.175), cadera=(33, 11, 0), columna=(15, 6, 0), pecho=(14, 14, 0), hd=(4, 24), pd=(-(Xm + .060), .165, 0), ad=34, pi=(Xm + .060, -.180, 0), puno=(.000, -.470, .360), hoja=(.08, -1, -.36), mi=(.185, -.080, -.200), vaina=-22)),
              (.65, dict(pos=(.010, -.105, -.165), puno=(-.005, -.460, .370), pi=(Xm + .060, -.180, 0), pd=(-(Xm + .060), .165, 0))),
              (.79, dict(pos=(.004, -.020, -.120), cadera=(20, -4, 0), columna=(12, 0, 0), pecho=(11, 3, 0), hd=(5, 12), pd=(-(Xm + .060), .120, .035), ad=14, pi=(Xm + .060, -.140, 0), puno=(-.160, -.340, .470), hoja=(.00, -.95, .25))),
              (.86, dict(pd=(-(Xm + .060), .085, 0), ad=2, pi=(Xm + .060, -.105, .025))),
              tarde=dict(cabeza=.02, mi=.02, vaina=.035))

# Le dan: no pesa nada, así que lo levanta del suelo y lo corre para atrás
_golpe = acto(.5, G,
              (.10, dict(pos=(-.012, .075, -.030), cadera=(-9, 8, -5), columna=(-14, 6, -4), pecho=(-17, 10, -5), cabeza=(-24, 26, -10), hd=(18, 8), hi=(18, 8), pd=(-(Xm + .060), .120, .030), ad=20, pi=(Xm + .065, -.075, .070), ai=-14, puno=(-.330, -.190, .760), hoja=(-.50, -.40, .85), mi=(.250, -.170, .080), dedos=0, vaina=24)),
              (.22, dict(pos=(-.006, .070, -.150), cadera=(17, -2, -2), columna=(12, 0, 0), pecho=(12, 4, 0), cabeza=(-2, 14, -6), pd=(-(Xm + .062), .150, 0), ad=10, pi=(Xm + .062, -.050, 0), ai=0, puno=(-.300, -.220, .560), hoja=(-.25, -.75, .55), mi=(.190, -.150, -.170), vaina=-12)),
              (.36, dict(pos=(-.002, .030, -.095), pd=(-(Xm + .060), .110, .025), ad=8, pi=(Xm + .060, -.075, 0))),
              tarde=dict(cabeza=.02, mi=.02, vaina=.03))


def atacar_1(t, T):
    return pelea(_tajo(t))


def atacar_2(t, T):
    return pelea(_salto(t))


def golpeado(t, T):
    return pelea(_golpe(t))


# ---- las caídas
BAJA = CAB["cadera"][2]
M_ = {k: v for k, v in G.items() if k != "mi"} | dict(gd=-28, rd=(-.7, -1, .1), gi=22, ri=(.55, -1, .1), md=G["puno"], mi=MI, ci=(.8, .6, .1))


def acostada(donde, hacia):
    """La espada tirada de plano: su cara ancha mira arriba."""
    z = unidad(V3(*hacia))
    x = unidad(np.cross([0, 0, 1], z))
    return np.stack([x, np.cross(z, x), z], 1) @ giro(Q.Z, 90) @ R0.T, V3(*donde)


def tirado(v, t, piso, echa=-60, t0=None, espada=None):
    """Hasta t0 la espada va en la mano; después, por su cuenta. echa: cuánto se recuesta la vaina contra la pierna."""
    P = Q.Pose()
    P.tronco(pos=v.pos, cadera=v.cadera, columna=v.columna, pecho=v.pecho, cabeza=v.cabeza, mirada=.85)
    P.hombro("d", *v.hd), P.hombro("i", *v.hi)
    P.pierna("d", v.pd, v.ad, v.gd, rodilla=v.rd)
    P.pierna("i", v.pi, v.ai, v.gi, rodilla=v.ri)
    P.brazo_mango("d", V3(v.md[0], v.md[1], max(v.md[2], .075)), v.codo, unidad(v.hoja))
    q = P.punto("pecho", CAB["brazo_i"]) + v.mi
    P.brazo("i", V3(q[0], q[1], max(q[2], .075)), v.ci, palma=(0, -.2, -1))
    P.mano("i", v.dedos)
    fin(P, v.vaina * (1 - piso) + echa * piso, piso)
    if t0 is not None:
        P.mano("d", .35 * float(Q.suave(t0, t0 + .12, t)) + 1 - float(Q.suave(t0, t0 + .12, t)))
        if t > t0:
            R, h = espada(t)
            P.suelto("espada", h, R)
    return P


def _vuela(a, piso, echa, t0, reposo):
    d = [tirado(a(t0 + q), t0 + q, piso(t0 + q), echa) for q in (-.015, .015)]
    m = tirado(a(t0), t0, piso(t0), echa)
    return suelto(t0, (m.R["espada"], m.h["espada"]), (d[1].h["espada"] - d[0].h["espada"]) / .03, reposo, g=7.0)


# De frente: sale despedido, los pies en el aire, la espada se le va de la mano, y cae de espaldas con los brazos abiertos. Un último espasmo en la pierna
_espaldas = acto(1.0, M_,
                 (.11, dict(pos=(.010, .085, -.010), cadera=(-20, 4, 0), columna=(-19, 0, 0), pecho=(-22, 6, 0), cabeza=(-42, 10, -4), hd=(16, 6), hi=(18, 6), md=(-.330, -.110, .960), hoja=(-.45, -.10, 1), codo=(-.8, .4, .2), mi=(.250, -.170, .180), dedos=0, pd=(-(Xm + .065), .050, .030), ad=16, pi=(Xm + .070, -.170, .110), ai=-26)),
                 (.27, dict(pos=(.024, .195, -.130), cadera=(-46, 8, 0), columna=(-6, 0, -3), pecho=(-2, 4, 0), cabeza=(-44, 6, -4), md=(-.400, .060, .900), hoja=(-.70, .20, .80), mi=(.260, -.110, .230), pd=(-(Xm + .080), -.070, .190), ad=-14, rd=(-.6, -.6, .8), pi=(Xm + .080, -.250, .270), ai=-40, ri=(.65, -.7, .8))),
                 (.45, dict(pos=(.034, .272, -BAJA + .100), cadera=(-85, -8, 0), columna=(4, 0, -8), pecho=(1, 0, 0), cabeza=(-94, -14, 0), hd=(8, 0), hi=(8, 0), md=(-.410, .560, .110), hoja=(-.95, -.25, .05), codo=(-.5, .4, .3), mi=(.270, .110, .050), ci=(.5, .4, .3), pd=(-(Xm + .105), -.190, .160), ad=-24, gd=-26, pi=(Xm + .105, -.210, .230), ai=-34, gi=26)),
                 (.53, dict(pos=(.035, .276, -BAJA + .122), cadera=(-79, -12, 0), pecho=(6, 0, 0), cabeza=(-74, -20, 0))),
                 (.62, dict(pos=(.036, .278, -BAJA + .096), cadera=(-85, -16, 0), columna=(4, 0, -10), pecho=(1, 0, 0), cabeza=(-92, -28, 0), md=(-.420, .580, .045), mi=(.280, .190, -.10), pd=(-(Xm + .120), -.205, 0), ad=-46, pi=(Xm + .125, -.150, .020), ai=-22)),
                 (.72, dict(pi=(Xm + .125, -.140, 0), ai=-18, pd=(-(Xm + .120), -.205, 0))),
                 (.77, dict(pd=(-(Xm + .120), -.225, .045))),
                 (.84, dict(pd=(-(Xm + .125), -.215, 0), ad=-50, cabeza=(-92, -38, 0), dedos=.35)),
                 vuelve=False, tarde=dict(cabeza=.02, mi=.025, vaina=.03))
# Por detrás: el golpe lo dobla al revés, da un paso que no alcanza y cae de boca con los brazos por delante; la espada se le escapa adelante
_boca = acto(1.0, M_,
             (.10, dict(pos=(0, -.050, -.055), cadera=(-4, -6, 0), columna=(-19, 0, 0), pecho=(-24, 0, 0), cabeza=(-34, 6, 0), hd=(14, -10), hi=(14, -10), md=(-.370, -.060, .760), hoja=(-.60, -.60, .70), mi=(.260, .050, .060), dedos=0, ad=26, pi=(Xm + .060, -.130, .050), vaina=26)),
             (.24, dict(pos=(.006, -.130, -.150), cadera=(28, 4, 0), columna=(6, 0, 0), pecho=(4, 0, 0), cabeza=(-20, 0, 0), hd=(8, 16), hi=(8, 16), md=(-.250, -.520, .700), hoja=(-.10, -1, .30), mi=(.150, -.260, .020), pd=(-(Xm + .060), .130, .030), ad=52, pi=(Xm + .060, -.210, 0), ai=0)),
             (.42, dict(pos=(.012, -.200, -BAJA + .215), cadera=(66, 10, 0), columna=(4, 0, 2), pecho=(-4, 0, 0), cabeza=(20, 0, 0), md=(-.260, -.740, .200), hoja=(-.20, -1, .10), codo=(-1, .2, .3), mi=(.130, -.230, -.230), ci=(1, .2, .3), pd=(-(Xm + .060), .230, .110), ad=78, rd=(-.4, -.6, -.6), pi=(Xm + .075, .040, .080), ai=66, ri=(.6, -.6, -.4))),
             (.53, dict(pos=(.016, -.230, -BAJA + .100), cadera=(87, 14, 0), columna=(2, 0, 5), pecho=(-6, 0, 0), cabeza=(66, 24, 0), hd=(4, 10), hi=(4, 10), md=(-.270, -.790, .045), mi=(.150, -.180, -.12), pd=(-(Xm + .075), .330, .150), ad=88, pi=(Xm + .100, .270, .110), ai=86, rd=(-.3, -.2, -1), ri=(.5, -.2, -1))),
             (.61, dict(pos=(.016, -.232, -BAJA + .118), cadera=(83, 15, 0), pecho=(-10, 0, 0), cabeza=(54, 32, 0))),
             (.72, dict(pos=(.016, -.234, -BAJA + .096), cadera=(88, 16, 0), pecho=(-5, 0, 0), cabeza=(72, 40, 0), pd=(-(Xm + .085), .360, .020), ad=86, pi=(Xm + .125, .300, .020), ai=86)),
             (.84, dict(cabeza=(74, 44, 0), dedos=.4)),
             vuelve=False, tarde=dict(cabeza=.02, mi=.02, vaina=.03))
_e1, _e2 = (lambda t: float(Q.suave(.20, .50, t))), (lambda t: float(Q.suave(.26, .56, t)))
_v1 = _vuela(_espaldas, _e1, -66, .20, acostada((-.560, .330, .030), (-.75, .55, 0)))
_v2 = _vuela(_boca, _e2, -50, .30, acostada((-.200, -1.060, .030), (.45, -1, 0)))


def morir(t, T):
    return tirado(_espaldas(t), t, _e1(t), -66, .20, _v1)


def morir_2(t, T):
    return tirado(_boca(t), t, _e2(t), -50, .30, _v2)


if __name__ == "__main__":
    b.sacar({"quieto-loop": (3.2, quieto), "guardia-loop": (1.0, guardia), "caminar-loop": (.6, caminar), "atacar_1": (.8, atacar_1), "atacar_2": (28 / 30, atacar_2), "golpeado": (.5, golpeado),
             "morir": (1.0, morir), "morir_2": (1.0, morir_2)}, paso=PASO, mete=(.12, .15, .06), trasluz=(.9, .55, .15))
