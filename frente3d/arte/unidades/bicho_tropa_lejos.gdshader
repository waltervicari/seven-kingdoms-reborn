// Lo mismo a la cámara de juego: ver bicho.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back;

#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.6
#include "bicho.gdshaderinc"
