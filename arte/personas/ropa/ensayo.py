"""Ropa de ensayo, para mirar los movimientos con armas y con capa: no es de ninguna etnia y no va a la partida.
    arte/personas/construir.sh normanda --ropa=ensayo --como=persa       y después ./sk godot revision_gente ... --etnias=persa --aspectos=soldado
Al terminar, borrar lo que dejó (git status) y volver a hacer la etnia. GPL-3.0-or-later."""
import numpy as np

import base
import esqueleto as E
import prendas as R
from prendas import Prenda

A = lambda *p: np.array(p, float)


def espada(c=None):
    o = E.ORIGEN["espada"]
    mango = R.tubo([o + A(0, 0, z) for z in (-.045, -.02, 0, .02)], [.0075, .0085, .0085, .0078])
    pomo = R.tubo([o + A(0, 0, z) for z in (-.062, -.056, -.050, -.044)], [.004, .011, .011, .004])
    guarda = R.tubo([o + A(x, 0, .024) for x in (-.045, -.02, 0, .02, .045)], [.0045, .005, .006, .005, .0045])
    return [Prenda("hoja", R.hoja(o), lambda L: R.metal(L, (.66, .67, .69), .3), pesos="espada", tris=(120, 40, 12)),
            Prenda("mango", mango, lambda L: R.cuero(L, (.20, .12, .07)), pesos="espada", tris=(90, 24, 8)),
            Prenda("pomo", pomo, lambda L: R.metal(L, (.55, .52, .45)), pesos="espada", tris=(80, 20, 0)),
            Prenda("guarda", guarda, lambda L: R.metal(L, (.55, .52, .45)), pesos="espada", tris=(80, 20, 8))]


def escudo(c=None):
    a = np.arange(28) / 28 * 2 * np.pi
    x, z = .155 * np.sin(a), np.cos(a)
    z = np.where(z > 0, .155 * z, .33 * z)
    x = x * np.where(z < 0, np.clip(1 - (z / -.34) ** 2 * .75, 0, 1), 1)

    def pinta(L):
        R.madera(L, (.80, .76, .66))
        L.reino = np.where(np.abs(L.P[..., 0] - E.ORIGEN["escudo"][0]) > .02, 1.0, 0.0)
        L.color = np.where(L.reino[..., None] > .5, .85, L.color)
    return Prenda("escudo", R.plancha(E.ORIGEN["escudo"], np.stack([x, z], 1)), pinta, pesos="escudo", tris=(420, 120, 40))


def lanza(c=None):
    o = E.ORIGEN["espada"]
    asta = R.tubo([o + A(0, 0, z) for z in np.linspace(-.62, .60, 9)], .0075, 8)
    return [Prenda("asta", asta, lambda L: R.madera(L), pesos="espada", tris=(140, 40, 16)),
            Prenda("moharra", R.hoja(o + A(0, 0, .58), .13, .030, .004, 0, .35), lambda L: R.metal(L), pesos="espada", tris=(100, 30, 10))]


def capa(c):
    """Una capa rígida a sus dos huesos, para ver cómo la llevan."""
    n, k = 13, 12
    x = np.linspace(-1, 1, n)
    z = np.linspace(.812, .20, k)
    p = np.array([[[a * np.interp(b, (.2, .7, .812), (.19, .150, .105)), np.interp(b, (.2, .56, .76, .812), (.125, .105, .080, .045)) - .035 * a * a, b] for b in z] for a in x])
    m = R._tira(p, (x + 1) / 2 * .6, (z[0] - z) / (z[0] - z[-1]), lambda V: V * [1, 0, 1])
    b = np.clip((.60 - m["V"][:, 2]) / .08, 0, 1)
    m["W"] = np.zeros((len(m["V"]), len(E.HUESOS)))
    m["W"][:, R.H["capa"]], m["W"][:, R.H["capa_baja"]] = 1 - b, b
    return Prenda("capa", m, lambda L: R.pano(L, (.5, .2, .15)), tris=(260, 120, 40))


_vestido = lambda c: base.modulo("ropa/normanda.py").aldeano(c)
ASPECTOS = {"soldado": dict(persona=0, maneras=(), prendas=lambda c: [_vestido(c), espada(), escudo()]),
            "general": dict(persona=0, maneras=("asta", "dos", "jabalina"), prendas=lambda c: [_vestido(c), lanza(), capa(c)]),
            "rey": dict(persona=0, maneras=("arma", "sable", "arco"), prendas=lambda c: [_vestido(c), espada()])}
