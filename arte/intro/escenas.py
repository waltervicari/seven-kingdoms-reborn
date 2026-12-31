"""El video de la intro: qué va en cada compás, y las tomas que se filman. Un compás son 2,5 s (96 por minuto), 150 cuadros. GPL-3.0-or-later. Parte de 7k-moderno."""
from guion import FOTOS
CPS = 60; C = 150
# Cada escena, cuántos compases dura; las que entran con corte seco, en CORTE. Las demás se funden con la anterior en FUNDE cuadros
ESCENAS = [('portada', 2), ('ciudad', 3), ('obra', 3), ('fuertes', 3), ('cargos', 2), ('etnias', 2), ('puerto', 2), ('miticos', 3), ('batalla', 2), ('paisaje', 2), ('titulo', 3)]
FUNDE = 14; CORTE = ('batalla',)
DURA = {n: c * C for n, c in ESCENAS}
EMPIEZA = {}; _k = 0
for _n, _c in ESCENAS: EMPIEZA[_n] = _k; _k += _c * C
TOTAL = _k
def _toma(n, de=None, **k):
    t = {q: v for q, v in FOTOS[de or n].items()}; t.update(k); t['cuadros'] = DURA[n] + FUNDE + 2; return t
TOMAS = {
    # con calco y baja, la cámara del juego es adonde llega: siempre más cerca que el calco, para que el detalle luzca. En la ciudad llueve en ese momento, y las gotas lo tapaban
    'ciudad': _toma('ciudad', juego=[[101, 100.5, 21, 40, 8]], baja=[.5, 1.04], lluvia=0),
    'obra': _toma('obra', 'obra-10000', partida='.sk/censo/1234/09520.SAV', velocidad=80, calco=[[92.5, 108, 24]], juego=[[89, 107.7, 14.5, 44, 8]], baja=[.75, 1.05]),
    'fuertes': _toma('fuertes'),
    'puerto': _toma('puerto', juego=[[25.6, 104.2, 16.5, 44, -20]], baja=[.52, 1.06]),
    'batalla': _toma('batalla', velocidad=20, juego=[[79.5, 114, 29, 30, 30], [77.5, 114.5, 19, 24, 12]], parejo=True, sin_dioses=True),      # más ligera, y el original igual: PASOS
    'paisaje': _toma('paisaje', juego=[[72, 107, 66, 38, -30], [70, 88, 44, 30, 6]], parejo=True, sin_dioses=True),
}
PASOS = {'obra': 80, 'batalla': 20}      # por segundo; los demás, los 12 de siempre
