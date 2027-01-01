"""Partidas en red entre Linux y Windows: el mismo juego con Wine, cada uno como si fuera otra PC, con su propia dirección en una red local sin salida (unshare). Órdenes al azar en todos, y cada día tiene que dar igual en todos.

    python3 pruebas/red/con_windows.py [CUADROS]        después de ./sk puente y de «make -f windows.mk» en frente3d/puente

Sirve el Wine del Proton de Steam, que sólo se lee, con su propia carpeta. No cambia nada del sistema ni descarga nada. GPL-3.0-or-later."""
import concurrent.futures
import os
import pathlib
import shlex
import shutil
import subprocess
import sys

R = pathlib.Path(__file__).resolve().parents[2]
B = R / ".sk/red-windows"
P = R / "frente3d/puente"
DE = pathlib.Path(os.environ["SK_INSTALADAS"]) if "SK_INSTALADAS" in os.environ else None      # una carpeta con linux/ y windows/ ya instalados: se prueban ésos
DE_QUIEN_MIRA = {"unidades", "edificios", "reinos", "noticias"}      # guardan cuál es el reino propio y qué se le avisó
CASOS = {      # quién crea, y quiénes entran; L es Linux, W es Windows y T, un tramposo en Linux (después de «make -f ataque.mk ataque»)
    "crea-linux": ("LW", "10.9.9.1", {}), "crea-windows": ("WL", "10.9.9.1", {}), "tres": ("LLW", "10.9.9.1", {}), "tres-crea-windows": ("WLL", "10.9.9.1", {}),
    "lista-de-la-red-entre-linux": ("LL", "lan", {}), "lista-de-la-red": ("LW", "lan", {}), "lista-de-la-red-de-windows": ("WL", "lan", {}), "windows-se-retira": ("LW", "10.9.9.1", {1: ["retirarse=900"]}),
    "con-trampas": ("WTL", "10.9.9.1", {1: ["atacar=12"]}), "con-un-paquete-roto": ("WTL", "10.9.9.1", {0: ["tramposo=1"], 1: ["roto=7", "en=300"], 2: ["tramposo=1"]})}


def wine():
    proton = sorted(pathlib.Path.home().glob(".steam/steam/steamapps/common/Proton */files/bin/wine64"))
    return next((pathlib.Path(w) for w in ("/usr/lib/wine/wine64", shutil.which("wine64"), *map(str, reversed(proton))) if w and os.path.exists(w)), None)


def entorno(w, prefijo):
    libs = [str(w.parents[1] / l) for l in ("lib64", "lib", "lib/x86_64-linux-gnu")]
    e = {**os.environ, "LANG": "C.UTF-8", "WINEPREFIX": str(prefijo), "WINEDEBUG": "-all", "WINEDLLOVERRIDES": "mscoree,mshtml,winemenubuilder.exe="}
    if not str(w).startswith("/usr/"):
        e |= {"LD_LIBRARY_PATH": ":".join(libs), "WINEDLLPATH": ":".join(l + "/wine" for l in libs[:2])}
    for v in ("DISPLAY", "WAYLAND_DISPLAY"):
        e.pop(v, None)
    return e


def caso(nombre, w, cuadros):
    quienes, donde, mas = CASOS[nombre]
    d = B / nombre
    guion = "set -e; ip link add br0 type bridge; ip link set br0 up; "
    for k in range(len(quienes)):      # una «PC» por jugador, todas enchufadas al mismo aparato
        guion += (f"unshare -n sleep 1000 & n{k}=$!; sleep 0.3; ip link add v{k} type veth peer name w{k} netns $n{k}; ip link set v{k} master br0 up; en{k}='nsenter -t '$n{k}' -n'; "
                  f"$en{k} ip link set lo up; $en{k} ip addr add 10.9.9.{k + 1}/24 brd 10.9.9.255 dev w{k}; $en{k} ip link set w{k} up; $en{k} ip route add default via 10.9.9.254; ")
    guion += "set +e; "
    for k, q in enumerate(quienes):
        (d / str(k)).mkdir(parents=True)
        z = (lambda p: "Z:" + str(p).replace("/", "\\")) if q == "W" else str
        manda = [str(w), str(P / "obj-windows/probar_sim.exe"), z(next((DE / "windows").rglob("7ksim.dll")) if DE else R / "frente3d/bin/7ksim.dll")] if q == "W" else [str(P / "obj/probar_sim"), str(next((DE / "linux").rglob("lib7ksim.so")) if DE else P / "obj-ataque/rapida/lib7ksim.so" if q == "T" else R / "frente3d/bin/lib7ksim.so")]
        manda += [f"datos={z(R / 'juego/data')}", f"config={z(d / str(k))}", f"partes={z(d / str(k) / 'partes.tsv')}", f"cuadros={cuadros}", f"jugador={'Ana Beto Caro'.split()[k]}",
                  f"azar={k + 1}", f"jugadores={len(quienes)}", f"red={donde if k else 'crear'}", *mas.get(k, [])]
        guion += f"$en{k} {'' if q == 'W' else f'env -u LD_LIBRARY_PATH MALLOC_PERTURB_={60 + 37 * k} '}{shlex.join(manda)} > {shlex.quote(str(d / str(k) / 'sale.txt'))} 2>&1 & p{k}=$!; sleep {2 if q == 'W' else 0.5}; "
    guion += "".join(f"wait $p{k}; echo $?; " for k in range(len(quienes)))
    try:
        rcs = subprocess.run(["unshare", "-rn", "--kill-child", "--fork", "--pid", "--mount-proc", "bash", "-c", guion], env=entorno(w, B / f"wine-{nombre}") | {"MALLOC_PERTURB_": "0"}, text=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=240).stdout.split()
    except subprocess.TimeoutExpired:
        rcs = ["no terminó"]
    expulsado = [k for k in range(len(quienes)) if any(o.startswith("roto=") for o in mas.get(k, []))]
    if {rc for k, rc in enumerate(rcs) if k not in expulsado} != {"0"}:
        return False, f"{nombre}: terminaron con {rcs}\n" + "\n".join(f"--- {k}\n" + (d / str(k) / "sale.txt").read_text(errors="replace")[-900:] for k in range(len(quienes)))
    filas = [[l.split("\t") for l in (d / str(k) / "partes.tsv").read_text().splitlines()] for k in range(len(quienes)) if k not in expulsado]
    largo = min(map(len, filas))
    if largo < 10 or not mas and len({len(f) for f in filas}) > 1:
        return False, f"{nombre}: anotaron {[len(f) for f in filas]} días"
    for dia in zip(*(f[:largo] for f in filas)):
        mal = [c for c, *v in zip(filas[0][0], *dia) if len(set(v)) > 1 and c not in DE_QUIEN_MIRA]
        if mal:
            return False, f"{nombre}: el {dia[0][1]} dejan de coincidir: {', '.join(mal)}"
    return True, f"{nombre}: la misma partida en los {len(filas)}, {largo - 1} días"


def main():
    w = wine()
    if not w or not (R / "frente3d/bin/7ksim.dll").exists():
        print("NO SE PROBÓ: falta un Wine de 64 bits o compilar para Windows")
        return 0
    shutil.rmtree(B, ignore_errors=True)
    B.mkdir(parents=True)
    cuantos = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    with concurrent.futures.ThreadPoolExecutor(4) as e:
        res = list(e.map(lambda n: caso(n, w, cuantos), CASOS))
    for n in CASOS:      # el Windows de cada uno pesa cientos de MB
        shutil.rmtree(B / f"wine-{n}", ignore_errors=True)
    print("\n".join(("  " if ok else "NO: ") + q for ok, q in res))
    return 0 if all(ok for ok, _ in res) else 1


sys.exit(main())
