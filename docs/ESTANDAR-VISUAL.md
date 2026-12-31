# Estándar visual de la etapa 2

**La vara:** moderno y muy detallado, fiel a las imágenes del juego original y a la época en la que transcurre. Otros juegos nuevos sirven de referencia, no de modelo a imitar.

O sea: **moderno, muy detallado, y fiel a dos cosas.** A las ilustraciones originales: la enciclopedia (`juego/data/ENCYC/FIRM`, `SEAT`, `UNIT`, `GOD` y `ENCYC2/`), los retratos de cada nación (`juego/data/IMAGE`) y los dibujos del mapa. Y a la época y el lugar de cada pueblo. Age of Empires IV sirve para entender qué es "actual", no es un techo ni un modelo a imitar.

La pregunta de cada revisión: **"¿esto es lo que la ilustración original prometía, hecho hoy?"**, con la ilustración y el dibujo del mapa al lado.

**Se aprueba viéndolo en la partida:** ése es el criterio final. La tabla de abajo es un filtro anterior, sobre capturas del juego corriendo (no renders de Blender): nada con un eje por debajo de 3 o un promedio menor que 4. Pasarla no quiere decir que esté terminado.

| Eje | 0-1 | 3 | 5 |
|---|---|---|---|
| **Legibilidad** | no se sabe qué es cada cosa | se distingue la clase a distancia de juego | se reconocen pueblo, rol y dueño de un vistazo |
| **Materiales** | color plano o textura borrosa | PBR completo (color, normal, rugosidad, oclusión), escala coherente | desgaste, variación y detalle fino que aguantan el acercamiento |
| **Luz y sombras** | sin sombras o sin contacto con el suelo | sol con sombras, oclusión en rincones, exposición correcta | luz indirecta creíble, atmósfera, hora del día |
| **Terreno y vegetación** | plano, repetición visible | materiales mezclados por altura y pendiente, agua con orilla, pasto y árboles con viento | acantilados, caminos y bordes modelados, sin patrones a la vista |
| **Animación** | se desliza o salta | caminar, atacar y morir fluidos, pasos sin patinar | transiciones, variación entre individuos, reacción a los golpes |
| **Integración** | objetos flotando o pegados | apoyan bien, comparten luz y escala | suciedad y uso alrededor, humo, gente, vida |
| **Identidad** | genérico | cada uno de los 10 pueblos se distingue | es el de la ilustración original, y su arquitectura y su ropa son de su época |
| **Interfaz** | pixelada o ilegible | vectorial o en alta, nítida de 1080p a 4K | coherente con el mundo, cómoda, accesible |

## Reglas que no se negocian
- **La jugabilidad manda.** El terreno se construye por celdas y hay mesetas y rampas: tienen que leerse claro aunque el paisaje sea lindo.
- El 3D **sólo lee** la simulación (`docs/analisis/03-…-contrato-3d.md`). Verse bien nunca cambia el resultado de una partida.
- Nada de terreno plano de un color con objetos encima.
- **Tiene que andar en PC más flojas y más potentes:** cuatro niveles de calidad, más abajo. La partida con la que se mide es una cargada: 300 unidades y 100 edificios en el mapa. Con 3 reinos y casi 11 años hay unas 150 a 190 unidades; con más reinos y años se vieron hasta 495.
- Todo recurso con su línea en `docs/LICENCIAS-ARTE.md`.

## Para qué PC: cuatro niveles de calidad
**El juego se hace para cuatro niveles.** Los límites de arte y la meta de 30 imágenes por segundo salieron primero de una sola placa, una integrada, que hoy es uno de los casos de prueba: el de Media.

**Se midió en dos PC:** una con placa integrada (AMD Vega), y una con 32 hilos y una RTX 3090, que es una Máxima: a 1080p y velocidad normal, cuadros de 2,4 a 4,8 ms; a toda velocidad, 27 a 29, y ahí frena el procesador. **En una más floja que la primera, y en una de gama media, falta medirlo.** Las placas de los otros niveles son una propuesta de a quién se apunta, no una comprobación.

| | **Baja** | **Media** | **Alta** | **Máxima** |
|---|---|---|---|---|
| Para quién | integradas viejas o de poco consumo, 8 GB de memoria | integradas de hoy: AMD Vega | placa propia de gama media, 4 a 6 GB (tipo RX 570, GTX 1060) | placa propia de hoy, 8 GB o más |
| Meta, con la partida llena | 30 por segundo a 720p o 1080p | 30 a 1080p | 60 a 1080p, 30 a 1440p o más | 60 a 1440p, 30 a 4K |
| Con cuántos píxeles se dibuja el mundo | como en 1280x720 (en 4K, como en 1080p) | los de la pantalla, hasta los de 1080p | los de la pantalla | los de la pantalla |
| Bordes suaves | no | MSAA 2x | MSAA 4x | MSAA 4x |
| Sombras del sol | 1 cascada, 2048 | 2 cascadas, 2048 | 4 cascadas, 4096, y la del pasto sobre el pasto | además, más blandas cuanto más lejos caen |
| Rincones oscuros (oclusión) | la pintada en cada modelo | la pintada | la pintada | la pintada |
| Pasto y matas | un cuarto, bajo y hasta 26 casilleros | hasta 38 | hasta 76, y la mitad más tupido | hasta 76, el doble de tupido, y el tupido llega al doble de lejos |
| Modelo de cerca | nunca: siempre el de juego (los árboles, como en la media) | la gente, desde 115 píxeles por casillero (con la cámara de juego son 80), y los edificios a menos de 11 casilleros | al doble de distancia | a cuatro veces: con la cámara de juego, siempre |
| Texturas | a la mitad (tope 400 MB) | enteras (tope 1 GB) | enteras (1 GB) | enteras: no hay originales más grandes |
| Fuego, humo y luces | la mitad del humo, y sin chimeneas ni luz de antorchas | 3 chimeneas por pueblo | todas | todas, con 1,75 veces el humo |
| Nieve que cae | la mitad de los copos | 9.000 cuando más fuerte | lo mismo | 1,75 veces |
| Agua | sin rizo ni destellos, y la espuma más gruesa | la de siempre | la de siempre | además, refleja los barcos, los puertos y la orilla |

**Cuánto tardan en una placa integrada (AMD Vega)**, a 1080p, en la partida llena (326 unidades y 184 construcciones), el 25-12-2026 a las 21:20 y con la PC tranquila (los demás, 7 a 8 % del procesador y 0 a 1 % de la placa). En milisegundos, según el lugar del mapa:

| | **Baja** | **Media** | **Alta** | **Máxima** |
|---|---|---|---|---|
| La placa | 5 a 7 | 13 a 20 | 17 a 32 | 28 a 54 |
| El cuadro entero, mediana | 8 a 15 | 17 a 28 | 21 a 41 | 36 a 68 |
| El cuadro entero, 95 % | 12 a 18 | 22 a **33** (en otras dos, 31 y **35**) | 26 a 52 | 43 a 76 |
| Memoria de texturas (MB) | 208 | 488 | 563 | 563 |

- **En la Baja la placa tarda entre 31 y 46 % de lo que en la Media.** El cuadro entero, entre 44 y 59 %: el resto es del procesador (los guiones y la simulación, 2 a 6 ms), que es el mismo en los cuatro y no lo cambia un nivel. En una PC con el procesador flojo eso va a mandar; lo baja el paso a Rust.
- Alta y Máxima no son para esta PC, y no hace falta que cumplan acá. Con 1,3 a 1,8 veces y 2,2 a 3,4 veces el trabajo de la Media, una placa cuatro veces más rápida que ésta daría Alta en 4 a 8 ms, y una diez veces más rápida, Máxima en 3 a 5: son cuentas, no medidas.
- Para Baja, lo mismo: una integrada cinco veces más lenta que ésta quedaría en 25 a 37 ms de placa, justo en los 30 por segundo.

**Está hecho así desde G-74** (25-12-2026), y los números están todos en un lugar: `frente3d/guiones/nivel3d.gd`. Lo que se cambió de la propuesta, con su medida (placa integrada, 1080p):
- **La media dibuja como en 1080p y no como en 1600x900.** Es lo que ya se veía sin tocar nada, porque así era la automática; y achicarla ahorraba 1,1 a 1,8 ms de 13 a 17.
- **La oclusión de la pantalla y la luz de rebote no van en ninguno.** Costaban 6 a 10 y 7 a 12 ms, y ampliando el pie del fuerte no se distinguían. Más fuertes, la oclusión se notaba sólo con la cámara encima y ensuciaba, y la de rebote cambiaba el tono de una puerta. Ese tiempo va en que el pasto se haga sombra a sí mismo, 2 ms y se nota a cualquier distancia, y en más pasto.
- **Los campos sembrados se ven con sus plantas desde cualquier distancia en los cuatro.** Antes se cortaban como el pasto, y a la vista había uno con plantas y otro liso.
- **Los árboles de la baja son los de la media.** Los de lejos, a la distancia de juego, se ven ralos, y ahorraban 0,3 ms.
- **La máxima no tiene texturas al doble.** Las de `arte/` las pinta un programa a su tamaño final, con las medidas en píxeles: no hay de dónde sacarlas sin repintar.
- **La sombra de la baja llega a toda la pantalla.** Todo lo que se ve está casi a la misma distancia: cortarla antes dejaba media pantalla sin sombra, y sacarla entera ahorra 0,5 ms.
- **La nieve y la lluvia, en los cuatro** (31-12-2026). Mientras llueve, el sol se apaga un poco en todos. Las gotas y los copos siguen a `particulas`; las gotas sobre el agua van desde la alta; los lomos de viento de la nieve entera van desde la media, y el brillo fino desde la alta. **Luz de noche no hay todavía:** cuando haya, las antorchas de adorno ya no alumbran en la baja; las de un incendio, sí.

**Reglas que valen en los cuatro**
- **Se juega igual.** Nada que haga falta para decidir cambia con el nivel: colores de reino, marcas, vida, niebla, yacimientos, riscos, carteles. Las pruebas de la partida pasan en los cuatro.
- **Cada nivel cambia la cantidad de trabajo de la placa, y no sólo los píxeles.** Las dos cosas las vigila `./sk probar niveles3d`: si un renglón de la tabla deja de llegar a la pantalla, o si algo que hace falta para jugar es distinto en uno, falla. Lo que se agregue que cambie con el nivel va a `Nivel3D` y a esa prueba.
- **Automática elige el nivel** midiendo la placa un segundo la primera vez que se abre una partida, y no por su nombre. Lo recuerda, y mientras se juega no cambia. Se puede cambiar en el menú, y el cambio se ve en el momento; elegir Automática de nuevo es medir de nuevo.
- **El arte se hace para Máxima y se achica por programa**, nunca al revés: los originales de texturas y modelos se guardan con todo su detalle en `arte/`, y de ahí salen las versiones de cada nivel. Ningún modelo se rechaza por pesar mucho de cerca, sino por no tener su versión de juego y la de lejos dentro del límite.
- **El procesador también cuenta.** Una PC floja suele tener dos o cuatro núcleos: los límites del procesador de abajo son para Media, y para Baja se busca la mitad. De eso se ocupa el paso a Rust.
- **Un número medido dice en qué PC, en qué nivel y con qué más abierto; y en una placa potente, a qué reloj.** Si no, no sirve: cuando le sobra tiempo lo baja sola, y la misma imagen tarda diez veces más .

## Límites del nivel Media: cuánto le toca a cada cosa
Estos números salieron de una placa integrada y valen para Media. Los de los otros tres niveles se fijan cuando haya con qué medirlos (G-75); hasta entonces, **un modelo nuevo cumple la columna «a la cámara de juego», y de cerca puede pesar más** si su versión de juego y la de lejos están bien.

Para que las armas, los barcos, las sedes y las guaridas entren sin sorpresas. Salen de medir una partida llena, con las diez naciones ya con sus casas y lo que falta estimado con copias , y se controlan con `./sk probar costo3d`.

**El cuadro entero: 33 ms en el 95 %**, a 1080p. "Hoy" está medido el 25-12-2026, con la PC tranquila (los demás, 2 a 3 % del procesador y 0 % de la placa), en el peor lugar del mapa para cada cosa: el cuadro da 31 en la ciudad en una corrida y 35 en otra, o sea que está en el límite por los guiones, y 21 a 29 en los demás. "Límite" es lo que se fija:

| | Hoy | **Límite** | Triángulos hoy (miles, con su sombra) | **Límite** | Materiales |
|---|---|---|---|---|---|
| **Placa, en total** (ms) | 17; **17,5** con toda la tropa junta | **20** | 1.900, y 2.100 con lo que falta | **2.500** | |
| Suelo | 4,7 | 7 | 94 | 100 | 1, que lee 2 de sus 5 texturas por píxel |
| Agua | 3,7 | 4 | 0 | 20 | 1 |
| Pasto, árboles, matas y piedras | 4,4 | 5 | 1.400 | 1.500 | 18, con 4 sombreadores |
| Construcciones | 2,4 con 32 a la vista | 4 | 600 | 1.100 | 2 por nación, y el suelo pisado |
| Tropa, 246 a la vista (de cerca, 226) | 0,9 (2,2) | 4 | 340 (690) | 1.500 | 1 por modelo |
| Sombras | 1,9 | 2,5 | ya contados | | una sola luz con sombra: el sol, 2 cascadas, mapa de 2048 |
| Otras luces | 0,9 (de G-06: de día están apagadas) | 1 | | | sin sombra, hasta 2 por edificio y 66 a la vista |
| Niebla de guerra | 1,4 | 1,5 | | | 1 |
| Bordes suaves (MSAA 2x) | 3,9 | 4,5 | | | |
| Fuego, humo, clima | 0,1 | 2, reservado | casi no hay | 50 | |
| Interfaz | 0,4 | 1 | 70 | 100 | |
| **Procesador, en total** (ms) | 6,4 | **11** | | | con 334 unidades a la vista; en la ciudad, 6 de mediana y 13 en el 95 % |
| Interfaz | 1,5 | 4 | | | con todas las unidades a la vista (`marcas.gd`) |
| Unidades, mapa y lo demás | 3,7 | 4,5 | | | |
| Simulación | 0,3 | 0,5 | | | a toda velocidad usa 5 (`POR_CUADRO_US`), y el cuadro **se pasa: 53 y 54** en el 95 % (en G-06 eran 34 a 37) |
| Preparar el dibujo | 1,2 | 2 | | | hasta 1.000 órdenes de dibujo (hoy, 690) |

Los renglones de la placa no se suman: nunca están todos en su máximo a la vez. Lo que manda es el total.

**Cada modelo.** Los límites de la unidad, el edificio y el pueblo salen de lo que miden el soldado, el fuerte y el pueblo normandos, que quedan un poco por debajo. De cerca se ven uno o dos edificios; lo que se paga es la otra columna:

| | Triángulos con la cámara cerca | A la cámara de juego | Materiales y texturas | Piezas |
|---|---|---|---|---|
| Unidad | 3.300 | 800; también hacen la sombra | 1 material; 4 texturas de 1024 (3,4 MB) | 1, dibujada con `Tropa`: unas 5 órdenes por modelo, sean 1 o 300 unidades |
| Persona realista (`arte/personas`, G-78) | 12.000 que se ven, con hasta 90 dibujadas; en la malla, hasta 15.000, por el pelo escondido de las otras dos caras | 3.200 a la cámara de juego (4.300 en la malla); 900 de lejos (1.400), que también hacen la sombra | 3 materiales: piel (1024 por cara, 8 MB las tres de la etnia), ropa (1024, 3,3 MB por aspecto) y pelo (512 por cara, 2 MB); en media, a la mitad | 1, con tres superficies: 5 órdenes por aspecto y las de la sombra. Las tres caras van en la misma |
| Arma, barco, monstruo, dios | 6.000 | 1.500 | lo mismo | lo mismo |
| Edificio de 3x3 | 36.500 | 13.000 | 1 material, con el atlas de todos (3 texturas, 36 MB una sola vez) y un mapa propio de 1024 (1,3 MB); más 1 para lo que mueve el viento | 3 |
| Pueblo de siete casas | 66.000 | 22.000 | lo mismo, con un mapa propio de 2048 x 1024 (2,7 MB) para todas sus piezas; las otras naciones suman un atlas de 2048 (12 MB) | 10 |

- **Texturas, todo junto: 1 GB.** Estimado con las diez naciones, los 32 edificios y las casas con su obra y su derrumbe, y toda la tropa, 1.071 MB en media si se cargara todo a la vez (la partida llena, que carga sólo lo que tiene, mide 828, y 999 en alta), con un atlas de base para todos y uno chico por nación: la cuenta es `arte/normandos/memoria.py`. Las tablas de la obra y el derrumbe son 94 de esos: 88 los edificios, tomando las del fuerte para todos, y 6 las casas de los diez pueblos, tomando las normandas.
- **Con qué modelo va lo que se mueve lo decide una sola regla** (`Tropa.repartir`, con sus números en `Nivel3D.VALORES`): los píxeles que mide un casillero, y un tope de triángulos entre todos, 340.000 en Media. Si se pasan, se alivianan primero los que son más: en una batalla, el montón; el rey y los pocos de otra cosa siguen igual. A 80 píxeles por casillero no se distingue.
- **La gente realista, medida así en una placa integrada** (partida llena, Media, 1080p, PC quieta, 26-12-2026), en ms de placa: toda la tropa junta de cerca, de 18,8 a 16,4, y 16,8 si las diez etnias y todos los oficios fueran realistas (`--todas_realistas` de costo3d, una estimación con las cuatro que hay); toda junta a la cámara de juego, 325 a la vista, de 16,5 a 17,1 y 17,5; la ciudad de lejos, 16,0 en los tres casos.
- **Un modelo de cerca se usa con la cámara a menos de 11 casilleros** en los edificios; en lo que se mueve, por la regla de arriba.
- Los renglones de armas, barcos, monstruos y dioses son una propuesta, no una medición: el doble de un soldado, porque nunca hay tantos.
- **En 4K, Media queda en el límite: 27 a 36 ms** en el 95 %, y se pasa por 1 a 3 en el bosque y en las ciudades; Baja da 18 a 26. En más de 1080p el mundo se dibuja como en 1080p y se agranda con FSR (`nitidez3d.gd`); la interfaz va siempre a la resolución de la pantalla. 1440p no se volvió a medir.

## Cómo se revisa
Cinco vistas fijas, siempre con la misma semilla y el mismo cuadro de juego, para poder comparar versiones: pueblo propio de cerca, fuerte con tropas, batalla, costa con puerto y barcos, y vista alejada general.
