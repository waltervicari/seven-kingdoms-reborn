#!/usr/bin/env python3
"""Juega las partidas de pruebas/recorrido con órdenes al azar, para ver si aguantan. 20 semillas tardan unos 10 s.

  python3 pruebas/recorrido/azar.py                                   la extrema, semillas 1 a 20, 3.000 pasos
  python3 pruebas/recorrido/azar.py --partida ELEN_001.SAV.gz         la común; también sirve la ruta de cualquier .SAV
  python3 pruebas/recorrido/azar.py --semillas 21-120 --pasos 8000    más largo
  python3 pruebas/recorrido/azar.py --semillas 57 --pasos 8000 --pila  una sola, con gdb: dónde se cae

./sk probar azar corre unas pocas. Ésta, después de ./sk recorrer --rehacer-partida o de cambiar las órdenes. Sale con 1 si
alguna no llega al final; sus órdenes quedan en .sk/azar/PARTIDA-SEMILLA/ordenes.txt. Que se caiga no dice de quién es la culpa: si la común también se cae en el mismo
lugar, es un error del juego y no de la partida armada.
"""
import argparse
import importlib.machinery
import importlib.util
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

AQUI = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
cargador = importlib.machinery.SourceFileLoader("sk", str(AQUI.parent.parent / "sk"))
sk = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", cargador))
sys.modules["sk"] = sk
cargador.exec_module(sk)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--partida", default="EXTREMA.SAV.gz")
    p.add_argument("--semillas", default="1-20")
    p.add_argument("--pasos", type=int, default=3000)
    p.add_argument("--pila", action="store_true")
    a = p.parse_args()
    programa, error = sk.armar_azar()
    if error:
        sk.morir(error)
    partida = AQUI / a.partida if (AQUI / a.partida).exists() else pathlib.Path(a.partida)
    desde, _, hasta = a.semillas.partition("-")
    semillas = range(int(desde), int(hasta or desde) + 1)
    antes = ["gdb", "-batch", "-ex", "run", "-ex", "bt 8", "--args"] if a.pila else []
    cuantas = 0
    with ThreadPoolExecutor(max_workers=3) as hilos:
        for semilla, (mal, dadas) in zip(semillas, hilos.map(lambda s: sk.jugar_al_azar(programa, partida, s, a.pasos, antes), semillas)):
            cuantas += bool(mal)
            print(f"  {mal or f'semilla {semilla}: ' + dadas[-1].removeprefix('FIN ')}")
            if a.pila:
                print("\n".join(dadas[-12:]))
    print(f"{partida.name}: {f'{cuantas} de {len(semillas)} no llegan al final' if cuantas else f'las {len(semillas)} llegan al final'}")
    sys.exit(1 if cuantas else 0)


main()
