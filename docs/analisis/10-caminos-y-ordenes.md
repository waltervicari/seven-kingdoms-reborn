# 10 · Búsqueda de caminos y órdenes de las unidades

Archivos en `juego/src/` (`.cpp`) y `juego/include/` (`.h`). Líneas verificadas contra el commit `2ce853b`; si no coinciden, buscá por función.
**[J]** visto en el juego · **[M]** medido el 2026-12-24 (gdb sobre `-demo`, o leído de las tablas de `STD.SET`) · **[I]** inferido · **[C]** o sin marca: leído en el código.
`v` = velocidad vigente de la unidad en px por cuadro (`sprite_info->speed`). `err_when(...)` está vacío en nuestro build: sirve como documentación de lo que el autor daba por cierto.

## 1. Lo que hay que saber primero

1. **El casillero de una unidad es `next_x/next_y`, no `cur_x/cur_y`.** Se ocupa entero apenas empieza a caminar hacia él; `cur_x` viene atrás hasta 32 px (64 en mar y aire). En 1.205.927 muestras de unidades de tierra no hubo una excepción **[M]**. Choques, caminos y casi todas las distancias usan `next`.
   **Pero `cur` no es sólo dibujo: también es estado de la simulación.** Lo leen el alcance del general, que sube el daño (`OUNIT.cpp:2693`, :2737-2740; `OUNITAT.cpp:842`), el orden de reparto de un grupo (`OUNITAM.cpp:980`, :990), la defensa del pueblo (`OTOWN.cpp:2694`, `OTOWNAI.cpp:275-292`), el cambio de bandera de un espía (`OUNIT.cpp:2273`), los rebeldes (`OREBEL.cpp:644`, :729, :784), el daño de proyectiles (`OBULLET.cpp:280`), de terremotos y de rayos (`OWORLD.cpp:1730`, :1875), y qué unidad es transparente al buscar camino (`OSPATH.cpp:297`). La biblioteca tiene que avanzarlo píxel por píxel como el original; suavizar o recalcular, sólo en una copia del lado del dibujo.
2. **Para interpolar alcanza con dos fotos de `cur_x/cur_y`.** El avance por cuadro es exactamente `v` en cada eje que se mueve el 98,9 % de las veces, menos el 1,0 %, y nunca pasa de `2v` **[M]** (sección 4).
3. **Hay un cupo de 2.400 nodos de búsqueda para todos los reinos juntos**, y se repone **después** de procesar las unidades (`SysGame.cpp:422`). Del cupo del cuadro **actual** gastan primero la IA diaria de cada unidad (`Unit::next_day` y `process_ai`, `OUNITA.cpp:574`, :589) y después los cuerpos; del **siguiente**, edificios, pueblos, `Nation`, proyectiles, rebeldes y el jugador. En la semilla 42 con 7 reinos, el 9, el 82 y el 9 % de los pedidos **[M]**. Una sola búsqueda fallida se lo puede comer casi entero **[M]**.
4. **No es el camino más corto**: es un A* con distancia al cuadrado, sobre bloques de 2x2 casilleros. Mejorarlo o "arreglarlo" cambia la partida.
5. **Cada unidad tiene dos órdenes**: `action_mode` (lo que está haciendo) y `action_mode2` (lo que tiene que retomar cuando queda quieta). Sin entender el segundo no se entiende por qué una unidad "revive".
6. **No hay formaciones.** Un grupo rellena un rectángulo alrededor del destino y copia, corrido, el camino del primero (sección 3).
7. **El código no es reentrante**: buscador, grupos y detección usan variables globales y `static`. Una biblioteca admite una sola partida por proceso, salvo que se las encapsule (lista en la sección 2).
8. **Error del original que cruza reinos**: cuando le pegan a un defensor de fuerte, el tope de 100 nodos que se le pone queda puesto para las búsquedas de **todos**. Con 7 reinos corren con ese tope ajeno el 16-20 % de las búsquedas, y aparece en 3 de las 4 semillas de la referencia **[M]** (sección 6). Es parte de la conducta que hay que conservar.

## 2. Cómo se busca un camino

- **Entrada.** `Unit::search` (`OUNITM.cpp:572`) → `searching` (:711) → `SeekPath::seek` (`OSPATH.cpp:629`) → `get_result` (:960). `searching` primero hace `stop()` y busca desde `next`: una unidad en marcha termina el casillero y sigue por el camino nuevo sin frenar. Todo se resuelve en el acto, dentro de la llamada: nada queda "buscando" para otro cuadro.
- **Algoritmo en tierra** (`OSPATH.cpp`: `seek`, `continue_seek` 875, `Node::generate_successors` 2115):
  - Nodo = bloque de 2x2 casilleros; el mapa queda en 100x100. `node_type` (4 bits) dice cuáles de los 4 son pisables.
  - Vecinos en orden fijo: O, NO, SO, E, NE, SE, N, S. Costo `g` de 1 o 2 según cuántos casilleros atraviesa. `h` = distancia **al cuadrado** en nodos (`OSPATH.cpp:839`, `OSPATH.cpp:2315`): lejos del destino pesa mucho más que `g`, así que tira derecho hacia él y no garantiza el más corto.
  - Montículo binario por `f` (`OSPATHBT.cpp:50`). Si a un nodo le baja `g`, se le cambia `f` **sin reordenar** el montículo (`OSPATH.cpp:2291`). Los empates dependen de ese orden: hay que copiarlo tal cual.
  - Después convierte nodos en casilleros (`get_real_result_node`, `OSPATH.cpp:1331`), suaviza (`smooth_the_path`, `OSPATH.cpp:1834`) y guarda sólo los puntos de giro en `result_node_array`; el primero es donde está la unidad.
- **Mar y aire** usan otra versión (`seek2`, `OSPATH.cpp:2597`): sólo casilleros **pares**, pasos de 2 en 2, costo 1. Una orden a un casillero impar termina en el par anterior (pedido (21,39), fue a (20,38)) **[M]**. El barco ocupa un solo casillero: mientras cruza, el del medio figura libre.
- **"2x2" son los nodos, no las unidades.** Las 44 unidades miden 1x1 en `SPRITE` **[M]**. Todo lo que depende de `loc_width>1` en una unidad, `SEARCH_MODE_BLOCKING`, `unit_size` o `can_walk_s2` no se ejecuta.
- **Qué se puede pisar** (`can_move_to`, `OSPATH.cpp:205`): terreno del medio correspondiente y, si hay otra unidad, se la considera transparente cuando es del mismo grupo (`unit_group_id`) y no ataca, cuando se está moviendo, o cuando es del mismo reino y está quieta. Los choques reales se resuelven al caminar.

| Modo (`OSPATH.h:51`) | Uso | Diferencia |
|---|---|---|
| 1 IN_A_GROUP | mover, y casi todo re-cálculo | el de arriba |
| 2 A_UNIT_IN_GROUP | esquivar caravana o compañero que ataca | sólo son transparentes las que se mueven |
| 3 TO_ATTACK, 6 TO_VEHICLE | perseguir | el casillero del blanco es pisable (6 sin uso hoy) |
| 4 REUSE | grupo | termina al tocar el camino corrido del líder |
| 7 TO_FIRM, 8 TO_TOWN | asignar, construir, asentar, atacar edificio | el edificio entero es pisable; después se recorta el camino al borde (`edit_path_to_surround`, `OUNITAC.cpp:1034`) |
| 9-10 muralla, 11-14 ataque a distancia desde otra región, 15 barco a la costa | | rectángulo de alcance o región como destino |

Los números del comentario de `OSPATH.cpp:592-606` están viejos: valen los del `enum`. El territorio enemigo se puede cruzar: el modo que lo evita (`SEARCH_SUB_MODE_PASSABLE`) depende de `unit_allow_path_power_mode`, apagado de fábrica (`ConfigAdv.cpp:318`).

### Límites y qué pasa cuando no llega

- Tope por búsqueda: `min(cupo, unit_search_tries o 2400) - 8`, contra nodos **creados** y también contra vueltas (`OSPATH.cpp:893-917`). Del cupo se descuentan las **vueltas** (:941, :969), no los nodos.
- Antes de buscar, `avail_node_enough_for_search` (`OUNITM.cpp:1640`) exige `min(1600, 32 × distancia)`. Si no alcanza, no busca y además baja el cupo a 399: por el resto del cuadro sólo pasan búsquedas de hasta 12 casilleros, y los grupos dejan de buscar. La orden queda en `action_mode2` y se retoma cuando la unidad pasa por `process_idle`.
- Si el destino está en otra región (isla), `move_to` lo cambia por el último punto de la recta que cae en la propia (`different_territory_destination`, `OUNITM.cpp:1282`).

| `path_status` | Cuándo | Qué hace la unidad |
|---|---|---|
| FOUND / REUSE_FOUND | llegó | camina |
| NODE_USED_UP | se acabó el tope, sea el cupo o el de 100 de la sección 6 | va al "nodo más cercano" (`OSPATHBT.cpp:121`): el de menor `f`, subiendo por los padres mientras no empeore `h`. No es el más cercano de todos |
| IMPOSSIBLE | no quedan nodos abiertos (`OSPATH.cpp:906`): está encerrada **o el destino está tapado o aislado**. En tierra hay que llegar al nodo exacto (:924); en mar y aire, si está tapado, alcanza el de al lado (:2890) | borra el camino y se queda (`OUNITM.cpp:808`); en grupo no, ver abajo |

Después depende de la orden. **Mover** se da por cumplida donde llegó, porque guarda como destino el punto alcanzado (`OUNITM.cpp:518`). **Las demás** guardan el edificio o blanco y reintentan desde `reactivate_idle_action`: si agotó el tope sin moverse y el cupo venía sano (más de 1.600), se abandona (`OUNITI.cpp:544`); si el cupo era poco, tolera unos 20 intentos (:557-585); si dio IMPOSSIBLE, vuelve a buscar en cada cuadro (:588).

**Atacar es la excepción**: reintenta sólo si `space_for_attack` dice que cambió lo que rodea al blanco (`OUNITI.cpp:342`); si no, `stop2` borra la orden al cuadro siguiente (:591-594). La salva `idle_blocked_unit_reset_count` (:198-206), que olvida lo anotado para que parezca un cambio, pero alcanza para **un solo atacante trabado por cuadro entre todos los reinos**: el primero del recorrido. **La IA** cuenta búsquedas fallidas seguidas (`seek_path_fail_count`) y las mira una vez por día: con 5 detiene la unidad; con 7 despide al soldado sin jefe, y con `7 + liderazgo/10` al general (`OUNITAI.cpp:1256`).

Medido **[M]** (la fila 1 suma las 4 semillas de la referencia, 3 reinos; las otras, 7 reinos):

| Partida | Búsquedas hechas | Llegó | Tope agotado | IMPOSSIBLE | Cuadros con el cupo por debajo de 400 |
|---|---|---|---|---|---|
| referencia, 4 × 40.000 cuadros | 104.237 | 66,8 % | 4,5 % | 28,7 % | 1.446 (0,9 %) |
| semilla 1234, 40.000 cuadros | 45.826 | 82,9 % | 6,1 % | 11,0 % | 1.023 (2,6 %) |
| semilla 42, 40.000 cuadros | 50.355 | 83,2 % | 10,5 % | 6,2 % | 1.439 (3,6 %) |

Son búsquedas terminadas (`SeekPath::get_result`), no pedidos: en la semilla 42 con 7 reinos hubo 54.603 llamadas a `Unit::searching` = 50.355 búsquedas + 4.091 rechazadas por falta de cupo + 157 que ya estaban en el destino **[M]**. De sus 5.307 topes agotados, 4.142 son del tope de 100 nodos (sección 6), no del cupo. De los IMPOSSIBLE de la fila 1, 27.973 son de la semilla 42, casi todos yendo a un edificio **[M]**: probablemente unas pocas unidades que reintentan sin parar **[I]**. La que llega usa de 9 a 18 vueltas (mediana); la que agota el tope completo, unas 2.250. Con 7 reinos, cerca de la mitad de los cuadros no tiene ninguna búsqueda; el máximo visto fue 50 en uno.

### Reutilización en grupos (`OSPREUSE.cpp:632`, `OSPREOFF.cpp`)

El primero del grupo hace una búsqueda normal y su camino queda como guía. Cada siguiente compara el corrimiento de su origen y de su destino con los del guía:
- **Iguales** → `seek_path_offset` (`OSPREOFF.cpp:154`): camina el camino guía corrido, y sólo busca los tramos tapados (`use_offset_method` :442).
- **Distintos** → `seek_path_join_offset` (`OSPREOFF.cpp:196`): marca el camino corrido en la grilla, busca hasta tocarlo (modo 4) y sigue por él.
- **Cupo por debajo de 400** → en el primer caso copia el camino guía sin mirar si está libre (`copy_leader_path_offset`, `OSPREOFF.cpp:860`); en el segundo queda incompleta y la unidad la rehace sola más tarde.

**En grupo no existe el fracaso**: `SeekPathReuse::seek` devuelve siempre 1 (`OSPREUSE.cpp:759`), que no es ningún `path_status` final, así que la comparación de `OUNITM.cpp:808` nunca se cumple. Con destino imposible el guía camina hasta el punto más cercano en vez de quedarse, y a la IA se le pone en 0 la cuenta de fallas (:832).

Una orden a 9 unidades a 22 casilleros hizo 9 búsquedas y gastó 29 vueltas en total: 3 normales y 6 de enganche **[M]**. En partidas de IA el enganche (modo 4) casi no aparece: 4 búsquedas en una de 40.000 cuadros con 7 reinos y ninguna en la otra **[M]**.

### Orden de proceso y determinismo

`UnitArray::process` (`OUNITA.cpp:536`): primero, de atrás para adelante, `next_day` y la IA del décimo de unidades que toca ese cuadro; luego `idle_blocked_unit_reset_count++` (:603); después `SpriteArray::process` (`OSPRITEA.cpp:176`), que para cada unidad hace:
`remain_attack_delay--` → (`cur_x==-1`, adentro de algo: sigue con otra) → `pre_process` (muerte, niebla, y `process_*` según `action_mode`) → (`cur_x==-2`, caravana en el mercado o barco en puerto: sigue con otra, :254) → `process_*` según `cur_action` → anota por dónde empezar el próximo cuadro (:337) → avanza `guard_count`, de 1 a 5 y vuelve a 0 (:341-348).

- **El recorrido no empieza siempre en 1.** Si el cupo baja de 400 mientras procesa la unidad `i`, el cuadro siguiente empieza en `i+1` (`restart_recno`, `OSPRITEA.cpp:337`): así todos llegan a buscar. Con 7 reinos cambió 882 y 1.240 veces en 40.000 cuadros **[M]**.
- **También les pasa a los proyectiles**, que usan la misma función: su orden depende de cuánto buscó la IA ese cuadro (37 y 64 cambios) **[M]**.
- **El azar se gasta en cosas chicas**: cada unidad con raza que está quieta tira `random(150)` por cuadro para girar (`OUNITI.cpp:134`); empujar a un compañero quieto tira dos (`OUNITM.cpp:2210`). Que una unidad esté quieta un cuadro más ya cambia el azar de toda la partida.

| Estado que hay que llevar a la biblioteca | En el `.SAV` | En el CRC |
|---|---|---|
| `seek_path.total_node_avail` (`OGFILE2.cpp:1636`); `restart_recno`, `unit_search_tries` y su bandera, `cur_group_id`, `idle_blocked_unit_reset_count` (`OGFILE3.cpp:60-70`); `restart_recno` de proyectiles (:516) | sí | **no** |
| Puntos de `result_node_array` | sí (`OGFILE3.cpp:220`) | sólo cantidad, posición y distancia (`OMP_CRC.cpp:250`) |
| `static` de trabajo: `OSPATH.cpp:55-90`, las dos colas de `OSPATHBT.cpp:37-38`, `OSPREUSE.cpp:51-116`, `OUNITI.cpp:51-64`, `OUNITM.cpp:63-69`, `OUNITAM.cpp:57-77`, `OUNITAAT.cpp:55-59` | no | no |

## 3. Máquina de acciones

`cur_action` es lo que hace el cuerpo en este cuadro; cada valor tiene su función `set_*` en `OUNITM.cpp:2896-3013`. El tiempo es el de las dos partidas de la sección 4:

| `cur_action` | Quién lo pone | Nota | Tiempo **[M]** |
|---|---|---|---|
| 3 MOVE | `Sprite::sprite_move`, `set_move` | hay casillero tomado, o está justo en un giro | 91,8 % |
| 5 ATTACK | `set_attack` | sólo parada y ya orientada | 4,9 % |
| 1 IDLE, 2 READY_TO_MOVE | `set_idle`, `set_ready` | READY lo pone una orden de grupo; en el mismo proceso pasa a IDLE (`OSPRITEA.cpp:277`) | 1,8 % |
| 4 WAIT | `set_wait` | trabada por otra, o girando antes de arrancar (`set_next`, `OUNITM.cpp:1849`) | 1,3 % |
| 8 DIE | `set_die`, desde `pre_process` | sin vuelta atrás | 0,2 % |
| 6 TURN, 7 SHIP_EXTRA_MOVE | `set_turn`, `set_ship_extra_move` y `UnitMarine::extra_move` | apuntar antes de atacar, sólo lo que gira de a poco; entrar o salir de la playa | 11 casos; 0 |

`action_mode` es la orden en curso; `action_mode2`, la que se retoma. Cada una lleva sus datos: `action_para` (recno del blanco, o tipo de edificio al construir) y `action_x_loc, action_y_loc`.

| Valor | `action_mode` / `action_mode2` | Entra por | Se cumple en |
|---|---|---|---|
| 0 | STOP | `stop` `OUNITM.cpp:139`, `stop2` :281 | - |
| 1 | ATTACK_UNIT | `attack_unit` `OUNITAT2.cpp:142` | `process_attack_unit` :394 |
| 2, 3, 4 | ATTACK_FIRM, _TOWN, _WALL | `OUNITAT2.cpp:973`, :1481, :1932 | :1207, :1678, :2127 |
| 5, 6 | ASSIGN_TO_FIRM, _TOWN (7, _VEHICLE, está comentada) | `assign` `OUNITAC.cpp:469` | `process_assign` :1266 |
| 8, 9 | ASSIGN_TO_SHIP, SHIP_TO_BEACH (el barco) | `OUNITS.cpp:50`, :248 | :163, :547; la del barco no se borra al llegar |
| 10, 11, 12 | BUILD_FIRM, SETTLE, BURN | `OUNITAC.cpp:61`, :378, :189 | :1168, :1521, :1499 |
| 13 | DIE | `set_die` `OUNITM.cpp:3013` | fin de la animación |
| 14 | MOVE | `move_to` `OUNITM.cpp:384` | `next_move` :1331 |
| 15 | GO_CAST_POWER (dioses) | `OUNITAC.cpp:1610` | :1637 |
| 16-18, 19-21, 22-24 | sólo modo2: defensa de fuerte, de pueblo y de guarida; en cada terna: atacar, buscar blanco, volver | `OF_CAMP.cpp:707`, `OTOWN.cpp:2970`, `OF_MONS.cpp:637`; funciones en `OUNITD.cpp` | `reactivate_idle_action` |

En defensa, el modo1 es el ataque (1 a 4) o la vuelta (5 o 6), o 0 entre una cosa y otra. Pares vistos en juego: (14,14), (5,5), (1,1), (2,2), (6,6), (10,10), (0,0), (1,16), (3,3), (0,17), (5,18), (1,19), (11,11), los de unidades muriendo (13,x) y un puñado de (0,x) de paso **[M]**.

- **Casi todas las órdenes tienen el mismo esqueleto**: en red, mandar mensaje y salir → si está muerta, nada → si el destino no vale o está en otra región, `move_to` → si es la misma orden y la unidad no está quieta, no hacer nada → anotar en `action_*2` → `stop()` → buscar camino → anotar en `action_*`. Por eso repetir una orden no cuesta nada, y `stop()` no borra `action_mode2` (eso lo hace `stop2`).
- **Quién las cambia**: el jugador o la red (`UnitArray::*`), la IA (`Unit::process_ai`, una vez por día, y `Nation`), los choques, el combate (`unit_auto_guarding`), `process_*` al cumplirse y `reactivate_idle_action` (`OUNITI.cpp:301`), que corre en cada cuadro que la unidad está quieta y vuelve a dar la orden de `action_mode2`. `original_action_*` es un tercer nivel: lo que hacía antes de que la atacaran, o el lugar donde estaba parada si eligió ella el blanco (`OUNITI.cpp:1153`); se retoma en `next_day` (`OUNIT2.cpp:69`).

### Del clic a que se mueve

1. Clic derecho: `Sys::detect_view` → `Power::detect_action` (`OSYS2.cpp:658`, `OPOWER.cpp:479`), **fuera** de `Sys::process`. Junta las seleccionadas, las separa por reino (espías) y decide según lo que hay debajo: ajeno y con ataque permitido (sección 5) → `attack`; edificio o pueblo propio → `assign`; barco propio → `assign_to_ship`; si no, `move_to`. Alt agrega un punto de paso; doble clic marca `force_move_flag` (no responde ataques).
2. `UnitArray::move_to` (`OUNITAM.cpp:130`). En red: `MSG_UNIT_MOVE` y termina; al volver, `RemoteMsg::unit_move` (`OREMOTEM.cpp:577`) descarta las inválidas y llama a la misma función. En un jugador sigue de largo.
3. `divide_array` separa tierra, mar y aire. Cada parte recibe un `unit_group_id` nuevo y `action_mode = ACTION_MOVE`.
4. Una sola: `Unit::move_to`. Varias: se agrupan por región (`move_to_now_with_filter`, `OUNITAM.cpp:245`) y `move_to_now` (`OUNITAM.cpp:319`) reparte lugares.
5. `Unit::move_to` → `search` → `next_move` → `Sprite::sprite_move` (`OSPRITE2.cpp:73`): fija `go`, gira y llama a `set_next`, que toma el primer casillero. La unidad ya queda en `SPRITE_MOVE`.
6. En el próximo `process` avanza `v` px. Si la orden sale de su propio `process_idle`, ese cuadro queda en MOVE sin avanzar; un cuadro así se ve en la traza de la sección 4 **[M]**.

- **Reparto del grupo** (`move_to_now`): cuenta casilleros libres en cuadrados crecientes hasta que entren todos y define un rectángulo; empieza por la esquina inferior derecha si la mayoría viene de arriba, si no por la superior izquierda; ordena las unidades por `x + 1000·|dy|` hasta esa esquina y las va ubicando. Nueve unidades mandadas a (89,157) recibieron el 3x3 de (88,156) a (90,158) **[M]**. En una partida con clics, las 9 siguieron caminos paralelos, pero una terminó un casillero afuera del cuadro **[J]**; probablemente la empujaron (abajo) **[I]**.
- **Asignar y asentar en grupo** no reutiliza caminos: cada una busca sola, y su número de orden corre el punto de llegada adentro del edificio para que no se amontonen (`OSPATH.cpp:752`). Nueve campesinos mandados al pueblo entraron todos **[J]**. **Atacar en grupo** (`OUNITAAT.cpp:410`): se dividen en 8 direcciones según de dónde vienen y cada lugar libre alrededor del blanco va a la más cercana; sin lugar, copian el destino de las que sí entraron.
- **Cuándo se cumple**: construir, asignar y asentar se concretan cuando la unidad queda `IDLE` en un casillero **pegado** al edificio (`is_in_surrounding`, `OUNITAC.cpp:1193`); la que entra sale del mapa (`cur_x=-1`) desde ahí. Al construir, la plata y el lugar se vuelven a comprobar al llegar (:1209-1219).

### Choques y espera (`Unit::handle_blocked_move`, `OUNITM.cpp:2145`; `handle_blocked_move_s11`, `OUNITHB.cpp:161`)

Sólo se mira el casillero siguiente, en `set_next`. Si está tapado, la unidad se acomoda en el suyo y según quién tapa:

| La que tapa | Qué hace la trabada |
|---|---|
| Edificio, pueblo, muralla | recalcula; si el destino mismo está ocupado, se detiene |
| Propia, esperando | si esperan en ronda (también de a dos, de frente), **se intercambian** todas a la vez; si no, espera y al rato recalcula |
| Moviéndose, o ajena esperando | espera; al pasar 3 turnos recalcula (`search_or_wait` finge otro grupo para esquivar a las de alrededor) |
| Caravana | no espera: rodea (modo 2) |
| Propia, quieta y sin orden | la **empuja** a un lugar cercano, de lado sorteado, y espera (`handle_blocked_by_idle_unit`, `OUNITM.cpp:2198`); del mismo grupo y parada en el destino, espera y desiste |
| Propia, quieta y con orden pendiente | del mismo grupo, espera; si no, rodea |
| Ajena y quieta | si es el blanco, ataca; si ocupa el destino, se detiene; si no, rodea |
| Ajena atacando / propia atacando | rodea / rodea o busca otro lugar alrededor del mismo blanco |
| Muriendo | espera: el cuerpo ocupa su casillero hasta que termina la animación |

## 4. Movimiento y posición: qué necesita el dibujante 3D

- `cur_x, cur_y`: posición, px; se dibuja ahí, y también es regla (sección 1). `next_x, next_y`: casillero ocupado, múltiplo de 32. `go_x, go_y`: próximo punto de giro; el tramo hasta ahí es recto.
- `move_to_x_loc, move_to_y_loc`: final del camino. `result_node_array[result_node_recno-1 ..]`: giros que faltan. `result_path_dist`: casilleros que faltan.
- `cur_dir`, `final_dir`, `turn_delay`: hacia dónde mira, hacia dónde gira y avance del giro.

**Un cuadro de marcha** (`Sprite::process_move`, `OSPRITE2.cpp:306`): si a `cur` le faltan `v` px o menos para `next` y no es el final del tramo, toma el casillero siguiente; después suma `v` en cada eje. **Sólo se alinea en `go`**, no en cada casillero: a 3 px por cuadro las posiciones son 0, 3 … 30, 33. Traza real de un casillero a 3 px: 5536, 5533 … 5506, 5504: diez pasos de 3 y uno de 2 **[M]**. Al llegar a un punto de giro el cuadro termina con `cur==next` y el estado en MOVE; a pie no hay pausa.

Medido en dos partidas de 7 reinos (semillas 42 y 7), 4.001 cuadros cada una, sólo unidades de tierra **[M]**:

| Regla | Resultado |
|---|---|
| `cur == next` en IDLE, WAIT, ATTACK y TURN | sin excepciones |
| `cur == next` al morir | no siempre: queda donde estaba. 32 de 2.421 muertes, a medio paso |
| Distancia de `cur` a `next` | hasta 32 px |
| `next` cambia sólo con `v` px o menos por recorrer | 115.925 de 115.925 |
| Avance por cuadro en el eje mayor | `v` 98,9 % · menos 1,0 % · entre `v` y `2v` 0,05-0,09 % · más, nunca |
| La dirección del avance es `cur_dir` | 99,9 % |
| Cambios de casillero por intercambio | 0,5-0,6 %: las dos se atraviesan |
| Parejas dibujadas a menos de 16 px | 0,3-0,6 por cuadro |
| Duración de una espera (WAIT) | la mitad, 1 o 2 cuadros; la más larga, 39 |

Los saltos de hasta `2v` son dos cosas en el mismo cuadro: acomodarse en el casillero (`set_cur`, por un choque o al ponerse a tiro) y dar el paso siguiente, quizá en otra dirección **[I]**; antes del salto siempre faltaban 4 px o menos para `next` **[M]**.

**Fuera de MOVE, `cur` difiere de `next` en dos estados.** En DIE: `pre_process` llama a `set_die` esté donde esté (`OUNITM.cpp:1447`, :3013) y el cuerpo cae entre dos casilleros, con el de `next` ocupado. Las dos ventanas de la tabla no lo mostraron porque es raro: casi todos mueren peleando, parados. Se vio parando en `set_die` en tres partidas de 40.000 cuadros (semillas 42, 7 y 1234) **[M]**. Y en SHIP_EXTRA_MOVE, que es una marcha con otro nombre (`OU_MARI.cpp:461-504`): no apareció en ninguna partida.

**Receta [I]** (completa la del documento 03, sección 1):
- Interpolar linealmente `cur` entre la foto anterior y la nueva en todos los estados, saltos incluidos. Cortar sólo si `cur_x` cambia de signo o cambia la identidad.
- Rumbo: `cur_dir·45°`. A pie, `cur_dir` salta (hasta 180° en un cuadro): suavizarlo. Armas y barcos sí giran de a poco y **esperan parados** hasta quedar alineados. Cada 45° cuestan 2 llamadas a `match_dir` (`OSPRITE2.cpp:114`) en armas y Caravel, 4 en los otros tres barcos; en una media vuelta, los primeros 45°, una sola. Parado es una llamada por cuadro. **En marcha son dos en el cuadro del giro** (:98 → :189, y `OUNITM.cpp:1865`), y tres al dar la orden a una unidad que no marcha (:879): un arma o Caravel **no se detiene en 45°** y pasa **3 cuadros sin avanzar en 90°**; los otros barcos, 3 y 7. Medido en armas: 2.147 de 2.155 giros de 45° sin parar, 158 de 169 de 90° con 3 cuadros, sin contar los trabados por otra unidad **[M]**. Entre medio, `turn_delay/60` da la fracción.
- No pasar de caminar a quieto por una espera corta: en WAIT el original muestra el cuadro parado y `cur_frame=1`. Mantener el paso 2 o 3 cuadros evita el temblor.
- La marca de "ocupado", si hace falta, va en `next`; la selección y la vida, en `cur`.
- Quien entra a un edificio desaparece en el casillero de al lado: si se quiere ver entrar por la puerta, el tramo final es puramente visual.
- Los barcos entran a la playa con un paso aparte de un casillero (`SPRITE_SHIP_EXTRA_MOVE`, `OU_MARI.cpp:448`) y quedan en casillero impar. Interpolarlos igual que en MOVE.

**Velocidad**: es de la clase de unidad, no de cada una, y se recalcula una vez por día según lluvia y nieve (`OSPRTRES.cpp:277`). `FRAMESTEP` vale 1 en las 44 unidades **[M]**, así que ninguna saltea cuadros. A 4 px, un casillero son 8 cuadros; en diagonal también. **Frenar**: `stop()` no detiene en el lugar; pone `go = next` y la unidad termina el casillero (hasta 8 cuadros a 4 px, 11 a 3 px; el doble en barcos).

## 5. Ataque

- **Distancia** (`cal_distance`, `OUNITAT.cpp:793`): el mayor de los dos ejes, en casilleros, desde `next` hasta el borde del blanco. 1 = pegado. Alcances en `UNITATTK` **[M]**: 1 cuerpo a cuerpo; 2 Spitfire; 5 Doink; 6 arqueros y casi todos los dioses; 7 zulú, catapulta, Ballista, Unicorn; 6 a 8 cañón según nivel; 6 Caravel, 7 Galleon. `choose_best_attack_mode` (:1023) elige cada vez: pegado, el cuerpo a cuerpo más fuerte; si no, uno que alcance. Los ataques encadenados rotan al terminar cada animación (`cycle_eqv_attack` :1249).
- **Línea de tiro** (`bullet_path_possible`, `OBULLETA.cpp:116`): los proyectiles rectos no atraviesan casilleros intransitables; los parabólicos (`P`) y los que involucran unidades aéreas, sí. Las unidades nunca tapan.
- **Ritmo.** El golpe cuerpo a cuerpo cae en el **último** cuadro de la animación (`OUNITAT2.cpp:790`); el disparo sale en `bullet_out_frame` (:747). Ahí se carga `remain_attack_delay`, que baja 1 por cuadro antes de todo lo demás, y la animación espera en el cuadro 1. Con D = demora, F = cuadros de la animación, B = cuadro de disparo:
  - cuerpo a cuerpo: un golpe cada **D + F − 1** cuadros (F si D = 0);
  - a distancia: un disparo cada **max(D, F − B + 1) + B − 1**.

| Comprobado **[M]** | D/F | Cuadros | | D/F (B) | Cuadros |
|---|---|---|---|---|---|
| Normando, maya | 3/5, 3/6 | 7, 8 | Normando arco | 8/6 (4) | 11 |
| Griego, vikingo | 1/6, 4/6 | 6, 9 | Persa, chino arco | 6/6 (6), 7/5 (5) | 11, 11 |
| Persa, egipcio, mogol | 3/6 | 8 | Egipcio, zulú arco | 7/8 (6), 15/8 (8) | 12, 22 |
| Chino, japonés | 2/6 | 7 | Catapulta | 30/16 (4) | 33 |
| Zulú | 3/7 | 9 | **Caravel** | 30/4 (1) | 30 |

- **El Caravel no se anima al disparar**: B = 1, así que la demora se carga con la animación en el cuadro 1 y no vuelve a arrancar (sólo corre antes del primer tiro) **[M]**. En 3D, el fogonazo tiene que dispararlo el proyectil nuevo, no el cuadro de animación. Los barcos además atacan **de costado**: el casco se pone perpendicular y el tiro sale por `attack_dir` (`OUNITAT.cpp:1161`).
- **Fuego del Spitfire**: no vuela. Queda en la posición de quien dispara y daña la zona del blanco **en cada cuadro**, 11 veces por disparo (`BulletFlame::process_idle`, `OB_FLAME.cpp:45-54`; animación de 12 cuadros **[M]**).
- **Proyectil** (`OBULLET.cpp:62`): calcula destino y duración al salir y no persigue; el daño ya va sorteado. Al llegar revisa 5x5 casilleros y daña a todo el que esté a `bullet_radius` px o menos, de entero a la mitad según distancia (`check_hit` :439, `attenuated_damage` :611). Busca a la víctima por casillero ocupado (`next`) pero mide con `cur`: quien está en marcha puede salvarse. No daña lo propio, salvo hacer explotar a una Porcupine propia (:288), ni a los reinos con el ataque no permitido (`should_attack`, abajo; :297, :341, :349), aunque estén en el medio. Dos cuadros antes avisa, y quien sabe cubrirse levanta el escudo y, si estaba quieto, **se da vuelta** hacia el tiro (`warn_target` :524).

**Quién elige blanco y cada cuánto**

| Quién | Cuándo | Regla |
|---|---|---|
| Orden | al darla | nadie a un reino con `should_attack==0` (`OUNITAAT.cpp:295-298`, `OUNITAT2.cpp:95`): se apaga solo con tregua, amistad o alianza y se prende con la guerra (`ONATIONB.cpp:1144-1151`); el jugador lo cambia con un botón (`OR_NAT.cpp:639`) y la IA lo prende antes de atacar. Además, la IA nunca a amigos ni aliados (`nation_can_attack`, `OUNITAT.cpp:923`) |
| Quieta y sin orden, si `aggressive_mode` o monstruo | cada cuadro revisa una parte de los 13x13 casilleros | la vuelta completa tarda `1 + unidades/10` cuadros, contando **todas** las del mapa (`OUNITI.cpp:625`): con 200 unidades, 21. Sólo unidades quietas o atacando, de reinos hostiles; si no hay, ayuda a un compañero; si no, fuerte, sede o fábrica de guerra |
| Camino a atacar | en cada casillero | cambia por un enemigo entre los 8 vecinos (`detect_surround_target`, `OUNITAT2.cpp:915`) |
| Golpeada | al recibir daño | responde, salvo `force_move_flag`, o si marcha sin modo agresivo; si ya peleaba sigue, y la IA cambia por un atacante pegado con menos vida (`unit_auto_guarding`, `OUNITAT.cpp:361`) |
| Su tropa | al recibir daño, día de por medio | uno ocioso ayuda (`ask_team_help_attack`, `OUNIT2.cpp:372`); en la IA y los independientes, también quien iba a asignarse o asentarse, si le quedan más de 15 de vida (:410, `unit_ai_team_help`, prendido de fábrica) |
| Atacando edificio o pueblo | cada 5 días | busca unidades a 8 casilleros (`OUNIT2.cpp:127`) |
| En defensa (modo2 17, 20, 23) | 3 anillos en 3 cuadros de cada 10 | hasta 9 casilleros; a los 43 cuadros sin blanco vuelve (`OUNITD.cpp:360`), salvo que el atacante anotado siga contra el edificio o pueblo: ahí renueva la cuenta (:396-405, :667, :976) |

**Persecución**: se decide sólo en el cuadro en que **el blanco** cambia de casillero (`OUNITAT2.cpp:538`, :633). Recalcula si al perseguidor le faltan 6 casilleros o menos, y de ahí en más sólo con ciertos valores, cada vez más espaciados (`update_attack_path_dist`, `OUNITAT.cpp:61`). Si no toca, igual anota la posición nueva (:612) y no reintenta hasta que el blanco vuelva a moverse. Abandona si el blanco se alejó más de 5 casilleros de donde estaba, cuando fue una respuesta (`OUNIT2.cpp:104`), o más de 10 a 15, la IA (`OUNITAI.cpp:257`). Un defensor de fuerte sortea en cada cuadro si vuelve mientras **el blanco** esté fuera del territorio propio, esté donde esté él (`OUNITD.cpp:520-541`). Si el blanco muere mientras camina, termina el recorrido (`unit_finish_attack_move`).

## 6. Trampas y errores

Son del original; corregir cualquiera que se ejecute cambia reglas y se decide aparte.

| Dónde | Qué pasa |
|---|---|
| `OUNITAT.cpp:457` | **Pone `unit_search_tries = 100` y no lo repone.** Pasa cuando le pegan a un defensor de fuerte y va a cambiar de blanco (:362-447). Queda para las búsquedas siguientes de cualquiera hasta que alguien pase por `abort_searching` (`OUNITM.cpp:436`, :464, :721, :756: muerto, misma orden, sin cupo, ya está ahí) o un defensor ataque un edificio (`OUNITAT2.cpp:1189`). El límite efectivo es 92. Las órdenes de grupo no lo usan: sólo se pasa en `OUNITM.cpp:787`.<br>Búsquedas de quien no está en defensa hechas con ese tope, con 7 reinos: 8.607 de 50.355 (semilla 42), 10.427 de 51.737 (7) y 7.420 de 45.826 (1234), de todos los reinos; cortadas por él, 4.088, 2.322 y 1.535 **[M]**. La IA cuenta casi todas las cortadas como fallas (`OUNITM.cpp:825` mira el cupo, no el tope): con 7 seguidas despide soldados (`OUNITAI.cpp:1273`), y si no se movió abandona la orden (`OUNITI.cpp:544`).<br>En la referencia, contando a los propios defensores: 1.625 de 24.721 (semilla 1234), 1.931 de 11.552 (777), ninguna (42) y 7.725 de 23.359 (2024) **[M]**; corregirlo debería hacer fallar `./sk probar simulacion` **[I]** |
| `OUNITAC.cpp:1055` | Variables cruzadas en el borde del mapa. Edificio en la última columna: pisa `yLoc1` y el camino no se recorta. En la última fila: pisa `xLoc2` y se recorta demasiado pronto, si viene del este. Al quedar quieta vuelve a intentar y llega igual **[I]** |
| ~~`OUNITAAC.cpp:732`~~ | ~~`assign_to_camp` escribía fuera de `moveArray` si barcos + voladores > humanos + armas~~ (corregido, T-24). Sigue siendo así: barcos y dioses reciben la orden dos veces (:757, y :764 o :767). Sólo desde el clic del jugador (`OPOWER.cpp:760`) |
| `OUNITAT.cpp:745` | Al pegarle a un pueblo pregunta por `firm_array` con el número del pueblo: `auto_defense` corre o no según exista un edificio con ese número, y si el pueblo acaba de borrarse lo usa igual |
| `OSPATH.cpp:297`, `OSPREOFF.cpp:83` | "Moviéndose y ya cerca de su casillero" resta sin valor absoluto: sólo filtra a las que van al norte o al oeste |
| `OSPATH.cpp:3186`, `OSPREOFF.cpp:766` | Mar y aire: propaga costos con la función de tierra (`propagate_down2` no se llama nunca), y al esquivar un tramo tapado avanza de a 1 en vez de 2, así que puede caer en casillero impar y rehacer el camino directo |
| `OUNITM.cpp:100-116` | Las comparaciones de modo de pueblo y de rebelde parecen cruzadas: el contador de espera se reinicia de más **[I]** |
| `OUNITAT2.cpp:1540`, `OUNITAT3.cpp:818` | Compara `action_mode` donde la versión de edificios (`OUNITAT2.cpp:1034`) usa `action_mode2`; revisa 7 de los 8 vecinos del barco (`i<9`) |
| `space_around_target`, `OUNITAT3.cpp:474` | No dice "hay lugar", sino "**cambió** lo que rodea al blanco desde la última vez" (`blocked_edge`) |
| `OUNITAT.cpp:831` | Dos `misc.random` en una misma expresión: C++ no fija cuál va primero. Otro compilador puede dar otra partida con la misma semilla **[I]**. Mirarlo antes de compilar la biblioteca con Clang o MSVC |
| `OSPREUSE.h:138` y `OSPREUSE.cpp:632` | `reuseMode` y `pathReuseStatus` tienen los nombres al revés en el encabezado; las llamadas siguen al `.cpp` |
| `seek_path.path_status` | Es el resultado de la última búsqueda **de cualquiera**; se lee desde afuera (`OUNITAAT.cpp:615`, `OUNITI.cpp:544`) tras ponerlo a mano en WAIT |
| Sin uso, no portar | El FOUND que `seek` devuelve con el cupo en 0 (`OSPATH.cpp:635`): no pasa, porque antes se exigen 32 nodos por casillero y ninguna búsqueda lo agota. El límite `unit_search_node_used<500` (`OUNITI.cpp:468`: nadie actualiza esa variable), `opposite_direction_blocked`, `FORMATION_MOVEMENT`, `result_node_distance` (con un error en `OSPATH.cpp:450`), `idle_detect_town_checking` y `_wall_checking`. `move_to_my_loc` sólo con `fix_path_blocked_by_team` apagada |

## 7. Qué se verificó y qué no

- **Medido**: `gdb -batch` con guiones en Python sobre `7kaa -demo -noif -rnd N -speed 99 -testframes M`, sin tocar el código. Para 7 reinos se puso `config.ai_nation_count = 6` en `Battle::run`. Paradas: `SeekPath::get_result` (resultado de cada búsqueda hecha), `Unit::searching` (cada pedido: quién y con qué tope; incluye los que no llegan a buscar) y `SeekPath::reset_total_node_avail`, que se ejecuta una vez por cuadro justo después de las unidades: buen lugar para leerlas todas. Leer 200 unidades en 4.000 cuadros tarda segundos si se lee la memoria en bloque; las direcciones hay que pedirlas como `&unit_array.body_buf`, porque la clase tiene tabla virtual y los desplazamientos de `DynArray` no sirven.
- **Forzado con gdb**: la orden de grupo, y dos barcos creados con `add_unit` (marcha, giro y tiro del Caravel). **Visto en el juego**: reclutar, seleccionar 9, mover y asignar al pueblo.
- **Leído, no ejecutado**: construir y asentar por orden del jugador, puntos de paso, red, embarque y desembarco, poderes de los dioses, defensa de guaridas (modo2 22 a 24, no apareció), y los errores de la sección 6 que no llevan **[M]**.
- **Sin revisar**: `attack_wall` y su proceso, la versión grupal de pueblo y muralla (`OUNITAAT.cpp:933`, :1181), `burn`, el detalle de `OSPRESMO.cpp`, las tablas de `OUNITATB.cpp`, las rutas de caravanas y barcos comerciantes (`OU_CARA.cpp`, `OU_MARIT.cpp`) y `OREBEL.cpp`.
- **Sin medir**: aire (sólo 11 búsquedas), barcos fuera del caso forzado, y cuánto cambia una partida si se corrige el tope de 100 nodos.
