"""Compara la foto de la simulación con el minimapa del juego 2D, píxel por píxel. GPL-2.0-or-later.

Dibuja, sólo con lo que trae la foto (el JSON de `probar_sim volcar=`), lo mismo que MapMatrix::draw_map en sus tres
modos (el terreno, de quién es cada lugar, y liso) y los draw_dot() de edificios, pueblos, sitios y unidades. Si la foto se olvida de algo, lo pone en
otro lado o muestra algo que el 2D tapa, hay píxeles distintos. Lo usa "./sk probar puente".
Y con comparar_3d, lo que de verdad pinta el minimapa del 3D en cada modo, casillero por casillero: "./sk probar partida3d".
"""
import collections
import json

LADO = 200
NEGRO, AGUA, COLINA, TIERRA, SOMBRA, BLANCO = 0x00, 0x32, 0xBA, 0x9A, 0x90, 0x9F     # índices de la paleta
ARBOLES, FUEGO = 0xCB, 0xA1
TERRENO, REINOS, LISO = range(3)                 # los modos, en el orden de los globos
MODOS = ("el terreno", "los reinos", "el liso")
AMARILLOS = range(0xB4, 0xBB)                    # el recuadro de lo que se ve en la pantalla: cambia de tono
PARPADEO = (0xBC, 0xA0, 0xA4, 0xA8, 0xAC, 0xB0, 0xB4, 0xB8)     # por esquema de color; quien pelea parpadea


def fondo(foto, modo, baldosas=None):
    """El mapa sin nada encima. baldosas: las cuatro del terreno, TERA_S, _DG, _LG y _D, de 64 x 64."""
    cosas, vista, paso = (bytes.fromhex(foto[c]) for c in ("COSAS", "VISTA", "PASO"))
    if modo != LISO:
        suelo, de, fuego = (bytes.fromhex(foto[c]) for c in ("SUELO", "TERRITORIO", "FUEGO"))
        color = {r["recno"]: {("reino", r["color"])} for r in foto["reinos"]}

    def casillero(x, y):
        i = y * LADO + x
        if not vista[i]:
            return None
        if modo == TERRENO:
            if fuego[i]:
                return {FUEGO}
            if cosas[i] & 15 == 2:
                return {ARBOLES}
            alto = suelo[i] & 7
            # la baldosa va pegada a la pantalla, y el mapa empieza en 588, 56
            pinta = {baldosas[alto - 1][(y + 56 & 63) * 64 + (x + 588 & 63)]}
            if x and y:
                if not vista[i - LADO - 1]:       # el 2D mira igual lo que no se exploró, y la foto no lo cuenta
                    return pinta | {SOMBRA}
                if alto < suelo[i - LADO - 1] & 7:
                    return {SOMBRA}
            return pinta
        if paso[i] & 2:
            return {AGUA}
        if cosas[i] & 15 == 1:
            return {COLINA}
        if modo == REINOS:
            return {ARBOLES} if cosas[i] & 15 == 2 else color.get(de[i], {TIERRA})
        return {TIERRA}
    return [[casillero(x, y) for x in range(LADO)] for y in range(LADO)]


def dibujar(foto, modo=LISO, baldosas=None):
    """La lista de 200 filas con los colores posibles de cada píxel, como conjuntos de índices. None = negro fijo."""
    m = fondo(foto, modo, baldosas)
    liso, vivo = {0: BLANCO}, {0: set(range(0xBC, 0xC0))}
    for r in foto["reinos"]:
        liso[r["recno"]] = r["color"]
        vivo[r["recno"]] = set(range(PARPADEO[r["esquema"]], PARPADEO[r["esquema"]] + 4))

    def poner(x, y, color):
        # el original no pinta sobre lo negro, que es lo no explorado y también los sitios
        if 0 <= x < LADO and 0 <= y < LADO and m[y][x] is not None:
            m[y][x] = color

    def bloque(x1, y1, ancho, alto, reino, atacado):
        for y in range(alto):
            for x in range(ancho):
                poner(x1 + x, y1 + y, vivo[reino] if atacado else {("reino", liso[reino])} if reino else {BLANCO})
            poner(x1 + ancho, y1 + y + 1, {SOMBRA})
        for x in range(1, ancho + 1):
            poner(x1 + x, y1 + alto, {SOMBRA})

    for d in foto["edificios"]:
        ancho, alto = d["x2"] - d["x1"] + 1, d["y2"] - d["y1"] + 1
        if not d["reino"] and ancho == alto == 4:       # las guaridas se dibujan más chicas, para distinguirlas de un pueblo
            ancho = alto = 3
        bloque(d["x1"], d["y1"], ancho, alto, d["reino"], d["atacado"])
    for p in foto["pueblos"]:
        bloque(p["x1"], p["y1"], 4, 4, p["reino"], p["atacado"])
    for s in foto["sitios"]:
        for y in range(s["y"] - 1, s["y"] + 2):
            for x in range(s["x"] - 1, s["x"] + 2):
                if 0 <= x < LADO and 0 <= y < LADO:
                    m[y][x] = None
    for u in foto["unidades"]:
        color = vivo[u["reino"]] if u["accion"] == 5 else {("reino", liso[u["reino"]])} if u["reino"] else {BLANCO}
        lado = (0, 1) if u["movil"] == ord("L") else (-1, 0, 1)
        fila = u["y"] // 32
        if fila == 143:         # UnitArray::draw_dot compara la fila de la pantalla (56 + 143) con la última del mapa (199)
            fila = 142
        for dy in lado:
            for dx in lado:
                poner(u["x"] // 32 + dx, fila + dy, color)
    return m


# Lo que dice comprobar3d.gd que se ve en cada casillero del minimapa del 3D
NADA_3D, AGUA_3D, OSCURO_3D, CLARO_3D, MESETA_3D, COLINA_3D, ARBOLES_3D, FUEGO_3D, DE_NADIE_3D, REINO_3D = range(10)


def comparar_3d(ruta_foto):
    """Qué pinta el minimapa del 3D en cada modo, contra el fondo del 2D (que antes se comparó con su pantalla), y los lugares de los puntos.
    En el terreno el 3D marca además las colinas, que en el 2D se notan por la sombra del escalón."""
    foto = json.loads(ruta_foto.read_text())
    suelo, cosas = (bytes.fromhex(foto[c]) for c in ("SUELO", "COSAS"))
    de = bytes.fromhex(foto["TERRITORIO"])
    colores = {r["recno"] for r in foto["reinos"]}
    mal, cuenta = [], {}
    for modo in range(3):
        hay = bytes.fromhex(foto["PINTADO"][modo])
        base = fondo(foto, modo, [[-k] * 4096 for k in range(1, 5)])
        for i in range(LADO * LADO):
            c = base[i // LADO][i % LADO]
            if c is None:
                quiso = {NADA_3D}
            elif c == {FUEGO}:
                quiso = {FUEGO_3D}
            elif c == {ARBOLES}:
                quiso = {ARBOLES_3D}
            elif c == {COLINA}:
                quiso = {COLINA_3D}
            elif c == {AGUA}:
                quiso = {AGUA_3D}
            elif modo == TERRENO:
                quiso = {suelo[i] & 7} if cosas[i] & 15 != 1 else {COLINA_3D}
            else:
                quiso = {REINO_3D + de[i]} if modo == REINOS and de[i] in colores else {DE_NADIE_3D}
            cuenta[hay[i]] = cuenta.get(hay[i], 0) + 1
            if hay[i] not in quiso:
                mal.append((MODOS[modo], i % LADO, i // LADO, hay[i], sorted(quiso)))
    puntos = []
    for d in foto["edificios"]:
        ancho, alto = d["x2"] - d["x1"] + 1, d["y2"] - d["y1"] + 1
        if not d["reino"] and ancho == alto == 4:
            ancho = alto = 3
        puntos.append((d["x1"], d["y1"], ancho, alto))
    puntos += [(p["x1"], p["y1"], 4, 4) for p in foto["pueblos"]]
    puntos += [(s["x"] - 1, s["y"] - 1, 3, 3) for s in foto["sitios"]]
    faltan = collections.Counter(puntos)
    faltan.subtract(collections.Counter(tuple(q) for q in foto["PUNTOS"]))
    mal += [("un punto", *q, n) for q, n in faltan.items() if n]
    return mal, cuenta


def comparar(ruta_foto, minimapa, paleta, modo=LISO, baldosas=None):
    """Devuelve (píxeles distintos, lo que hay para ver). `minimapa` es una imagen RGB de 200x200."""
    foto = json.loads(ruta_foto.read_text())
    rgb = [tuple(paleta[i * 3:i * 3 + 3]) for i in range(256)]
    amarillos = {rgb[i] for i in AMARILLOS}
    vista = bytes.fromhex(foto["VISTA"])
    distintos = []
    recuadro = 0
    for y, fila in enumerate(dibujar(foto, modo, baldosas)):
        for x, posibles in enumerate(fila):
            hay = minimapa.getpixel((x, y))
            quiso = {rgb[NEGRO]} if posibles is None else {
                rgb[c] if isinstance(c, int) else (c[1] >> 16, c[1] >> 8 & 255, c[1] & 255) for c in posibles}
            if hay in quiso:
                continue
            if hay in amarillos and recuadro < 66:      # 18x17 casilleros
                recuadro += 1
                continue
            # el 2D pinta de negro los 3x3 de un sitio aunque no se haya explorado, y se asoma sobre lo explorado de al
            # lado. La foto no cuenta que ahí hay algo
            if hay == rgb[NEGRO] and any(not vista[j * LADO + i] for j in range(max(y - 1, 0), min(y + 2, LADO))
                                         for i in range(max(x - 1, 0), min(x + 2, LADO))):
                continue
            distintos.append((x, y, hay, quiso))
    que = (f"{len(foto['unidades'])} unidades, {len(foto['edificios'])} edificios, {len(foto['pueblos'])} pueblos, "
           f"{sum(v > 0 for v in bytes.fromhex(foto['VISTA'])) * 100 // LADO ** 2} % explorado")
    return distintos, que
