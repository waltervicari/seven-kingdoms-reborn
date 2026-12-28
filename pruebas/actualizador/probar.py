#!/usr/bin/env python3
"""Las actualizaciones, de punta a punta y en chico: dos versiones inventadas, el paquete que arma publicar.py, una página en esta PC, y el actualizador del juego.
Que quede igual, byte por byte; y que con una firma ajena, un paquete tocado, un archivo cambiado o un cambio a medias no se toque nada.

    python3 pruebas/actualizador/probar.py

GPL-3.0-or-later. Parte de 7k-moderno."""
import functools
import http.server
import importlib.machinery
import importlib.util
import json
import os
import pathlib
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import threading

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "herramientas/instalador")]
import publicar  # noqa: E402

cargador = importlib.machinery.SourceFileLoader("sk", str(RAIZ / "sk"))
sk = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", cargador))
cargador.exec_module(sk)
azar = random.Random(7)


def pck(archivos):
    """Un .pck como los de Godot 4.8, con el índice al final"""
    cuerpo, indice, base = b"", struct.pack("<I", len(archivos)), 112
    for nombre, datos in archivos.items():
        indice += struct.pack("<I", len(nombre)) + nombre.encode() + struct.pack("<QQ", len(cuerpo), len(datos)) + bytes(20)
        cuerpo += datos + bytes(-len(datos) % 16)
    return struct.pack("<4s6IQQ", b"GDPC", 4, 4, 8, 0, 2, 0, 0, 0)[:24] + struct.pack("<QQ", base, base + len(cuerpo)) + bytes(72) + cuerpo + indice


def escribir(arbol, que):
    for ruta, datos in que.items():
        (arbol / ruta).parent.mkdir(parents=True, exist_ok=True)
        (arbol / ruta).write_bytes(datos)
    (arbol / "7k-moderno").chmod(0o755)


def leer(arbol):
    return {r: (f.read_bytes(), bool(f.stat().st_mode & 0o100)) for r, f in publicar.archivos(arbol).items() if not r.startswith(".actualizacion/")}


class Callado(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    if not sk.importado():
        sk.importar_recursos()
    with tempfile.TemporaryDirectory(dir=sk.SALIDA) as d:
        d = pathlib.Path(d)
        for n in ("buena", "ajena"):
            subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(d / n)], check=True, capture_output=True)
            subprocess.run(["openssl", "pkey", "-in", str(d / n), "-pubout", "-out", str(d / f"{n}.pub")], check=True)
        grandes = {f"m{k}.ctex": azar.randbytes(400_000) for k in range(20)}
        viejo = {"7k-moderno": azar.randbytes(90_000), "7k-moderno.pck": pck({"a.gdc": b"uno" * 50, **grandes}), "juego/data/x.res": b"igual", "sobra.txt": b"se va", "LEEME.txt": b"version 1"}
        nuevo = {"7k-moderno": azar.randbytes(20_000_000), "7k-moderno.pck": pck({"a.gdc": b"dos" * 5000, **grandes, "z.gdc": b"nuevo"}), "juego/data/x.res": b"igual", "otra/n.txt": b"llega", "LEEME.txt": b""}
        escribir(d / "v1", viejo)
        escribir(d / "v2", nuevo)
        web = d / "web"
        web.mkdir()
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Callado, directory=str(web)))
        threading.Thread(target=s.serve_forever, daemon=True).start()
        pagina = f"http://127.0.0.1:{s.server_port}"

        # sólo lo que cambió: sin el programa, que acá es todo nuevo, son unos bytes, aunque en el .pck todo se haya corrido
        (d / "v2b").mkdir()
        shutil.copytree(d / "v2", d / "v2b", dirs_exist_ok=True)
        (d / "v2b/7k-moderno").write_bytes(viejo["7k-moderno"])
        chico = publicar.saltar(d / "v1", d / "v2b", "1.9", "1.10", d / "chico")
        assert chico < 5000, f"el paquete chico mide {chico}"

        mide = publicar.saltar(d / "v1", d / "v2", "1.9", "1.10", web / "salto")
        original = (web / "salto").read_bytes()

        def probar(caso, espera, firma="buena", version="1.9", tocar=None, tocar_juego=None, extra=(), suma=None):
            juego = d / "instalado"
            shutil.rmtree(juego, ignore_errors=True)
            shutil.copytree(d / "v1", juego)
            if tocar_juego:
                tocar_juego(juego)
            antes = leer(juego)
            (web / "salto").write_bytes(tocar(original) if tocar else original)
            publicar.FIRMA = d / firma
            datos = json.dumps({"version": "1.10", "notas": {"en": "ñandú"}, "sistemas": {"linux": {"saltos": {"1.9": {
                "url": f"{pagina}/salto", "sha256": suma or publicar.suma(web / "salto"), "mide": mide}}}}}, ensure_ascii=False)
            (web / "actualizacion.json").write_text(json.dumps({"datos": datos, "firma": publicar.firmar(datos.encode())}, ensure_ascii=False), encoding="utf-8")
            rc, texto = sk.godot_sin_ventana("--script", "res://guiones/prueba_actualizador.gd", "--", f"carpeta={juego}", f"aviso={pagina}/actualizacion.json", f"version={version}",
                                             f"llave={d / 'buena.pub'}", *extra)
            quedo = next((l for l in str(texto).splitlines() if l.startswith("QUEDO ")), f"no dijo nada ({rc}): {str(texto)[-600:]}")
            bien = quedo.startswith(f"QUEDO {espera}") and leer(juego) == (leer(d / "v2") if espera == "LISTA" else antes)
            print(f"{'bien' if bien else 'MAL '}  {caso}: {quedo}", flush=True)
            return bien

        cortar = lambda b: b[:-100] + bytes(100)
        todo = [
            probar("de una versión a la otra", "LISTA"),
            probar("con una firma ajena", "NADA", firma="ajena"),
            probar("ya es la más nueva", "NADA", version="1.10"),
            probar("de una versión sin paquete", "HAY", version="1.8"),
            probar("un paquete que no es el publicado", "FALLO", tocar=cortar, suma="0" * 64),
            probar("un paquete roto", "FALLO", tocar=cortar),
            probar("un archivo cambiado a mano", "FALLO", tocar_juego=lambda j: (j / "7k-moderno.pck").write_bytes(b"x" * 100)),
            probar("un cambio a medias", "FALLO", extra=["traba=LEEME.txt"]),
        ]
        s.shutdown()
        print("ACTUALIZADOR", "OK" if all(todo) else "MAL")
        return not all(todo)


if __name__ == "__main__":
    sys.exit(main())
