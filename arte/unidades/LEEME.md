# Lo que se mueve y no es gente

Armas, barcos, caravana, monstruos y dioses, hechos por código con los materiales de los edificios. **El ejemplo para copiar es `catapulta.py`**; para algo esculpido, `caravana.py` o `deezboanz.py`.

**Con dejar `frente3d/arte/unidades/NOMBRE.glb` (y su `.tres`) alcanza:** el juego lo encuentra solo. Nadie edita `entidades3d.gd` ni una tabla. Los nombres están en `frente3d/guiones/unidades.gd`; el que no tiene modelo sigue con su marcador.

```bash
python3 arte/unidades/original.py catapulta .sk/x.png     # 1. SIEMPRE primero: sus dibujos de 1997, su lámina y cuánto dura cada movimiento
BORRADOR=1 arte/unidades/construir.sh catapulta            # 2. arma catapulta.py en 10 segundos; sin BORRADOR, lo que se comitea
./sk godot revision_unidades --importar --nombre x -- --cuales=catapulta --giros=20,110,200,290 --t=0 --nivel=cerca      # 3. mirarla
./sk godot partida3d --nombre x -- --camara=catapulta,24 --sim='{"partida": "..."}'      # en la partida; una con de todo: .sk/eventos/preparadas/TODAS.SAV
python3 arte/unidades/original.py catapulta docs/propuestas/unidades/catapulta.jpg --con capturas/x.png     # 4. al lado del original: ésta se comitea
./sk probar unidades                                       # 5. menos de un minuto, sin placa
```
Más opciones (movimientos en fila, momentos, el fuerte al lado para la escala, acercarse a una parte): arriba en `revision_unidades.gd`.

## Un guion
Cinco partes: medidas, `HUESOS`, `armar(m)`, movimientos y `T.sacar(...)`. La cabeza de `taller_unidad.py` trae el esqueleto mínimo.
- **Mira al sur (-Y)**: su izquierda es +X. Un casillero es 1, un soldado mide 0,85, y 32 píxeles del dibujo original son un casillero. El suelo (o el agua) está en z = 0.
- **Rígido:** `with m.en("rueda_d"): ...`, y todo lo de adentro gira con ese hueso, alrededor del punto que dice `HUESOS`. **Que se dobla:** `m.en(f)`, con `f(punto) -> {hueso: peso}`.
- **Piezas:** las de los edificios (`malla.py`: `viga`, `tubo`, `torno`, `tabla`, `bloque`; `obra.py`: `chapa`, `atadura`, `lona_ancha`, `escudo`; `objetos.py`: `barril`, `cajon`, `rueda`) y las de `formas.py`: `volumen` (cuerpos, cascos, bultos), `cordon` (sogas y correas), `mechon`, `ojo`. Las franjas del atlas, con sus fotos: `docs/propuestas/edificios/guia.md`, «Estilo».
- `malla.BAJO` es la versión de lejos: las piezas ya salen con menos lados; sacá lo chico con `if not malla.BAJO`.
- **Color del reino:** las franjas `manto`, `toldo`, `pano`, `bolsa` se tiñen solas; en madera o metal, `x=1`. Un monstruo no lleva nada.
- **Lo que al atlas le falta** (pelo, escamas): un atlas chico de familia, `atlas_NOMBRE.py`, con `T.familia("NOMBRE")` antes de modelar. El ejemplo es `atlas_armas.py`. Uno por guion.

## Los movimientos
`{"quieto-loop": (segundos, f), ...}`, con `f(fase de 0 a 1, segundos) -> {hueso: (grados x, y, z)}`, o `(grados, (dx, dy, dz))` si además se corre. Segundos en treintavos.

| Nombre | Hace falta | Cuidado |
|---|---|---|
| `quieto-loop` | siempre | que respire: una vela, una soga, la cabeza. No lo mismo que caminar |
| `caminar-loop` | siempre | `paso=` es cuántos casilleros avanza en una vuelta: una rueda, 2πr. Si no coincide, patina. `T.pisada` y `T.plegar` hacen las patas |
| `atacar_1`, `atacar_2`... | uno por ataque del original | el golpe o el tiro, a los segundos que dice `original.py`; después puede seguir volviendo |
| `morir` | siempre | lo que dura en el original más medio segundo; después desaparece. El de un monstruo queda tendido 7 s: que termine en el suelo, no enterrado |
| `guardia-loop` | un monstruo | lo que hace entre golpe y golpe. Si no está va `quieto`, y parece que dejó de pelear |
| `golpeado`, `morir_2` | si se puede, un monstruo | recibir un golpe, medio segundo; y caer para adelante. Con que estén, se usan |

Lo que se repite termina donde empezó: lo que gira, vueltas enteras.

## Lo que mide la prueba
- **Triángulos, de cerca y de lejos:** 6.000 y 1.500 si su lado más largo pasa de 1,1 casilleros; si no, 3.000 y 750. El que trae tres mallas (cerca, juego y lejos): 14.000, 4.000 y 1.500 un dios, y 12.000, 3.500 y 1.200 un monstruo; cuál se dibuja lo dice `Tropa.repartir()`, como en la gente. La de lejos es la que se ve jugando, si no hay de juego, y la que hace la sombra.
- **Color del reino:** por lo menos el 5 % de lo que se ve; un dios, el 2 %; un monstruo, nada.
- **Tamaño:** parecido al del dibujo. Un barco sigue bajo el agua; lo demás apoya en el suelo.
- **Texturas:** un mapa propio de 512 por modelo (0,33 MB: cuatro son uno de 1024). `lado=1024` sólo si de cerca se nota. Un atlas de familia de 512 suma 0,75 MB una sola vez.

## Los trece monstruos, en general
Los hicieron cuatro manos a la vez, cada una con su taller y su material: `criatura.py`, `escultura.py`, `bichos.py` y `brutos.py`, en las secciones que siguen. Lo que comparten:
- **Tres mallas** (`cerca`, `juego`, `lejos`) de 12.000, 3.500 y 1.200 triángulos, tres mapas propios de 1024 y nada de color de reino.
- **Todos salen con `construir.sh NOMBRE`**; los que parten de un cuerpo de hombre necesitan la base humana, y el guion se da cuenta solo.
- **La sombra se achica 6 mm** al importar (`importar_unidad.gd`): es la malla de lejos, que asomaba por afuera de la de cerca y la salpicaba.
- **Para verlos en una partida:** `pruebas/unidades/monstruos.sh` arma cuatro con los trece (quietos, andando, peleando y cayendo), y con uno a cuatro nombres (`monstruos.sh pfith wyrm`), también con su guarida atrás. Dice con qué cámara.

## Los que tienen cuerpo: `criatura.py`
`wyrm.py`, `sauroid.py` y `holgh.py` no usan el taller de los edificios: se esculpen, y salen con `construir.sh` igual que los demás (necesitan la base humana de `arte/personas/LEEME.md`; cada uno, de 2 a 5 minutos).
- **La forma:** piezas cerradas (`tubo`, `elipsoide`, el cuerpo de `cuerpo.hacer`) que `b.esculpir` funde en una sola piel; lo duro (cuernos, garras, armas, ropa) va aparte con `b.sumar`. De ahí salen tres mallas, `cerca`, `juego` y `lejos`: 12.000, 3.500 y 1.200 triángulos como mucho. `Tropa` elige cuál, con los números de las personas.
- **La piel:** `pinta(L)` llena color, relieve, brillo y metal, texel por texel, en tres mapas propios de 1024 (`_propio`, `_normal`, `_orm`), con `criatura_tropa.gdshader`. `K.escamas` monta tejas hacia donde se le diga; `K.sembrar` reparte dónde nacen.
- **Los movimientos:** `f(fase, segundos) -> {hueso: matriz}`, con `pose.Pose` para el cuerpo de hombre y una línea que se dobla para las colas. El modelo queda parado como en el primer cuadro de `quieto`. Al armarlo dice cuánto se mete en el suelo cada movimiento, y con qué hueso.
- **Trampas:** el acero con mucho metal devuelve el cielo y se ve celeste (`L.metal` .46 alcanza). Un arma que cae se suelta del puño, si no atraviesa el piso. `BORRADOR=1` tarda la tercera parte, pero las formas finas cambian: mirar también el definitivo.

## Armas
`catapulta.py`, `balista.py`, `lanzallamas.py`, `canon.py`, `puercoespin.py` y `unicornio.py`; lo común está en `armas.py`, y lo que les falta a los edificios (hierro fundido, púa, fuego y brasa), en `atlas_armas.py`.
- **Su material es otro:** `armas.gdshaderinc` es `unidad.gdshaderinc` más el fuego que brilla. Lo que se cambie en uno hay que cambiarlo en el otro.
- **`armas.py` les cambia tres partes al taller cuando se carga** (`T.Cuerpo`, `T._mover` y `T.TRES`): ahí un hueso puede crecer, para una llama o algo que se dispara. Si cambia `taller_unidad.py`, hay que mirarlo.
- **Para verlas:** `pruebas/unidades/armas.sh` arma tres partidas, quietas y andando, peleando, y subiendo por una rampa, y dice con qué cámara. Antes, `./sk probar unidades`.

## Lo que tiran, lo que revienta y lo que arde
Lo pone `frente3d/guiones/tiros3d.gd` para todos, también para la gente y los barcos; un arma no lleva humo ni bala propios.
- **Lo que vuela** se elige por el dibujo del original (`COSAS`, con el número de `PROYECTIL_SPRITE`) y se modela ahí mismo: flecha, lanzón, saeta del unicornio, lanza, bala y piedra. Va derecho de quien tira al casillero al que le tira (`PROYECTIL_BLANCO_X`): la posición que da la simulación está corrida por el dibujo del 2D, y termina hasta tres casilleros antes.
- **Un estallido** nuevo: `tiros.reventar(id, dónde, clase, azar)`, en cada cuadro mientras dure; empieza una sola vez.
- **Un fuego que use ruido** toma `ruido_fuego.gdshaderinc`: con el seno de siempre, las llamas salen cortadas en escuadra en algunas placas.

## Cómo pelean los monstruos: `frente3d/guiones/pelea_monstruos.gd`
- **Cambiar sólo los movimientos:** `arte/personas/blender.sh arte/unidades/mover.py NOMBRE`. Al hacer un modelo entero también hay que pasarlo después: es el que alisa los saltos de los brazos (`alisar.py`).
- **Verlo:** `pruebas/unidades/pelea_monstruo.sh wyrm` deja `capturas/pelea-wyrm.jpg`, con el dibujo de 1997 de cada momento en la esquina. Con `lejos`, como se ve jugando. Las otras escenas, en ese archivo.
- **La `FICHA`** dice en qué segundo de cada ataque toca el arma y hasta dónde llega. Con eso el golpe cae cuando la simulación saca vida, y el monstruo se para a la distancia justa. Si cambia un ataque hay que cambiar su renglón: `./sk probar unidades` lo mide y avisa.

## Lo que hace la partida con cualquiera de ellos
- **En una cuesta se inclina** con el suelo de adelante, de atrás y de los costados (`_acostar`, en `entidades3d.gd`), menos la gente, los barcos y los dioses.
- **El mouse lo elige por donde se lo ve,** contra los triángulos del modelo de lejos, y el aro mide lo que mide él. Lo revisa `./sk probar unidades`.
- **Lo que queda de un arma o de una caravana** se hunde en 0,9 s, después del medio segundo de siempre.

## Huesos, carne y piedra: `escultura.py`
`deezboanz.py` (huesos), `haubudam.py` (carne, a partir de una persona) y `rokken.py` (piedra) no usan las piezas de los edificios: se esculpen con `escultura.py`, y todo el detalle va en un mapa propio de 1024 (`NOMBRE_color`, `_normal`, `_orm`; 3 MB en la placa).
- **La forma:** `Arcilla` es un volumen: `palo`, `curva`, `bola`, `caja`, `aro`, con `k=` se funden y con `saca=True` se sacan; `relieve(f)` lo raspa; `cuerpo(V, T)` mete una malla cerrada. Cada `Parte` se achica sola a los tres niveles: 12.000, 3.500 y 1.200 triángulos en total.
- **El color:** una función `pinta(P, N, cav, ao)` por parte: dónde está el punto, para dónde mira, si es lomo o hueco y cuánto cielo ve. Lo que `brilla` (ojos) da luz.
- **Las poses:** `bipedo.py`, para lo que anda en dos patas: se dice dónde van los pies, las manos y la cadera. `desarmarse()` hace caer cada parte por su lado.
- **Lo que tiene calados** (costillas, grietas) no baja de triángulos: `lejos=` le da otra forma más simple para el último nivel.
- **Un solo material con lana y color del reino:** la caravana. `pinta` puede devolver `alfa` (0 = se tiñe del reino, 1 = no) y `sacar(..., sombreador="caravana", cartas=...)` suma mechones recortados: su dibujo va en la tira de abajo del mapa, y se siembran sólo en el contorno (`cartas()` y `Lana` en `caravana.py`). De lejos no hay ninguno. Su mapa mide 1792 (9 MB en la placa).
- `BORRADOR=1` sale con la mitad del detalle en un minuto; entero, de dos a seis. Avisa con «OJO» si se pasa de triángulos o si un pedazo del mapa quedó estirado.
- El que parte de una persona necesita la base humana (`arte/personas/LEEME.md`); `construir.sh` se da cuenta solo.

## Pfith, Rattus y Broosken: `bichos.py`
`pfith.py` (cuerpo pelado, coraza y arma), `rattus.py` (pelo corto, ropa, cola y capa) y `broosken.py` (pelo largo) usan **`bichos.py`**, no `taller_unidad.py`. Hace falta la base humana de `arte/personas/LEEME.md`.
```bash
BORRADOR=1 arte/unidades/construir.sh pfith      # un minuto y medio, para probar formas; sin BORRADOR, unos cinco: lo que se comitea
MOVER=1 arte/unidades/construir.sh pfith         # sólo los movimientos, con las mallas de la última vez: segundos
```
- **Se esculpe en arcilla** (`Masa`): formas que se funden (`elipsoide`, `capsula`, `tubo`), cada una con su hueso y de qué está hecha. Lo que tiene cuerpo de hombre parte de `humano(...)`: el de MakeHuman, llevado a las articulaciones `J` del bicho, sin la cabeza, las manos ni los pies.
- **La pintura** (`pinta(L)`) recibe cada punto con su lugar, cuánto cielo ve, si es lomo o hueco y de qué material es; llena color, relieve, rugosidad y metal. Todo va en una textura propia de 1024: color, relieve y oclusión con rugosidad y metal.
- **Tres mallas:** cerca (12.000), juego (3.500) y lejos (1.200). La de lejos sale de la arcilla y tiene su lugar aparte en la textura.
- **Movimientos** con `Pose`: `tronco`, y después `brazo` y `pata`, que doblan solos el codo y la rodilla para llegar a donde se les dice.
- **El pelo largo** son tiras con recorte (`bicho_pelo_tropa`): ocho mechones dibujados, sembrados sobre el cuerpo. Ninguno cruza por delante de los ojos.
- **Material:** `bicho.gdshaderinc`. No lleva color de reino; los ojos brillan.

## Barcos
`mercante.py`, `transporte.py`, `carabela.py` y `galeon.py` ponen las medidas; lo común está en `barco_piezas.py` (casco, cubiertas, castillos, velas, jarcia, cañones y el hundimiento) y las telas, en `atlas_velas.py`.
- **El agua está en z = 0.** El casco sigue hasta -0,2; ninguna cubierta puede bajar de 0, porque el agua se dibuja como un plano y se la vería adentro.
- **Van en dos mitades,** los huesos `proa` y `popa`: al hundirse se parten al medio, como en el original. A los 1,2 s no queda nada arriba del agua.
- **Tiran de costado:** el juego los pone así. `atacar_1` es la banda de babor y `atacar_estribor` la otra; cuál va lo decide `estelas3d.gd`, mirando para dónde salió la bala.
- **Espuma, estela, remolino y humo** los pone `frente3d/guiones/estelas3d.gd`, con dos renglones del `.tres` que escribe `B.datos(...)`: `metadata/flota`, lo que mide el casco a flote, y `metadata/bocas`, dónde están los cañones. `T.sacar` pisa el `.tres`: `B.datos` va después.
- **Para verlos:** `python3 arte/unidades/partida_de_barcos.py` arma tres partidas (quietos al lado del puerto, en marcha y entrando, y peleando) y dice con qué cámara mirarlas. En la revisión, `--piso=agua`. `CUENTA=1` adelante de `construir.sh` dice cuántos triángulos lleva cada parte.

## Los diez dioses, en general
Los hicieron cuatro manos a la vez, cada una con su taller: las cuatro secciones que siguen; en la segunda vuelta (G-98), uno por dios. Cada uno tiene lo suyo en su archivo de `frente3d/guiones/`; `dioses_cielo3d.gd`, `dioses_sabios3d.gd` y `poder_humo.gd` sólo reparten. Lo que comparten:
- **Tres mallas** (`cerca`, `juego`, `lejos`) de hasta 40.000, 10.000 y 2.500 triángulos, un mapa propio de 2048 (la oclusión, rugosidad y metal entra a la mitad, menos la del Fénix) y su sombra en el `.tres` (`metadata/sombra`), si se deshace al irse.
- **Quién los llama:** `entidades3d.gd`. `CON_ZONA` son los que usan su poder en un lugar; el casillero viene en la foto (`UNIDAD_PODER_X`, `_Y`), también el de la computadora. Cada uno se dibuja solo, y `poderes` queda para la prueba.
- **La zona** de los cuatro que alcanzan varios casilleros es la misma de `UnitGod::cast_power`, en escalera: la dibujan `gran_sanador_suelo`, `dominamentes_suelo` y `genio_suelo`; la de Kukulcán es la elipse que separa esos mismos casilleros.
- **Para verlos juntos:** `pruebas/unidades/dioses.sh` arma cuatro partidas (quietos, en vuelo, con su poder y yéndose) y dice con qué cámara.

## Dioses esculpidos: el dragón, Thor y el Fénix
`cielo.py` es su taller: no se arman con piezas, se funden caños y bolas en una sola superficie, y la piel (escamas, plumas, cuero) se calcula en cada punto de un mapa propio. Arriba de `cielo.py` está cómo se usa; el ejemplo es `dragon.py`.
- **Formas en 15 segundos:** `MIRAR=/ruta/x` adelante saca tres fotos en gris (`x_0.png`...) y no exporta nada.
- **Tres niveles**, que salen de achicar la misma malla. `hasta=` dice en cuáles está una parte: los dientes, sólo de cerca.
- **`Cadena`** es el eje de un miembro: de ahí salen la forma, los pesos de los huesos, las costuras y por dónde va cada punto (`q.t`, `q.a`). **`hoja=`** hace que muchas partes compartan un dibujo: las plumas, los mechones, las telas del ala.
- **Material:** `dios.gdshaderinc`; con recorte, `sombreador="dios_pluma"`. En el mapa `_propio`: rojo, lo que brilla solo; verde, la luz que lo atraviesa; azul, el recorte. Se deshacen solos al morir.
- **El dragón** (`dragon.py`) lleva mapas de 2048 (`C.LADO`) y sombreador propio. Tiene lo que otro puede copiar: **`Escamas`**, que reparte una por una con el tamaño que pide cada zona y las encima; **`Monton`**, que junta cien cuernos o dientes en una sola parte (de a uno, a 2048, el horneado tardaba el triple); **`venas`**, el dibujo de una membrana; y **`a_fuego`**, un hueso que no mueve nada y le dice al sombreador cuánto fuego hay en la garganta. Entre cinco y ocho minutos en esta PC.
- **Su fuego** es simulado: `dragon_fuego.sh` (unos quince minutos) corre un simulador de gas propio y deja láminas de cuadros. Lo pone en la partida `dragon_fuego3d.gd`; `dragon_llama` es la llama de todo casillero que arde.
- **El Fénix** tiene lo suyo aparte: `fenix.gdshaderinc`, `fenix_brotes.py` (la hoja de sus partículas) y `frente3d/guiones/fenix3d.gd`. Sus plumas no se achican de un nivel a otro: `desde` y `hasta` dicen cuáles van en cada uno.
- **Thor sale de una persona de MakeHuman:** necesita la base humana (`arte/personas/LEEME.md`), y las poses son las de `arte/personas/pose.py`. El pelo, la barba y la piel de oso se dibujan hebra por hebra (`thor_taller.py`), y su mapa propio lleva una capa más, la clase de cada cosa: ver `thor.gdshaderinc`. La nube del modelo es sólo para la sombra: la que se ve es de `thor3d.gd`. Si se cambia el ruido de la nube: `construir.sh thor_ruido`.
- **Los poderes** están en `frente3d/guiones/dioses_cielo3d.gd`, y los de Thor en `thor3d.gd`. Los rayos caen donde pegaron: la foto no trae el casillero, y se lo saca de lo que se prendió y de lo que perdió vida en ese paso. Uno que no tocó nada corre entre las nubes.
- **Para verlos:** `pruebas/unidades/dioses_cielo.sh` arma seis partidas (volando, fuego, tormenta, tornado, muchos rayos y yéndose) y dice con qué cámara.

## Jing Nung
`jing_nung.py`, con `taller_sabios.py`, y `jing_nung_efectos.py`, que simula sus nubes y su estallido (4 minutos). Mapas de 2048; 40.000, 10.000 y 2.500 triángulos.
- **El mapa** no se despliega con el de Blender: las llamas de la cara se estiraban y le comían el lugar a todo. `_abrir` lo reemplaza sólo ahí por planchas casi chatas, todas a la misma escala.
- **La melena, la barba y los bigotes** tienen huesos propios que van a donde la cabeza estaba hace un ratito (`vivo`).
- **Lo que lo acompaña** está en `frente3d/guiones/jing_nung3d.gd`; por dónde le pasa el lomo lo dice `metadata/lomo`, en su `.tres`, que escribe el guion.

## Los dioses sabios
`jing_nung.py`, `gran_sanador.py` y `dominamentes.py`, con `taller_sabios.py`: esculpidos, con un mapa propio (color, relieve y oclusión con rugosidad y metal) y tres niveles.
- **El Gran Sanador, aparte (G-98):** con mapa de 2048 y 39.000 triángulos. La musculatura es de `gran_sanador_cuerpo.py`: cada músculo es una curva apoyada en la piel, y la fibra que deja sirve para pintar. Material (`gran_sanador.gdshaderinc`), nube, luz y cura (`gran_sanador3d.gd`) son suyos. `construir.sh gran_sanador_efectos` rehace sus dos texturas de partículas. **La plata, sin metal:** en la partida el metal devuelve el cielo y la piel se veía celeste; lo mismo la sombra de las plumas, que por eso van tibias (`tibio`).
- **`S.Parte`** es lo que se esculpe con arcilla (un volumen en numpy) o viene como malla: se achica, se le abre el mapa y se hornea solo. `mitad=True` esculpe la mitad de algo parejo y la espeja: el doble de detalle en el mismo lugar. **`S.Lamina`** es lo que se hace por fórmula: escamas, plumas, crin y seda.
- **Los que tienen cuerpo de hombre** salen de `cuerpo_sabio.py`, que toma a una persona de `arte/personas` (hace falta la base humana) y la agranda. `construir.sh` se da cuenta solo.
- **Los movimientos** devuelven matrices, no grados: `S.Arbol` arma las de un cuerpo con brazos, y `jing_nung.py` las de una espina que sigue una curva. El hueso `aaa_luz` no mueve nada: dice cuánto se enciende el poder y cuánto se deshizo el dios.
- **Dónde tiene las manos** el Sanador lo dice su guion al armarlo; si cambia una pose, hay que copiarlo en `gran_sanador3d.gd`.
- **El Dominamentes tiene lo suyo aparte:** mapa de 2048 y 40.000, 10.000 y 2.500 triángulos; su sombreador (`dominamentes.gdshaderinc`), y su nube, su poder y su despedida en `frente3d/guiones/dominamentes3d.gd`, que lee del modelo dónde tiene las manos y los pies (`metadata/lugares`): no hay nada que copiar a mano. Lo que lleva encima sale de `Campo`, la distancia a la piel; las telas se simulan al armarlo (`Cadena`) y quedan en los huesos. `BORRADOR=1` tarda un minuto; entero, cuatro.
- **Para verlos:** `pruebas/unidades/sabios.sh` arma tres partidas: quietos y volando, usando su poder, y yéndose. En la revisión, `--alto=2.3`.

## Kukulcán e Isis: con textura propia
`kukulcan.py` e `isis.py`; lo común está en `dios_piezas.py`, que explica en la cabeza cómo se usa. No llevan el atlas de los edificios: cada uno trae sus texturas de 2048 (`_color`, `_normal`, `_propio`) y su material, que sale de `dios_sol.gdshaderinc`.
- **Tres mallas** (`cerca`, `juego`, `lejos`), de hasta 40.000, 10.000 y 2.500 triángulos: `armar(o)` se llama tres veces y mira `o.nivel`. `Tropa` usa la del medio si está.
- **El relieve sale de la misma cuenta que el color** (`carta(..., pinta)`), así que no hay nada que hornear y las tres mallas usan los mismos dibujos.
- **El hueso `aaa_luz` no mueve nada:** su lugar dice cuánto se enciende el dios (x) y cuánto se deshizo en motas (z). Así, el gesto y la muerte traen su luz.
- **Isis ya no usa `dios_piezas.py`** (G-99): va con el taller de Thor (`cielo.py` y `thor_taller.py`), 40.000, 3.500 y 1.200 triángulos, cuatro mapas (`_color` de 4096; `_normal`, `_orm` y `_propio` de 2048) y su material, `isis.gdshaderinc`, que le da a cada clase de cosa (piel, tela, pelo, metal, ojo, pluma) su luz. Su poder y la luz de su corona están en `frente3d/guiones/poder_isis.gd`, con los dibujos de `isis_luz.py`; toma el disco y las manos de los huesos. Dónde está el disco lo dicen `SOL` (`isis.py`, que al armar lo imprime), `DISCO` (`poder_isis.gd`) y `DISCO` (`isis.gdshaderinc`): si cambia uno, los tres. `aaa_luz` tiene que ser el primero de `HUESOS`: el material lo lee en la columna 0, y cuánto se deshizo va en z.
- **Isis sale de la base humana:** `isis_base.py` saca el cuerpo (con tres huesos por dedo) y la cara, una vez, a `.sk/unidades/isis_base.npz` (necesita `~/.local/share/7k-moderno/base-humana`); `isis_cara.py` le cierra la boca, le talla los párpados y mide la cara (labios contra la recta de la nariz al mentón, ancho de boca, ojos) en cada armado; `isis_cuerpo.py` la estiliza, la posa y le hace la falda, que envuelve las dos piernas a cada altura; `isis_alas.py`, las alas pluma por pluma; `isis_pinta.py`, las pinturas; e `isis.py` la arma y la mueve. `construir.sh isis` corre todo. `CUENTA=1` sólo dice los triángulos; todo armado cuenta en cuántos cuadros un pie cruza la falda, y tiene que dar 0; y cuántos puntos del pelo asoman por afuera de la vincha, que también; y cuánto se despega la vincha del pelo, que hoy es 4,6 mm como mucho. Para probar rápido, `LADO=1024` (3 minutos; entera, unos 20).
- **Para verlos:** `pruebas/unidades/dioses_sol.sh` arma tres partidas (volando, usando su poder y yéndose) y dice con qué cámara. En la revisión, `--alto=1.5` los levanta del suelo.

### Kukulcán, segunda vuelta: lo que es sólo suyo
Usa `dios_piezas.py` sin tocarlo, con otra medida de textura (2048) y otro material (`kukulcan.gdshaderinc`), que pone `kukulcan.py` al empezar.
- **Las plumas siguen la tela:** `traza()` camina por la superficie del manto, y `vaina()` hace la pluma sobre ese camino. `fila()` pone una hilera entera; van de abajo hacia arriba, como tejas.
- **La segunda UV** dice cuánto mueve el aire a cada vértice y con qué demora. El manto, además, tiene seis huesos por lado en dos tramos.
- **Cada carta de pluma deja un margen** (`MARGEN`), y a la distancia de juego el sombreador no baja de un octavo de la textura: si no, a cada pluma se le pega el color de la de al lado y salen puntos claros.
- **Los ojos del manto** son pocos y grandes (`OCELOS`: dónde nace cada pluma); no van pintados abajo, porque no coincidían.
- **Su poder** está en `poder_kukulcan.gd`, con `kukulcan_poder.py` para las texturas. El borde es una elipse de 4,38 por 4,74 que separa justo los casilleros que alcanza `UnitGod::cast_power` de los que no: lo revisa al empezar.
- `BORRADOR=1` no abarata casi nada: tarda en las plumas y en las texturas. `SIN_PODER=1` saltea las dos del poder.

## Dioses de carne: el genio y uNkulunkulu
`genio.py` y `unkulunkulu.py`, sobre `encarnado.py`: el cuerpo de MakeHuman de una ficha (`persona_base.py`, una vez; queda en `.sk/unidades`), puesto en su postura, ensanchado y vuelto arcilla; encima se le esculpe lo que no es de hombre, y la ropa sale del mismo cuerpo, inflado y recortado. Se construyen con `construir.sh`, como los demás; hace falta la base humana (`arte/personas/LEEME.md`).
- **La postura es la de reposo:** las piernas no se mueven, y los brazos están a mitad de camino de todo lo que hacen. `Brazo.a(...)` da los giros para que la muñeca llegue a un lugar contado sobre el pecho.
- **Tres mallas y un mapa propio,** con su relieve: `carne.gdshaderinc` dice qué va en cada canal. El hueso `aaa_luz` no mueve nada: su lugar es cuánto brillan y cuánto se deshacen en luz.
- **Su poder y lo que llevan alrededor:** `poder_humo.gd` averigua a quién le toca; el resto es de `poder_genio.gd` y `poder_unkulunkulu.gd`.
- **El genio, además** (segunda vuelta): mapa de 2048 y material propio (`genio.gdshaderinc`), manos y brazaletes en arcilla aparte, orejas, dedos, aros, barba y cantos de la alfombra con hueso. `MIRAR=carpeta VISTAS=cara,todo,suelta arte/unidades/construir.sh genio` saca fotos de lo esculpido ya pintado y en su postura, en 3 minutos y sin exportar (`genio_mirar.py`). El humo y el grano fino salen de `genio_texturas.py`. La cara de humo es la cabeza de su propio modelo: si se le agrega un hueso a la cabeza, va también en `PoderGenio._cabeza`. Ojo: `encarnado.tubo` deja las caras mirando para adentro; `genio.py` usa el suyo, que lo da vuelta.
- **uNkulunkulu lleva taller propio encima,** `unkulunkulu_taller.py`: mapas de 2048, pelo (`Peluda`: la malla repetida en capas, con `unkulunkulu_pelo_color.webp`), mechones recortados (`Tiras`) y su sombreador, `unkulunkulu.gdshaderinc`, que también le pone la luz de arriba. Lo que lo rodea, su poder y cómo se va: `frente3d/guiones/poder_unkulunkulu.gd`, con las texturas de `unkulunkulu_luces.py`. `MOVER=1` adelante de `construir.sh` rehace mallas y movimientos sin volver a hornear los mapas.
- **Para verlos:** `pruebas/unidades/dioses_humo.sh` arma cuatro partidas (quietos y volando, usando su poder, sobre un fuerte, y yéndose) y dice con qué cámara. En la revisión, `--alto=1`.
- El definitivo tarda unos 6 minutos cada uno; con `BORRADOR=1`, uno.

## Doink, Droog, Ick y Karrotten: `brutos.py`
`doink.py`, `droog.py`, `ick.py` y `karrotten.py`; lo común está en `brutos.py`, que los explica arriba. No pasan por `taller_unidad.py`: el cuerpo sale de MakeHuman (`arte/personas/cuerpo.py`), con otros largos y gruesos de hueso y otra cara, y `construir.sh` los corre con `arte/personas/blender.sh`. Hace falta la base humana.
- **Todo va pintado en tres texturas propias:** `NOMBRE_propio` (color y metal) y `NOMBRE_normal`, de 1024, y `NOMBRE_orm`, que entra a la mitad: unos 3 MB cada uno. El material es `bruto.gdshaderinc`; sin atlas, y nada se tiñe.
- **Una pieza** es una malla fina, un rectángulo de la textura, una función que la pinta por puntos (color, relieve, aspereza, metal) y cuántos triángulos le tocan en cada nivel. Las tres mallas comparten la textura.
- **La ropa ceñida** la corta `b.cascara(campo, ...)` del cuerpo mismo, por donde `campo` vale cero; las correas siguen el cuerpo con `b.contorno`; lo que cuelga va a los huesos de la falda y la capa.
- **Los movimientos** se escriben como los de la gente (`arte/personas/pose.py`: dónde va la mano, el pie y la hoja), sobre el esqueleto ya cambiado. Un arma se modela en la mano de la pose de modelado, porque de ahí salen el aro y dónde lo toca el mouse.
- **El que no tiene brazos** (karrotten): una cadena de huesos que sigue una curva y se estira, `latigazo`.

## Guaridas y sedes
Son edificios: se hacen con el taller de `docs/propuestas/edificios/guia.md`, en `arte/edificios/guarida_NOMBRE.py`. Alcanza con dejar su escena en `frente3d/escenas/edificios/`. Las trece guaridas ya están; `arte/normandos/construir.sh` sin nombres también las rehace. Una sola se mira con `./sk godot revisar_edificio --nombre x -- --cual=res://escenas/edificios/edificio10_25.tscn --ancho=11`:
- **La guarida de cada monstruo, `edificio10_N.tscn`:** holgh 20, karrotten 21, haubudam 22, deezboanz 23, droog 24, wyrm 25, doink 26, broosken 27, pfith 28, rattus 29, ick 30, sauroid 31, rokken 32. Son de los monstruos: sin color de reino.
- **La sede de cada etnia, `edificio1_N.tscn`,** con su número: normanda 1, maya 2, griega 3, vikinga 4, persa 5, china 6, japonesa 7, egipcia 8, mogola 9, zulú 10. No `edificio1_etniaN`: ésa sigue al rey de turno, y una sede tomada cambiaría de etnia.

## Para que cuatro trabajen a la vez
- Cada uno toca sus guiones y sus archivos. Lo común (`taller_unidad.py`, `formas.py`, los atlas, `unidad.gdshaderinc`) no se cambia: lo que falte, copialo a tu guion y avisá.
- Un atlas de familia es de quien lo hace; los demás lo leen. Lo que ya está pintado no se muda.
- Los `.glb` y `.webp` se comitean una vez, al final, con su línea en `docs/LICENCIAS-ARTE.md`. Correrlo dos veces da los mismos archivos.
