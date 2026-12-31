"""./sk instalador linux: de lo que hay en esta copia a un solo archivo que cualquiera abre. GPL-3.0-or-later.

Nada está anotado a mano: las bibliotecas del puente salen de frente3d/puente.gdextension (si mañana hay otra, por ejemplo la de Rust, va sola), lo que
necesita cada una sale de ldd, y las rutas de adentro del programa están en frente3d/guiones/instalado.gd."""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tomllib
import zipfile

ACA = pathlib.Path(__file__).resolve().parent
VERSION_GODOT = "4.8.stable"
PLANTILLA = "linux_debug.x86_64"         # con comprobaciones: es como está compilado el puente y como se jugó siempre. Sin ellas, un error de un guion cierra el programa
ENTRADAS = {"godot": "Godot_v4.8-stable_export_templates.tpz", "sumas": "SHA512-SUMS.txt"}

# Lo que trae cualquier Linux con escritorio y tiene que ser lo de esa PC: el sistema, C++, el servidor gráfico y el controlador de la placa
DEL_SISTEMA = re.compile(r"(ld-linux.*|lib(c|m|dl|rt|pthread|resolv|stdc\+\+|gcc_s|asound|z|expat|X11|X11-xcb|xcb|Xau|Xdmcp|Xext|Xrender|Xfixes|drm|gbm|GL|EGL|GLX"
                         r"|wayland-client|wayland-egl|wayland-cursor))\.so.*")


def linux(sk, con_musica):
    base = sk.SALIDA / "godot" / "instalador"       # en .sk/godot
    arbol = base / "7k-moderno"
    destino = pathlib.Path(os.environ.get("SK_INSTALADORES") or sk.RAIZ / "instaladores")
    shutil.rmtree(base, ignore_errors=True)
    arbol.mkdir(parents=True)
    version = version_de(sk)

    poner_plantilla(sk)
    print("Compilando el juego 2D y el puente...", flush=True)
    sk.cmd_compilar(sk.argparse.Namespace(limpio=False, debug=False))
    sk.exigir_puente()
    if not sk.importado():
        print("Importando los recursos del 3D...", flush=True)
        sk.importar_recursos()

    print("Exportando el 3D...", flush=True)
    programa = arbol / "7k-moderno"
    rc, texto = sk.godot_sin_ventana("--export-debug", "Linux", str(programa), limite=3000)
    (base / "exportar.log").write_text(str(texto), encoding="utf-8")
    faltan = [n for n in ("7k-moderno", "7k-moderno.pck") if not (arbol / n).exists()]
    malos = [l for l in str(texto).splitlines() if re.search(r"SCRIPT ERROR|SHADER ERROR|Failed to export|Cannot export", l)]
    if rc or faltan or malos:
        sk.morir(f"no se pudo exportar ({rc}; falta {faltan}). {sk.relativo(base / 'exportar.log')}:\n" + "\n".join(malos[:10] or str(texto).splitlines()[-15:]))

    # ---------- el puente y la simulación
    del_puente = bibliotecas_del_puente(sk)
    for b in del_puente:
        shutil.copy2(b, arbol / b.name)
        (arbol / b.name).chmod(0o755)
    ajenas = copiar(bibliotecas(sk, del_puente), arbol, {b.name for b in del_puente})

    poner_rapido(sk, arbol, "librapido.so")

    # ---------- el 2D, con lo suyo
    juego = arbol / "juego"
    juego.mkdir()
    shutil.copy2(sk.BINARIO, juego / "7kaa")
    ajenas |= copiar(bibliotecas(sk, [sk.BINARIO]), juego / "bibliotecas", set())
    shutil.copytree(sk.DATOS, juego / "data", ignore=shutil.ignore_patterns("Makefile*", "MUSIC", "*.pyc"))
    shutil.copytree(sk.idiomas_del_3d(), arbol / "idiomas", ignore=shutil.ignore_patterns("*.po", "listo", "*.tmp"))
    if con_musica:
        poner_musica(sk, arbol)
    for b in [*(arbol / n.name for n in del_puente), juego / "7kaa"]:
        subprocess.run(["strip", "--strip-unneeded", str(b)], check=True)

    shutil.copy2(sk.FRENTE3D / "arte/interfaz/icono.png", arbol / "icono.png")
    shutil.copy2(ACA / "desinstalar.sh", arbol / "desinstalar.sh")
    (arbol / "LEEME.txt").write_text((ACA / "LEEME.txt").read_text(encoding="utf-8").replace("@VERSION@", version), encoding="utf-8")
    licencias(sk, arbol / "licencias", ajenas)
    return cerrar(sk, base, arbol, destino, version, glibc_minima(arbol))


def poner_rapido(sk, arbol, biblioteca):
    """Lo que está en Rust, en la carpeta «rapido» de al lado del programa, que es donde la busca guiones/rapido.gd. Sin ella el juego anda igual, con los guiones:
    por eso acá se exige, o saldría un instalador sin Rust y nadie se enteraría."""
    if not (sk.FRENTE3D / "rust/Cargo.toml").exists():
        return None
    de, a = sk.FRENTE3D / "bin/rapido", arbol / "rapido"
    if biblioteca.endswith(".so") and (error := sk.compilar_rapido()[0]):
        sk.morir(f"no se pudo compilar lo de Rust: {error}")
    a.mkdir()
    for nombre in (biblioteca, "rapido.gdextension"):
        if not (de / nombre).exists():
            sk.morir(f"falta {sk.relativo(de / nombre)}")
        shutil.copy2(de / nombre, a / nombre)
    if biblioteca.endswith(".so"):
        if sobran := bibliotecas(sk, [a / biblioteca]):
            sk.morir(f"{biblioteca} necesita {', '.join(sobran)}, que no va en el instalador")
        subprocess.run(["strip", "--strip-unneeded", str(a / biblioteca)], check=True)
    return a / biblioteca


def licencias_rust(sk, a):
    """Lo ajeno que va adentro de la biblioteca de Rust, según Cargo.lock. La MPL pide decir dónde está el código: es el de crates.io, sin cambios."""
    cerradura = sk.FRENTE3D / "rust/Cargo.lock"
    if not cerradura.exists():
        return
    a.mkdir()
    shutil.copyfile("/usr/share/common-licenses/MPL-2.0", a / "MPL-2.0.txt")
    casa, lista = sk.MOTOR.parent.parent / "rust/cargo/registry/src", []
    for p in tomllib.loads(cerradura.read_text(encoding="utf-8"))["package"]:
        if "source" not in p:
            continue                    # el nuestro
        nombre = f"{p['name']}-{p['version']}"
        carpeta = next(casa.glob(f"*/{nombre}"), None)
        if not carpeta:
            sk.morir(f"no encuentro {nombre} para copiar su licencia")
        licencia = tomllib.loads((carpeta / "Cargo.toml").read_text(encoding="utf-8"))["package"]["license"]
        textos = [f for f in sorted(carpeta.iterdir()) if re.match(r"(LICEN[CS]E|COPYING|NOTICE)", f.name, re.I)]
        for f in textos:
            shutil.copyfile(f, a / f"{nombre}-{f.name}")
        lista.append(f"{nombre}\t{licencia}\thttps://crates.io/crates/{p['name']}/{p['version']}")
    (a / "LISTA.txt").write_text("Lo que usa la biblioteca de Rust (carpeta rapido), sin cambios. El código de cada una está en su página:\n\n" + "\n".join(lista) + "\n", encoding="utf-8")


def version_de(sk):
    v = re.search(r'^config/version="(.*)"', (sk.FRENTE3D / "project.godot").read_text(encoding="utf-8"), re.M)[1]
    return v


def poner_plantilla(sk, cual=PLANTILLA):
    """Del paquete oficial sale sólo la de este sistema, y sólo si su suma es la que publica Godot."""
    lugar = pathlib.Path(sk.DATOS_DE_PRUEBA["XDG_DATA_HOME"]) / "godot/export_templates" / VERSION_GODOT / cual
    if lugar.exists():
        return
    carpeta = sk.MOTOR.parent.parent / "plantillas-godot-4.8"
    paquete = carpeta / ENTRADAS["godot"]
    if not paquete.exists():
        sk.morir(f"faltan las plantillas de Godot: {paquete}")
    print("Comprobando las plantillas de Godot...", flush=True)
    sumas = dict(reversed(l.split()) for l in (carpeta / ENTRADAS["sumas"]).read_text().splitlines() if len(l.split()) == 2)
    with open(paquete, "rb") as f:
        if hashlib.file_digest(f, "sha512").hexdigest() != sumas.get(paquete.name):
            sk.morir(f"{paquete.name} no tiene la suma oficial: no se usa")
    lugar.parent.mkdir(parents=True, exist_ok=True)
    nuevo = lugar.with_suffix(".nuevo")
    with zipfile.ZipFile(paquete) as z, z.open(f"templates/{cual}") as de, open(nuevo, "wb") as a:
        shutil.copyfileobj(de, a)
    nuevo.chmod(0o755)
    nuevo.rename(lugar)


def bibliotecas_del_puente(sk):
    """Lo de Linux que nombra puente.gdextension: la extensión y de qué depende, también el programa que prueba las partidas (comprobar_partida)."""
    nombres = []
    for renglon in (sk.FRENTE3D / "puente.gdextension").read_text(encoding="utf-8").splitlines():
        if renglon.startswith("linux"):
            nombres += re.findall(r'"res://([^"]+)"', renglon)
    rutas = [sk.FRENTE3D / n for n in dict.fromkeys(nombres)]
    if not rutas or not all(r.exists() for r in rutas):
        sk.morir(f"puente.gdextension nombra bibliotecas que no están: {nombres}")
    return rutas


def bibliotecas(sk, de):
    """{nombre: ruta} de lo que necesitan y no es del sistema, con lo que necesitan ésas."""
    hay = {}
    for f in de:
        for renglon in sk.correr(["ldd", str(f)]).stdout.splitlines():
            m = re.match(r"\s*(\S+) => (.+?)( \(0x.*)?$", renglon)
            if m and "not found" in m[2]:
                sk.morir(f"{f.name} necesita {m[1]}, que no está en esta PC")
            if m and not DEL_SISTEMA.fullmatch(m[1]):
                hay[m[1]] = pathlib.Path(m[2])
    return hay


def copiar(cuales, a, menos):
    a.mkdir(parents=True, exist_ok=True)
    for nombre, ruta in sorted(cuales.items()):
        if nombre not in menos:
            shutil.copyfile(ruta.resolve(), a / nombre)
            (a / nombre).chmod(0o755)
    return {r.resolve() for n, r in cuales.items() if n not in menos}


def poner_musica(sk, arbol):
    """Entera, sin cambios y con su licencia, que es lo que pide para repartirla."""
    de = pathlib.Path(sk.carpeta_de_musica() or "/nada")
    permiso = de.parent / "COPYING.music"
    if not permiso.exists():
        sk.morir("no encontré la música original con su COPYING.music al lado")
    shutil.copytree(de, arbol / "musica")
    shutil.copy2(permiso, arbol / "musica" / "COPYING.music")


def licencias(sk, a, ajenas):
    a.mkdir()
    shutil.copy2(sk.JUEGO / "COPYING", a / "GPL-2.txt")
    shutil.copyfile("/usr/share/common-licenses/GPL-3", a / "GPL-3.txt")
    shutil.copy2(sk.RAIZ / "docs/LICENCIAS-ARTE.md", a / "LICENCIAS-ARTE.md")
    shutil.copytree(sk.RAIZ / "docs/licencias", a / "arte")
    rc, texto = sk.godot_sin_ventana("--script", str(ACA / "licencias_godot.gd"), "--", str(a / "Godot.txt"))
    if rc or not (a / "Godot.txt").exists():
        sk.morir(f"Godot no dijo sus licencias ({rc}): {str(texto)[-800:]}")
    for nombre in ("LICENSE.md", "LICENSE"):
        if (sk.GODOT_CPP / nombre).exists():
            shutil.copy2(sk.GODOT_CPP / nombre, a / "godot-cpp.txt")
    # cada biblioteca es de un paquete de esta distribución, con su versión y su licencia
    otras, lista = a / "bibliotecas", []
    otras.mkdir()
    for ruta in sorted(ajenas):
        for prueba in (ruta, pathlib.Path(str(ruta).removeprefix("/usr"))):
            paquete = sk.correr(["dpkg", "-S", str(prueba)]).stdout.partition(": ")[0].split(",")[0].strip()
            if paquete:
                break
        else:
            sk.morir(f"no sé de qué paquete es {ruta}, y sin su licencia no puede ir")
        version, fuente = sk.correr(["dpkg-query", "-W", "-f=${Version}\t${source:Package} ${source:Version}", paquete]).stdout.split("\t")
        corto = paquete.split(":")[0]
        shutil.copyfile(f"/usr/share/doc/{corto}/copyright", otras / f"{corto}.txt")
        lista.append(f"{ruta.name}\t{corto} {version}\tfuente: {fuente}")
    (otras / "LISTA.txt").write_text("Bibliotecas de Ubuntu 24.04, sin cambios. El código de cada una: https://launchpad.net/ubuntu/+source/PAQUETE\n\n" + "\n".join(lista) + "\n", encoding="utf-8")
    licencias_rust(sk, a / "rust")
    codigo_fuente(sk, a / "codigo-fuente.tar.xz")


def codigo_fuente(sk, a):
    """La GPL pide el código con el programa: el del juego, el 3D, el puente y los guiones que hacen el arte. Los modelos, las imágenes y los videos ya van
    en el programa y en el repositorio público; de qué se hizo cada uno y con qué guion lo dice LICENCIAS-ARTE.md, que va acá adentro con esos guiones."""
    todos = sk.correr(["git", "-C", str(sk.RAIZ), "ls-files", "-co", "--exclude-standard"]).stdout.splitlines()
    fuera = re.compile(r"(docs/(?!LICENCIAS)|pruebas/|capturas/|juego/(data|doc)/)|.*\.(webp|png|jpg|glb|exr|ico|bin|gz|SAV|import|ogv)$")
    van = [f for f in todos if not fuera.match(f) and (sk.RAIZ / f).is_file()]
    empacar(sk.RAIZ, van, a, "7k-moderno-fuente/")


def empacar(carpeta, archivos, a, prefijo="", cuanto="-6"):
    """Un .tar.xz que sale igual si lo de adentro es igual."""
    tar = ["tar", "-C", str(carpeta), "--sort=name", "--mtime=2026-01-01 00:00Z", "--owner=0", "--group=0", "--numeric-owner", "--format=gnu", "--mode=u+rw,go+r-w",
           "--no-recursion", "--verbatim-files-from", "--null", "-T", "-", "-cf", "-"]
    if prefijo:
        tar.insert(3, f"--transform=flags=r;s,^,{prefijo},")
    with open(a, "wb") as f:
        t = subprocess.Popen(tar, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        x = subprocess.Popen(["xz", cuanto, "-T8", "--block-size=24MiB", "-c"], stdin=t.stdout, stdout=f)
        t.stdout.close()
        t.stdin.write(b"\0".join(os.fsencode(n) for n in sorted(archivos)))
        t.stdin.close()
        if t.wait() or x.wait():
            raise SystemExit(f"ERROR: no se pudo armar {a}")


def glibc_minima(arbol):
    """La glibc más nueva que pide algo de lo que va: con una más vieja no abre, y el instalador lo dice antes."""
    mayor = (2, 17)
    for f in arbol.rglob("*"):
        if f.is_file() and (f.name in ("7k-moderno", "7kaa", "comprobar_partida") or ".so" in f.name):
            dice = subprocess.run(["objdump", "-T", str(f)], text=True, capture_output=True).stdout
            mayor = max([mayor, *(tuple(map(int, v.split("."))) for v in re.findall(r"\(?GLIBC_(\d+\.\d+)", dice))])
    return ".".join(map(str, mayor))


def cerrar(sk, base, arbol, destino, version, glibc):
    archivos = sorted(str(f.relative_to(arbol)) for f in arbol.rglob("*") if f.is_file())
    (arbol / "archivos.txt").write_text("\n".join(archivos) + "\n", encoding="utf-8")
    ocupa = sum((arbol / f).stat().st_size for f in archivos) // 1_000_000 + 1
    print(f"Apretando {ocupa} MB en un solo archivo...", flush=True)
    paquete = base / "paquete.tar.xz"
    empacar(arbol, [*archivos, "archivos.txt"], paquete)

    guion = (ACA / "instalar.sh").read_text(encoding="utf-8")
    for clave, vale in {"SUMA": sk_suma(paquete), "OCUPA_MB": ocupa, "GLIBC": glibc, "VERSION": version}.items():
        guion = guion.replace(f"@{clave}@", str(vale))
    (base / "instalar.sh").write_text(guion, encoding="utf-8")
    (base / "instalar.inc").write_text(",".join(map(str, guion.encode())), encoding="ascii")
    arranque = base / "arranque"
    r = sk.correr(["gcc", "-Os", "-s", "-static", "-no-pie", "-Wall", "-funsigned-char", f"-I{base}", "-o", str(arranque), str(ACA / "arranque.c")])
    if r.returncode:
        sk.morir(f"no compila arranque.c: {r.stderr[-800:]}")
    destino.mkdir(parents=True, exist_ok=True)
    final = destino / "seven-kingdoms-ancient-adversaries-reborn-linux"
    nuevo = destino / ".seven-kingdoms-ancient-adversaries-reborn-linux.nuevo"
    with open(nuevo, "wb") as a:
        for parte in (arranque, paquete):
            with open(parte, "rb") as de:
                shutil.copyfileobj(de, a, 1 << 22)
        a.write(f"7KMODERNO {arranque.stat().st_size} {paquete.stat().st_size}".ljust(63).encode() + b"\n")
    nuevo.chmod(0o755)
    nuevo.rename(final)
    (destino / "seven-kingdoms-ancient-adversaries-reborn-linux.sha256").write_text(f"{sk_suma(final)}  {final.name}\n")
    paquete.unlink()
    shutil.rmtree(arbol)
    print(f"OK: {final}, {final.stat().st_size / 1e6:.0f} MB (instalado, {ocupa} MB), versión {version}, glibc {glibc} o más nueva")
    return final


def sk_suma(ruta):
    with open(ruta, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()
