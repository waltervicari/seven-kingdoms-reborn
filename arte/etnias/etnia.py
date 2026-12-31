"""Lo que comparten los guiones de todas las etnias. Cada una está en su carpeta, arte/etnias/NOMBRE/, y nadie toca nada afuera de la suya: ver LEEME.md.

    import pathlib, sys
    sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
    import etnia
    D = etnia.abrir(__file__)         # datos.py, con el atlas de la etnia ya sumado al de base: desde acá, uvr("adobe", ...) anda como uvr("paja", ...)

Hay que llamar a abrir() antes de importar malla, casas u obra. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "arte/normandos"))
import atlas  # noqa: E402

RAZAS = {"normanda": 1, "maya": 2, "griega": 3, "vikinga": 4, "persa": 5, "china": 6, "japonesa": 7, "egipcia": 8, "mogola": 9, "zulu": 10}      # race_id
ESCALA = .9              # las casas se modelan un poco más grandes de lo que entran, igual que las normandas
SEPARADAS = 3.0          # entre una pieza y otra en el .glb: que no se hagan sombra al hornear
TAMANOS = {"chica": 1, "media": 2, "alta": 3}      # cómo empieza el nombre de una casa -> la primera cifra de su código en TOWNBULD


def abrir(archivo):
    """archivo = __file__ de un guion de la etnia. Devuelve su datos.py."""
    carpeta = pathlib.Path(archivo).resolve().parent
    sys.path.insert(0, str(carpeta))
    import datos
    assert pathlib.Path(datos.__file__).parent == carpeta, f"hay otro datos.py: {datos.__file__}"
    if atlas.SUYO is None:
        atlas.sumar(datos.NOMBRE, datos.FRANJAS, *datos.ATLAS)
    return datos


def carpeta(D):
    """Donde queda todo lo suyo para el juego."""
    s = RAIZ / "frente3d/arte/etnias" / D.NOMBRE
    s.mkdir(parents=True, exist_ok=True)
    return s


def materiales(D):
    """NOMBRE.tres, para lo que no tiene mapa propio, y NOMBRE_viento.tres, para lo que mueve el viento. Son los normandos con el otro atlas."""
    import taller
    for n in ("normando", "normando_viento"):
        t = (RAIZ / f"frente3d/arte/normandos/{n}.tres").read_text()
        (carpeta(D) / f"{n.replace('normando', D.NOMBRE)}.tres").write_text(taller.suyos(t, D.NOMBRE))


def cosa(semilla, amp=.006):
    """Para una pieza chica (huerta, pozo, mastil...): @cosa(101) def pozo(m): ... Le da su malla, la tuerce un poco y la hornea."""
    def deco(f):
        def g():
            from malla import Malla
            m = Malla(semilla)
            f(m)
            m.deformar(amp, 3, semilla)
            m.hornear(32, sem=semilla)
            return m
        g.__name__ = f.__name__
        return g
    return deco


def sacar_pueblo(D, casas, cosas, bandera, sem=9, obras=None):
    """casas = {nombre: función}, con nombres que empiezan con chica_, media_ o alta_; cosas = {"huerta":, "mastil":, y las que haya: adornos y plantas}.
    Cada función devuelve su Malla terminada. bandera = la tela, una Malla que nace en el origen y crece hacia +X.
    obras = taller.con_casas(f"{NOMBRE}_pueblo", casas_obra, ...): las casas se arman y se caen pieza por pieza (docs/obra-y-derrumbe.md).
    Deja NOMBRE_pueblo.glb y NOMBRE_pueblo_lejos.glb, su mapa y sus materiales, NOMBRE_bandera.glb, y la escena puebloRAZA.tscn entera."""
    import malla
    import taller
    assert {"huerta", "mastil"} <= set(cosas), "faltan la huerta o el mástil"
    for n in casas:
        assert n.split("_")[0] in TAMANOS, f"«{n}» tiene que empezar con chica_, media_ o alta_"
    for t in TAMANOS:
        assert any(n.startswith(t + "_") for n in casas), f"falta alguna casa {t}_"
    for n in (*D.ADORNOS, *(p for p in D.PLANTAS if p not in DEL_MONTE), *D.CON_COLOR):
        assert n in cosas or n in casas, f"en datos.py está «{n}», y no hay ninguna pieza que se llame así"

    def casa(f):
        m = f()
        m.P = [p * ESCALA for p in m.P]
        m.manchas = [(p * ESCALA, *q) for p, *q in m.manchas]
        return m
    piezas = {**{n: (lambda f=f: casa(f)) for n, f in casas.items()}, **cosas}
    lugares = {n: (SEPARADAS * (i % 5 - 2), SEPARADAS * (i // 5)) for i, n in enumerate(piezas)}
    s = carpeta(D)
    materiales(D)
    malla.limpiar()
    malla.exportar(s / f"{D.NOMBRE}_bandera.glb", [bandera.objeto("bandera", "normando_viento")])
    cerca, lejos = taller.sacar(f"{D.NOMBRE}_pueblo", lambda: {n: f() for n, f in piezas.items()}, (2048, 1024), sem, lugares, salida=s, obras=obras)
    for n in casas:                    # lo que el juego puede acomodar: ver pueblo3d.gd
        p = [q for q in cerca[n].P if q.z > .45]
        ancho, fondo = (max(q[e] for q in p) - min(q[e] for q in p) for e in (0, 1))
        alto = max(q.z for q in p)
        tope = 1.25 if n.startswith("alta_") else 1.05
        if max(ancho, fondo) > tope + .005:
            print(f"  OJO: {n} mide {ancho:.2f} x {fondo:.2f} de alero a alero, y tiene que entrar en {tope}")
        if alto > D.MASTIL - .1:
            print(f"  OJO: {n} mide {alto:.2f}: el mástil ({D.MASTIL}) tiene que ser más alto")
    humos = {n: next(p for p, tipo, *_ in cerca[n].manchas if tipo == "hollin") for n in casas if any(q[1] == "hollin" for q in cerca[n].manchas)}
    _escena(D, casas, humos, obras is not None)


DEL_MONTE = ("roble", "abedul", "abeto", "arbusto", "tronco", "junco", "helecho")      # las de vegetacion.gd que sirven de planta de pueblo


def _escena(D, casas, humos, por_piezas=False):
    """La escena del pueblo. Las listas de casas, que ordena revisar_pueblos.py --ordenar, se dejan como están mientras las casas sean las mismas."""
    import taller
    f = RAIZ / f"frente3d/escenas/pueblos/pueblo{D.RAZA}.tscn"
    listas = {}
    if f.exists():
        listas = {int(a): b.split(",") for a, b in re.findall(r'^(\d\d): "([^"]*)"', f.read_text(), re.M)}
    if {n for q in listas.values() for n in q} != set(casas):
        listas = {}
        for t, cifra in TAMANOS.items():
            suyas = [n for n in casas if n.startswith(t + "_")]
            for mira in (1, 2, 3, 4):
                k = (mira - 1) % len(suyas)
                listas[cifra * 10 + mira] = suyas[k:] + suyas[:k]
    ruta = f"res://arte/etnias/{D.NOMBRE}/{D.NOMBRE}"
    obra = f'obra = "{ruta}_pueblo_piezas"\n' if por_piezas else ""
    cadenas = lambda q: "PackedStringArray(" + ", ".join(f'"{n}"' for n in q) + ")"
    casas_ = ",\n".join(f'{c}: "{",".join(q)}"' for c, q in sorted(listas.items()))
    humos_ = ",\n".join('"%s": Vector3(%.3f, %.3f, %.3f)' % (n, p[0], p[2] + .03, -p[1]) for n, p in sorted(humos.items()))
    f.write_text(f'''[gd_scene format=3]

; El pueblo de la etnia {D.NOMBRE}. La escribe arte/etnias/{D.NOMBRE}/viviendas.py: no se toca a mano. GPL-3.0-or-later. Parte de 7k-moderno.

[ext_resource type="Script" path="res://guiones/pueblo3d.gd" id="1"]
[ext_resource type="PackedScene" path="{ruta}_pueblo.glb" id="2"]
[ext_resource type="PackedScene" path="{ruta}_pueblo_lejos.glb" id="3"]
[ext_resource type="PackedScene" path="{ruta}_bandera.glb" id="4"]

[node name="Pueblo" type="Node3D"]
script = ExtResource("1")
piezas = ExtResource("2")
piezas_lejos = ExtResource("3")
{obra}casas = Dictionary[int, String]({{
{casas_}
}})
cultivo = "huerta"
mastil = "mastil"
bandera = ExtResource("4")
alto_bandera = {D.MASTIL - .23:.2f}
adornos = {cadenas(D.ADORNOS)}
plantas = {cadenas(D.PLANTAS)}
humos = Dictionary[String, Vector3]({{
{humos_}
}})
''')
    print(f"escrita: {f.relative_to(RAIZ)}")
