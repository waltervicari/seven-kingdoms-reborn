"""El juego para apt: un paquete .deb con lo mismo, byte por byte, que dejó el instalador de Linux ya publicado, y los archivos que hacen de una página un
repositorio de apt. Nada se compila: sale de lo que publicar.py abrió en ~/.local/share/7k-moderno/publicadas.

    python3 herramientas/instalador/deb.py                          el .deb de la versión de ahora, en instaladores/
    python3 herramientas/instalador/deb.py --llave CARPETA          además firmado y con el repositorio: todo eso se sube junto, al lado de los instaladores

Con --llave (la carpeta de gpg donde está la llave), el paquete agrega solo el repositorio al instalarse, y las versiones nuevas llegan con las del sistema.
Sin ella no lo agrega: se instala con doble clic y se actualiza bajando otro.

El repositorio es la página de la última versión en GitHub. OJO: apt busca ahí InRelease y Packages, así que desde la primera vez CADA versión tiene que
subirlos; si una no los lleva, a quien lo instaló le falla «apt update».
Se prueba con probar_deb.py, sin sudo. GPL-3.0-or-later."""
import argparse
import datetime
import email.utils
import gzip
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import xml.sax.saxutils

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import linux
import publicar

ACA = pathlib.Path(__file__).resolve().parent
RAIZ = ACA.parents[1]
PAQUETE = "seven-kingdoms-reborn"
LUGAR = f"opt/{PAQUETE}"
TITULO = "Seven Kingdoms: Ancient Adversaries Reborn"
PAGINA = f"https://github.com/{publicar.REPO}"
REPOSITORIO = f"{PAGINA}/releases/latest/download/"
QUIEN = "Walter Vicari <170232810+waltervicari@users.noreply.github.com>"
ID = "io.github.waltervicari.seven_kingdoms_reborn"
SOBRAN = {"archivos.txt", "desinstalar.sh"}      # acá instala y saca dpkg
MARCA = "tienda.txt"      # con esto al lado, el juego no busca actualizaciones por su cuenta: instalado.gd
# Lo que el programa nombra (objdump) y lo que Godot abre al andar (dlopen). probar_deb.py mira que no falte ninguno
NECESITA = ["libgcc-s1", "libstdc++6", "zlib1g", "libasound2t64 | libasound2", "libfontconfig1", "libx11-6", "libxcursor1", "libxext6", "libxfixes3", "libxi6", "libxinerama1",
            "libxkbcommon0", "libxrandr2", "libxrender1", "libvulkan1"]
CONVIENE = ["mesa-vulkan-drivers", "libgl1", "libegl1", "libpulse0", "libdbus-1-3", "libudev1", "libwayland-client0", "libwayland-cursor0", "libwayland-egl1", "libdecor-0-0"]
CUENTA = {"": ("Real-time strategy: the 1997 classic, in 3D", "The 1997 real-time strategy classic, in 3D. The rules, the computer players and the economy are those of the original game; the world, the people, the buildings and the menus are new. Ten nations, trade, diplomacy and spies, and games over the Internet or the local network."),
          "es": ("Estrategia en tiempo real: el clásico de 1997, en 3D", "El clásico de estrategia en tiempo real de 1997, en 3D. Las reglas, la computadora y la economía son las del juego original; el mundo, la gente, los edificios y los menús son nuevos. Diez naciones, comercio, diplomacia y espías, y partidas por Internet o en la red local."),
          "de": ("Echtzeitstrategie: der Klassiker von 1997, in 3D", "Der Echtzeitstrategie-Klassiker von 1997, in 3D. Regeln, Computergegner und Wirtschaft stammen aus dem Originalspiel; Welt, Menschen, Gebäude und Menüs sind neu. Zehn Nationen, Handel, Diplomatie und Spione, und Partien über das Internet oder im lokalen Netzwerk."),
          "it": ("Strategia in tempo reale: il classico del 1997, in 3D", "Il classico della strategia in tempo reale del 1997, in 3D. Le regole, il computer e l'economia sono quelli del gioco originale; il mondo, la gente, gli edifici e i menu sono nuovi. Dieci nazioni, commercio, diplomazia e spie, e partite via Internet o in rete locale.")}

PREINST = f"""#!/bin/sh
set -e
# Al instalarlo agrega el repositorio. Al actualizar no: si quien usa la PC lo apagó o lo sacó, queda así
lista=/etc/apt/sources.list.d/{PAQUETE}.list
if [ "$1" = install ] && [ -d /etc/apt/sources.list.d ] && [ ! -e "$lista" ]; then
	echo 'deb [arch=amd64 signed-by=/usr/share/keyrings/{PAQUETE}.gpg] @REPOSITORIO@ ./' > "$lista"
fi
"""
POSTRM = f"""#!/bin/sh
set -e
# La llave se va con el paquete: si el repositorio quedara, «apt update» se quejaría siempre. Las partidas guardadas no se tocan
case "$1" in remove|purge|abort-install) rm -f /etc/apt/sources.list.d/{PAQUETE}.list;; esac
"""
# El juego lee el .pck de a pedazos mientras se juega. Si apt lo cambia con una partida abierta, seguiría leyendo el nuevo con el índice del viejo y dejan de
# aparecer edificios. Por eso el lanzador lo deja abierto, y el .pck que busca el programa es un enlace a eso: sigue siendo el mismo aunque ya lo hayan
# reemplazado. (Godot tiene --main-pack, pero el que se reparte viene sin eso.) Así, el programa se abre sólo con el lanzador
ABIERTO, RECURSOS = "/proc/self/fd/9", "recursos.pck"
LANZADOR = f"""#!/bin/sh
exec 9< /{LUGAR}/{RECURSOS} || exit 1
exec /{LUGAR}/7k-moderno "$@"
"""
LEEME = """Seven Kingdoms: Ancient Adversaries Reborn - @VERSION@

EN  Run: the applications menu, under Games, or seven-kingdoms-reborn. F11: full screen. Remove: sudo apt remove seven-kingdoms-reborn
    Needs a graphics card with Vulkan. Updates come with those of the system. Saved games: ~/.local/share/7kfans.com/7kaa; removing the game keeps them.
    Local network games: everyone needs this same version. If the ufw firewall is on, open two ports on each PC: sudo ufw allow 19255,19383/udp
ES  Abrir: el menú de aplicaciones, en Juegos, o seven-kingdoms-reborn. F11: pantalla completa. Sacarlo: sudo apt remove seven-kingdoms-reborn
    Hace falta una placa de video con Vulkan. Se actualiza con el sistema. Las partidas guardadas están en ~/.local/share/7kfans.com/7kaa y no se borran.
    Jugar en red local: todos con esta misma versión. Si la PC tiene el cortafuegos ufw encendido, hay que abrir dos puertos en cada una: sudo ufw allow 19255,19383/udp
DE  Starten: im Anwendungsmenü unter Spiele, oder seven-kingdoms-reborn. F11: Vollbild. Entfernen: sudo apt remove seven-kingdoms-reborn
    Benötigt eine Grafikkarte mit Vulkan. Updates kommen mit denen des Systems. Spielstände: ~/.local/share/7kfans.com/7kaa; sie bleiben erhalten.
    Lokales Netzwerkspiel: alle mit derselben Version. Ist die Firewall ufw aktiv, auf jedem PC zwei Ports öffnen: sudo ufw allow 19255,19383/udp

Licences / Licencias: licencias/. Source code / Código fuente: licencias/codigo-fuente.tar.xz
Seven Kingdoms is a trademark of Enlight Software. This program is not made or endorsed by Enlight.
"""
COPYRIGHT = f"""Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: {TITULO}
Source: {PAGINA}
Comment: The original game is GPL-2.0-or-later (Enlight Software and contributors, 1997-2015); the 3D front end is GPL-3.0-or-later.
 The full texts, the origin and licence of each piece of art, the licences of the bundled libraries and the source code are in /{LUGAR}/licencias.

Files: *
Copyright: 1997-1998 Enlight Software Ltd., and the Seven Kingdoms: Ancient Adversaries contributors
           2026-2027 Walter Vicari
License: GPL-3.0-or-later
 On Debian systems, the full text of the GNU General Public License version 3 is in /usr/share/common-licenses/GPL-3.
"""


def escribir(ruta, texto, modo=0o644):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(texto if isinstance(texto, bytes) else texto.encode())
    ruta.chmod(modo)


def acceso():
    nombres = "".join(f"Comment{f'[{i}]' if i else ''}={c[0]}\n" for i, c in CUENTA.items())
    return (f"[Desktop Entry]\nType=Application\nVersion=1.1\nName={TITULO}\n{nombres}Exec=/usr/games/{PAQUETE}\nIcon={PAQUETE}\nCategories=Game;StrategyGame;\n"
            "Keywords=seven;kingdoms;7kaa;estrategia;strategy;Strategie;strategia;\nStartupWMClass=7K Reborn\nTerminal=false\n")


def ficha(version, fecha):
    """Lo que muestra el gestor de aplicaciones"""
    def en(i):
        return f' xml:lang="{i}"' if i else ""
    e = xml.sax.saxutils.escape
    resumen = "\n".join(f"  <summary{en(i)}>{e(c[0])}</summary>" for i, c in CUENTA.items())
    largo = "\n".join(f"    <p{en(i)}>{e(c[1])}</p>" for i, c in CUENTA.items())
    fotos = "\n".join(f'    <screenshot{" type=" + chr(34) + "default" + chr(34) if n == 0 else ""}><caption>{pie}</caption><image>https://raw.githubusercontent.com/{publicar.REPO}/v{version}/docs/fotos/{f}.jpg</image></screenshot>'
                      for n, (f, pie) in enumerate({"ciudad": "A Japanese town", "batalla": "A battle", "dioses": "A god answers the call", "mogoles": "A Mongol town", "menu": "The main menu"}.items()))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>{ID}</id>
  <metadata_license>CC0-1.0</metadata_license>
  <project_license>GPL-3.0-or-later</project_license>
  <name>Seven Kingdoms Reborn</name>
{resumen}
  <description>
{largo}
  </description>
  <developer id="io.github.waltervicari"><name>Walter Vicari</name></developer>
  <launchable type="desktop-id">{PAQUETE}.desktop</launchable>
  <url type="homepage">{PAGINA}</url>
  <url type="bugtracker">{PAGINA}/issues</url>
  <screenshots>
{fotos}
  </screenshots>
  <content_rating type="oars-1.1"><content_attribute id="violence-fantasy">moderate</content_attribute><content_attribute id="violence-bloodshed">mild</content_attribute><content_attribute id="social-chat">intense</content_attribute></content_rating>
  <releases><release version="{version}" date="{fecha:%Y-%m-%d}"/></releases>
</component>
"""


def armar(version, salida, trabajo, llave=None, repositorio=REPOSITORIO):
    """El .deb de una versión ya abierta por publicar.py"""
    de = publicar.CASA / version / "linux"
    if not (de / "archivos.txt").exists():
        publicar.morir(f"no está abierta la {version}: primero ./sk instalador linux y publicar.py preparar")
    if publicar.version_del_pck(de / "7k-moderno.pck") != version:
        publicar.morir(f"{de} no es la {version}")
    shutil.rmtree(trabajo, ignore_errors=True)
    destino = trabajo / LUGAR
    destino.mkdir(parents=True)
    van = [l for l in (de / "archivos.txt").read_text(encoding="utf-8").splitlines() if l not in SOBRAN | {"LEEME.txt", MARCA}]
    for nombre in van:
        f = destino / (RECURSOS if nombre == "7k-moderno.pck" else nombre)
        f.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(de / nombre, f)      # son los mismos: no se escribe nunca en ellos
        except OSError:
            shutil.copy2(de / nombre, f)
        if f.stat().st_mode & 0o7777 not in (0o644, 0o755):
            publicar.morir(f"{nombre} tiene permisos raros: {f.stat().st_mode & 0o7777:o}")
    (destino / "7k-moderno.pck").symlink_to(ABIERTO)
    fecha = datetime.datetime.fromtimestamp((de.parent / "linux.sha256").stat().st_mtime, datetime.timezone.utc)
    escribir(destino / MARCA, "Updates come from apt. Las actualizaciones llegan por apt.\n")
    escribir(destino / "LEEME.txt", LEEME.replace("@VERSION@", version))
    escribir(trabajo / f"usr/share/applications/{PAQUETE}.desktop", acceso())
    escribir(trabajo / f"usr/share/icons/hicolor/256x256/apps/{PAQUETE}.png", (de / "icono.png").read_bytes())
    escribir(trabajo / f"usr/share/metainfo/{ID}.metainfo.xml", ficha(version, fecha))
    doc = trabajo / f"usr/share/doc/{PAQUETE}"
    escribir(doc / "copyright", COPYRIGHT)
    escribir(doc / "changelog.gz", gzip.compress(f"{PAQUETE} ({version}) stable; urgency=medium\n\n  * {PAGINA}/releases/tag/v{version}\n\n -- {QUIEN}  {email.utils.format_datetime(fecha)}\n".encode(), 9, mtime=0))
    escribir(trabajo / f"usr/games/{PAQUETE}", LANZADOR, 0o755)
    if llave:
        escribir(trabajo / f"usr/share/keyrings/{PAQUETE}.gpg", gpg(llave, "--export").stdout)

    control = trabajo / "DEBIAN"
    todos = sorted(f for f in trabajo.rglob("*") if f.is_file() and not f.is_symlink())
    glibc = linux.glibc_minima(de)
    escribir(control / "md5sums", "".join(f"{md5(f)}  {f.relative_to(trabajo)}\n" for f in todos))
    ocupa = sum((f.stat().st_size + 1023) // 1024 for f in todos)
    escribir(control / "control", f"""Package: {PAQUETE}
Version: {version}
Architecture: amd64
Maintainer: {QUIEN}
Installed-Size: {ocupa}
Depends: {", ".join([f"libc6 (>= {glibc})", *NECESITA])}
Recommends: {", ".join(CONVIENE)}
Section: games
Priority: optional
Homepage: {PAGINA}
Description: {CUENTA[""][0]}
 {CUENTA[""][1]}
 .
 It needs a graphics card with Vulkan. It opens saved games of the original 7kaa 2.15.
""")
    if llave:
        escribir(control / "preinst", PREINST.replace("@REPOSITORIO@", repositorio), 0o755)
        escribir(control / "postrm", POSTRM, 0o755)
    for d in [trabajo, *(d for d in trabajo.rglob("*") if d.is_dir())]:
        d.chmod(0o755)
    salida.mkdir(parents=True, exist_ok=True)
    final, nuevo = salida / f"{PAQUETE}_{version}_amd64.deb", salida / f".{PAQUETE}.nuevo"
    print(f"Apretando {ocupa // 1000} MB...", flush=True)
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "-z6", "--threads-max=8", "--build", str(trabajo), str(nuevo)], check=True, stdout=subprocess.DEVNULL,
                   env={**os.environ, "SOURCE_DATE_EPOCH": str(int(fecha.timestamp()))})
    nuevo.rename(final)
    shutil.rmtree(trabajo)
    if final.stat().st_size >= 2 << 30:
        publicar.morir("GitHub no acepta archivos de 2 GB o más")
    print(f"OK: {final}, {final.stat().st_size / 1e6:.0f} MB", flush=True)
    return final


def md5(ruta):
    with open(ruta, "rb") as f:
        return hashlib.file_digest(f, "md5").hexdigest()


def gpg(llave, *que, **k):
    return subprocess.run(["gpg", "--homedir", str(llave), "--batch", "--yes", *que], check=True, capture_output=True, **k)


def repositorio(salida, llave):
    """Packages e InRelease de los .deb que hay en esa carpeta. Van al lado de ellos, todo en una sola carpeta: GitHub no tiene subcarpetas"""
    renglones = ""
    for f in sorted(salida.glob("*.deb")):
        control = subprocess.run(["dpkg-deb", "-f", str(f)], check=True, capture_output=True, text=True).stdout.rstrip("\n")
        renglones += f"{control}\nFilename: {f.name}\nSize: {f.stat().st_size}\nSHA256: {publicar.suma(f)}\n\n"
    hay = {"Packages": renglones.encode(), "Packages.gz": gzip.compress(renglones.encode(), 9, mtime=0)}
    for nombre, datos in hay.items():
        escribir(salida / nombre, datos)
    sumas = "".join(f" {hashlib.sha256(d).hexdigest()} {len(d)} {n}\n" for n, d in hay.items())
    release = (f"Origin: {TITULO.replace(':', '')}\nLabel: {TITULO.replace(':', '')}\nSuite: stable\nCodename: stable\nArchitectures: amd64\n"
               f"Date: {email.utils.format_datetime(datetime.datetime.now(datetime.timezone.utc), usegmt=True).replace('GMT', 'UTC')}\nSHA256:\n{sumas}")
    escribir(salida / "InRelease", gpg(llave, "--digest-algo", "SHA512", "--clearsign", "-o", "-", input=release.encode()).stdout)
    print(f"OK: repositorio en {salida}: {', '.join([*hay, 'InRelease'])}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", default=publicar.version_de_ahora())
    p.add_argument("--salida", type=pathlib.Path, default=publicar.INSTALADORES)
    p.add_argument("--llave", type=pathlib.Path)
    p.add_argument("--repositorio", default=REPOSITORIO, help="otra página, para probar")
    a = p.parse_args()
    if not re.fullmatch(r"\d+(\.\d+)+", a.version):
        publicar.morir(f"versión rara: {a.version}")
    armar(a.version, a.salida.resolve(), publicar.CASA / f".deb-{a.version}", a.llave, a.repositorio)
    if a.llave:
        repositorio(a.salida.resolve(), a.llave)
