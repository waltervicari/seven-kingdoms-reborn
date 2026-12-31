#!/usr/bin/env python3
"""Las actualizaciones, de punta a punta y en chico, en Linux: un juego de mentira (carpeta juego/) con el actualizador de verdad, instalado con el instalador de
verdad en una casa inventada. publicar.py arma y firma la versión nueva, una página en esta PC la ofrece, y el juego la baja, se cambia y se abre de nuevo.
Tiene que quedar igual, byte por byte, a la publicada; y con una descarga cortada o dañada, o una firma ajena, el de antes, entero. Si el juego muere antes de
cualquiera de los cambios de archivo, al abrirlo otra vez tiene que quedar entero, el de antes o el nuevo.
También el acceso del menú que dejó la 1.0, con el nombre de antes de la ventana: el juego nuevo corrige ese renglón y nada más.

    ./sk probar actualizacion                              alrededor de un minuto
    python3 pruebas/actualizador/probar.py --romper        rompe de a una las cosas que esto vigila, y mira que lo note

Necesita gcc, como ./sk instalador. No usa nada de afuera ni toca la casa de quien la corre. GPL-3.0-or-later. Parte de 7k-moderno."""
import argparse
import contextlib
import functools
import http.server
import importlib.machinery
import importlib.util
import io
import json
import os
import pathlib
import random
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ACA = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(RAIZ / "herramientas/instalador")]
import linux  # noqa: E402
import publicar  # noqa: E402

VIEJA, NUEVA = "0.9", "0.10"      # nunca se publicaron: no hay etiqueta con ese número
DE_ANTES = "StartupWMClass=7k-moderno"      # lo que escribió el instalador de la 1.0
ARREGLA = "\t\tInstalado.acomodar_acceso()\n"
GUIONES = ("actualizador.gd", "instalado.gd", "arranque.gd")      # no pueden nombrar otra clase del juego: acá no hay ninguna

# qué se rompe, en qué guion, y qué caso lo tiene que notar
ROTURAS = [
    ("no mira si lo bajado llegó bien", "una descarga dañada", [
        ("actualizador.gd", "if FileAccess.get_sha256(de) != s.sha256:", "if false:"),
        ("actualizador.gd", " or FileAccess.get_sha256(queda) != a.sha256", "")]),
    ("no mira la firma", "con una firma ajena", [("actualizador.gd", "if not Crypto.new().verify(", "if false and not Crypto.new().verify(")]),
    ("no deshace un cambio que falló", "un archivo que no se deja cambiar", [("actualizador.gd", 'if _volver() else', 'if true else')]),
    ("borra lo que quedó sin terminar", "el juego muere antes de cada cambio", [("actualizador.gd", 'return DirAccess.dir_exists_absolute(_en("viejo")) and', 'return false and')]),
    ("al seguir, no mira si lo nuevo está bien", "al seguir, uno de los nuevos está dañado: vuelve la de antes", [("actualizador.gd", "or not _entero(indice)", "")]),
    ("no borra un «listo» de otra vez", "al seguir, había un «listo» de otra vez: igual termina", [("actualizador.gd", 'in ["listo", "vuelve"]:', 'in ["vuelve"]:')]),
    ("da por bueno el .pck puesto sin medirlo", "la 1.0 murió a medias, y el .pck puesto no mide lo justo: vuelve la de antes", [("actualizador.gd", " and FileAccess.get_size(esta) == mide", "")]),
    ("abre de nuevo aunque el índice siga ahí", "no se puede borrar el índice: no se abre una y otra vez", [("actualizador.gd", '_limpiar()\n\tif FileAccess.file_exists(_en("indice")):', '_limpiar()\n\tif false:'),
        ("actualizador.gd", "reabre = _hechos > 0", "reabre = _hechos > 0 or _empezado()")]),
    ("deshace aunque no pueda anotarlo", "no se puede anotar que hay que deshacer: no se toca nada", [("actualizador.gd", 'FileAccess.open(_en("vuelve"), FileAccess.WRITE):\n\t\treturn false', 'FileAccess.open(_en("vuelve"), FileAccess.WRITE):\n\t\tpass')]),
    ("saca el de antes y después pone el nuevo", "el juego muere antes de cada cambio", [("actualizador.gd", 'if sistema == "linux":      # el mismo', 'if false:      # el mismo')]),
    ("borra lo de otra copia abierta", "otra copia abierta no toca nada", [("actualizador.gd", 'trabado = _tomar_turno() and _terminar()', "trabado = _terminar()")]),
    ("no saca lo que ya no va", "de una versión a la otra", [("actualizador.gd", "for ruta: String in indice.borrar:", "for ruta: String in []:")]),
    ("al reiniciar abre el programa de antes", "de una versión a la otra", [("actualizador.gd", "OS.create_process(programa, ", "OS.create_process(OS.get_executable_path(), ")]),
    ("no termina el cambio antes de cargar el juego", "la 1.0 murió a medias, y la nueva alcanza a abrir: termina ella", [("arranque.gd", "_a.retomar()", "pass")]),
    ("no espera a la copia que está terminando", "una copia termina un cambio y se abre otra: espera", [("actualizador.gd", "while _empezado() and not _tomar_turno()", "while false and not _tomar_turno()")]),
    ("sigue con lo que leyó antes del cambio", "otra lo cambió todo mientras ésta abría: se abre de nuevo", [("actualizador.gd", "reabre = reabre or de == version and not _empezado()", "pass")]),
    ("no sigue si muere la que esperaba", "una copia muere mientras otra la espera: termina la otra", [("actualizador.gd", "while _empezado() and not _tomar_turno()", "while _empezado()")]),
    ("cambia aunque haya otra jugando", "hay otra copia jugando: se deja para después", [("actualizador.gd", "	if _hay_otras():      # recién", "	if false:      # recién")]),
    ("borra lo que quedó para después", "hay otra copia jugando: se deja para después", [("actualizador.gd", "	if _preparada():\n		return false", "	if false:\n		return false")]),
    ("cuenta a la que ya murió", "la otra copia muere de golpe: se cambia enseguida", [("actualizador.gd", "return o.get_status() == StreamPeerTCP.STATUS_CONNECTED", "return true")]),
    ("baja de nuevo lo que ya estaba", "la que queda abierta pone lo que bajó la otra", [("actualizador.gd", "if _preparada() and _indice().a == nueva.version:", "if false:")]),
    ("baja encima de un cambio a medias", "un cambio a medias mientras se juega: no se busca ni se borra", [("actualizador.gd", "(not _turno.is_listening() or _empezado())", "not _turno.is_listening()")]),
    ("pierde lo que va después de «--»", "al abrir de nuevo, lo que se le dijo al abrirlo", [("actualizador.gd", "if OS.get_cmdline_user_args():", "if false:")]),
    ("no corrige el acceso del menú", "el acceso de la 1.0, al actualizar", [("actualizador.gd", ARREGLA, "")]),
    ("corrige accesos que no son del juego", "un acceso que abre otra cosa", [("instalado.gd", "if donde < 0 or not _abre_este(abre, casa):", "if donde < 0:")]),
]


def cargar_sk():
    cargador = importlib.machinery.SourceFileLoader("sk", str(RAIZ / "sk"))
    sk = importlib.util.module_from_spec(importlib.util.spec_from_loader("sk", cargador))
    cargador.exec_module(sk)
    return sk


def pck(archivos):
    """Un .pck como los de Godot 4.8, con el índice al final"""
    cuerpo, indice, base = b"", struct.pack("<I", len(archivos)), 112
    for nombre, datos in archivos.items():
        ruta = nombre.encode()
        ruta += bytes(-len(ruta) % 4)
        indice += struct.pack("<I", len(ruta)) + ruta + struct.pack("<QQ", len(cuerpo), len(datos)) + bytes(20)
        cuerpo += datos + bytes(-len(datos) % 16)
    return struct.pack("<4s5I", b"GDPC", 4, 4, 8, 0, 2) + struct.pack("<QQ", base, base + len(cuerpo)) + bytes(72) + cuerpo + indice


def clases(dentro):
    """La lista de clases con nombre que Godot busca en un .pck"""
    todas = [f'{{"base": &"{re.search(rb"^extends (.*)$", t, re.M)[1].decode()}", "class": &"{re.search(rb"^class_name (.*)$", t, re.M)[1].decode()}", "icon": "", '
             f'"is_abstract": false, "is_tool": false, "language": &"GDScript", "path": "res://{n}"}}' for n, t in dentro.items() if n.endswith(".gd") and b"\nclass_name " in t]
    return f"list=[{', '.join(todas)}]\n".encode()


def hacer_llave(donde):
    subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(donde)], check=True, capture_output=True)
    subprocess.run(["openssl", "pkey", "-in", str(donde), "-pubout", "-out", f"{donde}.pub"], check=True)


def servir(carpeta):
    """Una página en esta PC con los archivos de esa carpeta"""
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Pagina, directory=str(carpeta)))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{servidor.server_port}"


RUIDO = re.compile(r'ERROR: Parameter "wd" is null\.\n +at: set_window_callbacks .*\n')      # de Godot sin pantalla: no es del juego


def leer(arbol):
    return {r: (publicar.suma(f), bool(f.stat().st_mode & 0o100)) for r, f in publicar.archivos(arbol).items()}


class Pagina(http.server.SimpleHTTPRequestHandler):
    """Los archivos de una carpeta. Con cortar, del paquete llega la mitad y se corta la conexión."""
    cortar = False

    def log_message(self, *_):
        pass

    def do_GET(self):
        if not (self.cortar and "actualizacion-linux" in self.path):
            return super().do_GET()
        datos = pathlib.Path(self.translate_path(self.path)).read_bytes()
        self.send_response(200)
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos[:len(datos) // 2])
        self.close_connection = True


class Prueba:
    def __init__(self, sk, d, roturas, solo=None):
        self.sk, self.d, self.roturas, self.solo, self.casos = sk, d, roturas, solo, []
        self.casa = d / "casa de $otro al 100%"      # el instalador tiene que escapar todo eso
        self.dest = self.casa / ".local/opt/7k-moderno"
        self.menu = self.casa / ".local/share/applications/7k-moderno.desktop"
        self.partida = self.casa / ".local/share/7kfans.com/7kaa/JUGA_001.SAV"
        self.dice = d / "dice.txt"
        self.nombre = re.search(r'^config/name="(.*)"', (RAIZ / "frente3d/project.godot").read_text(encoding="utf-8"), re.M)[1]

    def entorno(self, **mas):
        """Todo lo de una casa, adentro de la inventada, y sin pantalla"""
        yo = {k: v for k, v in os.environ.items() if not k.startswith("XDG_") and k not in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS")}
        aparte = self.d / "ejecucion"
        aparte.mkdir(mode=0o700, exist_ok=True)
        todo = {**yo, "HOME": str(self.casa), "XDG_DATA_HOME": str(self.casa / ".local/share"), "XDG_CONFIG_HOME": str(self.casa / ".config"),
                "XDG_CACHE_HOME": str(self.casa / ".cache"), "XDG_RUNTIME_DIR": str(aparte), "LANG": "C.UTF-8", **mas}
        return {k: v for k, v in todo.items() if v is not None}

    # ---------------------------------------------------------------- armar y publicar las dos versiones

    def guion(self, nombre, version):
        texto = (RAIZ / "frente3d/guiones" / nombre).read_text(encoding="utf-8")
        for cual, esto, por in self.roturas:
            if cual == nombre:
                assert texto.count(esto) == 1, f"{nombre} cambió, y ya no está lo que rompe esta prueba: {esto}"
                texto = texto.replace(esto, por)
        if version == VIEJA:      # como la 1.0, que no corrige el acceso: tiene que hacerlo la nueva
            texto = texto.replace(ARREGLA, "")
        return texto.encode()

    def armar(self, version, extra, mas_del_pck, cola):
        """El instalador de esa versión, como ./sk instalador linux, con el juego de mentira adentro"""
        arbol = self.d / "armar/7k-moderno"
        arbol.mkdir(parents=True)
        dentro = {f.name: f.read_bytes() for f in sorted((ACA / "juego").iterdir()) if f.suffix in (".gd", ".tscn", ".godot")}
        dentro["project.godot"] = dentro["project.godot"].replace(b"@NOMBRE@", self.nombre.encode()).replace(b"@VERSION@", version.encode())
        dentro |= {n: self.guion(n, version) for n in GUIONES} | mas_del_pck
        dentro[".godot/global_script_class_cache.cfg"] = clases(dentro)
        with open(self.sk.MOTOR, "rb") as de, open(arbol / "7k-moderno", "wb") as a:
            shutil.copyfileobj(de, a, 1 << 22)
            a.write(cola)
        (arbol / "7k-moderno.pck").write_bytes(pck(dentro))
        shutil.copy2(RAIZ / "herramientas/instalador/desinstalar.sh", arbol)
        for ruta, datos in extra.items():
            (arbol / ruta).parent.mkdir(parents=True, exist_ok=True)
            (arbol / ruta).write_bytes(datos)
        for f in arbol.rglob("*"):
            f.chmod(0o755 if f.is_dir() or f.name == "7k-moderno" else 0o644)
        linux.cerrar(self.sk, self.d / "armar", arbol, self.d / "instaladores", version, "2.17")

    def publicar(self, version, pagina, salida):
        proyecto = self.d / "proyecto"
        for ruta, texto in {"frente3d/project.godot": f'config/version="{version}"\n', f"docs/novedades/{version}.json": '{"en": "ñandú"}'}.items():
            (proyecto / ruta).parent.mkdir(parents=True, exist_ok=True)
            (proyecto / ruta).write_text(texto, encoding="utf-8")
        # todo aparte de lo que se publicó de verdad
        publicar.RAIZ, publicar.CASA, publicar.INSTALADORES, publicar.FIRMA = proyecto, self.d / "publicadas", self.d / "instaladores", self.d / "buena"
        publicar.preparar(argparse.Namespace(pagina=pagina, salida=str(salida)))

    def preparar(self):
        for n in ("buena", "ajena"):
            hacer_llave(self.d / n)
        r = subprocess.run(["gcc", "-shared", "-fPIC", "-O1", "-Wall", "-o", str(self.d / "corta.so"), str(ACA / "corta.c"), "-ldl"], capture_output=True, text=True)
        assert r.returncode == 0, f"no compila corta.c: {r.stderr}"
        self.web = self.d / "web"
        self.pagina = servir(self.web)
        linux.empacar = functools.partial(linux.empacar, cuanto="-0")      # apretado al máximo tarda medio minuto más, y acá no importa
        azar = random.Random(7)
        grandes = {f"m{k}.ctex": azar.randbytes(400_000) for k in range(20)}

        self.armar(VIEJA, {"juego/data/x.res": b"igual", "sobra.txt": b"se va", "LEEME.txt": b"version vieja" * 9, "juego/data/y.res": b"uno", "puente.so": b"uno"}, {"a.gdc": b"uno" * 50, **grandes}, b"")
        try:
            self.publicar(NUEVA, self.pagina, self.web)
            raise AssertionError("publica un instalador de otra versión")
        except SystemExit as e:
            assert f"de la versión {VIEJA}" in str(e), e
        self.publicar(VIEJA, self.pagina, self.d / "web-vieja")
        self.casa.mkdir()
        self.partida.parent.mkdir(parents=True)
        self.partida.write_bytes(b"una partida guardada")
        r = subprocess.run([str(self.d / "instaladores" / publicar.SISTEMAS["linux"]), "--sin-abrir"], env=self.entorno(), text=True, capture_output=True, cwd=self.d)
        assert r.returncode == 0 and self.menu.exists(), f"no se instaló: {r.stdout}{r.stderr}"
        self.acceso = self.menu.read_text(encoding="utf-8")

        self.armar(NUEVA, {"juego/data/x.res": b"igual", "otra/n.txt": b"llega", "LEEME.txt": b"", "juego/data/y.res": b"dos", "puente.so": b"dos"}, {"a.gdc": b"dos" * 5000, **grandes, "z.gdc": b"nuevo"}, b"otro programa")
        self.publicar(NUEVA, self.pagina, self.web)
        self.publicada = leer(self.d / "publicadas" / NUEVA / "linux")
        shutil.copytree(self.dest, self.d / "instalada")
        self.antes = leer(self.dest)
        self.paquete = self.web / f"actualizacion-linux-{VIEJA}-a-{NUEVA}"
        self.original, self.aviso = self.paquete.read_bytes(), json.loads(json.loads((self.web / "actualizacion.json").read_text(encoding="utf-8"))["datos"])
        self.sobre = (self.web / "actualizacion.json").read_bytes()

    # ---------------------------------------------------------------- abrir el juego

    def abrir(self, busca=True, entorno=None, programa=None):
        """Lo abre como desde el menú y espera a que termine el último: al actualizarse, el juego abre otro. Devuelve lo que fueron anotando y lo que salió por la terminal."""
        self.dice.write_text("")
        salida = self.d / "terminal.txt"
        with open(salida, "w") as s:
            p = subprocess.Popen([str(programa or self.dest / "7k-moderno")], cwd=self.d, stdout=s, stderr=subprocess.STDOUT, env=self.entorno(**{
                "PRUEBA_AVISO": f"{self.pagina}/actualizacion.json" if busca else "", "PRUEBA_LLAVE": str(self.d / "buena.pub"), "PRUEBA_DICE": str(self.dice), **(entorno or {})}))
            limite = time.time() + 30
            while "QUEDO" not in self.dice.read_text() and time.time() < limite and (p.poll() is None or self.abiertos()):
                time.sleep(0.05)
        dicen = self.dice.read_text().splitlines()
        for numero in {p.pid, *(int(l.split()[2]) for l in dicen if l.startswith("ABRE"))}:      # los que abrió esta prueba, y nada más
            for _ in range(100):
                if p.poll() is not None and numero == p.pid or not self.vive(numero):
                    break
                time.sleep(0.05)
            else:
                os.kill(numero, signal.SIGKILL)
        p.wait()
        return [re.sub(r"^(ABRE \S+) \d+$", r"\1", l) for l in dicen] or ["no abre"], RUIDO.sub("", salida.read_text(errors="replace"))

    def vive(self, numero):
        """Si ese número sigue siendo de un juego de esta prueba"""
        try:
            return os.readlink(f"/proc/{numero}/exe").startswith(str(self.d))
        except OSError:
            return False

    def abiertos(self):
        return [int(p.name) for p in pathlib.Path("/proc").iterdir() if p.name.isdigit() and self.vive(p.name)]

    def cerrar(self):
        """Los juegos que hayan quedado abiertos, si a la prueba la cortan. Uno puede estar abriendo otro: hasta que no quede ninguno"""
        while quedan := self.abiertos():
            for numero in quedan:
                with contextlib.suppress(ProcessLookupError):
                    os.kill(numero, signal.SIGKILL)
            time.sleep(0.1)

    def va(self, caso):
        return self.solo in (None, caso)

    def anotar(self, caso, mal):
        self.casos.append((caso, not mal))
        print(f"{'MAL ' if mal else 'bien'}  {caso}{': ' if mal else ''}{mal or ''}", flush=True)

    # ---------------------------------------------------------------- los casos

    def reponer(self, desde="instalada"):
        shutil.rmtree(self.dest, ignore_errors=True)
        shutil.copytree(self.d / desde, self.dest)
        self.menu.write_text(self.acceso.replace(f"StartupWMClass={self.nombre}", DE_ANTES), encoding="utf-8")

    def matar(self, caso, desde, entorno):
        """El juego muere antes del cambio número «desde», del que sigue..., hasta que ya no queda ninguno. Al abrirlo de nuevo, entero: el de antes o el nuevo, no una mezcla"""
        if not self.va(caso):
            return
        mal, vieja, nueva = [], 0, 0
        for k in range(desde, 100):
            self.reponer()
            dicen, _ = self.abrir(entorno={**entorno, "CORTA_EN": str(k)})
            if dicen[-1].startswith("QUEDO"):
                break
            falta = [n for n in ("7k-moderno", "7k-moderno.pck") if not (self.dest / n).exists()]
            dicen, terminal = self.abrir(busca=False) if not falta else ([f"falta {falta}"], "")
            quedo = leer(self.dest)
            if not dicen[-1] == "QUEDO NADA " or "SCRIPT ERROR" in terminal or quedo not in (self.antes, self.publicada):
                mal.append(f"{k}: {dicen} {terminal[-200:]}")
            vieja, nueva = vieja + (quedo == self.antes), nueva + (quedo == self.publicada)
        if k - desde < 8:
            mal.append(f"sólo hubo {k - desde} cambios que cortar")
        self.anotar(caso, "; ".join(mal[:3]))
        print(f"      {k - desde} cortes: quedó {vieja} veces la de antes y {nueva} la nueva", flush=True)

    def cortes(self):
        self.ofrecer(self.sobre)
        corta = {"LD_PRELOAD": str(self.d / "corta.so")}
        self.matar("el juego muere antes de cada cambio", 1, corta)
        if self.solo in ("el juego muere antes de cada cambio", "el juego muere mientras deshace"):
            self.matar("el juego muere mientras deshace", 21, {**corta, "FALLA": "7k-moderno.pck"})      # insiste 20 veces antes de deshacer. Es lento: sólo con --romper
            return
        self.reponer()      # una falla al cambiar, y otra al deshacer
        dicen, _ = self.abrir(entorno={**corta, "FALLA_DESDE": "3"})
        self.retomar("no se deja cambiar ni deshacer: se deshace al abrir de nuevo", self.antes, "" if dicen[-1].startswith("QUEDO FALLO") else f"{dicen}")

        aparte = self.dest / ".actualizacion"
        cortar = lambda: (self.reponer(), self.abrir(entorno={**corta, "CORTA_EN": "3"}))
        self.reponer()
        self.abrir(entorno={**corta, "CORTA_EN": "6", "PRUEBA_RESTO": "listo"})
        self.retomar("al seguir, había un «listo» de otra vez: igual termina", self.publicada)
        self.reponer()
        dicen, _ = self.abrir(entorno={"PRUEBA_RESTO": "listo/x"})
        self.anotar("un «listo» de otra vez que no se deja borrar: no cambia nada", "" if dicen[-1] == "QUEDO FALLO no se pudo borrar listo" and leer(self.dest) == self.antes else f"{dicen}")
        cortar()
        (aparte / "nuevo/7k-moderno.pck").write_bytes(bytes(5000))
        self.retomar("al seguir, uno de los nuevos está dañado: vuelve la de antes", self.antes)
        cortar()
        (aparte / "nuevo/archivos.txt").unlink()
        self.retomar("al seguir, falta uno de los nuevos: vuelve la de antes", self.antes)
        cortar()
        (aparte / "indice").write_text("{")
        self.retomar("al seguir, el índice no se entiende: no se toca nada", leer(self.dest), quieto=True)
        cortar()
        (aparte / "nuevo/7k-moderno.pck").write_bytes(bytes(5000))
        (aparte / "vuelve").mkdir()
        self.retomar("no se puede anotar que hay que deshacer: no se toca nada", leer(self.dest), quieto=True)
        if os.geteuid():
            cortar()
            (aparte / "vuelve").write_text("")
            aparte.chmod(0o555)
            self.retomar("no se puede borrar el índice: no se abre una y otra vez", None, quieto=True)
            aparte.chmod(0o755)
            self.retomar("y cuando se puede, queda la de antes", self.antes)

        # como lo deja la 1.0 si muere después de poner el programa y el .pck, o antes: saca todo primero, y su índice no dice qué agrega
        los_dos = ("7k-moderno", "7k-moderno.pck")
        for caso, puestos, debe in (("la 1.0 murió a medias, y la nueva alcanza a abrir: termina ella", los_dos, self.publicada), ("la 1.0 murió a medias, y no quedó qué abrir: se instala encima", (), self.publicada),
                                    ("la 1.0 murió a medias, y el .pck puesto no mide lo justo: vuelve la de antes", los_dos, self.antes)):
            self.reponer()
            cambian = [r for r in self.publicada if self.antes.get(r) != self.publicada[r]]
            borrar = [r for r in self.antes if r not in self.publicada]
            for r in (*cambian, *borrar, *(() if puestos else ("desinstalar.sh",))):
                if r in self.antes:
                    (aparte / "viejo" / r).parent.mkdir(parents=True, exist_ok=True)
                    (self.dest / r).rename(aparte / "viejo" / r)
            for r in cambian:
                a = self.dest / r if r in puestos else aparte / "nuevo" / r
                a.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.d / "actualizada" / r, a)
            (aparte / "indice").write_text(json.dumps({"de": VIEJA, "a": NUEVA, "archivos": [{"ruta": r, "sha256": self.publicada[r][0], "partes": [[1, 0, 0, (self.d / "actualizada" / r).stat().st_size]]} for r in cambian], "borrar": borrar}))
            if debe is self.antes:
                with open(self.dest / "7k-moderno.pck", "ab") as f:
                    f.write(b"de mas")
            r = subprocess.run([str(self.d / "instaladores" / publicar.SISTEMAS["linux"]), "--sin-abrir"], env=self.entorno(), text=True, capture_output=True, cwd=self.d) if not puestos else None
            self.retomar(caso, debe, r.stdout + r.stderr if r and r.returncode else "")

    def retomar(self, caso, debe, mal="", quieto=False):
        """Lo abre con lo que dejó un cambio a medias. «debe»: lo que tiene que haber después; None, si da igual"""
        try:
            dicen, terminal = self.abrir(busca=False)
        except OSError as e:
            dicen, terminal = ["no abre"], str(e)
        if dicen[-1] != f"QUEDO NADA {'quieto' if quieto else ''}" or "SCRIPT ERROR" in terminal:
            mal += f" {dicen} {terminal[-300:]}"
        if debe is not None and leer(self.dest) != debe:
            mal += " no quedó como tenía que quedar"
        self.anotar(caso, mal)

    def dos_copias(self):
        """Una baja la actualización y espera; se abre otra, que no tiene que borrarle nada, y la primera termina"""
        if not self.va("otra copia abierta no toca nada"):
            return
        self.reponer()
        self.ofrecer(self.sobre)
        espera, otra, dicen = self.d / "espera", self.d / "otra.txt", []
        espera.write_text("")
        otra.write_text("")
        hilo = threading.Thread(target=lambda: dicen.append(self.abrir(entorno={"PRUEBA_ESPERA": str(espera)})[0]))
        hilo.start()
        limite = time.time() + 20
        while not (self.dest / ".actualizacion/indice").exists() and time.time() < limite:
            time.sleep(0.05)
        time.sleep(0.3)
        subprocess.run([str(self.dest / "7k-moderno")], cwd=self.d, capture_output=True, timeout=30,
                       env=self.entorno(PRUEBA_AVISO=f"{self.pagina}/actualizacion.json", PRUEBA_LLAVE=str(self.d / "buena.pub"), PRUEBA_DICE=str(otra)))
        sigue = (self.dest / ".actualizacion/indice").exists()
        espera.unlink()
        hilo.join()
        self.anotar("otra copia abierta no toca nada", "" if sigue and "QUEDO NADA" in otra.read_text() and dicen[0][-1] == "QUEDO NADA " and leer(self.dest) == self.publicada else f"{sigue} {otra.read_text()} {dicen}")

    # Los que siguen los corre también en_windows.py
    corta = property(lambda self: {"LD_PRELOAD": str(self.d / "corta.so")})
    primero = "1"      # el primer cambio de archivo

    def ruta(self, cual):
        """Como la entiende el juego"""
        return str(cual)

    def comando(self):
        return [str(self.dest / "7k-moderno")]

    def como_esta(self):
        return {r: q for r, q in leer(self.dest).items() if not r.startswith(".actualizacion/")}

    def soltar(self, nombre, busca=False, con=(), **entorno):
        """Lo abre y no espera. Devuelve lo que va anotando y los números de los que abrió"""
        dice = self.d / f"{nombre}.txt"
        dice.write_text("")
        antes = set(self.abiertos())
        with open(dice.with_suffix(".salida"), "w") as s:
            p = subprocess.Popen([*self.comando(), *con], cwd=self.d, stdout=s, stderr=subprocess.STDOUT, env=self.entorno(**{
                "PRUEBA_AVISO": f"{self.pagina}/actualizacion.json" if busca else "", "PRUEBA_LLAVE": self.ruta(self.d / "buena.pub"),
                "PRUEBA_DICE": self.ruta(dice), "PRUEBA_CORTO": self.ruta(self.d / "corto.txt"), **entorno}))
        threading.Thread(target=p.wait, daemon=True).start()
        return dice, lambda: set(self.abiertos()) - antes

    def hasta(self, que, limite=30):
        limite = time.time() + limite
        while not que() and time.time() < limite:
            time.sleep(0.02)
        return bool(que())

    def dijo(self, dice):
        """Lo que anotó, cuando termina"""
        self.hasta(lambda: "QUEDO" in dice.read_text())
        dicho = [re.sub(r"^(ABRE \S+) \d+$", r"\1", l) for l in dice.read_text().splitlines()]
        return dicho + ["SCRIPT ERROR"] * ("SCRIPT ERROR" in dice.with_suffix(".salida").read_text(errors="replace"))

    def comparar(self, caso, mal, quedo, debe):
        self.hasta(lambda: not self.abiertos(), 5)
        if self.abiertos():
            mal = [*mal, "quedó una abierta"]
            self.cerrar()
        if quedo != debe:
            mal = [*mal, f"los archivos: {sorted(r for r in quedo.keys() | debe.keys() if quedo.get(r) != debe.get(r))[:5]}"]
        if (self.dest / ".actualizacion/indice").exists():
            mal = [*mal, "quedó el índice"]
        self.anotar(caso, "; ".join(map(str, mal)))

    def mientras_termina(self, caso, muere):
        """Un cambio cortado; una copia lo termina despacio, y en el medio se abre otra, que ya leyó lo de antes. Si «muere», la primera no llega"""
        if not self.va(caso):
            return
        self.reponer()
        self.ofrecer(self.sobre)
        self.soltar("cortada", True, **self.corta, CORTA_EN=self.primero)
        mal = [] if self.hasta(lambda: (self.dest / ".actualizacion/viejo").exists()) and self.hasta(lambda: not self.abiertos()) else ["no se cortó"]
        una, _ = self.soltar("una", **self.corta, LENTA="400", **({"CORTA_EN": "6"} if muere else {}))
        if not self.hasta(lambda: any(f.is_file() for f in (self.dest / ".actualizacion/viejo").rglob("*"))):
            mal.append("la primera no siguió")
        t0 = time.time()
        otra, _ = self.soltar("otra")
        dicen = self.dijo(otra)
        tardo = time.time() - t0
        if dicen not in ([f"ABRE {NUEVA}", "QUEDO NADA "], [f"ABRE {NUEVA}", "QUEDO NADA quieto"]):
            mal.append(f"la otra: {dicen}")
        if tardo > 12:
            mal.append(f"esperó {tardo:.0f} s")
        if muere and una.read_text():
            mal.append("la primera no murió")
        elif not muere and self.dijo(una) not in ([f"ABRE {NUEVA}", "QUEDO NADA "], [f"ABRE {NUEVA}", "QUEDO NADA quieto"]):
            mal.append(f"la primera: {self.dijo(una)}")
        self.hasta(lambda: not self.abiertos(), 5)
        self.comparar(caso, mal, self.como_esta(), self.publicada)

    def otra_jugando(self, caso, sigue):
        """Una baja la actualización; con otra ya jugando, se reinicia. sigue: qué pasa con la otra"""
        if not self.va(caso):
            return
        self.reponer()
        self.ofrecer(self.sobre)
        espera, juega, mal = self.d / "espera", self.d / "juega", []
        espera.write_text("")
        juega.write_text("")
        una, _ = self.soltar("una", True, PRUEBA_ESPERA=self.ruta(espera))
        if not self.hasta(lambda: (self.dest / ".actualizacion/indice").exists()):
            mal.append(f"no se bajó: {una.read_text()}")
        la_una = set(self.abiertos())
        otra, suyos = self.soltar("otra", sigue == "la pone", PRUEBA_JUEGA=self.ruta(juega))
        if not self.hasta(lambda: "JUEGA" in otra.read_text()):
            mal.append(f"no se abrió la otra: {otra.read_text()}")
        if sigue == "muere":
            for numero in suyos():
                with contextlib.suppress(ProcessLookupError):
                    os.kill(numero, signal.SIGKILL)
            self.hasta(lambda: not suyos())
        espera.unlink()
        dicen = self.dijo(una)
        if sigue == "muere":
            if dicen != [f"ABRE {VIEJA}", f"ABRE {NUEVA}", "QUEDO NADA "]:
                mal.append(dicen)
        else:
            if dicen != [f"ABRE {VIEJA}", "QUEDO LISTA "] or self.como_esta() != self.antes:
                mal.append(f"cambió con otra jugando: {dicen}")
            if falta := [n for n in ("indice", "espera", "nuevo/7k-moderno.pck") if not (self.dest / ".actualizacion" / n).exists()]:
                mal.append(f"se perdió lo bajado: {falta}")
            self.hasta(lambda: not la_una & set(self.abiertos()))
            time.sleep(1.5)      # la que queda toma el turno
            if (dicen := self.dijo(self.soltar("tercera")[0])) != [f"ABRE {VIEJA}", "QUEDO NADA quieto"] or self.como_esta() != self.antes:
                mal.append(f"la tercera: {dicen}")
            if sigue == "la pone":
                self.ofrecer(self.sobre, b"si lo baja de nuevo, falla")
            juega.unlink()
            if (dicen := self.dijo(otra)) != [f"ABRE {VIEJA}", "JUEGA", *([f"ABRE {NUEVA}"] if sigue == "la pone" else []), "QUEDO NADA "]:
                mal.append(f"la otra: {dicen}")
            self.hasta(lambda: not self.abiertos(), 5)
            if sigue == "se cierra":      # dos a la vez: ninguna la pone, y no se pierde. O la pone la primera, si la segunda tardó en abrir
                juega.write_text("")
                dos = [self.soltar(n, PRUEBA_JUEGA=self.ruta(juega))[0] for n in ("a", "b")]
                self.hasta(lambda: all("JUEGA" in d.read_text() for d in dos))
                juega.unlink()
                dicen = sorted(self.dijo(d)[-1] for d in dos)
                quedo, hay = self.como_esta(), (self.dest / ".actualizacion/espera").exists()
                if dicen not in (["QUEDO NADA ", "QUEDO NADA quieto"], ["QUEDO NADA "] * 2) or (quedo, hay) not in ((self.antes, True), (self.publicada, False)):
                    mal.append(f"dos a la vez: {dicen}")
                self.hasta(lambda: not self.abiertos(), 5)
            if sigue == "se cierra" and (dicen := self.dijo(self.soltar("sola")[0])) != [f"ABRE {NUEVA}", "QUEDO NADA "]:
                mal.append(f"al abrir una sola: {dicen}")
        self.hasta(lambda: not self.abiertos(), 5)
        self.comparar(caso, mal, self.como_esta(), self.publicada)
        self.ofrecer(self.sobre)

    def mientras_abria(self, caso):
        """Otra hizo todo el cambio antes de que ésta llegara a mirar: el turno está libre, y lo que ya leyó es de la versión de antes"""
        if not self.va(caso):
            return
        self.reponer()
        aparte = self.dest / ".actualizacion"
        (aparte / "viejo").mkdir(parents=True)
        (aparte / "listo").write_text("")
        (aparte / "indice").write_text(json.dumps({"de": VIEJA, "a": NUEVA, "archivos": [], "borrar": []}))
        dice, suyos = self.soltar("una")
        numeros = suyos()
        dicen = self.dijo(dice)
        otro = int(dice.read_text().split()[2]) not in numeros if dicen[0].startswith("ABRE") else None
        self.comparar(caso, [] if numeros and otro and dicen == [f"ABRE {VIEJA}", "QUEDO NADA "] else [numeros, otro, dicen], self.como_esta(), self.antes)

    def a_medias_jugando(self, caso):
        """La que tenía el turno murió con un cambio a medias, y ésta lo tomó mientras jugaba"""
        if not self.va(caso):
            return
        self.reponer()
        self.ofrecer(self.sobre)
        juega, aparte = self.d / "juega", self.dest / ".actualizacion"
        juega.write_text("")
        una, _ = self.soltar("una", True, PRUEBA_JUEGA=self.ruta(juega))
        self.hasta(lambda: "JUEGA" in una.read_text())
        (aparte / "viejo").mkdir(parents=True)
        (aparte / "indice").write_text("{}")
        juega.unlink()
        dicen, sigue = self.dijo(una), (aparte / "indice").exists()
        shutil.rmtree(aparte, ignore_errors=True)
        self.comparar(caso, [] if sigue and dicen == [f"ABRE {VIEJA}", "JUEGA", "QUEDO NADA quieto"] else [sigue, dicen], self.como_esta(), self.antes)

    def lo_que_se_le_dijo(self, caso):
        if not self.va(caso):
            return
        self.reponer()
        self.ofrecer(self.sobre)
        con = self.d / "llega.txt"
        con.write_text("")
        dice, _ = self.soltar("una", True, ("--menu=x", "--", "--uno", "dos y tres"), PRUEBA_CON=self.ruta(con))
        dicen, llega = self.dijo(dice), json.loads(con.read_text() or "0")
        self.hasta(lambda: not self.abiertos(), 5)
        self.comparar(caso, [] if dicen == [f"ABRE {VIEJA}", f"ABRE {NUEVA}", "QUEDO NADA "] and llega == [["--menu=x"], ["--uno", "dos y tres"]] else [dicen, llega, dice.with_suffix(".salida").read_text(errors="replace")[-600:]], self.como_esta(), self.publicada)

    def varias_copias(self):
        self.mientras_termina("una copia termina un cambio y se abre otra: espera", False)
        self.mientras_termina("una copia muere mientras otra la espera: termina la otra", True)
        self.otra_jugando("hay otra copia jugando: se deja para después", "se cierra")
        self.otra_jugando("la que queda abierta pone lo que bajó la otra", "la pone")
        self.otra_jugando("la otra copia muere de golpe: se cambia enseguida", "muere")
        self.a_medias_jugando("un cambio a medias mientras se juega: no se busca ni se borra")
        self.lo_que_se_le_dijo("al abrir de nuevo, lo que se le dijo al abrirlo")

    def ofrecer(self, sobre, paquete=None, cortar=False):
        self.paquete.write_bytes(paquete or self.original)
        (self.web / "actualizacion.json").write_bytes(sobre)
        Pagina.cortar = cortar

    def actualizar(self, caso, espera, tocar=None, aviso=None, firma="buena", cortar=False, tocar_juego=None, entorno=None, suma=False):
        if not self.va(caso) and espera != "LISTA":      # la primera hace falta para las demás
            return
        self.reponer()
        if tocar_juego:
            tocar_juego()
        antes, menu = leer(self.dest), self.menu.read_bytes()
        self.ofrecer(self.sobre, tocar and tocar(self.original), cortar)
        if aviso or firma != "buena" or suma:
            dice = json.loads(json.dumps(self.aviso))
            if suma:      # el aviso, de acuerdo con el paquete tocado: queda sólo la comprobación de cada archivo
                dice["sistemas"]["linux"]["saltos"][VIEJA]["sha256"] = publicar.suma(self.paquete)
            if aviso:
                aviso(dice)
            datos = json.dumps(dice, ensure_ascii=False)
            publicar.FIRMA = self.d / firma
            (self.web / "actualizacion.json").write_text(json.dumps({"datos": datos, "firma": publicar.firmar(datos.encode())}, ensure_ascii=False), encoding="utf-8")
        dicen, terminal = self.abrir(entorno=entorno)
        quedo = leer(self.dest)
        mal = []
        if "SCRIPT ERROR" in terminal:
            mal.append(terminal[terminal.index("SCRIPT ERROR"):][:400])
        if espera == "LISTA":
            if dicen != [f"ABRE {VIEJA}", f"ABRE {NUEVA}", "QUEDO NADA "]:
                mal.append(f"no se abrió la nueva: {dicen} {terminal[-300:]}")
            if quedo != self.publicada:
                mal.append(f"no quedó como la publicada: {sorted(r for r in quedo.keys() | self.publicada.keys() if quedo.get(r) != self.publicada.get(r))[:5]}")
        else:
            if len(dicen) != 2 or dicen[0] != f"ABRE {VIEJA}" or not dicen[1].startswith(f"QUEDO {espera}"):
                mal.append(f"esperaba {espera}: {dicen} {terminal[-300:]}")
            if quedo != antes:
                mal.append(f"se tocó el juego que había: {sorted(r for r in quedo.keys() | antes.keys() if quedo.get(r) != antes.get(r))[:5]}")
            elif espera == "FALLO" and self.abrir(busca=False)[0] != [f"ABRE {VIEJA}", "QUEDO NADA "]:
                mal.append("el juego que había ya no abre")
            if self.menu.read_bytes() != menu:
                mal.append("cambió el acceso del menú")
        if self.partida.read_bytes() != b"una partida guardada":
            mal.append("se tocó una partida guardada")
        self.anotar(caso, "; ".join(mal))

    def con_acceso(self, caso, texto, cambia, preparar=None, revisar=None, entorno=None, programa=None):
        """Abre la versión nueva, ya instalada, con ese acceso: cambia el valor del nombre de la ventana, o no cambia nada"""
        if not self.va(caso):
            return
        self.menu.unlink(missing_ok=True)
        if texto is not None:
            self.menu.write_bytes(texto.encode())
            self.menu.chmod(0o640)
        if preparar:
            preparar()
        dicen, terminal = self.abrir(busca=False, entorno=entorno, programa=programa)
        mal = []
        if dicen != [f"ABRE {NUEVA}", "QUEDO NADA "] or "ERROR" in terminal:
            mal.append(f"{dicen} {terminal[-300:]}")
        if texto is None:
            if self.menu.exists():
                mal.append("apareció un acceso")
        else:
            debe = texto.replace(DE_ANTES, f"StartupWMClass={self.nombre}", 1) if cambia else texto
            if self.menu.read_bytes() != debe.encode():
                mal.append("no se corrigió" if self.menu.read_bytes() == texto.encode() else "cambió otra cosa")
        if revisar and not revisar():
            mal.append("no quedó como estaba")
        if sobra := [f.name for f in self.menu.parent.iterdir() if f.name.startswith(".7k")]:
            mal.append(f"sobra {sobra}")
        self.anotar(caso, "; ".join(mal))

    def correr(self):
        self.preparar()
        self.anotar("el instalador escribe en el acceso el nombre que tiene la ventana", "" if f"\nStartupWMClass={self.nombre}\n" in self.acceso else "no coincide con config/name")
        mide = len(self.original)
        self.anotar(f"se baja sólo lo que cambió ({mide / 1e6:.1f} MB)", "" if mide < 9_000_000 else "es demasiado")

        medio = lambda b: b[:len(b) // 2] + bytes(x ^ 255 for x in b[len(b) // 2:len(b) // 2 + 64]) + b[len(b) // 2 + 64:]
        self.actualizar("de una versión a la otra", "LISTA")
        self.anotar("el acceso de la 1.0, al actualizar", "" if self.menu.read_text(encoding="utf-8") == self.acceso else "sigue con el nombre de antes, o cambió otra cosa")
        shutil.copytree(self.dest, self.d / "actualizada")
        self.actualizar("una descarga que se corta", "FALLO", cortar=True)
        self.actualizar("una descarga incompleta que parece entera", "FALLO", tocar=lambda b: b[:len(b) // 2])
        self.actualizar("una descarga dañada", "FALLO", tocar=medio)
        self.actualizar("un paquete mal armado, aunque la suma dé", "FALLO", tocar=medio, suma=True)
        self.actualizar("algo que se borró antes de cambiar", "FALLO", entorno={"PRUEBA_TRABA": "LEEME.txt"})
        self.actualizar("el índice que no se pudo guardar", "FALLO", entorno={"PRUEBA_TRABA": "../indice"})
        self.actualizar("un archivo que no se deja cambiar", "FALLO", entorno={"LD_PRELOAD": str(self.d / "corta.so"), "FALLA": "7k-moderno.pck"})
        if not self.solo or "el juego muere" in self.solo or "al seguir" in self.solo or "no se puede" in self.solo or "la 1.0 murió" in self.solo:
            self.cortes()
        self.dos_copias()
        self.varias_copias()
        self.mientras_abria("otra lo cambió todo mientras ésta abría: se abre de nuevo")
        self.actualizar("un archivo cambiado a mano", "FALLO", tocar_juego=self.cambiar_a_mano)
        self.actualizar("con una firma ajena", "NADA", firma="ajena")
        self.actualizar("ya es la más nueva", "NADA", aviso=lambda a: a.update(version=VIEJA))
        self.actualizar("de una versión sin paquete", "HAY", aviso=lambda a: a["sistemas"]["linux"].update(saltos={}))

        self.reponer("actualizada")
        viejo = self.acceso.replace(f"StartupWMClass={self.nombre}", DE_ANTES)
        ejecuta = next(l for l in viejo.splitlines() if l.startswith("Exec="))
        suyo = viejo.replace(ejecuta, "Exec=env MANGOHUD=1 " + ejecuta[5:] + " --verbose").replace("Terminal=false", "Terminal=false\n# mío: ñandú\nX-Mio=7k-moderno")
        self.con_acceso("un acceso con cosas de quien juega: siguen", suyo, True, revisar=lambda: self.menu.stat().st_mode & 0o777 == 0o640)
        self.con_acceso("un acceso con renglones de Windows", viejo.replace("\n", "\r\n"), True)
        self.con_acceso("un acceso ya corregido", self.acceso, False)
        self.con_acceso("un acceso al que le pusieron otro nombre", viejo.replace(DE_ANTES, "StartupWMClass=otro"), False)
        self.con_acceso("un acceso que abre otra cosa", viejo.replace(ejecuta, 'Exec="/opt/otra/7k-moderno/7k-moderno"'), False)
        self.con_acceso("sin acceso", None, False)
        afuera = self.d / "afuera.desktop"
        self.con_acceso("un acceso que es un enlace: lo sigue siendo", viejo, True, preparar=lambda: (self.menu.rename(afuera), self.menu.symlink_to(os.path.relpath(afuera, self.menu.parent))), revisar=self.menu.is_symlink)
        self.menu.unlink(missing_ok=True)
        if os.geteuid():      # a root nada le está prohibido
            self.con_acceso("un acceso que no se puede escribir", viejo, False, preparar=lambda: self.menu.chmod(0o440))
            self.con_acceso("una carpeta en la que no se puede escribir", viejo, False, preparar=lambda: self.menu.parent.chmod(0o555))
            self.menu.parent.chmod(0o755)
        enlace = self.d / "enlace"      # /home puede ser un enlace a /var/home: el instalador anotó la ruta por un lado, y el programa sabe la otra
        enlace.symlink_to(self.casa)
        self.con_acceso("una casa que es un enlace", viejo.replace(ejecuta, f'Exec="{enlace}/.local/opt/7k-moderno/7k-moderno"'), True, entorno={"HOME": str(enlace), "XDG_DATA_HOME": None})
        return all(bien for _, bien in self.casos)

    def cambiar_a_mano(self):
        """En lo que pesa del .pck, que el paquete no trae y toma de lo que hay. El juego abre igual"""
        with open(self.dest / "7k-moderno.pck", "r+b") as f:
            f.seek(4_000_000)
            f.write(b"de quien juega")


def probar(roturas=(), callado=False, solo=None):
    """(si está todo bien, los casos). Lo llama también ./sk probar actualizacion"""
    sk = cargar_sk()
    if not sk.MOTOR.exists():
        print("MAL   falta Godot: ./sk motor")
        return False, []
    if not shutil.which("gcc"):
        print("MAL   falta gcc: hace falta para armar el instalador y para cortar el juego en medio de un cambio")
        return False, []
    sk.SALIDA.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=sk.SALIDA, prefix="actualizacion-") as d, contextlib.redirect_stdout(io.StringIO()) if callado else contextlib.nullcontext():
        p = Prueba(sk, pathlib.Path(d), roturas, solo)
        try:
            return p.correr(), p.casos
        finally:
            p.cerrar()


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))      # así se borra la carpeta de la prueba
    if "--romper" not in sys.argv:
        t0 = time.time()
        bien, _ = probar()
        print(f"{time.time() - t0:.0f} s")
        print("ACTUALIZADOR", "OK" if bien else "MAL")
        return not bien
    bien, _ = probar(solo="el juego muere mientras deshace")
    todas = bien
    for que, caso, cambios in ROTURAS:
        _, casos = probar(cambios, callado=True, solo=caso)
        mal = [c for c, bien in casos if not bien]
        todas &= caso in mal
        print(f"{'bien' if caso in mal else 'MAL '}  si {que}, falla: {', '.join(mal) or 'nada'}", flush=True)
    print("LA PRUEBA NOTA TODO" if todas else "HAY COSAS QUE LA PRUEBA NO NOTA")
    return not todas


if __name__ == "__main__":
    sys.exit(main())
