#!/usr/bin/env python3
"""Arma las tres partidas para mirar los barcos (pruebas/eventos/barcos.cpp), en .sk/barcos/partidas. Tarda un minuto la primera vez. Después:

  ./sk godot partida3d --nombre x -- --sim='{"partida": "'$PWD'/.sk/barcos/partidas/PUERTO.SAV"}' --camara=50,87,24 --velocidad=0
    PUERTO  --camara=50,87,24     los cuatro, de los dos reinos; de cerca, 48.5,87.5,12
    MARCHA  --camara=54,89,12     un galeón y una carabela entran al puerto, en los primeros 160 pasos
    PELEA   --camara=45,87,14     se tiran de costado; el transporte se hunde primero

El galeón de una partida jugada de verdad está en pruebas/recorrido/ELEN_001.SAV.gz, en 52,86. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.machinery
import importlib.util
import os
import pathlib
import shutil
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
cargador = importlib.machinery.SourceFileLoader("sk", str(RAIZ / "sk"))
sk = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", cargador))
cargador.exec_module(sk)

todas, error = sk.partida_con_de_todo()          # de paso deja AVANZADA.SAV, que es la de base
if error:
    sys.exit(error)
base = RAIZ / ".sk/barcos/partidas"
base.mkdir(parents=True, exist_ok=True)
shutil.copy(todas.with_name("AVANZADA.SAV"), base)
programa, error = sk.enlazar_sonda([RAIZ / "pruebas/eventos" / f for f in ("sonda.cpp", "ordenes.cpp", "barcos.cpp")], base.parent / "7kaa-barcos")
if error:
    sys.exit(error)
for que in ("PUERTO", "MARCHA", "PELEA"):
    entorno = dict(os.environ, SKDATA=str(sk.DATOS), SKCONFIG=str(base), LC_ALL="C", SDL_VIDEODRIVER="dummy", SALIDA=str(base / "v.txt"), ORDENES=str(base / "o.txt"), PARTIDA="",
                   SIN_MUERTES="1", GUION="preparar", VUELTAS="300", QUE=que, **sk.MEMORIA_EN_CERO)
    r = sk.correr([str(programa), "-win", "-noaudio", "-speed", "99", "-testload", "AVANZADA.SAV"], cwd=sk.DATOS, env=entorno, timeout=60)
    print(f"{que}: {'lista' if not r.returncode else r.stderr[-900:]}", base / f"{que}.SAV")
