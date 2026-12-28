"""Los griegos: época clásica. Cara ovalada, nariz recta que sigue la frente sin escalón, labio de arriba corto y boca llena, mentón redondo y firme, ojos
grandes; piel aceitunada clara; el pelo castaño oscuro, corto y rizado, con vincha; el joven afeitado y el hombre hecho con barba entera, corta y rizada
(vasos y retratos áticos). GPL-3.0-or-later."""
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
CARA = {"nose-greek-incr": .95, "nose-hump-decr": .45, "nose-width1-incr": .30, "nose-point-width-decr": .15, "mouth-scale-horiz-decr": .20, "mouth-lowerlip-volume-incr": .35, "mouth-upperlip-volume-incr": .20, "mouth-cupidsbow-incr": .35,
        "chin-prominent-incr": .30, "chin-height-decr": .20, "forehead-scale-vert-decr": .25, **dos("eye-scale-incr", .25)}
RIZOS = dict(tipo="rizos", alto=.008, celda=.0095, hondo=3.5)
PERSONAS = [
    dict(nombre="griego_joven", origen=dict(caucasian=1), edad=.49, musculo=.72, peso=.47, asimetria=.3, mirada=(-4, 0), gesto=dict(sonrisa=.15, cejas_arriba=.12),
         rasgos={**CARA, "head-oval": .6},
         piel="young_caucasian_male", tez="#966c50", ojos="brown", iris="#3f2c1c", pelo_color="#2f1f14", cejas_forma=dict(grosor=1.15, arco=.45, interno=.0006, fuerza=.85), corto=RIZOS, sombra_barba=dict(completa=.10, bigote=.16),
         peinado=dict(estilo="rizos"), adornos=dict(estilo="vincha", z=1.624, baja=.034, color="#8f2f24", alto=.0045)),
    dict(nombre="griego_adulto", origen=dict(caucasian=1), edad=.60, musculo=.78, peso=.54, asimetria=.4, mirada=(3, 0), gesto=dict(sonrisa=.24, cejas_pena=.12),
         rasgos={**CARA, "head-oval": .3, "nose-volume-incr": .25, "chin-width-incr": .25, **dos("eye-bag-incr", .15)},
         piel="middleage_caucasian_male", tez="#8d6346", curtido=.30, ojeras=.25, ojos="brown", iris="#453020", pelo_color="#20150f", cejas_forma=dict(grosor=1.45, arco=.4, interno=.0006, desigual=-.001), corto=RIZOS, linea=dict(entradas=.005),
         peinado=dict(estilo="rizos", n=80), sombra_barba=dict(completa=.90, bigote=.90), bigote=dict(estilo="bigote", largo=.031, cae=.006, grueso=.0040, tipo="ondas"),
         barba_forma=dict(estilo="barba", largo=.006, centro=.022, alto=.012, tipo="rizo", n=17, tramos=4, filas=((.002, (3, 4)), (.012, (3, 4)), (.022, (0, 1, 2)), (.032, (0, 1, 2))), fondo=False)),
    dict(nombre="griego_mayor", origen=dict(caucasian=1), edad=.80, musculo=.58, peso=.54, asimetria=.45, mirada=(-3, 2), gesto=dict(cejas_pena=.30, sonrisa=.12),
         rasgos={**CARA, "head-oval": .3, "nose-volume-incr": .40, "forehead-nubian-incr": .3, "mouth-laugh-lines-in": .3, **dos("cheek-volume-decr", .2), **dos("eye-bag-incr", .4), **dos("ear-lobe-incr", .4)},
         piel="old_caucasian_male", tez="#946950", rubor=.20, ojeras=.35, manchas=.65, relieve=1.4, ojos="brown", iris="#43301f", ojo_blanco=(.80, .75, .69), pelo_color="#33261c", canas=.62, canas_barba=.46, cejas_forma=dict(grosor=1.4, arco=.5, interno=.0014, ralas=.3),
         corto=dict(RIZOS, alto=.006), linea=dict(entradas=.020, frente=.030), peinado=dict(estilo="rizos", n=66, alto=.008, largo=.026), sombra_barba=dict(completa=.90, bigote=.90),
         bigote=dict(estilo="bigote", largo=.033, cae=.014, corto=.010, grueso=.0046, tipo="ondas"), barba_forma=dict(estilo="barba", largo=.022, centro=.045, alto=.013, tipo="rizo", n=15, filas=((.002, (3, 4)), (.013, (3, 4)), (.026, (0, 1, 2))), fondo=True)),
]
