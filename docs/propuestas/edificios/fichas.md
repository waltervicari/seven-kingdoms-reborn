# Fichas de los edificios

Qué hay que reconocer en cada edificio, medido en el juego original. **No propone estilo ni materiales:** eso se define aparte, y «Lo que muestra la lámina» sólo describe lo que se ve. Para cada uno hay una hoja en `img/`, con la lámina de la enciclopedia, el dibujo del mapa, el color del reino marcado en rosa, la obra, la mercadería y los cuadros de trabajo.

**La silueta y el lugar de cada parte salen del mapa; el detalle y el carácter, de la lámina.**

Se rehace con `arte/edificios/original.py`: `--fichas` arma las hojas, `--medir` da las cajas y la parte del reino, `--ampliar mina fin x.png 11` saca cualquier cuadro con la regla encima.

## Cómo leer las medidas
- **Lugar:** en casilleros desde el centro de la huella; `x` al este, `z` al sur, igual que en los modelos. El dibujo tiene 32 píxeles por casillero.
- **Ojo con lo que está en alto.** Sólo lo que dice *pie* o *base*, o lo que está a ras del suelo, es un lugar en el piso. Lo demás (puntas, techos, cuernos, carteles, ventanas, templetes) está anotado **donde se ve en el dibujo**: su lugar en el piso queda más al sur, tanto como su alto dibujado. Una punta en z -1,0 que está a 1,4 de alto dibujado va parada sobre z 0,4.
- **Alto dibujado:** los píxeles de una arista vertical, del pie a la punta, divididos por 32. Es un dato. **Alto en 3D:** ese número dividido por 0,64 (el coseno de 50°): con esa altura, la cámara de juego lo muestra tan alto como el dibujo. Lo que dice *a ojo* tiene el pie tapado o borroso: error de hasta el 20 %.
- **El original no tiene una sola cámara.** Con dos aristas del piso en escuadra se calculan la inclinación y el giro; en lo redondo, la inclinación sale del alto sobre el ancho del óvalo. Las tomé a mano sobre el dibujo ampliado, y un píxel de más o de menos cambia el resultado: fábrica 44° (41 a 46), sede normanda 53° (51 a 56), disco de la torre del puerto 62° (56 a 69), posada 63° (56 a 72). La torre de la ciencia cambia adentro del mismo dibujo: 47° en la base y 31° arriba. Por eso los altos no se comparan entre edificios a píxel limpio, y las plantas "chuecas" se cuadran.
- **Altos en 3D, para no perder la escala entre ellos:** torre 3,7; sede normanda 3,5; fábrica de guerra 2,9; fábrica 2,75; posada 2,7; mina 2,35 (el cartel); fuerte 2,2; mercado 1,5; puerto 1,0. Las otras sedes, de 2,5 a 3,6; las guaridas, de 2,0 a 4,2.
- **La sombra** cae al oeste en todos: es un punteado negro y no cuenta como parte del edificio.

## Lo que vale para todos
- **Color del reino:** los índices de paleta 0xE0 a 0xE7 (`Game::init_remap_table`). El porcentaje es sobre los píxeles del edificio terminado, sin sombra ni suelo. En las láminas no hay color de reino: **lo que ahí es un paño liso, pardo u oscuro, en el mapa es lo que se tiñe.**
- **Obra:** cambia al tercio y a los dos tercios de la vida (`Firm::construction_frame`). Mientras dura, el juego suma **cuatro banderas del reino en las esquinas** de la huella (`FLAG-S0`, 9 x 22 píxeles: 0,28 x 0,69 casilleros), dos por detrás del dibujo y dos por delante. El suelo propio (`G`) aparece recién en la etapa 3.
- **Trabajo:** los cuadros pasan de a N pasos de la simulación. Un día son 10 pasos; a la velocidad de fábrica van 12 por segundo.
- **Mercadería:** bultos de 10 x 10 píxeles (0,31), hasta 9 por pila según lo lleno que esté el depósito, y siempre uno por lo menos. En la mina y la fábrica se ven sólo si podés ver la información del edificio (`should_show_info`: es tuyo, o tenés un espía ahí); en el mercado, siempre.
- **Por dónde se sale, en el juego:** por cualquier lado. `World::locate_space` prueba primero el casillero pegado al borde **sur**, en el medio (en los de ancho par, el de la derecha), y de ahí sigue alrededor. La puerta dibujada es adorno: lo que hay que dejar libre es el frente.
- **La luz de las láminas** es de cada escena, y casi todas miran desde el piso; la normanda, desde el aire. Donde tenían texto pintado quedó una zona apenas borroneada (I-10).

## Cómo cae cada uno
![](img/derrumbe.jpg)

La hoja (`original.py --derrumbe`) pone, de izquierda a derecha, el edificio terminado y los **seis cuadros** de `I_FIRMDI.RES` (`FirmDie`, `OFIRMDIE.cpp`; tablas `FDBUILD`, `FDFRAME` y `FDBITMAP`). El primero es el edificio todavía entero.
- **Dura 20 pasos** de la simulación, igual en los 34: 3 por cuadro y 5 el último. A la velocidad de fábrica son 1,7 segundos. Después no queda nada: ni ruina ni mancha.
- **Cuándo:** sólo si estaba **terminado**, y es el mismo derrumbe si lo destruyen, lo venden o lo demuelen (`Firm::deinit`, `OFIRM.cpp`). Una obra, cancelada o destruida, desaparece sin nada. El lugar queda libre en el acto, mientras todavía se dibuja.
- **Qué cuenta el dibujo, y conviene guardar:** no se hunde parejo. Primero se suelta lo alto y lo del color del reino, después se abren las paredes y se ve adentro, y al final quedan un hueco oscuro y pedazos sueltos alrededor. En la **mina** se cae el cartel y el peñasco se desmorona; en la **fábrica** la rueda dentada sale rodando hacia adelante; en el **mercado** los toldos se rasgan y caen, y la arena se borra; en la **torre** los aros y la esfera se vienen abajo hacia la derecha y ruedan; en la **fábrica de guerra** las cuatro torres se vuelcan hacia afuera; en la **posada** se quiebra el techo; en el **puerto** se parte la torre del medio en dos y los muros se quiebran por tramos; en el **fuerte** se vuelcan las armas gigantes y el muro redondo queda como un cuenco; en la **sede normanda** las torres caen hacia afuera y el salón se hunde al medio.
- Lo que gira o arde se detiene en el primer cuadro: el puerto apaga sus fuegos.

---

## 1. Mina
![](img/mina.jpg)

- **Huella** 3 x 3. No se sale: ocupa de x -1,47 a 1,50 y de z -1,22 a 1,50.
- **Lo que la hace reconocible:** 1) el **cartel del reino** en su marco, alto y ancho, sobre dos postes; 2) el **peñasco** pelado que llena la huella; 3) los **rieles blancos en U** por el frente; 4) la **vagoneta** cargada; 5) la **boca** con techito y dintel. Con 1, 2 y 3 alcanza.
- **Volúmenes**

| Qué | Dónde | Medidas |
|---|---|---|
| Peñasco | x -1,3 a 1,0; pico en x 0,45, atrás | alto a ojo 1,1 dibujado (1,7). Es de losas grandes volcadas a la izquierda, con una grieta negra que separa el hombro izquierdo |
| Cartel | del pie (-0,02; 0,84) al pie (1,28; 0,55): mira al sur, apenas al este | postes de 1,52 y 1,39 dibujados (2,35 y 2,15); paño de 1,2 x 0,4 en un marco de 0,08 |
| Boca | jambas en (0,42; 0,78) y (1,0; 0,48) | 0,65 de ancho, 0,65 dibujado (1,0); el techo se mete hacia atrás hasta z -0,25 |
| Entrada chica | x -1,45 a -1,0; z -0,35 a 0,3 | un techo de tablas en bajada y una boca gris al pie |
| Rieles | salen de la entrada chica, pasan por (0; 1,07) y entran a la boca por (0,6; 0,4) | 0,2 a 0,3 entre rieles, con durmientes |
| Vagoneta | centro (-0,65; 0,5) | 0,75 x 0,6, en diagonal, con la carga clara asomando |
| Piedras claras | (1,2; 0,65) y (1,2; 0,9) | de 0,15 a 0,2 |

- **Se entra** por la boca, que mira al sur-sudeste. El frente es el sur.
- **Reino: 6,7 %.** El paño del cartel (90 %) y la chapa del dintel (10 %).
- **Obra:** 1, el peñasco más chico, partido en dos, tierra removida y un banderín alto en (0,9; -0,9 a 0,1). 2, el peñasco completo pero más bajo, el hueco negro de la boca, y dos palos con un travesaño donde va a ir el cartel; el banderín cuelga de la punta. 3, el peñasco final, las dos entradas y los rieles; siguen los palos, sin vagoneta ni cartel.
- **Trabajando** (con obreros y mineral): 2 cuadros de 10 pasos. En el segundo **se enciende la boca** y la luz se derrama sobre las vías (x 0,5 a 1,2; z 0,2 a 1,05). La vagoneta no se mueve.
- **Mercadería:** la materia prima, en la esquina **sudoeste**: x -1,47 a -0,72; z 0,69 a 1,50, en tres filas de tres. En 3D van todos en el suelo (`guia.md`, «La mercadería»). Va justo debajo de la vagoneta: no poner nada ahí.
- **Se confunde con** los riscos y peñascos del terreno, y con las guaridas de piedra (Rokken y Rattus). La salvan el cartel, que tiene que recortarse contra la roca, y los rieles claros.

**Lo que muestra la lámina.** Un cerro de roca oscura y veteada, en capas finas y retorcidas, grises, negras y ocres, que ocupa media pantalla: la mina no está *en* una piedra, está al pie de una montaña. Una grieta alta deja ver adentro un resplandor amarillo verdoso. A los lados, dos palos altos con anillos oscuros, uno derecho y otro caído contra la roca. **Dos vagonetas** de tabla oscura, más anchas arriba que abajo, con cuatro ruedas de rayos y un trozo de mineral gris con brillo de metal; canastos de duelas con más mineral; bochas de roca sueltas. Suelo seco, con matas y pedregullo; luz dura de mediodía y cerros pelados detrás. Escala: no hay gente; la vagoneta, en primer plano, mide un cuarto del cerro.
**No coincide:** está espejada (la boca a la izquierda y las vagonetas a la derecha); no tiene cartel, ni rieles, ni techito; la roca es oscura y en el mapa es clara, rosada y gris.

---

## 2. Fábrica
![](img/fabrica.jpg)

- **Huella** 3 x 3. El edificio la llena sin pasarse: x -1,53 a 1,44; z -1,38 a 1,41. El suelo llega a z 1,56. Lo que se sale es el **humo**: hasta 25 píxeles (0,8) al oeste y 11 (0,35) al norte.
- **Lo que la hace reconocible:** 1) el **techo grande del reino**, un solo faldón volcado hacia la cámara; 2) las **dos chimeneas cuadradas** con su banda, adelante a la izquierda y a la derecha; 3) la **rueda dentada** en el patio; 4) el horno redondo contra el costado izquierdo; 5) el humo.
- **Volúmenes.** Planta de unos 2,4 x 1,8, girada 27° (medido en la obra 2, que muestra las dos paredes), con el frente al sur-sudeste.

| Qué | Dónde | Medidas |
|---|---|---|
| Muro del frente | de (-0,6; 1,4) a (1,25; 0,6) | 0,58 dibujado (0,9), con cornisa clara y cuatro ventanas |
| Chimenea izquierda | al pie de la esquina (-0,45; 1,35) | 0,3 de lado; 1,78 dibujado (2,75); banda del reino arriba y zócalo del reino |
| Chimenea derecha | (1,1; 0,7) | 0,4 de lado; 1,48 dibujado (2,3), con cabezal más ancho; banda y zócalo |
| Torre | detrás del patio, x -0,3 a 0,35 | alero a ojo a 1,3 dibujado (2,0); dos ventanitas; el faldón mide 1,25 x 0,9 |
| Rueda dentada | patio, x -0,44 a 0,62; z -0,25 a 0,62 | 1,05 de diámetro, dientes gruesos y un eje que brilla. A ojo, apenas por debajo de la cornisa del frente |
| Horno | contra el costado oeste, x -1,5 a -0,9; z 0,3 a 1,25 | un medio cilindro acostado de unos 0,75 de diámetro |
| Alas | atrás: izquierda con techo negro, derecha con techo pardo | más bajas que la torre |
| Viga | de la torre (0,35; -0,7) al patio (0,7; 0,1) | inclinada, negra |
| Mástiles | (-1,22; -0,25) y (0,28; -1,05) | dos palos finos del reino, de 0,72 dibujado el que se ve entero |
| Aleros | delante, a los dos lados de la puerta | dos losas claras sobre dos columnas cada una |

- **Se entra** por la puerta de arco del frente, en (0,37; 0,9), entre los dos aleros. Mira al sur-sudeste.
- **Reino: 15,3 %.** El techo (72 %), las bandas de las chimeneas (9 y 6 %), los dos zócalos (9 %) y los mástiles.
- **Obra:** 1, tablones y palos en cruz sobre tierra, un cajón y un mojón rayado. 2, los muros de la caja, sin techo, y la rueda ya puesta en el patio. 3, torre sin techo, ala con techo pardo, horno todavía no; un palo rayado del reino.
- **Trabajando** (con obreros y producción en el último mes): 8 cuadros de 2 pasos. **La rueda gira** todo el tiempo (el movimiento se repite cada 4 cuadros). **El humo** sale de las dos chimeneas en los cuadros 1 a 6: nace, crece, se corre al noroeste y se deshace; en el 7 y el 8 no hay.
- **Mercadería:** el producto, en la misma esquina sudoeste que la mina (x -1,47 a -0,72; z 0,69 a 1,50). Ahí el original la dibuja **encima del horno**: en 3D hay que correr el horno hacia atrás o apoyar la pila delante.
- **Se confunde con** la fábrica de guerra: las dos son grises y echan humo. Ésta es de líneas rectas, con dos chimeneas cuadradas y un techo grande de color; la otra tiene cuatro torres redondas y cuernos.

**Lo que muestra la lámina.** Una planta industrial enorme y sucia. Las dos chimeneas mandan: cuadradas, forradas en hiladas de escamas de metal gris con remate ancho, de siete u ocho puertas de alto; la de al lado del horno es la más alta, igual que en el mapa. Cuerpo de chapas verticales pardo rojizas, con ventanas de marco claro y vidrio rojo encendido, y una puerta roja en el medio bajo dos marquesinas de losa sobre columnas gordas de cemento. Detrás, la **rueda dentada**: una sierra circular de acero parada, hundida hasta el eje, más alta que el muro. Torre de revoque manchado con tres ventanas negras, y un techo fino y acanalado que vuela, visto de canto. Un tubo azul de acero apuntala la torre. Al costado, el horno: un tambor de metal acanalado con aros gruesos. Humo negro contra un cielo blanco, en un valle de piedras.
**No coincide:** está espejada (el horno a la derecha); la rueda está parada, y en el mapa parece acostada; en la lámina las ventanas y la puerta son rojas, en el mapa son oscuras y el rojo es del reino.

---

## 3. Mercado
![](img/mercado.jpg)

- **Huella** 3 x 3. Los objetos llegan a x -1,28 y 1,56, y a z -1,25 y 1,25 (los barriles de adelante, que son parte del suelo, a z 1,7). El **piso de arena** se sale 15 píxeles (0,47) al sur y 8 (0,25) al este.
- **Lo que lo hace reconocible:** 1) los **dos toldos del reino con franjas blancas**, atrás; 2) la **plaza vacía y clara**; 3) los **barriles y cajones** a los costados. Es el único edificio sin paredes, y el más bajo de los que van en tierra.
- **Volúmenes**

| Qué | Dónde | Medidas |
|---|---|---|
| Toldo izquierdo | x -1,19 a 0,06; z -1,12 a -0,28 | baja hacia adelante; dos franjas blancas a lo ancho. Un poste al frente, con el pie en (-0,96; 0,40): 0,83 dibujado (1,3), con un tirante |
| Toldo derecho | x 0,16 a 1,34; z -1,25 a -0,47 | más oscuro y plegado; termina en punta en (0,88; -0,47); una franja blanca quebrada. Un poste, con el pie en (0,68; -0,32) |
| Unión | (0,2 a 0,35; -1,2 a -0,85) | un gancho o punta gris donde se juntan los dos toldos y las sogas; a ojo, el tope del poste alto de atrás |
| Sogas | del centro a la estaca (-0,35; -0,25); de la punta derecha a la estaca (0,9; 0,95); de la esquina este a la estaca (1,5; -0,55) | blancas. Son sogas, no postes: en la obra 3 están sueltas en el piso, y la larga tira su sombra aparte |
| Barriles abiertos | tres adelante a la izquierda: (-1,2; 1,15), (-0,62; 1,05), (-0,85; 1,4); uno a la derecha (1,17; 0,05) | 0,4 a 0,45 de diámetro, con algo brillante adentro |
| Barril cerrado y cajones | barril (-1,33; 0,55); cajones (-1,03; 0,7) y (1,12; 0,5) | 0,35 a 0,4 de lado |

- **Se entra** por el sur, de frente: todo el lado está abierto.
- **Reino: 52,3 %**, la proporción más alta de todos: los dos toldos enteros, menos las franjas. Es sobre los toldos, postes y sogas; los barriles y la plaza, que en el juego son el suelo, no cuentan.
- **Obra:** 1, tablones, un cajón y un banderín a la derecha. 2, estacas, piedras, un rollo de soga, dos barriles, un mazo y un banderín a la izquierda. 3, ya está el piso; los postes sin toldo, las sogas enrolladas en el medio y casi todos los barriles.
- **Trabajando:** no se mueve nada; hay un solo cuadro.
- **Mercadería:** **tres pilas, una por producto**, en la plaza. Cada una es una tira en diagonal de 1,2 x 0,75, de arriba a la izquierda hacia abajo a la derecha. Empiezan en (-0,25; -0,56), (-0,59; -0,19) y (-0,75; 0,25), en el orden en que el mercado tiene los productos. **Chocan con la soga:** el último bulto de la primera pila llega a x 0,94 y la soga pasa por x 0,88. El juego lo dibuja encima; en 3D alcanza con que la soga vaya un poco más al este, o por arriba. El resto de la plaza va libre.
- **Se confunde con** nada, pero es bajo y se pierde: lo sostienen los toldos y el piso claro. Ojo con la obra 3 al lado de un campamento en obra.

**Lo que muestra la lámina.** Una feria del desierto, llena de gente. **Toldos** grandes de lona gruesa azul noche con franjas claras, en punta, tirados con sogas y varas, con caída y panza de tela pesada; varios, uno detrás de otro. Un **camello** peludo cargado con fardos y un rollo de cuero; dos **ánforas** de cerámica pintada con flores, altas como medio hombre; cajones de madera con piedras verdes; toneles de duelas rojizas. Gente de varios pueblos: un guerrero de armadura de láminas y un mercader de túnica y barba, cerrando un trato; atrás, dos soldados dorados con escudos redondos. Piso de arena blanca, cielo celeste muy claro, luz pareja y brumosa. **Es la única lámina con gente de cuerpo entero**, así que da la escala: el borde bajo del toldo pasa apenas por encima de una cabeza, y la punta está a casi dos personas; un tonel llega a la cintura.
**No coincide:** el toldo es uno grande adelante, no dos unidos atrás; el mapa no tiene camello, ánforas ni gente, y sus barriles son mucho más grandes.

---

## 4. Torre de la ciencia
![](img/torre.jpg)

- **Huella 2 x 3** (la única que no es cuadrada). No se sale: x -0,78 a 0,72; z -1,44 a 1,53. Los costados quedan vacíos. En la obra sí se sale: hasta 15 píxeles (0,47) al este y 13 (0,4) al sur.
- **Lo que la hace reconocible:** 1) los **anillos dorados alrededor de una esfera**, que son casi la mitad del dibujo; 2) el cuerpo **redondo, en tres pisos** cada vez más angostos; 3) la **alfombra del reino** que baja por los escalones.
- **Volúmenes.** Todo es redondo, con el eje en x -0,03 y el centro de la base en z 0,95.

| Qué | Dónde | Medidas |
|---|---|---|
| Base | escalones en círculo | 1,5 de diámetro; llega a z 1,5 |
| Primer piso | columnas alrededor de la puerta | 1,35 de diámetro; cornisa a 0,95 dibujado (1,5) |
| Segundo piso | tambor con tres ventanas al frente | 1,35 |
| Remate | borde ancho y negro, con un disco gris que refleja | 1,15 de diámetro; a 1,3 dibujado (2,0) |
| Esfera | centro en (-0,05; -0,75) | 0,48 de diámetro; el centro a 1,7 dibujado (2,65) |
| Anillos | el grande, uno chico inclinado y uno oscuro acostado | 1,25, 0,7 y 1,0 de diámetro; la punta llega a 2,4 dibujado (3,7): **es el edificio común más alto** |

- **Se entra** por la puerta del primer piso, en (0; 0,95). La alfombra baja en abanico hacia el sur-sudeste.
- **Reino: 7,5 %.** La alfombra (87 %) y dos de las tres ventanas del segundo piso.
- **Obra:** 1, tablones, un cajón y un banderín al oeste, fuera de la huella. 2, los escalones y las columnas rotas, con la alfombra ya puesta y palos atados. 3, los dos pisos y el remate, con un andamio de palos arriba; faltan la esfera, los anillos y el color de las ventanas.
- **Trabajando** (con científicos y un tema elegido): 10 cuadros de 2 pasos. **Los anillos giran** sobre el eje vertical: en los diez dan media vuelta, que se ve como un giro continuo; en el 4 quedan de canto y en el 8 de frente. La esfera casi no cambia. Quieta queda como en el 10.
- **Mercadería:** no tiene.
- **Se confunde con** la torre del puerto (redonda y en pisos, pero baja y en el agua) y con la guarida Holgh (torre de piedra, pero cuadrada). La diferencia son los anillos: si no se leen, no es la torre.

**Lo que muestra la lámina.** Un templete redondo, solo en una llanura dorada. **Los anillos** son de un metal pulido entre oro y plata verdosa, gruesos y espejados; giran sobre un eje que atraviesa la **esfera**, plateada, calada con agujeros regulares como un instrumento de precisión. Abajo, piedra labrada en hiladas finas, con vuelo en cada cornisa; **columnas** ásperas color ladrillo con base y capitel cuadrados; adentro, paneles con dibujos geométricos. Tres escalones redondos, con una franja más oscura al frente, que es la alfombra del mapa. A los lados, **dos obeliscos negros pulidos** que terminan en una bola de cristal oscuro, sobre pedestales de piedra: algo más de la mitad del edificio, a ojo. Atardecer amarillo, cielo pesado, pasto dorado. Escala, por la puerta: el templete mide unas cuatro puertas de alto con los anillos.
**No coincide:** los obeliscos no están en el mapa y no entran en la huella; en la lámina las columnas dejan ver a través, y en el mapa el primer piso es macizo; los anillos de la lámina son proporcionalmente más chicos.

---

## 5. Fábrica de guerra
![](img/guerra.jpg)

- **Huella** 3 x 3. Entra holgada: x -1,22 a 1,19; z -1,47 a 1,44. La senda de tierra se sale 6 píxeles al sur y 4 al oeste.
- **Lo que la hace reconocible:** 1) los **cuernos del reino** en lo más alto; 2) las **cuatro torres redondas** con su anillo de color y su cucurucho; 3) el **fuego adentro de las torres**; 4) el porche a dos aguas sobre el portón oscuro.
- **Volúmenes.** Girada unos 20 a 30° (a ojo), con el frente al sur-sudoeste.

| Qué | Dónde | Medidas |
|---|---|---|
| Torre este | pie (0,9; 0,9), punta (0,92; -1,0) | 0,5 de ancho; 1,85 dibujado (2,9) |
| Torre sur | pie (0,43; 1,3), punta (0,45; -0,16) | 0,4 de ancho; 1,45 dibujado (2,25) |
| Torre oeste | punta (-1,05; -0,62) | como la sur; pie tapado, a ojo en (-1,05; 0,85) |
| Torre norte | punta (-0,77; -1,41) | como la este; pie tapado |
| Cuerpo | escalonado: abajo x -1,0 a 0,2; un piso alto con techo a dos aguas; una casilla encima | la casilla llega a ojo a 1,4 dibujado (2,2) |
| Cuernos | se ven en (-0,5 a -0,25; -1,47 a -1,1) y (-0,06 a 0,19; -1,34 a -0,97); van sobre la casilla, parada en x -0,2, z 0,3 a ojo | ramificados; suman 0,35 (0,55): el conjunto llega a unos 2,75 |
| Ventana larga | piso alto, (-0,47 a -0,12; -0,19 a 0,09) | tres tramos del reino |
| Porche | x -0,6 a 0,2; z 0,42 a 1,0 | un techito claro a dos aguas, adelantado |
| Portón | debajo, (-0,95 a -0,3; 0,75 a 1,3) | oscuro |

 Cada torre, de abajo arriba: jaula de barrotes, dos polleras claras de teja, un cilindro (el anillo del reino) y el cucurucho.
- **Se entra** por el portón: mira al sur-sudoeste, y la senda sale hacia la esquina sudoeste.
- **Reino: 8,7 %.** Los cuatro anillos (71 %), los cuernos (17 %) y la ventana (12 %).
- **Obra:** 1, tablones y piedras con dos palos rayados y un cajón claro. 2, la planta baja con el portón y dos torres sin techo, como jaulas vacías; un banderín alto. 3, el cuerpo casi entero sin casilla ni cuernos, una sola torre techada, y un travesaño con cuatro trapos del reino por delante.
- **Trabajando** (mientras fabrica un arma): 4 cuadros de 2 pasos, **sólo fuego**, el que se ve por las ranuras de las torres: la oeste, en (-0,94; 0,64), arde en los cuatro; la sur, en (0,35; 1,15), se enciende en el 2 y tiñe de naranja el pie; la este, dos rendijas rojas en (0,7; 0,62) y (0,9; 0,67), crece del 1 al 3. Quieta, está toda apagada.
- **Mercadería:** no tiene.
- **Se confunde con** la fábrica (ver arriba) y, de lejos, con una sede de cuatro torres. Los cuernos no los tiene nadie más: tienen que recortarse contra el fondo.

**Lo que muestra la lámina.** Un lugar siniestro: herrería y fortaleza a la vez. Las torres son **hornos**: jaulas cilíndricas de hierro acanalado y ennegrecido, con fuego naranja vivo que se ve por las ranuras y alumbra el metal. Arriba, dos polleras de escamas de bronce, un cuello blanco con una ventana y un sombrero cónico de las mismas escamas. El cuerpo es de paneles de chapa gris repujada, con techos de escamas de bronce muy empinados. En la punta, **dos cuernos retorcidos** y ramificados, como de árbol o de dragón, grises. Un **portón de granero** altísimo de tablas rojizas, con una faja de hierro lisa, bajo un gablete en punta. Al lado, un tramo de pared con una textura gris de remolinos. Humo negro, cielo azul violeta de anochecer, suelo helado con una mata seca. Escala: las torres miden casi tres portones, y el portón es para máquinas, no para personas.
**No coincide:** en la lámina los cuernos son grises y el cuello de las torres es blanco: en el mapa los dos son del reino. El porche del mapa es claro y el de la lámina, de bronce oscuro. El resto coincide, hasta el lado del portón.

---

## 6. Posada
![](img/posada.jpg)

- **Huella** 3 x 3, pero ocupa menos: x -1,06 a 1,16; z -1,56 a 1,44. Sólo la chimenea se sale, 2 píxeles al norte.
- **Lo que la hace reconocible:** 1) la **casa alta con techo de tablones** al lado de una **terraza ancha con escalones**: un alto y un bajo; 2) las **dos bolas blancas** de las esquinas de la terraza; 3) los **carteles**; 4) la chimenea con banda.
- **Volúmenes.** Girada 28°.

| Qué | Dónde | Medidas |
|---|---|---|
| Casa | frente de (-0,98; 0,65) a (-0,12; 1,08); se va hacia atrás | alero 1,13 dibujado (1,75); punta del hastial 1,47 (2,3). La planta baja es apenas más ancha que la alta |
| Techo | a dos aguas; la cumbrera va del frente hacia el nordeste | cuatro o cinco tablones enormes, curvos, uno sobre otro |
| Chimenea | (0,17; -1,56 a -1,1) | 0,25 de lado; llega a ojo a 1,75 dibujado (2,7) |
| Terraza | esquinas (-0,1; 0,35), (0,5; 0,6), (1,0; -0,2) | piso a 0,5 dibujado (0,75); baranda con paneles del reino adelante y atrás |
| Escalones | dan la vuelta por el sur y el este | tres; el borde va de (-0,12; 1,13) a (0,5; 1,42) y a (1,13; 0,38) |
| Bolas | se ven en (0,5; 0,5) y (1,03; -0,28); los pilares van en las esquinas de la terraza, (0,5; 1,15) y (1,03; 0,35) | 0,17 de diámetro, con el centro a 0,65 dibujado (1,0) |
| Cartel del frente | se ve en (-0,78 a -0,3; 0,05 a 0,42), sobre la fachada, arriba de la puerta | 0,55 x 0,25, enmarcado, con garabatos claros; a 0,63 dibujado (1,0) |
| Cartel de atrás | (0,45 a 0,93; -0,95 a -0,35) | cuelga de un marco |
| Piedras | de (-1,0; 1,0) a (-0,1; 1,35) | un sendero de lajas grises delante de la puerta |

- **Se entra** por la puerta de la casa, en (-0,52; 0,85), que mira al sur-sudoeste; por la terraza se sube desde el sur y el este.
- **Reino: 5,2 %**, repartido en trozos chicos: los dos paneles de la baranda (48 %), el cartel del frente (23 %), la banda de la chimenea (15 %) y el cartel de atrás (13 %).
- **Obra:** 1, tablones, cajón y banderín a la derecha. 2, los muros de la planta baja y la escalinata terminada, con un arco de piedra atrás; banderín al medio. 3, la casa entera con el techo a medio poner, y la terraza sin barandas ni bolas, entre andamios.
- **Trabajando:** no se mueve nada; hay un solo cuadro. La chimenea no echa humo.
- **Mercadería:** no tiene.
- **Se confunde con** una **casa de pueblo**, y es el mayor riesgo de los siete: una casa con techo a dos aguas y chimenea. La separan la terraza con escalones, las bolas y los carteles, y el tamaño: tres casilleros contra uno.

**Lo que muestra la lámina.** Una taberna de cuento, torcida y gorda, en el campo. Planta baja de **piedra encalada en talud**, más ancha abajo, con una puerta de arco de dos hojas entreabierta y molduras hondas. Arriba, tablas verticales desparejas y descascaradas; la ventana del hastial está metida en un marco de madera con forma de ataúd. **El techo son tablones curvos** gruesos como troncos, que rebalsan el alero en ondas. El cartel es un panel de madera con marco de ladrillo, inclinado hacia abajo para que se lea desde la calle: vacío. La terraza se apoya en **arcos de piedra manchada** sobre postes de madera, y abajo hay una galería abierta, con un banco de madera al costado; en el pilar, la bola de piedra blanca. Afuera, una **fuente** de piedra clara con el agua saltando, una pirca y matas de flores amarillas. Mañana tibia, cielo claro. Escala: la casa mide unas tres puertas y media.
**No coincide:** la fuente no está en el mapa; debajo de la terraza el mapa muestra pared y la lámina, arcos; los tres ventanucos del costado en el mapa casi no se ven. Lados y proporciones coinciden.

---

## 7. Puerto
![](img/puerto.jpg)

- **Huella** 3 x 3 en el agua, con un casillero de tierra: el del medio del lado de atrás (`can_build_firm`). No se sale más de un píxel, salvo las llamas del que mira al norte (11 píxeles).
- **Cuatro dibujos para un mismo edificio.** La letra dice hacia dónde está el **mar**, y ahí se abre la boca: S (modelo 13), E (14), W (15) y N (16). La torre del centro se ve igual en los cuatro, con la puerta siempre hacia la cámara (cambia el tramado, no la forma): **lo que gira es el muelle**. Con un solo modelo girado, la torre gira con él; como es redonda y tiene arcos todo alrededor, no debería notarse, pero la puerta conviene que sea un arco más. Se dibuja por debajo de las unidades: los barcos pasan por encima.
- **Lo que lo hace reconocible:** 1) la **U de muelle blanco** sobre el agua; 2) la **torre redonda** en el medio, con sus dos aros de color; 3) los **dos fuegos** de la boca.
- **Volúmenes**, mirando al sur

| Qué | Dónde | Medidas |
|---|---|---|
| Muelle | tres lados: x -1,2 y 1,2, y z -1,0 | 0,25 a 0,3 de ancho; 0,15 dibujado sobre el agua (0,25) |
| Cubos de las esquinas | (±1,2; -1,2) y (±1,2; 1,1) | 0,3 de lado, con un hueco cuadrado arriba |
| Torre | base centrada en (0; 0,1) | 1,0 de diámetro; dos pisos de arcos; el disco de arriba 0,58; 0,65 dibujado (1,0) |
| Pilares del fuego | (-0,65; 1,0) y (0,67; 1,0) | 0,4 de lado, 0,25 dibujado (0,4); la llama suma 0,6 (0,9) |
| Boca | entre los dos pilares | 0,9 |
| Postes de tierra | (-0,37; -1,1) y (0,4; -1,1) | 0,17 de ancho; dejan un paso de 0,6 |

 **Entre el muelle y la torre se ve el agua**: no hay piso.
- **Se entra** por tierra entre los dos postes del reino, y por mar por la boca de los fuegos.
- **Reino: 11 %.** Los dos aros de la torre (44 %), el borde de los pilares del fuego (30 %) y los postes de tierra (25 %).
- **Obra:** 1, cuatro cubos sueltos, palos con sogas, y en el medio una balsa con cuatro pilotes de punta roja. 2, el muelle casi entero, con huecos, y la base de la torre entre andamios. 3, el muelle terminado, el primer piso de la torre con su aro, y los braseros puestos pero apagados.
- **Trabajando: siempre** (`FirmHarbor::is_operating` devuelve 1). 3 cuadros de 2 pasos: las dos llamas. No hay puerto quieto.
- **Mercadería:** no la muestra, aunque comercia.
- **Se confunde con** nada. El riesgo es otro: que el agua de adentro no se vea y parezca un patio.

**Lo que muestra la lámina.** Un puerto de piedra blanca y gris, muy trabajada, sobre un mar calmo. La **torre** es una fortaleza redonda: un cuerpo ancho con puertas de arco y columnas adosadas, una galería de ventanitas, un aro oscuro, y otro cuerpo más chico igual encima. El muelle es alto y macizo, y su pared de afuera tiene **arcos por donde pasa el agua**. En la boca, dos pilares delgados con un brasero de hierro y fuego. Un galeón de velas amarillas entra por la boca y apenas cabe; hay otro amarrado adentro, un barco de rollo en la proa cargado con toneles, y más afuera. Rocas, costa rojiza y flores amarillas en primer plano; tarde azul violeta. Escala, por el galeón: los pilares llegan a media vela, y la torre pasa la punta del mástil.
**No coincide:** en la lámina el muelle es bastante más alto y los pilares del fuego son delgados; la torre está pegada a un muelle, no en el medio; los arcos del muelle en el mapa se ven sólo en los que miran al este y al oeste.

---

## 8. Fuerte
![](img/fuerte.jpg)

- **Huella** 3 x 3. No se sale: x -1,44 a 1,44; z -1,28 a 1,34. Es el mismo dibujo para las diez naciones.
- **Lo que lo hace reconocible:** 1) la **torre blanca con techo del reino** en el medio y las tres más bajas alrededor, de alturas distintas; 2) el **muro redondo** de piedra que las abraza; 3) la **hilera de armas gigantes** a la izquierda; 4) el portón blanco con su faja y el escudo al lado.
- **Volúmenes**

| Qué | Dónde | Medidas |
|---|---|---|
| Muro | óvalo de x -1,37 a 1,35 y z -0,45 a 1,33 | 0,4 dibujado (0,6) |
| Torre blanca | esquina del frente en (0; 0,42) | 0,7 de ancho; alero a 1,07 dibujado (1,65); el techo, un faldón de 0,87 x 0,6, llega a ojo a 2,2. Dos balcones techados: uno al oeste y otro al sur |
| Caseta noroeste | techo x -1,03 a -0,5; z -0,87 a -0,35 | de madera |
| Caseta del frente | techo x -0,69 a 0,03; z -0,09 a 0,37 | pegada al muro por dentro; una ventana |
| Caseta este | techo x 0,53 a 1,28; z -0,5 a -0,09 | |
| Portón | de (0,2; 1,18) a (0,8; 0,95) | dos hojas en arco, 0,6 dibujado (0,95); dos postes de 1,1 dibujado (1,7) |
| Escudo | (1,28; 0,45) | 0,3 x 0,5, apoyado en el muro |
| Armas | en fila sobre el muro oeste, de (-1,35; 0) a (-0,8; 0,9) | llegan a z -1,0: 1,25 dibujado (1,95) |

- **Se entra** por el portón, que mira al sur-sudeste. La senda sale hacia el sudeste.
- **Reino: 27,9 %.** Los cinco techos (76 %), la faja al pie de las armas (10 %), la faja del portón, los postes y el escudo.
- **Obra:** 1, tablones, cajón y piedra rota. 2, el muro entero, con el hueco del portón y pozos para las torres; dos palos rayados. 3, la torre blanca sin techo, la caseta del frente, el portón con una sola faja y las primeras armas.
- **Trabajando:** no se mueve nada; hay un solo cuadro. **Mercadería:** no tiene.
- **Se confunde con** la sede normanda (piedra, torres, techos del reino) y con la fábrica de guerra. El fuerte es bajo y redondo, con techos en faldón, no en punta.

**Lo que muestra la lámina.** Un fortín de frontera hecho con lo que había, y **armas del tamaño de árboles**. Contra el muro se levantan, atadas a un travesaño, **lanzas y un hacha doble con hojas de acero martillado, que asoman por encima de la torre**; eso son las formas blancas que en el mapa parecen estacas. Los dos postes del portón también son lanzas, con una vaina de metal herrumbrado bajo la hoja. El portón es de tablas blanqueadas y gastadas, en arco, con una chapa parda en cada hoja. El **escudo** es de cometa, plateado, con el centro de cuero, y mide tres cuartos del portón. Muro de bloques enormes, sin labrar y oscuros. Casetas de tablas pardas y rojizas mal emparejadas, con techos de una sola caída apoyados en puntales flacos; la torre, de madera gris. Pradera dorada, cielo de tormenta que se abre, bosque al fondo.
**No coincide:** está espejada (el escudo a la izquierda y las armas a la derecha); los techos son de tabla gris y en el mapa, tejas del reino; en la lámina la torre es de madera, en el mapa es blanca y parece de piedra. El fuerte ya hecho en 3D tomó las armas por una empalizada y el escudo por uno redondo.

---

## 9. Sede del poder normanda
![](img/sede_normanda.jpg)

- **Huella** 4 x 4, y se sale por los cuatro lados: 9 píxeles (0,3) al oeste, 10 al este, 3 al norte y 10 al sur. El suelo, 16 (0,5) al este y al sur.
- **Lo que la hace reconocible:** 1) las **torres redondas blancas con almenas**, una en cada esquina, y el torreón más ancho en el medio; 2) el **techo grande del reino**; 3) las **dos agujas** cónicas; 4) la muralla con su cinta de color.
- **Volúmenes.** Un cuadrado girado 26°, con una esquina hacia la cámara.

| Qué | Dónde | Medidas |
|---|---|---|
| Torre sur | pie (0,6; 2,15), la más cercana | 0,7 de ancho; 1,73 dibujado (2,7) |
| Torre oeste | pie (-1,85; 1,22) | 0,65; 1,64 (2,55) |
| Torre este | pie (1,95; 0,05) | 0,6; 1,5 (2,35) |
| Torre norte | (-0,2); tapada | llega a z -2,1 |
| Torreón | centro x 0,6; z -2,0 a -1,05 lo que se ve | 0,7 de ancho, sobre una base cuadrada con almenas; es el punto más alto, a ojo 3,5 |
| Murallas | entre las torres | 0,85 dibujado (1,3), con almenas y cinta |
| Salón | en L alrededor de la base del torreón | techo del reino de x -1,1 a 1,65; dos buhardillas al este |
| Agujas | puntas en (-0,86; -1,16) y (0,62; -0,65); pies a ojo en (-0,8; 0,5) y (0,62; 1,05), a los dos lados del frente del salón | torrecitas flacas y claras de 0,25 a 0,35, con cono del reino; 1,7 dibujado (2,65) |
| Portón | muralla sudoeste, (-0,75; 1,2 a 1,85) | con puente levadizo y dos cadenas; llega a (-0,7; 1,95) |

- **Se entra** por el portón, que mira al sur-sudoeste.
- **Reino: 20,2 %.** El techo con las dos agujas (80 %) y la cinta de las dos murallas (18 %).
- **Obra:** 1, muralla apilada y piedra suelta, con la cinta apoyada en un costado. 2, dos murallas y dos torres sin almenas, patio vacío con escalera de mano y cajón. 3, las cuatro torres sin almenas y el salón con techo gris; andamios donde va el torreón; faltan las agujas.
- **Trabajando:** no se mueve nada; hay un solo cuadro. **Mercadería:** no tiene.
- **Se confunde con** el fuerte: ésta es cuadrada, más alta y blanca, con torres iguales en las esquinas.

**Lo que muestra la lámina.** El castillo visto desde el aire: es la lámina más parecida al dibujo del mapa. Muralla larga de **sillares oscuros en hiladas**, con una cornisa clara que es la cinta de color del mapa. Torres redondas de tres cuerpos: abajo, ventanas altas de arco; un anillo saliente; piedra a la vista, y un remate más ancho con almenas. Patio de pasto. **Dos torrecitas delgadas** con aguja facetada y clara flanquean el frente del salón, que tiene techo a dos aguas empinado de placas claras, y buhardillas. Al fondo, el torreón redondo sobre un cuerpo cuadrado almenado. Portón de tablas oscuras y un camino de tierra naranja. Alrededor, lomas verdes suaves con neblina y sombras largas: luz de mañana. Escala: la torre de adelante mide entre dos y tres portones.
**No coincide:** el castillo de la lámina es alargado y en el mapa es cuadrado; la piedra es oscura y en el mapa las torres son blancas; techos y agujas claros, y en el mapa, del reino. No hay puente levadizo.

---

# Las otras nueve sedes

Las diez sedes del poder comparten esto, y no se repite en cada una:
- **Huella** 4 x 4. La obra tiene tres etapas; terminadas, **no se mueve nada** y no apilan mercadería.
- Van giradas unos 25° (26° medido en la normanda; las demás, a ojo), con una esquina hacia la cámara y **la entrada al sur-sudoeste**, menos la egipcia, que mira al este-sudeste.
- La **primera etapa** es casi igual en todas: piedra suelta, tablones en cruz, un cajón y un palo o banderín, con un par de piezas propias de la nación. Se anota sólo lo propio.
- Los altos son del punto más alto, a ojo.

## 10. Maya
![](img/sede_maya.jpg)

- **Se sale:** el edificio no; el suelo de tierra, 33 píxeles (1,0) al oeste, 12 al este y 23 (0,7) al sur. **Alto** 2,2 dibujado (3,4).
- **La hacen reconocible:** 1) la **pirámide escalonada** con la **escalera central** larguísima; 2) el templete en la punta con su cresta del reino; 3) las bandas de color en los escalones; 4) los dos templetes laterales, cada uno con su escalera.
- **Volúmenes.** Pirámide de tres escalones en x -0,9 a 1,0; escalera de (-0,95; 1,7) a (-0,3; -0,8), de 0,3 de ancho; templete en (-0,1; -1,9 a -0,95). Dos macizos inclinados a los lados de la escalera, en (-1,25; 1,0) y (-0,25; 1,5). Plataforma este, la más grande, con templete en (1,15; -0,1) y escalera hasta (0,75; 1,75); plataforma oeste con templete en (-1,1; -0,9) y escalera hasta (-1,75; 0,7).
- **Reino: 7,2 %.** Las bandas de los dos escalones de arriba (67 %), la cresta del templete (18 %) y los bordes de los techos laterales (15 %).
- **Obra:** 1, una hilera de bloques. 2, la pirámide hasta el segundo escalón, con bloques encima y un banderín. 3, la pirámide completa con su escalera y media plataforma este, sin templetes.
- **Se confunde con** la guarida Rattus, que también es piedra en escalones, pero redonda. Acá todo es recto.

**Lo que muestra la lámina.** Una pirámide de **lajas pardas finísimas**, apiladas en seco, con cada escalón en talud; la escalera es un tobogán de piedra gastada, empinado hasta el vértigo, entre dos contrafuertes. Arriba, un templete con tres arcos enmarcados de blanco y techo de teja anaranjada en trapecio. Atrás hay otra pirámide igual y templetes sueltos: es una ciudad. Claro húmedo entre abetos, niebla verde azulada, el sol de frente encandilando y sombras largas. Escala: la pirámide mide ocho o nueve puertas de los templetes de al lado.
**No coincide:** sin bandas de color; el techo del templete es de teja y en el mapa es una cresta calada del reino.

## 11. Griega
![](img/sede_griega.jpg)

- **Se sale** 2 píxeles; el suelo, 12 (0,4) a los costados y 10 al sur. **Alto** 2,0 dibujado (3,1); la columna con su cornisa, 1,0 (1,55).
- **La hacen reconocible:** 1) el **templo de columnas blancas** con frontón; 2) el **techo enorme a dos aguas**, que es la mitad del dibujo; 3) la escalinata al frente; 4) los árboles a los costados.
- **Volúmenes.** Templo de (-1,2; 0,4) a (1,2; -1,8), con seis columnas al frente y el techo en dos tramos. Escalinata de (-1,3; 0,95) a (0; 1,4). Dos pórticos chicos con techito: uno al oeste, (-1,45; 0,4), y otro adelante a la derecha, (0,75; 1,1). Al este, un templete con el techo del reino en (1,4; -0,2). Un cantero con cerco y árboles cierra el costado este, y otra fila de árboles el oeste.
- **Reino: 6,1 %.** El frontón (35 %), el techo del templete este (31 %), y en pedacitos las puntas del techo, las metopas del friso y los frentes de los pórticos.
- **Obra:** 1, dos columnas acostadas. 2, la escalinata y las columnas paradas, sin techo, y los templetes laterales ya hechos. 3, el templo cerrado con losa plana y andamio arriba, canteros y árboles plantados; faltan el techo y los pórticos.
- **Se confunde con** la persa (columnas al frente). Ésta tiene techo a dos aguas; la otra es un cubo.

**Lo que muestra la lámina.** Un templo dórico en lo alto de una loma, visto desde abajo. **Mármol gris veteado**, columnas acanaladas y panzonas, un friso con cuadros oscuros y un **frontón lleno de figuras talladas**. En las puntas del techo, adornos en forma de V. Adelante, dos portales macizos con techo de teja roja y su propio frontón tallado. Pasto amarillo al sol, tierra removida y, en primer plano, una sombra enorme. Cielo pálido. Escala: el templo mide algo más de dos columnas de alto.
**No coincide:** el frontón de la lámina es de figuras y el del mapa, un paño del reino; las columnas del mapa son blancas; el cantero del mapa no se ve.

## 12. Vikinga
![](img/sede_vikinga.jpg)

- **Se sale** 3 píxeles al oeste, 6 al este y 7 al sur; el suelo, 22 (0,7) al oeste. **Alto** 1,7 dibujado (2,65) en la punta del frente.
- **La hacen reconocible:** 1) la **casa larga de techo empinado** con **puntas blancas cruzadas** en la cumbrera; 2) las **sogas del reino** que atan el techo; 3) la hilera de **escudos** en el alero; 4) las dos chozas bajas y redondeadas; 5) la cerca de piedras.
- **Volúmenes.** Casa de (-0,4; 1,5) a (1,1; -1,2); cumbrera de (-0,8; 0) a (0,8; -1,7), con cuatro cruces. Puerta en (-0,4; 1,2), con dintel de madera y, encima, una cabeza blanca en (-0,65; 0,35). Cinco escudos en el alero este. Choza oeste en (-1,6; 0,4); choza este, con dos lomos, en (1,2; 1,1) y (1,5; 0,2). La cerca corre de (-1,5; 1,3) a (0,5; 2,0) por el frente.
- **Reino: 8,4 %.** Las sogas de los tres techos y el centro de los escudos.
- **Obra:** 1, un montón de piedras y un banderín largo. 2, los dos frentes de la casa y las costillas del techo, sin cubierta. 3, el techo cubierto de blanco, sin sogas ni puntas; escudos puestos, choza este sin techo y cerca.
- **Se confunde con** la posada (casa a dos aguas); la separan el largo, las puntas y los escudos.

**Lo que muestra la lámina.** Una casa larga en plena **tormenta de nieve**. Paredes de madera negra embreada con tallas claras apenas visibles; techo de paja gruesa blanqueada por la nieve, **sujeto con sogas oscuras y piedras colgadas**; en la cumbrera, hojas de metal en punta; en el alero, seis **escudos redondos plateados** con el centro oscuro. La puerta entera es un rectángulo de **luz ámbar**: adentro hay fuego. A los lados, chozas de troncos con el mismo techo atado. Una cerca baja de bloques negros y un pino cargado. Azul frío alrededor y un solo punto cálido.
**No coincide:** en el mapa no hay nieve ni luz en la puerta; la cabeza blanca sobre la puerta no se distingue en la lámina; las sogas son oscuras.

## 13. Persa
![](img/sede_persa.jpg)

- **Se sale** 13 píxeles (0,4) al sur, por una escalera; el suelo, 17 al oeste. **Alto** 1,85 dibujado (2,9).
- **La hacen reconocible:** 1) el **cubo claro con almenas del reino** todo alrededor; 2) el **pórtico de cuatro columnas** de capitel gordo, con un abanico calado encima; 3) la **plataforma con escaleras en rampa**; 4) los dos pedestales blancos escalonados.
- **Volúmenes.** Cubo de (-1,4; 0,2) a (1,8; -1,8), con el frente entre dos pilares altos, en (-1,05; 0,3) y (0,45; 0,9). Techo plano hundido. Plataforma alrededor, de 0,4 dibujado, con la escalera del frente entre (-1,0; 0,9) y (1,4; 2,1), y otra al este. Pedestales en (-1,7; 0,7) y (0,35; 1,8), con una bola blanca arriba.
- **Reino: 7,4 %.** Las almenas (78 %) y los bordes de las escaleras.
- **Obra:** 1, bloques sueltos. 2, la plataforma con su borde de color y unas columnas. 3, columnas con capitel y tres esquinas de pared; bloques apilados adentro.
- **Se confunde con** la griega (ver arriba) y con la egipcia (techo plano, claro).

**Lo que muestra la lámina.** Un palacio de **piedra ocre tallada**, solo en un desierto con montañas rosadas. Almenas escalonadas en punta, como dientes; una faja verde acanalada bajo la cornisa; paneles verticales granate; en el medio, un **sol calado** que deja pasar el cielo. Columnas finas con **capiteles dobles de espirales doradas**. Rampas con escalones a los dos lados y paños de mosaico verde y granate. Adelante, **un fuego enorme** sobre el pedestal blanco escalonado, que tiñe de naranja media fachada; atrás, otro pabellón igual con su propio fuego.
**No coincide:** en el mapa los pedestales están apagados; el verde y el granate casi no se ven.

## 14. China
![](img/sede_china.jpg)

- **Se sale** 2 píxeles; el suelo, 10 al sur. **Alto** 1,55 dibujado (2,4) la torre de adelante; el salón, a ojo, 1,9 (3,0).
- **La hacen reconocible:** 1) el **gran techo doble de puntas levantadas**; 2) las **cuatro torres rojas con pabellón** en las esquinas; 3) el **patio amurallado** con la escalera del reino en el medio.
- **Volúmenes.** Torres, más angostas arriba, en (-1,65; 0,9), (0,7; 1,8), (1,75; 0,2) y (-0,95; tapada), de 0,4 de ancho. Salón de (-1,1; 0) a (1,3; -1,5), con dos techos uno sobre otro y cumbrera dorada. Escalera de (-0,3; 0,9) a (-0,1; 0). Portón claveteado en (-0,55; 1,1) y dos estatuas claras sobre pedestal, en (-1,2; 1,1) y (-0,1; 1,5). Dos pabellones chicos a los costados.
- **Reino: 4,4 %.** Sólo la escalera (78 %) y los dos pedestales (22 %). **El rojo de las torres es fijo**: no cambia con el reino. Con otro color, esta sede casi no dice de quién es.
- **Obra:** 1, tacos de madera. 2, el patio amurallado con la escalera, y postes. 3, el salón hasta el primer techo, con andamios; faltan torres, portón y estatuas.
- **Se confunde con** la japonesa (techos en capas). Ésta es ancha, con patio y torres; la otra es una sola torre de muchos techos.

**Lo que muestra la lámina.** Amanecer amarillo detrás de un palacio con muralla. Torres altas de **paneles oscuros enmarcados en madera clara**, que se angostan, y arriba un farol de columnas doradas con techo de puntas. Muralla de ladrillo gris, **portón de tablas con flores doradas**, y a los lados dos **guardianes de bronce** enroscados sobre pedestales. El salón: columnas doradas, ventanales de papel encendidos, y techos rojizos curvos con cantos dorados y dos bolas en la cumbrera. Suelo de tierra verdosa con niebla. Todo a contraluz.
**No coincide:** casi nada; la escalera roja del patio apenas se ve, y la pared de las torres es más negra que roja.

## 15. Japonesa
![](img/sede_japonesa.jpg)

- **No se sale**; el suelo, 9 píxeles al este. **Alto** 2,3 dibujado (3,6), casi todo techo.
- **La hacen reconocible:** 1) la **torre de cinco techos** grises, uno sobre otro, cada vez más chicos; 2) el gran **hastial triangular** del frente; 3) la **base de piedra en talud** con la escalera y los dos aros del reino.
- **Volúmenes.** Base de (-1,6; 0,9) a (1,4; 0,2), con la esquina en (0,15; 1,95); de 0,8 dibujado. Escalera en (-0,9; 1,0 a 1,9). Aros en (-1,2; 0,85) y (-0,2; 1,35), de 0,25 de diámetro. Techos centrados en (0,1); la punta en (0,2; -1,8). Dos depósitos blancos: uno al oeste, (-1,65; 0,4), y otro, más largo, al este, (1,3; 1,1). Una soga azul gruesa cuelga del borde este de la base, con tiras quebradas del reino.
- **Reino: 5,7 %.** La escalera (52 %), las tiras de la soga (25 %) y los aros (22 %).
- **Obra:** 1, pilas de tablas claras. 2, la base entera, vacía, con la soga y sus tiras. 3, la torre hasta el cuarto techo, con el último piso entre andamios; los aros sí, la escalera no.
- **Se confunde con** la china (ver arriba).

**Lo que muestra la lámina.** Un castillo **sobre un mar de nubes**, de noche o al alba. Techos de teja negra con cantos claros y adornos de metal en las puntas; paredes color crema con zócalo de madera oscura y **ventanitas enrejadas encendidas** en cada piso; un hastial blanco enorme. La base es de piedra pulida en pendiente. Los dos aros son **argollas de piedra** más altas que una persona, y la soga es un **cordón trenzado** gigante que rodea el basamento. Escalera de piedra clara que baja hasta perderse en la niebla. Cielo azul petróleo revuelto.
**No coincide:** los techos del mapa son grises; argollas y escalera son de piedra y en el mapa, del reino.

## 16. Egipcia
![](img/sede_egipcia.jpg)

- **Se sale** 12 píxeles (0,4) al norte, por los mástiles, 5 al oeste y 7 al sur. **Alto** 1,6 dibujado (2,5) la torre de adelante; los mástiles, 2,3 (3,6).
- **La hacen reconocible:** 1) las **torres macizas en talud** con cornisa del reino; 2) los **mástiles altos en pares**, con banderas; 3) los **dos obeliscos dorados**; 4) el color de arena de todo.
- **Volúmenes.** Plataforma de (-2,15; 1,1) a (0,15; 2,1) y al este. Cuatro torres en las esquinas del edificio: la de adelante en (0,1; 0,3 a 1,85), la del este en (1,2; -1,1), la del oeste en (-1,5; -0,4) y la del norte en (-0,4; -1,4). Techos planos y acanalados entre ellas, y un pasaje cubierto en el medio. **El frente es el este-sudeste**, entre la torre de adelante y la del este: ahí están los mástiles, dos estatuas sentadas en (0,85; 1,5) y (1,5; 0,6) y los obeliscos, con el pie en (1,25; 1,5) y (1,75; 0,8). Sobre el lado sur, dos paredes con pinturas.
- **Reino: 6,9 %.** Las cornisas de las torres (46 %) y las ocho banderas. En la obra no hay nada del reino, salvo las banderas de esquina.
- **Obra:** 1, dos torres sueltas y ladrillos de adobe. 2, la plataforma y las cuatro torres. 3, paredes y techos, con andamios; mástiles sin banderas; faltan estatuas, obeliscos y pinturas.
- **Se confunde con** la persa. La separan el talud y los mástiles.

**Lo que muestra la lámina.** Un templo de **bloques de arenisca enormes** en pleno desierto blanco de sol, con pirámides en el horizonte. Torres en talud con una faja más oscura y remate de ladrillos parados; paredes **estucadas y pintadas con figuras** y un zócalo azul. Mástiles altísimos, tomados a la torre con argollas de cobre, con **banderas blancas y celestes** al viento. **Obeliscos dorados cubiertos de jeroglíficos** sobre pedestales de piedra oscura. A los pies, estatuas de piedra blanca y negra. Escala: a ojo, el obelisco llega cerca de la altura de la torre.
**No coincide:** las banderas son claras; las cornisas, de ladrillo.

## 17. India (mogol)
![](img/sede_india.jpg)

- **Se sale** 10 píxeles (0,3) al norte, por un alminar. **Alto** 2,3 dibujado (3,6).
- **La hacen reconocible:** 1) la **gran cúpula en bulbo** con gajos y aguja; 2) los **cuatro alminares** en las esquinas; 3) las cuatro cupulitas del techo; 4) la plataforma cuadrada.
- **Volúmenes.** Plataforma con la esquina en (0,65; 1,95), de 0,3 dibujado. Alminares, con pie en (-1,65; 0,7), (0,6; 1,6), (1,65; 0,05) y uno tapado al norte; de 0,3 de ancho. Cuerpo cúbico de (-1,45; 0,8) a (1,4; 0,2), con un arco alto en cada frente. Cúpula en (0,1; -0,6 a -1,8), de 1,1 de diámetro, y la aguja hasta -2,05. Cupulitas en (-1,05; -0,75), (1,15; -1,15) y otras dos tapadas.
- **Reino: 8,3 %.** Las dos fajas del borde del techo (44 %) y **ocho paños en el piso de la plataforma**, cuatro por lado (50 %). En la obra, nada.
- **Obra:** 1, bloques cúbicos. 2, la plataforma y el cuerpo, con el agujero redondo donde va la cúpula y un andamio. 3, los alminares sin remate y las cupulitas a medio hacer.
- **Se confunde con** la normanda, de lejos (cuatro torres en las esquinas). La cúpula lo resuelve.

**Lo que muestra la lámina.** Un mausoleo contra un **atardecer rojo y violeta**, sobre una plataforma que asoma de la arena. Piedra en hiladas finas, rosada por el cielo; arcos hondos apuntados, uno dentro de otro, y una reja en la puerta. La cúpula es un **bulbo de gajos** con aguja de varias bolas. Los alminares son columnas de anillos con un balcón y un farolito con cúpula. Los bordes del techo están cubiertos con tela oscura. Nada alrededor: arena ondulada.
**No coincide:** el color: en el mapa es crema con sombras negras; en la lámina todo es rojizo por la luz. Los paños del piso no se ven.

## 18. Zulú
![](img/sede_zulu.jpg)

- **Se sale** 3 píxeles al sur; el suelo, 8 a los costados. **Alto** 1,6 dibujado (2,5), a ojo; la torre este, 1,8 (2,8).
- **La hacen reconocible:** 1) la **choza de colmena** dorada, enorme, con otras dos chicas; 2) la **muralla de piedra gris** en forma de riñón; 3) las **dos torres con collar del reino**; 4) los dos **escudos gigantes** contra el muro.
- **Volúmenes.** Muralla de x -2,0 a 1,95 y z -1,25 a 2,0, con la entrada en (-0,45; 0,9), al sur, entre dos jambas claras. Choza grande centrada en (0,5; -0,2), de 1,75 de diámetro. Chicas en (-1,05; 0) y (0,75; 0,8), de 1,0 y 0,9. Torres en (-0,8; -0,8) y (1,4; 0,4), de 0,4 de ancho. Escudos en (-1,7; 0,1 a 1,0) y (0,9; 1,0 a 1,85).
- **Reino: 3,7 %**, el más bajo. Los collares de las torres (79 %), la punta de la choza grande y las rayitas de los escudos. En la obra, sólo la punta en la 3.
- **Obra:** 1, una hilera de piedras negras. 2, la muralla entera y las costillas de las chozas chicas. 3, las chicas con paja, las costillas de la grande y los escudos; faltan las torres.
- **Se confunde con** la guarida **Broosken**, que son tres cúpulas de paja: la distinguen la muralla y las torres.

**Lo que muestra la lámina.** Un caserío en la arena, con sol velado. Las chozas son de **paja en hiladas horizontales sujetas con costillas de madera** que se juntan en una punta; la puerta es de tablas en un arco de barro. Las dos torres son de barro rugoso con un **collar de duelas** y un penacho de paja arriba. Los **escudos de cuero**, manchados y con dos filas de tiras cosidas, son **más altos que el muro**. Muro de lajas negras apiladas en seco, con jambas blancas. Más chozas atrás. Escala: la choza grande mide dos puertas y media.
**No coincide:** el muro es negro y en el mapa gris; los collares, de madera.

---

# Las guaridas de los Fryhtan

![](img/guaridas_1.jpg)
![](img/guaridas_2.jpg)

Lo común a las trece:
- **Huella** 4 x 4. **No tienen color de reino (0 %), ni obra, ni nada que se mueva, ni mercadería.** Aparecen terminadas, también las que nacen a mitad de partida (`MonsterInfo::build_firm_monster` las crea siempre con la vida completa).
- En las hojas, el nombre del juego y, entre paréntesis, el de los archivos. Las láminas son cuatro (`STRUCT_1` a `4`), más chicas que las otras.
- Sin color de reino, **la silueta es lo único que dice de quién es**. Ninguna tiene una línea recta, salvo la torre de los Holgh.
- Los altos son a ojo, dibujado y en 3D.

| Guarida | Alto | Cuánto se sale el suelo | Lo que no puede faltar | Con qué se confunde |
|---|---|---|---|---|
| Deezboanz | 2,7 (4,2) | casi nada | calavera gigante sobre un montículo verde | con nada |
| Rattus | 1,5 (2,3) | 6 px al oeste | dos cráteres rojos en conos de piedra gris | mina, sede maya |
| Broosken | 1,9 (3,0) | 5 px al oeste | tres cúpulas de paja | sede zulú |
| Haubudam | 1,8 (2,8) | 10 px a los lados | mancha de nieve, techo de ramas y dos garrotes | con nada |
| Pfith | 2,1 (3,3) | 22 px al oeste | punta de lanza blanca entre techos amarillos | con nada |
| Rokken | 2,0 (3,1) | 19 px al este | montón pardo de peñascos en herradura | mina, riscos |
| Doink | 1,9 (3,0) | 5 px al este | racimo de huevos parados | Karrotten |
| Wyrm | 2,1 (3,3) | 17 px al oeste y 16 al sur | serpiente enroscada con la cabeza alta | con nada |
| Droog | 2,0 (3,1) | 32 px al este, 23 al sur | cilindros verdes y blancos entre raíces | con nada |
| Ick | 1,75 (2,7) | 20 px al este, 23 al sur | dos casas con sombrero de ala | con nada |
| Sauroid | 1,3 (2,0) | casi nada | tres hongos blancos rodeados de colmillos | con nada |
| Karrotten | 2,4 (3,7) | 15 px al oeste | montaña de bultos con ojos | Doink |
| Holgh | 2,2 (3,4) | casi nada | torre cuadrada con ramas secas que le salen de arriba | normanda, guerra |

**19. Deezboanz** (`skeleton`). Un montículo verde y musgoso (x -0,5 a 1,35) y, encima, una **calavera** de 1,3 de ancho que mira al sudoeste y hacia abajo, con las cuencas verdes. Costillas o cuernos blancos curvos a los dos lados: uno grande adelante a la derecha, en (1,3; 0,5). A la izquierda, un árbol seco en (-1,0; -1,9 a 0,4). *Lámina:* cráneo gris liso con **los ojos encendidos en blanco verdoso**, dientes sueltos, y el cuerpo como un manto de piedra que chorrea; colmillos gigantes que salen del suelo; árbol pelado; cielo rosa y tierra muerta. *No coincide:* el árbol es verde oscuro y en el mapa, pardo; los colmillos del mapa son más y más enredados.

**20. Rattus** (`lyw`). Un cono grande de piedras grises alargadas, puestas en hiladas (centro en x -0,1; 2,2 de ancho), con la **boca roja** arriba, en (-0,05; -1,2). Otro chico adelante a la derecha, con su boca en (0,8; -0,2), y una tercera brasa en media luna abajo a la izquierda, en (-1,0; 0,7). Cascotes al frente. *Lámina:* pisos de piedras como **muelas**, blancas y negras, rayadas, encajadas una contra otra, con una luz roja que asoma por las juntas; peñas con líquenes; campo con flores amarillas. *No coincide:* en la lámina no se ven cráteres, sino una torre escalonada.

**21. Broosken** (`hobglob`). Tres **cúpulas de paja** estriadas: la de atrás, la más alta, en (-0,3; -1,2), de 1,8 de ancho; una a la izquierda, en (-1,1; 0,3), de 1,45; y una a la derecha, en (0,9; 0), de 1,75. Entre ellas, huecos negros; al pie, piedras. *Lámina:* hongos de **hojas secas dobladas como abanicos**, que caen en flecos puntudos sobre un cuerpo de la misma paja, más clara; piedras con musgo, pradera y cielo de verano. *No coincide:* en el mapa se ven casi sólo los techos.

**22. Haubudam** (`giantet`). Una mancha de **nieve** de bordes recortados (x -1,6 a 1,5; z -0,4 a 1,8). Encima, un techo de ramas a dos aguas, pardo, con la punta en (-0,15; -1,65), y otro más bajo y verde adelante, en (0,3; 0,3). A los lados, **dos garrotes** clavados que se abren en V: puntas en (-1,3; -1,9) y (1,45; -1,35). Un tronco chico al oeste. *Lámina:* una **nevada**; carpas de ramas de pino atadas a palos, y tocones retorcidos con la boca ancha, sobre un charco de hielo con barro. *No coincide:* los garrotes de la lámina son troncos cortados.

**23. Pfith** (`gith`). En el centro, una **punta de lanza blanca**, plana, con un rombo marcado, de (0; 0,3) a (-0,25; -1,78), sobre un mango trenzado. Alrededor, cuatro chozas de techo amarillo a dos aguas, abiertas en cruz: la más grande a la izquierda, (-1,0; 0,6); y a la derecha, dos. Paredes grises con aberturas de barrotes. *Lámina:* la lanza es un **aro de metal pulido en rombo**, hueco, mucho más alto que las chozas, atado con alambre a un poste; techos de cuero amarillento y grueso; paredes de piedra negra con bocas como fauces de dientes de madera; dos rocas en panal. *No coincide:* en el mapa la punta es maciza.

**24. Rokken** (`rockman`). Un **corral de peñascos** pardos en herradura, más alto atrás: dos montones al fondo, (-1,0; -1,2) y (0,6; -1,3), éste con una **cueva negra** en (0,7; -1,05); hileras de cantos claros que bajan hacia adelante; paredes en rampa al oeste y al sur. *Lámina:* una **torre escalonada** de bloques facetados, negros, grises y rojizos, en anillos cada vez más chicos, con derrumbe al pie; páramo de cerros grises. *No coincide:* casi todo. El mapa es redondeado, marrón y con cueva; la lámina, angulosa, oscura y maciza.

**25. Doink** (`gremjerm`). Un racimo de ocho o nueve **huevos parados**, beige y marrones, de alturas distintas: el mayor en (0; -0,7), de 1,1 de ancho, con una puerta negra al pie; otros al frente en (-1,1; 0,2), (-0,4; 0,6), (0,7; 0,9) y (1,0; 0). Uno, al fondo a la derecha, está roto. Alrededor, un cerco de leños cortos. *Lámina:* huevos de **barro escamado** a dedo, con la punta agujereada, puertas de arco oscuras y uno liso y partido que muestra la cáscara blanca; troncos cortados, cielo azul fuerte. *No coincide:* poco; el mapa los pinta más lisos.

**26. Wyrm** (`firekin`). Una **serpiente** naranja y negra enroscada en un pozo (centro en (0; 0,2), 1,9 de ancho), que levanta el cuello y mira al sudeste, con la cabeza en (0,9; -0,8), ojos verdes y un cuerno que apunta atrás hasta (-0,25; -1,95). Viborillas que asoman del suelo alrededor y pasto verde. Una boquita amarilla en el borde, en (0,7; 1,2). *Lámina:* escamas **doradas y de cobre, como mosaico**, ojos verdes sin pupila, tres vueltas de cuerpo grueso y cuatro crías con patas alrededor; desierto con mesetas rojas. *No coincide:* en la lámina es una estatua en pie sobre la arena; en el mapa sale de un cráter.

**27. Droog** (`gnoll`). Cinco **cilindros** redondeados: dos altos atrás, a rayas verdes y blancas, en (-0,1; -1,5) y (1,35; -0,9); uno verde adelante a la izquierda, en (-0,9; 0,2), y dos blancos, cada uno con una **tapa marrón redonda** en la parte de arriba. Todo metido en **raíces pardas** que se abren como patas y se salen de la huella. Al frente a la izquierda, un túnel blanco. *Lámina:* torres **plisadas como un acordeón**, verdes y grises, de piel de víbora, con unos ladrillos rojos en la punta; la entrada, un cuero tendido en un marco de palos. *No coincide:* sin raíces ni tapas.

**28. Ick** (`goblin`). Dos **casas con sombrero**: la grande, con el sombrero en (0,3; -0,5), de 1,5 de ancho, ala levantada y **dos alas blancas**; la chica, en (-1,0; 0,5), con el suyo ladeado. Debajo, paredes verde pálido con **ventanas amarillas encendidas**. Adelante a la derecha, vasijas panzonas pardas y verdes. Pasto alto que se sale. *Lámina:* **cabezas de piedra verdosa**, con ventanas cuadradas por ojos y una puerta larga por boca, bajo sombreros rojizos de fieltro o cobre con un par de plumas o cuernos; vasijas apiladas, brillantes. *No coincide:* desde arriba el sombrero tapa la cara: a la cámara de juego se ve un sombrero, no una cabeza.

**29. Sauroid** (`lizard`). La más baja. Tres **hongos blancos** de sombrero escamado con el centro verde, en (-0,45; -0,85), (0,85; -0,65) y (0,2; 0,25), de 1,0 a 1,2 de ancho; tronco oscuro que casi no se ve. Alrededor, **colmillos blancos** acostados en abanico y dos garras verdes, una al este y otra al sur, hasta (0,5; 2,05). *Lámina:* hongos vistos de costado, con sombreros grises de manchas claras y **troncos como patas** pardas y verdes; los colmillos se alzan como arcos, tan altos como medio tronco; una garra verde sale del pasto. *No coincide:* en la lámina los colmillos están parados.

**30. Karrotten** (`man`). Un cerro redondo, de x -1,85 a 1,6, del que salen **bultos con párpado** en todas direcciones, claros arriba y pardos abajo; los más grandes en (-1,0; 1,4) y (0; 0,7). *Lámina:* un peñasco liso, veteado de rojizo a negro, cubierto de **ojos salientes** que miran a cada lado, algunos blancos; pradera seca y cielo con nubes largas. *No coincide:* en el mapa los ojos parecen papas o bocas; en la lámina son claramente ojos.

**31. Holgh** (`headless`). La única construida: una **torre cuadrada de piedra**, en talud, con la esquina hacia la cámara en (0,2; 1,95) y almenas anchas (x -0,95 a 1,35). De adentro salen **troncos y ramas secas**. En la cara sudoeste, una puerta con tres **lanzas** por reja; en la sudeste, tres ventanas en fila y una puerta de madera de arco en (1,05; 1,0). A media altura, dos palos blancos que asoman, uno con un trapo rojo (es fijo, no del reino). Rocas y otra rama al oeste. *Lámina:* sillares grises manchados, reja de flechas blancas atravesada por un tirante, puerta curva de tablas; el árbol muerto crece *a través* de la torre; cielo azul oscuro, rocas. Escala: la torre mide unas tres puertas. *No coincide:* poco: es la más fiel de las trece.
