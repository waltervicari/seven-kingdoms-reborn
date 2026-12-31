"""El soldado normando, versión B: el de la historia, siglo XI. Casco cónico con nasal sobre la capucha de malla, cota larga, sobrevesta corta ceñida con el león y escudo de cometa.
Es una muestra para elegir; el juego sigue con el de normanda.py. Cómo mirarlo: `construir.sh normanda soldado --ropa=normanda_b --como=persa`, y después `git checkout -- frente3d/arte/personas`. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import fundas as F
import guardarropa as G
import medidas
import normanda as N
import normanda_acero as V
import numpy as np
import telas as T
from entrega import entregar_todo


def _sin_ribete_en_la_cara(pincel):
    """El ribete del reino va en los hombros y no alrededor de la cara."""
    def pintar(L):
        L.borde = np.where(L.p[..., 2] < 1.495, L.borde, 9.0).astype(np.float32)
        pincel(L)
    return pintar


def yelmo(k, chapa, fleje, hueco=.0125, baja=.030, alto=.116):
    """El casco cónico de los normandos, ceñido: sale derecho del borde y recién arriba se cierra en punta, así el fleje no hace ala. Cuatro nervios y el nasal."""
    o, n = k.J["ojos"], 48
    ca = k.tri("cabeza")
    aro = k.anillo(np.array([0, o[1] + .085, o[2] + baja]), (0, -.06, 1), (0, -1, 0), n, ca, hueco)
    c = aro.mean(0)
    h = np.array([0, .07, .14, .21, .28, .36, .45, .55, .65, .75, .85, .93, 1.0])
    f = np.interp(h, [0, .28, .45, .60, .75, .88, 1.0], [1.0, .985, .905, .775, .575, .335, .0])
    f[1:-1] = (f[:-2] + 2 * f[1:-1] + f[2:]) / 4
    P = np.array([c + (aro - c) * [x, x, 1 - y] + [0, .010 * y, y * alto] for x, y in zip(f, h)])
    d = medidas.unidad((aro - c) * [1, 1, 0])
    banda = np.array([P[i] + d * .0034 for i in (0, 1, 2, 3)])
    ps = [G._malla("copa", P, chapa, [c + [0, 0, .03]] * len(P), libre=(True, False)), G._malla("vincha", banda, fleje, [c] * 4)]
    for i in range(4):
        a = i * n // 4
        ps.append(F.cinta(f"nervio{i}", P[3:, a] + d[a] * .0012, medidas.unidad(d[a] + [0, 0, .7]), np.linspace(.024, .012, len(P) - 3), .0034, fleje))
    m = k.V[np.unique(ca)]
    m = m[np.abs(m[:, 0]) < .02]
    punta = m[m[:, 1].argmin()]
    fr = aro[n // 2]
    z = np.linspace(fr[2] + .020, punta[2] - .004, 7)
    y = np.interp(z, [punta[2], fr[2]], [punta[1] - .0075, fr[1] - .0045])
    ps.append(F.cinta("nasal", np.stack([0 * z, y, z], 1), (0, -1, .1), np.array([1.15, 1.0, .90, .88, .95, 1.1, 1.15]) * .026, .0042, fleje, bombeo=.35))
    return F.unir("yelmo", ps, pesa="cabeza", grueso=.003, dobladillo=.006, importa=2.4)


def soldado(c):
    """Las mangas del reino son las de la túnica, que salen por debajo de las de malla; también son del reino los ribetes de la malla y la sobrevesta, la franja del ruedo y el escudo."""
    k = medidas.de(c)
    z = 1.045
    lana = T.lana(T.rgb(.27, .225, .18), barro=.30, dobladillo=0)
    calzas = G.con_fondo(k, G.calzas(k, lana, arriba=.88), lana)
    vendas = G.vendas(k, T.venda(T.rgb(.36, .30, .225), barro=.30), sobre=calzas)
    zapatos = G.calzado(k, T.cuero(T.rgb(.20, .13, .085), barro=.075, dobladillo=.012))
    sayo = G.tunica(k, T.lana("reino", dobladillo=.012, gasta=.18, arruga=1.4), ruedo=.88, holgura=1.08, vuelo=1.10, arruga_manga=1.12, puno=.125, brazo=.195, nombre="sayo", pesa="falda", borra=("torso", "brazo")).cortar(.0125)
    N._con_cinto(k, sayo, z, sube=.02, dobla=8e-6, segundos=1.8, encima_de=[calzas])
    cota = G.tunica(k, T.cota(oxido=.16, ribete="reino", ancho_ribete=.020), ruedo=.545, holgura=1.15, vuelo=1.13, manga=.56, puno=.215, brazo=.235, infla=.012, pliegues=(.08, .010), nombre="cota", pesa="falda", peso=5, borra=("torso",)).cortar(.0125)
    N._con_cinto(k, cota, z, sube=.025, dobla=6e-6, segundos=2.2, separa=.008, encima_de=[calzas, sayo])
    crudo = T.lana(T.rgb(.445, .405, .33), dobladillo=0, gasta=.15, barro=.0, tinte=.8, sarga=False, relieve=1.0, rug=.86, arruga=1.6, capas=[T.figura_bordada(T.leon(.118, .0, 1.262), T.rgb(.60, .37, .07)), T.franja(-.01, .016, "reino"), T.solo_abajo(T.franja(-.01, .098, "reino")), T.solo_abajo(T.cordon(.102, .0050, T.rgb(.52, .38, .14)))])
    veste = G.tunica(k, crudo, ruedo=.725, holgura=1.17, vuelo=1.13, manga=.11, puno=.235, brazo=.250, sisa=.180, escote=(.090, .050, .012), infla=.026, pliegues=(.066, .018), nombre="sobreveste", pesa="falda", borra=("torso",)).cortar(.0125)
    N._con_cinto(k, veste, z, sube=.018, limite=.022, frunce=.76, dobla=8e-6, segundos=2.6, separa=.011, encima_de=[calzas, sayo, cota])
    x, _y, zz = np.abs(veste.P).T
    veste = G._bordes(G.recortar(veste, .176 - x + 2 * np.clip(1.28 - zz, 0, .2)))           # sin mangas, cortada derecha en el hombro
    V.despegar(veste, G._con(k, [sayo, cota]), .007)
    for q, cuanto in ((cota, .0065), (sayo, .0095)):
        V.meter(q, cuanto, T.suave(.172, .158, np.abs(q.P[:, 0])) * T.suave(1.26, 1.32, q.P[:, 2]))
    V.plegar(veste, 1.0, .74, .011, semilla=1.3)
    campo = veste.capa.copia().tela(*veste.cerrada())
    suela = T.rgb(.20, .12, .075)
    cinto, aro, d = F.cincha("cinto", campo, z, .042, T.correa(suela))
    laton = T.bronce(T.rgb(.60, .45, .20), canto=.002)
    cuelga = [G.hebilla(aro, d, laton, 184, .052, .056), G.punta_de_cinto(campo, aro, d, T.correa(suela, agujeros=.03), 174, .20, .036, niveles=2)]
    almofar = G.capucha(k, _sin_ribete_en_la_cara(T.cota(oxido=.12, ribete="reino", ancho_ribete=.030)), esclavina=.120, punta=-.014, abierta=.055, ondas=.004, cierra=.006, cabeza=-.026, hondo=.235, vuelo=.52, peso=4, dobla=6e-6, encima_de=[sayo, cota, veste], nombre="almofar", borra=("cuello",), importa=1.5)
    V.alisar(almofar, T.suave(1.56, 1.50, almofar.P[:, 2]), 8)
    V.meter(almofar, -.0060, T.suave(1.50, 1.45, almofar.P[:, 2]))
    casco = yelmo(k, T.armadura(T.rgb(.60, .58, .54), semilla=240, abolla=.6, oxido=.24), T.armadura(T.rgb(.50, .475, .43), semilla=244, abolla=.4, oxido=.20))
    acero = T.armadura(semilla=246, oxido=.25)
    esc = G.escudo(G.cometa(1.02, .53), T.escudo_pintado(T.leon(.205, .010, .700), tajos=6, salta=-.05), T.cuero(T.rgb(.36, .25, .16)), acero, agarre=.62, canto=.030, curva=(.62, .10))
    puno, guarda = T.cuero(T.rgb(.17, .10, .065)), T.armadura(semilla=248, oxido=.2)
    esp = G.espada(T.acero(T.rgb(.75, .76, .78), abolla=.15, oxido=.06, rug=.24), guarda, puno)
    return entregar_todo([calzas, vendas, zapatos, sayo, cota, veste, cinto] + cuelga + [almofar, casco, esc, esp, G.vaina(T.cuero(T.rgb(.20, .13, .08)), guarda), G.puno_en_la_vaina(guarda, puno), N._tiro()], c, (7300, 2050, 550))


ASPECTOS = {"soldado": dict(persona=0, maneras=(), pelo=False, prendas=soldado)}
