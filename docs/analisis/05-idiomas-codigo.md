# 05 — Multiidioma: código, fuentes y catálogos

Fuente 2.15.7; líneas del árbol en `03433b1`, salvo §2 y §4, que describen cómo quedó después de I-02, I-03 e I-04. Marcas: **[J]** visto en el juego con capturas, **[M]** medido con comandos, **[C]** leído en el código, **[I]** inferido, sin probar, **[R]** medido después por el revisor. El revisor repitió los catálogos y su regeneración (§3) y la tabla de anchos (§7). §4.4 describe cómo quedó después de I-16.
Datos, imágenes con texto y formatos de archivo: `06-idiomas-datos-y-formatos.md`. Términos: `../GLOSARIO.md`.

## 1. Resumen

1. El código está todo marcado y las listas con `N_()` se traducen al mostrarlas (I-01, §5). El inglés que se ve en pantalla sale de imágenes o de catálogos incompletos, no del código [J].
2. **El juego lee sus catálogos solo** (I-02): elige el idioma por código corto (`es`, `pt_BR`, `es_AR.UTF-8`) y no necesita que el sistema lo tenga instalado ni llama a `setlocale` [M].
3. Lo que el jugador elige dentro del juego (`language.txt`) le gana a todo; después viene `locale=` de `config.txt` [M]. El orden completo está en §2.1.
4. **El idioma se elige en el menú principal y en Opciones** (I-04) y cambia en caliente con `locale_res.set_language("de")`: cambia catálogo, juego de caracteres y fuentes (I-03) [J].
5. Las fuentes son mapas de bits de 8 bits (códigos 33-255). Alcanzan para Europa occidental, central, turco, esperanto y ruso; no para griego, vietnamita, árabe, hebreo, chino, japonés ni coreano [M].
6. En los campos de texto se escribe con las letras que tenga la fuente del idioma: ñ, tildes, ß, cirílico (I-16) [J] (§4.4). Lo que se guarda va en UTF-8.
7. Español y alemán están completos y revisados (I-13, I-14); los demás, en §3.
8. La plantilla tiene 1679 mensajes y se regenera con la receta de §3 (I-01 corrigió `POTFILES.in`, que la dejaba vacía) [M].

## 2. Cómo se elige el idioma

Orden de arranque [C]: `main` (`AM.cpp`) → `sys.set_game_dir()` (hace `chdir` a los datos) → `locale_res.init()` elige según el sistema → `config_adv.init()` lee `config.txt` → `language_menu.load_choice()` aplica la elección guardada; si no hay, `locale_res.set_language(config_adv.locale)` → `Sys::init_objects` llama a `Sys::init_fonts`.

| Pieza | Qué hace |
|---|---|
| `LocaleRes::set_language(código)` (`LocaleRes.cpp`) | cambia todo: catálogo, juego de caracteres, convertidor y, si ya estaban cargadas, las fuentes. Se puede llamar las veces que haga falta. Devuelve 0 y no toca nada si no hay ese idioma. El que está en uso queda en `locale_res.language` (`"es"`, `"pt_BR"`, `"en"`) |
| `LanguageMenu` (`LanguageMenu.cpp`) | la lista de los 8 idiomas, el botón del menú principal, el panel de Opciones y el archivo de la elección. La lista no tiene bucle propio en Opciones: en red la partida sigue mientras está abierta |
| `MoCatalog` (`MoCatalog.cpp`) | lee el `.mo` en cualquier orden de bytes y juego de caracteres (adentro todo es UTF-8), evalúa `Plural-Forms` y busca con contexto (`\004`). No depende del resto del juego |
| `gettext.h` | `_()`, `ngettext()`, `pgettext()` y las demás macros de `gettext-gnu.h` van a `MoCatalog`. `N_()` y xgettext, igual que antes. Sin `ENABLE_NLS` compila y queda en inglés [M] |
| `CharConv` (`CharConv.cpp`) | de UTF-8 al juego de la fuente, con reemplazos propios (§4.2) |
| `Sys::init_fonts()` (`OSYS.cpp`) | carga las fuentes del idioma; se puede repetir |

- **Punteros guardados:** los catálogos no se liberan nunca, hay uno por idioma y se reusa. Lo que un objeto guardó de `_()` sigue siendo válido, pero en el idioma en que se pidió. Las lecciones abiertas (`OTUTOR`) se traducen al dibujarse, y el diálogo diplomático (`TalkRes::update_language`) rehace la pregunta abierta si cambió el idioma. No hay otros textos ya traducidos que se guarden de un cuadro a otro [C].
- **Redibujar:** `set_language` pide redibujar la partida (`sys.need_redraw_flag`). La mayoría de los menús no miran esa bandera: los tiene que redibujar quien cambia el idioma. Repintar no reinicia la conversación diplomática: eso lo hace `Info::reset_nation_talk`, al abrir el reporte Reinos y al cargar una partida [J].
- **Números y simulación:** el juego no importa `setlocale` ni `gettext` (`nm -D`), así que `atof` y `printf` usan siempre punto decimal.

Carpeta de catálogos, en este orden: `./locale` (relativa a la carpeta de **datos**), `$SKLOCALE`, `LOCALE_DIR` compilado (`/usr/local/share/locale`; no existe si se configura con `--disable-fhs`, como los paquetes oficiales). `SKLOCALE` tiene que ser ruta absoluta por el `chdir` [C].
Dentro va `<idioma>/LC_MESSAGES/7kaa.mo` (dominio = `PACKAGE` = `7kaa`).

`RESOURCE/LOCALE.RES` da el juego de caracteres y las fuentes de `en`, `ru`→`88595`, `pl`→`88592` y `eo`→`88593`. Lo que no está (es, de, fr, pt_BR…) usa las fuentes originales en ISO-8859-1.

`config.txt`: líneas `clave=valor`, los booleanos son `true`/`false`, y `#` al principio, con o sin espacios antes, comenta la línea [J]; después de un valor es un error. Una línea inválida se saltea y se avisa en un cuadro (`ConfigAdv::load`). El juego nunca escribe `config.txt`; lo que se guarda desde Opciones va a `CONFIG.DAT`, binario de exactamente 144 bytes (`sizeof(ConfigGF)`, `OCONFIG.cpp:435`). La elección de idioma va aparte, en `language.txt` (un código, `ru`), en la misma carpeta. Las partidas guardan 7 opciones de reglas de `config.txt` (`OGF_REC.h:298`), no `locale` [C].

### 2.1 Qué idioma se elige al arrancar [M]

Gana el primero que tenga catálogo; si uno no existe, sigue con el próximo:

1. `language.txt`, si contiene exactamente uno de los 8 códigos de la lista; si no, se ignora
2. `locale=` de `config.txt`
3. `SKMESSAGES`
4. Variables del sistema, con las reglas de gettext: `LANGUAGE` (lista separada por `:`), y si no, la primera con valor entre `LC_ALL`, `LC_MESSAGES` y `LANG`. Si esa es `C`, `C.UTF-8` o `POSIX`, `LANGUAGE` no cuenta y queda en inglés
5. Sólo si no hay ninguna de esas variables: los idiomas que informa SDL (`SDL_GetPreferredLocales`, SDL 2.0.14 o más nueva). Es lo que pasa en Windows. En Linux SDL mira `LANG` y `LANGUAGE`, así que ahí no agrega nada [J]
6. Inglés

De cada valor se quita `.UTF-8` y `@…`, se acepta `pt-br`, y si no hay catálogo del país se usa el del idioma (`es_AR` → `es`). `en`, `C` y `POSIX` siempre existen: son el inglés del código.

De la lista de SDL se usa el primer idioma que tenga catálogo (`choose_language`, `SystemLanguage.cpp`, que no depende del juego): primero el mismo país, después el idioma sin país (`es_AR` y `es_419` → `es`) y después cualquier otro país (`pt` y `pt_PT` → `pt_BR`, el único portugués que hay). Con `SDL_PREFERRED_LOCALES=es_AR,en_US` se le dice a SDL qué contestar. En un Windows de verdad no se probó.

Las 37 combinaciones que prueba `./sk probar idiomas` están en `probar_arranque` (`pruebas/idiomas/probar_idiomas.py`).

### 2.2 Cómo elegir y cambiar de idioma para probar

- `./sk jugar menu -s X --idioma ru` usa `SKMESSAGES=ru` con `LC_ALL=C`; `--config locale=ru` prueba el otro camino.
- `./sk jugar` empieza siempre con la carpeta de configuración vacía, así que `--idioma` manda. Para reabrir con lo que se eligió adentro: `--conservar` y el mismo nombre de sesión.
- Cambiar en medio de la partida: `./sk jugar nueva -s X --idioma ru -- -testlanguage 100:es,200:ru`. Son cuadros de simulación: en los menús de afuera de la partida no corre.
- A mano: `env SKMESSAGES=ru SKLOCALE=$PWD/.sk/locale SKDATA=$PWD/juego/data ./juego/src/7kaa -win`.
- `./sk probar idiomas` compara: plurales con tablas escritas a mano y con el gettext de Python sobre los catálogos reales, letras, catálogos rotos, y una partida que cambia de idioma siete veces, donde cada tramo se tiene que ver igual que la partida entera en ese idioma.

### 2.3 Qué quedó en inglés en pantalla [J]

Las 8 pestañas, MENU y los informes se vieron en es, de, ru, pt_BR y fr. Nueva partida, el menú de partida y la Enciclopedia se capturaron sólo en español; en los otros cuatro es [I], porque son las mismas imágenes.

- **Dibujado en imágenes:** menú principal y de un jugador, START / CANCEL, las 8 pestañas de informes, MENU, los títulos de Training («Military») y toda la Enciclopedia.
- **Por código:** nada desde I-01 (antes, «Medium» en el menú de partida y «Any», «None» en el mercado).
- **En fr, pl, pt_BR, ru y eo:** con `news_notify_complete=true` en `config.txt` (apagado por defecto), los 25 avisos de obra, entrenamiento y arma terminada: «Your Construction Worker has been trained in Rouen.». En español y alemán ya salen traducidos (I-29).
- **Por catálogo incompleto:** de deja «0 months», «Score», «1st/2nd», «Difficulty Rating» y las lecciones; pt_BR deja las lecciones, «Allow Attack», «Trade Amount», «Avg», «months».
- No revisado en pantalla en los otros idiomas: multijugador, el resto de las noticias, diálogos diplomáticos, Salón de la fama, fin de partida. En español, ver el recorrido del documento 09.

## 3. Catálogos

Contra la plantilla de 1679 mensajes, después de `msgmerge` y antes de las tandas de traducción [M]:

| Idioma | traducidos | difusos | sin traducir | cobertura real | última revisión |
|---|---|---|---|---|---|
| es | 1631 | 36 | 12 | 97,1 % | 2023-05 |
| eo | 1631 | 36 | 12 | 97,1 % | 2021-10 |
| pl | 1619 | 45 | 15 | 96,4 % | 2021-03 |
| fr | 1569 | 38 | 72 | 93,4 % | 2021-04 |
| ru | 1563 | 101 | 15 | 93,1 % | 2019-08 |
| de | 535 | **1099** | 45 | 31,9 % | 2015-10 |
| pt_BR | 253 | 408 | 1018 | 15,1 % | 2018-09 |

- Los difusos no se compilan: alemán se ve mezclado con inglés. `de.po` está en ISO-8859-1; convertirlo a UTF-8 antes de editar.
- En español faltaban de antes 14: Restock From, None, Small, Medium, Large y 3 ayudas del mercado (vacíos); Ordos, 4th, Restocking Source, la ayuda de reparar y los dos del rey herido o muerto por un rayo (difusos, con la traducción de un texto parecido). Los otros 34 entraron con I-01: `docs/textos-nuevos/I-01.tsv`.
- **`7kaa.pot` está al día desde I-01:** entraron los 25 avisos de `news_notify_complete` (`ONEWSENG.cpp:1737-1810`: 9 edificios, 6 oficios, 10 armas y barcos) y 10 textos recién marcados. No se perdió ninguno.
- **Para regenerar**, desde una **copia** de `juego/` (`tools/genpot` desempaca `STD.SET`, `TUT_INTR.RES` y `TUT_TEXT.RES` dentro de `data/RESOURCE`), en 1 s:
  `tools/update-potfiles && tools/update-pot`, y traer de vuelta sólo `po/7kaa.pot` y los `.po` que te tocan (pasa `msgmerge` a los 7).
  Si `POTFILES.in` nombra un archivo que no existe, `xgettext` aborta y `update-pot` sigue igual, con salida 0: vacía la plantilla y pasa a obsoleto todo lo traducido. `./sk probar idiomas` lo detecta. `update-potfiles` agrega lo que falta pero no saca lo que sobra.
- **`msgmerge` revive traducciones obsoletas** (`#~`) cuando el mensaje vuelve: revisalas, porque salen como buenas y no como difusas. Pasó con «New Player» en es, de, ru y pt_BR.
  Reparto: 1094 mensajes de `src`, 631 de datos.
- De las 1268 referencias `#:` de los `.po`, 767 dan la línea exacta; `ONEWSENG` y `OGAMEMP` están corridas: buscar por texto.
- Los `.mo` de `7kaa-2.15.7-linux-x86-64/locale` son estos mismos catálogos compilados.

### 3.1 Calidad de `es.po` (muestra de 97 mensajes más búsquedas en todo el archivo)

Se entiende y es completo; español neutro con «usted» y léxico latinoamericano; no hay «vosotros», «ordenador» ni «coger». Lo que hay que corregir:

- **Formatos rotos, 9 cadenas:** `OFIRM.cpp:494` `"%2s de %1s"`, `ONEWSENG.cpp:221, 255, 290, 324` (singular y plural). `%2s` es ancho mínimo, no posición: con `printf` da «Rouen de Fuerte» en vez de «Fuerte de Rouen» [M]; visto como «Rouen de Mercado» [J]. `msgfmt -c` no lo detecta; `./sk probar idiomas` sí, con archivo y renglón. Ojo al corregir: el número cuenta también los `%d`; en los demás idiomas sólo hay uno, difuso, en `de.po`.
- **Trato:** unas 650 cadenas contienen «usted», «su» o «haga»; `OGAMEND.cpp:221` («¿Quieres seguir…?») y alguna ayuda usan tú. El glosario decidió tú: es una pasada completa.
- **Erratas:** «linea», «version», «esta usando», «Gratificacion», «Entrenaniento» (`OR_ECO.cpp:239`), «Putuación batallando Frythan» (`OGAMEND.cpp:532`), «Contra Frythan», «Seven Kingoms».
- **Sentido:** *immigrated* traducido como «emigrado» (`ONEWSENG.cpp:290, 324`); «la cual usted no esta corriendo» (`OGAMEMP.cpp:3393`).
- **Mezcla de términos para Village:** «pueblo» ~40 y «poblado» ~86. 21 cadenas con espacio antes de `!` o `.`.
- **Desbordes vistos:** «Cantidad comerciad» en Reinos; «Puntos imp» tapado por «Parada 1» en Comercio [J].

## 4. Fuentes y caracteres

`Font` (`include/OFONT.h`, `src/OFONT.cpp`) carga `RESOURCE/FNT_<nombre>[_<fontset>].RES`: cabecera de 10 bytes, `FontInfo` de 7 bytes por carácter, imágenes de 8 bits con paleta. `put`, `text_width` y `put_paragraph` convierten toda la cadena con `locale_res.conv_str(cd, …)` y recorren **bytes**. Con `clearBack`, `put` borra el fondo hasta `max_font_height`, que puede ser más que `height()`.

| Objeto | Archivo base | Alto |
|---|---|---|
| `font_std`, `font_san`, `font_mid`, `font_small`, `font_news` | STD, SAN, MID, SMAL, NEWS | 14-15 px |
| `font_bible`, `font_bard` | CASA (`FNT_BARD.RES` no se usa) | 21 px |
| `font_hitpoint` | HITP (sólo ASCII, sin variantes) | 12 px |

### 4.1 Cobertura medida [M]

| Juego | Cubre completo | Le falta |
|---|---|---|
| base (ISO-8859-1) | es (¿ ¡ ñ incluidos), pt, it, sueco, danés, noruego; de y fr casi | „ “ œ Ÿ ’ … (salen `"` `"` `oe` `Y` `'` `...`) |
| `_88592` | pl, checo, húngaro | — |
| `_88593` | eo, turco, italiano | — |
| `_88595` | ru | ґ ucraniana; « » salen `"` (103 veces en ru.po) |

Checo, húngaro, turco y búlgaro sólo necesitan una fila en `LOCALE.RES` y un `.po` [I]. Un solo juego por sesión: no se pueden mezclar alfabetos en una pantalla (nombre ruso en partida española).

### 4.2 Fallas de conversión

`LocaleRes::conv_str` convierte con `CharConv`; el resultado no depende del locale del sistema (el `//TRANSLIT` de glibc da `?` con `LC_ALL=C`) [M]:

- **Lo que la fuente no tiene** se reemplaza: comillas tipográficas, rayas, `…`, `œ`, `€`, y las letras con acento por la letra sola. Lo demás sale `?` (por ejemplo cirílico en una fuente latina).
- **Lo que no es UTF-8** se toma como ISO-8859-1: «Yaxchilán» (`TOWNNAME.dbf` nº 325), «Rémy» y «Demokoön» (`RACENAME.dbf` 447 y 650, convertidos por `dos_encoding_to_win`, `ORACERES.cpp:170`) y los nombres de jugador guardados por la 2.15.7 o antes. Antes rompían la frase entera. Con nombres de jugador, visto en pantalla en es y ru [J]; los de la base, con el conversor suelto.
- **Media letra al final** se descarta: `String` guarda 400 **bytes** (`OSTR.h:34`, 200 hasta I-12) y puede cortar en medio de una.
- El resultado queda en un buffer único compartido, y `HyperField::text_ptr` y `next_text_ptr` pueden apuntar ahí. Un texto que ya está en ese buffer no se convierte otra vez: lo necesita `Font::count_line`. Si el texto es ASCII se devuelve el mismo puntero.
- `font_hitpoint` usa siempre ISO-8859-1.

### 4.3 Qué hace falta para UTF-8 con TrueType

La API de `Font` puede quedar igual: unas 675 líneas de `src/*.cpp` escriben con ella (756 contando medidas y carga) y no hace falta tocarlas. Cambia `OFONT.cpp`, `LocaleRes`, `OGETA.cpp` y la carga en `OSYS.cpp`.

1. **Todo UTF-8 adentro.** Lo que se escribe ya lo es (§4.4). Falta convertir los DBF de nombres al cargarlos, y los nombres viejos de `CONFIG.DAT` y partidas, que hoy se resuelven al dibujar. Quitar `iconv` del dibujo y `LOCALE.RES`.
2. **Recorrer por carácter, no por byte**, en `put`, `text_width`, `put_paragraph`, `put_to_buffer`. Las marcas `_`, `~`, `@COLn` son ASCII y no molestan.
3. **Glifos desde TTF/OTF** en un atlas por tamaño, con fuente de respaldo por alfabeto. En esta PC hay `freetype2`, `harfbuzz` 8.3 y `fribidi` 1.0.13 de desarrollo; **`SDL2_ttf` no está** [M]. Liberation (la de `tools/genfonts.sh`) y Noto sirven; registrarlas en `../LICENCIAS-ARTE.md`.
4. **Paleta:** hoy se dibuja en un lienzo de 800x600 y 256 colores. A 14 px el chino no se lee: el texto tiene que ir en una capa a resolución real (coincide con la etapa 2).
5. **Corte de línea:** `put_paragraph` sólo corta en espacios y parte a la fuerza la palabra que no entra. Chino y japonés necesitan corte por carácter; árabe y hebreo, HarfBuzz + FriBidi y espejar la interfaz.
6. **Límites en bytes:** `HUMAN_NAME_LEN` = 20 (`storage_constants.h:4`) está en partidas, red y `CONFIG.DAT`; en cirílico son 10 letras. Agrandarlo cambia formatos.

### 4.4 Entrada de texto (I-16) [J]

| Paso | Dónde |
|---|---|
| Mientras un campo lee el teclado, SDL manda texto: `GetA::detect_key` llama a `mouse.use_text_input()` en cada vuelta | `OGETA.cpp`, `OMOUSE.cpp` |
| Con el texto activo, las teclas que escriben (también las del teclado numérico) no entran como tecla: no son atajos ni se escriben dos veces | `Mouse::is_text_key`, `OVGA.cpp` |
| Cada letra es un evento con su código Unicode, en `mouse.typing_char`. Enter, Esc, Tab, flechas, Inicio, Fin, Suprimir y Retroceso siguen en `key_code` | `Mouse::add_typing_event` |
| El campo la acepta si la fuente la puede dibujar (`Font::has_char`, sin reemplazos) y si entra **entera** en los bytes que quedan. Si no, no pasa nada | `GetA::detect_key` |

- **Se apaga solo**, 3 eventos después de la última vez que un campo miró el teclado. Por eso ninguna pantalla prende ni apaga nada, y un cuadro de pregunta abierto encima de un campo tiene sus atajos. No llamar a `SDL_StartTextInput` desde otro lado.
- **Adentro todo es UTF-8**; `cursor_pos` y `mark_cursor_pos` son posiciones en bytes, siempre delante de una letra. Moverse, borrar, seleccionar y hacer clic van de a una letra. `field_len` son bytes **sin** el cero final: el buffer tiene que medir uno más (`Game::input_box` e `input_name_pass` pasaban de más y podían escribir un byte afuera; corregido).
- **Un campo oculto** (contraseña) acepta cualquier letra, aunque la fuente no la tenga.
- **Nombres viejos en ISO-8859-1**: se guardan como están y se ven bien (§4.2); al abrirse en un campo pasan a UTF-8 (`latin_to_utf8`). Uno de 20 letras con tildes no entra entero en el campo y pierde la última, pero sólo si el jugador lo edita: si no, sigue como estaba.
- **Límite:** 20 bytes: 10 letras en ruso. Nombre de partida en red: 64. Chat: 60 en la sala y 100 en la partida.
- **Red:** los nombres, los mensajes y la contraseña viajan en UTF-8. Un jugador en español ve `????` donde el otro escribió en ruso, y uno en ruso ve «Nandu»: es el límite de una fuente por sesión (§4.1). La 2.15.7 convierte desde el juego de letras del sistema, casi siempre UTF-8, así que tendría que ver bien estos nombres [C].
- **El nombre no entra en la simulación:** 12.000 cuadros con «New Player», «Ñandú» e «Иван» dan los mismos estados [M].
- Las funciones de letras están en `CharConv.h` (`read_utf8`, `write_utf8`, `copy_utf8`, `latin_to_utf8`, `first_letter`) y las prueba `./sk probar idiomas`. Para copiar un nombre a un campo de tamaño fijo se usa `copy_utf8`, no `strncpy`, que puede dejar media letra.
- **SDL** [M]: compone las teclas muertas (´ + e) también con `LC_ALL=C`, sin que el juego llame a `setlocale`. El `keysym.sym` de una letra es su código Unicode en minúscula (`ñ` 0xF1, `д` 0x434), aunque esté apretado Shift.

## 5. Textos sin traducir en el código

Barrido de los literales de todos los `.cpp` de `Makefile.am` con `herramientas/textos_sin_marcar.py` [M]: 3321 literales en ramas que se compilan; sin gettext y con palabras, 53 van directo a pantalla (todos de depuración, trucos o nombres propios), 62 a cadenas armadas y 361 a otros usos. No se revisaron los 145 de `err.*`/`MSG` ni los 122 técnicos (comparaciones, archivos).

| Grupo | Dónde |
|---|---|
| **Visibles, marcados en I-01** | `OGAMSCEN.cpp:122` Sorry, there is no scenario… · `OTALKRES.cpp:442` Mark I/II/III · `OCONFIG.cpp` New Player (abajo) · `AM.cpp:316` Error encountered… · `OERROR.cpp:115, 117, 158` · `OWALLRES.cpp:188, 200` Defense Wall, Hit Points (murallas apagadas por defecto) |
| **Listas con `N_()` que se mostraban sin `_()`, arregladas en I-01** | `OINGMENU.cpp:164` `land_mass_msg` [J] · `OF_MARKIF.cpp` `restocking_msg` [J] |
| Diagnóstico | `OSYS2.cpp:836, 841` FPS (sale con `-demo`) · `OSYS.cpp:1085-1096` y `SimView.cpp:218` red |
| Sólo depuración, no traducir | `OR_NAT.cpp:661-701` · `OR_AI.cpp:58-219` · `OSYS.cpp:1865-1888` · `OTOWNIF.cpp:1680-1695` · `OUNITIF.cpp:534, 1595-1673` |
| Código muerto | `Misc::num_th` (`OMISC.cpp:1362`) · `GameFileArray::disp_browse` (`OGFILEA.cpp:590`), con «Empty Game Slot»: nadie la llama, el que se ve es `:412` y ya sale traducido [J] · `OTALKFRE.cpp`, `OTALKSPA.cpp`, `OTALKGER.cpp` y ramas `#if defined(FRENCH/GERMAN/SPANISH)` |
| Sin marcar a propósito | título de ventana `WIN_TITLE` (`GAMEDEF.h:38`) y de la caja de error (`SysSDL.cpp:108`), nombre propio · «Fryhtan Lair» en `ONEWSENG.cpp:494-1749` y `OUNITIF.cpp:991` (el jugador no puede tener una) |

**`POTFILES.in`** [M]: está completo; pasar xgettext por todos los `.cpp` da los mismos 1094 mensajes. Si un archivo nuevo usa `_()`, correr `tools/update-potfiles`. En una tabla, un texto con contexto se marca con `NC_("contexto", "texto")` (I-08): `update-pot` y `Makevars` lo conocen, y se traduce con `pgettext_expr`.

**«New Player», el nombre por defecto** [J]: en memoria, `CONFIG.DAT`, partidas, salón de la fama y red va siempre en inglés (`DEFAULT_PLAYER_NAME`), y se traduce sólo al mostrarlo. `Config::disp_player_name()` da el texto a mostrar y `Config::store_player_name()` hace el camino inverso; `NationArray::get_human_name()` ya pasa por la primera, así que «Rey …» y «Reino de …» salen bien en todos lados. Así cambia con el idioma, también en configuraciones y partidas viejas, y en multijugador cada uno lo ve en el suyo. Dos excepciones en red: el nombre de la sala y el de la cuenta de 7kfans.com van como se ven en el cuadro, porque son textos que escribe el jugador. El archivo de una partida toma las 4 primeras letras del nombre visible, sin tildes y con el cirílico escrito como suena (`file_name_letters`, T-18): `JUGA_001.SAV`, en ruso `IGRO_001.SAV`; Ñandú da `NAND_001.SAV`. La traducción tiene 20 bytes como máximo (`HUMAN_NAME_LEN`; en ruso, 10 letras) y su primera palabra sola nombra el reino: «Jugador nuevo» y no «Nuevo jugador». El que muestre un nombre de jugador en un lugar nuevo tiene que usar `disp_player_name()`.

## 6. Frases armadas, plurales, fechas y números

- **Frases en pedazos** (I-15): resueltas duración, tratados, terremoto, plazo y migración. Quedan las de `OGAMEMP` («This multiplayer saved game needs %d human player» + «while now there is %d human player.», dos veces) y `OFIRMIF3` («Your Spy Was Caught» + «And Executed.», tres veces). Los demás `str += _()` unen oraciones completas o rótulos sueltos.
- **Dos números en una frase:** `ngettext` concuerda con uno solo. Hay dos salidas [M]: armar cada parte con su `ngettext` e insertarlas en una frase entera (`date.duration_str("2 años", "3 meses")` usa `Duration|%s and %s`; el plazo, igual), o una frase cuyo segundo número no cambie nada, como en el terremoto («Un terremoto ha herido a %d de tus unidades y ha matado a %d»).
- **Migración** (I-15): un mensaje entero por oficio (Miner, Scientist, Worker, Peasant) y por caso, con `ngettext`; el pueblo va en `Race|Adjective`, con singular y plural propios («5 mineros normandos», «5 Bergarbeiter der Normannen», «5 норманнских шахтёров»). Los oficios son todos masculinos. No hay otros: sólo viven en pueblos los trabajadores de fábrica, fábrica de guerra, mina y torre (`live_in_town`).
- **Contextos:** `Month|Full`, `Month|Short`, `Date|Long`, `Date|Short`, `Duration`, `Race|Adjective`, `Column` y `FirmUI|Name`. Fuera de las noticias, pueblo y oficio siguen siendo una sola palabra para adjetivo, sustantivo y título; `genpot` trae comentado dónde poner más (`Unit|Name`, `Race|Name`).
- **`Column`** (I-15): títulos de columna de los reportes `OR_*.cpp` que comparten texto con un lugar más ancho (Hit Points, Loyalty, Trade Treaty…). La columna abrevia y el panel lleva la palabra entera. El ancho está en el comentario `TRANSLATORS:` de cada uno. «Resistance» (`OTOWNIF`) y «Clear» (`OF_MARK`) se usan en un solo lugar: ahí un contexto no agrega nada, falta espacio.
- **Orden de argumentos:** `%2$s` funciona en Linux [J] (fechas es, de, ru). En MSVC, `snprintf` no acepta posiciones [I].
- **Fechas** (I-15): `date_str(d, 1)` usa `Date|Short` y va en la barra, las noticias y la fecha de archivo («8 ago 1000»); `date_str(d)` usa `Date|Long` y va dentro de frases («8 de agosto de 1000»). Los meses no se usan en otro lado, así que cada idioma los pone como los pida la fecha (ruso y polaco, en genitivo). En la barra, de 115 px, la más ancha de los 8 idiomas mide 110 («25. März 1444»; 112 hasta que I-29 redibujó la ä); medido con `font_mid.text_width` en los 366 días y con los dígitos más anchos [M]. En ruso el mes entero no entra (131 px), va abreviado.
- **Números** (I-30): `Misc::format` separa los miles como diga el catálogo: `LocaleRes::thousand_separator` lo saca de la traducción de `1,000` (contexto `Number`). Coma en inglés, punto en español, alemán y portugués, y un espacio que no se parte (U+00A0) en francés, polaco, ruso y esperanto. Las fuentes lo traen de un píxel: `Font::init` le da dos tercios del espacio común. Es sólo para mostrar: lo que se vuelve a leer, viaja o va en un nombre de archivo usa `misc.num_to_str` (número de mapa, partidas guardadas) o `sprintf`. Negativos entre paréntesis. No hay números con decimales a la vista. No depende del locale. `FileTxt::get_num` (`OFILETXT.cpp:248`) usa `atof`, siempre con punto decimal porque el juego no llama a `setlocale`.
- **Nombre del reino:** «Reino de New» usa la primera palabra del nombre del jugador (`NationBase::nation_name`, `ONATIONB.cpp:569`, límite 50 bytes). de deja «New's Königreich» con genitivo inglés.

## 7. Anchos que se desbordan

**Resuelto en I-12** para español, alemán y ruso: `./sk probar cortes` no encuentra ninguno. `ReportTable` centra además cada título sobre su dato si quedaba más lejos que en el original (13 px) y deja 8 px entre títulos antes que entre datos; si ni acortando los nombres hay lugar, se conforma con 3 (I-28). Cómo escribir un texto que no se corte:

| Para | Usar (`TextFit.h`) |
|---|---|
| columnas de un reporte | `ReportTable`: títulos y datos se corren lo mínimo; si alcanza, quedan donde el original. En cada fila, el lugar de siempre más `shift(n)` |
| totales al pie, títulos de una lista del panel | `put_totals`, `put_panel_titles` |
| etiqueta y valor (`Font::field`) | `field_x2`: dónde empieza el valor según la etiqueta más larga **de todo el panel** |
| varios textos en un renglón, dos botones juntos | `spread_texts` (con otra letra si se le pasa), `button_x2` |
| un título suelto sobre su dato | `title_x1`: donde estaba, salvo que quede más lejos del centro del dato que en el original |
| nombre de persona en poco lugar | `fit_name`: «Yanagimoto H.» |
| nombre y versión en un menú de construcción | `put_build_name` |

**Para saber si entra** no hace falta mirar: `-testtexts ARCHIVO` (`TextCheck.h`) recuerda los píxeles de cada texto y panel. Cada vez que encuentra el archivo vacío escribe lo que está mal en lo que se ve, con la pila de llamadas. Un texto «se ve» mientras sus píxeles sigan ahí, así que encuentra también lo que otro dibujo tapó y lo que quedó sin borrar. Desde I-28 encuentra también los textos que pisan una casilla (`text_check.add_mark`) o el cuadrito de color de un reino, o que quedan a menos de 2 px. Avisa además si la frase llegó justo al tope de `String` (400 bytes; eran 200, y en ruso se perdía el final de noticias y menús).
`-testtexts ARCHIVO -testhelps` (I-28) dibuja una por una todas las ayudas, las de `HELP.RES` y los nombres que el código muestra como ayuda, avisa de las que no entran en su recuadro y termina: 1 o 2 s por idioma. `./sk probar cortes` lo hace en cada idioma.
Un párrafo que no entra entero no cuenta como cortado si tiene una barra que llega hasta el final: lo dice quien lo dibuja, con `text_check.set_scroll` antes de `put_paragraph` (I-29; escenarios y lecciones).
**Detrás de un panel** (I-30): cuando algo transparente se dibuja sobre un texto, el aviso anota de qué color queda, en la pantalla de atrás y en la de adelante. Si lo que se dibujó es un panel, avisa «detras»; si no, como el renglón elegido de una lista, lo sigue revisando. Los nombres del mapa no cuentan: se escriben con `put_to_buffer`.
No ve una frase que `String` haya cortado justo después de un punto: 400 bytes terminados en `.`, `!` o `?` se dan por enteros, porque un texto real mide eso. Ni las etiquetas escritas con `put_bitmap` sobre una imagen en memoria (espadas), salvo que `LabelText` las corte, ni las letras de `put_to_buffer` (barra de puntos de impacto, campos que se editan).

**Lo que sigue es de antes de I-12.** Los títulos iban en coordenadas fijas: 39 `put_heading` en `OR_*.cpp` y 27 líneas con `_("…"), x+N`. `Font::put` corta y `put_paragraph` parte la palabra; nada se achica. Etiquetas de hasta 22 letras contra el ancho en inglés, con las fuentes reales [M]:

| | es | de | fr | pt_BR | ru | pl | eo |
|---|---|---|---|---|---|---|---|
| etiquetas traducidas | 383 | 229 | 364 | 153 | 377 | 377 | 384 |
| más de 1,3 veces | 105 | 52 | 99 | 59 | 128 | 86 | 49 |
| más de 1,6 veces | 48 | 11 | 28 | 24 | 39 | 29 | 9 |

Casos vistos [J]: panel de aldea (`OTOWNIF`), ru «НаселениеКрестьянеЛояльность» pegado y pt_BR «CamponesLealdade» encimado; panel del fuerte, fr «Commandement» sobre el valor; Reinos, ru «Разрешит/ь атаку» y pl «Porozumie/nie»; solapa pl «Korespondencja Dyplomat»; Aldeas, ru «Лояльность» sobre «Расы».

## 8. Orden de trabajo sugerido

1. Corregir `POTFILES.in` y regenerar `.pot` y catálogos; arreglar las 2 listas `N_()`, los textos visibles y los 9 formatos de `es.po`.
2. ~~Cargador propio de `.mo`~~ y ~~cambio de fuentes en caliente~~: hechos (I-02, I-03; §2).
3. ~~Selector de idioma~~: hecho (I-04).
4. UTF-8 interno y TrueType (§4.3). La entrada de texto ya está (I-16, §4.4).
5. Sacar los textos de las imágenes (documento 06) y rehacer columnas midiendo con `text_width`.
6. **Probar que el idioma no cambia la partida, con dibujo.** Con `-noif` hay 0 llamadas a gettext (contadas en 10.000 pasos) y el `.mo` ni se abre (en 40.000), así que esa prueba pasa siempre [R]. Con ventana y reportes abiertos, C/es/de/ru (y fr con jugador) dieron la misma simulación [R]; `./sk probar idiomas` lo repite en en, es, de, ru y pl, y cambiando de idioma durante la partida.
