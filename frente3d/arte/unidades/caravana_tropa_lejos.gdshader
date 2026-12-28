// La caravana, a la cámara de juego y de lejos: ver caravana.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;

#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.6
#include "caravana.gdshaderinc"
