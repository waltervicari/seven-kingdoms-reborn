"""El final de todos los edificios: arma las dos versiones, hornea el mapa propio, exporta los .glb y anota en la escena lo que sale del modelo.

    from taller import sacar
    def armar():                      # se llama dos veces: de cerca y, con malla.BAJO, de lejos
        ...
        return {"mina": m}            # nodo -> Malla ya cerrada (obra.cerrar)
    sacar("mina", armar, (1024, 1024))

Deja NOMBRE.glb y NOMBRE_lejos.glb, NOMBRE_propio.png (que a_webp.py convierte) y NOMBRE.tres, el material del edificio: las dos versiones usan el
mismo. Si el modelo lleva franjas del atlas de su etnia (atlas.sumar), además NOMBRE_suyo.tres: ese atlas, con el mismo mapa propio.
Con obras=, además lo que hace falta para construirlo y derrumbarlo pieza por pieza (docs/obra-y-derrumbe.md): NODO_piezas* por cada nodo que
tenga su obra, y NOMBRE_piezas.tres, el mismo material con cada pieza que se mueve (y NOMBRE_piezas_suyo.tres, el del atlas de su etnia). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import os
import pathlib
import re
import sys

import atlas
import malla
import mapa
from malla import Malla, exportar, limpiar
from mathutils import Matrix

RAIZ = pathlib.Path(__file__).parents[2]
sys.path.append(str(RAIZ / "arte"))             # de ahí sale el paquete armado: la obra y el derrumbe
SALIDA = RAIZ / "frente3d/arte/normandos"
COMUNES = RAIZ / "frente3d/arte/edificios"      # los siete de todas las naciones: sacar(..., salida=COMUNES)
TRES = '''[gd_resource type="ShaderMaterial" load_steps=%d format=3]

[ext_resource type="Shader" path="res://%s.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_color.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_orm.webp" id="4"]
[ext_resource type="Texture2D" path="res://%s_propio.webp" id="5"]
%s
[resource]
shader = ExtResource("1")
shader_parameter/atlas_color = ExtResource("2")
shader_parameter/atlas_normal = ExtResource("3")
shader_parameter/atlas_orm = ExtResource("4")
shader_parameter/propio = ExtResource("5")
%s'''
GRIETAS = '[ext_resource type="Texture2D" path="res://arte/obra/grietas.png" id="6"]\n', 'shader_parameter/grietas = ExtResource("6")\n'


def suyos(texto, etnia):
    """Un .tres del atlas de base, con el de la etnia en su lugar."""
    return texto.replace("arte/normandos/normando_", f"arte/etnias/{etnia}/{etnia}_")


def godot(p):
    return (p[0], p[2], -p[1])


def _atlas():
    """Lo que hay que saber de los dos atlas para partir un modelo en piezas."""
    from armado.suyas import PALOS, de_la_etnia
    from atlas import ALTO, ANCHO, APARTE, CLASE, PX, REG, SUYO
    r = dict(franjas={n: q for n, q in REG.items() if n not in CLASE}, lado=ANCHO, alto=ALTO, px=PX)
    if SUYO:
        r["suyas"] = dict(franjas={n: REG[n] for n in CLASE}, material=de_la_etnia(SUYO[0], CLASE), palos=PALOS.get(SUYO[0], "").split(), lado=SUYO[1], alto=SUYO[2], aparte=APARTE)
    return r


def con_obra(de, *modulos):
    """Para sacar(..., obras=): de = {nodo: módulo NOMBRE_obra.py, o lo que tenga sus nombres}; modulos = el del modelo y los que usa, donde están las
    funciones que nombran PARTES y JUNTAS. Hay que llamarla antes de armar nada: las envuelve, y así sabe qué hizo cada una."""
    from armado.taller import Obras
    return Obras(de, modulos, **_atlas())


def con_casas(nombre, datos, *modulos):
    """Lo mismo para muchas cosas chicas en un solo archivo, como las casas de un pueblo: una sola tabla para todas y nada simulado (arte/armado/casas.py)."""
    from armado.casas import Casas
    return Casas(nombre, datos, modulos, **_atlas())


def sacar(nombre, armar, tam, sem=0.0, lugares=None, extras=None, salida=SALIDA, huella=(3, 3), rayos=30, obras=None, extras_lejos=None):
    """armar() -> {nodo: Malla}, cada una con el origen donde va el del nodo. lugares = {nodo: (x, y) o (x, y, z)}: dónde va el origen de cada pieza
    suelta en el .glb. Si es algo que gira, en su eje; si son piezas que no van juntas, a más de una celda, que no se hagan sombra. extras() -> objetos de Blender que van sólo en el de cerca (la bandera).
    obras = con_obra(...) o con_casas(...): cómo se construye y se cae. El modelo quieto se ve igual con o sin ella."""
    lugares = lugares or {}
    donde = lambda n: (*lugares.get(n, (0, 0)), 0)[:3]
    M = lambda n: Matrix.Translation(donde(n))
    niveles = []
    if obras:
        obras.llamarse(nombre)
    for bajo in (False, True):
        limpiar()
        malla.BAJO = bajo
        niveles.append(obras.juntar(armar()) if obras else armar())
        if obras and os.environ.get("OBRA_SOLO"):      # arte/armado/simular.sh: un proceso que sólo simula lo que le toca
            obras.simular(niveles[0], os.environ["OBRA_SOLO"])
            raise SystemExit(0)
    malla.BAJO = False
    cerca, lejos = niveles
    assert list(cerca) == list(lejos), "las dos versiones tienen que tener los mismos nodos"
    puestas = []
    for piezas in niveles:
        q = {}
        for n, m in piezas.items():
            q[n] = Malla()
            q[n].pegar(m, M(n))
            q[n].paneles = m.paneles
        puestas.append(q)
    mapa.poner([(list(puestas[0].values()), 1.0), (list(puestas[1].values()), .5)], nombre, tam, sem, rayos)
    for piezas, q in zip(niveles, puestas):
        for n, m in piezas.items():
            m.UV2 = q[n].UV2
    if obras:                 # con todo ya horneado: partir una cara no le cambia la oclusión ni la mugre
        obras.partir(cerca, lejos)
    salida.mkdir(parents=True, exist_ok=True)
    for piezas, archivo in ((cerca, nombre), (lejos, f"{nombre}_lejos")):
        limpiar()
        for n, m in piezas.items():
            o = m.objeto(n, nombre)
            o.location = donde(n)
            if obras:
                obras.numerar(n, piezas is lejos, o)
        if extras and piezas is cerca:
            extras()
        if extras_lejos and piezas is lejos:
            extras_lejos()
        exportar(salida / f"{archivo}.glb")
    propio = f"{salida.relative_to(RAIZ / 'frente3d')}/{nombre}"
    tres = TRES % (6, "arte/normandos/edificio", propio, "", "")
    hay = {uv[1] > atlas.APARTE / 2 for m in cerca.values() for uv in m.UV}
    for suyo, archivo in ((False, f"{nombre}.tres"), (True, f"{malla.material_suyo(nombre)}.tres")):
        if suyo in hay:
            (salida / archivo).write_text(suyos(tres, atlas.SUYO[0]) if suyo else tres)
        else:
            (salida / archivo).unlink(missing_ok=True)
    if obras:
        # el de base va siempre: los andamios y los cantos salen de ahí. El segundo lo encuentra el juego por el nombre: Piezas3D.el_suyo()
        tres = TRES % (7, "sombreadores/edificio_piezas", propio, *GRIETAS)
        (salida / f"{nombre}_piezas.tres").write_text(tres)
        if True in hay:
            (salida / f"{nombre}_piezas_suyo.tres").write_text(suyos(tres, atlas.SUYO[0]))
        else:
            (salida / f"{nombre}_piezas_suyo.tres").unlink(missing_ok=True)
        obras.guardar(salida)
    print(f"{nombre}:{'':14} cerca   lejos   alto   ancho y fondo al pie / arriba")
    for n in cerca:
        a = cerca[n]
        lado = lambda e, si: max((abs(p[e]) for p in a.P if si(p.z)), default=0) * 2
        print(f"  {n:18} {a.tris:6} {lejos[n].tris:7} {max(p.z for p in a.P):6.2f}   {lado(0, lambda z: z < .45):.2f} x {lado(1, lambda z: z < .45):.2f} / {lado(0, lambda z: z >= .45):.2f} x {lado(1, lambda z: z >= .45):.2f}")
    print(f"  {'en total':18} {sum(m.tris for m in cerca.values()):6} {sum(m.tris for m in lejos.values()):7}", flush=True)
    return cerca, lejos


def anotar(escena, nodos):
    """Escribe en la escena (en escenas/) dónde quedó cada cosa que Godot agrega: {nodo: punto de Blender}. El nodo tiene que estar, con su position."""
    f = RAIZ / "frente3d/escenas" / escena
    t = f.read_text()
    for n, p in nodos.items():
        t, k = re.subn(rf'(\[node name="{n}"[^\n]*\n(?:(?!\[node)[^\n]*\n)*?position = )Vector3\([^)]*\)', "\\g<1>Vector3(%.3f, %.3f, %.3f)" % godot(p), t)
        assert k == 1, f"en {escena} no está {n}"
    f.write_text(t)


def anotar_tabla(escena, propiedad, puntos):
    """Lo mismo para una propiedad Dictionary[String, Vector3] de la raíz, como los humos de un pueblo."""
    f = RAIZ / "frente3d/escenas" / escena
    filas = ",\n".join('"%s": Vector3(%.3f, %.3f, %.3f)' % (n, *godot(p)) for n, p in sorted(puntos.items()))
    t, k = re.subn(rf"(?s){propiedad} = Dictionary\[String, Vector3\]\(\{{.*?\}}\)", lambda _: f"{propiedad} = Dictionary[String, Vector3]({{\n{filas}\n}})", f.read_text())
    assert k == 1, f"en {escena} no está {propiedad}"
    f.write_text(t)
