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
