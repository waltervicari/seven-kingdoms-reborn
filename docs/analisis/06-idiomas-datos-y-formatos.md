# 06 — Multiidioma: datos, imágenes con texto y formatos de archivo

Rutas relativas a `juego/` (`src/…`, `data/…`) salvo que se diga otra cosa. Fuente 2.15.7; líneas del árbol en `03433b1`.
Medido con `herramientas/recursos.py` el 23 y 24-12-2026. Marcas: **[V]** verificado (código leído, script o juego abierto), **[I]** inferido. Conteos repetidos por un revisor; la transcripción de las imágenes, sólo por muestra.

## 1. Lo que hay que saber

1. **Casi todo el texto de los archivos de datos ya pasa por gettext y está traducido en `es.po`** [V]: ayuda, tutorial,
   escenarios y nombres de tablas suman ~14.000 palabras. No hay que inventar otro sistema.
2. **Lo que sigue en inglés está dibujado en las imágenes** [V]. Con `LANG=es_AR.UTF-8` y `es.mo`, el juego muestra
   párrafos en español junto a SINGLE PLAYER, START, Basic Options, Kingdoms, Military, etc. Son 744 frases en
   222 imágenes; sin repetidas, 428 frases y 2.910 palabras. Más del 80 % de esas palabras es la enciclopedia.
3. **La enciclopedia entera (65 láminas) es foto + prosa pintada**. No existe como texto en ningún archivo. La
   transcripción completa está en `TEXTOS_DIBUJADOS`, al final de `herramientas/recursos.py`, lista para volverla msgid.
4. El `.pot` está al día desde I-01 y trae todos los textos de datos. Para regenerarlo, receta en el documento 05, §3.
5. Los formatos de imagen, texto y tabla están descifrados: 10.549 imágenes decodificadas, 0 fallos. La lámina CHINESE extraída coincide
   con la captura del juego en 353.664 de 353.664 píxeles; `M_MAIN` sólo difiere donde estaba el cursor.

## 2. Textos fuera del código

`python3 herramientas/recursos.py textos --idioma es --faltan --csv salida.csv` (0,2 s) da esta tabla y el detalle:

| Origen | Textos | Palabras | En `.pot` | En `es.po` | Dónde se traduce |
|---|---:|---:|---:|---:|---|
| `RESOURCE/HELP.RES` (ayuda emergente) | 205 | 2.061 | 205 | 200 | `OHELP.cpp:147,185` |
| `RESOURCE/TUT_TEXT.RES` (pasos del tutorial) | 269 | 8.571 | 269 | 269 | `OTUTOR.cpp:290` |
| `RESOURCE/TUT_INTR.RES` (introducción) | 13 | 560 | 13 | 13 | `OTUTOR2.cpp:275` |
| `RESOURCE/TUT_LIST.RES` (DBF, campo DES) | 13 | 21 | 13 | 13 | `OTUTOR2.cpp:314` |
| `SCENARIO/*.SCT` (23) y `SCENARI2/*.SCT` (15) | 76 | 2.728 | 76 | 76 | `OGAMSCE2.cpp:384,400,452` |
| `STD.SET`: RAW, UNIT, RACE, FIRM (4 campos), MONSTER | 91 | 101 | 91 | 91 | `OUNIT.cpp:771`, `OFIRM.cpp:479-494`, `ORAWRES.cpp:261`, `OR_TECH.cpp:381` |
| `STD.SET`: TOWNNAME (nombres de aldeas) | 473 | 498 | — | — | nombre propio, no se traduce |
| `STD.SET`: RACENAME (nombres de personas) | 2.125 | 2.288 | — | — | nombre propio, no se traduce |
| Sin uso en pantalla: HEADER.DES, UNIT2, RACE.ADJECTIVE, títulos de TUT_TEXT | 30 | 40 | | | ignorar |
| Manual `doc/main.tex` + `doc/src/*.tex` (LaTeX) | — | ~33.500 | no | no | fuera del juego; hoy sólo en inglés |

- `.SCN`, `.TUT` (partidas) y `config.txt` no llevan texto traducible. Los nombres de jugador guardados ("Trevor") son datos.
- `data/SOUND` y `A_WAVE*.RES` son efectos (WAV PCM); por los nombres no hay voces [I], no se escucharon.
- Créditos: los cargos (traducibles) y los nombres (fijos) de las páginas 1-4 están en la tabla de `CreditText.cpp`; la 6 escribe además los de `disp_credits_6` (`OGAMCRED.cpp`).

**Sin traducir en `es.po`, visibles en pantalla** [V]: ayudas `REPAIRQ`, `MK_RSTKF` y `MK_RSTKS` (título y texto); del código: None,
Restock From, Ordos, 4th, Small, Medium, Large y dos avisos de rayo al rey. Son 6 dudosos y 8 vacíos. I-01 sumó al `.pot` los 25
avisos de obra, entrenamiento y arma terminada (`ONEWSENG.cpp:1737-1810`), que sólo salen con `news_notify_complete=true`, y 10 textos del código:

| Tras regenerar (1.679 mensajes) | es | eo | pl | ru | fr | de | pt_BR |
|---|---:|---:|---:|---:|---:|---:|---:|
| traducidos / dudosos / vacíos | 1631/36/12 | 1631/36/12 | 1619/45/15 | 1563/101/15 | 1569/38/72 | 535/1099/45 | 253/408/1018 |

**Defectos vistos con el juego en español** [V, captura]:
- ~~`OINGMENU.cpp:164` mostraba `land_mass_msg[]` sin traducir: "I.D. del mapa: … Medium"~~ (I-01).
- `OGAMSCE2.cpp:473`: "Puntuación de bonificación:" no entra entre x+530 y la casilla en x+675 y el número no se ve.
- ~~"New Player" era un literal~~ (I-01; cómo funciona, en el documento 05, §5).

**Codificación** [V]. Los datos son ASCII salvo 3 nombres: "Rémy" y "Demokoön" en cp437 (los convierte
`Misc::dos_encoding_to_win`, `OMISC.cpp:901`, llamado sólo en `ORACERES.cpp:170`) y "Yaxchilán" en Latin-1.
`LocaleRes::conv_str` toma como Latin-1 lo que no es UTF-8, así que se pueden mezclar con una frase traducida (05 §4.2).

**`RESOURCE/LOCALE.RES`** (DBF, leído por `LocaleRes::set_language`) sólo tiene `en`, `ru` (88595), `pl` (88592)
y `eo` (88593). `es`, `de`, `fr` y `pt_BR` usan ISO-8859-1 y las fuentes base, que alcanza: `FNT_*` base trae
los 223 caracteres 33-255, con ñ ¿ ¡ y tildes. El cambio de idioma en caliente está en 05 §2.

## 3. Imágenes con texto dibujado (lista completa)

Leídas a ojo en láminas. U/D = botón suelto/apretado. El texto exacto por imagen está en `TEXTOS_DIBUJADOS`.
**Lo que ya escribe el juego sobre imágenes limpias:** las listas de `arte/interfaz/activas/` dicen cuáles. Botones de construcción, "Your Name:", carteles y
salón de la fama se escriben desde `ArtLabel.cpp`, los créditos desde `CreditText.cpp` (I-09 e I-11) y la enciclopedia desde `EncyPlate.cpp` (I-10).

| Grupo (sin pantallas muertas ni repetidas) | Frases | Ya traducidas en `es.po` | Faltan | Palabras que faltan |
|---|---:|---:|---:|---:|
| Interfaz (I_MENU, I_MENU2, I_IF, I_BUTTON, I_SPICT, I_ICON) | 167 | 33 | 134 | 266 |
| Carteles de tutorial y escenarios | 51 | 51 | 0 | 0 |
| Créditos y salón de la fama | 25 | 0 | 25 | 58 |
| Enciclopedia (marco + 65 láminas) | 191 | 38 | 153 | 2.356 |

**Ya sin inglés pintado (I-06):** `MAINSCR`, `SCROLL-*`, `MENU-*`, `SWRD-1*` y `SWRD-2*`. El texto lo escriben `Sys::disp_view_mode_name` y
`paint_button_menu` (`OSYS2.cpp`) y `put_sword_label` (`OGAMMAIN.cpp`). `SWRD-4*` sigue pintada: sólo la usa la versión DEMO, que no se compila.

Los grupos suman 434 y no 428: cada uno quita sus repetidas por separado y hay frases en más de un grupo. De las que faltan, Small, Medium,
Large y None ya son msgid del `.pot`, sin traducir.

### `RESOURCE/I_MENU.RES` (16; 10 de 800x600) e `I_MENU2.RES` (4 de 800x600)
`I_MENU2` se dibuja encima y tapa por completo `MPG-PG1`, `MPG-PG2`, `MPG-BSC` y `SPG-BSC` de `I_MENU` (`OGAMSING.cpp:523-528`,
`OGAMEMP.cpp:1077-1081, 1787-1788, 2726-2731, 4633-4638`): esas cuatro no se ven nunca [V].
Desde I-08 las demás van limpias y el texto lo escribe el juego desde la tabla de `GameOptionLabels.cpp`; la columna de abajo es lo que tenían pintado.

| Imagen | Texto |
|---|---|
| I_MENU2 `MPG-PG1` | Your Name: · Saved Game File Name: (los renglones los escribe el código) |
| I_MENU2 `MPG-PG2` | Available Games |
| I_MENU2 `SPG-BSC`, `MPG-BSC` | solapas* · Your Nationality: Chinese, Egyptian, Greek, Japanese, Maya, Mughul, Norman, Persian, Viking, Zulu · Your Color · Computer Controlled Kingdoms · Difficulty: Level I-V, Custom · Terrain: Standard, Snow, Badlands · Land Mass: Small, Medium, Large · (SPG) Your Name |
| `SPG-O1`, `MPG-O1` | solapas* · World Map: Explored, Unexplored, Map I.D. · Fog of War: On, Off · Human's / Computer's Treasure: Small, Medium, Large, Very Large · Computer's Aggressiveness: Low, Medium, High, Very High · Fryhtans: None, Defensive, Offensive · Random Kingdoms: Yes, No |
| `SPG-O2`, `MPG-O2` | solapas* · Natural Resources at Start · Natural Resources Nearby? Yes, No · Independent Villages: Few, More, Many · Independent Village Resistance: Low, Medium, High · New Villages Emerge? · New Kingdoms Emerge? Yes, No · Random Events: Never, Seldom, Occasional, Frequent |
| `SPG-GOAL`, `MPG-GOAL` | solapas* · A Kingdom will achieve Victory when: It Defeats all other Kingdoms · All Fryhtans have been Destroyed and it achieves the highest Fryhtan Battling Score · It achieves a Population of · It reaches an Economic Score of · It reaches a Total Score of · The Goal must be achieved within … Years |
| `TOP-NSPG`, `TOP-NMPG`, `TOP-LMPG` | NEW SINGLE PLAYER GAME · NEW MULTI-PLAYER GAME · LOAD MULTI-PLAYER GAME |
| `NEWWORLD` | A New World is being Created ... |
| `NMPG-RCH`, `NMPG-1BD` | sin texto |
| tapadas: `MPG-PG1`, `MPG-PG2` | IPX / TCP/IP Network, Modem, Direct Link + explicación de cada uno; Game 1-6 |

\* Solapas: Basic Options, Advanced Options I, Advanced Options II, Goals, Difficulty; en `MPG-*` además "Messages:".

### `RESOURCE/I_IF.RES` (22)

| Imagen | Texto | Se dibuja en |
|---|---|---|
| `MAINSCR` | Kingdoms, Villages, Economy, Trade, Military, Technology, Espionage, Ranking | `OINFO.cpp:115` |
| `M_MAIN` | SEVEN KINGDOMS / ANCIENT ADVERSARIES (marca, sigue pintado); Copyright 1997/98 Trevor Chan & Enlight Software, que desde I-29 escribe `put_main_screen` con su letra original (`FNT_COPY.RES`, `herramientas/letras_copyright.py`) | `OGAMMAIN.cpp`, tres menús |
| `SWRD-1`, `-1B`, `-1C` | SINGLE PLAYER, MULTI-PLAYER, ENCYCLOPEDIA, HALL OF FAME, CREDITS, QUIT | ídem |
| `SWRD-2`, `-2B`, `-2C` | TRAINING, NEW GAME, LOAD GAME, SCENARIO, CANCEL (también para multijugador, `:725-749`) | `OGAMMAIN.cpp:468-503` |
| `SWRD-4`, `-4B` | TRAINING, SCENARIO, LOAD GAME, QUIT. Sólo con `DISABLE_SINGLE_PLAYER_NEW_GAME` | `OGAMMAIN.cpp:479,491` |
| `GAMEMENU` | logo; Options (O), Save Game (S), Load Game (L), Training, Retire, Quit to Main Menu, Quit to Windows, Continue Game | `OINGMENU.cpp:142` |
| `LOADGAME` / `SAVEGAME` | Load, Cancel / Save, Save New, Delete, Cancel | `OGFILEA.cpp:341` |
| `OPTIONS` | Sound Effects Volume, Music Volume (Silent, Low, High); Play Music (7 pueblos); Help: None, Brief, Detailed; Reports Background: Opaque, Transparent; Display News: All, Major; Show Unit Identities: Always, Under Cursor; Game Speed (Paused, Low, High); Scrolling Speed; Show Unit Paths: No, World Map, Main Map, Both | `OOPTMENU.cpp:223` |
| `SCENARIO` | Your Name: | `OGAMSCE2.cpp:285` |
| sin texto | TUTORIAL, COL_DOWN, ADV_DOWN, BAS_DOWN, GAM_DOWN, MENU-DWN, SLIDBALL | |

Las teclas (O), (S) y (L) van pintadas: al traducir hay que mantener la letra o cambiar también el atajo.

### `RESOURCE/I_BUTTON.RES` (139; 46 con texto)
- U/D: `MENU-` MENU, `START-` START, `CANCEL-` CANCEL, `CREATE-` CREATE, `JOIN-` JOIN, `READY-` READY, `RETURN-` RETURN.
- `CANCEL1` Cancel, `SAVE` Save, `SAVE-NEW` Save New, `DELETE` Delete, `LOAD` Load.
- Construcción (`OUNITIF.cpp:1669-1687`): `F-2` Factory, `F-3` Inn, `F-4` Market, `F-5` Fort, `F-6` Mine, `F-7` Tower of Science,
  `F-8` War Factory, `F-9` Harbor, `F-1-1` a `F-1-10` Seat of Power (una por pueblo).
- Pergaminos de informes (`OSYS2.cpp:870-881`): `SCROLL-1` a `-8` Kingdoms, Villages, Economy, Trade, Military, Technology,
  Espionage, Ranking; `SCROLL-B` los ocho juntos.

### Otros
- `I_SPICT.RES`: `SCROLL-C,P,J,N,V,M,G,Z,E,I` llevan la inicial del pueblo: C, P, J, N, V, **My**, G, Z, E, **Mg**. Desde I-24 están limpias y la inicial la escribe `src/IconInitial.cpp` (la mide `./sk probar etiquetas`) sobre la copia en memoria.
- `I_ICON.RES`: `AUTOPICK` "A" (Automatic: la caravana o el barco junta todo lo que sobra en esa parada), `NOPICK` "N" (Nothing: no junta nada). Igual que las anteriores (I-24).
- `TUT_PICT.RES` (13 carteles, `OTUTOR2.cpp:248`): 10CAPTUR Capturing Villages · 1BAS_MIL Military · 2BAS_ECO Basic Economics ·
  2B_TRADE Trade · 3RESEARC Research · 4WEAPONS Weapons · 5BAS_NAV Ships · 6SEATRAD Seaborne Trade · 7MERCENA Mercenaries ·
  8FRYHTAN Fryhtans · 9SEATPOW Seats of Power & Greater Beings · LOYALTY Loyalty & Reputation · SPYING Espionage.
- `SCENARIO/*.SCP` y `SCENARI2/*.SCP` (38 carteles de 758x142, `OGAMSCE2.cpp:277`): cada uno lleva pintado el título de su `.SCT`,
  ya traducido en `es.po`. El juego lo escribe con ese mensaje; un escenario hecho por un jugador conserva el de su imagen. Las miniaturas también traen nombres de aldeas (Memphis, Fukui…).
- `IMAGE/HALLFAME` HALL OF FAME · `CREDITS1` a `CREDITS4` cargos y nombres · `CREDITS6` Seven Kingdoms Fans. `MAINMENU.ICN` es una
  publicidad vieja sin uso; `CREDITS5` no existe (sólo `FRENCH`). `RESULTS`, `LOSEGAME` y las 10 imágenes de pueblos no tienen texto.
- Sin texto: sprites, edificios, terreno, íconos de unidades, cursores, materias primas.

### Enciclopedia: `I_ENCYC.RES` (marco) + `ENCYC/` (55) + `ENCYC2/` (10)
Botones del marco: Peoples, Weapons, Ships, Structures, Seats of Power, Greater Beings, Fryhtans, RETURN, y las sublistas `B_PEOP`,
`B_WEAP`, `B_SHIP`, `B_STRUCT`, `B_GBEING`, `B_FRYH`, `B_FRYH2`, `B_FRYH3`. Láminas (`OGAMENCY.cpp:430-600`, pintadas en 174,12):

| Carpeta | Láminas | Palabras | Contenido |
|---|---|---:|---|
| `*/UNIT` | 10 pueblos + 6 armas + 4 barcos | 1.045 | prosa + ficha de combate (daño, demora, nivel) |
| `ENCYC/FIRM` | FACTORY FORT HARBOR INN MARKET MINE SCIENCE WARFACT | 287 | prosa |
| `ENCYC/MONSTER` | 13 fryhtans + STRUCT_1 a 4 (guaridas) | 396 | nombre + prosa; las guaridas, sólo nombres |
| `*/GOD` | 10 seres superiores | 343 | prosa |
| `*/SEAT` | 10 sedes de poder | 297 | "When you have acquired the X Scroll of Power…" + ser invocado |

- Los archivos usan nombres internos: EXPCART = Porcupine, FLAMETHR = Spitfire, F_BALLIS = Unicorn, INDIAN = Mughul, FIREKIN = Wyrm,
  GIANTET = Haubudam, GITH = Pfith, GNOLL = Droog, GOBLIN = Ick, GREMJERM = Doink, HEADLESS = Holgh, HOBGLOB = Broosken,
  LIZARD = Sauroid, LYW = Rattus, MAN = Karrotten, ROCKMAN = Rokken, SKELETON = Deezboanz.
- **El texto ya es una tabla de mensajes** [V]: `src/OENCYTXT.cpp` (I-10), con `ency_text(clase, nombre)`, `ency_title`, `ency_class_title`,
  `ency_label` y `ency_combat_lines`.
- **Las láminas y el marco ya no tienen texto pintado** [V]: `herramientas/limpiar_enciclopedia.py` rehace los 65 `.ICN` (y corrige `FIRM/INN.COL`, que traía negro el blanco del marco) desde el original de git según
  `arte/enciclopedia/zonas.csv` (el marco, `empaquetar.py`). El texto lo dibuja `src/EncyPlate.cpp`: `ency_draw_plate`, `ency_draw_frame` y
  `ency_draw_list`, con la caja de cada lámina en `ency_place_array`. Lo mide `./sk probar etiquetas` y se mira con
  `./sk recorrer --solo "enciclopedia-lamina-*"`. Los originales con letras siguen en `original-2.15.7`.
- **Paletas**: los colores 232 a 254 son iguales en las 65 `.COL` (son los del marco); los demás cambian con cada lámina. Por eso los botones se
  escriben sólo con esos, y la prosa se dibuja después de cargar la paleta de su lámina.
- **De dónde salen los números de las fichas** [V, 19 ataques comparados]: daño = `BASIC_DMG` a `BASIC_DMG+PIERCE_DMG`; nivel = `COMBAT_LVL`;
  demora = `ATTK_DELAY`, y en los ataques de poder (con `CONSUME_P`) los cuadros que tarda en recuperarse la energía gastada,
  `CONSUME_P × 10 / 5`; nivel del escudo = `UNIT.GUARDLEVEL`. Sólo difiere el berserker vikingo: la lámina dice 35 y la tabla 40.
- En el menú principal `unit_res` y `game_set` están cerrados: `ency_combat_lines` los abre y los cierra, como `GameFileArray::menu`.

## 4. Formatos (todo little-endian)

| Formato | Estructura | Código | Archivos |
|---|---|---|---|
| **.RES con índice** (`ResourceIdx`) | u16 n; (n+1)×{char nombre[9]; u32 posición absoluta}; datos. Tamaño = posición siguiente − propia | `ORESX.cpp:65` | I_BUTTON, I_ENCYC, I_ICON, I_IF, I_MENU, I_MENU2, I_SPICT, I_TECH, I_TPICT1-3, TUT_INTR, TUT_TEXT, TUT_PICT, A_WAVE1-2, STD.SET |
| **.RES con índice sin nombres** (`Resource`) | u16 n; (n+1)×u32; datos | `ORES.cpp:60` | sólo I_RAW |
| **.RES sin índice / .SPR** (`ResourceDb`) | {u32 tamaño; datos} repetido. La posición está en un campo binario de 4 bytes (`*PTR`) de un DBF | `ORESDB.cpp:72` | los 97 `.SPR` y los demás `I_*` |
| **Mapa de bits, .ICN, .SCP** | u16 ancho; u16 alto; píxeles de 8 bits crudos o RLE | `imgfun/generic/IB_TD.cpp:71` | todos |
| **Paleta .COL, PAL_*.RES** | 8 bytes de cabecera; 256×RGB de 8 bits (776 bytes) | `OVGA.cpp:230,273` | general: `PAL_STD.RES` (`OSYS.cpp:225`) |
| **DBF** (dBASE III) | 32 bytes (u32 registros en 4, u16 inicio en 8, u16 tamaño en 10); campos de 32; 0x0D; registros con 1 byte de borrado | `ODB.cpp`, `ODB.h` | 31 sueltos + 36 en STD.SET |
| **Fuente FNT_*.RES** | 5×u16 (ancho máx., alto máx., alto, primero, último); por carácter {i8 dy; u8 w; u8 h; u32 pos}; mapas crudos | `OFONT.cpp:145-202` | 26 |
| **.SCN, .TUT, .SAV** | u16 302; cabecera `GameFileHeader` de 302 (empieza con u32 302); i16 versión: 100 en `SCENARIO/*.SCN` y `.TUT`, 200 en `SCENARI2/*.SCN`, 213 en `.SAV`; bloques con marcas 0x1000+n; registros en `OGF_REC.h` (algunos de la versión 100, en `OGF_V1.h`) | `include/OGF_REC.h:70`, `OGFILE.cpp:399,436`, `OGFILE2.cpp:65,122` | 38 + 13 |
| **.SCT** | título / `Difficulty:n` / `Bonus:n` / raya / texto | `OGAMSCE2.cpp:360-400` | 38 |
| **HELP.RES** | `x1, y1, x2, y2` o CÓDIGO / título / texto / `~` | `HelpRes.cpp:95` | 1 |
| **EXPLMASK.BIN, EXPREMAP.BIN** | binario crudo de 512 y 4.096 bytes: borde de lo inexplorado. `recursos.py` no los convierte | `OEXPMASK.cpp:43` | 2 |
| **TUT_TEXT** | 2 renglones que no se muestran; `Button: X` opcional, texto, `~` | `OTUTOR.cpp` (`Tutor::load`) | 13 |

- **RLE** (`include/COLCODE.h:30-35`): sólo comprime transparentes. Byte < 0xF8, literal; `0xF8 n`, n transparentes; 0xF9-0xFF, 256−b
  transparentes. **Ningún byte avisa si está comprimido**: lo sabe quien dibuja (`put_bitmap_trans` o `…_decompress`). `I_BUTTON` mezcla ambos.
  La herramienta deduce por tamaño. Hay 461 crudas y 10.088 comprimidas. Empaquetador original: `tools/icnpack.c`.
- **Índices especiales**: 255 transparente, 0 sombra, 0xF2/0xF3 contorno, 0xE0-0xE7 color del reino (`OGAME.cpp:291-344`: primario
  0xA0+4k, secundario 0xC0+4k; k=0 rojo). Para 3D: 0xE0-0xE7 es la máscara de color de equipo.
- **Paletas**: `IMAGE/` y `ENCYC*/` traen una `.COL` por lámina; el resto usa `PAL_STD`. `PAL_ENC`, `PAL_MENU` y `PAL_WIN` no se usan. `CREDITS6.COL`
  está cortada (713 bytes): `set_custom_palette` pide 768, llegan 705 y los últimos 21 colores quedan sin inicializar.
- **Qué DBF da los nombres**: `.SPR`→SFRAME (acción, dirección, cuadro, desplazamiento); I_FIRM→FBITMAP; I_FIRMDI→FDBITMAP; I_TOWN→TOWNBULD;
  I_WALL→WALL; I_SNOW→SNOWG; I_RACE→RACE; I_UNIT{L,G,K,S,T,U}I→UNIT; I_CURSOR→CURSOR.RES; I_TERNn→TERRAINn; I_TERAn→TERANMn; I_HILLn→HILLn;
  I_PLANTn→PLANTBMn; I_ROCKn→ROCKBMPn (n = `config.terrain_set`).
- **STD.SET** (`GameSet::open_db`, `OGAMESET.cpp:154`): SFRAME 9.048 registros, RACENAME 2.141, SACTION 1.887, TOWNSLOT 1.204, TOWNNAME 483,
  UNITATTK 76, UNIT 44, MONSTER 13, FIRM, RACE y GOD 10, TECH 8. No se abren: HILL, ROCK*, UNIT2, UNITATT2.
- **Los campos DBF son estructuras C de largo fijo** (UNIT.NAME 15, FIRM.NAME 20, RACE.NAME 12): no traducir dentro del DBF.
- **Fuentes**: STD, SAN, MID, SMAL, NEWS, CASA con variantes `_88592/3/5`; elige `Sys::init_fonts` (`OSYS.cpp`). HITP sólo 33-126; BARD no se usa (font_bard abre
  CASA). `FNT_STD_88593` no dibuja 7 códigos que ISO-8859-3 no define. En el texto, `_` subraya, `~` enlaza, `@COLn` pinta el color del reino.
- **Restos sin uso**: en I_FIRM, `FARM_*`, `MAGI_*` y 5 sin nombre se ven como ruido porque son de otra paleta; BAATEZU, MOLDMAN, FPERSIAN,
  FCATAPUL, JA_POWER, V_ARROW y V_SPLASH no figuran en SFRAME.

## 5. Herramienta `herramientas/recursos.py`

```
python3 herramientas/recursos.py listar  juego/data/RESOURCE/STD.SET
python3 herramientas/recursos.py extraer juego/data/SPRITE/NORMAN.SPR /tmp/x/norman      # PNG + _indice.csv con los desplazamientos
python3 herramientas/recursos.py lamina  juego/data/RESOURCE/I_IF.RES /tmp/x/if.png [--nacion 0..8 --zoom N --filtro T --max N]
python3 herramientas/recursos.py textos  --idioma es --faltan --csv /tmp/x/textos.csv
```
- Los PNG salen indexados: conservan el índice original (ida y vuelta exacta en I_MENU). No escribe en `juego/` y **no empaqueta**: para eso está `herramientas/empaquetar.py` (§6).
- `--nacion`: 0 independiente, 1 rojo, 2 azul… 7 marrón; 8 da lo mismo que 0. Los `.SPR` sin fila en SFRAME salen con número.
- Probada extrayendo 19 archivos de todos los tipos y mirando láminas de más de 20, más las 65 de la enciclopedia, `IMAGE/` y los 38 `.SCP`. El revisor extrajo otros 39: 37 bien; los 2 `.BIN` no son imágenes.
- En "imagen …", la columna "en pot" significa que la misma frase ya existe como msgid y se puede reutilizar.

## 6. Cómo sacar el texto de las imágenes (propuesta)

1. **Fondo limpio + texto por código.** Una función única que escriba `_("…")` centrado y achique la letra o corte si no entra; sirve para todos
   los idiomas y sobrevive a la etapa gráfica. Repintar una imagen por idioma multiplica el trabajo por 8 y se tira en la etapa 2.
2. Orden por visibilidad: pergaminos y MENU → espadas → START/CANCEL… → GAMEMENU, OPTIONS → SPG-*/MPG-* → construcción → carteles → enciclopedia.
3. Enciclopedia: **hecha** (I-10), con la foto reconstruida y el texto encima con halo, sin panel.
4. **Hecho en I-20** [V]: 140 imágenes sin letras en `arte/interfaz/limpias/`, con la misma paleta, tamaño y transparencias.
   - `arte/interfaz/rectangulos.csv`: una fila por texto con el rectángulo útil, la alineación, el alto de la letra vieja y sus índices de color.
   - `arte/interfaz/activas/*.lista`: qué imágenes limpias usa el juego. `python3 herramientas/empaquetar.py rearmar` rehace `juego/data` desde el
     original de git; sin nada activo sale byte por byte igual. Si dos ramas chocan en un `.RES`, se vuelve a correr.
   - `python3 herramientas/limpiar_fondos.py hacer` las regenera desde `arte/interfaz/zonas.txt`.
   - Las 65 láminas de la enciclopedia van aparte (I-10, `limpiar_enciclopedia.py`). Sin versión limpia: las cuatro tapadas de `I_MENU`. En `M_MAIN` se borró sólo el copyright (I-29): el título es la marca.
   - Un dibujo tapado por letras chicas se repone entero desde otra imagen que lo tiene igual (`copia:` en `zonas.txt`): así salió el "(Spy)" de `C&D.SCP`, que ahora escribe `put_banner_label` con `font_news` (I-28).
   - Los carteles son capturas del juego: su suelo son losetas de `I_TERNn.RES` sin cambios. `CREDITS1` a `4` son la misma escultura con otro tinte.
5. Riesgo de largo: el español ocupa más. Los pergaminos miden unos 60 px ("Technology" → "Tecnología", "Espionage" → "Espionaje").

## 7. Sin verificar
- Lo ya visto en español está en el documento 09; otros idiomas, en el 05.
- La transcripción es manual y conserva las erratas del original (Cannor, compliment, occasionaly, beserk). La enciclopedia tiene segunda
  lectura (I-10); las demás imágenes, no.
- Las palabras del manual son aproximadas (se quitaron comandos LaTeX con `sed`).
