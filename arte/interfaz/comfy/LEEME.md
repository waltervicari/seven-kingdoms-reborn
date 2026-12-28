# Los íconos de los botones, con ComfyUI

La idea: que los íconos no sean figuritas lisas. Cada uno parte de la figura de `figuras.py` (misma silueta y medidas), se le da un color
de partida y se pinta con img2img: RealVisXL_V5.0_Lightning, dpmpp_sde karras, 10 pasos, cfg 2.0, fuerza 0.62, semilla 1201 (los cuatro con gente: 0.66, semilla 1777).
La transparencia final es la de la figura original. `figuras/` guarda las salidas elegidas; `fig.py`, `fig_todos.py` y `fig_rep.py`, lo que se pidió, y
`fig_todo.py` arma los `frente3d/arte/interfaz/figura_*.webp` (las rutas de adentro son las de la máquina donde se hicieron).

A las que en chico quedaban apagadas (claridad media menor que 105 sobre 255) se les subió la claridad con una curva gamma, hasta cerca de 115.
