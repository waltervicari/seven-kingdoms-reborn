"""El esqueleto de las personas realistas: uno solo para todas, con las proporciones de un cuerpo de MakeHuman llevado a altura 1.

Mira a -Y; su derecha (_d) es -X. Los nombres son los del soldado viejo (arte/normandos/soldado/malla.py), y se suman los dedos, la capa y el pelo.
cuerpo.py acomoda a cada persona a estas articulaciones, así todas comparten movimientos.glb.
Cualquier cambio acá obliga a rehacer todo: movimientos y personas. 7k-moderno. GPL-3.0-or-later. Sólo usa numpy.
"""
import numpy as np

_v = lambda *a: np.array(a, float)
unidad = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-12)

# ---------------------------------------------------------------- articulaciones, lado derecho. Medidas en el rig «game_engine» de MPFB
CADERA, CINTURA, PECHO = _v(0, -.004, .545), _v(0, .010, .595), _v(0, .012, .655)
CUELLO, CABEZA, CORONILLA = _v(0, -.004, .858), _v(0, -.022, .915), _v(0, -.026, 1.0)
CLAVICULA, HOMBRO, CODO, MUNECA = _v(-.015, -.016, .818), _v(-.110, -.011, .802), _v(-.205, -.012, .695), _v(-.279, -.116, .625)
MUSLO, RODILLA, TOBILLO = _v(-.064, .002, .534), _v(-.087, -.017, .295), _v(-.110, -.008, .041)
PUNTA, PUNTA_FIN = _v(-.111, -.081, .010), _v(-.109, -.126, .008)
TALON = .036                       # del tobillo al punto donde apoya el talón, hacia atrás
# la mano: nudillo del mayor, y los dos ejes con los que se la orienta
NUDILLO, FALANGE, YEMA = _v(-.306, -.164, .595), _v(-.3115, -.178, .578), _v(-.312, -.200, .552)
PULGAR, PULGAR_FIN = _v(-.270, -.152, .617), _v(-.256, -.189, .598)
DIR_MANO = unidad(NUDILLO - MUNECA)
_eje = _v(-.296, -.175, .602) - _v(-.312, -.142, .584)         # del meñique al índice: por ahí sale lo que empuña
EJE_MANGO = unidad(_eje - DIR_MANO * np.dot(_eje, DIR_MANO))
PALMA = np.cross(EJE_MANGO, DIR_MANO)                           # hacia dónde mira la palma
if PALMA[0] < 0:
    PALMA = -PALMA
MANGO = NUDILLO - DIR_MANO * .004 + PALMA * .017                # centro de lo que empuña el puño

_e = lambda p: np.asarray(p, float) * [-1, 1, 1]
HUESOS = {                                                      # nombre: cabeza, cola, padre
    "raiz": (_v(0, 0, 0), _v(0, 0, .12), None),
    "cadera": (CADERA, CINTURA, "raiz"),
    "columna": (CINTURA, PECHO, "cadera"),
    "pecho": (PECHO, CUELLO, "columna"),
    "cuello": (CUELLO, CABEZA, "pecho"),
    "cabeza": (CABEZA, CORONILLA, "cuello"),
    "pelo": (_v(0, .045, .930), _v(0, .070, .830), "cabeza"),   # trenza, melena o penacho: se queda atrás al moverse
    "capa": (_v(0, .062, .800), _v(0, .085, .560), "pecho"),    # la capa: de los hombros a la cadera, y de ahí al ruedo
    "capa_baja": (_v(0, .085, .560), _v(0, .105, .200), "capa"),
}
for _l, _f in (("d", lambda p: np.asarray(p, float)), ("i", _e)):
    HUESOS.update({
        f"clavicula_{_l}": (_f(CLAVICULA), _f(HOMBRO), "pecho"),
        f"brazo_{_l}": (_f(HOMBRO), _f(CODO), f"clavicula_{_l}"),
        f"antebrazo_{_l}": (_f(CODO), _f(MUNECA), f"brazo_{_l}"),
        f"mano_{_l}": (_f(MUNECA), _f(NUDILLO), f"antebrazo_{_l}"),
        f"dedos_{_l}": (_f(NUDILLO), _f(FALANGE), f"mano_{_l}"),          # los cuatro juntos: nudillos
        f"yemas_{_l}": (_f(FALANGE), _f(YEMA), f"dedos_{_l}"),            # y lo que sigue
        f"pulgar_{_l}": (_f(PULGAR), _f(PULGAR_FIN), f"mano_{_l}"),
        f"muslo_{_l}": (_f(MUSLO), _f(RODILLA), "cadera"),
        f"pierna_{_l}": (_f(RODILLA), _f(TOBILLO), f"muslo_{_l}"),
        f"pie_{_l}": (_f(TOBILLO), _f(PUNTA), f"pierna_{_l}"),
        f"punta_{_l}": (_f(PUNTA), _f(PUNTA_FIN), f"pie_{_l}"),
        f"falda_del_{_l}": (_f((-.064, -.060, .560)), _f((-.085, -.085, .300)), "cadera"),
        f"falda_tra_{_l}": (_f((-.064, .060, .560)), _f((-.085, .085, .300)), "cadera"),
    })
# lo que lleva: se modela en su propio lugar, lejos del cuerpo, con el puño en el origen y la hoja o el asta hacia +Z
ORIGEN = {"espada": _v(-1.0, 0, .5), "escudo": _v(1.0, 0, .5), "ballesta": _v(2.0, 0, .5)}
for _n, _o in ORIGEN.items():
    HUESOS[_n] = (_o, _o + [0, 0, .1], "raiz")
VAINA = _v(.119, -.014, .572)                                   # la boca de la vaina, a la izquierda
VAINA_DIR = unidad((.04, .36, -.93))
HUESOS["vaina"] = (VAINA, VAINA + VAINA_DIR * .1, "cadera")
HUESOS["vaina_mango"] = (VAINA, VAINA - VAINA_DIR * .08, "vaina")

LARGO_BRAZO = float(np.linalg.norm(CODO - HOMBRO) + np.linalg.norm(MUNECA - CODO))
LARGO_PIERNA = float(np.linalg.norm(RODILLA - MUSLO) + np.linalg.norm(TOBILLO - RODILLA))

if __name__ == "__main__":
    print(len(HUESOS), "huesos; brazo", round(LARGO_BRAZO, 4), "pierna", round(LARGO_PIERNA, 4), "palma", PALMA.round(3), "mango", MANGO.round(3), "eje", EJE_MANGO.round(3))
