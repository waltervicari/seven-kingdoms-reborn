"""El guardarropa. Cada función toma el cuerpo (medidas.Cuerpo) y devuelve una Prenda cortada a su medida; con parámetros salen las demás.
7k-moderno. GPL-3.0-or-later.
"""
import numpy as np

from medidas import suave, unidad
from molde import Pano, Prenda, largo, repartir

A = lambda *p: np.array(p, float)


# ---------------------------------------------------------------- túnicas
def _linea_del_brazo(c, extra=.25):
    """El eje del brazo izquierdo (x > 0), redondeado en el codo: puntos y recorrido."""
    p = np.array([c.J["hombro_i"], c.J["codo_i"], c.J["muneca_i"], c.J["muneca_i"] + unidad(c.J["muneca_i"] - c.J["codo_i"]) * extra])
    q = repartir(p, 80)
    for _ in range(60):
        q[1:-1] = .5 * q[1:-1] + .25 * (q[:-2] + q[2:])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    return q, s


def tunica(c, pincel, ruedo=.52, holgura=1.14, vuelo=1.45, manga=1.0, arruga_manga=1.10, puno=.125, brazo=.20, sisa=.165, caida=38, escote=(.082, .075, .015), tajo=0.0, tajo_atras=0.0, pliegues=(.075, .010), infla=0.0, pico=0.0, abre=.012, nombre="tunica", **mas):
    """Túnica cortada en T, de dos paños. ruedo: altura del borde, en metros de una persona de 1,74. holgura: cuánto más ancha que el pecho.
    vuelo: ancho del ruedo contra el del pecho. manga: hasta dónde llega (1, la muñeca; 0,45, arriba del codo); arruga_manga: tela de más a lo largo.
    puno y brazo: ancho de la manga tendida, en la boca y en la axila. escote: medio ancho, bajada adelante y atrás. tajo, tajo_atras: hasta qué altura se abre el ruedo (0, cerrado).
    pliegues: cada cuánto y con qué hondura arranca fruncida en la cintura; infla: cuánto más afuera arranca, si va sobre otra prenda.
    pico: el escote, de redondo (0) a en punta (1). abre: cuánto se separan abajo las dos hojas del tajo, para cada lado."""
    m = c.alto / 1.739
    ho, cz = c.J["hombro_i"], c.J["hombro_i"][2]
    an, y0, y1 = c.ancho_y_fondo(cz - .16 * m)
    cont = np.pi * (3 * (an + (y1 - y0) / 2) - np.sqrt((3 * an + (y1 - y0) / 2) * (an + 3 * (y1 - y0) / 2)))
    wa = cont * holgura / 4                                             # medio paño
    q, s = _linea_del_brazo(c)
    L_brazo = np.linalg.norm(c.J["codo_i"] - ho) + np.linalg.norm(c.J["muneca_i"] - c.J["codo_i"])
    L = L_brazo * manga * arruga_manga
    a = np.radians(caida)
    d, n = A(np.cos(a), -np.sin(a)), A(np.sin(a), np.cos(a))
    c0 = A(ho[0], cz)
    rb, rp = brazo * m / 2, puno * m / 2
    r = lambda t: rb + (rp - rb) * suave(-.1, 1.0, t / max(L, 1e-6)) if manga > .6 else rb + (rp - rb) * np.clip(t / L, 0, 1)
    zr, zc = ruedo * m, 1.055 * m
    nw = escote[0] * m
    zn = c.J["cuello"][2] - .030 * m
    ts = np.linspace(.06 * m, L, 24)
    arriba = np.array([c0 + d * t + n * r(t) for t in ts])
    abajo = np.array([c0 + d * t - n * r(t) for t in ts])
    axila = np.array([wa, cz - sisa * m])
    k = np.nonzero(abajo[:, 0] > wa + .09 * m)[0]
    baja = abajo[k[0]:] if len(k) else abajo[-1:]
    baja = repartir(np.concatenate([[axila], baja]), 30)                # la axila, redondeada
    for _ in range(14):
        baja[1:-1] = .5 * baja[1:-1] + .25 * (baja[:-2] + baja[2:])
    wr = wa * vuelo
    costado = np.array([axila, [wa * .985, zc + .06 * m], [wa * 1.0, zc], *[[wa + (wr - wa) * suave(0, 1, x) ** .8, zc + (zr + .055 * m - zc) * x] for x in (.2, .4, .6, .8, 1.0)]])       # a los costados cuelga más: se corta más corto
    hombro = np.concatenate([[[nw, zn]], [[nw + (arriba[0][0] - nw) * .5, zn + (arriba[0][1] - zn) * .42]], arriba])

    def panos(lado):
        """lado: +1 adelante, -1 atrás. En el plano, s = x adelante y s = -x atrás: así la textura no sale en espejo."""
        hondo, tj = escote[1 if lado > 0 else 2] * m, tajo if lado > 0 else tajo_atras
        t = np.linspace(-1, 1, 15)
        pc = pico if lado > 0 else 0
        cu = np.stack([nw * np.sin(t * np.pi / 2), zn - hondo * ((1 - pc) * np.cos(t * np.pi / 2) ** .8 + pc * (1 - np.abs(np.sin(t * np.pi / 2))))], 1)[::-1]
        ru = np.stack([np.linspace(-wr, wr, 25), zr + .055 * m * np.abs(np.linspace(-1, 1, 25)) ** 2.4], 1)
        ru[1:-1, 1] += .006 * m * np.sin(np.arange(23) * 1.9 + lado) + .004 * m * np.sin(np.arange(23) * .7 + 2 * lado)      # cortado a ojo
        ru[0, 1] = ru[-1, 1] = zr + .055 * m
        esp = lambda p: p * [-1, 1]
        lados = {"costado_i": costado[::-1], "manga_i": baja, "boca_i": np.array([abajo[-1], arriba[-1]]), "hombro_i": hombro[::-1], "cuello": cu,
                 "hombro_d": esp(hombro), "boca_d": esp(np.array([arriba[-1], abajo[-1]])), "manga_d": esp(baja[::-1]), "costado_d": esp(costado)}
        orden = ["costado_i", "manga_i", "boca_i", "hombro_i", "cuello", "hombro_d", "boca_d", "manga_d", "costado_d"]
        if tj:
            zt = tj * m
            lados.update(ruedo_d=np.concatenate([ru[ru[:, 0] < -.008 - abre], [[-abre, zr]]]), tajo_d=A((-abre, zr), (-.001, zt)), tajo_i=A((.001, zt), (abre, zr)), pico=A((-.001, zt), (.001, zt)),
                         ruedo_i=np.concatenate([[[abre, zr]], ru[ru[:, 0] > .008 + abre]]))
            orden = ["ruedo_d", "tajo_d", "pico", "tajo_i", "ruedo_i"] + orden
        else:
            lados["ruedo"] = ru
            orden = ["ruedo"] + orden
        if lado < 0:
            lados = {k_: v * [-1, 1] for k_, v in lados.items()}
            orden = ["-" + o for o in orden[::-1]]

        def poner(st):
            x, z = st[:, 0] * lado, st[:, 1]
            ax, sx = np.abs(x), np.where(x < 0, -1, 1)
            # el tronco: un tubo ovalado del ancho de la tela
            w = np.interp(-z, -costado[:, 1], costado[:, 0])
            asp = .72
            qa = np.linspace(0, np.pi / 2, 200)
            arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(np.sin(qa)), asp * np.diff(np.cos(qa))))])
            th = np.interp(np.clip(ax / w, 0, 1.3) * arc[-1], arc, qa)
            Aw = w / arc[-1]
            tope = np.interp(ax, hombro[:, 0], hombro[:, 1])
            lomo = np.sqrt(np.clip(1 - (1 - np.clip((tope - z) / (.15 * m), 0, 1)) ** 2, 0, 1))
            fr_ = pliegues[1] * suave(zc + .16 * m, zc, z) * suave(zr - .1, zc, z) ** .5 * np.sin(2 * np.pi * x / pliegues[0] + 2.2 * np.sin(x * 9 + lado)) + infla
            B = np.stack([(Aw + fr_) * np.sin(th), -lado * (Aw * asp + fr_) * np.cos(th) * lomo + (y0 + y1) / 2, z + infla * suave(.06 * m, 0, tope - z)], 1)
            # la manga: un tubo alrededor del brazo
            ta = (ax - c0[0]) * d[0] + (z - c0[1]) * d[1]
            tb = (ax - c0[0]) * n[0] + (z - c0[1]) * n[1]
            rr = np.maximum(r(np.clip(ta, 0, L)), 1e-3)
            ph = np.clip(tb / rr, -1, 1) * np.pi / 2
            so = np.clip(ta, 0, None) / (manga * arruga_manga * L_brazo) * (manga * L_brazo)
            cen = np.stack([np.interp(so, s, q[:, i]) for i in range(3)], 1)
            tg = unidad(np.stack([np.interp(so + .01, s, q[:, i]) - np.interp(so - .01, s, q[:, i]) for i in range(3)], 1))
            fr = unidad(A(0, -1, 0) - tg * (tg @ A(0, -1, 0))[:, None])
            up = np.cross(fr, tg)
            up *= np.sign(up[:, 2:3])
            R = rr * 2 / np.pi * 1.05 + infla
            M = cen + (R * np.sin(ph))[:, None] * up + (lado * R * np.cos(ph))[:, None] * fr
            f = (suave(-.02 * m, .13 * m, ta) * suave(-2.3 * rb, -1.3 * rb, tb))[:, None]
            r_ = B * (1 - f) + M * f
            r_[:, 0] *= sx
            return r_
        return Pano("adelante" if lado > 0 else "atras", lados, orden, poner)
    cos = [("adelante", l, "atras", l) for l in ("hombro_d", "hombro_i", "manga_d", "manga_i", "costado_d", "costado_i")]
    p = Prenda(nombre, [panos(1), panos(-1)], cos, pincel, **{"borra": ("brazo",) if manga > .8 else ()} | mas)
    p.medidas = dict(cintura=zc, ruedo=zr, escote=zn)
    return p


def zona(p, z, alto, afuera=.03):
    """Peso 1 en la franja de esa altura del molde (para el cinto), que se apaga en `afuera`."""
    t = p.st[:, 1]
    return suave(alto / 2 + afuera, alto / 2, np.abs(t - z)) * (np.abs(p.st[:, 0]) < 1)


# ---------------------------------------------------------------- piernas y pies
def _aros_de_pierna(k, lado, zs, n, hueco, sobre=None):
    s = -1 if lado == "d" else 1
    V = sobre.cerrada()[0] if sobre else None
    t = sobre.cerrada()[1] if sobre else k.T
    t = t[V[t][:, :, 0].mean(1) * s > 0] if sobre else k.T[np.isin(k.region, ("muslo", "pierna", "pie", "cadera")) & (k.V[k.T][:, :, 0].mean(1) * s > .004)]
    J, r = k.J, []
    for z in zs:
        a, b = (("ingle", "rodilla") if z > J["rodilla_d"][2] else ("rodilla", "tobillo"))
        a, b = J[f"{a}_{lado}"], J[f"{b}_{lado}"]
        c = a + (b - a) * np.clip((z - a[2]) / (b[2] - a[2]), -.3, 1.2)
        c = A(c[0], c[1], z)
        r.append(k.anillo(c, (0, 0, 1), (0, -1, 0), n, t, hueco(z) if callable(hueco) else hueco, V, .17))
    return np.array(r)


def calzas(k, pincel, abajo=.075, arriba=.86, hueco=.009, arruga=1.09, ancho=1.10, dobla=8e-6, paso=.0115, peso=.3, encima_de=(), nombre="calzas", **mas):
    """Medias de lana de una pieza, o calzones: un caño por pierna, con tela de más que se arruga en la rodilla y el tobillo.
    ancho y arruga: cuánta tela sobra a la redonda y a lo largo. Con hueco .03, ancho 1.3 y arriba .95 salen pantalones; abajo corta donde se quiera."""
    import fundas as F
    ps = []
    for lado in "di":
        P = _aros_de_pierna(k, lado, np.linspace(abajo, arriba, int((arriba - abajo) / paso) + 1), max(18, int(.36 / paso)), hueco)
        p = F.grilla("pierna_" + lado, P, pincel)
        p.st = p.st * [ancho, arruga]
        nf = P.shape[1] + 1
        fija = np.zeros(len(p.st))
        fija[-2 * nf:] = 1
        fija[:nf] = 1
        p.caer(k, encima_de, segundos=1.1, fija=fija, peso=peso, dobla=dobla, separa=.004, grosor=.006, roce=.6)
        ps.append(p)
    return F.unir(nombre, ps, **{"suaviza": 1, "borra": ("muslo", "pierna") if abajo < .12 else ("muslo",)} | mas)


def vendas(k, color_pincel, abajo=.085, arriba=.47, ancho=.052, grueso=.0055, hueco=.004, sobre=None, nombre="vendas", **mas):
    """Tiras de lana enrolladas del tobillo a la rodilla, encima de las calzas (sobre). El pincel recibe la prenda con .venda: qué vuelta y a cuánto de su borde está cada punto."""
    import fundas as F
    ps = []
    for lado, gira in (("d", 1), ("i", -1)):
        zs = np.linspace(abajo, arriba, int((arriba - abajo) / .0062))
        P = _aros_de_pierna(k, lado, zs, 40, hueco, sobre)
        P[1:-1] = (P[:-2] + P[1:-1] + P[2:]) / 3
        p = F.grilla("venda_" + lado, P, color_pincel)
        p.venda = (ancho, gira)
        f = fase_de_venda(p, p.st[:, 0], p.st[:, 1])
        c = np.repeat(P.mean(1), P.shape[1] + 1, 0)
        n = unidad((p.P - c) * [1, 1, 0])
        p.P = p.P + n * (grueso * (1 - .85 * (f % 1)) * (1 + .5 * np.sin(np.floor(f) * 2.4)) + .0025 * np.sin(f * 1.3 + p.P[:, 1] * 30))[:, None]
        p.pegar()
        ps.append(p)
    r = F.unir(nombre, ps, **{"suaviza": 1} | mas)
    r.fases = [(p.vuelta, p.venda) for p in ps]
    return r


def fase_de_venda(p, s, t, i=0):
    (tt, vuelta), (ancho, gira) = p.fases[i] if hasattr(p, "fases") else (p.vuelta, p.venda)
    return t / ancho + gira * s / np.interp(t, tt, vuelta) + 7


def calzado(k, pincel, cana=.13, cuero=.0075, punta=.016, nombre="zapatos", **mas):
    """Zapato o bota de una pieza. cana: hasta qué altura sube por la pierna (.13, zapato abotinado; .40, bota)."""
    import fundas as F
    ps = []
    for lado in "di":
        s = -1 if lado == "d" else 1
        J = k.J
        tri = k.T[np.isin(k.region, ("pierna", "pie")) & (k.V[k.T][:, :, 0].mean(1) * s > 0)]
        V = k.V[np.unique(tri)]
        pie = V[V[:, 2] < .06]
        yp, yt = pie[:, 1].min(), pie[:, 1].max()
        x0 = J[f"tobillo_{lado}"][0]
        quiebre = A(x0, J[f"tobillo_{lado}"][1] - .052, .098)               # donde se dobla el empeine: de ahí salen los cortes en abanico
        filas = []
        rumbo = unidad((J[f"punta_fin_{lado}"] - J[f"tobillo_{lado}"]) * [1, 1, 0])
        for y in np.linspace(yp + .006, quiebre[1], 13)[:-1]:
            filas.append((A(x0 + rumbo[0] * (y - quiebre[1]) / rumbo[1], y, .03), A(0, 1, 0)))
        for f in np.linspace(90, 0, 11):
            f = np.radians(f)
            filas.append((quiebre + A(0, np.cos(f) * .05, -np.sin(f) * .05), A(0, np.sin(f), np.cos(f))))
        for z in np.linspace(.112, cana, max(2, int((cana - .1) / .014))):
            filas.append((A(x0, J[f"tobillo_{lado}"][1], z), A(0, 0, 1)))
        P = []
        for c, e in filas:
            # del lado de atrás del quiebre solamente: el plano sigue y volvería a cortar la pierna más arriba
            r = k.anillo(c, e, A(0, -e[2], e[1]), 26, tri, cuero, cerca=.16)
            P.append(r)
        P = np.array(P)
        c0 = P[0].mean(0)
        puntas = [c0 + (P[0] - c0) * f + A(rumbo[0], rumbo[1], 0) * a for f, a in ((.03, punta), (.45, punta * .93), (.78, punta * .6))]
        P = np.concatenate([puntas, P])
        P[..., 2] = np.maximum(P[..., 2], .002)
        for _ in range(2):                                                    # a lo largo, sin escalones
            P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
        campo = k.campo()
        for _ in range(4):                                                    # que el talón no asome
            q, g = campo.en(P.reshape(-1, 3))
            P += (g * np.clip(cuero * .8 - q, 0, .006)[:, None]).reshape(P.shape)
        P[..., 2] = np.maximum(P[..., 2], .002)
        ps.append(F.grilla("zapato_" + lado, P, pincel, libre=(False, True)))
    return F.unir(nombre, ps, **{"suaviza": 0, "grueso": .003, "borra": ("pie",)} | mas)


# ---------------------------------------------------------------- capuchas y esclavinas
def capucha(k, pincel, esclavina=.24, punta=.05, abierta=.085, ondas=.012, cierra=.0, cabeza=.0, hondo=.285, vuelo=.70, frente=-.108, nombre="capucha", peso=.35, dobla=1.2e-5, paso=.0125, puesta=True, encima_de=(), **mas):
    """Capucha con esclavina, como la de los campesinos; con otra tela, el almófar de malla. esclavina: cuánto baja por los hombros (0, sin ella).
    punta: el pico de atrás. abierta: hasta dónde está cosida adelante, desde el cuello. cierra: cuánto se adelanta a la cara. vuelo: media vuelta de la esclavina abajo. puesta=False: caída sobre la espalda."""
    from molde import distancia
    cu, oj = k.J["cuello"], k.J["ojos"]
    z0 = cu[2] - .012
    alto = k.J["coronilla"][2] - z0 + .055 + cabeza
    nuca = .225
    yf = frente - cierra
    perfil = {"cuello": A((0, 0), (nuca, 0)), "atras": A((nuca, 0), (hondo - .005, alto * .28), (hondo + .004, alto * .55), (hondo + punta, alto * .92 + punta * .15)),
              "arriba": A((hondo + punta, alto * .92 + punta * .15), (hondo * .62, alto + .002), (hondo * .3, alto + .006), (.012, alto - .004)),
              "boca": A((.012, alto - .004), (-.004, alto * .72), (.0, alto * .45), (.004, abierta)), "garganta": A((.004, abierta), (0, 0))}
    orden = ["cuello", "atras", "arriba", "boca", "garganta"]
    cos = [("izquierda", l, "derecha", l) for l in ("atras", "arriba", "garganta")]
    segs = np.concatenate([np.stack([perfil[l][:-1], perfil[l][1:]], 1) for l in ("atras", "arriba", "garganta")])

    def lado_(g):
        def poner(st):
            q = st * [g, 1]
            d, _ = distancia(q, segs)
            f = np.sqrt(np.clip(1 - (1 - np.clip(d / .085, 0, 1)) ** 2, 0, 1))
            x = .098 * f
            r = np.stack([g * x, yf + q[:, 0], z0 + q[:, 1]], 1)
            if not puesta:                                          # volcada para atrás, desde la nuca
                eje, a = A(0, cu[1] + .055, z0 + .035), np.radians(118) * suave(.015, .13, q[:, 1] + .25 * np.clip(q[:, 0] - .1, -.1, .1))
                y, z = r[:, 1] - eje[1], r[:, 2] - eje[2]
                r[:, 1], r[:, 2] = eje[1] + y * np.cos(a) + z * np.sin(a), eje[2] - y * np.sin(a) + z * np.cos(a)
                r[:, 0] *= 1 + .25 * suave(.1, .3, q[:, 1])
            return r
        lados = {n: v * [g, 1] for n, v in perfil.items()}
        return Pano("izquierda" if g > 0 else "derecha", lados, orden if g > 0 else ["-" + o for o in orden[::-1]], poner)
    panos = [lado_(1), lado_(-1)]
    if esclavina:
        al = (vuelo - nuca) / esclavina
        r0 = nuca / al
        th = np.linspace(0, al, 26)
        arco = lambda r: np.stack([r * np.sin(th - al / 2), -r * np.cos(th - al / 2)], 1)
        base_ = {"dentro": arco(r0), "fuera": arco(r0 + esclavina), "delante": np.stack([arco(r0)[0], arco(r0 + esclavina)[0]]), "espalda": np.stack([arco(r0)[-1], arco(r0 + esclavina)[-1]])}
        orden2 = ["fuera", "-espalda", "-dentro", "delante"]

        def media(g):
            def poner(st):
                q = st * [g, 1]
                r, a = np.linalg.norm(q, axis=1), np.arctan2(q[:, 0], -q[:, 1]) + al / 2
                fi, b = a / al * np.pi, r - r0
                return np.stack([g * np.sin(fi) * (.085 + b * 1.05), (yf + nuca / 2) * (1 - suave(0, .08, b)) + cu[1] * suave(0, .08, b) - np.cos(fi) * (.090 + b * .62), z0 - b * .42 + ondas * suave(.05, .2, b) * np.sin(a * 11 + g)], 1)
            lados = {n: v * [g, 1] for n, v in base_.items()}
            return Pano("esclavina_i" if g > 0 else "esclavina_d", lados, orden2 if g > 0 else [o[1:] if o[0] == "-" else "-" + o for o in orden2[::-1]], poner)
        panos += [media(1), media(-1)]
        cos += [("esclavina_i", l, "esclavina_d", l) for l in ("delante", "espalda")]
        cos += [("izquierda", "cuello", "esclavina_i", "dentro"), ("derecha", "cuello", "esclavina_d", "dentro")]
    p = Prenda(nombre, panos, cos, pincel, **{"pesa": "capucha", "suaviza": 3} | mas).cortar(paso)
    return p.caer(k, encima_de, segundos=1.8 if puesta else 2.6, peso=peso, dobla=dobla)


def parche(sobre, x, y, an, al, pincel, giro=8, pano="adelante", clase=0, nombre="parche", n=8, **mas):
    """Un remiendo de tela aparte, apoyado en la prenda ya caída y centrado en (x, y) de su molde. Con clase=1, 2 o 3 lo lleva sólo una parte de la gente: pintado con
    T.remiendo lo tienen todos en el mismo lugar."""
    import fundas as F
    import nativo as N
    from entrega import normales
    a = np.radians(giro)
    u, v = np.meshgrid(np.linspace(-.5, .5, n) * an, np.linspace(-.5, .5, n) * al)
    q = np.stack([x + u * np.cos(a) - v * np.sin(a), y + u * np.sin(a) + v * np.cos(a)], -1).reshape(-1, 2)
    i = [p.nombre for p in sobre.panos].index(pano)
    T = sobre.tri[sobre.isla[sobre.tri[:, 0]] == i]
    k, w = N.Arbol(np.pad(sobre.st, ((0, 0), (0, 1))), T).cercanos(np.pad(q, ((0, 0), (0, 1))))
    nor = normales(sobre.P, sobre.une[sobre.tri], len(sobre.P))[sobre.une]
    P = np.einsum("ij,ijk->ik", w, sobre.P[T[k]]) + unidad(np.einsum("ij,ijk->ik", w, nor[T[k]])) * .0035
    P = P.reshape(n, n, 3)
    if np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), nor[T[k[0]]].mean(0)) < 0:
        P = P[:, ::-1]
    return F.grilla(nombre, P, pincel, cerrada=False, **{"dobladillo": .006, "grueso": .0032, "clase": clase, "importa": .6} | mas)


# ---------------------------------------------------------------- cascos
def yelmo_conico(k, pincel, pincel_banda, alto=.175, hueco=.020, baja=.046, nasal=.030, nervios=4, nombre="yelmo", **mas):
    """El casco de los normandos: cónico, con vincha, nervios y nasal. baja: cuánto por encima de los ojos queda el borde. nasal y nervios: 0, sin ellos."""
    import fundas as F
    o = k.J["ojos"]
    ca = k.tri("cabeza")
    c = A(0, o[1] + .085, o[2] + baja)
    aro = k.anillo(c, A(0, -.10, 1), (0, -1, 0), 40, ca, hueco)
    c = aro.mean(0)
    h = np.linspace(0, 1, 13)
    f = np.concatenate([[1.0], (1 - h[1:] ** 1.75) ** .72])
    f[-1] = 0
    P = np.array([c + (aro - c) * [x, x, 1] + [0, .012 * y, y * alto] for x, y in zip(f, h)])
    P[..., 2] = np.where(h[:, None] > 0, P[..., 2] * (1 - h[:, None]) + (c[2] + h[:, None] * alto) * h[:, None], P[..., 2])
    n = unidad((aro - c) * [1, 1, 0])
    ps = [F.grilla("copa", P, pincel, libre=(True, False)), F.cinta("vincha", aro + n * .0005 + [0, 0, .013], n, .034, .0042, pincel_banda, True)]
    for i in range(nervios):
        a = int(round(i * 40 / nervios)) % 40
        m = P[1:, a] + n[a] * np.linspace(.001, .002, 12)[:, None]
        ps.append(F.cinta(f"nervio{i}", m, unidad(n[a] + A(0, 0, .7)), np.linspace(.030, .014, 12), .0036, pincel_banda))
    if nasal:
        nz = k.V[np.unique(ca)]
        nz = nz[np.abs(nz[:, 0]) < .02]
        punta = nz[nz[:, 1].argmin()]
        fr = aro[20]
        z = np.linspace(fr[2] + .014, punta[2] - .006, 7)
        y = np.interp(z, [punta[2], fr[2]], [punta[1] - .010, fr[1] - .003])
        ps.append(F.cinta("nasal", np.stack([0 * z, y, z], 1), (0, -1, .1), np.array([1.25, 1.1, .95, .92, 1.0, 1.15, 1.2]) * nasal, .0045, pincel_banda, bombeo=.35))
    ps.append(F.secciones("remate", [P[-1, 0] + [0, 0, z] for z in (-.012, -.004, .004, .011, .014)], [A(1, 0, 0)] * 5, [A(0, 1, 0)] * 5, [(r, r) for r in (.012, .011, .009, .007, .001)], 10, pincel=pincel_banda))
    return F.unir(nombre, ps, **{"pesa": "cabeza", "grueso": .003, "dobladillo": .008, "importa": 1.8} | mas)


# ---------------------------------------------------------------- lo que lleva: se modela en su lugar (esqueleto.ORIGEN), con el puño en el origen
def _origen(que):
    import esqueleto as E
    from medidas import METRO
    return E.ORIGEN[que] * METRO


def escudo(contorno, pincel, pincel_atras, pincel_canto, agarre=.0, curva=(.80, .13), fondo=.052, canto=.030, espesor=.016, nombre="escudo", **mas):
    """Un escudo de cualquier contorno: puntos (x, z) en metros, en sentido contrario al reloj visto de frente. agarre: qué altura del contorno va en el puño.
    curva: radio con que se dobla a los costados, y cuánto a lo largo (0, plano)."""
    import fundas as F
    o = _origen("escudo")
    q = np.asarray(contorno, float)
    comba = lambda x, z: (x * x / (2 * curva[0]) if curva[0] else 0 * x) + curva[1] * (z - agarre) ** 2
    ps = []
    for g in (1, -1):
        def poner(st, g=g):
            x, z = st[:, 0] * g, st[:, 1]
            return np.stack([o[0] + x, o[1] - fondo + comba(x, z) + (0 if g > 0 else espesor), o[2] + z - agarre], 1)
        l = np.concatenate([q, q[:1]]) * [g, 1]
        p = Prenda("frente" if g > 0 else "dorso", [Pano("frente" if g > 0 else "dorso", {"aro": l}, ["aro" if g > 0 else "-aro"], poner, pincel if g > 0 else pincel_atras, 1.25 if g > 0 else .7)], (), None, dobladillo=0)
        ps.append(p.cortar(.030))
    r = repartir(np.concatenate([q, q[:1]]), max(24, int(largo(np.concatenate([q, q[:1]])) / .035)))[:-1]
    P = np.stack([o[0] + r[:, 0], o[1] - fondo + comba(r[:, 0], r[:, 1]) + espesor / 2, o[2] + r[:, 1] - agarre], 1)
    n2 = unidad(np.stack([np.roll(r, -1, 0)[:, 1] - np.roll(r, 1, 0)[:, 1], -(np.roll(r, -1, 0)[:, 0] - np.roll(r, 1, 0)[:, 0])], 1))
    af = np.stack([n2[:, 0], 0 * n2[:, 0], n2[:, 1]], 1)
    # el ribete abraza el canto: una banda al frente, otra al filo y otra atrás
    a, b = espesor / 2 + .003, canto
    filas = [P - af * b + [0, -a + .0005, 0], P - af * b * .9 + [0, -a - .002, 0], P + af * .001 + [0, -a - .001, 0], P + af * .0045, P + af * .001 + [0, a, 0], P - af * b * .7 + [0, a, 0]]
    ps.append(F.cinta("canto", P, af, 1, .001, pincel_canto, True))
    g = F.grilla("canto", np.array(filas), pincel_canto, True, (False, False), dobladillo=0)
    t = g.P[g.tri]
    if (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * (t.mean(1) - np.repeat(P, 1, 0)[np.linalg.norm(t.mean(1)[:, None] - P[None], axis=2).argmin(1)] + [0, 0, 0])).sum() < 0:
        g.tri, g.st = g.tri[:, ::-1], g.st * [-1, 1]
    ps[-1] = g
    return F.unir(nombre, ps, **{"pesa": "escudo", "dobladillo": 0, "importa": .7} | mas)


def cometa(alto=1.05, ancho=.56):
    """El contorno del escudo normando: arco arriba y punta abajo, con la punta en z = 0."""
    r = ancho / 2
    a = np.linspace(0, np.pi, 25)
    arco = np.stack([r * np.cos(a), alto - r + r * np.sin(a)], 1)
    y = np.linspace(0, 1, 18)[1:-1]
    izq = np.stack([-r * (1 - y ** 1.7), (alto - r) * (1 - y)], 1)
    return np.concatenate([arco, izq, [[0, 0]], izq[::-1] * [-1, 1]])


def espada(pincel_hoja, pincel_guarda, pincel_mango, largo_=.80, ancho=.052, nombre="espada", o=None, eje=None, plano=None, hoja=True, **mas):
    """Espada recta de un filo a cada lado, pomo de nuez. Con hoja=False es sólo el puño, para el que está en la vaina."""
    import fundas as F
    o = _origen("espada") if o is None else o
    e = A(0, 0, 1) if eje is None else unidad(eje)
    x = A(1, 0, 0) if plano is None else unidad(plano - e * np.dot(plano, e))
    y = np.cross(e, x)
    pt = lambda *z: [o + e * q for q in z]
    ps = []
    if hoja:
        z = np.array([.050, .10, .30, .55, .75, .90, .97, 1.0]) * largo_ + .012
        w = np.array([1, 1, .95, .86, .76, .60, .32, .02]) * ancho / 2
        ps.append(F.secciones("hoja", pt(*z), [x] * 8, [y] * 8, [(a, a * .17 + .0008) for a in w], 12, 1.25, pincel_hoja))
    g = np.array([-.098, -.094, -.05, 0, .05, .094, .098])
    ps.append(F.secciones("guarda", [o + x * q + e * (.050 + abs(q) * .10) for q in g], [e] * 7, [y] * 7, [(a, b) for a, b in ((.004, .004), (.0105, .0085), (.0095, .0095), (.0095, .0105), (.0095, .0095), (.0105, .0085), (.004, .004))], 10, 2.6, pincel_guarda))
    ps.append(F.secciones("mango", pt(-.055, -.03, 0, .03, .045), [x] * 5, [y] * 5, [(.0125, .011), (.0145, .012), (.0155, .0125), (.0145, .012), (.0135, .0115)], 10, 2.2, pincel_mango))
    ps.append(F.secciones("pomo", pt(-.101, -.098, -.082, -.066, -.056, -.054), [x] * 6, [y] * 6, [(.006, .004), (.022, .011), (.031, .015), (.030, .015), (.024, .012), (.010, .008)], 14, 2.2, pincel_guarda))
    return F.unir(nombre, ps, **{"pesa": "espada", "dobladillo": 0, "importa": 1.5} | mas)


def vaina(pincel, pincel_metal, largo_=.80, ancho=.056, nombre="vaina", **mas):
    """La vaina, colgada del cinto a la izquierda, y aparte el puño que asoma cuando la espada está guardada."""
    import esqueleto as E
    import fundas as F
    from medidas import METRO
    o, e = E.VAINA * METRO, E.VAINA_DIR
    x = unidad(A(0, 1, 0) - e * e[1])
    y = np.cross(e, x)
    z = np.array([-.006, .004, .05, .3, .6, .9, .97, 1.0]) * largo_
    w = np.array([.95, 1, 1, .96, .88, .78, .55, .10]) * ancho / 2
    v = F.secciones("cuerpo", [o + e * q for q in z], [x] * 8, [y] * 8, [(a, a * .34 + .002) for a in w], 14, 2.4, pincel)
    contera = F.secciones("contera", [o + e * q * largo_ for q in (.87, .875, .95, 1.0, 1.012)], [x] * 5, [y] * 5, [(a * ancho / 2 + .0015, a * ancho / 2 * .34 + .0045) for a in (.80, .82, .66, .22, .02)], 12, 2.4, pincel_metal)
    boca = F.secciones("boca", [o + e * q for q in (-.010, -.008, .030, .032)], [x] * 4, [y] * 4, [(ancho / 2 + .0015, .0135), (ancho / 2 + .003, .015), (ancho / 2 + .003, .015), (ancho / 2, .012)], 14, 2.4, pincel_metal)
    return F.unir(nombre, [v, contera, boca], **{"pesa": "vaina", "dobladillo": 0} | mas)


# ---------------------------------------------------------------- lo que cuelga del cinto
def hebilla(aro, d, pincel, grados=180, ancho=.046, alto=.050, grueso=.0042, nombre="hebilla", **mas):
    """El marco de la hebilla, su púa y la chapa que la agarra, montados sobre el cinto (aro y d son los que devuelve fundas.cincha)."""
    import fundas as F
    p, af, l = F.en_el_aro(aro, d, grados, .0085)
    v = A(0, 0, 1)
    th = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    r = (np.abs(np.cos(th)) ** 4 + np.abs(np.sin(th)) ** 4) ** -.25
    marco = p + (np.cos(th) * r * ancho / 2)[:, None] * l + (np.sin(th) * r * alto / 2)[:, None] * v
    ps = [F.tubo("marco", marco, grueso, 8, pincel, True, af), F.tubo("pua", np.array([p + l * x * ancho + af * y for x, y in ((-.55, .001), (-.2, .005), (.2, .006), (.56, .003))]), .0028, 6, pincel, False, af),
          F.cinta("chapa", np.array([p - l * (ancho * .5 + x) + af * -.002 for x in (.0, .02, .042)]), af, alto * .72, .004, pincel)]
    return F.unir(nombre, ps, **{"entera": True} | mas)


def punta_de_cinto(campo, aro, d, pincel, grados=172, largo_=.24, ancho=.034, nombre="punta", **mas):
    """El sobrante del cinto, que pasa por la hebilla y cuelga siguiendo la ropa. campo: contra lo que chocó la prenda de abajo, con ella incluida."""
    import fundas as F
    p, af, l = F.en_el_aro(aro, d, grados, .010)
    z = np.linspace(.014, -largo_, 14)
    c = np.array([p + l * (.006 * np.sin(3 * i / 13)) + [0, 0, q] for i, q in enumerate(z)])
    for _ in range(60):
        q, g = campo.en(c)
        c -= (np.clip(q - .007, -.02, .006) * .5)[:, None] * g * [1, 1, 0]
        c[1:-1] = c[1:-1] * .5 + (c[:-2] + c[2:]) * .25 * [1, 1, 0] + c[1:-1] * [0, 0, .5]
    w = np.full(14, ancho)
    w[-2:] = ancho * .9, ancho * .45
    _, g = campo.en(c)
    g = unidad(g * [1, 1, 0] + af * .5)
    return F.cinta(nombre, c, g, w, .0038, pincel, **{"suaviza": 2} | mas)


def bolsa(campo, aro, d, pincel, grados=62, ancho=.105, alto=.125, fondo=.040, nombre="bolsa", **mas):
    """Escarcela de cuero con tapa, colgada del cinto."""
    import fundas as F
    p, af, l = F.en_el_aro(aro, d, grados, .002, -.016)
    h = np.array([0, .008, .03, .07, .105, .122, .125]) / .125 * alto
    a = np.array([.60, .72, .86, 1.0, .98, .72, .05]) * ancho / 2
    b = np.array([.25, .55, .75, 1.0, .92, .55, .05]) * fondo / 2
    baja = [p + af * (fondo * .45) - [0, 0, q] for q in h]
    ps = [F.secciones("cuerpo", baja, [l] * 7, [af] * 7, list(zip(a, b)), 14, 3.0, pincel)]
    tapa = np.array([p + af * x - [0, 0, z] for x, z in ((.004, -.006), (fondo * .30, -.004), (fondo * .92, .012), (fondo * 1.02, .04), (fondo * 1.0, .066))])
    ps.append(F.cinta("tapa", tapa, unidad(np.array([(0, 0, 1), (af + [0, 0, 1]), af + [0, 0, .4], af, af], float)), np.array([.8, .92, 1.04, .9, .5]) * ancho, .0035, pincel))
    return F.unir(nombre, ps, **{"entera": True} | mas)


def cuchillo(campo, aro, d, pincel, pincel_mango, grados=108, largo_=.17, nombre="cuchillo", **mas):
    """Cuchillo chico en su funda, metido en el cinto."""
    import fundas as F
    p, af, l = F.en_el_aro(aro, d, grados, .012, .055)
    e = unidad(A(0, 0, -1) + l * .18)
    z = np.array([0, .004, .07, .13, .165, .172]) + .075
    ps = [F.secciones("funda", [p + e * q for q in z], [l] * 6, [af] * 6, [(x, .0075) for x in (.013, .0145, .0145, .012, .006, .001)], 10, 2.4, pincel),
          F.secciones("mango", [p + e * q for q in (-.015, -.012, .02, .06, .078)], [l] * 5, [af] * 5, [(.004, .003), (.0115, .009), (.0095, .008), (.0105, .0085), (.0115, .009)], 8, 2.4, pincel_mango)]
    return F.unir(nombre, ps, **{"entera": True} | mas)


# ================================================================ lo que piden las otras etnias de la muestra
def falda(k, pincel, arriba=1.02, ruedo=.62, vuelo=1.35, holgura=1.04, abre=None, encima_de=(), nombre="falda", paso=.0125, peso=.35, dobla=1e-5, pliegues=(.06, .010), curva=.0, corte=None, infla=0.0, **mas):
    """Falda, faldellín o pollera: un paño que da la vuelta a la cadera y cae. ruedo: altura del borde. vuelo: ancho del ruedo contra el de la cintura.
    abre: None, cerrada con costura atrás; o a qué ángulo queda abierta (0 atrás, 90 a la derecha, 180 adelante), cruzada sobre sí misma. curva: cuánto más larga atrás que adelante.
    corte: función de 0 a 1 (del comienzo al final del paño, por la derecha) a cuántos metros más corto va el ruedo ahí: el paño al sesgo de los mayas.
    infla: cuánto más afuera arranca. Sobre la cadera sola hace falta (.05): lo que arranca adentro del cuerpo queda enganchado y se ve un tajo."""
    c, y = A(0, 0, arriba), k.ancho_y_fondo(arriba)
    r = k.anillo(c, (0, 0, 1), (0, -1, 0), 120, k.tri("torso", "cadera", "muslo"), .012)
    per = np.linalg.norm(np.roll(r, -1, 0) - r, axis=1).sum()
    W, al = per * holgura, arriba - ruedo
    da = (vuelo - 1) * W / al                                              # ángulo del sector: la falda se corta en redondo
    R0 = W / max(da, 1e-3)
    th = np.linspace(-da / 2, da / 2, 60)
    baja = lambda a: curva * .5 * (1 - np.cos((a / da + .5) * 2 * np.pi)) * -1 + 0 * a
    arco = lambda q, f=0: np.stack([(q + f * baja(th)) * np.sin(th), -(q + f * baja(th)) * np.cos(th) + R0], 1)
    ar, ab = arco(R0), arco(R0 + al, 1)
    if corte:
        r_ = R0 + al - np.array([corte(u) for u in th / da + .5])
        ab = np.stack([r_ * np.sin(th), -r_ * np.cos(th) + R0], 1)
    lados = {"ruedo": ab, "fin": np.stack([ab[-1], ar[-1]]), "cintura": ar[::-1], "comienzo": np.stack([ar[0], ab[0]])}
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([r, r[:1]]), axis=0), axis=1))])
    m = r.mean(0)

    def poner(st):
        q = np.stack([st[:, 0], R0 - st[:, 1]], 1)
        rad, a = np.linalg.norm(q, axis=1), np.arctan2(q[:, 0], q[:, 1])
        u = a / da + .5                                                    # 0 a 1, desde el comienzo y por la derecha
        ini = 0 if abre is None else abre / 360
        v = ((u * (holgura if abre is not None else 1) + ini) % 1) * s_[-1]
        p = np.stack([np.interp(v, s_, np.r_[r[:, i], r[0, i]]) for i in range(2)], 1)
        f = 1 + (rad - R0) / al * (vuelo - 1) * .9 + (.03 * u if abre is not None else 0)
        on = pliegues[1] * suave(0, .1, rad - R0) * np.sin(2 * np.pi * (u * W + .02 * np.sin(u * 23)) / pliegues[0]) + infla * suave(0, .12, rad - R0)
        n = unidad(p - m[:2])
        return np.stack([*(m[:2] + (p - m[:2]) * f[:, None] + n * on[:, None]).T, arriba - (rad - R0)], 1)
    q = Prenda(nombre, [Pano("falda", lados, ["ruedo", "fin", "cintura", "comienzo"], poner)], [("falda", "comienzo", "falda", "fin")] if abre is None else [], pincel, **{"pesa": "falda"} | mas)
    if abre is None:
        q.panos[0].lados["fin"] = lados["fin"][::-1]
        q.panos[0].orden = ["ruedo", "-fin", "cintura", "comienzo"]
        q.panos[0].lados["comienzo"] = lados["comienzo"]
    q.cortar(paso)
    rad = np.linalg.norm(np.stack([q.st[:, 0], R0 - q.st[:, 1]], 1), axis=1) - R0
    return q.caer(k, encima_de, aprieta=[((rad < .035) * 1.0, None, .010, 0, .35, 1 / holgura)], fija=(rad < .006) * 1.0, segundos=1.9, peso=peso, dobla=dobla)


def colgante(k, pincel, grados=180, ancho=.20, arriba=1.02, largo_=.42, abajo=None, encima_de=(), nombre="colgante", puntas=0.0, paso=.0125, peso=.4, dobla=2e-5, frunce=.0, **mas):
    """Un paño que cuelga del cinto: la punta del taparrabo, el delantal de cuero, las colas de piel. grados: dónde (180 adelante, 0 atrás). abajo: ancho del ruedo. puntas: pico del ruedo."""
    import fundas as F
    campo = k.campo()
    if encima_de:
        campo = campo.copia()
        for q in encima_de:
            campo.tela(*q.cerrada())
    aro, d = F.rodear(campo, arriba, 240, separa=.006)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([aro, aro[:1]]), axis=0), axis=1))])
    x0 = np.interp(grados / 360 * 240, np.arange(241), s)
    ab = ancho if abajo is None else abajo
    n = 9
    x = np.linspace(-1, 1, n)
    lados = {"abajo": np.stack([x * ab / 2, -largo_ - puntas * (1 - np.abs(x)) + .004 * np.sin(np.arange(n) * 2.1)], 1), "der": A((ab / 2, -largo_), (ancho / 2, 0)), "arriba": A((ancho / 2, 0), (-ancho / 2, 0)), "izq": A((-ancho / 2, 0), (-ab / 2, -largo_))}
    lados["der"][0], lados["izq"][1] = lados["abajo"][-1], lados["abajo"][0]

    def poner(st):
        v = (x0 + st[:, 0]) % s[-1]
        ii = lambda q: np.stack([np.interp(v, s, np.r_[q[:, i], q[0, i]]) for i in range(3)], 1)
        return ii(aro) + unidad(ii(d)) * (.004 + .05 * suave(0, -.3, st[:, 1]) + frunce * np.sin(st[:, 0] * 90))[:, None] + np.stack([0 * v, 0 * v, st[:, 1]], 1)
    p = Prenda(nombre, [Pano("colgante", lados, ["abajo", "der", "arriba", "izq"], poner)], (), pincel, **{"pesa": "falda"} | mas).cortar(paso)
    return p.caer(k, encima_de, fija=(p.st[:, 1] > -.004) * 1.0, segundos=1.6, peso=peso, dobla=dobla)


def manto(k, pincel, largo_=.95, ancho=1.25, prende="derecha", encima_de=(), nombre="manto", peso=.45, dobla=1.4e-5, paso=.0145, separa=.006, **mas):
    """Capa o manta rectangular. prende: "derecha" (broche en el hombro derecho, abierta de ese lado), "izquierda" o "adelante" (las dos puntas al pecho, cae por la espalda)."""
    J, sh = k.J, k.J["hombro_i"][2] + .075
    lados = {"abajo": A((-ancho / 2, -largo_), (ancho / 2, -largo_)), "der": A((ancho / 2, -largo_), (ancho / 2, 0)), "arriba": A((ancho / 2, 0), (-ancho / 2, 0)), "izq": A((-ancho / 2, 0), (-ancho / 2, -largo_))}
    # el borde de arriba da la vuelta al cuello, por atrás; visto de atrás, s crece hacia la izquierda de la persona... que es -x
    giro = {"derecha": 90, "izquierda": -90, "adelante": 180}[prende]

    def poner(st):
        a = st[:, 0] / (ancho / 2) * np.pi * .985                            # -pi..pi; 0, la espalda
        a = a + np.radians(giro - 180)
        baja = -st[:, 1]
        r = .115 + .16 * suave(0, .24, baja) + .05 * suave(.2, .9, baja) + .018 * np.sin(a * 9) * suave(.1, .5, baja)
        z = sh + .035 - .10 * suave(0, .22, baja) - np.clip(baja - .20, 0, None)
        return np.stack([-np.sin(a) * r * 1.12, np.cos(a) * r * .92 - .005, z], 1)
    p = Prenda(nombre, [Pano("manto", lados, ["abajo", "der", "arriba", "izq"], poner)], (), pincel, **{"pesa": "capa" if prende == "adelante" else "ropa", "suaviza": 8} | mas).cortar(paso)
    broche = (np.abs(p.st[:, 0]) > ancho / 2 - .02) & (p.st[:, 1] > -.03)
    return p.caer(k, encima_de, fija=broche * 1.0, segundos=2.6, peso=peso, dobla=dobla, separa=separa)


def esclavina(k, pincel, alto=.20, cuello=.30, vuelo=.72, pecho=0.0, encima_de=(), nombre="esclavina", sube=0.0, **mas):
    """Sólo el redondel de los hombros: cuello de plumas o de piel, capita. alto: cuánto baja. vuelo: media vuelta abajo. Es la capucha sin capucha. sube: desde cuánto más arriba cae; si no, con un manto debajo puede engancharse en la nuca."""
    cu = k.J["cuello"]
    nuca, z0 = cuello, cu[2] - .012 + sube
    al = (vuelo - nuca) / alto
    r0 = nuca / al
    th = np.linspace(0, al, 26)
    arco = lambda r: np.stack([r * np.sin(th - al / 2), -r * np.cos(th - al / 2)], 1)
    b = {"dentro": arco(r0), "fuera": arco(r0 + alto), "delante": np.stack([arco(r0)[0], arco(r0 + alto)[0]]), "espalda": np.stack([arco(r0)[-1], arco(r0 + alto)[-1]])}
    orden = ["fuera", "-espalda", "-dentro", "delante"]

    def media(g):
        def poner(st):
            q = st * [g, 1]
            r, a = np.linalg.norm(q, axis=1), np.arctan2(q[:, 0], -q[:, 1]) + al / 2
            fi, h = a / al * np.pi, r - r0
            return np.stack([g * np.sin(fi) * (nuca / np.pi + .01 + h * 1.02), cu[1] + .01 - np.cos(fi) * (nuca / np.pi + .01 + h * .62), z0 - h * .42], 1)
        return Pano("esclavina_i" if g > 0 else "esclavina_d", {n: v * [g, 1] for n, v in b.items()}, orden if g > 0 else [o[1:] if o[0] == "-" else "-" + o for o in orden[::-1]], poner)
    p = Prenda(nombre, [media(1), media(-1)], [("esclavina_i", l, "esclavina_d", l) for l in ("delante", "espalda")], pincel, **{"pesa": "capucha", "suaviza": 3} | mas).cortar(.0125)
    return p.caer(k, encima_de, segundos=1.5, peso=.35, dobla=2e-5)


def casco(k, pincel, perfil, hueco=.018, baja=.050, inclina=.10, libre=True, nombre="casco", **mas):
    """Casco, gorro duro o vincha alta por su perfil: lista de (cuánto del contorno de la cabeza, altura en metros). ((1, 0), (1.02, .08), (.85, .15), (0, .19)) es un casquete."""
    import fundas as F
    o = k.J["ojos"]
    c = A(0, o[1] + .085, o[2] + baja)
    aro = k.anillo(c, A(0, -inclina, 1), (0, -1, 0), 40, k.tri("cabeza"), hueco)
    c = aro.mean(0)
    from superficies import pchip
    f = np.array(perfil, float)
    l = np.concatenate([[0], np.cumsum(np.hypot(np.diff(f[:, 0]) * .1, np.diff(f[:, 1])))])
    g = pchip(l, f, np.linspace(0, l[-1], 16))
    top = max(g[:, 1].max(), 1e-3)
    P = np.array([np.stack([c[0] + (aro[:, 0] - c[0]) * x, c[1] + (aro[:, 1] - c[1]) * x + .010 * z / .15, aro[:, 2] * (1 - z / top) + (c[2] + z) * z / top if z > 0 else aro[:, 2] + z], 1) for x, z in g])
    return F.grilla(nombre, P, pincel, libre=(libre, f[-1, 0] > .01), **{"pesa": "cabeza", "grueso": .004, "importa": 1.6} | mas)


def sombrero(k, pincel, copa=.09, ala=.17, cae=.055, punta=.0, baja=.075, nombre="sombrero", **mas):
    """Sombrero de ala: el cónico de paja es copa=.02, ala=.20, cae=.085, punta=.055."""
    o = k.J["ojos"]
    r = .085
    if copa < .05:                                                         # cónico: una sola recta de la punta al ala
        R, H = (r + ala) / r, .105 + punta + copa
        perfil = [(R, -cae), (R * .985, -cae + .005)] + [(R * x, -cae + (cae + H) * (1 - x)) for x in (.8, .6, .42, .28, .14, 0)]
    else:
        perfil = [((r + ala) / r, -cae), ((r + ala * .97) / r, -cae + .004), (1 + ala * .5 / r, -cae * .5), (1.02, 0), (.98, copa * .7 + punta * .4), (.72, copa + punta * .7), (0, copa + punta)]
    return casco(k, pincel, perfil, .012 if copa < .05 else .020, baja, .04, True, nombre, **{"dobladillo": .010} | mas)


def vincha(k, pincel, alto=.040, grueso=.008, baja=.055, inclina=.12, nombre="vincha", **mas):
    """Banda ceñida a la frente."""
    import fundas as F
    o = k.J["ojos"]
    c = A(0, o[1] + .085, o[2] + baja)
    aro = k.anillo(c, A(0, -inclina, 1), (0, -1, 0), 40, k.tri("cabeza"), .006)
    return F.cinta(nombre, aro, unidad((aro - aro.mean(0)) * [1, 1, 0]), alto, grueso, pincel, True, .5, **{"pesa": "cabeza"} | mas)


def turbante(k, pincel, vueltas=5, grueso=.020, baja=.045, nombre="turbante", **mas):
    """Tela enrollada en la cabeza: rollos que se cruzan."""
    import fundas as F
    o = k.J["ojos"]
    ps = [casco(k, pincel, ((1.0, .02), (.97, .07), (.72, .115), (0, .132)), .006, baja, libre=False, nombre="copa", dobladillo=0)]
    for i in range(vueltas):
        c = A(0, o[1] + .085, o[2] + baja + .006 + .015 * i)
        aro = k.anillo(c, A(.16 * (-1) ** i, -.12 + .05 * i, 1), (0, -1, 0), 40, k.tri("cabeza"), .014 + .006 * (i % 2) - .003 * max(0, i - 2))
        ps.append(F.tubo(f"vuelta{i}", aro, grueso * (1 - .08 * i), 8, pincel, True, (0, 0, 1), 1.0))
    return F.unir(nombre, ps, **{"pesa": "cabeza", "dobladillo": 0, "importa": 1.5} | mas)


def sandalias(k, pincel, pincel_suela, cana=.0, nombre="sandalias", **mas):
    """Suela, tira entre los dedos, empeine y talón atado. cana: hasta qué altura suben las tiras por la pierna (0, sólo el tobillo)."""
    import fundas as F
    ps = []
    for lado in "di":
        s = -1 if lado == "d" else 1
        tri = k.T[np.isin(k.region, ("pierna", "pie")) & (k.V[k.T][:, :, 0].mean(1) * s > 0)]
        V = k.V[np.unique(tri)]
        pie = V[V[:, 2] < .05]
        y = np.linspace(pie[:, 1].min() - .006, pie[:, 1].max() + .006, 15)
        fila = []
        for q in y:
            z = pie[np.abs(pie[:, 1] - np.clip(q, y[0] + .015, y[-1] - .015)) < .014]
            a, b = z[:, 0].min() - .005, z[:, 0].max() + .005
            m, w = (a + b) / 2, (b - a) / 2 * np.sqrt(max(0, 1 - (2 * (q - y.mean()) / (y[-1] - y[0])) ** 8)) + .001
            fila.append([(m - w * f, q, h) for f, h in ((1, .001), (1, .011), (0, .0125), (-1, .011), (-1, .001))])
        ps.append(F.grilla("suela_" + lado, np.array(fila)[::-1] if s else 0, pincel_suela, False, (False, False), False, dobladillo=0))
        J = k.J
        tira = lambda c, e, hu=.004: k.anillo(c, e, A(0, -1, .3), 28, tri, hu, cerca=.12)
        t = J[f"tobillo_{lado}"]
        aros = [("empeine", A(t[0], t[1] - .105, .04), A(0, .95, .35), .016), ("tobillo", A(t[0], t[1], .115), A(0, .15, 1), .015), ("cruce", A(t[0], t[1] - .045, .075), A(0, .75, .66), .014)]
        aros += [(f"tira{i}", A(t[0], t[1], z), A(.25 * (-1) ** i, 0, 1), .013) for i, z in enumerate(np.arange(.16, cana, .055))]
        for n, c, e, w in aros:
            r = tira(c, e)
            r[:, 2] = np.maximum(r[:, 2], .004)
            ps.append(F.cinta(f"{n}_{lado}", r, unidad(r - r.mean(0)), w, .004, pincel, True))
    return F.unir(nombre, ps, **{"suaviza": 0, "dobladillo": 0} | mas)


def brazalete(k, pincel, donde="brazo", t=.55, ancho=.05, grueso=.006, hueco=.003, dos=True, nombre="brazalete", **mas):
    """Un aro ancho en "brazo", "antebrazo", "muslo" o "pierna", a la altura t (0, arriba; 1, abajo): brazal, tobillera, mechones de piel."""
    import fundas as F
    a, b = {"brazo": ("hombro", "codo"), "antebrazo": ("codo", "muneca"), "muslo": ("ingle", "rodilla"), "pierna": ("rodilla", "tobillo")}[donde]
    ps = []
    for lado in ("d", "i") if dos else ("d",):
        s = -1 if lado == "d" else 1
        p, q = k.J[f"{a}_{lado}"], k.J[f"{b}_{lado}"]
        c = p + (q - p) * t
        tri = k.T[np.isin(k.region, ("brazo", "antebrazo", "mano") if a in ("hombro", "codo") else ("muslo", "pierna", "cadera", "pie")) & (k.V[k.T][:, :, 0].mean(1) * s > 0)]
        r = k.anillo(c, p - q, (0, -1, 0), 28, tri, hueco, cerca=.13)
        ps.append(F.cinta(f"{nombre}_{lado}", r, unidad(r - r.mean(0) - (p - q) * ((r - r.mean(0)) @ (p - q) / ((p - q) @ (p - q)))[:, None]), ancho, grueso, pincel, True, .3))
    return F.unir(nombre, ps, **{"suaviza": 1} | mas)


def asta(pincel_palo, pincel_punta, largo_=1.9, puno=.75, radio=.0125, hoja=(.26, .042), nombre="asta", **mas):
    """Lanza: palo y moharra. puno: a qué altura del palo, desde abajo, la agarra. hoja: largo y ancho. La lanza corta zulú: largo 1.25, puno .45, hoja (.36, .055)."""
    import fundas as F
    o = _origen("espada")
    x, y = A(1, 0, 0), A(0, 1, 0)
    z = np.linspace(-puno, largo_ - puno, 9)
    palo = F.secciones("palo", [o + A(.0015 * np.sin(q * 5), .0015 * np.cos(q * 4), q) for q in z], [x] * 9, [y] * 9, [(radio * (.4 if i in (0,) else 1),) * 2 for i in range(9)], 8, pincel=pincel_palo)
    b, (L, w) = largo_ - puno - .05, hoja
    q = np.array([0, .01, .05, .085, .10, .10 + (L - .1) * .22, .10 + (L - .1) * .55, .10 + (L - .1) * .85, L])
    m = [(radio * 1.15,) * 2, (radio * 1.35,) * 2, (radio * 1.2,) * 2, (radio * .85,) * 2, (radio * 1.0, radio * .6), (w / 2, .006), (w / 2 * .82, .005), (w / 2 * .36, .003), (.001, .001)]
    mo = F.secciones("moharra", [o + A(0, 0, b + i) for i in q], [x] * 9, [y] * 9, m, 12, [2, 2, 2, 2, 1.6, 1.3, 1.25, 1.25, 1.3], pincel_punta)
    return F.unir(nombre, [palo, mo], **{"pesa": "espada", "dobladillo": 0, "importa": 1.5} | mas)


def puno_en_la_vaina(pincel_guarda, pincel_mango, nombre="puno", **mas):
    """El puño de la espada cuando está guardada: el juego muestra éste o el de la mano."""
    import esqueleto as E
    from medidas import METRO
    e = E.VAINA_DIR
    return espada(None, pincel_guarda, pincel_mango, o=E.VAINA * METRO - e * .064, eje=e, plano=A(0, 1, 0), hoja=False, nombre=nombre, **{"pesa": "vaina_mango", "importa": 1.0} | mas)


def ballesta(pincel_palo, pincel_hierro, pincel_cuerda, nombre="ballesta", **mas):
    """La ballesta con la que tiran los normandos: tablero, arco, cuerda y estribo. Apunta a -Y."""
    import fundas as F
    from medidas import METRO
    o = _origen("ballesta")
    q = lambda *v: o + A(*v) * METRO
    x, z = A(1, 0, 0), A(0, 0, 1)
    f = ((.150, .006, .010, -.012), (.146, .0125, .022, -.012), (.06, .0125, .0165, -.004), (-.02, .013, .015, 0), (-.16, .0125, .014, .002), (-.196, .011, .012, .002), (-.200, .004, .005, .002))
    ps = [F.secciones("tablero", [q(0, y, dz) for y, _, _, dz in f], [x] * 7, [z] * 7, [(a * METRO, b * METRO) for _, a, b, _ in f], 10, 3.0, pincel_palo)]
    t = np.linspace(-1, 1, 11)
    ps.append(F.tubo("arco", np.array([q(.172 * u, -.182 + .075 * u * u, .006) for u in t]), np.array([.0092 - .0042 * abs(u) for u in t]) * METRO, 8, pincel_hierro, False, z, .9))
    ps.append(F.tubo("cuerda", np.array([q(-.170, -.108, .013), q(-.085, -.070, .013), q(0, -.036, .013), q(.085, -.070, .013), q(.170, -.108, .013)]), .0034, 5, pincel_cuerda, False, z))
    a = np.linspace(-np.pi * .98, np.pi * .98, 13)
    ps.append(F.tubo("estribo", np.array([q(.024 * np.sin(u), -.196 - .026 * (1 - np.cos(u)), .002) for u in a]), .0058, 6, pincel_hierro, False, z))
    return F.unir(nombre, ps, **{"pesa": "ballesta", "dobladillo": 0, "importa": .8} | mas)


def garrote(pincel, largo_=.72, radio=.021, nombre="garrote", **mas):
    """Palo nudoso, para el aldeano que pelea."""
    import fundas as F
    o = _origen("espada")
    z = np.linspace(-.11, largo_ - .11, 11)
    r = radio * np.array([.70, .74, .72, .80, .92, 1.0, 1.22, 1.30, 1.62, 1.45, .5])
    c = np.stack([o[0] + .009 * np.sin(z * 11), o[1] + .007 * np.cos(z * 9), o[2] + z], 1)
    return F.tubo(nombre, c, r, 9, pincel, False, (0, 1, 0), .9, **{"pesa": "espada", "importa": .8} | mas)


# ================================================================ tiras de piel y de plumas (los zulúes)
def _lenguas(n, largos, corte, fina, az, medio):
    """El ruedo cortado en tiras, de 0 a 1 a lo ancho: por tira, los puntos (dónde, a cuánto del borde de arriba) de sus dos lados y la punta. corte: hasta qué parte del largo están
    unidas; fina: qué ancho les queda en la punta. medio(i): el lugar del borde entre la i - 1 y la i."""
    c = [corte * largos[0]] + [corte * min(a, b) for a, b in zip(largos[:-1], largos[1:])] + [corte * largos[-1]]
    r = []
    for i, l in enumerate(largos):
        a, b = medio(i), medio(i + 1)
        m0, w, tuerce = (a + b) / 2, (b - a) / 2, az.uniform(-.55, .55)
        m = lambda x: m0 + w * tuerce * (1 - x)                            # la punta se va para un lado, sin pisar a la de al lado
        g = np.array([.93, .80 + .3 * fina * .5, .55 + .45 * fina, fina])
        v = np.array([corte + (1 - corte) * x for x in (.12, .45, .78, .97)]) * l
        r.append((np.array([[a, c[i]]] + [[m(x) - w * x, y] for x, y in zip(g, v)]), np.array([[m(fina) - w * fina, v[-1]], [m(0), l], [m(fina) + w * fina, v[-1]]]), np.array([[m(x) + w * x, y] for x, y in zip(g[::-1], v[::-1])] + [[b, c[i + 1]]])))
    return r


def pechera_de_tiras(k, pincel, largo_=.38, hombro=.055, tiras=11, corte=.36, fina=.36, cuello=.30, abre=.95, suelto=.14, semilla=1, encima_de=(), nombre="pechera", peso=.5, dobla=2.2e-5, paso=.0115, **mas):
    """Un collar del que cuelgan tiras: largas en el pecho y la espalda, cortas en el hombro, que queda a la vista. tiras: cuántas en cada mitad. abre: cuánto se abre la rueda, en radianes.
    El pincel recibe la prenda con .lenguas: qué tira es, a cuánto de su eje (-1 a 1) y a qué altura (0 el collar, 1 la punta) está cada punto."""
    cu = k.J["cuello"]
    z0, al = cu[2] - .012, abre
    r0 = cuello / al
    az = np.random.default_rng(semilla)
    P = lambda a, r: np.stack([r * np.sin(a - al / 2), -r * np.cos(a - al / 2)], -1)
    en_arco = lambda a, b, r: P(np.linspace(a, b, 14), r)
    datos, panos, cos = [], [], []

    def media(g):
        u = (np.arange(tiras) + .5) / tiras
        L = (hombro + (largo_ - hombro) * np.abs(np.cos(np.pi * u)) ** .75) * (1 + az.uniform(-suelto, suelto, tiras))
        ls = _lenguas(tiras, L, corte, fina, az, lambda i: i / tiras)
        lados, orden = {}, []
        for i, (x, y, z) in enumerate(ls):
            for q, w in (("a", x), ("p", y), ("b", z)):
                lados[f"{q}{i}"] = P(w[:, 0] * al, r0 + w[:, 1])
                orden.append(f"{q}{i}")
        lados |= {"dentro": en_arco(0, al, r0), "delante": np.stack([P(0., r0), P(0., r0 + corte * L[0])]), "espalda": np.stack([P(al, r0), P(al, r0 + corte * L[-1])])}
        orden += ["-espalda", "-dentro", "delante"]
        datos.append(L)

        def poner(st):
            q = st * [g, 1]
            r, a = np.linalg.norm(q, axis=1), np.arctan2(q[:, 0], -q[:, 1]) + al / 2
            fi, h = a / al * np.pi, r - r0
            baja = np.clip(h - .10, 0, None)
            f = cuello / np.pi + .012 + np.minimum(h, .10) * 1.0 + baja * .22
            return np.stack([g * np.sin(fi) * f, cu[1] + .01 - np.cos(fi) * (f - h * .15), z0 - np.minimum(h, .10) * .5 - baja * .97], 1)
        return Pano("tiras_i" if g > 0 else "tiras_d", {n: v * [g, 1] for n, v in lados.items()}, orden if g > 0 else [o[1:] if o[0] == "-" else "-" + o for o in orden[::-1]], poner)
    p = Prenda(nombre, [media(1), media(-1)], [("tiras_i", l, "tiras_d", l) for l in ("delante", "espalda")], pincel, **{"pesa": "capucha", "suaviza": 3, "dobladillo": 0, "grueso": .003} | mas)

    def lenguas(s, t, cual):
        g = np.where(np.asarray(cual) == 0, 1, -1)
        a, r = np.arctan2(s * g, -t) + al / 2, np.hypot(s, t)
        i = np.clip(np.floor(a / al * tiras), 0, tiras - 1).astype(int)
        L = np.array(datos)[np.clip(np.asarray(cual), 0, 1).astype(int), i]
        return i + tiras * np.asarray(cual).astype(int), (a / al * tiras - i) * 2 - 1, (r - r0) / L, L
    p.lenguas = lenguas
    return p.cortar(paso).caer(k, encima_de, segundos=2.0, peso=peso, dobla=dobla)


def falda_de_tiras(k, pincel, arriba=1.035, largo_=.33, tiras=26, corte=.22, fina=.32, vuelo=1.30, suelto=.12, semilla=2, desde=0., hasta=1., encima_de=(), nombre="tiras", peso=.5, dobla=2.2e-5, paso=.0115, atras=1.0, **mas):
    """Tiras que cuelgan de la cintura y le dan la vuelta. desde y hasta: qué parte de la vuelta ocupan (0 y 1 atrás, .25 su derecha, .5 adelante). atras: cuánto más largas atrás.
    Lo de .lenguas, como en pechera_de_tiras."""
    import fundas as F
    campo = k.campo()
    if encima_de:
        campo = campo.copia()
        for q in encima_de:
            campo.tela(*q.cerrada())
    aro, d = F.rodear(campo, arriba, 240, separa=.006)
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([aro, aro[:1]]), axis=0), axis=1))])
    entera = hasta - desde >= .999
    W = s_[-1] * (hasta - desde)
    da = (vuelo - 1) * W / largo_
    R0 = W / da
    az = np.random.default_rng(semilla)
    P = lambda u, r: np.stack([(R0 + r) * np.sin((u - .5) * da), -(R0 + r) * np.cos((u - .5) * da) + R0], -1)
    u = (np.arange(tiras) + .5) / tiras
    vuelta = desde + u * (hasta - desde)
    L = largo_ * (1 + (atras - 1) * (.5 + .5 * np.cos(2 * np.pi * vuelta))) * (1 + az.uniform(-suelto, suelto, tiras))
    lados, orden = {}, []
    for i, (x, y, z) in enumerate(_lenguas(tiras, L, corte, fina, az, lambda i: i / tiras)):
        for q, w in (("a", x), ("p", y), ("b", z)):
            lados[f"{q}{i}"] = P(w[:, 0], w[:, 1])
            orden.append(f"{q}{i}")
    c = corte * min(L[0], L[-1])
    lados["a0"][0], lados[f"b{tiras - 1}"][-1] = P(0., c), P(1., c)
    lados |= {"fin": np.stack([P(1., 0.), P(1., c)]), "cintura": P(np.linspace(0, 1, 60), 0.), "comienzo": np.stack([P(0., 0.), P(0., c)])}
    orden += ["-fin", "-cintura", "comienzo"]

    def poner(st):
        q = np.stack([st[:, 0], R0 - st[:, 1]], 1)
        r, a = np.linalg.norm(q, axis=1) - R0, np.arctan2(q[:, 0], q[:, 1]) / da + .5
        v = ((desde + a * (hasta - desde)) % 1) * s_[-1]
        ii = lambda q: np.stack([np.interp(v, s_, np.r_[q[:, i], q[0, i]]) for i in range(3)], 1)
        return ii(aro) + unidad(ii(d)) * (.004 + r * (vuelo - 1) * .55)[:, None] - np.stack([0 * r, 0 * r, r], 1)
    p = Prenda(nombre, [Pano("tiras", lados, orden, poner)], [("tiras", "comienzo", "tiras", "fin")] if entera else [], pincel, **{"pesa": "falda", "dobladillo": 0, "grueso": .003} | mas)

    def lenguas(s, t, cual):
        r, a = np.hypot(s, R0 - t) - R0, np.arctan2(s, R0 - t) / da + .5
        i = np.clip(np.floor(a * tiras), 0, tiras - 1).astype(int)
        return i, (a * tiras - i) * 2 - 1, r / L[i], L[i]
    p.lenguas = lenguas
    p.cortar(paso)
    alto = np.hypot(p.st[:, 0], R0 - p.st[:, 1]) - R0
    return p.caer(k, encima_de, fija=(alto < .006) * 1.0, segundos=1.8, peso=peso, dobla=dobla)


def piel_colgada(k, pincel, contorno, grados=180, arriba=1.03, encima_de=(), nombre="piel", paso=.0115, peso=.8, dobla=8e-5, **mas):
    """Una piel que cuelga del cinto con cualquier contorno: lista de (cuánto baja, medio ancho), de arriba a la punta."""
    import fundas as F
    campo = k.campo()
    if encima_de:
        campo = campo.copia()
        for q in encima_de:
            campo.tela(*q.cerrada())
    aro, d = F.rodear(campo, arriba, 240, separa=.006)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([aro, aro[:1]]), axis=0), axis=1))])
    x0 = np.interp(grados / 360 * 240, np.arange(241), s)
    c = np.asarray(contorno, float)
    from superficies import pchip
    z = np.linspace(0, c[-1, 0], 40)
    w = pchip(c[:, 0], c[:, 1:], z)[:, 0]
    lados = {"arriba": A((w[0], 0), (-w[0], 0)), "izq": np.stack([-w, -z], 1), "der": np.stack([w, -z], 1)[::-1]}
    if w[-1] > .004:
        lados["punta"] = np.stack([lados["izq"][-1], lados["der"][0]])
    else:
        lados["izq"][-1] = lados["der"][0] = (0, -z[-1])

    def poner(st):
        v = (x0 + st[:, 0]) % s[-1]
        ii = lambda q: np.stack([np.interp(v, s, np.r_[q[:, i], q[0, i]]) for i in range(3)], 1)
        return ii(aro) + unidad(ii(d)) * (.004 + .05 * suave(0, -.3, st[:, 1]))[:, None] + np.stack([0 * v, 0 * v, st[:, 1]], 1)
    p = Prenda(nombre, [Pano("piel", lados, ["arriba", "izq"] + (["punta"] if "punta" in lados else []) + ["der"], poner)], (), pincel, **{"pesa": "falda"} | mas).cortar(paso)
    return p.caer(k, encima_de, fija=(p.st[:, 1] > -.004) * 1.0, segundos=1.6, peso=peso, dobla=dobla)


def collar(k, pincel, atras=1.485, cae=.10, radio=.006, pico=1.0, encima_de=(), abre=95, lados=7, n=56, nombre="collar", **mas):
    """Un cordón o una vuelta de cuentas alrededor del cuello, apoyado en lo que lleve puesto. atras: a qué altura va en la nuca; cae: cuánto más bajo queda adelante; pico: 1, en
    redondo; más, en punta. abre: desde qué ángulo empieza a bajar (0 atrás, 180 adelante)."""
    import fundas as F
    campo = k.campo()
    if encima_de:
        campo = campo.copia()
        for q in encima_de:
            campo.tela(*q.cerrada())
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    g = np.degrees(np.minimum(th, 2 * np.pi - th))
    f = np.clip((g - abre) / (180 - abre), 0, 1)
    d = np.stack([-np.sin(th), np.cos(th), 0 * th], 1)
    cy = k.J["cuello"][1] + .005
    en = lambda r, z: np.stack([d[:, 0] * r, cy + d[:, 1] * r, z], 1)
    # atrás y a los costados cae sobre la base del cuello; adelante cuelga y se apoya en el pecho
    r = .072 + .010 * np.sin(np.radians(g))
    z = np.full(n, atras + .05)
    for _ in range(90):
        q, _g = campo.en(en(r, z))
        z = np.maximum(z - np.clip((q - radio) * .5, -.01, .006), atras - .03)
    z0 = z.copy()
    for _ in range(12):
        z0 = (np.roll(z0, 1) + 2 * z0 + np.roll(z0, -1)) / 4
    costado = np.interp(abre, g[:n // 2 + 1], z0[:n // 2 + 1])
    z0 = np.minimum(z0, atras + .004)
    costado = min(costado, atras + .004)
    z = np.where(f > 0, costado - cae * (f ** pico if pico > 1 else np.sin(f * np.pi / 2) ** 1.5), np.minimum(np.maximum(z, z0), atras + .004))
    adelante = f > 0
    r = np.where(adelante, .17, r)
    for _ in range(80):
        q, _g = campo.en(en(r, z))
        r = r - np.where(adelante, np.clip((q - radio - .001) * .6, -.01, .02), 0)
    r = np.where(adelante, np.minimum(r, .082 + .10 * np.clip(f * 2.2, 0, 1)), r)
    for _ in range(3):
        r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
    p = F.tubo(nombre, en(r, z), radio, lados, pincel, True, d, **{"suaviza": 2, "pesa": "capucha", "niveles": 1} | mas)       # de cerca; más lejos, T.debajo_de
    p.eje = en(r, z)
    return p


def aros(k, pincel, donde="brazo", t=.80, vueltas=3, radio=.0062, hueco=.002, nombre="aros", cuales="di", **mas):
    """Aros macizos, uno arriba del otro, en "brazo", "antebrazo" o "pierna", a la altura t (0, arriba; 1, abajo). Son una sola pieza con lomos, así de lejos se achica sin deshacerse."""
    import fundas as F
    a, b = {"brazo": ("hombro", "codo"), "antebrazo": ("codo", "muneca"), "pierna": ("rodilla", "tobillo")}[donde]
    ps = []
    for lado in cuales:
        s = -1 if lado == "d" else 1
        p, q = k.J[f"{a}_{lado}"], k.J[f"{b}_{lado}"]
        tri = k.T[np.isin(k.region, ("brazo", "antebrazo", "mano") if donde != "pierna" else ("pierna", "pie")) & (k.V[k.T][:, :, 0].mean(1) * s > 0)]
        e = unidad(q - p)
        P = []
        for i in range(vueltas):                                              # tres filas por lomo, y el surco entre uno y otro
            for y, x in ((-.92, .30), (-.42, 1.0), (.42, 1.0)) + (((.92, .30),) if i == vueltas - 1 else ()):
                c = p + (q - p) * t + e * radio * (2 * i + 1 - vueltas + y)
                P.append(k.anillo(c, -e, (0, -1, 0), 24, tri, hueco + radio * (.15 + 1.15 * x) * (1 + .06 * np.sin(i * 2.4)), cerca=.12))
        g = F.grilla(f"{nombre}_{lado}", np.array(P), pincel, True, (False, False), dobladillo=0)
        c, w = g.P[g.tri], (p + (q - p) * t)
        if (np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]) * (c.mean(1) - w - e * ((c.mean(1) - w) @ e)[:, None])).sum() < 0:
            g.tri, g.st = g.tri[:, ::-1], g.st * [-1, 1]
        ps.append(g)
    return F.unir(nombre, ps, **{"suaviza": 1, "dobladillo": 0, "importa": 1.0} | mas)


def hoja_larga(alto=1.16, ancho=.42, panza=.47, punta=.74):
    """El contorno del escudo zulú: largo, angosto y en punta arriba y abajo. panza: a qué altura es más ancho."""
    u = np.linspace(0, 1, 34)
    e = np.log(.5) / np.log(panza)
    w = np.sin(np.pi * u ** e) ** punta * ancho / 2
    w[0] = w[-1] = 0
    izq = np.stack([-w, u * alto], 1)
    return np.concatenate([izq[1:-1][::-1] * [1, 1], [[0, 0]], izq[1:-1] * [-1, 1], [[0, alto]]])


def palo_de_escudo(k, pincel_palo, pincel_piel, alto=1.16, agarre=.60, arriba=.25, abajo=.05, nudos=4, curva=.13, fondo=.052, nombre="palo", **mas):
    """Lo que atraviesa el escudo zulú de punta a punta: dos varas atadas, y arriba los penachos de piel."""
    import fundas as F
    o = _origen("escudo")
    y = lambda z: o[1] - fondo + curva * (z - agarre) ** 2 + .014
    ps = []
    for g in (-1, 1):
        z = np.r_[np.linspace(-abajo, alto - .06, 8), np.linspace(alto, alto + arriba, 4)]
        c = np.stack([o[0] + g * np.interp(z, (0, alto * .5, alto, alto + arriba), (.010, .012, .012, .020)), y(np.minimum(z, alto - .02)), o[2] + z - agarre], 1)
        ps.append(F.tubo(f"vara{g}", c, .0068, 6, pincel_palo, False, (0, 1, 0)))
    varas, ps = F.unir(nombre, ps, pesa="escudo", dobladillo=0, importa=.6), []
    az = np.random.default_rng(5)
    for i in range(nudos):
        z = alto + arriba * (.18 + .82 * i / (nudos - 1))
        c = A(o[0], y(alto - .02), o[2] + z - agarre)
        R = .030 if i < nudos - 1 else .040
        h = A(-.017, -.013, -.004, .005, .013, .017) * (1 if i < nudos - 1 else 1.35)
        f = A(.45, .85, 1.0, .97, .80, .40)
        n = 12
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        P = np.array([[c + A(np.sin(t) * R * x * (1 + b), -np.cos(t) * R * .72 * x * (1 + b), q) for t, b in zip(th, az.uniform(-.16, .16, n))] for x, q in zip(f, h)])
        P = np.concatenate([np.repeat(P[:1].mean(1, keepdims=True), n, 1), P, np.repeat(P[-1:].mean(1, keepdims=True), n, 1)])
        p = F.grilla(f"nudo{i}", P, pincel_piel, True, (False, False), dobladillo=0)
        q = p.P[p.tri]
        if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(1) - c)).sum() < 0:
            p.tri, p.st = p.tri[:, ::-1], p.st * [-1, 1]
        ps.append(p)
    return [varas, F.unir("penacho", ps, **{"pesa": "escudo", "dobladillo": 0, "importa": 2.0} | mas)]


def maza(pincel, largo_=.70, radio=.0125, bola=.036, nombre="maza", **mas):
    """El garrote zulú: vara derecha con una bola en la punta."""
    import fundas as F
    o = _origen("espada")
    z = np.r_[np.linspace(-.16, largo_ - .24, 5), largo_ - .20, largo_ - .175, largo_ - .155, largo_ - .13, largo_ - .11, largo_ - .098, largo_ - .095]
    r = np.r_[radio * .9, radio * .95, radio, radio * .95, radio, radio * 1.25, bola * .72, bola * .97, bola, bola * .80, bola * .42, .002]
    return F.tubo(nombre, np.stack([o[0] + 0 * z, o[1] + 0 * z, o[2] + z], 1), r, 10, pincel, False, (0, 1, 0), 1.0, **{"pesa": "espada", "importa": .9} | mas)


def mantilla(k, pincel, adelante=.24, atras=.46, cuello=.27, abre=1.35, broche=.022, separa=.035, encima_de=(), nombre="mantilla", peso=.8, dobla=3e-5, paso=.0125, **mas):
    """Un manto corto de cuero cortado en redondo: cubre los hombros, cae más por la espalda y queda abierto adelante, atado en el pecho. abre: cuánto se abre la rueda; separa: cuánto
    se apartan los dos bordes de adelante, abajo."""
    cu = k.J["cuello"]
    z0, al = cu[2] - .012, abre
    r0 = cuello / al
    P = lambda a, r: np.stack([r * np.sin(a - al / 2), -r * np.cos(a - al / 2)], -1)
    a = np.linspace(0, al, 40)
    L = adelante + (atras - adelante) * suave(.05, .95, a / al) + .008 * np.sin(a * 11)
    # el borde de adelante se va para el costado, con la punta redondeada
    borde = np.stack([np.interp(np.linspace(0, 1, 9), (0, .25, 1), (0, .03, separa / (r0 + adelante))), r0 + np.linspace(0, 1, 9) * L[0]], 1)
    a[0] = borde[-1, 0]
    a[1:] = np.maximum(a[1:], a[0] + np.linspace(.01, .2, 39) * .1)
    a = np.sort(a)
    b = {"fuera": P(a, r0 + L), "dentro": P(np.linspace(0, al, 26), r0), "delante": P(borde[:, 0], borde[:, 1]), "espalda": np.stack([P(al, r0), P(al, r0 + L[-1])])}
    b["delante"][0], b["delante"][-1] = b["dentro"][0], b["fuera"][0]
    b["fuera"][-1] = b["espalda"][-1]
    orden = ["fuera", "-espalda", "-dentro", "delante"]

    def media(g):
        def poner(st):
            q = st * [g, 1]
            r, a = np.linalg.norm(q, axis=1), np.arctan2(q[:, 0], -q[:, 1]) + al / 2
            fi, h = a / al * np.pi, r - r0
            f = cuello / np.pi + .012 + np.minimum(h, .16) * .95 + np.clip(h - .16, 0, None) * .30
            return np.stack([g * (np.sin(fi) * f + .004), cu[1] + .01 - np.cos(fi) * (f - h * .22), z0 - np.minimum(h, .16) * .42 - np.clip(h - .16, 0, None) * .95], 1)
        return Pano("mantilla_i" if g > 0 else "mantilla_d", {n: v * [g, 1] for n, v in b.items()}, orden if g > 0 else [o[1:] if o[0] == "-" else "-" + o for o in orden[::-1]], poner)
    p = Prenda(nombre, [media(1), media(-1)], [("mantilla_i", "espalda", "mantilla_d", "espalda")], pincel, **{"pesa": "capucha", "suaviza": 5} | mas).cortar(paso)
    r = np.hypot(*p.st.T) - r0
    a = np.arctan2(p.st[:, 0] * np.where(p.isla == 0, 1, -1), -p.st[:, 1]) + al / 2
    return p.caer(k, encima_de, fija=((r < broche) & (a < .05)) * 1.0, segundos=2.2, peso=peso, dobla=dobla)


def lanza(pincel_palo, pincel_punta, largo_=1.88, puno=1.0, radio=.0125, hoja=(.40, .092), nombre="lanza", **mas):
    """La lanza de hoja ancha de los zulúes: vara larga y una hoja de laurel con nervio, que se ve de plano mirándolo de frente. puno y hoja, como en asta."""
    import fundas as F
    o = _origen("espada")
    x, y = A(1, 0, 0), A(0, 1, 0)
    z = np.linspace(-puno, largo_ - puno - hoja[0], 7)
    c = [o + A(.0015 * np.sin(q * 5), .0015 * np.cos(q * 4), q) for q in z]
    palo = F.secciones("palo", c, [x] * 7, [y] * 7, [(radio * (.55 if i == 0 else 1),) * 2 for i in range(7)], 7, pincel=pincel_palo)
    b, (L, w) = largo_ - puno - hoja[0], hoja
    q = np.array([-.045, -.04, 0, .06, .10, .18, .30, .44, .60, .76, .90, 1.0]) * A(*([1] * 12))
    q = np.where(q > 0, q * L, q)
    u = np.clip(q / L, 0, 1)
    f = np.interp(u, (0, .06, .10, .18, .30, .44, .60, .76, .90, 1), (.0, .0, .22, .62, .92, 1.0, .88, .62, .30, .0))
    cubo = (u <= .06) * radio * 1.35                                           # donde entra la vara
    m = [(max(c, w / 2 * v, .0008), max(c, .0085 * (1 - .80 * t) * (t > .06), .0008)) for v, c, t in zip(f, cubo, u)]
    m[0] = (radio * 1.15,) * 2
    ej = F.secciones("hoja", [o + A(0, 0, b + i) for i in q], [y] * 12, [x] * 12, m, 12, [2, 2, 2, 1.6] + [1.16] * 8, pincel_punta)
    return F.unir(nombre, [palo, ej], **{"pesa": "espada", "dobladillo": 0, "importa": 1.1} | mas)


# ================================================================ lo que pidieron los chinos y los mayas
def _malla(nombre, P, pincel, centros, cerrada=True, libre=(True, True), **mas):
    """fundas.grilla, con la cara para afuera de esos centros (uno por fila)."""
    import fundas as F
    P = np.asarray(P, float)
    d = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    if (d * (P - np.asarray(centros, float)[:, None])).sum() < 0:
        P = P[:, ::-1]
    return F.grilla(nombre, P, pincel, cerrada, libre, **mas)


def _dientes(p, fila=-1):
    """En una hilera de plumas el borde de afuera es un zigzag, mucho más largo que el de adentro: el dibujo se mide en el de adentro, o las plumas salen acostadas."""
    n = int((np.diff(p.st[:, 1]) == 0).argmin()) + 1
    q = p.st.reshape(-1, n, 2)
    q[..., 0] = q[fila, :, 0]
    return p


def _con(k, prendas):
    """Contra lo que choca lo que va encima de esas prendas."""
    c = k.campo()
    if prendas:
        c = c.copia()
        for q in prendas:
            c.tela(*q.cerrada())
    return c


def _arrimar(campo, centro, dirs, r0, separa):
    """Hasta dónde se puede acercar, viniendo de afuera por cada dirección."""
    r = np.full(len(dirs), float(r0))
    for _ in range(90):
        q, _g = campo.en(centro + dirs * r[:, None])
        r -= np.clip((q - separa) * .7, 0, .03)
    return np.maximum(r, .004)


def canon(k, pincel, perfil, donde="pierna", lados="di", sobre=None, n=32, nombre="canon", **mas):
    """Un caño ceñido a cada pierna o a cada brazo, por su perfil: greba, vuelta de la bota, puño doblado, muñequera, tobillera. perfil: lista de (dónde, a cuánto de la piel):
    en la pierna, la altura en metros; en "brazo" o "antebrazo", de 0 (arriba) a 1. Dos puntos seguidos con el mismo lugar hacen un escalón. sobre: la prenda que tiene abajo."""
    import fundas as F
    ps = []
    for lado in lados:
        P, C = [], []
        if donde == "pierna":
            for z, h in perfil:
                P.append(_aros_de_pierna(k, lado, [z], n, h, sobre)[0])
                C.append(P[-1].mean(0))
        else:
            s = -1 if lado == "d" else 1
            a, b = (k.J[f"{x}_{lado}"] for x in (("hombro", "codo") if donde == "brazo" else ("codo", "muneca")))
            V, t = sobre.cerrada() if sobre else (None, k.T[np.isin(k.region, ("brazo", "antebrazo", "mano")) & (k.V[k.T][:, :, 0].mean(1) * s > 0)])
            if sobre:
                t = t[V[t][:, :, 0].mean(1) * s > .12]
            for x, h in perfil:
                C.append(a + (b - a) * x)
                P.append(k.anillo(C[-1], a - b, (0, -1, 0), n, t, h, V, .13))
        ps.append(_malla(f"{nombre}_{lado}", P, pincel, C))
    return F.unir(nombre, ps, **{"suaviza": 1, "dobladillo": .008, "grueso": .003} | mas)


def rollos(k, pincel, vueltas, sobre=(), n=56, adelante=-.004, nombre="bufanda", **mas):
    """Una bufanda: tela enroscada al cuello. vueltas, de abajo para arriba: (altura atrás, cuánto baja adelante, a cuánto del eje del cuello, radio del rollo, cuánto de alto contra ancho)."""
    import fundas as F
    campo, ps, cu = _con(k, sobre), [], k.J["cuello"]
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.stack([-np.sin(th), np.cos(th), 0 * th], 1)
    for i, (z, cae, a, r, chato) in enumerate(vueltas):
        p = A(0, cu[1] + adelante, z) + d * [a, a * 1.02, 0] - [0, 0, 1] * (cae * ((1 - np.cos(th)) / 2) ** 1.5 + .006 * np.sin(2 * th + 2.1 * i))[:, None]
        for _ in range(12):                                                 # apoyada en lo que tiene abajo, sin hundirse
            q, g = campo.en(p)
            p = p + g * np.clip(r * chato * .6 - q, 0, .006)[:, None]
        p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
        gordo = r * (1 + .16 * np.sin(3 * th + 1.7 * i) + .10 * np.sin(7 * th + i))
        ps.append(F.tubo(f"vuelta{i}", p, gordo, 9, pincel, True, (0, 0, 1), chato))
    return F.unir(nombre, ps, **{"dobladillo": 0, "suaviza": 2} | mas)


def faja(k, pincel, z0, z1, pliegues=4, hondo=.007, inclina=.7, separa=.003, sobre=(), n=72, r0=.42, nombre="faja", **mas):
    """Un paño ancho enrollado a la cintura, con sus vueltas marcadas. inclina: cuánto suben y bajan los pliegues al dar la vuelta. Devuelve también el aro del medio, para colgarle cosas."""
    import fundas as F
    campo, m = _con(k, sobre), pliegues * 5 + 1
    P, C = [], []
    for z in np.linspace(z0, z1, m):
        aro, d = F.rodear(campo, z, n, r0, separa=separa)
        u = (z - z0) / (z1 - z0)
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        f = u * pliegues + inclina * np.sin(th + 2.2) * u * (1 - u) * 4 + .25 * np.sin(2 * th)
        b = np.abs(np.sin(np.pi * f)) ** .55 * hondo * (1 + .3 * np.sin(np.floor(f) * 2.4 + th))
        P.append(aro + d * (b * min(1, 5 * u + .2, 5 * (1 - u) + .2))[:, None] + [0, 0, 1] * (.006 * np.sin(th * 2 + 1) + .004 * np.sin(th * 5))[:, None])
        C.append([0, 0, z])
    aro, d = F.rodear(campo, (z0 + z1) / 2, 96, r0, separa=separa + hondo)
    return _malla(nombre, P, pincel, C, **{"dobladillo": .006, "suaviza": 2} | mas), aro, d


def braga(k, pincel, z0=.80, z1=1.035, hueco=.008, alisa=30, nombre="braga", **mas):
    """El paño ceñido a la cadera que va debajo de un taparrabo o de una falda abierta. La piel de la cadera se borra siempre (cuerpo.REGIONES): al que lleva las piernas
    descubiertas le hace falta, o al andar se le ve un agujero."""
    from entrega import normales
    m = k.V[k.T].mean(1)
    T = k.T[np.isin(k.region, ("cadera", "muslo", "torso")) & (m[:, 2] > z0) & (m[:, 2] < z1)]
    us, inv = np.unique(T, return_inverse=True)
    T, V = inv.reshape(-1, 3), k.V[us].copy()
    e, cu = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0, return_counts=True)
    orilla = np.zeros(len(V), bool)
    orilla[e[cu == 1]] = True
    b = e[orilla[e].sum(1) != 1]                                             # la orilla se alisa sólo a lo largo: si no, se encoge
    b = b[~(orilla[b].all(1) & (cu[orilla[e].sum(1) != 1] == 2))]
    d = np.concatenate([b, b[:, ::-1]])
    n = np.maximum(np.bincount(d[:, 0], minlength=len(V)), 1)[:, None]
    cerca_ = (.45 + .55 * suave(z0, z0 + .06, V[:, 2]))                        # la orilla de abajo, pegada: si no, asoma por la falda
    V = V + normales(V, T) * (hueco * cerca_)[:, None]
    for _ in range(alisa):                                                  # es tela tirante: no copia el cuerpo
        V = .5 * V + .5 * np.stack([np.bincount(d[:, 0], V[d[:, 1], j], len(V)) for j in range(3)], 1) / n
    for _ in range(3):
        q, g = k.campo().en(V)
        V = V + g * np.clip(hueco * .75 * cerca_ - q, -.004 * (cerca_ < .8), .03)[:, None]
    zm = (z0 + z1) / 2                                                       # los triángulos del cuerpo la cortan en dientes: se empareja
    V[:, 2] = np.where(orilla, np.where(V[:, 2] < zm, z0 - .006, z1), V[:, 2])
    yc = (V[:, 1].min() + V[:, 1].max()) / 2
    atras = V[T].mean(1)[:, 1] > yc
    p = Prenda(nombre, [Pano("adelante", {}, [], None, pincel, .6), Pano("atras", {}, [], None, pincel, .6)], (), pincel, **{"suaviza": 2, "dobladillo": .006, "grueso": .003, "importa": .6} | mas)
    st, P, isla, tri, une, lib, n0 = [], [], [], [], [], [], 0
    orilla_ = {tuple(x) for x in e[cu == 1].tolist()}
    primero = np.full(len(V), -1)
    for i, m in enumerate((~atras, atras)):
        u, t = np.unique(T[m], return_inverse=True)
        t = t.reshape(-1, 3) + n0
        s = 1 if i == 0 else -1
        a = np.arctan2(V[u, 0] * s, -(V[u, 1] - yc) * s)
        st.append(np.stack([a * .15, V[u, 2]], 1)), P.append(V[u]), isla.append(np.full(len(u), i)), tri.append(t)
        une.append(np.where(primero[u] >= 0, primero[u], np.arange(len(u)) + n0))
        primero[u] = np.where(primero[u] >= 0, primero[u], np.arange(len(u)) + n0)
        for x, y in np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]):
            if tuple(sorted((int(u[x - n0]), int(u[y - n0])))) in orilla_:
                lib.append((x, y))
        n0 += len(u)
    p.st, p.P, p.isla, p.tri, p.une, p.libre = np.concatenate(st), np.concatenate(P), np.concatenate(isla), np.concatenate(tri), np.concatenate(une), np.array(lib, int).reshape(-1, 2)
    p.costura, p.paso, p.donde, p.vuelta = np.zeros((0, 2), int), .012, {}, None
    return p


def fleco(k, pincel, sobre, puntos, n=36, largo_=.050, corto=.012, abre=.25, encima_de=(), nombre="fleco", **mas):
    """Una hilera de plumas, borlas o dientes que cuelga de un borde: puntos, el recorrido del borde (cerrado); sobre: la prenda de la que cuelga."""
    campo = _con(k, tuple(encima_de) + (sobre,))
    c = np.asarray(puntos, float)
    q = repartir(np.concatenate([c, c[:1]]), n * 4)[:-1]
    m = q.mean(0)
    af = unidad((q - m) * [1, 1, 0])
    diente = np.tile([.50, .93, 1, .93], n) * (1 + .08 * np.repeat(np.sin(np.arange(n) * 2.3), 4))
    P = [q + af * .001 + [0, 0, .010]]
    x = q.copy()
    d = unidad(af * abre + [0, 0, -1])
    for i in range(2):
        x = x + d * ((corto + (largo_ - corto) * diente) / 2)[:, None]
        for _ in range(3):
            h, g = campo.en(x)
            x = x + g * np.clip(.006 - h, 0, .02)[:, None]
        P.append(x.copy())
    return _dientes(_malla(nombre, P[::-1], pincel, [m] * 3, **{"pesa": "capucha", "suaviza": 3, "dobladillo": 0, "libre": (False, False)} | mas))


def borde_de(p, *lados):
    """El recorrido de un borde de una prenda cortada: borde_de(collar, ("esclavina_i", "fuera"), ("esclavina_d", "fuera")). Ordenado, dando la vuelta desde atrás."""
    i = np.unique(np.concatenate([p.une[p.donde[q]] for q in lados]))
    c = p.P[i]
    a = np.arctan2(-(c[:, 0] - c[:, 0].mean()), c[:, 1] - c[:, 1].mean())
    return c[np.argsort(a, kind="stable")]


def hojas(k, pincel, donde="antebrazo", t=.93, n=12, largo_=.040, abre=.8, hueco=.004, lados="di", nombre="hojas", **mas):
    """Un brazalete de plumas u hojas que se abren alrededor de la muñeca o del tobillo, hacia la mano (abre: 0, acostadas; 1, paradas)."""
    import fundas as F
    ps = []
    for lado in lados:
        s = -1 if lado == "d" else 1
        a, b = (k.J[f"{x}_{lado}"] for x in {"brazo": ("hombro", "codo"), "antebrazo": ("codo", "muneca"), "pierna": ("rodilla", "tobillo")}[donde])
        tri = k.T[np.isin(k.region, ("brazo", "antebrazo", "mano") if donde != "pierna" else ("pierna", "pie")) & (k.V[k.T][:, :, 0].mean(1) * s > 0)]
        c, e = a + (b - a) * t, unidad(b - a)
        r = k.anillo(c, -e, (0, -1, 0), n * 4, tri, hueco, cerca=.13)
        af = unidad(r - c - e * ((r - c) @ e)[:, None])
        diente = np.tile([.35, .85, 1, .85], n) * (1 + .12 * np.repeat(np.sin(np.arange(n) * 2.1), 4))
        P = [r - e * .010 + af * .002, r + (af * abre + e * (1 - abre * .5)) * (largo_ * .55 * diente)[:, None], r + (af * abre * .85 + e * (1.1 - abre * .5)) * (largo_ * diente)[:, None]]
        ps.append(_dientes(_malla(f"{nombre}_{lado}", P[::-1], pincel, [c - e * .03] * 3, libre=(False, False), dobladillo=0)))
    return F.unir(nombre, ps, **{"suaviza": 1, "dobladillo": 0} | mas)


def hombreras(k, pincel, sobre=(), desde=-.050, hasta=.165, abre=118, laminas=4, monta=.007, separa=.010, bulto=.010, nombre="hombreras", **mas):
    """Chapas que envuelven lo alto del brazo, en hileras que se montan de arriba abajo, abiertas del lado de la axila. desde, hasta: metros a lo largo del brazo, desde el hombro."""
    import fundas as F
    campo, ps = _con(k, sobre), []
    for lado in "di":
        s = -1 if lado == "d" else 1
        h, a = k.J[f"hombro_{lado}"], unidad(k.J[f"codo_{lado}"] - k.J[f"hombro_{lado}"])
        u = unidad(A(s, 0, 1) - a * (A(s, 0, 1) @ a))
        w = np.cross(a, u)
        ph = np.radians(np.linspace(-abre, abre, 27))
        d = np.cos(ph)[:, None] * u + np.sin(ph)[:, None] * w
        t = np.concatenate([np.linspace(i, i + .999, 4) for i in range(laminas)]) / laminas
        R = np.array([_arrimar(campo, h + a * (desde + (hasta - desde) * x), d, .24, separa) for x in t])
        R0 = R.copy()
        for i in range(40):
            R[1:-1] = R[1:-1] * .5 + (R[:-2] + R[2:]) * .25
            R[:, 1:-1] = R[:, 1:-1] * .5 + (R[:, :-2] + R[:, 2:]) * .25
            R = np.maximum(R, R0 - separa * (.4 if i < 34 else .7))
        R += (bulto * np.sin(np.pi * np.clip(t * .92 + .02, 0, 1)) ** 1.2 + monta * ((t * laminas) % 1) * suave(0, .3, t))[:, None] * (.35 + .65 * np.cos(ph / 2) ** 2)
        C = np.array([h + a * (desde + (hasta - desde) * x) for x in t])
        ps.append(_malla(f"hombrera_{lado}", C[:, None] + d[None] * R[..., None], pincel, C, False))
    return F.unir(nombre, ps, **{"dobladillo": .010, "grueso": .006, "suaviza": 3} | mas)


def cubrenuca(k, pincel, hueco=.026, baja=.050, inclina=.10, abre=62, largo_=.25, afuera=.10, ondas=.006, separa=.010, encima_de=(), nombre="cubrenuca", **mas):
    """La tela que cuelga del borde del casco, de sien a sien por atrás, y se apoya en los hombros. abre: a cuántos grados del medio de la cara empieza. Los tres primeros, como en el casco."""
    o = k.J["ojos"]
    campo = _con(k, encima_de)
    aro = k.anillo(A(0, o[1] + .085, o[2] + baja), A(0, -inclina, 1), (0, -1, 0), 72, k.tri("cabeza"), hueco)
    n = 49
    th = np.radians(np.linspace(-(180 - abre), 180 - abre, n))                 # 0 atrás; crece por su derecha
    j = (th / (2 * np.pi) * 72) % 72
    p = np.stack([np.interp(j, np.arange(73), np.r_[aro[:, i], aro[0, i]]) for i in range(3)], 1)
    c = aro.mean(0)
    af = unidad((p - c) * [1, 1, 0])
    m = 15
    P = [p.copy()]
    for i in range(1, m):
        # por las sienes cae derecho; por la nuca se abre un poco
        p = p + unidad(af * (afuera + .10 * (i / m)) + [0, 0, -1]) * largo_ / (m - 1)
        for _ in range(4):
            q, g = campo.en(p)
            p = p + g * np.clip(separa - q, 0, .012)[:, None]
        p[1:-1] = p[1:-1] * .5 + (p[:-2] + p[2:]) * .25
        P.append(p.copy())
    P = np.array(P)
    for _ in range(4):
        P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
    w = np.linspace(0, 1, m)[:, None]
    P = P + af[None] * (ondas * w ** .7 * np.sin(th * 9 + .6 * np.sin(th * 4)))[..., None]
    return _malla(nombre, P[::-1], pincel, [A(c[0], c[1], z) for z in P[::-1, :, 2].mean(1)], False, **{"pesa": "capucha", "suaviza": 3, "dobladillo": .012, "importa": 1.2} | mas)


def casco_gajos(k, pincel, pincel_banda, alto=.118, hueco=.024, baja=.050, inclina=.10, gajos=8, ala=.013, visera=.036, pincel_ala=None, nombre="casco", **mas):
    """El casco chino: chapas en gajos remachadas, una banda en la frente, un ala angosta que adelante hace visera, y el remate.
    Dos prendas: el casco, y las bandas y nervios, que de lejos no van."""
    import fundas as F
    p = casco(k, pincel, [(x, y * alto) for x, y in ((1.0, 0), (1.045, .24), (1.02, .52), (.86, .79), (.54, .95), (.18, 1.0), (0, 1.01))], hueco, baja, inclina, libre=False, nombre="copa")
    o = k.J["ojos"]
    aro = k.anillo(A(0, o[1] + .085, o[2] + baja), A(0, -inclina, 1), (0, -1, 0), 48, k.tri("cabeza"), hueco)
    c = aro.mean(0)
    n = unidad((aro - c) * [1, 1, 0])
    th = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    ade = np.clip(-np.cos(th), 0, 1) ** 3                                       # 1 en el medio de la frente
    sien = np.exp(-((np.abs((np.degrees(th) + 180) % 360 - 180) - 112) / 17) ** 2)          # delante de la oreja, el ala baja en punta (el ícono)
    sale = ala + visera * ade - ala * .45 * sien
    cae = .010 * ade + .030 * sien
    # el ala, con su canto: por arriba baja y sale; por abajo vuelve
    filas = [aro + n * .001 + [0, 0, .016], aro + n * (.004 + sale * .5)[:, None] + [0, 0, 1] * (.007 - cae * .45)[:, None], aro + n * sale[:, None] + [0, 0, 1] * (-.006 - cae)[:, None],
             aro + n * (sale - .001)[:, None] + [0, 0, 1] * (-.011 - cae)[:, None], aro + n * .001 + [0, 0, -.004]]
    al = _malla("ala", filas[::-1], pincel_ala or pincel_banda, [c] * 5, libre=(False, False), dobladillo=0)
    ps = [F.cinta("banda", aro + n * .001 + [0, 0, .030], n, .030, .0045, pincel_banda, True)]
    G_ = p.P.reshape(16, -1, 3)
    for i in range(gajos):
        a = int(round((i + .5) * 40 / gajos)) % 40
        m = G_[4:-1, a] + n[int(a * 1.2)] * .001
        ps.append(F.cinta(f"nervio{i}", m, unidad(n[int(a * 1.2)] + A(0, 0, .8)), np.linspace(.017, .008, len(m)), .0040, pincel_banda))
    t = G_[-1, 0]
    ps.append(F.secciones("remate", [t + [0, 0, z] for z in (-.006, .002, .005, .009, .015, .021, .024)], [A(1, 0, 0)] * 7, [A(0, 1, 0)] * 7, [(r, r) for r in (.024, .023, .011, .009, .011, .008, .001)], 10, pincel=pincel_banda))
    comun = {"pesa": "cabeza", "grueso": .003, "dobladillo": 0}
    return F.unir(nombre, [p, al], **comun | {"importa": 1.7} | mas), F.unir(nombre + "_nervios", ps, **comun | {"importa": 1.1, "niveles": 2} | mas)


def alabarda(pincel_palo, pincel_hoja, pincel_virola, largo_=2.25, puno=1.00, radio=.0135, hoja=(.32, .054), gancho=.165, nombre="alabarda", **mas):
    """La de los chinos: palo largo, hoja de lanza y, al pie de la hoja, un gancho afilado que sale para adelante y se curva hacia arriba."""
    import fundas as F
    p = asta(pincel_palo, pincel_hoja, largo_ - hoja[0], puno, radio, hoja)
    o, x, y = _origen("espada"), A(1, 0, 0), A(0, 1, 0)
    b = largo_ - hoja[0] - puno - .05
    t = np.linspace(0, 1, 9)
    g = np.stack([.004 + gancho * .86 * t ** 1.45, 0 * t, .022 + gancho * (1.45 * t - .62 * t * t)], 1)      # de costado: sale por x, como una rama
    d = unidad(np.gradient(g, axis=0))
    l = np.stack([-d[:, 2], 0 * t, d[:, 0]], 1)
    w = np.interp(t, (0, .15, .45, .80, 1), (.009, .013, .019, .012, .0008))
    ga = F.secciones("gancho", o + [0, 0, b] + g, l, [y] * 9, [(q, .0052 * min(1, q / .008) + .0006) for q in w], 10, 1.35, pincel_hoja)
    vi = F.secciones("virola", [o + [0, 0, b + z] for z in (-.05, -.046, .0, .03, .062, .066)], [x] * 6, [y] * 6, [(r, r) for r in (.010, .0165, .0165, .0185, .0170, .012)], 10, pincel=pincel_virola)
    re = F.secciones("regaton", [o + [0, 0, z - puno] for z in (-.012, .0, .055, .058)], [x] * 4, [y] * 4, [(r, r) for r in (.003, .0135, .0160, .012)], 8, pincel=pincel_virola)
    return F.unir(nombre, [p, ga, vi, re], **{"pesa": "espada", "dobladillo": 0, "importa": 1.5} | mas)


def arco(pincel, pincel_cuerda, alto=.58, curva=.14, recurvo=.12, radio=.0100, nombre="arco", **mas):
    """El arco recurvo de Asia, con su cuerda. En la mano izquierda, el puño en el origen; tira hacia -Y. Medidas del juego: la persona mide 1."""
    import fundas as F
    from medidas import METRO
    o = _origen("ballesta")
    t = np.linspace(-1, 1, 25)
    a = np.abs(t)
    c = np.stack([0 * t, curva * a ** 1.7 * .92 - recurvo * np.clip(a - .74, 0, 1) * 1.5 - .012, t * alto / 2], 1) * METRO
    r = radio * METRO * np.interp(a, (0, .10, .16, .45, .78, 1), (1.15, 1.10, .85, 1.0, .72, .55))
    ps = [F.tubo("palo", o + c, r, 8, pincel, False, (0, -1, 0), .62)]
    y = curva * .92 * .72 ** 1.7 + .004
    cu = np.concatenate([c[:1], [[0, y * METRO, -.355 * alto * METRO], [0, (y + .004) * METRO, 0], [0, y * METRO, .355 * alto * METRO]], c[-1:]])
    ps.append(F.tubo("cuerda", o + cu, .0030, 4, pincel_cuerda, False, (0, -1, 0)))
    return F.unir(nombre, ps, **{"pesa": "ballesta", "dobladillo": 0, "importa": .8} | mas)


def flecha(pincel, largo_=.80, nombre="flecha", **mas):
    """La que está en la cuerda: va en el hueso del escudo, que en el que tira con arco está libre. Apunta a -Y."""
    import fundas as F
    o = _origen("escudo")
    x, z = A(1, 0, 0), A(0, 0, 1)
    q = [(.21, .001, .001), (.205, .016, .0016), (.115, .016, .0016), (.10, .0042, .0042), (.21 - largo_ + .06, .0042, .0042), (.21 - largo_ + .055, .0110, .0036), (.21 - largo_, .001, .001)]
    return F.secciones(nombre, [o + [0, y, 0] for y, _, _ in q], [x] * 7, [z] * 7, [(a, b) for _, a, b in q], 6, 1.6, pincel, **{"pesa": "escudo", "dobladillo": 0, "importa": .5} | mas)


def garrote_puas(pincel, pincel_puas, largo_=.80, radio=.019, filas_=5, puas=(.046, .0145), nombre="garrote", **mas):
    """El garrote maya: palo macizo que engorda hacia la punta, con púas de pedernal claro. Dos prendas: la madera y las púas."""
    import fundas as F
    o = _origen("espada")
    q = np.array([0, .03, .12, .25, .40, .55, .70, .85, .95, 1.0])
    z = q * largo_ - .13
    r = radio * np.array([1.05, .95, .84, .92, 1.25, 1.75, 2.25, 2.60, 2.35, 1.30])
    eje = lambda v: np.stack([o[0] + .007 * np.sin(v * 9), o[1] + .006 * np.cos(v * 7), o[2] + v], -1)
    palo = F.tubo(nombre, eje(z), r, 11, pincel, False, (0, 1, 0), .95, **{"pesa": "espada", "importa": 1.2} | mas)
    ps = []
    for i in range(filas_):
        v = largo_ * (.46 + .105 * i) - .13
        for j in range(4):
            a = (j + .5 * (i % 2)) * np.pi / 2 + .35
            d = unidad(A(np.cos(a), np.sin(a), .22))
            c = eje(np.array(v + .012 * np.sin(i * 5 + j * 3))) + d * (np.interp(v, z, r) * .80)
            l = unidad(np.cross(d, A(0, 0, 1)))
            largo = puas[0] * (1 + .15 * np.sin(i * 3 + j * 7))
            ps.append(F.secciones(f"pua{i}{j}", [c, c + d * largo * .35, c + d * largo], [l] * 3, [np.cross(l, d)] * 3, [(puas[1],) * 2, (puas[1] * .74,) * 2, (.0010,) * 2], 7, 2.0, pincel_puas))
    return palo, F.unir("puas", ps, **{"pesa": "espada", "dobladillo": 0, "importa": 1.6})


def tocado(k, pincel, alto=.056, hueco=.0190, baja=.049, inclina=.10, canto=.0052, boca=-.003, nombre="vincha", **mas):
    """La vincha ancha de los mayas: una banda bordada entre dos cantos de metal, ceñida por encima del pelo; arriba asoma la coronilla. De una sola pieza, que así de lejos
    sigue siendo una vincha. Con T.guarda_maya, que pinta los cantos (`canto`, qué parte del alto es cada uno). boca: cuánto más abierta arriba; con más de 0, desde lo alto se le ve el fondo y parece un balde."""
    o, t = k.J["ojos"], k.tri("cabeza")
    P = []
    for u, h in ((0, -.006), (.02, canto * .8), (.07, canto), (.12, canto * .7), (.145, 0), (.5, .0025), (.855, 0), (.88, canto * .7), (.93, canto), (.98, canto * .8), (1, -.006)):
        a, b = (k.anillo(A(0, o[1] + .085, o[2] + z), A(0, -inclina, 1), (0, -1, 0), 30, t, q) for z, q in ((baja, hueco), (baja + alto, hueco + boca)))
        n = unidad((a - a.mean(0)) * [1, 1, 0])
        P.append(a * (1 - u) + b * u + n * h)
    return _malla(nombre, P, pincel, [p.mean(0) for p in P], **{"pesa": "cabeza", "dobladillo": .006, "grueso": .003, "importa": 2.0} | mas)


def banda(sobre, puntos, ancho, pincel, pano="adelante", grueso=.0045, nombre="banda", **mas):
    """Una tira de tela cosida encima de una prenda ya caída, a lo largo de una línea de su molde: el cuello cruzado, una guarda. ancho: uno, o uno por punto."""
    import fundas as F
    import nativo as N
    from entrega import normales
    q = repartir(np.asarray(puntos, float), max(8, int(largo(np.asarray(puntos, float)) / .018)))
    d = unidad(np.gradient(q, axis=0))
    l = np.stack([-d[:, 1], d[:, 0]], 1)
    w = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, np.size(ancho)), np.atleast_1d(ancho)) if np.size(ancho) > 1 else np.full(len(q), float(ancho))
    i = [p.nombre for p in sobre.panos].index(pano)
    T = sobre.tri[sobre.isla[sobre.tri[:, 0]] == i]
    ar = N.Arbol(np.pad(sobre.st, ((0, 0), (0, 1))), T)
    nor = normales(sobre.P, sobre.une[sobre.tri], len(sobre.P))[sobre.une]
    P, C = [], []
    for u, sube in ((-.5, .0005), (-.48, 1), (-.25, 1.1), (0, 1.1), (.25, 1.1), (.48, 1), (.5, .0005)):
        x = q + l * (w * u)[:, None]
        k, pe = ar.cercanos(np.pad(x, ((0, 0), (0, 1))))
        base, m = np.einsum("ij,ijk->ik", pe, sobre.P[T[k]]), unidad(np.einsum("ij,ijk->ik", pe, nor[T[k]]))
        P.append(base + m * (grueso * sube)), C.append(base - m * .05)
    P = np.array(P)
    dd = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    if (dd * (P - np.array(C))).sum() < 0:
        P = P[:, ::-1]
    return F.grilla(nombre, P, pincel, False, (False, False), False, **{"dobladillo": 0, "suaviza": sobre.suaviza, "pesa": sobre.pesa} | mas)


def calabaza(campo, aro, d, pincel, pincel_tapon, grados=118, alto=.15, radio=.040, nombre="calabaza", **mas):
    """La calabaza de dos panzas con agua, colgada del cinto."""
    import fundas as F
    p, af, l = F.en_el_aro(aro, d, grados, radio * .95, -.030)
    z = -np.array([-.012, 0, .10, .25, .38, .46, .58, .76, .92, 1.0]) * alto
    r = np.array([.10, .16, .40, .60, .52, .42, .72, 1.0, .78, .06]) * radio
    v = A(0, 0, 1)
    ps = [F.secciones("panza", [p + v * q for q in z], [l] * 10, [af] * 10, [(x, x) for x in r], 11, pincel=pincel),
          F.secciones("tapon", [p + v * q for q in (.004, .008, .024, .027)], [l] * 4, [af] * 4, [(x, x) for x in (.006, .010, .009, .003)], 7, pincel=pincel_tapon)]
    return F.unir(nombre, ps, **{"entera": True} | mas)


def sombrero_conico(k, pincel, ala=.155, alto=.150, cae=.050, baja=.082, inclina=.22, nombre="sombrero", **mas):
    """El de paja de los campesinos chinos: un cono de lados casi derechos, echado un poco para atrás, que así deja ver la cara. ala: cuánto pasa de la cabeza; cae: cuánto baja el borde."""
    o = k.J["ojos"]
    aro = k.anillo(A(0, o[1] + .085, o[2] + baja), A(0, inclina, 1), (0, -1, 0), 36, k.tri("cabeza"), .012)
    c = aro.mean(0)
    e = unidad(A(0, inclina, 1))
    n = (aro - c)
    r = np.linalg.norm(n, axis=1, keepdims=True)
    P = []
    for f in (1.0, .985, .86, .70, .54, .38, .24, .12, .04, 0):
        R = f * (r.mean() * .5 + r * .5 + ala)
        P.append(c + n / r * R + e * (-cae + (alto + cae) * (1 - f) ** 1.04 + (.004 if f == .985 else 0)) + [0, 0, 1] * (.004 * f * np.sin(np.arange(36) / 36 * 2 * np.pi * 3 + 1))[:, None])
    return _malla(nombre, P, pincel, [c - e * .3] * len(P), libre=(True, False), **{"pesa": "cabeza", "dobladillo": .008, "grueso": .004} | mas)


def a_la_espalda(k, p, z=1.31, sale=.030, vuelca=12, nombre=None, encima_de=()):
    """Un sombrero ya hecho, echado a la espalda: cuelga de su cordón, con la copa para afuera."""
    c = p.P.mean(0) * [0, 1, 0] + [0, 0, p.P[:, 2].min()]
    q = p.P - c
    a = np.radians(90 + vuelca)                                                 # la copa, que miraba para arriba, queda mirando para atrás
    q = np.stack([q[:, 0], q[:, 1] * np.cos(a) + q[:, 2] * np.sin(a), -q[:, 1] * np.sin(a) + q[:, 2] * np.cos(a)], 1)
    q += [0, 0, z]
    campo = _con(k, encima_de)
    y = np.linspace(.40, .05, 71)
    libre = [campo.en(q + [0, v, 0])[0].min() > .004 for v in y]
    p.P = q + [0, y[max(0, (libre.index(False) if False in libre else 71) - 1)] + 0 * sale, 0]
    p.pesa, p.nombre = "pecho", nombre or p.nombre
    return p


def cordon_del_sombrero(k, sombrero, pincel, encima_de=(), radio=.0050, nombre="cordon", **mas):
    """De qué cuelga el sombrero que va a la espalda: el cordón cruza por delante del cuello, con su nudo, y por los dos hombros llega a la paja."""
    import fundas as F
    p = collar(k, pincel, atras=1.478, cae=.085, radio=radio, pico=1.5, abre=80, encima_de=encima_de, nombre="vuelta")
    lo = p.P[p.P[:, 1] < p.P[:, 1].min() + .02]
    f = lo[lo[:, 2].argmin()] + A(0, -radio * .6, 0)
    ps = [p, F.secciones("nudo", [f + A(0, 0, q) for q in (.012, .008, 0, -.008, -.012)], [A(1, 0, 0)] * 5, [A(0, 1, 0)] * 5, [(radio * q, radio * q) for q in (.6, 1.7, 2.0, 1.7, .6)], 7, pincel=pincel)]
    ps += [F.tubo(f"punta{s}", [f + A(s * (.003 + .010 * q), -.002 * q, -.010 - .050 * q) for q in np.linspace(0, 1, 4)], radio * .8, 6, pincel) for s in (-1, 1)]
    # y atrás, de la nuca al ala, tapado en parte por el sombrero
    q = sombrero.P
    ala = q[(q[:, 1] < np.percentile(q[:, 1], 45))]
    alto = ala[ala[:, 2].argmax()]
    for s in (-1, 1):
        a = p.P[np.argmin(np.linalg.norm(p.P - A(s * .055, .06, 1.49), axis=1))]
        b = np.array([s * .040, alto[1] + .004, alto[2] - .004])
        ps.append(F.tubo(f"tirante{s}", [a * (1 - t) + b * t + A(0, .010 * np.sin(np.pi * t), .004 * np.sin(np.pi * t)) for t in np.linspace(0, 1, 4)], radio, 6, pincel))
    return F.unir(nombre, ps, **{"pesa": "ropa", "suaviza": 2, "dobladillo": 0, "importa": .8, "clase": sombrero.clase, "niveles": 2} | mas)


def nudo(k, p, pincel, radio=.024, pesa="ropa", nombre="nudo", **mas):
    """El nudo de una manta en el hombro, con sus dos puntas: p, dónde está atado (en metros)."""
    import fundas as F
    p = np.asarray(p, float)
    x, y, z = A(1, 0, 0), A(0, 1, 0), A(0, 0, 1)
    ps = [F.secciones("bola", [p + z * q for q in (-.020, -.014, .0, .014, .020)], [x] * 5, [y] * 5, [(a * radio, b * radio) for a, b in ((.3, .2), (.9, .75), (1.1, .95), (.8, .7), (.2, .2))], 9, pincel=pincel)]
    for i, d in enumerate((A(-.35, -.75, -.6), A(-.75, -.15, -.6), )):
        d = unidad(d)
        t = np.linspace(0, 1, 5)
        c = p + d * (t * .085)[:, None] + A(0, 0, -.03) * (t ** 2)[:, None]
        ps.append(F.cinta(f"punta{i}", c, unidad(np.cross(d, np.cross(z, d))), np.array([.018, .034, .044, .050, .046]), .004, pincel))
    return F.unir(nombre, ps, **{"pesa": pesa, "suaviza": 1, "dobladillo": 0} | mas)


def canon_de_cabeza(k, pincel, perfil, baja=.075, inclina=.10, nombre="vincha", **mas):
    """Una banda ceñida a la cabeza por su perfil: lista de (altura desde el borde de abajo, a cuánto del cráneo). El pelo de los mayas levanta unos 14 mm."""
    o = k.J["ojos"]
    P = [k.anillo(A(0, o[1] + .085, o[2] + baja + z), A(0, -inclina, 1), (0, -1, 0), 40, k.tri("cabeza"), h) for z, h in perfil]
    return _malla(nombre, P, pincel, [p.mean(0) for p in P], **{"pesa": "cabeza", "dobladillo": .006, "grueso": .003, "importa": 1.2} | mas)


def talonera(k, pincel, zs=(.004, .030, .058, .086, .108), hueco=.0055, abre=62, nombre="talonera", **mas):
    """La chapa que abraza el talón en las sandalias de la lámina maya, abierta adelante."""
    import fundas as F
    ps = []
    for lado in "di":
        s = -1 if lado == "d" else 1
        tri = k.T[np.isin(k.region, ("pierna", "pie")) & (k.V[k.T][:, :, 0].mean(1) * s > 0)]
        t = k.J[f"tobillo_{lado}"]
        P, C = [], []
        for z in zs:
            r = k.anillo(A(t[0], t[1], max(z, .010)), (0, 0, 1), (0, -1, 0), 48, tri, hueco, cerca=.17)
            i = np.arange(-15, 16) % 48                                       # de atrás, 112 grados para cada lado
            c = r[i]
            tope = t[1] - .050 - .10 * (z < .05) * 0
            c = c.copy()
            c[:, 1] = np.maximum(c[:, 1], tope + .35 * z)
            c[:, 2] = z + .016 * np.clip((c[:, 1] - t[1]) / .05, 0, 1) * (z > .1)
            P.append(c), C.append(A(t[0], t[1], z))
        ps.append(_malla(f"talon_{lado}", P, pincel, C, False))
    return F.unir(nombre, ps, **{"suaviza": 1, "dobladillo": .006, "grueso": .003} | mas)


def lazo(aro, d, pincel, grados=180, ancho=.052, alto=.046, nombre="lazo", **mas):
    """El nudo de una faja de tela, de donde salen sus puntas (punta_de_cinto)."""
    import fundas as F
    p, af, l = F.en_el_aro(aro, d, grados, .010)
    v = A(0, 0, 1)
    ps = [F.secciones("nudo", [p + l * ancho * q for q in (-.5, -.42, -.15, .15, .42, .5)], [v] * 6, [af] * 6, [(alto * a, alto * b) for a, b in ((.12, .08), (.36, .24), (.50, .34), (.46, .33), (.34, .24), (.12, .08))], 9, pincel=pincel)]
    return F.unir(nombre, ps, **{"entera": True, "dobladillo": 0, "importa": .7} | mas)


# ---------------------------------------------------------------- los persas y los mogoles: turbante, aljaba, bandolera, sable y rodela
def turbante_plegado(k, pincel, alto=.105, panza=.034, hueco=.012, baja=.050, inclina=.12, pliegues=5, hondo=.007, sesgo=1.1, arco=0.0, tapa=True, n=56, nombre="turbante", **mas):
    """Un turbante de una sola pieza, así de lejos se achica sin deshacerse. Los pliegues suben de la frente a los costados y se cruzan en punta adelante.
    alto y panza: cuánto sube y cuánto sobresale de la cabeza; sesgo: cuántos pliegues trepa cada uno al dar la media vuelta; arco: cuánto se levanta el borde en medio de la frente, donde asoma el gorro de abajo; tapa=False: una vincha enrollada, con la coronilla a la vista."""
    o, m = k.J["ojos"], pliegues * 5 + 1
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    frente = np.abs(np.mod(th, 2 * np.pi) - np.pi) / np.pi                                    # 0 adelante, 1 atrás
    base = k.anillo(A(0, o[1] + .085, o[2] + baja), A(0, -inclina, 1), (0, -1, 0), n, k.tri("cabeza"), hueco)
    c = base.mean(0)
    af = unidad((base - c) * [1, 1, 0])
    pico = arco * np.exp(-(frente / .16) ** 2)
    P = []
    for u in np.linspace(0, 1, m):
        f = u * pliegues - sesgo * frente * (1 - .5 * u) + .10 * np.sin(3 * th)
        lomo = np.abs(np.sin(np.pi * f)) ** .5 * hondo * min(1, 6 * u + .25, 6 * (1 - u) + .25)
        q = panza * np.sin(np.pi * np.clip(u * 1.02 + .02, 0, 1)) ** .75 - (.022 * u ** 3 if tapa else 0)
        P.append(base + af * (q + lomo)[:, None] + [0, 0, 1] * (u * alto + pico * (1 - u) ** 2 + .006 * np.sin(np.pi * u) * np.sin(2 * th + .7))[:, None])
    if tapa:                                                                                   # la coronilla: la tela remetida, apenas hundida
        top = P[-1]
        ct = top.mean(0)
        P += [ct + (top - ct) * f + [0, 0, z] for f, z in ((.84, .013), (.62, .023), (.34, .029), (0, .030))]
    r = _malla(nombre, P, pincel, [p.mean(0) - [0, 0, .03 if i >= m - 1 else 0] for i, p in enumerate(P)], libre=(True, not tapa), **{"pesa": "cabeza", "dobladillo": 0, "grueso": .003, "importa": 1.8} | mas)
    # la pintura va al sesgo, como los pliegues (T.al_sesgo). El molde, derecho: inclinado, a la cámara lejana se perdía medio turbante
    r.pliegue = float(np.ptp(r.st[:, 1])) / (pliegues * (1.25 if tapa else 1))
    r.corre = lambda s, t, tt=r.vuelta[0], w=r.vuelta[1]: -sesgo * r.pliegue * np.clip(np.abs(s) / np.maximum(np.interp(t, tt, w) / 2, 1e-4), 0, 1)
    return r


def con_fondo(k, p, pincel, z=.865, hueco=.008, **mas):
    """Unas calzas o un pantalón, cerrados entre las dos piernas: al que cae de espaldas, visto desde los pies, si no se le ve por dentro la ropa hasta la faja."""
    import fundas as F
    aro = k.anillo(A(0, 0, z), (0, 0, 1), (0, -1, 0), 20, k.tri("cadera", "muslo"), hueco)
    f = F.grilla("fondo", np.array([aro.mean(0) + (aro - aro.mean(0)) * q - [0, 0, .03 * (1 - q)] for q in (0, .5, 1)]), pincel, True, (False, False), dobladillo=0)
    return F.unir(p.nombre, [p, f], **{q: getattr(p, q) for q in ("borra", "importa", "suaviza", "dobladillo", "grueso", "pesa")} | mas)


class SinMangas:
    """Una túnica ya caída, sin lo que se aparta del tronco: para apoyarle una faja o una bandolera cuando las mangas son anchas y cuelgan hasta la cintura."""
    def __init__(s, p, ancho=.215):
        V, T = p.cerrada()
        s._m = V, T[np.abs(V[T][:, :, 0]).max(1) < np.where(V[T][:, :, 2].mean(1) > .93, ancho, 9)]

    def cerrada(s):
        return s._m


def tahali(k, sobre, pincel, hombro="i", z_hombro=1.455, x_hombro=.095, z_cadera=1.03, x_cadera=.17, ancho=.034, separa=.004, grueso=.0045, nombre="tahali", **mas):
    """Una banda que cruza el pecho y la espalda, de un hombro ("d" o "i") a la cadera del otro lado, tirante sobre lo que tiene puesto (sobre: una prenda)."""
    import fundas as F
    s = 1 if hombro == "i" else -1
    a, b = A(s * x_hombro, 0, z_hombro), A(-s * x_cadera, 0, z_cadera)
    V, t = sobre.cerrada()
    m = V[t].mean(1)
    t = t[(m[:, 0] * -s < .205) & (m[:, 0] * s < .185) & (m[:, 2] > z_cadera - .12)]
    c = (a + b) / 2 + [0, k.J["cuello"][1], 0]
    e = unidad(np.cross(a - b, A(0, 1, 0)))
    aro = k.anillo(c, e if e[2] > 0 else -e, (0, -1, 0), 72, t, separa, V)
    af = unidad(aro - aro.mean(0))
    return F.cinta(nombre, aro, af, ancho, grueso, pincel, True, .2, **{"suaviza": 3} | mas)


def aljaba(k, pincel, pincel_metal, pincel_flecha, encima_de=(), arriba=(.150, 1.500), abajo=(-.105, .985), radio=.052, flechas=8, sale=.105, separa=.005, nombre="aljaba", **mas):
    """La aljaba grande de los persas, cruzada a la espalda: el cuerpo con sus zunchos, y las flechas que asoman por el hombro. arriba y abajo: (x, z) de la boca y del fondo. Dos prendas."""
    import fundas as F
    a, b = A(arriba[0], 0, arriba[1]), A(abajo[0], 0, abajo[1])
    L = np.linalg.norm(a - b)
    e, y = (a - b) / L, A(0, 1, 0)
    x = np.cross(y, e)
    r = lambda q: radio * np.interp(q, (0, .15, 1), (.74, .84, 1.0))
    z = np.array([0, .004, .05, .15, .35, .55, .75, .95, 1.0])
    cu = F.secciones("cuerpo", [b + e * q * L for q in z], [x] * 9, [y] * 9, [(r(q) * f, r(q) * f * .86) for q, f in zip(z, (.10, .92, 1, 1, 1, 1, 1, 1, 1))], 16, 2.2, pincel)
    fondo = F.secciones("hondo", [a - e * .012, a - e * .013], [x] * 2, [y] * 2, [(radio * .97, radio * .83), (.001, .001)], 16, 2.2, pincel_metal)
    zu = [F.secciones(f"zuncho{i}", [b + e * (q * L + d) for d in (-.014, -.012, .012, .014)], [x] * 4, [y] * 4, [(r(q) + g, r(q) * .86 + g) for g in (-.001, .0045, .0045, -.001)], 16, 2.2, pincel_metal) for i, q in enumerate((.045, .34, .66, .975))]
    rng, fl = np.random.default_rng(5), []
    for i in range(flechas):
        g = 2.4 * i
        p = a + (x * np.cos(g) + y * np.sin(g) * .82) * radio * .70 * np.sqrt((i + .4) / flechas)
        h, u = sale * rng.uniform(.78, 1.12), unidad(x * np.cos(g * 1.7) + y * np.sin(g * 1.7))
        v = np.cross(e, u)
        q = ((-.10, .0036, .0036), (h - .078, .0036, .0036), (h - .066, .0150, .0050), (h - .012, .0165, .0055), (h - .004, .0050, .0050), (h + .006, .0010, .0010))
        fl.append(F.secciones(f"flecha{i}", [p + e * w for w, _, _ in q], [u] * 6, [v] * 6, [(m, n) for _, m, n in q], 6, 1.4, pincel_flecha))
    ps = [F.unir(nombre, [cu, fondo] + zu, **{"pesa": "pecho", "dobladillo": 0, "importa": 1.3} | mas), F.unir(nombre + "_flechas", fl, **{"pesa": "pecho", "dobladillo": 0, "importa": .9} | mas)]
    campo, Q = _con(k, encima_de), ps[0].P
    vs = np.linspace(.40, .04, 91)
    libre = [campo.en(Q + [0, v, 0])[0].min() > separa for v in vs]
    v = vs[max(0, (libre.index(False) if False in libre else 91) - 1)]
    for p in ps:
        p.P = p.P + [0, v, 0]
    return ps


def _curva_de_sable(t, largo_, curva):
    """El lomo del sable: sale derecho del puño y se va doblando. Devuelve corrimiento y altura."""
    return curva * t ** 2.1, largo_ * (t - .045 * t ** 3)


def sable(pincel_hoja, pincel_guarda, pincel_mango, largo_=.84, ancho=.046, curva=.20, filo=1, nombre="espada", o=None, eje=None, plano=None, hoja=True, aro=True, **mas):
    """El talwar de la India: hoja curva que se ensancha antes de la punta, cruz corta, guardamano y pomo de disco. filo: 1 o -1, para qué lado (de `plano`) va el filo, que es el de afuera de la curva.
    Con hoja=False es sólo el puño, para el que está en la vaina."""
    import fundas as F
    o = _origen("espada") if o is None else o
    e = A(0, 0, 1) if eje is None else unidad(eje)
    x = (A(1, 0, 0) if plano is None else unidad(plano - e * np.dot(plano, e))) * filo
    y = np.cross(e, x)
    pt = lambda *z: [o + e * q for q in z]
    ps = []
    if hoja:
        t = np.linspace(0, 1, 13)
        dx, dz = _curva_de_sable(t, largo_, -curva)                          # la punta se va para atrás: el filo es la panza
        c = o + e * (.048 + dz)[:, None] + x * dx[:, None]
        d = unidad(np.gradient(c, axis=0))
        l = np.array([unidad(x - q * np.dot(x, q)) for q in d])
        w = np.interp(t, (0, .10, .55, .74, .88, .96, 1), (.86, .84, .90, 1.06, .80, .36, .015)) * ancho / 2
        ps.append(F.secciones("hoja", list(c), list(l), [y] * 13, [(a, .0042 * min(1, a / .010) + .0005) for a in w], 12, 1.3, pincel_hoja))
    g = np.array([-.060, -.056, -.03, 0, .03, .056, .060])
    ps.append(F.secciones("guarda", [o + x * q + e * .048 for q in g], [e] * 7, [y] * 7, [(a, b) for a, b in ((.003, .003), (.0115, .0105), (.0085, .0095), (.0150, .0125), (.0085, .0095), (.0115, .0105), (.003, .003))], 10, 2.2, pincel_guarda))
    ps.append(F.secciones("mango", pt(-.052, -.03, 0, .03, .045), [x] * 5, [y] * 5, [(.0110, .010), (.0140, .012), (.0165, .0135), (.0140, .012), (.0120, .011)], 10, 2.0, pincel_mango))
    ps.append(F.secciones("pomo", pt(-.080, -.076, -.066, -.060, -.056, -.050), [x] * 6, [y] * 6, [(.002, .002), (.008, .008), (.012, .012), (.031, .029), (.031, .029), (.010, .010)], 14, 2.0, pincel_guarda))
    if aro:                                                                  # el guardamano, por delante de los nudillos
        t = np.linspace(0, 1, 11)
        ps.append(F.tubo("aro", np.array([o + x * (.054 + .022 * np.sin(np.pi * q) - .026 * q * q) + e * (.044 - .104 * q) for q in t]), .0052 + .0022 * np.sin(np.pi * t), 7, pincel_guarda, False, y, 1.3))
    return F.unir(nombre, ps, **{"pesa": "espada", "dobladillo": 0, "importa": 1.6} | mas)


def puno_de_sable(pincel_guarda, pincel_mango, nombre="puno", **mas):
    """El puño del sable cuando está guardado: el juego muestra éste o el de la mano."""
    import esqueleto as E
    from medidas import METRO
    e = E.VAINA_DIR
    return sable(None, pincel_guarda, pincel_mango, o=E.VAINA * METRO - e * .064, eje=-e, plano=A(0, -1, 0), hoja=False, nombre=nombre, **{"pesa": "vaina_mango", "importa": 1.0} | mas)


def vaina_de_sable(pincel, pincel_metal, largo_=.84, ancho=.052, curva=.20, nombre="vaina", **mas):
    """La del sable, colgada a la izquierda con la panza para abajo: la punta sube hacia atrás."""
    import esqueleto as E
    import fundas as F
    from medidas import METRO
    o, e = E.VAINA * METRO, E.VAINA_DIR
    x = unidad(A(0, 1, 0) - e * e[1])
    y = np.cross(e, x)

    def tramo(n, t, w, g, pin, nombre_):
        dx, dz = _curva_de_sable(np.asarray(t, float), largo_, curva)
        s = np.sign(np.asarray(t, float))
        c = o + e * np.where(s < 0, np.asarray(t) * largo_, dz)[:, None] + x * np.where(s < 0, 0, dx)[:, None]
        d = unidad(np.gradient(c, axis=0))
        return F.secciones(nombre_, list(c), [unidad(x - q * np.dot(x, q)) for q in d], [y] * len(c), [(a * ancho / 2 + g, a * ancho / 2 * .36 + .002 + g) for a in w], n, 2.3, pin)
    t = np.abs(np.linspace(0, 1, 11))
    ps = [tramo(12, t, np.interp(t, (0, .7, .93, 1), (1, .98, .74, .10)), 0, pincel, "cuerpo"), tramo(12, (.86, .865, .93, .99, 1.012), (.80, .84, .74, .30, .03), .002, pincel_metal, "contera"),
          tramo(12, (.0, .003, .050, .053), (.98, 1, 1, .98), .0028, pincel_metal, "boca"), tramo(12, (.24, .243, .275, .278), (.98, 1, 1, .98), .0028, pincel_metal, "abrazadera")]
    return F.unir(nombre, ps, **{"pesa": "vaina", "dobladillo": 0} | mas)


def contorno_de_rodela(r=.27, n=44):
    """El contorno de una rodela, con la punta de abajo en z = 0."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([r * np.cos(a), r + r * np.sin(a)], 1)


def bochas(pincel, radio_escudo=.27, cuantas=6, a=.150, radio=.026, sale=.020, curva=(.80, .13), fondo=.052, agarre=None, nombre="bochas", **mas):
    """Las bochas de metal de una rodela, a la distancia `a` del centro. Los demás números, los mismos del escudo."""
    import fundas as F
    o, ag, ps = _origen("escudo"), radio_escudo if agarre is None else agarre, []
    for i in range(cuantas):
        g = 2 * np.pi * (i + .5) / cuantas
        x, z = a * np.sin(g), radio_escudo + a * np.cos(g)
        c = o + A(x, -fondo + x * x / (2 * curva[0]) + curva[1] * (z - ag) ** 2, z - ag)
        n = unidad(A(x / curva[0], -1, 2 * curva[1] * (z - ag)))
        u = unidad(np.cross(n, A(0, 0, 1)))
        ps.append(F.secciones(f"bocha{i}", [c + n * q for q in (-.002, .003, .004, .012, .018, sale)], [u] * 6, [np.cross(n, u)] * 6, [(radio * f,) * 2 for f in (1.18, 1.18, .96, .80, .45, .02)], 12, 2, pincel))
    return F.unir(nombre, ps, **{"pesa": "escudo", "dobladillo": 0, "importa": .9, "niveles": 2} | mas)


# ---------------------------------------------------------------- el caballero de la lámina normanda
def yelmo_visera(k, pincel, pincel_visera, pincel_borde, hueco=.020, abre=54, nombre="yelmo"):
    """El de la lámina de 1997: casquete redondo que baja por las sienes y la nuca, barbote que tapa la mandíbula y el cuello, y la visera levantada sobre la frente.
    abre: hasta cuántos grados del medio de la cara queda abierto. Devuelve el yelmo, la visera levantada, la misma baja (la del ícono, para que la lleven algunos) y los bordes con los pernos, que de lejos no van."""
    import fundas as F
    o, cu = k.J["ojos"], k.J["cuello"]
    y0 = o[1] + .085                                                              # el eje de la cabeza
    n = 60
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)                             # 0 atrás; crece por su derecha; pi, adelante
    d = np.stack([-np.sin(th), np.cos(th), 0 * th], 1)
    ade = np.abs((np.degrees(th) + 180) % 360 - 180)                              # 180 adelante
    cara = suave(180 - abre - 7, 180 - abre + 7, ade)                     # 1 en la abertura
    alto = o[2] + .052
    tri = k.tri("cabeza", "cuello")
    zs = np.linspace(cu[2] - .026, alto, 13)
    R = []
    for z in zs:                                                                  # el contorno tirante a cada altura, medido desde el mismo eje
        a = k.anillo(A(0, y0, z), (0, 0, 1), (0, -1, 0), 120, tri, hueco) - A(0, y0, z)
        g = np.arctan2(-a[:, 0], a[:, 1]) % (2 * np.pi)
        j = np.argsort(g)
        R.append(np.interp(th, g[j], np.linalg.norm(a[j, :2], axis=1), period=2 * np.pi))
    R = np.array(R)
    for _ in range(6):                                                            # chapa: sin los huecos del cuello ni de las orejas
        R[1:-1] = np.maximum(R[1:-1], (R[:-2] + R[2:]) / 2)
        R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
    R[0] += .016
    R[1] += .006
    radio = lambda z: np.array([np.interp(z_, zs, R[:, i]) for i, z_ in enumerate(np.broadcast_to(z, (n,)))])
    punto = lambda z, mas=0.0: A(0, y0, 0) + d * (radio(z) + mas)[:, None] + A(0, 0, 1) * np.broadcast_to(z, (n,))[:, None]
    # el barbote: por delante llega debajo de la boca y sale un poco, como un pico de jarra
    boca = o[2] - .079
    tope = alto * (1 - cara) + boca * cara
    pico = .010 * suave(180 - abre + 4, 180, ade)
    abajo = np.array([punto(zs[0] + (tope - zs[0]) * u, pico * suave(.35, 1, u)) for u in np.linspace(0, 1, 13)])
    # el casquete
    aro = punto(alto)
    perfil = np.array(((1.0, 0), (1.018, .034), (.985, .072), (.885, .106), (.70, .132), (.45, .149), (.20, .157), (0, .159)))
    casq = np.array([A(0, y0, 0) + (aro - A(0, y0, 0)) * [f, f, 0] + A(0, .010 * z / .15, alto + z) for f, z in perfil])
    casq[0] = casq[0] - d * .0006
    c0 = [A(0, y0, q[:, 2].mean()) for q in abajo]
    duro = {"pesa": "cabeza", "dobladillo": .006, "grueso": .003}
    ps = [_malla("barbote", abajo, pincel, c0, libre=(True, True), dobladillo=.006, grueso=.003), _malla("casquete", casq, pincel, [A(0, y0, alto + .06)] * len(casq), libre=(True, False), dobladillo=.004)]
    p = F.unir(nombre, ps, **duro | {"importa": 2.0})
    # la visera, apoyada en el casquete: una tajada que va de sien a sien y se junta en los pernos
    from superficies import pchip
    af = np.radians(np.linspace(-86, 86, 31))                                     # 0 adelante; positivo, su izquierda
    dv = np.stack([np.sin(af), -np.cos(af)], 1)
    rf = np.interp(np.pi + af, th, radio(alto), period=2 * np.pi)
    co = np.clip(np.cos(af), 0, 1) ** .62
    filas = []
    for u in np.linspace(0, 1, 10):
        h = .008 + ((-.004 + .118 * u) - .008 + .030 * (u - .5) * (1 - co)) * co + .034 * (u - .5) * (1 - co)
        f = pchip(perfil[:, 1], perfil[:, 0], np.clip(h, 0, .158))
        sale = .0065 + co * (.040 * (1 - u) ** 1.8 + .010 * np.sin(np.pi * u))
        filas.append(np.stack([dv[:, 0] * (rf * f + sale), y0 + .010 * h / .15 + dv[:, 1] * (rf * f + sale), alto + h + .004 * co * (1 - u)], 1))
    vis = _malla("visera", np.array(filas), pincel_visera, [A(0, y0, q[:, 2].mean() - .03) for q in filas], False, **duro | {"importa": 2.2, "dobladillo": .007, "grueso": .0035})
    # la misma, baja: tapa la cara, y las ranuras quedan a la altura de los ojos
    baja = []
    for u in np.linspace(0, 1, 11):
        z = alto + .008 + .034 * (u - .5) + ((boca - .014) * (1 - u) + (alto + .016) * u - alto - .008 - .034 * (u - .5)) * co
        r = np.array([np.interp(q, zs, [np.interp(np.pi + a, th, f, period=2 * np.pi) for f in R]) for q, a in zip(z, af)])
        r = r * pchip(perfil[:, 1], perfil[:, 0], np.clip(z - alto, 0, .158)) + .0065 + co * (.006 + .017 * np.sin(np.pi * np.clip(u * 1.1, 0, 1)) + .010 * np.cos(af) ** 6)
        baja.append(np.stack([dv[:, 0] * r, y0 + dv[:, 1] * r, z], 1))
    cerrada = _malla("visera_baja", np.array(baja), pincel_visera, [A(0, y0, q[:, 2].mean()) for q in baja], False, **duro | {"importa": 2.2, "dobladillo": .007, "grueso": .0035})
    ps = []
    for i in (0, -1):                                                             # los pernos de la visera
        q = np.array(filas)[4:6, i].mean(0)
        e = unidad(A(np.sign(q[0]), -.12, 0))
        a, b = unidad(np.cross(e, A(0, 0, 1))), A(0, 0, 1)
        ps.append(F.secciones(f"perno{i}", [q + e * x for x in (-.004, .004, .008, .0105)], [a] * 4, [b] * 4, [(r, r) for r in (.0165, .0165, .0125, .002)], 12, pincel=pincel_borde))
    # el canto de la abertura, doblado hacia afuera
    ii = np.nonzero(cara > .02)[0]
    ii = np.arange(ii.min() - 1, ii.max() + 2)
    ps.append(F.cinta("canto", abajo[-1][ii] + d[ii] * .0015 - [0, 0, .004], d[ii], .011, .0045, pincel_borde))
    return p, vis, cerrada, F.unir(nombre + "_bordes", ps, **duro | {"dobladillo": 0, "importa": .8, "niveles": 2})


def rodilleras(k, pincel, sobre, nombre="rodillera"):
    """Una chapa abombada por rodilla, abierta atrás; arriba termina en punta hacia afuera. Cada una va de una pieza, a medio camino entre el muslo y la canilla."""
    r = []
    for lado in "di":
        z0 = k.J[f"rodilla_{lado}"][2]
        a = np.radians(np.linspace(-112, 112, 23))
        filas, cen = [], []
        for u in np.linspace(0, 1, 9):
            z = z0 - .058 + .124 * u
            aro = _aros_de_pierna(k, lado, [z], 48, .010, sobre)[0]
            c = aro.mean(0)
            g = np.arctan2(-(aro - c)[:, 0], (aro - c)[:, 1]) % (2 * np.pi)
            j = np.argsort(g)
            ra = np.interp(np.pi + a, g[j], np.linalg.norm((aro - c)[j], axis=1), period=2 * np.pi)
            co = np.clip(np.cos(a * .82), 0, 1)
            ra = ra + co * (.030 * np.sin(np.pi * np.clip(u * 1.15, 0, 1)) ** .8 + .017 * suave(.72, 1, u)) + .002
            filas.append(np.stack([c[0] + np.sin(a) * ra, c[1] - np.cos(a) * ra, z + (.030 * suave(.4, 1, u) - .012 * suave(.4, 0, u)) * co ** 2], 1))
            cen.append(c)
        r.append(_malla(f"{nombre}_{lado}", np.array(filas), pincel, cen, False, entera=True, dobladillo=.008, grueso=.0035, importa=1.6))
    return r


def tarja(alto=.86, ancho=.50):
    """El contorno del escudo del original: canto de arriba apenas curvo, costados derechos y el fondo redondo, con la punta de abajo en z = 0."""
    r = ancho / 2
    x = np.linspace(1, -1, 17)
    arriba = np.stack([r * x, alto - .045 * x ** 2], 1)
    z1 = alto * .40
    y = np.linspace(0, np.pi / 2, 15)
    izq = np.concatenate([np.stack([-r * np.ones(5), np.linspace(alto - .045, z1, 6)[1:]], 1), np.stack([-r * np.cos(y) ** .80, z1 * (1 - np.sin(y))], 1)[1:-1]])
    return np.concatenate([arriba, izq, [[0, 0]], izq[::-1] * [-1, 1]])


# ================================================================ lo que pidieron los griegos y los vikingos (G-78, 27-12)
def recortar(p, f):
    """Corta una prenda ya armada por donde f vale 0 y deja lo positivo: f, un número por punto (de p.P). El borde sale parejo, no en dientes, y lleva su canto. Sirve para las aberturas
    de un casco, una sisa o un ruedo con forma."""
    f = np.asarray(f, float).copy()
    f[np.abs(f) < 1e-5] = 1e-5
    f = f[p.une]
    st, P, isla, une, tri = list(p.st), list(p.P), list(p.isla), list(p.une), []
    nuevos, juntos = {}, {}

    def corte(i, j):
        i, j = min(i, j), max(i, j)
        if (i, j) not in nuevos:
            t = f[i] / (f[i] - f[j])
            nuevos[i, j] = len(st)
            st.append(p.st[i] * (1 - t) + p.st[j] * t), P.append(p.P[i] * (1 - t) + p.P[j] * t), isla.append(p.isla[i])
            une.append(juntos.setdefault((min(p.une[i], p.une[j]), max(p.une[i], p.une[j])), nuevos[i, j]))
        return nuevos[i, j]
    for t in p.tri:
        n = int((f[t] > 0).sum())
        if n == 3:
            tri.append(tuple(t))
        elif n:
            a, b, c = np.roll(t, -int(np.nonzero((f[t] > 0) == (n == 1))[0][0]))        # el que está solo, primero
            ab, ac = corte(a, b), corte(a, c)
            tri += [(a, ab, ac)] if n == 1 else [(ab, b, c), (ab, c, ac)]
    p.st, p.P, p.isla, p.une, p.tri = np.array(st), np.array(P), np.array(isla), np.array(une), np.array(tri, int)
    p.costura = np.zeros((0, 2), int)
    return _bordes(p)


def _bordes(p):
    """Vuelve a buscar los bordes libres: los lados que son de un solo triángulo."""
    l = np.concatenate([p.tri[:, [0, 1]], p.tri[:, [1, 2]], p.tri[:, [2, 0]]])
    u = np.sort(p.une[l], 1)
    _, inv, cu = np.unique(u, axis=0, return_inverse=True, return_counts=True)
    p.libre = l[(cu[inv.ravel()] == 1) & (u[:, 0] != u[:, 1])]
    return p


def corto(k, pincel, abajo=.735, nombre="corto", **mas):
    """El taparrabo ceñido, con su fondo, que va debajo de cualquier pollera corta: al caer o al dar un paso largo no se ve un hueco."""
    import fundas as F
    p = calzas(k, pincel, abajo=abajo, arriba=.985, hueco=.006, ancho=1.04, arruga=1.0, peso=.8, dobla=1e-4, nombre="piernas", borra=())
    aro = k.anillo(A(0, 0, .865), (0, 0, 1), (0, -1, 0), 20, k.tri("cadera", "muslo"), .004)
    fondo = F.grilla("fondo", np.array([aro.mean(0) + (aro - aro.mean(0)) * f - [0, 0, .03 * (1 - f)] for f in (0, .5, 1)]), pincel, True, (False, False), dobladillo=0)
    return F.unir(nombre, [p, fondo], **{"borra": (), "importa": .5} | mas)


def musculos(p, atras=False):
    """La musculatura de una coraza de bronce, de -1 (surco) a 1 (lomo), en un punto del pecho o de la espalda. La usan la chapa, para la forma, y T.bronce_musculoso, para el dibujo."""
    x, z = np.abs(p[..., 0]), p[..., 2]
    g = lambda d, a: np.exp(-(d / a) ** 2)
    chapa = lambda cx, cz, rx, rz, e=2.6, b=.30: suave(1 + b, 1 - b, (np.abs((x - cx) / rx) ** e + np.abs((z - cz) / rz) ** e) ** (1 / e))
    if atras:
        return .55 * chapa(.080, 1.335, .062, .080, 2.0, .5) + .40 * chapa(.055, 1.12, .042, .11, 2.2, .5) - .55 * g(x, .021) * suave(1.02, 1.08, z) * suave(1.44, 1.36, z)
    pecho = chapa(.074, 1.292, .070, .062, 2.7, .22)
    h = 1.0 * pecho
    h = h - .55 * g(x, .008) * suave(1.045, 1.07, z) * suave(1.23, 1.19, z)                              # la línea del medio
    for cz, r in ((1.186, .021), (1.137, .021), (1.088, .022)):                                             # los cuadros del vientre
        h = h + .50 * chapa(.032, cz, .027, r, 3.0, .28)
    arco = 1.222 - 1.05 * np.clip(x - .012, 0, None) ** 1.25                                              # el arco de las costillas
    h = h - .60 * g(z - arco, .010) * suave(.050, .066, x) * suave(.135, .115, x)
    h = h + .35 * chapa(.118, 1.12, .036, .060, 2.2, .45)
    v = 1.005 + 1.15 * np.clip(x - .055, 0, None)                                                         # la ingle, en punta
    return h - .55 * g(z - v, .009) * suave(.045, .06, x) * suave(.14, .12, x)


def coraza_de_chapa(k, pincel, hueco=.016, abajo=(.985, 1.012), escote=(.083, 1.418, 1.468), sisa=(.166, .30), relieve=.0075, encima_de=(), nombre="coraza", **mas):
    """Coraza de una pieza que copia el torso, con sus músculos: la de bronce de los griegos. abajo: a qué altura termina adelante y a los costados. escote: radio, y altura adelante y atrás.
    sisa: a cuánto del medio se corta en el hombro, y cuánto se inclina el corte. relieve: hondura de los músculos (0, lisa)."""
    from entrega import normales
    m = k.V[k.T].mean(1)
    T = k.T[np.isin(k.region, ("torso", "cadera", "brazo", "cuello", "muslo")) & (m[:, 2] > .86) & (m[:, 2] < 1.56) & (np.abs(m[:, 0]) < .27)]
    us, inv = np.unique(T, return_inverse=True)
    T, V = inv.reshape(-1, 3), k.V[us].copy()
    e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    d = np.concatenate([e, e[:, ::-1]])
    n = np.maximum(np.bincount(d[:, 0], minlength=len(V)), 1)[:, None]
    alisa = lambda X: .5 * X + .5 * np.stack([np.bincount(d[:, 0], X[d[:, 1], j], len(X)) for j in range(X.shape[1])], 1) / n
    V = V + normales(V, T) * hueco
    campo = _con(k, encima_de)
    for i in range(26):                                                           # chapa: no copia lo chico, y no se hunde en lo que tiene abajo
        V = alisa(V)
        if i % 2:
            q, g = k.campo().en(V)
            V = V + g * np.clip(hueco * .92 - q, 0, .02)[:, None]
    if encima_de:
        for i in range(6):
            q, g = campo.en(V)
            V = alisa(V + g * np.clip(.006 - q, 0, .012)[:, None])
    yc = (V[:, 1].min() + V[:, 1].max()) / 2
    Nn = normales(V, T)
    frente = Nn[:, 1] < 0
    if relieve:
        mu = np.where(frente, musculos(V), musculos(V, True)) * suave(.15, .5, np.abs(Nn[:, 1]))
        V = V + Nn * (relieve * mu)[:, None]
    # dos paños, adelante y atrás, unidos en los costados y los hombros
    atras = Nn[T].mean(1)[:, 1] > 0
    p = Prenda(nombre, [Pano("adelante", {}, [], None, pincel, 1.0), Pano("atras", {}, [], None, pincel, .8)], (), pincel, **{"suaviza": 6, "dobladillo": .008, "grueso": .005, "importa": 1.5, "borra": ("torso",)} | mas)
    st, P, isla, tri, une, n0 = [], [], [], [], [], 0
    primero = np.full(len(V), -1)
    y0, y1 = V[:, 1].min(), V[:, 1].max()
    for i, q in enumerate((~atras, atras)):
        u, t = np.unique(T[q], return_inverse=True)
        s = 1 if i == 0 else -1
        x, y, z = V[u].T
        hondo = (y - y0) if i == 0 else (y1 - y)
        w = suave(1.42, 1.33, z)                                                  # abajo, lo hondo se abre a los costados; en el hombro, para arriba
        st.append(np.stack([s * (x + np.sign(x) * .75 * hondo * w * suave(.05, .13, np.abs(x))), z + .85 * hondo * (1 - w)], 1))
        t = t.reshape(-1, 3) + n0
        P.append(V[u]), isla.append(np.full(len(u), i)), tri.append(t)
        une.append(np.where(primero[u] >= 0, primero[u], np.arange(len(u)) + n0))
        primero[u] = np.where(primero[u] >= 0, primero[u], np.arange(len(u)) + n0)
        n0 += len(u)
    p.st, p.P, p.isla, p.tri, p.une = np.concatenate(st), np.concatenate(P), np.concatenate(isla), np.concatenate(tri), np.concatenate(une)
    p.paso, p.donde, p.vuelta, p.costura = .012, {}, None, np.zeros((0, 2), int)
    x, y, z = p.P.T
    cy = k.J["cuello"][1] + .012
    at = suave(-.07, .07, y - cy)
    recortar(p, z - (abajo[0] + (abajo[1] - abajo[0]) * suave(.03, .15, np.abs(x))))
    x, y, z = p.P.T
    hx = k.J["hombro_i"]
    recortar(p, -((np.abs(x) - sisa[0]) * np.sqrt(1 - sisa[1] ** 2) + (z - hx[2]) * sisa[1]))
    x, y, z = p.P.T
    at = suave(-.07, .07, y - cy)
    recortar(p, np.maximum(np.hypot(x, (y - cy) * .92) - escote[0], (escote[1] + (escote[2] - escote[1]) * at) - z))
    # sin lo suelto que haya quedado de los brazos o las piernas
    padre = {}

    def raiz(i):
        while padre.setdefault(i, i) != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    for a, b, c in p.une[p.tri]:
        for q in (b, c):
            padre[raiz(int(q))] = raiz(int(a))
    r = np.array([raiz(int(a)) for a in p.une[p.tri[:, 0]]])
    v, cu = np.unique(r, return_counts=True)
    p.tri = p.tri[r == v[cu.argmax()]]
    return _bordes(p)


def _contorno_de_cabeza(k, zs, hueco, n=72, regiones=("cabeza", "cuello")):
    """A cada altura, a cuánto del eje de la cabeza pasa una chapa que la rodea: (y del eje, ángulos, direcciones, radios). El ángulo 0 es atrás y crece por su derecha; pi, adelante."""
    y0 = k.J["ojos"][1] + .085
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.stack([-np.sin(th), np.cos(th), 0 * th], 1)
    R, tri = [], k.tri(*regiones)
    for z in zs:
        a = k.anillo(A(0, y0, z), (0, 0, 1), (0, -1, 0), 120, tri, hueco) - A(0, y0, z)
        g = np.arctan2(-a[:, 0], a[:, 1]) % (2 * np.pi)
        j = np.argsort(g)
        R.append(np.interp(th, g[j], np.linalg.norm(a[j, :2], axis=1), period=2 * np.pi))
    R = np.array(R)
    for _ in range(6):
        R[1:-1] = np.maximum(R[1:-1], (R[:-2] + R[2:]) / 2)
        R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
    return y0, th, d, R


def copa_de_casco(k, y0, borde, aro, th, hueco, grados=(7, 19, 32, 45, 57, 68, 78, 86, 90)):
    """La copa de un casco de chapa: el cráneo de esa persona y `hueco` más, que es el forro y el metal; ni domo ni aire. Una fila por cada altura en grados, vista desde el medio de la cabeza; la
    última, la cima. aro: la fila de donde sale, a la altura `borde`."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    arbol = BVHTree.FromPolygons(k.V.tolist(), k.tri("cabeza").tolist())
    c, d = A(0, y0, borde), np.stack([-np.sin(th), np.cos(th), 0 * th], 1)
    g = np.radians(np.arange(0, 91, 5))
    r = np.array([[.40 - arbol.ray_cast(Vector(c + .40 * q), Vector(-q))[3] for q in d * np.cos(a) + A(0, 0, np.sin(a))] for a in g]) + hueco
    r[-1] = r[-1].mean()
    for _ in range(4):                                                             # pareja, como la deja el martillo, y sin entrar en los huecos
        r[1:-1] = np.maximum(r[1:-1], (r[:-2] + r[2:]) / 2)
        r = (np.roll(r, 1, 1) + 2 * r + np.roll(r, -1, 1)) / 4
    r = r + (np.linalg.norm(aro - c, axis=1) - r[0]) * (1 - suave(0, 40, np.degrees(g)))[:, None]      # nace de lo de abajo sin escalón
    filas = []
    for a in np.radians(grados):
        q = np.array([np.interp(a, g, x) for x in r.T])
        filas.append(c + (d * np.cos(a) + A(0, 0, np.sin(a))) * q[:, None])
    return np.array(filas)


def sin_orejas(R, zs, th, desde):
    """Los radios de _contorno_de_cabeza, sin el bulto de las orejas: en los costados, abajo de la altura `desde`, no más ancho que ahí."""
    a = np.degrees(np.arccos(np.clip(-np.cos(th), -1, 1)))                         # 0 adelante, 180 atrás
    lado = suave(48, 62, a) * suave(152, 138, a)
    tope = R[np.abs(zs - desde).argmin()] + .001
    return R * (1 - lado) + np.minimum(R, tope) * lado


def casco_corintio(k, pincel, hueco=.017, abajo=(1.482, 1.505, 1.466), ranura=.0105, nombre="casco", **mas):
    """El casco griego de la lámina, un corintio: una sola chapa pegada a la cabeza, que baja por las mejillas y la nuca. Los ojos, almendrados; entre ellos, el nasal fino; y las dos carrilleras, que
    casi se juntan delante de la boca. hueco: del cráneo a la chapa. abajo: hasta dónde llega adelante, a los costados y en la nuca. ranura: medio ancho de la abertura de la boca."""
    o = k.J["ojos"]
    borde, n, m = o[2] + .040, 144, 52                                            # de ahí para arriba, la copa
    zs = np.linspace(min(abajo) - .004, borde, m)
    y0, th, d, R = _contorno_de_cabeza(k, zs, hueco, n)
    R = sin_orejas(R, zs, th, borde)
    a = np.degrees(np.arccos(np.clip(-np.cos(th), -1, 1)))                         # 0 adelante, 180 atrás
    u = ((zs - zs[0]) / (zs[-1] - zs[0]))[:, None]
    # no es una máscara de la cara: los costados bajan casi derechos, las carrilleras caen a plomo desde la boca, y la nuca entra apenas y se abre
    mejilla = R[np.abs(zs - o[2] + .072).argmin()]
    R = np.where(zs[:, None] < o[2] - .072, np.maximum(R, mejilla * (1 - .10 * (1 - u))), R)
    costado, nuca = R[-1] * np.interp(u, (0, .25, .55, 1), (.925, .885, .925, 1)), R[-1] * np.interp(u, (0, .12, .30, .50, .75, 1), (.99, .895, .845, .875, .96, 1))
    R = R * (1 - suave(35, 62, a)) + costado * suave(35, 62, a)
    R = R * (1 - suave(98, 150, a)) + nuca * suave(98, 150, a)
    for _ in range(5):
        R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
    R = R - .006 * ((1 - np.cos(th)) / 2) ** 6 * suave(1, .8, u) + .008 * (1 - u) ** 1.4 * np.exp(-((a - 28) / 20) ** 2)      # adelante, más pegado a la nariz; y las carrilleras salen un poco: la barba entra
    abajo_ = np.array([A(0, y0, z) + d * r[:, None] for z, r in zip(zs, R)])
    P = np.concatenate([abajo_, copa_de_casco(k, y0, borde, abajo_[-1], th, hueco)])
    c = [A(0, y0, q[:, 2].mean() - .02 * (i >= m)) for i, q in enumerate(P)]
    p = _malla(nombre, P, pincel, c, libre=(True, False), **{"pesa": "cabeza", "grueso": .0035, "dobladillo": .006, "importa": 2.2} | mas)
    x, y, z = np.abs(p.P[:, 0]), p.P[:, 1], p.P[:, 2] - o[2]
    e = (x - .0315) / .0270                                                       # el ojo: -1 en la punta de adentro, 1 en la de afuera, que va un poco más alta
    ojo = np.abs(z - .001 - .0035 * e) - .0170 * (1 - e * e)
    boca = np.where(z < 0, x - np.interp(z, (-.17, -.070, -.045, -.020, 0), (ranura * 1.25, ranura, ranura * 1.35, .0185, .0200)), 1.0)
    nasal = np.minimum(np.interp(z, (-.046, -.036, -.012, .010, .020), (.0065, .0095, .0070, .0085, .0120)) - x, z + .046)
    recortar(p, np.where(y < y0, np.maximum(np.minimum(ojo, boca), nasal), 1.0))
    x, y, z = p.P.T
    a = np.degrees(np.arctan2(np.abs(x), y0 - y))                                  # 0 adelante, 180 atrás
    recortar(p, z - np.interp(a, (0, 20, 45, 75, 100, 135, 180), (abajo[0], abajo[0] + .002, abajo[1] - .008, abajo[1], abajo[1] - .004, (abajo[1] + abajo[2]) / 2, abajo[2])))
    p.cima = [P[i, j] for j, i0 in ((n // 2, range(m, m + 9)), (0, range(m + 7, m - 1, -1))) for i in i0]      # de la frente a la nuca, por el medio: por ahí va la cimera
    p.eje, p.borde_ = A(0, y0, borde), borde
    return p


def cimera(k, pincel, pincel_base, cima, eje, alto=(.075, .115, .105, .075), ancho=.017, desde=.10, cola=.17, pie=.012, traves=False, nombre="cimera", **mas):
    """La crin de un casco, de la frente a la nuca, sobre un lomo de metal. cima y eje: los que deja el casco (p.cima, p.eje). alto: largo del pelo adelante, arriba, atrás y en la punta.
    desde: en qué parte de la copa arranca; cola: cuánto sigue colgando en la nuca. traves: de oreja a oreja, la de los que mandan. Devuelve la crin y su base."""
    import fundas as F
    c = repartir(np.asarray(cima, float), 60)
    c = c[int(60 * desde):]
    fin = c[-1]
    baja = np.array([fin + A(0, .055 * suave(0, 1, q) + .02 * q, -cola * q) for q in np.linspace(.12, 1, 9)]) if cola else np.zeros((0, 3))
    s = repartir(np.concatenate([c, baja]), 26)
    t = unidad(np.gradient(s, axis=0))
    af = np.stack([0 * t[:, 0], -t[:, 2], t[:, 1]], 1)
    af *= np.sign((af * (s - eje)).sum(1))[:, None]
    for _ in range(3):
        af[1:-1] = unidad(af[1:-1] * 2 + af[:-2] + af[2:])
    u = np.linspace(0, 1, len(s))
    H = np.interp(u, (0, .30, .62, 1), alto) * (1 + .035 * np.sin(np.arange(len(s)) * 2.4)) * np.sqrt(np.clip(np.minimum(u / .05, (1 - u) / .06) + .10, 0, 1))
    x = np.broadcast_to(A(1, 0, 0), s.shape)
    # se abre hacia arriba, como un cepillo
    P, per = [], ((-.70, 0), (-.85, .35), (-1.05, .75), (-.85, .96), (0, 1.0), (.85, .96), (1.05, .75), (.85, .35), (.70, 0))
    for i in range(len(s)):
        P.append([s[i] + x[i] * ancho * a + af[i] * (pie + H[i] * b) for a, b in per])
    P = np.array(P)
    P = np.concatenate([P[:1].mean(1, keepdims=True).repeat(len(per), 1), P, P[-1:].mean(1, keepdims=True).repeat(len(per), 1)])
    cen = [q.mean(0) for q in P]
    crin = _malla(nombre, P, pincel, cen, True, (False, False), **{"pesa": "cabeza", "dobladillo": 0, "importa": 1.7} | mas)
    m = c[::3]
    base = F.tubo(nombre + "_base", m + unidad(m - eje) * pie * .35, .0095, 8, pincel_base, False, (1, 0, 0), 1.25, pesa="cabeza", importa=.8, niveles=2)
    if traves:
        for q in (crin, base):
            q.P = np.stack([-(q.P[:, 1] - eje[1]) * .86, eje[1] + q.P[:, 0] + .015, q.P[:, 2]], 1)
    return crin, base


def redondo(radio=.36, n=48):
    """El contorno de un escudo redondo, con el centro en 0."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([radio * np.cos(a), radio * np.sin(a)], 1)


def disco(pincel, radio=.245, curva=.90, fondo=.052, sale=.004, nombre="emblema", **mas):
    """El campo de un escudo redondo, una pieza aparte apoyada sobre la chapa: así cada uno lleva el suyo (clase=1, 2, 3). curva y fondo, los del escudo."""
    import fundas as F
    o = _origen("escudo")
    r = np.linspace(radio, 0, 7)
    th = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    P = np.array([np.stack([o[0] + q * np.cos(th), o[1] - fondo - sale + q * q / (2 * curva) + 0 * th, o[2] + q * np.sin(th)], 1) for q in r])
    p = _malla(nombre, P, pincel, [o + A(0, .3, 0)] * 7, True, (False, False), **{"pesa": "escudo", "dobladillo": 0, "importa": .7} | mas)
    p.st = (p.P - o)[:, [0, 2]]
    q = p.st[p.tri]
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])).sum() < 0:
        p.st = p.st * [-1, 1]
    return p


def a_la_espalda_escudo(k, p, z=1.16, sale=.0, inclina=8, gira=0, encima_de=()):
    """Lleva un escudo (y lo que tenga encima) de la mano a la espalda, colgado. z: altura del centro."""
    o = _origen("escudo")
    ps = p if isinstance(p, (list, tuple)) else [p]
    a, g = np.radians(inclina), np.radians(gira)
    campo = _con(k, encima_de)
    q0 = ps[0].P - o
    giro = lambda q: np.stack([-(q[:, 0] * np.cos(g) - q[:, 2] * np.sin(g)), -q[:, 1] * np.cos(a) - (q[:, 0] * np.sin(g) + q[:, 2] * np.cos(g)) * np.sin(a), (q[:, 0] * np.sin(g) + q[:, 2] * np.cos(g)) * np.cos(a) - q[:, 1] * np.sin(a)], 1)
    y = .40
    for _ in range(60):                                                          # se arrima de atrás hasta que toca
        d = campo.en(giro(q0) + A(0, y, z))[0].min()
        if d < .004 + sale:
            break
        y -= min(.02, max(.002, (d - sale) * .8))
    for q in ps:
        q.P, q.pesa = giro(q.P - o) + A(0, y, z), "pecho"
    return ps


def cuernos(k, pincel, pincel_anillo, aro, eje, alto=.17, sale=.085, radio=.021, z=.030, nombre="cuernos", **mas):
    """Dos cuernos que salen de los costados del casco y se curvan hacia arriba. aro: la fila de la copa de donde salen; eje: el centro. Devuelve los cuernos y sus anillos."""
    import fundas as F
    cu, an = [], []
    for s in (-1, 1):
        j = (s * (aro[:, 0] - eje[0]) - .6 * np.abs(aro[:, 1] - eje[1])).argmax()
        b = aro[j] + A(-s * .006, 0, z)
        t = np.linspace(0, 1, 11)
        c = b + np.stack([s * (sale * np.sin(t * np.pi / 2 * 1.12) * (1 - .10 * t)), -.030 * t ** 1.5, alto * t ** 1.75 + .010 * t], 1)
        r = radio * (1 - t) ** .72 + .0012
        cu.append(F.tubo(f"cuerno{s}", c, r, 10, pincel, False, (0, 0, 1)))
        e = unidad(c[1] - c[0])
        v = unidad(np.cross(e, A(0, 1, 0)))
        an.append(F.secciones(f"anillo{s}", [c[0] + e * q for q in (.004, .006, .020, .022)], [v] * 4, [np.cross(e, v)] * 4, [(radio * q,) * 2 for q in (1.05, 1.30, 1.22, .95)], 12, pincel=pincel_anillo))
    comun = {"pesa": "cabeza", "dobladillo": 0}
    return F.unir(nombre, cu, **comun | {"importa": 1.8, "niveles": 4} | mas), F.unir(nombre + "_anillos", an, **comun | {"importa": .6, "niveles": 2})


def hacha_doble(pincel_palo, pincel_hoja, pincel_atado, largo_=.80, puno=.24, hoja=(.33, .185), radio=.0140, nombre="hacha", **mas):
    """El hacha de dos hojas. puno: a qué altura del cabo la agarra. hoja: alto del filo, y cuánto sale cada una.
    Devuelve el cabo, la correa y las hojas, que van aparte: juntas, de lejos quedaba el palo solo o las hojas en el aire."""
    import fundas as F
    o, x, y = _origen("espada"), A(1, 0, 0), A(0, 1, 0)
    z = np.linspace(-puno, largo_ - puno, 9)
    palo = F.secciones("palo", [o + A(.002 * np.sin(q * 9), 0, q) for q in z], [x] * 9, [y] * 9, [(radio * (1.18 if i in (0, 8) else 1.05 if i % 3 == 0 else .95),) * 2 for i in range(9)], 8, pincel=pincel_palo)
    b, (H, W) = largo_ - puno - .045 - hoja[0] * .42, hoja
    hojas_ = []
    t = np.linspace(-1, 1, 15)
    for s in (-1, 1):
        # por fila, del cabo al filo: angosta en el cuello, ancha en el filo, que es un arco
        filas = []
        for u, an in ((0, .36), (.22, .34), (.55, .52), (.86, .86), (1.0, 1.0)):
            zz = t * H / 2 * an + H * .02 * u
            xx = radio * .5 + (W - .085 * t ** 2 * suave(.3, 1, u)) * u
            filas.append((np.stack([s * xx, 0 * t, zz], 1), .0095 * (1 - u) ** .8 + .0009))
        cara = lambda g: np.array([f + A(0, g * e, 0) for f, e in filas])
        P = np.concatenate([cara(1), cara(-1)[::-1]])                               # va por una cara y vuelve por la otra
        h = _malla(f"hoja{s}", o + A(0, 0, b) + P, pincel_hoja, [A(o[0] + s * W * .5, o[1], o[2] + b)] * len(P), False, (False, False), costados=False, dobladillo=0)
        hojas_.append(h)
    th = np.linspace(0, 2 * np.pi * 7, 90)                                          # la correa que las ata
    atado = (F.tubo("atado", o + np.stack([np.cos(th) * (radio + .0035), np.sin(th) * (radio + .0035), b + (th / th[-1] - .5) * H * .42], 1), .0052, 5, pincel_atado, False, (0, 0, 1)))
    comun = {"pesa": "espada", "dobladillo": 0}
    return F.unir(nombre, [palo], **comun | {"importa": 1.0, "niveles": 4} | mas), F.unir(nombre + "_atado", [atado], **comun | {"importa": .6, "niveles": 2} | mas), F.unir(nombre + "_hojas", hojas_, **comun | {"importa": 1.5, "niveles": 4} | mas)


def puas_de_escudo(pincel, radio=.30, n=12, curva=.90, fondo=.052, largo_=.040, grueso=.0085, nombre="puas", **mas):
    """Clavos en punta, en ronda, sobre un escudo redondo."""
    import fundas as F
    o, ps = _origen("escudo"), []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        r = A(np.cos(a), 0, np.sin(a))
        b = o + r * radio + A(0, -fondo + radio ** 2 / (2 * curva) - .001, 0)
        e = unidad(A(0, -1, 0) + r * .28)
        v = unidad(np.cross(e, A(.3, 0, 1)))
        ps.append(F.secciones(f"pua{a:.2f}", [b + e * largo_ * q for q in (-.05, .02, .55, 1)], [v] * 4, [np.cross(e, v)] * 4, [(grueso * q,) * 2 for q in (1.2, 1.1, .6, .04)], 7, pincel=pincel))
    return F.unir(nombre, ps, **{"pesa": "escudo", "dobladillo": 0, "importa": .7, "niveles": 2} | mas)
# ---------------------------------------------------------------- hasta acá, griegos y vikingos
