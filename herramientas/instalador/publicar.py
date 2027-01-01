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

def indice_del_pck(ruta):
    """{nombre: (desde, cuánto)} de lo que lleva un .pck, y dónde empieza su índice"""
    with open(ruta, "rb") as f:
        marca, formato = struct.unpack("<4sI", f.read(8))
        if marca != b"GDPC" or formato != 4:
            morir(f"{ruta.name}: es un .pck de otro formato ({formato})")
        f.seek(24)
        base, indice = struct.unpack("<QQ", f.read(16))
        f.seek(indice)
        hay = {}
        for _ in range(struct.unpack("<I", f.read(4))[0]):
            nombre = f.read(struct.unpack("<I", f.read(4))[0]).rstrip(b"\0").decode()
            desde, cuanto = struct.unpack("<QQ", f.read(16))
            f.read(20)
            hay[nombre] = base + desde, cuanto
    return hay, indice


def version_del_pck(ruta):
    """config/version de lo que se armó"""
    hay, _ = indice_del_pck(ruta)
    with open(ruta, "rb") as f:
        for nombre, busca in (("project.binary", rb"application/config/version.{8}(?P<largo>.{4})(?P<que>[\d.]+)"), ("project.godot", rb'\nconfig/version="(?P<que>.*?)"')):
            if nombre in hay:
                f.seek(hay[nombre][0])
                m = re.search(busca, f.read(hay[nombre][1]), re.S)
                return m and m["que"].decode()


def pedazos(ruta):
    """[(desde, cuánto)] que cubren el archivo entero. Un .pck, por los archivos que lleva: al crecer uno, los demás se corren pero son los mismos."""
    mide = ruta.stat().st_size
    cortes = {0, mide}
    if ruta.suffix == ".pck":
        hay, indice = indice_del_pck(ruta)
        cortes |= {indice, *(x for desde, cuanto in hay.values() for x in (desde, desde + cuanto))}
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


def solo_reimportado(viejo, nuevo, de):
    """Cuánto se manda de más, apretado: lo que es igual que en la versión «de» en el repositorio, pero Godot importó de nuevo. None, si falta su etiqueta"""
    def arbol(cual):
        r = subprocess.run(["git", "-C", str(RAIZ), "ls-tree", "-r", "-z", cual, "frente3d"], capture_output=True, text=True)
        return {l.split("\t")[1]: l.split()[2] for l in r.stdout.split("\0") if l}
    antes, ahora = arbol(f"v{de}"), arbol("HEAD")
    if not antes:
        return None
    (tenia, _), (tiene, _) = indice_del_pck(viejo), indice_del_pck(nuevo)
    total = 0
    with open(viejo, "rb") as v, open(nuevo, "rb") as n:
        for f in ahora:
            if not f.endswith(".import") or any(antes.get(x) != ahora.get(x) for x in (f, f.removesuffix(".import"))):
                continue
            for r in set(re.findall(r'"res://(\.godot/imported/[^"]+)"', (RAIZ / f).read_text(encoding="utf-8"))) & tenia.keys() & tiene.keys():
                leido = []
                for abierto, (desde, cuanto) in ((v, tenia[r]), (n, tiene[r])):
                    abierto.seek(desde)
                    leido.append(abierto.read(cuanto))
                if leido[0] != leido[1]:
                    total += len(zlib.compress(leido[1], 6))
    return total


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
        armada = version_del_pck(arbol / "7k-moderno.pck")
        if armada != version:
            morir(f"{sistema}: el instalador es de la versión {armada}, y se publica la {version}: hay que armarlo de nuevo")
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
            de_mas = solo_reimportado(CASA / de / sistema / "7k-moderno.pck", arbol / "7k-moderno.pck", de)
            if de_mas is None:
                print(f"  no sé cuánto va sólo por importarse de nuevo: falta la etiqueta v{de} (git fetch --tags)")
            else:
                print(f"  de eso, {de_mas / 1e6:.0f} MB van sólo porque Godot los importó de nuevo" + (": armarlo desde la copia pública, con su frente3d/.godot de siempre" if de_mas > 5e6 else ""), flush=True)
            if (sistema, de) == ("linux", "1.0") and suma(arbol / "7k-moderno") != suma(CASA / de / sistema / "7k-moderno"):
                print("OJO: cambió el programa (otro Godot). La 1.0 de Linux, al reiniciar, abre los restos de la vieja, que puede verse rota o no abrir. La nueva ya está puesta: hay que cerrar eso y abrir el juego desde el menú. Decirlo en las novedades")
    if not aviso["sistemas"]:
        morir("no hay ningún instalador")
    datos = json.dumps(aviso, ensure_ascii=False, separators=(",", ":"))
    (salida / "actualizacion.json").write_text(json.dumps({"datos": datos, "firma": firmar(datos.encode())}, ensure_ascii=False), encoding="utf-8")
    print(f"OK: {salida}")


def falta_el_de_apt(salida):
    """Quien instaló el .deb busca InRelease en la última versión: si una lo llevó, todas las que siguen también, o le falla «apt update»"""
    r = subprocess.run(["gh", "release", "view", "--repo", REPO, "--json", "assets", "--jq", ".assets[].name"], capture_output=True, text=True)
    if r.returncode:
        morir(f"no pude ver qué lleva la versión publicada: {r.stderr.strip()}")
    van = {f.name for f in salida.iterdir()}
    return "InRelease" in r.stdout.split() and not ({"InRelease", "Packages", "Packages.gz"} <= van and any(n.endswith(".deb") for n in van))


def subir(a):
    version = version_de_ahora()
    salida = CASA / "para-subir" / version
    if not (salida / "actualizacion.json").exists():
        morir("primero, preparar")
    if falta_el_de_apt(salida):
        morir("la versión publicada es también un repositorio de apt, y ésta no: falta deb.py --llave ... --salida " + str(salida))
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
