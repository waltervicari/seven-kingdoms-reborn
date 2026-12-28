"""Los normandos: del norte de Francia, siglo XI, franceses y descendientes de vikingos. Cara larga y angosta, nariz alta y con caballete, labio fino, piel
clara que se quema en el campo, ojos pardos, grises o verdosos, y el pelo castaño cortado en tazón con la nuca rapada. Todos afeitados, también los
viejos: así se los ve en el tapiz de Bayeux (el bigote es de los sajones), y los distingue de los vikingos. El tazón lo lleva sólo el joven, y desparejo: en
los tres, y con el borde derecho, parecían muñecos. GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
TAZON = dict(estilo="tazon", alto=.0110, desparejo=.0130)
CARA = {"head-scale-horiz-decr": .35, "chin-height-incr": .35, "nose-width1-decr": .4, "nose-width2-decr": .3, "nose-scale-vert-incr": .4, "mouth-upperlip-volume-decr": .3, **dos("cheek-bones-decr", .15)}
PERSONAS = [
    dict(nombre="normando_joven", origen=dict(caucasian=1), edad=.485, musculo=.60, peso=.44, asimetria=.35, mirada=(5, 1), gesto=dict(sonrisa=.22, cejas_arriba=.25),
         rasgos={**CARA, "head-oval": .5, "nose-hump-incr": .20, "nose-point-up": .15, "chin-width-decr": .3, **dos("ear-wing-incr", .3), **dos("eye-height2-incr", .15)},
         piel="young_caucasian_male", tez="#9f7259", rubor=.45, pecas=.15, ojos="green", iris="#4e5140", pelo_color="#4b3522", cejas_forma=dict(grosor=.95, fuerza=.72, interno=.0012, arco=.55),
         corto=dict(tipo="tazon", fuerza=.55), peinado=TAZON, sombra_barba=dict(completa=.10, bigote=.14)),
    dict(nombre="normando_adulto", origen=dict(caucasian=1), edad=.60, musculo=.72, peso=.46, asimetria=.45, mirada=(-3, 0), gesto=dict(labios_apretados=.35, cejas_abajo=.20, entrecierra=.25),
         rasgos={**CARA, "head-rectangular": .7, "nose-hump-incr": .85, "nose-scale-depth-incr": .4, "nose-point-down": .15, "chin-prominent-incr": .4, "chin-width-incr": .25, "chin-cleft-incr": .4, **dos("cheek-volume-decr", .45), **dos("eye-bag-incr", .2)},
         piel="middleage_caucasian_male", tez="#93664f", rubor=.35, curtido=.55, ojeras=.35, ojos="grey", iris="#4d5557", pelo_color="#33241a", cejas_forma=dict(grosor=1.15, arco=.35, interno=.0002, desigual=.0012),
         corto=dict(tipo="peinado"), linea=dict(entradas=.006), peinado=dict(estilo="hacia_atras", largo=.020, alto=.0125, tipo="ondas", filas_=((.0005, 17, .115), (.034, 12, .12), (.070, 8, .13)), nuca=8, ancho=.027, suelto=.22), sombra_barba=dict(completa=.42, bigote=.44)),
    dict(nombre="normando_mayor", origen=dict(caucasian=1), edad=.80, musculo=.5, peso=.60, asimetria=.5, mirada=(4, 2), gesto=dict(sonrisa=.38, entrecierra=.35, cejas_pena=.2),
         rasgos={**CARA, "head-scale-horiz-decr": .15, "head-rectangular": .3, "nose-hump-incr": .45, "nose-volume-incr": .45, "nose-point-down": .35, "head-fat-incr": .30, "neck-double-incr": .6, "mouth-laugh-lines-in": .4,
                 **dos("eye-bag-incr", .4), **dos("ear-scale-incr", .3), **dos("ear-lobe-incr", .4)},
         piel="old_caucasian_male", tez="#976b57", rubor=.65, curtido=.30, ojeras=.40, manchas=.55, relieve=1.5, ojos="brownlight", iris="#4a3a28", ojo_blanco=(.80, .75, .69), pelo_color="#57473a", canas=.62,
         cejas_forma=dict(grosor=1.2, arco=.5, interno=.0016, ralas=.5, cola=.001), corto=dict(tipo="peinado", fuerza_pelo=.8), linea=dict(entradas=.016), peinado=dict(estilo="hacia_atras", largo=.016, alto=.0080, tipo="ondas", filas_=((.0005, 16, .11), (.034, 11, .12), (.070, 7, .13)), nuca=8, ancho=.026, suelto=.25), sombra_barba=dict(completa=.38, bigote=.36)),
]
