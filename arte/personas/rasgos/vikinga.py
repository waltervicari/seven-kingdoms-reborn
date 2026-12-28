"""Los vikingos: escandinavos, siglos IX a XI. Cara ancha y cuadrada, arco de la ceja pesado con los ojos hundidos, nariz corta y ancha, mandíbula fuerte;
piel muy clara, rojiza al sol y con pecas, ojos claros; el pelo rubio, colorado o castaño claro, largo, peinado hacia atrás y con trenzas, y la barba
entera, cuidada (peines en las tumbas). GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
CARA = {"head-scale-horiz-incr": .35, "eyebrows-trans-down": .35, "eyebrows-trans-forward": .55, "nose-scale-vert-decr": .20, "nose-width2-incr": .30, "nose-width1-incr": .25, "chin-width-incr": .50, "chin-bones-incr": .35, **dos("cheek-bones-incr", .40)}
PERSONAS = [
    dict(nombre="vikingo_joven", origen=dict(caucasian=1), edad=.50, musculo=.75, peso=.5, asimetria=.35, mirada=(5, 0), gesto=dict(sonrisa=.24, cejas_arriba=.10),
         rasgos={**CARA, "head-square": .40, "nose-point-up": .35},
         piel="toigo_light_skin_male_freckles", tez="#a87762", rubor=.35, pecas=.55, curtido=.12, ojos="blue", iris="#59676b", pelo_color="#77572f", cejas_forma=dict(grosor=1.1, fuerza=.65, arco=.35, interno=.0008, color="#5f4527"),
         corto=dict(tipo="peinado"), peinado=dict(estilo="hacia_atras", largo=.085, alto=.009, filas_=((.0005, 17, .13), (.038, 11, .14), (.080, 7, .15)), nuca=8, ancho=.031), sombra_barba=dict(completa=.62, bigote=.62), barba_color="#6f4c25",
         bigote=dict(estilo="bigote", largo=.031, cae=.004, grueso=.0030), barba_forma=dict(estilo="barba", tipo="ondas", suelta=.35, largo=.003, centro=.011, alto=.0065, n=18, filas=((.003, (5, 3, 4)), (.011, (3, 4)), (.020, (0, 1, 2)), (.030, (0, 1, 2))), tramos=3, fondo=False)),
    dict(nombre="vikingo_adulto", origen=dict(caucasian=1), edad=.60, musculo=.85, peso=.56, asimetria=.45, mirada=(-4, 0), gesto=dict(cejas_abajo=.25, entrecierra=.2),
         rasgos={**CARA, "head-square": .65, "nose-hump-incr": .30, "nose-volume-incr": .35, "chin-prominent-incr": .3, **dos("eye-bag-incr", .15)},
         piel="middleage_caucasian_male", tez="#9d6d58", rubor=.45, pecas=.35, curtido=.40, ojeras=.25, ojos="grey", iris="#566561", pelo_color="#4a2a18", cejas_forma=dict(grosor=1.35, arco=.3, interno=0, desigual=.001),
         corto=dict(tipo="peinado"), peinado=[dict(estilo="hacia_atras", largo=.11, alto=.010, filas_=((.0005, 15, .13), (.040, 9, .14), (.085, 5, .14)), nuca=7, ancho=.032), dict(estilo="trenzas", largo=.15, ancho=.0088)],
         sombra_barba=dict(completa=.92, bigote=.92), barba_color="#50291a", bigote=dict(estilo="bigote", largo=.033, cae=.022, corto=.011, grueso=.0050, tipo="ondas"),
         barba_forma=dict(estilo="barba", largo=.018, centro=.080, alto=.012, tipo="ondas", angosta=.30, n=9, tramos=4, filas=((0, (5, 3)), (.012, (3, 4)), (.026, (0, 1, 2))))),
    dict(nombre="vikingo_mayor", origen=dict(caucasian=1), edad=.80, musculo=.70, peso=.58, asimetria=.5, mirada=(3, 2), gesto=dict(sonrisa=.15, entrecierra=.25, cejas_pena=.15),
         rasgos={**CARA, "head-square": .35, "nose-volume-incr": .55, "nose-hump-incr": .30, "mouth-laugh-lines-in": .3, **dos("cheek-volume-decr", .2), **dos("eye-bag-incr", .4), **dos("ear-scale-incr", .3)},
         piel="old_caucasian_male", tez="#9e6f5b", rubor=.55, curtido=.35, ojeras=.35, manchas=.55, relieve=1.4, ojos="blue", iris="#616c70", ojo_blanco=(.80, .75, .70), pelo_color="#6f5a42", canas=.60, canas_barba=.46, cejas_forma=dict(grosor=1.5, arco=.35, interno=.0008, ralas=.3, cola=.001),
         corto=dict(tipo="peinado", fuerza_pelo=.8), linea=dict(entradas=.016, frente=.012), peinado=dict(estilo="hacia_atras", largo=.10, alto=.0075, filas_=((.0005, 17, .13), (.036, 11, .14), (.075, 8, .15)), nuca=8, ancho=.030), sombra_barba=dict(completa=.90, bigote=.90),
         bigote=dict(estilo="bigote", largo=.033, cae=.026, corto=.011, grueso=.0050, tipo="ondas"), barba_forma=dict(estilo="barba", largo=.040, centro=.090, alto=.013, tipo="ondas", angosta=.25, n=12, filas=((0, (5, 3)), (.012, (3, 4)), (.026, (0, 1, 2))))),
]
