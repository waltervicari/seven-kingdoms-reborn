# Construir y derrumbar un edificio, pieza por pieza

Cómo se hace para que un edificio nuevo se levante piedra por piedra, se dañe y se venga abajo. Está hecho y probado en el fuerte normando; lo general no sabe nada de fuertes.

## Cómo funciona
- **El edificio terminado se ve igual, píxel por píxel, y con su material de siempre.** Su malla lleva un dato más por vértice y ni un triángulo distinto. La animación es otro material que se le pone sólo mientras hace falta; lo que los dos tienen en común está en un solo archivo, `arte/normandos/edificio.gdshaderinc`: **un cambio de aspecto se hace ahí y vale para los dos**.
- **Las piezas salen solas.** `arte/armado/piezas.py` mira la malla ya hecha: lo que está pegado es una pieza (una viga, una piedra, una teja), una pared de una sola lámina se corta en piedras por hiladas, y un cuadrado grande de dos triángulos, en tablones o en losas. No le pide nada al constructor: sirve `malla.py` y cualquier otro que tenga las listas `P N UV C X A T`.
- **Cortar no le cuesta nada al edificio quieto:** se corta una copia. Mientras algo se mueve, el triángulo entero se esconde y en su lugar van sus pedazos, que están en otra malla (`partidas`). La tierra no se corta ni se cae: una loma queda.
- **Cada vértice lleva el número de su pieza** (tercera capa de UV, `CUSTOM0` en Godot) y una textura chica guarda por pieza el pivote, el turno en la obra, de dónde viene, cómo se asienta y con cuánta vida se cae. El sombreador mueve cada una entera, con su sombra.
- **Nada queda en el aire si la obra se frena.** El sombreador no recibe sólo el avance: recibe su historia, en dieciséis nudos con su hora. Entre dos nudos el avance que se ve va derecho, y un nudo puesto no se corre más: así cada pieza sabe hace cuánto le tocó, y termina de asentarse aunque el avance se quede quieto.
- **Los nudos alcanzan siempre, por seguidos que sean los golpes.** Hay que recordar 3,9 segundos, lo que tarda en irse lo más lento; si se perdiera un nudo antes, todo lo que se soltó desde entonces se borraría junto, en un cuadro. Por eso lo que se ve no copia cada escalón del avance: elige un paso y lo mantiene 0,35 segundos (`_elegir_paso()`), y va un nudo por vez que elige. Son 14 como mucho, y entran 15. **Quien agregue otra manera de mover `_visto` tiene que pasar por ahí.**
- **Nada salta al empezar a caer, a venderse o a cancelarse.** `terminar()` no borra lo que estaba pasando: la historia sigue envejeciendo y lo nuevo va **encima**. Lo que venía por el aire termina de llegar mientras lo demás ya se mueve, el andamio y la grúa que se estaban yendo se terminan de ir, la zanja abierta se tapa, el hollín queda, y las llamas van con su techo hasta que se apagan. Por eso tampoco hay que esperar a nada: el primer pedazo se suelta en el cuadro del pedido.
- **Las piezas vienen enteras y de algún lado.** `recorridos()` da lo básico, y ahí todas crecen mientras llegan. `ed.enteras()`, que se llama en `ajustar`, lo cambia: las piedras suben desde atrás del muro, los postes y las tablas se paran desde el piso, las tejas entran por el alero y las telas se sueltan. `ed.izar()` hace que la grúa lleve de verdad una pieza, o varias juntas: la levanta de su pila, gira y la baja en su lugar. Una pieza puede estar a la vista antes de que le toque (`p.espera`): así la pila que se gasta es de las mismas piedras que después están en la torre, y las armas gigantes esperan acostadas adelante. Si atacan la obra, o la dejan, lo que esperaba se hunde con lo demás.
- **La grúa que iza** sube y baja el brazo para que la punta quede justo arriba de la carga. La cuenta del camino está dos veces, y tiene que ser la misma: `pz_por_la_grua()`, en el sombreador, y `_por_la_grua()`, en `piezas3d.gd`. Cada carga lleva unos 3 segundos; si la obra va más rápido, se apura, y nunca hay dos viajes a la vez. **Y tiene que tener tiempo de volver:** en una partida la obra entera son 400 pasos, 33 segundos a velocidad normal, así que un centésimo de avance es un tercio de segundo. En el fuerte cada viaje tiene .046 para llevar (`CARGA`) y no menos de .027 para volver; cuando no tenía nada, el brazo aparecía de vuelta en la pila, 88 grados en un cuadro. Dos cosas que van una al lado de la otra se llevan en el mismo viaje, con el mismo turno: cada una cuelga de su lugar y el gancho va por el medio. `./sk probar partida3d` exige que no gire más de 20 grados por cuadro. Al terminar la desarman por tramos en su lugar. Si nadie llama a `izar()`, la grúa es la de siempre: va y viene con una plataforma de piedras.
- **Vender y cancelar es desarmar:** de lo último que se puso a lo primero, a paso parejo (5,4 segundos el edificio entero; una obra, lo que le toque). Cada pieza cae al pie de donde estaba, se queda un rato y se hunde ladeándose, cada una a su hora.
- **Al terminar la obra,** el andamio se saca de arriba para abajo aunque el avance llegue de golpe (`DE_A_POCO`), y la grúa baja por tramos: el poste se acorta, y a la altura del muro el brazo sale por arriba y queda acostado afuera. Una vez que se empezó a bajar no mira más el avance.
- **El derrumbe es una simulación** de cuerpos rígidos hecha en Blender: todo pegado con uniones que se rompen, y un guion que dice qué cede primero. Queda en una textura con dónde estaba cada cuerpo (abajo, «Cuánto ocupa»). Hay varias variantes y la elige el casillero (o `numero`): el mismo edificio cae siempre igual, y dos que se tocan, distinto. Una obra que no pasó del muro tiene la suya, simulada sólo con lo que hay hasta ahí.
- **Una obra a medio hacer cae a medias.** Cada golpe sabe con qué avance hay algo que pegue: el polvo, el ruido, la tierra que queda y lo que dura salen de cuánto había construido. Con 3 % se caen las estacas y se tapa la zanja.
- **Lo que no pasa por la simulación** (andamios, estacas, una teja que se suelta, todo lo que se desarma) cae con su peso y queda acostado sobre su cara más grande: lo calcula `caida()`, en `piezas.py`. Nada se achica en el aire: se lo traga la tierra.
- **El polvo, las astillas y el humo** salen de una cuenta con reloj propio (`guiones/nubes.gd`), así que en pausa se detienen. Los copos son 90 y no más; 30 están guardados para los golpes fuertes. Si no queda ninguno, uno fuerte usa el de otro que ya casi no se ve; sacar uno que se ve es un salto.
- **Lo que va agarrado de una pieza** (`prendidos`: la bandera, una antorcha) va con ella siempre. En la obra aparece cuando su pieza ya se asentó: la bandera se iza. Al desarmar, cae con su asta: la busca sola en la tabla, por el turno y el lugar. Una antorcha se apaga apenas se mueve.

## Cómo se conecta con la partida
Ya está conectado, y es igual para todos. **Un edificio nuevo pone dos cosas en su escena** (`escenas/edificios/edificioTIPO.tscn`; el ejemplo es `edificio5.tscn`):
- **En la raíz, `guiones/edificio_vivo.gd`**, sin tocarlo. Extiende `Edificio3D`, le pasa los pedidos del juego al nodo `Piezas` y avisa con `termino` y `golpe`.
- **El nodo `Piezas`** (`guiones/piezas3d.gd`), al lado de `Modelo`, con sus datos y su material.

Con eso el juego no esconde, hunde ni inclina `Modelo`, y no muestra `Ruina`, humo ni fuego propios: no agregues `Obra`, `Ruina`, `fuego_`, `sano_` ni `dano_`. Lo que va agarrado de una pieza, como una antorcha, puede colgar de `Modelo`: se busca por el nombre. `./sk probar partida3d` revisa que estén la raíz, el nodo y los cinco archivos.

**Qué hace cada pedido.** Cuándo llega cada uno está en `docs/propuestas/edificios/guia.md`.
- **La primera llamada a `obra()` o a `vida()`** muestra el edificio como está, sin animar: es lo que pasa al cargar una partida. Después alcanza al avance sin saltos, aunque llegue de a tirones, y el primer golpe fuerte se ve caer.
- Si el avance baja, porque atacan la obra, lo último que se puso se cae, en el acto, y la grúa se vuelca con su poste. Para volver a subir espera a que lo caído se vaya.
- Un golpe se ve enseguida: la vida que se muestra llega en una décima de segundo a 0,62, que es donde se suelta la primera teja, y desde ahí baja según lo fuerte que fue.
- Al terminar la obra llega `vida()`: se asienta lo último, se van el andamio y la grúa, y vuelve el modelo de siempre. Si la terminaron con daño, sigue dañado.
- **`apurar()`**: alguien construye encima. Se va en 1,2 segundos, esté cayendo, en ruinas o desarmándose: entra en el segundo y medio que da el juego.
- **`a_la_vista(false)`**: sólo se recuerda. Se ve en sombra y al día, como en el 2D, pero sin humo, llamas ni polvo: subían y se asomaban a donde sí se ve.

**Lo que pone la partida, sola:**
- **El ritmo** (`Edificio3D.ritmo`): 1 son 12 pasos por segundo. Va de 0,5 a 8 y vale para la obra y el daño. El derrumbe y el desarme van en segundos de verdad.
- **El número del edificio** (`numero`) elige el derrumbe. Si dos vecinos caen a la vez y les toca el mismo, el segundo toma el que sigue. **Y si tiene algo pegado** (`pegado`), toma el que menos le tira encima: sale solo de los golpes de cada variante.
- **Al empezar**, `Piezas3D.relieve = true`, para que los escombros sigan el suelo, y `preparar()`, que lee los archivos.
- **El ensayo.** Con leer los archivos no alcanzaba: la placa armaba sus programas al dibujar la primera obra, y la imagen se paraba 1,1 segundos, o 3 con calidad alta, si no había nada guardado en el disco. Ahora `ensayar()` dibuja una obra y unas llamas cuatro cuadros, del otro lado del suelo que está en el medio de la pantalla: la primera obra tarda lo que un cuadro cualquiera. Se repite si se cambia la calidad: con otro suavizado de bordes son otros programas. Ahí la primera vez la imagen se para igual, y el menú lo avisa antes; dura menos porque `nitidez3d.gd` cambia también la opción del proyecto, y Godot los arma todos a la vez en vez de uno por uno. **Un material nuevo que recién aparece en la obra o al caer tiene que verse en `ensayar()`**, y quedar en una variable `static`: si nadie lo usa, Godot lo suelta, y el siguiente lo arma de nuevo. En el mismo ensayo va una copia de cada clase de cosa que hay en el mapa, y de cada planta y piedra que pueda haber (`_una_de_cada()`): si no, la imagen se paraba 2 segundos la primera vez que la cámara llegaba a unos árboles o a un pueblo. También van uno de los edificios que se hacen solos (`obra_sola.gd`), en obra y ardiendo, y las casas de cada pueblo que trae su obra.
- **El pasto vuelve de a poco** donde terminó de irse una ruina, en 3,5 segundos: lo hace `mapa3d.gd` con los mapas del suelo, sin que el edificio haga nada.
- **El sonido de los golpes** (`golpe()`, en `guiones/sonido.gd`): sonidos del juego, uno chico y uno grande por material, sólo si ese casillero está a la vista. Van en cuatro voces propias, uno cada 0,11 segundos como mucho y siempre el que más se oye desde el medio de la pantalla. El derrumbe entero lo sigue haciendo `FIRM_DIE`.

**El suelo de alrededor también cambia de a poco al empezar**, en 1 segundo: la tierra pisada, el camino que le llega y la tira arada que se va. Lo hace `_cambiaron()`, en `mapa3d.gd`, y las flores, los pastos, las piedras y los yacimientos crecen o se achican con él (`_poner()`, en `mapa3d_vegetacion.gd`). Los árboles de donde cambia una casa se van y crecen a la par de las casas (`_en_pueblos`), y los del monte pasan de un tamaño al otro en segundo y medio (`ESTIRON`); a toda velocidad, de una vez. **Un pueblo que se vacía queda como estaba mientras se cae**, con sus árboles, sus senderos y su campo arado (`vacios()`, en `mapa3d_vegetacion.gd`), y todo eso se va con la ruina. Lo que ya estaba al empezar o al cargar la partida, y lo que se acaba de descubrir, aparece como es; en pausa, lo que falta espera. **El color de la tierra de la obra** es el del campo por `PISADOS`, en `mapa3d.gd`: un suelo nuevo con `tono` se suma ahí, con el suyo, y el que ya no exista se saltea.

**Afuera de la huella** el suelo puede subir o bajar: `pz_piso()`, en `piezas.gdshaderinc`, lee la altura en `adentro(p)`, y la huella es la del edificio, no siempre de 3 x 3. Abajo siempre es llano: las reglas no ofrecen ninguna pendiente. Y contra la orilla no apareció nunca un edificio: en diez partidas de máquinas siempre quedó al menos un casillero, y lo que se le ofrece a una persona va del casillero 1 al 198 en los dos mapas que se miraron.

**Las cuatro banderas de las esquinas** las pone el juego en toda obra, y cuando termina, la cancelan o la destruyen se vuelcan para afuera en medio segundo y se hunden (`guiones/banderas_de_obra.gd`). Para que no estén dos veces, `u.traza(2.84, banderas=False)` pone estacas en su lugar.

La ruina dura unos 9 segundos en un edificio entero y desde 4 en una obra recién empezada; lo vendido, 8, y siempre tiene que entrar en los 12 que da el juego. Con `CORRAL`, los escombros del fuerte quedan a 0,42 casilleros de la huella como mucho; mientras se vuelca, el cabo de una lanza pasa a 0,7 del lado oeste. Las armas que esperan acostadas asoman 0,4 al oeste y 0,2 al este y al sur. Con un vecino pegado, algún tablón le atraviesa el muro mientras cae.

## Un edificio nuevo, paso a paso
1. **Escribí `NOMBRE_obra.py`** al lado del modelo, copiando `arte/normandos/fuerte_obra.py`. Son datos; qué es cada uno está en `arte/armado/taller.py`, clase `Obras`. Hacen falta cinco:
   - `PARTES` y `JUNTAS`: nombres de las funciones que arman el modelo, suyas o de `obra.py` y `objetos.py`. Las partes se construyen por separado; las juntas (un barril, un escudo, una lanza gigante) son una sola pieza. Un nombre que no existe para todo, y uno que nadie llamó avisa: si el modelo cambia, no se cae en silencio al plan de los demás.
   - `PLAN`: qué tramo del avance lleva cada parte, o una de sus llamadas: `("caseta", 1)`. Encimalos, que haya dos o tres lugares trabajando a la vez. Adentro de cada parte el orden sale solo: piedra por hiladas, postes, vigas, tablas, techo del alero para arriba, adornos. Y ninguna pieza queda puesta antes que la que la sostiene.
   - `FOCOS`: tres lugares de donde sale el humo cuando está dañado. Sobre un techo o una ventana.
   - `GUIONES`: los derrumbes (abajo).

   Y si hacen falta: `BAJA = (hasta, guion)`, el derrumbe de la obra que no pasó de ese avance; `alrededor(u)`, con estacas, tierra, pilas, andamios y grúa (el andamio se pide con la caja a rodear y no se pone donde choca: cuántos tramos entraron lo dice al correr); `turnos(ed)`, para correr turnos de a una pieza, que va aparte porque la `BAJA` depende de ellos; `ajustar(ed)`, para retocar una pieza en particular: de dónde viene (`ed.enteras`, `ed.izar`), qué le hace el daño; `CORRAL`, hasta dónde ruedan los escombros; `PRENDIDOS`, lo que va agarrado de una pieza; `GRUESO`, `TROZO`, `LADO_SUELO` y `DURA`.

   Los guiones se escriben corto con `arte/armado/guion.py`: `saca` (una caja sale y deja el hueco), `cede` (un lado del pie, y lo de arriba se vuelca para ahí), `afloja`, `suelta` (todo lo que está arriba de esa altura) y `voltea` (un palo; con `con=("collar", ...)`, lo que lleva atado en la punta se va con él). Si el edificio está girado, `aca = girado(24, (.09, -.10))` pasa los lugares de su plano al del casillero, y `aca.hacia(x, y)`, las direcciones.

   Lo que aparece en algunos:
   - `PRENDIDOS` tiene cuatro modos: `True`, una bandera, que sube y cae con su pieza; `False`, una luz o un humo, que se apaga cuando su pieza se mueve; `"entero"`, algo rígido en su propio nodo, como la rueda de la fábrica o los aros de la torre: baja a su lugar en la obra, gira recién terminado y cae con lo que lo sostiene; y `(turno, "suelto")`, lo que está parado solo en el suelo, como el carro o el camello del mercado. **Todo nodo que no es el del nombre del edificio tiene que estar ahí**, o se ve entero desde el primer día de la obra.
   - `PISO` y `AGUA`, para lo que está en el agua (`puerto_obra.py`): hasta dónde baja lo que cae, y a qué altura salpica. Con `AGUA` no hay tierra removida.
   - `FORRO = True`: el entablado que `tejado()` pone bajo las tablillas se va con ellas. Sin eso es una sola pieza de punta a punta, y al caer queda colgada de un poste. Lo llevan los siete comunes, y sus variantes lo heredan.
   - `DE_A_PARES = True`: los paños que vienen de a dos triángulos se parten de a dos. Sin eso, una pared de tablones torcidos puede quedar en serrucho, con medio tablón pegado al de al lado. Lo lleva la posada.
   - `MENUDO`: qué volumen es demasiado chico para caer solo y va con su vecino. Con `(volumen, (ancho, alto))`, además, de cuánto es cada paquete de tejas. `SIN_REVES_LEJOS`: las partes de cientos de piezas chicas que, de lejos, no llevan lados de adentro. Son lo que más baja el peso, la primera en la placa y la segunda en el disco.
2. **En el modelo**, lo único que cambia es la última línea: `taller.sacar(..., obras=taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], O, ob))`. El diccionario es de nodo del `.glb` a sus datos, y después van los módulos donde están las funciones que nombran `PARTES` y `JUNTAS`. Con eso salen `NODO_piezas*` por cada nodo, y `NOMBRE_piezas.tres`, el material.
   Una franja nueva del atlas se clasifica en `MATERIAL`, en `arte/armado/piezas.py` (piedra, madera, teja, metal, tela...): si falta, avisa.
3. **Simulá:** `arte/armado/simular.sh arte/CARPETA/NOMBRE.py 4` reparte los derrumbes en cuatro procesos (de uno a dos minutos) y dice cuántos megas dio. Después corré el modelo como siempre, `arte/normandos/construir.sh NOMBRE`: encuentra lo simulado en `.sk/obra`, y lo que no cambió no se simula de nuevo.
4. **Importá:** `construir.sh` ya dejó los `.import` (`importar.py`); falta `./sk godot --importar obra_prueba`.
5. **La escena:** `edificio_vivo.gd` en la raíz, y el nodo `Piezas` al lado de `Modelo`, con `datos = "res://.../NODO_piezas"` y `material`, `NOMBRE_piezas.tres`.
6. **Miralo** (abajo), de cerca y con la cámara de juego.

**Las casas de un pueblo van por otro camino,** más barato y sin simular nada: abajo, «Las casas de un pueblo». Si algún día hace falta un derrumbe simulado para varios nodos de un mismo `.glb`, `con_obra` lleva un renglón por nodo y cada uno sale con sus archivos.

### Una variante, paso a paso
Los siete edificios comunes tienen su `arte/edificios/NOMBRE_obra.py`, y la de una etnia lo usa entero, con un agregado de tres renglones: los tramos de la obra, los derrumbes, las pilas y los focos van por el nombre de las funciones y por lugar, y casi todo está en el mismo sitio. Probado con la mina griega y la vikinga, sin tocar nada más. **Lleva unos veinte minutos por edificio, casi todos de espera:** 5 escribirlo, 2 construirlo, 5 a 10 las fotos (según la fila de la oficina) y 3 mirarlas.

1. **En el modelo de la etnia, la última línea.** Donde decía `taller.sacar("griega_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D))`:
   ```python
   from armado.variante import Variante
   obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=ENTERAS, partes={"matas": (.880, .930)})
   taller.sacar("griega_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, F, G, O, N.ob))
   ```
   - `{"mina": obra}`: el nombre del nodo que devuelve `armar()`.
   - Después van **los módulos**: el propio, primero; `N`, el neutro tal como lo cargó la variante; y todos los que tengan una función de `ENTERAS` (los de la etnia que se usen, `O`, y `N.ob`). El propio lleva las suyas y `N` las que quedaron iguales: no hay que decir cuál es cuál.
   - `juntas`: las `ENTERAS` de la variante, lo que se arma como una sola cosa. Una función que pega algo **ya horneado** (la piedra con runas) va acá, y su tramo en `partes`.
   - **Algo alto que esté en `ENTERAS`** (una chimenea, una columna) bajaría entero, de una sola pieza. Nombralo en `partes` o en `es`, que mandan sobre `juntas`, y sube por hiladas: la fábrica griega lleva `es={"chimeneas": "chimenea_oeste", "chimenea": "chimenea_oeste"}`.
   - `partes`: las funciones propias que el neutro no tiene, con su tramo de la obra. Los tramos del neutro están en `PLAN`, en su `_obra.py`: ponela al lado de lo que se le parezca.
   - `es={"frontis": "chapa_reino"}`: **la tabla de equivalencias**, por si una función propia ocupa el lugar de otra del neutro con otro nombre. Queda con el nombre del neutro en todo: tramos, derrumbes, retoques.
   - Lo que haya que cambiar de verdad, con su nombre: `FOCOS=[...]` si el techo está en otro lado, `CORRAL=(...)`, `GUIONES=[...]`. `alrededor`, `turnos` y `ajustar` se cambian con una función que recibe también la común: `ajustar=lambda ed, comun: (comun(ed), lo_mio(ed))`.
2. **La escena:** `python3 arte/armado/escena.py frente3d/escenas/edificios/edificio6_etnia3.tscn`. Cambia la raíz, agrega el nodo `Piezas`, saca los `fuego_` y dice qué focos tenían, para ponerlos en `FOCOS` si no son los del neutro. Las luces, `Trabajando` y lo que gira quedan como estaban. Si `LUGARES` nombra algún `fuego_`, sacalo de ahí.
3. **Construí:** `arte/etnias/construir.sh griega mina`. No hace falta `simular.sh`: son pocos cuerpos y simula ahí mismo en medio minuto (y en borrador el cerro sale con otros bloques, así que no le serviría).
4. **Leé lo que dijo:**
   - `OJO, «x» no existe en esta variante`: la quitaste, y está bien, o tiene otro nombre, y va en `es`.
   - `OJO, funciones propias que ni PARTES ni JUNTAS nombran`: si las llama otra que sí está, nada; si no, a `partes`.
   - `OJO, PARTES o JUNTAS que nadie llamó`: las que `N` trae y tu `armar()` no usa. Nada que hacer.
   - `OJO, voltea: ... no hay ningún palo`: tus postes son de pedazos cortos. Caen solos; mirá que caigan.
   - `en la placa`, hasta 1 MB, y los `_piezas*`, hasta 3 en el disco. Las dos minas: 0,66 y 2,4 la griega, 0,40 y 1,3 la vikinga. Si se pasa: en la placa, `MENUDO` más grande o `DURA` más corta; en el disco, `LOSA=.42`, `SIN_REVES=("techo_boca",)` o `SIN_REVES_LEJOS`.
5. **Miralo**, con `./sk godot --importar obra_prueba` (la primera vez): `obra 0 1 33` entera, y `vida 1 .2 3;espera 1.5;destruido` con `--numero=0` y `--numero=1`. En la obra, que nada quede en el aire ni atraviese lo puesto; en los derrumbes, que nada salte para arriba, que no quede ningún poste parado y que lo largo caiga sobre la huella.

**Al escribir un `_obra.py` que van a usar diez**, nada por número: ni `("bloque", 12)` ni cuántas piezas tiene que haber. Cada etnia corta el suyo distinto. Los nombres, y los lugares.

### Los edificios y las casas de una etnia: dos atlas
Lo de `arte/etnias` lleva dos materiales, el de base y el de su atlas, y la obra los respeta superficie por superficie. No hay que hacer nada especial: `taller.sacar` ve si hay caras de los dos y deja, al lado de `NOMBRE_piezas.tres`, `NOMBRE_piezas_suyo.tres`. El juego lo encuentra por el nombre (`Piezas3D.el_suyo()`), y le pone a cada superficie el que le toca según el atlas con que vino (`Piezas3D.cubrir()`). Las tablas y el derrumbe son los mismos objetos en los dos: en la placa no se paga dos veces. El ejemplo entero es el maya: `arte/etnias/maya/{fuerte_obra,casas_obra}.py`.
- **Fuerte o edificio:** `arte/etnias/NOMBRE/fuerte_obra.py`, y en la última línea de `fuerte.py`, `obras=taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], Y, O, ob)`, con los módulos donde estén las funciones que se nombran. Los archivos llevan el nombre del `.glb`: `maya_fuerte_piezas.*`. `import fuerte_obra` va en ese mismo lugar y no arriba: necesita que `taller` ya esté.
- **Casas:** `casas_obra.py`, y `etnia.sacar_pueblo(..., obras=taller.con_casas("NOMBRE_pueblo", casas_obra, sys.modules[__name__], Y, C, ob))`. La línea `obra =` de la escena se escribe sola.
- **`sano_`, `dano1_` y `dano2_`:** un edificio por piezas es una sola malla. Lo `sano_` se suma a ella, y se construye y se cae como todo; lo `dano` sale del `.glb`: el daño lo hacen las piezas. Si con el daño tiene que faltar algo en particular (una crestería, medio techo), se dice en `ajustar`, con `p.dano`.
- **La escena:** la raíz con `edificio_vivo.gd` y el nodo `Piezas`, y sin los `fuego_`: esos lugares van en `FOCOS`, en ejes de Blender, (x, -z, y). Si `anotar` nombraba los `fuego_`, sacarlos de ahí.
- **De qué está hecha cada franja** lo dice `arte/armado/suyas.py`: la mayoría sale de cómo envejece, en su `datos.py`; ahí van las que no lo dicen y las que engañan (la turba es un techo). Si falta una, avisa. `PALOS` son las paredes de palos o cañas dibujadas en una sola lámina: se cortan de arriba abajo, o una casa redonda se cae como un tambor.
- **Lo que Marcas no ve:** una función que recibe dos mallas, o que está guardada en una lista antes de envolverla (`ARMAS = [(hacha, ...)]`). Va a la parte de la que la llama.
- **Si pasa de 6 MB en el disco,** al terminar dice qué partes pesan más: `LOSA` más grande (.42), `TROZO`, `SIN_REVES` para techos de paja y pisos, y menos andamios y pilas. El maya bajó así de 7,9 a 5,7.
- **OJO si se construye en otra PC:** el modelo escribe también escenas, y hay que traerlas: `frente3d/escenas/pueblos/puebloN.tscn` y `frente3d/escenas/edificios/edificio5_etniaN.tscn`. Si no, la que queda es la vieja, y las casas aparecen de golpe.

### Cuánto ocupa
**En la placa:** el fuerte, 2,19 MB, con sus cuatro derrumbes; las casas de un pueblo, 0,45 todas juntas. La Vega reserva de a bloques, y son un cuarto más (el fuerte, 2,74, según `memoria.py`). El tope es 3,5 un edificio grande y 2 uno chico. Lo dice el modelo al terminar, y `python3 arte/normandos/memoria.py` lo suma con todo lo demás, leyéndolo de `NODO_piezas.json`.

Se simulan 24 cuadros por segundo, y de cada cuerpo se guardan sólo los que hacen falta para que, yendo derecho de uno al otro, ningún punto suyo se aparte más de 0,003 casilleros (`TOLERA`, en `derrumbe.py`): lo que todavía no se movió, lo que cae parejo y lo que ya quedó quieto no ocupan nada. Es la mitad de los cuadros o menos. Cada uno son 8 bytes: el giro en 32 bits y el corrimiento en otros 32. Qué cuadros están lo dice un bit por cuadro, así el sombreador encuentra el suyo sin buscarlo; por eso un derrumbe dura **4 segundos como mucho**. Lo escribe `Derrumbe.textura()` y lo lee `pz_cuerpo()`, en `piezas.gdshaderinc`: si cambia uno, cambia el otro. Lo que más pesa es cuántos cuerpos hay y cuántos derrumbes.

### Los guiones de derrumbe
Lugares en casilleros desde el centro: x al este, y al norte, z arriba. Lo que hace falta casi siempre:
```python
[(.12, "revienta", dict(caja=((-.46, -.72, 0), (.80, .12, .52)), desde=(.16, .35, 0), lejos=.42)),   # sale el pie de un lado: la torre se vuelca
 (.95, "afloja", dict(donde=(.10, -.60, 1.15), velocidad=2.4, hasta=.05)),                           # se quiebra en el aire
 (1.7, "suelta", dict(altura=.42, en=.6))]                                                           # y nada queda de pie más arriba de eso
```
- **Para que algo se vuelque**, sacale el pie hasta pasar el medio, dejando un cuarto del lado contrario: ese borde es la bisagra. Si se le saca parejo, baja derecho. Si igual se queda parado: soltalo de lo que tenga pegado al lado (`separa`), aflojá la bisagra (`afloja` con `alcance`) y, si no tiene peso de ese lado, dale un empujón arriba (`empuja`). Los tres están en la segunda variante del fuerte.
- `revienta` empuja con toda la fuerza: `lejos` entre 0,2 y 0,4. Con más, salen piezas disparadas.
- **Un palo gigante parado** (una lanza, un mástil, un escudo apoyado) no cae con `revienta`, que lo busca por su centro, a media altura: se vuelca con `voltea`, que lo inclina sobre su pie hacia donde se le dice y lo suelta. Para adentro o a lo largo del frente: mide lo que mide, y para afuera cae sobre el vecino. Tarda alrededor de segundo y medio, así que todos en los primeros 0,7. Y que se rompa el muro donde se apoya, o queda cruzado arriba con el cabo afuera.
- **Lo que no se cae puede hundirse.** `hunde`: una loma, o el corazón de un cerro, baja de a poco bajo lo que tiene encima, y todo se viene para adentro (`mina_obra.py`). Sin eso el corazón de la mina quedaba parado, negro y de dos metros, con las rocas alrededor. Vale para lo que es de tierra; lo que por su dibujo es otra cosa se declara: `SON = {"corazon": "tierra"}`.
- **Una cáscara que se cae:** los bloques del cerro vienen sin las caras que no se ven. `FONDO = {"bloque": .20}` les cierra el dorso con una punta a esa hondura, en piedra, y así también chocan.
- **Para que el muro quede en pie como un cuenco**, `salvo=("muralla",)` en los `afloja` y los `suelta`: se parte sólo donde le pega algo.
- `CORRAL = (1.70, 1.85)` pone un límite alrededor. Lo chico, piedras y tejas, choca con él mientras cae; lo largo lo cruza, porque apoyado en el aire se notaría. Al final, lo que quedó más afuera se corre de a poco para adentro (`_para_adentro`); lo demás no se toca.
- Los puntos y las cajas cuentan el centro de cada piedra. Todos los pedidos están explicados en `Derrumbe.correr()`, en `arte/armado/derrumbe.py`.
- **En una obra baja no hay torre que se vuelque:** se le saca el pie al muro por tramos, salteados y de a uno (`lejos` cerca de 0,28), y se suelta todo lo demás en un segundo (`suelta`). Ver `BAJA` en el fuerte.
- Lo que el derrumbe deja en el aire lo termina de bajar `arte/armado/apoyos.py`, solo, como último paso. Para medirlo o corregirlo en algo ya hecho: `arte/armado/apoyos.sh [--corregir] CARPETA/NOMBRE...`.
- Sin guion el edificio tiene que quedar de pie. Si se cae solo, hay piezas encajadas que Bullet separa a los golpes: mirá cuáles se mueven en los primeros cuadros.

### Reglas para los que vienen
Esto se vio en el fuerte y no se arregla en el sombreador: está en su modelo, en sus turnos o en su simulación. El próximo tiene que nacer así.
- **Que se quiebre al pegar.** En la tercera variante la torre se apoya entera sobre los escombros, queda medio segundo quieta y recién ahí se deshace. El `afloja` o el `suelta` va en el instante del golpe, no después: mirá el cuadro en que toca y ponelo una décima antes.
- **Que haya para dónde caer.** Cada variante, para un lado distinto: el juego elige la que cae para donde no hay nadie. Con vecinos en todos lados, algún techo o tablón les atraviesa el muro igual: los `revienta` de los costados, con `lejos` de 0,2 como mucho; `CORRAL`; lo que se vuelca, hacia el frente o hacia el fondo; y al menos una variante que se siente sobre su propia huella. `simular.sh` dice cuán lejos llegó la que más.
- **Escombros bajos en el medio.** La tropa puede cruzar en el acto por donde había un edificio, y se la ve caminar entre las torres que caen. Las reglas son así. Se nota menos si lo que queda en el medio es bajo. Taparla con más polvo no sirve: se probó pidiendo unos 60 copos grandes más, al ras, y los soldados se ven igual, pero la caída no.
- **Las piedras, de algún lado:** `ed.enteras()` y `ed.izar()`, arriba. El ejemplo es `arte/normandos/fuerte_obra.py`.
- **Las cuentas de tiempo, con lo que dura en la partida:** 33 segundos la obra entera, no los que se eligieron para probarla sola. Miralo con `obra 0 1 33`.
- **La grúa, adonde llegue.** El brazo mide lo que haya de su pie a lo más lejano que lleva, y ni un poco más: así no pasa por arriba del vecino. En el fuerte está en el patio, entre dos casetas, y no atrás de la torre.
- **El andamio que se saca antes** puede chocar con lo que se pone después: `andamio(salvo=lambda p: p.turno > .47, sale=.545)`. Sin eso no entra casi ninguno.
- **Lo que se repara, en orden:** después de tocar `p.dano`, `ed.dano_en_orden()`. Ninguna tabla se cae antes que sus tejas, ni vuelve después. Para que algo se incline y no se caiga, `p.ladea = (con cuánta vida, eje por ángulo)`. Y a lo largo que está parado hay que decirle para dónde se tumba si venden o atacan la obra (`p.hacia`): solo, cae para afuera.
- **Un entablado vencido** es una sola lámina de veinte triángulos: `por_dentro()` ya no le tapa el borde como si fuera un agujero, que asomaba entre las tejas hasta que terminaba la obra.
- **El forro de un techo es una sola lámina** y se pone después de todo el techo. Al desarmar se va 0,15 de avance antes de su turno, para acompañar a las tablas (`PZ_FORRO`), y al derrumbarse se encoge en tres o cuatro cuadros; si en el edificio nuevo las tablas de un techo se ponen mucho antes que sus tejas, hay que cortarlo en franjas, una por tabla.
- **Una tela que se cae flamea** desde donde cuelga (su pivote). Hace falta que sea una grilla, no un rectángulo de dos triángulos.
- **Nada plano y grande en la utilería.** Lo acostado se hunde ladeado, pero una lona o una bandera tirada en el piso igual desaparece en dos cuadros.

## Una guarida de monstruos

Aparece siempre terminada (`OMONSRES.cpp`, `build_firm_monster()`): su `guarida_NOMBRE_obra.py` lleva sólo el daño y los derrumbes, sin `alrededor` ni `BAJA`. La revisa sola `--prueba=edificios` (`guiones/probar_guaridas.gd`; con `--guaridas=1`, sólo eso): con el daño se le tienen que caer tres piezas o más, en tres momentos.

- **Los materiales:** `FRANJAS = GUARIDAS` agrega hueso, barro, nieve y cuero, cada uno con su peso, su aguante, su dorso, su polvo y su sonido. Si en una la franja es otra cosa, se cambia ahí: `{**GUARIDAS, "tabla": "teja"}` hace que las hojas secas caigan de a manojos.
- **Una piel de una sola lámina** (un cuerpo, un huevo, un cuero): `gajos=(a lo largo, alrededor)` en `piel()`, `bulbo()`, `cuerno()` o `manto()`, y `"gajo"` en `PARTES` y en `GAJOS`. El dibujo no cambia. El espesor va en `GRUESO`.
- **Lo que cae entero** (la calavera, la punta de acero): su función en `JUNTAS`, o `entero(m, dibujar)`. Con dos caras, afuera y adentro: `junta=` y `cascaras()`.
- **La tierra no se cae.** `cesped`, `tierra` y lo que `SON` llame así queda o se hunde: el musgo que está en altura va como barro, con `COMO`.
- **Por dentro y con el daño:** `REVES`, el color del dorso (claro en el barro y el hueso); `orillas()`, para que el canto de un gajo caiga con él; `SIN_GRIETAS = True`, para la nieve y la paja, que no se rajan.
- **El fuego, sólo donde arde:** `FOCOS` puede tener menos de tres lugares, o ninguno.

## Las casas de un pueblo
Dieciocho casas por nación y decenas de pueblos: **una sola tabla para todas y ningún derrumbe simulado.** Lo escribe `arte/armado/casas.py` y lo mueve `guiones/casa3d.gd`, con el sombreador de los edificios. El ejemplo es el normando.

**Qué cuenta cada una.** Se midió en tres partidas de 12.000 pasos: cada pueblo cambia de cantidad de casas una vez cada dos o tres minutos, pero a los tirones (la mitad de las veces, antes de los 25 segundos; una de cada diez, antes de los 4), casi siempre de a una, y **cada vez se mudan todas**: de 2.000 casas no quedó ninguna en su lugar. Por eso:
- **La que se muda** (`Pueblo3D._emparejar()`) es la misma casa en otro lado: se empareja con la que llega más cerca, de su gente y de su tamaño, y conserva el modelo. Se desarma y se arma al lado; el pueblo entero, en unos dos segundos, sin polvo ni ruido.
- **La nueva** se construye en 7 a 9 segundos: zócalo, entramado, barro, puertas y ventanas, techo del alero para arriba, chimenea y lo que se apoya contra la pared. El humo sale cuando está.
- **La abandonada** se viene abajo en tres a seis, según lo alta que sea: chimenea, techo por tramos, paredes de arriba para abajo, cada una alrededor de su pie. Queda un rato y la traga la tierra.
- **Un pueblo que va y viene** entre cuatro y cinco casas no tiene ninguna nueva ni ninguna abandonada: sólo cuentan si en medio año no hubo tantas, o tan pocas (`DE_VERDAD`).
- **Recién fundado,** se construye todo: la casa, el mástil, que se para y después iza la bandera, la huerta, el pozo. **Al quedarse sin gente,** se cae todo, y las plantas se van recién con la ruina.
- La primera vez que se lo ve, al cargar una partida y en la niebla, todo está como está. **Recién fundado es el que aparece donde ya se conocía el lugar** (`recien_fundado()`, en `mapa3d_vegetacion.gd`): el que se descubre explorando ya estaba.

**Cómo anda.** Todo sale de un solo reloj, los segundos de obra. Mudarse es darle marcha atrás, así que una casa a medio hacer se va desde donde estaba. La mudanza y la obra van al ritmo de la partida; la ruina de un pueblo vacío, en segundos de verdad. Mientras se mueve, una casa dibuja la misma malla que quieta, con otro material; de cerca, la nueva y la que se cae suman los lados de adentro. Hay una nube de polvo por casa nueva o caída, y ninguna para las que se mudan.

**Otra nación:**
1. `arte/CARPETA/casas_obra.py` al lado de sus casas, copiando el normando: qué funciones arman cada parte, qué tramo de la obra lleva cada una, y cuáles son techo, pared, piso, zócalo y chimenea. Qué es cada nombre: `arte/armado/casas.py`, clase `Casas`. No hace falta partir ni marcar nada en el modelo.
2. En su `pueblo.py`, `taller.sacar(..., obras=taller.con_casas("NOMBRE", casas_obra, sys.modules[__name__], casas, ob, O))`. Sale `NOMBRE_piezas.*`: la tabla, los lados de adentro, el material y un `.json`. El modelo quieto se ve igual, píxel por píxel. Con su propio atlas: arriba, «Los edificios y las casas de una etnia».
3. En su escena, `obra = "res://arte/CARPETA/NOMBRE_piezas"`. Sin eso, las casas suben del suelo y se hunden, como antes. Un pueblo mezclado muestra las dos cosas a la vez: cada casa, la de su gente.
4. `./sk godot casas_prueba --fijo 30 --cuadros 500 --nombre x -- --raza=N "--guion=nueva;espera 9;mudanza;espera 2;muda;espera 3;vacio;espera 9" --salida=/tmp/x --cada=10`. Se le puede pedir una sola, con `--cuales=`.

Los números que se tocan son pocos: `SEGUNDOS`, en `casas_obra.py`; `LLEGA`, `SE_VA` y `QUEDA`, en `casa3d.gd`; `RETRASO`, `LIBRE` y `DE_VERDAD`, en `pueblo3d.gd`.

## Mirarlo
**Solo**, sin partida:
```bash
./sk godot obra_prueba --fijo 30 --cuadros 600 --nombre x -- "--guion=obra 0 1 18;espera 2" --salida=/tmp/x --cada=20 --ancho=8
# un puerto, con --agua=1: la orilla, el agua y el lecho
arte/armado/tira.py /tmp/x tira.jpg --columnas 6            # o video.mp4, con --cada=1
```
**Para saber si algo cambió**, `--png=1`: guarda los cuadros enteros, sin la bandera ni las llamas, y dos corridas dan exactamente lo mismo. Al terminar la obra vuelve el material de siempre: con `obra .84 1 3;vida 1 1 6`, en ese cuadro cambian más de 24 niveles 776 píxeles de 921.600 de cerca, casi todos en líneas de sombra de los aleros, y 124 con la cámara de juego.
El guion encadena órdenes: `obra 0 1 18`, `quieto 2` (nadie trabaja; y probá también lento, `obra .86 1 12`, que es como va en una partida), `pausa 1`, `vida 1 0.2 6`, `destruido`, `vendido`, `cancelado`, `encima` (construyen ahí mismo). Todas las opciones están arriba de `guiones/obra_prueba.gd`. Con `--sinpolvo=1` se ve la simulación pelada. **Mirá siempre:** frenar en el medio, empezar en 0,6, un salto grande, y el momento en que vuelve al modelo de siempre. Y el cuadro justo de `destruido`, `vendido` y `cancelado`, con `--cada=1`, en la obra al 3, 15, 35, 55, 85, 89 y 95 % (en los dos últimos se están yendo la grúa y el andamio), sano y ardiendo: ahí se esconden los saltos, y en una tira de a seis cuadros no se ven. **Contalos:** un píxel que cambia mucho en un cuadro y está quieto en el anterior y en el siguiente es algo que apareció o se borró de golpe.

**En la partida.** La simulación da siempre lo mismo: en la semilla 42, el fuerte de (188, 19) empieza a caer en el paso 12102; en la 5, al de (104, 36) lo destruyen en obra en el 12749.
```bash
./sk godot partida3d --fijo 30 --nombre x -- '--sim={"semilla":42,"reinos":7,"dificultad":4}' --hasta=12060 --camara=189.5,20.5,14 --secuencia=/tmp/x,48,9      # 48 cuadros, uno cada 9
```
La prueba automática es `guiones/probar_obra.gd`, adentro de `./sk probar partida3d`: un fuerte que cae, una obra atacada hasta destruirla (sola: `--prueba=obra --atacada=104,36`, con la semilla 5 y `--hasta=12540`; anda sin placa) y una partida de una persona. Con `--carpeta=RUTA` deja los cuadros de cada momento.
