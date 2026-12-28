#!/usr/bin/env python3
"""Vuelve a hacer una grabación de `./sk probar repeticion`. Tarda medio minuto.

  python3 pruebas/repeticion/grabar.py                 graba otra partida, y su referencia
  python3 pruebas/repeticion/grabar.py --referencia    sólo la referencia, viendo la grabación que ya está
  python3 pruebas/repeticion/grabar.py --rutas [...]   lo mismo con otra: copiar la ruta de una caravana y de un barco
  python3 pruebas/repeticion/grabar.py --paradas [...] y otra: vender el edificio de una parada y tocarla enseguida

La primera hace falta si cambia el formato de las órdenes, de la configuración o la versión del juego; la segunda, si
se aceptó un cambio de reglas. Si la prueba falla y no es por eso, hay un error: no se graba de nuevo.

Dos juegos, con grabadora.cpp en lugar de las personas, se encuentran en una red que existe sólo para esta prueba
(unshare), así que no chocan con otro juego que esté abierto. Cada vez sale otro mapa: se graba hasta que haya un combate,
o hasta que se puedan dar todas las órdenes (hace falta una costa cerca).
"""
import collections
import gzip
import importlib.machinery
import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
LISTA = "rutas" if "--rutas" in sys.argv else "paradas" if "--paradas" in sys.argv else ""      # de grabadora.cpp
CUADROS = {"rutas": 3500, "paradas": 5000}.get(LISTA, 3000)
sys.dont_write_bytecode = True
cargador = importlib.machinery.SourceFileLoader("sk", str(AQUI.parent.parent / "sk"))
sk = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", cargador))
sys.modules["sk"] = sk
cargador.exec_module(sk)
CUAL = {"rutas": "rutas copiadas", "paradas": "paradas vendidas"}.get(LISTA, "órdenes")
GRABACION, REFERENCIA = sk.GRABACIONES[CUAL]


def correr(grabadora, jugador, *args):
    d = grabadora.parent / f"jugador-{jugador}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / "config.txt").write_text("vga_full_screen = false\nvga_pause_on_focus_loss = false\n")
    env = dict(os.environ, SKDATA=str(sk.DATOS), SKCONFIG=str(d), SKLOCALE=str(sk.LOCALES), SKMESSAGES="en", LC_ALL="C",
               SDL_VIDEODRIVER="dummy", JUGADOR=str(jugador), CUADROS=str(CUADROS), LISTA=LISTA, **sk.MEMORIA_EN_CERO)
    return d, subprocess.Popen([str(grabadora), "-win", "-noaudio", *args, "-teststate", str(d / "partes.tsv"), "-testinterval", "50"],
                               cwd=sk.DATOS, env=env, stdout=subprocess.DEVNULL, stderr=open(d / "salida.txt", "w"))


def ordenes(rpl):
    """{nombre del mensaje: cuántos} de las órdenes grabadas, sin los que se mandan solos en cada cuadro."""
    texto = (sk.JUEGO / "include" / "OREMOTE.h").read_text(encoding="latin-1")
    primero = int(re.search(r"FIRST_REMOTE_MSG_ID = (\w+)", texto)[1], 0)
    nombres = re.findall(r"^\s*(?:enum { )?(MSG_\w+)", texto[:texto.index("REMOTE_MSG_TYPE_COUNT")], re.M)
    cuenta, i = collections.Counter(), 36 + 144
    i += 2 + int.from_bytes(rpl[i:i + 2], "little") * (6 + 21)      # las personas: reino, color, raza y nombre
    while i < len(rpl):
        fin = i + 2 + int.from_bytes(rpl[i:i + 2], "little")
        i += 2
        while i < fin:
            cuenta[int.from_bytes(rpl[i + 2:i + 6], "little") - primero] += 1
            i += 2 + int.from_bytes(rpl[i:i + 2], "little")
    return {nombres[n]: v for n, v in sorted(cuenta.items()) if v < CUADROS / 2}


def grabar(grabadora):
    for vez in range(1, 11):
        juegos = [correr(grabadora, 1, "-host", "-name", "Ana", "-testgame", "1:4"),
                  correr(grabadora, 2, "-join", "localhost", "-name", "Beto")]
        try:
            salidas = [juegos[0][1].wait(90)]
            if "NO SE PUDO" not in (juegos[0][0] / "salida.txt").read_text():      # si no, el otro queda esperando
                salidas.append(juegos[1][1].wait(90))
        except subprocess.TimeoutExpired:
            sk.morir(f"los dos juegos no se encontraron o no terminaron: {juegos[0][0]}")
        finally:
            for _, p in juegos:
                p.kill()
        texto = "".join((d / "salida.txt").read_text() for d, _ in juegos)
        print(texto, end="")
        muertos = sum(int(n) for n in re.findall(r"muertos míos (\d+)", texto))
        if salidas == [0, 0] and "NO SE PUDO" not in texto and (muertos or LISTA):
            return juegos[0][0]
        print(f"vez {vez}: {'algo no se pudo ordenar o se cayó' if muertos or LISTA else 'no hubo combate'}, otra vez")
    sk.morir("diez partidas y ninguna sirvió")


def main():
    base = sk.SALIDA / "grabar"
    if "--referencia" not in sys.argv:
        if os.environ.get("EN_RED_PROPIA") != "si":
            base.mkdir(parents=True, exist_ok=True)
            os.execvpe("unshare", ["unshare", "-rn", sys.executable, *sys.argv], dict(os.environ, EN_RED_PROPIA="si"))
        subprocess.run(["ip", "link", "set", "lo", "up"], check=True)
        grabadora, error = sk.enlazar_sonda(AQUI / "grabadora.cpp", base / "7kaa-grabadora")
        if error:
            sk.morir(error)
        if not LISTA:           # todas las mira la misma persona
            d, p = correr(grabadora, 3, "-host")
            p.wait(30)
            shutil.copy(d / "CONFIG.DAT", sk.REPETICION / "quien-mira.dat")
        jugada = grabar(grabadora)
        rpl = (jugada / "NONAME.RPL").read_bytes()
        (sk.REPETICION / GRABACION).write_bytes(gzip.compress(rpl, 9, mtime=0))
        print("órdenes:", ", ".join(f"{n.removeprefix('MSG_')} {v}" for n, v in ordenes(rpl).items()))
    vistas = [sk.ver_repeticion(base / f"vista-{i}", cual=CUAL)[:2] for i in (1, 2)]
    if vistas[0] != vistas[1] or vistas[0][0] != 0:
        sk.morir("verla dos veces no da lo mismo")
    partes = vistas[0][1]
    if "--referencia" not in sys.argv:
        # lo que depende de quién mira: si hay un reino propio, los ajustes de la partida y las noticias. Se compara con quien
        # la grabó: la del otro puede diferir en las unidades que tenía elegidas en su pantalla, que también entran en la suma
        cambio = sk.explicar_cambio(sk.renglones(jugada / "partes.tsv"), partes, {"partida", "reinos", "noticias"})
        if cambio:
            sk.morir(f"verla no da la partida que se jugó. {cambio}")
        print(f"verla da los mismos {len(partes) - 1} estados que se jugaron")
    (sk.REPETICION / REFERENCIA).write_bytes(gzip.compress(("\n".join(partes) + "\n").encode(), 9, mtime=0))
    for f in sorted(sk.REPETICION.glob("*.gz")):
        print(f"{sk.relativo(f)}: {f.stat().st_size // 1024} KB")


main()
