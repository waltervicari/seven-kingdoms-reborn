# 01 · Núcleo de la simulación

Rutas relativas a `juego/`. Base **2.15.7**; líneas verificadas contra el commit `03433b1`. **[C]** = comprobado (leído en el código, o medido el 2026-12-24 con GCC en Linux x86-64). **[I]** = inferido, sin probar. **[A]** = medido en la 2.15.6 y no repetido, aunque el código implicado no cambió.

## 1. Lo que hay que saber primero

1. **[C] El juego ya corre sin ventana, sin audio y sin `DISPLAY`**: `7kaa -demo -noif -rnd 1 -speed 99` simula una partida completa de IA contra IA (64.813 pasos, casi 18 años de juego) en 1,4 s y sale solo con código 0 cuando alguien gana. Son de 24.000 a 48.000 pasos/s contra 12 de la velocidad normal.
2. **[C] Es determinista**: misma semilla, mismo estado en cada paso. Dibujar, mover la cámara, seleccionar, abrir reportes o cambiar de idioma no lo altera (sección 5).
3. **[C] Las reglas no llaman a la interfaz** (G-02, 2026-12-24): lo que tienen que contar lo anotan en una cola de eventos (`include/SimEvent.h`), y la interfaz 2D (`src/SimView.cpp`) la vacía después de cada paso y de cada orden. `./sk probar frontera` falla si una regla vuelve a usar la pantalla o el sonido. Desde G-12, tampoco crear, cargar ni guardar una partida: lo que tiene que pasar en el momento va por `include/SimFront.h`. Y desde G-27 tampoco arrancar: **la simulación se enlaza sin los archivos de pantalla, sin SDL y sin OpenAL**, y así la usa Godot. Cómo se usan, en la sección 7.
4. **[C] El tamaño de los sprites es parte de las reglas**: los proyectiles calculan destino y duración con el ancho y desplazamiento del bitmap (`src/OBULLET.cpp:97-118`, `src/OB_HOMIN.cpp:76-84,151,180`). Reemplazar gráficos sin conservar esos números cambia los combates.
5. **[C] Una compilación con `DEBUG` da otra partida** (`src/OSPRITEA.cpp:358-361` suma `restart_recno` a la semilla; medido: difiere en las 6 semillas probadas). Nunca comparar DEBUG contra release.

## 2. Arranque y banderas

`main` (`src/AM.cpp:195`): `sys.set_game_dir()` → `locale_res.init()` → `sys.set_config_dir()` → `CONFIG.DAT` → `config.txt` (`ConfigAdv`) → `cmd_line.init()` → `sys.init()` (`src/OSYS.cpp:143`) → `switch(startup_mode)`. Casi todos los objetos del juego son **globales**: los de las reglas están en `src/GameObjects.cpp`, y los de la pantalla, el sonido, el mouse y la red, en `src/AM.cpp` (G-27). No hay contexto ni instancia de partida.

- `Sys::chdir_to_game_dir()` (`src/SysGame.cpp:212`) hace `chdir` a la carpeta de datos (`SKDATA`). **Toda ruta relativa que abra el juego cae dentro de `data/`**: usar siempre `sys.dir_config` (`SKCONFIG`) para escribir. Si no hay carpeta de configuración, vale `/dev/null/` (`NO_CONFIG_DIR`): ahí nada se puede crear, y el que escribe tiene que aceptar el error sin cerrar el juego (T-32) [J].
- Datos de una partida: `game.init()` / `game.deinit()` (`src/OGAME.cpp`), generación en `Battle::create()` (`src/OBATTLE.cpp`), bucle en `Sys::run()` → `Sys::main_loop()`. Ninguna de esas tres usa la pantalla (G-12): `Battle::run()` es lo mismo para el 2D, con la cámara, la música y el bucle. Lo que hace falta antes del primer paso está en `Sys::begin_loop()`: lo usan `main_loop` y el puente con Godot (08, sección 3).
- **El arranque son dos** (G-27). `Sys::init_data()` (`src/SysGame.cpp`) prepara lo que no cambia entre partidas y no necesita pantalla: búsqueda de caminos, lista de juegos de datos, textos de `HELP.RES`, salón de la fama y lista de partidas. `Sys::init()` (`src/OSYS.cpp`) es el del 2D: video, sonido, letras, mouse e imágenes, y en el medio `init_data()`. Quien no tiene pantalla llama sólo al primero, después de `set_game_dir()`, `locale_res.init()`, `set_config_dir()`, `config.init()` y `config_adv.init()`: ver `arrancar_sistema` en `frente3d/puente/sim/sim.cpp`.

| Bandera (`src/CmdLine.cpp`) | Efecto |
|---|---|
| `-demo` | Partida sólo de IA, `player_recno==0`, mapa descubierto. IA = `config.ai_nation_count + 1` (3 por defecto) |
| `-noif` | Sin video ni audio. **Sólo vale si va después de `-demo`, `-newgame`, `-testload` o `-testreplay`**; antes, se ignora en silencio |
| `-rnd N` | Semilla. 0 u omitida = hora del sistema (`Info::init_random_seed`, `src/OINFOSIM.cpp`). La usan `-demo` y `-newgame` |
| `-newgame` | Partida de un jugador directa, con la configuración guardada. Agregada por este proyecto |
| `-testframes N`, `-testreport F` | Salir tras N pasos y volcar el estado cada 100 (`src/AutoTest.cpp`). Agregadas por este proyecto. `F` con ruta absoluta, por el `chdir` de arriba |
| `-teststate F`, `-testinterval N` | Volcar cada N pasos (10) una suma por cada parte del estado (`src/StateHash.cpp`): sección 9 |
| `-testgame D:R` | Dificultad (0 a 4) y cantidad de reinos, contando el de la persona, para `-demo` y `-newgame` |
| `-handover CARPETA` | Lo abre el 3D con «Vista clásica»: sigue la partida de esa carpeta y, al cerrarse por donde sea, la deja ahí, salvo que haya terminado o te hayas retirado; si no la puede guardar, no se cierra (`HandOver.h`, sección 8) |
| `-testsave N:F`, `-testload F` | Guardar después del paso N en la carpeta de configuración, y seguir directo una partida de esa carpeta |
| `-checkload F` | Sólo probar si esa partida (ruta entera) se puede cargar, sin pantalla ni sonido y sin escribir nada: sale con 0, o con 3 si no. El juego se llama a sí mismo con esto antes de cargar una (`src/LoadCheck.cpp`, sólo en Linux) |
| `-testreplay` | Ver la grabación `NONAME.RPL` de la carpeta de configuración, como la tecla R del menú, y salir al terminar |
| `-speed N` | 0 = pausa, 99 = sin límite (`src/OSYS.cpp:1346`). No en multijugador |
| `-noaudio`, `-win`, `-name`, `-host`, `-join` | Audio, ventana, multijugador |

`CONFIG.DAT` y `config.txt` cambian la partida: para comparar, partir siempre de un `SKCONFIG` vacío. `Info::init_random_seed` se llama **después** de `game.init()` en el demo (`src/AM.cpp:281-284`).
Una lección, un escenario y una partida guardada traen su propio `Config` y lo pisan entero (`Config::read_file`, menos sonido, música y ayuda). Al terminar una lección o un escenario vuelve el del jugador, con las preferencias que haya cambiado en Opciones (`Config::restore_player_config`); después de una partida guardada queda el de la partida [J].

`config.txt` [C, medido]: acepta comentarios con `#` **sólo al principio del renglón** (con o sin espacios antes). Un renglón con `opción = 1 # nota`, con un `;` o con una opción desconocida se saltea, los demás se aplican, y un cuadro dice qué renglones fallaron (`ConfigAdv::load`, T-05). Todo error sale también por la salida de errores; sin pantalla sale sólo por ahí. Las opciones que tocan reglas están en el documento 04, sección 3.

## 3. Bucle y paso de juego

`Sys::main_loop` (`src/OSYS.cpp:620`), por vuelta: `yield()` (eventos SDL, audio, red) → `detect()` (clics y teclas) → `sim_view.process()` → `game.show_game_end()` → `se_ctrl.flush()` → ¿toca paso? (`should_next_frame()`, o `is_mp_sync()` en red, y otra vez `sim_view.process()`) → `process()` (727) → `sim_view.process()` → `game.show_game_end()` → `disp_frame()`, salvo con `-noif` → si no hubo paso, redibuja si hace falta (778) → `auto_save()`.

- Ritmo: `next_frame_time = ahora + 1000/frame_speed` (1373). Sin recuperación de atrasos. La velocidad inicial sale de dos opciones de `config.txt`: `game_new_default_frame_speed` (12) en partida nueva (`src/OBATTLE.cpp:212`), y `game_load_default_frame_speed` (9) en escenarios (`src/OGAMSCEN.cpp:222`), tutoriales (`src/OTUTOR.cpp:429`) y al cargar desde el menú (`src/OGAMMAIN.cpp:628`, `src/OGAMEMP.cpp:983`). Al cargar **dentro** de una partida vuelve la velocidad con la que se guardó [C, medido]; si se guardó en pausa, la opción es la velocidad al reanudar (`src/OSYS.cpp:2635`) [C, leído]. Leer `config.frame_speed`, no fijar 12.
- **Un día son 10 pasos** [C, medido]: `if( ++day_frame_count >= FRAMES_PER_DAY )` (`src/SysGame.cpp:486`) con `FRAMES_PER_DAY 10` (`include/OSYS.h:36`). Coincide con el ciclo de los objetos (04, sección 2). A 12 pasos/s, un año son 5 minutos.
- **`Sys::process()` (`src/SysGame.cpp`) es el paso puro** desde G-01: no llama a `disp_frame()`, no espera a la persona y no sondea eventos, red ni sonido; desde G-02 tampoco dibuja ni hace sonar nada: anota eventos (sección 7). Conserva el nombre porque lo envuelven las sondas de `pruebas/`.

Orden dentro de `process()` (es parte de las reglas, no reordenar): unidades → edificios → pueblos → naciones/IA → proyectiles → mundo → tornados → nieve → rocas → tierra → efectos → puntos de guerra → edificios muriendo → si cambió el día: `info`, `world`, sitios, rebeldes, espías, velocidad por clima, materias primas, diplomacia, regiones.

`UnitArray`, `FirmArray`, `SpriteArray` y `TornadoArray` llamaban `sys.yield()` en medio del paso; G-01 los sacó. Los mensajes de red entran al empezar cada vuelta y en `is_mp_sync()`: dos partidas en red local con órdenes de los dos lados siguieron iguales 14.180 pasos (azar, mapa, tecnologías, proyectiles y búsqueda de caminos) [C]. Con G-02 se repitió: 36.520 pasos, con las sumas de todos los objetos iguales en las 366 muestras. Ningún camino del paso llega ya a `Sys::yield()`: quedaba `set_view_mode`, cuando caía el reino que se miraba en un reporte.

## 4. Azar

`Misc::random` (`src/OMISC.cpp:1109`): congruencial de 32 bits (`0x015a4e35 * s + 1`), semilla en `misc.random_seed`. Hay 238 sitios de uso dentro de la simulación, en 115 funciones.

- `misc2` es un segundo generador para lo que no debe tocar la partida; 2 usos (`src/OSYS2.cpp:232` y `Info::process_viewing_spy`, éste comentado).
- Fuego, rocas, nieve y sonido tienen semilla propia (`Flame::random`, `Rock::random`, `SnowLayer::random`, `SERes::random`).
- `lock_seed()` alrededor del dibujo **no protege nada en release**: la verificación es `err_when(is_seed_locked())` (1097, 1117, 1143) y `err_when` está vacío sin `DEBUG` (`include/OERROR.h:63`).
- **Regla para código nuevo de las reglas**: nunca dos números al azar en la misma cuenta ni en los argumentos de la misma llamada, tampoco a través de funciones. C++ no dice cuál va primero, y otro compilador da otra partida (R-09). `python3 herramientas/vigilar.py seguidas` lista los que hay.
- **Regla para código nuevo de dibujo o interfaz**: nunca `misc.random`; usar un generador propio.

Tiempo real que entra en la partida: raza del jugador si `race_id==0` (`random_race_time`, `src/OBATTLE.cpp:1009`), semilla por defecto, y `info.total_play_time` en el guardado (`src/OGFILE.cpp:354`, por eso dos `.SAV` iguales no lo son byte a byte). El resto de `get_time()` en código de simulación es perfilado bajo `DEBUG`.

## 5. Determinismo medido

Método: `-testreport`, que cada 100 pasos anota semilla, hash de los CRC de todos los objetos (`crc_store`) y conteos; se comparan todos los renglones. La semilla cambia ante cualquier diferencia que llegue a consumir azar. Para cargar y guardar se llamó a `game_file` desde gdb, no por el menú.

| Comparación | Resultado |
|---|---|
| Misma semilla, 3 corridas de una partida completa (54.322 pasos) | Igual |
| Memoria sin inicializar perturbada (`MALLOC_PERTURB_` 0, 90, 165 y 255), 20.000 pasos | Igual |
| `-noif` contra ventana en Xvfb, 20.000 pasos | Igual |
| Cámara saltando cada 7 pasos + rotación de los reportes, 15.000 pasos | Igual |
| Seleccionar unidades mientras corre | Igual [A] |
| Idioma `en`/`es`/`de`/`ru`/`fr` con ventana, `-newgame`, semilla 31337, 9.000 pasos | Igual |
| x87 con `-O1` (el de `./sk`) contra SSE2 con `-O2`: 4 partidas completas y las 4 semillas de referencia | Igual |
| Lo mismo con 7 reinos, dificultades 2 a 4, 6 semillas × 60.000 pasos (hasta 359 unidades) | Igual |
| Guardar en medio de la partida, 50.000 pasos | No altera la partida |
| Cargar el mismo guardado dos veces, 44.000 pasos | Igual entre sí |
| Cargar contra seguir sin cortar, 7 partidas | **Casi**: 5 iguales, 2 se separan (sección 8) |

**La segunda partida del mismo proceso no arranca limpia** [C, medido con la biblioteca de G-04: en 6 de 6 semillas, repetir la partida sin cerrar el proceso dio otra]. Cargar no tiene el problema; una partida nueva, sí. `Game::init()` no repone `unit_array.restart_recno` (qué unidad se procesa primero), `seek_path.total_node_avail` (cupo de caminos), `site_array.scroll_count` y `gold_coin_count`, `magic_weather`, `weather.quake_x/y` ni `info.random_seed`, que decide la fecha de los terremotos. El menú del juego 2D pasa por las mismas funciones [I]: la misma semilla puede dar otra partida si antes se jugó otra, y en red dos PC podrían desfasarse si sólo una venía de jugar. El puente los repone (`olvidar_la_anterior`, `frente3d/puente/sim/sim.cpp`); arreglarlo en el 2D cambia lo que hoy pasa: se decide aparte.

**Sobre el idioma**: con `-noif` no se traduce nada (0 llamadas a `gettext` en 10.000 pasos, contadas con gdb; `strace` muestra que `7kaa.mo` ni se abre). **Toda prueba automática de idioma va con dibujo y verifica que el `.mo` se abrió**; si no, pasa siempre.

**Sobre x87**: `configure.ac:50` lo impone y `configure.ac:175` desactiva el multijugador sin él. Las reglas del proyecto prohíben tocar esas banderas, y esta medición no las deroga: es un dato para decidir si algún día se quiere ARM o SSE2. Alcance real: 14 partidas de IA contra IA, un solo compilador (GCC), sin órdenes humanas ni red; no se probó Clang ni ARM. x87 guarda más precisión en expresiones compuestas, así que "no apareció diferencia" no es "no puede haberla". Donde los documentos 07 y 08 digan que sacar esas banderas cambia la simulación, es inferencia, no medición. Mientras no se decida, se conservan.

`-ffast-math`, `-Ofast` y contracción FMA: no usarlas en la simulación [I].

## 6. CRC, comandos y replays

**CRC** (`src/OMP_CRC.cpp`, `src/OCRC_STO.cpp`): `CrcStore::record_all()` recorre naciones, unidades, edificios, pueblos, proyectiles, rebeldes, espías y mensajes. Límites como oráculo:
- `CRC_TYPE` es de **8 bits** (`include/CRC.h:29`): `frame_check_num` deja pasar 1 de cada 256 diferencias. Para pruebas, hashear los vectores completos (`crc_store.units.queue_buf`, etc.), no ese byte.
- **No cubre** el mapa, clima, sitios, tornados, efectos, noticias ni tecnologías. Para pruebas está `StateHash` (sección 9), que cubre todo menos los efectos.
- `cur_frame` y `cur_dir` están en `SpriteCrc`: la animación es estado de simulación.
- El juego sólo lo usa en red o replay (`src/OSYS.cpp:746`), cada `retardo+3` pasos. Un desfase **no avisa** en release: apaga la verificación y el autoguardado de red (`src/OREMOTEM.cpp:509,2949`, `src/OSYS.cpp:906`).

**Comandos**: 117 mensajes `MSG_*` en `include/OREMOTE.h`, aplicados por `RemoteMsg::*` (`src/OREMOTEM.cpp`). El patrón en cada orden es:
```cpp
if( !remoteAction && remote.is_enable() ) { remote.new_send_queue_msg(MSG_...); return; }  // 54 sitios
// si no: ejecutar ya mismo
```
- `COMMAND_PLAYER/REMOTE/AI/AUTO` en `include/GAMEDEF.h:89`. Hay 133 líneas con `new_send_queue_msg` en 37 archivos.
- En red, las órdenes se aplican en `Remote::process_receive_queue()` (`src/OREMOTE2.cpp:365`), ordenadas por nación. **En un jugador se aplican en el acto, desde `detect()`, fuera de `process()`**: no quedan grabadas.
- `validate_selected_unit_array` descarta en silencio unidades ajenas o invisibles (p. ej. el rey dentro de su fuerte).

**Por dónde entran las órdenes del frente 3D** [C, G-13]: por estos mismos mensajes. Nadie de afuera toca un objeto.
1. `ordenar()` (`frente3d/puente/sim/ordenes.cpp`) revisa la orden con las reglas que usa el panel del 2D y la pone en una cola: tipo, hasta cinco números y una lista de `recno`.
2. Al empezar `paso()`, antes de `Sys::process()` —el punto donde el 2D ya atendió los clics—, la cola se vacía de a una: se revisa otra vez, porque la anterior pudo cambiar algo, se llama a la función del juego con `remote.connectivity_mode` prendido un instante, y así ella misma escribe el `MSG_*` en `send_queue[0]` en vez de ejecutar; los que arma la pantalla (`O*IF.cpp`) se arman ahí. Después, con la red apagada, `RemoteMsg::process_msg()` por cada uno, con `remote.nation_processing = player_recno`, como `process_receive_queue()`.
3. Revisar es obligatorio, no un lujo: los manejadores confían en el que manda. `spy_*`, `firm_bribe` y `reply_talk_msg` no miran de quién es; `unit_dismount` y `market_scrap` no miran tipo ni índice, y sus `err_when` no existen en nuestro build. El reino es siempre el del jugador: no es un parámetro.
4. Sólo dos cosas no tienen mensaje y llaman a la regla desde la cola: retirarse (`Game::game_end`) y sacar al espía que repara un edificio ajeno.

La acción del 2D, la función y el mensaje de cada orden se ven en `frente3d/puente/sim/`. **El camino del mensaje y el directo dan la misma partida** [J]: unas sesenta partidas jugadas en el 2D con clics y teclas, repetidas por el puente, iguales en cada paso. Lo vigila `./sk probar puente` con cinco, que entre todas dan las 81 órdenes (`pruebas/eventos/todas.cpp`), y con 346 pedidos que se tienen que rechazar, cada uno con su motivo (`pruebas/puente/prohibidas.txt`).

**Grabaciones**: `grabacion()` devuelve en texto qué partida es y un renglón por orden, con el cuadro y el azar de ese momento; se repite con la opción `ordenes`. Si la partida dejó de ser la misma (otro `config.txt`, otra versión), el azar no coincide y se avisa en qué cuadro. Las opciones de `config.txt` no van adentro. Seguir después del final también queda anotado; si al repetirla no hubo ese final, se descarta y se avisa.

**El puente no depende de ningún archivo de pantalla** (G-27) [C]. `lib7ksim.so` necesita sólo `libenet` (la red del juego, que las órdenes usan para armar sus mensajes) y las de C++. Cómo está hecho, en la sección 7.

**Replays** (`src/ReplayFile.cpp`): cabecera `7KRP` + versión + suma de `config_adv` + semilla + `Config` + jugadores, y luego por paso `<uint16 largo><cola>`. Sólo se graban en multijugador (`src/OGAMEMP.cpp:4209`, `NONAME.RPL`) y se ven con la tecla `r` del menú principal (`src/OGAMMAIN.cpp:264` → `Battle::run_replay`, `src/OBATTLE.cpp:670`). Al terminar el archivo sale con `signal_exit_flag=2`. La cámara arranca en el pueblo de la primera persona (T-39). `./sk probar repeticion` ve las tres de `pruebas/repeticion/`: una con 40 órdenes de 12 clases, otra que copia rutas de caravanas y barcos, y otra que toca paradas recién vendidas; `grabar.py`, ahí mismo, las rehace. **Una orden que al cumplirse manda otros mensajes** (copiar una ruta con cargas elegidas) no los puede cumplir también al repetir: ya están grabados. En red los manda cada PC y vale sólo el del dueño (`validate_selected_unit_array`); al repetir, `remote.is_replay()` los saltea (T-45). **Y un control que descarta una orden vieja no puede depender de `remote.is_enable()`**, que al repetir es falso (T-47). Si la versión o los ajustes de reglas de `config.txt` no son los mismos, el juego avisa y espera 10 segundos antes de seguir [M].
- **Con una partida real de dos jugadores** [J, T-34]: la graban los dos, sin configurar nada (`remote_compare_*` vienen prendidas), y cada partida en red pisa la anterior. Reproducida entera desde el menú, con órdenes de los dos y 5 reinos de la computadora, da la misma semilla en los 181 registros de `-teststate` (9.000 cuadros), igual que sitios, tecnologías, caminos y regiones; sólo cambian las partes que dependen de quién mira, que también difieren entre los dos jugadores.
- La configuración del archivo rige sólo mientras se la ve (`Config::keep_player_config`, como al cargar una partida), y no se puede cargar una partida en el medio.
- **La suma de `config_adv` no cubre 9 opciones que cambian reglas** [C, leído]: `monster_alternate_attack_curve`, `monster_attack_divisor`, `nation_ai_unite_min_relation_level`, `nation_start_god_level`, `nation_start_tech_inc_all_level`, `race_random_list`, `town_ai_emerge_nation_pop_limit`, `town_ai_emerge_town_pop_limit` y `town_loyalty_qol` (`src/ConfigAdv.cpp:437-557`). El replay no las guarda: visto con otros valores en `config.txt`, se desfasa sin aviso. En red el anfitrión las manda (`MpStructConfig`, `src/OGAMEMP.cpp:214`), menos las dos `nation_start_*`, que tampoco se comparan.
- [A] Con un replay sintético (1 humano + órdenes) y una llamada a `run_replay()` desde el modo demo, la reproducción sin ventana anda y se repite igual (20.000 pasos).
- Las partidas de un jugador las graba el puente, en su propio formato (arriba). El juego 2D no: `pruebas/eventos/ordenes.cpp` lo hace desde afuera, para comparar.

## 7. Cómo separar la simulación en una biblioteca

### La cola de eventos

Una regla que quiere que algo se vea o se oiga llama a `sim_events` (`include/SimEvent.h`), nunca a la pantalla:

| Evento | Llamada | Qué hace el 2D (`src/SimView.cpp`) |
|---|---|---|
| Le pasó algo a un objeto | `object(SIM_FIRM, recno, cambio)` | Si es el elegido, refresca el panel. `SIM_UPDATED`: sólo los valores. `SIM_CHANGED`: lo vuelve a pintar y conserva el submenú abierto. `SIM_RENEWED`: vuelve al menú principal del panel. `SIM_DELETED`: lo suelta. Los demás cambios (escondido, llegó, trabajadores, soborno, asesinato, gente que deja la posada) están explicados en el encabezado |
| Sonido | `sound`, `far_sound`, `ambient_sound`, `notice_sound` | Calcula distancia y volumen, y busca en la tabla si esa acción suena en ese cuadro |
| Elegir lo que salió | `select_none` y `select_unit`; `select_only` | Cambia la selección. La regla sólo dice quién salió por orden del jugador |
| Cambió el suelo, el territorio o lo explorado | `ground_changed`, `power_changed`, `explored` | Pide redibujar, si está a la vista |
| Volver al mapa | `view_normal`, y `SIM_NATION` borrado | Cierra el reporte |
| Avisos de red | `packet_time`, `packet_resent` | Los escribe arriba del mapa |

- **Quien la vacía llama a `sim_events.store_result()` con cada evento**: anota dos datos del panel que se guardan con la partida aunque nadie mire, el trabajador resaltado de cada edificio y el resultado del último soborno. Lo hacen el 2D y el puente.
- **No es parte de la partida**: no se guarda, no entra en las sumas, no usa azar, y no reserva memoria por evento. Si nadie la vacía o se llena (4.096; el paso que más juntó tuvo 311, con 423 unidades), los eventos se pierden y la partida sigue igual. Los sonidos dejan 512 lugares para lo demás.
- **Quién la vacía**: `SimView::process()`, desde `main_loop` (después de `detect()`, de las órdenes de la red y del paso), desde `detect_view()` después de cada panel, y al entrar a `Info::disp()` y `Info::update()`. Primero procesa todos los eventos y recién después dibuja una vez: el objeto de un evento puede no existir más, y su `recno` ser ya de otro. También corre con `-noif`, sin dibujar, porque lo elegido y el resultado del último soborno se guardan en la partida y entran en las sumas de control. El puente de Godot tiene la suya, `vaciar_cola` (`frente3d/puente/sim/sim.cpp`): ahí nunca hay nada elegido.
- **Código de interfaz nuevo**: después de llamar a una regla y antes de leer `selected_recno` o de dibujar una parte del panel, llamá a `sim_view.process()`. `info.disp()` ya lo hace solo.
- **Error fatal**: `Error` escribe en la salida de errores y llama a la función que puso `main()` con `set_report_handler`.

### Mientras se crea, carga o guarda una partida: SimFront

Ahí la cola no sirve: la barra de avance hay que dibujarla mientras se genera el mapa, y nadie la vacía. Quien muestra la partida deriva una clase de `SimFront` (`include/SimFront.h`) y la pone en `sim_front` antes de la primera partida (antes de elegir el idioma y de leer `config.txt`, si le importan); el juego la llama en el momento. El 2D es `SimView` (`src/SimViewGame.cpp`), y el puente sólo contesta `map_heights`. Sin nadie, no pasa nada y la partida es la misma.

| Aviso | Cuándo | Qué hace el 2D |
|---|---|---|
| `game_init_begin`, `game_init_end` | Al empezar y terminar `Game::init` | Corta la música y pone el cursor de espera; al final carga lo que es sólo de la pantalla (imágenes del terreno, máscara de lo no explorado, tabla de sonidos) y pone en cero la selección, la cámara y el clima dibujado. El juego de datos (`game_set`) sigue abierto |
| `game_deinit_begin`, `game_deinit_end` | Lo mismo con `Game::deinit` | Apaga el mouse, corta los sonidos, libera eso |
| `create_progress` | 15 veces en `World::generate_map`, y una por cada pueblo o guarida que se agrega en `Battle::create_pregame_object` | La barra de avance |
| `map_heights` | Cuando el generador terminó las alturas | Nada. El puente las copia: el juego las tira |
| `map_ready` | Cuando `world.loc_matrix` es otra: al generar y al cargar | `World::assign_map()`: los dos mapas de la pantalla apuntan a ella |
| `load_begin`, `load_end` | Al cargar | Cursor, y `power.win_opened = 1`, que deja afuera al mouse mientras se sondea |
| `file_progress` | Antes de cada parte del archivo, al leer y al escribir | `sys.yield()` y mostrar el cursor. En red, `yield()` también atiende mensajes |
| `store_view`, `restore_view` | Antes de escribir el archivo y después de leerlo entero | Llena `saved_view`, o deja la pantalla como dice (sección 8) |
| `language_changed` | Al elegir un idioma, si las letras son otras | Vuelve a cargar las letras |
| `bind_key` | Por cada tecla de `config.txt` | La asigna, o dice que no existe |
| `view_center`, `wav_volume` | Al elegir qué suena (`SERes`, `DsVolume`): no lo piden las reglas | El casillero del medio de la pantalla, y el volumen de los efectos |
| `palette`, `label_cut` | Al escribir un texto en una imagen en memoria (`LabelText`): tampoco lo piden las reglas | Los colores que están puestos, y anotar que no entró |
| `text_hash` | En cada registro de `-testreport` | Suma los píxeles de una palabra. Sin nadie, 0 |

- **Contrato:** nunca cambia la partida ni usa `misc.random()`.
- **Un frente nuevo** que quiera cargar algo propio de cada partida lo hace en `game_init_end`; si además guarda, en `store_view()` pone por lo menos `saved_view.cur_x_loc` y `cur_y_loc`: si no, la partida abre en el 2D mirando la esquina del mapa [J].
- `Game::init`, `Battle::create`, `Sys::begin_loop`, `GameFile::load_game` y `save_game` son las entradas para quien tiene su propio bucle: ver `armar_partida` en `frente3d/puente/sim/sim.cpp`.

**Lo que las reglas todavía leen de la interfaz** [C, lo lista `python3 herramientas/frontera.py --lista`]. Es una lista cerrada; agregar algo hace fallar la prueba:
- *Cambia la partida, a propósito*: cerrar un reporte secreto puede dejar expuesto al espía (`Info::end_viewing_spy`, con el azar `misc2`). También pasa en medio del paso si cae el reino mirado o el espía se muda, y ahí hay que hacerlo en el acto: `spy_array.next_day()` corre después en el mismo paso y ya lo ve. En red viaja como orden (`MSG_SPY_EXPOSED`). Si el pueblo ajeno se llevó al espía a entrenar, muere ahí: `Unit::deinit` se lo avisa al pueblo, que antes de T-36 seguía entrenando a nadie y el juego se caía.
- *Cambia la partida si se usa mal*: `UnitArray::assign`, `settle` y `return_camp`, sin lista de unidades, usan las marcadas en pantalla. Sólo los llama así la interfaz; la red y la IA mandan la lista. Se va con el paso 5 de abajo.
- *No la cambia*: los puntajes miran qué reino se está viendo sólo para el reporte y la lámina final; al crear un reino se elige cuál se mira; y tres campos del panel viven en el objeto (`selected_flag`, `selected_worker_id`, y `menu_mode` y `selected_unit_id` del barco), se guardan con la partida y nacen con su valor. Lo mismo lo que está en objetos de las reglas y se escribe y se lee tal cual con el archivo: qué está elegido en cada lista, los menús y resultados del panel de edificios, `Town::if_town_recno`, `sys.view_mode`, y qué renglón se mira en cada reporte (`info.browse_*`), que nace en `Info::init`.
- *Ya no se lee*: `World::restore_power` recalculaba el territorio sólo si estaba prendida la marca de redibujar el minimapa, que con `-noif` no se apaga nunca. Medido: en 5.357 llamadas de 24 partidas de 60.000 pasos siempre la prendía la propia función. Ahora recalcula siempre, que es lo que hacían las partidas de referencia.

### Cómo se comprueba

- `./sk probar frontera` (`herramientas/frontera.py`): compila aparte sin optimizar, arma el grafo de llamadas y sigue todo lo que alcanzan `Sys::process()`, los métodos virtuales que no son de pantalla, `RemoteMsg::*`, y crear, cargar y guardar una partida (`PARTIDA`). Desde G-27 sigue también el arranque sin pantalla. Falla si algo de eso llama a la pantalla o al sonido, usa sus objetos globales, lee o escribe qué está elegido, la vista o los menús, o está definido en un archivo de pantalla; si el paso puede llegar a `Sys::yield()`; y si las reglas no enlazan sin esos archivos, sin SDL y sin OpenAL (sólo se descuentan los métodos virtuales de dibujo, que pide la tabla de cada clase, y lo que se le pide al sistema). La primera vez en una copia tarda un minuto; después, 1 s. No ve los campos leídos a través de un puntero que no estén en su lista de nombres (`ESTADO`). Tampoco sigue las llamadas a `sim_front`: ésas son las permitidas. No mira lo que un escenario o una lección hacen además de cargar su archivo.
- `./sk probar eventos` (`pruebas/eventos/sonda.cpp`): una mano que hace siempre lo mismo elige cosas, toca botones y da órdenes, con el tiempo y los sonidos fijos. Con `--contra CARPETA`, otra copia del repo ya compilada, juega lo mismo en las dos y compara en cada vuelta lo elegido, los píxeles del panel, el minimapa, la barra y el mapa, y cada sonido con su volumen. Entre dos corridas del mismo juego da 0 diferencias. **Sirve para cualquier cambio que no deba notarse en pantalla.**

### La biblioteca sin pantalla

`lib7ksim.so` (`frente3d/puente/Makefile`) se arma con los archivos de `juego/src` menos los de `PANTALLA` y `DEL_SISTEMA`, dos listas de `frontera.py`. Los de `DEL_FRENTE_3D` no los puede llamar una regla pero sí van, porque los usa el puente y no tocan la pantalla ni el audio: `OSE`, `OSERES` y `OVOLUME` eligen qué suena y cuán fuerte, y `LabelText`, `ArtLabel` e `IconInitial` escriben en una imagen en memoria la inicial que llevan algunos íconos. Lo que hay que saber:
- **Los objetos globales** de las reglas están en `GameObjects.cpp`, que va justo antes de `AM.cpp` en `Makefile.am` porque se construyen en el orden en que se enlazan. Un objeto nuevo de las reglas va ahí; uno de la pantalla, en `AM.cpp`. Los dos mapas de la pantalla (`world.map_matrix` y `zoom_matrix`) los crea `Sys::init_objects()`: en la biblioteca valen `NULL`.
- **Lo que se le pide al sistema** (reloj, carpeta de la persona, idioma, cartel de error) está junto en `SysSDL.cpp`. La biblioteca trae los suyos, sin SDL, en `sim/aislar.cpp`.
- **En los archivos de reglas todavía hay funciones de dibujo sueltas** (abajo). Cada función va en su sección y `--gc-sections` saca las que nadie llama, con todo lo que pedían.
- **Los métodos virtuales de dibujo** los nombra la tabla de cada clase aunque nadie los llame: tienen un cuerpo que da error en `sim/sin_pantalla.cpp`. Si `juego/` suma uno, el enlace falla con su nombre y hay que agregarlo ahí.
- **Si una regla o el puente usan la pantalla o SDL, el enlace falla** (`--no-undefined`) y dice qué función es y desde dónde. Lo que falta se muda a un archivo de reglas, o se pide por la cola o por `SimFront`. `./sk probar puente` falla además si aparece cualquier biblioteca que no sea `libenet` o las de C++.
- Los encabezados `OVGA.h` y `OVGABUF.h` siguen incluyendo el de SDL, y `OFILE.cpp` y `OGF_REC.cpp` usan sus macros de orden de bytes: para compilar hace falta `libsdl2-dev`; para correr, no.

Además de las llamadas:
- **`player_recno`**: las reglas lo leen en más de 100 lugares para decidir avisos, sonidos, lo explorado y `config.fast_build`. No es estado de la pantalla y se queda.
- **Reglas dentro de archivos de interfaz**: ninguna que use el paso o una orden, desde G-02. Se mudaron a `OTownRecruit.cpp` (reclutar, entrenar, colas), `OFIRMSPY.cpp` (soborno y captura con espías), `OINFOSIM.cpp` (semilla, calendario, espía mirando y los puntajes de los reinos, de los que dependen dos condiciones de victoria), `OU_MARIT.cpp` y `OU_MARI.cpp` (paradas y descarga), `OUNIT.cpp` (`can_resign`, `is_shealth`) y `OREMOTEM.cpp` (`mp_broadcast_setting`). Las que sólo usaban los paneles y el puente, en G-12 (sección 6). `OTOWNIND.cpp` y `OUNITIND.cpp` no son interfaz: "IND" es *independent*.
- **Pantalla dentro de archivos de reglas**: los paneles y el dibujo de los edificios, la caravana, los barcos y los dioses están en `OF_*IF` y `OU_*IF`, el menú de secretos del espía en `OSPYAIF`, `Sprite::draw` en `OSPRIDRW.cpp` y los proyectiles en `OBULLDRW.cpp`. Siguen juntos:
  - Con funciones de dibujo que no son virtuales: el enlazador las descarta con `--gc-sections`, sin separarlas: `OTOWNA`, `OFIRMA`, `OUNITA` y `OTORNADO` (puntos y marco del minimapa), `OFIRMDIE`, `OROCK`, `OSITE`, `OWARPT`, `OEXPMASK`, `ONATIONA`, `ONATIONB`, `OSPYA`, `ONEWS`, `OTALKRES`, `OWORLD`, `OMATRIX`, y los `*RES` de cerros, plantas, rocas, nieve y edificios.
- **Métodos virtuales de pantalla en las clases del juego**: `draw`, `put_info`, `detect_info`, `disp_info` y otros siete (`VIRTUALES` en `frontera.py`). La tabla virtual obliga a enlazarlos aunque la simulación no los llame.
- **Dibujar escribe en los objetos**: `Projectile::draw` cambia `final_dir` y lo repone, y `UnitMarine::draw` avanza los cuadros de `splash`. La partida da igual, pero un dibujo en otro hilo no puede usarlos.
- **Recursos gráficos cargados desde la simulación**: `Sprite::init` / `deinit`, `Bullet::init` y `Effect::init` llaman `load_bitmap_res` / `free_bitmap_res` (`src/OSPRITE.cpp:79,95`).
- **Los cuadros de animación marcan los tiempos**: `frame_count` de `SpriteRes` decide cuándo termina un ataque, una muerte o un paso (`src/OSPRITE2.cpp:298,404,429,462`). El arte 3D se adapta a esos números, no al revés. Conservar también `SpriteFrameRes` (`offset_x/y`, `width`, `height`).

Reparto de `src/*.cpp` antes de G-02 [C, clasificación automática]: 101 archivos alcanzados por la simulación donde ninguna función llama a interfaz, sonido ni video (60.354 líneas), 79 mixtos (89.759) y 95 que la simulación no alcanza (44.784, incluyen guardado, generación de mapa y pantallas). Los 7 que faltan para los 282 no generan ninguna función en nuestro build: `OTALKFRE`, `OTALKGER`, `OTALKSPA`, `OSPREDBG`, `OSYS3`, `OVIDEO` y `OMEM`.

**Fin de partida [C].** Son dos funciones de `src/OGAMEND.cpp`:
- `Game::game_end()` corre **dentro del paso**, donde el original mostraba las pantallas. Anota en `game.result` (`include/GameResult.h`) todo lo que van a mostrar, porque `defeated` y `surrender` borran el reino enseguida, y aplica en ese mismo punto lo que leen las reglas: `game_has_ended`, los `config.goal_*` en cero y, si el reino cayó, el mapa destapado y sin niebla.
- `Game::show_game_end()` corre **fuera**, desde `main_loop`, después de `detect()` (retiro) y después del paso: las tres pantallas, el salón de la fama y «¿Quieres seguir?». Si no se sigue, repone la niebla en `config`, que se guarda en `CONFIG.DAT`. Con `-noif` no muestra nada y termina, con salida 0.

En una demo `game_end` sigue poniendo `signal_exit_flag = 2` en el acto, como siempre: ese valor lo leen `Unit::deinit`, `Firm::deinit` y otros en lo que resta del paso. Con una persona, en cambio, ahora vale 0 hasta que el paso termina.

Desde Godot, seguir es `seguir()` (G-14): da lo mismo que contestar «Sí», cayendo en medio del paso y rindiéndose con una orden [J]. Si se termina con una orden, el paso queda por dar hasta que se decide.

Comparado con el juego de antes, forzando con gdb la respuesta «Sí»: 6 partidas perdidas (3 y 7 reinos, con y sin niebla, con y sin mapa por explorar) dan iguales las 24 partes del estado, en el paso de la derrota y hasta 4.800 pasos después. Con nadie dando órdenes, las semillas 777, 1234 y 31337 pierden en los pasos 11.301, 27.361 y 60.281. Lo vigila `./sk probar simulacion`.

### Orden de trabajo propuesto

1. Hecho (T-02 y T-03, 2026-12-24): la prueba de regresión de la sección 9. Sin ella en verde no se toca nada.
2. Hecho (G-01, 2026-12-24): `Sys::process()` es el paso, y dibujo, sondeos y pantallas finales están en `main_loop`.
3. Hecho (G-02, 2026-12-24): la cola de eventos. El juego 2D es el primer cliente y da lo mismo que antes, cuadro por cuadro.
4. Hecho (G-02, 2026-12-24): las reglas del paso y de las órdenes están fuera de los archivos de interfaz, y las funciones `draw`/`put_info`, separadas. Crear, cargar y guardar, también (G-12, 2026-12-24).
5. Hecho para el frente 3D (G-13, 2026-12-24): todas las órdenes entran por una cola, como mensajes `MSG_*` (sección 6). El 2D, en un jugador, sigue llamando directo a la regla: da lo mismo, y así se comprueba.
6. Hecho (G-04 y G-27, 2026-12-24): la simulación se compila como biblioteca, corre adentro de Godot (08, sección 3) y se enlaza sin la interfaz, sin SDL y sin OpenAL. **La prueba de que está separada: el enlace funciona y la traza coincide.**

### Qué consulta el renderer

La simulación avanza a `config.frame_speed` pasos/s (12 en partida nueva) y la pantalla va a 60 o más: hay que **interpolar** entre dos copias del estado visible.
- Posición: `Sprite::cur_x/cur_y` en píxeles de mundo, 32 por casilla (`include/OSPRITE.h`, `include/OWORLDMT.h:70`); se mueve `speed` píxeles por paso en 8 direcciones (`src/OSPRITE2.cpp`, `Sprite::process_move`). No cortar la interpolación por distancia: el documento 03 midió diagonales de `speed` px en cada eje y saltos de hasta 2 veces `speed`. Cortarla cuando `cur_x` cambia de signo o cambia la identidad (03, sección 1).
- También: `cur_dir`, `cur_action`, `cur_frame`, `hit_points`, `nation_recno`; mapa `World::loc_matrix` (200×200 `Location` de 14 bytes); edificios, pueblos, proyectiles, tornados, efectos, rocas. El detalle está en `03-mundo-y-entidades-contrato-3d.md`.
- `recno` se reutiliza al morir un objeto: identificar por `recno` + `unit_id` + `name_id`, como fija el documento 03, no sólo por `recno` [I].
- Copiar tras cada `sim_step()`; el dibujo lee sólo la copia. Así puede ir en otro hilo sin bloqueos. Costo del paso: decenas de microsegundos en promedio, no compite con el dibujo. El 2D actual tarda entre 0,4 y 1,2 ms por cuadro en Xvfb [A] (el documento 07 da 0,16-0,22 ms sólo para el mapa, y `./sk probar simulacion` 0,16 ms por paso con dibujo: son alcances distintos).

## 8. Guardado y carga

Archivos: `src/OGFILE.cpp` (clase `GameFile`: cabecera de 302 bytes, abrir y crear), `OGFILE2.cpp` (globales y recursos), `OGFILE3.cpp` (objetos), `OGF_REC.cpp` + `include/OGF_REC.h` (registros), `OGFILEA.cpp` (clase `GameFileArray`: lista y menú de partidas), `OGF_V1.cpp` (partidas de la versión 1). Las instancias globales son `game_file` y `game_file_array` (`src/GameObjects.cpp:158-159`). `GAME_VERSION = 213` (`src/GameObjects.cpp:82`): no cambiarlo salvo que cambie el formato. Cada registro lleva su tamaño en `uint16` (0 si pasa de 64 KB, como el mapa); al leer, lo que sobra se saltea y lo que falta se rellena con ceros (`src/OFILE.cpp:199`).

**Casi todo pasa por registros de formato fijo**: cada clase tiene un `struct ...GF` con `#pragma pack(1)` y tipos de ancho fijo, y un par `write_record` / `read_record` que copia campo por campo, en little-endian. Se arman en el buffer único `gf_rec` (una `union` global: no anidar lecturas). Los punteros se escriben en cero, o como marca `0xdeadbeef` si después viene su contenido. Tamaños: `GameGF` 2060, `NationGF` 2202, `TownGF` 812, `FirmGF` 254, `UnitGF` 169, `ConfigGF` 144, `LocationGF` 14, `ConfigAdvGF` 29. Se siguen volcando de memoria sólo `Rock` (rocas y tierra) y `FirmDie` (edificios muriendo), con `DynArrayB::write_file`: a esos no se les agregan campos.

**Lo que el archivo lleva de la pantalla** [C]: en el medio de los datos están la cámara, el modo del mapa chico y el rayo que se está dibujando (al final de `World`), la orden a medio dar (`PowerGF`) y la página de la lección. Las reglas no lo usan. Desde G-12 todo eso pasa por `saved_view` (`include/SimFront.h`): quien muestra la partida lo llena antes de guardar y lo retoma después de cargar, y los bytes son los de siempre. Sin nadie que la muestre, el archivo sale igual salvo eso y los dos colores del contorno (`Game::color_remap_array`, que cambia al dibujar): 11 bytes de 611.023 en la semilla 1234, y el 2D lo abre [J].

Consecuencias:
- **Agregar o reordenar campos en `Unit`, `Town`, `Firm` o `Nation` no rompe los guardados**; el campo nuevo simplemente no se guarda. Para que persista: sumarlo al final del `...GF` y a las dos funciones (los guardados viejos lo leen como 0). Eso no vale para los que se escriben en arreglo dentro de un solo registro (`LocationGF`, `WorkerGF`, `FirmInfoGF`, `TechInfoGF`, `ResultNodeGF`, `SiteGF`): ahí cualquier agregado corre a los siguientes. Cambiar el orden o el ancho de un campo en `OGF_REC.h` también rompe todo. El compilador no avisa; `./sk probar guardados` sí (sección 9).
- Una clase nueva derivada de `Unit`, `Firm` o `Bullet` que no defina su `write_derived_file` cae en el volcado de memoria de la clase base (`src/OGFILE3.cpp:336,675,955`). Hoy todas las que agregan campos lo definen.
- **La partida guarda 7 opciones de `config_adv`** (registro `ConfigAdvGF`) y al cargar pisan las de `config.txt` hasta cerrar el juego, también para la partida nueva siguiente [C, medido con `monster_attack_divisor`]. Así un escenario guardado conserva las suyas (`data/SCENARI*/config.txt`, `data/TUTORIAL/config.txt`).
- `load_process()` (`src/OGFILE.cpp:371`) agrega al cargar los enlaces que falten entre edificios y pueblos (`setup_link(1)`), para partidas de versiones viejas.
- **Un pueblo sin gente sigue en `town_array` hasta el paso siguiente** (`Town::dec_pop` → `deinit`, `town_recno` 0), y así se puede guardar. Ese repaso de enlaces lo saltea [E, G-109]: antes creaba enlaces con el pueblo 0 y el juego se caía.
- **Una unidad que sale del mapa queda en `unit_array` con `cur_x` -1.** Quien la atacaba puede pedir `unit_array[0]`, que es nulo [E, G-109].
- **Las partidas de la 2.15.6 de 64 bits se convierten al cargar** [C, T-10]: aquella versión volcaba los 6 punteros de cada mercado con 8 bytes, y su registro mide 173 en vez de 149. `FirmMarket::read_derived_file` lo reconoce por el tamaño y saltea los 24 de más. Es el único registro distinto [C, medido registro por registro en 4 partidas y comparado clase por clase]. No guardaban la fecha del archivo: la lista muestra la del disco (`GameFile::read_game_header`, T-31).

**Cargar no siempre reproduce la partida sin cortar** [C]. Recién cargada, sólo difieren `town_network_recno` (se renumera: por eso el hash de `AutoTest` cambia siempre) y, a veces, la demanda de los mercados. La causa está identificada: al leer un mercado de la IA el código fuerza `ai_link_checked = 0` (`src/OGFILE3.cpp:1152`), eso adelanta `ai_update_link_status` (`src/OF_MARK2.cpp:236`) y la demanda se recalcula fuera de su fecha, con centavos de diferencia en la caja. En 5 de 7 partidas no pasó de ahí (semilla, unidades y población iguales de 20.000 a 45.000 pasos); en 2 la partida se separó tras 9.400 y 17.100 pasos. Reponiendo `ai_link_checked = 1` con gdb, esas 2 también siguen iguales. **El traspaso entre el 3D y el 2D (G-105) sí sigue idéntico** [E]: `HandOver::write_state` deja al lado de `X.SAV` un `X.TRASPASO` con esos campos (la fecha de los enlaces, los enlaces, las redes de pueblos y el azar de los espías), y `read_state` los repone después de cargar. Sólo lo escribe el traspaso; las partidas guardadas y cómo se cargan no cambian. Para pruebas: "cargar dos veces" es exacto; "cargar contra seguir" no, y nunca por hash.

**Guardar sin reino propio** (una demo, o después de perder) reventaba por puntero nulo en la cabecera y en el nombre del archivo. Corregido el 2026-12-24 (T-03): usa los datos de la configuración. Con reino propio la cabecera es la de siempre. Jugando no se llegaba ahí: `auto_save` y el menú salen antes si no hay jugador.

**Memoria sin inicializar en las partidas guardadas** [C, medido]: los lugares vacíos de `worker_array`, `team_info` y `attack_camp_array`, y varios campos de las clases derivadas de `Firm`, van al archivo con lo que hubiera en la memoria. Nadie los lee: llenando la memoria con otra cosa (`MALLOC_PERTURB_`), 16 partidas de hasta 40.000 pasos dan los mismos registros. Una excepción sí se leía: `ai_attack_target_nation_recno`, que `consider_cease_war` (`src/OAI_TALK.cpp`) mira aunque ese reino nunca haya atacado. Si la basura coincidía con el número de otro reino, la IA no contestaba su pedido de paz, y en red podía desfasar dos PC. Ahora nace en 0 (`Nation::init`).

## 9. Prueba de regresión

### Lo que ya existe

`./sk probar simulacion` hace cinco cosas, todas dentro de `./sk probar todo`:

1. **Las 4 semillas de siempre** (1234, 777, 42, 2024) × 40.000 pasos con `-demo -noif`, hasta el 15 de mayo de 1011, más una corrida con dibujo, contra `pruebas/referencia/*.jsonl`: los CRC del multijugador y los conteos, cada 100 pasos.
2. **Parte por parte**, contra `pruebas/referencia-ampliada/` (ver su `LEEME.md`): esas 4, tres partidas de 7 reinos en dificultad 3 y 4, y dos con el reino de una persona que no da órdenes, una de ellas también dibujando. Cada 10 pasos hay una suma de cada una de 24 partes, incluidas las que el CRC no ve: mapa, clima, sitios, tecnologías, cupo y turnos de la búsqueda de caminos (10, sección 2), regiones, dioses, materias primas, mensajes y noticias. Si algo cambia, dice qué parte fue la primera, entre qué cuadros y cómo se propagó. Ejemplo medido: con 100 nodos menos de cupo, avisa desde el cuadro 0; en la semilla 1234 el cambio llega a las unidades en el 27.290.
3. **Que la prueba note**: `pruebas/simulacion/alterar.cpp` cambia a propósito una cosa de cada parte, y se tiene que mover la suma de ésa y de ninguna otra.
4. **Guardar y cargar**: guarda en el paso 6.000 una partida de 7 reinos y una con persona. Recién cargada tiene que ser igual a la guardada, salvo pueblos y edificios (sección 8), y dos cargas, iguales entre sí 4.000 pasos después. Una tercera carga encuentra otra basura en la memoria, por si algún campo queda sin leer.
5. **La persona pierde sin interfaz**: el juego termina solo, con salida 0 y en el cuadro que corresponde.

**`./sk probar guardados`** (T-41, 3 s) cuida el archivo mismo, con dos cosas de `pruebas/guardados/`:
- `formato.txt`: cada registro de `OGF_REC.h`, con sus campos en orden y su ancho, que dice el compilador; y cuánto miden `Rock` y `FirmDie`. Si falla, dice qué campo se corrió y de qué byte a cuál. Cubre también lo que casi nunca está en una partida (tornados, máquinas de guerra, la versión 1).
- `sumas.tsv`: siete partidas guardadas con el reloj parado (`sonda.cpp`), una suma por cada parte del archivo. Cinco cargan antes una partida vieja, un escenario o una lección. Nota lo que la lista no ve: una función que deja de escribir un campo, o una partida vieja que ya no abre.
- Hacen falta las dos: si dos campos del mismo ancho cambian de lugar, cargar una partida vieja y volver a guardarla da los mismos bytes, porque se leen y se escriben cambiados.
- Si se acepta un cambio de reglas o de formato: borrar el que ya no va y `./sk crear-referencia`.

**Cuando `simulacion` dice que algo cambió, `./sk probar traza --contra CARPETA`** (otra copia del repo, ya compilada) dice cuál es la primera llamada al azar distinta, en qué cuadro y desde qué renglón (R-09; `herramientas/vigilar.py`). No toca `juego/`: se mete al enlazar (`pruebas/vigilar/anotar.cpp`). Una partida de 40.000 pasos pide entre 590.000 y 850.000 números. No ve el azar propio de fuego, rocas y nieve, que es dibujo; del clima anota si se movió en cada paso.

**`./sk probar sin-definir`** corre las partidas con el detector de gcc (UBSan). Un aviso nuevo falla, salvo que esté explicado en `pruebas/vigilar/conocidos.tsv`. Las dos entran en `todo` con 3 partidas cortas; con `--completo`, las 9 enteras.

`./sk probar todo` suma `invariantes` (04, sección 4), `frontera` y `eventos` (sección 7), una partida con dibujo en 5 idiomas, y `puente` (G-04): lo mismo contra la biblioteca, adentro de Godot y con la foto que lee el frente 3D en cada paso (08, sección 3).

El estado lo escribe `AutoTest` (`src/AutoTest.cpp`) desde `main_loop`, antes del primer paso y después de cada uno; sólo lee. `StateHash` usa las mismas funciones que guardan la partida: cubre todo lo que se guarda, menos lo que sólo se dibuja (nieve, rocas, tierra, derrumbes) y lo que es de la vista. Por la memoria sin inicializar (sección 8), `sk` corre estas partidas con la memoria nueva en cero (`MEMORIA_EN_CERO`): la biblioteca de G-04 se compara igual.

`pruebas/referencia` y `pruebas/referencia-ampliada` son el juego de siempre: aceptar otro se decide aparte. `./sk crear-referencia` crea las ampliadas que falten y se niega a pisar.

**Lo que sólo toca la pantalla y entra en las sumas** [J]: lo elegido y las marcas de cada unidad, `selected_worker_id`, `Town::if_town_recno`, los cuatro estáticos del panel de edificios (`firm_menu_mode`…), la cabecera de `talk_res`, `nation_name_str` (que además queda en el idioma en que se mostró), el dios muerto que olvida `can_invoke()`, la sombra de los proyectiles y la espuma de los barcos. Ninguna regla los lee. `pruebas/eventos/ordenes.cpp` los tapa para comparar.

**El dibujo toca una lista**: `NewsArray::put` borra de `news_array` las noticias diplomáticas vencidas. También la llama `detect()`, así que pasa hasta con `-noif`. Ninguna regla la lee, pero se guarda; por eso ni la comparación con dibujo ni la de la biblioteca miran esa parte.

### Qué le falta

| Hueco | Por qué importa | Cómo |
|---|---|---|
| Muestra cada 10 pasos | Dice entre qué cuadros cambió, no en cuál | `-testinterval 1` con los dos binarios, el de antes y el de ahora |
| Órdenes que nadie dio en el 2D al comparar | Poderes divinos, desembarcar, zarpar, cancelar una obra | Guiones en `pruebas/eventos/sonda.cpp`: la tabla de G-13 dice cuáles faltan |
| Sin `DEBUG` | Los `err_when` nunca corren | Un build con `--enable-debug` y referencia propia. Hoy pasan 6 partidas sin ventana de 35.000 a 60.000 pasos y 6.000 pasos con ventana, sin ninguna falla |

Las 24 partes juntas cuestan unos 0,5 ms por muestra, con el medio mega del mapa incluido: cada 10 pasos es barato, en cada uno no.

**Regla:** cambio de interfaz, idioma o gráficos → traza idéntica. Cambio de reglas a propósito → referencia nueva, explicada en su commit.

### Comprobar cualquier binario, incluso el original sin modificar [C]

```bash
export SKDATA=<datos> SKCONFIG=$(mktemp -d); unset DISPLAY WAYLAND_DISPLAY
cat > fin.gdb <<'E'
set pagination off
break Game::game_end
run
printf "FIN paso=%u fecha=%d/%d/%d semilla=%d gana=%d\n", sys.frame_count, info.game_year, info.game_month, info.game_day, misc.random_seed, winNationRecno
kill
E
timeout 60 gdb -q -batch -x fin.gdb --args ./7kaa -demo -noif -rnd 1 -speed 99 | grep FIN
```
Partidas completas de 2.15.7 con configuración vacía:

| `-rnd` | Paso final | Fecha | Semilla final | Gana |
|---|---|---|---|---|
| 1 | 64813 | 1018/2/28 | -728763076 | 3 |
| 2 | 55101 | 1015/7/2 | -1879152613 | 1 |
| 3 | 107251 | 1029/10/11 | -850056813 | 1 |

### Qué no cubre
El demo no ejercita órdenes humanas, multijugador, tutoriales ni escenarios. Para eso hacen falta replays y pruebas de interfaz.

## 10. Dudas abiertas
- ¿Se mantiene compatibilidad de red, replays y guardados con 7kaa oficial? Decide si se puede tocar el retardo de órdenes, x87 y los registros `...GF`.
- ¿Se corrige la carga para que siga exactamente igual (guardar `ai_link_checked` en vez de forzarlo a 0)? Es una línea, pero cambia reglas: se decide aparte.
- No se probó una partida en red entre dos PC ni un replay grabado por el juego oficial. En una sola PC, dos juegos en una red privada (`unshare -rn`) andan [J, T-34].
