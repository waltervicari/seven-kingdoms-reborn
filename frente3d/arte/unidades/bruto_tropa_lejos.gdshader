// Lo mismo a la cámara de juego y de lejos, con el filtro que cuesta menos: ver bruto.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.5
#include "bruto.gdshaderinc"
