"""Los persas: aqueménidas. Cara larga, nariz larga y aguileña, ojos grandes de párpado pesado, ceja negra, tupida y arqueada; piel trigueña; el pelo
negro, ondulado, hasta la nuca y sujeto con una vincha, y la barba enrulada en hileras, larga y cuadrada en el hombre hecho (relieves de Persépolis y su
lámina de 1997). GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
CARA = {"nose-hump-incr": .85, "nose-curve-convex": .45, "nose-scale-vert-incr": .45, "nose-scale-depth-incr": .50, "nose-point-down": .35, "nose-width3-decr": .15, "head-scale-horiz-decr": .35, "head-scale-vert-incr": .15,
        "eyebrows-trans-down": .15, **dos("eye-scale-incr", .35), **dos("eye-eyefold-down", .35)}
NEGRO = "#100c0a"
PERSONAS = [
    dict(nombre="persa_joven", origen=dict(caucasian=.88, asian=.06, african=.06), edad=.50, musculo=.66, peso=.47, asimetria=.35, mirada=(4, 0), gesto=dict(sonrisa=.15, cejas_arriba=.12),
         rasgos={**CARA, "head-oval": .5, "chin-width-decr": .15},
         piel="young_caucasian_male", tez="#8d6346", ojos="brown", iris="#40291a", pelo_color=NEGRO, cejas_forma=dict(grosor=1.45, arco=.95, interno=.0004), corto=dict(tipo="peinado"),
         peinado=dict(estilo="hacia_atras", largo=.035, alto=.014, tipo="ondas", filas_=((.0005, 17, .13), (.036, 11, .14), (.075, 8, .15)), nuca=8, ancho=.030), sombra_barba=dict(completa=.85, bigote=.85),
         bigote=dict(estilo="bigote", largo=.031, cae=.006, grueso=.0036, tipo="ondas"), barba_forma=dict(estilo="barba", largo=.003, centro=.012, alto=.009, tipo="rizo", n=16, tramos=4, filas=((.002, (3, 4)), (.013, (3, 4)), (.024, (0, 1, 2))), fondo=False),
         adornos=dict(estilo="vincha", z=1.614, baja=.012, color="#7d2433", alto=.0065)),
    dict(nombre="persa_adulto", origen=dict(caucasian=.88, asian=.06, african=.06), edad=.60, musculo=.72, peso=.55, asimetria=.4, mirada=(-3, 0), gesto=dict(cejas_abajo=.15),
         rasgos={**CARA, "head-rectangular": .5, "nose-volume-incr": .3, **dos("cheek-bones-incr", .25), **dos("eye-bag-incr", .2)},
         piel="middleage_caucasian_male", tez="#83593e", curtido=.25, ojeras=.35, ojos="brown", iris="#3a2618", pelo_color=NEGRO, cejas_forma=dict(grosor=1.75, arco=.75, interno=0, desigual=.0008), corto=dict(tipo="peinado"),
         peinado=dict(estilo="hacia_atras", largo=.050, alto=.016, tipo="ondas", filas_=((.0005, 16, .13), (.036, 10, .14), (.075, 7, .15)), nuca=8, ancho=.031), sombra_barba=dict(completa=.95, bigote=.95),
         bigote=dict(estilo="bigote", largo=.033, cae=.013, corto=.011, grueso=.0050, tipo="rizo"), barba_forma=dict(estilo="barba", largo=.045, centro=.080, alto=.016, tipo="rizo", recta=.75, n=13, filas=((0, (3, 4)), (.012, (0, 1, 2)), (.028, (0, 1, 2))), suelta=.06),
         adornos=dict(estilo="vincha", z=1.614, baja=.012, color="#a67c36", alto=.0075, aspero=.35, metal=True)),
    dict(nombre="persa_mayor", origen=dict(caucasian=.88, asian=.06, african=.06), edad=.80, musculo=.56, peso=.5, asimetria=.45, mirada=(3, 2), gesto=dict(cejas_pena=.28, sonrisa=.10),
         rasgos={**CARA, "nose-point-down": .50, "head-oval": .3, "mouth-laugh-lines-in": .3, **dos("cheek-volume-decr", .35), **dos("eye-bag-incr", .45), **dos("ear-lobe-incr", .4)},
         piel="old_caucasian_male", tez="#87604a", ojeras=.45, manchas=.50, relieve=1.4, ojos="brown", iris="#35241a", ojo_blanco=(.79, .73, .66), pelo_color="#1c1512", canas=.60, canas_barba=.46, cejas_forma=dict(grosor=1.55, arco=.7, interno=.0012, ralas=.2), corto=dict(tipo="peinado"),
         linea=dict(entradas=.006), peinado=dict(estilo="hacia_atras", largo=.045, alto=.013, tipo="ondas", filas_=((.0005, 16, .13), (.036, 10, .14), (.075, 7, .15)), nuca=8, ancho=.031), sombra_barba=dict(completa=.95, bigote=.95),
         bigote=dict(estilo="bigote", largo=.033, cae=.016, corto=.011, grueso=.0048, tipo="ondas"), barba_forma=dict(estilo="barba", largo=.040, centro=.068, alto=.014, tipo="rizo", recta=.45, n=13, filas=((0, (3, 4)), (.012, (3, 4)), (.028, (0, 1, 2))), suelta=.10),
         adornos=dict(estilo="vincha", z=1.614, baja=.012, color="#5a4a78", alto=.0065)),
]
