"""Las herramientas que los oficios normandos no usan, para mirarlas en la mano. Las que no entran (martillo, pala, almádena, libro) van en lugar de otra: se cambia el nombre. No va al juego:

    arte/personas/construir.sh normanda constructor minero obrero cientifico --rapido --ropa=muestrario_oficios --como=persa      # y después, git checkout y clean de lo que deja

7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import fundas as F
import guardarropa as G
import herramientas as Q
import medidas
import normanda as N
import telas as T
from entrega import entregar_todo


def _base(c):
    k = medidas.de(c)
    abajo = N._abajo(k, T.PARDO)
    t = G.tunica(k, T.lana("reino"), ruedo=.62, holgura=1.2, vuelo=1.5, nombre="sayo", pesa="falda", cruza=.12, borra=("brazo",)).cortar(.0135)
    N._con_cinto(k, t, 1.045, segundos=2.0, encima_de=abajo[:1])
    campo = t.capa.copia().tela(*t.cerrada())
    cinto, aro, d = F.cincha("cinto", campo, 1.045, .040, T.correa())
    return k, [*abajo, t, cinto], t, campo, aro, d


def _arco():
    m = T.corteza(T.rgb(.40, .24, .12))
    return [G.arco(m, T.lana(T.CREMA, dobladillo=0), pesa="ballesta"), Q.flecha(m)]


def constructor(c):
    k, r, t, campo, aro, d = _base(c)
    return entregar_todo(r + Q.cinto_de_herramientas(aro, d, campo=campo, cuelga="martillo") + Q.serrucho() + Q.canas(), c)


def minero(c):
    k, r, t, campo, aro, d = _base(c)
    return entregar_todo(r + Q.morral(k, t) + Q.pico(pala_=True), c)


def obrero(c):
    k, r, t, campo, aro, d = _base(c)
    return entregar_todo(r[:-1] + [Q.mandil(k, sobre=[t])] + r[-1:] + Q.azuela() + Q.colgada(Q.martillo(), aro, d, 268) + _arco(), c)


def cientifico(c):
    k, r, t, campo, aro, d = _base(c)
    return entregar_todo(r + [Q.compas(aro, d, 150), Q.estuche(aro, d, 215)] + Q.tablilla() + Q.baston(puno=T.oro()) + _arco(), c)


ASPECTOS = {"constructor": dict(persona=1, maneras=("tablon", "martillo", "suelto"), prendas=constructor), "minero": dict(persona=1, maneras=("hombro", "pico", "suelto"), prendas=minero),
            "obrero": dict(persona=1, maneras=("arma", "martillo", "suelto", "arco_oficio"), prendas=obrero), "cientifico": dict(persona=1, maneras=("rollo", "suelto", "arco_oficio"), prendas=cientifico)}
