// A la cámara de juego: lo mismo, con el filtro que cuesta menos. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled;

#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.6
#include "persona_ropa.gdshaderinc"
