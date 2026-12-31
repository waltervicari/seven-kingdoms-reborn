# 02 — Dibujo 2D e interfaz: cómo funciona, pantallas y coordenadas

Rutas relativas a `juego/`. Base **2.15.7**; líneas del árbol en `03433b1`. Recorrido en el juego, en español, el 24-12-2026.
Marcas: **[J]** visto con el juego abierto · **[C]** leído en el código, sin probar · **[I]** inferido · **[A]** visto en la 2.15.6 y no repetido: el código implicado no cambió.
Relacionados: contrato para el 3D en `03`, imágenes con texto y formatos en `06`, motor y costura en `08`.

## 1. Lo que hay que saber

1. Todo se dibuja por software en una superficie de **800x600 de 8 bits con paleta**; SDL sólo la escala. Agrandar la ventana no da más detalle [J].
2. **No hay capa de interfaz.** Cada pantalla tiene su bucle, dibuja con coordenadas fijas y repite esos números para detectar el clic.
3. **El dibujo va después del paso**: `Sys::main_loop` (`OSYS.cpp:620`) da un paso de simulación (`Sys::process`, `SysGame.cpp:410`) y después llama a `disp_frame`.
4. El menú "cortado" de `shots/menu_8.png` es un **efecto de la prueba, no un diseño**: pantalla completa en un Xvfb sin gestor de ventanas (sección 8).
5. Los paneles no son `OIF*` (no existen): son `OTOWNIF`, `OFIRMIF*`, `OUNITIF`, `OU_*IF` y `OF_*IF` (puerto, posada y fábrica de guerra, todavía en su `OF_*`).
6. Para manejar el juego usar `./sk` (`clic`, `tecla`, `arrastrar`, `captura`): sus coordenadas son las de este documento.

## 2. Núcleo de video

| Pieza | Dónde | Qué hace |
|---|---|---|
| Constantes | `include/OVGA.h:34-37` | 800, 600, 8 bpp, 256 colores |
| `Vga::init` | `OVGA.cpp:75` | ventana, textura 800x600, filtro lineal; `SDL_RenderSetLogicalSize` si `vga_keep_aspect_ratio` |
| `init_window_size` | `OVGA.cpp:1039` | sin tamaño en config: 1024x768, 800x600 o 640x480 según el monitor; `vga_full_screen_desktop=false` fuerza 800x600 |
| `Vga::flip` | `OVGA.cpp:795` | 8 bits → 32 bits → textura → pantalla; se saltea si pasaron 17 ms o menos |
| `Vga::handle_messages` | `OVGA.cpp:357` | eventos SDL; Alt+Enter, Alt+F4 [J], Alt+Tab (minimiza sólo en pantalla completa), Ctrl+G (capturar mouse) [J], Ctrl+M |
| Paleta | `OVGA.cpp:230`, `:273`, `:304`, `:324` | `PAL_STD.RES`; paleta propia para láminas `.COL`; brillo global |
| `save_status_report` | `OVGA.cpp:817` | al salir escribe `sdl.txt` en la carpeta de config: geometría y escala reales |
| `VgaBuf` | `OVGABUF.cpp`, `OVGABUF2.cpp` | `vga_front`, `vga_back` y `vga_true_front`; barras, bitmaps, paneles, brillo |
| `VgaUtil` | `vgautil2.cpp:47`, `:90-252`; `vgautil.cpp:54` | copia atrás→frente con cursor, paneles con relieve, láminas a pantalla completa |
| `imgfun/` | `include/IMGFUN.h` | ~45 rutinas `IMG*` sobre `char*`+paso: `generic` 3.599 líneas de C++, `x86` 7.690 de ensamblador (`USE_ASM`) |
| Remapeo | `OCOLTBL.cpp:190`, `OGAME.cpp:315-367` | tablas de brillo y colores de nación |
| Imágenes | `OIMGRES.cpp:67-228` | `put_front/back/join/large/to_buf` por nombre dentro del `.RES` |
| Cursor | `OMOUSECR.cpp:250`, `:343`, `:440` | cursor y marco de selección pintados por software |

- El destino del dibujo es estado global: `Vga::active_buf`, `use_back_buf`, `opaque_flag`. No es seguro dibujar desde otro hilo.
- Bitmap: `short ancho, short alto` y píxeles; algunas variantes comprimen los tramos transparentes.
- Efectos que dependen de la paleta y hay que rehacer: color de nación, sombras y niebla por tabla, reportes transparentes, mapa de poder pixelado, paletas propias de láminas.

## 3. Disposición fija de la pantalla de juego

| Zona | Rectángulo | Definido en |
|---|---|---|
| Barra superior | y 0..55 | `OINFO.cpp:207` (comida 307,10; dinero 305,30; fecha 460,10; reputación 476,30) |
| Botones de reportes | 58x16; fila 1 `x=6+63i, y=8`, fila 2 `x=12+63i, y=29` | `OSYS2.cpp:141` |
| Modos de mapa | x `586+40i`, y 7..46 | `OWORLD_M.cpp:120` |
| Botón MENU | 720,6 (72x41) | `OSYS2.cpp:127` |
| Mundo | 0,56 a 575,599 = 18x17 casilleros de 32 px | `include/OWORLDMT.h:60-68` |
| Minimapa | 588,56 a 787,255, **1 px por casillero** | `include/OWORLDMT.h:42-51` |
| Panel de información | 586,265 a 790,589 | `include/OINFO.h:44-47` |
| Límite del mouse | 795 x 595 | `include/OMOUSE.h:175-176` |

**Cuánto hay atado a esto** (`grep -oE` sobre `src/*.cpp include/*.h`, apariciones / archivos):

| Patrón | Total | Patrón | Total |
|---|---:|---|---:|
| `INFO_X1..Y2` | 798 / 24 | `font_*.método(` | 769 / 57 |
| `ZOOM_X1..HEIGHT` | 783 / 46 | `image_*.método(` | 181 / 38 |
| `ZOOM_LOC_*`, `ZOOM_*_SHIFT*` | 374 / 39 | clics del mouse | 130 / 40 |
| `VGA_WIDTH/HEIGHT` | 187 / 27 | `vga_front.` | 396 / 45 |
| `MAP_X1..HEIGHT` | 101 / 13 | `vga_back.` | 278 / 48 |
| `vga_util.` | 307 / 48 | `vga.flip` | 20 / 14 |

Líneas que dibujan o detectan con números literales: `OGAMEMP` 142, `OR_NAT` 87, `OGAMSING` 59, `OUNITIF` 54, `OTOWNIF` 50,
`OGAMEND` 44, `OFIRMIF` 41, `OU_MARIF` 36, `OR_MIL` 36, `OR_TRADE` 33, `OR_TECH` 32, `OR_AI` 29, `OR_TOWN` 28, `OR_RANK` 24.

**Cuidado:** `ZOOM_LOC_WIDTH` (32) no es sólo pantalla. `Sprite::cur_x` guarda la posición en píxeles y `cur_x_loc()` hace `>>5`
(`include/OSPRITE.h:78-93`); lo usan movimiento, ataque y caminos. **Cambiar el tamaño del casillero cambia la simulación.**

## 4. Mundo, minimapa y mouse

- `ZoomMatrix` (`OWORLD_Z.cpp`): `draw:321` terreno (se guarda en `save_image_buf`) → `draw_frame:492` → `draw_objects:1271` (junta objetos, ordena por
  `object_y2`; capas suelo, tierra, encima, aire) → `draw_objects_now:1724`. Además: clima `:513`, marcador de construcción `:787`, inexplorado `:1071`,
  niebla `:1149`, nombres `:957`, recorte y color de nación `:1940`, `:2032`. **No hay niveles de zoom**, pese al nombre.
- `MapMatrix` (`OWORLD_M.cpp`): `draw_map:164` escribe píxeles directo en `vga_back`; `draw_square:321`; `detect_area:396` centra la cámara.
- Desplazamiento (`OWORLD.cpp:294`): con la rueda, también con el mouse capturado, un casillero por muesca y sin perder ninguna [J]; por borde, **sólo con el mouse capturado** (Ctrl+G o pantalla completa), a 2 px del límite o menos (`fix_world_warp_slop`) [J]. `go_loc:387` centra.
- Selección y órdenes (`OPOWER.cpp`): `detect_frame:256` (rectángulo y comando pendiente), `detect_action:479` (clic derecho),
  `detect_select:1024`, `choose_cursor:1502`. El ícono de enlace entre pueblo y edificio (`OWORLD.cpp:1541`) recibe el clic antes que la selección.

## 5. Panel, reportes y controles

`Info::disp` (`OINFO.cpp:144`) elige por selección: edificio → pueblo → yacimiento → unidad → muralla. `INFO_REPAINT` redibuja todo; `INFO_UPDATE`, sólo valores.
`info.disp()` además cierra el submenú abierto (entrenar, investigar, armas, astillero, impuesto, espías); `info.disp(1)` dibuja de nuevo sin cerrarlo (T-26).

| Panel | Archivo:línea (mostrar / detectar) |
|---|---|
| Pueblo | `OTOWNIF.cpp:120`; principal 267/522; entrenar 882/1046; automático 1233/1275; espías 1398/1489 |
| Unidad | `OUNITIF.cpp:139`; botones 392/561; construir 909/961; espías 1336/1473 |
| Barco, caravana, dios | `OU_MARIF.cpp:69`, `OU_CARAIF.cpp:55`, `OU_GODIF.cpp:37` |
| Edificio, común | `OFIRMIF.cpp:228`; espías `OFIRMIF2.cpp:75/305`; soborno `OFIRMIF3.cpp:62/135` |
| Edificio, propio | `OF_BASEIF:50` `OF_CAMPIF:53` `OF_FACTIF:44` `OF_HARBIF:102` `OF_INNIF:68` `OF_MARKIF:78` `OF_MINEIF:40` `OF_MONSIF:39` `OF_RESEIF:69` `OF_WARIF:92` |
| Yacimiento, muralla | `OSITEDRW.cpp:39`, `OWALLRES.cpp:180` |

Reportes (tecla: mostrar/detectar): F1 `OR_NAT:128/212`, F2 `OR_TOWN:77/144`, F3 `OR_ECO:65/132`, F4 `OR_TRADE:124/267`, F5 `OR_MIL:73/152`,
F6 `OR_TECH:78/165`, F7 `OR_SPY:55/103`, F8 `OR_RANK:77/349`, F9 `OR_NEWS:54/81`; `OR_AI:86/138` es de depuración. En reportes se alterna un cuadro de mapa y uno
de reporte (`OSYS2.cpp:398`) y la entrada se lee cuadro por medio (`:80`).
**Noticias** (`NewsArray::put`): hasta 5, la más nueva arriba. En los reportes sólo salen en Diplomacia y en el chat de Reinos, que les dejan 86 píxeles abajo (`NEWS_REPORT_HEIGHT`): ahí van las más nuevas que entran enteras, y al cerrarlo vuelven todas (I-30). La tecla D contesta la más vieja aunque no se vea. El texto se arma cada vez que se muestra. **De qué lado estaba el jugador se sabe por el color** (`is_player_color`, `ONEWSENG.cpp`), que cada noticia guarda y no cambia: el nombre de un reino es el de su rey, cambia en una sucesión, y después de perder no hay con qué compararlo. El del jugador queda en `config.player_nation_color`, que va en la partida guardada: coincide en las 38 partidas de escenarios, las 13 lecciones y las tres de prueba (T-48). Ninguna noticia compara ya el nombre (T-49). «Importante» (`is_major`) sólo decide qué se ve: con la opción de mostrar sólo las importantes y en las lecciones, y en el 3D una letra más clara.

**Controles:** `Button` (`OBUTTON.cpp:98,282,386`), `Button3D` (`OBUTT3D.cpp:65,180,274`; con `set_label` escribe el texto traducido sobre una imagen limpia, en los dos estados), `ButtonCustom` y grupos (`OBUTTCUS.cpp:58,133`), `VBrowse` (listas),
`SlideBar`, `GetA` (texto). Botón de acción 51x46 (`include/OBUTT3D.h:37`).

**Campos de texto** (`OGETA.cpp`): qué letras aceptan, cómo se guardan y quién prende el teclado de texto, en `05` §4.4. Los hay en Partida nueva, Escenarios, Multijugador (nombre, archivo, sala, contraseña, dirección, mensajes, Map I.D.) y el chat de Reinos.

**Diálogos** (`OBOX.cpp`): `ask`, `msg`. En `ask`, Return = primer botón, Esc o clic derecho = segundo, y la primera letra de cada botón también responde, en mayúscula o minúscula y en cualquier
alfabeto (I-17) [J]: S/N en español, J/N en alemán, Д/Н en ruso. Compara `first_letter()` del botón con `mouse.scan_code`. **Si los dos botones empiezan igual, ninguno usa la letra** [J]: elegir otra letra
sin mostrarla confundiría, y una respuesta equivocada puede perder la partida. `./sk probar atajos` lista las letras por idioma y falla si se repiten en español o alemán. `msg` puede cerrarse solo a los 10 s sin mover el mouse (`OBUTTON.cpp:487`) [J].

**Ayuda emergente** (`OHELP.cpp`): el recuadro mide lo que pida su título, que va siempre en un renglón (I-28); aparece con el mouse 0,8 s quieto (`:44`) y corre su propio bucle (`:468`), que no mira el cierre del juego (sección 7). Mientras está, la partida se detiene y las teclas no hacen nada, salvo guardar y cargar, que lo cierran y se atienden (T-42).

**Fuentes** (`OFONT.cpp`): bitmap de 1 byte por carácter, rango 33-255. `put:260` convierte con iconv a la codificación de la fuente y **corta sin avisar** al pasar `x2` o
x=799. `@COLn` pinta el color de nación. Carga en `Sys::init_fonts` (`OSYS.cpp`), que se repite al cambiar de idioma: STD, SAN, MID, SMAL, NEWS y CASA (biblia y bardo), con variantes `_88592`, `_88593`,
`_88595`; HITP no tiene variantes. Altura útil 12 a 21 px. No escalan ni aceptan UTF-8.

## 6. Teclado

Valores por defecto en `OMOUSE.cpp:128` (`init_key`); se cambian en `config.txt` con `bindkey=KEYEVENT_X,tecla`, o `shift+`, `ctrl+` y `alt+` en minúscula, uno solo (nombres en `ConfigAdv.cpp:44-130`) [J].
Con Shift, Ctrl o Alt apretado, la tecla simple no responde: Shift+S, Ctrl+S y Alt+S no guardan [J].
Con un teclado de otro alfabeto (ruso, griego…), cada tecla vale como la del mismo lugar en uno inglés (`latin_key`, T-20): Щ, Ы y Д, que están donde O, S y L, abren Opciones, Guardar y Cargar [J]. `mouse.scan_code` sigue siendo la letra de verdad: la usan los cuadros de pregunta. La R del menú y los trucos también van por el lugar, y los trucos con signos (`/`, `[`, `;`…) incluso cuando esa tecla escribe otro signo: la `/` del teclado ruso da un punto (T-34) [J]. Con letras latinas, con o sin tilde, no cambia nada.

| Teclas | Acción |
|---|---|
| F1..F9 · Esc | reportes · volver al mapa [J] |
| O · F10 · F11 | opciones [J] · menú de partida, igual que el botón MENU (`OSYS.cpp:1763`) [J] · captura `7K000000.BMP` en la carpeta de config, también con el menú de partida abierto [J] |
| 1..8 · 9 · 0 o espacio | velocidad n×3 · máxima · **alterna** pausa: si ya estaba en pausa, la saca (`OSYS.cpp:2465`) [J] |
| Q · W · E | minimapa: terreno · de qué reino es cada lugar (otra vez, además lo pinta en el mapa grande) · liso, con los pueblos y las unidades (`toggle_map_mode`) [C] |
| Supr | vender o demoler el edificio elegido, licenciar a las unidades (`OFIRMIF.cpp`, `OUNITIF.cpp`: `detect(KEY_DEL)`) [C]. En el 3D, lo mismo en las reglas, pero a la vista cae o se derrumba |
| S · L · P · X · D | guardar [J] · cargar [J] · reportes opacos [J] · limpiar noticias [J] · mensaje diplomático |
| K G Y H F J | ir a rey [J], general, espía, barco, fuerte [J], yacimiento [J]; otra vez, al que sigue por número a lo elegido. Rey y general, también adentro de un edificio o un barco: queda elegido ese lugar. Con la J, también pergaminos y monedas |
| Flechas | arriba/abajo: objeto anterior/siguiente **de cualquier reino** [J]; izquierda/derecha: del propio [C] |
| B · R · T | construir o entrenar [J] · reclutar, patrullar, volver, desembarcar · fundar pueblo |
| `=` `-` (y con shift) | cola de producción |
| `,` `.` `<` `>` | página anterior y siguiente de una lección, estén donde estén en cada teclado. La tecla de la coma y la del punto valen también con Mayús, que en el de Estados Unidos es `<` y `>` (en el español y el alemán, `;` y `:`). En el ruso, además, Б y Ю (`detect_tutor_sign_key`, I-29; lo prueba `./sk probar campos`) [J] |
| Ctrl+1..9 · Alt+1..9 | crear · llamar grupo [J]; configurables (`KEYEVENT_SET_GROUP_n`, `KEYEVENT_SEL_GROUP_n`). Crear reemplaza al que había con ese número, y cada unidad está en uno solo. Llamar elige a las que están a la vista y no mueve el mapa, tampoco al repetir. Entrar a un edificio o cambiar de reino la saca del grupo; subir a un barco, no. Se guarda con la partida (`group_select_id`) [C] |
| letra del botón | responde los cuadros de pregunta: S/N, J/N, Д/Н (sección 5) [J] |
| sin tecla asignada | `KEYEVENT_GOTO_SELECTED`: centra en la unidad elegida, sólo con su panel principal a la vista [J] · `KEYEVENT_UNIT_CANCEL`: cancela construir [J] o fundar pueblo [C], como el clic derecho · `KEYEVENT_MAP_MODE_CYCLE`: rota el minimapa [C] |

- **No hay teclas para elegir edificio.** Están escritas, pero dentro de `#ifdef BUILD_HOTKEYS` (`OMOUSE.cpp:142`), que nadie define. Se pueden asignar:
  `bindkey=KEYEVENT_BUILD_INN,I` funciona; `KEYEVENT_BUILD_CAMP,F` **no**, porque gana "ir al fuerte" [J]. `Info::is_unit_build_menu_opened` (`OINFO.cpp:312`) no se usa.
- Los atajos se atienden en `Sys::process_key` (`OSYS.cpp:1382`) y otra vez en cada panel: una tecla puede hacer dos cosas.
- Mientras hay un campo de texto a la vista, las letras y los números no son atajos, tampoco con Ctrl o Alt; vuelven a serlo apenas se cierra (I-16) [J]. Las teclas de función andan siempre.
- **Otras opciones de `config.txt`** (se leen en `ConfigAdv::set`; las líneas con `#` adelante son comentarios [J]): `news_notify_complete=true` avisa cuando se termina un edificio, un entrenamiento, un arma o un barco:
  «Tu mercado ya está construido.» Salen traducidos en español y alemán; en los otros cinco idiomas, los 25 avisos siguen en inglés (I-27) [J]. No figura en la pantalla de Opciones. Velocidad inicial: `game_new_default_frame_speed` (12) en partida nueva y `game_load_default_frame_speed` (9)
  en entrenamientos, escenarios y al cargar desde el menú principal; al cargar dentro de una partida vuelve la velocidad con la que se guardó [J] (guardada en pausa, la opción es la velocidad al reanudar [C]). El 3D hace lo mismo. `mp_service_addr` es el servidor de multijugador.

## 7. Pantallas: quién las dibuja y cómo llegar

Coordenadas de 800x600. **ok** = clic hecho y resultado visto; **cód** = rectángulo leído, sin probar.

| Pantalla | Código | Cómo llegar y usarla |
|---|---|---|
| Menú principal | `OGAMMAIN.cpp:61` | un jugador 400,230 ok · multijugador 400,283 ok · enciclopedia 400,340 ok · salón 400,397 ok · créditos 400,452 ok · salir 400,510 ok · idioma 90,575 ok: abre la lista, en x=400 English 253, Español 287, Deutsch 321, Français 355, Polski 389, Português 423, Русский 457, Esperanto 491; Esc o clic derecho la cierra |
| Un jugador | `OGAMMAIN.cpp:404` | entrenamiento 400,230 ok · nueva 400,283 ok · cargar 400,341 ok · escenario 400,397 ok · cancelar 400,452 ok |
| Partida nueva | `OGAMSING.cpp:150+` | solapas 157/300/440/585 en y=157 ok · START 275,555 ok · CANCEL 523,561 ok |
| ↳ Básica | `:178-267` | raza x=222+78i, y=205/237 · color x=195+35i, y=287 · rivales: `+` 611,287 y `−` 647,287 · dificultad x=205+78i, y=335; todo ok |
| ↳ Avanzada I | | **Map I.D. 640,243** ok: End, 14 BackSpace, escribir número. `./sk jugar nueva --semilla 12345` da el mismo mapa que escribir 12345 acá ok |
| Entrenamiento | `OTUTOR2.cpp:96` | 13 lecciones, 5 a la vista: renglón i en y=313+44(i-1) ok · bajar una 762,500 ok · START 205,553 ok · Esc cierra ok; texto en partida `OTUTOR.cpp:466`. **Atajo para ver paneles y reportes con datos:** la 3 trae mercado; la 4, caravanas; la 6, posada; la 7, fábrica y seis espías; la 9, investigación en curso; la 10, fábrica de guerra; la 11, puerto; la 12, torre de la ciencia; la 13, guarida y quince espías; todo ok |
| Escenarios | `OGAMSCE2.cpp:169` | START 460,552 ok · CANCEL 613,546 ok · **Esc no cierra**, borra el nombre |
| Guardar / cargar | `OGFILEA.cpp:185` (`GameFileArray::menu`) | S o L ok · guardar nueva 295,485 ok, después **Return**: el aviso "Partida guardada con éxito" se come las teclas hasta cerrarlo · cargar 160,485 ok, después Return (desde el menú principal entra sin aviso) · primera partida guardada 300,239 (al guardar; el casillero vacío está arriba) y con ella elegida: sobrescribir 160,481 y borrar 390,481 ok, preguntan |
| Menú de partida | `OINGMENU.cpp:71` | MENU 756,27 ok; opciones en x=287: Options 238 ok, Save 272 ok, Load 306 ok, Training 340 ok, Retire 374 ok, Quit to Main 408 ok, Windows 442 ok (pide confirmar), Continue 476 ok; F10 también lo abre; Return confirma |
| Opciones | `OOPTMENU.cpp:93` | tecla O · RETURN 283,543 ok · Esc ok · CANCEL 500,543 ok (vuelve también al idioma anterior) · idioma 478,48 ok: la misma lista, 56 píxeles más arriba (English 197, y uno cada 34) |
| Reportes | sección 5 | Kingdoms 34,16 ok · Technology 100,36 ok · el resto por F1..F9 ok |
| Modos de mapa | `OWORLD_M.cpp:120` | 605 / 650 / 692 en y=27 ok · minimapa 680,150 mueve la cámara ok |
| Enciclopedia | `OGAMENCY.cpp:142` | clases x 14..159, y=14+30(c-1) ok · temas y=236+31(c-1) ok · RETURN 85,572 ok · pasa sola a los 60 s [A] |
| Salón, créditos | `OGAMHALL.cpp:148`, `OGAMCRED.cpp:47` | clic vuelve ok · clic avanza y Esc vuelve ok |
| Multijugador | `OGAMEMP.cpp:1018`, `:1212` | nueva 400,283 ok · LAN 400,100 ok · CANCEL 605,559 ok; Esc no cierra, borra el nombre |
| ↳ crear o unirse | `Game::mp_select_mode` | CREATE 200,555 ok, pide nombre y contraseña: Return acepta · JOIN 400,555 ok · CANCEL 605,559 ok, vuelve al menú principal |
| ↳ lista de partidas | `Game::mp_select_session` | se actualiza cada 5 s · partida n en y=180+44(n-1) ok y después JOIN 400,555 ok · "Escribir dirección" ofrece `localhost`: Return conecta, y si la sala tiene contraseña la pide cuando el anfitrión rechaza la primera vez (T-19) |
| ↳ sala | `Game::mp_select_option` | solapas 157/300/440/585 en y=245 ok · lo demás, como en Partida nueva corrido (GameOptionLabels.cpp, `multi_shift`) · Map I.D. 640,302 ok · READY 200,555 ok · START 400,555 ok, sólo quien la creó y con todos listos · CANCEL 605,559 ok |
| ↳ sala de una partida guardada | `Game::mp_select_load_option` | multijugador → cargar 400,341 ok → partida 300,180 → Load 160,482 ok → igual que una nueva; hace falta que todos carguen el mismo `.SVM`. Se guarda con S, sin preguntar nombre |
| Fin de partida | `OGAMEND.cpp:78` | Retire → Return → estadísticas → clic → puntaje → clic → salón → clic → menú, ok · derrota sin jugar: `./sk jugar nueva --velocidad 99`, esperar hasta ver la lámina de derrota (12 a 14 s) y 3 clics → "¿Quieres seguir?" Sí 376,314 · No 413,314 ok |

### Recorrido comprobado: del menú a un fuerte en construcción [J]

Con Map I.D. 12345, opciones por defecto (normandos) y ventana de 800x600:

1. 400,230 → 400,283 → 300,157 → campo 640,243 → escribir `12345` → START 275,555; el mapa aparece en 1 s.
2. Pueblo Rouen 350,340. Botones del panel: reclutar 609,489; entrenar 661,489.
3. Entrenar → Construction 680,314 → **mover el mouse a 100,500** → tecla 8 unos 14 s → tecla 0.
4. Obrero 370,448 → B → Fort 635,295 → lugar libre 200,480 → velocidad 5 unos 12 s: aparece la obra.
5. Fuerte del rey 560,345 (en 520,360 está el ícono de enlace y no selecciona). Clic derecho cancela un comando pendiente.

Menú de construcción: dos columnas de 99x60 desde 586,265, paso 102x63 (`OUNITIF.cpp:881`); el nombre lo escribe `put_build_label` (`ArtLabel.cpp`). Orden normando: fuerte, mina / fábrica, mercado / torre, guerra / posada, puerto. Volver: 609,558. La unidad recuerda el menú abierto: al elegirla de nuevo aparece ahí [J].
La posición del obrero depende de cuánto se simuló: mirar la captura antes del clic. No dejar puesta la **tecla 9** (velocidad máxima; no es `-speed 9`, que son 9 pasos/s): en segundos el reino perdió solo [J].

### `./sk recorrer`: todas las pantallas de una vez [J]

Saca 100 pantallas por idioma y arma láminas; es, de y ru juntos tardan unos 45 s (24-12-2026, con la PC cargada). Código y árbol de pantallas: `herramientas/recorrido.py`.

```bash
./sk recorrer                                          # es, de y ru enteros
./sk recorrer --lista                                  # el nombre de cada pantalla
./sk recorrer --solo "reporte-*,panel-pueblo" --idiomas es
./sk recorrer --salida capturas/antes                  # antes de un cambio...
./sk recorrer --comparar-con capturas/antes            # ...y después: qué pantallas cambiaron, dónde, y láminas antes | ahora | diferencia
./sk recorrer --comprobar                              # dos vueltas que tienen que coincidir
./sk recorrer --cortes                                 # además, qué textos no entran; suma la partida extrema y los 51 carteles
```

- Quedan en `capturas/recorrido/IDIOMA/NOMBRE.png`. `lamina-IDIOMA.jpg` sirve para ubicarse; las de `laminas/`, de 12 pantallas, se leen con Read.
- **Falta** = no se pudo llegar (se intenta dos veces, y queda la foto en `fallas/`). **Sospechosa** = se parece más a otra pantalla que a la misma en otro idioma. Con cualquiera de las dos sale con error.
- La parte de adentro usa una partida guardada en pausa, `pruebas/recorrido/` (reino japonés de «Elena», 26 de septiembre de 1006, con todos los edificios, espías, barco y ser superior). La arma el programa `ejemplo` de esa carpeta (C++), con la IA jugando; si cambia
  el formato de las partidas: `./sk recorrer --rehacer-partida`. **El nombre «New Player» no aparece adentro**: se ve en `nueva-1-basica` y `lista-escenarios`.
- **Partida extrema** (`EXTREMA.SAV.gz`, I-12): la misma, con los nombres más largos y los números más grandes que puede dar el juego, y todo en los mismos lugares. Sus pantallas se llaman `extremo-…`; salen con `--cortes` o si se piden por nombre. Desde T-44 también se puede jugar: es una partida posible, y `ejemplo.cpp` tiene que seguir dejándola así.
- **`--cortes`** lista los textos cortados, partidos, encimados, pegados (menos de 2 px), tapados, que cruzan un panel o que pisan una casilla, con la función que los escribió, y termina con error si hay alguno. Lo mide el propio juego (05 §7).
- Sumar una pantalla es agregar un renglón a `TRAMOS`: cómo se entra desde la de arriba y cómo se vuelve. Las 65 láminas de la enciclopedia van sólo si se piden: `--solo "enciclopedia-lamina-*"`; los carteles de lecciones y escenarios (`cartel-*`), si se piden o con `--cortes`.
- Los 6 juegos son en total: si otra copia del repo está recorriendo, se turnan.

**Qué puede cambiar entre dos corridas** (todo lo demás tiene que ser igual píxel por píxel; dos vueltas seguidas de 261 capturas: 0 distintas):

| Pantallas | Zona | Cuánto se perdona | Por qué |
|---|---|---|---|
| paneles de pueblos y edificios con enlaces, `ayuda-boton`, `panel-espia`, `panel-barco*` | mapa grande (0,56 a 575,599) | 1,5 % de la zona; medido 1,1 % | líneas de enlace que corren, y barcos que se hamacan, también en pausa |
| `entrenamiento-en-juego` | minimapa | 1,5 % | recuadro de la cámara |
| todas las de partida | borde del recuadro de la cámara | entero | el recuadro titila |
| todas | punta del mouse (x≥790, y≥590) | entero | no siempre queda en el mismo píxel |
| `enciclopedia-*` | cualquiera | 6 píxeles sueltos; medido 3 | restos del mouse en el botón tocado |

**Punto ciego:** en las de la primera fila, un texto escrito sobre el mapa que cambie poco (un rótulo «(Espía)», la línea de noticias, el lado izquierdo de `ayuda-boton`) no figura en `--comparar-con`. Mirarlo en `partida-mapa`
y `ayuda-emergente`, que se comparan exactas, o en la lámina.

**El final** (`--solo "fin-*"`): retirarse, ganar por población, perder porque un rival llegó antes y perder por plazo. Las tres últimas son la misma partida a un día de terminar: `finales.json` tiene los pocos bytes que cambian, y se rehace junto con ella. No están los textos de las otras metas, de rendirse ni de quedarse sin reino.

**No las saca, porque no hay cómo repetirlas o hacen falta otras partidas:** entrar a la sala de otro, y los avisos que tapan la partida (guardada con éxito, menús de voz).

**Jugar la partida de ejemplo:** desde I-28 se puede; antes se caía a los pocos segundos de sacarle la pausa. Si se arma una partida a mano:
- un reino de persona lleva vacías las listas `ai_*_array`, y cada espía la raza que tiene anotada su pueblo;
- un trabajador se cambia entero: `race_id`, `unit_id` y `name_id`. Al salir del edificio la raza sale de `unit_id`, y si no coincide el pueblo descuenta a otro y termina vacío con gente adentro (T-44);
- un barco sólo para en puertos, y en una mina o una fábrica la carga va elegida, no en automático.

`python3 pruebas/recorrido/azar.py` la juega 20 veces con órdenes al azar (10 s). Correrlo después de `--rehacer-partida`; `./sk probar azar`, que está en `todo`, corre siete. Para saber qué estados el juego da por imposibles, sirve compilarlo en otra carpeta con `--enable-debug` y cargar la partida: prende los `err_when`.

Para que «Cargar» funcione desde afuera del recorrido hace falta también `HALLFAME.DAT`, que recuerda cuál fue la última partida; si no, primero hay que elegir el renglón.

### Trampas al automatizar

- Mover el mouse mientras se carga una partida cerraba el juego (SIGSEGV en `Power::find_pointing_type`): la lectura atiende eventos (`read_book_mark` llama a `sys.yield`) y la partida guardada prendía el mouse con el mapa leído y las unidades todavía no.
  Corregido (T-21): `power.enable_flag` y `win_opened` ya no se toman del archivo. Para volver a forzarlo: parar con gdb en `Tutor::read_file`, encolar movimientos sobre todo el mapa y seguir [J].
- **Dos clics en menos de 0,3 s cuentan como doble aunque sean en lugares distintos** (`OMOUSE.cpp`, `click_threshold`), y `single_click` ignora el segundo [J].
- El juego saca **un evento de mouse o teclado por vuelta** (uno cada dos en los reportes), y al soltar un botón mira si el mouse sigue encima: si se lo saca enseguida, el clic se cancela [J]. En el minimapa, la cámara va adonde está
  el mouse mientras el botón está apretado, no adonde se apretó.
- **Nada quita la selección**: clic en pasto vacío deja el panel como estaba. Y las marcas de enlace de un pueblo o edificio elegido tapan a los vecinos: para elegir otro, pasar antes por una unidad [J].
- Con el mouse quieto, el juego lo redibuja en su vuelta siguiente: moverlo unos píxeles y esperar a verlo ahí es la forma de saber que ya leyó todo. No vale en salón, créditos y fin de partida, que no lo dibujan.
- La partida se abre en pausa con `--config game_load_default_frame_speed=0`.

- **La ayuda se come el evento siguiente** si el mouse queda quieto sobre un botón [J]; se vio perder un clic y la tecla F5. Moverlo a una zona vacía antes de pulsar teclas.
- El clic debe durar ~0,1 s; `./sk clic` ya lo hace.
- `./sk escribir "Ñandú Größe Иван"` pone y saca solo el teclado de cada letra (el de la pantalla virtual es `us`). `./sk tecla` no: una letra que no está en ese teclado llega como texto, a un campo, pero no como atajo.
- **Cierre pedido desde afuera** (SIGTERM, cerrar la ventana, Alt+F4): pone `signal_exit_flag` en 1 y cada bucle de pantalla tiene que mirarlo. Con SIGTERM salen solas, en menos de 0,1 s y con código 0, todas las pantallas visitadas
  de esta tabla, los reportes, los avisos y las preguntas (`Box::ask_button` responde el segundo botón), y desde la 2.15.7 también el menú de partida y Opciones [J]. Desde T-09, también Cargar en partida (con la lista, sin partidas guardadas y con el aviso de cargada) y la ayuda emergente [J].
- Comparar siempre con `== 1`: el 2 es "volver al menú principal", y `Game::game_end` y `Sys::load_game` ya lo tienen puesto mientras muestran sus pantallas.
- `./sk cerrar` avisa, muestra el registro y sale con código 1 si el juego terminó mal (una señal o un código distinto de 0) o si a los 3 s no obedeció y hubo que matarlo: "cerrada A LA FUERZA" [J].
- Matar el Xvfb antes que el juego produce "X connection broken" y volcado de memoria; no es un error del juego [I].

## 8. El menú cortado de `shots/menu_8.png`

Reproducido en Xvfb de 1280x960 [A]:

| Caso | Resultado |
|---|---|
| Sin `-win`, sin gestor de ventanas | SDL cree tener 1280x960 (escala 1,6), pero la ventana X real sigue en 1024x768+128+96: se ve recortado |
| Igual, con `vga_full_screen_desktop=false` | peor: ventana real de 800x600 con la misma escala |
| Con `-win` | escala 1,28, menú completo |
| Sin `-win`, con gestor de ventanas (metacity) | ventana 1280x960 y menú completo |
| Ventana 1280x720 | bandas negras a los lados y clics bien ubicados; con `vga_keep_aspect_ratio=false`, estirado |

La pantalla completa es el valor por defecto (`ConfigAdv.cpp:325`). En pruebas usar `-win` o `vga_full_screen=false`; `./sk` abre a 800x600.

## 9. Qué reemplazar

**Para alta resolución o para otro motor, en este orden [I]:**

1. **Separar paso y dibujo**: sacar `disp_frame` de `Sys::process`. Los 20 `vga.flip` son en su mayoría bucles modales; con un motor externo tienen que volverse estados. El peor es `Game::game_end`: espera un clic **dentro** del paso de simulación (01, sección 7).
2. **Separar "qué muestra" de "cómo se dibuja"** en cada panel: datos y acciones por un lado, disposición por otro. Hoy `detect_*` ejecuta la orden (cola, dinero, red) en el mismo lugar donde mira el rectángulo.
3. **Mundo**: se tira todo `ZoomMatrix` y `put_bitmap_clip*`; se conserva la conversión pantalla→casillero como interfaz, porque `OPOWER` y `OWORLD` seleccionan por casillero.
4. **Minimapa**: textura generada desde `Location`, con tres modos.
5. **Textos**: fuentes vectoriales con UTF-8 y cajas que midan el texto. Resuelve también los recortes de la etapa 1.
6. **Imágenes**: 20 fondos de 800x600 en `I_IF`, `I_MENU`, `I_MENU2` e `I_ENCYC`, más 19 láminas en `data/IMAGE`; 139 entradas en `I_BUTTON`. Los que llevan texto pintado se rehacen como fondo limpio + texto (lista en `06`).

**Se conserva:** acciones de `Power`, comandos de unidades y edificios, `news_array`, tablas de ayuda, `KEYEVENT_*` como lista de acciones.
**Camino corto si se quiere 2D nítido antes del 3D [I]:** superficie de 32 bits a 2x o 3x con coordenadas lógicas de 800x600, cambiando primero sólo fuentes y paneles. No toca `ZOOM_LOC_*` ni la simulación.

## 10. Sin verificar

Multijugador por 7kfans.com · menús de soborno y de espías en edificio y unidad (el del pueblo sí se vio) · cambiar valores en Opciones ·
pantalla completa en el escritorio real · Windows · lo marcado "cód" y [A].
