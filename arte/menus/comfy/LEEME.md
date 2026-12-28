# El menú principal, con ComfyUI

El fondo, las seis espadas y las placas oscuras. Se eligieron al lado de las de `fondo.py` y `espadas.py`, que quedan por si se quiere volver.

Se hicieron con RealVisXL V5.0 Lightning, imagen sobre imagen (dpmpp_sde, karras). `receta.json` tiene de cada paso lo que se pide, lo que se evita, la semilla y la fuerza.

- **fondo**: la luz de `M_MAIN` (`I_IF.RES`), muy desenfocada y sin el logo, multiplicada por la pared anterior (`fondo.webp`, de `fondo.py`): `fondo5_b`. Después se bajó la mancha de luz, se le quitó
  la mitad del color, se amplió a 3840x2160 y se le dio detalle en nueve pedazos encimados: `fondo6_*`.
- **espadas.webp**: `SWRD-1`, recortada con `silueta.webp` sobre gris liso: `espadas3_a`, y ampliada, `espadas6_a`.
- **placa.webp**: la placa oscura anterior: `placa_1`, `placa3_a` y `placa6_a`.

`python3 arte/menus/comfy_piezas.py` saca de ahí las espadas, sus relieves y las placas. El fondo ya está terminado en `frente3d/arte/menus/fondo.webp`. `construir.sh`, sin nada, ya no
rehace el fondo ni las espadas; pidiéndole `fondo` o `espadas` pisa éstas, y con `marco`, las placas.
