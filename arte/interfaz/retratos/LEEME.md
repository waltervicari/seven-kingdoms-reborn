# Los retratos del panel

El ícono de 1997 de cada unidad (`I_UNITLI.RES`, 46 x 38 puntos) se ve borroso en una pantalla de hoy. Acá se rehacen, de a uno. **El que tiene su archivo en `frente3d/arte/interfaz/retratos/` se ve en todos lados; el que no, sigue con el original.** No hay que tocar ningún guion del juego.

1. Escribí `arte/interfaz/retratos/NOMBRE.py`; el ejemplo es `caravana.py`. Con `taller.py` se esculpe, se le pone pelo, cuero, tela o metal, y `foto(NOMBRE, ...)` lo alumbra como a los demás. Sirve cualquier otro camino que deje `.sk/retratos/NOMBRE.png` de 736 x 608, sin fondo.
2. `arte/interfaz/retratos/construir.sh NOMBRE` (con `BORRADOR=1` adelante, en medio minuto). `marco.py` le pone el fondo rojo y lo guarda. El marco dorado lo dibuja el panel por fuera: el nombre va en `SIN_FILETE`, si no salen dos.
3. Una línea en `docs/LICENCIAS-ARTE.md`, y `./sk probar unidades`, que avisa si el nombre no es de nadie.

**Las armas y los barcos no se esculpen:** son fotos de sus modelos, sobre verde y sobre azul como en 1997, y siempre con el azul que tenían sus íconos. Las rehace `arte/laminas/construir.sh botones`, junto con los edificios de «Construir» (`frente3d/arte/interfaz/edificios/`), que sí van del color del reino.

**Nombres:** los de `frente3d/guiones/unidades.gd` (`catapulta`, `galeon`, `thor`). La gente, por su número de `UNIT_*`: `unidad1`, `unidad1_general`, `unidad1_rey`.

**Que se lea chico.** En la partida mide 86 x 71 puntos arriba del panel (69 x 57 antes de los paneles de piedra), 46 x 38 o 34 x 28 en las listas y 18 x 15 en los informes. Miralo a esas medidas antes de pulir nada: lo que cuenta es el contorno. El original no cambia con el reino, así que nada va del color de uno.

**Un animal de verdad, con medidas.** Antes del pelo, el perfil en gris contra las medidas: `arte/interfaz/retratos/gris.sh costado` (o `tres_cuartos`, `frente`, `entero`) deja `.sk/retratos/gris_costado.png` e imprime el alto y el ancho de cada corte. La cabeza del camello está en `arte/unidades/camello_cabeza.py`, que también usa el modelo del mapa: se corrige ahí y se rehacen los dos.

## La gente, los monstruos y los dioses

Salen del ícono de 1997 con ComfyUI, no del modelo: `caras.py`, con la receta de cada una en `caras.json`. Se eligieron al lado de las del modelo 3D. Van quietas.
