// Lo mismo a la cámara de juego, con el filtro que cuesta menos: ver unidad.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

#define FILTRO filter_linear_mipmap
#include "unidad.gdshaderinc"
