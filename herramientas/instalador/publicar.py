"""Arma lo que se sube para una versión nueva: los instaladores, las actualizaciones chicas desde las versiones anteriores y el aviso firmado que mira el juego.

    python3 herramientas/instalador/publicar.py preparar                          después de ./sk instalador linux y ./sk instalador windows
    python3 herramientas/instalador/publicar.py subir                             lo sube a GitHub como la versión más nueva
    python3 herramientas/instalador/publicar.py preparar --pagina=http://localhost:8000 --salida=/ruta      para probar en esta PC

La versión es config/version, en frente3d/project.godot, y lo nuevo se cuenta en docs/novedades/VERSION.json: {"en": "...", "es": "...", "de": "..."}, un renglón o dos.

Cada versión publicada queda abierta en ~/.local/share/7k-moderno/publicadas/, y de ahí salen las actualizaciones: sólo lo que cambió. Del .pck, que pesa más de
1 GB, se compara archivo por archivo de los que lleva adentro. El juego (frente3d/guiones/actualizador.gd) arma los archivos nuevos con lo que ya tiene y esos
pedazos, y no cambia nada si la suma de alguno no da.

La firma: ~/.config/seven-kingdoms-reborn/firma.pem, o SK_FIRMA. La pública está en actualizador.gd. Sin la privada, los juegos instalados no aceptan ninguna
actualización: hay que tener una copia guardada, y nunca en el repositorio. GPL-3.0-or-later."""
import argparse
import base64
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

RAIZ = pathlib.Path(__file__).resolve().parents[2]
CASA = pathlib.Path(os.environ.get("SK_PUBLICADAS") or pathlib.Path.home() / ".local/share/7k-moderno/publicadas")
INSTALADORES = pathlib.Path(os.environ.get("SK_INSTALADORES") or RAIZ / "instaladores")
FIRMA = pathlib.Path(os.environ.get("SK_FIRMA") or pathlib.Path.home() / ".config/seven-kingdoms-reborn/firma.pem")
REPO = "waltervicari/seven-kingdoms-reborn"
NOMBRE = "seven-kingdoms-ancient-adversaries-reborn"
SISTEMAS = {"linux": f"{NOMBRE}-linux", "windows": f"{NOMBRE}-windows.exe"}
MARCA = b"7KSALTO1"
DESDE = 3                      # desde cuántas versiones anteriores hay actualización chica; quien tenga una más vieja baja el instalador
TROZO = 1 << 23
NO_VIENEN = {"$PLUGINSDIR", "desinstalar.exe", "icono.ico"}      # los pone el instalador de Windows, no el juego


def morir(que):
    sys.exit(f"ERROR: {que}")


def version_de_ahora():
    return re.search(r'^config/version="(.*)"', (RAIZ / "frente3d/project.godot").read_text(encoding="utf-8"), re.M)[1]


def numeros(version):
    return [int(n) for n in version.split(".")]


def suma(ruta):
    with open(ruta, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


# ---------------------------------------------------------------- cada versión, abierta

def abrir(instalador, a):
    """Lo que deja ese instalador, sacado del instalador mismo: así es, byte por byte, lo que tiene quien lo usó."""
    a.mkdir(parents=True)
    if instalador.suffix == ".exe":
        r = subprocess.run(["7z", "x", "-y", f"-o{a}", str(instalador)], capture_output=True, text=True)
        if r.returncode:
            morir(f"7z no pudo abrir {instalador.name}: {r.stdout[-400:]}")
        for n in NO_VIENEN:
            p = a / n
            shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
        return
    with open(instalador, "rb") as f:
        f.seek(-64, 2)
        marca, desde, _ = f.read().split()
        if marca != b"7KMODERNO":
            morir(f"{instalador.name} no es un instalador nuestro")
        f.seek(int(desde))
        xz = subprocess.Popen(["xz", "-dc", "-T0"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        tar = subprocess.Popen(["tar", "-xf", "-", "-C", str(a)], stdin=xz.stdout)
        xz.stdout.close()
        falta = int(_)
        while falta:
            b = f.read(min(falta, TROZO))
            xz.stdin.write(b)
            falta -= len(b)
        xz.stdin.close()
        if tar.wait() or xz.wait():
            morir(f"no se pudo abrir {instalador.name}")


def archivos(arbol):
    return {f.relative_to(arbol).as_posix(): f for f in sorted(arbol.rglob("*")) if f.is_file()}


# ---------------------------------------------------------------- lo que cambió

def pedazos(ruta):
    """[(desde, cuánto)] que cubren el archivo entero. Un .pck, por los archivos que lleva: al crecer uno, los demás se corren pero son los mismos."""
    mide = ruta.stat().st_size
    cortes = {0, mide}
    if ruta.suffix == ".pck":
        with open(ruta, "rb") as f:
            marca, formato = struct.unpack("<4sI", f.read(8))
            if marca != b"GDPC" or formato != 4:
                morir(f"{ruta.name}: es un .pck de otro formato ({formato})")
            f.seek(24)
            base, indice = struct.unpack("<QQ", f.read(16))
            f.seek(indice)
            for _ in range(struct.unpack("<I", f.read(4))[0]):
                largo = struct.unpack("<I", f.read(4))[0]
                f.read(largo)
                desde, cuanto = struct.unpack("<QQ", f.read(16))
                f.read(20)
                cortes |= {base + desde, base + desde + cuanto}
            cortes.add(indice)
    cortes = sorted(cortes)
    for a, b in zip(cortes, cortes[1:]):
        for x in range(a, b, TROZO):
            yield x, min(TROZO, b - x)


def huellas(ruta):
    with open(ruta, "rb") as f:
        for desde, cuanto in pedazos(ruta):
            f.seek(desde)
            yield desde, cuanto, hashlib.sha256(f.read(cuanto)).digest()


def saltar(viejo, nuevo, de, a, salida):
    """El paquete para pasar de una versión a la otra. Devuelve cuánto mide, o None si no conviene."""
    tenia, tiene = archivos(viejo), archivos(nuevo)
    indice = {"de": de, "a": a, "archivos": [], "borrar": [r for r in tenia if r not in tiene]}
    with tempfile.TemporaryFile(dir=salida.parent) as datos, concurrent.futures.ThreadPoolExecutor() as manos:
        for ruta, f in tiene.items():
            sha = suma(f)
            antes = tenia.get(ruta)
            if antes and suma(antes) == sha:
                continue
            esta = {h: d for d, _, h in huellas(antes)} if antes else {}
            partes, faltan = [], []
            for desde, cuanto, h in huellas(f):
                if h in esta:
                    if partes and partes[-1][0] == 0 and partes[-1][1] + partes[-1][2] == esta[h]:
                        partes[-1][2] += cuanto
                    else:
                        partes.append([0, esta[h], cuanto])
                elif partes and partes[-1][0] == 1 and faltan[-1][0] + faltan[-1][1] == desde and faltan[-1][1] + cuanto <= TROZO:
                    faltan[-1][1] += cuanto
                else:
                    partes.append([1, 0, 0, 0])
                    faltan.append([desde, cuanto])
            nuevas = [p for p in partes if p[0] == 1]
            with open(f, "rb") as abierto:
                for k in range(0, len(faltan), 16):      # de a pocos: que no entre todo en la memoria
                    crudos = []
                    for desde, cuanto in faltan[k:k + 16]:
                        abierto.seek(desde)
                        crudos.append(abierto.read(cuanto))
                    for p, crudo, z in zip(nuevas[k:k + 16], crudos, manos.map(lambda b: zlib.compress(b, 9), crudos)):
                        p[1:] = [datos.tell(), len(z), len(crudo)]
                        datos.write(z)
            indice["archivos"].append({"ruta": ruta, "sha256": sha, "ejecuta": bool(f.stat().st_mode & 0o100), "partes": partes})
        cabeza = json.dumps(indice, separators=(",", ":")).encode()
        datos.seek(0)
        with open(salida, "wb") as s:
            s.write(MARCA + struct.pack("<I", len(cabeza)) + cabeza)
            shutil.copyfileobj(datos, s, TROZO)
    return salida.stat().st_size


def firmar(datos):
    if not FIRMA.exists():
        morir(f"falta la llave para firmar: {FIRMA}")
    return base64.b64encode(subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(FIRMA)], input=datos, capture_output=True, check=True).stdout).decode()


# ---------------------------------------------------------------- las órdenes

def preparar(a):
    version = version_de_ahora()
    pagina = a.pagina or f"https://github.com/{REPO}/releases/download/v{version}"
    salida = pathlib.Path(a.salida or CASA / "para-subir" / version)
    novedades = RAIZ / "docs/novedades" / f"{version}.json"
    if not novedades.exists():
        morir(f"falta contar qué trae: {novedades.relative_to(RAIZ)}")
    shutil.rmtree(salida, ignore_errors=True)
    salida.mkdir(parents=True)
    aviso = {"version": version, "notas": json.loads(novedades.read_text(encoding="utf-8")), "sistemas": {}}
    for sistema, nombre in SISTEMAS.items():
        instalador = INSTALADORES / nombre
        if not instalador.exists():
            print(f"{sistema}: no hay instalador, no va")
            continue
        sha = suma(instalador)
        arbol = CASA / version / sistema
        anotado = CASA / version / f"{sistema}.sha256"
        if not anotado.exists() or anotado.read_text() != sha:
            shutil.rmtree(arbol, ignore_errors=True)
            print(f"{sistema}: abriendo el instalador...", flush=True)
            abrir(instalador, arbol)
            anotado.write_text(sha)
        os.link(instalador, salida / nombre) if instalador.stat().st_dev == salida.stat().st_dev else shutil.copy2(instalador, salida / nombre)
        (salida / f"{nombre}.sha256").write_text(f"{sha}  {nombre}\n")
        este = aviso["sistemas"][sistema] = {"instalador": f"{pagina}/{nombre}", "sha256": sha, "mide": instalador.stat().st_size, "saltos": {}}
        publicadas = [p.name for p in CASA.iterdir() if re.fullmatch(r"[\d.]+", p.name) and (p / sistema).is_dir() and numeros(p.name) < numeros(version)]
        for de in sorted(publicadas, key=numeros)[-DESDE:]:
            paquete = salida / f"actualizacion-{sistema}-{de}-a-{version}"
            mide = saltar(CASA / de / sistema, arbol, de, version, paquete)
            if mide > instalador.stat().st_size * 0.7:
                print(f"{sistema}: de {de} cambió casi todo ({mide / 1e6:.0f} MB): va el instalador entero")
                paquete.unlink()
                continue
            este["saltos"][de] = {"url": f"{pagina}/{paquete.name}", "sha256": suma(paquete), "mide": mide}
            print(f"{sistema}: de {de} a {version}, {mide / 1e6:.1f} MB", flush=True)
    if not aviso["sistemas"]:
        morir("no hay ningún instalador")
    datos = json.dumps(aviso, ensure_ascii=False, separators=(",", ":"))
    (salida / "actualizacion.json").write_text(json.dumps({"datos": datos, "firma": firmar(datos.encode())}, ensure_ascii=False), encoding="utf-8")
    print(f"OK: {salida}")


def subir(a):
    version = version_de_ahora()
    salida = CASA / "para-subir" / version
    if not (salida / "actualizacion.json").exists():
        morir("primero, preparar")
    dicen = json.loads((RAIZ / "docs/novedades" / f"{version}.json").read_text(encoding="utf-8"))
    notas = "\n\n".join(dicen[i] for i in ("en", "es", "de") if i in dicen)
    # en borrador hasta que esté todo arriba: el juego mira la última publicada, y no tiene que ver una a medias. El aviso, último
    todo = sorted(salida.iterdir(), key=lambda f: f.name == "actualizacion.json")
    # si se cortó, sigue donde quedó: lo que ya está entero no se sube de nuevo
    r = subprocess.run(["gh", "release", "view", f"v{version}", "--repo", REPO, "--json", "isDraft,assets"], capture_output=True, text=True)
    esta = json.loads(r.stdout) if r.returncode == 0 else None
    if esta and not esta["isDraft"]:
        morir(f"la {version} ya está publicada: hace falta otro número")
    if not esta:
        subprocess.run(["gh", "release", "create", f"v{version}", "--repo", REPO, "--draft", "--title", f"Seven Kingdoms: Ancient Adversaries Reborn {version}", "--notes", notas], check=True)
    ya = {x["name"]: x["size"] for x in esta["assets"] if x["state"] == "uploaded"} if esta else {}
    for f in todo:
        if ya.get(f.name) == f.stat().st_size and f.name != "actualizacion.json":
            continue
        print(f"Subiendo {f.name}, {f.stat().st_size / 1e6:.0f} MB...", flush=True)
        subprocess.run(["gh", "release", "upload", f"v{version}", str(f), "--repo", REPO, "--clobber"], check=True)
    subprocess.run(["gh", "release", "edit", f"v{version}", "--repo", REPO, "--draft=false", "--latest"], check=True)
    print(f"OK: https://github.com/{REPO}/releases/tag/v{version}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("que", choices=["preparar", "subir"])
    p.add_argument("--pagina")
    p.add_argument("--salida")
    a = p.parse_args()
    {"preparar": preparar, "subir": subir}[a.que](a)
