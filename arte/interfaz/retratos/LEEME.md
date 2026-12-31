# Los retratos del panel

El ícono de 1997 de cada unidad (`I_UNITLI.RES`, 46 x 38 puntos) se ve borroso en una pantalla de hoy. Acá se rehacen, de a uno. **El que tiene su archivo en `frente3d/arte/interfaz/retratos/` se ve en todos lados; el que no, sigue con el original.** No hay que tocar ningún guion del juego.

1. Escribí `arte/interfaz/retratos/NOMBRE.py`; el ejemplo es `caravana.py`. Con `taller.py` se esculpe, se le pone pelo, cuero, tela o metal, y `foto(NOMBRE, ...)` lo alumbra como a los demás. Sirve cualquier otro camino que deje `.sk/retratos/NOMBRE.png` de 736 x 608, sin fondo.
2. `arte/interfaz/retratos/construir.sh NOMBRE` (con `BORRADOR=1` adelante, en medio minuto). `marco.py` le pone el fondo rojo y lo guarda. El marco dorado lo dibuja el panel por fuera: el nombre va en `SIN_FILETE`, si no salen dos.
3. Una línea en `docs/LICENCIAS-ARTE.md`, y `./sk probar unidades`, que avisa si el nombre no es de nadie.

**Las armas y los barcos no se esculpen:** son fotos de sus modelos, sobre verde y sobre azul como en 1997, y siempre con el azul que tenían sus íconos. Las rehace `arte/laminas/construir.sh botones`, junto con los edificios de «Construir» (`frente3d/arte/interfaz/edificios/`), que sí van del color del reino.

**Nombres:** los de `frente3d/guiones/unidades.gd` (`catapulta`, `galeon`, `thor`). La gente, por su número de `UNIT_*` y su cargo: `unidad1` (el soldado), `unidad1_general`, `_rey`, `_aldeano`, `_constructor`, `_minero`, `_obrero`, `_cientifico`.

**Que se lea chico.** En la partida mide 86 x 71 puntos arriba del panel (69 x 57 antes de los paneles de piedra), 46 x 38 o 34 x 28 en las listas y 18 x 15 en los informes. Miralo a esas medidas antes de pulir nada: lo que cuenta es el contorno. El original no cambia con el reino, así que nada va del color de uno.

**Un animal de verdad, con medidas.** Antes del pelo, el perfil en gris contra las medidas: `arte/interfaz/retratos/gris.sh costado` (o `tres_cuartos`, `frente`, `entero`) deja `.sk/retratos/gris_costado.png` e imprime el alto y el ancho de cada corte. La cabeza del camello está en `arte/unidades/camello_cabeza.py`, que también usa el modelo del mapa: se corrige ahí y se rehacen los dos.

## Los monstruos y los dioses

Salen del ícono de 1997 con ComfyUI, no del modelo: `caras.py`, con la receta de cada una en `caras.json`. Se eligieron al lado de las del modelo 3D.

## La gente: una por cargo

Ocho cargos por cada una de las diez etnias, para que la miniatura se parezca al personaje del mapa. Cuál toca lo dice `Gente.cargo()`, que también elige el modelo: por eso siempre coinciden, y un espía muestra la de lo que finge ser. **Si cambia el modelo de alguien, rehacer la suya.** Parten del modelo, no del ícono:

1. `python3 arte/interfaz/retratos/bustos.py` fotografía a las ochenta personas, sin color de reino, en `capturas/busto_ETNIA_CARGO.png` (tres minutos). La edad, el giro y el encuadre de cada una están en `cargos.json`.
2. `caras.py --a CARPETA NOMBRE...` las vuelve foto; son las recetas de `caras.json` que tienen `busto`. Unos seis segundos cada una en una 3090. Con fuerza 0,6 parecen fotos; por debajo de 0,55 se ven pintadas. El rey griego y el egipcio parten de `rey_griego_base.webp` y `rey_egipcio_base.webp`: su primera versión, retocada a mano (penacho y punta de la corona), con una segunda pasada suave. Con `--sigue`, una tanda cortada sigue donde quedó.

`fuerza` es lo que se le deja cambiar: con 0,6 sale una foto; con 0,5 respeta más el casco, pero la cara queda algo pintada. En el juego entran a 368 puntos de ancho (`process/size_limit` del `.import`): sobra para 4K y ocupan la cuarta parte.

## Los que respiran

Arriba del panel, el retrato de quien está elegido se mueve: respira, pestañea, y mueve o gira apenas la cabeza (`guiones/interfaz/retrato_vivo.gd`). En las listas, los informes y las colas, los mismos están quietos. Son videos en `frente3d/arte/interfaz/retratos_vivos/NOMBRE.ogv`; el que no tiene el suyo queda quieto, sin error. Las armas y los barcos no llevan.

**Lo que pesan (30-12-2026):** los 80 videos de la gente, 29,2 MB en el instalador, porque un `.ogv` ya va comprimido; las 80 quietas, 3,8 MB en el repositorio y 12,0 importadas. Se abre uno solo por vez: con uno elegido, el juego ocupa unos 8 MB más de memoria y las texturas, unos 2 a 10, que se quedan después de soltarlo (medido en la 3090, 1280 x 720, sin Rust).

Si se cambia un retrato, hay que rehacer su video, o al elegirlo se vería el de antes:

1. En `vivos.json`, qué se mueve en ése (`mueve`) y sus dos partes. La primera, `quieta` (con el texto `pide_quieto`), empieza y termina en el retrato; el rey normando lleva `calma`. La segunda es `respira`, `gira`, `gira_perfil` para los de perfil, o `respira_hueso` para el que no tiene párpados.
2. Con ComfyUI abierto, `vivos.py NOMBRE-1 NOMBRE-2` (Wan 2.2 de imagen a video, 14B, con lightx2v; de uno a dos minutos y medio cada parte en una 3090). Deja los cuadros en `.sk/retratos-vivos/`; con `--sigue`, una tanda cortada sigue donde quedó. Con `--encola 3` deja todo en la cola de ComfyUI, tres semillas de cada uno, y no hay que quedarse; después, `--junta CARPETA` arma los videos con lo que salió. Pide unos 5 GB de memoria común y casi toda la de la placa.
3. **Mirarlos.** El modelo cierra los ojos despacio: anotá en `parpadeos` de qué cuadro a qué cuadro. Si la cara cambia, si habla o si aparece algo, otra `semilla` en esa parte.
4. `vivos_video.py NOMBRE` los une, corrige el color y corta el giro donde la cabeza ya se corrió lo mismo que en todos; `medir_vivos.py` dice cuánto se mueve.
5. `./sk probar unidades` avisa si a alguien le falta el suyo; `./sk probar paneles3d`, si se mueve otro que el elegido.
