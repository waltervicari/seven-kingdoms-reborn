#!/usr/bin/env python3
"""Prueba el instalador como si fuera otra PC: sin nada de /home, en una casa vacía con partidas de mentira. Instala, abre una partida de verdad en 3D, abre el
2D, vuelve a instalar encima, desinstala, y mira que las partidas no cambiaron. Va por turno y con pantalla virtual:
    python3 herramientas/instalador/probar.py instaladores/seven-kingdoms-ancient-adversaries-reborn-linux CARPETA_DE_SALIDA
GPL-3.0-or-later."""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

instalador, salida = (pathlib.Path(x).resolve() for x in sys.argv[1:3])
casa = salida / "casa de otro"                      # con espacios, a propósito
shutil.rmtree(salida, ignore_errors=True)
suyas = casa / ".local/share/7kfans.com/7kaa"
suyas.mkdir(parents=True)
(suyas / "JUGA_001.SAV").write_bytes(b"una partida guardada")
opciones = casa / ".local/share/godot/app_userdata/7k-moderno"
opciones.mkdir(parents=True)
(opciones / "interfaz.cfg").write_text('[interfaz]\n\nidioma="de"\n')
(casa / ".local/share/applications").mkdir()
OTRA = pathlib.Path("/home/otra casa")
DEST = casa / ".local/opt/7k-moderno"
fallas, memoria = [], {}


def comprobar(bien, que):
    print("ok   " if bien else "FALLA", que, flush=True)
    if not bien:
        fallas.append(que)


def en_otra(*cmd, limite=600, **entorno):
    env = {"HOME": str(OTRA), "PATH": "/usr/bin:/bin", "LANG": "es_AR.UTF-8", "XDG_RUNTIME_DIR": "/tmp", "SDL_AUDIODRIVER": "dummy", **entorno}
    r = subprocess.run(["bwrap", "--dev-bind", "/", "/", "--tmpfs", "/home", "--bind", str(casa), str(OTRA), "--ro-bind", str(instalador), "/home/instalador", "--bind", str(salida), "/home/salida",
                        "--unshare-net", "--die-with-parent", "--chdir", "/", "--clearenv", *(x for k, v in env.items() for x in ("--setenv", k, v)), *cmd],
                       text=True, errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limite)
    return r.returncode, r.stdout


def sumas():
    return {str(f.relative_to(casa)): hashlib.sha1(f.read_bytes()).hexdigest() for d in (suyas, opciones) for f in d.rglob("*") if f.is_file() and f.suffix in (".SAV", ".cfg")}


antes = sumas()
rc, texto = en_otra("/home/instalador", "--sin-abrir")
comprobar(rc == 0 and (DEST / "7k-moderno").exists(), f"instala sin sudo: {texto.strip().splitlines()[-2:]}")
menu = casa / ".local/share/applications/7k-moderno.desktop"
comprobar(menu.exists() and subprocess.run(["desktop-file-validate", str(menu)]).returncode == 0 if shutil.which("desktop-file-validate") else menu.exists(), "queda en el menú de aplicaciones")

r, w = os.pipe()
x = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1600x900x24", "-nolisten", "tcp"], pass_fds=(w,), stderr=subprocess.DEVNULL)
os.close(w)
pantalla = {"DISPLAY": ":" + os.fdopen(r).readline().strip(), "MESA_VK_WSI_DEBUG": "sw"}
try:
    programa = str(OTRA / ".local/opt/7k-moderno/7k-moderno")
    for calidad in ("media", "baja"):
        rc, texto = en_otra(programa, "--audio-driver", "Dummy", "--", '--sim={"semilla":124,"reinos":7,"dificultad":4}', "--hasta=3000", f"--calidad={calidad}", "--velocidad=0",
                            f"--captura=/home/salida/{calidad}.png", "--cuadros=150", LD_DEBUG="files", **pantalla)
        (salida / f"{calidad}.txt").write_text(texto)
        memoria[calidad] = json.loads(next((l[5:] for l in texto.splitlines() if l.startswith('SK3D ')), '{}')).get('texturas_mb', 0)
        if (DEST / "rapido").exists():           # si no carga, el juego sigue con los guiones y no dice nada
            comprobar(bool(re.search(r"calling init: .*rapido/librapido.so", texto)), f"lo de Rust se carga desde lo instalado, calidad {calidad}")
        errores = [l for l in texto.splitlines() if re.search(r"SCRIPT ERROR|SHADER ERROR|\bERROR\b", l)]
        comprobar(rc == 0 and (salida / f"{calidad}.png").exists() and not errores, f"abre una partida en 3D, calidad {calidad}: {errores[:3] or next((l for l in texto.splitlines() if l.startswith('SK3D')), '')[:200]}")
    comprobar(0 < memoria["baja"] < memoria["media"] * 0.75, f"en baja las texturas se achican: {memoria} MB")      # lo que Godot exporta no es igual a lo del repositorio
    d = OTRA / ".local/opt/7k-moderno"
    rc, texto = en_otra(str(d / "comprobar_partida"), str(d / "lib7ksim.so"), str(d / "juego/data"), "/tmp", str(OTRA / ".local/share/7kfans.com/7kaa/JUGA_001.SAV"))
    comprobar(rc == 3, f"comprobar_partida anda en lo instalado y rechaza una dañada ({rc}) {texto[-300:] if rc != 3 else ''}")
    d = OTRA / ".local/opt/7k-moderno/juego"
    rc, texto = en_otra(str(d / "7kaa"), "-win", "-demo", "-noaudio", "-testframes", "300", SKDATA=str(d / "data"), SKLOCALE=str(d.parent / "idiomas"), LD_LIBRARY_PATH=str(d / "bibliotecas"),
                        SKCONFIG="/tmp", SDL_VIDEODRIVER="x11", **pantalla)
    comprobar(rc == 0, f"el 2D abre y juega 300 cuadros con sus bibliotecas ({rc}) {texto[-300:] if rc else ''}")
finally:
    x.terminate()
    x.wait()

comprobar(all(sumas().get(k) == v for k, v in antes.items()), "jugar no tocó las partidas ni las opciones que había")
antes = sumas()
(DEST / "musica").mkdir(exist_ok=True)
(DEST / "musica/mia.txt").write_text("de quien juega")
rc, texto = en_otra("/home/instalador", "--sin-abrir")
comprobar(rc == 0 and (DEST / "musica/mia.txt").exists() and (DEST / "7k-moderno").exists(), "instalar encima actualiza, y lo agregado sigue")
(DEST / "musica/mia.txt").unlink()
rc, texto = en_otra("sh", str(OTRA / ".local/opt/7k-moderno/desinstalar.sh"))
comprobar(rc == 0 and not DEST.exists() and not menu.exists() and not list((casa / ".local/opt").iterdir()), f"desinstala y no deja nada: {texto.strip()}")
comprobar(sumas() == antes, f"las partidas y las opciones siguen iguales ({len(antes)} archivos)")

cortado = salida / "cortado"
with open(instalador, "rb") as a, open(cortado, "wb") as b:
    b.write(a.read(5_000_000))
cortado.chmod(0o755)
rc, texto = en_otra("/home/salida/cortado")
comprobar(rc != 0 and not DEST.exists(), f"un archivo cortado no instala nada, y lo dice: {texto.strip()}")
cortado.unlink()
print("TODO OK" if not fallas else f"{len(fallas)} FALLAS")
sys.exit(bool(fallas))
