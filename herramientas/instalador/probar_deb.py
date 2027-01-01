#!/usr/bin/env python3
"""Prueba el .deb y su repositorio con el apt de esta PC, sin sudo y sin tocarla: lo que apt y dpkg escriben son copias en la carpeta de salida, y la página es
un servidor de acá que contesta como GitHub. Instala la versión vieja, se actualiza sola por apt, juega en 3D y en 2D, y se desinstala:
    python3 herramientas/instalador/probar_deb.py CARPETA_DEL_VIEJO CARPETA_DEL_NUEVO CARPETA_DE_SALIDA
Las dos carpetas las arma deb.py (primero la vieja: apt no acepta una lista con fecha anterior) con una llave de prueba y --repositorio http://127.0.0.1:8123/releases/latest/download/. GPL-3.0-or-later."""
import functools
import http.server
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import deb
import publicar

viejo, nuevo, salida = (pathlib.Path(x).resolve() for x in sys.argv[1:4])
P, PUERTO = deb.PAQUETE, 8123
shutil.rmtree(salida, ignore_errors=True)
sis, casa = salida / "sistema", salida / "casa de otro"
COPIAS = ["etc", "var/lib/dpkg", "usr/share/applications", "usr/share/icons/hicolor", "usr/share/metainfo", "usr/share/keyrings", "usr/games"]
VACIAS = ["opt", "etc/apt/sources.list.d", "usr/share/doc", "var/lib/apt", "var/cache/apt", "var/log", "web"]
for d in COPIAS:
    (sis / d).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-r", "--no-preserve=ownership", f"/{d}", str((sis / d).parent)], stderr=subprocess.DEVNULL)      # lo que sólo lee el administrador no hace falta
for d in VACIAS:
    shutil.rmtree(sis / d, ignore_errors=True)
    (sis / d).mkdir(parents=True)
(sis / "nada").mkdir()
for f in ("lock", "lock-frontend", "triggers/Lock"):
    (sis / "var/lib/dpkg" / f).unlink(missing_ok=True)
for d in ("var/lib/apt/lists/partial", "var/cache/apt/archives/partial", "var/log/apt"):
    (sis / d).mkdir(parents=True)
(sis / "apt.conf").write_text('Dir::Etc::parts "/home/nada"; Dir::Etc::sourcelist "/home/nada/no"; Dir::Etc::preferencesparts "/home/nada"; APT::Sandbox::User "root"; APT::Get::Assume-Yes "true"; APT::Install-Recommends "false"; Dpkg::Use-Pty "0"; APT::Color "0";')
suyas = casa / ".local/share/7kfans.com/7kaa"
suyas.mkdir(parents=True)
(suyas / "JUGA_001.SAV").write_bytes(b"una partida guardada")
fallas = []


def comprobar(bien, que):
    print("ok   " if bien else "FALLA", que, flush=True)
    if not bien:
        fallas.append(que)


def dentro(*cmd, sudo=True, limite=900, **entorno):
    """Con sudo, lo que hace apt; sin él, quien juega: el sistema se ve igual, pero no se puede escribir"""
    env = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin:/usr/games", "LANG": "C.UTF-8", "HOME": "/home/otra casa", "DEBIAN_FRONTEND": "noninteractive", "APT_CONFIG": "/home/apt.conf", **entorno}
    con = ["bwrap", "--dev-bind", "/", "/", "--tmpfs", "/home", "--die-with-parent"]
    con += ["--tmpfs", "/run", "--unshare-user", "--uid", "0", "--gid", "0"] if sudo else ["--unshare-net"]
    con += [x for d in COPIAS + VACIAS[:-1] for x in ("--bind" if sudo else "--ro-bind", str(sis / d), f"/{d}")]
    con += ["--ro-bind", str(sis / "apt.conf"), "/home/apt.conf", "--ro-bind", str(sis / "nada"), "/home/nada", "--ro-bind", str(viejo), "/home/viejo", "--bind", str(casa), "/home/otra casa", "--bind", str(salida), "/home/salida"]
    r = subprocess.run([*con, "--chdir", "/", "--clearenv", *(x for k, v in env.items() for x in ("--setenv", k, v)), *cmd], text=True, errors="replace",
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limite)
    return r.returncode, r.stdout


class ComoGitHub(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        m = re.fullmatch(r"/releases/latest/download/(?:\./)?([^/]+)", self.path)
        if m:
            self.send_response(302)
            self.send_header("Location", f"/archivos/{m[1]}")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        self.path = self.path.removeprefix("/archivos")
        super().do_GET()

    def log_message(self, *_):
        pass


def publicada(de):
    for f in (sis / "web").iterdir():
        f.unlink()
    for f in de.iterdir():
        (sis / "web" / f.name).symlink_to(f)


def version():
    return dentro("dpkg-query", "-W", "-f=${Status} ${Version}", P)[1]


def igual_a(cual):
    """Lo instalado, contra lo que dejó el instalador publicado"""
    de, a = publicar.CASA / cual / "linux", sis / "opt" / P
    tiene = {k: v for k, v in publicar.archivos(a).items() if k not in ("LEEME.txt", deb.MARCA)}
    va = {deb.RECURSOS if k == "7k-moderno.pck" else k: v for k, v in publicar.archivos(de).items() if k not in deb.SOBRAN | {"LEEME.txt"}}
    return tiene.keys() == va.keys() and all(publicar.suma(va[k]) == publicar.suma(tiene[k]) and va[k].stat().st_mode & 0o777 == tiene[k].stat().st_mode & 0o777 for k in va)


del_viejo, del_nuevo = (next(d.glob("*.deb")) for d in (viejo, nuevo))
v_vieja, v_nueva = (f.name.split("_")[1] for f in (del_viejo, del_nuevo))
servidor = http.server.ThreadingHTTPServer(("127.0.0.1", PUERTO), functools.partial(ComoGitHub, directory=str(sis / "web")))
threading.Thread(target=servidor.serve_forever, daemon=True).start()
foto = lambda: {str(f.relative_to(sis)) for d in COPIAS[1:] + VACIAS[:3] for f in (sis / d).rglob("*") if not str(f).startswith(str(sis / "var/lib/dpkg")) and not f.name.endswith(("cache", ".cache"))}
antes = foto()
LISTA = sis / f"etc/apt/sources.list.d/{P}.list"

publicada(viejo)
rc, texto = dentro("apt-get", "install", f"/home/viejo/{del_viejo.name}")
comprobar(rc == 0 and version() == f"install ok installed {v_vieja}", f"apt instala el archivo bajado: {version()} {texto[-900:] if rc else ''}")
comprobar(LISTA.exists() and igual_a(v_vieja), f"agrega su repositorio, y lo instalado es lo publicado, byte por byte: {LISTA.read_text().strip() if LISTA.exists() else ''}")
rc, texto = dentro("apt-get", "update")
avisos = [l for l in texto.splitlines() if re.match("[WE]:", l)]
comprobar(rc == 0 and "InRelease" in texto and not avisos, f"apt update lee el repositorio, sin avisos {texto[-900:] if rc or avisos or 'InRelease' not in texto else ''}")
comprobar(f"127.0.0.1:{PUERTO}" in dentro("apt-cache", "policy", P)[1], "y ahí encuentra el juego")
rc, texto = dentro("apt-get", "-s", "upgrade")
comprobar(rc == 0 and f"Inst {P}" not in texto, "sin versión nueva no ofrece nada")

publicada(nuevo)
(sis / "web/Packages.gz").unlink()
(sis / "web/Packages").unlink()
for n in ("Packages", "Packages.gz"):
    (sis / "web" / n).write_bytes(b"cambiado por otro")
rc, texto = dentro("apt-get", "update")
comprobar(f"Inst {P}" not in dentro("apt-get", "-s", "upgrade")[1] and re.search(r"^[WE]:", texto, re.M), "una lista cambiada por otro no se acepta")
publicada(nuevo)
(sis / "web/InRelease").unlink()
(sis / "web/InRelease").write_text((nuevo / "InRelease").read_text().replace("Suite: stable", "Suite: stabla"))
rc, texto = dentro("apt-get", "update")
comprobar(f"Inst {P}" not in dentro("apt-get", "-s", "upgrade")[1] and re.search(r"BADSIG|not signed|invalid|is not valid", texto), "una firma mala tampoco")

publicada(nuevo)
rc, texto = dentro("apt-get", "update")
rc2, texto2 = dentro("apt-get", "upgrade")
comprobar(rc == rc2 == 0 and version() == f"install ok installed {v_nueva}", f"la versión nueva llega con apt upgrade: {version()} {(texto + texto2)[-900:] if rc or rc2 else ''}")
comprobar(igual_a(v_nueva), f"queda igual a la {v_nueva} publicada, byte por byte")
comprobar((sis / "usr/games" / P).stat().st_mode & 0o111 and (sis / f"usr/share/applications/{P}.desktop").exists(), "está en el menú y en la terminal")
for cmd in (["desktop-file-validate", f"/usr/share/applications/{P}.desktop"], ["appstreamcli", "validate", "--no-net", f"/usr/share/metainfo/{deb.ID}.metainfo.xml"]):
    if shutil.which(cmd[0]):
        rc, texto = dentro(*cmd)
        comprobar(rc == 0, f"{cmd[0]}: {texto.strip()[-700:] if rc else 'bien'}")

r, w = os.pipe()
x = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1600x900x24", "-nolisten", "tcp"], pass_fds=(w,), stderr=subprocess.DEVNULL)
os.close(w)
pantalla = {"DISPLAY": ":" + os.fdopen(r).readline().strip(), "MESA_VK_WSI_DEBUG": "sw", "SDL_AUDIODRIVER": "dummy", "XDG_RUNTIME_DIR": "/tmp"}
try:
    rc, texto = dentro(P, "--audio-driver", "Dummy", "--", '--sim={"semilla":124,"reinos":7,"dificultad":4}', "--hasta=3000", "--calidad=media", "--velocidad=0",
                       "--captura=/home/salida/partida.png", "--cuadros=150", sudo=False, LD_DEBUG="files", **pantalla)
    (salida / "partida.txt").write_text(texto)
    errores = [l for l in texto.splitlines() if re.search(r"SCRIPT ERROR|SHADER ERROR|\bERROR\b", l)]
    comprobar(rc == 0 and (salida / "partida.png").exists() and not errores, f"abre una partida en 3D, sin poder escribir en su carpeta ({rc}): {errores[:3] or next((l for l in texto.splitlines() if l.startswith('SK3D')), '')[:160]}")
    comprobar(bool(re.search(r"calling init: .*rapido/librapido.so", texto)), "lo de Rust se carga")
    # de qué paquete es cada biblioteca del sistema que abrió el programa mismo, y si el .deb la pide
    pide = set(re.findall(r"[a-z0-9][a-z0-9+.-]+", re.sub(r"\([^)]*\)", "", " ".join(deb.NECESITA + deb.CONVIENE) + " libc6")))
    abre = {m[1] for m in re.finditer(r"file=(lib\S+) \[0\];\s+(?:needed|dynamically loaded) by (?:/opt/\S+|\S*seven-kingdoms-reborn) \[0\]", texto)}
    faltan = {}
    for b in abre:
        donde = re.search(rf"calling init: (/\S+/{re.escape(b)})$", texto, re.M)
        if donde and not donde[1].startswith("/opt/"):
            for ruta in (donde[1], os.path.realpath(donde[1]), os.path.realpath(donde[1]).removeprefix("/usr")):
                if de := subprocess.run(["dpkg", "-S", ruta], capture_output=True, text=True).stdout.split(":")[0]:
                    break
            if de not in pide:
                faltan[b] = de
    comprobar(len(abre) > 8 and not faltan, f"el paquete pide todo lo que el programa abre ({len(abre)} bibliotecas) {faltan or ''}")
    d = f"/opt/{P}"
    rc, texto = dentro(f"{d}/juego/7kaa", "-win", "-demo", "-noaudio", "-testframes", "300", sudo=False, SKDATA=f"{d}/juego/data", SKLOCALE=f"{d}/idiomas", LD_LIBRARY_PATH=f"{d}/juego/bibliotecas",
                       SKCONFIG="/tmp", SDL_VIDEODRIVER="x11", **pantalla)
    comprobar(rc == 0, f"el 2D abre y juega 300 cuadros ({rc}) {texto[-300:] if rc else ''}")
    # con la portada abierta: ahí se busca si hay versión nueva, y ésta no tiene que buscar
    rc, texto = dentro("timeout", "-s", "KILL", "25", P, "--audio-driver", "Dummy", "--", "--sin_intro", sudo=False, **pantalla)
    (salida / "portada.txt").write_text(texto)
    comprobar(not re.search(r"SCRIPT ERROR", texto) and not list(casa.rglob("*actualizacion*")), "la portada abre, y el juego no se actualiza por su cuenta")
finally:
    x.terminate()
    x.wait()

LISTA.unlink()
shutil.copy2(del_nuevo, salida)
rc, texto = dentro("apt-get", "install", "--reinstall", f"/home/salida/{del_nuevo.name}")
comprobar(rc == 0 and not LISTA.exists(), f"si alguien sacó el repositorio, instalar encima no lo vuelve a poner {texto[-500:] if rc else ''}")
(salida / del_nuevo.name).unlink()
rc, texto = dentro("apt-get", "remove", P)
quedo = sorted(foto() - antes)
comprobar(rc == 0 and not quedo and antes <= foto(), f"apt remove no deja nada, tampoco el repositorio {quedo[:5] or ''} {texto[-500:] if rc else ''}")
rc, texto = dentro("apt-get", "install", f"/home/viejo/{del_viejo.name}")
comprobar(rc == 0 and LISTA.exists(), "si se vuelve a instalar, el repositorio vuelve")
rc, texto = dentro("apt-get", "purge", P)
comprobar(rc == 0 and not (foto() - antes), "apt purge tampoco deja nada")
comprobar((suyas / "JUGA_001.SAV").read_bytes() == b"una partida guardada", "las partidas guardadas siguen")
servidor.shutdown()
if not fallas:
    shutil.rmtree(sis)
print("TODO OK" if not fallas else f"{len(fallas)} FALLAS")
sys.exit(bool(fallas))
