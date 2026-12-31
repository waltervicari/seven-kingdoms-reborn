"""./sk instalador windows: un solo .exe que instala el juego entero en Windows 10 u 11 de 64 bits, armado desde Linux. GPL-3.0-or-later.

El instalador se hace con NSIS y no con un .exe que sólo se extrae: el 7-Zip de Ubuntu no trae el arranque para Windows, y NSIS además pone el juego en el menú
Inicio y lo deja desinstalar, sin pedir administrador. Su tope son 2 GB por instalador: ver cerrar(). El guion es windows.nsi.

Lo que falta no se baja solo: el comando lo dice, con nombre, página, tamaño y licencia. --preparar hace igual todo lo que no necesita el compilador."""
import hashlib
import os
import pathlib
import re
import shutil
import struct
import subprocess
import zipfile

import linux

ACA = pathlib.Path(__file__).resolve().parent
TIPO = "x86_64-w64-mingw32"
PLANTILLA = "windows_debug_x86_64.exe"          # con comprobaciones, como en linux.py
APT = {f"{TIPO}-g++-posix": "g++-mingw-w64-x86-64-posix", "makensis": "nsis"}
DESTINO_RUST = "x86_64-pc-windows-gnu"
RELLENO = b"RELLENO de ./sk instalador windows --preparar"

# Sólo para la vista clásica (el 2D): sin éstas se arma igual, sin ella. Van sin abrir en ~/.local/share/7k-moderno/windows/
BAJAR = {
    "SDL2": ("SDL2-devel-2.32.10-mingw.tar.gz", "https://github.com/libsdl-org/SDL/releases/tag/release-2.32.10", 13892870, "zlib",
             "83a5d74012311edc3c0d40ea6faecbe57ad692aa033fa5dc273cc937e3938ff2"),
    "OpenAL": ("openal-soft-1.25.2-bin.zip", "https://github.com/kcat/openal-soft/releases/tag/1.25.2", 18574944, "LGPL-2.0-or-later",
               "67a0c4b800bd860c93c04f38caf8cbe4875f9c84700ac430efc451f70e265434"),
}


def bajado(sk):
    return sk.MOTOR.parent.parent / "windows"


def lo_que_falta(sk):
    """(sin lo que no se puede, sin lo que sale sin la vista clásica), en renglones para leer."""
    paquetes = [p for programa, p in APT.items() if not shutil.which(programa)]
    hace_falta = [f"sudo apt install --no-install-recommends {' '.join(paquetes)}"] if paquetes else []
    if (sk.FRENTE3D / "rust/Cargo.toml").exists() and not list((sk.MOTOR.parent.parent / "rust/rustup/toolchains").glob(f"*/lib/rustlib/{DESTINO_RUST}")):
        hace_falta.append(f"rustup target add {DESTINO_RUST}      (la biblioteca de Rust para Windows, 28 MB, de static.rust-lang.org, MIT o Apache-2.0)")
    clasica = [f"{nombre}      ({pagina}, {mide} bytes, {licencia})" for nombre, pagina, mide, licencia, _ in BAJAR.values() if not (bajado(sk) / nombre).exists()]
    return hace_falta, clasica


def windows(sk, con_musica, preparar=False, tienda=False):
    falta, sin_clasica = lo_que_falta(sk)
    for titulo, cuales in (("Para armar el de Windows falta:", falta), (f"Para que traiga la vista clásica falta, en {bajado(sk)}:", sin_clasica)):
        if cuales:
            print(titulo, *(f"  {c}" for c in cuales), sep="\n", flush=True)
    if falta and not preparar:
        sk.morir("con --preparar hace todo lo que se puede sin eso")

    base = sk.SALIDA / "instalador-windows"
    arbol = base / "7k-moderno"
    shutil.rmtree(base, ignore_errors=True)
    arbol.mkdir(parents=True)
    version = linux.version_de(sk)
    linux.poner_plantilla(sk, PLANTILLA)

    if falta:
        print("SIN COMPILAR: en lugar de las bibliotecas va un relleno, y el resultado no se puede jugar.", flush=True)
    else:
        compilar(sk)
        probar(sk, base)
    exportar(sk, base, arbol, rellenar=bool(falta))

    juego = arbol / "juego"
    shutil.copytree(sk.DATOS, juego / "data", ignore=shutil.ignore_patterns("Makefile*", "MUSIC", "*.pyc"))
    shutil.copytree(sk.idiomas_del_3d(), arbol / "idiomas", ignore=shutil.ignore_patterns("*.po", "listo", "*.tmp"))
    if con_musica:
        linux.poner_musica(sk, arbol)
    if not falta and not sin_clasica:
        clasica(sk, base, juego)
    linux.licencias(sk, arbol / "licencias", set())
    licencias_de_windows(sk, arbol / "licencias" / "bibliotecas", con_clasica=(juego / "7kaa.exe").exists())
    leeme = (ACA / "LEEME-windows.txt").read_text(encoding="utf-8").replace("@VERSION@", version)
    (arbol / "LEEME.txt").write_text(leeme, encoding="utf-8-sig", newline="\r\n")
    icono(sk, base / "icono.ico")
    if tienda:
        import tienda as msix
        return msix.cerrar(sk, arbol, version)
    return cerrar(sk, base, arbol, version, bool(falta))


# ---------------------------------------------------------------- compilar

def anotado(sk, nombre, cmd, **kw):
    log = sk.SALIDA / f"windows-{nombre}.log"
    with open(log, "w") as f:
        rc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, **kw).returncode
    if rc:
        renglones = log.read_text(errors="replace").splitlines()
        malos = [l for l in renglones if re.search(r"\berror\b|undefined reference|\*\*\*", l, re.I)]
        sk.morir(f"falló {nombre} para Windows. {sk.relativo(log)}:\n" + "\n".join(malos[:25] or renglones[-15:]))


def compilar(sk):
    hilos = f"-j{os.cpu_count() or 4}"
    if not (sk.GODOT_CPP / "bin/libgodot-cpp.windows.template_debug.x86_64.a").exists():
        print("Compilando godot-cpp para Windows (unos minutos, una sola vez)...", flush=True)
        anotado(sk, "godot-cpp", [str(sk.SCONS), hilos, "platform=windows", "use_mingw=yes", "arch=x86_64", "target=template_debug", "api_version=4.8"], cwd=sk.GODOT_CPP)
    print("Compilando la simulación y el puente para Windows...", flush=True)
    (sk.FRENTE3D / "bin").mkdir(exist_ok=True)
    anotado(sk, "puente", ["make", "-C", str(sk.FRENTE3D / "puente"), "-f", "windows.mk", hilos, f"GODOT_CPP={sk.GODOT_CPP}"])
    rust = sk.FRENTE3D / "rust"
    if (rust / "Cargo.toml").exists():
        casa = sk.MOTOR.parent.parent / "rust"
        env = dict(os.environ, RUSTFLAGS=sk.sin_rutas(), CARGO_HOME=str(casa / "cargo"), RUSTUP_HOME=str(casa / "rustup"), CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=f"{TIPO}-gcc-posix")
        anotado(sk, "rust", [str(casa / "cargo/bin/cargo"), "build", "--release", "--locked", "--target", DESTINO_RUST, "--target-dir", str(sk.SALIDA / "rust3d")], cwd=rust, env=env)
        rapido = sk.FRENTE3D / "bin/rapido"         # va entera al lado del programa: linux.poner_rapido()
        rapido.mkdir(exist_ok=True)
        (rapido / ".gdignore").touch()
        for f in (sk.SALIDA / "rust3d" / DESTINO_RUST / "release/rapido.dll", rust / "rapido.gdextension"):
            shutil.copy2(f, rapido / f.name)
        sin_reubicar_hilos(sk, rapido / "rapido.dll")


def sin_reubicar_hilos(sk, dll):
    """El ld de mingw de Ubuntu 24.04 (2.41) anota como dirección para corregir cada desplazamiento adentro de .tls, lo propio de cada hilo, que Rust usa y el C++ de acá no.
    Al cargarla en otro lugar, que es siempre, Windows les suma la diferencia, y la biblioteca no abre: error 998. Se borran esas anotaciones, y sólo ésas: en 64 bits
    no hay otras de 32 (HIGHLOW), y se comprueba que cada una caiga adentro de .tls."""
    b = bytearray(dll.read_bytes())
    pe = struct.unpack_from("<I", b, 60)[0]
    cuantas, opcional = struct.unpack_from("<H", b, pe + 6)[0], struct.unpack_from("<H", b, pe + 20)[0]
    partes = [struct.unpack_from("<8sIIII", b, pe + 24 + opcional + 40 * i) for i in range(cuantas)]       # nombre, tamaño, dirección, tamaño en el archivo, lugar en el archivo
    hilos = next((p[1] for p in partes if p[0].startswith(b".tls")), 0)
    lugar = lambda d: next(en + d - v for _, mide, v, guarda, en in partes if v <= d < v + max(mide, guarda))
    direccion, largo = struct.unpack_from("<II", b, pe + 24 + 112 + 5 * 8)       # la tabla de reubicaciones
    o = lugar(direccion)
    fin = o + largo
    while o < fin:
        pagina, mide = struct.unpack_from("<II", b, o)
        if not mide:
            break
        for k in range(o + 8, o + mide, 2):
            anotada = struct.unpack_from("<H", b, k)[0]
            if anotada >> 12 == 3:
                if struct.unpack_from("<I", b, lugar(pagina + (anotada & 4095)))[0] >= hilos:
                    sk.morir(f"{dll.name}: una reubicación de 32 bits que no es de .tls")
                b[k:k + 2] = b"\0\0"
        o += mide
    dll.write_bytes(b)


def probar(sk, base):
    """Las nueve partidas de referencia, con la simulación de Windows. Hace falta un wine de 64 bits; si no hay, queda dicho y sin probar."""
    proton = sorted(pathlib.Path.home().glob(".steam/steam/steamapps/common/Proton */files/bin/wine64"))      # el de Steam sirve, con su propia carpeta aparte
    wine = next((str(w) for w in ("/usr/lib/wine/wine64", shutil.which("wine64"), *reversed(proton)) if w and os.path.exists(w)), None)
    if not wine:
        print("SIN PROBAR: no hay un wine de 64 bits. Falta ver en un Windows de verdad que las partidas de referencia den lo mismo.", flush=True)
        return
    env = dict(os.environ, WINEPREFIX=str(sk.SALIDA / "wine"), WINEDEBUG="-all", WINEDLLOVERRIDES="mscoree,mshtml=", DISPLAY="")
    malas = comparar_partidas(sk, base / "partidas", [wine, str(sk.FRENTE3D / "puente/obj-windows/probar_sim.exe"), en_wine(sk.FRENTE3D / "bin/7ksim.dll")], en_wine, env)
    if malas:
        sk.morir("la simulación de Windows no juega la misma partida:\n" + "\n".join(malas))
    print("OK: con la simulación de Windows, las partidas de referencia dan lo mismo", flush=True)


def en_wine(ruta):
    return "Z:" + str(ruta)


def comparar_partidas(sk, base, programa, ruta=str, env=None):
    """Corre cada partida de pruebas/referencia-ampliada con ese probar_sim y devuelve qué cambió."""
    malas = []
    for nombre, (args, cuadros) in sk.PARTIDAS_DE_REFERENCIA.items():
        d = base / nombre
        d.mkdir(parents=True)
        pide = dict(zip(args, args[1:]))
        opciones = [f"modo={int('-newgame' in args)}", f"semilla={pide['-rnd']}", f"cuadros={cuadros}"]
        if "-testgame" in pide:
            dificultad, reinos = pide["-testgame"].split(":")
            opciones += [f"dificultad={int(dificultad) + 1}", f"reinos={reinos}"]
        r = subprocess.run([*programa, f"datos={ruta(sk.DATOS)}", f"config={ruta(d)}", f"partes={ruta(d / 'partes.tsv')}", *opciones], env=env, text=True,
                           errors="replace", capture_output=True)
        cambio = sk.explicar_cambio(sk.referencia_ampliada(nombre), sk.renglones(d / "partes.tsv"), {"noticias"} if nombre.startswith("persona-") else ())
        if r.returncode or cambio:
            malas.append(f"{nombre}: {cambio or 'salió'} ({r.returncode}) {r.stderr[-300:]}")
    return malas


def clasica(sk, base, juego):
    """El 2D, con el configure de siempre, en una copia: la carpeta del repositorio ya está configurada para Linux. Sin partidas en red, así no hacen falta enet ni curl."""
    print("Compilando la vista clásica para Windows...", flush=True)
    libs = base / "bibliotecas"
    for nombre, _, mide, _, suma in BAJAR.values():
        paquete = bajado(sk) / nombre
        with open(paquete, "rb") as f:
            if paquete.stat().st_size != mide or hashlib.file_digest(f, "sha256").hexdigest() != suma:
                sk.morir(f"{paquete} no es el archivo oficial: no se usa")
        shutil.unpack_archive(paquete, libs, **({"filter": "data"} if ".tar" in nombre else {}))
    sdl, openal = libs / "SDL2-2.32.10" / TIPO, libs / "openal-soft-1.25.2-bin"
    compat, puesta = sk.FRENTE3D / "puente/windows/compat", base / "compat"
    puesta.mkdir()
    subprocess.run([f"{TIPO}-g++-posix", "-O1", "-c", str(compat / "iconv.cpp"), "-o", str(puesta / "iconv.o")], check=True)
    subprocess.run([f"{TIPO}-ar", "rcs", str(puesta / "libskcompat.a"), str(puesta / "iconv.o")], check=True)

    copia = base / "juego"
    limpios = sk.correr(["git", "-C", str(sk.RAIZ), "ls-files", "-co", "--exclude-standard", "juego"]).stdout.splitlines()
    for f in limpios:
        if not f.startswith("juego/data/") or f.rsplit("/", 1)[1].startswith("Makefile"):
            (base / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sk.RAIZ / f, base / f)
    # lo que configure probaría enlazando contra gettext e iconv: están en compat/
    ya = dict(ac_cv_func_gettext="yes", ac_cv_func_iconv="yes", gt_cv_func_gnugettext1_libc="yes", am_cv_func_iconv="yes", am_cv_lib_iconv="no", am_cv_func_iconv_works="yes",
              am_cv_proto_iconv_arg1="", CC=f"{TIPO}-gcc-posix", CXX=f"{TIPO}-g++-posix", SDL2_CONFIG=str(sdl / "bin/sdl2-config"),
              OPENAL_CFLAGS=f"-I{openal / 'include'}", OPENAL_LIBS=f"-L{openal / 'libs/Win64'} -lOpenAL32")
    env = dict(os.environ, **ya)
    anotado(sk, "autogen", ["./autogen.sh"], cwd=copia, env=env)
    anotado(sk, "configure", ["./configure", f"--host={TIPO}", "--disable-multiplayer", "--disable-fhs", f"--with-sdl-prefix={sdl}",
                              "CXXFLAGS=-g -O1 -fwrapv -mno-ms-bitfields -D__USE_MINGW_ANSI_STDIO=1", f"CPPFLAGS=-I{compat}", f"LIBS=-L{puesta} -lskcompat"], cwd=copia, env=env)
    anotado(sk, "clasica", ["make", "-C", "src", f"-j{os.cpu_count() or 4}"], cwd=copia, env=env)
    shutil.copy2(copia / "src/7kaa.exe", juego / "7kaa.exe")
    subprocess.run([f"{TIPO}-strip", "--strip-unneeded", str(juego / "7kaa.exe")], check=True)
    shutil.copy2(sdl / "bin/SDL2.dll", juego / "SDL2.dll")
    shutil.copy2(openal / "bin/Win64/soft_oal.dll", juego / "OpenAL32.dll")


# ---------------------------------------------------------------- exportar

def bibliotecas_de_windows(sk):
    """Las que nombran para Windows los .gdextension: la extensión y de qué depende. Una extensión sin su renglón de Windows no cargaría, y eso se dice acá."""
    rutas = []
    for lista in sorted(sk.FRENTE3D.glob("*.gdextension")):
        suyas = [n for l in lista.read_text(encoding="utf-8").splitlines() if l.startswith("windows") for n in re.findall(r'"res://([^"]+\.(?:dll|exe))"', l)]
        if not suyas:
            sk.morir(f"{sk.relativo(lista)} no dice cuál es su biblioteca para Windows")
        rutas += [sk.FRENTE3D / n for n in suyas]
    return list(dict.fromkeys(rutas))


def exportar(sk, base, arbol, rellenar):
    """La exportación de Godot: el programa, su .pck y las .dll."""
    if not sk.importado():
        print("Importando los recursos del 3D...", flush=True)
        sk.importar_recursos()
    print("Exportando el 3D para Windows...", flush=True)
    dlls = bibliotecas_de_windows(sk)
    puestas = [d for d in dlls if rellenar and not d.exists()]
    for d in puestas:
        d.write_bytes(RELLENO)
    try:
        rc, texto = sk.godot_sin_ventana("--export-debug", "Windows", str(arbol / "7k-moderno.exe"), limite=3000)
    finally:
        for d in puestas:
            d.unlink()
    (base / "exportar.log").write_text(str(texto), encoding="utf-8")
    for d in dlls:                      # si Godot ya las puso, son las mismas
        if d.exists():
            shutil.copy2(d, arbol / d.name)
    faltan = [n for n in ("7k-moderno.exe", "7k-moderno.pck", *(d.name for d in dlls)) if not (arbol / n).exists()]
    malos = [l for l in str(texto).splitlines() if re.search(r"SCRIPT ERROR|SHADER ERROR|Failed to export|Cannot export", l)]
    if rc or faltan or malos:
        sk.morir(f"no se pudo exportar ({rc}; falta {faltan}). {sk.relativo(base / 'exportar.log')}:\n" + "\n".join(malos[:10] or str(texto).splitlines()[-15:]))
    if not rellenar:
        for d in dlls:
            subprocess.run([f"{TIPO}-strip", "--strip-unneeded", str(arbol / d.name)], check=True)
            ajenas_a_windows(sk, arbol / d.name, {x.name.lower() for x in dlls})
        if dll := linux.poner_rapido(sk, arbol, "rapido.dll"):
            subprocess.run([f"{TIPO}-strip", "--strip-unneeded", str(dll)], check=True)
            ajenas_a_windows(sk, dll, set())


DE_WINDOWS = re.compile(r"(kernel32|user32|gdi32|advapi32|shell32|ole32|oleaut32|msvcrt|ucrtbase|ws2_32|winmm|bcrypt|bcryptprimitives|ntdll|userenv|synchronization|api-ms-win-.*)\.dll")


def ajenas_a_windows(sk, dll, nuestras):
    """Que no dependa de una .dll que en la PC de otro no está, como libstdc++-6.dll."""
    pide = re.findall(r"DLL Name: (\S+)", sk.correr([f"{TIPO}-objdump", "-p", str(dll)]).stdout)
    sobran = [p for p in pide if not DE_WINDOWS.fullmatch(p.lower()) and p.lower() not in nuestras]
    if sobran:
        sk.morir(f"{dll.name} necesita {', '.join(sobran)}, que en otra PC no va a estar")


def icono(sk, a):
    from PIL import Image
    Image.open(sk.FRENTE3D / "arte/interfaz/icono.png").convert("RGBA").save(a, sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])


def licencias_de_windows(sk, a, con_clasica):
    lista = ["Lo que va adentro de las bibliotecas del juego, sin cambios:", ""]
    for paquete, que in (("gcc-mingw-w64-x86-64-posix-runtime", "libstdc++ y libgcc (GPL-3 con la excepción de la biblioteca de GCC)"), ("mingw-w64-common", "mingw-w64 y winpthreads")):
        de = pathlib.Path(f"/usr/share/doc/{paquete}/copyright")
        if de.exists():
            shutil.copyfile(de, a / f"{paquete}.txt")
        lista.append(f"{que}: {paquete}.txt")
    shutil.copyfile(sk.FRENTE3D / "puente/windows/enet/LICENSE", a / "enet.txt")
    lista.append("ENet 1.3.17, para jugar en red (MIT): enet.txt")
    if con_clasica:
        libs = a.parents[2] / "bibliotecas"
        shutil.copy2(next(libs.glob("SDL2-*/LICENSE.txt")), a / "SDL2.txt")
        shutil.copy2(next(libs.glob("openal-soft-*/COPYING*")), a / "OpenAL-Soft.txt")
        lista += ["", "Aparte, en juego/, para la vista clásica:", f"SDL2.dll (zlib): {BAJAR['SDL2'][1]}", f"OpenAL32.dll, OpenAL Soft (LGPL): {BAJAR['OpenAL'][1]}, con su código fuente"]
    (a / "LISTA.txt").write_text("\n".join(lista) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- el .exe

def cerrar(sk, base, arbol, version, sin_terminar):
    archivos = sorted(f.relative_to(arbol) for f in arbol.rglob("*") if f.is_file())
    mide = sum((arbol / f).stat().st_size for f in archivos)
    if max((arbol / f).stat().st_size for f in archivos) >= 2 << 30:
        sk.morir("hay un archivo de 2 GB o más, y NSIS no puede: hay que partir el .pck")
    # la lista va también con el juego: una actualización bajada desde el menú puede traer archivos nuevos, y al desinstalar se borran por ella
    archivos.append(pathlib.Path("archivos.txt"))
    (arbol / "archivos.txt").write_text("".join(str(f).replace("/", "\\") + "\n" for f in archivos), encoding="ascii", newline="\r\n")
    # al desinstalar se borra sólo lo que se puso, archivo por archivo: si alguien agregó algo, queda
    def en_nsis(f):
        return str(f).replace("/", "\\").replace("$", "$$")
    carpetas = sorted({p for f in archivos for p in f.parents if p != pathlib.Path(".")}, key=lambda p: -len(p.parts))
    (base / "borrar.nsh").write_text("".join([f'Delete "$INSTDIR\\{en_nsis(f)}"\n' for f in archivos] + [f'RMDir "$INSTDIR\\{en_nsis(c)}"\n' for c in carpetas]), encoding="utf-8")
    shutil.copy2(ACA / "windows.nsi", base / "windows.nsi")
    destino = pathlib.Path(os.environ.get("SK_INSTALADORES") or sk.RAIZ / "instaladores")
    final, nuevo = destino / "seven-kingdoms-ancient-adversaries-reborn-windows.exe", base / "instalar.exe"
    numeros = (re.findall(r"\d+", version.split(" ")[0]) + ["0"] * 4)[:4]
    cmd = ["makensis", "-V2", "-INPUTCHARSET", "UTF8", f"-DARBOL={arbol}", f"-DBASE={base}", f"-DSALIDA={nuevo}", f"-DVERSION={version}", f"-DNUMERO={'.'.join(numeros)}",
           f"-DOCUPA_KB={mide // 1024}", str(base / "windows.nsi")]
    if sin_terminar:
        print(f"PREPARADO, sin terminar: {sk.relativo(arbol)}, {mide / 1e6:.0f} MB en {len(archivos)} archivos. Falta lo de arriba; después, ./sk instalador windows", flush=True)
        return None
    print(f"Apretando {mide / 1e6:.0f} MB en un solo archivo (con un solo hilo: varios minutos)...", flush=True)
    anotado(sk, "nsis", cmd)
    if nuevo.stat().st_size >= 2 << 30:
        sk.morir("el instalador pasa los 2 GB que admite NSIS")
    destino.mkdir(parents=True, exist_ok=True)
    shutil.move(nuevo, final)
    (destino / f"{final.name}.sha256").write_text(f"{linux.sk_suma(final)}  {final.name}\n")
    print(f"OK: {final}, {final.stat().st_size / 1e6:.0f} MB (instalado, {mide / 1e6:.0f} MB), versión {version}")
    return final
