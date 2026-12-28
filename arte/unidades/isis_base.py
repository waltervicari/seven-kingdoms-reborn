"""El cuerpo, la cara y la piel de Isis, de la base humana (arte/personas): los deja en .sk/unidades/isis_base.npz, y de ahí los toma isis_cuerpo.py, que la pone en vuelo y la
viste. Lo corre construir.sh, con el Blender de arte/personas/blender.sh. Nunca se guarda ni se muestra un cuerpo sin ropa: esto son puntos y colores sueltos, y la
imagen que llega al juego sólo tiene piel en la cara, el cuello, los hombros, los brazos, las manos y los pies. A diferencia de la gente, cada dedo tiene sus tres huesos,
para que las manos tengan gesto (al juego van juntos). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import json
import os
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI.parent / "personas"), str(AQUI)]

import numpy as np  # noqa: E402

import base  # noqa: E402
import cuerpo as CU  # noqa: E402
import isis_cara as Q  # noqa: E402

DEDOS = {"thumb": "pulg", "index": "indi", "middle": "mayo", "ring": "anul", "pinky": "meni"}
for a, b in (("r", "d"), ("l", "i")):
    for de, a_ in DEDOS.items():
        for j in (1, 2, 3):
            CU.NOMBRES.append(f"{a_}{j}_{b}")
            CU._DE[f"{de}_0{j}_{a}"] = {f"{a_}{j}_{b}": 1}
            CU._CON[f"{a_}{j}"] = "mano"

dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
# La cara: medida contra una mujer adulta (isis_cara.medidas). Los labios, atrás de la recta que va de la nariz al mentón; los ojos, grandes y algo rasgados, con el párpado apenas caído.
FICHA = dict(nombre="isis", sexo=0.0, origen=dict(caucasian=.50, african=.25, asian=.25), edad=.52, musculo=.60, peso=.36, proporciones=1.0, asimetria=.02, mirada=(0, 0),
             rasgos={**dos("eye-scale-incr", .9), **dos("eye-corner2-up", .75), **dos("eye-trans-out", .55), **dos("eye-eyefold-down", .1), "head-oval": .65, "head-scale-horiz-decr": .24, "head-scale-vert-incr": .12,
                     "head-fat-decr": .35, "head-diamond": .25, "forehead-scale-vert-incr": .1, "chin-width-decr": .62, "chin-prominent-incr": .3, "nose-width3-decr": .45, "nose-width2-decr": .3, "nose-point-width-decr": .45,
                     "nose-scale-horiz-decr": .15, "nose-greek-incr": .3, "nose-hump-incr": .15, **dos("cheek-bones-incr", .5), **dos("cheek-volume-decr", .2), "mouth-trans-backward": .3, "mouth-scale-depth-decr": .35,
                     "mouth-cupidsbow-incr": .5, "mouth-lowerlip-height-decr": .25, "mouth-scale-horiz-incr": .55},
             gesto=dict(parpado=.12, sonrisa=.36), piel="young_caucasian_female", tez="#cf9d74", rubor=.22, contraste=.72, relieve=1.0, poros=.70, ojos="brown", iris="#53301a",
             ojo_blanco=(.95, .92, .88), pelo_color="#0c0a0a", cejas_forma=dict(grosor=.6, arco=1.0, fuerza=.12), pestanas=1.0, delineado=0, labios=(.86, .60, .62), corto=dict(tipo="rapado", fuerza=.2))

if os.environ.get("PRUEBA_CARA"):                                # para comparar caras: lo que cambia de la ficha, y dónde dejarla
    q = json.loads(os.environ["PRUEBA_CARA"])
    FICHA["rasgos"] = q.pop("rasgos", FICHA["rasgos"])
    FICHA |= q
c = CU.hacer(FICHA)
m = c.malla
N_ = CU.NOMBRES
color, normal = c.cara.piel()
m["V"], linea = Q.cerrar(m["V"], m["T"], .8985)
# dónde se dobla cada dedo: donde dos huesos mandan por igual
nudos = {}
for l in "di":
    for d in DEDOS.values():
        for j in (1, 2, 3):
            w = np.minimum(m["W"][:, N_.index(f"{d}{j}_{l}")], m["W"][:, N_.index(f"{d}{j - 1}_{l}" if j > 1 else f"mano_{l}")])
            nudos[f"{d}{j}_{l}"] = (m["V"] * w[:, None]).sum(0) / max(w.sum(), 1e-9) if w.max() > .05 else np.full(3, np.nan)
print({k: v.round(3).tolist() for k, v in nudos.items() if k.endswith("i")})
SALE = pathlib.Path(os.environ.get("ISIS_BASE", AQUI.parents[1] / ".sk/unidades/isis_base.npz"))
SALE.parent.mkdir(parents=True, exist_ok=True)
o = c.ojos
np.savez_compressed(SALE, V=m["V"], T=m["T"], UV=m["UV"], W=m["W"], N=m["N"], isla=m["isla"], nombres=np.array(N_), nudos=np.array(list(nudos.values())), de_nudo=np.array(list(nudos)),
                    piel_color=color.astype(np.float32), piel_normal=normal.astype(np.float32), piel_rug=c.cara.rugosidad()[..., 1].astype(np.float32),
                    foto=np.clip(c.cara.fuente(FICHA["piel"])[0] * c.cara.tono(), 0, 1).astype(np.float32), ojos=np.array([[*q, r] for q, r in c.cara.largo_ojo]), cabeza_l=c.cabeza[0], cabeza_t=c.cabeza[1], alto=c.alto,
                    ojo_V=o["V"], ojo_T=o["T"], ojo_UV=o["UV"], labios=c.cara.labios.astype(np.float16), ojo_im=o["imagen"][..., :3].astype(np.float32), caras=c.caras, boca=linea)
print(f"  la persona: {len(m['T'])} triángulos; {len(o['T'])} los ojos")
