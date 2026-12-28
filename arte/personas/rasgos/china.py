"""Los chinos: han del norte. Cara ancha y de pómulos anchos, puente de la nariz bajo y punta redonda, párpado liso, labios medianos; la piel va del beige
claro del que trabaja adentro al tostado del que trabaja al sol. El pelo negro y lacio, largo, atado en un rodete arriba de la cabeza (los soldados de
terracota). El joven, que es el soldado, con el bigote corto y la cara afilada de la lámina de 1997; el hombre, con la barba rala de unos días; el mayor,
barba corta y canosa, cuidada. GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
# el origen asiático de MakeHuman ya trae el párpado liso y el pliegue: con más, el ojo queda en una raya
CARA = {**dos("eye-corner2-up", .10), "nose-scale-depth-decr": .30, "nose-hump-decr": .25, "nose-point-width-incr": .25, "nose-width2-incr": .25, "head-scale-horiz-incr": .25, **dos("cheek-bones-incr", .45)}
NEGRO = "#17120f"
PERSONAS = [
    dict(nombre="chino_joven", origen=dict(asian=1), edad=.55, musculo=.70, peso=.46, asimetria=.35, mirada=(-4, 1), gesto=dict(cejas_abajo=.16, labios_apretados=.12),
         rasgos={**CARA, "head-oval": .35, "head-scale-vert-incr": .2, "chin-width-incr": .25, "chin-prominent-incr": .3, "chin-bones-incr": .2, "nose-scale-vert-incr": .15, **dos("cheek-bones-incr", .65), **dos("cheek-volume-decr", .35), **dos("eye-height2-incr", .25)},
         piel="young_asian_male", tez="#9d7257", ojos="brown", iris="#46301f", pelo_color=NEGRO, cejas_forma=dict(grosor=.95, arco=.45, interno=.0012, fuerza=.8), labios=(.97, .87, .88), rubor=.15,
         corto=dict(tipo="peinado"), peinado=dict(estilo="recogido", nudo=(0, -.012, 1.665)), sombra_barba=dict(bigote=.86, perilla=.10, completa=.10),
         adornos=[dict(estilo="rodete", donde=(0, -.012, 1.665), cinta="#7a231b", inclina=(0, .2, 1))]),
    dict(nombre="chino_adulto", origen=dict(asian=1), edad=.60, musculo=.72, peso=.50, asimetria=.45, mirada=(3, 0), gesto=dict(entrecierra=.12, cejas_pena=.18, sonrisa=.06),
         rasgos={**CARA, "head-square": .55, "nose-scale-vert-incr": .2, "nose-width3-incr": .30, "chin-width-incr": .45, "chin-bones-incr": .3, **dos("eye-height2-incr", .25), **dos("cheek-bones-incr", .65), **dos("cheek-volume-decr", .25), **dos("eye-bag-incr", .15)},
         piel="middleage_asian_male", tez="#8d6550", curtido=.55, ojeras=.25, ojos="brown", iris="#432d1f", ojo_blanco=(.82, .77, .71), pelo_color=NEGRO, cejas_forma=dict(grosor=1.15, arco=.45, interno=.0006, desigual=-.001), labios=(.92, .84, .85),
         sombra_barba=dict(bigote=.52, perilla=.50, completa=.36), corto=dict(tipo="peinado"), linea=dict(entradas=.004), peinado=dict(estilo="recogido", nudo=(.012, -.006, 1.665)),
         adornos=[dict(estilo="rodete", donde=(.012, -.006, 1.665), cinta="#2f4a3a", inclina=(.20, .2, 1), aguja="#c9b98a")]),
    dict(nombre="chino_mayor", origen=dict(asian=1), edad=.80, musculo=.5, peso=.46, asimetria=.5, mirada=(-2, 3), gesto=dict(sonrisa=.18, cejas_pena=.30, parpado=.10),
         rasgos={**CARA, "head-rectangular": .25, "nose-point-down": .2, "nose-volume-incr": .25, "mouth-laugh-lines-in": .4, **dos("cheek-bones-incr", .55), **dos("cheek-volume-decr", .45), **dos("eye-bag-incr", .45), **dos("ear-lobe-incr", .5)},
         piel="old_asian_male", tez="#8f674e", curtido=.20, ojeras=.40, manchas=.40, relieve=1.5, ojos="brown", iris="#4a3526", ojo_blanco=(.78, .72, .66), pelo_color="#211b18", canas=.62,
         cejas_forma=dict(grosor=1.0, arco=.7, interno=.0016, ralas=.6, cola=.0015), sombra_barba=dict(bigote=.62, perilla=.75, completa=.35),
         corto=dict(tipo="peinado", fuerza_pelo=.85), linea=dict(entradas=.012, frente=.008), peinado=dict(estilo="recogido", nudo=(0, 0, 1.664), alto=.0045),
         adornos=[dict(estilo="rodete", donde=(0, 0, 1.664), radios=(.0215, .0205, .0180), sube=.011, cinta="#1f2a3a", aguja="#8a6a3a")],
         bigote=dict(estilo="bigote", largo=.028, cae=.002, corto=.009, grueso=.0030, peina=.5),
         barba_forma=dict(estilo="barba", desde=-.62, hasta=.62, largo=.005, centro=.024, alto=.009, n=18, filas=((.003, (3, 4)), (.010, (0, 3, 4)), (.018, (0, 1, 3))), suelta=.18, tramos=4, fondo=False)),
]
