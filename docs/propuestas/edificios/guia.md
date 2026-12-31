# Edificios comunes en 3D · guía para quien los hace

Los siete que comparten todas las naciones, cada uno con sus tres etapas de obra: **mina, fábrica y mercado** primero; después **torre de la ciencia, fábrica de guerra, posada y puerto**. Quien jugó tiene que reconocer cada uno por la silueta, sin leer nada.

**Leé antes:** la sección «Estilo», acá abajo; la ficha del tuyo; `arte/normandos/LEEME.md` (cómo anda el taller); `docs/ESTANDAR-VISUAL.md` (la vara) y `arte/normandos/fuerte.py` (el ejemplo a seguir).

**Las fichas:** `docs/propuestas/edificios/fichas.md`, una por edificio, con su lámina de la enciclopedia.

**El original:** `python3 arte/edificios/original.py` deja en `docs/propuestas/edificios/` una tira por edificio, con obra 1, 2, 3 y terminado sobre la cuadrícula de casilleros (no se comitean). Es la vara de la silueta, el lugar de cada parte y dónde va el color de reino.

## Estilo
**Es el del fuerte y el pueblo normandos, terminados el 25-12:** si al verlos en la partida algo cambia, se cambia acá y vale para todos. Con esta sección, la ficha del edificio (`fichas.md`) y `arte/normandos/LEEME.md` alcanza. 

**En una frase:** algo viejo, usado y firme, hecho a mano con piedra, madera y hierro, con la silueta del dibujo del mapa y el carácter de la lámina. Realismo pintado: formas algo exageradas y cantos gastados. Ni caricatura ni gris.

**Los siete, por ahora, neutros:** nada de entramado, paja, cruces ni escudos normandos. **Los edificios de cada etnia son distintos.** Primero va este modelo neutro, que lo usan todas mientras no tengan el suyo; después cada etnia hace su variante, con la misma silueta, los mismos lugares y sus propios techos, muros, telas y adornos. Por eso cada parte (muro, techo, puerta, columna, chimenea) va en su propia función, con el material y el tono como parámetros: así la variante cambia eso y no el edificio.

**Primero, que se pueda jugar.** Las figuras genéricas hacen incómodo probar el juego. La primera entrega es un edificio completo que se reconoce de un vistazo al lado del original, con las pruebas en verde. El pulido viene después, sobre eso.

### Seis reglas
1. **La silueta es la del mapa.** El lugar y la medida de cada parte salen de la ficha. Lo que lo hace reconocible va más alto que lo demás y separado, contra el suelo o el cielo. Lo que en 2D es un truco (perspectiva, piezas que se salen) se traduce.
2. **Girado, nunca de frente.** El cuerpo principal va a unos 16 a 28 grados: se le ven dos caras, una con luz y otra con sombra. A la cámara de juego (50 grados), lo que crece para arriba se ve al 64 % y lo que va hacia atrás, al 77 %: un techo grande volcado hacia la cámara tapa el cuerpo. Casi plano y corto se ve más edificio, y sigue diciendo de quién es.
3. **Claro contra oscuro.** Tres escalones: piedra y acero claros, de 64 a 72 puntos de claridad; madera y techos en el medio, de 37 a 53; huecos y hierro viejo, de 12 a 31. Donde el dibujo tiene piedra parda, el cerro de la mina y el cuerpo de las dos torres redondas, la piedra va con el medio. **Dos cosas claras nunca se tocan:** en el fuerte, entre el muro y la torre van las casetas pardas. Mirá la captura en grises: si las partes no se distinguen, no lo arregla más detalle.
4. **Cada pieza va suelta y es despareja.** Una piedra, una viga, una tabla, una tablilla: su malla, su tamaño y su tono. Los techos se vencen al medio, las hiladas tienen altos distintos, los postes no son rectos. La obra y el derrumbe las reconocen así.
5. **El color del reino, liso y en los lugares del original**, en la proporción que dice la ficha. Va sobre tela o madera pintada, gastado, y es el único color fuerte. El otro es lino crudo: ni oro ni amarillo de adorno. Tiene la claridad de la tierra (39 a 53 contra 45): se despega sólo por el color, así que ponelo contra piedra clara o contra madera oscura, no contra el suelo. El marrón y el amarillo se confunden con la teja, la madera y el lino: el edificio que no tenga un techo ni un toldo del reino lleva en lo alto el banderín suelto (`arte/edificios/banderin.glb`, adentro de `Modelo`), y un dibujo claro sobre el color va con contorno oscuro.
6. **Usado, no abandonado.** Tres o cuatro señales de trabajo, juntas y del lado de la cámara: tablas sobre el barro, leña, barriles, una herramienta. Al pie, piedras caídas y yuyos a manchones, nunca un anillo. El suelo, el pasto y la tierra pisada los pone el terreno.

### Las claridades, medidas
El fuerte en la partida 777, a la distancia de entrada, sobre el campo nuevo. La claridad (L*) va de 0, negro, a 100, blanco. En una captura tuya, un pedazo de 60 x 30 píxeles desde (960; 302): `convert captura.png -crop 60x30+960+302 +repage -colorspace RGB -scale '1x1!' -colorspace Lab -format '%[fx:100*u.r]' info:`

| | Mediodía | Dorada |
|---|---|---|
| Piedras de arriba del muro | 72 | 70 |
| Cara del muro | 67 | 70 |
| Torre encalada, cara del frente | 64 | 70 |
| Hojas de hacha | 64 | 69 |
| Tapa de la torre, del reino | 53 | 51 |
| Techos de las casetas, del reino y gastados | 46 | 42 |
| Tablas grises del portón, metidas en el arco | 39 | 41 |
| Tablas de las casetas | 39 | 37 |
| Chapas del portón | 29 | 31 |
| Huecos | 12 | 15 |
| **Tierra pisada** | **45** | **41** |
| **Pasto** | **45** | **41** |

Lo que se ve contra el suelo, un techo sobre todo, tiene que quedar a 11 puntos o más de la tierra; con 4 se pierde. Los techos del pueblo quedaron entre 11 y 23 al mediodía.

### Materiales
Tono: multiplica a la franja. Los nombres (`GRIS`, `PARDO`, `CALIZA`, `OSCURO`) están en `malla.py`. **Elegilos mirando la foto, no por el nombre:** arriba, al mediodía; abajo, con la luz dorada. Se rehace con `arte/edificios/muestrario.py`. Las dos claridades son de una pared y de un techo volcado hacia la cámara, sueltos y al sol; en el edificio, la sombra de lo que tienen al lado las baja: el sillar encalado pasa de 70 a 64, y la tabla parda, de 49 a 39.

![](img/muestrario.jpg)

| Franja | Para qué | Cómo | Pared y techo |
|---|---|---|---|
| `sillar` | piedra labrada: torres, escalones, columnas, puerto | `O.sillares`, `m.bloque`, `m.torno`. `CAL` (1,22; 1,20; 1,16) para lo más claro; (0,52; 0,42; 0,38), piedra parda | 70 y 84; sin tono, 64 y 81; `CALIZA`, 69 y 82; parda, 48 y 65 |
| `mampo` | muro común de piedra chica: zócalos, chimeneas, fábrica | `m.muro(..., "mampo", tono=GRIS)`. Tiene las juntas oscuras: de lejos se ve más oscura que las otras | `CALIZA` 55 y 70; `GRIS` 49 y 64; `OSCURO` 39 y 56 |
| `roca` | bloques grandes y peñascos | `m.laja`, `m.muro_piedra`. Es gris neutra y muy clara: **sola parece yeso**, y con `PARDO`, `GRIS` u `OSCURO` también, si va mucha junta. El muro del fuerte va con (0,86; 0,77; 0,65); el cerro de la mina, con cuatro (abajo) | `PARDO` 63 y 78; `GRIS` 66 y 81; `OSCURO` 57 y 74; `CALIZA` 67 y 83; el del muro, 56 y 72 |
| `ladrillo` | hornos y chimeneas de la fábrica | `m.muro`, `m.torno`. El hollín está pintado en el borde de arriba de la franja: que caiga en la boca | 41 y 63; con 1,6, 52 y 70 |
| `revoque` | paredes encaladas de la posada | `m.muro`. Sin tono ya es casi blanco; con 1,7 sólo donde siempre hay sombra | 76 y 86 |
| `tabla` | paredes de tablas, escaleras, cajones | `O.pared_tablas`. (1,12; 0,90; 0,72) es la madera parda de las casetas; (0,62; 0,56; 0,52), la vieja y oscura | 50 y 61; parda, 49 y 60; oscura, 37 y 48 |
| `tablon` | tablas anchas, gastadas y casi blancas: portones, muelles, techos de tablas | `m.tabla`, `O.hojas_porton`, `O.techo_tablas`. Con 1 alcanza al sol; 2, sólo adentro de un arco | 58 y 73; con 2, 71 y 83 |
| `tejado` | tablillas | `m.tejado`; del reino, con `pinta=` | 54 y 62; con 1,8, 53 y 65; del reino, 41 y 50 |
| `viga` | postes, vigas, marcos | `m.viga`, `O.poste`. Del reino, con `x=1.0` | la tabla del reino, 37 y 48 |
| `hierro`, `chapa` | aros, jaulas, braseros; chapas clavadas | `m.torno`, `m.viga`; `O.chapa` | 37 y 49; 44 y 56 |
| `acero` | ruedas y hojas; los rieles | tono 0,8. La franja mide 0,21 de alto: no la estires | 55 y 68; con 1,4, 64 y 77 |
| `oro` | los anillos de la torre, y nada más | la franja mide 0,14 de ancho | 62 y 74 |
| `manto`, `lona` | tela lisa del reino, y cruda | `O.lona_ancha`, `O.colgadura` | 36 y 45; 78 y 85 |
| `cuerda`, `hueco`, `testa` | sogas; interiores negros; cortes de tronco | `m.tubo`, `O.atadura`; `m.cara` | |

**Qué cambió:** el atlas es uno solo, de 4096 x 3072, para lo normando y lo común; cada edificio suma un mapa propio de 1024 x 1024, que le pone musgo, humedad, hollín y chorreaduras, y su `.tres`. Todo lo escribe `taller.sacar`. Si de verdad falta un material, cada edificio tiene un lugar propio en el atlas, reservado (`LEEME.md`, «Un edificio nuevo»).

- **Una pared de bloques y un techo de tablillas son lo que más se ve de cerca:** ahí van los triángulos. Una pared lisa de `sillar` o `mampo` es un paño solo con el relieve pintado: cuesta casi nada, y se rompe con piedras sueltas en las esquinas y los bordes (`esquinas_torre`, en `fuerte.py`).
- **La junta, del color de la piedra.** Oscura y pareja parece papel pintado.
- **El hierro es acero si tiene el cuerpo gris medio y el filo casi blanco.** Muy metálico refleja el cielo y parece piedra azul; muy claro, hueso.
- **La mugre la pone el mapa propio, solo.** A mano van las manchas: `m.mancha(punto, "chorro" | "oxido" | "hollin" | "barro", ancho, largo, fuerza)` debajo de cada ventana, moldura, chapa y boca de chimenea.
- **Brasas y luz:** el atlas no tiene nada que brille. El fuego sale de `escenas/antorcha.tscn` y `escenas/humo_chimenea.tscn` en `Trabajando`, con dos luces como mucho.

### Cuánto detalle
**Lo que mide menos de 0,02 casilleros no se modela:** a la cámara de juego un casillero son 80 píxeles. Lo que se ve de lejos es la forma, el claro y oscuro y la hilada del techo.

| Pieza | Medida | Con qué |
|---|---|---|
| Bloque de muro | 0,25 a 0,56 de ancho, tres hiladas en 0,8 de alto; sale 0,06 | `m.muro_piedra`, y encima lajas de 0,17 a 0,42 que cruzan el muro |
| Sillar de esquina | 0,11 y 0,19 alternados, por 0,10 a 0,19 de alto | `m.bloque(..., "sillar", .012)` |
| Poste y viga | poste de 0,026 a 0,05 de radio; viga de 0,03 a 0,05 | `O.poste`, `m.viga` |
| Tabla de techo | 0,085 de ancho por 0,024 de grueso | `m.tabla`, `O.techo_tablas` |
| Tablilla | 0,07 por hilada; 0,018 de grueso, con `suelto=1.25` y 5 % que faltan | `m.tejado`; vencido, con listón y piedras: `techo_viejo`, de `fuerte.py` |
| Techo vencido | se hunde 0,045 en un paño de 0,6 | `hundir=`; lo que va abajo se hunde igual |
| Todo junto | se tuerce 0,012 | `O.cerrar(m, semilla)` |

**Cómo se reparten los 13.000 de lejos.** En el fuerte, que usa 11.290: muro 1.232; torre con su tapa 1.520; tres casetas 2.488; portón, hojas y postes 1.154; armas 1.474; balcones, escalera y mástil 929; escudos y paños 742; patio, pie y lo de afuera 1.751. Para uno nuevo: **un tercio en lo que lo hace reconocible, un tercio en techos y muros, un quinto en lo de alrededor, y el resto de reserva.** De cerca, lo mismo por tres.

### Con qué se arma cada uno
Los lugares y las medidas, en la ficha. `O.` es `obra.py`; `ob.`, `objetos.py`; `m.`, la malla. Lo que dice **falta** no existe: es una función tuya, en tu archivo.

**Los números son claridades** (L\*, como arriba). «En el dibujo» es lo medido en el original, donde el pasto da 51; al lado va con qué se llega, y lo que da ese material suelto y al sol, en una pared y en un techo volcado. Puesto en el edificio pierde entre 5 y 15. **Lo que manda es el orden:** lo más claro del dibujo tiene que ser lo más claro del modelo. **La mina, la fábrica y el mercado están hechos y medidos en la partida;** los tonos de los otros cuatro salen de comparar el dibujo con el muestrario: son para empezar. Medí en tu captura y corregilos.

| | Lo más claro | Parte por parte | Color del reino | **Falta** modelar |
|---|---|---|---|---|
| **Mina** (`mina.py`) | **Los rieles.** En el dibujo, 97; la roca, 42, con filos de 77; el cartel, 31: es lo rojo, no lo claro. En la partida, a la distancia de entrada y al mediodía: rieles 73 a 79, losas claras 61 a 63, las demás 49 a 51, cartel 38 (marrón) y 61 (amarillo), tierra 45. Lo más claro del cerro (su 10 % de arriba) da de 67 a 73, y el de los rieles, de 69 a 78. La roca va más clara que en el dibujo para despegarse de esa tierra | *Cerro:* losas **paradas y volcadas a la izquierda**, separadas por capas negras comidas: son las grietas del dibujo. Acostadas parecían una manta doblada. Tonos sobre `veta`: clara (1,06; 0,95; 0,88), media (0,78; 0,69; 0,64), ocre (0,92; 0,78; 0,66) y pizarra (0,27; 0,26; 0,265). La cara de la losa va en `roca` más chica que lo normal y por (0,78; 0,72; 0,68): con las hebras de `veta` a lo largo, la losa parecía un tronco. Adentro, un corazón de roca oscura (0,20; 0,175; 0,155), donde apoyan todas. Detrás del cartel, un 26 % más oscura. *Boca:* marcos de `m.viga`, techito de `m.tabla` apoyado en los dinteles; adentro, `hueco`. *Rieles:* `acero` 2,7 a 3,1, sobre durmientes de `viga`; en `hierro` se pierden en la tierra | el paño del cartel, en `manto`, atado a su marco de `m.viga`, y la chapa clavada en el dintel | hecho |
| **Fábrica** (`fabrica.py`) | **Los dos aleros de la puerta** (66 en el dibujo) y **la chimenea del frente** (60); después, la cornisa (54). El muro da 39, y el techo del reino, 22. En la partida, al mediodía: aleros 75, chimenea 61, llanta de la rueda 55, cornisa 52, techo rojo 40, muro 33 | *Muros:* `mamposteria`, lajas en `roca` (0,46; 0,405; 0,37). **También atrás:** la cámara gira, y un paño liso parecía papel pintado. *Aleros:* `roca` (1,50; 1,42; 1,27). *Chimeneas:* bloques en `sillar` (1,34; 1,24; 1,10), con la boca abierta de verdad y el hollín en los vértices (`tizne`, `chorreado`): el mapa propio no llega a las piezas chicas. *Cornisa:* `roca` (1,16; 0,91; 0,75). *Torre:* encalada sólo de la moldura para arriba; atrás y al costado, por 0,8: mira al norte y se cubre de musgo, y sobre algo claro se ve verde. *Techo grande:* `m.tejado` con `pinta=`, sobre cabios y soleras que siguen su misma panza (`en_panza`) | el techo grande; bandas y zócalos de `m.tabla` con `x=1.0`; dos mástiles | hecho. La rueda es acero sin parecer piedra: placas sin junta a la vista, `hierro` 1,65 adentro y `acero` 0,68 en la llanta, y claras sólo las puntas de los dientes (1,6); la herrumbre, en manchones que pasan de una placa a la otra |
| **Mercado** (`mercado.py`) | **Las franjas crudas** (92 en el dibujo) y las sogas (78), y abajo **la arena** (70). Franjas en `lona` (78 y 85); la arena la pone el terreno, con `piso = "arena"`, y da 62 a 64. Los barriles, oscuros (37) | *Toldos:* paños cosidos de `manto` y `lona`, con ribete de lana parda. *Postes:* `O.poste`. *Sogas:* `cuerda`. *Alrededor:* toneles de duelas, cajón con piedras verdes, tinajas en `ceramica`, carro y camello, que cambian de lugar de un mercado a otro | los dos toldos, menos las franjas | hecho |
| **Torre de la ciencia** | **La esfera** (70 en el dibujo, con brillos de 99) y **los anillos** (58, con brillos de 96). El cuerpo es pardo y da 40. Anillos en `oro` (62 y 74), esfera en `acero` 1,4 (64 y 77), cuerpo en `sillar` pardo (48 y 65) | *Cuerpo:* redondo, 16 paños de `O.sillares` en rueda, tono (0,52; 0,42; 0,38): con el `CAL` del fuerte (70 y 84) tapa a los anillos, y una cornisa de `m.bloque` por piso, uno por paño. *Columnas:* `m.torno` en `sillar`. *Ventanas:* `O.ventana_arco`. *Escalones:* `m.bloque` en rueda | la alfombra, `m.grilla` en `manto` sobre los escalones; dos ventanas | los anillos, `gira_y_anillos`: `m.grilla` en rueda, en `oro`. La franja mide 64 píxeles: se corta en tramos, o se pinta un bronce propio en tu lugar del atlas |
| **Fábrica de guerra** | **Las polleras** (81 en el dibujo), los cucuruchos (72) y **el porche** (71), y el fuego. El cuerpo da 58 arriba y 26 abajo; las jaulas, 33. Polleras y cucuruchos en `tejado` 1,8 (53 y 65), porche en `tablon` (58 y 73), cuerpo en `tabla` oscura (37 y 48) | *Cuerpo:* `O.pared_tablas` y `m.tabla` con (0,62; 0,56; 0,52), con `O.chapa` herrumbrada. *Techos del cuerpo:* `m.tejado` sin pintar, muy empinados y con tono 1: los de las torres son los claros. *Portón:* `O.hojas_porton` con `banda=None` y una faja de `O.chapa`. *Torres:* jaula de diez `m.viga` en `hierro` 0,6 alrededor de un `hueco`, `m.torno` arriba | los cuatro anillos, `m.torno` en `manto`; los cuernos y la ventana larga, `x=1.0` | polleras y cucuruchos: gajos de `m.tejado` en rueda; los cuernos: `m.tubo` cada vez más finos |
| **Posada** | **Las dos bolas** (89 en el dibujo) y **las paredes encaladas**, abajo y en el hastial (64, con partes de 96). El techo da 26, y la terraza, 36. Bolas en `sillar` `CALIZA` (69 y 82), paredes en `revoque` (76 y 86), techo y terraza en `tabla` oscura (37 y 48) | *Abajo:* `casas.muros_de_piedra`, con `O.pie_de_piedra` en talud. *Puerta:* `O.hojas_porton` chicas, con `banda=None`, y `casas.arco`. *Arriba:* `O.pared_tablas` desparejas. *Chimenea:* `casas.chimenea` con `tipo="piedra"`. *Terraza:* `O.pie_de_piedra`, escalones de `m.laja`, baranda de `O.poste` y `O.travesano`. *Bolas:* `m.torno` en `sillar` `CALIZA` | paneles de la baranda y carteles, `m.tabla` con `x=1.0` en marco de `m.viga`; la banda de la chimenea | el techo: cuatro o cinco tablones enormes y curvos, copiando `O.techo_tablas` con 0,25 de ancho y 0,05 de grueso |
| **Puerto** | **Todo el muelle** (86 a 91 en el dibujo) y la tapa de la torre (83). El cuerpo de la torre da 34; los braseros, 29. Muelle en `roca` `CALIZA` (67 y 83), tapa en `sillar` `CAL` (70 y 84), cuerpo en `sillar` pardo (48 y 65) | *Muelle:* `m.muro_piedra` en `CALIZA`, las dos caras, con `m.laja` arriba. *Torre:* como la de la ciencia, dos pisos de `O.ventana_arco`. *Braseros:* `m.torno` en `hierro` y una `antorcha.tscn` cada uno: son las dos luces. *Amarras:* `O.poste`, `O.atadura` | los dos aros de la torre, el borde de los pilares y los postes de tierra, `x=1.0` | el pie en el agua: el juego pone el origen 0,12 por encima del agua, así que el muelle baja hasta -0,5; la humedad del mapa propio sube desde el 0. **Entre el muelle y la torre se tiene que ver el agua** |

**Lo que gira** (`gira_y_anillos`, `gira_z_rueda`) es otra malla, armada alrededor de su eje, y `armar()` la devuelve aparte: `{"torre": m, "gira_y_anillos": g}`, con `lugares={"gira_y_anillos": (x, y, z)}` en `taller.sacar`. Se termina con `g.hornear(32, suelo=False, suciedad=0)` y no con `O.cerrar`: está armada alrededor del 0, y le pondría barro como si tocara el suelo. En un aro, `m.grilla` necesita `hacia=` con una función que diga para afuera de la barra en cada punto; si no, salen caras dadas vuelta. Está probado: gira en `revisar_edificio` con `--activo`.

### Qué no hacer
- Oscurecer todo para que parezca viejo. De la versión B se descartó justamente la oscuridad general.
- Teñir techos enteros donde la ficha no lo dice, o repartir el rojo en postigos y puertas.
- Un anillo de tierra, pasto o piedras alrededor, o un piso propio.
- Vidrios repartidos, ladrillo prolijo, molduras góticas, leones, letras o números.
- Una textura estirada para tapar una forma grande: las hojas de hacha con la franja `acero` se veían rayadas. Se pinta la franja que falta.
- Llenar adentro lo que tapa el muro: en el fuerte se sacaron el armero, los cajones y el andamio del patio, y se ve mejor.
- Repetir la misma pieza derecha: dos barriles iguales al lado se ven copiados. Girá, incliná y cambiá el tono.
- Partir los lados de lo redondo a mano cuando es de lejos: `m.torno` ya los deja en la mitad más uno. Con las dos cuentas, la muela de la fábrica tenía cinco y parecía una casita.
- Dejar sin terminar la cara de atrás o los costados: con Q y E la cámara gira.
- Dejar una pieza cerca de la que la sostiene. El taller de la obra toma por apoyo lo que está a menos de 0,012: definí cada cosa desde la cara de la que tiene abajo.
- Decidir mirando Blender o una captura de cerca. Vale la partida, a la distancia de entrada, con las dos luces.

### El orden para hacer uno
1. Leé la ficha y abrí su hoja (`img/NOMBRE.jpg`): lámina, dibujo del mapa y color del reino.
2. `arte/edificios/NOMBRE.py` con el esqueleto de `LEEME.md`: **primero los volúmenes**, con cajas y tonos, `BORRADOR=1 arte/normandos/construir.sh NOMBRE`, y `./sk godot revisar_edificio --nombre x --tamano 1920x1500 -- --cual=NOMBRE --hoja`. No sigas hasta que se reconozca al lado del original y en grises.
3. Los materiales y tonos. Medí las claridades.
4. Las piezas sueltas, el desgaste y las manchas. Recién al final, lo de alrededor.
5. La escena, los `fuego_`, `Trabajando` y las luces («El contrato», abajo).
6. **La construcción ya anda sola** (`guiones/obra_sola.gd`): sin nodo `Obra` ni método `obra()`, el modelo terminado sube de abajo hacia arriba detrás de un andamio que se arma con su contorno y su alto. Lo de adentro se ve de tablas en bruto, tenga el modelo lo que tenga del otro lado. No hay que hacer ni escribir nada; miralo con `--avance=0.5` o `--hoja`. La obra y el derrumbe pieza por pieza (`docs/obra-y-derrumbe.md`) la reemplazan después, edificio por edificio.
7. Sin `BORRADOR`, y las pruebas de «Cuándo está listo».

## El contrato
| | Tipo | Huella (x, z) | Archivos de |
|---|---|---|---|
| mina | 6 | 3 x 3 | `mina` |
| fábrica | 2 | 3 x 3 | `fabrica` |
| mercado | 4 | 3 x 3 | `mercado` |
| torre de la ciencia | 7 | **2 x 3** | `torre` |
| fábrica de guerra | 8 | 3 x 3 | `guerra` |
| posada | 3 | 3 x 3 | `posada` |
| puerto | 9 | 3 x 3, en el agua | `puerto`: un solo modelo que mira al sur; los otros tres son giros (modelo 13 S, 14 E, 15 O, 16 N) |

**Cada uno son estos archivos, y nada más:**
- `arte/edificios/NOMBRE.py`: lo modela todo, con las piezas de `arte/normandos/`. `arte/normandos/construir.sh NOMBRE` lo corre.
- `frente3d/arte/edificios/NOMBRE.glb` y `NOMBRE_lejos.glb`, el terminado; `NOMBRE_propio.webp`, su mapa propio, con su `.import`; y `NOMBRE.tres`, su material. Los deja `construir.sh`.
- La obra: nada, se hace sola. Si más adelante lleva la suya, lo que pide `docs/obra-y-derrumbe.md`.
- `frente3d/escenas/edificios/edificioTIPO.tscn`: raíz con `guiones/edificio3d.gd`. El juego la encuentra sola por el nombre: **sumar un edificio no toca ningún archivo compartido.**

### La escena: qué espera el juego
Anda con cualquier estilo: no sabe de normandos. El guion es `frente3d/guiones/edificio3d.gd` y nadie más tiene que llamarlo: `entidades3d.gd` encuentra la escena por el nombre del archivo y le pasa lo que dice la foto de la simulación. **Lo único que se hace es agregar el archivo.**

**Nombre:** `escenas/edificios/edificioTIPO.tscn`, con el número de la tabla. Si cada variante tiene su modelo, como las sedes (tipo 1) o las guaridas (tipo 10), `edificioTIPO_MODELO.tscn`, con el `firm_build_id`; el de una sede es el número de su raza. **La variante de una etnia**, `edificioTIPO_etniaRAZA.tscn` (`edificio2_etnia4.tscn`): la usan los reinos cuyo rey es de esa gente, y los demás siguen con el neutro. Gana el que lleva modelo; después, el de la etnia. Es la del rey que había cuando el edificio se vio por primera vez, y ya no cambia; no se guarda con la partida.

**Hay dos maneras, y se mezclan:** la escena se anima sola, con los métodos de abajo, o se arma con nodos que el juego prende y apaga. **Lo que la escena no tenga, el juego lo hace de la manera simple.**

#### Una escena que se anima sola: métodos, cuándo se llaman y en qué orden
La raíz lleva un guion propio que empieza con `extends Edificio3D` y tiene los que quiera de estos cinco. No hay que llamar a `super()`.

| Método | Cuándo lo llama el juego |
|---|---|
| `obra(avance: float, trabajando: bool)` | En obra. `avance` va de 0 a 1, de a poco: sale de `vida / vida_max` y se suaviza entre fotos. Se llama cada vez que cambia alguno de los dos. Si atacan la obra, `avance` **baja**. `trabajando` es si avanzó en los últimos 6 pasos (medio segundo): es falso si la atacan o si no hay constructor |
| `vida(parte: float)` | Terminado, de 0 a 1: una vez al aparecer y después cuando cambia. Baja con los golpes y sube con las reparaciones |
| `terminar(motivo: String)` | Una sola vez, cuando deja de existir: `"destruido"`, `"vendido"` o `"cancelado"`. Puede llegar en obra o terminado |
| `pausa(si: bool)` | Cuando el juego se para (pausa o menú) y cuando sigue. A una escena que aparece en pausa le llega después de la primera llamada |
| `apurar()` | Sólo si está cayéndose y alguien construye encima, una vez: tiene un segundo y medio para irse, avise o no con `termino`. Si no está, la escena se borra en el acto |

**Y cuatro cosas más, si le sirven:**

| | Para qué |
|---|---|
| `a_la_vista(si: bool)` | En obra o con daño: si alguno de sus casilleros se ve ahora, o sólo se recuerda. Se llama cuando cambia; al aparecer se da por vista. Lo recordado se ve al día, como en el 2D, pero sin lo que el 2D no tiene: humo, llamas, polvo |
| `preparar()` | Una vez al empezar la partida, con la escena afuera del árbol: para leer los archivos que va a necesitar después |
| `ensayar() -> Material` | Ídem, ya en el árbol: mostrar de una vez lo que recién aparece en obra o al caer. El juego la dibuja cuatro cuadros bajo tierra; sin eso, la primera obra para la imagen. Devuelve el material que ensayó, para no repetir |
| `signal golpe(lugar, fuerza, material)` | Pegó algo pesado: el juego le pone el sonido, sólo si se ve |

Y tres datos para leer: `numero`, el del edificio en la simulación, siempre el mismo; `pegado`, si tiene otra construcción a menos de un casillero al este, al oeste, al sur y al norte, puesto justo antes de `terminar()`; y `Edificio3D.ritmo`, cuántas veces más rápido que lo normal va la partida.

**La que se arma por piezas no escribe nada de esto:** su raíz es `guiones/edificio_vivo.gd`, que ya lo tiene, y lo suyo va en el nodo `Piezas`. Cómo se hace, en `docs/obra-y-derrumbe.md`; el ejemplo, `escenas/edificios/edificio5.tscn`.

**La señal `termino`** (`signal termino`) es obligatoria si hay `terminar()`: se emite cuando ya no queda nada que ver, y el juego borra la escena. Si no llega, a los 12 segundos la borra igual.

**El orden, siempre:**
1. El juego crea la escena y le pone `reino`, `modelo`, `huella` y `etapa` (0 terminado, 1 en obra). Recién ahí entra al árbol y corre su `_ready()`. En ese momento ya están `$Modelo` y, si hay `modelo_lejos`, `$Lejos` con los mismos nodos: lo que se mueve en uno hay que moverlo en el otro.
2. Si está en obra, `obra(avance, trabajando)`. **La primera llamada dice cómo está: se muestra así, sin animar lo de antes** (una partida cargada a mitad de obra). Después, las que hagan falta.
3. Al terminarse la obra, `obra(1.0, false)` y enseguida `vida(parte)`. Un edificio que ya estaba terminado recibe sólo `vida(parte)`.
4. `terminar(motivo)`, y después nada más que `pausa`.

**Sin ninguna llamada, la escena se tiene que ver terminada y sana:** así la usan la figura transparente al elegir dónde construir y la revisión.

**Lo que hay que saber de cada cosa**
- **Cuántas mallas sueltas:** cada `MeshInstance3D` con el color de reino ocupa un lugar en una tabla de la placa, esté a la vista o no. Entran 16.000 en toda la partida, y hay partidas con 280 edificios: hasta unas 25 por edificio, contando las de lejos. Si hacen falta más pedazos, que sean huesos o vértices de una misma malla, o un `MultiMesh`.
- **El motivo** sale de lo que anotan las reglas justo antes de borrarlo. `"destruido"` es también el que demuele su dueño y los que se borran cuando se termina un reino: el original no los muestra distinto. `"cancelado"` es sólo una obra que dejó su dueño; una obra destruida es `"destruido"`.
- **Mientras se cae ya no existe para el juego:** no se elige, no tapa clics y el lugar está libre. El suelo de abajo sigue pisado y llano hasta que termina. Si se construye encima, se borra en el acto o, si tiene `apurar()`, un segundo y medio después: `terminar()` no puede contar con llegar al final.
- **Lo que gira o arde se para en el primer cuadro:** el juego apaga `Trabajando` y los `gira_` antes de llamar a `terminar()`.
- **A qué ritmo:** el derrumbe va al suyo, en segundos de verdad, vaya la partida a la velocidad que vaya. Sólo lo para la pausa. El original dura 1,7 segundos. La obra, en cambio, sigue a la partida.
- **En la niebla de guerra no se ve caer nada:** si ningún casillero de la huella está a la vista, se borra sin llamar a `terminar()`, y al volver ya no está. El sonido lo pone el juego, igual que en el 2D, y ése se puede oír sin ver nada. Los que agrega la escena van con la señal `golpe`: suenan sólo si se ven.
- **Se caen hasta 24 a la vez;** si son más, se borran los que empezaron primero. Cargar otra partida los corta.
- **El azar es de Godot, nunca de la simulación.** Para que dos corridas den lo mismo, sembralo con la posición.
- **Las cuatro banderas del reino en las esquinas** las pone el juego en toda obra, y las saca al terminar: ninguna escena trae las suyas.
- `reino`, `activo`, `alto`, `alto_obra`, `piso`, `Trabajando`, `gira_` y `bandera` valen igual en las dos maneras. Con `vida()`, el juego no toca los nodos `sano_`, `dano1_` y `dano2_` ni pone fuego. Con `obra()`, no toca lo que se ve de `Modelo` y `$Lejos`.

**El ejemplo:** `escenas/ejemplo_edificio/por_partes.tscn` con `guiones/ejemplo_por_partes.gd`: las mismas cajas, que bajan a su lugar con `obra()` y se caen con `terminar()`.
```
./sk godot revisar_edificio --nombre a --fijo 60 -- --cual=mina --avance=0.4
./sk godot revisar_edificio --nombre b --fijo 60 --cuadros 60 -- --cual=mina --termina=destruido      # a los 0,8 s de empezar a caerse
```

#### Una escena con nodos que se prenden y se apagan
**Nodos** (los nombres, tal cual; mayúsculas incluidas)

| Nodo | Tipo | ¿Obligatorio? | Qué es, y qué pasa si falta |
|---|---|---|---|
| la raíz | `Node3D` con `edificio3d.gd`, o uno propio que lo extiende | sí | En el centro de la huella, a ras del suelo, mirando al sur (+Z). Sin el guion, el juego da un error y pone el bloque |
| `Modelo` | `Node3D`: el `.glb` terminado | sí | Lo que acompaña siempre al terminado, como una antorcha, cuelga de él |
| `Obra` | `Node3D`: el `.glb` de la obra, con `obra1`, `obra2` y `obra3` de primer nivel | no | Se ve sólo la etapa que toca, una por tercio, y al terminar se borra. Si falta, y tampoco hay `obra()`, la construcción se hace sola: el terminado sube detrás de un andamio |
| `Trabajando` | `Node3D` | no | Se ve sólo cuando produce: humo (`escenas/humo_chimenea.tscn`), fuego (`escenas/antorcha.tscn`). El puerto produce siempre |
| `Ruina` | `Node3D` | no | Sin `terminar()`, el edificio se hunde solo en 1,7 segundos, y esto es lo que se ve en el piso mientras. La nube de polvo la pone el juego (`escenas/polvo_derrumbe.tscn`), y con eso alcanza |
| `fuego_1`, `fuego_2`, `fuego_3` | `Marker3D`, o un vacío de Blender adentro del `.glb` | uno por lo menos, si no hay `vida()` | De dónde sale lo del daño. Dañado, un hilo de humo de `fuego_1`; muy dañado, llamas y humo de los tres. Sobre un techo o una ventana, que no queden adentro de una pared |

**Nodos con nombre especial**, en cualquier lugar de la escena o adentro de los `.glb`. Manda cómo empieza el nombre:

| Empieza con | Qué hace |
|---|---|
| `gira_x_`, `gira_y_`, `gira_z_` | Da vueltas alrededor de ese eje **suyo**, con centro en su origen, sólo cuando produce. Z es la rueda contra la fachada del frente |
| `sano_` | Está sólo sin daño: el pedazo de techo que después falta |
| `dano1_` | Aparece dañado (menos de 66 % de vida) y sigue muy dañado: el agujero, la viga quemada |
| `dano2_` | Aparece sólo muy dañado (menos de 33 %) |
| `bandera` | No se ve si el edificio es independiente |
| `suelo_` | Suelo pisado propio. No hace falta: el terreno pisa la tierra solo. No se ve si al lado hay barranco o agua |

En obra no hay daño: la vida es lo que va construido. Nada de esto cuesta mientras no se ve, así que el daño puede tener piezas de verdad.

**Propiedades de la raíz**

| | Qué va | Si falta |
|---|---|---|
| `modelo_lejos` | el `_lejos.glb` del terminado. Es el que se ve jugando: cambia a 11 casilleros de la cámara (`distancia_lejos`; en la calidad baja se ve siempre, y en la alta y la máxima cambia más lejos) | se dibuja siempre el de cerca, y la prueba falla |
| `obra_lejos` | el `_obra_lejos.glb` | lo mismo |
| `alto` | hasta dónde llega lo que se elige con el mouse, en casilleros. **A esa altura menos 0,15, en el medio de la huella, tiene que haber edificio:** ahí hacen clic las pruebas. No es el tope: el fuerte llega a 3,55 y dice 2,2 | 1,2 |
| `alto_obra` | lo mismo, en obra | 0,6 |
| `piso` | `tierra` o `arena` (el mercado): lo pinta el terreno, sin modelo | tierra |
| `vueltas` | por segundo, los `gira_` | 0,25 |

**Cerca y lejos se emparejan por el nombre y el lugar en el árbol:** `obra2/andamio` con `obra2/andamio`. Toda malla de lejos tiene que tener la suya de cerca. Al revés no: la que está sólo de cerca se ve siempre (la bandera).

**El color de reino** le llega a cada malla por el parámetro por objeto `reino` del material (`instance uniform vec3 reino`). Un material nuevo que lo quiera tiene que llamarlo así.

**Materiales de un `.glb` nuevo:** se ponen solos al importarlo, por el nombre que traen de Blender: el `.tres` que se llama igual en `arte/edificios/` o, si no, en `arte/normandos/`. No hay que tocar el `.import`. Si ya tenías uno importado de antes, borrá su `.import` y volvé a importar.

**Un ejemplo completo que anda** está en `frente3d/escenas/ejemplo_edificio/`, hecho con cajas y todo en texto: `edificio.tscn` es la escena, y `terminado`, `terminado_lejos`, `obra` y `obra_lejos` hacen de los cuatro `.glb`. Para uno nuevo:
```
cp frente3d/escenas/ejemplo_edificio/edificio.tscn frente3d/escenas/edificios/edificio6.tscn
# en edificio6.tscn: cambiar las cuatro rutas por res://arte/edificios/mina.glb, mina_lejos.glb, mina_obra.glb y mina_obra_lejos.glb;
# acomodar alto y alto_obra, y dónde van Humo y los fuego_
./sk godot revisar_edificio --nombre mina --tamano 1920x1500 -- --cual=mina --hoja
./sk probar partida3d
```

### La mercadería
La mina, la fábrica y el mercado apilan afuera lo que tienen. **Los bultos los pone el juego** (`guiones/mercaderia3d.gd`), con modelo o sin él: ninguna escena trae los suyos. Lo que cada una tiene que hacer es **dejar el lugar libre y a ras del suelo**:
- **En la mina y la fábrica,** la esquina sudoeste: nueve lugares, tres filas de tres a tresbolillo, de x -1,45 a -0,73 y z 0,76 a 1,47, hasta 0,21 de alto. En el dibujo parecen pilas; acá van **todos en el suelo**. Uno arriba del otro, las vasijas eran muñecos de nieve, y los panes de arcilla, columnas.
- **En el mercado,** la plaza: tres tandas de nueve, de x -0,68 a 0,87 y z -0,51 a 0,92.

`arte/edificios/bultos.py` tiene los lugares, y `bultos.revisar(m)`, al final de `armar()`, corta con un error si algo del modelo los pisa.

Los modelos están en `frente3d/arte/edificios/mercaderia.glb`, con un nodo por bulto; el que falte sale de unas pocas caras hechas por código:

| Nodo | Qué es |
|---|---|
| `bulto1`, `bulto2`, `bulto3` | arcilla, mineral de cobre y mineral de hierro |
| `bulto11`, `bulto12`, `bulto13` | loza, cobre trabajado y hierro trabajado |

Cada uno, con el origen en el centro de su base; dónde esté el nodo adentro del `.glb` no importa. De hasta 0,17 x 0,17, porque están a 0,22 uno del otro, y 0,21 de alto. Los que falten siguen siendo los de ahora. Hasta 200 triángulos: puede haber 27 por mercado.

### Que dos iguales no sean la misma copia
El mercado es el que más se repite, y es común ver tres juntos. Lo suelto (el camello, el carro y los tres toneles) va en nodos propios, y `guiones/variantes3d.gd`, un nodo más de la escena, los cambia de lugar o los saca según el casillero: cuatro variantes, y a los de al lado y a los de atrás les toca siempre otra. Lo que se reconoce de lejos (toldos, palos, puestos) no cambia nunca. La tabla está en `mercado.py` (`VARIANTES`), que revisa que en ninguna se pise nada y la escribe en la escena. Son tres órdenes de dibujo más por mercado. Un edificio que sólo se ve de a uno no lo necesita.

### Las casas de un pueblo
**Cómo se hace una etnia entera, con su carpeta, su atlas chico y un esqueleto que ya anda: `arte/etnias/LEEME.md`.** Con eso la escena de abajo se escribe sola. En qué razas ya hay casas lo dicen las escenas que existen: no hay ninguna lista que tocar.

Una raza deja de ser de yeso con agregar `escenas/pueblos/puebloRAZA.tscn` (`race_id`: 1 normando, 2 maya, 3 griego, 4 vikingo, 5 persa, 6 chino, 7 japonés, 8 egipcio, 9 mogol, 10 zulú). El guion de la raíz es `guiones/pueblo3d.gd`, y **la escena son propiedades, no nodos**: qué pieza va por cada código. En un pueblo mezclado, cada casa sale de la escena de su raza; si todavía no tiene, de la de la mayoría. Los lugares los da el juego: 78 distribuciones, y cada vez que cambia la cantidad de casas (una cada seis personas) elige otra. Nada de eso se decide acá.

| Propiedad | Qué va | Si falta |
|---|---|---|
| `piezas` | un `.glb` con un nodo por pieza, **con el origen en el centro de su base y la puerta al sur (+Z)**. Dónde esté cada nodo adentro del `.glb` no importa | un error por casa, y no se ve |
| `piezas_lejos` | los mismos nombres, con menos triángulos | se ve siempre la de cerca |
| `casas` | código de casa → pieza, o varias separadas por comas: el juego pone la que menos se repite en ese pueblo. Los doce códigos: **el primer número es el tamaño** (1 una planta, 2 dos, 3 tres) y **el segundo, para dónde mira** (1 al sur, 2 a 15°, 3 a 60° y 4 a 100° hacia el oeste). El giro lo pone el juego | esa casa no se ve, y da un error |
| `cultivo`, `talla_cultivo` | la huerta, de unos 0,8 x 0,65, y por cuánto se agranda | un error por cultivo |
| `mastil`, `bandera`, `alto_bandera` | el palo, la tela (nace en el palo y crece hacia +X) y a qué altura va. Sólo si el pueblo tiene reino: lo dice la foto. Si el lugar del 2D cae sobre una casa o una huerta, el palo se planta en el lugar libre más cercano | sin tela |
| `adornos` | piezas que el 2D no tiene, una de cada una: un pozo, un carro. Van en los lugares más despejados, si entran | nada |
| `plantas` | qué crece en los lugares de planta: piezas (una palmera, maíz) o árboles del monte por su nombre (`abeto`), repartidos por el lugar | el árbol que ese dibujo tiene en el mapa |
| `recortes` | pieza → caja (`AABB`) adentro del nodo `objetos`: saca de ahí los triángulos que caen en la caja. Para usar suelto algo que se modeló todo junto; el normando ya no lo necesita | nada |
| `humos` | pieza → dónde tiene la boca de la chimenea. Echan humo tres por pueblo | sin humo |
| `talla` | por cuánto se agrandan todas | 1 |
| `obra` | cómo se arman y se caen, pieza por pieza: `"res://arte/normandos/pueblo_piezas"`, sin la terminación. Lo escribe `arte/armado/casas.py` (`docs/obra-y-derrumbe.md`, «Las casas de un pueblo») | suben del suelo y se hunden |

**Tamaño de una casa:** alrededor de 0,95 x 0,95 de planta, y 1,05 con los aleros; la más grande de tres pisos, hasta 1,25. En un pueblo de diez casas quedan muy juntas, como en el 2D.
**Lo que en el 2D se tapa, acá se metería una casa en otra.** El nodo de cada casa queda donde dice el juego; lo de adentro se aparta de la vecina, 0,20 casilleros como mucho. Se miran dos alturas: abajo (de 0,10 a 0,45), con los escalones, la tapia y la leñera, y la del techo. Donde ni así entran, el juego pone otra pieza del mismo código (`_separar_casas()`): por eso conviene que cada código tenga alguna angosta. Medilo con `revisar_pueblos.py`; en la partida, `./sk probar partida3d` cuenta cuánto se cruza cada par de vecinas y falla si una atraviesa a otra.
**Las plantas** las pone el juego con los árboles del mapa, más chicos, o las que diga `plantas`. Una pieza propia que cae en una casa sale por el lado más cercano, hasta 0,35; si no tiene por dónde, no se dibuja. **El suelo**, el terreno.

**Cuando cambia la cantidad de gente** se mudan todas las casas, siempre. El juego las empareja: cada una que se va es la que llega más cerca, del mismo tamaño, y sigue siendo el mismo modelo. Sólo es nueva la que sobra, y sólo si el pueblo creció de verdad; ídem la abandonada. **Cuando la mayoría pasa a ser de otra etnia,** las casas siguen todas, y se mudan la bandera, las huertas, las plantas y los adornos (`Pueblo3D.ser_de()`): el pueblo no se hace de nuevo.

**Con `obra`,** cada pieza es un `Casa3D` (`guiones/casa3d.gd`) y no hay nada más que hacer. **Una casa que se anima sola,** de otra manera: en vez del nombre de una pieza va la ruta de una escena (`"res://escenas/pueblos/casa_alta.tscn"`), con los métodos que quiera:

| Método | Cuándo |
|---|---|
| `aparecer(animar: bool)` | una vez, ya puesta en su lugar. Con `false` tiene que verse como está: es la primera vez que se ve el pueblo, o está en la niebla |
| `terminar(motivo: String)` | esa casa ya no está: `"mudanza"`, el pueblo cambió de distribución, o `"vacio"`, se quedó sin gente: el pueblo entero, o esa casa porque ahora son menos. Al terminar emite `termino`; si no, a los 12 segundos se saca |
| `apurar()` | construyeron encima de la ruina: tiene un segundo y medio para irse |
| `nueva`, `espera` | dos propiedades, si las tiene: antes de `aparecer()`, si es una casa que no estaba o una que se muda; y antes de los dos, cuántos segundos dejar pasar, que no se muevan todas a la vez |
| `pausa(si: bool)` | igual que en un edificio |

Lo que no tenga lo hace el juego: la casa sube del suelo en 1,2 segundos y se hunde en uno. **Lo que sigue en su lugar con el mismo código no se toca**, pero al cambiar de distribución casi todo se muda: conviene que sea corto. Un pueblo vacío se va entero, con las mismas reglas que un edificio que se cae: no estorba, no se ve en la niebla, y si se construye encima se borra.

**Cuántas piezas hacen falta:** un pueblo junta como mucho nueve casas de una planta, cinco de dos y cuatro de tres. El normando tiene esas dieciocho y no repite ninguna. `python3 arte/normandos/revisar_pueblos.py` recorre las 78 distribuciones: dice si alguna repite, qué casas se pisan, si el mástil atraviesa algo, en cuáles se ve de quién es además de por la bandera, y cuántos triángulos suma cada una. El mástil va más alto que la casa de tres pisos.

El ejemplo es el normando, `escenas/pueblos/pueblo1.tscn`. `./sk probar partida3d` compara cada casa, cultivo, planta y bandera con las tablas del juego original.

### Cómo se mira
- **Al lado del original:** `./sk godot revisar_edificio --nombre mina --tamano 1920x1500 -- --cual=mina --hoja`. Arriba, la tira de `original.py`; en el medio, la obra al 17, 50 y 85 % y el terminado, en 3D a la misma escala y con la cámara de juego; abajo, trabajando, de cerca, dañado y muy dañado. Con `--luz=dorada` y `--reino=N`.
- **Suelto:** `--cual=mina --ancho=8 --giro=30 --avance=0.5 --reino=3 --activo --vida=0.2 --termina=vendido --luz=dorada`; el puerto, `--modelo=13..16`. Todo está explicado arriba de `guiones/revisar_edificio.gd`.
- **Una sede:** `--cual=sede --modelo=4`, con el número de su raza; y con `obra_prueba`, `--escena=edificios/edificio1_1 --huella=4`.
- **Antes de que haya escena:** `--cual=/ruta/mina.glb`, sin importar nada. Toma también `mina_lejos.glb`, `mina_obra.glb` y `mina_obra_lejos.glb` si están al lado.
- **La prueba** `./sk probar partida3d` revisa cada escena (nodos, parejas, huella, alto, materiales, triángulos, luces y megas) y juega 20.000 pasos mirando, foto por foto, que cada edificio reciba lo que corresponde: la obra sin saltos, si trabajan, la vida, el motivo por el que se va, y que termine de caerse.
- Nada se sale de la huella más de 0,12; un alero, a más de 0,45 de alto, hasta 0,35.

**Límites, para cada edificio**
- **Terminado: 36.500 triángulos de cerca y 13.000 de lejos**, contando la bandera. El suelo pisado, el humo y las llamas no cuentan. De lejos es `malla.BAJO`, lo que se ve jugando y lo que se paga: apuntá a 11.000. El fuerte tiene 31.504 y 11.290, más 336 de la bandera.
- **Tiempo:** todas las construcciones a la vista, 4 ms. En la partida llena de `costo3d`, vestida entera con copias del fuerte y el pueblo, dan 2,9 en el peor lugar (la ciudad a 14 casilleros) y 2,7 con el mapa alejado y 33 a la vista. Ahí los siete que faltan ya cuentan, cada uno como un fuerte: ninguno puede costar más que él. El milisegundo que queda es para la obra y el derrumbe. Se midió con la PC ocupada a ratos: es una comparación, no el número final.
- **Un solo material**, o dos en lo de una etnia: el `.tres` del edificio, con el atlas de todos y su mapa propio de **1024 x 1024**, y `_suyo.tres`, igual pero con el atlas de la etnia; `normando_viento.tres`, para lo que mueve el viento, o uno propio con el mismo sombreador si la tela es corta y con ése casi no se mueve (`mercado_viento.tres`). Si se arma por piezas, además `NOMBRE_piezas.tres`, que se escribe solo. La prueba acepta cualquiera que use `edificio.gdshader` o `viento.gdshader`. **Sin sombreadores nuevos ni texturas sueltas.**
- **Texturas de todo el juego: 1.024 MB.** Con diez naciones, los 31 edificios que faltan y las tablas de la obra y el derrumbe de todos, casas incluidas, 1.071 si se cargara todo a la vez, y 828 medidos en la partida llena (`arte/normandos/memoria.py`): las naciones comparten el atlas de base, y cada una suma uno chico. Las variantes por etnia están contadas: 1,3 MB cada una, más sus tablas. La obra y el derrumbe del fuerte son 2,19 MB (2,74 con lo que redondea la placa); el tope es 3,5 un edificio grande y 2 uno chico, y lo dice el modelo al terminar. Un mapa propio de 1024 son 1,3 MB; uno de 2048 en cada edificio serían 124 más.
- **Los `.glb` juntos, hasta 6 MB** (el fuerte, 5,0: el número de pieza de cada vértice son 0,8). Lo de la obra va aparte, en `NOMBRE_piezas.glb`. Se comitean cuando el edificio está listo, no en cada prueba: cada commit se sube para siempre.
- **Luces:** hasta dos, sin sombra.
- **Piezas con nodo propio:** hasta unas 25, contando las de lejos. Lo que no gira ni flamea va todo en una malla.
- **Cada etapa de obra**, si se hace a mano: 12.000 y 6.000 triángulos.

## Reglas
- **De lectura para todos:** `arte/normandos/*` (menos tu renglón de `atlas_comunes.py` y tu lugar de `pintar_comunes.py`), `entidades3d.gd`, `edificio3d.gd`, `pueblo3d.gd`, `eleccion.gd`, `mapa3d.gd`, el puente y `sk`. Los toca sólo quien hace G-45. Si una función de `malla.py` te queda corta, escribí la tuya en tu archivo.
- **`arte/normandos/construir.sh` sin argumentos** rehace todo, siempre igual: texturas, pueblo, fuerte y los comunes que haya. Para uno solo, `construir.sh mina`. Dos corridas seguidas tienen que dar los mismos archivos.
- Nada descargado ni generado con servicios de afuera. GPL-3.0-or-later; tu renglón para `docs/LICENCIAS-ARTE.md` va en la respuesta final.
- Blender, Godot y las pruebas. Blender en segundo plano, con `-t 4` y sin pasar de 2 minutos.
- Un render de Blender no vale: se mira en Godot, con la cámara de juego (24 casilleros de ancho, 50°) y de cerca (8), en las dos luces y con al menos tres colores de reino, **siempre al lado del original**.

## Cuándo está listo
1. Lo mira alguien que no lo hizo, con esta vara: moderno, muy detallado, y fiel a la lámina de la enciclopedia y al dibujo del mapa, que van al lado. Silueta, materiales, color de reino, obra, cerca y lejos. Después, en la partida.
2. En una partida, con otros edificios alrededor: en su lugar, sin flotar ni hundirse, y las tres etapas pasan con la obra.
3. `todo`, `partida3d`, `jugar3d` y `detodo3d` en verde, y los triángulos y órdenes de dibujo dentro de los límites. El tiempo de placa lo juzga `./sk probar costo3d`, sólo con la placa libre: si no lo está, se dice "no juzgado".
