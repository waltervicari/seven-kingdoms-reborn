"""Los zulúes: nguni del sudeste de África. Piel marrón oscura, nariz ancha, labios llenos, pómulos altos. El pelo y la barba son los de su lámina, su ícono y su
dibujo del mapa de 1997, que mandan: trencitas hasta los hombros y barba corta alrededor de la boca. GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
TRENZAS = dict(corto=dict(tipo="peinado"), linea=dict(entradas=.002), peinado=dict(estilo="trenzado"))
# pelos cortos y muy rizados: del mentón a la comisura, y el bigote que se une con ellos
BARBA = dict(estilo="barba", desde=-.30, hasta=.30, largo=.001, centro=.005, alto=.0042, angosta=.2, n=34, filas=((.004, (5, 3)), (.011, (3, 4)), (.018, (3, 4))), tipo="rizo", ancho=.0110, tramos=3, suelta=.5, fondo=False)
PERSONAS = [
    dict(nombre="zulu_joven", origen=dict(african=1), edad=.49, musculo=.72, peso=.45, asimetria=.3, mirada=(4, 0), gesto=dict(sonrisa=.18, cejas_arriba=.15),
         rasgos={"head-oval": .6, "nose-width2-incr": .2, "chin-prominent-incr": .4, "mouth-lowerlip-volume-incr": .3, **dos("cheek-bones-incr", .4)},
         piel="young_african_male", tez="#573524", ojos="brown", iris="#22140d", ojo_blanco=(.82, .76, .70), pelo_color="#1c1613", cejas_forma=dict(grosor=1.0, fuerza=.8, interno=.0008, arco=.7), **TRENZAS, labios=(1.12, .95, .95), sombra_barba=dict(perilla=.62, bigote=.50, completa=.10)),
    dict(nombre="zulu_adulto", origen=dict(african=1), edad=.60, musculo=.85, peso=.52, asimetria=.45, mirada=(-4, 0), gesto=dict(cejas_abajo=.2, labios_apretados=.15),
         rasgos={"head-square": .4, "nose-width3-incr": .45, "nose-volume-incr": .25, "nose-scale-horiz-incr": .2, "chin-width-incr": .35, "chin-prominent-incr": .3, "mouth-scale-horiz-incr": .25, **dos("cheek-bones-incr", .6), **dos("eye-bag-incr", .15)},
         piel="mindfront_skin_male_african_middleage", cuerpo_de="young_african_male", tez="#472a1d", ojeras=.2, ojos="brown", iris="#22140d", ojo_blanco=(.78, .71, .63), pelo_color="#181310", cejas_forma=dict(grosor=1.15, arco=.5, fuerza=.85, desigual=.001), **TRENZAS,
         labios=(1.10, .92, .92), sombra_barba=dict(perilla=.98, bigote=.90, completa=.26), barba_forma=BARBA),
    dict(nombre="zulu_mayor", origen=dict(african=1), edad=.78, musculo=.62, peso=.5, asimetria=.4, mirada=(3, 2), gesto=dict(cejas_pena=.25, sonrisa=.10),
         rasgos={"head-rectangular": .3, "nose-width3-incr": .3, "nose-point-down": .2, "mouth-laugh-lines-in": .3, **dos("cheek-bones-incr", .7), **dos("cheek-volume-decr", .35), **dos("eye-bag-incr", .4), "forehead-nubian-incr": .3},
         piel="old_african_male", tez="#4d2e20", ojeras=.25, manchas=.25, relieve=1.1, ojos="brown", iris="#281a12", ojo_blanco=(.74, .66, .57), pelo_color="#14100e", canas=.34, cejas_forma=dict(grosor=1.0, arco=.8, fuerza=.8, interno=.0014, ralas=.4),
         **dict(TRENZAS, linea=dict(entradas=.010, frente=.006), peinado=dict(estilo="trenzado", largo=.130, costado=(8, 6, 5))), labios=(1.05, .95, .95), sombra_barba=dict(perilla=.95, bigote=.62, patilla=.35),
         barba_forma=dict(estilo="barba", desde=-.34, hasta=.34, largo=.001, centro=.007, alto=.0065, angosta=.25, canas=.40, n=44, filas=((.004, (3, 4)), (.010, (3, 4)), (.016, (0, 1)), (.022, (0, 1))), tipo="rizo", ancho=.0105, tramos=3, suelta=.5, fondo=False)),
]
