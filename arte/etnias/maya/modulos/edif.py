"""Lo que comparten los edificios comunes mayas: abrir el neutro de arte/edificios y cambiarle las partes, y las piezas de su arquitectura (muros en talud,
cuerpos con cornisa, arco falso, templete con friso y cresta, palma). No es un edificio: por eso está en modulos/, donde construir.sh no lo busca.
Importar después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import sys

import fuerte as F  # antes que cualquier neutro, que pone adelante la carpeta normanda, con otro fuerte.py
import malla
import obra as O
import partes as Y
import taller
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, uvr

CALIZA, PARDA, CREMA, PALO = F.CALIZA, F.PARDA, F.CREMA, Y.PALO
CLARA = por(CALIZA, 1.10)
OSCURO = (.45, .42, .40)


def neutro(nombre):
    """El módulo del edificio de todos, con otro nombre: no pisa al de la etnia."""
    e = importlib.util.spec_from_file_location(f"{nombre}_neutro", taller.RAIZ / f"arte/edificios/{nombre}.py")
    N = importlib.util.module_from_spec(e)
    sys.modules[e.name] = N
    e.loader.exec_module(N)
    return N


def cambiar(N, *partes, **otras):
    """Pone las partes de la etnia en lugar de las del neutro, por su nombre: su armar() ya usa éstas."""
    for f in partes:
        assert hasattr(N, f.__name__), f"el neutro no tiene {f.__name__}"
        setattr(N, f.__name__, f)
    for n, f in otras.items():
        assert hasattr(N, n), f"el neutro no tiene {n}"
        setattr(N, n, f)


def otras_franjas(N, cuales):
    """Mientras dura, lo que N pinta con una franja va con otra: {"ladrillo": "embarro"}."""
    import contextlib

    @contextlib.contextmanager
    def g():
        antes = N.uvr
        N.uvr = lambda reg, u, v: antes(cuales.get(reg, reg), u, v)
        try:
            yield
        finally:
            N.uvr = antes
    return g()


def tumbar(m, desde, n, H, talud):
    """Lo que se agregó desde ahí se abre hacia el pie: el talud."""
    n = m.M.to_3x3() @ V(n)
    for i in range(desde, len(m.P)):
        m.P[i] = m.P[i] + n * (talud * (1 - min(1, max(0, m.P[i].z / H))))


def pano(m, o, d, L, z0, z1, reg="lajas", tono=PARDA, huecos=(), corte=None, talud=0.0, fondo=.08):
    """Una pared en fajas de la altura de su franja, para no estirarla. huecos y corte, en z absoluta."""
    o, d = V(o), V(d).normalized()
    n, desde = d.cross(ARRIBA), len(m.P)
    k = max(1, round((z1 - z0) / (alto_reg(reg) * 1.15))) if reg != "sillar" else 1
    for i in range(k):
        a, b = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k
        hue = [(x, max(z, a) - a, w, min(z + h, b) - max(z, a)) for x, z, w, h in huecos if z < b - .005 and z + h > a + .005]
        if corte and corte(0) <= a and corte(L) <= a and corte(L / 2) <= a:
            continue
        m.muro(o + ARRIBA * a, d, L, b - a, reg, hue, paso=.24, fondo=fondo, tono=por(tono, m.r.uniform(.94, 1.05)), corte=(lambda x, a=a: max(0, corte(x) - a)) if corte else None)
    if talud:
        tumbar(m, desde, n, z1, talud)


def muralla(tono_de_base):
    """La mamposteria() del neutro, con la misma firma, de lajas mayas. tono_de_base = el del neutro: queda lo más claro o más oscuro de cada muro."""
    @pieza
    def mamposteria(m, o, d, L, hiladas, tono, huecos=(), tapado=(), ancho=None, prof=.036, corte=None, fondo=.08, puntas=(0, 0)):
        o, d = V(o), V(d).normalized()
        n, k = d.cross(ARRIBA), (sum(tono) / sum(tono_de_base)) ** .5
        pano(m, o - d * puntas[0] + n * .016, d, L + sum(puntas), hiladas[0], hiladas[-1], "lajas", por(PARDA, k), [(x + puntas[0], *q) for x, *q in huecos], corte and (lambda x: corte(min(L, max(0, x - puntas[0])))), fondo=fondo + .016)
        for _ in range(0 if malla.BAJO else round(L * (hiladas[-1] - hiladas[0]) * 14)):      # las lajas que asoman
            x, z = m.r.uniform(.06, max(.07, L - .06)), m.r.uniform(hiladas[0] + .05, hiladas[-1] - .05)
            if any(a - .07 < x < a + w + .07 and b - .04 < z < b + h + .04 for a, b, w, h in (*huecos, *tapado)) or corte and z > corte(x) - .05:
                continue
            m.bloque(o + d * x + n * .010 + ARRIBA * z, (m.r.uniform(.09, .20), .055, m.r.uniform(.026, .046)), "piedra", .007, math.atan2(d.y, d.x), jit=.004, tono=por((.92, .72, .55), k * m.r.uniform(.72, 1.18)), sin=("y+",))
    return mamposteria


def cuerpos(m, cx, cy, lista, t=.045, tapa=True, metidas=.05):
    """Cuerpos en talud, uno encima del otro, cada uno con su cornisa. lista = [(a, b, z0, z1, alto de la cornisa, franja, franja del canto)], con a y b la media
    planta al pie. Franja del canto "cenefa" = del color del reino."""
    P = (lambda a, b: F._metidas(cx, cy, a, b, metidas)) if metidas else (lambda a, b: F._rect(cx, cy, a, b))
    for i, (a, b, z0, z1, hc, reg, canto) in enumerate(lista):
        tono = PARDA if reg == "lajas" else 1.10 if reg == "friso" else por(CREMA, 1.06)
        F.faja(m, P(a, b), P(a - t, b - t), z0, z1, reg, tono, sombra=.86)
        otro = P(*lista[i + 1][:2]) if i + 1 < len(lista) else None
        F.losa(m, P(a - t + .026, b - t + .026), z1, hc, canto, 1.0 if canto == "cenefa" else CLARA, por(CALIZA, 1.05), adentro=otro if otro or tapa else P(a * .5, b * .5))


@pieza
def vano(m, o, d, x, z, w, h, sale=.030, cortina=None, escalones=0):
    """El marco de una puerta o de una ventana, de piedra clara. (x, z) = la esquina de abajo. escalones > 0: arco falso, que se cierra en esas hiladas."""
    o, d = V(o), V(d).normalized()
    n, g = d.cross(ARRIBA), math.atan2(d.y, d.x)
    p = lambda a, b, e=0.0: o + d * (x + w / 2 + a) + ARRIBA * (z + b) + n * e
    m.cara([p(a * w / 2, b * h, .004) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, n, (.6, .56, .52))
    hj = h * (.60 if escalones else 1.0)
    k = max(1, round(hj / .13))
    for s in (-1, 1):
        for i in range(k):
            an = (.062 if (i + (s > 0)) % 2 else .044)
            m.bloque(p(s * (w / 2 + an / 2 - .008), hj * (i + .5) / k, sale / 2), (an, sale + .02, hj / k * .96), "sillar", .008, g, jit=.003, tono=por(CLARA, m.r.uniform(.92, 1.12)), sin=("y+",))
        for i in range(escalones):
            l, hh = w / 2 * (1 - (i + 1) / (escalones + .4)), (h - hj) / escalones
            an = w / 2 - l + .054
            m.bloque(p(s * (l + an / 2), hj + hh * (i + .5), sale / 2 + .004), (an, sale + .026, hh * .97), "sillar", .008, g, jit=.003, tono=por(CLARA, m.r.uniform(.94, 1.12)), sin=("y+",))
    m.bloque(p(0, h + .024, sale / 2 + .008), (w + .13, sale + .036, .050), "sillar", .009, g, jit=.003, tono=por(CLARA, 1.12), sin=("y+",))
    if cortina:
        aw, ah = min(w, ancho_reg(cortina) - .02), min(h * .6, alto_reg(cortina) - .02)
        m.cara([p(a * w / 2, h - b * h * .58, .016) for a, b in ((-1, 1), (1, 1), (1, 0), (-1, 0))], [uvr(cortina, .01 + aw * a, .01 + ah * b) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))], n, (1.05, 1.05, 1.05))
    m.mancha(p(0, h, .03), "hollin", w * .5, 0, .4)


def friso_y_cresta(m, cx, cy, a, b, z, h=.26, vuelo=.05, cresta=.62, giro=0.0):
    """El techo de un templete: cornisa del reino, faldón corto pintado con su friso, cornisa clara y, encima, la crestería. a y b = la media planta de los
    muros. Devuelve a qué altura termina."""
    F.losa(m, F._rect(cx, cy, a + vuelo, b + vuelo), z, .050, "sillar", por(CLARA, 1.05), por(CALIZA, 1.08))
    F.faja(m, F._rect(cx, cy, a + vuelo - .012, b + vuelo - .012), F._rect(cx, cy, a - .060, b - .075), z + .050, z + .050 + h, "friso", 1.12)
    z += .050 + h
    F.losa(m, F._rect(cx, cy, a - .034, b - .049), z, .046, "sillar", por(CLARA, 1.05), por(CALIZA, 1.05))
    z += .046
    if cresta:
        with Y.puesto(m, cx, cy + b * .12, z, giro, cresta):
            for cae in (False, True):
                F.cresteria(m, 0, 0, 0, cae)
    return z + .62 * cresta


def palma(m, cx, cy, a, b, ze, zr, giro=0.0, r=.10, flecos=.5, pisos=3, cruces=5, tono=Y.DORADA, sem=1.0, reino=False, corona=.12, panza=.16):
    """Techo de palma de cuatro caídas sobre a x b (media planta con el alero), la cumbrera a lo largo de a. Cuadrado o redondo, termina en punta y lleva su olla."""
    with Y.puesto(m, cx, cy, 0, giro):
        c = max(0.0, a - b * .85)
        t = Y.techo_palma(m, a, b, min(r, b), ze, zr, c, tono=tono, panza=panza, corona=corona, vetas=.18, oscuras=.30, pisos=pisos, flecos=flecos, sem=sem)
        if c > .06:
            Y.cumbrera(m, -c - .06, c + .06, zr - .008, .042, cruces=cruces, reino=reino)
        else:
            Y.olla_punta(m, (0, 0, zr), .050, reino=reino)
    return t


@pieza
def horcon(m, p, h, r=.036, tono=None):
    p = V(p)
    m.tubo(p - ARRIBA * .03, p + ARRIBA * h, r, r * .86, 8, tono=tono or por(PALO, m.r.uniform(.70, .90)), segs=2, combado=r * .2, caps=(False, True))


@pieza
def columna(m, p, h, r=.055, tono=CLARA, tambores=4):
    """Columna de tambores con su losa cuadrada arriba, como las de Chichén."""
    p, z = V(p), 0.0
    for i in range(tambores):
        a = (h - .045) / tambores
        m.torno(p + ARRIBA * z, [(r * .95, 0), (r * 1.02, .010), (r * 1.02, a - .010), (r * .95, a)], 12, "sillar", por(tono, m.r.uniform(.90, 1.08)), fase=m.r.uniform(0, 1))
        z += a
    m.bloque(p + ARRIBA * (h - .022), (r * 2.9, r * 2.9, .045), "sillar", .008, tono=por(tono, 1.08))


@pieza
def mascaron(m, p, n, w=.15, h=.28):
    """La cara del monstruo de la montaña, de bulto. p = el medio de abajo; n = para dónde mira."""
    p, n = V(p), V(n).normalized()
    lat = ARRIBA.cross(n).normalized()
    f = lambda u, v, e=0.0: p + lat * (u * w) + ARRIBA * (h * v) + n * e
    uv = lambda u, v: uvr("mascaron", .012 + (ancho_reg("mascaron") - .024) * (u + 1) / 2, .012 + (alto_reg("mascaron") - .024) * (1 - v))
    e4 = ((-1, 0), (1, 0), (1, 1), (-1, 1))
    m.cara([f(*q, .052) for q in e4], [uv(*q) for q in e4], n, (1.16, 1.16, 1.16))
    for (a, b), d in zip(zip(e4, e4[1:] + e4[:1]), (-ARRIBA, lat, ARRIBA, -lat)):
        m.cara([f(*a, .052), f(*b, .052), f(*b, -.01), f(*a, -.01)], [uvr("sillar", *c) for c in ((.1, .1), (.35, .1), (.35, .16), (.1, .16))], d, CALIZA)
    if not malla.BAJO:
        for s in (-1, 1):
            m.cara([f(0, .72, .064), f(s * .10, .72, .054), f(s * .19, .36, .056), f(0, .36, .052 + .060 * min(1, w / .13))], [uv(0, .72), uv(s * .08, .72), uv(s * .17, .36), uv(0, .36)], n + lat * s * .5, (1.2, 1.2, 1.2))


@pieza
def asta_de_plumas(m, a, b, r=.024, largo=.20, reino=True):
    """Un palo pintado del color del reino con su collar de plumas."""
    a, b = V(a), V(b)
    e = (b - a).normalized()
    m.tubo(a, b, r, r * .72, 7, tono=.95, segs=2, combado=.006, x=1.0 if reino else None)
    F.collar(m, b - e * .02, e, r * .8, largo, .060, 8, ((F.CRUDA, None), (F.JADE, None)), .75)
    m.torno(b - e * .02, [(r * .8, 0), (r * 1.5, .020), (.001, .085)], 7, "arcilla", (.52, .40, .32))


def ronda(r, n=20, c=(0, 0), fase=0.0):
    """Un contorno redondo, para F.faja y F.losa."""
    n = 12 if malla.BAJO else n
    return [V((c[0] + r * math.cos(6.28318 * (i + fase) / n), c[1] + r * math.sin(6.28318 * (i + fase) / n), 0)) for i in range(n)]


@pieza
def serpiente(m, pts, radios, mira, reino=1.0, tono=1.0, plumas=True):
    """La serpiente emplumada: un cuerpo del color del reino que sube en ese, con anillos claros, la cabeza de piedra con la boca abierta y su penacho verde.
    pts = del pie a la nuca; mira = para dónde apunta el hocico."""
    pts, mira, k = [V(p) for p in pts], V(mira).normalized(), 5 if malla.BAJO else 9
    ant, L, lat = None, 0.0, V((0, 1, 0))
    for j, (p, r) in enumerate(zip(pts, radios)):
        t = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
        a = (lat - t * lat.dot(t)).normalized()
        b = t.cross(a)
        L += (p - pts[j - 1]).length if j else 0
        fila = [m.vert(p + (a * math.cos(q) + b * math.sin(q)) * r, a * math.cos(q) + b * math.sin(q), uvr("tabla", .2 + L, .01 + .05 * i / k), (tono * (.86 + .22 * (j % 2)),) * 3, reino)
                for i in range(k + 1) for q in (2 * math.pi * i / k,)]
        for i in range(k if ant else 0):
            m.tri(ant[i], ant[i + 1], fila[i + 1])
            m.tri(ant[i], fila[i + 1], fila[i])
        ant = fila
        if 0 < j < len(pts) - 1 and not (malla.BAJO and j % 2):
            m.torno(p, [(r * .9, -.014), (r * 1.20, -.010), (r * 1.20, .010), (r * .9, .014)], k, "sillar", por(CLARA, 1.08), giro=t.to_track_quat('Z', 'Y').to_matrix())
    p, r, g = pts[-1], radios[-1], math.atan2(mira.y, mira.x)
    en = lambda x, y, z: p + mira * x + ARRIBA.cross(mira) * y + ARRIBA * z
    s = r / .036
    m.bloque(en(.045 * s, 0, .022 * s), (.150 * s, .092 * s, .062 * s), "sillar", .012, g, tono=por(CLARA, 1.10))           # el hocico
    m.bloque(en(.135 * s, 0, .042 * s), (.050 * s, .070 * s, .050 * s), "sillar", .010, g, tono=por(CLARA, 1.02))          # la nariz, doblada para arriba
    m.bloque(en(.040 * s, 0, -.045 * s), (.130 * s, .078 * s, .032 * s), "sillar", .008, g, tono=por(CLARA, .92))
    m.bloque(en(.045 * s, 0, -.016 * s), (.110 * s, .060 * s, .030 * s), "arcilla", 0, g, tono=(.62, .22, .16))
    for q in (-1, 1):
        m.bloque(en(.020 * s, q * .046 * s, .036 * s), (.034 * s, .016 * s, .030 * s), "obsidiana", .003, g, tono=(.5, .5, .55))
    if plumas:
        F.collar(m, p - mira * .02 * s, -mira + ARRIBA * .5, r * .9, .17 * s, .058 * s, 9, ((F.JADE, None), (F.CRUDA, None), (F.JADE, None)), .75, True)

# ---------- para la obra y el derrumbe (docs/obra-y-derrumbe.md): en qué pedazos se arma y se cae cada cosa ----------
def mazo(m, tris):
    """Un atado de paja: el pedazo de techo que se pone y se cae junto, con sus puntas sueltas."""
    m.T.extend(tris)


def terron(m, tris):
    """Un pedazo de barro o de piedra: al soltarse se le ve el dorso (FONDO)."""
    m.T.extend(tris)


def mata(m, tris):
    m.T.extend(tris)


def mastil(m, tris):
    """Un palo parado con lo que lleva en la punta: se para y se cae entero."""
    m.T.extend(tris)


def entero(m, desde):
    """Todo lo agregado desde ese triángulo es un mástil: el palo y lo que cuelga de él."""
    tris = m.T[desde:]
    del m.T[desde:]
    mastil(m, tris)


def pedazos(m, desde, clave, uno=mazo):
    """Lo agregado desde ese triángulo se junta en pedazos: clave(punto, en los ejes de m.M) dice en cuál va cada cara. No cambia nada de lo que se ve, sólo el
    orden: sin esto cada punta de paja suelta es una pieza, y un techo tiene cuatrocientas."""
    tris = m.T[desde:]
    del m.T[desde:]
    M, r = m.M.inverted(), {}
    for t in tris:
        r.setdefault(clave(M @ ((m.P[t[0]] + m.P[t[1]] + m.P[t[2]]) / 3)), []).append(t)
    hacer = globals()[uno.__name__]                # por su nombre: la obra las envuelve
    for k in sorted(r):
        hacer(m, r[k])


def redondo(c, R, z0, z1, ancho=.22, alto=.20, radio=None):
    """Clave para pedazos() de algo redondo parado en c: hiladas de ese alto, partidas a la redonda. radio(z), si no es R en todas."""
    n = max(1, round((z1 - z0) / alto))

    def clave(p):
        f = min(n - 1, max(0, int((p.z - z0) / (z1 - z0) * n)))
        rr = radio(z0 + (z1 - z0) * (f + .5) / n) if radio else R
        k = max(1 if rr < .10 else 3, round(2 * math.pi * rr / ancho))
        return f, int((math.atan2(p.y - c[1], p.x - c[0]) / math.tau + .5 + .5 * (f % 2) / k) * k) % k
    return clave


def variante(tipo, juntas=(), son=None, fondo=None, **k):
    """La obra del edificio de todos con lo de la etnia: ver armado/variante.py. Suma los pedazos de arriba y dice de qué rango es cada uno."""
    from armado import piezas
    from armado.variante import Variante
    q = Variante(taller.RAIZ / f"arte/edificios/{tipo}_obra.py", juntas=(*juntas, "mazo", "terron", "mata", "mastil", *SUELTAS), **k)
    q.SON = {**getattr(q.comun, "SON", {}), **MATERIAL, **(son or {})}
    q.FONDO = {**getattr(q.comun, "FONDO", {}), "terron": .07, **(fondo or {})}
    antes = getattr(q, "turnos", None)

    def turnos(ed):
        for p in ed.piezas:
            if p.junta == "mazo" and p.n.length > .5:
                p.rango = piezas.TECHO
            elif p.junta == "terron":
                p.rango = piezas.PIEDRA
        if antes:
            antes(ed)
        palos = [p for p in ed.piezas if p.junta == "mastil"]
        for parte in {p.parte for p in palos}:             # primero los palos, y lo que cuelga de ellos cuando están todos parados
            suyas = [p for p in ed.piezas if p.parte == parte]
            t, n = min(p.turno for p in suyas), 0
            for p in suyas:
                if p in palos:
                    p.rango, p.turno, n = piezas.POSTE, t + .008 * n, n + 1
                elif p.lo.z > .5:
                    p.turno = max(p.turno, t + .040)
        if palos:
            ed.apoyar()
    despues = getattr(q, "ajustar", None)

    def ajustar(ed):
        if despues:
            despues(ed)
        for p in ed.piezas:
            if p.junta == "mastil":            # se para desde el suelo, como cualquier poste
                p.modo, p.dura, p.pivote = piezas.ALZA, 1.0, V((p.c.x, p.c.y, p.lo.z))
                p.giro, p.desde = V((1.42, 0, 0)), ARRIBA * .03
    q.turnos, q.ajustar = turnos, ajustar
    return q


def quietas(ed, suya):
    """Para variante(ajustar=): donde el edificio de todos trae en andas todo lo que es de una pieza (la mercadería), el techo y los palos vienen como siempre."""
    propias = ("mazo", "terron", "mastil", "pano_cosido", "ribete", "estaca", "nudo", *SUELTAS)
    puestas, antes = [], ed.enteras

    def enteras(*a, **k):
        antes(*a, **k)
        puestas.extend((p, p.desde, p.giro) for p in ed.piezas if p.junta in propias)
    ed.enteras = enteras
    suya(ed)
    del ed.enteras
    for p, desde, giro in puestas:
        p.desde, p.giro = desde, giro


SUELTAS, MATERIAL = (), {"mata": "madera", "mastil": "madera"}      # la mata, agarrada de la roca, cae con ella: lo que es planta no tiene cuerpo, y quedaba en el aire
_palma = Y.techo_palma


def techo_palma(m, A, B, r, ze, zr, cumbre=0.0, *a, **k):
    """El de siempre, en atados de unos veinte centésimos."""
    desde = len(m.T)
    s = _palma(m, A, B, r, ze, zr, cumbre, *a, **k)
    lados, puntas = max(1, round(2 * cumbre / .24)), max(2, round((2 * B + 2 * (A - cumbre)) / .24))
    n = max(1, round(math.hypot(zr - ze, B) / .21))

    def clave(p):
        f = min(n - 1, max(0, int((p.z - ze) / (zr - ze) * n)))
        k = 1 - (f + .5) / n
        if cumbre and abs(p.x) < cumbre:
            return f, 0, p.y > 0, int((p.x + cumbre) / (2 * cumbre) * lados)
        x = p.x - math.copysign(min(cumbre, abs(p.x)), p.x)
        if cumbre:
            t = max(1, round(puntas * k))
            return f, 1, p.x > 0, min(t - 1, int((math.atan2(p.y, abs(x)) / math.pi + .5) * t))
        t = max(3, round(2 * puntas * k))
        return f, 1, False, int((math.atan2(p.y, x) / math.tau + .5) * t) % t
    pedazos(m, desde, clave)
    return s


Y.techo_palma = techo_palma
