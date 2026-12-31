#!/usr/bin/env python3
"""Lo mismo que probar.py, para Windows: el actualizador de verdad en un juego de mentira, con el programa de Godot para Windows, corrido en Wine. Se instala con
windows.nsi en una carpeta con espacios, tildes y signos; baja la versión nueva de una página de esta PC, se cambia estando abierto y se abre de nuevo.
Lo hace con el actualizador de hoy y con el que se publicó en la 1.0 (actualizador-1.0.gd, que no se toca: es el que tiene la gente).
Después muere antes de cada cambio de archivo y de cada borrado, y al abrirlo otra vez tiene que quedar entero. Si no quedó programa o .pck, se instala encima.

    ./sk probar actualizacion-windows                         un par de minutos
    python3 pruebas/actualizador/en_windows.py --todo         también muere mientras deshace; unos ocho

Hace falta un Wine de 64 bits (sirve el del Proton de Steam, que sólo se lee: ./sk instalador windows usa el mismo), mingw y nsis. No descarga nada.
Wine se niega a lo mismo que Windows: pisar, borrar o escribir un programa o una .dll en uso, y mover un archivo que otro tiene abierto. No hay antivirus, ni
cortes de luz, ni ventanas de seguridad: eso, en un Windows de verdad. GPL-3.0-or-later. Parte de 7k-moderno."""
import concurrent.futures
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

import probar
import publicar
import linux
import windows as instalador

ACA = pathlib.Path(__file__).resolve().parent
VIEJA, NUEVA = probar.VIEJA, probar.NUEVA
EXE, PCK = "7k-moderno.exe", "7k-moderno.pck"
CARPETA = "Juegos de Ñandú & más 100%/7k-moderno"
RUIDO = re.compile(r"^wine(server)?: using .*\n", re.M)
DEL_INSTALADOR = ("desinstalar.exe", "icono.ico")      # no son de la versión: no se comparan


def buscar_wine():
    """Uno que corra programas de 64 bits. El de Ubuntu puede ser sólo de 32"""
    proton = sorted(pathlib.Path.home().glob(".steam/steam/steamapps/common/Proton */files/bin/wine64"))
    return next((pathlib.Path(w) for w in ("/usr/lib/wine/wine64", shutil.which("wine64"), *map(str, reversed(proton))) if w and os.path.exists(w)), None)


def lo_que_falta():
    falta = [] if buscar_wine() else ["un Wine de 64 bits"]
    return falta + [p for p in (f"{instalador.TIPO}-gcc", "makensis", "7z") if not shutil.which(p)]


def leer(arbol):
    return {r: publicar.suma(f) for r, f in publicar.archivos(arbol).items() if r not in DEL_INSTALADOR and not r.startswith(".actualizacion/")}


def se_corta(texto):
    """El actualizador, con cada cambio de archivo pasando por corta.gd"""
    for esto, por in (("DirAccess.rename_absolute(", "Corta.mover("), ("DirAccess.remove_absolute(", "Corta.sacar("), ("d.remove(f)", "Corta.sacar(ruta.path_join(f))")):
        assert esto in texto, f"actualizador.gd cambió, y ya no usa {esto}"
        texto = texto.replace(esto, por)
    return texto


class Windows(probar.Prueba):
    """De una versión a la otra, con el actualizador de hoy en la vieja o, con de_la_1_0, el publicado"""

    def __init__(self, sk, d, prefijo, de_la_1_0, servidor, todo):
        super().__init__(sk, d, [])
        self.prefijo, self.de_la_1_0, self.servidor, self.todo = prefijo, de_la_1_0, servidor, todo
        self.wine = buscar_wine()
        self.dest = prefijo / "drive_c" / ("de la 1.0" if de_la_1_0 else "de hoy") / CARPETA
        self.corto = d / "corto.txt"

    def entorno(self, **mas):
        libs = [str(self.wine.parents[1] / l) for l in ("lib64", "lib", "lib/x86_64-linux-gnu")]
        propio = {} if str(self.wine).startswith("/usr/") else {"LD_LIBRARY_PATH": ":".join(libs), "WINEDLLPATH": ":".join(l + "/wine" for l in libs[:2])}
        # sin winemenubuilder, que escribiría en el menú de esta PC
        return super().entorno(LANG="C.UTF-8", WINEPREFIX=str(self.prefijo), WINEDEBUG="-all", WINEDLLOVERRIDES="mscoree,mshtml,winemenubuilder.exe=", **propio, **mas)

    def correr_en_wine(self, *cmd, **kw):
        return subprocess.run([str(self.wine), *map(str, cmd)], env=self.entorno(), capture_output=True, text=True, errors="replace", timeout=120, **kw)

    def wineserver(self, que):
        subprocess.run([str(self.wine.with_name("wineserver")), que], env=self.entorno(), stderr=subprocess.DEVNULL)

    def en_windows(self, ruta):
        ruta = str(ruta)
        base = str(self.prefijo / "drive_c")
        return ("C:" + ruta[len(base):] if ruta.startswith(base + "/") else "Z:" + ruta).replace("/", "\\")

    corta = {}      # lo hace corta.gd, que también cuenta los borrados: antes del primer cambio, «listo» y «vuelve»
    primero = "3"
    ruta = en_windows

    def comando(self):
        return [str(self.wine), self.en_windows(self.dest / EXE)]

    def como_esta(self):
        return leer(self.dest)

    def ofrecer(self, sobre, paquete=None):
        (self.web / f"actualizacion-windows-{VIEJA}-a-{NUEVA}").write_bytes(paquete or self.original)

    # ---------------------------------------------------------------- armar

    def armar(self, version, extra, mas_del_pck, cola):
        base = self.d / f"armar-{version}"
        arbol = base / "7k-moderno"
        arbol.mkdir(parents=True)
        dentro = {f.name: f.read_bytes() for f in sorted((ACA / "juego").iterdir()) if f.suffix in (".gd", ".tscn", ".godot")}
        dentro["project.godot"] = dentro["project.godot"].replace(b"@NOMBRE@", self.nombre.encode()).replace(b"@VERSION@", version.encode())
        dentro["corta.gd"] = (ACA / "corta.gd").read_bytes()
        dentro |= {n: self.guion(n, version) for n in probar.GUIONES} | mas_del_pck
        texto = (ACA / "actualizador-1.0.gd").read_text(encoding="utf-8") if version == VIEJA and self.de_la_1_0 else dentro["actualizador.gd"].decode()
        dentro["actualizador.gd"] = se_corta(texto).encode()
        if version == VIEJA and self.de_la_1_0:      # lo que la 1.0 todavía no tenía, y nombra el juego de mentira
            dentro["project.godot"] = dentro["project.godot"].replace(b'Arranque="*res://arranque.gd"\n', b"")
            dentro["juego.gd"] = dentro["juego.gd"].replace(b"a.reabre", b"false").replace(b'"quieto" if a.quieto else a.error', b"a.error")
        dentro["puente.gdextension"] = b'[configuration]\nentry_symbol="puente_de_mentira"\ncompatibility_minimum="4.1"\n[libraries]\nwindows="res://puente.dll"\n'
        dentro[".godot/extension_list.cfg"] = b"res://puente.gdextension\n"
        dentro[".godot/global_script_class_cache.cfg"] = probar.clases(dentro)
        plantilla = pathlib.Path(self.sk.DATOS_DE_PRUEBA["XDG_DATA_HOME"]) / "godot/export_templates" / linux.VERSION_GODOT / instalador.PLANTILLA
        for nombre, de in ((EXE, plantilla), ("puente.dll", self.d / "puente.dll")):
            (arbol / nombre).write_bytes(de.read_bytes() + cola)
        (arbol / PCK).write_bytes(probar.pck(dentro))
        for ruta, datos in extra.items():
            (arbol / ruta).parent.mkdir(parents=True, exist_ok=True)
            (arbol / ruta).write_bytes(datos)
        instalador.icono(self.sk, base / "icono.ico")
        instalador.cerrar(self.sk, base, arbol, version, False)

    def preparar(self):
        for n in ("buena", "ajena"):
            shutil.copy(self.d.parent / n, self.d / n)
            shutil.copy(self.d.parent / f"{n}.pub", self.d / f"{n}.pub")
        subprocess.run([f"{instalador.TIPO}-gcc", "-shared", "-O1", "-Wall", "-Wl,--no-insert-timestamp", "-o", str(self.d / "puente.dll"), str(ACA / "puente.c")], check=True)
        self.web = self.d / "web"
        self.pagina = f"{self.servidor}/{self.d.name}/web"
        self.armar(VIEJA, {"juego/data/x.res": b"igual", "sobra.txt": b"se va", "LEEME.txt": b"version vieja" * 9, "juego/data/y.res": b"uno"}, {"a.gdc": b"uno" * 50}, b"")
        self.publicar(VIEJA, self.pagina, self.d / "web-vieja")
        self.dest.parent.mkdir(parents=True)
        mal = self.instalar()
        assert not mal, mal
        self.antes = leer(self.dest)
        assert self.antes == leer(self.d / "publicadas" / VIEJA / "windows"), "lo instalado no es lo que se armó"
        shutil.copytree(self.dest, self.d / "instalada")
        self.armar(NUEVA, {"juego/data/x.res": b"igual", "otra/n.txt": b"llega", "LEEME.txt": b"", "juego/data/y.res": b"dos"}, {"a.gdc": b"dos" * 5000, "z.gdc": b"nuevo"}, b"otro programa")
        self.publicar(NUEVA, self.pagina, self.web)
        self.publicada = leer(self.d / "publicadas" / NUEVA / "windows")
        self.original, self.sobre = (self.web / f"actualizacion-windows-{VIEJA}-a-{NUEVA}").read_bytes(), None

    def instalar(self):
        """Con el instalador que esté armado. /D va último y sin comillas, así lo pide NSIS: por eso en pedazos, que Wine junta con espacios"""
        r = self.correr_en_wine(self.d / "instaladores" / publicar.SISTEMAS["windows"], "/S", *("/D=" + self.en_windows(self.dest)).split(" "))
        return "" if r.returncode == 0 and (self.dest / EXE).exists() else f"no se instaló ({r.returncode}): {r.stdout}{r.stderr}"

    # ---------------------------------------------------------------- abrir

    def abiertos(self):
        """Los juegos de esta prueba que siguen corriendo"""
        quedan = []
        for p in pathlib.Path("/proc").iterdir():
            if p.name.isdigit():
                try:
                    if EXE.encode() in (p / "cmdline").read_bytes() and f"WINEPREFIX={self.prefijo}\0".encode() in (p / "environ").read_bytes():
                        quedan.append(int(p.name))
                except OSError:
                    pass
        return quedan

    def cerrar(self):
        while quedan := self.abiertos():
            for numero in quedan:
                try:
                    os.kill(numero, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            time.sleep(0.1)

    def abrir(self, busca=True, entorno=None, programa=None, dice=None):
        """Lo abre y espera a que termine el último. Con otro «dice» hay además otra copia abierta: no la espera ni la cierra"""
        dice = dice or self.dice
        dice.write_text("")
        self.corto.write_text("")
        salida = dice.with_suffix(".salida")
        with open(salida, "w") as s:
            p = subprocess.Popen([str(self.wine), self.en_windows(programa or self.dest / EXE)], cwd=self.d, stdout=s, stderr=subprocess.STDOUT, env=self.entorno(**{
                "PRUEBA_AVISO": f"{self.pagina}/actualizacion.json" if busca else "", "PRUEBA_LLAVE": self.en_windows(self.d / "buena.pub"),
                "PRUEBA_DICE": self.en_windows(dice), "PRUEBA_CORTO": self.en_windows(self.corto), **(entorno or {})}))
            limite = time.time() + 40
            while "QUEDO" not in dice.read_text() and time.time() < limite and (p.poll() is None or self.abiertos()):
                time.sleep(0.05)
            limite = time.time() + 5
            while self.abiertos() and time.time() < limite and dice == self.dice:
                time.sleep(0.05)
        if dice == self.dice:
            self.cerrar()
            p.wait()
        return [re.sub(r"^(ABRE \S+) \d+$", r"\1", l) for l in dice.read_text().splitlines()] or ["no abre"], RUIDO.sub("", salida.read_text(errors="replace"))

    def reponer(self, desde="instalada"):
        shutil.rmtree(self.dest, ignore_errors=True)
        # el programa pesa 100 MB y acá sólo cambia de nombre: alcanza con otro nombre del mismo archivo. El desinstalador no: el instalador escribe encima
        shutil.copytree(self.d / desde, self.dest, copy_function=lambda a, b: os.link(a, b) if a.endswith(EXE) else shutil.copy2(a, b))

    # ---------------------------------------------------------------- los casos

    def mirar(self, caso, dicen, terminal, debe_decir, debe_quedar):
        mal = []
        if dicen != debe_decir:
            mal.append(f"{dicen} {terminal[-300:]}")
        if "SCRIPT ERROR" in terminal:
            mal.append(terminal[terminal.index("SCRIPT ERROR"):][:300])
        quedo = leer(self.dest)
        if quedo != debe_quedar:
            mal.append(f"no quedó como tenía que quedar: {sorted(r for r in quedo.keys() | debe_quedar.keys() if quedo.get(r) != debe_quedar.get(r))[:5]}")
        # del programa que se cerró recién pueden quedar restos, que borra la vez siguiente. Pero nunca un cambio empezado
        if (self.dest / ".actualizacion/indice").exists():
            mal.append("quedó el índice")
        self.anotar(caso, "; ".join(mal))

    def version_anotada(self):
        r = self.correr_en_wine("reg", "query", "HKCU\\" + r"Software\Microsoft\Windows\CurrentVersion\Uninstall\7k-moderno", "/v", "DisplayVersion")
        return (re.findall(r"REG_SZ\s+(\S+)", r.stdout) or [None])[0]

    def anotar_version(self, cual):
        self.correr_en_wine("reg", "add", "HKCU\\" + r"Software\Microsoft\Windows\CurrentVersion\Uninstall\7k-moderno", "/v", "DisplayVersion", "/d", cual, "/f")

    def matar(self, caso, entorno):
        """Muere antes del cambio 1, del 2..., hasta que no queda ninguno. Después se abre de nuevo o, si no quedó programa o .pck, se instala encima"""
        mal, vieja, nueva, encima, sin_abrir = [], 0, 0, 0, []
        for k in range(1, 200):
            self.reponer()
            self.anotar_version(VIEJA)
            self.abrir(entorno={**entorno, "CORTA_EN": str(k)})
            corto = self.corto.read_text()
            if not corto:
                break
            falta = [n for n in (EXE, PCK) if not (self.dest / n).exists()]
            if falta:
                sin_abrir.append(f"{k} ({corto}), sin {' ni '.join(falta)}")
                if encima:      # con ver una vez que se instala encima alcanza
                    continue
                fallo = self.instalar()
                encima += 1
                dicen, terminal = self.abrir(busca=False)
            else:
                fallo, (dicen, terminal) = "", self.abrir(busca=False)
            quedo = leer(self.dest)
            if fallo or dicen[-1] != "QUEDO NADA " or "SCRIPT ERROR" in terminal or quedo not in (self.antes, self.publicada) or (self.dest / ".actualizacion/indice").exists():
                mal.append(f"{k} ({corto}): {fallo} {dicen} {terminal[-200:]}")
            elif (anotada := self.version_anotada()) != (VIEJA if quedo == self.antes else NUEVA):
                mal.append(f"{k} ({corto}): Windows cree que es la {anotada}")
            vieja, nueva = vieja + (quedo == self.antes), nueva + (quedo == self.publicada)
        if k < 8:
            mal.append(f"sólo hubo {k - 1} cambios que cortar")
        self.anotar(caso, f"{len(mal)} mal: " + "; ".join(mal[:4]) if mal else "")
        print(f"      {k - 1} cortes: quedó {vieja} veces la de antes y {nueva} la nueva; {len(sin_abrir)} sin qué abrir" + "".join(f"\n        {s}" for s in sin_abrir), flush=True)

    def dos_copias(self):
        """Una baja la actualización y espera; se abre otra, que no le borra nada, y la primera termina con la otra ya cerrada"""
        self.reponer()
        espera, dicen = self.d / "espera", []
        espera.write_text("")
        hilo = threading.Thread(target=lambda: dicen.append(self.abrir(entorno={"PRUEBA_ESPERA": self.en_windows(espera)})[0]))
        hilo.start()
        limite = time.time() + 20
        while not (self.dest / ".actualizacion/indice").exists() and time.time() < limite:
            time.sleep(0.05)
        time.sleep(0.5)
        otra = self.abrir(dice=self.d / "otra.txt")[0]
        sigue = (self.dest / ".actualizacion/indice").exists()
        espera.unlink()
        hilo.join()
        self.anotar("otra copia abierta no toca nada", "" if sigue and otra == [f"ABRE {VIEJA}", "QUEDO NADA quieto"] and dicen[0][-1] == "QUEDO NADA " and leer(self.dest) == self.publicada else f"{sigue} {otra} {dicen}")

    def correr(self):
        vino = "de la 1.0 a la nueva" if self.de_la_1_0 else "de la nueva a la siguiente"
        todo_bien = [f"ABRE {VIEJA}", f"ABRE {NUEVA}", "QUEDO NADA "]
        self.reponer()
        self.anotar_version(VIEJA)
        self.mirar(vino, *self.abrir(), todo_bien, self.publicada)
        self.anotar(f"{vino}: Windows anota la versión nueva", "" if self.version_anotada() == NUEVA else f"dice {self.version_anotada()}")
        self.mirar(f"{vino}: la segunda vez también abre", *self.abrir(busca=False), todo_bien[1:], self.publicada)
        self.anotar(f"{vino}: no deja la carpeta aparte", "" if not (self.dest / ".actualizacion").exists() else f"{[str(f) for f in (self.dest / '.actualizacion').rglob('*')]}")
        self.reponer()
        dicen, terminal = self.abrir(entorno={"PRUEBA_AGARRA": PCK})
        self.mirar(f"{vino}, y alguien tiene abierto el .pck: queda la de antes", [dicen[0], dicen[-1][:11]], terminal, [f"ABRE {VIEJA}", "QUEDO FALLO"], self.antes)
        if not self.de_la_1_0:      # la 1.0 no mira si hay otra
            self.dos_copias()
            self.varias_copias()
        self.matar(f"muere antes de cada cambio, {vino}", {})
        if self.todo:
            self.matar(f"muere mientras deshace, {vino}", {"FALLA": PCK})
        return all(bien for _, bien in self.casos)


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    if falta := lo_que_falta():
        print(f"NO SE PROBÓ: falta {', '.join(falta)}")
        return 0
    sk = probar.cargar_sk()
    linux.poner_plantilla(sk, instalador.PLANTILLA)
    # apretar no es lo que se prueba, y son 100 MB
    anotado = instalador.anotado
    def rapido(sk, nombre, cmd, **kw):
        nsi = pathlib.Path(cmd[-1])
        nsi.write_text(nsi.read_text(encoding="utf-8").replace("SetCompressor lzma\nSetCompressorDictSize 32\n", "SetCompress off\n"), encoding="utf-8")
        anotado(sk, nombre, cmd, **kw)
    instalador.anotado = rapido
    sk.SALIDA.mkdir(exist_ok=True)
    t0, todo = time.time(), "--todo" in sys.argv
    with tempfile.TemporaryDirectory(dir=sk.SALIDA, prefix="actualizacion-win-") as d:
        d = pathlib.Path(d)
        for n in ("buena", "ajena"):
            probar.hacer_llave(d / n)
        servidor = probar.servir(d)
        pruebas = [Windows(sk, d / n, d / f"prefijo-{n}", n == "publicada", servidor, todo) for n in ("publicada", "hoy")]
        try:
            for p in pruebas:
                p.d.mkdir()
                p.casa.mkdir()
                p.wineserver("-p")      # que siga siempre el mismo: si se va cuando no queda nada abierto, a veces el que sigue lee el registro antes de que esté
                p.correr_en_wine("wineboot", "-i")
                completar(p.prefijo)
                os.environ["SK_INSTALADORES"] = str(p.d / "instaladores")
                p.preparar()
            with concurrent.futures.ThreadPoolExecutor() as manos:
                bien = all(list(manos.map(Windows.correr, pruebas)))
        finally:
            for p in pruebas:
                p.cerrar()
                p.wineserver("-k")
                p.wineserver("-w")
    print(f"{time.time() - t0:.0f} s")
    print("ACTUALIZADOR EN WINDOWS", "OK" if bien else "MAL")
    return not bien


def completar(prefijo):
    """Al wine del Proton, sin el Proton alrededor, le faltan dos bibliotecas que el programa de Godot pide para abrir"""
    raiz = buscar_wine().parents[1]      # cada Proton las tiene en otro lado
    for dll in (*raiz.glob("lib64/vkd3d/*.dll"), *raiz.glob("lib/vkd3d/x86_64-windows/*.dll")):
        shutil.copy(dll, prefijo / "drive_c/windows/system32")


if __name__ == "__main__":
    sys.exit(main())
