// El Gran Sanador a la cámara de juego y de lejos, con lo que cuesta menos: ver gran_sanador.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;

#define FILTRO filter_linear_mipmap
#define BORDE_FINO
#include "gran_sanador.gdshaderinc"
