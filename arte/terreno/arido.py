# Lo que crece en el terreno árido y no hay en los otros: acacia de copa rala, árbol seco y retorcido, tocón, mata baja, cardón, ciprés, y huesos.
# Son los dibujos de I_PLANT3.RES (OAKS, REDWOODS, BLUESPRS, BUSH, CTUS-L y TREE) y de su suelo decorativo. Los que tienen NOMBRE_lejos dan con ésa la sombra.
# Uso: python arido.py     Salida: arido.glb     7k-moderno, GPL-3.0-or-later
from comun import *
from glb import *
from arboles import cartas, copa, curva, tubo, unit


def retorcida(r, desde, hacia, largo, n=7, vuelta=.34, cae=0.):
    """Una rama vieja: cambia de rumbo en cada nudo."""
    p, d = [np.asarray(desde, float)], unit(np.asarray(hacia, float))
    for i in range(n - 1):
        d = unit(d + r.normal(0, vuelta, 3) * [1, .7, 1] + [0, -cae, 0]); p.append(p[-1] + d * largo / (n - 1))
    return np.array(p)


def acacia(s, lejos=False):
    """Tronco corto y grueso que se abre enseguida en brazos torcidos; arriba, la hoja en mesetas chatas y con huecos entre una y otra."""
    r = azar(600 + s); t, h = Malla(), Malla(); lados = 5 if lejos else 8
    pie = retorcida(r, [0, -.03, 0], [r.uniform(-.2, .2), 1, r.uniform(-.2, .2)], .46, 5, .22)
    tubo(t, pie, .115, .088, lados, 0., .085)
    matas, brazos = [], 4 + s % 2
    for i in range(brazos):
        a = i * 2 * np.pi / brazos + r.uniform(-.35, .35); L = r.uniform(.62, .88)
        b = retorcida(r, pie[-1] - [0, .04, 0], [np.cos(a) * .85, r.uniform(.70, 1.05), np.sin(a) * .85], L, 4 if lejos else 7, .30)
        tubo(t, b, .062, .020, 4 if lejos else 6, 0., 0, .5, (.0, .25))
        k = r.uniform(.27, .38); matas.append((b[-1] + [0, .05, 0], np.array([k, k * .40, k])))
        if not lejos:
            for j in (3, 4):
                q = retorcida(r, b[j], [np.cos(a + r.uniform(-1.2, 1.2)), .8, np.sin(a + r.uniform(-1.2, 1.2))], r.uniform(.24, .38), 4, .3); tubo(t, q, .024, .008, 4, 0., 0, .5, (.1, .4))
                if j == 4: k = r.uniform(.17, .25); matas.append((q[-1], np.array([k, k * .42, k])))
    matas.append((pie[-1] + [r.uniform(-.1, .1), .74, r.uniform(-.1, .1)], np.array([.30, .13, .30])))
    copa(h, r, matas, pie[-1] + [0, .1, 0], "roble", 78 if lejos else 132, .42 if lejos else .33)
    return {"corteza": t, "hojas": h}


def seco(s, lejos=False):
    """Muerto hace años: sin corteza y sin hojas, con los brazos doblados como los del dibujo."""
    r = azar(640 + s); t = Malla(); lados = 5 if lejos else 8
    pie = retorcida(r, [0, -.03, 0], [r.uniform(-.35, .35), 1, r.uniform(-.35, .35)], .62, 6, .30)
    tubo(t, pie, .105, .070, lados, 0., .095, .75)
    for i in range(4):
        a = i * 2 * np.pi / 4 + r.uniform(-.5, .5)
        b = retorcida(r, pie[3 + i % 3] , [np.cos(a), r.uniform(.45, 1.1), np.sin(a)], r.uniform(.60, .95), 5 if lejos else 9, .46, -.05)
        tubo(t, b, .055, .008, 4 if lejos else 6, 0., 0, .75, (.0, .12), 1.2)
        if not lejos:
            for j in (3, 5):
                q = retorcida(r, b[j], unit(r.normal(0, 1, 3)) * [1, .4, 1] + [0, .5, 0], r.uniform(.18, .34), 5, .5); tubo(t, q, .020, .004, 4, 0., 0, .8, (.0, .15), 1.2)
    return {"corteza": t}


def tocon(s, lejos=False):
    """Lo que quedó de un árbol: raíces gruesas a la vista, el tronco partido en astillas y, a veces, un brazo."""
    r = azar(660 + s); t = Malla(); lados = 6 if lejos else 10; alto = r.uniform(.20, .34)
    pie = retorcida(r, [0, -.03, 0], [r.uniform(-.25, .25), 1, r.uniform(-.25, .25)], alto, 4, .16)
    tubo(t, pie, .135, .100, lados, 0., .085, .70)
    for i in range(5):
        a = i * 1.257 + r.uniform(-.3, .3); d = np.array([np.cos(a), 0, np.sin(a)])
        if not lejos or i % 2 == 0: tubo(t, curva(d * .07 + [0, .10, 0], d * r.uniform(.26, .42) + [0, -.04, 0], np.array([0, .05, 0]), 4), .050, .014, 5, 0., 0, .60)
        o = pie[-1] + d * .065; tubo(t, np.array([o - [0, .06, 0], o + d * .012 + [0, .05, 0], o + d * r.uniform(-.02, .03) + [0, r.uniform(.09, .20), 0]]), .042, .003, 4, 0., 0, .8)
    if s != 1:
        a = r.uniform(0, 6.28); tubo(t, retorcida(r, pie[2], [np.cos(a), .9, np.sin(a)], r.uniform(.26, .42), 5, .4), .038, .007, 5, 0., 0, .8)
    return {"corteza": t}


def mato(s):
    """Mata baja y achaparrada, en grupos: más ancha que alta, con el palo a la vista."""
    r = azar(680 + s); t, h = Malla(), Malla(); matas = []
    for i in range(3 + s % 2):
        a = i * 2.3 + r.uniform(-.4, .4); d = 0. if i == 0 else r.uniform(.24, .36); k = r.uniform(.17, .25); c = np.array([np.cos(a) * d, k * .52, np.sin(a) * d]); matas.append((c, np.array([k, k * .60, k])))
        for j in range(3):
            q = retorcida(r, c * [1, 0, 1], [np.cos(j * 2.1 + a), .75, np.sin(j * 2.1 + a)], k * 1.1, 4, .35); tubo(t, q, .012, .004, 4, 0., 0, .5, (.0, .3))
    copa(h, r, matas, np.array([0, -.10, 0]), "roble" if s != 1 else "abedul", 46, .24)
    return {"corteza": t, "hojas": h}


def costillas(m, linea, radios, n=9, hondo=.20):
    """Una columna o una bola con costillas a lo largo; el pico de cada una, más claro."""
    p = np.asarray(linea, float); L = len(p); d = unit(np.gradient(p, axis=0)); a = unit(np.cross(d, [1., .2, .3])); b = np.cross(d, a); k = n * 2
    g = np.arange(k + 1) * np.pi / n; f = np.where(np.arange(k + 1) % 2 == 0, 1., 1 - hondo)
    dirs = a[:, None] * np.cos(g)[None, :, None] + b[:, None] * np.sin(g)[None, :, None]
    v = p[:, None] + dirs * (np.asarray(radios)[:, None] * f)[..., None]; nn = unit(dirs + d[:, None] * np.linspace(0, .9, L)[:, None, None] ** 4)
    c = np.zeros((L, k + 1, 4)); c[..., 0] = np.where(f == 1, 1., .42) * np.linspace(.72, 1, L)[:, None]; c[..., 3] = 1
    u = np.stack([np.tile(np.linspace(0, .5, k + 1), (L, 1)), np.tile(np.linspace(0, 1, L)[:, None], (1, k + 1))], -1)
    i = np.arange((L - 1) * (k + 1)).reshape(L - 1, -1)[:, :-1].ravel(); w = k + 1
    m.poner(v.reshape(-1, 3), nn.reshape(-1, 3), u.reshape(-1, 2), c.reshape(-1, 4), np.concatenate([np.stack([i, i + 1, i + w], -1), np.stack([i + 1, i + w + 1, i + w], -1)]))


def cardon(s, lejos=False):
    """Cardón: una columna con brazos que salen de costado y suben, y al pie unos cactos redondos."""
    r = azar(700 + s); m = Malla()
    menos = 2 if lejos else 1
    def columna(o, alto, ancho, inclina=0.):
        t = np.linspace(0, 1, 7); costillas(m, o + np.stack([inclina * t ** 2, alto * t, 0 * t], -1), ancho * np.array([.86, 1., 1., .98, .88, .62, .10]), 9 // menos)
    alto = [.62, .46, .74][s]; columna(np.array([0, -.03, 0]), alto, .070, r.uniform(-.03, .03))
    for i in range([2, 1, 3][s]):
        a = i * 2.3 + r.uniform(-.3, .3); y = r.uniform(.30, .52) * alto; d = np.array([np.cos(a), 0, np.sin(a)]); L = r.uniform(.17, .30)
        costillas(m, np.array([d * .04 + [0, y, 0], d * .11 + [0, y + .01, 0], d * .155 + [0, y + .05, 0], d * .165 + [0, y + .12, 0], d * .165 + [0, y + .12 + L * .7, 0], d * .165 + [0, y + .12 + L, 0]]), .046 * np.array([.8, .95, 1., 1., .85, .10]), 7 // menos)
    for i in range(3):
        a = r.uniform(0, 6.28); k = r.uniform(.050, .085); o = np.array([np.cos(a), 0, np.sin(a)]) * r.uniform(.17, .30); t = np.linspace(0, 1, 6)
        costillas(m, o + np.stack([0 * t, k * (1.75 * t - .25), 0 * t], -1), k * np.array([.62, .95, 1.05, .95, .66, .08]), 9 // menos, .24)
    return {"corteza": m}


def cipres(s, lejos=False):
    """El árbol de los pueblos: una copa cerrada en forma de huevo, con el tronco apenas a la vista."""
    r = azar(720 + s); t, h = Malla(), Malla(); alto = r.uniform(1.55, 1.85)
    tubo(t, curva(np.zeros(3), np.array([0, alto * .5, 0]), np.array([r.uniform(-.03, .03), 0, r.uniform(-.03, .03)]), 4), .070, .040, 5 if lejos else 7, 0., .045)
    matas = [(np.array([0, alto * .52, 0]), np.array([.37, alto * .40, .37])), (np.array([0, alto * .86, 0]), np.array([.19, alto * .16, .19]))]
    for i in range(6):
        a = i * 2.4; y = .30 + .40 * i / 6; k = r.uniform(.17, .25); matas.append((np.array([np.cos(a) * .20, alto * y, np.sin(a) * .20]), np.array([k, k * 1.5, k])))
    copa(h, r, matas, np.array([0, alto * .42, 0]), "abedul", 105 if lejos else 215, .40 if lejos else .30)
    return {"corteza": t, "hojas": h}


def hueso(s):
    """El costillar de una vaca, medio tapado por la tierra: el suelo decorativo del dibujo."""
    r = azar(740 + s); m = Malla(); n = 6; L = .46
    lomo = np.array([[(t - .5) * L, .055 + .02 * np.sin(t * 5), .02 * np.sin(t * 3)] for t in np.linspace(0, 1, 7)]); tubo(m, lomo, .017, .010, 5, 0., 0, .8)
    for i in range(n):
        x = (i / (n - 1) - .5) * L * .72; k = .125 * (1 - .5 * abs(i / (n - 1) - .45))
        for lado in (-1, 1):
            if r.random() < .82:
                g = np.linspace(.1, 2.3, 6); tubo(m, np.stack([x + .02 * g, .05 + k * .52 * np.sin(g) - .02 * g, lado * (.012 + k * .85 * (1 - np.cos(g)) * .62)], -1), .0085, .0040, 4, 0., 0, .85)
    o = np.array([L * .5 + .10, .035, r.uniform(-.05, .05)])
    costillas(m, o + np.array([[0, 0, 0], [.03, .01, 0], [.07, .012, 0], [.12, .004, 0], [.15, -.004, 0]]), np.array([.022, .042, .040, .022, .012]), 4, .06)      # la calavera
    for lado in (-1, 1): tubo(m, o + np.array([[.02, .02, lado * .03], [.01, .045, lado * .075], [.03, .085, lado * .095]]), .010, .002, 4, 0., 0, .85)
    return {"corteza": m}


if __name__ == "__main__":
    con_lejos = (acacia, seco, tocon, cipres, cardon)
    guardar_glb(SALIDA / "arido.glb", {**{f"{f.__name__}_{s}{'_lejos' if l else ''}": f(s, l) for f in con_lejos for s in range(3) for l in (False, True)},
                                       **{f"{f.__name__}_{s}": f(s) for f in (mato,) for s in range(3)}, **{f"hueso_{s}": hueso(s) for s in range(2)}})
