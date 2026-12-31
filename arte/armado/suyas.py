"""Cómo se comporta, en una obra y al caer, cada franja del atlas de una etnia: de qué está hecha. La lista de franjas la da su datos.py, y con ella cómo envejece
cada una, que casi siempre alcanza para saberlo. Acá va sólo lo que con eso no alcanza: la que no dice nada, y la que envejece como una cosa y es otra.

No va en la tabla general (piezas.MATERIAL) porque los nombres se repiten: «lajas» es la pared de la pirámide maya y el piso de los vikingos. En una corrida hay
una sola etnia. Una franja nueva que no esté va como piedra y avisa. Sin nada de Blender. GPL-3.0-or-later. Parte de 7k-moderno.
"""
CLASES = {"piedra": "piedra", "revoque": "revoque", "madera": "madera", "paja": "teja", "teja": "teja", "tierra": "tierra"}      # la clase de datos.py -> el material


def _(**k):
    return {n: material for material, franjas in k.items() for n in franjas.split()}


COMO = {
    "china": _(madera="reja puertas tigre", planta="matas sauce flor", tela="pendon insignia fleco parche", piedra="loza losa ladrillo_gris tapial", metal="sable"),
    "egipcia": _(piedra="adobe gola friso papiro alfar", teja="azotea", tela="estera insignia", hueco="estanque", tierra="datiles", madera="tronco cesta"),
    "esqueleto": _(tela="insignia"),
    "griega": _(piedra="guarda ceramica arcilla losas marmol", tela="insignia"),
    "japonesa": _(madera="celosia papel tate estera", tierra="arrozal", tela="insignia nobori noren maku trenza sombrilla", planta="pinocha", metal="filo"),
    "maya": _(teja="palma", revoque="cenefa", tela="insignia manta petate pluma", tierra="mazorcas", piedra="arcilla lajas estuco mascaron friso greca cresta",
              madera="rostro labrada", metal="obsidiana pedernal"),
    "mogola": _(revoque="banda", tela="insignia alfombra dosel", piedra="celosia", planta="platano", madera="laca"),
    "persa": _(piedra="adobe azulejo pintado yeso vidriado", tela="insignia tapiz tapete", hueco="agua"),
    "vikinga": _(teja="cuero turba", tela="cuervo", madera="rodela broquel", metal="hojaza"),      # la turba es un techo: se corta y se cae
    "zulu": _(teja="hierba", madera="canas mimbre adarga cesto", tela="piel pinta insignia cordones", piedra="olla", tierra="grano", planta="follaje"),
}

# Paredes de palos o de cañas parados, dibujadas en una sola lámina: se cortan en tramos de arriba abajo. Enteras, una casa redonda se caería como un tambor
PALOS = {"maya": "varas", "zulu": "canas"}


def de_la_etnia(nombre, clases):
    """{franja: material} de una etnia. clases = {franja: cómo envejece}, que es atlas.CLASE. Las que no se sabe, quedan afuera."""
    r = {n: CLASES[c] for n, c in clases.items() if c in CLASES}
    r.update({n: m for n, m in COMO.get(nombre, {}).items() if n in clases})
    return r
