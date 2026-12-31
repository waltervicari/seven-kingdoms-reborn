"""./sk instalador tienda: el paquete .msix para la Tienda de Microsoft, armado desde Linux con lo mismo que lleva el instalador de Windows. GPL-3.0-or-later.

La Tienda lo firma y lo actualiza ella; por eso el juego, si al lado encuentra MARCA, no busca actualizaciones. Salen hasta dos:
  -prueba.msix  se instala en Windows 11 sin firma: Add-AppxPackage -Path ... -AllowUnsigned, con PowerShell como administrador
  -tienda.msix  el que se sube. Necesita la identidad que da el Centro de partners al reservar el nombre, en DATOS:
                {"nombre": "...", "editor": "CN=...", "editor_visible": "...", "reservado": "..."}
Es un zip con reglas: cada archivo va comprimido de a bloques de 64 KB, cada uno por su cuenta, y AppxBlockMap.xml dice la suma y el largo de cada bloque."""
import base64
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import struct
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
import zlib
from xml.sax.saxutils import quoteattr

ACA = pathlib.Path(__file__).resolve().parent
DATOS = pathlib.Path.home() / ".config/seven-kingdoms-reborn/tienda.json"
MARCA = "tienda.txt"
BLOQUE = 65536
IDIOMAS = ["en-us", "es", "de", "fr", "it", "pl", "pt-br", "ru"]
DE_PRUEBA = {"nombre": "SevenKingdomsReborn.Prueba", "editor": "CN=SevenKingdomsReborn, OID.2.25.311729368913984317654407730594956997722=1",      # el número lo pide Windows a los que van sin firma
             "editor_visible": "Walter Vicari", "reservado": "Seven Kingdoms Reborn (test)"}
SOBRAN = {"archivos.txt"}      # la lista para desinstalar: acá lo hace Windows
FECHA = (0, 33)                # 1-1-1980: el mismo contenido da el mismo paquete
IMAGENES = {"StoreLogo.png": (50, 50), "Square44x44Logo.png": (44, 44), "Square71x71Logo.png": (71, 71), "Square150x150Logo.png": (150, 150), "Square310x310Logo.png": (310, 310), "Wide310x150Logo.png": (310, 150)}


def cerrar(sk, arbol, version):
    for f in SOBRAN:
        (arbol / f).unlink(missing_ok=True)
    (arbol / MARCA).write_text("Microsoft Store\n", encoding="ascii")
    (arbol / "LEEME.txt").write_text((ACA / "LEEME-tienda.txt").read_text(encoding="utf-8").replace("@VERSION@", version), encoding="utf-8-sig", newline="\r\n")
    imagenes(sk, arbol / "Assets")
    raros = [str(f.relative_to(arbol)) for f in arbol.rglob("*") if not str(f.relative_to(arbol)).isascii()]
    if raros:
        sk.morir(f"la Tienda quiere nombres sin acentos: {raros[:5]}")
    print("Apretando el paquete de a bloques...", flush=True)
    armados = apretar(arbol)
    destino = pathlib.Path(os.environ.get("SK_INSTALADORES") or sk.RAIZ / "instaladores")
    destino.mkdir(parents=True, exist_ok=True)
    cuales = [("prueba", DE_PRUEBA)]
    if DATOS.exists():
        cuales.append(("tienda", json.loads(DATOS.read_text(encoding="utf-8"))))
    else:
        print(f"El que se sube, todavía no: falta {DATOS}, con lo que da el Centro de partners", flush=True)
    for cual, quien in cuales:
        final = destino / f"seven-kingdoms-reborn-{cual}.msix"
        nuevo = final.with_suffix(".nuevo")
        escribir(nuevo, armados, manifiesto(quien, version))
        malo = revisar(nuevo, arbol)
        if malo:
            sk.morir(f"{nuevo} salió mal: {malo}")
        nuevo.replace(final)
        print(f"OK: {final}, {final.stat().st_size / 1e6:.0f} MB, versión {version}", flush=True)


def imagenes(sk, a):
    from PIL import Image
    a.mkdir()
    icono = Image.open(sk.FRENTE3D / "arte/interfaz/icono.png").convert("RGBA")
    for nombre, (ancho, alto) in IMAGENES.items():
        lado = min(ancho, alto) if nombre.startswith(("Store", "Square44")) else round(min(ancho, alto) * 0.8)
        hoja = Image.new("RGBA", (ancho, alto))
        chico = icono.resize((lado, lado), Image.LANCZOS)
        hoja.paste(chico, ((ancho - lado) // 2, (alto - lado) // 2), chico)
        hoja.save(a / nombre)


def manifiesto(quien, version):
    numeros = ((re.findall(r"\d+", version.split(" ")[0]) + ["0"] * 3)[:3]) + ["0"]      # el cuarto es de la Tienda: siempre 0
    q = quoteattr
    texto = lambda s: q(s)[1:-1]
    visible = q(quien["reservado"])
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10" xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10" xmlns:uap10="http://schemas.microsoft.com/appx/manifest/uap/windows10/10" xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities" IgnorableNamespaces="uap uap10 rescap">
  <Identity Name={q(quien["nombre"])} Publisher={q(quien["editor"])} Version="{'.'.join(numeros)}" ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>{texto(quien["reservado"])}</DisplayName>
    <PublisherDisplayName>{texto(quien["editor_visible"])}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
{chr(10).join(f'    <Resource Language="{i}" />' for i in IDIOMAS)}
  </Resources>
  <Applications>
    <Application Id="Juego" Executable="7k-moderno.exe" uap10:RuntimeBehavior="packagedClassicApp" uap10:TrustLevel="mediumIL">
      <uap:VisualElements DisplayName={visible} Description="The 1997 real-time strategy classic, remade in 3D" BackgroundColor="transparent" Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png" Square71x71Logo="Assets\\Square71x71Logo.png" Square310x310Logo="Assets\\Square310x310Logo.png" />
      </uap:VisualElements>
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
""".encode()


# ---------------------------------------------------------------- el zip

def _bloque(b):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return base64.b64encode(hashlib.sha256(b).digest()).decode(), c.compress(b) + c.flush(zlib.Z_FULL_FLUSH)


FIN = b"\x03\x00"      # lo que cierra un deflate: no es de ningún bloque


def apretar(arbol):
    """[(nombre, suma, mide, [(sha256, bloque apretado)])]. zlib suelta el candado de Python: alcanza con hilos."""
    todo = []
    with concurrent.futures.ThreadPoolExecutor(max(1, (os.cpu_count() or 4) - 2)) as hilos:
        for f in sorted(x for x in arbol.rglob("*") if x.is_file()):
            datos = f.read_bytes()
            todo.append((f.relative_to(arbol).as_posix(), zlib.crc32(datos), len(datos), list(hilos.map(_bloque, (datos[k:k + BLOQUE] for k in range(0, len(datos), BLOQUE))))))
    return todo


def _uno(nombre, datos):
    return nombre, zlib.crc32(datos), len(datos), [_bloque(datos[k:k + BLOQUE]) for k in range(0, len(datos), BLOQUE)]


def escribir(a, armados, manifiesto_):
    con_manifiesto = [*armados, _uno("AppxManifest.xml", manifiesto_)]
    mapa = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n<BlockMap xmlns="http://schemas.microsoft.com/appx/2010/blockmap" HashMethod="http://www.w3.org/2001/04/xmlenc#sha256">']
    for nombre, _, mide, bloques in con_manifiesto:
        mapa.append(f'<File Name={quoteattr(nombre.replace("/", chr(92)))} Size="{mide}" LfhSize="{30 + len(en_zip(nombre))}">' + "".join(f'<Block Hash="{h}" Size="{len(b)}"/>' for h, b in bloques) + "</File>")
    mapa.append("</BlockMap>")
    entradas = [*con_manifiesto, _uno("AppxBlockMap.xml", "".join(mapa).encode()), _uno("[Content_Types].xml", tipos([n for n, *_ in con_manifiesto]))]
    centro = []
    with open(a, "wb") as f:
        for nombre, crc, mide, bloques in entradas:
            suyo = nombre.encode() if nombre == "[Content_Types].xml" else en_zip(nombre)
            largo = sum(len(b) for _, b in bloques) + len(FIN)
            donde = f.tell()
            if max(donde, mide, largo) >= 1 << 32:
                raise SystemExit("pasa de 4 GB: hay que sumarle zip64")
            comun = struct.pack("<HHHHHIIIHH", 20, 0x800, 8, *FECHA, crc, largo, mide, len(suyo), 0)
            f.write(b"PK\3\4" + comun + suyo)
            for _, b in bloques:
                f.write(b)
            f.write(FIN)
            centro.append(b"PK\1\2" + struct.pack("<H", 20) + comun + struct.pack("<HHHII", 0, 0, 0, 0, donde) + suyo)
        donde = f.tell()
        f.write(b"".join(centro))
        f.write(b"PK\5\6" + struct.pack("<HHHHIIH", 0, 0, len(centro), len(centro), f.tell() - donde, donde, 0))


def en_zip(nombre):
    return urllib.parse.quote(nombre, safe="/!$&'()*+,;=@-._~").encode()


def tipos(nombres):
    de = {"xml": "text/xml", "txt": "text/plain", "png": "image/png", "exe": "application/x-msdownload", "dll": "application/x-msdownload"}
    por_letra = sorted({n.rsplit(".", 1)[1].lower() for n in nombres if "." in n.rsplit("/", 1)[-1]})
    renglones = [f'<Default Extension={quoteattr(e)} ContentType="{de.get(e, "application/octet-stream")}"/>' for e in por_letra]
    renglones += [f'<Override PartName={quoteattr("/" + en_zip(n).decode())} ContentType="application/octet-stream"/>' for n in nombres if "." not in n.rsplit("/", 1)[-1]]
    renglones += ['<Override PartName="/AppxManifest.xml" ContentType="application/vnd.ms-appx.manifest+xml"/>', '<Override PartName="/AppxBlockMap.xml" ContentType="application/vnd.ms-appx.blockmap+xml"/>']
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' + "".join(renglones) + "</Types>").encode()


def revisar(paquete, arbol):
    """Lo abre como lo haría otro: zip entero, cada archivo igual al de la carpeta, y cada bloque del mapa, leído solo, con su suma."""
    NS = "{http://schemas.microsoft.com/appx/2010/blockmap}"
    with zipfile.ZipFile(paquete) as z, open(paquete, "rb") as crudo:
        esta = {urllib.parse.unquote(i.filename): i for i in z.infolist()}
        mapa = {f.get("Name").replace("\\", "/"): f for f in ET.fromstring(z.read("AppxBlockMap.xml"))}
        ET.fromstring(z.read("AppxManifest.xml")), ET.fromstring(z.read("[Content_Types].xml"))
        carpeta = {f.relative_to(arbol).as_posix() for f in arbol.rglob("*") if f.is_file()}
        if set(mapa) != carpeta | {"AppxManifest.xml"} or set(esta) != set(mapa) | {"AppxBlockMap.xml", "[Content_Types].xml"}:
            return f"sobra o falta: {sorted(set(mapa) ^ carpeta)[:5]}"
        for nombre, f in mapa.items():
            donde = esta[nombre].header_offset + int(f.get("LfhSize"))
            original = open(arbol / nombre, "rb") if nombre in carpeta else None
            leido = 0
            for b in f.iter(NS + "Block"):
                crudo.seek(donde)
                datos = zlib.decompressobj(-15).decompress(crudo.read(int(b.get("Size"))))
                donde += int(b.get("Size"))
                leido += len(datos)
                if base64.b64encode(hashlib.sha256(datos).digest()).decode() != b.get("Hash") or original and original.read(len(datos)) != datos:
                    return f"{nombre}: un bloque no es el suyo"
            if leido != int(f.get("Size")) or leido != esta[nombre].file_size:
                return f"{nombre}: mide {leido}"
            if original:
                original.close()
        return z.testzip()
