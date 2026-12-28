"""Los mogoles del juego son los de la India (Mughul, siglos XVI y XVII; su archivo se llama INDIAN), no los de Mongolia. Norte de la India, con sangre persa y
del Asia Central: cara más redonda y llena que la persa, piel morena cálida, ojos muy grandes con la piel oscura alrededor, nariz recta de punta redonda,
labios llenos y oscuros; el pelo negro, corto a la nuca, con patilla; el bigote recortado sobre el labio y la barba corta y pareja (miniaturas de la corte y
su lámina de 1997). Siempre con turbante, que es ropa. GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
CARA = {**dos("eye-scale-incr", .50), **dos("eye-bag-incr", .20), **dos("eye-eyefold-down", .30), "head-round": .30, "nose-hump-decr": .10, "nose-point-width-incr": .30, "nose-width3-incr": .25, "nose-volume-incr": .20, "mouth-lowerlip-volume-incr": .40,
        "mouth-upperlip-volume-incr": .20, "chin-height-decr": .15, **dos("cheek-volume-incr", .25)}
NEGRO = "#0f0c0b"
PEINADO = dict(estilo="hacia_atras", largo=.012, alto=.009, filas_=((.0005, 19, .13), (.036, 12, .13), (.075, 8, .13)), nuca=8, ancho=.028)
PERSONAS = [
    dict(nombre="mogol_joven", origen=dict(caucasian=.76, asian=.10, african=.14), edad=.50, musculo=.62, peso=.48, asimetria=.3, mirada=(-4, 1), gesto=dict(sonrisa=.22, cejas_arriba=.12),
         rasgos={**CARA, "head-oval": .3},
         piel="young_caucasian_male2", tez="#774f39", ojeras=.30, ojos="brown", iris="#38241a", ojo_blanco=(.84, .79, .73), pelo_color=NEGRO, cejas_forma=dict(grosor=1.25, arco=.95, interno=.0010), labios=(.92, .74, .76),
         corto=dict(tipo="peinado"), linea=dict(patilla=.018), peinado=PEINADO, sombra_barba=dict(bigote=.80, completa=.22),
         bigote=dict(estilo="bigote", largo=.029, cae=.001, corto=.008, grueso=.0030, peina=.8)),
    dict(nombre="mogol_adulto", origen=dict(caucasian=.76, asian=.10, african=.14), edad=.60, musculo=.72, peso=.58, asimetria=.4, mirada=(3, 0), gesto=dict(sonrisa=.18, entrecierra=.12),
         rasgos={**CARA, "nose-volume-incr": .35, "chin-width-incr": .2, **dos("eye-bag-incr", .30)},
         piel="middleage_caucasian_male", tez="#6b4631", ojeras=.45, curtido=.15, ojos="brown", iris="#372318", ojo_blanco=(.82, .76, .70), pelo_color=NEGRO, cejas_forma=dict(grosor=1.55, arco=.7, interno=.0004, desigual=.0008), labios=(.92, .74, .76),
         corto=dict(tipo="peinado"), linea=dict(patilla=.018), peinado=PEINADO, sombra_barba=dict(completa=.90, bigote=.92),
         bigote=dict(estilo="bigote", largo=.032, cae=.004, corto=.009, grueso=.0040, peina=1.1), barba_forma=dict(estilo="barba", largo=.002, centro=.010, alto=.008, n=19, tramos=4, filas=((.002, (3, 4)), (.011, (0, 1, 2)), (.021, (0, 1, 2)), (.031, (0, 1, 2))), suelta=.08, fondo=False)),
    dict(nombre="mogol_mayor", origen=dict(caucasian=.76, asian=.10, african=.14), edad=.80, musculo=.55, peso=.58, asimetria=.45, mirada=(-3, 2), gesto=dict(cejas_pena=.25, sonrisa=.18),
         rasgos={**CARA, "nose-volume-incr": .40, "nose-point-down": .2, "head-fat-incr": .20, "mouth-laugh-lines-in": .3, **dos("eye-bag-incr", .45), **dos("ear-lobe-incr", .4)},
         piel="old_caucasian_male", tez="#724d39", ojeras=.55, manchas=.35, relieve=1.4, ojos="brown", iris="#30201a", ojo_blanco=(.78, .72, .65), pelo_color="#1a1513", canas=.55, cejas_forma=dict(grosor=1.45, arco=.7, interno=.0014, ralas=.2), labios=(.92, .78, .80),
         corto=dict(tipo="peinado"), linea=dict(entradas=.010, patilla=.018), peinado=dict(PEINADO, alto=.0075), sombra_barba=dict(completa=.92, bigote=.92),
         bigote=dict(estilo="bigote", largo=.032, cae=.010, corto=.010, grueso=.0045), barba_forma=dict(estilo="barba", largo=.014, centro=.036, alto=.012, n=14, filas=((0, (3, 4)), (.012, (3, 4)), (.026, (0, 1, 2))), suelta=.10)),
]
