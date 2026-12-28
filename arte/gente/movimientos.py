"""Los movimientos de toda la gente, en un solo archivo: frente3d/arte/gente/movimientos.glb.

Salen de los del soldado normando (arte/normandos/soldado/animar.py): las piernas y el tronco son los mismos, y acá se le cambian los
brazos y lo que lleva. Cada variante se llama "movimiento__manera"; una persona dice sus maneras en orden (etnias/*.py) y para cada
movimiento usa la primera que lo tenga, o el del soldado. Ejemplo: la maya es ("arma", "suelto").

  Cómo anda y espera   arma (en la mano, colgando), escudo_arma, asta (parada al costado), escudo_asta, libre (sin nada en las manos),
                       hombro (la herramienta al hombro derecho), carga (tablas al izquierdo), rollo (leyendo)
  Cómo pelea           (nada: con escudo, como el soldado), suelto (sin escudo), dos (el asta con las dos manos), sable (espada a dos manos)
  Tiro                 (nada: ballesta), arco, jabalina

blender --background -t 4 --python movimientos.py [-- --salida RUTA] [--solo quieto__arma,...]
Con python solo, revisa que ningún brazo se estire de más. 7k-moderno. GPL-3.0-or-later.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import piezas
import numpy as np
import animar as A
from animar import (G_PUNO, G_HOJA, avanzar, atacar_1, atacar_2, brazo_colgando, caminar, cos, cubrirse, golpeado, guardia, guardia_2, morir, quieto, quieto_3, sen, tirar)
from pose import Pose, X, Y, Z, curva, giro
from superficies import suave, unidad

V = lambda *a: np.array(a, float)
SALIDA = piezas.RAIZ / "frente3d/arte/gente/movimientos.glb"


# ---------------------------------------------------------------- brazos
def sin_escudo(P):
    for d in (P.R, P.h, P.esc):
        d.pop("escudo", None)


def pecho(P, *p):
    return P.punto("pecho", p)


def colgado(P, l, f, anda, hacia=None):
    """Suelto al costado; andando, contra la pierna de su lado. hacia: la dirección de lo que lleva."""
    if anda:
        va = -cos(f - .03) * (1 if l == "d" else -1)
        k = 1 if hacia is None else .55
        brazo_colgando(P, l, -3 + 24 * va * k, 15 - 2 * va, 30 + 11 * va * k, cruza=.13 + .09 * va)
    else:
        r = sen(2 * f + (.1 if l == "d" else .16))
        brazo_colgando(P, l, 4 + r, 16 + .8 * r, 26)
    if hacia is not None:
        P.brazo_mango(l, P.mango(l) + V(0, -.020, .035), P.R["pecho"] @ V(-.30 if l == "d" else .30, 1, -.35), P.R["cadera"] @ V(*hacia))


def en_cadera(P, l):
    s = -1 if l == "d" else 1
    P.brazo(l, P.punto("cadera", (s * .142, -.028, .560)), V(s, .42, -.05), palma=V(-s * .9, -.3, .4))


def lee(P, f, anda):
    """El rollo abierto delante del pecho; parado, lo tiene con las dos manos."""
    pos = pecho(P, .012, -.235, .628 + .004 * sen(2 * f))
    R = P.escudo(pos, P.R["pecho"] @ V(0, .34, .94), P.R["pecho"] @ V(0, -.94, .34))
    P.brazo_mango("i", pos + R @ V(-.098, .012, -.040), V(.60, .30, -.75), P.R["pecho"] @ V(-.25, -.5, .8))
    if anda:
        colgado(P, "d", f, True)
    else:
        P.brazo_mango("d", pos + R @ V(.098, .012, -.040), V(-.60, .30, -.75), P.R["pecho"] @ V(.25, -.5, .8))
    P.espada_en_mano(False)


def de_plano(P):
    """Colgando, la hoja va acostada: es como se la ve desde arriba."""
    P.R["espada"] = P.R["espada"] @ giro(Z, 90)


def lleva(manera, cual):
    """cual: 1, 2 o 3 (esperando) o "anda"."""
    anda = cual == "anda"
    base = caminar if anda else quieto_3 if cual == 2 else quieto

    def fn(t, T):
        f = t / T
        P = base(t, T)
        P.vaina(manera == "libre", (-9 * cos(f + .4) - 6 if anda else 0, 0))
        escudo = manera.startswith("escudo")
        bote = .006 * cos(2 * f - .4) if anda else .002 * sen(2 * f)
        if not escudo:
            sin_escudo(P)
            if manera != "carga":
                if cual == 2:
                    en_cadera(P, "i")
                else:
                    colgado(P, "i", f, anda)
        if manera.endswith("arma"):
            if cual == 3:
                P.brazo_mango("d", pecho(P, -.190, -.150, .640), V(-.70, .35, -.65), P.R["pecho"] @ V(-.16, .72, .68))
            else:
                colgado(P, "d", f, anda, (-.14, -.90, -.36))
            P.espada_en_mano(True, inclina=0)
            if cual != 3:
                de_plano(P)
        elif manera.endswith("asta"):
            y = .022 * cos(f - .1) if anda else 0
            P.brazo_mango("d", pecho(P, -.205, -.118 + y, .600 + bote), V(-.62, .55, -.60), V(-.05, .03 + 1.4 * y, 1))
            P.espada_en_mano(True, inclina=0)
            if cual == 3 and not escudo:
                P.brazo_mango("i", pecho(P, -.150, -.175, .700), V(.55, -.30, -.70), V(.3, 0, 1))
        elif manera == "hombro":
            P.brazo_mango("d", pecho(P, -.200, -.132, .632 + bote), V(-.70, .35, -.65), P.R["pecho"] @ V(-.20 + .02 * sen(f), .70, .68))
            P.espada_en_mano(True, inclina=0)
        elif manera == "carga":
            P.brazo("i", pecho(P, .168, -.150, .775 + bote), V(.75, -.10, -.65), palma=V(-.25, -.1, 1))
            colgado(P, "d", f, anda, (-.12, -.90, -.38))
            P.espada_en_mano(True, inclina=0)
        elif manera == "rollo":
            lee(P, f, anda)
        else:                                                    # libre
            if cual == 3:                                        # las manos juntas adelante
                P.brazo("d", pecho(P, -.050, -.128, .545), V(-.75, .45, -.4), palma=V(.6, .7, 0))
                P.brazo("i", pecho(P, .046, -.142, .553), V(.75, .45, -.4), palma=V(-.6, .7, 0))
            elif cual != 2:
                colgado(P, "d", f, anda)
            P.espada_en_mano(False)
        P.faldas()
        return P
    return fn


# ---------------------------------------------------------------- pelear
def suelto(base):
    """Sin escudo: el brazo izquierdo queda en guardia, donde lo tendría."""
    def fn(t, T):
        P = base(t, T)
        sin_escudo(P)
        return P
    return fn


def _dos(base, der, izq, codo_d=(-.60, .60, -.50), codo_i=(.60, .10, -.80), al_pecho=False):
    """El asta con las dos manos: dónde va cada una; la punta sale del lado de la izquierda."""
    def fn(t, T):
        P = base(t, T)
        sin_escudo(P)
        d, i = (np.asarray(q(t, T) if callable(q) else q, float) for q in (der, izq))
        if al_pecho:
            d, i = P.punto("pecho", d), P.punto("pecho", i)
        P.brazo_mango("d", d, V(*codo_d), i - d)
        P.espada_en_mano(True, inclina=0)
        P.brazo_mango("i", P.mango("d") + unidad(i - d) * np.linalg.norm(i - d), V(*codo_i), i - d)
        return P
    return fn


def _sable(base, puno, hoja, al_pecho=False):
    """Las dos manos en el mango, una abajo de la otra."""
    def fn(t, T):
        P = base(t, T)
        sin_escudo(P)
        p, h = (np.asarray(q(t, T) if callable(q) else q, float) for q in (puno, hoja))
        if al_pecho:
            p, h = P.punto("pecho", p), P.R["pecho"] @ h
        P.brazo_mango("d", p, V(-.75, .30, -.55), h)
        z = P.espada_en_mano(True, inclina=0)
        P.brazo_mango("i", P.mango("d") - z * .062, V(.75, .25, -.60), z)
        return P
    return fn


def pasa(*claves):
    return lambda t, T: curva(t, [(k[0] if k[0] >= 0 else T, k[1]) for k in claves])


_D, _I = (-.135, .030, .550), (.010, -.235, .665)              # manos en guardia con el asta
ASTA = {
    "guardia": _dos(guardia, lambda t, T: V(*_D) + [0, 0, .006 * sen(t / T)], lambda t, T: V(*_I) + [0, 0, .008 * sen(t / T + .1)]),
    "guardia_2": _dos(guardia_2, lambda t, T: V(-.170, .080, .640 + .006 * sen(t / T)), lambda t, T: V(-.010, -.180, .705)),
    "avanzar": _dos(avanzar, (-.165, -.030, .590), (.050, -.215, .720), al_pecho=True),
    # lanzazo: se recoge y sale derecho
    "atacar_1": _dos(atacar_1, pasa((0, _D), (.12, (-.175, .120, .610)), (.20, (-.180, .150, .625)), (.30, (-.110, -.060, .640)), (.355, (-.060, -.185, .650)), (.42, (-.060, -.180, .640)), (-1, _D)),
                     pasa((0, _I), (.12, (-.030, -.140, .680)), (.20, (-.035, -.110, .690)), (.30, (.000, -.325, .675)), (.355, (.015, -.440, .665)), (.42, (.015, -.435, .650)), (-1, _I))),
    # de arriba abajo
    "atacar_2": _dos(atacar_1, pasa((0, _D), (.10, (-.150, .020, .780)), (.20, (-.110, .050, .930)), (.28, (-.080, -.060, .900)), (.355, (-.050, -.180, .660)), (.43, (-.045, -.170, .560)), (-1, _D)),
                     pasa((0, _I), (.10, (.010, -.160, .900)), (.20, (.030, -.090, 1.080)), (.28, (.030, -.260, 1.000)), (.355, (.030, -.420, .620)), (.43, (.035, -.390, .430)), (-1, _I))),
    "cubrirse": _dos(cubrirse, pasa((0, _D), (.11, (-.190, -.150, .660)), (.20, (-.190, -.110, .660)), (-1, _D)), pasa((0, _I), (.11, (.130, -.200, .800)), (.20, (.130, -.160, .790)), (-1, _I))),
    "golpeado": _dos(golpeado, (-.150, -.020, .580), (.030, -.215, .650), al_pecho=True),
}
_P, _H = (-.030, -.195, .600), (.02, -.42, .90)
SABLE = {
    "guardia": _sable(guardia, lambda t, T: V(*_P) + [0, 0, .006 * sen(t / T)], lambda t, T: V(*_H) + [.03 * sen(t / T), 0, 0]),
    "guardia_2": _sable(guardia_2, lambda t, T: V(-.120, -.060, .850 + .006 * sen(t / T)), (.05, .30, .95)),
    "avanzar": _sable(avanzar, (-.105, -.165, .590), (-.10, .35, .93), al_pecho=True),
    "atacar_1": _sable(atacar_1, pasa((0, _P), (.10, (-.060, -.110, .820)), (.20, (-.050, -.020, .980)), (.28, (-.030, -.170, .940)), (.355, (.000, -.330, .660)), (.43, (.015, -.270, .490)), (-1, _P)),
                       pasa((0, _H), (.10, (0, .10, 1)), (.20, (.0, .82, .55)), (.28, (0, -.20, 1)), (.355, (.0, -.99, .02)), (.43, (.05, -.80, -.55)), (-1, _H))),
    "atacar_2": _sable(atacar_2, pasa((0, _P), (.10, (.040, -.160, .720)), (.19, (.090, -.100, .800)), (.27, (.060, -.230, .760)), (.355, (-.040, -.330, .650)), (.43, (-.160, -.200, .520)), (-1, _P)),
                       pasa((0, _H), (.10, (.40, .10, .90)), (.19, (.62, .58, .52)), (.27, (.50, -.60, .60)), (.355, (-.15, -.98, .05)), (.43, (-.78, -.50, -.35)), (-1, _H))),
    "cubrirse": _sable(cubrirse, pasa((0, _P), (.11, (-.140, -.190, .800)), (.20, (-.135, -.150, .790)), (-1, _P)), pasa((0, _H), (.11, (.92, -.10, .38)), (.20, (.90, .05, .42)), (-1, _H))),
    "golpeado": _sable(golpeado, (-.070, -.170, .590), (-.20, -.20, .95), al_pecho=True),
}


# ---------------------------------------------------------------- tirar: 11 cuadros de cadencia
SUELTA_ARCO, SUELTA_JABALINA = .44, .60                      # la flecha persa y la egipcia salen en el cuadro 6; la lanza zulú, en el 8


def arco(t, T):
    P = Pose()
    k = lambda *c: curva(t, c)
    a = k((0, 0), (.13, .9), (.20, 1), (.62, 1), (.80, 0), (T, 0))
    tensa = k((0, 0), (.14, 0), (.36, 1), (SUELTA_ARCO, 1), (SUELTA_ARCO + .035, .82), (.62, .6), (T, 0))
    P.tronco(pos=(0, .004 - .010 * a, -.028), cadera=(2, -30 - 18 * a, 0), columna=(1, -13 * a, 0), pecho=(-1 - 2 * a, -15 * a, 0), cabeza=(3, -4 * a, -6 * a), mirada=.95)
    P.hombro("d", 8 * a, -4 * a)
    P.hombro("i", 5 * a, 6 * a)
    P.pierna("d", (-.070, .098, 0), 0, -58, rodilla=(-.8, -1, .1))
    P.pierna("i", (.052, -.096, 0), 0, -6, rodilla=(.05, -1, .1))
    o = V(.120, -.170, .500) * (1 - a) + V(.045, -.345, .770) * a
    ade = unidad(V(.25, -.90, -.35) * (1 - a) + V(-.02, -1, .03) * a)
    arr = V(.45 * (1 - a) - .16, 0, 1)
    arr = unidad(arr - ade * np.dot(arr, ade))
    R = np.stack([np.cross(-ade, arr), -ade, arr], 1)
    P.brazo_mango("i", o, V(.45, .25, -.80), arr)
    o = P.mango("i")
    P.suelto("ballesta", o, R, 1.10)
    cuerda = o - ade * .150 + V(0, 0, .010)
    cara = pecho(P, -.050, -.075, .815)
    m = cuerda * (1 - tensa) + cara * tensa
    if t < .13:                                                # la mano sube con la flecha
        m = m * (t / .13) + pecho(P, -.150, -.120, .600) * (1 - t / .13)
    if t > .62:
        b = float(suave(.62, .85, t))
        m = m * (1 - b) + pecho(P, -.150, -.120, .600) * b
    P.brazo_mango("d", m, V(-.80, .60, .15), V(.20, -.25, .95))
    m = P.mango("d")
    if .05 < t < SUELTA_ARCO:
        d = unidad(o - m)
        e = unidad(np.cross(d, Z))
        P.suelto("escudo", m + d * .12, np.stack([e, -d, np.cross(e, -d)], 1))
    P.espada_en_mano(False)
    P.faldas()
    P.vaina(True, (0, 0))
    return P


def jabalina(t, T):
    P = Pose()
    c = lambda *k: curva(t, k)
    P.tronco(pos=c((0, (0, 0, -.036)), (.34, (-.012, .050, -.046)), (.60, (.006, -.070, -.062)), (.72, (.008, -.074, -.066)), (T, (0, 0, -.036))),
             cadera=(c((0, 4), (.34, -4), (.60, 14), (T, 4)), c((0, -20), (.34, -46), (.60, 2), (T, -20)), 0), columna=(c((0, 3), (.34, -6), (.60, 9), (T, 3)), c((0, -3), (.34, -16), (.60, 12), (T, -3)), 0),
             pecho=(c((0, 3), (.34, -7), (.60, 9), (T, 3)), c((0, -3), (.34, -18), (.60, 14), (T, -3)), c((0, 0), (.34, -8), (.60, 5), (T, 0))), cabeza=(4, 0, 0), mirada=.92)
    P.hombro("d", c((0, 2), (.34, 14), (.60, 10), (T, 2)), 4)
    P.pierna("d", A.G_PIES["d"], c((0, 0), (.40, 8), (.60, 30), (.74, 30), (T, 0)), -28, rodilla=(-.45, -1, .1))
    P.pierna("i", c((0, A.G_PIES["i"]), (.24, (.080, -.130, .035)), (.40, (.082, -.200, 0)), (.76, (.082, -.200, 0)), (T, A.G_PIES["i"])), c((0, 0), (.24, -8), (.40, 0), (T, 0)), 8, rodilla=(.12, -1, .1))
    puno = c((0, (-.200, -.110, .640)), (.16, (-.235, .020, .860)), (.34, (-.225, .150, .930)), (.50, (-.165, -.120, .985)), (.60, (-.090, -.330, .900)), (.70, (-.030, -.300, .640)), (T, (-.200, -.110, .640)))
    hoja = c((0, (-.10, -.30, .95)), (.16, (.04, -.96, .35)), (.34, (.10, -1, .28)), (.60, (.02, -1, .06)), (.72, (.10, -.90, -.30)), (T, (-.10, -.30, .95)))
    P.brazo_mango("d", puno, V(-.70, .55, c((0, -.6), (.34, .35), (.60, .1), (T, -.6))), hoja)
    P.espada_en_mano(t < SUELTA_JABALINA or t > T - .06, inclina=0)
    P.escudo(A.G_ESC + c((0, (0, 0, 0)), (.34, (.0, -.030, .050)), (.62, (.140, .060, -.030)), (T, (0, 0, 0))), c((0, A.G_CARA), (.62, (.85, -.70, .05)), (T, A.G_CARA)), A.G_ALTO)
    P.brazo_escudo(codo=A.codo_escudo(P))
    P.faldas()
    P.vaina(False, (0, 0))
    return P


# ---------------------------------------------------------------- la lista
CLIPS = dict(A.CLIPS)
for _m in ("arma", "escudo_arma", "asta", "escudo_asta", "libre", "hombro", "carga", "rollo"):
    for _c, _n, _T in ((1, "quieto", 4.0), (2, "quieto_2", 4.0), (3, "quieto_3", 4.0), ("anda", "caminar", .5)):
        CLIPS[f"{_n}__{_m}-loop"] = (lleva(_m, _c), _T)
for _n in ("guardia-loop", "guardia_2-loop", "avanzar-loop", "atacar_1", "atacar_2", "cubrirse", "golpeado", "morir"):
    _b, _l = _n.removesuffix("-loop"), "-loop" if _n.endswith("-loop") else ""
    CLIPS[f"{_b}__suelto{_l}"] = (suelto(A.CLIPS[_n][0]), A.CLIPS[_n][1])
    for _m, _d in (("dos", ASTA), ("sable", SABLE)):
        if _b in _d:
            CLIPS[f"{_b}__{_m}{_l}"] = (_d[_b], A.CLIPS[_n][1])
CLIPS["morir__dos"] = CLIPS["morir__sable"] = CLIPS["morir__suelto"]          # si no, el que no lleva escudo muestra lo que tenga en ese hueso: la flecha
CLIPS["ballesta__arco"], CLIPS["ballesta__jabalina"] = (arco, 11 / 12), (jabalina, 11 / 12)
FPS = 30                                                        # los cuadros de la textura de la tropa: ni uno de más


def esqueleto():
    """El del soldado (construir.py)."""
    import bpy
    from mathutils import Vector
    dat = bpy.data.armatures.new("esqueleto")
    ob = bpy.data.objects.new("esqueleto", dat)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (a, b, padre) in piezas.HUESOS.items():
        eb = dat.edit_bones.new(n)
        eb.head, eb.tail = Vector(a), Vector(b)
        d = np.array(b, float) - np.array(a, float)
        eb.align_roll(Vector((0, -1, 0)) if abs(d[1]) < .8 * np.linalg.norm(d) else Vector((0, 0, 1)))
        if padre:
            eb.parent = dat.edit_bones[padre]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def main():
    import bpy
    arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    salida = piezas.pathlib.Path(arg[arg.index("--salida") + 1]) if "--salida" in arg else SALIDA
    bpy.ops.wm.read_factory_settings(use_empty=True)
    esq = esqueleto()
    # sin una malla no hay piel, y sin piel el .glb no dice cómo es la pose de modelado
    me = bpy.data.meshes.new("nada")
    n = len(piezas.HUESOS)
    me.from_pydata([(i * .001, 0, 0) for i in range(n + 2)], [], [(i, i + 1, i + 2) for i in range(n)])
    ob = bpy.data.objects.new("nada", me)
    bpy.context.collection.objects.link(ob)
    for i, h in enumerate(piezas.HUESOS):
        ob.vertex_groups.new(name=h).add([i] if i else [0, n, n + 1], 1.0, "REPLACE")
    ob.parent = esq
    ob.modifiers.new("esqueleto", "ARMATURE").object = esq
    A.CLIPS, A.FPS = CLIPS, FPS
    A.todas(esq)
    salida.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(salida), export_format="GLB", export_animations=True, export_yup=True, export_animation_mode="ACTIONS", export_force_sampling=False,
                              export_optimize_animation_size=True, export_def_bones=False, export_materials="NONE", export_normals=False, export_texcoords=False)
    print("GENTE movimientos:", len(CLIPS), "en", salida.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    if "bpy" in sys.modules or "--background" in sys.argv:
        main()
    else:
        peor = {}
        for n, (fn, T) in CLIPS.items():
            for i in range(9):
                P = fn(T * i / 8 * .999, T).cerrar()
                for l in "di":
                    d = np.linalg.norm(P.h[f"mano_{l}"] - P.h[f"brazo_{l}"]) / .294
                    peor[n] = max(peor.get(n, 0), d)
        print(len(peor), "movimientos; los más estirados:", sorted(((round(v, 3), k) for k, v in peor.items()), reverse=True)[:12])
