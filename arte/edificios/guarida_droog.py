"""La guarida de los Droog, 4 x 4: las torres de cuero de víbora, plisadas como un acordeón (GNOLL).

El lugar y el alto de cada torre salen del dibujo del mapa: dos altas atrás, a rayas verdes y blancas; una verde y gorda adelante a la izquierda; dos blancas más
bajas; tres llevan una tapa redonda y parda metida en la cara de arriba. Todo metido en raíces que se abren como patas. El carácter, de la lámina: los pliegues
con el filo pálido, las manchas en rombo, los ladrillos rojizos y la entrada, un cuero tendido en un marco de palos atados.
S(este, sur, alto), como en la ficha. Semillas 1330 a 1339. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from guaridas_formas import ARRIBA, Camino, S, V, cuerpo, curva, de_perfil, malla, manto, medir, mez, pastos, pieza, por, rama, ruido, suave, uvr  # noqa: E402  (primero: pone las carpetas)
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import Malla  # noqa: E402
from mathutils import Matrix  # noqa: E402
from mina import cascote  # noqa: E402

VERDE, BLANCO, GRIS_, MUSGO = (.42, .76, .14), (1.62, 1.66, 1.56), (.74, .78, .76), (.16, .32, .06)
RAIZ = (.60, .37, .24)


def torre(m, c, r, alto, piel, pliegues, inclina=(0, 0), sem=0.0, tapa=None, cintura=0.0):
    """Una torre: c = su pie, r = el radio, piel = "rayas", "verde" o "blanca", pliegues = cuántos fuelles, inclina = cuánto se le corre la punta. tapa = (alto, grados,
    radio): el tapón pardo de la cara de arriba. Cada fuelle son cuatro anillos: el hondo, la subida, el filo y la bajada; la cuenta sube hasta que la piel empalme."""
    c, ix = V(c), S(*inclina)
    n = pliegues * 4
    perfil = [(1.04, 0), (1.06, .10), (1.0, .30), (.96 - cintura, .52), (.95, .70), (.88, .84), (.66, .94), (.34, .985), (.0, 1.0)]

    def f(u, v):
        g = 2 * math.pi * v
        d = V((math.sin(g), -math.cos(g), 0))
        rr, z = curva(u, perfil)
        x = u * pliegues
        filo = 1 - abs((x % 1) - .5) * 2                      # 0 en lo hondo, 1 en el filo
        onda = .5 * ruido((d.x * 1.7, d.y * 1.7, math.floor(x) * .9 + sem), 1.0, 3)
        alza = (.055 * onda + .035 * ruido((d.x * 4, d.y * 4, x * .5 + sem), 1.0, 6)) * suave(0, .1, u) * suave(1, .85, u)       # el fuelle sube y baja: ninguno es parejo
        sale = (.088 * filo ** 1.2 - .03) * suave(1.0, .80, u) * (1 + .7 * onda)
        feston = .014 * math.sin(g * 11 + math.floor(x) * 2.1 + sem) * filo * suave(1, .8, u)
        q = c + ix * (z ** 1.6) + d * (r * max(rr, 0) * (1 + .06 * ruido((d.x, d.y, z * 2 + sem), 1.2, 8)) + (sale + feston) * min(1, max(rr, 0) * 3)) + ARRIBA * (alto * z + alza)
        return q

    def tono(p, n_, u, v):
        x = u * pliegues
        filo = 1 - abs((x % 1) - .5) * 2
        g = 2 * math.pi * v
        d = V((math.sin(g), math.cos(g), 0))
        man = ruido((d.x * 3.4, d.y * 3.4, u * 7 + sem), 1.0, 11)
        chica = ruido((d.x * 8, d.y * 8, u * 17 + sem), 1.0, 12)
        rombo = suave(.55, .85, math.cos(g * 7 + sem) * math.cos(math.pi * x * .5 + sem) + .25 * chica)
        abajo = suave(.52, .34, u + .10 * man)
        if piel == "rayas":                                    # el filo blanco y lo hondo verde; abajo, gris
            t = mez(VERDE, BLANCO, suave(.35, .80, filo + .30 * man))
            t = mez(t, mez(GRIS_, BLANCO, suave(.3, .9, filo + .5 * man)), abajo)
        elif piel == "verde":
            t = mez(MUSGO, VERDE, suave(.0, .9, filo + .4 * man))
            t = mez(t, BLANCO, rombo * .85 * suave(.1, .5, filo))
            t = mez(t, mez(por(GRIS_, .8), BLANCO, suave(.2, .8, filo + .5 * man)), suave(.30, .16, u + .10 * man))
            t = mez(t, por(t, (.40, .46, .42)), suave(.2, 1, -math.sin(g) + .3 * man) * .7)       # el oeste, en sombra vieja
        else:
            t = mez(por(GRIS_, .75), BLANCO, suave(.05, .75, filo + .45 * man))
            t = mez(t, (.50, .74, .48), rombo * .75)
        return por(t, (.42 + .58 * suave(.0, .55, filo)) * (1 + .12 * chica))
    k = max(5, round(2 * math.pi * r / .285 * .82))              # escamas chicas, como en la lámina
    largo = max(1, round(alto * 1.45 / 1.64))
    n += (-n) % (largo * 2)                                     # que los pedazos de piel empalmen en un anillo
    pliegues = n // 4
    manto(m, f, n, k * 4, "escama", largo, k, tono, dentro=lambda u, v: c + ix * u ** 1.6 + ARRIBA * (alto * min(.93, u)), cerrado=True, gajos=(max(3, round(alto / .42)), 3))
    if tapa:
        zt, ang, rt = tapa
        g = math.radians(ang)
        d = V((math.sin(g), -math.cos(g), 0))
        # el lugar en la piel, buscado por la altura
        u = min((i / 200 for i in range(100, 190)), key=lambda q: abs(f(q, (ang / 360) % 1).z - c.z - zt * alto))
        p = f(u, (ang / 360) % 1)
        e = (d * .62 + ARRIBA * .78).normalized()
        tapon(m, p - e * .02, e, rt)


@pieza
def tapon(m, p, e, r):
    """El tapón: una bóveda de ladrillo rojizo, gastada, metida en la piel y apretada con una soga gruesa."""
    a = e.cross(V((0, 0, 1)) if abs(e.z) < .9 else V((0, 1, 0))).normalized()
    b = e.cross(a)
    sem = m.r.uniform(0, 50)
    m.torno(p - e * .12, [(r * 1.12, 0), (r * 1.14, .12), (r * 1.02, .15)], 18, "tierra", (.80, .52, .40), giro=base_de(a, b, e))
    f = de_perfil([(0, r * .62), (r * .45, r * .55), (r * .80, r * .34), (r * 1.02, .0), (r * 1.04, -.06)], p + e * .02, e, frente=a, deforma=lambda q, u, v, x, d: q + e * .022 * ruido(q, 14, sem) + d * .012 * ruido(q, 9, sem + 1))
    manto(m, f, 10, 30, "ladrillo", 1, 3, lambda q, n, u, v: por((.80, .53, .42), 1.05 + .38 * ruido(q, 16, sem) + .2 * ruido(q, 6, sem)), dentro=lambda u, v: p - e * r, parte=(.24, .42), corre=(.0, 1.0), cerrado=True)
    k = 14 if malla.BAJO else 30
    q = [p + e * .02 + (a * math.cos(g) + b * math.sin(g)) * r * 1.10 for g in (2 * math.pi * i / k for i in range(k + 1))]
    cuerpo(m, Camino([(c.x, -c.y, c.z, .030) for c in q], fino=2, lomo=e), "cuerda", 1, 16, 6, (.72, .60, .45), estira=1.5)


def base_de(a, b, c):
    """El giro que lleva los ejes a esos tres."""
    return Matrix((a, b, c)).transposed()


TORRES = [      # este, sur, radio, alto, piel, pliegues, para dónde se inclina, tapa (alto, grados, radio)
    ("fondo", (-.12, -.12), .44, 2.92, "rayas", 16, (.02, -.05), None),
    ("derecha", (1.20, .30), .56, 2.74, "rayas", 16, (.05, -.06), None),
    ("verde", (-.92, .86), .60, 2.40, "verde", 12, (-.10, .02), (.80, 28, .235)),
    ("medio", (.12, .56), .42, 1.56, "blanca", 8, (.03, .0), (.86, 2, .215)),
    ("blanca", (1.14, 1.20), .60, 1.62, "blanca", 8, (.05, .0), (.86, 8, .235)),
]


@pieza
def torres(m):
    for i, (n, (x, z), r, alto, piel, pl, inc, tapa) in enumerate(TORRES):
        m.sembrar(f"torre {n}")
        torre(m, S(x, z, -.06), r, alto, piel, pl, inc, 3.7 * i, tapa)


@pieza
def raices(m):
    """Las raíces: nacen entre las torres, las abrazan por el pie y se abren como patas."""
    r = lambda *c, **k: rama(m, c, tono=por(RAIZ, m.r.uniform(.75, 1.15)), nudos=.16, **k)
    # las que abrazan el frente
    r((-1.60, .86, .02, .04), (-1.62, 1.10, .10, .13), (-1.42, 1.48, .16, .17), (-.96, 1.66, .15, .19), (-.36, 1.52, .16, .16), (.04, 1.20, .12, .09), (.20, .96, .02, .03), lados=8)
    r((.10, 1.04, .02, .04), (.22, 1.30, .12, .12), (.50, 1.66, .15, .17), (1.06, 1.86, .15, .18), (1.62, 1.66, .16, .16), (1.84, 1.20, .12, .11), (1.84, .86, .02, .04), lados=8)
    # las patas
    r((-.70, 1.62, .10, .13), (-.62, 1.86, .07, .09), (-.72, 2.02, .02, .05), (-.80, 2.09, -.06, .02), lados=6)
    r((-.10, 1.40, .10, .13), (.02, 1.76, .10, .095), (-.16, 1.96, .04, .055), (-.26, 2.08, -.06, .02), lados=6)
    r((1.40, 1.80, .10, .12), (1.62, 1.92, .08, .080), (1.76, 2.04, .02, .045), (1.82, 2.10, -.06, .02), lados=6)
    r((1.70, 1.10, .14, .13), (1.90, .92, .18, .085), (2.04, .74, .06, .050), (2.10, .62, -.06, .02), lados=6)
    r((-1.40, 1.30, .14, .13), (-1.72, 1.52, .12, .085), (-1.92, 1.50, .05, .050), (-2.08, 1.60, -.06, .02), lados=6)
    # el arco del oeste, que se despega del suelo
    r((-1.30, .30, .20, .13), (-1.60, .20, .52, .115), (-1.88, .44, .48, .095), (-1.96, .82, .20, .080), (-1.98, 1.10, -.06, .05), lados=7)
    r((-1.02, -.02, .30, .12), (-1.34, -.42, .56, .105), (-1.68, -.40, .46, .080), (-1.90, -.10, .14, .060), (-2.02, .10, -.06, .03), lados=7)
    r((-.44, -.46, .20, .14), (-.86, -.78, .30, .105), (-1.24, -.90, .16, .070), (-1.52, -1.12, -.06, .03), lados=6)
    r((.10, -.50, .20, .14), (.36, -.92, .34, .100), (.32, -1.30, .16, .065), (.50, -1.58, -.06, .03), lados=6)
    r((.70, -.10, .30, .13), (.80, -.62, .50, .100), (1.12, -.92, .22, .065), (1.36, -1.12, -.06, .03), lados=6)
    r((1.60, .10, .20, .13), (1.86, -.18, .28, .085), (1.96, -.46, .10, .055), (2.08, -.62, -.06, .02), lados=6)


@pieza
def entrada(m):
    """El túnel de cuero pálido, adelante a la izquierda, tendido sobre arcos de vara, y el marco de palos cruzados de la lámina."""
    a, b = S(-1.10, 1.26), S(-1.53, 1.74)                      # de la torre a la boca
    e = (b - a).normalized()
    s = e.cross(ARRIBA).normalized()
    L = (b - a).length
    w, h = .27, .50

    def cuero(u, v, mas=0.0):
        g = math.pi * v
        hunde = .035 * math.sin(math.pi * ((u * 3) % 1)) * math.sin(g)
        p = a + e * (L * u) + s * (math.cos(g) * (w + mas - hunde)) + ARRIBA * (math.sin(g) ** .8 * (h + mas - hunde * 1.4) - .03)
        return p + e * (.05 * ruido((v * 5, u, 2), 1.0) * suave(.8, 1, u))
    tono = lambda p, n, u, v: por((1.50, 1.50, 1.40), 1 + .20 * ruido(p, 7, 4) - .22 * suave(.2, .0, abs(((u * 3) % 1) - 0)))
    manto(m, cuero, 12, 16, "lona", 1, 2, tono, dentro=lambda u, v: a + e * L * u, parte=(.42, .9))
    manto(m, lambda u, v: cuero(u, v, -.02), 4, 10, "lona", 1, 1, (.28, .26, .24), dentro=lambda u, v: a + e * L * u, parte=(.42, 1), afuera=-1)
    m.cara([cuero(.30, i / 8, -.03) for i in range(9)], [uvr("hueco", .1, .05)] * 9, e, (.6, .6, .6))
    for u in (.33, .66):                                       # las varas que lo sostienen, marcadas por arriba
        for i in range(8):
            m.tubo(cuero(u, i / 8, .012), cuero(u, (i + 1) / 8, .012), .015, n=5, tono=(1.0, .62, .38), caps=(False, False))
    f = b + e * .05                                            # el marco: dos postes y dos travesaños, atados
    G = 1 if not malla.BAJO else 0
    for g in (-1, 1):
        O.poste(m, f + s * g * .22 - ARRIBA * .05, f + s * g * .235 + ARRIBA * .74, .036, (1.0, .56, .32), n=7)
        for z in (.40, .62) if G else ():
            O.atadura(m, f + s * g * .23 + ARRIBA * (z - .03), .040, 3)
    for z, g in ((.40, .02), (.63, -.02)):
        m.tubo(f - s * .37 + ARRIBA * (z - g) + e * .045, f + s * .37 + ARRIBA * (z + g) + e * .045, .032, .028, 7, tono=(1.05, .60, .35), segs=2, combado=.01)


@pieza
def ladrillos(m):
    """Los de la lámina: un resto de muro de ladrillo rojo, torcido, que asoma de la punta de las dos torres altas, con los de arriba ya sueltos."""
    for (x, z, h), giro, vuelca in (((-.12, -.13, 2.79), .5, .34), ((1.27, .22, 2.60), -.35, -.30)):
        c = S(x, z, h)
        a = V((math.cos(giro) * math.cos(vuelca), math.sin(giro) * math.cos(vuelca), math.sin(vuelca)))
        b = ARRIBA.cross(a).normalized()
        e = a.cross(b)
        base = base_de(a, b, e).to_4x4()
        for f in range(5):
            k = 3
            for i in range(k + (f % 2)):
                x_ = (i - (k - 1 + f % 2) / 2) * .118
                if abs(x_) > .19 or m.r.random() < (0, 0, .10, .34, .62)[f]:
                    continue
                for g in (-1, 1):
                    if f > 2 and m.r.random() < .35:
                        continue
                    m.bloque(c + a * x_ + b * g * .058 + e * (f * .054), (.110, .108, .048), "piedra", .008, m.r.uniform(-.07, .07) * (f + 1) * .6, (m.r.uniform(-.04, .04), m.r.uniform(-.04, .04)), por((.86, .38, .27), m.r.uniform(.66, 1.15)), jit=.005, base=base)


@pieza
def sueltos(m):
    for i, (x, z, r, t) in enumerate(((-1.84, .74, .07, (.6, .5, .42)), (-1.30, 2.0, .06, (.8, .7, .6)), (.44, 1.98, .06, (.6, .5, .42)), (1.98, 1.50, .07, (.7, .6, .5)), (1.96, -.20, .06, (.7, .6, .5)), (.78, -.98, .09, (.7, .66, .6)), (-.30, -1.06, .10, (.6, .56, .5)), (-1.44, -.72, .08, (.7, .6, .5)))):
        m.sembrar(f"suelto{i}")
        cascote(m, S(x, z, -r * .15), r, t, "roca", .75, 11)


def armar():
    m = Malla(1330)
    for f in (torres, raices, entrada, ladrillos, sueltos):
        f(m)
    pastos(m, [(-1.90, 1.24, 4), (-.44, 1.92, 4), (.30, 1.92, 4), (.90, 2.0, 4), (1.96, 1.30, 4), (1.92, .10, 4), (-1.92, -.30, 4), (-.60, -1.02, 4), (.10, -1.10, 4), (1.00, -1.06, 4), (-1.04, 1.98, 3)], .13)
    O.cerrar(m, 24, amp=.004)
    medir("droog", [m])
    return {"guarida_droog": m}


if __name__ == "__main__":
    import guarida_droog_obra
    import guaridas_formas
    taller.sacar("guarida_droog", armar, (1024, 1024), 24, salida=taller.COMUNES,
                 obras=taller.con_obra({"guarida_droog": guarida_droog_obra}, sys.modules[__name__], guaridas_formas, O))
