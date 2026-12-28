// Isis, a la cámara de juego y de lejos: ver isis.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

#define FILTRO filter_linear_mipmap
#define NITIDO 0.0
#define VIVO 1.10
#define COLUMNA_LUZ 0.0
#include "isis.gdshaderinc"
