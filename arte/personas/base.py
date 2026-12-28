"""El cuerpo humano realista del que salen las personas del juego, hecho con MPFB y los paquetes CC0 de MakeHuman.

    import base
    b = base.persona(base.leer("normanda")[0])      # la malla del cuerpo, con la cara y la contextura de esa persona; mide base.metros(b) y pisa z = 0

Corre adentro de arte/personas/blender.sh. Las personas de cada etnia están en rasgos/NOMBRE.py, en una lista PERSONAS:
    dict(nombre=..., origen=dict(caucasian=, asian=, african=), edad=0..1 (0,5 son 25 años; 1, 90), musculo=, peso=, alto=, proporciones=,
         rasgos={"nose-hump-incr": .5, ...}         # de data/targets de MPFB, sin la carpeta ni la extensión; los de un ojo o una oreja, "l-" y "r-"
         gesto={"sonrisa": .3, ...}                 # los de GESTOS, con la boca siempre cerrada
         asimetria=.35                              # cuánto difieren los dos lados de la cara; cuál, sale del nombre. Sin decir nada, nada
         piel="middleage_caucasian_male", tono=(r, g, b), ojos="blue", pelo="short02", barba=..., cejas=...)

Nunca se guarda ni se muestra una imagen de un cuerpo sin ropa: caras y manos solas, o vestido.
7k-moderno. GPL-3.0-or-later.
"""
import glob
import importlib
import importlib.util
import os
import pathlib
import random
import sys

import bpy

RAIZ = pathlib.Path(__file__).resolve().parents[2]
BASE = pathlib.Path(os.environ["BASE_HUMANA"])
DATOS = BASE / "blender-usuario/mpfb/data"
_mpfb = next(k for k in sys.modules if k.endswith(".mpfb"))
MPFB = pathlib.Path(sys.modules[_mpfb].__file__).parent
HumanService = importlib.import_module(_mpfb + ".services.humanservice").HumanService
TargetService = importlib.import_module(_mpfb + ".services.targetservice").TargetService


def uno(patron, donde=DATOS):
    r = sorted(glob.glob(str(donde / patron), recursive=True))
    if not r:
        raise SystemExit(f"no está {patron} en {donde}")
    return r[0]


def buscar(relativa):
    """Un archivo de arte/personas. PERSONAS_DE=/otra/copia/arte/personas:... prueba lo de otras copias sin traerlo: gana la primera que lo tenga."""
    lugares = [pathlib.Path(p) for p in os.environ.get("PERSONAS_DE", "").split(":") if p] + [pathlib.Path(__file__).parent]
    return next((p / relativa for p in lugares if (p / relativa).exists()), None)


def modulo(relativa):
    """Ese archivo, como módulo; lo que importa se busca primero al lado suyo."""
    f = buscar(relativa)
    if not f:
        raise SystemExit(f"no está arte/personas/{relativa}")
    for d in (f.parent, f.parent.parent):
        if (d / "base.py").exists() or d == f.parent:
            if str(d) not in sys.path:
                sys.path.append(str(d))
    nombre = relativa.replace("/", "_").removesuffix(".py")
    if nombre in sys.modules:
        return sys.modules[nombre]
    esp = importlib.util.spec_from_file_location(nombre, f)
    m = sys.modules[nombre] = importlib.util.module_from_spec(esp)
    esp.loader.exec_module(m)
    return m


def leer(etnia):
    """Las PERSONAS de rasgos/ETNIA.py."""
    return modulo(f"rasgos/{etnia}.py").PERSONAS


# cada gesto, qué músculos son (data/targets/expression/units). Ninguno abre la boca: adentro no hay dientes
GESTOS = {"sonrisa": ("mouth-corner-puller",), "labios_apretados": ("mouth-compression",), "comisuras_abajo": ("mouth-depression",), "trompa": ("mouth-protusion",),
          "cejas_pena": ("eyebrows-left-inner-up", "eyebrows-right-inner-up"), "cejas_abajo": ("eyebrows-left-down", "eyebrows-right-down"), "cejas_arriba": ("eyebrows-left-up", "eyebrows-right-up"),
          "ceja_izquierda": ("eyebrows-left-up",), "ceja_derecha": ("eyebrows-right-up",), "entrecierra": ("eye-left-slit", "eye-right-slit"), "parpado": ("eye-left-closure", "eye-right-closure"),
          "ojos_abiertos": ("eye-left-opened-up", "eye-right-opened-up")}
ASIMETRIAS = ("brown-1", "brown-2", "eye-1", "eye-4", "jaw-1", "jaw-2", "mouth-1", "mouth-2", "nose-1", "nose-2", "cheek-1", "cheek-2", "temple-1", "ear-1", "top-1")


def _todos_los_rasgos(q):
    """Los de la ficha, más los de su gesto y sus asimetrías."""
    r = dict(q.get("rasgos", {}))
    de = max(q["origen"], key=q["origen"].get)
    for g, k in q.get("gesto", {}).items():
        for m in GESTOS[g]:
            r[f"units/{de}/{m}"] = k
    azar = random.Random(q["nombre"])
    for a in ASIMETRIAS if q.get("asimetria") else ():
        r[f"asym-{a}-{azar.choice('lr')}"] = q["asimetria"] * azar.uniform(.2, 1)
    return r


def persona(q, nombre=None, piel="ENHANCED_SSS"):
    """Sólo el cuerpo con su piel (piel="GAMEENGINE" para exportar). Lo demás, con pelo_y_cara()."""
    d = TargetService.get_default_macro_info_dict()
    d.update(gender=q.get("sexo", 1.0), age=q["edad"], muscle=q.get("musculo", .65), weight=q.get("peso", .5), height=q.get("alto", .5),
             proportions=q.get("proporciones", .6), race={"caucasian": 0, "asian": 0, "african": 0, **q["origen"]})
    b = HumanService.create_human(macro_detail_dict=d)
    b.name = nombre or q["nombre"]
    for t, v in _todos_los_rasgos(q).items():
        TargetService.load_target(b, _rasgo(t), weight=v, name=t.replace("/", "_"))
    if piel:
        HumanService.set_character_skin(uno(f"skins/{q['piel']}/*.mhmat"), b, skin_type=piel)
    return b


def _rasgo(t):
    r = glob.glob(str(MPFB / "data/targets/*" / (t + ".target.gz"))) + glob.glob(str(DATOS / "targets/**" / (t + ".target")), recursive=True)
    if not r:
        raise SystemExit(f"no hay ningún rasgo {t!r} (están en {MPFB}/data/targets y {DATOS}/targets)")
    return r[0]


def pelo_y_cara(b, q):
    """Ojos, cejas, pestañas, pelo y barba de los paquetes. Son láminas con transparencia: para el juego puede convenir otra cosa."""
    poner = lambda patron, clase: HumanService.add_mhclo_asset(uno(patron), b, asset_type=clase, subdiv_levels=0)
    poner("eyes/low-poly/*.mhclo", "Eyes")
    poner(f"eyebrows/{q.get('cejas', 'eyebrow001')}/*.mhclo", "Eyebrows")
    poner("eyelashes/eyelashes01/*.mhclo", "Eyelashes")
    if q.get("pelo"):
        poner(f"hair/{q['pelo']}/*.mhclo", "Hair")
    if q.get("barba"):
        poner(f"clothes/{q['barba']}/*.mhclo", "Clothes")


def metros(b):
    e = b.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return max((e.matrix_world @ v.co).z for v in e.data.vertices)
