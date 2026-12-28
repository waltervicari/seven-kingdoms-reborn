"""Las piezas sueltas del pueblo normando: las casas y lo que hay alrededor, cada una con el origen en el centro de su base y la puerta al sur.

Dónde va cada una lo dice el juego (escenas/pueblos/pueblo1.tscn y guiones/pueblo3d.gd): 78 distribuciones, de tres casas a más de diez. Acá no se
arma ningún pueblo ni hay suelo: lo pone el terreno. Correr con Blender en segundo plano (ver construir.sh).
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import casas  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import V, Malla, exportar, limpiar, pieza  # noqa: E402

ESCALA = .9          # las casas se modelan un poco más grandes de lo que entran
MASTIL = 2.15        # más alto que la casa de tres pisos: en casi todos los pueblos la bandera es lo que dice de quién es. alto_bandera, en la escena, va con esto
CORRIDAS = {"media_buhardilla": .7, "chica_cobertizo": .9}
SEPARADAS = 3.0      # entre una y otra en el .glb: que no se hagan sombra al hornear


def casa(f):
    m = f()
    m.P = [p * ESCALA for p in m.P]
    m.manchas = [(p * ESCALA, *q) for p, *q in m.manchas]
    return m


def _cosa(semilla):
    """Una pieza chica con su propia malla."""
    def deco(f):
        def g():
            m = Malla(semilla)
            f(m)
            m.deformar(.006, 3, semilla)
            m.hornear(32, sem=semilla)
            return m
        return g
    return deco


@_cosa(101)
def pozo(m):
    ob.pozo(m, (0, 0))
    for x, y in ((.17, .08), (-.15, .12), (-.10, -.17), (.05, .19)):
        ob.yuyo(m, (x, y, 0), .06, 5)


@_cosa(102)
def carro(m):
    ob.carro(m, (-.09, 0))
    ob.saco(m, (-.02, .24, 0))
    ob.saco(m, (.07, .23, 0), .045)


@_cosa(103)
def parva(m):
    ob.parva(m, (0, 0, 0))


@_cosa(104)
def huerta(m):
    """El cultivo del juego: bancales con repollos y un cerco de zarzo que se abre adelante."""
    ob.huerta(m, (0, 0), .64, .50, 0, 4, 5 if malla.BAJO else 7)
    zarzo(m, [(-.16, -.31), (-.38, -.30), (-.39, .30), (.38, .31), (.38, -.30), (.14, -.31)])
    for _ in range(12):
        ob.yuyo(m, (m.r.choice((-.42, .42)), m.r.uniform(-.3, .3), 0), .06, 5)


@pieza
def zarzo(m, pts, alto=.16, paso=.16):
    """Cerco de varas tejidas entre estacas. De lejos, cada tramo es una sola pared de mimbre."""
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, 0)), V((*b, 0))
        n = max(1, round((b - a).length / paso))
        fuera = (b - a).cross(V((0, 0, 1))).normalized()
        ps = []
        for i in range(n + 1):
            p = a.lerp(b, i / n) + V((m.r.uniform(-.012, .012), m.r.uniform(-.012, .012), 0))
            ps.append((p, p + V((m.r.uniform(-.02, .02), m.r.uniform(-.02, .02), alto * m.r.uniform(.9, 1.2)))))
        for p, t in ps:
            m.tubo(p, t, .013, .01, 5, punta=0 if malla.BAJO else .02, tono=m.r.uniform(1.0, 1.3), caps=(False, not malla.BAJO))
        for j, ((p, t), (q, s)) in enumerate(zip(ps, ps[1:])):
            if malla.BAJO:
                m.viga(p.lerp(t, .46), q.lerp(s, .46), .012, alto * .86, bisel=0, reg="soga", caps=False, tono=1.2)
                continue
            for k in range(5):
                o = fuera * .012 * (1 if (j + k) % 2 else -1)
                m.viga(p.lerp(t, .1 + .19 * k) + o, q.lerp(s, .1 + .19 * k) - o, .008, .03, bisel=0, reg="soga", caps=False, tono=m.r.uniform(1.0, 1.4))


@_cosa(105)
def mastil(m):
    ob.mastil(m, (0, 0, 0), MASTIL, .025)


@_cosa(106)
def horno(m):
    ob.horno(m, (0, 0), 0)
    ob.lena(m, (-.20, .06, 0), .3, .13, 4, .016)


@_cosa(107)
def lenera(m):
    ob.lena(m, (0, .06, 0), 1.45, .24, 5)
    ob.tocon(m, (.16, -.16, 0))
    ob.barril(m, (-.20, -.12, 0), acostado=.6)


PIEZAS = {**{n: (lambda f=f: casa(f)) for n, f in casas.CASAS.items()},
          "pozo": pozo, "carro": carro, "parva": parva, "huerta": huerta, "mastil": mastil, "horno": horno, "lenera": lenera}
# Corridas un poco cada una: el musgo y la humedad salen del lugar, y así ninguna queda verde entera
LUGARES = {n: (SEPARADAS * (i % 5 - 2) + CORRIDAS.get(n, 0), SEPARADAS * (i // 5)) for i, n in enumerate(PIEZAS)}


def armar():
    return {n: f() for n, f in PIEZAS.items()}


if __name__ == "__main__":
    limpiar()
    b = ob.bandera(l=1.12, h=.45).objeto("bandera", "normando_viento")
    exportar(taller.SALIDA / "bandera.glb", [b])
    import casas_obra      # acá: necesita el paquete armado, que taller.py pone a mano
    cerca, _ = taller.sacar("pueblo", armar, (2048, 1024), 9, LUGARES, obras=taller.con_casas("pueblo", casas_obra, sys.modules[__name__], casas, ob, O))
    # de dónde sale el humo: la mancha de hollín de cada chimenea
    taller.anotar_tabla("pueblos/pueblo1.tscn", "humos", {n: next(p for p, tipo, *_ in cerca[n].manchas if tipo == "hollin") + V((0, 0, .03)) for n in casas.CASAS})
