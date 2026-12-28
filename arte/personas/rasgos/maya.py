"""Los mayas: del Petén y Yucatán, época clásica. Piel cobriza, nariz grande y aguileña que sigue la línea de la frente, frente echada hacia atrás, pómulos
anchos, ojos almendrados, labios llenos, afeitados. El pelo es el de la lámina y el ícono de 1997: negro, lacio y cortado derecho a la altura de la mandíbula, con la
frente despejada para la vincha, y orejeras de jade por encima. (Antes llevaban la cola alta de los murales de Bonampak; se cambió por
que mande la miniatura. La cola sigue en peinados.cola.) GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
CARA = {"nose-hump-incr": .60, "nose-scale-depth-incr": .50, "nose-scale-vert-incr": .15, "nose-greek-incr": .5, "nose-point-down": .15, "nose-width2-incr": .2, "nose-width3-incr": .2, "forehead-trans-backward": .55, **dos("ear-wing-decr", .6),
        "mouth-lowerlip-volume-incr": .35, "mouth-upperlip-volume-incr": .3, **dos("eye-corner2-up", .15), **dos("cheek-bones-incr", .4)}
NEGRO = "#130e0c"
MELENA = dict(estilo="melena")
# el torso y las piernas van descubiertos, y el de la lámina es macizo
FUERTE = {**dos("upperarm-muscle-incr", .9), **dos("upperarm-shoulder-muscle-incr", .9), **dos("lowerarm-muscle-incr", .7), **dos("upperleg-muscle-incr", .7), **dos("lowerleg-muscle-incr", .6),
          "torso-muscle-pectoral-incr": .8, "torso-muscle-dorsi-incr": .7, "torso-vshape-incr": .5, "stomach-tone-incr": .8, "neck-scale-horiz-incr": .3}
PERSONAS = [
    dict(nombre="maya_joven", origen=dict(asian=.62, caucasian=.23, african=.15), edad=.53, musculo=1.0, peso=.58, asimetria=.3, mirada=(-3, 0), gesto=dict(sonrisa=.28, cejas_arriba=.15),
         rasgos={**CARA, **FUERTE, "head-oval": .4, "chin-width-incr": .3, **dos("cheek-volume-decr", .15)},
         piel="young_asian_male", tez="#82553d", linea=dict(entradas=-.010, frente=-.004), ojos="brown", iris="#3d281a", ojo_blanco=(.83, .78, .72), pelo_color=NEGRO, cejas_forma=dict(grosor=1.0, arco=.45, interno=.0008, fuerza=.85), labios=(.92, .80, .80), corto=dict(tipo="peinado"),
         peinado=MELENA, adornos=[dict(estilo="orejeras", radio=.0200, color="#2f8a63", afuera=.018), dict(estilo="colgantes")]),
    dict(nombre="maya_adulto", origen=dict(asian=.60, caucasian=.25, african=.15), edad=.60, musculo=.80, peso=.52, asimetria=.4, mirada=(4, 0), gesto=dict(cejas_abajo=.18, labios_apretados=.1),
         rasgos={**CARA, "nose-hump-incr": .9, "nose-volume-incr": .35, "head-square": .35, "chin-width-incr": .35, **dos("cheek-bones-incr", .55), **dos("eye-bag-incr", .15)},
         piel="middleage_asian_male", tez="#724933", curtido=.35, ojeras=.2, ojos="brown", iris="#3a2518", ojo_blanco=(.80, .74, .67), pelo_color=NEGRO, cejas_forma=dict(grosor=1.1, arco=.45, interno=.0002, desigual=.001), labios=(.92, .80, .80), corto=dict(tipo="peinado"),
         linea=dict(entradas=.003), peinado=dict(MELENA, corte=1.505, atras=1.490), adornos=[dict(estilo="orejeras", radio=.0130, afuera=.015)]),
    dict(nombre="maya_mayor", origen=dict(asian=.60, caucasian=.25, african=.15), edad=.78, musculo=.58, peso=.48, asimetria=.45, mirada=(-2, 3), gesto=dict(cejas_pena=.3, parpado=.12, comisuras_abajo=.12),
         rasgos={**CARA, "nose-point-down": .35, "head-rectangular": .3, "mouth-laugh-lines-in": .3, **dos("cheek-bones-incr", .5), **dos("cheek-volume-decr", .45), **dos("eye-bag-incr", .4), **dos("ear-lobe-incr", .4)},
         piel="old_asian_male", tez="#79513d", curtido=.35, ojeras=.35, manchas=.45, relieve=1.5, ojos="brown", iris="#3f2b1d", ojo_blanco=(.76, .69, .61), pelo_color=NEGRO, canas=.38, cejas_forma=dict(grosor=.95, arco=.7, interno=.0016, ralas=.4), labios=(.92, .82, .82),
         corto=dict(tipo="peinado"), linea=dict(entradas=-.004), peinado=dict(MELENA, corte=1.492, alto=.010), adornos=[dict(estilo="orejeras", radio=.0145, color="#3d6f63", afuera=.015)]),
]
