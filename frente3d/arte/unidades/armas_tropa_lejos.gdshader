// Las seis armas de guerra, a la cámara de juego: ver armas.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

#define FILTRO filter_linear_mipmap
#include "armas.gdshaderinc"
