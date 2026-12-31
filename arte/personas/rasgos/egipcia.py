"""Los egipcios: época faraónica. Cara fina, cráneo alargado hacia atrás, ojos almendrados delineados con kohl, nariz recta de aletas medianas, labios
llenos; piel morena; la cabeza afeitada, por limpieza, o con peluca de trencitas; la cara afeitada, y a lo sumo una barbita en el mentón (pinturas de
Tebas). GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
CARA = {**dos("eye-scale-incr", .30), **dos("eye-corner2-up", .20), "mouth-lowerlip-volume-incr": .30, "mouth-upperlip-volume-incr": .25, "nose-greek-incr": .25, "nose-width3-incr": .25, "head-back-scale-depth-incr": .30, "head-scale-horiz-decr": .25,
        **dos("cheek-bones-incr", .35)}
PERSONAS = [
    dict(nombre="egipcio_joven", origen=dict(caucasian=.45, african=.48, asian=.07), edad=.49, musculo=.66, peso=.44, asimetria=.3, mirada=(-4, 0), gesto=dict(sonrisa=.20, cejas_arriba=.12),
         rasgos={**CARA, "head-oval": .6, "chin-width-decr": .25},
         piel="young_caucasian_male2", tez="#77543d", ojos="brown", iris="#38251a", ojo_blanco=(.84, .79, .73), pelo_color="#14100e", cejas_forma=dict(grosor=1.0, arco=.9, interno=.0010, fuerza=.9), delineado=.92, labios=(1.0, .82, .80), sombra_barba=dict(bigote=.10),
         corto=dict(tipo="rapado", fuerza=.50)),
    dict(nombre="egipcio_adulto", origen=dict(caucasian=.45, african=.48, asian=.07), edad=.60, musculo=.74, peso=.5, asimetria=.4, mirada=(3, 0), gesto=dict(cejas_abajo=.10, labios_apretados=.15),
         rasgos={**CARA, "head-rectangular": .3, "nose-volume-incr": .25, "chin-prominent-incr": .3, **dos("cheek-volume-decr", .15), **dos("eye-bag-incr", .1)},
         piel="middleage_caucasian_male", tez="#6d4b36", curtido=.15, ojeras=.15, ojos="brown", iris="#372419", ojo_blanco=(.82, .76, .70), pelo_color="#211813", cejas_forma=dict(grosor=1.2, arco=.7, interno=.0004, fuerza=.95), delineado=.85, labios=(1.0, .82, .80),
         sombra_barba=dict(completa=.18, bigote=.2), corto=dict(tipo="peinado"), peinado=dict(estilo="peluca")),
    dict(nombre="egipcio_mayor", origen=dict(caucasian=.45, african=.48, asian=.07), edad=.80, musculo=.58, peso=.52, asimetria=.45, mirada=(-3, 2), gesto=dict(cejas_pena=.25, sonrisa=.15),
         rasgos={**CARA, "head-oval": .3, "nose-volume-incr": .35, "nose-hump-incr": .2, "mouth-laugh-lines-in": .3, **dos("cheek-volume-decr", .25), **dos("eye-bag-incr", .4), **dos("ear-lobe-incr", .4)},
         piel="old_caucasian_male", tez="#70503c", ojeras=.30, manchas=.45, relieve=1.4, ojos="brown", iris="#30201a", ojo_blanco=(.77, .71, .64), pelo_color="#1a1512", canas=.55, cejas_forma=dict(grosor=1.0, arco=.8, interno=.0014, fuerza=.9, ralas=.3), delineado=.70, labios=(1.0, .84, .82),
         corto=dict(tipo="rapado", fuerza=.60), linea=dict(entradas=.012, frente=.010), sombra_barba=dict(perilla=.60, completa=.22, bigote=.2),
         barba_forma=dict(estilo="barba", desde=-.16, hasta=.16, largo=.018, centro=.026, alto=.007, n=62, angosta=.15, canas=.50, filas=((.010, (3, 4)), (.018, (0, 1, 2))), tramos=4, ancho=.012, fondo=False)),
]

# El rey no es de los tres: siempre un hombre de 45 a 55 años, de cara ancha y firme, con los surcos de la boca y la frente marcados. Son tres, parientes, porque cada malla lleva tres caras.
_FIRME = {**dos("eye-scale-incr", .06), **dos("eye-corner2-up", .15), "mouth-lowerlip-volume-incr": .15, "mouth-upperlip-volume-incr": .10, "mouth-laugh-lines-in": .65, "nose-greek-incr": .25, "nose-width3-incr": .35, "nose-volume-incr": .40, "nose-hump-incr": .20,
          "head-back-scale-depth-incr": .30, "head-scale-horiz-incr": .20, "head-square": .35, "head-age-incr": .60, "chin-width-incr": .45, "chin-prominent-incr": .35, "chin-bones-incr": .30, "neck-scale-horiz-incr": .30, **dos("cheek-bones-incr", .45), **dos("cheek-inner-decr", .20),
          **dos("eye-bag-incr", .40), **dos("eye-eyefold-down", .30)}
_REY = dict(origen=dict(caucasian=.45, african=.48, asian=.07), musculo=.74, peso=.56, asimetria=.4, gesto=dict(cejas_abajo=.18, labios_apretados=.18), piel="middleage_caucasian_male", piel_mezcla={"old_caucasian_male": .75}, relieve=2.1, tez="#6d4b36",
            curtido=.30, ojeras=.42, manchas=.20, ojos="brown", iris="#33211a", ojo_blanco=(.80, .74, .67), pelo_color="#211813", canas=.35, delineado=.85, labios=(.98, .82, .80), sombra_barba=dict(completa=.22, bigote=.24), corto=dict(tipo="rapado", fuerza=.50))
REYES = [
    _REY | dict(nombre="rey_egipcio_46", edad=.69, mirada=(-3, 0), rasgos=_FIRME, cejas_forma=dict(grosor=1.45, arco=.55, interno=-.0004, fuerza=.95)),
    _REY | dict(nombre="rey_egipcio_50", edad=.72, mirada=(3, 0), rasgos={**_FIRME, "head-rectangular": .30, "nose-hump-incr": .35, "nose-volume-incr": .30}, cejas_forma=dict(grosor=1.35, arco=.65, interno=-.0002, fuerza=.92)),
    _REY | dict(nombre="rey_egipcio_55", edad=.75, mirada=(-2, 1), rasgos={**_FIRME, "head-fat-incr": .20, **dos("cheek-volume-incr", .15), **dos("ear-lobe-incr", .3)}, canas=.45, relieve=2.2, cejas_forma=dict(grosor=1.40, arco=.60, interno=.0, fuerza=.88, ralas=.15)),
]
