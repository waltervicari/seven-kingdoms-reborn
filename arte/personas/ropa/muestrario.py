"""Una de cada pieza que no usan los normandos, para verlas y copiar cómo se piden. No es de ninguna etnia y no va a la partida.
    arte/personas/construir.sh normanda --ropa=muestrario --como=persa      y después ./sk godot revision_gente ... --etnias=persa --aspectos=soldado,aldeano,minero
Al terminar, borrar lo que dejó (git status). 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import fundas as F
import guardarropa as G
import medidas
import telas as T
from entrega import entregar_todo
from telas import rgb


def oriental(c):
    """Coraza de placas sobre túnica, pantalón, botas altas, casco redondo con cubrenuca y lanza."""
    k = medidas.de(c)
    botas = G.calzado(k, T.cuero(rgb(.70, .66, .58), barro=.12, dobladillo=.014), cana=.40, punta=.006, nombre="botas")
    pantalon = G.calzas(k, T.lana(rgb(.30, .33, .24), barro=.2, dobladillo=0), hueco=.022, ancho=1.25, arruga=1.05, abajo=.30, arriba=.88, encima_de=[botas], nombre="pantalon")
    tunica = G.tunica(k, T.lana("reino"), ruedo=.62, vuelo=1.35, manga=1.0, puno=.15, brazo=.215, arruga_manga=1.05, pesa="falda").cortar(.013)
    tunica.caer(k, encima_de=[pantalon], segundos=1.9)
    coraza = G.tunica(k, T.placas(rgb(.36, .24, .15), ribete="reino"), ruedo=.74, holgura=1.20, vuelo=1.30, manga=.30, puno=.25, brazo=.25, sisa=.19, escote=(.095, .055, .015), infla=.02, pliegues=(.2, .0),
                      nombre="coraza", pesa="falda", grueso=.009).cortar(.0145)
    coraza.caer(k, encima_de=[tunica], aprieta=[(np.abs(coraza.st[:, 1] - 1.075) < .018, 1.045, .020, .5, 1.1, .9)], peso=4, dobla=4e-4, cede=.004, separa=.008, segundos=1.9)
    cinto, aro, d = F.cincha("faja", coraza.capa.copia().tela(*coraza.cerrada()), 1.045, .055, T.lana("reino", dobladillo=.006))
    casco = G.casco(k, T.acero(abolla=.6, capas=(T.fleje(0, .022, T.BRONCE), T.remaches(.011, .03, .004, T.BRONCE))), ((1.0, 0), (1.03, .05), (.90, .12), (.55, .165), (.12, .185), (.05, .20), (0, .203)))
    lanza = G.asta(T.madera(), T.acero(rug=.28), 2.05, .85)
    return entregar_todo((botas, pantalon, tunica, coraza, cinto, casco, lanza), c)


def con_plumas(c):
    """Coraza acolchada, faldellín, paño adelante y atrás, cuello de plumas, sandalias atadas, brazales y turbante."""
    k = medidas.de(c)
    acolchada = G.tunica(k, T.acolchado(rgb(.78, .72, .58), ribete="reino"), ruedo=.80, vuelo=1.1, manga=.22, puno=.24, brazo=.24, sisa=.19, pesa="falda", grueso=.010, nombre="acolchada").cortar(.0135)
    acolchada.caer(k, peso=1.2, dobla=2e-4, cede=.01, segundos=1.6)
    falda = G.falda(k, T.lana("reino", capas=[T.guarda(T.CREMA, T.rgb(.55, .16, .10), .02, .05)]), ruedo=.60, encima_de=[acolchada])
    pano = G.colgante(k, T.lana(T.CREMA, capas=[T.guarda("reino", T.OSCURO, .015, .06)]), 180, .19, 1.0, .50, encima_de=[acolchada, falda], nombre="pano")
    cuello = G.esclavina(k, T.plumas(), alto=.13, vuelo=.56, encima_de=[acolchada], nombre="plumas", grueso=.006)
    sandalias = G.sandalias(k, T.cuero(), T.paja(aro=.014), cana=.30)
    brazal = G.brazalete(k, T.cuero(T.CUERO_CLARO, capas=()), "antebrazo", .62, .075)
    turbante = G.turbante(k, T.lana(T.CREMA, dobladillo=0))
    return entregar_todo((acolchada, falda, pano, cuello, sandalias, brazal, turbante), c)


def con_pieles(c):
    """Túnica corta debajo, faldellín de piel, delantal de cuero de vaca, manta al hombro, mechones en brazos y piernas, vincha; y el sombrero cónico de paja."""
    k = medidas.de(c)
    tunica = G.tunica(k, T.lana(T.LINO), ruedo=.80, vuelo=1.15, manga=.4, puno=.21, pesa="falda").cortar(.0135)
    tunica.caer(k, segundos=1.6)
    falda = G.falda(k, T.pelaje(rgb(.50, .36, .22), .05), ruedo=.66, vuelo=1.25, encima_de=[tunica], grueso=.008)
    delantal = G.colgante(k, T.pelaje(rgb(.80, .74, .64), .025, manchas=9), 180, .26, 1.01, .36, .30, encima_de=[tunica, falda], nombre="delantal", grueso=.007)
    manta = G.manto(k, T.lana("reino", capas=[T.franja(.03, .05, T.CREMA)]), .90, 1.25, "derecha", encima_de=[tunica, falda, delantal])
    mechones = G.brazalete(k, T.pelaje(rgb(.86, .82, .74), .05), "pierna", .22, .12, .020, nombre="mechones")
    sombrero = G.sombrero(k, T.paja(), .02, .20, .085, .055)
    sandalias = G.sandalias(k, T.cuero(), T.cuero(T.CUERO_CLARO))
    return entregar_todo((tunica, falda, delantal, manta, mechones, sandalias, sombrero), c)


def cruzada(c):
    """Bata hasta el suelo con el cuello cruzado y faja, y vincha."""
    k = medidas.de(c)
    bata = G.tunica(k, T.lana("reino", capas=[T.solapa(T.CREMA)]), ruedo=.10, vuelo=1.55, holgura=1.16, manga=1.0, puno=.30, brazo=.26, arruga_manga=1.02, pesa="falda").cortar(.0145)
    bata.caer(k, aprieta=[(np.abs(bata.st[:, 1] - 1.075) < .018, 1.045, .012, .6, 1.4, .85)])
    faja, _, _ = F.cincha("faja", bata.capa.copia().tela(*bata.cerrada()), 1.045, .070, T.lana(rgb(.20, .17, .15), dobladillo=.006))
    return entregar_todo((G.calzado(k, T.cuero()), bata, faja, G.vincha(k, T.lana("reino", dobladillo=0))), c)


def con_escamas(c):
    """Coraza de escamas, falda cruzada, capa por la espalda con galón y cordón, y sombrero de ala."""
    k = medidas.de(c)
    calzas = G.calzas(k, T.lana(T.GRIS, dobladillo=0))
    falda = G.falda(k, T.lana(T.OCRE), ruedo=.52, vuelo=1.3, abre=150, encima_de=[calzas])
    coraza = G.tunica(k, T.escamas(), ruedo=.84, vuelo=1.12, manga=.28, puno=.24, brazo=.245, sisa=.19, infla=.015, pesa="falda", grueso=.008, nombre="coraza").cortar(.0145)
    coraza.caer(k, encima_de=[calzas, falda], peso=5, dobla=3e-4, cede=.004, separa=.008, segundos=1.8)
    capa = G.manto(k, T.lana("reino", capas=[T.galon(.045, T.CREMA), T.cordon(.055, .008, T.BRONCE)]), 1.10, 1.30, "adelante", encima_de=[calzas, falda, coraza])
    return entregar_todo((calzas, G.calzado(k, T.cuero()), falda, coraza, capa, G.sombrero(k, T.cuero(T.CUERO_CLARO))), c)


ASPECTOS = {"soldado": dict(persona=0, maneras=("asta", "dos"), prendas=oriental), "aldeano": dict(persona=0, maneras=("libre", "suelto"), prendas=con_plumas),
            "minero": dict(persona=0, maneras=("libre", "suelto"), prendas=con_pieles),
            "obrero": dict(persona=0, maneras=("libre", "suelto"), prendas=cruzada), "cientifico": dict(persona=0, maneras=("libre", "suelto"), prendas=con_escamas)}
