# 03 - Mundo y entidades: contrato de datos para el renderizador 3D

Qué leer de la simulación para dibujarla en 3D en cada cuadro, y cuánto arte hay que producir. Rutas relativas a `juego/`. Líneas tomadas del commit `03433b1` (2.15.7 + `AutoTest`); si no coinciden, buscar por nombre de función.

Nivel de certeza de cada dato: **[E]** medido con el juego corriendo · **[D]** medido en las tablas de `data/RESOURCE` · **[C]** leído en el código, no ejecutado · **[I]** inferido o propuesta · **[R]** medido después por el revisor. Los porcentajes de movimiento (2.1) y de vértices (3) se midieron dos veces, con semillas distintas.
Lo que no lleva marca es **[C]**, salvo la sección 5, que es **[D]**.

**Este contrato ya está hecho código (G-04):** `frente3d/puente/sim/sim.h` tiene los registros, campo por campo, y `foto.cpp` los llena respetando el ocultamiento. Desde Godot no hace falta leer nada más; este documento explica qué significa cada cosa y sirve para agregar lo que falte.
**Y ya se dibuja con él una partida entera (G-05):** `frente3d/escenas/partida3d.tscn`. El suelo lo arma `Relieve` (`frente3d/puente/src/relieve.h`) y las cosas, `guiones/entidades3d.gd`.

## 1. Reglas del contrato

1. **El 3D sólo lee.** La simulación vive en arreglos globales; el renderizador no escribe en ellos ni llama a los `draw()` viejos, que mutan estado: `UnitMarine::draw` avanza `splash` (`src/OU_MARIF.cpp:812`), `Projectile::draw` cambia `final_dir/cur_dir` y los restaura al final (`src/OBULLDRW.cpp:59`), `Sprite::abs_x1..y2` son estáticos compartidos (`include/OSPRITE.h:109`). `splash`, `act_bullet` y `bullet_shadow` quedan fuera del CRC de red (`src/OMP_CRC.cpp:463,1342`).
2. **La simulación corre a ~12 cuadros por segundo**, no a 60. `config.frame_speed` = 12 en partida nueva y 9 en escenarios, tutoriales y al cargar desde el menú principal (dentro de una partida vuelve la velocidad guardada); los dos valores se cambian en `config.txt` con `game_new_default_frame_speed` y `game_load_default_frame_speed` (`src/ConfigAdv.cpp:279`) **[E]**. El jugador lo cambia con las teclas: 1-8 = 3 a 24, 9 = 99 (sin límite), 0 o espacio = pausa (`src/OSYS.cpp:2465`). El paso es de `1000/frame_speed` ms (`Sys::should_next_frame`, `src/OSYS.cpp:1346`). Hay que interpolar leyendo siempre el valor vigente.
3. **Un día son 10 cuadros** **[E]**: `++day_frame_count >= FRAMES_PER_DAY` (`src/SysGame.cpp:486`); la fecha cambió en los cuadros 11, 21, 31, 41, 51 y 61. A 12 cuadros por segundo dura 0,83 s.
4. **Cómo interpolar [I]:** al terminar `Sys::process` (`src/SysGame.cpp:410`) se copia una foto de lo visible; se dibuja entre la foto N-1 y la N con `alfa = tiempo_desde_N / (1000/frame_speed)`. Agrega un cuadro de retraso (~83 ms).
5. **Cuándo NO interpolar** (saltar directo a la posición nueva):
   - `cur_x` pasa de negativo a positivo o al revés: la unidad entró o salió de un edificio, pueblo o barco.
   - el recno es nuevo o cambió de identidad. Los recnos **se reciclan** a los 3 días de juego (`DynArrayB::linkin`, `src/ODYNARRB.cpp`; `include/ODYNARRB.h:33`). Clave sugerida: recno + `unit_id` + `name_id`, y descartar la foto si el recno faltó un cuadro.
   - El impacto de un proyectil (MOVE a DIE) sí se interpola: termina en la esquina de la celda del blanco, y el último tramo midió 10-27 px, del orden de un paso normal (20-27 en PE_ARROW) **[E]** (96 impactos).
6. **Orden de `Sys::process`:** unidades, edificios, pueblos, reinos, proyectiles, mundo, tornados, nieve, rocas, suelo decorativo, efectos, puntos de guerra, ruinas, cambio de día (`src/SysGame.cpp:421-533`). Los arreglos se recorren `1..size()` salteando `is_deleted(i)`; `terrain_id` también empieza en 1.

### Coordenadas

| Concepto | Valor |
|---|---|
| Mapa | 200 x 200 celdas (`src/OWORLD.cpp:52`) **[E]**. La rama de 120 x 120 de `load_map` (l.707) está después de un `return`: no se ejecuta |
| Celda | 32 x 32 px; `loc = px >> 5` (`include/OWORLDMT.h`) |
| Ejes | X crece al este, Y al sur. Grilla ortogonal, **no isométrica**. **No hay Z** (ver sección 3) |
| `cur_x, cur_y` | px, esquina superior izquierda de la celda; centro = +16 |
| Direcciones | 0=N, 1=NE, 2=E ... 7=NO, horario (`include/GAMEDEF.h:70`). Rumbo = `dir * 45°` |

Conversión sugerida **[I]**: 1 celda = 1 unidad 3D; `X3 = (cur_x+16)/32`, `Z3 = (cur_y+16)/32`, `Y3 = altura(X3, Z3)`.

## 2. Tabla principal: qué leer de cada clase por cuadro

### 2.1 Móviles

| Clase / arreglo | Posición | Orientación | Animación | Estado | Color |
|---|---|---|---|---|---|
| **Unit** `unit_array` (`include/OUNIT.h`, `include/OSPRITE.h`) | `cur_x, cur_y`; visible sólo si `cur_x >= 0` (-1 adentro; -2 caravana en mercado o barco en puerto, `src/OU_CARA.cpp:938`) | `cur_dir` + `turn_delay` (-60..60, giro parcial hacia la dirección vecina) | `cur_action`, `cur_frame` (desde 1), `cur_attack` (0-2), `guard_count` | `hit_points/max_hit_points`, `rank_id`, `skill`, `spy_recno`, `selected_flag`, `race_id` | `nation_recno` (0 = independiente) |
| **UnitMarine** (4 barcos, `src/OU_MARI.cpp`) | igual, más balanceo `wave_height` (l.285: 4,3,2,1,0,1,2,3 px cada 4 cuadros) | igual, 16 direcciones | igual; estela según MOVE o quieto | `unit_count`, `in_beach` | igual |
| **UnitExpCart** (Porcupine) | igual | igual | explota en el cuadro 3 de morir y prende fuego en el 7 (`src/OU_CART.cpp:46,81`) | `triggered` | igual |
| **UnitGod / UnitMonster** | igual; dioses `mobile_type=UNIT_AIR`, volar a altura fija **[I]** | igual | igual | `god_id` / `get_monster_id()` | igual |
| **Bullet** `bullet_array` (`include/OBULLET.h`) | `cur_x, cur_y`; recta de `origin` a `go` según `cur_step/total_step` | `cur_dir & 7`, o mejor el ángulo `go - origin` | `cur_action` MOVE/DIE, `cur_frame` | `sprite_id`, `target_mobile_type` | `nation_recno` |
| **Projectile** (subtipo P) | igual, más altura `z = (cur_step+1)*(total_step+1-cur_step)` px | cabeceo por la derivada `total_step - 2*cur_step` | igual | igual | igual |
| **BulletHoming** (H) | `cur_x, cur_y`; no usar `origin`, se recalcula | por diferencia de posición | igual | ningún ataque la usa **[D]** | igual |
| **BulletFlame** (F) | fija en el origen | `cur_dir` | IDLE durante 12 cuadros | daña en cada cuadro | - |
| **Effect** `effect_array` (`src/OEFFECT.cpp`) | `cur_x, cur_y`, fija | `cur_dir` | `cur_action`, `cur_frame`, `life` | `sprite_id`, `layer` (8 = aire) | - |
| **Tornado** `tornado_array` | `cur_x, cur_y` | ninguna | 8 cuadros en bucle | `life_time` (desvanecer al final) | - |

**Acciones** (`cur_action`): IDLE=1, READY_TO_MOVE=2, MOVE=3, WAIT=4, ATTACK=5, TURN=6, SHIP_EXTRA_MOVE=7, DIE=8. Qué secuencia toca: `Sprite::cur_sprite_frame` (`src/OSPRITE.cpp:106`).

**Ritmo de animación:**
- `cur_frame` avanza 1 por cuadro de simulación al mover, atacar y morir **[E]**. `Unit::process_die` (`src/OUNITM.cpp:1616`) reemplaza a `Sprite::process_die`, que avanza cada 3.
- Duración de un clip = cuadros / 12 s. Caminar (6 cuadros) = 0,5 s. En 3D, fase continua = `cur_frame + alfa` **[I]**.
- Parada, una unidad puede arrastrar el `cur_frame` de cuando marchaba (cuadro 3 de 1) **[E]**: el 2D muestra el primero, y la foto también.
- En ATTACK queda en el cuadro 1 mientras `remain_attack_delay > 0` (`src/OSPRITE2.cpp:416`): ahí va la pose de guardia.

**Movimiento [E]** (tres tramos de 2.500 cuadros, hasta 97 unidades):
- La diagonal avanza `speed` px en **ambos** ejes: es 1,41 veces más rápida que la recta. Sincronizar los pasos con la distancia real recorrida.
- Entre 21 y 28 % de los avances fueron más cortos que la velocidad máxima (3 px en vez de 4): es el freno por lluvia o nieve de `SpriteRes::update_speed` (`src/OSPRTRES.cpp:277`), que una vez por día recalcula `speed` para cada sprite. Comparado con la velocidad vigente en ese cuadro, coincide el 99 %; el resto es el remate al llegar a la celda. Nunca se vio más de 2 veces `speed`. **Usar las posiciones reales, no la velocidad.**
- Las unidades a pie giran de golpe (hasta 180° en un cuadro); armas y barcos giran de a poco (`need_turning`) **[C]**. Para los primeros, suavizar el giro en el render en ~100-150 ms **[I]**.

**Rey, general, soldado, espía, trabajador y civil comparten el mismo sprite** por raza; sólo cambia el ícono (`Unit::draw_skill_icon`, `src/OUNITDRW.cpp:287`). Un modelo distinto por rango sería una mejora nuestra, legible desde `rank_id` y `skill`.

**Ocultamiento:** respetar `Unit::is_shealth` (`src/OUNIT.cpp`) y `Sprite::is_shealth` (`src/OSPRITE.cpp:269`). Dibujar lo que ocultan da ventaja al jugador. Lo mismo con la selección: el recuadro sobre el blanco que ataca la unidad elegida se muestra sólo si la unidad es propia o si no hay jugador humano (`src/OUNITDRW.cpp:130`).

### 2.2 Fijos

| Clase / arreglo | Posición | Animación | Estado para el modelo | Color |
|---|---|---|---|---|
| **Firm** `firm_array` (`include/OFIRM.h:158-192`) | `loc_x1..loc_y2` | `cur_frame` si `is_operating()` (virtual); demora por cuadro en la tabla (`src/OFIRM.cpp:1348`) | `firm_build_id` = modelo (raza u orientación incluida); `hit_points`; `under_construction` | `nation_recno` |
| Etapa de obra | - | `construction_frame()` = `hit_points * etapas / max_hit_points` (`src/OFIRMDRW.cpp:584`) | 4 banderas de esquina durante la obra | igual |
| **FirmMine / FirmFactory / FirmMarket** | - | - | pilas: `stock_qty/max_stock_qty`, `raw_id` o `product_raw_id`, `market_goods_array` (3) (`draw` en `src/OF_MINEIF.cpp`, `OF_FACTIF.cpp`, `OF_MARKIF.cpp`) | - |
| **FirmDie** `firm_die_array` (ruina, `src/OFIRMDIE.cpp:330`) | `loc_x1..` | `frame` 1-6, después desaparece | `firm_id`, `firm_build_id` | `nation_recno` |
| **Town** `town_array` (`include/OTOWN.h:124-136`) | `loc_x1..loc_y2` (4x4) + `TownSlot.base_x/base_y` px | bandera: `(frame_count+town_recno)%8/2` | `layout_id` y `slot_object_id_array[25]` | `nation_recno`; sin bandera si es 0 |
| **Site** `site_array` (`src/OSITEDRW.cpp:120`) | `map_x_loc, map_y_loc` | - | `site_type` (mineral / pergamino / monedas), `object_id`, `has_mine` | - |
| **Rock** `rock_array` y `dirt_array` | `loc_x, loc_y` | `cur_frame` (14 modelos animados) | `rock_recno` | - |

- **Pueblo:** leer siempre `slot_object_id_array`, nunca recalcularlo: `auto_set_layout` (`src/OTOWN.cpp:3875`) usa `misc.random` y consumiría azar de la simulación. Según el tipo de casillero (`TownSlot`), el número es: casa = fila de TOWNBULD (`town_res.get_build`: raza + código 11-34), planta = bitmap de `plant_res`. El cultivo no usa el arreglo: es FARM-n con `townSlot->build_code`. La bandera sólo va si hay `nation_recno` (`src/OTOWNDRW.cpp:72-98`). `base_x, base_y` es el medio de la base del dibujo en casas, plantas y banderas, pero **la esquina de arriba a la izquierda en un cultivo** (`draw_farm`; FARM-2 mide 25 x 21). El código de una casa dice el tamaño (primer número, 1 a 3) y para dónde mira (segundo, 1 a 4: de frente, a 15°, a 60° y a 100° hacia el oeste), igual en las diez razas. Cambia con la población (1 casa cada 6 personas), así que las casas aparecen de golpe: animarlas al detectar el cambio.
- **Edificios:** el 2D no muestra daño; el 3D lo saca de `hit_points/max_hit_points`, en dos pasos (66 % y 33 %), y sólo terminados: en obra, esa vida es lo que va construido (`Firm::process_construction`). `FirmDie` se crea al borrar cualquier edificio que no esté en obra, también uno vendido, y dura unos 20 pasos. El puerto mira hacia el mar: `firm_build_id` 13 sur, 14 este, 15 oeste, 16 norte, y `can_build_firm` devuelve hacia dónde quedaría uno nuevo (1 norte, 2 sur, 4 oeste, 8 este). Los pueblos destruidos no dejan ruina. Cómo lo muestra el 3D: `frente3d/guiones/edificio3d.gd` y `docs/propuestas/edificios/guia.md`.

### 2.3 Color de reino

`Game::init_remap_table` (`src/OGAME.cpp:291`) reemplaza los índices de paleta 0xE0-0xE3 (principal) y 0xE4-0xE7 (secundario) según `nation_array[n]->color_scheme_id` (`include/ONATIONB.h:156`): 7 esquemas, y 0 = independiente. En 3D: una **máscara de color de equipo de 2 canales** por material. Los sprites actuales marcan exactamente qué zonas van teñidas.

## 3. Terreno: tabla de `Location` y alturas

`world.loc_matrix[y*max_x_loc + x]`, 14 bytes empaquetados **[E]** (`include/OMATRIX.h:72`).

| Capa | Condición | Qué leer |
|---|---|---|
| Suelo | siempre | `terrain_res[terrain_id]`: tipo y subtipo de las 4 esquinas, `average_type`, `secondary_type`, `can_snow()` |
| Agua | `average_type == TERRAIN_OCEAN` | animada cada 4 cuadros en 2D; en 3D, shader propio |
| Colina | `loc_flag & 0xf00` = 0x100 | `cargo_recno` = bloque superior, `extra_para` = inferior (`hill_res`). No es caminable |
| Árbol | bloque 0x200 | `extra_para` = bitmap (especie + tamaño), `cargo_recno` = desplazamiento en la celda (byte bajo X, alto Y) |
| Pueblo / Edificio / Roca | 0x300 / 0x400 / 0xf00 | `cargo_recno` = recno en su arreglo |
| Muro | bloque 0x500 | `extra_para` = tipo, `cargo_recno>>8` = vida (positiva en obra, negativa cayendo). **Apagado por defecto** (`src/ConfigAdv.cpp:333`) |
| Suelo decorativo / Sitio | `loc_flag & 0xf0` igual a 0x30 / 0x10 | `extra_para` = recno en `dirt_array` / `site_array`. Comparar por igualdad: árboles y colinas tienen 0xf0 (reservado) **[E]** |
| Unidad | sin bloque | `cargo_recno` (tierra o mar), `air_cargo_recno` (aire) |
| Fuego | `fire_level > 0` | intensidad 1-100. En 2D son 4 tamaños: `4*n/(20+n)` |
| Territorio | `power_nation_recno > 0` | reino dueño |
| Niebla | `visit_level` | 0 = sin explorar; `visibility = visit_level/2`; máximo 87, memoria 30 (`include/OMATRIX.h:60-64`) |

El suelo casi no cambia, así que alcanza con reconstruir por parches. Sí cambian: árboles (`src/OW_PLANT.cpp`: crecen, se reproducen, mueren, se queman), fuego, territorio, niebla, muros, y las celdas donde se construye.

### Alturas: qué hay y qué falta

- **El mapa de alturas original se recupera entero [E] (G-04).** Es la capa `ALTURA` de la foto, un valor por vértice (201x201). En una partida nueva se copia cuando el generador lo termina (`SimFront::map_heights`; 01, sección 7); en una guardada se vuelve a generar con la semilla que trae, y se comprueba que las 40.000 baldosas coincidan. Coincidieron en todo lo probado: partidas guardadas de un jugador y de red, y los 51 escenarios y lecciones del juego. El tipo de suelo sale de esas alturas en el 99,6 a 99,8 % de los vértices sin colina, y en cerca del 70 % junto a una. Si alguna vez no coincide, `estado().altura_exacta` vale 0 y la altura se deduce del tipo, con un error de 13 en la mediana.
- Cómo se descarta en el original: `heightMap` es local de `World::generate_map` (`src/OGENMAP.cpp:85`); `set_tera_id` (l.348) lo convierte en `terrain_id`. Depende sólo de la semilla (`info.random_seed`) y de `config.land_mass`, que **sí** se guardan (`src/OGF_REC.cpp:562,360`), porque `Battle::create` lo genera apenas se fija la semilla: con la 777, `-demo` y `-newgame` dieron 201x201 alturas idénticas byte a byte **[R]** (con la 2.15.6; `OGENMAP.cpp` no cambió). 
- **Respaldo: reconstruirlo por vértice.** En 3 mapas generados (semillas 1234, 777 y 42), el tipo de esquina coincidió en **todas** las celdas vecinas en el 100 % de los vértices sin colina (~40.000 por mapa) **[E]**.
- **El subtipo es sólo una pista:** es una máscara (1 bajo, 2 medio, 4 alto, y combinaciones). Coincide en 92-93 % de los vértices y es compatible en ~98 % **[E]**.
- En vértices con colina el tipo coincide sólo en 56-64 % **[E]**: ahí se pierde la altura y conviene poner un acantilado **[I]**.

| Tipo | Código | Altura original bajo/medio/alto (0-255, `src/OTERRAIN.cpp:70`) | Uso en 3D [I] |
|---|---|---|---|
| Océano | S=1 | 0 / 20 / 40 | bajo el nivel del agua |
| Pasto oscuro | G=2 | 60 / 80 / 110 | llano, ondulación leve |
| Pasto claro | F=3 | 130 / 150 / 180 | llano, ondulación leve |
| Tierra oscura | D=4 | 200 / 215 / 240 | **meseta**, un escalón arriba |

- **Para el juego la altura es binaria**: llano o meseta (`Location::is_plateau`, `src/OMATRIX.cpp:431`), y decide dónde se construye y qué se vincula (`src/OWORLD.cpp:738`, `src/OTOWN.cpp:3320`, `src/OFIRM.cpp:3086`). El escalón tiene que verse claro.
- El borde de las mesetas es colina no caminable, salvo **rampas de 1 celda** (`src/OGENHILL.cpp:33`). Semilla 777: 13 mesetas con 16 aberturas; semilla 42: 7 con 39; semilla 1234: ninguna meseta **[E]**.
- **La meseta no está donde dice `ALTURA` [E] (G-05).** `gen_hills` corre todo un casillero al norte después de guardarla: con la 777, 221 de 297 casilleros de meseta tienen sus 4 vértices en 200 o más, y 271 si se mira la fila de abajo. El acantilado, la meseta y las rampas salen de `SUELO` y `COSAS`; `ALTURA` sirve para las lomas del llano, y suavizada: `shuffle_level` la dejó con saltos de 6 en la mediana y 27 en el 5 % más alto entre vértices vecinos.
- **Cómo reconocer una rampa [E]:** casillero sin colina con un tipo 4 y otro menor entre `average_type` y `secondary_type`, y un llano al lado: hacia ahí baja. El generador también deja baldosas así que dan contra otra colina: no son paso. La franja de colina tiene uno o dos casilleros de ancho.
- Receta **[I]** (hecha en G-05, con esos cambios): altura del vértice recalculada (o según tipo + ruido suave propio); acantilado modular en las celdas de colina; malla inclinada en las rampas; Z de cada unidad muestreando la malla. Pueblos y edificios necesitan apoyo plano: aplanar su huella.

## 4. Clima y ambiente

| Efecto | Fuente | Nota |
|---|---|---|
| Lluvia / nieve / nubes | `weather.rain_scale()` 0-12, `snow_scale()` 0-8, `cloud()` 0-10 | `include/OWEATHER.h` |
| Nieve en el suelo | `snow_ground_array.snow_thick`, 0-0x1800 (`src/OSNOWG.cpp:34`) | en 3D, mezcla de material global por `can_snow()`: ver 4.1 |
| Viento | `wind_speed()` 0-100, `wind_direct_rad()` | mover árboles, banderas y humo |
| Rayo | `world.lightning_signal` (110 a 105 destello, hasta 101 se apaga, 100 reposo) | luz breve |
| Temblor | `is_quake()`, `quake_rate(x,y)` 0-100 | dura un día (10 cuadros): sacudir la cámara |

Referencia 2D: `ZoomMatrix::draw_weather_effects` (`src/OWORLD_Z.cpp:513`), niebla `blacken_fog_of_war` (l.1149) y `blacken_unexplored` (l.1071). No hay ciclo de día y noche.

### 4.1 Los tres terrenos y la nieve (G-17)

- **El juego de terreno (`config.terrain_set`: 1 normal, 2 nevado, 3 árido) cambia los dibujos y el clima, y nada más.** El mapa que sale de una semilla es el mismo en los tres. El menú pone con cada uno su latitud (45, 70 y 20), y de ahí sale la temperatura: en el normal nieva de septiembre u octubre a febrero, no todos los años; en el nevado, de agosto o septiembre a marzo o abril; en el árido, nunca **[E]**. El atajo `"terreno"` del puente también la pone.
- **Lo blanco del nevado son las baldosas, todo el año**, también en junio **[E]**. No es `snow_thick`.
- **La nieve que se junta estaba hecha y quedó apagada**: `config.snow_ground` vale 0 y no hay cómo cambiarlo, así que el 2D no la muestra nunca, y la que cae tampoco se dibuja. La cuenta igual corre en la simulación.
- **`can_snow()` es "ni una esquina de agua"** (`src/OTERRAIN.cpp:412`): vale igual en los tres terrenos, también en el árido.
- **Cambia una vez por paso, no por día:** +72 a +128 mientras nieva y -10 por grado mientras no. De vacío a lleno son unos 70 pasos: 6 segundos a velocidad normal.
- En el 3D: qué tiene cada terreno está en `mundos3d.gd` y en las tablas de `mundo.gdshaderinc`; la nieve que cae y la que se junta, en `nieve3d.gd`. Lo prueba `probar_terrenos.gd`, adentro de `./sk probar partida3d`.

## 5. Inventario de arte

En 3D desaparecen las 8 direcciones y el espejado: se cuenta **un modelo y un clip por acción**.

| Grupo | Modelos | Clips | Observaciones |
|---|---|---|---|
| Humanos | 10 | 61 | 1 por raza |
| Caravana | 1 | 3 | |
| Armas | 6 | 25 | el nivel tecnológico no cambia el modelo |
| Barcos | 4 | 16 | + estela como efecto |
| Dioses | 10 | 41 | |
| Monstruos | 13 | 59 | |
| **Total unidades** | **44** | **205** | 176 están en `SACTION`; los otros 29 son el "quieto" que hoy se dibuja con el primer cuadro de mover |
| Edificios | 34 | 8 con cuadros de actividad | 21 construibles x 3 etapas de obra = 63 estados; + destrucción |
| Casas | 120 | - | 10 razas x 12; reducible a ~4 por raza + variantes **[I]** |
| Árboles | 14 especies | viento | 1 a 4 tamaños |
| Proyectiles | 16 + 5 de dioses | - | casi todos flechas o piedras con variante |
| Efectos | 4 + 5 de dioses + tornado + fuego | - | partículas |
| Terreno | 4 materiales + agua + nieve | - | x 3 juegos de terreno |
| Rocas / suelo decorativo | 282 en 2D | 14 animadas | alcanza con 20-30 mallas + calcos **[I]** |

### 5.1 Unidades: cuadros por clip (sirven como duración de referencia)

A1-A3 ataques, M mover, S quieto, D morir, G guardia, GM guardia en movimiento. Todas ocupan 1x1 celda.

| Humanos (vel. 4, M6) | Clips | | Monstruos | vel. | Clips |
|---|---|---|---|---|---|
| Normando | A1 5, A2 6, D6, G5, GM6 | | Deezboanz (SKELETON) | 4 | A7 M6 D11 |
| Maya | A1 6, D11 | | Rattus (LYW) | 5 | A6 M8 D6 |
| Griego | A1 6, A2 3, A3 3, D11, G5, GM6 | | Broosken (HOBGLOB) | 3 | A13 M8 D6 |
| Vikingo | A1 6, A2 9, D11 | | Haubudam (GIANTET) | 4 | A5/5 M8 D6 |
| Persa | A1 6, A2 6, A3 6, D11 | | Pfith (GITH) | 4 | A6/7 M8 D6 |
| Chino | A1 6, A2 5, D6 | | Rokken (ROCKMAN) | 3 | A7/9 M8 D7 |
| Japonés | A1 6, A2 9, D11 | | Doink (GREMJERM) | 5 | A9 (a distancia) M8 D6 |
| Egipcio | A1 6, A2 8, A3 8, D11 | | Wyrm (FIREKIN) | 4 | A6/8 M8 D6 |
| Mogol (INDIAN) | A1 6, A2 4, A3 4, D11, G5, GM6 | | Droog (GNOLL) | 4 | A7/7 M8 D6 |
| Zulú | A1 7, A2 8, D11, G5, GM6 | | Ick (GOBLIN) | 6 | A6/7 M8 D6 |
| Caravana (vel. 3) | M8, S1, D11 | | Sauroid (LIZARD) | 5 | A7 M8 D6 |
| | | | Karrotten (MAN) | 4 | A8 M8 D6 |
| | | | Holgh (HEADLESS) | 3 | A6/8 M8 D6 |

| Armas | vel. | Clips | Dioses (aire, vel. 8, M8 S8) | Clips |
|---|---|---|---|---|
| Catapulta | 3 | A16 M3 D10 | Dragón (normando) | A6 D16 |
| Ballista | 4 | A6/6 M3 D10 | Jing Nung (chino) | A6/3/3 D16 |
| Spitfire (FLAMETHR) | 5 | A3 M3 D10 | Lord of Healing (persa) | A11 D16 |
| Cañón | 3 | A4 M3 D15 + vapor | Thor (vikingo) | A6 D16 |
| Porcupine (EXPCART) | 4 | sin ataque, M3 D16 | Fénix (griego) | sin ataque, D16 |
| Unicorn (F_BALLIS) | 4 | A4/7 M3 D10 | Kukulcán (maya) | A9 D16 |
| **Barcos** | | A1 x4, M x1, D9 | Mind Turner (japonés) | A6 D16 |
| Trader / Transport / Caravel | 4 | 16 direcciones | Isis / Djini / uNkulunkulu | A9 D8 (egipcio / mogol / zulú) |
| Galleon | 3 | 16 direcciones | | |

Escala relativa, por tamaño en px del cuadro de mover más grande: humano 49x59, catapulta 66x65, caravana 70x75, gigante 77x73, galeón 110x108, dragón 114x124.

### 5.2 Edificios

Las 21 variantes construibles tienen 3 etapas de obra cada una; las guaridas, ninguna.

| Edificio | Variantes | Celdas | Cuadros en actividad |
|---|---|---|---|
| Base (Seat of Power) | 10, una por raza | 4x4 | - |
| Fuerte / Posada / Mercado | 1 / 1 / 1 | 3x3 | - |
| Fábrica / Mina | 1 / 1 | 3x3 | 9 / 2 |
| Puerto | 4 orientaciones | 3x3 | 3 (siempre activo) |
| Torre de ciencia | 1 | 2x3 | 11 |
| Fábrica de guerra | 1 | 3x3 | 4 |
| Guarida de monstruo | 13 | 4x4 | - |

Destrucción: 6 cuadros por cada una de las 34 variantes (204 bitmaps); en 3D puede ser un derrumbe con física o partículas común a todas. Vida máxima: base 400, guarida 800, resto 200.

### 5.3 Resto

- **Pueblos:** 78 distribuciones de 1 a 10 casas, 1.204 posiciones (545 plantas, 413 casas, 168 cultivos, 78 banderas), 6 suelos de pueblo por juego de terreno.
- **Árboles** (juego de terreno 1: los 14; juego 2: 7; juego 3: 6): BLUESPRS, BUSH, CTUS-L, CTUS-S, DECID-1, DECID-2, FIRS, FLOWERS, MAPLES, OAKS, PALMS, REDWOODS, TOWNTREE, TREE. Los nombres engañan, y cada juego tiene otros dibujos con el mismo nombre: en el 2 son todos abetos nevados, y una mata (FLOWERS); en el 3, tocón (BLUESPRS), mata baja (BUSH), cardón (CTUS-L), acacia (OAKS), árbol seco (REDWOODS) y ciprés de verde a naranja (TREE).
- **Terreno 2D por juego:** 750/546/750 baldosas, 224 bloques de colina. No se convierten una por una: los reemplazan 4 materiales mezclados por vértice y un acantilado. La propuesta G-07 probó un kit de piezas y se leía como muro de piedra apilada; quedó una malla continua que sale de la máscara de celdas (`arte/terreno/acantilado.py`).
- **Proyectiles usados:** NO_ARROW, PE_ARROW, CH_ARROW, EG_ARROW, EG_POWAR, ZU_ARROW, DR_ARROW, GC_ARROW, RM_ARROW, TC_ARR00, TC_ARR02, FB_ARROW (P), CANBALL (P), CATSTONE (P), CATFIRE (P), FL_ARROW (llama).
- **Efectos:** chispa direccional, chispa simple, humo de cañón, vapor, 5 estrellas de dioses (GP, GJ, GE, GI, GZ), tornado.
- **Objetos chicos:** 3 minerales (arcilla, cobre, hierro), 10 pergaminos, 8 monedas, bandera de reino. Muros: 93 tipos, dejar para el final (apagados por defecto).
- **Rendimiento:** con 3 reinos de la máquina y 20.000 cuadros hubo 73-80 unidades, 48-78 edificios, 24-29 pueblos y 980-1.475 árboles en el mapa entero; con 40.000 cuadros, 153-189 unidades y 80-126 edificios **[E]**. La vista 2D muestra 18x17 celdas; una cámara 3D alejada verá más. Instanciar árboles y casas.

### 5.4 Lo que el 3D guarda al lado del .SAV

Los caminos y las tiras aradas no están en el juego de 1998, y dependen de lo que fue pasando: al que le construyen encima no vuelve, y el que estaba no se corre. Las reglas no saben de ellos, así que al cargar se elegían de nuevo y aparecía un campo donde no había (G-70). `Mapa3D.anotar_en()` los deja en `X.CAMPO`, al lado de `X.SAV`; `recordar_de()` los lee. Son unos 7 KB en una partida de 9.000 pasos con siete reinos (el .SAV tiene 660).
- **El .SAV no cambia ni un byte:** es una regla del proyecto. Ponerlos adentro, al final, también anda (el 2D no llega hasta ahí) y no se pierden al copiar la partida, pero cambia el archivo del juego.
- El archivo lleva la suma de control de su partida. Si el 2D guarda otra encima, o el campo falta porque se copió la partida sola, no se usa: los campos se eligen como en una partida nueva.
- El guardado automático pasa el de `AUTO3D` a `AUTO3D2` junto con la partida, y «Borrar» saca los dos.
- El formato es de `Relieve::memoria()`. Si cambia, cambiar también `FIRMA`, en `mapa3d.gd`: lo que no se entiende no se usa.
- **Lo que se está cayendo no se guarda:** al cargar, ahí ya hay pasto.

## 6. Qué se probó y qué no

- **Ejecutado [E]:** modo demo, velocidad 99, varias semillas, hasta 20.000 cuadros. Unidades vistas: las 10 razas humanas, caravana y un monstruo (Haubudam). Proyectiles: PE_ARROW y ZU_ARROW (los dos rectos).
- **No ejecutado, sólo leído:** niebla de guerra (la demo la apaga y explora todo el mapa), barcos, armas, dioses, parábola, llama, tornado, fuego, nieve y muros. Conviene comprobarlos al implementar cada uno.
- **Descartado:** las rocas de más de 4 celdas no desbordan `block_offset[4][4]`: hay control de rango y búsqueda lineal (`src/OROCKRES.cpp:269,586`).
- **Posible error heredado:** `BulletHoming` asigna dos veces `target_x_loc`; la segunda debería ser `target_y_loc` (`src/OB_HOMIN.cpp:170-171`). Sin efecto hoy, porque ningún ataque usa esa clase.

## 7. Cómo repetir las mediciones

- **Tablas:** `STD.SET` es un índice: `int16 n`, luego `n+1` entradas de 13 bytes (nombre de 9 + `uint32` posición); cada bloque es un DBF estándar. Tablas útiles: `UNIT`, `SPRITE`, `SACTION`, `SFRAME`, `UNITATTK`, `FIRM`, `FBUILD`, `FBITMAP`, `TOWNBULD`, `TOWNLAY`, `TOWNSLOT`. Los nombres se cortan en 8-10 letras. Los `TERRAIN/HILL/PLANT/ROCK*.RES` son DBF sueltos, uno por juego de terreno. Los `I_*.RES` guardan imágenes: se indexan por nombre o por el campo `BITMAPPTR`.
- **En vivo:** `gdb -batch` con parada en `Sys::process`, sobre `7kaa -win -demo -noif -noaudio -speed 99 -rnd <semilla>` en un Xvfb propio. Ahí se lee `world.loc_matrix` (con `dump binary memory`) y los `body_buf` de cada arreglo. 3.000 cuadros con lectura de todas las unidades tardan ~7 s.
- **Campos de cada clase:** `include/OGF_REC.h` los lista con tipo de ancho fijo, tal como se guardan (`UnitGF`, `FirmGF`, `TownGF`, `LocationGF`, `BulletGF`, `SpriteGF`...), y cada clase tiene su `write_record()`, que sólo lee. Es buen punto de partida para la foto que consume el 3D **[I]**.
