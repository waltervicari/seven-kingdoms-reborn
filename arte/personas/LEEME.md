# Las personas, realistas

Reemplaza a `arte/gente` (figuras lisas). El cuerpo, la cara y la piel salen de MakeHuman; la ropa, las armas y lo demás se hace acá.

## La base humana no está en el repositorio
Son 400 MB, todos CC0 salvo el programa (GPL-3.0-or-later). Se bajan **una sola vez** a `~/.local/share/7k-moderno/base-humana/zips` (el sitio bloquea a los programas que bajan repetido):

| Archivo | De dónde | sha256 (primeros 16) |
|---|---|---|
| `mpfb-2.0.18.zip` | extensions.blender.org/add-ons/mpfb | c075b3e9b94b8e55 |
| `makehuman_system_assets_cc0.zip` | files.makehumancommunity.org/asset_packs | b542127a8e25547c |
| `skins02_cc0.zip` | ídem | 1613f1ef3afca530 |
| `eyebrows01_cc0.zip` | ídem | 5425891dce613bef |
| `bodyparts05_cc0.zip` (barbas) | ídem | 262bba42246f85b2 |
| `nose01_cc0.zip`, `cheek01_cc0.zip`, `ears01_cc0.zip` | ídem | 21ab5bbd05ec3f1c, ee96e19850878bba, d32691d10015c7cd |

Se abren en `paquetes/` y se copian a `blender-usuario/mpfb/data`; MPFB se instala ahí con `blender --command extension install-file`. `blender.sh` avisa si falta.
Al repositorio va sólo lo derivado (modelos y texturas del juego), nunca los paquetes.

## Cómo se arma una persona

```bash
arte/personas/construir.sh china                        # TODO lo de esa etnia: unos 5 minutos con soldado y aldeano. Con --revisar, además mide qué atraviesa a qué
arte/personas/construir.sh china soldado --rapido       # sólo ése, para probar formas. No comitear lo que sale así
arte/personas/construir.sh movimientos                  # sólo si cambió esqueleto.py, pose.py, movimientos.py o pelea.py: unos 4 minutos, y sirven para todos
PERSONAS_DE=/otra/copia/arte/personas arte/personas/construir.sh china      # con los rasgos, la cara o la ropa de otra copia, sin traerlos
./sk godot revision_gente --nombre x -- --etnias=normanda --aspectos=aldeano --comparar=1      # la vieja al lado de la nueva
./sk godot revision_gente --nombre x --tamano 1900x700 -- --mezcla=normanda:soldado,vieja:normanda:soldado,maya:aldeano --inclina=20      # una fila con cualquiera
```

### Vestir a la etnia que sigue, paso a paso
Los normandos (`ropa/normanda.py`) son el ejemplo terminado: el soldado, de chapa, y el aldeano, de tela. Después, los chinos (armadura, casco, asta y arco) y los mayas (torso y piernas descubiertos). **Manda la miniatura del original** (ícono, dibujo del mapa y lámina: `python3 arte/gente/originales.py china hoja.png`), más que la época.
1. **Escribir `ropa/ETNIA.py`**, copiando ése: `ropa/LEEME.md` dice qué prendas y telas hay. Las caras de las diez ya están en `rasgos/`. **Cada aspecto lo llevan las tres** (el joven, el adulto y el mayor), repartidas entre las unidades: en `ASPECTOS`, `persona=` dice sólo de quién es el cuerpo sobre el que se corta la ropa; el mejor es el adulto (`1`).
2. **Probar la forma en gris**, medio minuto: `arte/personas/blender.sh arte/personas/ropa/mirar.py china soldado /ruta/x.png`.
3. **Construir y medir**: `arte/personas/construir.sh china --revisar`. En el normando quedan pocos cruces, el peor de unos 70 cm², y mirados no se notan. Mirar siempre los tres primeros de la lista desde el lado que dicen las coordenadas (x positivo es su izquierda; y negativo, adelante): el número solo no alcanza.
4. **Mirar en el juego**, primero en la revisión, que tiene la misma luz que la partida, y después en la partida:
```bash
./sk godot revision_gente --nombre x --tamano 1800x700 -- --etnias=china --aspectos=soldado --nivel=cerca --inclina=38 --ancho=4.3 --separa=.8 --giro=-30 --clips=guardia,atacar_1,cubrirse,caminar,quieto_3 --t=0.25
./sk godot revision_gente ... --clip=morir --tiempos=0.13,0.27,0.4,0.53,0.67,1.0      # y de espaldas: --giro=190
./sk godot revision_gente ... --aspectos=aldeano --tonos=6                              # seis distintos: que no sean la misma figura seis veces
./sk godot partida3d --nombre x -- '--sim={"partida":"/ruta/X.SAV"}' --velocidad=0 --camara=gente:china:soldado,10      # y con 24, la distancia de juego
```
5. **El color del reino** (`ropa/medir_reino.py`) y `./sk probar gente`. Comitear los binarios una vez, al final.

`armar.py` lee dos archivos por etnia y escribe todo lo demás. **Quien hace caras toca uno y quien hace ropa el otro:**

| Archivo | Quién | Qué tiene |
|---|---|---|
| `rasgos/ETNIA.py` | caras | `PERSONAS`: la lista de fichas |
| `ropa/ETNIA.py` | ropa | `ASPECTOS`: qué lleva puesto cada oficio y qué persona es |

### Tres caras en cada malla
Para que un grupo no sea la misma persona repetida, sin una orden de dibujo más:
- El cuerpo y la ropa son uno solo; **la cabeza cambia de forma**. Los cuerpos de MakeHuman tienen todos los mismos puntos, así que cada punto de la malla guarda además dónde está en las otras dos caras, su normal y su oclusión (`armar.con_otras`, `glb.py`: van en las UV 3 a 6, y `hornear_tropa.gd` las pasa a `CUSTOM2` y `CUSTOM3`). Del cuello para abajo no cambia nada. El gorro, el yelmo o la capucha siguen a la cabeza que toca, suavizado.
- La piel de las tres va en **una textura de 1024 x 3072**, una debajo de la otra, y las hebras en una de 512 x 1536.
- **Un aspecto puede tener caras que no lleva nadie más**: `rostros="REYES"` en `ASPECTOS` y, en `rasgos/ETNIA.py`, esa lista de tres fichas enteras (el rey egipcio). Van tres porque la malla lleva tres: que sean parientes, y todas de la edad que pide el cargo. Su piel sale aparte, en `ETNIA_piel11_*`, `_piel21_*`… (8 MB más en máxima, 2 en media, por cada aspecto así), y el juego la encuentra solo por el nombre de la superficie. Las hebras son las de siempre: el mismo `tipo` que la cara de ese lugar, o la de otra con `hebras_de=1` (para que al de 50 no le vayan las canas del mayor).
- El pelo, la barba y los adornos de cada una son geometría propia: clase 9, 10 y 11 (`DE_OTRO`), y el sombreador esconde las que no tocan. Por eso `armar.py` dice dos cuentas: los triángulos que se ven de cada uno, que son los del límite, y los que hay en la malla. Si con el pelo del que más tiene se pasa, achica la ropa y lo avisa («la ropa pide»).
- **Quién es cada unidad** sale de su número, siempre igual: `cara_de` en `personas.gdshaderinc` y la misma cuenta en `tropa.gd`. El joven y el adulto, el 38 % cada uno; el mayor, el 24. Dos que nacen seguidos no se repiten.
- Además, por individuo: la altura (de 0,96 a 1,04, por la `talla` de esa persona), la tez, cuatro colores de pelo, la tela del reino más clara o más oscura, y toda la ropa más nueva o más curtida (`usada`, en `persona_ropa.gdshaderinc`; no hay que pedirlo en la ropa).
- **La sangre del herido** (`sangre.gdshaderinc`) no pide nada al que hace una etnia: son diez lugares del cuerpo de todos, en la pose de modelado. Lo que se lleva en la mano se modela a más de medio casillero del eje, y por eso no se mancha. Para verla: `./sk godot revision_gente --nombre x -- --etnias=maya --aspectos=soldado --heridas=0,0.3,0.6,1`.
- Un `ETNIA.json` sin `caras`, de los que se armaron antes, sigue andando con una sola.

Lo que puede pedir un aspecto en `ASPECTOS`: `piel="descubierta"`, si muestra el torso y las piernas (más triángulos para el cuerpo, y la piel del torso y el muslo no se borra aunque quieto la tape la ropa); `muestra=(...)`, sólo lo segundo; `pelo_hasta=(z, pendiente)`, que saca el pelo que queda adentro de un gorro (o `pelo_hasta="cofia"`, el nombre de la prenda: lo corta por su boca y mete los mechones por debajo; con cofia, capucha o caperuza, siempre así: con el corte plano quedaba el cuero cabelludo a la vista o asomaba pelo por la tela); `piel_hasta=(z, pendiente)`, lo mismo con la piel de la cabeza, para un casco cerrado que deja ver la cara; `pelo=False`, si la cabeza va toda tapada; `cabellera={cara: {...}}`, otro peinado y otra barba para ese aspecto (el rey): `ropa/LEEME.md`, «Los que mandan».

### La cabeza
Una ficha con `tez` la hace `cara.py`: `armar.py` toma de `cara.Cabeza(ficha)` la forma (`.p`), la piel y su relieve (`.piel()`, 2048 con las UV de MakeHuman), los ojos (`.ojos()`) y el pelo, la barba y los adornos (`.pelo()`, objetos con UV y su dibujo de hebras). Si no tiene `tez`, usa la piel, las cejas, el `pelo` y la `barba` de los paquetes que diga. Lo demás que lee de la ficha:
- `tono=((r, g, b), (r, g, b))`: por cuánto se multiplica la piel del más claro y del más oscuro (cada individuo cae en el medio). Con `tez` no hace falta: cambia un 7 % para cada lado.
- El brillo de la piel (`.rugosidad()`) y el peinado liviano para la cámara de juego (`.pelo("juego")`) también son de ella.
- `cuerpo_de="young_african_male"`: otra foto para el cuerpo, llevada al color de la suya. `mindfront_skin_male_african_middleage` tiene un calzón negro pintado que se ve por debajo de un faldellín.
- `pelos=[(r, g, b), ...]`: hasta cuatro colores de pelo, en sRGB. `talla`: 1,04 es un 4 % más alto que los demás.

### La ropa
**Para vestir a alguien, [`ropa/LEEME.md`](ropa/LEEME.md):** el molde, las prendas ya hechas y las telas. Lo que sigue es lo que recibe `armar.py`.
```python
def aldeano(c):                      # c: el cuerpo ya en el esqueleto común (cuerpo.py). La persona mide 1, mira a -Y, los brazos a 45 grados
    t = R.tunica(c, ruedo=.315)      # una malla con UV
    return [Prenda("tunica", t, lambda L: R.pano(L, (.8, .8, .8), reino=True), tris=(3600, 1000, 280)), ...]      # de adentro para afuera

ASPECTOS = {"aldeano": dict(persona=0, maneras=("libre", "suelto", "ballesta"), prendas=aldeano)}
```
En `ASPECTOS` van además `pelo=False` (la cabeza tapada), `adornos=False` (tampoco la cinta del rodete) y `piel="descubierta"` (muestra el torso y las piernas: más triángulos de piel y menos de ropa).
- **Una `Prenda` es una malla fina con UV y cómo se pinta** (`prendas.py` lo explica). La malla: un objeto de Blender, o `dict(V=(n, 3), T=(m, 3), UV=(m, 3, 2))` de numpy. Lo hecho en metros sobre la persona de MPFB, con su postura, va con `metros=True` y se acomoda solo.
- **La pintura**: una función que recibe un `Lienzo` (posición, normal, oclusión, lomos y valles) y llena color, relieve, rugosidad, metal y color del reino; o un dict de imágenes en las UV de la prenda (`color`, `normal`, `rug`, `metal`, `reino`).
- **Los pesos** los copia del cuerpo; `pesos="cabeza"` (o `"espada"`, `"escudo"`...) la deja rígida. Debajo de la cintura, `R.pesos_de_falda(V, W)`.
- `borra=("pie",)`: regiones de piel que esa prenda no deja nunca, aunque se escape algún rayo.
- Los tres niveles, el lugar en la textura, el relieve, la oclusión y **borrar la piel y las prendas de abajo que no se ven** los hace `armar.py`. El corte de la cadera nunca queda, aunque no lleve nada encima.
- **Que no se atraviesen al moverse** lo resuelven dos pasos, y no hay que agrandar la ropa. `prendas.acompasar`: donde una prenda toca a la de abajo, se mueve igual que ella; lo chico y duro (`entera=True`: hebilla, bolsa, cuchillo) va de una pieza. `revisar.a_la_vista`: lleva la ropa a los movimientos de ese aspecto y borra lo que nunca se ve, o sólo se vería atravesando a la de encima. Por eso importa que `maneras` sean las que usa.
- **La falda y el muslo que sube** (`ceder.py`, lo llama `armar.py` solo): lo que cuelga de los huesos `falda_*` se prueba contra las piernas y lo de abajo en los golpes, las caídas y el andar de ese aspecto, y se cambia cuánto sigue a cada pierna. Ni huesos, ni movimientos, ni tamaño de la ropa. El registro dice `cede: puntos atravesados A -> B`; ningún número llega a cero: mirarlo. Las capas no ceden. A una capa que se da vuelta junto al codo se le pone `q.junta = (desde, hasta, radio, veces)`, como en `egipcia.py`. Si cambian los golpes, conviene rehacer la etnia.
- **Lo que llevan sólo algunos** (`clase=1`, `2` o `3`: el 45, el 30 y el 25 % de la gente) hace que un grupo no sea la misma figura repetida: un sombrero, un remiendo (`G.parche`). No tapa ni oscurece a los demás.
- **Armas y escudos** se modelan lejos del cuerpo, en `esqueleto.ORIGEN`: el puño en ese punto y la hoja o el asta hacia +Z; el escudo mira a -Y con el centro ahí y la mano 5 cm atrás. La vaina, en `VAINA`, hacia `VAINA_DIR`.

### El esqueleto
`esqueleto.py`: 40 huesos, los nombres del soldado viejo y además `dedos`, `yemas` y `pulgar` (la mano se cierra sola cuando empuña), `capa` y `capa_baja` (siguen el giro del pecho y se abren al andar) y `pelo` (trenzas y melenas, que se quedan atrás). Es uno para todos: `cuerpo.py` lleva a cada persona a esas articulaciones, y lo que más se corre una es 2,4 centésimas de su altura (un chino o un maya bajos). La altura de verdad se da con `talla`.

**Los brazos saben que hay un tronco** (`pose.py`, `_TRONCO`: el ancho y el fondo de la túnica ceñida). Se pide a dónde va la mano y para dónde apunta el codo, y si así el brazo pasaría por adentro del cuerpo elige el codo más parecido que no lo atraviesa. La falda sigue a los muslos, y la vaina se abre lo que la empuja la falda. Si a una ropa mucho más gruesa se le meten los brazos, el número es ése.

### Cómo se mueven
`movimientos.py` hace las poses; `frente3d/guiones/gestos.gd` las junta, uno por persona, y explica cómo sumar otras. Para mirar y medir, siempre en movimiento:
```bash
PY=.../blender-4.2.3-linux-x64/4.2/python/bin/python3.11                                     # trae numpy
$PY arte/personas/borrador_mov.py /ruta/x                                                    # un minuto, sin Blender. Lo que se comitea es construir.sh movimientos
./sk godot paseo_gente --nombre x --fijo 30 --cuadros 900 -- --seres=china:soldado --sigue=0 --ancho=2 --secuencia=/ruta/c/,1 --huesos=/ruta/x      # los cuadros, para la tira o el video
Godot --path frente3d --headless --fixed-fps 60 res://escenas/paseo_gente.tscn -- --seres=china:soldado,maya:aldeano --volcar=/ruta/v --cuadros=2400 && $PY arte/personas/medir_andar.py /ruta/v --peores=10
Godot --path frente3d --headless res://escenas/paseo_gente.tscn -- --seres=china:soldado --costo=400      # el procesador, por persona y cuadro
```
- **Tres edades al caminar**, según la cara: el joven da el paso de 0,80 casilleros, el adulto de 0,75 y el mayor de 0,67 (`JOVEN`, `MAYOR`, y `Tropa.DE_EDAD`).
- **Faldas, capas y pelo** llegan tarde y se asientan: `arrastre()`, en todos los movimientos. En los cambios, `resto_de` de `huesos.gdshaderinc`.
- **`reposo` no es una pose**: dice de cada hueso dónde está su articulación y qué clase es. Sin él no andan ni el giro de los hombros ni las armas en los cambios.
- **Entre todos los movimientos, hasta 16.383 cuadros** (`Tropa.VUELTA`): hay unos 9.700. El que agrega uno de cuatro segundos suma 122.
- Si lo que lleva apunta casi para donde apunta el antebrazo, la mano pega media vuelta: `brazo(nudillos=...)`. `medir_andar.py --peores` lo encuentra.

### La pelea
`pelea.py` escribe cada golpe por posturas (la guardia `G`; la carga `W`, a mitad de camino `S`, el impacto `H` y hasta dónde sigue `F`) y las vuelve movimiento: la cadera sale antes que los hombros y éstos antes que la mano, la mano va por arcos, los pies están clavados o dando un paso, y todo va suavizado. Para cambiar un golpe se tocan sus posturas y se corre `medir_pelea.py atacar sigue`, con el python de Blender: ningún hueso tiene que girar más de unos 80 grados de un cuadro al otro, y la costura entre golpes, menos de 15 milésimas (en el impacto la mano hace 80 por cuadro).

| Movimiento | Qué es |
|---|---|
| `atacar_1` a `_3` | de la guardia al impacto, a los 0,355 s, y vuelta |
| `sigue_12`, `_13`, `_21`... | del impacto de uno al del otro, en 0,6 s. Se encadenan sin mezclar |
| los mismos con `_l` | el rival está en diagonal, a 1,41 casilleros: entra más. El paso va adentro del movimiento: el juego no corre a nadie |
| `guardia`, `guardia_2` | acecho: cambia el peso, da dos pasitos y amaga |
| `cubrirse` | recibe a los 0,13 s, cede y contesta con un envión |
| `golpeado`, `golpeado_2` | se tuerce en el lugar; o retrocede dos pasos |
| `morir`, `_2`, `_3`, `_4` | de espaldas, de boca, sobre su derecha y sobre su izquierda. El pecho toca el suelo a los 0,86 s y el arma cae sola |
| `ballesta`, `_2`, `_3` | el mismo tiro, plantado de tres maneras; con `__jabalina_oficio`, la jabalina de los zulúes que no son soldados: va en el hueso `ballesta` y la herramienta se esconde |

Cuál va en cada momento lo decide `frente3d/guiones/pelea3d.gd`, con la foto de la simulación. Partidas para mirarlo: `pruebas/unidades/pelea.sh 1-10 7-5`; y para comprobarlo, sobre una de ésas, `--prueba=pelea`. Con `--volcar=RUTA`, `medir_andar.py RUTA` dice cuánto patinan y se sacuden peleando.
**Si cambian las caídas o los golpes, mirar si no quedó un agujero:** `armar.py` borra la piel y la ropa que en ningún movimiento se llega a ver, y uno nuevo puede mostrarla. Se arregla rehaciendo esa persona. Las diez etnias se rehicieron el 27-12-2026 con las caídas y los golpes de hoy. **Mirar también las capas de atrás en los golpes** (`--clip=atacar_1 --t=0.53 --giro=165`): ahí se vieron la espalda y el cinto saliendo por el manto de cuatro que mandan.

## Lo que llega al juego
En `frente3d/arte/personas/`: `ETNIA.glb` (mallas `ASPECTO_cerca`, `_juego` y `_lejos`, cada una con sus superficies `pielN`, `ASPECTO` y `pelo`), `ETNIA_piel_*`, `ETNIA_ASPECTO_*` y `ETNIA_pelo_*.webp`, `ETNIA.json` (cuántas caras, de quién es el cuerpo y qué maneras tiene cada aspecto, tez y pelo) y un `movimientos.glb` para todos. **Si el `.json` nombra un aspecto, el juego usa el nuevo; si no, el viejo de `arte/gente`**: así se hacen de a uno.

| | Cerca | A la cámara de juego | Lejos y sombra |
|---|---|---|---|
| Triángulos, tope | 12.000 | 3.200 | 900 |
| de ésos, la piel | 4.300 (la cabeza, 2.400) | 1.040 | 260 |
| y el pelo | 1.500 (el normando, 1.060) | 420 | 100 |
| la piel del que anda descubierto (el maya) | 5.700 | 1.360 | 365 |
| Desde cuántos píxeles por casillero: baja | nunca | 115 | |
| media | 115 (y hasta 90 personas) | 50 | |
| alta | 58 (hasta 400) | 26 | |
| máxima | 30 | 14 | |

Las mallas livianas salen de la grande sin mover las UV ni inventar normales (`malla.reducir`), así que las tres usan la misma textura. No se usan las de los paquetes (`male1591`, `proxy741`). Sirven: medido con cuatro rasgos exagerados, los toman (la cara se corre hasta 14 mm y sigue a la misma distancia de la piel de esa persona que sin ellos) y traen las UV en el mismo lugar que el cuerpo grande. Pero a la cabeza le dan 852 y 476 triángulos y a cada mano 534 y 88, al revés de lo que hace falta.

**Texturas.** Con la cámara más cerca y a 1080p una persona mide 240 píxeles y la ropa tiene unos 840 texeles por persona: sobra más del triple. Por eso en media alcanza la mitad.

| Con las diez etnias, tres personas y ocho aspectos cada una, y el rey egipcio con las suyas | Piel | Ropa | Pelo | Total |
|---|---|---|---|---|
| Máxima: todo entero | 88 MB | 267 | 20 | 375 |
| Alta: sólo el color entero | 39 | 107 | 12 | 158 |
| Media: todo a la mitad | 22 | 67 | 5 | 94 |

Con las diez etnias completas suman 94 MB en media y 158 en alta; el juego entero lo cuenta `python3 arte/normandos/memoria.py`, con tope de 1.024. Las achica `Texturas3D` al cargar, según `personas_a_la_mitad` de `Nivel3D`: todas en baja y media, las que menos se ven en alta, ninguna en máxima.

**Cuál de los tres niveles se dibuja** lo dice `Tropa.repartir()`, con los números de `Nivel3D.VALORES` (`tropa_cerca`, `tropa_juego`, `tropa_triangulos`); qué texturas van a la mitad en cada calidad, `Texturas3D`.

## La piel y el pelo
- **Piel** (`persona_piel.gdshaderinc`): la foto de MakeHuman, el relieve del cuerpo de 26.000 triángulos, y poros y arrugas sacados del claroscuro de esa foto (MakeHuman no los tiene en la malla: son pintados). La luz se mete un poco del lado de la sombra, más el rojo que el azul, y pasa por orejas, nariz y dedos. Es una cuenta por luz, sin pasada aparte.
- **Pelo** (`persona_pelo.gdshaderinc`): láminas con recorte y *alpha to coverage*. Se comparó con pelo macizo a 9 y a 24 casilleros, sin MSAA, con 2x y con 4x: de cerca el macizo es un casco; de lejos se ven igual, también sin MSAA. Se dibuja con lo opaco y hace sombra.
- **De lejos no hay globo del ojo**: en ocho triángulos asomaba y manchaba la cara. El hueco se cierra con la piel, que en la foto trae el ojo dibujado.
- **La oclusión de la ropa sobre la piel** (el cuello, debajo del casco) va por vértice, distinta en cada aspecto, porque la textura de la piel es la misma para todos.

## Trampas
- Las UV de MakeHuman no son rectángulos separados: el brazo izquierdo se mete en el de la cabeza. `cuerpo.isla_de` mira también la altura.
- En `movimientos.py`, `quieto_2` descansa las dos manos en el borde de un escudo que llega a 0,236 por encima de su centro (el normando). Con otro escudo, la manera `escudo_arma`.
- **El asta a dos manos** (manera `dos`): si una mano pasa a menos de un palmo del hombro, el brazo no sabe para dónde doblar y pega media vuelta entre dos cuadros. En la pelea lo cuida `Clip` solo (`_despegar`, `_codos`, `_munecas`); en `avanzar`, `_por_afuera` corre las manos lo justo para que el palo pase por delante de la coraza.
- Una prenda metálica entera (`L.metal` cerca de 1) devuelve el cielo y se ve azul. Chapa lisa, sí; malla o escamas, a medias (`L.metal` .39 da la mitad).
- En las fotos de los adultos y los mayores el cuerpo es hasta un 40 % más azul que la cara: `piel.py` le pone el tinte de la `tez`. Se notó recién con el torso al aire.
- La mejilla que no mira al sol se ve morena aunque la tez sea clara: antes de tocar `tez`, girar la figura.
- `--como=griega` escribe con otro nombre para mirar dos versiones juntas; `--ropa=ensayo` trae espada, lanza y capa para ver los golpes. Después, borrar lo que dejaron.
- Si cambia `hornear_tropa.gd`, hay que borrar `frente3d/.godot/imported/*.glb-*` de estas carpetas: Godot no se entera.

| Archivo | Qué hace |
|---|---|
| `base.py`, `cuerpo.py` | la persona de MPFB, y la misma en el esqueleto común |
| `esqueleto.py`, `pose.py`, `movimientos.py` | huesos, cinemática inversa y los movimientos de todos los días: `python3 movimientos.py` mide si patinan |
| `borrador_mov.py`, `medir_andar.py` | los movimientos sin Blender, para probar; y cuánto patinan y se sacuden en la partida |
| `pelea.py`, `medir_pelea.py` | guardias, golpes, defensas y caídas; y cuánto patinan y qué tirones pegan |
| `rasgos/`, `cara.py`, `peinados.py`, `pelo.py` | las caras de las diez etnias: `rasgos/LEEME.md` |
| `ropa/` | la ropa y las armas: `ropa/LEEME.md` |
| `revisar.py` | qué atraviesa a qué, cuadro por cuadro, y qué no se ve nunca |
| `ceder.py` | que la falda siga al muslo que sube |
| `piel.py` | la textura de cabeza, manos y lo que la ropa deje ver |
| `prendas.py` | formas de ropa, telas que caen y pintura |
| `pelo_juego.py` | el pelo, del taller a la partida |
| `malla.py`, `glb.py` | achicar mallas sin mover las UV, hornear, escribir el `.glb` |
| `armar.py`, `a_webp.py`, `construir.sh` | todo junto |

**Nunca se guarda ni se muestra una imagen de un cuerpo sin ropa:** caras y manos solas, o vestido. La textura de piel sólo tiene lo que alguna ropa deja a la vista; lo demás queda del color liso de la piel.
