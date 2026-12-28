"""La cabeza del camello bactriano, en números: la leen los dos camellos, el del mapa (caravana.py) y el del retrato (arte/interfaz/retratos/caravana.py), y por eso son
el mismo animal. Todo en largos de cabeza: x de la nuca (0) a la punta del labio (1), y para los costados, z para arriba, con el cero en el medio del ojo.

El ojo cae en la MITAD (en un caballo, a un tercio de la nuca): el hocico es corto. Y es alto y ancho hasta
la punta: no se afina. python3 camello_cabeza.py compara la tabla con lo medido. GPL-3.0-or-later. Parte de 7k-moderno.
"""
# x, el borde de arriba, el de abajo, la mitad del ancho, y a qué altura es más ancha
PERFIL = [(.000, .045, -.170, .100, -.040), (.120, .118, -.260, .150, -.050), (.260, .160, -.300, .186, -.050), (.400, .166, -.304, .212, -.020), (.500, .148, -.290, .206, -.020),
          (.580, .121, -.262, .172, -.060), (.660, .102, -.236, .146, -.090), (.740, .100, -.214, .134, -.090), (.820, .092, -.200, .134, -.075), (.890, .066, -.190, .136, -.070),
          (.945, .016, -.166, .114, -.075), (.985, -.026, -.124, .070, -.075)]
OJO = (.500, .186, .000)
OREJA = (.175, .135, .085)              # donde nace; la punta, para atrás y para afuera
OLLAR = ((.838, .092, .032), (.888, .098, .014), (.934, .066, -.012))      # la raja, de atrás a adelante
BOCA = ((.965, -.108), (.900, -.110), (.830, -.098), (.770, -.076), (.745, -.064))     # de la punta a la comisura, que sube
# Las manchas, las mismas en los dos: el hocico se aclara de a poco, y alrededor del ojo es oscuro
CENIZA = (.54, .84)                     # de dónde a dónde el arena pasa al ceniza del hocico
OJERA = (.075, .165)                    # hasta dónde es oscuro del todo, y dónde se termina
LARGO_Y_CRUZ = .32                      # el largo de la cabeza contra la altura de la cruz

# Lo medido sobre dos fotos de perfil, puestas en la misma medida: (x, z) del contorno. a = 4831104225, b = Duisburg 0164
MEDIDO = {"a": [(.55, .113), (.66, .103), (.77, .095), (.84, .081), (.89, .058), (.94, .010), (.996, -.050), (.977, -.128), (.91, -.183), (.835, -.200), (.786, -.211)],
          "b": [(.507, .124), (.589, .098), (.727, .102), (.827, .090), (.871, .078), (.942, .022), (.997, -.052), (.982, -.117), (.894, -.190), (.805, -.200)]}


def corte(x):
    """(arriba, abajo, medio ancho, altura de lo más ancho) en ese lugar, con curva suave."""
    p = PERFIL
    x = min(max(x, p[0][0]), p[-1][0])
    i = next(k for k in range(len(p) - 1) if x <= p[k + 1][0])
    a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
    f = (x - b[0]) / (c[0] - b[0])
    r = []
    for k in range(1, 5):
        m0 = (c[k] - a[k]) / (c[0] - a[0]) * (c[0] - b[0])
        m1 = (d[k] - b[k]) / (d[0] - b[0]) * (c[0] - b[0])
        r.append((2 * f ** 3 - 3 * f * f + 1) * b[k] + (f ** 3 - 2 * f * f + f) * m0 + (3 * f * f - 2 * f ** 3) * c[k] + (f ** 3 - f * f) * m1)
    return tuple(r)


def al_ojo(x, z):
    """Cuánto falta para el ojo. Esto y lo de abajo, también con tablas de numpy."""
    return ((x - OJO[0]) ** 2 + (1.25 * (z - OJO[2])) ** 2) ** .5


def al_ollar(x, z):
    import numpy as np
    a, b = np.array(OLLAR[0])[[0, 2]], np.array(OLLAR[2])[[0, 2]]
    p, d = np.stack([x, z], -1) - a, b - a
    return np.linalg.norm(p - np.clip(p @ d / (d @ d), 0, 1)[..., None] * d, axis=-1)


def raya(x):
    """A qué altura está la raja de la boca."""
    import numpy as np
    bx, bz = zip(*sorted(BOCA))
    return np.interp(x, bx, bz)


if __name__ == "__main__":
    print("del ojo a la punta: %.2f del largo" % (1 - OJO[0]))
    for nombre, puntos in MEDIDO.items():
        e = [min(abs(z - corte(x)[0]), abs(z - corte(x)[1])) for x, z in puntos if x <= .945]
        print(nombre, "error medio %.3f, el peor %.3f" % (sum(e) / len(e), max(e)))
