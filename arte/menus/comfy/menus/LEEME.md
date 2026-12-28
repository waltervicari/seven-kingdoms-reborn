# Los demás menús, con ComfyUI

La pared de granito (`hoja`), la piedra de tableros y botones (`losa_menu` y su relieve), las esquinas rojas y las claras, las placas claras, la perilla, la barra y las flechas. El estilo salió de la muestra de Opciones.

Imagen sobre imagen con RealVisXL V5.0 Lightning; `receta.json` tiene lo que se pide, lo que se evita, las semillas y las fuerzas. Entradas: zonas lisas de `OPTIONS` (`I_IF.RES`, sin letras, `arte/interfaz/limpias`) para la pared y la losa; para las piezas recortadas, las que hizo antes `marco.py` (git, commit 02373bb2), sobre gris liso, y se les conserva la transparencia: mismas medidas y mismo recorte.

`losa_menu` es sólo de los menús: `losa` sigue siendo la de los paneles de la partida.

Pasos (se guardaron como se corrieron, con las rutas del taller): `base.py`, `gen.py`, `gen2.py`, `gen3.py`, `armar.py` y `pared.py`; `comfy.py` es el que habla con ComfyUI por un túnel en el puerto 18188.

`construir.sh marco` vuelve a hacer con Blender las piezas viejas y pisa éstas.
