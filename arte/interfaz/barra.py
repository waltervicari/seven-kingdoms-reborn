"""Las piezas de la barra de arriba y del minimapa: la piedra que se repite, el marco de granito y oro, los rollos de los informes, los botones, los tres
globos (sueltos y hundidos) y el pan, las monedas y la mano. Todo dibujado de nuevo mirando la barra del 2D y MAP-1 a 3 de I_BUTTON; nada sale de ahí. La brújula es nueva.
Se alumbran una vez acá, con el taller y las luces de arte/menus/taller.py, así en la partida son imágenes sueltas y no cuestan nada.
Las medidas son los puntos de la interfaz (1080 de alto), y cada uno son cuatro píxeles: el doble de lo que pide 4K. GPL-3.0-or-later. Parte de 7k-moderno."""
import ast
import pathlib
import sys

AQUI = pathlib.Path(__file__).parent
sys.path.insert(0, str(AQUI.parent / "menus"))
import taller                                     # noqa: E402
from taller import *                              # noqa: E402,F403

taller.SALIDA = AQUI.parents[1] / ".sk/interfaz"
D = 4                                             # píxeles por punto
ORO = [(58, 28, 8), (128, 78, 22), (204, 142, 48), (244, 200, 96), (255, 236, 168)]
PIEDRA = [(92, 84, 74), (142, 133, 119), (188, 178, 161), (217, 208, 191), (240, 233, 219)]
GRANITO = [(18, 17, 14), (46, 44, 37), (82, 78, 66), (122, 116, 100), (168, 161, 142)]
quiero = sys.argv[sys.argv.index("--") + 1:]


def toca(que):
    return quiero == ["barra"] or que in quiero


def lomo(d, v):
    """La altura de un caño: d y v salen de cinta()."""
    r = d / np.maximum(1 - np.abs(v), 1e-3)
    return np.where(d > 0, r * np.sqrt(np.clip(1 - v * v, 0, 1)), 0)


def piedra():
    """La piedra clara y picada de fondo. Se repite cada 512 puntos en las dos direcciones, y por eso se alumbra con números y no con Cycles."""
    p = Pieza(0, 0, 512, 512, 8101, D)
    fino, medio, grande = p.r(.45), p.r(1.2), p.r(1.8, corte=.012)
    g1, g2, g3 = p.banda(3.4, .40), p.banda(1.7, .40), p.banda(9, .5)
    poros = suave(1.5, 2.4, p.banda(2.6, .45))
    z = .34 * np.tanh(g1) + .30 * np.tanh(g2) + .30 * g3 + .20 * medio + .06 * fino - .8 * poros
    gx, gy = ((np.roll(z, -1, e) - np.roll(z, 1, e)) * D / 2 for e in (1, 0))
    n = np.dstack([-gx * .42, -gy * .42, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    luz = np.clip((n * (np.array([-.46, -.62, .80]) / np.linalg.norm([.46, .62, .80]))).sum(2), 0, 1)
    c = rampa(.63 + .055 * grande + .055 * medio + .05 * fino + .055 * g2, PIEDRA)
    c = mez(c, c * rgb(250, 226, 190), suave(.3, 1.5, p.banda(5, .5)) * .42)      # granos tostados
    c = mez(c, c * rgb(204, 214, 232), suave(.5, 1.7, p.banda(4, .5)) * .60)      # y azulados
    c = mez(c, rgb(66, 57, 46), poros * .55)
    c = c * (.42 + .80 * luz)[..., None] * mez(np.ones(3), rgb(255, 251, 243), luz)
    guardar("piedra", np.clip(c, 0, 1))
    print("LISTA piedra", p.w)


def marco():
    """Una moldura de granito con dos filetes de oro, que rodea cada parte de la barra y el minimapa. Es un cuadro con las orillas que se repiten: 16 puntos
    de esquina y 256 de tramo. Adentro no hay nada, sólo la sombra que echa."""
    lado, tramo, borde = 288, 256, 16
    p = Pieza(0, 0, lado, lado, 8110, D)
    k = (np.arange(lado * D) - borde * D) % (tramo * D)
    def r(b):                                     # se repite cada tramo
        return ruido(tramo * D, tramo * D, b, 1, 1, .06 / D)[np.ix_(k, k)]      # sin manchas grandes: donde un tramo se corta no se nota
    fino, medio, grano = r(.7), r(1.3), r(.95)
    X, Y = np.minimum(p.X, lado - p.X), np.minimum(p.Y, lado - p.Y)
    d = np.minimum(X, Y)
    # de afuera para adentro: el canto, el lomo del granito, un escalón, el filete grueso, un surco y el fino
    z = np.where(d < 5.1, .5 + 2.6 * np.sqrt(np.clip(1 - ((d - 2.35) / 2.75) ** 2, 0, 1)), 0) + .16 * np.tanh(grano) + .13 * medio - .7 * suave(1.7, 2.4, r(1.0))
    c = rampa(.44 + .13 * medio + .10 * fino + .09 * grano, GRANITO)
    c = mez(c, c * rgb(255, 224, 160), suave(.2, 1.4, r(1.1)) * .55)
    rug, met = .50 + .1 * n01(medio), np.zeros_like(d)
    inglete = np.exp(-((X - Y) / .32) ** 2) * (np.maximum(X, Y) < 5.1)      # las dos piedras se juntan a 45 grados en la esquina
    z = z - .8 * inglete
    c = c * (1 - .75 * inglete)[..., None]
    gasto = .5 + .5 * np.tanh(1.2 * r(1.2))
    for en, ancho, alto in ((6.15, 1.05, 2.3), (8.12, .52, 1.3)):
        t = np.clip(1 - np.abs(d + .05 * medio - en) / ancho, 0, 1)
        m = t > 0
        lomo_ = np.sqrt(1 - (1 - t) ** 2)
        z = np.where(m, .4 + alto * lomo_ - .12 * suave(1.5, 2.3, r(.9)), z)
        c = np.where(m[..., None], rampa(.34 + .36 * lomo_ + .07 * medio + .05 * fino - .14 * gasto * (lomo_ < .8), ORO), c)
        rug, met = np.where(m, .20 + .10 * n01(medio) + .10 * gasto, rug), np.where(m, 1.0, met)
    surco = (d > 7.2) & (d < 7.6) | (d > 4.75) & (d < 5.1)
    z, c = np.where(surco, 0, z), np.where(surco[..., None], c * .10, c)
    borde_ = 8.62 - d
    # un remache de oro en cada esquina, donde se cruzan los filetes
    q = 2.35 - np.hypot(X - 6.7, Y - 6.7)
    m = q > 0
    cupula = np.sqrt(np.clip(1 - ((2.35 - q) / 2.4) ** 2, 0, 1))
    anillo = np.exp(-((q - .75) / .22) ** 2)
    z = np.where(m, 1.2 + 2.6 * cupula - .9 * anillo, z)
    c = np.where(m[..., None], rampa(.62 + .07 * medio - .28 * anillo, ORO), c)
    rug, met = np.where(m, .20, rug), np.where(m, 1.0, met)
    p.capa(np.maximum(borde_, q), z, c, rug, met)
    p.gastar(filo=.55, mugre=.85, radio=.7, tono=(255, 244, 214))
    foto(p, "marco", muestras=128, sol=3.8, mundo=1.05, piso=-2.0, cada=2)


def costado():
    """El granito que rellena a los lados del marco del minimapa, hasta el ancho del panel. Se repite para abajo cada 256 puntos."""
    lado, tramo = 24, 256
    p = Pieza(0, 0, lado, tramo + 32, 8111, D)
    k = (np.arange((tramo + 32) * D) - 16 * D) % (tramo * D)
    def r(b):
        return ruido(tramo * D, tramo * D, b, 1, 1, .06 / D)[k][:, :lado * D]
    fino, medio, grano = r(.7), r(1.3), r(.9)
    d = np.minimum(p.X, lado - p.X)
    c = rampa(.46 + .13 * medio + .11 * fino + .10 * grano, GRANITO)
    c = mez(c, c * rgb(255, 224, 160), suave(.2, 1.4, r(1.1)) * .55)
    p.capa(np.full(d.shape, 9.0, f32), 2.6 * redondo(d + .1, 2.4) + .24 * np.tanh(grano) + .20 * medio, c, .55 + .1 * n01(medio))
    p.gastar(filo=.45, mugre=.75, radio=.9)
    foto(p, "costado", sombra=False, muestras=128, sol=3.6, mundo=1.0)


def rollo():
    """El rótulo de cada informe: un pergamino de fibras cruzadas, con el borde comido, enrollado en dos varas torneadas con perillas de bronce. El elegido,
    encendido como en el 2D; y uno para cuando se le pasa el mouse por encima."""
    W, H = 140, 38
    for nombre in ("rollo", "rollo_encima", "rollo_elegido"):
        p = Pieza(-4, -4, W + 6, H + 6, 8120, D)
        fino, medio, grande = p.r(.8), p.r(1.35), p.r(1.9)
        hilos = .6 * p.r(.8, ax=9) + .4 * p.r(.8, ay=9)
        X = np.minimum(p.X, W - p.X)              # las dos puntas, iguales
        # el borde de arriba y de abajo, desparejo y con alguna muesca
        muesca = suave(1.25, 2.4, p.r(1.5, corte=.02, ay=6)) * .9
        hoja = caja(p.X, p.Y, 4, 5.2, W - 4, H - 5.2, .4) + .30 * medio + .16 * fino - muesca * (np.abs(p.Y - H / 2) > 9)
        claro = [(138, 100, 52), (196, 164, 108), (234, 212, 166), (250, 237, 206), (255, 250, 236)]
        if nombre == "rollo_elegido":
            claro = [(150, 96, 6), (214, 152, 14), (250, 204, 40), (255, 230, 92), (255, 248, 178)]
        curva_ = np.exp(-((X - 14.4) / 3.6) ** 2)
        orilla = suave(4.2, .1, hoja)
        manchas = suave(.7, 2.0, p.r(1.9))
        c = rampa(.70 + .035 * grande + .035 * medio + .055 * hilos + .03 * fino - .26 * orilla ** 2 - .24 * curva_ - .07 * manchas, claro)
        p.capa(hoja, 1.0 + 1.9 * curva_ + .16 * medio + .11 * hilos + .30 * grande * suave(16, 40, X) + .35 * orilla, c, .78 + .08 * n01(medio))
        # el pergamino enrollado en la vara: tres vueltas que se asoman
        rol = np.minimum(4.7 + .12 * medio - np.abs(X - 7.5), np.minimum(p.Y - 4.2, H - 4.2 - p.Y) + .22 * fino)
        t = (X - 7.5) / 4.8
        alto = np.sqrt(np.clip(1 - t ** 2, 0, 1))
        vuelta = suave(.42, .08, np.abs(X - 10.7 - .10 * medio)) + .8 * suave(.36, .08, np.abs(X - 9.3 - .10 * medio)) + .7 * suave(.36, .1, np.abs(X - 4.6))
        p.capa(rol, 1.4 + 6.0 * alto + .08 * hilos - .45 * vuelta, rampa(.64 + .06 * medio + .06 * hilos - .30 * vuelta + .06 - .36 * np.abs(t) ** 2.2, claro), .70)
        for y0 in (4.2, H - 4.2):
            s_ = 1 if y0 < 10 else -1
            y = (p.Y - y0) * s_                    # hacia afuera, negativo
            # torneada: un plato, un cuello y la perilla
            for y1, y2, ancho, tono, metal in ((-.5, 1.5, 5.6, 0, 0), (-1.3, -.4, 4.0, 1, 1)):
                e = np.minimum(ancho - np.abs(X - 7.5), np.minimum(y - y1, y2 - y))
                r_ = np.sqrt(np.clip(1 - ((X - 7.5) / (ancho + .05)) ** 2, 0, 1))
                col = rampa(.54 + .08 * medio + .05 * fino, ORO) if tono else rampa(.26 + .30 * r_ + .10 * medio + .06 * p.r(.7, ax=7), [(34, 14, 7), (82, 38, 18), (136, 72, 34), (186, 114, 60), (224, 170, 110)])
                p.capa(e, 1.8 + ancho * .95 * r_ * redondo(e + .25, .75), col, .22 + .16 * (1 - metal) + .05 * n01(medio), 1.0 * metal)
            q = 2.7 - np.hypot(X - 7.5, (y + 2.5) * 1.05)
            aro = np.exp(-((y + 2.5) / .28) ** 2)
            p.capa(q, 2.6 + 5.6 * np.sqrt(np.clip(1 - ((2.7 - q) / 2.75) ** 2, 0, 1)) - .35 * aro, rampa(.60 + .06 * medio + .04 * fino - .12 * aro, ORO), .18 + .06 * n01(medio), 1.0)
        p.gastar(filo=.34, mugre=.70, radio=.8, tono=(255, 246, 220))
        foto(p, nombre, muestras=128, sol=3.4, mundo=1.05, exposicion={"rollo_encima": .62}.get(nombre, .28))


def _flecha(X, Y, x, y, r):
    return poligonos(X, Y, [[(x - r * .62, y - r), (x + r * .86, y), (x - r * .62, y + r)]])


SIMBOLOS = {                                      # tallados en la piedra, con el pie en el medio del botón
    "lento": lambda X, Y: np.maximum(_flecha(-X, Y, 5.2, 0, 6.4), _flecha(-X, Y, -4.2, 0, 6.4)),
    "rapido": lambda X, Y: np.maximum(_flecha(X, Y, 5.2, 0, 6.4), _flecha(X, Y, -4.2, 0, 6.4)),
    "andar": lambda X, Y: _flecha(X, Y, -.6, 0, 7.6),
    "pausa": lambda X, Y: np.maximum(caja(X, Y, -6.0, -6.8, -1.7, 6.8, .5), caja(X, Y, 1.7, -6.8, 6.0, 6.8, .5)),
}


def boton():
    """Los botones de la velocidad, con su dibujo tallado, y el de MENÚ: una losa biselada metida en su cuadro negro. Sueltos y apretados."""
    for nombre, W, H, hundido in [(f"boton_{q}{h}", 38, 28, bool(h)) for q in SIMBOLOS for h in ("", "_hundido")] + [("menu", 132, 52, False), ("menu_hundido", 132, 52, True)]:
        p = Pieza(-3, -3, W + 3, H + 3, 8130 + W, D)
        fino, medio, g1, g2 = p.r(.6), p.r(1.3), p.banda(3.2, .4), p.banda(1.7, .4)
        piel = .17 * np.tanh(g1) + .12 * np.tanh(g2) + .10 * medio
        grande = W > 100
        saltado = suave(1.5, 2.6, p.r(1.5, corte=.02)) * 1.3      # algún canto saltado
        d = caja(p.X, p.Y, 0, 0, W, H, 1.8) + .10 * medio
        if grande:                                # el cuadro: un canto de granito, un hilo de oro y el hueco negro
            oro = np.clip(1 - np.abs(d - 4.05) / .55, 0, 1)
            canto = d < 3.4
            z = np.where(canto, .7 + 2.1 * redondo(np.minimum(d, 3.4 - d) + .1, 1.5) + .12 * np.tanh(g2), .1) + np.where(oro > 0, 1.2 * np.sqrt(1 - (1 - oro) ** 2), 0)
            col = np.where(canto[..., None], rampa(.50 + .11 * medio + .08 * fino + .08 * g2, GRANITO), rgb(9, 8, 7))
            col = np.where((oro > 0)[..., None], rampa(.58 + .10 * medio, ORO), col)
            p.capa(d, z, col, np.where(oro > 0, .24, .52), (oro > 0) * 1.0)
            d = caja(p.X, p.Y, 5.6, 5.6, W - 5.6, H - 5.6, 1.6) + .12 * medio - saltado * .5
        else:
            oro = np.clip(1 - np.abs(d - .75) / .75, 0, 1)
            p.capa(d, .2 + 1.3 * np.sqrt(1 - (1 - oro) ** 2), np.where((oro > 0)[..., None], rampa(.30 + .42 * oro + .10 * medio, ORO), rgb(9, 8, 7)), .24, (oro > 0) * 1.0)
            d = d - 2.0 - saltado * .4
        alto = (.4 + .9 * redondo(d, 1.4)) if hundido else (.9 + 3.6 * redondo(d, 3.6))
        c = rampa((.40 if hundido else .57) + .06 * medio + .05 * fino + .05 * g2, PIEDRA) * (rgb(186, 181, 174) if grande else 1)
        if not grande:
            f = SIMBOLOS[nombre.split("_")[1]](p.X - W / 2, p.Y - H / 2) + .10 * medio
            hondo = suave(-.35, 1.15, f)
            alto = alto - 1.9 * hondo
            c = mez(c, rampa(.30 + .10 * medio + .06 * fino, [(12, 8, 5), (34, 24, 15), (62, 46, 30), (96, 76, 52)]), suave(.1, .9, f) * .93)
        p.capa(d, alto + piel, c, .62 + .08 * n01(medio))
        p.gastar(filo=.50, mugre=.80, radio=.9)
        foto(p, nombre, muestras=128, sol=3.6 if not hundido else 2.5, mundo=.95)


def _hoja(p, x, y, a, largo, ancho):
    """Una hoja de laurel, con su nervio: distancia y altura."""
    X, Y = (p.X - x) * math.cos(a) + (p.Y - y) * math.sin(a), -(p.X - x) * math.sin(a) + (p.Y - y) * math.cos(a)
    t = np.clip(X / largo, 0, 1)
    w = ancho * np.sqrt(np.clip(np.sin(np.pi * t ** .8), 0, 1)) * 1.0
    d = np.where((X > 0) & (X < largo), w - np.abs(Y), -np.hypot(np.minimum(X, 0) + np.maximum(X - largo, 0), Y))
    return d, np.exp(-(Y / .35) ** 2) * (d > 0)


def friso():
    """Lo que llena la piedra entre una cosa y otra: una corona tallada entre dos ramas de laurel. Suelta, floron; con las ramas, friso."""
    for nombre, W in (("floron", 60), ("friso", 260)):
        H = 50
        p = Pieza(0, 0, W, H, 8200, D)
        fino, medio, g1, g2 = p.r(.6), p.r(1.3), p.banda(3.2, .4), p.banda(1.7, .4)
        cx, cy = W / 2, H / 2
        alto, dd = np.zeros_like(p.X), np.full(p.X.shape, -9.0, f32)
        def sumar(d, sube, r):
            nonlocal alto, dd
            alto = np.maximum(alto, np.where(d > 0, sube * redondo(d, r), 0))
            dd = np.maximum(dd, d)
        X, Y = p.X - cx, p.Y - cy
        sumar(poligonos(X, Y, [[(-13, 6), (-15.5, -8), (-8, -1.5), (0, -13), (8, -1.5), (15.5, -8), (13, 6)]]), 2.2, 2.0)
        sumar(caja(X, Y, -13, 7.4, 13, 12.4, 1.0), 2.4, 1.8)
        for x, y in ((-15.5, -10.2), (0, -15.4), (15.5, -10.2)):
            sumar(2.5 - np.hypot(X - x, Y - y), 2.6, 2.2)
        for x in (-8, 0, 8):
            alto = alto - 1.0 * suave(-.2, .7, 1.7 - np.hypot(X - x, (Y - 9.9) * 1.25))
        nervios = np.zeros_like(alto)
        if W > 100:
            for m in (1, -1):
                rama = lambda t: (cx + m * (24 + 92 * t), cy + 5.5 - 9.0 * math.sin(t * 3.6) * (1 - .25 * t))
                pts = [(*rama(t), 1.05 - .55 * t) for t in np.linspace(0, 1, 9)]
                sumar(cinta(p.X, p.Y, pts, 90)[0], 1.5, 1.0)
                for k in range(17):               # de a una, a un lado y al otro, con aire entre ellas: se tienen que contar desde lejos
                    t = .05 + k / 17 * .93
                    (x, y), (x2, y2) = rama(t), rama(t + .02)
                    lado = 1 if k % 2 else -1
                    d, n = _hoja(p, x, y, math.atan2(y2 - y, x2 - x) + lado * m * (.74 - .16 * t), 13.0 - 4.5 * t, 3.1 - 1.0 * t)
                    sumar(d, 2.2, 1.8)
                    nervios = np.maximum(nervios, n)
                x, y = rama(1.02)
                sumar(2.0 - np.hypot(p.X - x, p.Y - y), 2.2, 1.8)
            alto = alto - .55 * nervios
        # tallado hacia adentro de un campo apenas rebajado, y gastado: no compite con los números
        campo = suave(4.0, -.5, -dd)
        z = .18 * np.tanh(g1) + .14 * np.tanh(g2) + .10 * medio - 1.2 * campo * (dd < 0) + alto * (1 - .20 * suave(.6, 1.8, p.r(1.4)))
        c = rampa(.62 + .05 * medio + .05 * fino + .05 * g2 + .05 * np.clip(alto, 0, 2) - .20 * campo * (dd < 0), PIEDRA) * rgb(250, 233, 208)
        p.capa(np.minimum(dd + 3.6, 9), z + 2, c, .70)
        p.gastar(filo=.45, mugre=.95, radio=1.0)
        foto(p, nombre, sombra=True, muestras=128, sol=3.2, mundo=1.0, piso=1.9)
        i = bpy.data.images.load(str(taller.SALIDA / f"{nombre}.png"), check_existing=False)      # la orilla se pierde en la piedra, sin raya
        a = np.array(i.pixels[:], f32).reshape(p.h, p.w, 4)
        a[..., 3] *= suave(-2.3, -.4, dd)[::-1]
        i.pixels[:] = a.ravel()
        i.save()


TIERRAS = next(ast.literal_eval(n.value) for n in ast.parse((AQUI.parent / "menus/marco.py").read_text()).body
               if isinstance(n, ast.Assign) and n.targets[0].id == "TIERRAS")


def globos():
    """El mundo en su hueco, tres veces: con sus montes y bosques; de piedra, con un reino de cada color; y de piedra, con los pueblos.
    El que está apretado queda más hondo, más chico y a la sombra."""
    for cual, nombre in enumerate(("terreno", "reinos", "liso")):
        for hundido in (0, 1):
            p = Pieza(-1, -1, 67, 67, 8150, D)
            fino, medio, grano = p.r(.8), p.r(1.35), p.banda(1.6, .4)
            X, Y = p.X - 32, p.Y - 32
            r = np.hypot(X, Y)
            R = 21.0 if hundido else 25.5
            q = np.minimum(r / R, 1)
            x, y, zz = X / R, -Y / R, np.sqrt(1 - q * q)
            inc = math.radians(34)
            lat = np.degrees(np.arcsin(np.clip(y * math.cos(inc) + zz * math.sin(inc), -1, 1)))
            lon = np.degrees(np.arctan2(x, zz * math.cos(inc) - y * math.sin(inc))) + 30
            tierra = tierra_firme(TIERRAS, lon + 1.6 * medio, lat + 1.6 * p.r(1.35))
            t = suave(-.8, .8, tierra)
            # el hueco: un canto gastado de piedra y la pared que baja, más oscura del lado de la luz
            pared = suave(27, 31, r)
            hueco = rampa(.20 + .55 * suave(29.2, 30.6, r) + .06 * medio + .22 * suave(-.2, .9, (X * .55 + Y * .8) / 30) * pared, [(4, 4, 4), (20, 19, 17), (62, 58, 52), (122, 115, 104), (184, 175, 160)])
            p.capa(31 - r, .1 + 2.1 * suave(26.5, 30.4, r) + .10 * medio * pared, hueco, .7)
            mar = rampa(.52 + .06 * medio + .05 * fino, [(4, 40, 46), (8, 84, 88), (22, 142, 136), (84, 196, 178), (160, 232, 214)])
            if cual == 0:
                monte = suave(.1, 1.3, p.banda(9, .5)) * suave(0, 5, tierra)
                bosque = suave(.3, 1.0, p.banda(6, .4)) * suave(0, 4, tierra) * (1 - monte)
                suelo = rampa(.50 + .08 * medio + .08 * fino, [(48, 62, 18), (92, 112, 36), (142, 160, 62), (188, 192, 100), (224, 222, 150)])
                suelo = mez(suelo, rampa(.50 + .12 * grano, [(24, 40, 12), (42, 66, 20), (66, 94, 34), (98, 126, 50)]), bosque * .85)
                suelo = mez(suelo, rampa(.52 + .10 * medio, [(92, 72, 34), (150, 124, 62), (198, 172, 98), (232, 214, 150)]), monte * .9)
                c, bulto, rug, met = mez(mar, suelo, t), .9 * t + 1.7 * monte * t + .35 * np.tanh(grano) * bosque, .34 + .3 * t, .1
            else:
                gris = rampa(.53 + .06 * medio + .06 * fino + .04 * grano, [(70, 66, 62), (116, 111, 105), (164, 158, 150), (202, 196, 187), (232, 227, 218)])
                c, bulto, rug, met = mez(gris, mar, t * .95), .8 * t + .16 * np.tanh(grano) * (1 - t), .54 - .20 * t, 0.0
                if cual == 1:                     # lon, lat, ancho y color del esmalte de cada reino
                    for a, b, m, tono in ((40, 50, 23, (244, 206, 20)), (1, 46, 12, (196, 26, 14)), (104, 36, 19, (232, 112, 16)), (25, 3, 16, (196, 26, 14)), (-4, 20, 14, (40, 92, 214)), (78, 20, 9, (120, 44, 150))):
                        e = m - np.hypot((lon - a) * np.cos(np.radians(lat)), lat - b) + 1.7 * p.r(1.7) * 1.4
                        e = np.minimum(e, tierra)
                        s = suave(.0, .9, e)
                        c = mez(c, rampa(.62 + .10 * medio + .08 * fino - .3 * suave(2.2, .4, e), [tuple(v * k for v in tono) for k in (.35, .65, .9)] + [tuple(min(255, v * 1.12 + 26) for v in tono)]), s * .96)
                        bulto, rug = bulto + .55 * s, rug * (1 - s) + .26 * s
                else:
                    for a, b, tono in ((34, 50, (250, 212, 20)), (4, 44, (206, 30, 16)), (62, 40, (250, 212, 20)), (24, 6, (206, 30, 16)), (-4, 22, (40, 96, 220)), (102, 32, (206, 30, 16)), (76, 62, (40, 96, 220))):
                        e = 3.8 - np.maximum(np.abs(lon - a) * np.cos(np.radians(lat)), np.abs(lat - b))
                        s = suave(-.3, .3, e)
                        c = mez(c, rgb(12, 10, 8), suave(-1.5, -.8, e) * .8)
                        c, bulto = mez(c, rampa(.62 + .1 * medio, [tuple(v * k for v in tono) for k in (.5, .85, 1.0)]), s), bulto + .7 * s
            if hundido:
                c = np.clip(c * .95, 0, 1)
            p.capa(R - r, (-2 if hundido else 1.2) + (15 if hundido else 21) * zz + bulto + .05 * medio, c, rug, met)
            p.gastar(filo=.30, mugre=.60, radio=.8)
            foto(p, f"globo_{nombre}{'_hundido' if hundido else ''}", muestras=160, sol=3.1 if hundido else 3.3, mundo=.85 if hundido else .95)


def brujula():
    """La que devuelve la cámara a su ángulo, en el mismo hueco que los globos: la esfera de marfil con su rosa, suelta y hundida, y la aguja aparte, que en la
    partida gira con la vista."""
    for hundido in (0, 1):
        p = Pieza(-1, -1, 67, 67, 8152, D)
        fino, medio = p.r(.8), p.r(1.35)
        X, Y = p.X - 32, p.Y - 32
        r = np.hypot(X, Y)
        R = 22.5 if hundido else 26.0
        pared = suave(27, 31, r)
        hueco = rampa(.20 + .55 * suave(29.2, 30.6, r) + .06 * medio + .22 * suave(-.2, .9, (X * .55 + Y * .8) / 30) * pared, [(4, 4, 4), (20, 19, 17), (62, 58, 52), (122, 115, 104), (184, 175, 160)])
        p.capa(31 - r, .1 + 2.1 * suave(26.5, 30.4, r) + .10 * medio * pared, hueco, .7)
        base = 1.7 if hundido else 3.0
        aro = np.minimum(R - r, r - (R - 4.2)) + .05 * medio
        p.capa(R - r, base - .6 + .05 * medio, rampa((.52 if hundido else .60) + .07 * medio + .05 * fino - .16 * suave(R - 10, R - 4, r), [(96, 74, 44), (156, 130, 86), (206, 184, 138), (232, 216, 176), (248, 238, 208)]), .5)
        rosa = []
        for k in range(8):                        # las cuatro puntas largas y las cuatro cortas
            a, largo, ancho = k * math.pi / 4, R - 5.6 if k % 2 == 0 else R - 11.5, 3.4 if k % 2 == 0 else 2.6
            u, v = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a))
            rosa.append([(32 + u[0] * largo, 32 + u[1] * largo), (32 + v[0] * ancho, 32 + v[1] * ancho), (32 - v[0] * ancho, 32 - v[1] * ancho)])
        d = np.max([poligonos(p.X, p.Y, [q]) for q in rosa], axis=0) + .06 * medio
        p.capa(d, base - .5 + .25 * redondo(d, .8), rampa(.42 + .10 * medio, [(26, 40, 44), (44, 74, 80), (72, 112, 116), (120, 156, 154)]), .5)
        p.capa(aro, base + 2.0 * redondo(aro, 2.0), rampa((.50 if hundido else .60) + .08 * medio + .05 * fino, ORO), .24 + .08 * n01(medio), 1.0)
        p.gastar(filo=.35, mugre=.6, radio=.8)
        foto(p, f"globo_brujula{'_hundido' if hundido else ''}", muestras=160, sol=3.1 if hundido else 3.3, mundo=.85 if hundido else .95)
    p = Pieza(0, 0, 48, 48, 8154, D)
    medio = p.r(1.35)
    X, Y = p.X - 24, p.Y - 24
    norte = poligonos(p.X, p.Y, [[(24, 3), (29.6, 24.2), (18.4, 24.2)]]) + .05 * medio
    sur = poligonos(p.X, p.Y, [[(24, 45), (18.4, 23.8), (29.6, 23.8)]]) + .05 * medio
    lados = 1.0 - np.abs(X) / 5.6                  # el lomo por el medio, a lo largo
    p.capa(np.maximum(norte, sur) + 1.0, np.full_like(X, .4), rampa(.3 + .1 * medio, [(10, 7, 3), (30, 22, 10), (56, 42, 20)]), .6)
    p.capa(sur, .8 + 2.2 * lados, rampa(.62 + .08 * medio, [(70, 72, 76), (128, 132, 138), (190, 194, 200), (232, 236, 240)]), .28, .7)
    p.capa(norte, .8 + 2.2 * lados, rampa(.62 + .08 * medio, [(84, 6, 4), (158, 16, 8), (214, 34, 18), (246, 92, 60)]), .30, .15)
    c = 4.2 - np.hypot(X, Y) + .05 * medio
    p.capa(c, 2.6 + 2.0 * redondo(c, 3.0), rampa(.62 + .08 * medio, ORO), .24, 1.0)
    foto(p, "aguja", muestras=160, sol=3.4, mundo=1.05)


def flecha():
    """La que dice, al lado del globo de los reinos, si también se pintan en el terreno."""
    p = Pieza(0, 0, 14, 22, 8170, D)
    medio = p.r(1.35)
    d = poligonos(p.X, p.Y, [[(2, 2), (11.5, 10.5), (2, 19)]]) + .08 * medio
    p.capa(d + 1.7, .3 + .6 * redondo(d + 1.7, 1.0), rampa(.30 + .1 * medio, [(10, 7, 3), (30, 22, 10), (56, 42, 20)]), .6)      # el contorno, para que se vea en el hueco y en la piedra
    p.capa(d, 1.2 + 3.0 * redondo(d, 2.6), rampa(.66 + .08 * medio, [(96, 62, 4), (182, 130, 8), (244, 200, 28), (255, 230, 80), (255, 248, 176)]), .26, .8)
    foto(p, "flecha", muestras=128, sol=3.4, mundo=1.05)


def engaste():
    """El aro de oro donde va el color del reino: adentro, sólo la sombra y el brillo del esmalte."""
    p = Pieza(-2, -2, 34, 34, 8175, D)
    medio, fino = p.r(1.35), p.r(.8)
    d = caja(p.X, p.Y, 1, 1, 31, 31, 3.5)
    aro = np.minimum(d, 3.4 - d) + .06 * medio
    p.capa(aro, .4 + 2.6 * redondo(aro, 1.7) + .05 * p.planos(3, .3), rampa(.58 + .08 * medio + .05 * fino, ORO), .25 + .08 * n01(medio), 1.0)
    p.gastar(filo=.4, mugre=.6, radio=.7, tono=(255, 236, 170))
    foto(p, "engaste", muestras=128, sol=3.4, mundo=1.05, piso=-1.2)


def pan():
    """Dos hogazas largas, con sus tajos y la harina."""
    p = Pieza(-1, -1, 59, 41, 8180, D)
    fino, medio, grande, grano = p.r(.8), p.r(1.35), p.r(1.9), p.banda(1.1, .5)
    for k, (dx, dy) in enumerate(((0, 0), (1.5, 14.5))):
        d, s, v = cinta(p.X, p.Y, [(5 + dx, 4.6 + dy, 2.6), (12 + dx, 5.6 + dy, 6.0), (26 + dx, 8.8 + dy, 7.5), (40 + dx, 13.0 + dy, 6.6), (49 + dx, 16.4 + dy, 2.8)])
        d = d + .18 * medio
        tajo = np.abs((s - 3 - v * 5.2) % 9.2 - 4.6)      # en diagonal
        lejos = suave(4, 9, s) * suave(47, 40, s) * suave(1.0, .72, np.abs(v + .10))
        abierto = suave(2.0, 1.1, tajo + .30 * medio) * lejos
        labio = np.exp(-((tajo - 2.3) / .55) ** 2) * lejos
        z = lomo(d, np.clip(v, -.999, .999)) + 3.0 * k + .85 * labio - .95 * abierto + .14 * np.tanh(grano) + .12 * medio
        horno = .55 + .10 * grande + .07 * medio + .05 * fino - .30 * suave(.45, 1.0, np.abs(v)) + .10 * labio
        c = rampa(horno, [(58, 20, 5), (124, 52, 12), (188, 96, 28), (222, 142, 56), (244, 190, 104)])
        c = mez(c, rampa(.60 + .12 * grano + .08 * medio, [(196, 132, 62), (232, 184, 110), (248, 218, 160), (255, 240, 204)]), abierto * .92)
        c = mez(c, rgb(255, 244, 222), suave(.9, 2.0, p.banda(1.3, .5) + .4 * grande) * .34 * (1 - abierto))
        p.capa(d, z, c, .50 + .16 * abierto + .08 * n01(medio))
    p.gastar(filo=.25, mugre=.75, radio=1.0, tono=(255, 232, 190))
    foto(p, "pan", muestras=160, sol=3.5, mundo=1.05)


def monedas():
    """Una pila de monedas volcada, con una corona acuñada."""
    p = Pieza(-1, -1, 51, 45, 8185, D)
    fino, medio = p.r(.8), p.r(1.35)
    corona = [(-6.6, 3.6), (-7.6, -3.8), (-3.7, -.4), (0, -5.6), (3.7, -.4), (7.6, -3.8), (6.6, 3.6)]
    n = 6
    for k in range(n):
        cx, cy = 29.5 - 2.35 * k + .9 * math.sin(k * 2.3), 26.0 - 1.95 * k + .7 * math.cos(k * 1.7)
        x, y = (p.X - cx) / 15.2, (p.Y - cy) / 13.6
        r = np.hypot(x, y)
        d = (1 - r) * 13.6 + .06 * medio
        a = np.arctan2(y, x)
        canto = suave(1.5, .7, d) * (.5 + .5 * np.sin(a * 84))
        aro = np.exp(-((d - 1.9) / .75) ** 2)
        perlas = np.exp(-((d - 4.0) / .42) ** 2) * suave(-.2, .6, np.sin(a * 40))
        cuno = suave(-.25, .55, poligonos(x * 13.6, y * 13.6, [corona]) + .12 * medio) if k == n - 1 else 0
        z = 2.1 * k + 1.5 * redondo(d, 1.1) + .75 * aro + .40 * perlas + .95 * cuno - .25 * canto + .07 * medio + .04 * p.planos(3.5, .3)
        c = rampa(.60 + .08 * medio + .05 * fino + .06 * aro - .10 * suave(3, 6, d) * (1 - cuno) - .16 * canto, ORO)
        p.capa(d, z, c, .22 + .09 * n01(medio) + .10 * suave(3, 5, d), 1.0)
    p.gastar(filo=.45, mugre=.85, radio=.8, tono=(255, 238, 176))
    foto(p, "monedas", muestras=160, sol=3.5, mundo=1.15)


for que in (piedra, marco, costado, rollo, boton, friso, globos, brujula, flecha, engaste, pan, monedas):
    if toca(que.__name__):
        que()
