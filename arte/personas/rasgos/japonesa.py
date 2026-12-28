"""Los japoneses: época de los samuráis. Cara larga y ovalada, nariz más alta y angosta que la china, con un caballete leve, mandíbula fina, ojo rasgado
y más abierto, ceja recta, corta y tupida; piel marfil a trigueña. La coronilla afeitada (sakayaki) y el mechón untado, atado y doblado hacia adelante
(chonmage). Afeitados, o con barba corta de campaña. GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
CARA = {"head-scale-horiz-decr": .35, "nose-hump-incr": .40, "nose-width1-decr": .45, "nose-width2-decr": .45, "nose-scale-vert-incr": .35, "nose-scale-depth-incr": .20, "chin-height-incr": .30, "chin-width-decr": .25, "mouth-scale-horiz-decr": .15,
        **dos("cheek-bones-decr", .15), **dos("cheek-volume-decr", .25), **dos("eye-height2-incr", .35)}
NEGRO = "#120f0e"
NUDO = (0, .016, 1.646)
PEINADO = dict(estilo="costados", nudo=NUDO)
PERSONAS = [
    dict(nombre="japones_joven", origen=dict(asian=.90, caucasian=.10), edad=.49, musculo=.60, peso=.44, asimetria=.3, mirada=(4, 1), gesto=dict(cejas_arriba=.15, sonrisa=.08),
         rasgos={**CARA, "head-oval": .35},
         piel="young_asian_male", tez="#987158", rubor=.12, ojos="brown", iris="#43301f", pelo_color=NEGRO, cejas_forma=dict(grosor=1.25, arco=.15, alto=.0008, interno=.0006, fuerza=.85), labios=(.98, .88, .89),
         corto=dict(tipo="sakayaki"), peinado=PEINADO, adornos=dict(estilo="chonmage", nudo=NUDO)),
    dict(nombre="japones_adulto", origen=dict(asian=.88, caucasian=.12), edad=.60, musculo=.74, peso=.48, asimetria=.4, mirada=(-3, 0), gesto=dict(cejas_abajo=.22, labios_apretados=.3),
         rasgos={**CARA, "head-rectangular": .35, "chin-width-decr": 0, "chin-width-incr": .1, "nose-hump-incr": .55, **dos("eye-bag-incr", .15)},
         piel="middleage_asian_male", tez="#946c55", curtido=.25, ojeras=.25, ojos="brown", iris="#43301f", ojo_blanco=(.82, .78, .73), pelo_color=NEGRO, cejas_forma=dict(grosor=1.55, arco=.05, interno=0, desigual=.0008), labios=(.94, .85, .86),
         sombra_barba=dict(completa=.40, bigote=.50, perilla=.56), corto=dict(tipo="sakayaki"), peinado=PEINADO, adornos=dict(estilo="chonmage", nudo=NUDO)),
    dict(nombre="japones_mayor", origen=dict(asian=.90, caucasian=.10), edad=.80, musculo=.52, peso=.42, asimetria=.45, mirada=(3, 3), gesto=dict(cejas_pena=.2, parpado=.10, labios_apretados=.15),
         rasgos={**CARA, "nose-point-down": .3, "mouth-laugh-lines-in": .35, **dos("cheek-volume-decr", .55), **dos("eye-bag-incr", .40), **dos("ear-scale-incr", .25)},
         piel="old_asian_male", tez="#946a52", ojeras=.35, manchas=.40, relieve=1.4, ojos="brown", iris="#4a3526", ojo_blanco=(.78, .73, .67), pelo_color="#1c1815", canas=.60, cejas_forma=dict(grosor=1.35, arco=.2, interno=.0010, ralas=.4, cola=.001),
         sombra_barba=dict(completa=.36, bigote=.45, perilla=.42), corto=dict(tipo="sakayaki"), peinado=PEINADO, adornos=dict(estilo="chonmage", nudo=NUDO, ancho=.0092)),
]
