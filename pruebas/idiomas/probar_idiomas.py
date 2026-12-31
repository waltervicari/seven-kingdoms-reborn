#!/usr/bin/env python3
"""Comprueba el lector de catálogos y la elección del idioma al arrancar. Lo llama `./sk probar idiomas`.

  probar_idiomas.py JUEGO CARPETA_DE_CATALOGOS CARPETA_DE_TRABAJO

1. Plurales, contextos y letras, con el lector compilado aparte (catalogo.cpp) y el detector de
   errores de memoria del compilador. Los plurales de ruso y polaco se comparan con una tabla
   escrita a mano; el resto, con el gettext de Python sobre los catálogos reales.
2. Qué idioma elige el juego según config.txt, las variables del sistema y, si no hay ninguna, lo que
   informa SDL. Lo que de verdad contesta Windows no se puede probar acá: se le dice a SDL qué contestar.
"""
import gettext
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import unicodedata

AQUI = pathlib.Path(__file__).resolve().parent
JUEGO, CATALOGOS, TRABAJO = (pathlib.Path(p).resolve() for p in sys.argv[1:4])
fallas = []

NUMEROS = (0, 1, 2, 5, 11, 12, 21, 22, 25, 101, 111, 112)
# qué forma del plural lleva cada número de NUMEROS, según la gramática de cada idioma:
# ruso 1 дом / 2 дома / 5 домов; polaco 1 dom / 2 domy / 5 domów; en francés el cero va en singular
FORMAS = {
    "ru": (2, 0, 1, 2, 2, 2, 0, 1, 2, 0, 2, 2),
    "pl": (2, 0, 1, 2, 2, 2, 2, 1, 2, 2, 2, 2),
    "es": (1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    "de": (1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    "it": (1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    "fr": (0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    None: (1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),   # inglés: sin catálogo
}


def igual(que, obtenido, esperado):
    if obtenido != esperado:
        fallas.append(f"{que}: salió {obtenido!r} y tenía que ser {esperado!r}")


def compilar():
    src = JUEGO / "src"
    fuentes = [AQUI / "catalogo.cpp", src / "MoCatalog.cpp", src / "CharConv.cpp", src / "SystemLanguage.cpp"]
    cabeceras = [JUEGO / "include" / h for h in ("MoCatalog.h", "CharConv.h", "SystemLanguage.h", "gettext.h", "gettext-gnu.h")]
    binario = TRABAJO / "catalogo"
    if binario.exists() and binario.stat().st_mtime > max(f.stat().st_mtime for f in fuentes + cabeceras):
        return binario
    r = subprocess.run(["g++", "-std=c++11", "-Wall", "-fsigned-char", "-g", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=undefined", "-DENABLE_NLS=1", f"-I{JUEGO / 'include'}",
                        *map(str, fuentes), "-o", str(binario)], text=True, capture_output=True)
    if r.returncode:
        sys.exit(f"no compila la prueba del lector de catálogos:\n{r.stderr[-1500:]}")
    return binario


def preguntar(binario, pedidos):
    """Manda todos los pedidos y devuelve las respuestas, en bytes."""
    entrada = b"".join(c if isinstance(c, bytes) else str(c).encode() for p in pedidos for c in
                       [x for campo in p for x in (campo, b"\0")])
    r = subprocess.run([str(binario)], input=entrada, capture_output=True, env={"LC_ALL": "C", "LANGUAGE": "es"})
    if r.returncode:
        sys.exit(f"se cayó el lector de catálogos (salida {r.returncode}):\n{r.stderr.decode(errors='replace')[:1500]}")
    return r.stdout.split(b"\0")[:-1]


def catalogo_de_prueba(nombre, juego, extremo, mensajes, plurales="nplurals=2; plural=(n != 1);"):
    po = TRABAJO / f"{nombre}.po"
    cabecera = f'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset={juego}\\n"\n"Plural-Forms: {plurales}\\n"\n\n'
    po.write_bytes((cabecera + mensajes).encode(juego))
    mo = po.with_suffix(".mo")
    subprocess.run(["msgfmt", f"--endianness={extremo}", "-o", str(mo), str(po)], check=True)
    return mo


MENSAJES = '''msgid "house"
msgstr "häuser"

msgid "%d house"
msgid_plural "%d houses"
msgstr[0] "%d Haus"
msgstr[1] "%d Häuser"

msgctxt "Verb"
msgid "house"
msgstr "beherbergen"

msgctxt "Verb"
msgid "%d house"
msgid_plural "%d houses"
msgstr[0] "%d wohnt"
msgstr[1] "%d wohnen"
'''


def probar_plurales(binario):
    for idioma, formas in FORMAS.items():
        mo = CATALOGOS / str(idioma) / "LC_MESSAGES" / "7kaa.mo"
        if idioma:
            with open(mo, "rb") as f:
                textos = gettext.GNUTranslations(f)._catalog
            # el primer mensaje con plurales que tenga todas sus formas distintas
            cuantas = max(formas) + 1
            ids = sorted({k[0] for k in textos if isinstance(k, tuple)})
            msgid = next(i for i in ids if len({textos.get((i, f)) for f in range(cuantas)} - {None}) == cuantas)
            opciones = [textos[(msgid, f)] for f in range(cuantas)]
        else:
            mo, msgid, opciones = "/no/existe", "%d house", ["%d house", "%d houses"]
        r = preguntar(binario, [("catalogo", mo)] + [("plural", msgid, "%d houses", n) for n in NUMEROS])[1:]
        for n, forma, texto in zip(NUMEROS, formas, r):
            igual(f"plural de {n} en {idioma or 'en'}", texto.decode(), opciones[forma])


def probar_ida_y_vuelta(binario):
    """El mismo mensaje cambiando de idioma en el mismo proceso: el gettext de glibc se quedaba con el anterior."""
    textos = {"es": "Rey", "de": "König", "ru": "Король", "en": "King"}
    vuelta = ["es", "de", "es", "en", "ru", "es"] * 50
    pedidos = [p for i in vuelta for p in (("catalogo", CATALOGOS / i / "LC_MESSAGES" / "7kaa.mo"), ("texto", "King"))]
    igual("ida y vuelta es, de, es, en, ru", [t.decode() for t in preguntar(binario, pedidos)[1::2]],
          [textos[i] for i in vuelta])


def probar_catalogos_reales(binario):
    """Todos los mensajes de todos los catálogos, contra otro lector que no es el nuestro."""
    total = 0
    for mo in sorted(CATALOGOS.glob("*/LC_MESSAGES/7kaa.mo")):
        with open(mo, "rb") as f:
            t = gettext.GNUTranslations(f)
        pedidos, esperado = [("catalogo", mo), ("texto", "")], ["1", ""]
        for clave in {k[0] if isinstance(k, tuple) else k for k in t._catalog} - {""}:
            contexto, _, msgid = clave.rpartition("\x04")
            pedidos.append(("contexto", contexto, msgid) if contexto else ("texto", clave))
            esperado.append(t._catalog.get(clave) or t._catalog[(clave, 0)])
        for clave in {k[0] for k in t._catalog if isinstance(k, tuple)}:
            for n in range(0, 130):
                pedidos.append(("plural", clave, "x", n))
                esperado.append(t.ngettext(clave, "x", n))
        for p, obtenido, e in zip(pedidos, preguntar(binario, pedidos), esperado):
            igual(f"{mo.parent.parent.name} {p}", obtenido.decode(), e)
        total += len(pedidos)
    return total


def probar_formato(binario):
    """Otro juego de caracteres, otro orden de bytes, contextos, y archivos rotos."""
    for juego in ("ISO-8859-1", "UTF-8"):
        for extremo in ("little", "big"):
            mo = catalogo_de_prueba(f"{juego}-{extremo}", juego, extremo, MENSAJES)
            r = preguntar(binario, [("catalogo", mo), ("literales", 1), ("literales", 7),
                                    ("plural-contexto", "Verb", "%d house", "%d houses", 3), ("texto", "no está")])
            igual(f"textos en {juego} {extremo}", [x.decode() for x in r],
                  ["1", "häuser|%d Haus|beherbergen|house|%d wohnt|house",
                   "häuser|%d Häuser|beherbergen|house|%d wohnen|house", "%d wohnen", "no está"])

    # si la fórmula no se entiende se usa la del inglés, y nunca se sale de las formas que hay
    for formula in ("n/0", "n +", "((((n", "(" * 5000 + "n", "n ? 1", "system(n)", "7", "n%0", "-1"):
        # msgfmt no acepta estas fórmulas: se agrega otra cabecera al final y se cambia dónde empieza
        crudo = catalogo_de_prueba("formula", "UTF-8", "little", MENSAJES).read_bytes()
        roto = TRABAJO / f"formula-{len(list(TRABAJO.glob('formula-*')))}.mo"
        tabla = int.from_bytes(crudo[16:20], "little")
        cabecera = f"Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=2; plural={formula};\n".encode()
        nuevo = bytearray(crudo + cabecera + b"\0")
        nuevo[tabla:tabla + 8] = len(cabecera).to_bytes(4, "little") + len(crudo).to_bytes(4, "little")
        roto.write_bytes(nuevo)
        r = preguntar(binario, [("catalogo", roto), ("plural", "%d house", "%d houses", 5)])
        if r[0] != b"1" or r[1].decode() not in ("%d Haus", "%d Häuser"):
            fallas.append(f"fórmula de plural {formula[:20]!r}: salió {r}")

    # cortado en cualquier punto, o con bytes cambiados: puede rechazarlo, pero no caerse
    sano = catalogo_de_prueba("sano", "ISO-8859-1", "little", MENSAJES).read_bytes()
    azar, pedidos = random.Random(7), []
    carpeta = TRABAJO / "rotos"
    carpeta.mkdir()
    for i in range(len(sano) + 600):
        datos = bytearray(sano[:i] if i < len(sano) else sano)
        for _ in range(0 if i < len(sano) else azar.randint(1, 4)):
            datos[azar.randrange(len(datos))] = azar.randrange(256)
        (carpeta / str(i)).write_bytes(datos)
        pedidos += [("catalogo", carpeta / str(i)), ("literales", i)]
    if len(preguntar(binario, pedidos)) != len(pedidos):
        fallas.append("el lector no contestó con catálogos rotos")


def probar_letras(binario):
    casos = [
        ("ISO-8859-1", "¿Qué? ¡Año! «äöüß» œuvre", b'\xbfQu\xe9? \xa1A\xf1o! \xab\xe4\xf6\xfc\xdf\xbb oeuvre'),
        ("ISO-8859-1", "„Text“ “text” ‘a’ l’art … – — €", b'"Text" "text" \'a\' l\'art ... - - EUR'),
        ("ISO-8859-1", "Łódź żółć ĝojo", b"L\xf3dz z\xf3lc gojo"),
        ("ISO-8859-2", "Łódź żółć „tak”", b'\xa3\xf3d\xbc \xbf\xf3\xb3\xe6 "tak"'),
        ("ISO-8859-2", "niño è", b"nino e"),
        ("ISO-8859-3", "Loĝantaro ŭ", b"Lo\xf8antaro \xfd"),
        ("ISO-8859-5", "Ёж «да» — №1…", 'Ёж "да" - №1...'.encode("iso-8859-5")),
        ("ISO-8859-5", "зна\u0301мя", "знамя".encode("iso-8859-5")),
        ("ISO-8859-1", "король", b"??????"),
        # nombres guardados en ISO-8859-1, solos o dentro de una frase en UTF-8
        ("ISO-8859-1", b"Yaxchil\xe1n", b"Yaxchil\xe1n"),
        ("ISO-8859-1", b"Jos\xe9", b"Jos\xe9"),
        ("ISO-8859-1", "población de ".encode() + b"Yaxchil\xe1n y Jos\xe9", b"poblaci\xf3n de Yaxchil\xe1n y Jos\xe9"),
        ("ISO-8859-5", "Город ".encode() + b"Yaxchil\xe1n", "Город Yaxchilan".encode("iso-8859-5")),
        # String corta a los 200 bytes, y puede ser en medio de una letra
        ("ISO-8859-5", "Город".encode()[:-1], "Горо".encode("iso-8859-5")),
        ("ISO-8859-1", "a …".encode()[:-1], b"a "),
        ("ISO-8859-1", b"\xa9\xbc" * 50, b"\xa9\xbc" * 50),
        ("ISO-8859-5", b"\xa9\xbc" * 50, b"(c)1/4" * 50),
        ("ISO-8859-1", "", b""),
    ]
    for c in range(0xc0, 0x180):   # cada letra con acento, en una fuente que no la tiene, queda como la letra sola
        letra = unicodedata.normalize("NFD", chr(c))[0]
        if letra.isascii():
            casos.append(("ISO-8859-5", chr(c), letra.encode()))
    for (juego, texto, esperado), r in zip(casos, preguntar(binario, [("letras", j, t) for j, t, _ in casos])):
        igual(f"{texto!r} en {juego}", r, esperado)


def probar_nombres(binario):
    """Lo que escribe el jugador: nunca media letra, y los nombres viejos en ISO-8859-1 siguen valiendo."""
    todas = [c for c in range(1, 0x110000, 7) if not 0xD800 <= c < 0xE000]
    r = preguntar(binario, [("ida-y-vuelta", c) for c in todas])
    for c, obtenido in zip(todas, r):
        if obtenido != chr(c).encode() + f"|{c}".encode():
            igual(f"ida y vuelta de U+{c:04X}", obtenido, chr(c))

    casos = [
        ("copiar", 20, "Ñandú".encode(), "Ñandú"),
        ("copiar", 20, "Александр Великий".encode(), "Александр "),   # la próxima letra no entra entera
        ("copiar", 20, b"a" * 19 + "ñ".encode(), "a" * 19),
        ("copiar", 20, b"a" * 18 + "ñ".encode(), "a" * 18 + "ñ"),
        ("copiar", 0, "ñ".encode(), ""),
        ("latin", 20, b"\xd1and\xfa", "Ñandú"),
        ("latin", 20, b"R\xe9my", "Rémy"),
        ("latin", 20, b"Jos\xe9", "José"),
        ("latin", 20, "Größe Иван".encode(), "Größe Иван"),
        ("latin", 20, "Иван".encode()[:-1], "Ива"),                       # cortado por una versión anterior
        ("latin", 20, b"Se\xf1or de los Anillos", "Señor de los Anillo"),  # 21 bytes: pierde la última entera
        ("latin", 20, b"\xf1" * 20, "ñ" * 10),
        ("latin", 5, b"aaaa\xf1", "aaaa"),
        ("latin", 20, b"", ""),
        # las letras que nombran el archivo de una partida; las de un nombre en inglés no cambian
        ("archivo", 4, "Ñandú".encode(), "NAND"),
        ("archivo", 4, b"\xd1and\xfa", "NAND"),
        ("archivo", 4, "Größe".encode(), "GROS"),
        ("archivo", 4, "Łódź".encode(), "LODZ"),
        ("archivo", 4, "Иван".encode(), "IVAN"),
        ("archivo", 4, "Юлия".encode(), "YULI"),
        ("archivo", 4, "щука".encode(), "SHCH"),
        ("archivo", 4, "Ильёй".encode(), "ILEY"),
        ("archivo", 20, "Ива".encode() + "н".encode()[:1], "IVA"),
        ("archivo", 4, b"New Player", "NEWP"),
        ("archivo", 4, b"J. 2nd", "J2ND"),
        ("archivo", 4, "¿Yo?".encode(), "YO"),
        ("archivo", 4, "★".encode(), ""),
        ("archivo", 0, b"Elena", ""),
    ]
    for (orden, tope, texto, esperado), r in zip(casos, preguntar(binario, [c[:3] for c in casos])):
        igual(f"{orden} {texto!r} en {tope} bytes", r.decode(errors="replace"), esperado)

    # las letras que un campo acepta son las que tiene la fuente, sin reemplazos
    casos = [("ISO-8859-1", "ñ", 0xF1), ("ISO-8859-1", "ß", 0xDF), ("ISO-8859-1", "д", 0), ("ISO-8859-1", "ł", 0),
             ("ISO-8859-1", "œ", 0), ("ISO-8859-1", "a", 0x61), ("ISO-8859-5", "И", 0xB8), ("ISO-8859-5", "ñ", 0),
             ("ISO-8859-1", "€", 0), ("ISO-8859-1", "😀", 0), ("ISO-8859-2", "ł", 0xB3)]
    for (juego, letra, byte), r in zip(casos, preguntar(binario, [("letra", j, ord(c)) for j, c, _ in casos])):
        igual(f"{letra} en {juego}", r.decode(), str(byte))

    # la tecla de un botón es su primera letra en minúscula: todas las que tiene alguna fuente
    letras = [chr(c) for c in (*range(0x21, 0x7F), *range(0xC0, 0x180), *range(0x400, 0x460))]
    for letra, r in zip(letras, preguntar(binario, [("primera", c + "x") for c in letras])):
        chica = letra.lower() if len(letra.lower()) == 1 else letra
        igual(f"tecla de {letra}", r.decode(), str(ord(chica) if letra.isalnum() or ord(letra) > 0x7F else 0))


def probar_idioma_del_sistema(binario):
    """Qué catálogo le toca a la lista de idiomas de un Windows, del preferido al último."""
    todos = "en,es,de,fr,pl,pt_BR,ru,eo,it"
    casos = [  # lo que informa SDL, los catálogos que hay, el que se usa
        ("es_ES", todos, "es"), ("es_AR", todos, "es"), ("es", todos, "es"), ("es_419", todos, "es"),
        ("de_AT", todos, "de"), ("de_CH,fr_CH", todos, "de"), ("fr_CA", todos, "fr"), ("it_IT", todos, "it"), ("it_CH", todos, "it"), ("ru_RU", todos, "ru"),
        ("pt_BR", todos, "pt_BR"), ("pt", todos, "pt_BR"), ("pt_PT", todos, "pt_BR"),     # es el único portugués que hay
        ("pt_PT", "en,pt_BR,pt", "pt"), ("pt_BR", "en,pt,pt_BR", "pt_BR"), ("pt_PT", "pt_BR,pt_PT,pt", "pt_PT"),
        ("en_US,es_AR", todos, "en"), ("es_AR,en_US", todos, "es"),                       # manda el primero
        ("ca_ES,es_ES,en_US", todos, "es"), ("ja_JP,zh_Hans_CN,de", todos, "de"),         # o el primero que esté
        ("ja_JP", todos, "ninguno"), ("de_DE,es_ES", "en,es", "es"),
        ("", todos, "ninguno"), ("_ES", todos, "ninguno"), (",es", todos, "es"),
        ("ES_ar", todos, "es"), ("PT_br", todos, "pt_BR"),
        ("est_EE", todos, "ninguno"), ("e", todos, "ninguno"), ("p", todos, "ninguno"),   # el estonio no es español
        ("pl_PL", "pt_BR,ru", "ninguno"),
    ]
    for (preferidos, hay, esperado), r in zip(casos, preguntar(binario, [("elegir", p, h) for p, h, _ in casos])):
        igual(f"un sistema en {preferidos or 'nada'} con {hay}", r.decode(), esperado)
    return len(casos)


def probar_arranque():
    """Corre el juego un solo cuadro con distintas configuraciones y mira qué idioma eligió."""
    casos = [  # config.txt, variables del sistema, idioma que tiene que elegir
        ("", {}, "en"),
        ("ru", {"LC_ALL": "C"}, "ru"),
        ("es_AR.UTF-8", {"LC_ALL": "C"}, "es"),
        ("pt-br", {}, "pt_BR"),
        ("en", {"LANG": "es_ES.UTF-8", "LANGUAGE": "es_ES"}, "en"),
        ("de", {"SKMESSAGES": "ru", "LANGUAGE": "es"}, "de"),
        ("zz", {"LANG": "es_AR.UTF-8"}, "es"),                      # no existe: sigue con el del sistema
        ("../es", {}, "en"),
        ("", {"SKMESSAGES": "de", "LANG": "es_ES.UTF-8", "LANGUAGE": "es"}, "de"),
        ("", {"LANG": "ru_RU.UTF-8"}, "ru"),                        # no hace falta que esté instalado
        ("", {"LANG": "ru_RU.UTF-8", "LANGUAGE": "zz:pl:es"}, "pl"),
        ("", {"LANG": "it_IT.UTF-8"}, "it"),
        ("", {"SDL_PREFERRED_LOCALES": "it_CH,de_CH"}, "it"),
        ("", {"LC_ALL": "C", "LANG": "ru_RU.UTF-8", "LANGUAGE": "es"}, "en"),
        ("", {"LC_ALL": "fr_FR.UTF-8", "LC_MESSAGES": "eo", "LANG": "es_ES.UTF-8"}, "fr"),
        ("", {"LC_MESSAGES": "eo", "LANG": "es_ES.UTF-8"}, "eo"),
        ("", {"LANGUAGE": "es_ES"}, "es"),
        # lo que informa SDL sólo cuenta si no hay ninguna variable: con una, como siempre
        ("", {"SDL_PREFERRED_LOCALES": "es_AR,en_US"}, "es"),
        ("", {"SDL_PREFERRED_LOCALES": "pt_PT"}, "pt_BR"),
        ("", {"SDL_PREFERRED_LOCALES": "ja_JP"}, "en"),
        ("", {"SDL_PREFERRED_LOCALES": "es_AR", "LANG": ""}, "es"),
        ("de", {"SDL_PREFERRED_LOCALES": "es_AR"}, "de"),
        ("", {"SDL_PREFERRED_LOCALES": "es_AR", "SKMESSAGES": "ru"}, "ru"),
        ("", {"SDL_PREFERRED_LOCALES": "es_AR", "LC_ALL": "C"}, "en"),
        ("", {"SDL_PREFERRED_LOCALES": "es_AR", "LANG": "ja_JP.UTF-8"}, "en"),
        ("", {"SDL_PREFERRED_LOCALES": "es_AR", "LANG": "ru_RU.UTF-8"}, "ru"),
        ("", {"SDL_PREFERRED_LOCALES": "es_AR", "LANGUAGE": "zz"}, "en"),
    ]
    sin_aleman = TRABAJO / "sin-aleman"
    (sin_aleman / "es").mkdir(parents=True)
    (sin_aleman / "es/LC_MESSAGES").symlink_to(CATALOGOS / "es/LC_MESSAGES")
    elegidos = [  # contenido de language.txt (lo que se eligió dentro del juego), config.txt, variables, idioma
        (b"ru\n", "de", {"SKMESSAGES": "es"}, "ru"),
        (b"en\n", "de", {"SKMESSAGES": "ru"}, "en"),
        (b"pt_BR", "", {}, "pt_BR"),
        (b"", "de", {}, "de"),
        (b"zz\n", "", {"SKMESSAGES": "es"}, "es"),
        (b"en\nru\n", "de", {}, "de"),
        (b"../ru\n", "", {}, "en"),
        (bytes(range(256)) * 20, "de", {}, "de"),
        (None, "de", {}, "de"),                                     # language.txt es una carpeta
        (b"de\n", "", {"SKMESSAGES": "es", "SKLOCALE": str(sin_aleman)}, "es"),    # ya no está ese catálogo
        (b"", "", {"SDL_PREFERRED_LOCALES": "de_AT,es_ES", "SKLOCALE": str(sin_aleman)}, "es"),
        (b"fr\n", "", {"SDL_PREFERRED_LOCALES": "es_AR"}, "fr"),
    ]
    casos = [("no hay", *c) for c in casos] + elegidos

    def uno(numero):
        elegido, config, variables, _ = casos[numero]
        d = TRABAJO / f"arranque-{numero}"
        d.mkdir()
        (d / "config.txt").write_text(f"locale = {config}\n" if config else "")
        if elegido is None:
            (d / "language.txt").mkdir()
        elif elegido != "no hay":
            (d / "language.txt").write_bytes(elegido)
        env = {"PATH": os.environ["PATH"], "SKDATA": str(JUEGO / "data"), "SKCONFIG": str(d),
               "SKLOCALE": str(CATALOGOS), **variables}
        r = subprocess.run([str(JUEGO / "src" / "7kaa"), "-demo", "-noif", "-testframes", "1", "-testreport",
                            str(d / "estado")], cwd=JUEGO / "data", env=env, capture_output=True, timeout=30)
        estado = d / "estado"
        return json.loads(estado.read_text())["idioma"] if estado.exists() else f"no arrancó (salida {r.returncode})"

    # de a uno: cada arranque dura un instante, y ./sk probar cuenta esta prueba como un solo juego abierto
    for numero, (elegido, config, variables, esperado) in enumerate(casos):
        igual(f"idioma con language.txt={str(elegido)[:20]}, locale={config or '-'} y {variables}", uno(numero), esperado)
    return len(casos)


def main():
    TRABAJO.mkdir(parents=True, exist_ok=True)
    for viejo in TRABAJO.iterdir():
        if viejo.name != "catalogo":
            shutil.rmtree(viejo) if viejo.is_dir() else viejo.unlink()
    binario = compilar()
    probar_plurales(binario)
    probar_ida_y_vuelta(binario)
    probar_formato(binario)
    probar_letras(binario)
    probar_nombres(binario)
    sistemas = probar_idioma_del_sistema(binario)
    total = probar_catalogos_reales(binario)
    arranques = probar_arranque()
    if fallas:
        print("\n".join(fallas[:20]))
        sys.exit(1)
    print(f"plurales de ru, pl, es, de, fr y en; {total} consultas a los catálogos reales; contextos y letras; "
          f"{arranques} formas de elegir el idioma y {sistemas} listas de idiomas del sistema")


main()
